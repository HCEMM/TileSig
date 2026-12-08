import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from tilesig import ClusterMapPlotter, HeatmapConfig, SimpleAnnotation

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('case', ['dense', 'zero_heavy'])
def test_appearance_preserves_original_numerical_results(case):
    expected = json.loads((ROOT/'validation/numerical-baseline.json').read_text())[case]
    df = pd.DataFrame(expected['input'], index=[f'g{i}' for i in range(12)], columns=[f's{i}' for i in range(9)])
    cm = ClusterMapPlotter(df=df, random_state=19, use_gpu=False, col_split=3, row_split=3)
    cm._compute_clustering()
    for key in ('_matrix_sorted', '_row_order', '_col_order', 'row_breaks', 'col_breaks', 'row_linkage', 'col_linkage'):
        actual=np.asarray(getattr(cm,key),dtype=float);reference=np.asarray(expected[key],dtype=float)
        if key in ('_row_order','_col_order','row_breaks','col_breaks'):
            np.testing.assert_array_equal(actual,reference)
        else:
            if key.endswith('linkage'):
                np.testing.assert_array_equal(actual[:,[0,1,3]],reference[:,[0,1,3]])
            # The archived and current motors are bit-identical within the
            # Python3.10 stack; NumPy/SciPy-version golden drift is <=float32
            # precision. Evidence: environment_compatibility/numerical-portability.
            np.testing.assert_allclose(actual,reference,rtol=1e-7,atol=np.finfo(np.float32).eps,equal_nan=True)
    np.testing.assert_allclose((cm.vmin,cm.vmax),(expected['vmin'],expected['vmax']),rtol=1e-7,atol=np.finfo(np.float32).eps)


def small(**kwargs):
    return ClusterMapPlotter(df=pd.DataFrame([[0.,1.,2.],[3.,4.,5.]], index=['árvíztűrő','tükörfúrógép'], columns=['a','b','c']), row_cluster=False, col_cluster=False, z_score=False, **kwargs)


def test_default_profile_has_physical_r_dimensions(tmp_path):
    cm = small(dpi=96)
    assert cm.style == 'complexheatmap'
    layout = cm._compute_layout()
    assert layout['heatmap_w'] == pytest.approx(180/25.4*96)
    assert cm.row_fontsize == pytest.approx(12/72*96)
    assert cm.col_fontsize == pytest.approx(12/72*96)
    cm.save(str(tmp_path/'plot.svg'))
    svg=(tmp_path/'plot.svg').read_text()
    assert 'árvíztűrő' in svg
    assert 'Scoring' not in svg
    assert ET.fromstring(svg).attrib['width'].endswith('mm')


def test_explicit_visual_and_numerical_overrides_survive_config():
    cm=small(config=HeatmapConfig(output_width=480, show_rownames=False, rasterized=False, cluster_border_width=0), dpi=96)
    assert cm._compute_layout()['heatmap_w'] == 480
    assert cm.show_rownames is False
    assert cm.rasterized is False
    assert cm.cluster_border_width == 0


def test_complexheatmap_alias_and_matplotlib_palette():
    cm=small(cmap='complexheatmap')
    lut=cm._generate_lut().reshape(-1,3)
    np.testing.assert_allclose(lut[0], [255,0,0],atol=1)
    np.testing.assert_allclose(lut[-1], [0,0,255],atol=1)
    np.testing.assert_allclose(lut[128], [238,238,238],atol=3)
    named=small(cmap='viridis')._generate_lut().reshape(-1,3)
    assert named[0,0] > 50 and named[0,2] > 50


def test_repeated_saves_preserve_annotation_alignment_and_inputs(tmp_path):
    df=pd.DataFrame([[3.,0.,1.],[0.,3.,1.],[1.,1.,3.]],columns=['b','a','c'],index=['r1','r2','r3'])
    original=pd.DataFrame({'group':['A','B','C']},index=['a','b','c'])
    ha=SimpleAnnotation(df=original, colors={'A':'red','B':'blue','C':'green'})
    cm=ClusterMapPlotter(df=df,annotations=[ha],random_state=3,use_gpu=False,dpi=96)
    cm.save(str(tmp_path/'first.svg')); cm.save(str(tmp_path/'second.svg'))
    assert (tmp_path/'first.svg').read_text()==(tmp_path/'second.svg').read_text()
    pd.testing.assert_frame_equal(ha.df,original)
    assert '<script' not in (tmp_path/'first.svg').read_text()


