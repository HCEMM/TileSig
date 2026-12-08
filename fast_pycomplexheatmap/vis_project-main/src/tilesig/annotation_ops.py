"""Explicit, copying annotation operations over the native renderer.

Python item indices are zero-based. Operations preserve source IDs and style IDs;
R S4 replacement/viewport methods become ordinary functions returning new objects.
"""
import copy
import numpy as np
import pandas as pd
from .annotation import AnnotationBase


def _collection(object):
    from .api import HeatmapAnnotation
    if isinstance(object,HeatmapAnnotation):return object
    if isinstance(object,AnnotationBase):
        result=HeatmapAnnotation(which='row' if object.side in ('left','right') else 'column')
        result.append(object);return result
    raise TypeError('expected an annotation or HeatmapAnnotation')


def _clone(object):
    result=copy.deepcopy(object)
    # Pandas deep copies do not recursively copy object-valued cells.
    for h in _collection(result):
        if h.df is not None:h.df=h.df.map(copy.deepcopy)
    return result


def _bands(h):return getattr(h,'n_tracks',len(h.df.columns) if h.df is not None else 1)


def get_annotation_names(object):return [str(h.label if h.label is not None else f'Annotation {i+1}') for i,h in enumerate(_collection(object))]


def get_annotation(object,name):
    collection=_collection(object);names=get_annotation_names(collection)
    if names.count(str(name))!=1:raise ValueError('annotation name must identify exactly one track')
    return _clone(collection[names.index(str(name))])


def nobs(object):
    counts={len(h.df) for h in _collection(object) if h.df is not None}
    if len(counts)>1:raise ValueError('annotation tracks have different observation lengths')
    return next(iter(counts)) if counts else None


def _indices(selector,index):
    if selector is None:return np.arange(len(index))
    if isinstance(selector,slice):return np.arange(len(index))[selector]
    raw=np.atleast_1d(selector)
    if raw.dtype.kind=='b':
        if len(raw)!=len(index):raise IndexError('boolean selection length must match observations')
        ids=np.flatnonzero(raw)
    elif raw.dtype.kind in 'iu':ids=raw.astype(int)
    else:
        lookup={str(value):i for i,value in enumerate(index)}
        try:ids=np.array([lookup[str(value)] for value in raw],dtype=int)
        except KeyError as e:raise KeyError(f'unknown annotation identifier {e.args[0]}') from e
    if np.any(ids<0) or np.any(ids>=len(index)):raise IndexError('annotation index out of bounds')
    if len(set(ids))!=len(ids):raise ValueError('duplicate annotation observations are not supported')
    return ids


def subset_annotation(object,items=None,tracks=None):
    from .api import HeatmapAnnotation
    source=_collection(object);names=get_annotation_names(source)
    ids=_indices(tracks,pd.Index(names)) if tracks is not None else np.arange(len(source))
    result=HeatmapAnnotation(which=source.which)
    for i in ids:
        h=_clone(source[int(i)])
        if items is not None:
            if h.df is None:raise ValueError('cannot subset observations of an annotation without item data')
            selected=_indices(items,h.df.index);h.df=h.df.iloc[selected].copy()
            if getattr(h,'_graphical_ids',None) is not None:
                h._graphical_ids=h._graphical_ids.reindex(h.df.index.map(str)).copy()
        result.append(h)
    return result if isinstance(object,HeatmapAnnotation) else result[0]


def rename_annotations(object,names):
    from .api import HeatmapAnnotation
    result=_clone(object);collection=_collection(result);old=get_annotation_names(collection)
    if isinstance(names,dict):
        if set(names)-set(old):raise KeyError('unknown annotation names')
        new=[str(names.get(name,name)) for name in old]
    else:new=list(map(str,names))
    if len(new)!=len(old) or len(set(new))!=len(new):raise ValueError('provide unique names for every selected annotation')
    for h,before,after in zip(collection,old,new):
        h.label=after
        if h.df is not None and h.df.shape[1]==1:
            column=h.df.columns[0];h.df=h.df.rename(columns={column:after})
            if hasattr(h,'color_mappings'):h.color_mappings={after:h.color_mappings[column]}
    return result


def concat_annotations(*objects):
    from .api import HeatmapAnnotation
    collections=[_collection(o) for o in objects]
    if not collections:raise ValueError('provide annotations to concatenate')
    if len({c.which for c in collections})!=1:raise ValueError('annotation orientation must agree')
    names=[name for c in collections for name in get_annotation_names(c)]
    if len(set(names))!=len(names):raise ValueError('duplicate annotation names')
    counts={nobs(c) for c in collections}-{None}
    if len(counts)>1:raise ValueError('annotation observation lengths must agree')
    indexed=[h.df.index.map(str) for c in collections for h in c if h.df is not None and not getattr(h,'_positional',False)]
    if indexed and any(set(index)!=set(indexed[0]) for index in indexed):raise ValueError('annotation identifiers must agree')
    result=HeatmapAnnotation(which=collections[0].which)
    for c in collections:
        for source in c:
            h=_clone(source)
            if indexed and h.df is not None and getattr(h,'_positional',False):h._bind_item_ids(indexed[0]);h._positional=False
            result.append(h)
    return result


