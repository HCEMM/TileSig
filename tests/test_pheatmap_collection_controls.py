"""Wrapper adaptation of shared row/column annotation legend controls."""
import pandas as pd
import pytest
import tilesig as ts


def test_shared_legend_mapping_is_routed_to_each_annotation_axis(tmp_path):
    mat=pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y'])
    legend={'RowGroup':False,'ColGroup':True}
    h=ts.pheatmap(mat,annotation_row=pd.DataFrame({'RowGroup':['A','B']},index=mat.index),
        annotation_col=pd.DataFrame({'ColGroup':['X','Y']},index=mat.columns),
        annotation_legend=legend,scale='none',cluster_rows=False,cluster_cols=False,dpi=96)
    assert {t.label:t._show_legend for t in h.all_annotations}==legend
    for fmt in ['svg','png','pdf']:h.save(tmp_path/('legend.'+fmt))
    svg=(tmp_path/'legend.svg').read_text()
    assert svg.count('>RowGroup<')==1 and svg.count('>ColGroup<')==2
    assert legend=={'RowGroup':False,'ColGroup':True}


def test_unknown_legend_key_cannot_disappear_in_wrapper():
    with pytest.raises(ValueError,match='legend|unknown'):
        ts.pheatmap([[1.,2.]],annotation_col=pd.DataFrame({'Group':['A','B']}),annotation_legend={'typo':False})


def test_invalid_drop_levels_rejects_even_without_annotations():
    with pytest.raises(TypeError,match='drop_levels'):
        ts.pheatmap([[1.,2.]],drop_levels='no')


@pytest.mark.parametrize('legend',['no',1,[True,1],{'Any':None}])
def test_invalid_annotation_legend_type_rejects_without_annotation_data(legend):
    with pytest.raises((TypeError,ValueError),match='annotation_legend|boolean|legend'):
        ts.pheatmap([[1.,2.]],annotation_legend=legend)
