"""Real reference images are required: a second native call is not R evidence."""
import json
import numpy as np
import pandas as pd
import cv2
import pytest
import tilesig as ts


def data():return pd.DataFrame([[0.,1.],[4.,2.],[3.,6.]],index=list('abc'),columns=['X','Y'])


@pytest.mark.parametrize('function',['compare_heatmap','compare_heatmap2','compare_pheatmap'])
def test_comparison_composes_external_reference_and_checks_data(function,tmp_path):
    reference=tmp_path/'reference.png'
    cv2.imwrite(str(reference),np.full((80,100,3),(255,0,0),np.uint8))
    result=getattr(ts,function)(data(),reference=reference,
        reference_data={'source':'independent fixture','rows':['a','b','c'],'columns':['X','Y'],'values':data().to_numpy().tolist()},
        scale='none',**({'cluster_rows':False,'cluster_cols':False} if function=='compare_pheatmap' else {'Rowv':False,'Colv':False}),dpi=96,width=40,height=30)
    assert isinstance(result.heatmap,ts.Heatmap)
    assert result.report['rows_equal'] and result.report['columns_equal'] and result.report['values_equal']
    assert result.report['reference_source']=='independent fixture'
    assert result.report['full_R_parity'] is False
    for ext in ['png','svg','pdf']:result.save(tmp_path/f'comparison.{ext}')
    image=cv2.imread(str(tmp_path/'comparison.png'))
    assert np.any(np.all(image==[255,0,0],axis=2)) # external reference really appears
    assert (tmp_path/'comparison.pdf').read_bytes().startswith(b'%PDF')
    assert 'Independent reference' in (tmp_path/'comparison.svg').read_text()
    result.save_report(tmp_path/'report.json')
    assert json.loads((tmp_path/'report.json').read_text())['values_equal'] is True


def test_comparison_records_disagreement_instead_of_claiming_parity(tmp_path):
    ref=tmp_path/'other.png';cv2.imwrite(str(ref),np.zeros((10,10,3),np.uint8))
    result=ts.compare_pheatmap(data(),reference=ref,reference_data={'rows':['c','b','a'],'values':[[100,100]]*3},scale='none',cluster_rows=False,cluster_cols=False)
    assert result.report['rows_equal'] is False and result.report['values_equal'] is False
    assert result.report['columns_equal'] is None
    assert result.report['max_value_abs_error']==100


def test_comparison_requires_real_reference_and_rejects_unknown_controls(tmp_path):
    with pytest.raises(ValueError,match='reference'):ts.compare_heatmap(data())
    ref=tmp_path/'other.png';cv2.imwrite(str(ref),np.zeros((10,10,3),np.uint8))
    with pytest.raises(TypeError,match='unsupported'):ts.compare_heatmap(data(),reference=ref,trace='none')
    with pytest.raises(ValueError,match='decode'):ts.compare_pheatmap(data(),reference=tmp_path/'missing.png')


def test_comparison_reference_only_has_no_invented_numerical_evidence(tmp_path):
    ref=tmp_path/'other.png';cv2.imwrite(str(ref),np.zeros((10,10,3),np.uint8))
    result=ts.compare_heatmap2(data(),reference=ref,scale='none',Rowv=False,Colv=False)
    assert result.report['values_equal'] is None
    assert result.report['reference_source']=='user-supplied image; provenance not verified'
    assert getattr(ts,'compare_heatmap.2') is ts.compare_heatmap2
