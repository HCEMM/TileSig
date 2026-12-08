"""Measured shared names and external legends for native heatmap groups."""
import numpy as np

from .legends import PackedLegends
from .name_layout import union


def shared_view(p,ref,index,heatmap_indices,horizontal,count):
    """Change only the private composed view; caller-owned children stay intact."""
    p._composition_no_legends=True
    if not heatmap_indices:return
    axis='row' if horizontal else 'column'
    side=ref.row_names_side if horizontal else ref.column_names_side
    owner=count-1 if side in ('right','bottom') else 0
    setattr(p,'show_rownames' if horizontal else 'show_colnames',
            bool(index==owner and (ref.show_rownames if horizontal else ref.show_colnames)))
    setattr(p,axis+'_names_side',side)
    setattr(p,axis+'_names_rot',ref.row_names_rot if horizontal else ref.column_names_rot)
    p.label_policy=ref.label_policy
    if horizontal:p._default_row_fontsize_pt=getattr(ref,'_default_row_fontsize_pt',12)
    for key in (('row_fontsize','row_labels') if horizontal else ('col_fontsize','column_labels')):
        if key in ref._visual_options:p._visual_options[key]=ref._visual_options[key]
        else:p._visual_options.pop(key,None)
    for key in (axis+'_names_gp',axis+'_names_centered','row_names_max_width_mm' if horizontal else 'column_names_max_height_mm'):
        if key in ref._visual_options:p._visual_options[key]=ref._visual_options[key]
        else:p._visual_options.pop(key,None)
    p._name_gp={**p._name_gp,axis:ref._name_gp[axis]}
    if axis in getattr(ref,'_name_gp_positions',{}):p._name_gp_positions={**getattr(p,'_name_gp_positions',{}),axis:ref._name_gp_positions[axis]}
    tree_side=ref.row_dend_side if horizontal else ref.column_dend_side
    tree_owner=0 if tree_side in ('left','top') else count-1
    setattr(p,'row_dendro' if horizontal else 'col_dendro',index==tree_owner and (ref.row_dendro if horizontal else ref.col_dendro))
    setattr(p,axis+'_dend_side',tree_side)
    p._dend_gp={**p._dend_gp,axis:ref._dend_gp[axis]}
    p._dend_node_gp={**p._dend_node_gp,axis:ref._dend_node_gp[axis]}
    # A shared-axis tree belongs to the reference panel even when another
    # panel owns its drawing side. Reusing it also avoids reclustering that
    # other panel's unrelated features.
    key='row' if horizontal else 'col'
    p._shared_display_linkages={key:getattr(ref,'_display_'+key+'_linkage')}
    p._shared_dend_options={key:dict(power=ref.dendro_power,
                                   separator=getattr(ref,'_show_parent_dend_line',None))}
    size_key='row_dend_width_mm' if horizontal else 'column_dend_height_mm'
    p._visual_options[size_key]=ref._visual_options.get(size_key)
    title_side=ref._visual_options.get(axis+'_title_side','left' if horizontal else 'top')
    title_owner=count-1 if title_side in ('right','bottom') else 0
    for key in (axis+'_title_side',axis+'_title_rot',axis+'_title_gp'):
        if key in ref._visual_options:p._visual_options[key]=ref._visual_options[key]
        else:p._visual_options.pop(key,None)
    p._title_gp={**p._title_gp,axis:ref._title_gp[axis]}
    p._visual_options[axis+'_title']=ref._visual_options.get(axis+'_title') if index==title_owner else ''
    if not horizontal:p.show_cluster_labels=index==0 and ref.show_cluster_labels
    labels=getattr(ref,'_row_cluster_labels' if horizontal else '_col_cluster_labels',None)
    if labels is not None:setattr(p,'_row_cluster_labels' if horizontal else '_col_cluster_labels',labels)
    key='row' if horizontal else 'col';p._explicit_splits=set(getattr(p,'_explicit_splits',()))
    if key in getattr(ref,'_explicit_splits',()):p._explicit_splits.add(key)
    else:p._explicit_splits.discard(key)
    if axis in getattr(ref,'_slice_title_bindings',{}):
        p._slice_title_bindings={**getattr(p,'_slice_title_bindings',{}),axis:ref._slice_title_bindings[axis]}


