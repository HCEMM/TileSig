import pandas as pd
import numpy as np
import tilesig as ts


def test_upset_count_annotation_helpers_follow_matrix_orientation():
    m=ts.make_comb_mat({'A':list('abcd'),'B':list('bce'),'C':['f']})
    for oriented in (m,m.T):
        top=ts.upset_top_annotation(oriented,gp={'fill':'#123456'},show_annotation_name=False)
        right=ts.upset_right_annotation(oriented)
        left=ts.upset_left_annotation(oriented)
        expected_top=ts.comb_size(m) if oriented.set_on_rows else ts.set_size(m)
        expected_side=ts.set_size(m) if oriented.set_on_rows else ts.comb_size(m)
        np.testing.assert_allclose(top[0].df.iloc[:,0],expected_top)
        np.testing.assert_allclose(right[0].df.iloc[:,0],expected_side)
        assert list(top[0].df.index)==list(expected_top.index)
        assert top[0]._show_annotation_name is False
        assert left[0].axis_param['direction']=='reverse' and left[0].side=='left'
        assert right[0].side=='right'


def test_custom_upset_annotations_replace_defaults_and_export_both_orientations(tmp_path):
    m=ts.make_comb_mat({'A':list('abcd'),'B':list('bce'),'C':['f']},mode='union')
    for set_rows in (True,False):
        oriented=m if set_rows else m.T
        top=ts.upset_top_annotation(oriented,height_mm=15,gp={'fill':'#4477aa'})
        left=ts.upset_left_annotation(oriented,width_mm=15)
        ht=ts.UpSet(oriented,set_on_rows=set_rows,top_annotation=top,right_annotation=None,left_annotation=left,dpi=96)
        assert len(ht.top_annotations)==1 and len(ht.left_annotations)==1 and not ht.right_annotations
        if set_rows:assert ht.df.shape==m.shape
        else:assert ht.df.shape==m.T.shape
        for fmt in ('png','svg','pdf'):ht.save(tmp_path/f'custom-{set_rows}.{fmt}')
        assert 'Union size' in [a.label for a in ht.top_annotations+ht.left_annotations]


def test_left_upset_bars_have_r_reverse_axis_and_grow_toward_left(tmp_path):
    import base64,cv2
    import xml.etree.ElementTree as ET
    m=ts.make_comb_mat({'A':list('abcd'),'B':list('bc')})
    ann=ts.upset_left_annotation(m,gp={'fill':'red'},axis_param={'at':[0,4],'labels':['ZERO','MAX']})
    path=tmp_path/'left.svg';ann.save(path,dpi=96)
    root=ET.parse(path).getroot();texts={e.text:e for e in root.iter() if e.tag.endswith('text')}
    assert float(texts['ZERO'].attrib['x'])>float(texts['MAX'].attrib['x'])
    raster=next(e for e in root.iter() if e.tag.endswith('image'))
    source=raster.attrib.get('href') or raster.attrib['{http://www.w3.org/1999/xlink}href']
    array=cv2.imdecode(np.frombuffer(base64.b64decode(source.split(',')[1]),np.uint8),cv2.IMREAD_COLOR)
    row=array[int(array.shape[0]*.75)]
    red=(row[:,2]>200)&(row[:,1]<50)
    assert not red[0] and red[-1]
