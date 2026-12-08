"""Portable drawing contexts for R-like component decoration in Python.

Coordinates within a context are normalized to [0,1], origin top-left.
Lengths of strokes/fonts are canvas pixels. Component size queries default to
physical millimetres; no R grid viewport or plotting runtime is required.
"""
from .slice_geometry import slice_gaps
from dataclasses import dataclass
from xml.sax.saxutils import escape,quoteattr


@dataclass(frozen=True)
class DrawingContext:
    sink: object
    x: float
    y: float
    width: float
    height: float
    def rect(self,x=0,y=0,width=1,height=1,fill='none',stroke='none',stroke_width=1):
        self.sink.write(f'<rect x="{self.x+x*self.width}" y="{self.y+y*self.height}" width="{width*self.width}" height="{height*self.height}" fill={quoteattr(str(fill))} stroke={quoteattr(str(stroke))} stroke-width="{stroke_width}"/>')
    def text(self,text,x=.5,y=.5,fontsize=12,color='black',anchor='middle'):
        self.sink.write(f'<text x="{self.x+x*self.width}" y="{self.y+y*self.height}" font-size="{fontsize}" fill={quoteattr(str(color))} text-anchor={quoteattr(anchor)} dominant-baseline="middle">{escape(str(text))}</text>')
    def line(self,x1,y1,x2,y2,color='black',width=1):
        self.sink.write(f'<line x1="{self.x+x1*self.width}" y1="{self.y+y1*self.height}" x2="{self.x+x2*self.width}" y2="{self.y+y2*self.height}" stroke={quoteattr(str(color))} stroke-width="{width}"/>')
    def circle(self,x=.5,y=.5,radius=.05,fill='black'):
        self.sink.write(f'<circle cx="{self.x+x*self.width}" cy="{self.y+y*self.height}" r="{radius*min(self.width,self.height)}" fill={quoteattr(str(fill))}/>')

    def inset(self,*,left=0,right=0,top=0,bottom=0):
        from .decoration_context import inset
        return inset(self,left=left,right=right,top=top,bottom=bottom)

    def scaled(self,*,xlim=(0,1),ylim=(0,1),y_up=True):
        from .decoration_context import scaled
        return scaled(self,xlim=xlim,ylim=ylim,y_up=y_up)


def components(p):
    if hasattr(p,'_component_boxes'):return dict(p._component_boxes)
    l=p._last_layout;a=p._appearance
    x,y,w,h=l['heatmap_x'],l['heatmap_y'],l['heatmap_w'],l['heatmap_h']
    gap=a.mm(1)
    c={'heatmap_body':(x,y,w,h),
       'row_dend':l.get('row_dend_component_box',l['row_dend_box']),
       'column_dend':l.get('column_dend_component_box',l['column_dend_box']),
       'row_names':l['row_names_box'],
       'column_names':l['column_names_box'],
       'row_title':(x,y,0.,0.),
       'column_title':(x,y,0.,0.)}
    from .name_layout import envelope,union
    from .annotations_extra import _Track
    for component in ('row_title','column_title'):
        box=union(envelope(node,a.font_family) for node in l['title_nodes'] if node['component']==component)
        if box:
            x0,y0,x1,y1=box;c[component]=(x0,y0,x1-x0,y1-y0)
    aliases={};ambiguous=set()
    for side in ('top','bottom','left','right'):
        cursor={'top':y-gap,'bottom':y+h+gap,'left':x-gap,'right':x+w+gap}[side]
        cursor+=(-1 if side=='left' else 1)*getattr(p,'_annotation_offsets',{}).get(side,0)
        tracks=getattr(p,side+'_annotations')
        from .annotation_layout import ordered
        for ha,next_gap in ordered(p,tracks,side in ('top','left')):
            columns=list(ha.df.columns) if ha.df is not None else [ha.label or 'annotation']
            if getattr(ha,'n_tracks',None)==1 or isinstance(ha,_Track) and ha.label is not None:columns=[ha.label or 'barplot']
            if side in ('top','left'):columns=columns[::-1]
            for name in columns:
                height=p._annot_height(ha)
                if side=='top':box=(x,cursor-height,w,height)
                elif side=='bottom':box=(x,cursor,w,height)
                elif side=='left':box=(cursor-height,y,height,h)
                else:box=(cursor,y,height,h)
                c[f'{side}_annotation:{name}']=box
                if str(name) in aliases:
                    c.pop(str(name),None);ambiguous.add(str(name))
                elif str(name) not in c and str(name) not in ambiguous:
                    c[str(name)]=box;aliases[str(name)]=side
                cursor+=(-1 if side in ('top','left') else 1)*(height+p._annot_gap_px)
            cursor+=(-1 if side in ('top','left') else 1)*(next_gap-p._annot_gap_px)
    kinds={id(lg):kind for kind,lg,_ in l.get('legend_objects',[])}
    grouped={}
    for scene in l.get('legend_scenes',[]):
        sx,sy,_,_=scene['box']
        for lg,(_,dx,dy,item) in zip(scene['packed'].legends,scene['layout']['items']):
            kind=kinds[id(lg)]+'_legend'
            box=(sx+dx,sy+dy,item['width'],item['height'])
            c[f'{kind}:{len(grouped.get(kind,[]))}']=box
            grouped.setdefault(kind,[]).append(box)
    for kind,boxes in grouped.items():
        x0=min(b[0] for b in boxes);y0=min(b[1] for b in boxes)
        c[kind]=(x0,y0,max(b[0]+b[2] for b in boxes)-x0,max(b[1]+b[3] for b in boxes)-y0)
    return c


