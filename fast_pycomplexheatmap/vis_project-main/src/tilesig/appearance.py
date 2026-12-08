"""R-like physical layout over the unchanged numerical heatmap engine."""
import base64
import copy
import io
import math
import os
from pathlib import Path
import warnings
from xml.sax.saxutils import escape

import cv2
import numpy as np
from .slice_geometry import slice_gaps
import pandas as pd

from .annotation import SimpleAnnotation
from .style import Appearance, ColorMapping, text_width


def initialize(plotter, options):
    p=plotter
    p.style=options.get('style','complexheatmap')
    if p.style not in ('complexheatmap','legacy'):
        raise ValueError('style must be complexheatmap or legacy')
    p._visual_options=dict(options)
    p.dpi=float(300 if options.get('dpi') is None else options['dpi'])
    if not np.isfinite(p.dpi) or p.dpi<=0:raise ValueError('dpi must be positive and finite')
    if options.get('width_mm') is not None and options.get('output_width') is not None:
        raise ValueError('width_mm and output_width cannot both specify the body width')
    width_mm=float(180 if options.get('width_mm') is None else options['width_mm'])
    if not np.isfinite(width_mm) or width_mm<=0:raise ValueError('width_mm must be positive and finite')
    from .style import resolved_font_family
    p._requested_font_family=options.get('font_family','DejaVu Sans')
    p._appearance=Appearance(p.dpi,width_mm,resolved_font_family(p._requested_font_family))
    p._font_fallback_reported=False
    p.heatmap_name=str('matrix' if options.get('heatmap_name') is None else options['heatmap_name'])
    p.show_heatmap_legend=bool(options.get('show_heatmap_legend',True))
    p.row_title=options.get('row_title')
    p.column_title=options.get('column_title')
    p.row_names_side=options.get('row_names_side','right')
    p.column_names_side=options.get('column_names_side','bottom')
    if p.row_names_side not in ('left','right'):raise ValueError('row_names_side must be left or right')
    if p.column_names_side not in ('top','bottom'):raise ValueError('column_names_side must be top or bottom')
    p.row_names_rot=float(options.get('row_names_rot',0))
    p.column_names_rot=float(options.get('column_names_rot',90))
    from .graphics import validate_gp
    p._dend_gp={}
    for axis in ('row','column'):
        gp=validate_gp(options.get(axis+'_dend_gp'),{'col','lwd'})
        p._dend_gp[axis]=gp
    from .tree_styles import validate_nodes
    p._dend_node_gp={axis:validate_nodes(options.get(axis+'_dend_node_gp')) for axis in ('row','column')}
    if not np.isfinite([p.row_names_rot,p.column_names_rot]).all():raise ValueError('name rotations must be finite')
    p.row_dend_side=options.get('row_dend_side','left')
    p.column_dend_side=options.get('column_dend_side','top')
    if p.row_dend_side not in ('left','right') or p.column_dend_side not in ('top','bottom'):raise ValueError('invalid dendrogram side')
    p.label_policy=options.get('label_policy','auto')
    if p.label_policy not in ('auto','all'):raise ValueError('label_policy must be auto or all')
    p.max_canvas_pixels=int(options.get('max_canvas_pixels',20_000_000))
    p.max_canvas_dimension=int(options.get('max_canvas_dimension',10_000))
    if min(p.max_canvas_pixels,p.max_canvas_dimension)<=0:raise ValueError('canvas budgets must be positive')
    p._annotation_sources=None
    from .text_styles import initialize as initialize_text_styles
    initialize_text_styles(p)
    p._body_border_gp=validate_gp(options.get('body_border_gp'),{'col','lwd'})
    p._rect_gp=validate_gp(options.get('rect_gp'),{'col','lwd'})
    for gp in (p._body_border_gp,p._rect_gp):
        if any(isinstance(v,(list,tuple,np.ndarray)) for v in gp.values()):raise ValueError('rectangle gp uses one uniform style')
    for new,old in [('row_gap_mm','row_split_gap'),('column_gap_mm','col_split_gap')]:
        if options.get(new) is not None and options.get(old) is not None:raise ValueError(f'{new} and {old} conflict; choose one')


def prepare(p):
    from .text_styles import bind_name_ids
    bind_name_ids(p)
    if p._annotation_sources is None:
        # Private copies keep both caller-owned objects and later exports stable.
        originals=p.all_annotations
        copies=[]
        for ha in originals:
            h=copy.copy(ha)
            if getattr(ha,'df',None) is not None:
                h.df=ha.df.copy(deep=True)
                if getattr(ha,'_positional',False):
                    names=p.df.index if ha.side in ('left','right') else p.df.columns
                    if len(h.df)!=len(names):raise ValueError('positional annotation length does not match heatmap axis')
                    h._bind_item_ids(names)
                else:h.df.index=h.df.index.map(str)
            copies.append(h)
        p.all_annotations=copies
        for side in ('top','bottom','left','right'):
            setattr(p,side+'_annotations',[h for h in copies if h.side==side])
        p._annotation_sources=[None if h.df is None else h.df.copy(deep=True) for h in copies]
    p._compute_clustering()
    # Reconstruct views from stable identifiers, not from previously permuted views.
    for ha,source in zip(p.all_annotations,p._annotation_sources):
        if source is None:continue
        names=p.row_names if ha.side in ('left','right') else p.col_names
        ha.df=source.reindex(pd.Index(names).map(str)).copy()


def _label_indices(n,cell,font,policy):
    if policy=='all':return np.arange(n)
    step=max(1,int(math.ceil(font*1.15/max(cell,1e-12))))
    return np.arange(0,n,step)


def label_text(p,axis,i):
    names=p.row_names if axis=='row' else p.col_names
    labels=p._visual_options.get('row_labels' if axis=='row' else 'column_labels')
    if labels is None:return str(names[i])
    if isinstance(labels,dict):return str(labels.get(str(names[i]),names[i]))
    original=p.df.index if axis=='row' else p.df.columns
    lookup=dict(zip(original.map(str),labels))
    return str(lookup.get(str(names[i]),names[i]))


