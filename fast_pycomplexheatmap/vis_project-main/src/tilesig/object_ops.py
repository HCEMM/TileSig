"""Copying object operations over stable input identities and native geometry.

Selections are zero-based; physical lengths explicitly use mm, pt or px.
R viewport/global replacement semantics become explicit Python operations.
"""
import copy
import numpy as np
from .slice_geometry import slice_gaps
import pandas as pd


def copy_all(obj):
    """Independent data, annotation and configuration copy (callbacks retained)."""
    from .api import HeatmapList
    if isinstance(obj,HeatmapList):
        from .composition_controls import settings
        out=HeatmapList(*(copy_all(h) for h in obj.heatmaps),**settings(obj))
        out._decorations=copy.deepcopy(getattr(obj,'_decorations',[]))
        return out
    out=copy.deepcopy(obj)
    for key in ('df','raw_matrix'):
        frame=getattr(out,key,None)
        if isinstance(frame,pd.DataFrame):setattr(out,key,frame.map(copy.deepcopy) if any(t==object for t in frame.dtypes) else frame.copy())
    for h in getattr(out,'all_annotations',[]):
        if h.df is not None:h.df=h.df.map(copy.deepcopy)
    if getattr(out,'_annotation_sources',None) is not None:
        out._annotation_sources=[None if f is None else f.map(copy.deepcopy) for f in out._annotation_sources]
    return out


def select_indices(selector,index):
    """Resolve unique nonempty positions from a slice, boolean mask or IDs."""
    from .annotation_ops import _indices
    index=pd.Index(index)
    if len(set(index.map(str)))!=len(index):raise ValueError('axis identifiers must be unique after string conversion')
    ids=_indices(selector,index)
    if not len(ids):raise ValueError('selection must not be empty')
    return ids


def _restore_annotations(out):
    sources=getattr(out,'_annotation_sources',None)
    if sources is not None:
        for h,frame in zip(out.all_annotations,sources):
            if frame is not None:h.df=frame.map(copy.deepcopy)
    out._annotation_sources=None


def _prune_linkage(z,source_ids,chosen_ids):
    from .dendrograms import Dendrogram
    tree=Dendrogram(z,source_ids);n=len(tree.labels);chosen_ids=tuple(map(str,chosen_ids))
    lookup={v:i for i,v in enumerate(chosen_ids)};nodes={i:(lookup[label],1) for i,label in enumerate(tree.labels) if label in lookup};rows=[];m=len(chosen_ids)
    if len(nodes)!=m:raise ValueError('selected IDs are missing from supplied tree')
    for k,(a,b,height,_) in enumerate(tree.linkage):
        left=nodes.get(int(a));right=nodes.get(int(b))
        if left is not None and right is not None:
            nodes[n+k]=(m+len(rows),left[1]+right[1]);rows.append([left[0],right[0],height,left[1]+right[1]])
        elif left is not None or right is not None:nodes[n+k]=left if left is not None else right
    return np.asarray(rows,dtype=float).reshape(-1,4)


def _cluster_groups(mapping):
    """Normalize the existing engine's three identity-bearing map formats."""
    if isinstance(mapping,pd.DataFrame):
        mapping=pd.Series(mapping.iloc[:,1].values,index=mapping.iloc[:,0].values) if mapping.shape[1]>=2 else mapping.iloc[:,0].copy()
    elif isinstance(mapping,dict):mapping=pd.Series(mapping)
    elif isinstance(mapping,pd.Series):mapping=mapping.copy()
    else:return None
    mapping.index=mapping.index.map(str)
    if not mapping.index.is_unique:raise ValueError('cluster-map source identifiers must be unique')
    return mapping


def _clean_axis_ids(obj,axis):
    # Mirror identity-only filtering/cleaning before normalization/clustering.
    # Do not prepare the owner: that would mutate it and allocate numeric trees.
    frame=obj.df
    if obj.df_filter is not None:
        if obj.label in frame.columns:
            frame=frame.loc[frame[obj.label].astype(str).str.strip().isin(obj.df_filter)].set_index(obj.label)
        else:frame=frame.loc[frame.index.astype(str).str.strip().isin(obj.df_filter)]
    cleaned=frame.apply(pd.to_numeric,errors='coerce').dropna(how='all',axis=0).dropna(how='all',axis=1)
    ids=cleaned.index if axis=='row' else cleaned.columns
    if not len(ids):raise ValueError('selection has no valid numeric observations after filtering/cleaning')
    if len(set(ids.map(str)))!=len(ids):raise ValueError('cleaned source identifiers must be unique')
    return tuple(ids.map(str))


