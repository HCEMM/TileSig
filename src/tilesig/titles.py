"""Slice-aware titles measured in the native scene coordinate system."""
import numpy as np

from .name_layout import envelope, fit_text
from .text_boxes import TextBox


def _vector(raw):
    return raw is not None and not isinstance(raw,(str,TextBox)) and not np.isscalar(raw)


def _values(p,axis,bounds):
    """Bind explicit vector titles to item IDs at their first resolved layout."""
    raw=p._visual_options.get(axis+'_title');signature=tuple(repr(vars(v)) if isinstance(v,TextBox) else str(v) for v in raw)
    bindings=getattr(p,'_slice_title_bindings',{})
    stored=bindings.get(axis)
    names=p.row_names if axis=='row' else p.col_names
    if stored is None or stored[0]!=signature:
        if len(signature)!=len(bounds):raise ValueError(f'{axis}_title length must equal the number of slices')
        by_id={str(names[i]):title for title,(begin,end) in zip(raw,bounds) for i in range(begin,end)}
        p._slice_title_bindings={**bindings,axis:(signature,by_id)}
    else:by_id=stored[1]
    values=[]
    for begin,end in bounds:
        try:titles={by_id[str(name)] for name in names[begin:end]}
        except KeyError as e:raise ValueError('slice title identifiers no longer match the heatmap axis') from e
        if len(titles)!=1:raise ValueError('slice contains conflicting original title assignments after regrouping')
        values.append(next(iter(titles)))
    return values


def bind_slice_titles(p):
    """Resolve vectors on a private selection copy before its groups change."""
    from .graphics import _vector as gp_vector
    axes=[axis for axis in ('row','column') if _vector(p._visual_options.get(axis+'_title'))
        or any(gp_vector(v,k) for k,v in p._title_gp[axis].items())
        or _vector(p._visual_options.get(axis+'_gap_mm'))]
    if not axes:return
    state=np.random.get_state()
    try:p._compute_clustering()
    finally:np.random.set_state(state)
    for axis in axes:
        row=axis=='row';count=p._matrix_sorted.shape[0 if row else 1]
        bounds=p._get_bounds(count,p.row_breaks if row else p.col_breaks)
        if _vector(p._visual_options.get(axis+'_title')):_values(p,axis,bounds)


def transform_title_ids(p,row_map=None,column_map=None,subset=False):
    if not hasattr(p,'_slice_title_bindings'):return
    result={}
    for axis,(signature,by_id) in p._slice_title_bindings.items():
        if subset:
            selected=p.df.index if axis=='row' else p.df.columns
            by_id={str(k):by_id[str(k)] for k in selected if str(k) in by_id}
        else:
            mapping=(row_map if axis=='row' else column_map) or {}
            by_id={mapping.get(k,k):v for k,v in by_id.items()}
        result[axis]=(signature,by_id)
    p._slice_title_bindings=result


def title_nodes(p,x,y,width,height,occupied):
    """Resolve automatic slice names, explicit vectors, or whole-axis titles.

    None selects automatic titles; an explicit empty string disables them.
    Scalar nonempty titles retain the original Python whole-axis behavior.
    """
    a=p._appearance;nodes=[];gap=a.mm(1)
    for axis in ('row','column'):
        row=axis=='row';key='row' if row else 'col'
        from .graphics import gp_value,font_face,color
        gp=p._title_gp[axis];size=a.pt(float(gp_value(gp,'fontsize',0,13.2)))
        bold,italic=font_face(gp_value(gp,'fontface',0,'plain'))
        side=p._visual_options.get(axis+'_title_side','left' if row else 'top')
        negative=side in ('left','top');across=0 if row else 1
        rotation=p._visual_options.get(axis+'_title_rot')
        rotation=-(90 if side=='left' else 270 if row else 0) if rotation is None else -float(rotation)
        raw=p._visual_options.get(axis+'_title')
        count=p._matrix_sorted.shape[0 if row else 1]
        breaks=p.row_breaks if row else p.col_breaks
        bounds=p._get_bounds(count,breaks)
        labels=getattr(p,'_'+key+'_cluster_labels',None)
        automatic=raw is None
        if automatic:
            if (not row and p.show_cluster_labels) or labels is None:continue
            if len(bounds)==1 and key not in getattr(p,'_explicit_splits',()):continue
            values=[str(labels[begin]) for begin,end in bounds]
            if not any(values):continue
        elif isinstance(raw,(str,TextBox)) or np.isscalar(raw):
            if not str(raw):continue
            values=[raw if isinstance(raw,TextBox) else str(raw)];bounds=[(0,count)]
        else:
            values=_values(p,axis,bounds)
        group=[]
        for index,(text,(begin,end)) in enumerate(zip(values,bounds)):
            if not text:continue
            size=a.pt(float(gp_value(gp,'fontsize',index,13.2)))
            bold,italic=font_face(gp_value(gp,'fontface',index,'plain'))
            rich=text if isinstance(text,TextBox) else None
            if rich is not None:text=' '.join(rich.text)
            cell=p._cell_h if row else p._cell_w
            full_text=text
            if rich is None and (automatic or _vector(raw)):
                projection=abs(np.sin(np.deg2rad(rotation)) if row else np.cos(np.deg2rad(rotation)))
                available=max(0,(end-begin)*cell-a.mm(.5))/max(projection,1e-9)
                text=fit_text(text,size,min(a.mm(60),available),a.font_family,bold,italic)
            from .slice_geometry import slice_gaps
            from .appearance import _coord
            center=_coord(begin,cell,breaks,slice_gaps(p,axis))+(end-begin)*cell/2
            # A scalar title spans the entire body, including all slice gaps.
            if not automatic and (isinstance(raw,(str,TextBox)) or np.isscalar(raw)):
                center=(height if row else width)/2
            n=dict(text=text,x=0. if row else x+center,y=y+center if row else 0.,
                   size=size,anchor='middle',rotation=rotation,bold=bold,italic=italic,color=color(getattr(p,'_slice_title_colors',{}).get(axis,{}).get(full_text,gp_value(gp,'col',index,'black'))),
                   component=axis+'_title',full_text=full_text,slice_bounds=(begin,end))
            if 'fontfamily' in gp:n['family']=gp_value(gp,'fontfamily',index)
            if rich is not None:
                n['rich_title']=rich;n['title_box']=rich.measure(dpi=a.dpi,unit='px')
            elif 'fill' in gp or 'border' in gp:
                n['title_padding']=a.pt(3)
                n['title_background']=(color(gp_value(gp,'fill',index)),color(gp_value(gp,'border',index)),a.pt(float(gp_value(gp,'lwd',index,.75))))
            group.append(n)
        if group:
            boxes=[envelope(n,a.font_family) for n in group]
            offset=(min(b[across] for b in occupied)-gap-max(b[across+2] for b in boxes)) if negative else (max(b[across+2] for b in occupied)+gap-min(b[across] for b in boxes))
            previous=[]
            for n in group:
                coordinate='x' if row else 'y';along=1 if row else 0;across=0 if row else 1
                n[coordinate]=offset;box=envelope(n,a.font_family)
                previous=[b for b in previous if b[along+2]>box[along]]
                while True:
                    collisions=[b for b in previous if min(b[2],box[2])>max(b[0],box[0]) and min(b[3],box[3])>max(b[1],box[1])]
                    if not collisions:break
                    n[coordinate]+=(min(b[across] for b in collisions)-gap-box[across+2]) if negative else (max(b[across+2] for b in collisions)+gap-box[across])
                    box=envelope(n,a.font_family)
                previous.append(box)
            nodes.extend(group)
            occupied.extend(envelope(n,a.font_family) for n in group)
    return nodes


