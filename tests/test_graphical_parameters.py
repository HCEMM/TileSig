import numpy as np
import pandas as pd
import pytest
import xml.etree.ElementTree as ET
import tilesig as ts


def test_subset_gp_keeps_scalars_and_subsets_vectors_without_mutation():
    assert hasattr(ts,'subset_gp')
    gp={'fill':['red','green','blue'],'fontsize':8}
    assert ts.subset_gp(gp,[2,0])=={'fill':['blue','red'],'fontsize':8}
    assert gp['fill']==['red','green','blue']
    with pytest.raises(IndexError):ts.subset_gp(gp,[3])


def test_points_recycle_colors_by_series_and_preserve_missing_series_positions(tmp_path):
    ann=ts.anno_points([[0.,1.],[np.nan,2.],[3.,4.]],gp={'col':['red','blue']},axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]]),top_annotation=ann,dpi=96,z_score=False,
                  show_row_dend=False,show_column_dend=False)
    path=tmp_path/'series.svg';ht.save(path)
    circles=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('circle')]
    assert [e.attrib['fill'] for e in circles]==['#ff0000','#0000ff','#0000ff','#ff0000','#0000ff']


def test_point_marker_shapes_and_line_colors_are_real_primitives(tmp_path):
    ann=ts.anno_points([0.,1.,2.],pch=[15,17,4],gp={'col':['red','blue','green']},axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]]),top_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'markers.svg';ht.save(path)
    root=ET.parse(path).getroot()
    assert any(e.tag.endswith('rect') and e.attrib.get('fill')=='#ff0000' for e in root.iter())
    assert any(e.tag.endswith('polygon') and e.attrib.get('fill')=='#0000ff' for e in root.iter())
    assert any(e.tag.endswith('line') and e.attrib.get('stroke')=='#008000' for e in root.iter())
    ht.save(tmp_path/'markers.png');ht.save(tmp_path/'markers.pdf')


def test_lines_use_recycled_series_colors_and_widths(tmp_path):
    ann=ts.anno_lines([[0.,1.],[1.,2.],[2.,3.]],gp={'col':['red','blue'],'lwd':[1,3]},axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]]),top_annotation=ann,dpi=96,z_score=False,
                  show_row_dend=False,show_column_dend=False)
    path=tmp_path/'lines.svg';ht.save(path)
    lines=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('polyline')]
    assert [e.attrib['stroke'] for e in lines]==['#ff0000','#0000ff']
    assert float(lines[1].attrib['stroke-width'])==pytest.approx(3*float(lines[0].attrib['stroke-width']))


def test_barplot_gp_fill_applies_to_stacks_and_rejects_unmapped_parameters(tmp_path):
    ann=ts.anno_barplot([[1.,2.],[2.,1.]],gp={'fill':['red','blue']},axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'bars.png';ht.save(path)
    from PIL import Image
    pixels=np.asarray(Image.open(path).convert('RGB'))
    assert np.any(np.all(pixels==[255,0,0],axis=2)) and np.any(np.all(pixels==[0,0,255],axis=2))
    with pytest.raises(TypeError,match='unknown'):ts.anno_points([1,2],gp={'unknown':True})


def test_r_annotation_visual_defaults_are_used_without_changing_data():
    points=ts.anno_points([0.,1.])
    assert points.axis and points.border
    assert points.extend==.05 and points.size_mm==2
    assert ts.anno_boxplot([[0.,1.],[1.,2.]]).axis
    assert ts.anno_histogram([[0.,1.],[1.,2.]]).axis
    assert ts.anno_density([[0.,1.],[1.,2.]]).axis


@pytest.mark.parametrize('kind',[0,1,2])
def test_histogram_boxplot_and_text_use_item_graphical_colors(tmp_path,kind):
    tracks=[ts.anno_histogram([[0.,1.,2.],[1.,2.,3.]],bins=2,gp={'fill':['#123456','#654321']},axis=False),
            ts.anno_boxplot([[0.,1.,2.],[1.,2.,3.]],gp={'fill':['#123456','#654321']},axis=False),
            ts.anno_text(['one','two'],gp={'col':['#123456','#654321']})]
    for i,track in [(kind,tracks[kind])]:
        ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=track,dpi=96,z_score=False)
        path=tmp_path/f'items-{i}.svg';ht.save(path)
        root=ET.parse(path).getroot()
        assert {'#123456','#654321'}<={e.attrib.get('fill') for e in root.iter()}


def test_item_graphical_vectors_follow_original_sample_ids_after_permutation(tmp_path):
    ann=ts.anno_points([0.,10.],gp={'col':['#123456','#654321']},pch=[15,16],axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['a','b']),column_order=[1,0],top_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'identity.svg';ht.save(path)
    root=ET.parse(path).getroot()
    circles=[e for e in root.iter() if e.tag.endswith('circle') and e.attrib.get('fill') in ('#123456','#654321')]
    assert len(circles)==1 and circles[0].attrib['fill']=='#654321'
    assert float(circles[0].attrib['cx'])<ht._last_layout['heatmap_x']+ht._last_layout['cell_w']


def test_joyplot_uses_explicit_outline_graphics(tmp_path):
    ann=ts.anno_joyplot([[0.,1.],[1.,2.]],gp={'fill':'green','col':'red','lwd':5},axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'outline.svg';ht.save(path)
    shapes=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('polygon')]
    assert shapes and all(e.attrib.get('stroke')=='#ff0000' and float(e.attrib.get('stroke-width',0))==5 for e in shapes)


def test_data_text_italic_face_and_font_size_fit_implicit_band(tmp_path):
    ann=ts.anno_text(['GENE_A','GENE_B'],gp={'fontsize':[12,30],'fontface':'italic'})
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'gene-labels.svg';ht.save(path)
    text=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text') and e.text in ('GENE_A','GENE_B')]
    assert len(text)==2 and all(e.attrib.get('font-style')=='italic' for e in text)
    assert ht._last_layout['top_h']>=30/72*96
