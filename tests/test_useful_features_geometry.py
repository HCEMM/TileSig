import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def df():return pd.DataFrame(np.arange(16).reshape(4,4),index=list('abcd'),columns=list('wxyz'))


@pytest.mark.parametrize('dpi',[96,150,300])
def test_r_physical_body_and_gap_aliases_preserve_values(dpi,tmp_path):
    h=ts.Heatmap(df(),width=50,height=30,row_gap=2,column_gap=3,
        row_split=['A','A','B','B'],column_split=['X','X','Y','Y'],
        row_cluster=False,col_cluster=False,z_score=False,dpi=dpi)
    h.save(tmp_path/'physical.svg');l=h._last_layout
    assert l['heatmap_w']==pytest.approx(50*dpi/25.4) and l['heatmap_h']==pytest.approx(30*dpi/25.4)
    assert h.row_gap_pixels==pytest.approx(2*dpi/25.4) and h.col_gap_pixels==pytest.approx(3*dpi/25.4)
    np.testing.assert_array_equal(h._matrix_sorted,df().iloc[ts.row_order(h),ts.column_order(h)])
    with pytest.raises((ValueError,TypeError),match='both|conflict'):
        ts.Heatmap(df(),row_gap=2,row_split_gap=.5)._compute_layout()


def test_body_and_cell_borders_draw_with_point_strokes_in_raster_and_vector(tmp_path):
    for raster in (True,False):
        h=ts.Heatmap(df(),z_score=False,dpi=96,row_cluster=False,col_cluster=False,
            rect_gp={'col':'white','lwd':.5},border=True,border_gp={'col':'red','lwd':2},use_raster=raster)
        path=tmp_path/f'border-{raster}.svg';h.save(path)
        nodes=list(ET.parse(path).getroot().iter())
        outer=[n for n in nodes if n.attrib.get('stroke')=='#ff0000']
        assert outer and float(outer[0].attrib['stroke-width'])==pytest.approx(2*96/72)
        assert any(n.attrib.get('stroke')=='#ffffff' for n in nodes)


@pytest.mark.parametrize('which,side',[('column','top'),('column','bottom'),('row','left'),('row','right')])
def test_annotation_physical_sizes_gaps_and_display_labels_are_consistent(which,side,tmp_path):
    sizes={'annotation_height':[3,7]} if which=='column' else {'annotation_width':[3,7]}
    ann=ts.HeatmapAnnotation(which=which,gap=2,annotation_label={'A':'Shown A','B':'Shown B'},
         annotation_name_side='left' if which=='column' else 'top',A=['u','v','u','v'],B=['v','u','v','u'],**sizes)
    h=ts.Heatmap(df(),z_score=False,dpi=150,row_cluster=False,col_cluster=False,**{side+'_annotation':ann})
    h.save(tmp_path/'annotation.svg')
    a=ts.get_component(h,f'{side}_annotation:A');b=ts.get_component(h,f'{side}_annotation:B')
    dim='height_mm' if which=='column' else 'width_mm'
    assert a[dim]==pytest.approx(3) and b[dim]==pytest.approx(7)
    coordinate='y_px' if which=='column' else 'x_px';size='height_px' if which=='column' else 'width_px'
    boxes=sorted([a,b],key=lambda x:x[coordinate])
    assert boxes[1][coordinate]-boxes[0][coordinate]-boxes[0][size]==pytest.approx(2*150/25.4)
    text={n.text:n for n in ET.parse(tmp_path/'annotation.svg').getroot().iter() if n.tag.endswith('text')}
    assert {'Shown A','Shown B'}<=set(text)
    assert ts.get_annotation_names(ann)==['A','B']
    assert ann[0].height is None  # Physical size does not overwrite native pixel height.


def test_simple_size_and_per_track_name_visibility_do_not_create_fake_tracks(tmp_path):
    ann=ts.HeatmapAnnotation(A=['u','v','u','v'],B=['v','u','v','u'],simple_anno_size=4,
                            show_annotation_name={'A':False,'B':True})
    h=ts.Heatmap(df(),top_annotation=ann,z_score=False,dpi=96,row_cluster=False,col_cluster=False)
    h.save(tmp_path/'visible.svg')
    assert ts.get_annotation_names(ann)==['A','B'] and ts.component_height(h,'top_annotation:A')==pytest.approx(4)
    from tilesig.annotation_names import name_geometry
    assert name_geometry(h.top_annotations[0],h,0,100,0,10,False) is None
    with pytest.raises(ValueError,match='orientation|column|which'):
        ts.HeatmapAnnotation(A=['u'],annotation_width=3)


def test_composed_physical_slice_gaps_follow_reference_axis():
    opts=dict(row_split=['A','A','B','B'],row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    a=ts.Heatmap(df(),row_gap=2,**opts);b=ts.Heatmap(df(),row_gap=4,**opts)
    group=a+b;group._scene(False)
    assert all(p.row_gap_pixels==pytest.approx(2*96/25.4) for p in group._composed_views)


def test_annotation_total_height_and_uniform_gp_are_real_controls(tmp_path):
    ann=ts.HeatmapAnnotation(A=list('uvuv'),B=list('vuvu'),height=14,gap=2,gp={'col':'red','lwd':2})
    h=ts.Heatmap(df(),top_annotation=ann,z_score=False,dpi=96,row_cluster=False,col_cluster=False)
    h.save(tmp_path/'total.svg')
    assert h._last_layout['top_h']*25.4/96==pytest.approx(14)
    assert ts.component_height(h,'top_annotation:A')==pytest.approx(6)
    assert any(n.attrib.get('stroke')=='#ff0000' for n in ET.parse(tmp_path/'total.svg').getroot().iter())
    with pytest.raises(TypeError,match='unsupported.*simple_anno_size_adjust'):
        ts.HeatmapAnnotation(A=['u'],simple_anno_size_adjust=True)
    # Every data column name stays representable, including reserved R names.
    named=ts.HeatmapAnnotation(df=pd.DataFrame({'height':['u'],'gp':['v']}))
    assert ts.get_annotation_names(named)==['height','gp']
