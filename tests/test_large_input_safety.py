import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
import tilesig as ts

@pytest.mark.parametrize('use_sparse',[False,True,None])
@pytest.mark.parametrize('z_score',[False,True])
def test_block_path_matches_original_numerical_defaults(use_sparse,z_score):
    values=np.array([[0,0,1,4,2],[0,0,0,0,0],[2,3,np.nan,5,4],[np.nan]*5,[1,1,1,1,1]],dtype=np.float32)
    opts=dict(row_cluster=False,col_cluster=False,z_score=z_score,use_sparse=use_sparse,z_clip_percentile=10,random_state=4)
    dense=ts.ClusterMapPlotter(df=pd.DataFrame(values),**opts);dense._compute_clustering()
    source=ts.as_matrix_source(sparse.csr_matrix(values),block_bytes=256)
    plot=ts.SourceHeatmap(source,workspace_bytes=4*1024**2,**opts);plot._compute_clustering()
    np.testing.assert_allclose(np.asarray(plot._matrix_sorted),dense._matrix_sorted,rtol=2e-4,atol=2e-5)
    np.testing.assert_allclose(np.asarray(plot._matrix_raw_sorted),dense._matrix_raw_sorted)
    assert plot.row_names.tolist()==dense.row_names.tolist() and plot.col_names.tolist()==dense.col_names.tolist()
    assert plot.vmin==pytest.approx(dense.vmin,rel=2e-4,abs=2e-5)
    assert plot.vmax==pytest.approx(dense.vmax,rel=2e-4,abs=2e-5)


def test_source_order_filter_compression_and_source_lookup(tmp_path):
    values=np.arange(63,dtype=np.float32).reshape(7,9)
    opts=dict(row_cluster=False,col_cluster=False,z_score=True,use_sparse=False,z_clip_percentile=0,row_compression=2,col_compression=2,dpi=96,)
    dense=ts.Heatmap(pd.DataFrame(values),row_order=list(range(6,-1,-1)),column_order=list(range(8,-1,-1)),**opts)
    source=ts.as_matrix_source(values,block_bytes=512)
    plot=ts.SourceHeatmap(source,row_order=list(range(6,-1,-1)),column_order=list(range(8,-1,-1)),workspace_bytes=4*1024**2,**opts)
    dense._compute_clustering();plot._compute_clustering()
    np.testing.assert_allclose(np.asarray(plot._matrix_sorted),dense._matrix_sorted,atol=2e-5)
    assert plot.row_names.tolist()==dense.row_names.tolist() and plot.col_names.tolist()==dense.col_names.tolist()
    plot.save(tmp_path/'x.svg')
    assert len(plot.row_names)==plot._matrix_sorted.shape[0]
    assert plot._source_rows[0]==6 and plot._source_columns[0]==8
    assert plot._matrix_raw_sorted.shape==plot._matrix_sorted.shape


def test_large_clustering_request_fails_before_reading(monkeypatch):
    m=ts.as_matrix_source(sparse.csr_matrix((100_000,100_000),dtype=np.float32))
    monkeypatch.setattr(m,'read',lambda *a,**k:(_ for _ in ()).throw(AssertionError('read before preflight')))
    with pytest.raises(MemoryError,match='clustering|workspace'):ts.SourceHeatmap(m,max_clustering_bytes=1024)._compute_clustering()


def test_small_clustering_reuses_original_engine():
    values=np.random.default_rng(8).normal(size=(6,5)).astype(np.float32)
    opts=dict(random_state=8,use_gpu=False,use_sparse=False,z_clip_percentile=0,row_split=1,col_split=1)
    dense=ts.ClusterMapPlotter(df=pd.DataFrame(values),**opts);dense._compute_clustering()
    plot=ts.ClusterMapPlotter.from_source(ts.as_matrix_source(values,block_bytes=256),max_clustering_bytes=8*1024**2,**opts);plot._compute_clustering()
    np.testing.assert_allclose(plot._matrix_sorted,dense._matrix_sorted)
    assert plot.row_names.tolist()==dense.row_names.tolist()
    np.testing.assert_allclose(plot.row_linkage,dense.row_linkage)