def compute_layout(p):
    from .r_layout_controls import constrained_layout
    return constrained_layout(p,_compute_layout_native)


def _compute_layout_native(p):
    prepare(p)
    a=p._appearance
    if not p._font_fallback_reported and p._requested_font_family.casefold()!=a.font_family.casefold():
        warnings.warn(f'font family {p._requested_font_family!r} resolves to {a.font_family!r}; using the resolved family for measurements and all exports',UserWarning,stacklevel=2)
        p._font_fallback_reported=True
    if getattr(p,'_category_colors',None) is not None:
        p._category_colors=dict(p._category_colors)
        p._category_colors[0]=p._visual_options.get('na_col','#BEBEBE')
    nr,nc=p._matrix_sorted.shape
    opt=p._visual_options
    body_w=float(opt['output_width']) if opt.get('output_width') is not None else a.mm(a.body_width_mm)
    if hasattr(p,"_shared_body"):
        body_w,body_h=p._shared_body
    elif p.autoscale:
        ar=p.aspect_ratio or 1
        cw=max(1,round(nr/(ar*nc))) if nr>ar*nc else 1
        ch=max(1,round(ar*nc/nr)) if nr<=ar*nc else 1
        k=max(1,math.ceil(body_w/(nc*cw)))
        body_w=min(float(p.autoscale_max_width),float(nc*cw*k))
        body_h=nr*ch*k
    else:body_h=a.mm(opt['height_mm']) if opt.get('height_mm') is not None else body_w*(p.aspect_ratio or .75)
    if p.autoscale and opt.get('height_mm') is not None:raise ValueError('height_mm conflicts with autoscale')
    if not np.isfinite([body_w,body_h]).all() or body_w<=0 or body_h<=0:raise ValueError('heatmap body dimensions must be positive and finite')
    p.col_gap_pixels=a.mm(1) if opt.get('col_split_gap') is None else float(opt['col_split_gap'])*10
    p.row_gap_pixels=a.mm(1) if opt.get('row_split_gap') is None else float(opt['row_split_gap'])*10
    from .slice_geometry import configure,gap_total
    rg=configure(p,'row',opt.get('row_gap_mm'),p.row_breaks)
    cg=configure(p,'column',opt.get('column_gap_mm'),p.col_breaks)
    if p._rect_gp:
        p.heatmap_element_border=p._rect_gp.get('col') is not None
        p.heatmap_element_border_color=p._rect_gp.get('col') or '#000000'
        p.heatmap_element_border_width=a.pt(float(p._rect_gp.get('lwd',.75)))
    if not np.isfinite([p.col_gap_pixels,p.row_gap_pixels]).all() or min(p.col_gap_pixels,p.row_gap_pixels)<0:raise ValueError('slice gaps must be finite and nonnegative')
    if gap_total(cg,len(p.col_breaks))>=body_w or gap_total(rg,len(p.row_breaks))>=body_h:
        raise ValueError('slice gaps exceed the heatmap body; increase width_mm/output_width or reduce row_split_gap/col_split_gap')
    p._annot_gap_px=a.pt(1)
    p._cell_w=max(1e-12,(body_w-gap_total(cg,len(p.col_breaks)))/nc)
    p._cell_h=max(1e-12,(body_h-gap_total(rg,len(p.row_breaks)))/nr)
    p._font_ref=a.pt(10);p._font_min=1;p._border_scale=1
    p._phys_short=min(body_w,body_h)
    for key,pt in [('row_fontsize',getattr(p,'_default_row_fontsize_pt',12)),('col_fontsize',12),('legend_fontsize',10),('scoring_fontsize',10),('cluster_label_fontsize',10)]:
        setattr(p,key,float(opt[key]) if opt.get(key) is not None else a.pt(pt))
        if not np.isfinite(getattr(p,key)) or getattr(p,key)<0:raise ValueError(f'{key} must be finite and nonnegative')
    # Annotation explicit heights/font sizes retain their existing pixel units.
    def thickness(side):
        from .annotation_layout import thickness as band_thickness
        return band_thickness(p,getattr(p,side+'_annotations'))
    top,bottom,left,right=(thickness(s) for s in ('top','bottom','left','right'))
    gap=a.mm(1);pad=a.mm(2)
    axis_space=dict(left=0.,right=0.,top=0.,bottom=0.)
    for ha in p.all_annotations:
        if hasattr(ha,'axis_padding'):
            for side,extent in ha.axis_padding(p).items():axis_space[side]=max(axis_space[side],extent)
    dend_sizes=[6 if opt.get(k) is None else float(opt[k]) for k in ('row_dend_width_mm','column_dend_height_mm')]
    if not np.isfinite(dend_sizes).all() or min(dend_sizes)<0:raise ValueError('dendrogram dimensions must be finite and nonnegative')
    from .parent_dendrogram import display_linkage
    p._display_row_linkage=display_linkage(p,'row') if p.row_dendro and dend_sizes[0] else None
    p._display_col_linkage=display_linkage(p,'col') if p.col_dendro and dend_sizes[1] else None
    rd=a.mm(dend_sizes[0]) if p.row_dendro and p._display_row_linkage is not None else 0
    cd=a.mm(dend_sizes[1]) if p.col_dendro and p._display_col_linkage is not None else 0
    from .tree_styles import marker_padding
    rp=marker_padding(p,'row') if rd else 0.
    cp=marker_padding(p,'column') if cd else 0.
    if rp:
        axis_space['top']=max(axis_space['top'],rp);axis_space['bottom']=max(axis_space['bottom'],rp)
    if cp:
        axis_space['left']=max(axis_space['left'],cp);axis_space['right']=max(axis_space['right'],cp)
    dendro_gap=a.mm(.5)
    left_extent=left+(gap if left else 0)+((rd+2*rp+dendro_gap) if rd and p.row_dend_side=='left' else 0)
    right_extent=right+(gap if right else 0)+((rd+2*rp+dendro_gap) if rd and p.row_dend_side=='right' else 0)
    top_extent=top+(gap if top else 0)+((cd+2*cp+dendro_gap) if cd and p.column_dend_side=='top' else 0)
    bottom_extent=bottom+(gap if bottom else 0)+((cd+2*cp+dendro_gap) if cd and p.column_dend_side=='bottom' else 0)
    from .name_layout import track,move,envelope,union
    rids,row_nodes,rnw=track(p,'row',p._cell_h,p.row_breaks,slice_gaps(p,'row'),label_text)
    cids,col_nodes,cnh=track(p,'col',p._cell_w,p.col_breaks,slice_gaps(p,'column'),label_text)
    inside_names=bool(getattr(p,'_row_names_before_annotation',False) and rnw)
    p._annotation_offsets={'left':0.,'right':0.}
    if inside_names:
        p._annotation_offsets[p.row_names_side]=rnw+gap
        if p.row_names_side=='left':left_extent+=rnw+gap
        else:right_extent+=rnw+gap
    if len(rids) and len(rids)<nr:warnings.warn(f'dense row labels: showing {len(rids)} of {nr}; label_policy="all" shows every name',UserWarning,stacklevel=2)
    if len(cids) and len(cids)<nc:warnings.warn(f'dense column labels: showing {len(cids)} of {nc}; label_policy="all" shows every name',UserWarning,stacklevel=2)
    title_h=0
    title_w=0
    # Existing annotation implementations draw track labels beside their bands.
    track_label_w=max((text_width(c,a.pt(10),family=a.font_family) for h in p.top_annotations if not isinstance(h,SimpleAnnotation) for c in (h.df.columns if h.df is not None else [h.label or ''])),default=0)
    x=pad+title_w+max(left_extent,track_label_w+gap)
    x+=axis_space['left']
    y=pad+max(title_h+top_extent,axis_space['top'])
    if p.row_names_side=='left' and rnw and not inside_names:x+=rnw+gap
    if p.column_names_side=='top' and cnh:y+=cnh+gap
    right_names=rnw if p.row_names_side=='right' and not inside_names else 0
    bottom_names=cnh if p.column_names_side=='bottom' else 0
    from .annotation_names import name_extent
    side_name_h=max((name_extent(ha,p,label) for ha in p.left_annotations+p.right_annotations for label in (list(ha.df.columns) if isinstance(ha,SimpleAnnotation) and ha.df is not None else [ha.label or ''])),default=0)
    top_name_w=max((name_extent(ha,p,label) for ha in p.top_annotations+p.bottom_annotations for label in (list(ha.df.columns) if isinstance(ha,SimpleAnnotation) and ha.df is not None else [ha.label or ''])),default=0)

    legend=legend_entries(p)
    from .legends import heatmap_legend_scenes
    legend_scenes,legend_objects=heatmap_legend_scenes(p,legend_entries(p,with_source=True),body_w,body_h)
    if getattr(p,'_composition_no_legends',False):legend_scenes=[]
    # Bottom-band labels are drawn to the right by the original protocol.
    bottom_label_w=max((text_width(c,a.pt(10),family=a.font_family) for h in p.bottom_annotations for c in (h.df.columns if h.df is not None else [h.label or ''])),default=0)
    full_w=x+body_w+right_extent+right_names+(gap if right_names else 0)+max(bottom_label_w+gap,top_name_w,axis_space['right'])+pad
    full_h=y+body_h+bottom_extent+max(bottom_names,side_name_h,axis_space['bottom'])+(gap if bottom_names or side_name_h or axis_space['bottom'] else 0)+pad
    from .annotation_names import figure_name_bounds
    name_bounds=figure_name_bounds(p,body_w,body_h,gap)
    if name_bounds is not None:
        minx,miny,maxx,maxy=name_bounds
        dx=max(0.,pad-(x+minx));dy=max(0.,pad-(y+miny))
        x+=dx;y+=dy;full_w+=dx;full_h+=dy
        full_w=max(full_w,x+maxx+pad);full_h=max(full_h,y+maxy+pad)
    row_nodes=move(row_nodes,x+body_w+(0 if inside_names else right_extent)+gap if p.row_names_side=='right' else x-(0 if inside_names else left_extent)-gap,y)
    col_nodes=move(col_nodes,x,y+body_h+bottom_extent+gap if p.column_names_side=='bottom' else y-top_extent-gap)
    rb=union(envelope(n,a.font_family) for n in row_nodes)
    cb=union(envelope(n,a.font_family) for n in col_nodes)
    if rb and cb and min(rb[2],cb[2])>max(rb[0],cb[0]) and min(rb[3],cb[3])>max(rb[1],cb[1]):
        shift=rb[1]-gap-cb[3] if p.column_names_side=='top' else rb[3]+gap-cb[1]
        col_nodes=move(col_nodes,0,shift)
        cb=union(envelope(n,a.font_family) for n in col_nodes)
    title_nodes=[]
    occupied=[(x-left_extent,y-top_extent,x+body_w+right_extent,y+body_h+bottom_extent)]+[box for box in (rb,cb) if box]
    if name_bounds is not None:occupied.append((x+name_bounds[0],y+name_bounds[1],x+name_bounds[2],y+name_bounds[3]))
    cluster_nodes=[]
    cluster_labels=getattr(p,'_col_cluster_labels',None)
    if p.show_cluster_labels and p.cluster_label_fontsize>0 and cluster_labels is not None and len(cluster_labels):
        from .name_layout import fit_text
        top_edge=min(b[1] for b in occupied)
        for begin,end in p._get_bounds(nc,p.col_breaks):
            text=fit_text(str(cluster_labels[begin]),p.cluster_label_fontsize,a.mm(60),a.font_family)
            xx=x+_coord(begin,p._cell_w,p.col_breaks,slice_gaps(p,'column'))+(end-begin)*p._cell_w/2
            node=dict(text=text,x=xx,y=0.,size=p.cluster_label_fontsize,anchor='start',rotation=-90)
            box=envelope(node,a.font_family);node['y']=top_edge-gap-box[3]
            cluster_nodes.append(node)
        occupied.extend(envelope(n,a.font_family) for n in cluster_nodes)
    from .titles import title_nodes as resolve_titles
    title_nodes=resolve_titles(p,x,y,body_w,body_h,occupied)
    text_bounds=union(envelope(n,a.font_family) for n in row_nodes+col_nodes+title_nodes+cluster_nodes)
    if text_bounds is not None:
        minx,miny,maxx,maxy=text_bounds
        dx=max(0.,pad-minx);dy=max(0.,pad-miny)
        row_nodes=move(row_nodes,dx,dy);col_nodes=move(col_nodes,dx,dy);title_nodes=move(title_nodes,dx,dy)
        cluster_nodes=move(cluster_nodes,dx,dy)
        x+=dx;y+=dy;full_w=max(full_w+dx,maxx+dx+pad);full_h=max(full_h+dy,maxy+dy+pad)
    # Pack outside the measured content, including diagonal labels/titles.
    content=[(x-left_extent-axis_space['left'],y-top_extent-axis_space['top'],x+body_w+right_extent+axis_space['right'],y+body_h+bottom_extent+axis_space['bottom'])]
    content.extend(envelope(n,a.font_family) for n in row_nodes+col_nodes+title_nodes+cluster_nodes)
    if name_bounds is not None:content.append((x+name_bounds[0],y+name_bounds[1],x+name_bounds[2],y+name_bounds[3]))
    cbounds=union(content);vertical=[]
    for scene in legend_scenes:
        side=scene['side'];_,_,sw,sh=scene['box']
        if side in ('left','right'):
            sx=cbounds[0]-a.mm(2)-sw if side=='left' else cbounds[2]+a.mm(2)
            sy=y+body_h/2-sh/2;scene['box']=(sx,sy,sw,sh);vertical.append(scene['box'])
    for scene in legend_scenes:
        side=scene['side'];_,_,sw,sh=scene['box']
        if side in ('top','bottom'):
            top=min([cbounds[1]]+[b[1] for b in vertical]);bottom=max([cbounds[3]]+[b[1]+b[3] for b in vertical])
            scene['box']=(x+body_w/2-sw/2,top-a.mm(2)-sh if side=='top' else bottom+a.mm(2),sw,sh)
    all_bounds=union(content+[(sx,sy,sx+sw,sy+sh) for sx,sy,sw,sh in (s['box'] for s in legend_scenes)])
    dx=max(0.,pad-all_bounds[0]);dy=max(0.,pad-all_bounds[1])
    row_nodes=move(row_nodes,dx,dy);col_nodes=move(col_nodes,dx,dy);title_nodes=move(title_nodes,dx,dy);cluster_nodes=move(cluster_nodes,dx,dy)
    x+=dx;y+=dy;full_w=max(full_w+dx,all_bounds[2]+dx+pad);full_h=max(full_h+dy,all_bounds[3]+dy+pad)
    for scene in legend_scenes:
        sx,sy,sw,sh=scene['box'];scene['box']=(sx+dx,sy+dy,sw,sh)
    if not getattr(p,'_r_layout_trial',False) and (full_w*full_h>p.max_canvas_pixels or max(full_w,full_h)>p.max_canvas_dimension):
        if opt.get('dpi') is not None or opt.get('output_width') is not None or p.autoscale:
            raise ValueError(f'canvas {math.ceil(full_w)}x{math.ceil(full_h)} exceeds pixel budget; lower dpi/output_width or increase max_canvas_pixels/max_canvas_dimension')
        factor=min(math.sqrt(p.max_canvas_pixels/(full_w*full_h)),p.max_canvas_dimension/max(full_w,full_h))*.99
        newdpi=p.dpi*factor
        if newdpi<12:raise ValueError('labels/legends cannot fit canvas budget; select fewer legend entries or increase budget')
        warnings.warn(f'canvas budget: reducing export resolution from {p.dpi:g} to {newdpi:g} DPI',UserWarning,stacklevel=2)
        p.dpi=newdpi;p._appearance=Appearance(newdpi,a.body_width_mm,a.font_family)
        if getattr(p,'_r_component_constraints',None) and hasattr(p,'_shared_body'):
            p._shared_body=tuple(value*factor for value in p._shared_body)
        return compute_layout(p)
    p.canvas_width=math.ceil(full_w);p.canvas_height=math.ceil(full_h)
    layout=dict(n_rows=nr,n_cols=nc,cell_w=p._cell_w,cell_h=p._cell_h,heatmap_w=body_w,heatmap_h=body_h,top_h=top,bottom_h=bottom,left_w=left,right_w=right,left_extent=left_extent,right_extent=right_extent,top_extent=top_extent,bottom_extent=bottom_extent,heatmap_x=x,heatmap_y=y,dendro_size=max(rd,cd),row_dendro_w=rd,col_dendro_h=cd,row_names_w=rnw,full_w=p.canvas_width,full_h=p.canvas_height,row_label_indices=rids,col_label_indices=cids,legend_x=x+body_w+right_extent+right_names+(gap if right_names else 0)+a.mm(2),legend_entries=legend)
    layout.update(row_name_nodes=row_nodes,column_name_nodes=col_nodes,title_nodes=title_nodes,cluster_label_nodes=cluster_nodes)
    layout.update(legend_scenes=legend_scenes,legend_objects=legend_objects)
    layout['heatmap_component_box']=(cbounds[0]+dx,cbounds[1]+dy,cbounds[2]-cbounds[0],cbounds[3]-cbounds[1])
    if legend_scenes:layout['legend_x']=legend_scenes[0]['box'][0]
    for key,nodes in [('row_names_box',row_nodes),('column_names_box',col_nodes)]:
        box=union(envelope(n,a.font_family) for n in nodes)
        layout[key]=(box[0],box[1],box[2]-box[0],box[3]-box[1]) if box else (x,y,0.,0.)
    layout['row_dend_box']=(x-left_extent+rp if p.row_dend_side=='left' else x+body_w+right_extent-rd-rp,y,rd,body_h)
    layout['column_dend_box']=(x,y-top_extent+cp if p.column_dend_side=='top' else y+body_h+bottom_extent-cd-cp,body_w,cd)
    for axis,padding in [('row',rp),('column',cp)]:
        dx,dy,dw,dh=layout[axis+'_dend_box']
        layout[axis+'_dend_component_box']=(dx-padding,dy-padding,dw+2*padding,dh+2*padding)
    p._last_layout=layout
    return layout


