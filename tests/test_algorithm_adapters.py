"""Real CPU adapters reuse existing routines with explicit representations."""
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
from scipy.cluster.hierarchy import leaves_list
from sklearn.decomposition import PCA, TruncatedSVD
import tilesig as ts


@pytest.mark.parametrize('method',['ward','average','complete','single','ward_dynamic','average_dynamic','complete_dynamic','single_dynamic','weighted','centroid','median','kmeans','pca_kmeans','pca_ward','pca_euclidean','auto'])
def test_native_adapters_match_native_selector(method):
    data=np.random.default_rng(31).normal(size=(12,5)).astype(np.float32)
    ids=[f'c{i}' for i in range(12)]
    p=ts.ClusterMapPlotter(df=pd.DataFrame(data.T,columns=ids),row_cluster=False,col_cluster=True,col_split=3,z_score=False,z_clip_percentile=0,use_sparse=False,use_gpu=False,cluster_dendrogram=False,cluster_method=method,random_state=17,n_pcs=3)
    p._compute_clustering()
    result=ts.run_algorithm(pd.DataFrame(data,index=ids),method,parameters={'n_clusters':3,'n_pcs':3},random_state=17)
    np.testing.assert_array_equal(result.order,p._col_order)
    expected=np.empty(len(ids),dtype=object);expected[p._col_order]=p._col_cluster_labels
    np.testing.assert_array_equal(result.labels,expected)
    if p.col_linkage is None:assert result.linkage is None
    else:np.testing.assert_array_equal(result.linkage,p.col_linkage)
    assert result.report['device']=='cpu' and result.report['normalization']=='none'
    assert result.random_state==17


def test_reductions_and_sparse_svd_match_actual_cpu_estimators():
    data=np.random.default_rng(2).normal(size=(20,6))
    result=ts.run_algorithm(data,'pca',kind='reduction',parameters={'n_components':3},random_state=19)
    np.testing.assert_allclose(result.embedding,PCA(n_components=3,random_state=19).fit_transform(data))
    assert result.labels is None and result.linkage is None and result.report['backend']=='sklearn.decomposition.PCA'
    csr=sparse.csr_matrix(data)
    result=ts.run_algorithm(csr,'truncated_svd',kind='reduction',parameters={'n_components':3},random_state=19)
    np.testing.assert_allclose(result.embedding,TruncatedSVD(n_components=3,random_state=19).fit_transform(csr))
    assert result.report['input']['storage']=='csr'


@pytest.mark.parametrize('method',['leiden','louvain'])
def test_graph_adapter_and_old_result_bridge(method):
    graph=sparse.block_diag([np.ones((4,4))-np.eye(4)]*2,format='csr')
    ids=[f'c{i}' for i in range(8)]
    old=ts.cluster_cells(graph,method=method,cell_ids=ids,random_state=3)
    result=ts.run_algorithm(graph,method,input_kind='graph',item_ids=ids,random_state=3)
    np.testing.assert_array_equal(result.labels,old.labels)
    assert result.linkage is None and result.report['backend']==old.report['backend']
    np.testing.assert_array_equal(old.as_algorithm_result().labels,old.labels)
    assert old.as_algorithm_result().method==method


def test_adapter_parameters_memory_and_optional_missing(monkeypatch):
    for params in [{'typo':3},{'n_clusters':0},{'n_clusters':True},{'n_clusters':9}]:
        with pytest.raises(ValueError):ts.run_algorithm(np.eye(8),'ward',parameters=params)
    with pytest.raises(MemoryError):ts.run_algorithm(np.ones((300,2)),'complete',max_bytes=300000)
    with pytest.raises(ValueError,match='sparse'):ts.run_algorithm(sparse.eye(8),'pca',kind='reduction')
    with pytest.raises(ValueError):ts.run_algorithm(np.eye(8),'pca',kind='reduction',parameters={'n_components':999})
    import builtins
    original=builtins.__import__
    def block(name,*a,**kw):
        if name=='umap':raise ImportError('fixture missing')
        return original(name,*a,**kw)
    monkeypatch.setattr(builtins,'__import__',block)
    with pytest.raises(ImportError,match='umap'):ts.run_algorithm(np.eye(8),'umap',kind='reduction')


def test_native_identity_route_and_automatic_svd_reporting():
    result=ts.run_algorithm(np.ones((1,3)),'ward')
    assert result.report['backend']=='identity' and result.report['resolved_method']=='identity'
    data=np.random.default_rng(8).normal(size=(8,205))
    result=ts.run_algorithm(data,'kmeans',parameters={'n_clusters':2},random_state=10)
    assert result.report['automatic_truncated_svd'] is True


@pytest.mark.parametrize('method',['tsne','umap'])
def test_optional_reducer_contract_without_environment_campaign(method,monkeypatch):
    import sys,types
    captured={}
    class Reducer:
        def __init__(self,n_components=2,random_state=None):
            self.params={'n_components':n_components,'random_state':random_state};captured.update(self.params)
        def get_params(self,deep=True):return self.params.copy()
        def fit_transform(self,data):return np.asarray(data)[:,:self.params['n_components']]
    if method=='umap':
        monkeypatch.setitem(sys.modules,'umap',types.SimpleNamespace(UMAP=Reducer))
        import tilesig.algorithm_adapters as adapters
        real=adapters.version
        monkeypatch.setattr(adapters,'version',lambda x:'fixture' if x=='umap-learn' else real(x))
    else:
        import sklearn.manifold
        monkeypatch.setattr(sklearn.manifold,'TSNE',Reducer)
    data=np.arange(24).reshape(8,3)
    result=ts.run_algorithm(data,method,kind='reduction',parameters={'n_components':2},random_state=3)
    np.testing.assert_array_equal(result.embedding,data[:,:2])
    assert captured['random_state']==3
    assert result.report['effective_parameters']['n_components']==2


@pytest.mark.parametrize('components',[None,.95,'mle'])
def test_review_legal_pca_component_parameters(components):
    data=np.random.default_rng(17).normal(size=(12,4))
    result=ts.run_algorithm(data,'pca',kind='reduction',parameters={'n_components':components},random_state=3)
    expected=PCA(n_components=components,random_state=3).fit_transform(data)
    np.testing.assert_allclose(result.embedding,expected)
    assert result.report['effective_parameters']['n_components']==components
