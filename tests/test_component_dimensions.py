import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def heat():
    return ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y']),row_cluster=False,col_cluster=False,z_score=False,dpi=96,width_mm=40)


@pytest.mark.parametrize('dpi',[96,150,300])
def test_physical_resize_preserves_prepared_matrix_order_and_exports(dpi,tmp_path):
    h=heat();h._compute_layout();before=h._matrix_sorted.copy()
    out=ts.re_size(h,width=50,height=25,unit='mm',dpi=dpi)
    assert ts.component_width(out)==pytest.approx(50)
    assert ts.component_height(out)==pytest.approx(25)
    assert ts.component_width(h)==pytest.approx(40)
    np.testing.assert_array_equal(out._matrix_sorted,before)
    for fmt in ('png','svg','pdf'):out.save(tmp_path/f'resized.{fmt}')
    size=ts.ht_size(out)
    assert Image.open(tmp_path/'resized.png').width==pytest.approx(size['width_mm']/25.4*dpi,abs=1)
    assert size['height_mm']>25 and size['width_mm']>50


def test_component_setters_change_only_requested_native_geometry(tmp_path):
    h=ts.Heatmap([[1.,2.],[3.,4.]],cluster_rows=True,row_split=1,cluster_columns=False,z_score=False,dpi=96,right_annotation=ts.rowAnnotation(G=['A','B']))
    ts.prepare(h);before=ts.row_order(h)
    out=ts.set_component_width(h,'row_dend',7,unit='mm')
    out=ts.set_component_width(out,'right_annotation:G',4,unit='mm')
    assert ts.component_width(out,'row_dend')==pytest.approx(7)
    assert ts.component_width(out,'right_annotation:G')==pytest.approx(4)
    np.testing.assert_array_equal(ts.row_order(out),before)
    with pytest.raises(ValueError):ts.set_component_width(h,'row_names',5)


def test_legend_dimensions_and_component_export_use_final_measured_box(tmp_path):
    h=heat();h._compute_layout()
    assert 'heatmap_legend' in ts.list_components(h)
    assert ts.component_width(h,'heatmap_legend')>0
    out=ts.draw_component(h,'heatmap_body',tmp_path/'body.svg')
    assert (tmp_path/'body.svg').exists()
    assert ts.get_component(h,'heatmap_body')['width_mm']==pytest.approx(40)
    assert 'legend' not in (tmp_path/'body.svg').read_text()


def test_list_physical_dimensions_and_named_components_mixed_dpi(tmp_path):
    a=ts.re_size(heat(),width=40,height=30,dpi=96)
    b=ts.re_size(ts.rename_heatmap(heat(),name='B'),width=20,height=10,dpi=192)
    h=ts.HeatmapList(a,b,gap_mm=3);h.save(tmp_path/'list.svg')
    assert ts.component_height(h,'B/heatmap_body')==pytest.approx(30)
    assert ts.component_width(h,'B/heatmap_body')==pytest.approx(20)
    assert ts.ht_size(h)['width_mm']>63
    assert ts.width(h,unit='pt')==pytest.approx(ts.ht_size(h)['width_mm']*72/25.4)


@pytest.mark.parametrize('size',[0,-1,np.nan,np.inf])
def test_invalid_resize_fails_without_mutating_input(size):
    h=heat()
    with pytest.raises(ValueError):ts.re_size(h,width=size)
    assert h.dpi==96


@pytest.mark.parametrize('component',['row_names','column_title','row_dend','heatmap_legend'])
def test_standalone_component_uses_native_export(component,tmp_path):
    h=ts.Heatmap([[1.,2.],[3.,4.]],cluster_rows=np.array([[0,1,2,2]]),col_cluster=False,z_score=False,dpi=96,column_title='Title')
    ts.draw_component(h,component,tmp_path/f'{component}.svg')
    ts.draw_component(h,component,tmp_path/f'{component}.pdf')
    assert (tmp_path/f'{component}.pdf').read_bytes().startswith(b'%PDF')
    assert '<image' not in (tmp_path/f'{component}.svg').read_text()


