"""Measured heatmap-name/title envelopes in the native sinks' coordinates."""
import math
from functools import lru_cache
import numpy as np
from PIL import ImageFont
from .style import font_path


@lru_cache(maxsize=128)
def _font(family,size,bold=False,italic=False):
    return ImageFont.truetype(font_path(bold,family,italic),max(1,round(size)))


def fit_text(text,size,maxwidth,family,bold=False,italic=False):
    text=str(text);font=_font(family,size,bold,italic)
    if font.getlength(text)<=maxwidth:return text
    low,high=0,len(text)
    while low<high:
        middle=(low+high+1)//2
        if font.getlength(text[:middle]+'…')<=maxwidth:low=middle
        else:high=middle-1
    return text[:low]+'…'


def envelope(node,family):
    if 'title_box' in node:
        w,h=node['title_box'];box=(-w/2,-h/2,w/2,h/2)
    else:
        anchor={'start':'l','middle':'m','end':'r'}[node['anchor']]+'m'
        box=_font(node.get('family',family),node['size'],node.get('bold',False),node.get('italic',False)).getbbox(node['text'],anchor=anchor)
    pad=node.get('title_padding',0)
    box=(box[0]-pad,box[1]-pad,box[2]+pad,box[3]+pad)
    points=np.array([[box[0],box[1]],[box[0],box[3]],[box[2],box[1]],[box[2],box[3]]],float)
    angle=math.radians(node['rotation'] or 0)
    points=points@np.array([[math.cos(angle),math.sin(angle)],[-math.sin(angle),math.cos(angle)]])
    points+=np.array([node['x'],node['y']])
    return (*points.min(axis=0),*points.max(axis=0))


def union(boxes):
    boxes=list(boxes)
    if not boxes:return None
    return (min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))


def move(nodes,dx,dy):
    return [{**n,'x':n['x']+dx,'y':n['y']+dy} for n in nodes]


def track(p,axis,cell,breaks,gap,label_text):
    """Nodes measured relative to their outer body/annotation edge.

    Candidate thinning bounds font measurement work by display space for auto
    names. Explicit all retains every caller-requested name. R rotation angles
    are counterclockwise; native SVG/sink rotations are clockwise.
    """
    from .text_styles import name_style,maximum_fontsize
    row=axis=='row';style_axis='row' if row else 'column';size=maximum_fontsize(p,style_axis)
    count=len(p.row_names if row else p.col_names)
    if size==0 or not (p.show_rownames if row else p.show_colnames):return [],[],0.
    side=p.row_names_side if row else p.column_names_side
    rotation=-(p.row_names_rot if row else p.column_names_rot)
    stride=1 if p.label_policy=='all' else max(1,math.ceil(size*1.15/max(cell,1e-12)))
    ids=np.arange(0,count,stride)
    nodes=[];along_sizes=[]
    for i in ids:
        names=p.row_names if row else p.col_names
        style=name_style(p,style_axis,names[i]);actual_size=style['size']
        limit=p._visual_options.get('row_names_max_width_mm' if row else 'column_names_max_height_mm',60)
        text=fit_text(label_text(p,axis,i),actual_size,p._appearance.mm(limit),style.get('family',p._appearance.font_family),style['bold'],style['italic'])
        anchor=('start' if side=='right' else 'end') if row else 'middle'
        node=dict(index=int(i),text=text,anchor=anchor,rotation=rotation,x=0.,y=0.,**style)
        x0,y0,x1,y1=envelope(node,p._appearance.font_family)
        from .appearance import _coord
        center=_coord(i,cell,breaks,gap)+cell/2
        if row:
            node['x']=-x0 if side=='right' else -x1
            node['y']=center
            along_sizes.append(y1-y0)
        else:
            node['x']=center-(x0+x1)/2
            node['y']=-y0 if side=='bottom' else -y1
            along_sizes.append(x1-x0)
        nodes.append(node)
    if p.label_policy=='auto' and along_sizes:
        every=max(1,math.ceil((max(along_sizes)+p._appearance.mm(.5))/(stride*cell)))
        nodes=nodes[::every];ids=ids[::every]
    boxes=[envelope(n,p._appearance.font_family) for n in nodes]
    depth=max((b[2]-b[0] if row else b[3]-b[1] for b in boxes),default=0.)
    if p._visual_options.get(style_axis+'_names_centered',False):
        target=depth/2*(1 if side in ('right','bottom') else -1)
        for node,box in zip(nodes,boxes):node['x' if row else 'y']+=target-(box[0 if row else 1]+box[2 if row else 3])/2
    return ids,nodes,depth
