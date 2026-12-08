"""Group summaries and explicit, seeded cell graph clustering."""
import builtins
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
import tilesig as ts


@pytest.mark.parametrize('storage',['dense','csr','csc'])
@pytest.mark.parametrize('threshold',[0.,-1.])
def test_group_summary_exact_values_order_and_sparse_zero_denominator(storage,threshold):
    data=np.array([[0,2,4,0],[-2,0,2,4]],dtype=np.float32)
    raw=data if storage=='dense' else getattr(sparse,storage+'_matrix')(data)
    source=ts.as_matrix_source(raw,row_names=['g1','g2'],column_names=list('abcd'),block_bytes=64)
    labels=pd.Series(pd.Categorical(['B','A','B','A'],categories=['A','B','unused']),index=list('abcd')).iloc[::-1]
    result=ts.aggregate_groups(source,labels,detection_threshold=threshold)
    assert list(result.mean_expression.columns)==['A','B']
    np.testing.assert_array_equal(result.mean_expression,[[1,2],[2,0]])
    expected=np.column_stack([(data[:,[1,3]]>threshold).mean(1),(data[:,[0,2]]>threshold).mean(1)])
    np.testing.assert_array_equal(result.fraction_detected,expected)
    assert result.group_sizes.to_dict()=={'A':2,'B':2}
    assert source.max_read_cells<=2 and result.report['denominator']=='all selected cells in group'
    np.testing.assert_array_equal(result.dot_heatmap().size_values,result.fraction_detected)


def test_group_validation_and_summary_budget_before_read():
    source=ts.as_matrix_source(np.eye(4),column_names=list('abcd'))
    with pytest.raises(MemoryError,match='max_bytes'):ts.aggregate_groups(source,list('aabb'),max_bytes=1)
    assert source.read_calls==0
    for labels in [list('abc'),['a',None,'a','b'],pd.Series(list('aabb'),index=list('aabc'))]:
        with pytest.raises(ValueError):ts.aggregate_groups(source,labels)
    with pytest.raises(ValueError,match='group_order'):ts.aggregate_groups(source,list('aabb'),group_order=['a'])
    with pytest.raises(ValueError,match='finite'):ts.aggregate_groups(source,list('aabb'),detection_threshold=np.nan)
    bad=ts.as_matrix_source(np.array([[np.nan,0]]))
    with pytest.raises(ValueError,match='finite'):ts.aggregate_groups(bad,['a','a'])


def test_existing_metadata_groups_raw_and_backed(tmp_path,monkeypatch):
    from test_single_cell_inputs import fixture_adata
    a,x,raw=fixture_adata('csr');a.obs['known']=['B','A','B','A']
    a.obsm['X_test']=np.arange(8).reshape(4,2)
    a.obsp['test']=sparse.eye(4,format='csr')
    path=tmp_path/'a.h5ad';a.write_h5ad(path)
    with ts.H5Data(path,backed='r') as ds:
        monkeypatch.setattr(ds.adata,'to_memory',lambda *a,**k:pytest.fail('whole load'))
        result=ds.aggregate_groups('known',matrix='raw',genes=['r4','r0'],block_bytes=128,group_order=['B','A'])
        np.testing.assert_array_equal(result.mean_expression,raw[np.ix_([0,2,1,3],[4,0])].reshape(2,2,2).mean(1).T)
        assert list(ds.obsm('X_test').index)==list(a.obs_names)
        graph=ds.cell_graph('test');assert sparse.issparse(graph)
        with pytest.raises(MemoryError,match='max_bytes'):ds.cell_graph('test',max_bytes=1)


def two_cliques():
    a=np.ones((4,4))-np.eye(4)
    return sparse.block_diag([a,a],format='csr')


@pytest.mark.parametrize('method',['leiden','louvain'])
def test_actual_seeded_community_backend_and_cell_ids(method,monkeypatch):
    graph=two_cliques();original=graph.copy()
    monkeypatch.setattr(type(graph),'toarray',lambda *a,**k:pytest.fail('dense graph'))
    first=ts.cluster_cells(graph,cell_ids=[f'c{i}' for i in range(8)],method=method,random_state=14)
    second=ts.cluster_cells(graph,cell_ids=first.labels.index,method=method,random_state=14)
    pd.testing.assert_series_equal(first.labels,second.labels)
    assert first.labels.iloc[:4].nunique()==1 and first.labels.iloc[4:].nunique()==1
    assert first.labels.iloc[0]!=first.labels.iloc[4]
    assert first.report['method']==method and first.report['random_state']==14
    assert first.report['backend']==('leidenalg/igraph' if method=='leiden' else 'networkx')
    assert (graph!=original).nnz==0 and first.linkage is None


