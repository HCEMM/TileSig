"""Explicit single-cell storage selection retains IDs and bounded reads."""
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
import tilesig as ts


def fixture_adata(storage='dense'):
    import anndata as ad
    cast = lambda x: x if storage == 'dense' else getattr(sparse, storage+'_matrix')(x)
    x = np.arange(12, dtype=np.float32).reshape(4, 3)
    a = ad.AnnData(cast(x), obs=pd.DataFrame(index=['c0','c1','c2','c3']),
                   var=pd.DataFrame({'symbol':['A','B','C']}, index=['g0','g1','g2']))
    a.layers['counts'] = cast(x+100)
    raw = np.arange(20, dtype=np.float32).reshape(4, 5)+200
    a.raw = ad.AnnData(cast(raw), obs=a.obs.copy(),
                      var=pd.DataFrame({'symbol':list('ABCDE')}, index=[f'r{i}' for i in range(5)]))
    return a, x, raw


@pytest.mark.parametrize('storage', ['dense','csr','csc'])
@pytest.mark.parametrize('backed', [False, True])
@pytest.mark.parametrize('matrix', ['X','layer','raw'])
def test_explicit_expression_storage_and_distinct_raw_axis(tmp_path, monkeypatch, storage, backed, matrix):
    a,x,raw = fixture_adata(storage)
    if backed:
        path=tmp_path/'input.h5ad';a.write_h5ad(path);ds=ts.H5Data(path,backed='r')
    else: ds=ts.H5Data(a)
    selected = ds.adata.raw.X if matrix == 'raw' else ds.adata.layers['counts'] if matrix == 'layer' else ds.adata.X
    if hasattr(selected, 'to_memory'):
        monkeypatch.setattr(type(selected), 'to_memory', lambda *a,**k: pytest.fail('whole backed load'))
    source=ds.matrix_source(matrix=matrix,layer='counts' if matrix=='layer' else None,
                            genes=['r4','r1'] if matrix=='raw' else ['g2','g0'],
                            cells=['c3','c1'],block_bytes=128)
    expected=raw if matrix=='raw' else x+100 if matrix=='layer' else x
    np.testing.assert_array_equal(source.read(),expected[np.ix_([3,1],[4,1] if matrix=='raw' else [2,0])].T)
    assert list(source.columns)==['c3','c1']
    assert list(source.index)==(['r4','r1'] if matrix=='raw' else ['g2','g0'])
    assert source.provenance['matrix']==matrix and source.max_read_cells<=4
    assert list(ds.var(matrix=matrix,layer='counts' if matrix=='layer' else None).index)==list(ds.adata.raw.var_names if matrix=='raw' else ds.adata.var_names)
    ds.close()
    with pytest.raises(ValueError,match='closed'):source.read([0],[0])


@pytest.mark.parametrize('kwargs', [dict(matrix='no'),dict(matrix='layer'),dict(layer='counts'),dict(matrix='raw',layer='counts')])
def test_ambiguous_or_invalid_selector_rejected(kwargs):
    a,_,_=fixture_adata()
    with pytest.raises(ValueError,match='matrix|layer'):ts.H5Data(a).matrix_source(**kwargs)


def test_missing_storage_ids_budget_and_replacement():
    a,_,_=fixture_adata();ds=ts.H5Data(a)
    with pytest.raises(KeyError):ds.matrix_source(matrix='layer',layer='absent')
    with pytest.raises((KeyError,ValueError),match='absent|unknown'):ds.matrix_source(genes=['absent'])
    source=ds.matrix_source(matrix='raw',block_bytes=128)
    with pytest.raises(MemoryError,match='block'):source.read()
    ds.subset(cell_subset=['c1','c2'])
    with pytest.raises(ValueError,match='replaced'):source.read([0],[0])
    ds=ts.H5Data(a);a.raw=None
    with pytest.raises(ValueError,match='raw'):ds.matrix_source(matrix='raw')


def test_replacing_selected_matrix_invalidates_dependent_source():
    a,_,_=fixture_adata();ds=ts.H5Data(a)
    source=ds.matrix_source(matrix='layer',layer='counts')
    a.layers['counts']=a.layers['counts'].copy()
    with pytest.raises(ValueError,match='replaced'):source.read([0],[0])


def test_raw_feature_annotation_and_no_x_metadata():
    a,_,_=fixture_adata();ds=ts.H5Data(a)
    annotation=ds.var_annotation('symbol',matrix='raw',side='left')
    assert list(annotation.df.index)==list(a.raw.var_names)
    a.X=None
    assert list(ds.var().index)==list(a.var_names)


def test_borrowed_backed_raw_owner_is_not_closed(tmp_path):
    import anndata as ad
    a,_,_=fixture_adata('csc');path=tmp_path/'a.h5ad';a.write_h5ad(path)
    borrowed=ad.read_h5ad(path,backed='r');ds=ts.H5Data(borrowed)
    source=ds.matrix_source(matrix='raw',block_bytes=64)
    ds.close()
    assert borrowed.file.is_open
    with pytest.raises(ValueError,match='closed'):source.read([0],[0])
    borrowed.file.close()