def attach_annotation(object,annotation,*,side=None):
    from .renderer import ClusterMapPlotter
    if not isinstance(object,ClusterMapPlotter):raise TypeError('attach_annotation currently takes one Heatmap')
    collection=_collection(annotation);side=side or ('right' if collection.which=='row' else 'top')
    if side not in ('left','right','top','bottom') or (side in ('left','right'))!=(collection.which=='row'):raise ValueError('annotation orientation conflicts with side')
    result=copy.copy(object)
    # Restore stable source data if the input has already been drawn/reordered.
    existing=[]
    for i,source in enumerate(object.all_annotations):
        h=_clone(source)
        snapshots=getattr(object,'_annotation_sources',None)
        if snapshots is not None and snapshots[i] is not None:h.df=snapshots[i].map(copy.deepcopy)
        existing.append(h)
    axis=object.df.index if collection.which=='row' else object.df.columns
    # Heatmap.df already includes its explicit permutation. Match constructor
    # attachment by binding new positional data to the pre-permutation input IDs.
    permutation=getattr(object,'_input_row_order' if collection.which=='row' else '_input_col_order',None)
    if permutation is not None and len(permutation)==len(axis) and getattr(object,'_input_applied_to_frame',True):axis=axis[np.argsort(permutation)]
    for source in collection:
        h=_clone(source);h.side=side
        if h.df is not None:
            if len(h.df)!=len(axis):raise ValueError('annotation observations must match heatmap axis length')
            if getattr(h,'_positional',False):h._bind_item_ids(axis);h._positional=False
            elif set(h.df.index.map(str))!=set(axis.map(str)):raise ValueError('annotation identifiers must match heatmap axis')
        existing.append(h)
    result.all_annotations=existing;result._annotation_sources=None
    for direction in ('top','bottom','left','right'):setattr(result,direction+'_annotations',[h for h in existing if h.side==direction])
    return result


def draw_annotation(object,output_path=None,*,items=None,dpi=300,length_mm=180):
    collection=_collection(subset_annotation(object,items=items) if items is not None else object)
    if output_path is not None:return collection.save(output_path,dpi=dpi,length_mm=length_mm)
    return collection._as_plot(dpi=dpi,length_mm=length_mm)._render_svg()[0]


def annotation_size(object,*,dpi=300,length_mm=180):
    p=_collection(object)._as_plot(dpi=dpi,length_mm=length_mm);p._compute_layout()
    thickness=sum(_bands(h)*p._annot_height(h) for h in p.all_annotations)*25.4/p.dpi
    row=_collection(object).which=='row'
    return {'width_mm':thickness if row else length_mm,'height_mm':length_mm if row else thickness}


def resize_annotation(object,*,size):
    if not np.isscalar(size) or not np.isfinite(size) or size<=0:raise ValueError('annotation size must be finite positive mm')
    result=_clone(object);collection=_collection(result)
    if not collection:raise ValueError('annotation collection is empty')
    for h in collection:
        h.height=None;h._fixed_height_mm=float(size)/sum(_bands(t) for t in collection)
    return result


def get_color_mapping_list(object):
    from .style import ColorMapping
    from matplotlib.colors import to_hex
    p=_collection(object)._as_plot(dpi=96);p._compute_layout();result={}
    for name,h in zip(get_annotation_names(object),p.all_annotations):
        if hasattr(h,'color_mappings'):result[name]=copy.deepcopy(h.color_mappings)
        elif hasattr(h,'colors') and h.df is not None:
            maps={}
            for col in h.df:
                values=list(dict.fromkeys(h.df[col].dropna().astype(str)))
                rgb=p._map_colors(np.asarray(values),h.colors)
                if values:maps[str(col)]=ColorMapping(colors={v:to_hex(c[::-1]/255) for v,c in zip(values,np.asarray(rgb))},na_col=getattr(h,'na_col','#BEBEBE'))
            result[name]=maps
    return result


def get_legend_param_list(object):return {name:copy.deepcopy(getattr(h,'_annotation_legend_param',{})) for name,h in zip(get_annotation_names(object),_collection(object))}


def draw_annotation_legend(object,output_path=None,*,dpi=300,**kwargs):
    from .legends import PackedLegends
    from .renderer import ClusterMapPlotter
    p=object if isinstance(object,ClusterMapPlotter) else _collection(object)._as_plot(dpi=dpi)
    p._compute_layout()
    legends=[lg for kind,lg,side in p._last_layout['legend_objects'] if kind=='annotation']
    if not legends:return None
    scene=PackedLegends(*legends,**kwargs)
    if output_path is not None:scene.save(output_path,dpi=dpi)
    return scene


__all__=['get_annotation_names','get_annotation','nobs','subset_annotation','rename_annotations','concat_annotations','attach_annotation','draw_annotation','annotation_size','resize_annotation','get_color_mapping_list','get_legend_param_list','draw_annotation_legend']
