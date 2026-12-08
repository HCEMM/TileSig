"""Explicit cell graph clustering and blockwise group summaries.

These operations never normalise expression, infer a graph/embedding choice,
modify AnnData, or replace the heatmap's existing clustering defaults.
"""
from dataclasses import dataclass
from importlib.metadata import version
import numpy as np
import pandas as pd
from scipy import sparse
from .matrix_source import MatrixSource

DEFAULT_MAX_BYTES = 256 * 1024**2


def _budget(max_bytes, required):
    if isinstance(max_bytes, (bool, np.bool_)) or not isinstance(max_bytes, (int,np.integer)) or max_bytes < 1:
        raise ValueError('max_bytes must be a positive integer')
    if required > max_bytes:
        raise MemoryError(f'estimated operation workspace {required:,} exceeds max_bytes={max_bytes:,}; subset the input or explicitly raise the budget')


def _ids(cell_ids, n):
    ids=pd.Index(range(n) if cell_ids is None else cell_ids)
    if ids.hasnans:raise ValueError('cell IDs must not be missing')
    ids=ids.map(str)
    if len(ids)!=n or not ids.is_unique:
        raise ValueError('cell IDs must be unique and match the input length')
    return ids


@dataclass
class GroupSummary:
    mean_expression: pd.DataFrame
    fraction_detected: pd.DataFrame
    group_sizes: pd.Series
    report: dict

    def dot_heatmap(self, **kwargs):
        from .dot_heatmap import DotHeatmap
        kwargs.setdefault('name','Mean expression')
        kwargs.setdefault('size_legend_title','Fraction detected')
        result=DotHeatmap(self.mean_expression,self.fraction_detected,**kwargs)
        result.group_summary=self
        return result


def aggregate_groups(source, groups, *, detection_threshold=0., group_order=None,
                     max_bytes=DEFAULT_MAX_BYTES):
    """Arithmetic mean and fraction(value > threshold), including sparse zeros.

    Every selected cell is in the denominator. Nonfinite expression and missing
    labels fail explicitly; nothing is log transformed or imputed here. The
    budget is a conservative numeric payload/workspace estimate, not an RSS cap.
    """
    if not isinstance(source,MatrixSource):
        from .matrix_source import as_matrix_source
        source=as_matrix_source(source,dtype=np.float64)
    source._ensure_open()
    if not np.isscalar(detection_threshold) or not np.isfinite(detection_threshold):
        raise ValueError('detection_threshold must be finite')
    nr,nc=source.shape
    _budget(max_bytes,128*(nr+nc))
    if isinstance(groups,pd.Series):
        labels=groups.copy();labels.index=labels.index.map(str)
        if not labels.index.is_unique:raise ValueError('group cell IDs must be unique')
        labels=labels.reindex(source.columns)
    else:
        if len(groups)!=nc:raise ValueError('group labels must match source cells')
        labels=pd.Series(groups,index=source.columns)
    if labels.isna().any():raise ValueError('group labels must cover all selected cells without missing values')
    observed=list(pd.unique(labels))
    levels=([v for v in labels.cat.categories if v in observed]
            if isinstance(labels.dtype,pd.CategoricalDtype) else observed)
    names=list(map(str,levels))
    if len(set(names))!=len(names):raise ValueError('group labels must be unique after string conversion')
    if group_order is not None:
        order=list(map(str,group_order))
        if len(order)!=len(names) or set(order)!=set(names):raise ValueError('group_order must contain every observed group exactly once')
        names=order
    lookup={name:i for i,name in enumerate(names)}
    codes=np.array([lookup[str(v)] for v in labels],dtype=np.int64)
    counts=np.bincount(codes,minlength=len(names))
    required=48*nr*len(names)+128*(nr+nc+len(names))+source._cell_workspace_bytes*min(source.max_block_cells,nr*nc)
    _budget(max_bytes,required)
    totals=np.zeros((nr,len(names)),dtype=np.float64)
    detected=np.zeros_like(totals,dtype=np.int64)
    start_calls=source.read_calls
    for r,c,block in source.blocks():
        if not np.isfinite(block).all():raise ValueError('group aggregation requires finite expression values')
        local=codes[c:c+block.shape[1]]
        for code in np.unique(local):
            values=block[:,local==code]
            totals[r:r+len(block),code]+=values.sum(axis=1,dtype=np.float64)
            detected[r:r+len(block),code]+=np.count_nonzero(values>np.float64(detection_threshold),axis=1)
    means=pd.DataFrame(totals/counts,index=source.index.copy(),columns=names)
    fractions=pd.DataFrame(detected/counts,index=source.index.copy(),columns=names)
    report={'aggregation':'arithmetic mean of all selected cells',
            'detection_rule':'value > detection_threshold','detection_threshold':float(detection_threshold),
            'denominator':'all selected cells in group','input_shape':source.shape,
            'source':dict(getattr(source,'provenance',{})),'input_kind':source.kind,
            'estimated_workspace_bytes':required,'max_bytes':int(max_bytes),
            'max_read_cells':source.max_read_cells,'read_calls':source.read_calls-start_calls,
            'missing_values':'rejected','normalisation':'none'}
    report.update(block_dtype=str(source.dtype),accumulation_dtype='float64')
    return GroupSummary(means,fractions,pd.Series(counts,index=names,name='n_cells'),report)