def _freeze(value):
    """Full legend state, including the color domain; title equality is insufficient."""
    from .style import ColorMapping
    if isinstance(value,ColorMapping):return ('ColorMapping',_freeze({k:v for k,v in vars(value).items() if k!='name'}))
    if isinstance(value,np.ndarray):return ('array',str(value.dtype),value.shape,_freeze(value.tolist()))
    if isinstance(value,dict):return tuple(sorted((str(k),_freeze(v)) for k,v in value.items()))
    if isinstance(value,(tuple,list)):return tuple(_freeze(v) for v in value)
    if hasattr(value,'__dict__') and not callable(value):return (type(value).__name__,_freeze(vars(value)))
    if callable(value):return ('callback',id(value))
    return value


def external_legends(group,placements,width,height,ref):
    """Pack outside the complete group and publish translated component boxes."""
    a=ref._appearance;by_side={};seen={}
    for i,(p,l,tx,ty) in enumerate(placements):
        for kind,lg,side in l['legend_objects']:
            key=(kind,side,_freeze(vars(lg)))
            if key in seen:seen[key]['owners'].append((i,kind));continue
            item=dict(legend=lg,owners=[(i,kind)])
            seen[key]=item;by_side.setdefault(side,[]).append(item)
    scenes=[]
    for side,items in by_side.items():
        horizontal=side in ('top','bottom')
        limits={}
        for param in ('legend_max_width_mm','legend_max_height_mm'):
            values=[p._visual_options[param] for p,_,_,_ in placements if p._visual_options.get(param) is not None]
            if values:limits['max_width' if 'width' in param else 'max_height']=min(values)
        limits.setdefault('max_width' if horizontal else 'max_height',max(60,(width if horizontal else height)*25.4/ref.dpi))
        packed=PackedLegends(*(item['legend'] for item in items),direction='horizontal' if horizontal else 'vertical',**limits)
        layout=packed._layout(a,padding_mm=0)
        scenes.append(dict(side=side,packed=packed,layout=layout,items=items))
    bounds=(0.,0.,width,height);bodies=[(l['heatmap_x']+tx,l['heatmap_y']+ty,l['heatmap_x']+tx+l['heatmap_w'],l['heatmap_y']+ty+l['heatmap_h']) for p,l,tx,ty in placements]
    body=union(bodies);placed=[]
    for scene in sorted(scenes,key=lambda s:s['side'] in ('top','bottom')):
        side=scene['side'];sw=scene['layout']['width'];sh=scene['layout']['height']
        if side in ('left','right'):
            sx=-a.mm(2)-sw if side=='left' else width+a.mm(2)
            sy=(body[1]+body[3]-sh)/2
        else:
            ext=union([bounds]+placed)
            sx=(body[0]+body[2]-sw)/2
            sy=ext[1]-a.mm(2)-sh if side=='top' else ext[3]+a.mm(2)
        scene['box']=(sx,sy,sw,sh);placed.append((sx,sy,sx+sw,sy+sh))
    ext=union([bounds]+placed);dx=max(0.,a.mm(2)-ext[0]);dy=max(0.,a.mm(2)-ext[1])
    group._component_boxes={k:(x+dx,y+dy,w,h) for k,(x,y,w,h) in group._component_boxes.items()}
    from .object_ops import heatmap_names
    names=heatmap_names(group);legend_boxes={}
    for scene in scenes:
        sx,sy,sw,sh=scene['box'];scene['box']=(sx+dx,sy+dy,sw,sh)
        for item,(_,lx,ly,layout) in zip(scene['items'],scene['layout']['items']):
            box=(sx+dx+lx,sy+dy+ly,layout['width'],layout['height'])
            for i,kind in item['owners']:legend_boxes.setdefault((i,kind+'_legend'),[]).append(box)
    for (i,kind),boxes in legend_boxes.items():
        extbox=union((x,y,x+w,y+h) for x,y,w,h in boxes)
        aliases=[str(i)]+([names[i]] if names.count(names[i])==1 else [])
        for alias in aliases:
            group._component_boxes[f'{alias}/{kind}']=(extbox[0],extbox[1],extbox[2]-extbox[0],extbox[3]-extbox[1])
            for j,box in enumerate(boxes):group._component_boxes[f'{alias}/{kind}:{j}']=box
    placements=[(p,l,tx+dx,ty+dy) for p,l,tx,ty in placements]
    return placements,ext[2]+dx+a.mm(2),ext[3]+dy+a.mm(2),scenes
