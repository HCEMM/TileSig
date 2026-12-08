"""Consumer-visible UpSet callback/query/name controls for Chapter 8."""
import xml.etree.ElementTree as ET
import pytest
import tilesig as ts


def matrix():
    return ts.make_comb_mat({'Sensor check':['T1','T2'],'Seal check':['T2','T3']})


@pytest.mark.parametrize('set_on_rows',[True,False])
def test_upset_preserves_user_overlay_after_membership_marks(set_on_rows):
    def overlay(j,i,sink,layout):
        sink.write('<text x="4" y="18" font-size="12">AFTER DOTS</text>')
    plot=ts.UpSet(matrix(),set_on_rows=set_on_rows,layer_fun=overlay,dpi=96)
    svg=ts.draw(plot)
    assert 'AFTER DOTS' in svg
    assert svg.index('AFTER DOTS')>svg.rindex('<circle ')


@pytest.mark.parametrize('exact,expected',[(False,('11','10')),(True,('10',))])
def test_query_accepts_one_complete_set_name(exact,expected):
    plot=ts.UpSet(matrix(),queries=[{'sets':'Sensor check','exact':exact,'color':'red'}])
    assert plot.upset_queries[0]['combinations']==expected
    assert all(plot.upset_colors[code]=='#ff0000' for code in expected)


@pytest.mark.parametrize('helper,side',[(ts.upset_top_annotation,'left'),(ts.upset_right_annotation,'top'),(ts.upset_left_annotation,'bottom')])
def test_upset_helper_reserves_requested_annotation_name_side(helper,side):
    annotation=helper(matrix(),annotation_name_side=side,annotation_name_gp={'fontsize':11},annotation_name_offset=3)
    plot=ts.UpSet(matrix(),**{annotation[0].side+'_annotation':annotation},dpi=96)
    svg=ts.draw(plot)
    assert ET.fromstring(svg).tag.endswith('svg')
    assert annotation[0]._annotation_name_side==side


@pytest.mark.parametrize('helper',[ts.upset_top_annotation,ts.upset_right_annotation,ts.upset_left_annotation])
def test_upset_helper_exports_custom_measure_name(helper,tmp_path):
    annotation=helper(matrix(),label='Measured minutes')
    path=tmp_path/'label.svg';annotation.save(path,dpi=96)
    texts=[node.text for node in ET.parse(path).iter() if node.tag.endswith('text')]
    assert 'Measured minutes' in texts
    assert 'Intersection size' not in texts and 'Set size' not in texts


@pytest.mark.parametrize('helper,label',[(ts.upset_top_annotation,'Intersection size'),(ts.upset_right_annotation,'Set size'),(ts.upset_left_annotation,'Set size')])
@pytest.mark.parametrize('mapped',[False,True])
def test_upset_helper_exports_explicit_colors_without_implicit_fill_conflict(helper,label,mapped,tmp_path):
    import base64,cv2
    import numpy as np
    annotation=helper(matrix(),colors={label:'red'} if mapped else 'red')
    path=tmp_path/'red.svg';annotation.save(path,dpi=96)
    images=[node for node in ET.parse(path).iter() if node.tag.endswith('image')]
    red_pixels=0
    for node in images:
        data=node.get('href') or node.get('{http://www.w3.org/1999/xlink}href')
        pixels=cv2.imdecode(np.frombuffer(base64.b64decode(data.split(',')[1]),np.uint8),cv2.IMREAD_COLOR)
        red_pixels+=int(((pixels[:,:,2]>200)&(pixels[:,:,1]<50)&(pixels[:,:,0]<50)).sum())
    assert red_pixels>20


@pytest.mark.parametrize('helper',[ts.upset_top_annotation,ts.upset_right_annotation,ts.upset_left_annotation])
def test_upset_helper_retains_black_default_and_rejects_explicit_fill_conflicts(helper,tmp_path):
    annotation=helper(matrix())
    from matplotlib.colors import to_hex
    assert {to_hex(value) for value in annotation[0].colors.values()}=={'#000000'}
    with pytest.raises(ValueError,match='either colors or gp fill'):
        helper(matrix(),colors='red',gp={'fill':'blue'})