@pytest.mark.parametrize('fmt',['png','jpg','tiff','pdf'])
def test_real_exports_and_unicode(tmp_path,fmt):
    path=tmp_path/f'heatmap.{fmt}'
    small(dpi=96,heatmap_name='Gének őű').save(str(path))
    assert path.exists()
    if fmt=='pdf':
        content=path.read_bytes()
        assert content.startswith(b'%PDF-')
        assert b'/FontFile2' in content
        assert b'/ToUnicode' in content
    else:
        img=Image.open(path)
        assert img.width>100 and img.height>100
        assert np.asarray(img.convert('RGB')).std()>0


def test_dense_display_does_not_expand_one_pixel_per_source_cell(tmp_path):
    cm=ClusterMapPlotter(df=pd.DataFrame(np.arange(24000,dtype=float).reshape(4,6000)),row_cluster=False,col_cluster=False,z_score=False,dpi=96,output_width=600,show_rownames=False,show_colnames=False)
    path=tmp_path/'dense.png';cm.save(str(path))
    assert Image.open(path).width<1600
    assert cm._matrix_sorted.shape==(4,6000)


def test_conflicting_size_and_invalid_profile_are_rejected():
    with pytest.raises(ValueError,match='width'):
        small(width_mm=100,output_width=500)
    with pytest.raises(ValueError,match='style'):
        small(style='unknown')


def test_legacy_remains_available(tmp_path):
    cm=small(style='legacy',cmap=['blue','white','red'],output_width=300)
    cm.save(str(tmp_path/'old.svg'))
    assert 'Scoring' in (tmp_path/'old.svg').read_text()


@pytest.mark.parametrize('fmt',['png','jpg','tiff'])
def test_raster_cell_centers_retain_actual_heatmap_colors(tmp_path,fmt):
    cm=small(dpi=96,show_rownames=False,show_colnames=False)
    path=tmp_path/f'cells.{fmt}';cm.save(path)
    layout=cm._last_layout
    pixels=np.asarray(Image.open(path).convert('RGB'))
    x=int(layout['heatmap_x']+layout['cell_w']/2)
    y=int(layout['heatmap_y']+layout['cell_h']/2)
    expected=cm._generate_lut().reshape(-1,3)[1,::-1]
    np.testing.assert_allclose(pixels[y,x],expected,atol=6)
    assert pixels[y,x].min()<100


def test_legend_ticks_are_readable_without_changing_scale():
    from tilesig import appearance
    assert hasattr(appearance,'nice_ticks')
    np.testing.assert_allclose(appearance.nice_ticks(-2.06,2.06),[-2,-1,0,1,2])


def test_force_zero_bars_have_visible_length_for_constant_positive_values(tmp_path):
    from tilesig import ExpressionAnnotation
    bars=ExpressionAnnotation(df=pd.DataFrame({'n':[4.,4.,4.]},index=['a','b','c']),side='top',force_zero=True,plot_color='black',background_color='white')
    cm=small(dpi=96,annotations=[bars],show_rownames=False,show_colnames=False)
    cm.save(tmp_path/'bars.png')
    l=cm._last_layout
    img=np.asarray(Image.open(tmp_path/'bars.png').convert('RGB'))
    x=int(l['heatmap_x']+l['cell_w']/2)
    y=int(l['heatmap_y']-cm.row_gap_pixels-cm._annot_height(cm.top_annotations[0])*.75)
    assert img[y,x].max()<20