@dataclass
class CellClusteringResult:
    labels: pd.Series
    report: dict
    linkage: object = None

    def as_algorithm_result(self):
        """Copy this identity-bound partition into the common extension contract."""
        from .algorithm_types import AlgorithmResult
        return AlgorithmResult.from_labels(self.labels, linkage=self.linkage,
            method=self.report.get('method', 'external'),
            random_state=self.report.get('random_state'), report=self.report)


def _graph_estimate(graph, backend=False):
    if getattr(graph,'ndim',None)!=2 or graph.shape[0]!=graph.shape[1] or graph.shape[0]<1:
        raise ValueError('cell graph must be a nonempty square matrix')
    n=graph.shape[0]
    entries=graph.nnz if sparse.issparse(graph) else n*n
    return int((512 if backend else 48)*entries+(1024 if backend else 128)*(n+1))


def cell_graph(adata, key, *, max_bytes=DEFAULT_MAX_BYTES):
    """Copy an observation-aligned graph, preserving sparse storage and weights."""
    if key not in adata.obsp:raise KeyError(f'graph {key!r} not in AnnData.obsp')
    graph=adata.obsp[key]
    required=_graph_estimate(graph)
    _budget(max_bytes,required)
    if graph.shape!=(adata.n_obs,adata.n_obs):raise ValueError('graph must match observation IDs')
    return sparse.csr_matrix(graph,copy=True)


def _normalise_graph(graph, symmetrize, max_bytes):
    required=_graph_estimate(graph,backend=True)
    _budget(max_bytes,required)
    if symmetrize not in (None,'max'):raise ValueError("symmetrize must be None or 'max'")
    dtypes=graph.dtypes if isinstance(graph,pd.DataFrame) else [graph.dtype]
    if any(not pd.api.types.is_numeric_dtype(t) or pd.api.types.is_complex_dtype(t) for t in dtypes):
        raise ValueError('graph weights must be real numeric values')
    graph=sparse.csr_matrix(graph,dtype=np.float64,copy=True)
    if not np.isfinite(graph.data).all() or np.any(graph.data<0):
        raise ValueError('graph weights must be finite and nonnegative')
    graph.sum_duplicates();graph.setdiag(0);graph.eliminate_zeros();graph.sort_indices()
    if symmetrize=='max':graph=graph.maximum(graph.T)
    elif (graph!=graph.T).nnz:raise ValueError("graph must be symmetric; explicitly choose symmetrize='max' if intended")
    return graph,required


def _knn_graph(embedding,n_neighbors,max_bytes):
    from scipy.spatial import cKDTree
    if sparse.issparse(embedding) or getattr(embedding,'ndim',None)!=2 or min(embedding.shape)<1:
        raise ValueError('embedding must be a nonempty dense cells x dimensions matrix; use graph for sparse adjacency')
    n,d=embedding.shape
    if isinstance(n_neighbors,(bool,np.bool_)) or not isinstance(n_neighbors,(int,np.integer)) or not 1<=n_neighbors<n:
        raise ValueError('n_neighbors must be an integer between 1 and number of cells minus 1')
    # Include an upper bound for the union graph AND its community backend
    # before constructing tree/query/graph buffers, not after allocation.
    required=int(24*n*d+512*n+256*n*(int(n_neighbors)+1)
                 +1024*n*int(n_neighbors)+1024*(n+1))
    _budget(max_bytes,required)
    values=np.asarray(embedding,dtype=np.float64)
    if not np.isfinite(values).all():raise ValueError('embedding values must be finite')
    _,neighbors=cKDTree(values).query(values,k=int(n_neighbors)+1,workers=1)
    rows=[];cols=[]
    for i,near in enumerate(neighbors):
        chosen=near[near!=i][:int(n_neighbors)]
        rows.extend([i]*len(chosen));cols.extend(chosen)
    graph=sparse.csr_matrix((np.ones(len(rows)),(rows,cols)),shape=(n,n))
    return graph.maximum(graph.T),required