@pytest.mark.parametrize('method',['leiden','louvain'])
def test_empty_edges_and_embedding_knn(method):
    empty=ts.cluster_cells(sparse.csr_matrix((3,3)),method=method)
    assert empty.labels.nunique()==3
    embedding=pd.DataFrame([[0,0],[0,.1],[10,10],[10,10.1]],index=list('abcd'))
    result=ts.cluster_cells(embedding=embedding,n_neighbors=1,method=method,random_state=3)
    assert list(result.labels.index)==list('abcd')
    assert result.labels.iloc[0]==result.labels.iloc[1]!=result.labels.iloc[2]==result.labels.iloc[3]
    assert result.report['input']=='embedding' and result.report['graph_policy']=='binary union kNN'


def test_graph_validation_and_explicit_symmetrisation():
    graph=sparse.csr_matrix([[0,1],[0,0]],dtype=float)
    with pytest.raises(ValueError,match='symmetr'):ts.cluster_cells(graph,method='louvain')
    result=ts.cluster_cells(graph,method='louvain',symmetrize='max')
    assert result.labels.nunique()==1
    for a in [np.array([[0,-1],[-1,0]]),np.array([[0,np.nan],[np.nan,0]]),np.zeros((2,3))]:
        with pytest.raises(ValueError):ts.cluster_cells(a)
    with pytest.raises(ValueError,match='unique'):ts.cluster_cells(two_cliques(),cell_ids=['a']*8)
    with pytest.raises(ValueError,match='exactly one'):ts.cluster_cells()
    with pytest.raises(ValueError,match='exactly one'):ts.cluster_cells(two_cliques(),embedding=np.ones((8,2)))
    with pytest.raises(ValueError,match='method'):ts.cluster_cells(two_cliques(),method='ward')
    with pytest.raises(ValueError,match='resolution'):ts.cluster_cells(two_cliques(),resolution=0)
    with pytest.raises(MemoryError,match='max_bytes'):ts.cluster_cells(two_cliques(),max_bytes=1)


def test_missing_dependency_has_actionable_error(monkeypatch):
    original=builtins.__import__
    def missing(name,*args,**kwargs):
        if name in ('networkx','leidenalg','igraph'):raise ImportError('intentional missing optional dependency')
        return original(name,*args,**kwargs)
    monkeypatch.setattr(builtins,'__import__',missing)
    for method in ('leiden','louvain'):
        with pytest.raises(ImportError,match='single-cell'):ts.cluster_cells(two_cliques(),method=method)


def test_h5_graph_labels_and_embedding_selection():
    from test_single_cell_inputs import fixture_adata
    a,_,_=fixture_adata();a.obsp['known']=sparse.csr_matrix(np.ones((4,4))-np.eye(4))
    a.obsm['X_test']=np.array([[0,0],[0,.1],[10,10],[10,10.1]])
    ds=ts.H5Data(a)
    result=ds.cluster_cells(method='louvain',graph_key='known')
    assert list(result.labels.index)==list(a.obs_names) and 'louvain' not in a.obs
    result=ds.cluster_cells(method='louvain',embedding_key='X_test',n_neighbors=1)
    assert result.report['embedding_key']=='X_test'
    with pytest.raises(ValueError,match='exactly one'):ds.cluster_cells()


def test_existing_labels_reused_by_source_heatmap_without_new_clustering():
    source=ts.as_matrix_source(np.arange(24,dtype=np.float32).reshape(3,8),column_names=[f'c{i}' for i in range(8)])
    groups=ts.cluster_cells(two_cliques(),cell_ids=source.columns,method='leiden',random_state=3)
    plot=ts.SourceHeatmap(source,row_cluster=False,col_cluster=True,col_split=groups.labels.nunique(),
                          col_cluster_map=groups.labels,cluster_method='must_not_run',z_score=False)
    plot._compute_clustering()
    assert list(plot.col_names)==list(source.columns)
    np.testing.assert_array_equal(plot._col_cluster_labels,groups.labels)


def test_aggregation_budget_huge_shape_preflight_and_nonstandard_group_ids():
    # Exercise aggregation preflight without allocating a billion source IDs.
    # The constructor itself has a separate O(rows + columns) metadata cost.
    source=ts.MatrixSource((1,2),lambda *a:pytest.fail('read before preflight'))
    source.shape=(10**9,2)
    with pytest.raises(MemoryError):ts.aggregate_groups(source,['A','B'],max_bytes=1024)
    source=ts.as_matrix_source(np.array([[0,1,2,3]],dtype=np.float32))
    result=ts.aggregate_groups(source,[2,1,2,1],group_order=[1,2])
    assert list(result.mean_expression.columns)==['1','2']
    np.testing.assert_array_equal(result.mean_expression,[[2,1]])
    with pytest.raises(ValueError,match='string conversion'):ts.aggregate_groups(source,[1,'1',1,'1'])