def _logical_axis(obj,axis):
    names=obj.df.index if axis=='row' else obj.df.columns
    hard=getattr(obj,'_hard_order_ids',{}).get(axis)
    if hard is None:return names,np.arange(len(names))
    lookup={str(value):i for i,value in enumerate(names)}
    positions=np.asarray([lookup[value] for value in hard if value in lookup],dtype=int)
    return names[positions],positions


def subset_heatmap(obj,rows=None,columns=None):
    from .renderer import ClusterMapPlotter
    from .annotation_ops import subset_annotation
    if not isinstance(obj,ClusterMapPlotter):raise TypeError('expected one heatmap')
    row_names,row_positions=_logical_axis(obj,'row')
    col_names,col_positions=_logical_axis(obj,'col')
    ri=row_positions[select_indices(rows,row_names)]
    ci=col_positions[select_indices(columns,col_names)]
    out=copy_all(obj)
    from .text_styles import bind_name_ids,transform_name_ids
    bind_name_ids(out)
    from .titles import bind_slice_titles,transform_title_ids
    bind_slice_titles(out)
    from .titles import subset_slice_visuals
    subset_slice_visuals(out,obj.df.index[ri],obj.df.columns[ci])
    _restore_annotations(out)
    out.df=obj.df.iloc[ri,ci].copy();out.raw_matrix=out.df
    if hasattr(out,'_hard_order_ids'):
        out._hard_order_ids={axis:tuple(names.map(str)) if out._hard_order_ids.get(axis) is not None else None
            for axis,names in (('row',out.df.index),('col',out.df.columns))}
    if getattr(out, '_cell_mask', None) is not None:
        out._cell_mask = out._cell_mask.subset(out.df.index, out.df.columns)
    transform_title_ids(out,subset=True)
    transform_name_ids(out,subset=True)
    if getattr(out,'_cell_labels',None) is not None:out._cell_labels.transform(out,subset=True)
    for axis,selected,original in [('row',out.df.index,obj.df.index),('col',out.df.columns,obj.df.columns)]:
        z=out._visual_options.get(axis+'_linkage_input')
        if z is not None:
            # Supplied linkage binds cleaned pre-display source IDs.
            source=getattr(obj,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids',None)
            if source is None:source=_clean_axis_ids(obj,axis)
            out._visual_options[axis+'_linkage_input']=_prune_linkage(z,source,_clean_axis_ids(out,axis))
        mapping=_cluster_groups(getattr(out,axis+'_cluster_map',None))
        if mapping is not None:
            mapping=mapping.reindex(selected.map(str));setattr(out,axis+'_cluster_map',mapping)
            setattr(out,axis+'_split',max(1,len(mapping.drop_duplicates())))
    annotations=[]
    for h in out.all_annotations:
        names=out.df.index if h.side in ('left','right') else out.df.columns
        if h.df is not None:
            if getattr(h,'_positional',False):
                h._bind_item_ids(obj.df.index if h.side in ('left','right') else obj.df.columns);h._positional=False
            h.df.index=h.df.index.map(str)
            if not h.df.index.is_unique:raise ValueError('annotation identifiers must be unique')
            # Named mark/link panels can intentionally describe only selected
            # items. Missing observations remain missing, as in normal drawing.
            h.df=h.df.reindex(names.map(str)).map(copy.deepcopy)
            if getattr(h,'_graphical_ids',None) is not None:h._graphical_ids=h._graphical_ids.reindex(names.map(str)).copy()
        annotations.append(h)
    out.all_annotations=annotations
    for side in ('top','bottom','left','right'):setattr(out,side+'_annotations',[h for h in annotations if h.side==side])
    out._matrix_sorted=out._row_order=out._col_order=out.row_linkage=out.col_linkage=None
    out.row_breaks=[];out.col_breaks=[];out._input_row_order=np.arange(len(out.df));out._input_col_order=np.arange(len(out.df.columns))
    for name in ('_dendrogram_source_row_ids','_dendrogram_source_column_ids','_last_layout'):
        out.__dict__.pop(name,None)
    from .specialized_support import transform_metadata
    transform_metadata(out,subset=True)
    return out


def heatmap_names(obj):
    from .api import HeatmapList,HeatmapAnnotation
    from .annotation_ops import get_annotation_names
    items=obj.heatmaps if isinstance(obj,HeatmapList) else [obj]
    return [str(h.heatmap_name) if not isinstance(h,HeatmapAnnotation) else ' / '.join(get_annotation_names(h)) for h in items]


def get_heatmap(obj,name):
    names=heatmap_names(obj)
    if names.count(str(name))!=1:raise ValueError('unknown or ambiguous heatmap name')
    return copy_all(obj.heatmaps[names.index(str(name))])


def subset_heatmap_list(obj,*,heatmaps=None,rows=None,columns=None):
    from .api import HeatmapList,HeatmapAnnotation
    from .annotation_ops import subset_annotation
    names=heatmap_names(obj)
    # Integer selections remain useful with automatically repeated default names.
    if heatmaps is None:ids=np.arange(len(names))
    else:
        raw=np.atleast_1d(heatmaps) if not isinstance(heatmaps,slice) else None
        if raw is not None and raw.dtype.kind not in 'iub' and any(names.count(str(v))!=1 for v in raw):raise ValueError('unknown or ambiguous heatmap name')
        ids=select_indices(heatmaps,range(len(names)) if raw is not None and raw.dtype.kind in 'iub' or isinstance(heatmaps,slice) else names)
    from .renderer import ClusterMapPlotter
    from .composition_controls import reference,selected_settings
    ref=reference(obj)
    horizontal=obj.direction=='horizontal'
    # Resolve the shared selection exactly once, in reference source order.
    shared=rows if horizontal else columns
    original_axis=None
    if ref is not None:
        axis,_=_logical_axis(ref,'row' if horizontal else 'col')
        permutation=getattr(ref,'_input_row_order' if horizontal else '_input_col_order',None)
        if not getattr(ref,'_input_applied_to_frame',True):
            original_axis=ref.df.index if horizontal else ref.df.columns
        else:
            original_axis=axis[np.argsort(permutation)] if permutation is not None and len(permutation)==len(axis) else axis
        if shared is not None:shared=axis[select_indices(shared,axis)].map(str)
    result=[]
    for i in ids:
        h=obj.heatmaps[int(i)]
        if isinstance(h,HeatmapAnnotation):
            if h.which=='row' and columns is not None or h.which=='column' and rows is not None:raise ValueError('annotation selection conflicts with axis')
            h=copy_all(h)
            if original_axis is not None:
                for track in h:
                    if getattr(track,'_positional',False) and track.df is not None:
                        if len(track.df)!=len(original_axis):raise ValueError('annotation length must match shared source axis')
                        track._bind_item_ids(original_axis);track._positional=False
            result.append(subset_annotation(h,items=shared))
        else:result.append(subset_heatmap(h,shared if horizontal else rows,columns if horizontal else shared))

    return HeatmapList(*result,**selected_settings(obj,ids))


def _new_ids(value,index):
    old=list(map(str,index))
    if value is None:return dict(zip(old,old))
    if isinstance(value,dict):
        if set(map(str,value))!=set(old):raise ValueError('ID mapping must cover the entire axis')
        if len(set(map(str,value)))!=len(value):raise ValueError('ID mapping keys must be unique')
        new={str(k):str(v) for k,v in value.items()}
    else:
        if len(value)!=len(old):raise ValueError('new identifiers must match axis length')
        new=dict(zip(old,map(str,value)))
    if len(set(new.values()))!=len(old):raise ValueError('new identifiers must be unique')
    return new


def rename_heatmap(obj,*,name=None,rows=None,columns=None):
    out=copy_all(obj);maps=[_new_ids(rows,obj.df.index),_new_ids(columns,obj.df.columns)]
    out.df.index=out.df.index.map(lambda x:maps[0][str(x)]);out.df.columns=out.df.columns.map(lambda x:maps[1][str(x)])
    if hasattr(out,'raw_matrix'):out.raw_matrix=out.df
    for i,(axis,key) in enumerate([('row','row_labels'),('col','column_labels')]):
        mapping=maps[i]
        hard=getattr(out,'_hard_order_ids',{}).get(axis)
        if hard is not None:out._hard_order_ids[axis]=tuple(mapping.get(str(x),str(x)) for x in hard)
        children=getattr(out,'_within_children',{}).get(axis)
        if children is not None:
            from .dendrograms import Dendrogram
            out._within_children[axis]=tuple(Dendrogram(t.linkage,
                labels=[mapping.get(str(x),str(x)) for x in t.labels]) for t in children)
        for attr in ([ 'row_names','_dendrogram_source_row_ids'] if i==0 else ['col_names','_dendrogram_source_column_ids']):
            if hasattr(out,attr):setattr(out,attr,np.asarray([mapping.get(str(x),str(x)) for x in getattr(out,attr)]))
        if isinstance(out._visual_options.get(key),dict):out._visual_options[key]={mapping.get(str(k),str(k)):v for k,v in out._visual_options[key].items()}
        groups=_cluster_groups(getattr(out,axis+'_cluster_map',None))
        if groups is not None:
            groups.index=groups.index.map(lambda k:mapping.get(str(k),str(k)));setattr(out,axis+'_cluster_map',groups)
    for j,h in enumerate(out.all_annotations):
        mapping=maps[0 if h.side in ('left','right') else 1]
        if h.df is not None:h.df.index=h.df.index.map(lambda k:mapping.get(str(k),str(k)))
        if getattr(h,'_graphical_ids',None) is not None:h._graphical_ids.index=h._graphical_ids.index.map(lambda k:mapping.get(str(k),str(k)))
        sources=getattr(out,'_annotation_sources',None)
        if sources is not None and sources[j] is not None:sources[j].index=sources[j].index.map(lambda k:mapping.get(str(k),str(k)))
    if out.df_filter is not None and obj.label not in obj.df.columns:
        out.df_filter=[maps[0].get(str(k),str(k)) for k in out.df_filter]
    if name is not None:out.heatmap_name=str(name);out._visual_options['heatmap_name']=str(name)
    from .r_cluster_controls import transform_ids
    transform_ids(out,maps[0],maps[1])
    from .specialized_support import transform_metadata
    transform_metadata(out,row_map=maps[0],column_map=maps[1])
    if getattr(out, '_cell_mask', None) is not None:
        out._cell_mask = out._cell_mask.rename(*maps)
    from .titles import transform_title_ids
    transform_title_ids(out,row_map=maps[0],column_map=maps[1])
    from .text_styles import bind_name_ids,transform_name_ids
    bind_name_ids(out)
    transform_name_ids(out,row_map=maps[0],column_map=maps[1])
    if getattr(out,'_cell_labels',None) is not None:out._cell_labels.transform(out,row_map=maps[0],column_map=maps[1])
    return out


def rename_heatmap_list(obj,names):
    from .api import HeatmapAnnotation
    if len(names)!=len(obj.heatmaps) or len(set(map(str,names)))!=len(names):raise ValueError('names must uniquely identify every list component')
    out=copy_all(obj)
    for i,(h,name) in enumerate(zip(out.heatmaps,names)):
        if isinstance(h,HeatmapAnnotation):raise TypeError('rename annotation tracks with rename_annotations')
        out.heatmaps[i]=rename_heatmap(h,name=name)
    return out


def prepare(obj):
    from .api import HeatmapList
    if isinstance(obj,HeatmapList):obj._scene(render=False)
    else:obj._compute_layout()
    return obj


def make_layout(obj):
    from .api import HeatmapList
    if isinstance(obj,HeatmapList):obj._scene(render=False);return copy.deepcopy(obj._last_layout)
    return copy.deepcopy(obj._compute_layout())


def heatmap_summary(obj):
    from .api import HeatmapList,HeatmapAnnotation
    if isinstance(obj,HeatmapList):return {'direction':obj.direction,'names':heatmap_names(obj),'components':[heatmap_summary(h) for h in obj.heatmaps]}
    if isinstance(obj,HeatmapAnnotation):
        from .annotation_ops import nobs,get_annotation_names
        return {'annotations':get_annotation_names(obj),'observations':nobs(obj)}
    return {'name':obj.heatmap_name,'shape':tuple(obj.df.shape),'prepared':obj._matrix_sorted is not None,'dpi':obj.dpi}


def _mm(value,unit,dpi):
    if unit not in ('mm','pt','px'):raise ValueError('unit must be mm, pt or px')
    if not np.isscalar(value) or not np.isfinite(value) or value<=0:raise ValueError('size must be finite and positive')
    return float(value)*({'mm':1,'pt':25.4/72,'px':25.4/dpi}[unit])


def re_size(obj,*,width=None,height=None,unit='mm',dpi=None,heatmap=None):
    from .api import HeatmapList,HeatmapAnnotation
    from .style import Appearance
    if isinstance(obj,HeatmapList):
        out=copy_all(obj)
        for i,h in enumerate(out.heatmaps):
            if heatmap is None or heatmap_names(out)[i]==str(heatmap):
                if isinstance(h,HeatmapAnnotation):
                    if heatmap is not None:raise TypeError('resize annotation bands with resize_annotation')
                    continue
                out.heatmaps[i]=re_size(h,width=width,height=height,unit=unit,dpi=dpi)
        if heatmap is not None and heatmap_names(out).count(str(heatmap))!=1:raise ValueError('unknown or ambiguous heatmap name')
        return out
    out=copy_all(obj);out._compute_layout();old=out._last_layout
    if getattr(out,'_r_component_constraints',None):
        out._r_component_constraints=dict(out._r_component_constraints)
        if width is not None:out._r_component_constraints.pop('width',None)
        if height is not None:out._r_component_constraints.pop('height',None)
    new_dpi=out.dpi if dpi is None else float(dpi)
    if not np.isfinite(new_dpi) or new_dpi<=0:raise ValueError('dpi must be finite and positive')
    w=old['heatmap_w']/out.dpi*25.4 if width is None else _mm(width,unit,new_dpi)
    h=old['heatmap_h']/out.dpi*25.4 if height is None else _mm(height,unit,new_dpi)
    out.dpi=new_dpi;out._appearance=Appearance(new_dpi,w,out._appearance.font_family)
    out._visual_options['dpi']=new_dpi;out._shared_body=(w/25.4*new_dpi,h/25.4*new_dpi)
    return out


def _isolate_annotation_band(out,target,label):
    """Split a simple multi-band source, retaining each band's source snapshot."""
    from .annotation import SimpleAnnotation
    columns=list(target.df.columns) if target.df is not None else []
    bands=getattr(target,'n_tracks',len(columns) if columns else 1)
    if bands<=1:return target
    if not isinstance(target,SimpleAnnotation):raise ValueError('resize multi-band custom annotations through their own size options')
    selected=[col for col in columns if str(col)==label]
    if len(selected)!=1:raise ValueError('select an individual annotation column for band resizing')
    index=next(i for i,h in enumerate(out.all_annotations) if h is target)
    sources=getattr(out,'_annotation_sources',None);pieces=[];snapshots=[];chosen=None
    for col in columns:
        h=copy.deepcopy(target);h.df=target.df[[col]].map(copy.deepcopy);h.label=str(col)
        if hasattr(h,'color_mappings'):h.color_mappings={col:copy.deepcopy(target.color_mappings[col])}
        pieces.append(h)
        if sources is not None:snapshots.append(None if sources[index] is None else sources[index][[col]].map(copy.deepcopy))
        if col==selected[0]:chosen=h
    out.all_annotations[index:index+1]=pieces
    if sources is not None:sources[index:index+1]=snapshots
    for side in ('top','bottom','left','right'):setattr(out,side+'_annotations',[h for h in out.all_annotations if h.side==side])
    return chosen


def set_component_width(obj,name,value,unit='mm'):return _set_component(obj,name,value,'width',unit)
def set_component_height(obj,name,value,unit='mm'):return _set_component(obj,name,value,'height',unit)
def _set_component(obj,name,value,axis,unit):
    from .decorations import components
    if name=='heatmap_body':return re_size(obj,unit=unit,**{axis:value})
    out=copy_all(obj);out._compute_layout();mm=_mm(value,unit,out.dpi)
    if name not in components(out):raise KeyError(name)
    if name=='row_dend' and axis=='width':out._visual_options['row_dend_width_mm']=mm
    elif name=='column_dend' and axis=='height':out._visual_options['column_dend_height_mm']=mm
    elif '_annotation:' in name:
        side,label=name.split('_annotation:',1)
        if (axis=='width')!=(side in ('left','right')):raise ValueError('annotation setter must change band thickness')
        matches=[h for h in getattr(out,side+'_annotations') if str(h.label)==label or h.df is not None and label in map(str,h.df.columns)]
        if len(matches)!=1:raise ValueError('annotation component is ambiguous')
        target=_isolate_annotation_band(out,matches[0],label)
        target.height=None;target._fixed_height_mm=mm
    else:raise ValueError('unsupported component setter; use explicit font/legend options')
    return out


def width(obj,unit='mm'):
    from .decorations import ht_size
    return ht_size(obj)['width_mm']*{'mm':1,'pt':72/25.4,'px':_dpi(obj)/25.4}[unit]

def height(obj,unit='mm'):
    from .decorations import ht_size
    return ht_size(obj)['height_mm']*{'mm':1,'pt':72/25.4,'px':_dpi(obj)/25.4}[unit]

def _dpi(obj):
    from .api import HeatmapList
    return obj._reference.dpi if isinstance(obj,HeatmapList) else obj.dpi


def get_component(obj,name='heatmap_body'):
    from .decorations import components
    prepare(obj);x,y,w,h=components(obj)[name];dpi=_dpi(obj)
    return dict(x_px=x,y_px=y,width_px=w,height_px=h,width_mm=w/dpi*25.4,height_mm=h/dpi*25.4)


def draw_component(obj,name='heatmap_body',output_path=None,fmt=None):
    """Export a body, label/title, dendrogram or automatic legend component."""
    from .api import _save_ops,_ops_svg
    from .pdf_renderer import PdfSink
    from .appearance import _text,write_blocks,FontSink
    from .decorations import components
    prepare(obj)
    if getattr(obj,'_reference',None) is not None:raise ValueError('select a named heatmap before standalone component export')
    x,y,w,h=components(obj)[name]
    if w<=0 or h<=0:raise ValueError('component has no visible extent')
    raw_sink=PdfSink();a=obj._appearance;l=obj._last_layout
    sink=FontSink(raw_sink,a.font_family,obj)
    pad=0 if name=='heatmap_body' else a.mm(1)
    from html import escape
    sink.write(f'<g font-family="{escape(a.font_family,quote=True)}" transform="translate({pad-x},{pad-y})">')
    if name=='heatmap_body':write_blocks(obj,sink,x,y,l['cell_w'],l['cell_h'])
    elif name in ('row_names','column_names','row_title','column_title'):
        nodes=l['row_name_nodes'] if name=='row_names' else l['column_name_nodes'] if name=='column_names' else [n for n in l['title_nodes'] if n['component']==name]
        from .titles import draw_title
        for n in nodes:draw_title(obj,sink,n)
    elif name in ('row_dend','column_dend'):
        row=name=='row_dend'
        from .graphics import color,gp_value
        from .tree_styles import branch_options
        gp=obj._dend_gp['row' if row else 'column']
        sink.write(f'<g stroke="{color(gp_value(gp,"col",0,"black"))}" stroke-width="{a.pt(gp_value(gp,"lwd",0,.75))}" fill="none">')
        dx,dy,dw,dh=l['row_dend_box' if row else 'column_dend_box']
        obj._write_dendro_paths(sink,obj._display_row_linkage if row else obj._display_col_linkage,dw,dh,obj.row_dend_side if row else obj.column_dend_side,dx,dy,cell_size=l['cell_h' if row else 'cell_w'],breaks=obj.row_breaks if row else obj.col_breaks,gap_pixels=slice_gaps(obj,'row' if row else 'column'),**branch_options(obj,"row" if row else "column"))
        sink.write('</g>')
    elif '_legend' in name:
        kinds={id(lg):kind+'_legend' for kind,lg,_ in l['legend_objects']};counts={}
        for scene in l['legend_scenes']:
            sx,sy,_,_=scene['box']
            for lg,(_,dx,dy,item) in zip(scene['packed'].legends,scene['layout']['items']):
                kind=kinds[id(lg)];number=counts.get(kind,0);counts[kind]=number+1
                if name in (kind,f'{kind}:{number}'):lg._draw(sink,sx+dx,sy+dy,a,item)
    else:raise ValueError('unsupported standalone component; use its native annotation export')
    from .decorations import render_decorations
    render_decorations(obj,sink,only=name)
    sink.write('</g>');w,h=int(np.ceil(w+2*pad)),int(np.ceil(h+2*pad))
    if output_path is not None:return _save_ops(raw_sink,w,h,obj.dpi,a.font_family,output_path,fmt)
    return _ops_svg(raw_sink,w,h,obj.dpi,a.font_family)


def component_position(obj,name,x,y,unit='mm'):
    """Normalized component coordinates to explicit parent-canvas coordinates."""
    from .decorations import components
    prepare(obj)
    if unit not in ('mm','pt','px'):raise ValueError('unit must be mm, pt or px')
    if not np.isfinite([x,y]).all():raise ValueError('coordinates must be finite')
    bx,by,w,h=components(obj)[name];scale={'mm':25.4/_dpi(obj),'pt':72/_dpi(obj),'px':1}[unit]
    return (bx+x*w)*scale,(by+y*h)*scale


def intrinsic_size(obj,*,dpi=300,length_mm=40,unit='mm'):
    """Measure a native text box or annotation axis with explicit length/DPI."""
    from .axes import AnnotationAxis
    from .style import Appearance
    if not np.isfinite(dpi) or dpi<=0:raise ValueError('dpi must be finite and positive')
    if unit not in ('mm','pt','px'):raise ValueError('unit must be mm, pt or px')
    if isinstance(obj,AnnotationAxis):
        a=Appearance(dpi);length=_mm(length_mm,'mm',dpi);thickness=max(a.mm(1),obj.padding(a)+a.mm(1))/dpi*25.4
        w,h=(length,thickness) if obj.side in ('top','bottom') else (thickness,length)
    else:w,h=obj.measure(dpi=dpi,unit='mm')
    scale={'mm':1,'pt':72/25.4,'px':dpi/25.4}[unit]
    return {f'width_{unit}':w*scale,f'height_{unit}':h*scale}


def is_abs_unit(value,unit='mm'):
    return unit in ('mm','cm','pt','px','in','inches') and np.isscalar(value) and isinstance(value,(int,float,np.number)) and bool(np.isfinite(value))


def subset_no(obj,indices=None):
    """R's explicit non-subsetting identity helper."""
    return obj


def gt_render(text,**kwargs):
    """Native styled text segments; R gridtext HTML/Markdown is not parsed."""
    from .text_boxes import TextBox
    return TextBox(text,**kwargs)


def subset_textbox(obj,indices):
    from .graphics import gp_value
    ids=select_indices(indices,range(len(obj.text)));out=copy.deepcopy(obj)
    out.text=[obj.text[i] for i in ids]
    out.gp={key:[gp_value(obj.gp,key,int(i)) for i in ids] for key in obj.gp}
    return out


def concat_color_mappings(*objects,name=None):
    from .style import ColorMapping
    from matplotlib.colors import to_hex
    if not objects or any(not isinstance(o,ColorMapping) or not o.is_categorical for o in objects):raise ValueError('only nonempty categorical color mappings can be concatenated')
    colors={}
    for obj in objects:
        for label,rgb in zip(obj.levels,obj.colors):colors.setdefault(label,to_hex(rgb))
    return ColorMapping(colors=colors,name=name,na_col=to_hex(objects[0].na_color/255))


def rename_sets(obj,names):
    from .sets import set_name
    old=set_name(obj);mapping=_new_ids(names,pd.Index(old));out=copy_all(obj)
    out.membership.columns=[mapping[str(k)] for k in old]
    return out


__all__=['copy_all','select_indices','subset_heatmap','subset_heatmap_list','heatmap_names','get_heatmap','rename_heatmap','rename_heatmap_list','prepare','make_layout','heatmap_summary','re_size','set_component_width','set_component_height','width','height','get_component','draw_component','component_position','intrinsic_size','is_abs_unit','subset_no','gt_render','subset_textbox','concat_color_mappings','rename_sets']