def cluster_cells(graph=None, *, embedding=None, cell_ids=None, method='leiden',
                  resolution=1., random_state=0, n_neighbors=15, symmetrize=None,
                  max_bytes=DEFAULT_MAX_BYTES):
    """Explicit CPU community detection with no implicit expression/reduction step.

    Leiden: weighted RBConfiguration partition via leidenalg/igraph, two
    iterations. Louvain: NetworkX weighted modularity. Labels are communities,
    not a hierarchy; no dendrogram is manufactured. Cross-version bitwise
    reproducibility and a total-RSS memory guarantee are not implied.
    """
    if (graph is None)==(embedding is None):raise ValueError('supply exactly one of graph or embedding')
    if method not in ('leiden','louvain'):raise ValueError("method must be 'leiden' or 'louvain'")
    if not np.isscalar(resolution) or not np.isfinite(resolution) or resolution<=0:
        raise ValueError('resolution must be positive and finite')
    if random_state is not None and (isinstance(random_state,(bool,np.bool_)) or not isinstance(random_state,(int,np.integer)) or not 0<=random_state<2**31):
        raise ValueError('random_state must be None or an integer in [0, 2**31)')
    if embedding is not None:
        if cell_ids is None and isinstance(embedding,pd.DataFrame):cell_ids=embedding.index
        graph,embedding_required=_knn_graph(embedding,n_neighbors,max_bytes)
    else:embedding_required=0
    if isinstance(graph,pd.DataFrame):
        if not graph.index.map(str).equals(graph.columns.map(str)):
            raise ValueError('graph row and column IDs must match in the same order')
        if cell_ids is None:cell_ids=graph.index
        elif not pd.Index(cell_ids).map(str).equals(graph.index.map(str)):
            raise ValueError('cell IDs must match the labelled graph')
    graph,required=_normalise_graph(graph,symmetrize,max_bytes)
    required=max(required,embedding_required)
    ids=_ids(cell_ids,graph.shape[0])
    upper=sparse.triu(graph,k=1,format='coo')
    seed=None if random_state is None else int(random_state)
    versions={}
    try:
        if method=='leiden':
            import igraph as ig
            import leidenalg as la
            versions={name:version(name) for name in ('igraph','leidenalg')}
            if graph.nnz:
                g=ig.Graph(n=len(ids),edges=list(zip(upper.row.tolist(),upper.col.tolist())),directed=False)
                partition=la.find_partition(g,la.RBConfigurationVertexPartition,
                    weights=upper.data.tolist(),resolution_parameter=float(resolution),seed=seed,n_iterations=2)
                memberships=np.asarray(partition.membership)
            else:memberships=np.arange(len(ids))
            backend='leidenalg/igraph'
        else:
            import networkx as nx
            versions={'networkx':version('networkx')}
            if graph.nnz:
                g=nx.from_scipy_sparse_array(graph,create_using=nx.Graph)
                communities=nx.community.louvain_communities(g,weight='weight',resolution=float(resolution),seed=seed,backend='networkx')
                memberships=np.empty(len(ids),dtype=np.int64)
                for code,community in enumerate(communities):memberships[list(community)]=code
            else:memberships=np.arange(len(ids))
            backend='networkx'
    except ImportError as e:
        raise ImportError("cell graph clustering needs optional dependencies; install tilesig[single-cell]") from e
    # Canonicalise arbitrary backend labels by first cell occurrence.
    labels=pd.Series(pd.factorize(memberships,sort=False)[0].astype(str),index=ids,name=method)
    report={'method':method,'backend':backend,'versions':versions,'device':'cpu',
            'resolution':float(resolution),'random_state':seed,
            'input':'embedding' if embedding is not None else 'graph',
            'graph_policy':'binary union kNN' if embedding is not None else 'remove diagonal; '+('maximum symmetrisation' if symmetrize else 'require symmetry'),
            'n_neighbors':int(n_neighbors) if embedding is not None else None,
            'n_cells':len(ids),'n_edges':len(upper.data),'n_clusters':int(labels.nunique()),
            'estimated_workspace_bytes':required,'max_bytes':int(max_bytes),
            'objective':'RBConfiguration' if method=='leiden' else 'weighted modularity',
            'n_iterations':2 if method=='leiden' else None,
            'threshold':1e-7 if method=='louvain' else None,'fallback':None}
    return CellClusteringResult(labels,report)


__all__=['GroupSummary','CellClusteringResult','aggregate_groups','cluster_cells']