def test_graph_dataframe_alignment_and_complex_rejection():
    frame=pd.DataFrame(two_cliques().toarray(),index=[f'c{i}' for i in range(8)],columns=[f'c{i}' for i in range(8)])
    result=ts.cluster_cells(frame,method='louvain')
    assert list(result.labels.index)==list(frame.index)
    with pytest.raises(ValueError,match='IDs'):ts.cluster_cells(frame.rename(columns={'c0':'other'}))
    with pytest.raises(ValueError,match='real'):ts.cluster_cells(np.array([[0,1j],[1j,0]]))


def test_detection_threshold_retains_float64_boundary():
    source=ts.as_matrix_source(np.array([[1.,0.]],dtype=np.float32))
    result=ts.aggregate_groups(source,['A','A'],detection_threshold=float(np.nextafter(1.,0.)))
    np.testing.assert_array_equal(result.fraction_detected,[[.5]])


def test_louvain_explicit_cpu_backend_and_parameters(monkeypatch):
    import networkx as nx
    original=nx.community.louvain_communities
    calls=[]
    def track(*args,**kwargs):
        calls.append(kwargs.copy())
        return original(*args,**kwargs)
    monkeypatch.setattr(nx.community,'louvain_communities',track)
    result=ts.cluster_cells(two_cliques(),method='louvain')
    assert calls[0]['backend']=='networkx'
    assert result.report['threshold']==1e-7 and result.report['n_iterations'] is None


def test_native_precision_in_direct_and_h5_group_aggregation():
    import anndata as ad
    values=np.array([[1.+1e-8,1.-1e-8]],dtype=np.float64)
    direct=ts.aggregate_groups(values,['A','A'],detection_threshold=1.)
    np.testing.assert_array_equal(direct.fraction_detected,[[.5]])
    a=ad.AnnData(values.T);a.obs['group']=['A','A']
    result=ts.H5Data(a).aggregate_groups('group',detection_threshold=1.)
    np.testing.assert_array_equal(result.fraction_detected,[[.5]])
    assert result.report['block_dtype']=='float64'


def test_explicit_source_precision_and_view_budget():
    data=np.array([[1.+1e-8,1.-1e-8]],dtype=np.float64)
    source=ts.as_matrix_source(data,dtype=np.float64,block_bytes=128).subset(None,[1,0])
    assert source.dtype==np.dtype('float64') and source.max_block_cells==2
    np.testing.assert_array_equal(source.read(),data[:,::-1])
    summary=ts.aggregate_groups(source,['A','A'],detection_threshold=1.)
    np.testing.assert_array_equal(summary.fraction_detected,[[.5]])
    with pytest.raises(ValueError,match='float32'):ts.SourceHeatmap(source)


def test_h5_clustering_preflights_original_graph_before_copy(monkeypatch):
    from test_single_cell_inputs import fixture_adata
    a,_,_=fixture_adata();a.obsp['graph']=sparse.csr_matrix(np.ones((4,4))-np.eye(4))
    ds=ts.H5Data(a)
    monkeypatch.setattr(ds,'cell_graph',lambda *a,**k:pytest.fail('accessor copy before backend preflight'))
    with pytest.raises(MemoryError,match='max_bytes'):ds.cluster_cells(graph_key='graph',method='louvain',max_bytes=4000)


@pytest.mark.parametrize('storage',['dense','csr','csc'])
@pytest.mark.parametrize('backed',[False,True])
def test_raw_float64_detection_precision_across_storage(tmp_path,monkeypatch,storage,backed):
    import anndata as ad
    values=np.array([[1.+1e-8],[1.-1e-8]],dtype=np.float64)
    raw_values=values if storage=='dense' else getattr(sparse,storage+'_matrix')(values)
    a=ad.AnnData(np.zeros((2,2)),obs=pd.DataFrame({'group':['A','A']},index=['a','b']))
    a.raw=ad.AnnData(raw_values,obs=a.obs.copy(),var=pd.DataFrame(index=['raw_feature']))
    if backed:
        path=tmp_path/'raw.h5ad';a.write_h5ad(path);ds=ts.H5Data(path,backed='r')
    else:ds=ts.H5Data(a)
    selected=ds.adata.raw.X
    if hasattr(selected,'to_memory'):
        monkeypatch.setattr(type(selected),'to_memory',lambda *a,**k:pytest.fail('whole raw load'))
    with ds:
        summary=ds.aggregate_groups('group',matrix='raw',detection_threshold=1.,block_bytes=128)
        np.testing.assert_array_equal(summary.fraction_detected,[[.5]])
        assert list(summary.mean_expression.index)==['raw_feature']
        assert summary.report['block_dtype']=='float64' and summary.report['max_read_cells']<=2
