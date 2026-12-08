import numpy as np
import pandas as pd
import pytest
from scipy import sparse
import tilesig as ts

@pytest.mark.parametrize('kind',['dense','frame','csr','csc'])
def test_source_block_and_permuted_subset(kind):
    values=np.arange(30,dtype=np.float32).reshape(5,6)
    source={'dense':values,'frame':pd.DataFrame(values,index=list('abcde'),columns=list('uvwxyz')),'csr':sparse.csr_matrix(values),'csc':sparse.csc_matrix(values)}[kind]
    m=ts.as_matrix_source(source,block_bytes=1024)
    np.testing.assert_array_equal(m.read([4,1,4],[5,0]),values[np.ix_([4,1,4],[5,0])])
    sub=m.subset([4,1],[5,0]);assert sub.shape==(2,2)
    np.testing.assert_array_equal(sub.read(),values[np.ix_([4,1],[5,0])])
    assert list(sub.index)==([ 'e','b'] if kind=='frame' else ['4','1'])
    with pytest.raises(ValueError,match='unique'):m.subset([0,0],[1])
    with pytest.raises(IndexError):m.read([5],[0])
    with pytest.raises(IndexError):m.read([True],[0])
    sub.close();assert not m.closed
    with pytest.raises(ValueError,match='closed'):sub.read()


def test_budget_checked_before_materialization(monkeypatch):
    data=sparse.csr_matrix(np.eye(30,dtype=np.float32))
    m=ts.as_matrix_source(data,block_bytes=128)
    def forbidden(*a,**k):raise AssertionError('whole matrix conversion')
    monkeypatch.setattr(data,'toarray',forbidden)
    with pytest.raises(MemoryError,match='block'):m.read()
    np.testing.assert_array_equal(m.read([0,1],[0,1]),np.eye(2))
    with pytest.raises(ValueError,match='block_bytes'):ts.as_matrix_source(data,block_bytes=0)

@pytest.mark.parametrize('backed',[False,True])
@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_h5_source_orientation_blocks_lifetime_and_no_to_memory(tmp_path,monkeypatch,backed,storage):
    import anndata as ad
    x=np.arange(42,dtype=np.float32).reshape(7,6)
    data=x if storage=='dense' else getattr(sparse,storage+'_matrix')(x)
    a=ad.AnnData(data);a.obs_names=[f'c{i}' for i in range(7)];a.var_names=[f'g{i}' for i in range(6)]
    path=tmp_path/'x.h5ad';a.write_h5ad(path)
    ds=ts.H5Data(path,backed='r') if backed else ts.H5Data(a)
    if hasattr(ds.adata.X,'to_memory'):
        monkeypatch.setattr(type(ds.adata.X),'to_memory',lambda *a,**k:(_ for _ in ()).throw(AssertionError('to_memory forbidden')))
    m=ds.matrix_source(block_bytes=512)
    assert m.shape==(6,7) and list(m.index)==list(a.var_names)
    np.testing.assert_array_equal(m.read([5,1],[6,0,2]),x.T[np.ix_([5,1],[6,0,2])])
    assert m.read([],[]).shape==(0,0)
    ds.close()
    with pytest.raises(ValueError,match='closed'):m.read([0],[0])


def test_source_rejects_duplicate_names_and_empty_dimensions():
    with pytest.raises(ValueError,match='unique'):ts.as_matrix_source(pd.DataFrame([[1],[2]],index=['x','x']))
    with pytest.raises(ValueError,match='nonempty'):ts.as_matrix_source(np.empty((0,3)))


def test_oversized_read_preflight_does_not_expand_axis_indices(monkeypatch):
    from tilesig import matrix_source
    m=ts.MatrixSource((10_000,10_000),lambda *a:None,block_bytes=128)
    monkeypatch.setattr(matrix_source,'positions',lambda *a:(_ for _ in ()).throw(AssertionError('axis allocation before preflight')))
    with pytest.raises(MemoryError,match='block'):m.read()


def test_nullable_dataframe_values_preserve_missingness_and_dense_result():
    frame=pd.DataFrame({'a':pd.Series([1,pd.NA,3],dtype='Int64'),'b':pd.Series([1.5,2.5,pd.NA],dtype='Float64')})
    m=ts.as_matrix_source(frame,block_bytes=256)
    block=m.read();assert np.isnan(block[1,0]) and np.isnan(block[2,1])
    dense=ts.ClusterMapPlotter(df=frame,row_cluster=False,col_cluster=False,z_score=False,use_sparse=False);dense._compute_clustering()
    plot=ts.SourceHeatmap(m,row_cluster=False,col_cluster=False,z_score=False,use_sparse=False);plot._compute_clustering()
    np.testing.assert_array_equal(plot._matrix_sorted[:,:],dense._matrix_sorted)