def _decorate(obj,component,fun,**selection):
    from .api import HeatmapList
    from .decoration_selection import index
    if not callable(fun):raise TypeError('decoration must be a callable accepting DrawingContext')
    if not isinstance(obj,HeatmapList) and getattr(obj,'style',None)!='complexheatmap':raise ValueError('portable decorations require style="complexheatmap"')
    selection={key:index(value) for key,value in selection.items()}
    if isinstance(obj,HeatmapList) and '/' in component:
        from .object_ops import heatmap_names
        prefix,local=component.split('/',1);names=heatmap_names(obj)
        if prefix.isdigit():position=int(prefix)
        else:
            if names.count(prefix)!=1:raise ValueError('unknown or ambiguous decoration component prefix')
            position=names.index(prefix)
        if not 0<=position<len(names):raise IndexError('decoration component index is out of range')
        component=str(position)+'/'+local
    obj._decorations=list(getattr(obj,'_decorations',[]))+[(component,fun,selection)]
    return obj


def decorate_heatmap_body(obj,fun,row_slice=None,column_slice=None):return _decorate(obj,'heatmap_body',fun,row_slice=row_slice,column_slice=column_slice)
def decorate_component(obj,name,fun,*,row_slice=None,column_slice=None):return _decorate(obj,str(name),fun,row_slice=row_slice,column_slice=column_slice)
def decorate_annotation(obj,name,fun,*,slice=None):return _decorate(obj,str(name),fun,slice=slice)
def _axis(which):
    if which not in ('row','column'):raise ValueError('which must be row or column')
    return which
def decorate_dend(obj,fun,which='column',*,slice=None):return _decorate(obj,_axis(which)+'_dend',fun,slice=slice)
def decorate_row_dend(obj,fun,*,slice=None):return decorate_dend(obj,fun,'row',slice=slice)
def decorate_column_dend(obj,fun,*,slice=None):return decorate_dend(obj,fun,'column',slice=slice)
def decorate_dimnames(obj,fun,which='column',*,slice=None):return _decorate(obj,_axis(which)+'_names',fun,slice=slice)
def decorate_row_names(obj,fun,*,slice=None):return decorate_dimnames(obj,fun,'row',slice=slice)
def decorate_column_names(obj,fun,*,slice=None):return decorate_dimnames(obj,fun,'column',slice=slice)
def decorate_title(obj,fun,which='column',*,slice=None):return _decorate(obj,_axis(which)+'_title',fun,slice=slice)
def decorate_row_title(obj,fun,*,slice=None):return decorate_title(obj,fun,'row',slice=slice)
def decorate_column_title(obj,fun,*,slice=None):return decorate_title(obj,fun,'column',slice=slice)


def render_decorations(p,f,only=None):
    if not getattr(p,'_decorations',None):return
    from .decoration_selection import slice_box
    c=components(p)
    for name,fun,selection in p._decorations:
        if only is not None and name!=only:continue
        if name not in c:raise KeyError(f'unknown component {name!r}; available: {list(c)}')
        x,y,w,h=c[name]
        if any(value is not None for value in selection.values()):
            source=p;local=name
            if hasattr(p,'_composed_views'):
                if '/' not in name:raise ValueError('slice selection requires a child component')
                prefix,local=name.split('/',1);source=p._composed_views[int(prefix)]
            source_box=components(source)[local]
            xx,yy,ww,hh=slice_box(source,local,source_box,selection)
            x+=xx-source_box[0];y+=yy-source_box[1];w=ww;h=hh
        if min(w,h)<=0:raise ValueError('decoration component has no visible area: '+name)
        fun(DrawingContext(f,x,y,w,h))


def list_components(obj):
    from .object_ops import prepare
    prepare(obj);return list(components(obj))
def _dimension(obj,name,axis,unit):
    from .object_ops import prepare,_dpi
    prepare(obj);size=components(obj)[name][axis];dpi=_dpi(obj)
    if unit=='px':return size
    if unit=='mm':return size/dpi*25.4
    if unit=='pt':return size/dpi*72
    raise ValueError('unit must be mm, pt or px')
def component_width(obj,name='heatmap_body',unit='mm'):return _dimension(obj,name,2,unit)
def component_height(obj,name='heatmap_body',unit='mm'):return _dimension(obj,name,3,unit)
def ht_size(obj):
    from .object_ops import make_layout,_dpi
    l=make_layout(obj);dpi=_dpi(obj);return {'width_mm':l['full_w']/dpi*25.4,'height_mm':l['full_h']/dpi*25.4}


__all__=['DrawingContext','decorate_component','decorate_heatmap_body','decorate_annotation','decorate_dend','decorate_row_dend','decorate_column_dend','decorate_dimnames','decorate_row_names','decorate_column_names','decorate_title','decorate_row_title','decorate_column_title','list_components','component_width','component_height','ht_size']
