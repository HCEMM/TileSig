import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.name_layout import envelope


def data():return pd.DataFrame([[0.,1.],[2.,3.]],index=['Gene one','Gene two'],columns=['Sample one','Sample two'])
def heat(**kw):return ts.Heatmap(data(),row_cluster=False,col_cluster=False,z_score=False,dpi=96,width_mm=45,**kw)
def text_map(path):return {e.text:e.attrib for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}


def test_name_styles_follow_original_ids_through_order_subset_rename_and_composition(tmp_path):
    h=heat(row_order=[1,0],row_names_gp={'col':['red','blue'],'fontsize':[9,15],'fontface':['italic','bold']})
    h.save(tmp_path/'names.svg');t=text_map(tmp_path/'names.svg')
    assert t['Gene one']['fill']=='#ff0000' and t['Gene one']['font-style']=='italic'
    assert t['Gene two']['fill']=='#0000ff' and t['Gene two']['font-weight']=='bold'
    assert float(t['Gene one']['font-size'])==12 and float(t['Gene two']['font-size'])==20
    sub=ts.rename_heatmap(h[['Gene one'],:],rows=['Renamed'])
    sub.save(tmp_path/'sub.svg');assert text_map(tmp_path/'sub.svg')['Renamed']['fill']=='#ff0000'
    (h+heat()).save(tmp_path/'list.svg')
    assert text_map(tmp_path/'list.svg')['Gene two']['fill']=='#0000ff'
    ts.draw_component(h,'row_names',tmp_path/'component.svg')
    assert text_map(tmp_path/'component.svg')['Gene one']['font-style']=='italic'


def test_explicit_pixel_name_size_wins_over_gp_points(tmp_path):
    h=heat(row_fontsize=11,row_names_gp={'fontsize':20,'col':'green'})
    h.save(tmp_path/'override.svg');t=text_map(tmp_path/'override.svg')
    assert float(t['Gene one']['font-size'])==11 and t['Gene one']['fill']=='#008000'


@pytest.mark.parametrize('row_side,col_side',[('left','top'),('right','bottom')])
def test_title_side_rotation_and_gp_use_measured_styled_exports(tmp_path,row_side,col_side):
    h=heat(row_title='Rows',column_title='Columns',row_title_side=row_side,column_title_side=col_side,
        row_title_rot=0,column_title_rot=30,row_title_gp={'fontsize':16,'col':'red','fontface':'bold.italic'})
    h.save(tmp_path/'titles.svg');l=h._last_layout;t=text_map(tmp_path/'titles.svg')
    row=next(n for n in l['title_nodes'] if n['component']=='row_title')
    col=next(n for n in l['title_nodes'] if n['component']=='column_title')
    rbox=envelope(row,h._appearance.font_family);cbox=envelope(col,h._appearance.font_family)
    assert (rbox[0]>l['heatmap_x']+l['heatmap_w']) if row_side=='right' else (rbox[2]<l['heatmap_x'])
    assert (cbox[1]>l['heatmap_y']+l['heatmap_h']) if col_side=='bottom' else (cbox[3]<l['heatmap_y'])
    assert t['Rows']['fill']=='#ff0000' and t['Rows']['font-style']=='italic' and t['Rows']['font-weight']=='bold'
    assert row['size']==pytest.approx(16*96/72) and row['rotation']==0 and col['rotation']==-30
    for fmt in ('png','pdf'):h.save(tmp_path/('titles.'+fmt))
    ts.draw_component(h,'row_title',tmp_path/'title-only.svg')
    assert text_map(tmp_path/'title-only.svg')['Rows']['fill']=='#ff0000'


def test_name_maximum_length_and_centering_are_real_geometry():
    h=heat(row_names_max_width=8,column_names_max_height=10,row_names_centered=True)
    l=h._compute_layout();nodes=l['row_name_nodes']
    assert all(envelope(n,h._appearance.font_family)[2]-envelope(n,h._appearance.font_family)[0]<=8*96/25.4+1 for n in nodes)
    assert any(n['text'].endswith('…') for n in nodes)
    centers=[(envelope(n,h._appearance.font_family)[0]+envelope(n,h._appearance.font_family)[2])/2 for n in nodes]
    assert centers[0]==pytest.approx(centers[1],abs=.1)


def test_new_native_visual_config_roundtrips_and_unknown_gp_rejects(tmp_path):
    cfg=ts.HeatmapConfig(row_names_gp={'col':'red'},row_title_side='right',row_title_gp={'fontsize':14},
                         row_names_max_width_mm=12)
    cfg.to_yaml(tmp_path/'style.yaml');assert ts.HeatmapConfig.from_yaml(tmp_path/'style.yaml')==cfg
    with pytest.raises(TypeError,match='unsupported.*gp'):
        heat(row_names_gp={'imaginary':1})._compute_layout()


def test_shared_outer_title_keeps_reference_style_with_standalone_annotation(tmp_path):
    h=heat(row_title='Shared title',row_title_side='right',row_title_gp={'col':'red','fontsize':15})
    group=ts.HeatmapList(ts.rowAnnotation(G=['A','B']),h,heat())
    group.save(tmp_path/'shared-title.svg')
    t=text_map(tmp_path/'shared-title.svg')['Shared title']
    assert t['fill']=='#ff0000' and float(t['font-size'])==20
    title=ts.get_component(group,'2/row_title')
    bodies=[ts.get_component(group,f'{i}/heatmap_body') for i in range(3)]
    assert title['x_px']>=max(b['x_px']+b['width_px'] for b in bodies)


def test_source_name_style_vectors_bind_before_both_axis_permutations():
    frame=pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y'])
    h=ts.SourceHeatmap(ts.as_matrix_source(frame),row_order=[1,0],column_order=[1,0],
        row_cluster=False,col_cluster=False,z_score=False,dpi=96,
        row_names_gp={'col':['red','blue']},column_names_gp={'col':['green','purple']})
    layout=h._compute_layout()
    assert {n['text']:n['color'] for n in layout['row_name_nodes']}=={'a':'#ff0000','b':'#0000ff'}
    assert {n['text']:n['color'] for n in layout['column_name_nodes']}=={'x':'#008000','y':'#800080'}
    assert h.memory_report['path']=='bounded source'


def test_name_styles_bind_native_label_column_before_filtering():
    frame=pd.DataFrame({'values':['a','b','c'],'x':[1.,2.,3.],'y':[4.,5.,6.]})
    h=ts.ClusterMapPlotter(frame,df_filter=['b','c'],row_cluster=False,col_cluster=False,z_score=False,
        row_names_gp={'col':['red','green','blue']},dpi=96)
    layout=h._compute_layout()
    assert {n['text']:n['color'] for n in layout['row_name_nodes']}=={'b':'#008000','c':'#0000ff'}