def test_sparse_streaming_does_not_convert_whole_input_and_bounds_reads(monkeypatch,tmp_path):
    values=sparse.random(300,400,density=.01,random_state=3,format='csr',dtype=np.float32)
    original=sparse.csr_matrix.toarray;seen=[]
    def guarded(self,*a,**k):
        assert self.shape!=values.shape
        seen.append(self.shape[0]*self.shape[1]);return original(self,*a,**k)
    monkeypatch.setattr(sparse.csr_matrix,'toarray',guarded)
    m=ts.as_matrix_source(values,block_bytes=32*1024)
    plot=ts.SourceHeatmap(m,row_cluster=False,col_cluster=False,dpi=96,width_mm=60,show_rownames=False,show_colnames=False,workspace_bytes=4*1024**2)
    plot.save(tmp_path/'x.png')
    assert max(seen)<=1024 and plot.memory_report['max_read_cells']<=1024
    with pytest.raises(MemoryError,match='materializ|workspace'):np.asarray(plot._matrix_sorted)


def test_all_nan_source_empty_cleaning_fails_clearly():
    m=ts.as_matrix_source(np.full((3,4),np.nan,dtype=np.float32),block_bytes=256)
    with pytest.raises(ValueError,match='numeric|valid'):ts.SourceHeatmap(m,row_cluster=False,col_cluster=False)._compute_clustering()

@pytest.mark.parametrize('shape',[(8,8),(4,1),(1,5)])
@pytest.mark.parametrize('reverse',[False,True])
def test_reverse_compression_names_and_samples_agree(shape,reverse):
    values=np.random.default_rng(5).normal(size=shape).astype(np.float32)
    opts=dict(row_cluster=False,col_cluster=False,z_score=True,use_sparse=False,z_clip_percentile=0,row_compression=3,col_compression=3,reverse_columns=reverse)
    dense=ts.ClusterMapPlotter(df=pd.DataFrame(values),**opts);dense._compute_clustering()
    plot=ts.SourceHeatmap(ts.as_matrix_source(values,block_bytes=256),workspace_bytes=4*1024**2,**opts);plot._compute_clustering()
    np.testing.assert_allclose(plot._matrix_sorted,dense._matrix_sorted,atol=2e-5)
    assert plot.row_names.tolist()==dense.row_names.tolist() and plot.col_names.tolist()==dense.col_names.tolist()

@pytest.mark.parametrize('percent',[0,1,25,50])
def test_radix_percentiles_match_numpy_without_sampling(percent):
    values=np.random.default_rng(16).normal(size=(17,23)).astype(np.float32);values[values<-.8]=0
    opts=dict(row_cluster=False,col_cluster=False,z_score=True,use_sparse=False,z_clip_percentile=percent,symmetric=False)
    dense=ts.ClusterMapPlotter(df=pd.DataFrame(values),**opts);dense._compute_clustering()
    plot=ts.SourceHeatmap(ts.as_matrix_source(values,block_bytes=1024),workspace_bytes=4*1024**2,**opts);plot._compute_clustering()
    assert plot.vmin==pytest.approx(dense.vmin,rel=2e-4,abs=2e-5)
    assert plot.vmax==pytest.approx(dense.vmax,rel=2e-4,abs=2e-5)
    # Explicit small-array conversion stays within the advertised workspace.
    np.testing.assert_allclose(plot._matrix_sorted[:,:],dense._matrix_sorted,rtol=2e-4,atol=2e-5)


def test_configuration_clustering_budget_is_respected_before_reads(monkeypatch):
    source=ts.as_matrix_source(np.zeros((20,20),dtype=np.float32),block_bytes=256)
    monkeypatch.setattr(source,'read',lambda *a,**k:(_ for _ in ()).throw(AssertionError('read before config budget')))
    cfg=ts.HeatmapConfig(max_clustering_bytes=1)
    with pytest.raises(MemoryError,match='workspace|clustering'):ts.SourceHeatmap(source,config=cfg)._compute_clustering()


def test_simple_annotations_and_all_native_exports_preserve_input(tmp_path):
    values=pd.DataFrame(np.arange(30,dtype=np.float32).reshape(5,6),index=list('abcde'),columns=list('uvwxyz'))
    anno=ts.SimpleAnnotation(df=pd.DataFrame({'group':['a','a','b','b','c','c']},index=values.columns),side='top')
    before=anno.df.copy(deep=True)
    m=ts.as_matrix_source(values,block_bytes=256)
    plot=ts.SourceHeatmap(m,row_order=[4,3,2,1,0],column_order=[5,4,3,2,1,0],row_cluster=False,col_cluster=False,annotations=[anno],dpi=96,z_score=False)
    for ext in ('svg','png','pdf'):plot.save(tmp_path/f'x.{ext}');assert (tmp_path/f'x.{ext}').stat().st_size>100
    pd.testing.assert_frame_equal(anno.df,before)
    assert plot.col_names.tolist()==list('zyxwvu')
    m.close()
    with pytest.raises(ValueError,match='closed'):plot.save(tmp_path/'closed.svg')

