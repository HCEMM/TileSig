"""Selected backed copies are independent, atomic, dtype preserving and budgeted."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
ad=pytest.importorskip('anndata')
import tilesig as ts


def fixture(tmp_path,storage='dense',metadata=True):
    x=np.arange(56,dtype=np.float64).reshape(8,7)+2**24+.125
    data=x if storage=='dense' else getattr(sparse,storage+'_matrix')(x)
    a=ad.AnnData(data,obs=pd.DataFrame({'group':pd.Categorical(list('AAAABBBB'))},index=[f'c{i}' for i in range(8)]),var=pd.DataFrame(index=[f'g{i}' for i in range(7)]))
    if metadata:
        a.layers['counts']=data.copy();a.raw=a.copy()
        a.obsm['embedding']=np.arange(24).reshape(8,3)
        a.varm['loading']=np.arange(14).reshape(7,2)
        a.obsp['links']=sparse.csr_matrix(np.eye(8));a.varp['links']=np.eye(7)
        a.uns['nested']={'values':np.array([1.,2.])}
    path=tmp_path/(storage+'.h5ad');a.write_h5ad(path)
    return path,a,x


def dense(x):return x.toarray() if sparse.issparse(x) else np.asarray(x)

@pytest.mark.parametrize('storage',['dense','csr','csc'])
@pytest.mark.parametrize('inplace',[False,True])
def test_backed_selection_copies_both_axes_and_all_metadata_independently(tmp_path,storage,inplace):
    path,a,x=fixture(tmp_path,storage);digest=hashlib.sha256(path.read_bytes()).hexdigest()
    ds=ts.H5Data(path,backed='r');old=ds.adata;view=ds.matrix_source()
    result=ds.subset(gene_subset=['g6','g1'],cell_subset=['c7','c0','c3'],inplace=inplace)
    sub=ds if inplace else result
    assert (result is None)==inplace
    assert not sub.adata.isbacked and not sub.adata.is_view
    assert sub.shape==(3,2) and list(sub.obs_names)==['c7','c0','c3'] and list(sub.gene_names)==['g6','g1']
    np.testing.assert_array_equal(dense(sub.adata.X),x[np.ix_([7,0,3],[6,1])])
    assert sub.adata.X.dtype==np.float64
    if storage!='dense':assert sub.adata.X.format==storage
    np.testing.assert_array_equal(dense(sub.adata.layers['counts']),x[np.ix_([7,0,3],[6,1])])
    np.testing.assert_array_equal(dense(sub.adata.raw.X),x[[7,0,3]])
    assert list(sub.adata.raw.var_names)==list(a.var_names)
    np.testing.assert_array_equal(sub.adata.obsm['embedding'],a.obsm['embedding'][[7,0,3]])
    np.testing.assert_array_equal(sub.adata.varm['loading'],a.varm['loading'][[6,1]])
    np.testing.assert_array_equal(dense(sub.adata.obsp['links']),np.eye(8)[np.ix_([7,0,3],[7,0,3])])
    np.testing.assert_array_equal(sub.adata.varp['links'],np.eye(7)[np.ix_([6,1],[6,1])])
    assert sub.obs('group').tolist()==['B','A','A']
    if inplace:
        assert not old.file.is_open
        with pytest.raises(ValueError,match='closed|replaced'):view.read([0],[0])
    else:
        assert old.file.is_open
        sub.adata.uns['nested']['values'][0]=99
        assert ds.adata.uns['nested']['values'][0]==1
        ds.close()
        np.testing.assert_array_equal(sub.expr_df.to_numpy(),x[np.ix_([7,0,3],[6,1])].astype(np.float32).T)
    sub.close();ds.close()
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest

@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_noninplace_never_copies_full_parent_or_calls_backed_to_memory(tmp_path,monkeypatch,storage):
    path,a,x=fixture(tmp_path,storage,False)
    with ts.H5Data(path,backed='r') as ds:
        def forbidden(*args,**kwargs):raise AssertionError('full backed copy/to_memory forbidden')
        monkeypatch.setattr(ad.AnnData,'copy',forbidden)
        monkeypatch.setattr(ad.AnnData,'to_memory',forbidden)
        if hasattr(ds.adata.X,'to_memory'):monkeypatch.setattr(type(ds.adata.X),'to_memory',forbidden)
        sub=ds.subset(genes=['g5','missing','g0'],cell_subset=['c6'],inplace=False)
        np.testing.assert_array_equal(dense(sub.adata.X),x[np.ix_([6],[5,0])])
        sub.close()

@pytest.mark.parametrize('inplace',[False,True])
def test_borrowed_file_stays_open_when_wrapper_is_closed_or_replaced(tmp_path,inplace):
    path,_,_=fixture(tmp_path)
    external=ad.read_h5ad(path,backed='r');ds=ts.H5Data(external)
    try:
        ds.subset(gene_subset=['g0'],cell_subset=['c0'],inplace=inplace)
        ds.close();assert external.file.is_open
    finally:external.file.close()


def test_failure_preserves_original_file_data_and_existing_source(tmp_path):
    path,a,x=fixture(tmp_path)
    with ts.H5Data(path,backed='r') as ds:
        original=ds.adata;source=ds.matrix_source()
        with pytest.raises(KeyError):ds.subset(gene_subset=['g0'],cell_subset=['absent'])
        assert ds.adata is original and original.file.is_open
        np.testing.assert_array_equal(source.read([0],[0]),x[:1,:1].astype(np.float32))
        with pytest.raises(MemoryError,match='subset|budget|materializ'):
            ds.subset(gene_subset=['g0'],cell_subset=['c0'],max_subset_bytes=1)
        assert ds.adata is original and original.file.is_open

@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_selected_reads_respect_block_budget_without_dense_sparse_conversion(tmp_path,monkeypatch,storage):
    import h5py
    x=np.ones((6,5000) if storage!='csc' else (5000,6),dtype=np.float64)
    a=ad.AnnData(x if storage=='dense' else getattr(sparse,storage+'_matrix')(x));path=tmp_path/'wide.h5ad';a.write_h5ad(path)
    with ts.H5Data(path,backed='r') as ds:
        original=h5py.Dataset.__getitem__;reads=[]
        def checked(dataset,key):
            result=original(dataset,key)
            if dataset.name.startswith('/X'):
                n=np.asarray(result).nbytes;reads.append(n);assert n<=256,'unbounded backing read'
            return result
        monkeypatch.setattr(h5py.Dataset,'__getitem__',checked)
        sub=ds.subset(cell_subset=[str(a.n_obs-1),'0'],gene_subset=[str(a.n_vars-1),'0'],inplace=False,block_bytes=256,max_subset_bytes=65536)
        assert sub.shape==(2,2);np.testing.assert_array_equal(dense(sub.adata.X),np.ones((2,2)))
        assert reads and max(reads)<=256
        sub.close()

@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_backed_gene_ranking_fallback_uses_original_values_and_seed(tmp_path,storage):
    path,a,x=fixture(tmp_path,storage,False)
    with ts.H5Data(path,backed='r') as ds:
        sub=ds.subset(n_genes=3,n_cells=3,random_seed=12,inplace=False)
        expected=ts.H5Data(a);expected.subset(n_genes=3,n_cells=3,random_seed=12)
        assert sub.gene_names.tolist()==expected.gene_names.tolist()
        assert sub.obs_names.tolist()==expected.obs_names.tolist()
        np.testing.assert_array_equal(dense(sub.adata.X),dense(expected.adata.X))
        sub.close()


def test_in_memory_selection_is_atomic_and_preserves_existing_precedence(tmp_path):
    _,a,x=fixture(tmp_path)
    ds=ts.H5Data(a)
    with pytest.raises(KeyError):ds.subset(genes=['g5'],cell_subset=['missing'])
    assert ds.adata is a and ds.shape==(8,7)
    out=ds.subset(genes=['g4','g0'],hv_genes=1,n_genes=1,gene_subset=['g2'],cell_subset=['c3'],n_cells=1,inplace=False)
    assert out.gene_names.tolist()==['g4','g0'] and out.obs_names.tolist()==['c3']
    np.testing.assert_array_equal(dense(out.adata.X),x[np.ix_([3],[4,0])])


def test_noop_keeps_backed_owner_and_empty_selection_is_valid(tmp_path):
    path,_,_=fixture(tmp_path,metadata=False)
    with ts.H5Data(path,backed='r') as ds:
        original=ds.adata
        assert ds.subset(n_cells=99) is None and ds.adata is original and original.file.is_open
        sub=ds.subset(cell_subset=[],inplace=False)
        assert sub.shape==(0,7) and not sub.adata.isbacked
        sub.close()

@pytest.mark.parametrize('storage',['csr','csc'])
def test_backed_uint64_ranking_does_not_round_counts_above_float64_precision(tmp_path,storage):
    x=np.array([[2**53+1,2**53]],dtype=np.uint64)
    a=ad.AnnData(getattr(sparse,storage+'_matrix')(x),var=pd.DataFrame(index=['a','b']));path=tmp_path/'uint.h5ad';a.write_h5ad(path)
    with ts.H5Data(path,backed='r') as ds:
        sub=ds.subset(n_genes=1,inplace=False)
        assert sub.gene_names.tolist()==['a']
        np.testing.assert_array_equal(dense(sub.adata.X),x[:,:1])
        sub.close()

@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_backed_view_and_nested_selection_preserve_physical_indices(tmp_path,storage):
    path,a,x=fixture(tmp_path,storage)
    parent=ad.read_h5ad(path,backed='r');view=parent[[7,1,4],[6,0,3]]
    wrapper=ts.H5Data(view)
    try:
        sub=wrapper.subset(gene_subset=['g3','g6'],cell_subset=['c4','c7'],inplace=False)
        np.testing.assert_array_equal(dense(sub.adata.X),x[np.ix_([4,7],[3,6])])
        np.testing.assert_array_equal(dense(sub.adata.raw.X),x[[4,7]])
        wrapper.close();assert parent.file.is_open
        sub.close()
    finally:parent.file.close()

@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_numeric_positional_selectors_retain_anndata_indexing_semantics(tmp_path,storage):
    path,_,x=fixture(tmp_path,storage,False)
    with ts.H5Data(path,backed='r') as ds:
        sub=ds.subset(cell_subset=[6,1],gene_subset=[5,0],inplace=False)
        np.testing.assert_array_equal(dense(sub.adata.X),x[np.ix_([6,1],[5,0])])
        sub.close()


def test_raw_payload_guard_rejects_before_reading_backed_values(tmp_path,monkeypatch):
    import h5py
    a=ad.AnnData(np.ones((3,500),dtype=np.float64));a.raw=a.copy();a=a[:,:2].copy()
    path=tmp_path/'raw.h5ad';a.write_h5ad(path)
    with ts.H5Data(path,backed='r') as ds:
        original=h5py.Dataset.__getitem__;data_reads=[]
        def checked(dataset,key):
            if dataset.name in ('/X','/raw/X'):data_reads.append(dataset.name)
            return original(dataset,key)
        monkeypatch.setattr(h5py.Dataset,'__getitem__',checked)
        with pytest.raises(MemoryError,match='subset|payload|budget'):
            ds.subset(cell_subset=['0','1','2'],gene_subset=['0'],max_subset_bytes=2048)
        assert not data_reads and ds.adata.file.is_open


def test_in_memory_close_borrows_data_and_explicit_budget_is_enforced(tmp_path):
    _,a,_=fixture(tmp_path)
    ds=ts.H5Data(a)
    with pytest.raises(MemoryError):ds.subset(gene_subset=['g0'],max_subset_bytes=1)
    assert ds.adata is a
    ds.close();assert a.shape==(8,7)

def test_backed_csc_float32_ranking_keeps_scipy_column_reduction(tmp_path):
    x=np.zeros((17,2),dtype=np.float32);x[0]=[1e8,100000008];x[1:,0]=1
    a=ad.AnnData(sparse.csc_matrix(x),var=pd.DataFrame(index=['a','b']));p=tmp_path/'rounding.h5ad';a.write_h5ad(p)
    assert np.asarray(a.X.sum(axis=0)).argmax()==0
    with ts.H5Data(p,backed='r') as ds:
        result=ds.subset(n_genes=1,inplace=False)
        assert result.gene_names.tolist()==['a']
        result.close()


def test_embedding_payload_is_preflighted_before_selected_array_allocation(tmp_path,monkeypatch):
    import tilesig.h5ad_subset as module
    _,a,_=fixture(tmp_path,metadata=False)
    class Guarded(np.ndarray):
        def __getitem__(self,key):raise AssertionError('embedding selection before budget preflight')
    a.obsm['wide']=np.zeros((8,1000),dtype=np.float64).view(Guarded)
    # Exercise the budgeted in-memory helper: the same loaded slots accompany
    # backed AnnData but writing drops ndarray subclass instrumentation.
    with pytest.raises(MemoryError,match='subset|payload'):
        module.copy_subset(a,np.array([0,1]),np.array([0]),max_bytes=2048,block_bytes=256)

@pytest.mark.parametrize('storage',['csr','csc'])
def test_backed_sparse_copy_never_densifies_and_keeps_duplicate_precision(tmp_path,monkeypatch,storage):
    x=sparse.csr_matrix((np.array([2**24,.125,.125,3.],dtype=np.float64),np.array([0,0,0,2]),np.array([0,4])),shape=(1,3))
    if storage=='csc':x=x.T.tocsc()
    a=ad.AnnData(x);path=tmp_path/'duplicates.h5ad';a.write_h5ad(path)
    with ts.H5Data(path,backed='r') as ds:
        with monkeypatch.context() as patch:
            def forbidden(*args,**kwargs):raise AssertionError('dense sparse conversion forbidden')
            patch.setattr(sparse.csr_matrix,'toarray',forbidden);patch.setattr(sparse.csc_matrix,'toarray',forbidden)
            sub=ds.subset(inplace=False,block_bytes=64)
        assert sub.adata.X.format==storage and sub.adata.X.dtype==x.dtype
        np.testing.assert_array_equal(sub.adata.X.toarray(),x.toarray())
        assert sub.adata.X.nnz==x.nnz
        sub.close()


def test_csc_exact_ranking_workspace_is_preflighted_before_data_reads(tmp_path,monkeypatch):
    import h5py
    from tilesig.h5ad_subset import gene_sums
    a=ad.AnnData(sparse.csc_matrix(np.ones((1000,2),dtype=np.float64)));path=tmp_path/'ranking.h5ad';a.write_h5ad(path)
    with ts.H5Data(path,backed='r') as ds:
        original=h5py.Dataset.__getitem__;reads=[]
        def checked(dataset,key):
            if dataset.name=='/X/data':reads.append(dataset.name)
            return original(dataset,key)
        monkeypatch.setattr(h5py.Dataset,'__getitem__',checked)
        with pytest.raises(MemoryError,match='ranking.*workspace'):gene_sums(ds.adata,max_bytes=2048,block_bytes=256)
        assert not reads


def test_convenience_reader_closes_owned_file_after_failed_selection(tmp_path,monkeypatch):
    path,_,_=fixture(tmp_path,metadata=False);opened=[]
    original=ad.read_h5ad
    def tracked(*args,**kwargs):
        result=original(*args,**kwargs);opened.append(result);return result
    monkeypatch.setattr(ad,'read_h5ad',tracked)
    with pytest.raises(ValueError):ts.read_h5ad(path,n_cells=-1,backed='r')
    assert len(opened)==1 and not opened[0].file.is_open


def test_injected_disk_read_failure_leaves_owner_and_old_sources_usable(tmp_path,monkeypatch):
    import h5py
    path,_,x=fixture(tmp_path,metadata=False)
    with ts.H5Data(path,backed='r') as ds:
        original_adata=ds.adata;view=ds.matrix_source()
        original=h5py.Dataset.__getitem__
        def fail(dataset,key):
            if dataset.name=='/X':raise OSError('injected read failure')
            return original(dataset,key)
        with monkeypatch.context() as patch:
            patch.setattr(h5py.Dataset,'__getitem__',fail)
            with pytest.raises(OSError,match='injected'):ds.subset(cell_subset=['c0'],gene_subset=['g0'])
        assert ds.adata is original_adata and original_adata.file.is_open
        np.testing.assert_array_equal(view.read([0],[0]),x[:1,:1].astype(np.float32))

def test_impossible_backed_copy_budget_is_rejected_before_expanding_axes(tmp_path,monkeypatch):
    import tilesig.h5ad_subset as module
    path,_,_=fixture(tmp_path,metadata=False)
    with ts.H5Data(path,backed='r') as ds:
        monkeypatch.setattr(module,'_positions',lambda *args:(_ for _ in ()).throw(AssertionError('axis allocated before minimal payload preflight')))
        with pytest.raises(MemoryError,match='subset|payload|budget'):ds.subset(inplace=False,max_subset_bytes=1)

@pytest.mark.parametrize('kwargs',[{'max_subset_bytes':0},{'max_subset_bytes':-1},{'max_subset_bytes':True},{'max_subset_bytes':1.5},{'max_subset_bytes':'100'},{'block_bytes':0},{'block_bytes':63},{'block_bytes':True},{'block_bytes':1.5},{'block_bytes':'256'}])
def test_invalid_copy_limits_fail_without_replacing_owner(tmp_path,kwargs):
    path,_,_=fixture(tmp_path,metadata=False)
    with ts.H5Data(path,backed='r') as ds:
        original=ds.adata
        with pytest.raises(ValueError,match='max_subset_bytes|block_bytes'):ds.subset(gene_subset=['g0'],**kwargs)
        assert ds.adata is original and original.file.is_open


def test_default_backed_budget_prevents_full_dense_read_before_allocation(tmp_path,monkeypatch):
    import h5py
    # Unallocated HDF5 dataset: large logical shape, tiny file, no benchmark IO.
    a=ad.AnnData(X=None,shape=(6000,6000));path=tmp_path/'logical-large.h5ad';a.write_h5ad(path)
    with h5py.File(path,'r+') as file:
        if 'X' in file:del file['X']
        x=file.create_dataset('X',shape=a.shape,dtype='float64',chunks=(1,6000),fillvalue=0)
        x.attrs['encoding-type']='array';x.attrs['encoding-version']='0.2.0'
    with ts.H5Data(path,backed='r') as ds:
        original=h5py.Dataset.__getitem__;reads=[]
        def checked(dataset,key):
            if dataset.name=='/X':reads.append(key)
            return original(dataset,key)
        monkeypatch.setattr(h5py.Dataset,'__getitem__',checked)
        with pytest.raises(MemoryError,match='max_subset_bytes'):ds.subset(inplace=False)
        assert not reads and ds.shape==(6000,6000) and ds.adata.file.is_open
        # The SAME large input permits a genuinely small two-axis copy.
        sub=ds.subset(cell_subset=['5999','0'],gene_subset=['5999','0'],inplace=False)
        np.testing.assert_array_equal(sub.adata.X,np.zeros((2,2)))
        sub.close()
