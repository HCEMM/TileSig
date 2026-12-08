import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def frame():return pd.DataFrame([[1.25,2.5],[3.75,4.]],index=['a','b'],columns=['x','y'])
def text_nodes(path):return [n for n in ET.parse(path).getroot().iter() if n.tag.endswith('text')]


def test_pheatmap_numbers_use_display_values_and_preserve_existing_layer_callback(tmp_path):
    calls=[]
    h=ts.pheatmap(frame(),scale='none',cluster_rows=False,cluster_cols=False,
        display_numbers=True,number_format='%.1f',number_color='red',fontsize_number=9,
        layer_fun=lambda j,i,s,l:calls.append(len(i)),dpi=96)
    h.save(tmp_path/'numbers.svg');nodes=text_nodes(tmp_path/'numbers.svg')
    found=[n for n in nodes if n.attrib.get('fill')=='#ff0000']
    assert {n.text for n in found}=={'1.2','2.5','3.8','4.0'} and calls==[4]
    assert all(float(n.attrib['font-size'])==12 for n in found)
    z=ts.pheatmap(frame(),scale='row',display_numbers=True,number_format='%.2f',dpi=96)
    z.save(tmp_path/'z.svg')
    expected={format(v,'.2f') for v in z._matrix_sorted.ravel()}
    assert expected<={n.text for n in text_nodes(tmp_path/'z.svg')}


def test_custom_cell_labels_remain_bound_to_ids_after_order_subset_and_rename(tmp_path):
    labels=pd.DataFrame([['AX','AY'],['BX','BY']],index=['a','b'],columns=['x','y'])
    h=ts.pheatmap(frame(),scale='none',display_numbers=labels,row_order=[1,0],column_order=[1,0],dpi=96)
    sub=ts.rename_heatmap(h[['a'],['y']],rows=['A'],columns=['Y'])
    sub.save(tmp_path/'custom.svg')
    actual={n.text for n in text_nodes(tmp_path/'custom.svg')}
    assert 'AY' in actual and not {'AX','BX','BY'}&actual
    h.save(tmp_path/'all.svg');t={n.text:n.attrib for n in text_nodes(tmp_path/'all.svg')}
    assert float(t['BY']['y'])<float(t['AY']['y']) and float(t['BY']['x'])<float(t['BX']['x'])


def test_pheatmap_common_font_legend_tree_and_gap_controls_have_effect(tmp_path):
    h=ts.pheatmap(frame(),scale='none',cluster_rows=False,cluster_cols=False,gaps_row=[1],
        fontsize=10,fontsize_row=14,angle_col='45',legend_breaks=[1,4],legend_labels=['low','high'],
        border_color='white',treeheight_row=7,dpi=96,vmin=0,vmax=5)
    h.save(tmp_path/'translated.svg');nodes=text_nodes(tmp_path/'translated.svg')
    assert {'low','high'}<={n.text for n in nodes} and list(h.row_breaks)==[1]
    a=next(n for n in nodes if n.text=='a');assert float(a.attrib['font-size'])==pytest.approx(14*96/72)
    x=next(n for n in nodes if n.text=='x');assert x.attrib['transform'].startswith('rotate(-45')
    assert not h._last_layout['title_nodes']


def test_number_preflight_rejects_excessive_labels_and_bad_shape_before_callbacks(tmp_path):
    with pytest.raises(ValueError,match='label.*budget|maximum'):
        ts.pheatmap(np.ones((101,100)),display_numbers=True,max_number_labels=10000)
    with pytest.raises(ValueError,match='shape|dimension'):
        ts.pheatmap(frame(),display_numbers=[['x']])
    with pytest.raises((TypeError,ValueError),match='format'):
        ts.pheatmap(frame(),display_numbers=True,number_format='%q')


def test_number_labels_in_standalone_body_exports_keep_native_font_and_callback(tmp_path):
    calls=[]
    h=ts.pheatmap(frame(),scale='none',cluster_rows=False,cluster_cols=False,
        display_numbers=True,number_format='%.1f',fontfamily='DejaVu Sans',
        layer_fun=lambda j,i,s,l:calls.append(len(i)),dpi=96)
    for fmt in ('svg','png','pdf'):
        ts.draw_component(h,'heatmap_body',tmp_path/('body.'+fmt))
    assert calls==[4,4,4]
    nodes=text_nodes(tmp_path/'body.svg')
    assert {'1.2','2.5','3.8','4.0'}<={n.text for n in nodes}
    assert ET.parse(tmp_path/'body.svg').getroot().attrib['font-family']=='DejaVu Sans'
