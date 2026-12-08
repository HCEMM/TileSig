"""Portable annotation axes, in the same coordinate system as the fast renderer."""
from copy import deepcopy
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
import math

import numpy as np
from matplotlib.colors import to_hex

from .style import Appearance, text_width


def default_axis_param(which='column'):
    if which not in ('column','row'):raise ValueError('which must be column or row')
    return dict(at=None,labels=None,labels_rot=0,
                gp={'fontsize':8},side='left' if which=='column' else 'top',
                facing='outside',direction='normal')


def axis_parameters(params=None,which='column'):
    result=default_axis_param(which)
    params=deepcopy(params or {})
    unknown=set(params)-set(result)
    if unknown:raise TypeError('unknown axis parameters: '+', '.join(sorted(unknown)))
    result.update(params)
    allowed=('top','bottom') if which=='row' else ('left','right')
    if result['side'] not in allowed:raise ValueError(f"axis side for {which} annotations must be one of {allowed}")
    # Validate even before the actual data scale is available.
    AnnotationAxis(scale=(0,1),**result)
    return result


class AnnotationAxis:
    """Numeric ticks, labels and physical text measurements.

    ``gp`` maps fontsize (points), col and lwd (points). All text/line geometry
    is portable to SVG, PNG and PDF. Explicit native values are never rescaled.
    """
    def __init__(self,at=None,labels=None,labels_rot=0,gp=None,side='left',
                 facing='outside',direction='normal',scale=None):
        if side not in ('left','right','top','bottom'):raise ValueError('invalid axis side')
        if facing not in ('inside','outside'):raise ValueError('facing must be inside or outside')
        if direction not in ('normal','reverse'):raise ValueError('direction must be normal or reverse')
        if scale is None:raise ValueError('an explicit scale is required outside a heatmap annotation')
        values=np.asarray(scale,dtype=float)
        if values.shape!=(2,) or not np.isfinite(values).all() or values[1]<=values[0]:raise ValueError('scale must contain two increasing finite numbers')
        gp=deepcopy(gp or {})
        unknown=set(gp)-{'fontsize','col','lwd'}
        if unknown:raise TypeError('unknown axis gp parameters: '+', '.join(sorted(unknown)))
        self.fontsize=float(gp.get('fontsize',8));self.linewidth=float(gp.get('lwd',.5))
        if not np.isfinite([self.fontsize,self.linewidth,labels_rot]).all() or self.fontsize<=0 or self.linewidth<0:raise ValueError('axis sizes must be finite; fontsize must be positive')
        self.color=to_hex(gp.get('col','black'))
        self.scale=values;self.side=side;self.facing=facing;self.direction=direction;self.labels_rot=float(labels_rot)
        self._auto_ticks=at is None and labels is None
        if at is None:
            from .appearance import nice_ticks
            at=nice_ticks(*values)
        self.at=np.asarray(at,dtype=float)
        if self.at.ndim!=1 or not np.isfinite(self.at).all():raise ValueError('at must be a finite vector')
        self.labels=[f'{v:g}' for v in self.at] if labels is None else list(map(str,labels))
        if len(self.labels)!=len(self.at):raise ValueError('labels must have the same length as at')

    def padding(self,a):
        if self.facing=='inside':return 0.
        font=a.pt(self.fontsize)
        theta=math.radians(self.labels_rot)
        widths=[text_width(s,font,family=a.font_family) for s in self.labels]
        if self.side in ('left','right'):
            extent=max((abs(math.cos(theta))*w+abs(math.sin(theta))*font for w in widths),default=0)
        else:extent=max((abs(math.sin(theta))*w+abs(math.cos(theta))*font for w in widths),default=0)
        return a.mm(2)+extent+a.pt(1)

    def draw_at(self,f,start,end,position,a=None):
        """Draw along a value axis; start/end are coordinates for min/max."""
        a=a or Appearance(96)
        horizontal=self.side in ('top','bottom')
        sign=(-1 if self.side in ('left','top') else 1)*(1 if self.facing=='outside' else -1)
        tick=a.mm(1);label_offset=a.mm(2);font=a.pt(self.fontsize)
        def line(x1,y1,x2,y2):
            f.write(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{self.color}" stroke-width="{a.pt(self.linewidth)}"/>')
        line(start,position,end,position) if horizontal else line(position,start,position,end)
        visible=[]
        for index,(v,label) in enumerate(zip(self.at,self.labels)):
            fraction=(v-self.scale[0])/(self.scale[1]-self.scale[0])
            if self.direction=='reverse':fraction=1-fraction
            if not 0<=fraction<=1:continue
            value=start+fraction*(end-start)
            width=text_width(label,font,family=a.font_family)
            theta=math.radians(self.labels_rot)
            extent=abs(math.cos(theta))*width+abs(math.sin(theta))*font if horizontal else abs(math.sin(theta))*width+abs(math.cos(theta))*font
            center=value
            if horizontal and self._auto_ticks and extent<=abs(end-start):
                center=min(max(value,min(start,end)+extent/2),max(start,end)-extent/2)
            visible.append((index,center,extent))
        allowed={i for i,_,_ in visible}
        centers={i:center for i,center,_ in visible}
        if self._auto_ticks:
            chosen=[]
            for item in sorted(visible,key=lambda item:item[1]):
                if not chosen or item[1]-item[2]/2>=chosen[-1][1]+chosen[-1][2]/2+a.mm(.75):chosen.append(item)
            allowed={i for i,_,_ in chosen}
        for index,(v,label) in enumerate(zip(self.at,self.labels)):
            fraction=(v-self.scale[0])/(self.scale[1]-self.scale[0])
            if fraction<0 or fraction>1:continue
            if self.direction=='reverse':fraction=1-fraction
            value=start+fraction*(end-start)
            if horizontal:
                line(value,position,value,position+sign*tick)
                x,y=centers.get(index,value),position+sign*label_offset
                # Account for the rotated text half-height so outside labels
                # remain outside without placing their center on the edge.
                width=text_width(label,font,family=a.font_family)
                theta=math.radians(self.labels_rot)
                y+=sign*(abs(math.sin(theta))*width+abs(math.cos(theta))*font)/2
                anchor='middle'
            else:
                line(position,value,position+sign*tick,value)
                x,y=position+sign*label_offset,value
                anchor='end' if sign<0 else 'start'
            if index not in allowed:continue
            rotation=f' transform="rotate({-self.labels_rot},{x},{y})"' if self.labels_rot else ''
            f.write(f'<text x="{x}" y="{y}" font-family={quoteattr(a.font_family)} font-size="{font}" fill="{self.color}" text-anchor="{anchor}" dominant-baseline="middle"{rotation}>{escape(label)}</text>')

    def save(self,path,fmt=None,dpi=300,length_mm=40):
        from .pdf_renderer import PdfSink
        from .api import _save_ops
        if not np.isfinite(length_mm) or length_mm<=0:raise ValueError('length_mm must be positive and finite')
        a=Appearance(dpi);pad=a.mm(3)+self.padding(a)
        length=a.mm(length_mm)
        horizontal=self.side in ('top','bottom')
        w,h=(length+2*pad,2*pad) if horizontal else (2*pad,length+2*pad)
        position=pad
        sink=PdfSink()
        start,end=(pad,pad+length) if horizontal else (pad+length,pad)
        self.draw_at(sink,start,end,position,a)
        _save_ops(sink,math.ceil(w),math.ceil(h),dpi,a.font_family,path,fmt)


def annotation_axis_grob(**kwargs):return AnnotationAxis(**kwargs)

def grid_annotation_axis(sink,*,start,end,position,appearance=None,**kwargs):
    """Draw an axis onto a portable sink instead of R's implicit viewport."""
    axis=AnnotationAxis(**kwargs);axis.draw_at(sink,start,end,position,appearance);return axis


__all__=['AnnotationAxis','default_axis_param','annotation_axis_grob','grid_annotation_axis']