def legend_entries(p,with_source=False):
    entries=[]
    seen_bar_legends=set()
    for h in p.all_annotations:
        def entry(kind,title,value):return (kind,title,value,h) if with_source else (kind,title,value)
        if not getattr(h,'_show_legend',True):continue
        if hasattr(h,'legend_colors'):
            from matplotlib.colors import to_hex
            identity=(str(h.label or 'Type'),tuple((str(k),to_hex(v)) for k,v in h.legend_colors.items()))
            if identity in seen_bar_legends:continue
            seen_bar_legends.add(identity)
            entries.append(entry('title',str(h.label or 'Type'),None))
            entries.extend(entry('key',str(k),to_hex(v)) for k,v in h.legend_colors.items())
            continue
        if not isinstance(h,SimpleAnnotation) or h.df is None:continue
        if not getattr(h,'_show_legend',True):continue
        for col in h.df.columns:
            if hasattr(h,'color_mappings'):
                entries.append(entry('continuous',str(col),h.color_mappings[col]))
                continue
            series=h.df[col]
            observed=set(series.dropna().astype(str))
            vals=[str(v) for v in series.cat.categories if getattr(h,'_include_unused_levels',False) or str(v) in observed] if isinstance(series.dtype,pd.CategoricalDtype) else sorted(observed)
            colors=p._map_colors(np.asarray(vals),h.colors,palette=h.cmap)
            entries.append(entry('title',str(col),None))
            entries.extend(entry('key',v,'#%02x%02x%02x'%tuple(reversed(c))) for v,c in zip(vals,colors))
    return entries


