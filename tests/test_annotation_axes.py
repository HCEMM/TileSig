import io
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def text_nodes(root):return [e for e in root.iter() if e.tag.endswith('text')]


def test_default_axis_parameters_are_upright_and_independent():
    assert hasattr(ts,'default_axis_param')
    col=ts.default_axis_param('column');row=ts.default_axis_param('row')
    assert col=={'at':None,'labels':None,'labels_rot':0,'gp':{'fontsize':8},'side':'left','facing':'outside','direction':'normal'}
    assert row['side']=='top' and row['labels_rot']==0
    col['gp']['fontsize']=100
    assert ts.default_axis_param('column')['gp']['fontsize']==8


@pytest.mark.parametrize('side',['left','right','top','bottom'])
def test_standalone_axis_real_native_exports(tmp_path,side):
    assert hasattr(ts,'annotation_axis_grob')
    axis=ts.annotation_axis_grob(at=[0,.5,1],labels=['low','közép őű','high'],scale=[0,1],side=side)
    for fmt in ('svg','png','pdf'):
        path=tmp_path/f'axis-{side}.{fmt}';axis.save(path,dpi=96)
        assert path.stat().st_size>100
    root=ET.parse(tmp_path/f'axis-{side}.svg').getroot()
    assert {e.text for e in text_nodes(root)}=={'low','közép őű','high'}


@pytest.mark.parametrize('side',['top','bottom','left','right'])
def test_annotation_ticks_follow_values_and_fit_canvas(tmp_path,side):
    ann=ts.anno_points([0.,5.,10.],ylim=[0,10],side=side,height=100,axis=True,
                      axis_param={'at':[0,10],'labels':['LOW','HIGH']})
    df=pd.DataFrame(np.arange(9).reshape(3,3))
    ht=ts.Heatmap(df,annotations=[ann],dpi=96,z_score=False,show_rownames=False,show_colnames=False)
    path=tmp_path/f'with-axis-{side}.svg';ht.save(path)
    root=ET.parse(path).getroot()
    texts={e.text:e for e in text_nodes(root)}
    assert {'LOW','HIGH'}<=set(texts)
    width,height=map(float,root.attrib['viewBox'].split()[2:])
    for label in ('LOW','HIGH'):
        e=texts[label];assert 0<float(e.attrib['x'])<width and 0<float(e.attrib['y'])<height
    coord='x' if side in ('left','right') else 'y'
    circles=[e for e in root.iter() if e.tag.endswith('circle')]
    displayed_items = (ts.row_order(ht) if side in ('left','right') else ts.column_order(ht)).tolist()
    for label, source_item in [('LOW', 0), ('HIGH', 2)]:
        mark = circles[displayed_items.index(source_item)]
        assert float(texts[label].attrib[coord]) == pytest.approx(float(mark.attrib['c'+coord]))


def test_reverse_axis_reverses_data_positions_together_with_ticks(tmp_path):
    paths=[]
    for direction in ('normal','reverse'):
        ann=ts.anno_points([0.,10.],ylim=[0,10],height=100,axis=True,axis_param={'at':[0,10],'labels':['LOW','HIGH'],'direction':direction})
        ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=ann,dpi=96,z_score=False)
        path=tmp_path/f'{direction}.svg';ht.save(path);paths.append(ET.parse(path).getroot())
    cy=[[float(e.attrib['cy']) for e in root.iter() if e.tag.endswith('circle')] for root in paths]
    assert cy[0][0]==pytest.approx(cy[1][1]) and cy[0][1]==pytest.approx(cy[1][0])


def test_axis_invalid_parameters_fail_explicitly():
    with pytest.raises(ValueError,match='side'):ts.anno_points([0,1],axis_param={'side':'bottom'})
    with pytest.raises(ValueError,match='labels'):ts.annotation_axis_grob(at=[0,1],labels=['only'],scale=[0,1])
    with pytest.raises(TypeError,match='unknown'):ts.anno_points([0,1],axis_param={'unknown':True})


@pytest.mark.parametrize('row',[False,True])
def test_barplot_factory_axis_ticks_and_reverse_match_pixels(tmp_path,row):
    ann=ts.anno_barplot([0.,10.],which='row' if row else 'column',ylim=[0,10],colors='red',
                        axis=True,axis_param={'at':[0,10],'labels':['ZERO','TEN'],'direction':'reverse'})
    ht=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]]),annotations=[ann],dpi=96,z_score=False,show_rownames=False,show_colnames=False)
    path=tmp_path/f'bars-{row}.svg';ht.save(path)
    root=ET.parse(path).getroot()
    assert {'ZERO','TEN'}<={e.text for e in text_nodes(root)}
    assert ann.side==('left' if row else 'top')


def test_bar_annotation_name_and_axis_labels_have_separate_space(tmp_path):
    ha=ts.rowAnnotation(Counts=ts.anno_barplot([2.,4.],which='row',axis_param={'at':[0,4],'labels':['LOW','HIGH']}),
                        annotation_name_gp={'fontsize':12,'col':'red'})
    path=tmp_path/'names.svg';ha.save(path,dpi=96)
    root=ET.parse(path).getroot();texts={e.text:e for e in text_nodes(root)}
    assert {'Counts','LOW','HIGH'}<=set(texts)
    assert texts['Counts'].attrib['fill']=='#ff0000'
    assert float(texts['Counts'].attrib['font-size'])==pytest.approx(16)
    assert float(texts['Counts'].attrib['y'])<min(float(texts[t].attrib['y']) for t in ('LOW','HIGH'))


def test_annotation_name_can_be_hidden_for_bars(tmp_path):
    ha=ts.HeatmapAnnotation(Counts=ts.anno_barplot([1.,2.]),show_annotation_name=False)
    path=tmp_path/'hidden.svg';ha.save(path,dpi=96)
    assert 'Counts' not in {e.text for e in text_nodes(ET.parse(path).getroot())}


def test_rotated_long_annotation_name_full_bounds_fit_canvas(tmp_path):
    from tilesig.style import text_width
    label='ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJKLMNOPQRSTUV'
    ann=ts.HeatmapAnnotation(df=pd.DataFrame({label:['A','B']}),annotation_name_rot=-90,show_legend=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=ann,dpi=96,z_score=False,show_rownames=False,show_colnames=False)
    path=tmp_path/'long-rotated.svg';ht.save(path)
    root=ET.parse(path).getroot()
    text=next(e for e in text_nodes(root) if e.text==label)
    extent=text_width(label,float(text.attrib['font-size']))
    assert float(text.attrib['y'])-extent>=0


def test_axis_label_rotation_uses_r_counterclockwise_degrees(tmp_path):
    axis=ts.annotation_axis_grob(at=[0,1],labels=['low','high'],labels_rot=90,side='bottom',scale=[0,1])
    path=tmp_path/'rotation.svg';axis.save(path,dpi=96)
    labels=text_nodes(ET.parse(path).getroot())
    assert all(e.attrib.get('transform','').startswith('rotate(-90') for e in labels)


def test_annotation_name_italic_face_is_retained_in_composed_exports(tmp_path):
    ha=ts.HeatmapAnnotation(Group=['A','B'],annotation_name_gp={'fontface':'italic'})
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),top_annotation=ha,z_score=False,dpi=96)
    path=tmp_path/'italic-name.svg';(ht+ht).save(path)
    text=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text') and e.text=='Group' and e.attrib.get('font-weight')!='bold']
    assert len(text)==2 and all(e.attrib.get('font-style')=='italic' for e in text)
