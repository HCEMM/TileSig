"""Explicit optional pheatmap operations; never change native default transforms."""
import numpy as np
import pandas as pd
from .style import ColorMapping


class _BinnedColorMapping(ColorMapping):
    """Left-closed bins used by R ComplexHeatmap's pheatmap translation.

    Native rendering retains its 256-entry LUT resolution. Direct calls have
    exact interval boundaries; displayed transitions are quantized by the LUT.
    """
    def __init__(self,breaks,colors,na_col):
        super().__init__(breaks,list(colors)+[colors[-1]],na_col=na_col)
        self._bin_colors=self.colors[:-1].copy()

    def __call__(self,values,*,bytes=False):
        v=np.asarray(values,dtype=float)
        ids=np.clip(np.searchsorted(self.breaks,v,side='right')-1,0,len(self._bin_colors)-1)
        rgb=np.rint(self._bin_colors[ids]*255).astype(np.uint8)
        rgb=np.where(np.isfinite(v)[...,None],rgb,self.na_color.astype(np.uint8))
        return rgb if bytes else rgb.astype(float)/255


def break_mapping(breaks,colors,kwargs):
    b=np.asarray(breaks,dtype=float)
    if b.ndim!=1 or len(b)<2 or not np.isfinite(b).all() or np.any(np.diff(b)<=0):raise ValueError('breaks must be finite strictly increasing values')
    if colors is None or isinstance(colors,(str,ColorMapping)):raise ValueError('breaks require an explicit color sequence')
    colors=list(colors)
    if len(colors)<2:raise ValueError('breaks require at least two colors')
    if len(b)==len(colors)+1:mapping=_BinnedColorMapping(b,colors,kwargs.get('na_col','#BEBEBE'))
    elif len(b)==len(colors):mapping=ColorMapping(b,colors,na_col=kwargs.get('na_col','#BEBEBE'))
    else:raise ValueError('breaks length must equal color length or color length + 1')
    kwargs.setdefault('vmin',float(b[0]));kwargs.setdefault('vmax',float(b[-1]))
    return mapping


def aggregate_kmeans(mat,k,kwargs,annotation_row,display_numbers):
    if not isinstance(k,(int,np.integer)) or isinstance(k,(bool,np.bool_)) or not 1<=k<=len(mat):raise ValueError('kmeans_k must be an integer between 1 and the input row count')
    if annotation_row is not None or 'left_annotation' in kwargs or 'right_annotation' in kwargs or any(getattr(track,'side',None) in ('left','right') for track in (kwargs.get('annotations') or [])):raise ValueError('kmeans_k cannot aggregate row annotation; annotate the returned centers explicitly')
    if not isinstance(display_numbers,(bool,np.bool_)):raise ValueError('kmeans_k cannot aggregate a custom display_numbers matrix')
    if any(key in kwargs for key in ['row_order','row_labels','row_split','row_cluster_map']):raise ValueError('kmeans_k conflicts with original-row order/labels/splits')
    frame=mat.copy() if isinstance(mat,pd.DataFrame) else pd.DataFrame(mat)
    values=frame.to_numpy(dtype=float)
    if not np.isfinite(values).all():raise ValueError('kmeans_k requires finite numeric input')
    from sklearn.cluster import KMeans
    seed=kwargs.get('random_state',getattr(kwargs.get('config'),'random_state',None))
    fitted=KMeans(n_clusters=int(k),random_state=seed,n_init=10).fit(values)
    labels=fitted.labels_;groups=sorted(np.unique(labels));names={g:f'Cluster: {g+1}, Size: {np.sum(labels==g)}' for g in groups}
    # Use actual group means (also for degenerate/duplicate-center input).
    centers=pd.DataFrame([values[labels==g].mean(axis=0) for g in groups],index=[names[g] for g in groups],columns=frame.columns)
    membership=pd.Series([names[g] for g in labels],index=frame.index,name='cluster')
    return centers,membership


def cell_sizes(frame,cellwidth,cellheight,kwargs):
    cfg=kwargs.get('config')
    for value,axis,count in [(cellwidth,'width',frame.shape[1]),(cellheight,'height',frame.shape[0])]:
        if value is None:continue
        if not np.isscalar(value) or not np.isfinite(value) or value<=0:raise ValueError('cell size must be positive finite points')
        conflicts=[axis,axis+'_mm']+(['output_width'] if axis=='width' else ['autoscale'])
        if any(kwargs.get(k) is not None and kwargs.get(k) is not False for k in conflicts) or any(getattr(cfg,k,None) is not None and getattr(cfg,k,None) is not False for k in conflicts):raise TypeError(f'cell{axis} conflicts with native {axis}/size controls')
        comp=kwargs.get(('col' if axis=='width' else 'row')+'_compression',getattr(cfg,('col' if axis=='width' else 'row')+'_compression',1))
        if comp!=1:raise ValueError('cell size with compression is ambiguous; specify native body size instead')
        kwargs[axis+'_mm']=float(value)*count*25.4/72


def annotation_levels(value,drop):
    if drop is None:return value
    if not isinstance(drop,(bool,np.bool_)):raise TypeError('drop_levels must be boolean')
    if value is None:return value
    frame=pd.DataFrame(value).copy(deep=True)
    if drop:
        for column in frame:
            if isinstance(frame[column].dtype,pd.CategoricalDtype):frame[column]=frame[column].cat.remove_unused_categories()
    return frame


def prepare_callback(kwargs,callback):
    if callback is None:return
    if not callable(callback):raise TypeError('clustering_callback must be callable(linkage, matrix)')
    cfg=kwargs.get('config')
    if any(kwargs.get(axis+'_compression',getattr(cfg,axis+'_compression',1))!=1 for axis in ['row','col']):raise ValueError('clustering_callback cannot be combined with compression')
    for axis,alias in [('row','cluster_rows'),('col','cluster_columns')]:
        enabled=kwargs.get(alias,kwargs.get(axis+'_cluster',getattr(cfg,axis+'_cluster',True)))
        if isinstance(enabled,(bool,np.bool_)) and not enabled:continue
        split=kwargs.get(axis+'_split',getattr(cfg,axis+'_split',None))
        if split is not None and not np.isscalar(split):raise ValueError('clustering_callback cannot be combined with categorical splits')
        kwargs.setdefault(axis+'_split',1 if split is None else split)


def apply_callback(result,mat,kwargs,callback):
    if callback is None:return result
    from .api import Heatmap
    from .dendrograms import Dendrogram
    try:
        result._compute_clustering()
    except ValueError as exc:
        if 'hierarchical' not in str(exc):raise
        raise ValueError('clustering_callback requires a hierarchical algorithm with a full tree') from exc
    values=result._matrix_sorted[np.argsort(result._row_order),:][:,np.argsort(result._col_order)]
    for axis,tree in [('row',result.row_linkage),('col',result.col_linkage)]:
        if tree is None:
            if len(result._row_order if axis=='row' else result._col_order)>1 and getattr(result,axis+'_cluster') and getattr(result,axis+'_split') not in (None,0):raise ValueError('clustering_callback requires a hierarchical algorithm with a full tree')
            continue
        block=values if axis=='row' else values.T
        changed=Dendrogram(callback(tree.copy(),block.copy())).to_linkage()
        if len(changed)+1!=len(block):raise ValueError('callback linkage leaf count must match the matrix axis')
        kwargs[axis+'_linkage_input']=changed
    out=Heatmap(mat,**kwargs);out._compute_clustering()
    return out
