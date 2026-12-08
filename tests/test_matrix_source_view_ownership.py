"""View depth must not multiply owned block copies or relax read budgets."""
import inspect
import numpy as np
import pytest
from scipy import sparse
import tilesig as ts
from tilesig import matrix_source

@pytest.mark.parametrize('kind',['dense','csr','csc'])
def test_nested_views_transfer_one_owned_block_without_depth_scaled_copying(monkeypatch,kind):
    data=np.arange(120,dtype=np.float32).reshape(10,12)
    source=ts.as_matrix_source(data if kind=='dense' else getattr(sparse,kind+'_matrix')(data),block_bytes=4096)
    view=source.subset([8,2,6],[10,0,5]).subset([2,0],[2,0]).subset()
    original=np.array;copies=[]
    def tracked(*args,**kwargs):
        out=original(*args,**kwargs)
        if inspect.currentframe().f_back.f_code.co_name=='read' and out.ndim==2:copies.append(out.nbytes)
        return out
    monkeypatch.setattr(matrix_source.np,'array',tracked)
    first=view.read();assert len(copies)==1
    assert first.flags.owndata and first.flags.c_contiguous and first.flags.writeable
    np.testing.assert_array_equal(first,data[np.ix_([6,8],[5,10])])
    first[:]=-99;second=view.read()
    np.testing.assert_array_equal(second,data[np.ix_([6,8],[5,10])])
    assert not np.shares_memory(first,second) and not np.shares_memory(first,data)
    source.close()
    with pytest.raises(ValueError,match='closed'):view.read()


def test_custom_reader_cached_buffer_still_cannot_alias_public_reads():
    cached=np.ones((2,2),np.float32)
    source=ts.MatrixSource((2,2),lambda r,c:cached,block_bytes=128)
    a=source.subset().subset().read();a[:]=7
    np.testing.assert_array_equal(cached,np.ones((2,2)))
    np.testing.assert_array_equal(source.read(),np.ones((2,2)))


def test_nested_budget_preflight_occurs_before_reader():
    calls=[];source=ts.MatrixSource((10,10),lambda *args:calls.append(args),block_bytes=128)
    with pytest.raises(MemoryError,match='budget'):source.subset().subset().read()
    assert not calls


@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_backed_nested_views_keep_file_lifetime_and_private_blocks(tmp_path,storage):
    import anndata as ad
    data=np.arange(240,dtype=np.float32).reshape(20,12)
    values=data if storage=='dense' else getattr(sparse,storage+'_matrix')(data)
    a=ad.AnnData(values);path=tmp_path/(storage+'.h5ad');a.write_h5ad(path)
    ds=ts.H5Data(path,backed='r');source=ds.matrix_source(block_bytes=512)
    view=source.subset([9,2,7],[18,1,5]).subset([2,0],[1,2])
    block=view.read();expected=data.T[np.ix_([7,9],[1,5])]
    np.testing.assert_array_equal(block,expected);block[:]=-9
    np.testing.assert_array_equal(view.read(),expected)
    assert source.max_read_cells<=source.max_block_cells
    ds.close()
    with pytest.raises(ValueError,match='closed'):view.read()


@pytest.mark.parametrize('storage',['csr','csc'])
def test_sparse_nested_static_exports_never_densify_full_input(monkeypatch,tmp_path,storage):
    cls=getattr(sparse,storage+'_matrix')
    data=sparse.random(200,300,density=.01,format=storage,random_state=42,dtype=np.float32)
    original=cls.toarray;seen=[]
    def guarded(self,*args,**kwargs):
        assert self.shape!=data.shape,'whole input densification'
        assert self.shape[0]*self.shape[1]<=1024
        seen.append(self.shape);return original(self,*args,**kwargs)
    monkeypatch.setattr(cls,'toarray',guarded)
    source=ts.as_matrix_source(data,block_bytes=32768)
    view=source.subset().subset()
    p=ts.SourceHeatmap(view,row_cluster=False,col_cluster=False,z_score=False,dpi=96,
        width_mm=50,height_mm=35,show_rownames=False,show_colnames=False,
        workspace_bytes=4*1024**2)
    for fmt in ['png','pdf','svg']:p.save(tmp_path/(storage+'.'+fmt))
    assert seen and p.memory_report['path']=='bounded source'
    assert source.max_read_cells<=1024
    with pytest.raises(MemoryError,match='materialization|budget'):np.asarray(p._matrix_sorted)
