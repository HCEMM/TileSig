"""Measured annotation names shared by numeric and simple tracks."""
from math import radians,cos,sin
from .style import text_width
from .graphics import gp_value,color,font_face


def name_side(track):
    from .annotation import SimpleAnnotation
    if track.side in ('left','right'):
        default=track.side if isinstance(track,SimpleAnnotation) else 'top'
    else:default='right'
    return getattr(track,'_annotation_name_side',default)


def name_rotation(track):
    return float(getattr(track,'_annotation_name_rot',-90 if name_side(track) in ('left','right') and track.side in ('left','right') else 0))


def name_style(track,p):
    gp=getattr(track,'_annotation_name_gp',{})
    size=(p._appearance.pt(float(gp_value(gp,'fontsize',0,12))) if 'fontsize' in gp or track.fontsize is None else float(track.fontsize))
    rgb=color(gp_value(gp,'col',0,'black'))
    return size,rgb,font_face(gp_value(gp,'fontface',0,'plain'))[0]


def name_family(track):
    family=gp_value(getattr(track,'_annotation_name_gp',{}),'fontfamily',0)
    if family is None:return None
    from .style import resolved_font_family
    return resolved_font_family(family)


def name_distance(track,p):
    """Distance from the shared item boundary, including numeric axis clearance.

    R aligns visible non-simple names separately on each name side. Resolve the
    effective distance at layout time because native axis padding depends on DPI,
    fonts and current data. Simple multi-band tracks keep their own name positions.
    """
    from .annotation import SimpleAnnotation
    def side(h):
        return name_side(h)
    def distance(h):
        return p._appearance.mm(float(getattr(h,'_annotation_name_offset',1)))+getattr(h,'axis_padding',lambda p:{})(p).get(side(h),0)
    result=distance(track)
    token=getattr(track,'_annotation_name_alignment',None)
    if token is None or isinstance(track,SimpleAnnotation):return result
    for peer in getattr(p,track.side+'_annotations',[]):
        label=getattr(peer,'_annotation_label',peer.label)
        if (getattr(peer,'_annotation_name_alignment',None)==token and
            not isinstance(peer,SimpleAnnotation) and
            getattr(peer,'_show_annotation_name',True) and label is not None and str(label) and
            side(peer)==side(track)):
            result=max(result,distance(peer))
    return result


def name_extent(track,p,label=None):
    if not getattr(track,'_show_annotation_name',True):return 0
    label=getattr(track,'_annotation_label',track.label if label is None else label)
    if label is None or not str(label):return 0
    size,_,bold=name_style(track,p)
    vertical=track.side in ('left','right')
    if vertical and name_side(track) in ('left','right'):return 0
    angle=name_rotation(track)
    italic=font_face(gp_value(getattr(track,'_annotation_name_gp',{}),'fontface',0,'plain'))[1]
    width=text_width(label,size,bold,family=name_family(track) or p._appearance.font_family,italic=italic)
    theta=radians(angle)
    extent=abs(sin(theta))*width+abs(cos(theta))*size if vertical else abs(cos(theta))*width+abs(sin(theta))*size
    return extent+name_distance(track,p)+size*.5


def name_geometry(track,p,start,end,cross,height,vertical,label=None):
    if not getattr(track,'_show_annotation_name',True):return None
    label=getattr(track,'_annotation_label',track.label if label is None else label)
    if label is None or not str(label):return None
    size,rgb,bold=name_style(track,p)
    offset=name_distance(track,p)
    side=name_side(track)
    if vertical:
        rotation=name_rotation(track)
        if side in ('left','right'):
            width=text_width(label,size,bold,family=name_family(track) or p._appearance.font_family)
            theta=radians(rotation);half=(abs(cos(theta))*width+abs(sin(theta))*size)/2
            x=cross-offset-half if side=='left' else cross+height+offset+half
            y=(start+end)/2;anchor='middle'
        else:
            x=cross+height/2;y=start-offset if side=='top' else end+offset
            anchor='start' if side=='top' else 'end'
            if rotation==0:
                anchor='middle';y+=-size/2 if side=='top' else size/2
    else:
        x=start-offset if side=='left' else end+offset;y=cross+height/2
        rotation=float(getattr(track,'_annotation_name_rot',0));anchor='end' if side=='left' else 'start'
    italic=font_face(gp_value(getattr(track,'_annotation_name_gp',{}),'fontface',0,'plain'))[1]
    dx,dy=getattr(p,'_annotation_name_shifts',{}).get((id(track),str(label)),(0.,0.))
    return x+dx,y+dy,str(label),size,anchor,bold,rotation,rgb,italic


