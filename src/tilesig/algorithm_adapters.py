"""CPU adapters over retained numerical implementations, without new defaults."""
from functools import partial
from importlib.metadata import version
import numpy as np
import pandas as pd
from .algorithm_types import AlgorithmResult, check_budget

NATIVE_METHODS = ('auto','ward','average','complete','single','weighted','centroid','median',
                  'ward_dynamic','average_dynamic','complete_dynamic','single_dynamic',
                  'kmeans','pca_kmeans','pca_ward','pca_euclidean','umap_ward','tsne_ward')


def _parameters(params, allowed):
    unknown = set(params)-set(allowed)
    if unknown: raise ValueError('unsupported algorithm parameters: '+', '.join(sorted(map(str,unknown))))


def _positive_int(value, name, upper=None):
    if isinstance(value,(bool,np.bool_)) or not isinstance(value,(int,np.integer)) or value<1 or upper is not None and value>upper:
        raise ValueError(f'{name} must be a positive integer'+(' within the available dimensions' if upper is not None else ''))
    return int(value)


def native_cluster(inp, params, *, method):
    from .renderer import ClusterMapPlotter, MAX_DENDRO_GENES
    _parameters(params, ('n_clusters','n_pcs','kmeans_n_init','kmeans_batch_size','metric','linkage'))
    n,d = inp.shape
    k = _positive_int(params.get('n_clusters',1),'n_clusters',n)
    resolved = ('ward' if n<=MAX_DENDRO_GENES else 'pca_kmeans') if method=='auto' else method
    for name in ('n_pcs','kmeans_n_init','kmeans_batch_size'):
        if name in params: _positive_int(params[name],name)
    if 'kmeans_batch_size' in params and resolved!='kmeans': raise ValueError('kmeans_batch_size only applies to native kmeans')
    hierarchical = resolved not in ('kmeans','pca_kmeans')
    if ('metric' in params or 'linkage' in params) and resolved not in ('ward','average','complete','single','weighted','centroid','median'):
        raise ValueError('metric/linkage require a hierarchical method')
    required = 32*n*d + 256*(n+d) + (24*n*(n-1)//2 if hierarchical and 'linkage' not in params else 0)
    check_budget(required, inp.max_bytes)
    data = inp.dense()
    # Reuse the native selector exactly; no data normalization, GPU choice or
    # within/between display post-ordering is silently added by this facade.
    kwargs = {name:params[name] for name in ('n_pcs','kmeans_n_init','kmeans_batch_size') if name in params}
    if 'metric' in params: kwargs['col_distance']=params['metric']
    if 'linkage' in params: kwargs['col_linkage_input']=params['linkage']
    plot = ClusterMapPlotter(df=pd.DataFrame(data.T,columns=inp.item_ids),
        row_cluster=False,col_cluster=True,col_split=k,z_score=False,z_clip_percentile=0,
        use_sparse=False,use_gpu=False,cluster_dendrogram=False,cluster_method=method,
        random_state=inp.random_state,**kwargs)
    plot._compute_clustering()
    labels = np.empty(n,dtype=object);labels[plot._col_order]=plot._col_cluster_labels
    backend = ('scipy.cluster.hierarchy.linkage' if any(x in params for x in ('metric','linkage')) or resolved in ('weighted','centroid','median') else
               'sklearn.cluster.MiniBatchKMeans' if resolved=='kmeans' else
               'sklearn.decomposition.PCA + sklearn.cluster.MiniBatchKMeans' if resolved=='pca_kmeans' else
               'sklearn.decomposition.PCA + fastcluster' if resolved.startswith('pca_') else
               'umap.UMAP + fastcluster' if resolved=='umap_ward' else
               'sklearn.manifold.TSNE + fastcluster' if resolved=='tsne_ward' else 'fastcluster')
    report = {'backend':backend,'device':'cpu','method':method,'resolved_method':resolved,
              'normalization':'none','native_working_dtype':'float32','input':inp.report,
              'versions':{x:version(x) for x in ('numpy','scipy','scikit-learn','fastcluster')},
              'estimated_workspace_bytes':required,'max_bytes':inp.max_bytes,
              'tree_policy':'native selector retains only original-space trees',
              'display_post_ordering':False}
    report.update(plot._algorithm_trace.get('col',{}))
    return AlgorithmResult(inp.item_ids,order=plot._col_order,labels=labels,linkage=plot.col_linkage,
                           method=method,parameters=params,random_state=inp.random_state,report=report)


def graph_cluster(inp, params, *, method):
    from .single_cell import cluster_cells
    _parameters(params,('resolution','n_neighbors','symmetrize'))
    if inp.max_bytes is None:
        raise ValueError('graph adapters require a finite max_bytes budget')
    result = cluster_cells(inp.data if inp.input_kind=='graph' else None,
        embedding=inp.data if inp.input_kind=='embedding' else None,
        cell_ids=inp.item_ids,method=method,random_state=inp.random_state,max_bytes=inp.max_bytes,**params)
    report=result.report.copy();report['input']=inp.report
    return AlgorithmResult.from_labels(result.labels,method=method,parameters=params,
                                       random_state=inp.random_state,report=report)


def reduce_matrix(inp, params, *, method):
    if method=='pca':
        from sklearn.decomposition import PCA
        cls=PCA;backend='sklearn.decomposition.PCA'
    elif method=='truncated_svd':
        from sklearn.decomposition import TruncatedSVD
        cls=TruncatedSVD;backend='sklearn.decomposition.TruncatedSVD'
    elif method=='tsne':
        from sklearn.manifold import TSNE
        cls=TSNE;backend='sklearn.manifold.TSNE'
    else:
        try: from umap import UMAP
        except ImportError as exc: raise ImportError('umap adapter needs tilesig[umap]') from exc
        cls=UMAP;backend='umap.UMAP'
    estimator=cls()
    allowed=set(estimator.get_params())-{'random_state'}
    _parameters(params,allowed)
    if 'n_components' in params and (method != 'pca' or isinstance(params['n_components'],(int,np.integer,bool,np.bool_))):
        _positive_int(params['n_components'],'n_components')
    effective = dict(params)
    # The seed belongs to AlgorithmInput, never an ambiguous second parameter.
    effective['random_state']=inp.random_state
    estimator=cls(**effective)
    n,d=inp.shape
    # Payload estimate includes input copies, result/work vectors and possible
    # pairwise affinity arrays. This is not a cap on a third-party allocator.
    components=estimator.get_params().get('n_components',min(n,d))
    nc=min(n,d) if components is None or not isinstance(components,(int,np.integer)) else int(components)
    stored=(inp._data.data.nbytes+inp._data.indices.nbytes+inp._data.indptr.nbytes) if hasattr(inp._data,'indptr') else inp._data.nbytes
    required=4*stored+32*(n+d)*max(1,nc)+128*(n+d)
    if method in ('tsne','umap'): required+=24*n*n
    check_budget(required,inp.max_bytes)
    data=inp.data if method=='truncated_svd' else inp.dense()
    embedding=estimator.fit_transform(data)
    report={'backend':backend,'device':'cpu','normalization':'none','input':inp.report,
            'effective_parameters':estimator.get_params(deep=False),
            'versions':{'scikit-learn':version('scikit-learn')},
            'estimated_workspace_bytes':required,'max_bytes':inp.max_bytes,'fallback':None}
    if method=='umap': report['versions']['umap-learn']=version('umap-learn')
    return AlgorithmResult.from_embedding(embedding,inp.item_ids,method=method,parameters=params,
                                          random_state=inp.random_state,report=report)


def install_builtins(registry):
    for method in NATIVE_METHODS:
        registry.register(method,partial(native_cluster,method=method),input_kinds=('matrix','embedding'),supports_sparse=True)
    for method in ('leiden','louvain'):
        registry.register(method,partial(graph_cluster,method=method),input_kinds=('graph','embedding'),supports_sparse=True)
    for method in ('pca','truncated_svd','umap','tsne'):
        registry.register(method,partial(reduce_matrix,method=method),kind='reduction',
                          input_kinds=('matrix','embedding'),supports_sparse=method=='truncated_svd')
