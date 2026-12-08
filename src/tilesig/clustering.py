"""Explicit alternative distances and precomputed hierarchical trees."""
import inspect
import numpy as np
from scipy.cluster.hierarchy import linkage,is_valid_linkage
from scipy.spatial.distance import pdist,squareform
from scipy.stats import rankdata,kendalltau


def explicit_linkage(data,method='complete',metric='euclidean',supplied=None,max_bytes=1_073_741_824):
    if supplied is None and max_bytes is not None:
        if not np.isfinite(max_bytes) or max_bytes<=0:raise ValueError('max_clustering_bytes must be positive or None')
        n=len(data) if not hasattr(data,'shape') else data.shape[0]
        # Condensed float64 distances plus conservative linkage/copy workspace.
        required=3*8*n*(n-1)//2
        if required>max_bytes:
            raise ValueError(f'pairwise distance workspace estimate {required:,} bytes exceeds budget {max_bytes:,}; use automatic/PCA/KMeans clustering, a supplied tree, or raise max_clustering_bytes')
    data=data.toarray() if hasattr(data,'toarray') else np.asarray(data)
    if supplied is not None:
        z=np.asarray(supplied(data) if callable(supplied) else supplied,dtype=float)
    else:
        if method not in ('ward','complete','average','single','weighted','centroid','median'):
            raise ValueError('explicit distances require a hierarchical linkage method')
        if method in ('ward','centroid','median') and metric!='euclidean':
            raise ValueError(f'{method} requires euclidean distances')
        if callable(metric):
            try:nargs=len(inspect.signature(metric).parameters)
            except (TypeError,ValueError):nargs=2
            distance=np.asarray(metric(data),dtype=float) if nargs==1 else pdist(data,metric=metric)
            if distance.ndim==2:distance=squareform(distance,checks=True)
        else:
            aliases={'manhattan':'cityblock','maximum':'chebyshev','binary':'jaccard','pearson':'correlation'}
            if metric=='spearman':distance=pdist(rankdata(data,axis=1),metric='correlation')
            elif metric=='kendall':distance=pdist(data,metric=lambda x,y:1-kendalltau(x,y).statistic)
            else:distance=pdist(data,metric=aliases.get(metric,metric))
        if not np.isfinite(distance).all() or np.any(distance<0):raise ValueError('distances must be finite and nonnegative; constant correlation profiles need a custom distance rule')
        z=linkage(distance,method=method)
    if z.shape!=(len(data)-1,4) or not np.isfinite(z).all():raise ValueError('precomputed linkage shape must match the clustered axis')
    is_valid_linkage(z,throw=True)
    return z