def draw_simple_annotation(ha,f,start_x,start_y,pixel,bounds,gap,direction,p):
    from matplotlib.colors import to_rgb
    from .slice_geometry import gap_total,gap_at
    vertical=direction in ('left','right')
    cursor=start_x if vertical else start_y
    height=p._annot_height(ha)
    columns=list(ha.df.columns) if ha.df is not None else [None]
    if direction in ('up','left'):columns=columns[::-1]
    span=sum((e-b)*pixel for b,e in bounds)+gap_total(gap,max(0,len(bounds)-1))
    for col in columns:
        values=ha.df[col].to_numpy() if col is not None else np.nanmean(p._matrix_sorted,axis=1 if vertical else 0)
        if hasattr(ha,'color_mappings'):
            rgb=ha.color_mappings[col](values,bytes=True)
        else:
            rgb=np.asarray(p._map_colors(np.asarray(values).astype(str),ha.colors,palette=ha.cmap),dtype=np.uint8)[:,::-1]
            if hasattr(ha,'na_col'):
                rgb[pd.isna(values)]=np.rint(np.asarray(to_rgb(ha.na_col))*255).astype(np.uint8)
        along=start_y if vertical else start_x
        cross=cursor-height if direction in ('up','left') else cursor
        for slice_index,(b,e) in enumerate(bounds):
            length=(e-b)*pixel
            n=max(1,math.ceil(length))
            selected=np.minimum(e-1,b+((np.arange(n)+.5)*(e-b)/n).astype(int))
            data=rgb[selected]
            arr=np.repeat(data[:,None,:],max(1,round(height)),axis=1) if vertical else np.repeat(data[None,:,:],max(1,round(height)),axis=0)
            arr=np.ascontiguousarray(arr[:,:,::-1])
            xx,yy,ww,hh=(cross,along,height,length) if vertical else (along,cross,length,height)
            ok,buf=cv2.imencode('.png',arr,[cv2.IMWRITE_PNG_COMPRESSION,1])
            if not ok:raise RuntimeError('annotation PNG encoding failed')
            if hasattr(f,'write_image'):f.write_image(xx,yy,ww,hh,buf.tobytes())
            else:
                b64=base64.b64encode(buf).decode()
                f.write(f'<image x="{xx}" y="{yy}" width="{ww}" height="{hh}" preserveAspectRatio="none" href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/>')
            gp=getattr(ha,'_simple_gp',{})
            markers=getattr(ha,'_simple_pch',None)
            if gp or markers is not None:
                from .graphics import gp_value,draw_marker,color
                identities=getattr(ha,'_graphical_ids',None)
                for item in range(b,e):
                    index=int(identities.get(str(ha.df.index[item]),item)) if identities is not None else item
                    pos=along+(item-b)*pixel
                    bx,by,bw,bh=(cross,pos,height,pixel) if vertical else (pos,cross,pixel,height)
                    if gp:
                        stroke=color(gp_value(gp,'col',index))
                        f.write(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="none" stroke="{stroke}" stroke-width="{p._appearance.pt(float(gp_value(gp,"lwd",index,1)))}"/>')
                    if markers is not None:
                        marker=markers[index%len(markers)]
                        if marker is not None and not pd.isna(marker):
                            style=ha._point_gp
                            draw_marker(f,bx+bw/2,by+bh/2,p._appearance.mm(ha._simple_pt_size)/2,marker,col=gp_value(style,'col',index,'black'),fill=gp_value(style,'fill',index),linewidth=p._appearance.pt(float(gp_value(style,'lwd',index,.75))))
            if ha.element_border:
                for i in range(e-b+1):
                    pos=along+i*pixel
                    x1,y1,x2,y2=(cross,pos,cross+height,pos) if vertical else (pos,cross,pos,cross+height)
                    f.write(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{ha.element_border_color or p.heatmap_element_border_color}" stroke-width="{ha.element_border_width if ha.element_border_width is not None else p.heatmap_element_border_width}"/>')
            if getattr(ha,'border',False):
                f.write(f'<rect x="{xx}" y="{yy}" width="{ww}" height="{hh}" fill="none" stroke="#000000" stroke-width="{p._appearance.pt(.75)}"/>')
            along+=length+gap_at(gap,slice_index)
        from .annotation_names import draw_name
        label=str(col if col is not None else ha.label or '')
        draw_name(ha,f,p,start_y if vertical else start_x,(start_y if vertical else start_x)+span,cross,height,vertical,label)
        cursor+=(-1 if direction in ('up','left') else 1)*(height+p._annot_gap_px)


def nice_ticks(lo,hi,n=5):
    if hi<=lo:return np.array([lo])
    raw=(hi-lo)/max(1,n-1)
    exponent=10**math.floor(math.log10(raw))
    normalized=raw/exponent
    step=min((1,2,2.5,5,10),key=lambda v:abs(v-normalized))*exponent
    ticks=np.arange(math.ceil(lo/step),math.floor(hi/step)+.5)*step
    ticks[np.abs(ticks)<step*1e-10]=0
    return ticks if len(ticks) else np.array([lo,hi])


def primary_legend_geometry(p):
    """Compatibility measurement wrapper over the common legend engine."""
    from .legends import heatmap_legend_scenes
    a=p._appearance;layout=getattr(p,'_last_layout',None) or {}
    _,objects=heatmap_legend_scenes(p,[],layout.get('heatmap_w',a.mm(a.body_width_mm)),layout.get('heatmap_h',a.mm(60)))
    primary=next((lg for kind,lg,side in objects if kind=='heatmap'),None)
    if primary is None:return dict(width=0,height=0,size=p.legend_fontsize,bw=0,bh=0)
    l=primary._layout(a)
    return dict(width=l['width'],height=l['height'],size=a.pt(primary.label_size),bw=a.mm(primary.grid_width),bh=a.mm(primary.legend_height))


def _coord(i,cell,breaks,gap):
    from .slice_geometry import gap_offset
    return i*cell+gap_offset(gap,int(np.searchsorted(breaks,i,side='right')))


def _write_color_tile(f, x, y, width, height, pixels):
    ok, enc = cv2.imencode('.png', pixels, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if not ok:
        raise RuntimeError('colour tile PNG encoding failed')
    if hasattr(f, 'write_image'):
        f.write_image(x, y, width, height, enc.tobytes())
    else:
        b64 = base64.b64encode(enc).decode('ascii')
        f.write(f'<image x="{x}" y="{y}" width="{width}" height="{height}" preserveAspectRatio="none" href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/>')


def write_blocks(p,f,x,y,cw,ch):
    if getattr(p,'_dot_heatmap',False):
        from .dot_heatmap import write_dots
        return write_dots(p,f,x,y,cw,ch)
    categorical=getattr(p,'_category_colors',None) is not None
    # Categorical codes use their exact palette below; sampling a continuous
    # lookup table would evaluate arbitrary fractions as category identifiers.
    lut=None if categorical else p._generate_lut().reshape(-1,3)
    lo,hi=float(p.vmin),float(p.vmax)
    if hi<=lo:hi=lo+1e-6
    if categorical:
        from matplotlib.colors import to_rgb
        palette=np.asarray([np.rint(np.asarray(to_rgb(p._category_colors.get(k,'grey')))[::-1]*255).astype(np.uint8) for k in range(max(p._category_colors)+1)])
    mask = getattr(p, '_cell_mask', None)
    states = None if mask is None else mask.displayed(p)
    if mask is not None:
        state_colors = mask.colors(p)
        state_bgr = [tuple(bytes.fromhex(color[1:])[::-1]) for color in state_colors]
    raster=p.rasterized is not False
    quality=getattr(p,'_r_raster_quality',1.)
    from .r_raster import resolved_reducer, sampled_tile
    reducer=resolved_reducer(p)
    sampled_pixels=0
    cuda = None
    p.render_report.update(gpu_tiles=0,cpu_tiles=0,uploaded_bytes=0,max_upload_bytes=0,fallback_reason=None)
    if p.render_backend == 'cuda' and raster and not categorical and reducer is False:
        from .gpu_raster import CudaRaster
        cuda = CudaRaster(p.render_report)
    elif p.render_backend == 'cuda':
        p.render_report['fallback_reason']='categorical, vector or reducer output uses the existing CPU path'
    # Explicit vector override remains available; only dense output defaults to raster.
    for r0,r1 in p._get_bounds(p._matrix_sorted.shape[0],p.row_breaks):
        by=y+_coord(r0,ch,p.row_breaks,slice_gaps(p,'row'))
        for c0,c1 in p._get_bounds(p._matrix_sorted.shape[1],p.col_breaks):
            bx=x+_coord(c0,cw,p.col_breaks,slice_gaps(p,'column'))
            w=(c1-c0)*cw;h=(r1-r0)*ch
            if not raster:
                write_grid = getattr(f, 'write_vector_grid', None)
                if write_grid is not None and not categorical and mask is None and not p.heatmap_element_border:
                    if write_grid(bx, by, cw, ch, p._matrix_sorted[r0:r1, c0:c1], lo, hi, lut[:, ::-1]) is not False:
                        continue
                for r in range(r0,r1):
                    for c in range(c0,c1):
                        state = 0 if states is None else states[r, c]
                        if state:
                            color = state_colors[state - 1]
                        else:
                            v=p._matrix_sorted[r,c]
                            idx=0 if not np.isfinite(v) else int(np.clip((v-lo)/(hi-lo)*254+1,1,255))
                            rgb=palette[int(v),::-1] if categorical and np.isfinite(v) else lut[idx,::-1]
                            color='#%02x%02x%02x'%tuple(rgb)
                        xx=bx+(c-c0)*cw;yy=by+(r-r0)*ch
                        border=f' stroke="{p.heatmap_element_border_color}" stroke-width="{p.heatmap_element_border_width}"' if p.heatmap_element_border else ''
                        f.write(f'<rect x="{xx}" y="{yy}" width="{cw}" height="{ch}" fill="{color}"{border}/>')
            else:
                dw=max(1,math.ceil(w));dh=max(1,math.ceil(h))
                if quality!=1:
                    dw=math.ceil(dw*quality);dh=math.ceil(dh*quality)
                    sampled_pixels+=dw*dh
                    if max(dw,dh)>p.max_canvas_dimension or sampled_pixels>p.max_canvas_pixels:
                        raise MemoryError('raster_quality exceeds embedded raster pixel budget')
                # Gather only one bounded display tile before color expansion.
                tile_edge=getattr(p,'_source_tile_edge',1024)
                if reducer is True or isinstance(reducer,str) and reducer=='area':
                    budget=min(getattr(p,'workspace_bytes',64*1024**2),64*1024**2)
                    tile_edge=min(tile_edge,max(1,math.isqrt(budget//64)))
                for ty in range(0,dh,tile_edge):
                    th=min(tile_edge,dh-ty)
                    rr=np.minimum(r1-1,r0+((np.arange(ty,ty+th)+.5)*(r1-r0)/dh).astype(int))
                    for tx in range(0,dw,tile_edge):
                        tw=min(tile_edge,dw-tx)
                        cc=np.minimum(c1-1,c0+((np.arange(tx,tx+tw)+.5)*(c1-c0)/dw).astype(int))
                        indices = cuda.indices(p._matrix_sorted,rr,cc,lo,hi) if cuda is not None else None
                        if indices is not None:
                            data = None
                        elif quality!=1 or reducer is not False:
                            data=sampled_tile(p,(r0,r1,c0,c1),(dh,dw),ty,th,tx,tw,reducer=reducer)
                        else:data=p._matrix_sorted[np.ix_(rr,cc)]
                        px=bx+tx*w/dw;py=by+ty*h/dh;pw=tw*w/dw;ph=th*h/dh
                        tile_states = None if states is None else states[np.ix_(rr, cc)]
                        has_states = tile_states is not None and tile_states.any()
                        if categorical:
                            pixels=palette[np.clip(np.nan_to_num(data,nan=0).astype(int),0,len(palette)-1)]
                        elif indices is None:
                            p.render_report['cpu_tiles']+=1
                            normalized=np.clip(np.nan_to_num((data-lo)/(hi-lo),nan=0),0,1)
                            indices=(normalized*254+1).astype(np.uint8)
                            indices[~np.isfinite(data)]=0
                        if categorical or has_states:
                            if not categorical:
                                pixels = lut[indices]
                            if has_states:
                                for state, color in enumerate(state_bgr, start=1):
                                    pixels[tile_states == state] = color
                            _write_color_tile(f, px, py, pw, ph, pixels)
                        elif hasattr(f,'write_indexed_raster'):
                            f.write_indexed_raster(px,py,pw,ph,indices,lut[:,::-1])
                        else:
                            ok,enc=cv2.imencode('.png',lut[indices],[cv2.IMWRITE_PNG_COMPRESSION,1])
                            if not ok:raise RuntimeError('OpenCV PNG encoding failed')
                            b64=base64.b64encode(enc).decode('ascii')
                            f.write(f'<image x="{px}" y="{py}" width="{pw}" height="{ph}" preserveAspectRatio="none" style="image-rendering:pixelated" href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/>')
                if p.heatmap_element_border:
                    # Grid is vector geometry; do not expand a source-sized color image.
                    color=p.heatmap_element_border_color;sw=p.heatmap_element_border_width
                    for c in range(c1-c0+1):
                        xx=bx+c*cw;f.write(f'<line x1="{xx}" x2="{xx}" y1="{by}" y2="{by+h}" stroke="{color}" stroke-width="{sw}"/>')
                    for r in range(r1-r0+1):
                        yy=by+r*ch;f.write(f'<line x1="{bx}" x2="{bx+w}" y1="{yy}" y2="{yy}" stroke="{color}" stroke-width="{sw}"/>')
            if p.cluster_border_width>0:f.write(f'<rect x="{bx}" y="{by}" width="{w}" height="{h}" fill="none" stroke="black" stroke-width="{p.cluster_border_width}"/>')
            border=p._visual_options.get('body_border',False)
            if border is not False and border is not None:
                from .graphics import color
                gp=p._body_border_gp;stroke=color(border if isinstance(border,str) else gp.get('col','black'))
                f.write(f'<rect x="{bx}" y="{by}" width="{w}" height="{h}" fill="none" stroke="{stroke}" stroke-width="{p._appearance.pt(float(gp.get("lwd",.75)))}"/>')
    write_callbacks(p,f,x,y,cw,ch,cell_states=states)


def write_callbacks(p,f,x,y,cw,ch,*,cell_states=None):
    callback=p._visual_options.get('layer_fun')
    if callback is not None:
        nr,nc=p._matrix_sorted.shape
        ii,jj=np.indices((nr,nc))
        if cell_states is None:
            callback(jj.ravel(),ii.ravel(),f,p._last_layout)
        else:
            visible = cell_states[ii, jj] == 0
            if visible.any():
                callback(jj[visible], ii[visible], f, p._last_layout)
    cell=p._visual_options.get('cell_fun')
    if cell is not None:
        for i in range(p._matrix_sorted.shape[0]):
            for j in range(p._matrix_sorted.shape[1]):
                if cell_states is not None and cell_states[i, j]:
                    continue
                xx=x+_coord(j,cw,p.col_breaks,slice_gaps(p,'column'));yy=y+_coord(i,ch,p.row_breaks,slice_gaps(p,'row'))
                cell(j,i,xx+cw/2,yy+ch/2,cw,ch,f)
    from .slice_drawing import draw_slices
    draw_slices(p,f,x,y,cw,ch)


def _text(f,x,y,text,size,anchor='start',bold=False,rotation=None,color=None,italic=False,family=None):
    if size==0:return
    rot=f' transform="rotate({rotation},{x},{y})"' if rotation is not None else ''
    fill=(f' fill="{escape(color)}"' if color is not None else '')+(' font-style="italic"' if italic else '')
    if family is not None:fill+=' font-family="'+escape(family,{'"':'&quot;'})+'"'
    f.write(f'<text x="{x}" y="{y}"{fill} font-size="{size}" text-anchor="{anchor}" font-weight="{"bold" if bold else "normal"}" dominant-baseline="middle"{rot}>{escape(str(text))}</text>')


def _fit(text,size,maxwidth,p):
    from .name_layout import fit_text
    return fit_text(text,size,maxwidth,p._appearance.font_family)


class FontSink:
    """Normalize legacy annotation font fragments without changing their APIs."""
    def __init__(self,sink,family,plotter=None):self.sink=sink;self.family=family;self.plotter=plotter
    def write(self,fragment):
        return self.sink.write(fragment.replace('font-family="Arial"',f'font-family="{self.family}"'))
    def __getattr__(self,name):return getattr(self.sink,name)


def draw_body(p,f,layout):
    a=p._appearance
    f=FontSink(f,a.font_family,p)
    x,y=layout['heatmap_x'],layout['heatmap_y'];w,h=layout['heatmap_w'],layout['heatmap_h']
    cw,ch=layout['cell_w'],layout['cell_h'];gap=a.mm(1)
    f.write(f'<g font-family="{a.font_family}" fill="#000000">')
    f.write(f'<rect x="0" y="0" width="{layout["full_w"]}" height="{layout["full_h"]}" fill="white"/>')
    if not getattr(p,"_annotation_only",False):write_blocks(p,f,x,y,cw,ch)
    offsets=getattr(p,'_annotation_offsets',{})
    for side,args in [('top',(x,y-gap,cw,layout['n_cols'],'up')),('bottom',(x,y+h+gap,cw,layout['n_cols'],'down')),('left',(x-gap-offsets.get('left',0),y,ch,layout['n_rows'],'left')),('right',(x+w+gap+offsets.get('right',0),y,ch,layout['n_rows'],'right'))]:
        from .annotation_layout import draw as draw_bands
        draw_bands(p,f,getattr(p,side+'_annotations'),*args)
    from .graphics import color,gp_value
    from .tree_styles import branch_options
    if layout['col_dendro_h']:
        gp=p._dend_gp['column']
        f.write(f'<g stroke="{color(gp_value(gp,"col",0,"black"))}" stroke-width="{a.pt(gp_value(gp,"lwd",0,.75))}" fill="none">')
        dx,dy,dw,dh=layout['column_dend_box']
        p._write_dendro_paths(f,p._display_col_linkage,dw,dh,p.column_dend_side,dx,dy,cell_size=cw,breaks=p.col_breaks,gap_pixels=slice_gaps(p,'column'),**branch_options(p,"column"))
        f.write('</g>')
    if layout['row_dendro_w']:
        gp=p._dend_gp['row']
        f.write(f'<g stroke="{color(gp_value(gp,"col",0,"black"))}" stroke-width="{a.pt(gp_value(gp,"lwd",0,.75))}" fill="none">')
        dx,dy,dw,dh=layout['row_dend_box']
        p._write_dendro_paths(f,p._display_row_linkage,dw,dh,p.row_dend_side,dx,dy,cell_size=ch,breaks=p.row_breaks,gap_pixels=slice_gaps(p,'row'),**branch_options(p,"row"))
        f.write('</g>')
    for node in layout['row_name_nodes']+layout['column_name_nodes']+layout['cluster_label_nodes']+layout['title_nodes']:
        from .titles import draw_title
        draw_title(p,f,node)
    for scene in layout['legend_scenes']:
        sx,sy,_,_=scene['box'];scene['packed']._draw(f,sx,sy,a,scene['layout'])
    from .decorations import render_decorations
    render_decorations(p,f)
    post=getattr(p,'_post_fun',None)
    if post is not None:post(p,f,layout)
    f.write('</g>')
    return layout['full_w'],layout['full_h']


def _draw_legend_subset(p,f,x,y,entries,kind=None):
    from .legends import heatmap_legend_scenes,PackedLegends
    layout=p._last_layout
    _,objects=heatmap_legend_scenes(p,entries,layout['heatmap_w'],layout['heatmap_h'])
    legends=[lg for k,lg,side in objects if kind is None or k==kind]
    if legends:
        packed=PackedLegends(*legends);l=packed._layout(p._appearance,padding_mm=0)
        packed._draw(f,x,y,p._appearance,l)


def draw_legend(p,f,x,y,entries):
    return _draw_legend_subset(p,f,x,y,entries)


def draw_annotation_legends(p,f,x,y,entries):
    return _draw_legend_subset(p,f,x,y,entries,kind='annotation')


def render_svg(p,output_path=None):
    layout=compute_layout(p)
    f=io.StringIO();w,h=layout['full_w'],layout['full_h']
    family=p._appearance.font_family
    f.write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w/p.dpi*25.4}mm" height="{h/p.dpi*25.4}mm" viewBox="0 0 {w} {h}" font-family="{family}">')
    draw_body(p,f,layout)
    f.write('</svg>')
    return f.getvalue(),w,h


def save(p,output_path,fmt=None):
    path=Path(output_path)
    fmt=(fmt or path.suffix.lstrip('.') or 'svg').lower()
    if fmt not in ('svg','png','jpg','jpeg','tiff','tif','pdf'):raise ValueError(f'Unsupported format: {fmt}')
    path.parent.mkdir(parents=True,exist_ok=True)
    if fmt=='svg':
        if p.rasterized is False or getattr(p, '_dot_heatmap', False):
            from .streaming_svg import save_vector_svg
            layout=compute_layout(p)
            save_vector_svg(path,layout['full_w'],layout['full_h'],p.dpi,p._appearance.font_family,
                            lambda sink: draw_body(p,sink,layout))
            return
        svg,_,_=render_svg(p,str(path));path.write_text(svg,encoding='utf-8');return
    layout=compute_layout(p);w,h=layout['full_w'],layout['full_h']
    if fmt=='pdf':
        if p.rasterized is False or getattr(p, '_dot_heatmap', False):
            from .streaming_pdf import save_vector_pdf
            save_vector_pdf(path, w, h, p.dpi, p._appearance.font_family, lambda sink: draw_body(p, sink, layout))
            return
        from .unicode_pdf import UnicodePdfSink
        sink=UnicodePdfSink(w,h,p.dpi,p._appearance.font_family)
        draw_body(p,sink,layout);sink.finalize(str(path),w,h)
    else:
        from .png_renderer import OrderedPngSink
        sink=OrderedPngSink(w,h)
        sink.font_family=p._appearance.font_family
        sink.dpi=p.dpi
        if p.png_compression is not None:sink.png_compression=p.png_compression
        draw_body(p,sink,layout);sink.finalize(str(path),w,h,fmt=fmt)
