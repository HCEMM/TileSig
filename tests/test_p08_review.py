import numpy as np
import pandas as pd
import pytest
from scipy import sparse
import tilesig as ts

@pytest.mark.parametrize('storage',['csr','csc'])
def test_backed_sparse_storage_reads_are_chunked_not_only_output(tmp_path,monkeypatch,storage):
    import anndata as ad
    import h5py
    data=np.ones((20,1000) if storage=='csr' else (1000,20),dtype=np.float32)
    a=ad.AnnData(getattr(sparse,storage+'_matrix')(data));path=tmp_path/'x.h5ad';a.write_h5ad(path)
    ds=ts.H5Data(path,backed='r');m=ds.matrix_source(block_bytes=3200)
    original=h5py.Dataset.__getitem__;reads=[]
    def checked(self,key):
        out=original(self,key)
        if self.name.endswith(('/X/data','/X/indices')):
            reads.append(np.asarray(out).nbytes)
            assert np.asarray(out).nbytes<=m.block_bytes, 'hidden backed sparse intermediate exceeds block budget'
        return out
    monkeypatch.setattr(h5py.Dataset,'__getitem__',checked)
    actual=m.read([0],None) if storage=='csr' else m.read(None,[0])
    np.testing.assert_array_equal(actual,np.ones((1,20) if storage=='csr' else (20,1)))
    assert reads and max(reads)<=m.block_bytes
    ds.close()

@pytest.mark.parametrize('use_sparse',[False,True])
def test_reverse_display_occurs_after_original_float32_reductions(use_sparse):
    data=np.linspace(1e6,1e6+100,20000,dtype=np.float32).reshape(2,-1)
    opts=dict(row_cluster=False,col_cluster=False,reverse_columns=True,z_clip_percentile=0,use_sparse=use_sparse)
    dense=ts.ClusterMapPlotter(df=pd.DataFrame(data),**opts);dense._compute_clustering()
    source=ts.SourceHeatmap(ts.as_matrix_source(data),**opts);source._compute_clustering()
    np.testing.assert_allclose(source._matrix_sorted[:,:],dense._matrix_sorted,rtol=2e-4,atol=2e-5)
    assert source.col_names.tolist()==dense.col_names.tolist()
    assert source._source_columns.tolist()==list(range(9999,-1,-1))


def test_layer_callback_coordinate_memory_is_preflighted_before_reads(monkeypatch):
    m=ts.as_matrix_source(sparse.csr_matrix((1000,1000),dtype=np.float32),block_bytes=32768)
    monkeypatch.setattr(m,'read',lambda *a,**k:(_ for _ in ()).throw(AssertionError('read before callback memory preflight')))
    p=ts.SourceHeatmap(m,row_cluster=False,col_cluster=False,z_score=False,layer_fun=lambda *a:None,workspace_bytes=4*1024**2,max_clustering_bytes=1024)
    with pytest.raises(MemoryError,match='callback|layer_fun'):p._compute_clustering()


def test_small_layer_callback_keeps_original_full_grid_protocol(tmp_path):
    seen=[]
    def callback(j,i,*args):seen.append((j.tolist(),i.tolist()))
    p=ts.SourceHeatmap(ts.as_matrix_source(np.arange(6,dtype=np.float32).reshape(2,3)),row_cluster=False,col_cluster=False,z_score=False,layer_fun=callback,dpi=96)
    p.save(tmp_path/'x.svg')
    assert seen==[([0,1,2,0,1,2],[0,0,0,1,1,1])]
    assert p.memory_report['path']=='preflighted original dense engine'





def test_backed_io_report_counts_stored_dtype_bytes(tmp_path):
    import anndata as ad
    a=ad.AnnData(sparse.csr_matrix(np.ones((2,5),dtype=np.float64)));path=tmp_path/'double.h5ad';a.write_h5ad(path)
    ds=ts.H5Data(path,backed='r');m=ds.matrix_source(block_bytes=640)
    m.read([0],None)
    assert m.io_report['max_sparse_read_bytes']==m.io_report['max_sparse_chunk_entries']*(a.X.indices.dtype.itemsize+a.X.data.dtype.itemsize)
    ds.close()

@pytest.mark.parametrize('storage',['csr','csc'])
def test_backed_duplicate_accumulation_keeps_stored_precision_before_float32(tmp_path,storage):
    import anndata as ad
    x=sparse.csr_matrix((np.array([2**24,1,1,2],dtype=np.float64),np.array([0,0,0,1]),np.array([0,4])),shape=(1,2))
    if storage=='csc':x=x.T.tocsc()
    a=ad.AnnData(x);path=tmp_path/'duplicates.h5ad';a.write_h5ad(path)
    ds=ts.H5Data(path,backed='r');m=ds.matrix_source(block_bytes=512)
    np.testing.assert_array_equal(m.read(),x.toarray().astype(np.float32).T)
    ds.close()