def test_explicit_color_breaks_apply_in_data_units(tmp_path):
    from tilesig import colorRamp2
    cm=ClusterMapPlotter(df=pd.DataFrame([[0.,5.,10.]]),row_cluster=False,col_cluster=False,z_score=False,cmap=colorRamp2([0,1],['white','red']),dpi=96)
    cm.save(tmp_path/'breaks.png')
    l=cm._last_layout
    img=np.asarray(Image.open(tmp_path/'breaks.png').convert('RGB'))
    pixel=img[int(l['heatmap_y']+l['cell_h']/2),int(l['heatmap_x']+l['cell_w']*1.5)]
    np.testing.assert_allclose(pixel,[255,0,0],atol=2)


def test_existing_scoring_overrides_affect_rendered_legend(tmp_path):
    cm=small(dpi=96,z_score_size=3,scoring_fontsize=30,heatmap_name='Signal')
    cm.save(tmp_path/'score.svg')
    root=ET.parse(tmp_path/'score.svg').getroot()
    label=next(e for e in root.iter() if e.tag.endswith('text') and e.text=='Signal')
    assert float(label.attrib['font-size'])==90


@pytest.mark.parametrize('fmt',['png','jpg','tiff'])
def test_raster_resolution_metadata_matches_physical_layout(tmp_path,fmt):
    cm=small(dpi=150,show_rownames=False,show_colnames=False)
    path=tmp_path/f'resolution.{fmt}';cm.save(path)
    with Image.open(path) as img:
        assert img.info.get('dpi',(0,0))[0]==pytest.approx(150,abs=.1)


@pytest.mark.parametrize('setting',[{'dpi':0},{'width_mm':0}])
def test_invalid_zero_physical_settings_are_not_silently_defaulted(setting):
    with pytest.raises(ValueError):small(**setting)._compute_layout()


def test_too_many_slice_gaps_raise_before_out_of_bounds_drawing():
    cm=ClusterMapPlotter(df=pd.DataFrame(np.arange(30,dtype=float).reshape(3,10)),row_cluster=False,col_split=10,col_cluster=True,z_score=False,output_width=20,dpi=96,use_gpu=False)
    with pytest.raises(ValueError,match='gap'):cm._compute_layout()


def test_dendrogram_leaves_align_with_cells_after_slice_gap():
    import io
    cm=small()
    tree=np.array([[0.,1.,1.,2.],[2.,3.,1.,2.],[4.,5.,2.,4.]])
    out=io.StringIO()
    cm._write_dendro_paths(out,tree,90,20,'top',0,0,cell_size=20,breaks=np.array([2]),gap_pixels=10)
    root=ET.fromstring('<svg>'+out.getvalue()+'</svg>')
    leaves=[]
    for node in root:
        pairs=[tuple(map(float,p.split(','))) for p in node.attrib['points'].split()]
        for x,y in (pairs[0],pairs[-1]):
            if y==20:leaves.append(x)
    np.testing.assert_allclose(sorted(leaves),[10,30,60,80])


def test_r_dendrogram_clearance_and_legend_padding_are_physical(tmp_path):
    cm=ClusterMapPlotter(pd.DataFrame([[0.,1.,4.],[2.,3.,6.],[1.,5.,7.]]),
                         row_split=1,col_split=1,z_score=False,use_gpu=False,dpi=96,
                         show_rownames=False,show_colnames=False)
    positions={};original=cm._write_dendro_paths
    def capture(f,z,w,h,side,x,y,**kwargs):
        positions[side]=(w,h,x,y)
        return original(f,z,w,h,side,x,y,**kwargs)
    cm._write_dendro_paths=capture
    cm.save(tmp_path/'spacing.svg');l=cm._last_layout
    assert l['heatmap_y']-(positions['top'][3]+positions['top'][1])==pytest.approx(cm._appearance.mm(.5))
    assert l['heatmap_x']-(positions['left'][2]+positions['left'][0])==pytest.approx(cm._appearance.mm(.5))
    assert l['legend_x']-(l['heatmap_x']+l['heatmap_w'])==pytest.approx(cm._appearance.mm(2))


def test_annotation_gaps_are_between_tracks_only():
    cm=small(annotations=[SimpleAnnotation(pd.DataFrame({'Group':['A','B','C']}),height=20)],dpi=96)
    assert cm._compute_layout()['top_h']==pytest.approx(20)