def test_intrinsic_text_axis_sizes_and_absolute_units():
    box=ts.textbox_grob(['short','longer'],word_wrap=True,max_width=20)
    assert ts.intrinsic_size(box,dpi=150)['width_mm']>0
    axis=ts.annotation_axis_grob(scale=(0,1),side='left')
    size=ts.intrinsic_size(axis,length_mm=30,dpi=150)
    assert size['height_mm']==pytest.approx(30) and size['width_mm']>0
    assert ts.is_abs_unit(2,'mm') and not ts.is_abs_unit(2,'npc')
    assert not ts.is_abs_unit(np.nan,'mm')


def test_component_coordinates_convert_to_parent_units():
    h=heat();box=ts.get_component(h)
    x,y=ts.component_position(h,'heatmap_body',.5,.25,unit='mm')
    assert x==pytest.approx(box['x_px']/96*25.4+20)
    assert y==pytest.approx(box['y_px']/96*25.4+box['height_mm']/4)


def test_list_layout_query_does_not_execute_drawing_callbacks():
    def callback(*args):raise RuntimeError('drawing callback executed')
    h=ts.Heatmap([[1.,2.]],layer_fun=callback,row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    size=ts.ht_size(h+h)
    assert size['width_mm']>360


def test_composed_budget_fails_before_drawing():
    def callback(*args):raise RuntimeError('drawing happened before budget')
    h=ts.Heatmap([[1.,2.]],layer_fun=callback,row_cluster=False,col_cluster=False,z_score=False,dpi=96,max_canvas_dimension=1000)
    with pytest.raises(ValueError,match='combined canvas'):ts.HeatmapList(h,h,h)._scene()


def test_saved_p05_native_packet_physical_sizes_and_shared_bodies():
    import json,xml.etree.ElementTree as ET
    from pathlib import Path
    base=Path(__file__).resolve().parents[1]/'validation/p05'
    cases=json.loads((base/'cases.json').read_text())
    assert len(cases)==9
    for case in cases:
        prefix=base/f"python-{case['case']}-{case['dpi']}"
        w=case['size']['width_mm'];h=case['size']['height_mm'];dpi=case['dpi']
        svg=ET.parse(str(prefix)+'.svg').getroot()
        assert float(svg.attrib['width'][:-2])==pytest.approx(w)
        assert float(svg.attrib['height'][:-2])==pytest.approx(h)
        assert Image.open(str(prefix)+'.png').size==tuple(round(v/25.4*dpi) for v in (w,h))
        import re
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',Path(str(prefix)+'.pdf').read_bytes())
        assert box
        assert float(box[1])==pytest.approx(w/25.4*72,abs=.02)
        assert float(box[2])==pytest.approx(h/25.4*72,abs=.02)
        bodies=list(case['components'].values())
        if case['case']=='horizontal':assert bodies[0]['height_mm']==pytest.approx(bodies[-1]['height_mm'])
        if case['case']=='vertical':assert bodies[0]['width_mm']==pytest.approx(bodies[-1]['width_mm'])


def test_resizing_list_with_annotation_preserves_shared_axis(tmp_path):
    ann=ts.rowAnnotation(G=['A','B'])
    h=ts.HeatmapList(heat(),ann)
    resized=ts.re_size(h,width=35,height=20)
    resized.save(tmp_path/'resized-list.svg')
    assert ts.component_height(resized,'0/heatmap_body')==pytest.approx(20)
    assert ts.component_height(resized,'1/heatmap_body')==pytest.approx(20)


@pytest.mark.parametrize('side',['right','top'])
def test_setting_one_simple_annotation_band_does_not_resize_sibling(side,tmp_path):
    ann=ts.SimpleAnnotation(df=pd.DataFrame({'A':['u','v'],'B':['s','t']},index=['a','b'] if side=='right' else ['x','y']),side=side)
    h=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y']),row_cluster=False,col_cluster=False,z_score=False,annotations=[ann],dpi=96)
    query=ts.component_width if side=='right' else ts.component_height
    setter=ts.set_component_width if side=='right' else ts.set_component_height
    assert query(h,f'{side}_annotation:B')==pytest.approx(5)
    out=setter(h,f'{side}_annotation:A',8)
    for i in range(2):
        out.save(tmp_path/f'band-{i}.svg')
        assert query(out,f'{side}_annotation:A')==pytest.approx(8)
        assert query(out,f'{side}_annotation:B')==pytest.approx(5)
    assert query(h,f'{side}_annotation:A')==pytest.approx(5)


def test_absent_title_has_zero_measured_extent():
    h=heat()
    assert ts.component_width(h,'row_title')==0
    assert ts.component_height(h,'column_title')==0
