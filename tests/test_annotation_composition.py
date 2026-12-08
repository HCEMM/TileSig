import numpy as np
import pandas as pd
import pytest
import tilesig as ts


@pytest.mark.parametrize('row',[False,True])
def test_standalone_annotations_export_without_dummy_heatmap(tmp_path,row):
    ha=ts.rowAnnotation(Group=['A','B']) if row else ts.columnAnnotation(Group=['A','B'])
    for fmt in ('svg','png','pdf'):
        path=tmp_path/f'annotation-{row}.{fmt}'
        ha.save(path,dpi=96)
        assert path.stat().st_size>100
    svg=ts.draw(ha)
    assert '<svg' in svg
    assert 'matrix' not in svg


@pytest.mark.parametrize('before',[False,True])
def test_row_annotation_composition_binds_original_ids(monkeypatch,before):
    from tilesig import appearance
    seen=[]
    original=appearance.draw_body
    def capture(p,sink,layout):
        seen.append((p,dict(layout)))
        return original(p,sink,layout)
    monkeypatch.setattr(appearance,'draw_body',capture)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b']),row_order=[1,0],z_score=False,dpi=96)
    ha=ts.rowAnnotation(Group=['A','B'])
    combined=ha+ht if before else ht+ha
    combined._scene()
    ann=next(p for p,l in seen if getattr(p,'_annotation_only',False))
    assert list(ann.row_names)==['b','a']
    assert list(ann.all_annotations[0].df.iloc[:,0])==['B','A']
    assert seen[0][1]['heatmap_h']==pytest.approx(seen[1][1]['heatmap_h'])
    assert list(ha[0].df.iloc[:,0])==['A','B']


def test_column_annotation_composes_vertically():
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['x','y']),dpi=96,z_score=False)
    ha=ts.columnAnnotation(Group=['A','B'])
    assert (ha | ht)._scene()[1]>0
    with pytest.raises(ValueError,match='orientation'):(ht+ha)._scene()


def test_row_track_names_fit_canvas_and_do_not_overlap(tmp_path):
    import xml.etree.ElementTree as ET
    ha=ts.rowAnnotation(LongDistribution=ts.anno_boxplot([[0.,1.,2.],[1.,2.,3.]],which='row'),Mean=ts.anno_points([1.,2.],which='row'))
    path=tmp_path/'track-names.svg';ha.save(path,dpi=96)
    root=ET.parse(path).getroot()
    names=[e for e in root.iter() if e.tag.endswith('text') and e.text in ('LongDistribution','Mean')]
    assert len(names)==2
    for e in names:
        assert float(e.attrib['x'])>0 and float(e.attrib['y'])>0
        assert not e.attrib.get('transform')
        assert e.attrib['text-anchor']=='middle'