def draw_name(track,f,p,start,end,cross,height,vertical,label=None):
    geometry=name_geometry(track,p,start,end,cross,height,vertical,label)
    if geometry is None:return
    from .appearance import _text
    x,y,label,size,anchor,bold,rotation,rgb,italic=geometry
    _text(f,x,y,label,size,anchor,bold=bold,rotation=rotation or None,color=rgb,italic=italic,family=name_family(track))


def figure_name_bounds(p,body_width,body_height,gap):
    """Reserve actual glyph envelopes and keep corner names clear of axes."""
    from .annotation import SimpleAnnotation
    from .annotation_layout import ordered
    from .name_layout import envelope,union
    p._annotation_name_shifts={}
    records=[];axis_boxes=[];panels=[]
    for side in ('top','bottom','left','right'):
        vertical=side in ('left','right');backwards=side in ('top','left')
        cursor=-gap if backwards else body_width+gap if vertical else body_height+gap
        if vertical:cursor+=(-1 if backwards else 1)*getattr(p,'_annotation_offsets',{}).get(side,0)
        for track,next_gap in ordered(p,getattr(p,side+'_annotations'),backwards):
            height=p._annot_height(track)
            labels=list(track.df.columns) if isinstance(track,SimpleAnnotation) and track.df is not None else [track.label]
            if backwards:labels=labels[::-1]
            for label in labels:
                near=cursor-height if backwards else cursor
                geometry=name_geometry(track,p,0,body_height if vertical else body_width,near,height,vertical,label)
                if geometry is not None:
                    x,y,label,size,anchor,bold,rotation,_,italic=geometry
                    node=dict(x=x,y=y,text=label,size=size,anchor=anchor,bold=bold,rotation=rotation,italic=italic,family=name_family(track) or p._appearance.font_family)
                    records.append((track,str(label),vertical,node))
                panel=(near,0,near+height,body_height) if vertical else (0,near,body_width,near+height)
                panels.append((track,panel))
                for axis_side,padding in getattr(track,'axis_padding',lambda p:{})(p).items():
                    x0,y0,x1,y1=panel
                    if axis_side=='top':box=(x0,y0-padding,x1,y0)
                    elif axis_side=='bottom':box=(x0,y1,x1,y1+padding)
                    elif axis_side=='left':box=(x0-padding,y0,x0,y1)
                    else:box=(x1,y0,x1+padding,y1)
                    axis_boxes.append(box)
                cursor+=(-1 if backwards else 1)*(height+p._annot_gap_px)
            cursor+=(-1 if backwards else 1)*(next_gap-p._annot_gap_px)
    def intersects(a,b):return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
    for track,label,vertical,node in records:
        box=envelope(node,p._appearance.font_family)
        side=name_side(track)
        # Matrix simple tracks own several bands; sibling bands also obscure names.
        obstacles=[b for _,b in panels] if vertical and side in ('left','right') else []
        obstacles+=axis_boxes
        if vertical and side in ('left','right'):
            obstacles+=[envelope(peer,p._appearance.font_family) for owner,other,_,peer in records if peer is not node]
        for _ in range(len(obstacles)+1):
            collisions=[b for b in obstacles if intersects(box,b)]
            if not collisions or side not in ('left','right'):break
            dx=(min(b[0] for b in collisions)-gap-box[2]) if side=='left' else (max(b[2] for b in collisions)+gap-box[0])
            node['x']+=dx
            old_dx,dy=p._annotation_name_shifts.get((id(track),label),(0.,0.))
            p._annotation_name_shifts[(id(track),label)]=(old_dx+dx,dy)
            box=envelope(node,p._appearance.font_family)
    # Adjacent row plots can be narrower than their upright titles. Stagger
    # only unaligned titles; explicit collection alignment retains precedence.
    for track,label,vertical,node in records:
        side=name_side(track)
        if not vertical or side not in ('top','bottom') or node['rotation']!=0 or getattr(track,'_annotation_name_alignment',None):continue
        box=envelope(node,p._appearance.font_family)
        others=[envelope(peer,p._appearance.font_family) for owner,other,_,peer in records if peer is not node]
        for _ in range(len(records)+1):
            collisions=[b for b in others+axis_boxes if intersects(box,b)]
            if not collisions:break
            dy=min(b[1] for b in collisions)-gap-box[3] if side=='top' else max(b[3] for b in collisions)+gap-box[1]
            node['y']+=dy
            dx,old_dy=p._annotation_name_shifts.get((id(track),label),(0.,0.))
            p._annotation_name_shifts[(id(track),label)]=(dx,old_dy+dy)
            box=envelope(node,p._appearance.font_family)
    boxes=[envelope(node,p._appearance.font_family) for _,_,_,node in records]
    return union(boxes) if boxes else None
