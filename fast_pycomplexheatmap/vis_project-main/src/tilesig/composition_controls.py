"""Explicit composition settings, measured titles and identity-aware queries."""
import copy
import numbers
import numpy as np


KEYS=('direction','gap_mm','layout','main_heatmap','row_title','column_title',
      'row_title_gp','column_title_gp','padding_mm')


def lengths(value,count,label):
    raw=np.asarray(value)
    if raw.dtype.kind not in 'iuf' or raw.ndim>1:
        raise TypeError(label+' must contain real lengths')
    values=np.asarray(value,float)
    if not np.isfinite(values).all() or np.any(values<0):
        raise ValueError(label+' must be finite and nonnegative')
    if values.ndim and len(values)!=count:
        raise ValueError(label+f' must have {count} values')
    return float(values) if values.ndim==0 else values.tolist()


def initialize(group,main_heatmap,row_title,column_title,row_title_gp,column_title_gp,padding_mm):
    from .renderer import ClusterMapPlotter
    from .object_ops import heatmap_names
    from .graphics import validate_gp,_vector
    if main_heatmap is not None:
        if isinstance(main_heatmap,str):
            names=heatmap_names(group)
            if names.count(main_heatmap)!=1:raise ValueError('unknown or ambiguous main_heatmap name')
            main_heatmap=names.index(main_heatmap)
        if isinstance(main_heatmap,(bool,np.bool_)) or not isinstance(main_heatmap,numbers.Integral):
            raise TypeError('main_heatmap must be a zero-based component index or unique name')
        if not 0<=main_heatmap<len(group.heatmaps):raise ValueError('main_heatmap index is out of range')
        if not isinstance(group.heatmaps[main_heatmap],ClusterMapPlotter):raise ValueError('main_heatmap must select a heatmap, not an annotation')
        main_heatmap=int(main_heatmap)
    group.main_heatmap=main_heatmap
    for axis,text,gp in [('row',row_title,row_title_gp),('column',column_title,column_title_gp)]:
        if text is not None and not isinstance(text,str):raise TypeError(axis+'_title must be a string or None')
        if text and ('\n' in text or '\r' in text):raise ValueError('composition titles must be single-line strings')
        gp=validate_gp(gp,{'col','fontsize','fontface','fontfamily'})
        if any(_vector(v,k) for k,v in gp.items()):raise ValueError('composition title gp values must be scalar')
        if 'fontfamily' in gp and (not isinstance(gp['fontfamily'],str) or not gp['fontfamily'].strip()):raise ValueError('title fontfamily must be a nonempty string')
        setattr(group,axis+'_title',text);setattr(group,axis+'_title_gp',gp)
    group.padding_mm=lengths(padding_mm,4,'padding_mm')


def settings(group):
    return {key:copy.deepcopy(getattr(group,key)) for key in KEYS}


def configured(group,overrides):
    from .api import HeatmapList
    unknown=set(overrides)-set(KEYS)
    if unknown:raise TypeError('unsupported composition options: '+', '.join(sorted(unknown)))
    out=HeatmapList(*group.heatmaps,**{**settings(group),**overrides})
    out._decorations=copy.deepcopy(getattr(group,'_decorations',[]))
    return out


def selected_settings(group,indices):
    result=settings(group);indices=list(map(int,indices))
    main=group.main_heatmap
    result['main_heatmap']=indices.index(main) if main in indices else None
    if not np.isscalar(group.gap_mm):
        result['gap_mm']=[float(np.sum(group.gap_mm[min(a,b):max(a,b)])) for a,b in zip(indices,indices[1:])]
    return result


def appended_settings(group,count,direction):
    result=settings(group);result['direction']=direction
    if not np.isscalar(group.gap_mm):result['gap_mm']=list(group.gap_mm)+[4.]*(count-len(group.heatmaps))
    return result


def reference(group):
    from .renderer import ClusterMapPlotter
    if group.main_heatmap is not None:return group.heatmaps[group.main_heatmap]
    return next((h for h in group.heatmaps if isinstance(h,ClusterMapPlotter)),None)


def frame_scene(group,placements,width,height,scenes,ref):
    """Place overall titles outside all child content/legends, then add padding."""
    from .name_layout import envelope,union
    from .graphics import font_face,color
    if not group.row_title and not group.column_title and not np.any(group.padding_mm):
        group._composition_title_nodes=[]
        return placements,width,height,[]
    a=ref._appearance;nodes=[];occupied=[(0,0,width,height)]
    for axis in ('row','column'):
        text=getattr(group,axis+'_title')
        if not text:continue
        gp=getattr(group,axis+'_title_gp');bold,italic=font_face(gp.get('fontface','plain'))
        row=axis=='row'
        bounds=union(occupied)
        node=dict(text=text,x=0. if row else (bounds[0]+bounds[2])/2,y=(bounds[1]+bounds[3])/2 if row else 0.,
            size=a.pt(float(gp.get('fontsize',13.2 if row else 14.4))),anchor='middle',
            rotation=-90 if row else 0,bold=bold,italic=italic,color=color(gp.get('col','black')),
            family=gp.get('fontfamily',a.font_family),component=axis+'_title')
        box=envelope(node,a.font_family)
        node['x' if row else 'y']=bounds[0 if row else 1]-a.mm(2)-box[2 if row else 3]
        nodes.append(node)
        occupied.append(envelope(node,a.font_family))
    bounds=union([(0,0,width,height)]+[envelope(n,a.font_family) for n in nodes])
    padding=[group.padding_mm]*4 if np.isscalar(group.padding_mm) else group.padding_mm
    top,right,bottom,left=map(a.mm,padding)
    dx=left-bounds[0];dy=top-bounds[1]
    group._component_boxes={key:(x+dx,y+dy,w,h) for key,(x,y,w,h) in group._component_boxes.items()}
    for scene in scenes:
        x,y,w,h=scene['box'];scene['box']=(x+dx,y+dy,w,h)
    for node in nodes:
        node['x']+=dx;node['y']+=dy
        x0,y0,x1,y1=envelope(node,a.font_family)
        group._component_boxes[node['component']]=(x0,y0,x1-x0,y1-y0)
    group._composition_title_nodes=nodes
    return [(p,l,tx+dx,ty+dy) for p,l,tx,ty in placements],bounds[2]+dx+right,bounds[3]+dy+bottom,nodes


def query(group,axis,kind,name=None):
    from . import api
    from .renderer import ClusterMapPlotter
    from .object_ops import heatmap_names
    group._scene(render=False)
    fn=getattr(api,axis+'_'+kind)
    children=[(n,h) for n,h in zip(heatmap_names(group),group.heatmaps) if isinstance(h,ClusterMapPlotter)]
    names=[n for n,h in children]
    if name is not None and names.count(str(name))!=1:raise ValueError('unknown or ambiguous heatmap name')
    shared=(axis=='row')==(group.direction=='horizontal')
    if shared:return fn(group._reference)
    if name is not None:return fn(next(h for n,h in children if n==str(name)))
    if len(names)!=len(set(names)):raise ValueError('independent-axis queries require unique heatmap names')
    return {n:fn(h) for n,h in children}