@pytest.mark.parametrize('use_sparse',[False,True])
def test_full_row_fitting_block_preserves_legacy_float32_reductions(use_sparse):
    values=np.full((2,10_000),1_000_000,dtype=np.float32);values[0,::3]+=.125
    opts=dict(row_cluster=False,col_cluster=False,z_score=True,use_sparse=use_sparse,z_clip_percentile=0)
    dense=ts.ClusterMapPlotter(df=pd.DataFrame(values),**opts);dense._compute_clustering()
    plot=ts.SourceHeatmap(ts.as_matrix_source(values),**opts);plot._compute_clustering()
    np.testing.assert_allclose(plot._matrix_sorted[:,:],dense._matrix_sorted,rtol=2e-4,atol=2e-5)


def test_preflighted_dense_fallback_keeps_source_coordinates():
    values=np.random.default_rng(8).normal(size=(6,5)).astype(np.float32);values[1]=np.nan
    p=ts.SourceHeatmap(ts.as_matrix_source(values,block_bytes=256),random_state=4,row_split=1,col_split=1,use_gpu=False,z_clip_percentile=0,)
    p._compute_clustering()
    assert p._source_rows.tolist()==[int(x) for x in p.row_names]
    assert p._source_columns.tolist()==[int(x) for x in p.col_names]


def test_source_copy_operations_fail_explicitly_instead_of_claiming_independent_data():
    p=ts.SourceHeatmap(ts.as_matrix_source(np.ones((3,4),dtype=np.float32)),row_cluster=False,col_cluster=False)
    with pytest.raises(TypeError,match='source|Source'):ts.copy_all(p)


def test_source_explicit_height_and_output_budget():
    p=ts.SourceHeatmap(ts.as_matrix_source(np.ones((3,4),dtype=np.float32)),row_cluster=False,col_cluster=False,dpi=96,width_mm=70,height_mm=40)
    p._compute_layout();assert p._last_layout['heatmap_h']/96*25.4==pytest.approx(40)
    with pytest.raises(ValueError,match='height'):ts.SourceHeatmap(p.df,height_mm=-1)


def test_low_workspace_adapts_native_pixel_tiles_without_changing_values(tmp_path):
    data=np.arange(30,dtype=np.float32).reshape(5,6)
    p=ts.SourceHeatmap(ts.as_matrix_source(data,block_bytes=1024),row_cluster=False,col_cluster=False,workspace_bytes=4*1024**2,width_mm=80,height_mm=55,dpi=300,show_heatmap_legend=False)
    p.save(tmp_path/'x.png')
    rr=np.array([4,0,4,1]);cc=np.array([5,0,5])
    np.testing.assert_allclose(p._matrix_sorted[np.ix_(rr,cc)],p._matrix_sorted[:,:][np.ix_(rr,cc)])


def test_wide_zscore_requests_exact_legacy_row_budget_before_reads(monkeypatch):
    source=ts.as_matrix_source(np.ones((3,30),dtype=np.float32),block_bytes=256)
    monkeypatch.setattr(source,'read',lambda *a,**k:(_ for _ in ()).throw(AssertionError('read before exact-row preflight')))
    with pytest.raises(MemoryError,match='row|block_bytes'):ts.SourceHeatmap(source,row_cluster=False,col_cluster=False,z_score=True)._compute_clustering()


def test_raw_wide_rows_can_still_stream_across_column_blocks():
    data=np.arange(90,dtype=np.float32).reshape(3,30)
    source=ts.as_matrix_source(data,block_bytes=256)
    plot=ts.SourceHeatmap(source,row_cluster=False,col_cluster=False,z_score=False,use_sparse=False)
    plot._compute_clustering();np.testing.assert_array_equal(plot._matrix_sorted[:,:],data)


def test_source_row_id_filter_has_same_meaning_in_dense_fallback():
    data=pd.DataFrame([[9,1,0],[2,3,4],[3,4,5]],columns=['values','b','c'])
    p=ts.SourceHeatmap(ts.as_matrix_source(data),df_filter=['0','2'],row_split=1,col_split=1,random_state=4,use_gpu=False)
    p._compute_clustering()
    assert set(p.row_names)=={'0','2'}
    assert set(p._source_rows)=={0,2}