def draw_title(p,sink,node):
    """Draw a measured plain or segmented title through the same native sink."""
    from .appearance import _text
    from .graphics import color,gp_value
    a=p._appearance
    if 'title_background' in node:
        fill,stroke,lwd=node['title_background']
        x,y,right,bottom=envelope(node,a.font_family)
        sink.write(f'<rect x="{x}" y="{y}" width="{right-x}" height="{bottom-y}" fill="{fill}" stroke="{stroke}" stroke-width="{lwd}"/>')
    rich=node.get('rich_title')
    if rich is None:
        _text(sink,node['x'],node['y'],node['text'],node['size'],node['anchor'],rotation=node['rotation'] or None,bold=node.get('bold',False),italic=node.get('italic',False),color=node.get('color'),family=node.get('family'))
        return
    from .style import Appearance
    w,h,segments=rich._layout(Appearance(a.dpi,font_family=rich.font_family))
    angle=np.deg2rad(node['rotation'] or 0)
    def point(x,y):
        return node['x']+x*np.cos(angle)-y*np.sin(angle),node['y']+x*np.sin(angle)+y*np.cos(angle)
    local=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    if rich.round_corners and rich.r:
        radius=min(w,h)*rich.r;local=[]
        for cx,cy,start in ((w/2-radius,-h/2+radius,-90),(w/2-radius,h/2-radius,0),(-w/2+radius,h/2-radius,90),(-w/2+radius,-h/2+radius,180)):
            local.extend((cx+radius*np.cos(t),cy+radius*np.sin(t)) for t in np.linspace(np.deg2rad(start),np.deg2rad(start+90),9))
    corners=[point(x,y) for x,y in local]
    fill=color(gp_value(rich.background_gp,'fill'));stroke=color(gp_value(rich.background_gp,'col',0,'black'))
    lwd=a.pt(float(gp_value(rich.background_gp,'lwd',0,.75)))
    sink.write('<polygon points="'+' '.join(f'{x},{y}' for x,y in corners)+f'" fill="{fill}" stroke="{stroke}" stroke-width="{lwd}"/>')
    for x,y,text,size,family,bold,italic,rgb in segments:
        xx,yy=point(x-w/2,y-h/2)
        _text(sink,xx,yy,text,size,bold=bold,italic=italic,color=rgb,family=family,rotation=node['rotation'] or None)


def subset_slice_visuals(p,rows,columns):
    """Keep per-group styles and sum original gaps between retained groups."""
    from .graphics import _vector as gp_vector,gp_value
    for axis,selected in [('row',rows),('column',columns)]:
        gp=p._title_gp[axis];raw=p._visual_options.get(axis+'_gap_mm')
        if not any(gp_vector(v,k) for k,v in gp.items()) and not _vector(raw):continue
        names=p.row_names if axis=='row' else p.col_names
        bounds=p._get_bounds(len(names),p.row_breaks if axis=='row' else p.col_breaks)
        selected=set(map(str,selected))
        retained=[i for i,(a,b) in enumerate(bounds) if selected.intersection(map(str,names[a:b]))]
        style={k:[gp_value(gp,k,i) for i in retained] if gp_vector(v,k) else v for k,v in gp.items()}
        p._title_gp={**p._title_gp,axis:style}
        p._visual_options[axis+'_title_gp']=style
        if _vector(raw):
            values=np.asarray(raw,float)
            if values.shape!=(len(bounds)-1,) or not np.isfinite(values).all() or np.any(values<0):
                raise ValueError(axis+' gap vector must have one finite nonnegative value per slice boundary')
            p._visual_options[axis+'_gap_mm']=[float(values[a:b].sum()) for a,b in zip(retained,retained[1:])]
