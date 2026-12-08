"""Additional annotation tracks rendered through the existing SVG sink protocol.

These are explicit Python mappings, not complete R argument compatibility. Numeric
matrices have *items in rows* and series/replicates in columns. Series/DataFrame
indices identify heatmap rows/columns; unnamed sequences are positional (the
renderer must bind them to heatmap identifiers before reindexing). One annotation
reserves one band, including multiseries/distribution input. Distances, font sizes
and ``height`` use the renderer's SVG coordinate units, not R ``grid::unit``.

Factories accept ``side`` or ``which='row'/'column'``, plus ``height``, ``fontsize``
and ``label``. Supported Python ``gp`` dictionaries, point symbols and numeric
``axis_param`` are explicit; unknown options raise TypeError. Direct font/height
arguments retain canvas units, while gp font sizes and named annotation styles
use physical points. Density heatmap strips and overlapping joyplot ridges share
the native sinks. Exact R KDE/grid viewport semantics remain partial. Custom
callbacks receive an :class:`AnnotationPanel` with portable primitive helpers.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Callable

import numpy as np
from .slice_geometry import gap_at,gap_total,slice_gaps
import pandas as pd
from PIL import Image

from .annotation import AnnotationBase, _escape_xml, _resolve_fontsize, _resolve_height


__all__ = [
    'DistributionBoxplotAnnotation', 'PointsAnnotation', 'LinesAnnotation', 'HistogramAnnotation', 'DensityAnnotation',
    'JoyplotAnnotation', 'TextAnnotation', 'MarkAnnotation', 'BlockAnnotation',
    'NumericAnnotation', 'SummaryAnnotation', 'ImageAnnotation', 'EmptyAnnotation',
    'CustomAnnotation', 'ZoomAnnotation', 'HorizonAnnotation', 'TextboxAnnotation',
    'AnnotationPanel', 'anno_points', 'anno_lines', 'anno_histogram', 'anno_density',
    'anno_joyplot', 'anno_text', 'anno_mark', 'anno_block', 'anno_numeric',
    'anno_summary', 'anno_image', 'anno_empty', 'anno_customize', 'anno_link',
    'anno_zoom', 'anno_horizon', 'anno_textbox', 'row_anno_points',
    'row_anno_density', 'row_anno_histogram', 'row_anno_text',
]


def _num(value):
    """Finite samples only; missing/scalar values become empty/singleton arrays."""
    try:
        x = np.asarray(value, dtype=float).ravel()
    except (TypeError, ValueError):
        return np.empty(0)
    return x[np.isfinite(x)]


def _limits(values, explicit=None, name='ylim'):
    if explicit is not None:
        x = np.asarray(explicit, dtype=float)
        if x.shape != (2,) or not np.all(np.isfinite(x)) or x[1] <= x[0]:
            raise ValueError(f'{name} must contain two increasing finite numbers')
        return float(x[0]), float(x[1])
    chunks = [_num(v) for v in values]
    x = np.concatenate(chunks) if chunks else np.empty(0)
    lo, hi = (float(x.min()), float(x.max())) if x.size else (0., 1.)
    if lo == hi:
        pad = max(abs(lo) * .05, .5)
        lo, hi = lo - pad, hi + pad
    return lo, hi


def _svg(f, tag, **attrs):
    f.write('<' + tag + ' ' + ' '.join(f'{k.replace("_", "-")}="{_escape_xml(v)}"'
                                     for k, v in attrs.items()) + '/>')


def _text(f,x,y,text,fontsize=10,color='#222222',rotate=0,*,bold=False,italic=False,family='Arial'):
    transform = f' transform="rotate({float(rotate)} {x} {y})"' if rotate else ''
    f.write(f'<text x="{x}" y="{y}" fill="{_escape_xml(color)}" '
            f'font-family="{_escape_xml(family)}" font-size="{fontsize}" font-weight="{"bold" if bold else "normal"}" font-style="{"italic" if italic else "normal"}" '
            f'text-anchor="middle" dominant-baseline="middle"{transform}>'
            f'{_escape_xml(text)}</text>')


@dataclass(frozen=True)
class AnnotationPanel:
    """Callback panel in final canvas coordinates; indices are zero-based display positions.

    ``names`` are item identifiers and ``values`` follow the same order. ``rect``
    fills the whole panel; ``text`` places a centered escaped label; ``line`` takes
    canvas coordinates. ``sink.write`` is available for advanced SVG primitives,
    but only primitives supported by the native sinks are portable to all formats.
    """
    sink: object
    x: float
    y: float
    width: float
    height: float
    indices: tuple
    names: tuple
    values: tuple
    direction: str
    fontsize: float
    group: object = None
    fontfamily: str = 'Arial'

    def rect(self, fill='none', stroke='none', stroke_width=1):
        _svg(self.sink, 'rect', x=self.x, y=self.y, width=self.width,
             height=self.height, fill=fill, stroke=stroke, stroke_width=stroke_width)

    def text(self, text, color='#222222'):
        _text(self.sink, self.x + self.width / 2, self.y + self.height / 2,
              text, self.fontsize, color,family=self.fontfamily)

    def line(self, x1, y1, x2, y2, color='#222222', width=1):
        _svg(self.sink, 'line', x1=x1, y1=y1, x2=x2, y2=y2,
             stroke=color, stroke_width=width)


class _Track(AnnotationBase):
    _draws_own_border = True
    auto_height_ratio = 2.0

    def __init__(self, x=None, *, side=None, which=None, height=None, fontsize=None,
                 label=None, color='#4682b4', border=False, axis=False, axis_param=None, gp=None,width=None):
        if which not in (None, 'row', 'column'):
            raise ValueError("which must be 'row' or 'column'")
        side = side or ('left' if which == 'row' else 'top')
        if side not in ('top', 'bottom', 'left', 'right'):
            raise ValueError('side must be top, bottom, left or right')
        if which is not None and ((side in ('left', 'right')) != (which == 'row')):
            raise ValueError('side conflicts with which')
        if width is not None:
            if side not in ('left','right'):raise ValueError('width is a physical row annotation thickness; use height for column tracks')
            if height is not None:raise ValueError('width conflicts with native canvas-unit height')
            if isinstance(width,(bool,np.bool_)) or not isinstance(width,(int,float,np.integer,np.floating)) or not np.isfinite(width) or width<=0:
                raise ValueError('width must be positive finite mm')
        if height is not None and (not np.isfinite(height) or height < 0):
            raise ValueError('height must be finite and nonnegative')
        self._positional = x is not None and not isinstance(x, (pd.Series, pd.DataFrame))
        self._positional_input = self._positional
        if isinstance(x, pd.DataFrame):
            values = [row[0] if x.shape[1] == 1 else row for row in x.to_numpy()]
            index = x.index.copy()
        elif isinstance(x, pd.Series):
            values, index = list(x), x.index.copy()
        elif x is not None:
            values, index = list(x), None
        else:
            values, index = None, None
        if index is not None:
            index = index.map(str)
            if index.has_duplicates:
                raise ValueError('duplicate item identifiers are not supported')
        frame = None if values is None else pd.DataFrame(
            {label or 'value': pd.Series(values, index=index, dtype=object).infer_objects()})
        super().__init__(df=frame, side=side, height=height, fontsize=fontsize, label=label)
        if width is not None:self._fixed_height_mm=self._r_width_mm=float(width)
        self._graphical_ids=None if frame is None else pd.Series(np.arange(len(frame)),index=frame.index.map(str))
        from .graphics import validate_gp,gp_value
        if gp is not None and 'fontfamily' in gp and (not isinstance(gp['fontfamily'],str) or not gp['fontfamily'].strip()):
            raise ValueError('gp fontfamily must be a nonempty scalar family name')
        self.gp=validate_gp(gp,{'col','fill','lwd','fontsize','fontface','fontfamily'})
        self.color=gp_value(self.gp,'col',0,gp_value(self.gp,'fill',0,color))
        self.border,self.axis=bool(border),bool(axis)
        self._multiseries=False
        if values is not None:
            self._multiseries=any(isinstance(v,(list,tuple,np.ndarray,pd.Series)) and np.ndim(v)>0 and len(v)>1 for v in values)
        from .axes import axis_parameters
        self.axis_param=dict(axis_param or {})
        axis_parameters(self.axis_param,'row' if side in ('left','right') else 'column')

    def _font_family(self,default='Arial'):
        if 'fontfamily' not in self.gp:return default
        from .style import resolved_font_family
        return resolved_font_family(self.gp['fontfamily'])

    def _style_index(self,i):
        if self._graphical_ids is None or self.df is None:return i
        return int(self._graphical_ids.get(str(self.df.index[i]),i))

    def _items(self, renderer, vertical, n):
        if self.df is not None:
            return list(self.df.iloc[:, 0]), tuple(self.df.index)
        matrix = np.asarray(renderer._matrix_sorted)
        arr = matrix if vertical else matrix.T
        names = getattr(renderer, 'row_names' if vertical else 'col_names', None)
        if names is None:
            names = range(len(arr))
        if len(names) != len(arr):
            raise ValueError('finalized names do not match annotation data length')
        return list(arr), tuple(names)

    def draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer):
        if direction not in ('up', 'down', 'left', 'right'):
            raise ValueError('direction must be up, down, left or right')
        vertical = direction in ('left', 'right')
        height = float(getattr(self,'_zoom_height_float',_resolve_height(renderer, self)))
        if hasattr(self,'_r_width_mm'):
            if getattr(renderer,'style','complexheatmap')!='complexheatmap':raise ValueError('physical annotation width requires native complexheatmap style')
            if self.height is None:height=renderer._appearance.mm(self._fixed_height_mm)
        font = self.resolved_fontsize(renderer)
        n = max((b for _, b in bounds), default=0)
        values, names = self._items(renderer, vertical, n)
        if len(values) < n:
            raise ValueError('annotation has fewer items than rendered bounds')
        positions = {}
        panels = []
        cursor = float(start_y if vertical else start_x)
        cross = float(start_x if vertical else start_y)
        for slice_index,(start, end) in enumerate(bounds):
            if end <= start:
                continue
            span = (end - start) * pixel_size
            near = cross - height if direction in ('up', 'left') else cross
            box = (near, cursor, height, span) if vertical else (cursor, near, span, height)
            panel = AnnotationPanel(f, *box, tuple(range(start, end)),
                                    tuple(names[start:end]), tuple(values[start:end]),
                                    direction, font,fontfamily=self._font_family())
            panels.append(panel)
            for i in range(start, end):
                positions[i] = cursor + (i - start + .5) * pixel_size
            cursor += span + gap_at(gap_pixels,slice_index)
        if not panels or height == 0:
            return
        if getattr(self,'background',False):self._draw_background(f,values,panels,positions,cross,height,direction)
        self._render(f, values, panels, positions, cross, height, pixel_size, direction, font)
        if self.label and getattr(self,'_show_annotation_name',True):
            if getattr(renderer,'style','legacy')=='complexheatmap':
                from .annotation_names import draw_name
                near=cross-height if direction in ('up','left') else cross
                start=panels[0].y if vertical else panels[0].x
                end=panels[-1].y+panels[-1].height if vertical else panels[-1].x+panels[-1].width
                draw_name(self,f,renderer,start,end,near,height,vertical)
            else:
                if vertical:label_x,label_y=panels[0].x+height/2,panels[0].y-font
                else:
                    label_x=panels[-1].x+panels[-1].width+font+len(str(self.label))*font*.3
                    label_y=panels[-1].y+height/2
                _text(f,label_x,label_y,self.label,font,family=self._font_family())
        for panel in panels:
            if self.border:
                panel.rect(stroke='#333333', stroke_width=.5)
        if self.axis:
            from .style import Appearance
            axis=self._axis_model(values,vertical)
            panel=panels[0] if axis.side in ('left','top') else panels[-1]
            coordinate=panel.y if axis.side=='top' else panel.y+panel.height if axis.side=='bottom' else panel.x if axis.side=='left' else panel.x+panel.width
            p0=self._point(0,0,cross,height,direction,reverse=False)
            p1=self._point(0,1,cross,height,direction,reverse=False)
            start,end=(p0[0],p1[0]) if vertical else (p0[1],p1[1])
            axis.draw_at(f,start,end,coordinate,getattr(renderer,'_appearance',Appearance(96)))

    def resolved_fontsize(self,renderer):
        if self.fontsize is not None:return float(self.fontsize)
        if 'fontsize' in self.gp:
            from .style import Appearance
            from .graphics import gp_value
            return getattr(renderer,'_appearance',Appearance(96)).pt(float(gp_value(self.gp,'fontsize')))
        return _resolve_fontsize(renderer,None)

    def _data_limits(self,values,explicit=None):
        lo,hi=_limits(values,explicit)
        margin=(hi-lo)*getattr(self,'extend',0)
        return lo-margin,hi+margin

    def _axis_model(self,values,vertical):
        from .axes import AnnotationAxis,axis_parameters
        explicit=next((getattr(self,k) for k in ('ylim','xlim','rg') if getattr(self,k,None) is not None),None)
        lo,hi=self._data_limits(values,explicit)
        return AnnotationAxis(scale=(lo,hi),**axis_parameters(self.axis_param,'row' if vertical else 'column'))

    def axis_padding(self,renderer):
        if not self.axis:return {}
        from .style import Appearance
        vertical=self.side in ('left','right')
        n=len(renderer.row_names if vertical else renderer.col_names)
        values,_=self._items(renderer,vertical,n)
        axis=self._axis_model(values,vertical)
        return {axis.side:axis.padding(getattr(renderer,'_appearance',Appearance(96)))}

    def _point(self,along, fraction, cross, height, direction,reverse=True):
        # Four units of padding prevent strokes/points touching adjacent bands.
        if reverse and self.axis_param.get('direction')=='reverse':fraction=1-fraction
        pad = min(4., height / 4)
        offset = pad + np.clip(fraction, 0, 1) * max(0, height - 2 * pad)
        offset *= -1 if direction in ('up', 'left') else 1
        return (cross + offset, along) if direction in ('left', 'right') else (along, cross + offset)


def _boxplot_statistics(values):
    """R/Tukey hinges, 1.5-IQR whiskers and outliers for finite observations."""
    v=np.sort(_num(values))
    if not len(v):return np.full(5,np.nan),np.empty(0)
    n=len(v);hinge=np.floor((n+3)/2)/2
    positions=np.array([1,hinge,(n+1)/2,n+1-hinge,n])-1
    stats=(v[np.floor(positions).astype(int)]+v[np.ceil(positions).astype(int)])/2
    iqr=stats[3]-stats[1]
    outside=(v<stats[1]-1.5*iqr)|(v>stats[3]+1.5*iqr)
    stats[0]=v[~outside].min();stats[4]=v[~outside].max()
    return stats,v[outside]


class DistributionBoxplotAnnotation(_Track):
    """Tukey boxplots in every orientation; one finite distribution per item."""
    def __init__(self,x=None,*,ylim=None,box_color='#cccccc',whisker_color='#222222',outlier_color='#222222',width_frac=None,show_outliers=None,outlier_radius=1.5,extend=.05,axis=True,border=True,outline=None,box_width=None,add_points=False,pch=None,size=None,pt_gp=None,**kwargs):
        from .graphics import validate_gp,draw_marker
        if outline is not None:
            if not isinstance(outline,(bool,np.bool_)):raise TypeError('outline must be boolean')
            if show_outliers is not None:raise TypeError('outline and show_outliers both supplied')
            show_outliers=outline
        if box_width is not None:
            if width_frac is not None:raise TypeError('box_width and width_frac both supplied')
            width_frac=box_width
        width_frac=.6 if width_frac is None else width_frac
        show_outliers=True if show_outliers is None else show_outliers
        if not isinstance(add_points,(bool,np.bool_)):raise TypeError('add_points must be boolean')
        self.add_points=bool(add_points)
        self._styled_points=pch is not None or size is not None or pt_gp is not None or self.add_points
        self.pt_gp=validate_gp(pt_gp,{'col','fill','lwd'})
        self._point_symbols=list(np.atleast_1d(16 if pch is None else pch))
        self._point_sizes=np.atleast_1d(2 if size is None else size).astype(float)
        if not len(self._point_sizes) or not np.isfinite(self._point_sizes).all() or np.any(self._point_sizes<=0):raise ValueError('size must contain positive finite mm')
        if not self._point_symbols:raise ValueError('pch must not be empty')
        from io import StringIO
        for marker in self._point_symbols:draw_marker(StringIO(),0,0,1,marker)
        if not np.isfinite(extend) or extend<0:raise ValueError('extend must be finite and nonnegative')
        self.extend=float(extend)
        super().__init__(x,axis=axis,border=border,**kwargs)
        if not 0<width_frac<=1:raise ValueError('width_frac must be in (0,1]')
        if outlier_radius=='auto':outlier_radius=1.5
        if not np.isfinite(outlier_radius) or outlier_radius<0:raise ValueError('outlier_radius must be finite and nonnegative')
        _limits([],ylim)
        self.ylim=ylim;self.box_color=box_color;self.whisker_color=whisker_color
        self.outlier_color=outlier_color;self.width_frac=width_frac
        self.show_outliers=bool(show_outliers);self.outlier_radius=outlier_radius
    def _data_limits(self,values,explicit=None):
        if explicit is None and not self.show_outliers:
            values=[_boxplot_statistics(v)[0][[0,4]] for v in values if _num(v).size]
        return super()._data_limits(values,explicit)

    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        from .graphics import gp_value
        lo,hi=self._data_limits(values,self.ylim)
        vertical=direction in ('left','right')
        for i,along in positions.items():
            fill=gp_value(self.gp,"fill",self._style_index(i),self.box_color)
            stroke=gp_value(self.gp,"col",self._style_index(i),self.whisker_color)
            linewidth=gp_value(self.gp,"lwd",self._style_index(i),.75)
            v=_num(values[i])
            if not len(v):continue
            (low,q1,median,q3,high),outliers=_boxplot_statistics(v)
            def point(value,offset=0):return self._point(along+offset,(value-lo)/(hi-lo),cross,height,direction)
            def line(a,b):_svg(f,'line',x1=a[0],y1=a[1],x2=b[0],y2=b[1],stroke=stroke,stroke_width=linewidth)
            half=pixel*self.width_frac/2
            line(point(low),point(high))
            for value in (low,high):line(point(value,-half/2),point(value,half/2))
            a,b=point(q1,-half),point(q3,half)
            _svg(f,'rect',x=min(a[0],b[0]),y=min(a[1],b[1]),width=abs(b[0]-a[0]),height=abs(b[1]-a[1]),fill=fill,stroke=stroke,stroke_width=linewidth)
            line(point(median,-half),point(median,half))
            if self.show_outliers:
                samples=v if self.add_points else outliers
                if self._styled_points:
                    from .graphics import draw_marker
                    from .style import Appearance
                    app=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
                    index=self._style_index(i)
                    radius=app.mm(self._point_sizes[index%len(self._point_sizes)])/2
                    offsets=np.linspace(-pixel*self.width_frac/4,pixel*self.width_frac/4,len(samples)) if self.add_points and len(samples)>1 else np.zeros(len(samples))
                    for value,offset in zip(samples,offsets):
                        x,y=point(value,offset)
                        draw_marker(f,x,y,radius,self._point_symbols[index%len(self._point_symbols)],
                                    gp_value(self.pt_gp,'col',index,self.outlier_color),gp_value(self.pt_gp,'fill',index),gp_value(self.pt_gp,'lwd',index,.75))
                else:
                    for value in samples:
                        x,y=point(value);_svg(f,'circle',cx=x,cy=y,r=self.outlier_radius,fill=self.outlier_color)


class PointsAnnotation(_Track):
    """Scatter track, with each item's scalar/vector drawn at that item's center.

    ``ylim`` clips values to the stated range; missing/nonfinite points are omitted.
    Matrix series share a scale and color. Marker radius uses canvas units.
    """
    def __init__(self,x,*,ylim=None,radius=None,size=2,pch=16,extend=.05,axis=True,border=True,background=False,**kwargs):
        if not isinstance(background,(bool,np.bool_)):raise TypeError('background must be boolean')
        self.background=bool(background)
        _limits([],ylim)
        if radius is not None and (not np.isfinite(radius) or radius<0):raise ValueError('radius must be finite and nonnegative')
        if not np.isfinite([size,extend]).all() or size<=0 or extend<0:raise ValueError('size must be positive and extend nonnegative')
        super().__init__(x,axis=axis,border=border,**kwargs)
        self.ylim,self.radius=ylim,None if radius is None else float(radius)
        self.size_mm,self.extend=float(size),float(extend)
        markers=list(pch) if isinstance(pch,(list,tuple,np.ndarray)) else [pch]
        from .graphics import draw_marker
        class Null:
            def write(self,text):pass
        if not markers:raise ValueError('pch must not be empty')
        for marker in markers:draw_marker(Null(),0,0,1,marker)
        self.pch=markers

    def _draw_background(self,f,values,panels,positions,cross,height,direction):
        vertical=direction in ('left','right')
        axis=self._axis_model(values,vertical)
        lo,hi=axis.scale
        for panel in panels:
            panel.rect(fill='#dddddd')
            start=panel.y if vertical else panel.x
            end=start+(panel.height if vertical else panel.width)
            for i in panel.indices:
                a=self._point(positions[i],0,cross,height,direction)
                b=self._point(positions[i],1,cross,height,direction)
                _svg(f,'line',x1=a[0],y1=a[1],x2=b[0],y2=b[1],stroke='#ffffff',stroke_width=1)
            for tick in axis.at:
                if not lo<=tick<=hi:continue
                fraction=(tick-lo)/(hi-lo)
                a=self._point(start,fraction,cross,height,direction)
                b=self._point(end,fraction,cross,height,direction)
                _svg(f,'line',x1=a[0],y1=a[1],x2=b[0],y2=b[1],stroke='#ffffff',stroke_width=1)

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        lo, hi = self._data_limits(values, self.ylim)
        from .graphics import gp_value,draw_marker
        from .style import Appearance
        appearance=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        radius=self.radius if self.radius is not None else appearance.mm(self.size_mm)/2
        for i,along in positions.items():
            try:samples=np.asarray(values[i],dtype=float).ravel()
            except (TypeError,ValueError):continue
            for series,v in enumerate(samples):
                if not np.isfinite(v):continue
                index=series if self._multiseries else self._style_index(i)
                x,y=self._point(along,(v-lo)/(hi-lo),cross,height,direction)
                draw_marker(f,x,y,radius,self.pch[index%len(self.pch)],
                            gp_value(self.gp,'col',index,self.color),gp_value(self.gp,'fill',index),
                            float(gp_value(self.gp,'lwd',index,.75)))


class LinesAnnotation(PointsAnnotation):
    """Series lines; optional local quadratic smoothing, independent marker gp.

    Smoothing fits 100 points per finite run with a .75 span and tricube
    weights. This native direct local fit does not reproduce R loess's
    interpolated kd-tree surface. Split gaps and missing runs remain separate.
    """
    def __init__(self, x, *, linewidth=1, add_points=None, smooth=False, pt_gp=None, **kwargs):
        if not isinstance(smooth,(bool,np.bool_)):
            raise TypeError('smooth must be boolean')
        from .graphics import validate_gp
        self.pt_gp=None if pt_gp is None else validate_gp(pt_gp,{'col','fill','lwd'})
        super().__init__(x, **kwargs)
        self.smooth=bool(smooth)
        self.linewidth=float(linewidth)
        self.add_points=self.smooth if add_points is None else bool(add_points)

    @staticmethod
    def _smooth_run(along, values):
        """Bounded direct quadratic LOESS; short runs retain straight segments."""
        x=np.asarray(along,dtype=float);y=np.asarray(values,dtype=float)
        if len(x)<3:return x,y
        # Fit in item-space, independent of canvas DPI and orientation.
        origin=x[0];scale=x[-1]-origin
        if scale<=0:return x,y
        x=(x-origin)/scale
        target=np.linspace(0.,1.,100);result=np.empty(100)
        count=min(len(x),max(3,int(np.ceil(.75*len(x)))))
        for i,value in enumerate(target):
            distances=np.abs(x-value)
            width=np.partition(distances,count-1)[count-1]
            width=max(width, np.finfo(float).eps)*(1+1e-5)
            weight=np.maximum(0.,1-(distances/width)**3)**3
            keep=weight>1e-20
            local=x[keep]-value
            design=np.column_stack((np.ones(len(local)),local,local*local))
            root=np.sqrt(weight[keep])
            result[i]=np.linalg.lstsq(design*root[:,None],y[keep]*root,rcond=None)[0][0]
        return origin+target*scale,result

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        lo, hi = self._data_limits(values, self.ylim)
        from .graphics import gp_value
        arrays = []
        for v in values:
            try:
                arrays.append(np.asarray(v, dtype=float).ravel())
            except (TypeError, ValueError):
                arrays.append(np.empty(0))
        for panel in panels:
            for series in range(max((len(arrays[i]) for i in panel.indices), default=0)):
                points = []
                raw_along,raw_values=[],[]
                def flush():
                    if self.smooth and len(raw_values)>=3:
                        xx,yy=self._smooth_run(raw_along,raw_values)
                        points[:]=[self._point(a,(v-lo)/(hi-lo),cross,height,direction) for a,v in zip(xx,yy)]
                    if len(points) >= 2:
                        _svg(f, 'polyline', points=' '.join(f'{x},{y}' for x, y in points),
                             fill='none', stroke=gp_value(self.gp,'col',series,self.color), stroke_width=gp_value(self.gp,'lwd',series,self.linewidth))
                    points.clear();raw_along.clear();raw_values.clear()
                for i in panel.indices:
                    if series >= len(arrays[i]) or not np.isfinite(arrays[i][series]):
                        flush()
                    else:
                        raw_along.append(positions[i]);raw_values.append(arrays[i][series])
                        points.append(self._point(positions[i], (arrays[i][series]-lo)/(hi-lo),
                                                  cross, height, direction))
                flush()
        if self.add_points:
            if self.pt_gp is None:
                super()._render(f, values, panels, positions, cross, height, pixel, direction, font)
            else:
                import copy
                markers=copy.copy(self);markers.gp=self.pt_gp;markers.color='black'
                PointsAnnotation._render(markers,f,values,panels,positions,cross,height,pixel,direction,font)


class HistogramAnnotation(_Track):
    """Per-item sample histograms: shared bin edges and globally scaled counts.

    Samples lie along band depth; count controls width within each item slot.
    ``bins``/``n_breaks`` specify an integer number of equal-width bins.
    """
    auto_height_ratio = 3.0

    def __init__(self,x,*,bins=10,n_breaks=None,xlim=None,breaks=None,right=False,include_lowest=True,axis=True,**kwargs):
        super().__init__(x,axis=axis,**kwargs)
        self.bins = int(n_breaks)-1 if n_breaks is not None else int(bins)
        if self.bins <= 0:
            raise ValueError('bins must be positive')
        _limits([], xlim, 'xlim')
        self.xlim = xlim
        self.breaks=None if breaks is None else np.asarray(breaks,float)
        if self.breaks is not None and (self.breaks.ndim!=1 or len(self.breaks)<2 or not np.isfinite(self.breaks).all() or np.any(np.diff(self.breaks)<=0)):raise ValueError('breaks must be increasing finite edges')
        self.right=bool(right);self.include_lowest=bool(include_lowest)

    def _data_limits(self,values,explicit=None):
        if self.breaks is not None:return float(self.breaks[0]),float(self.breaks[-1])
        return _limits(values,self.xlim if explicit is None else explicit,'xlim')

    def histogram_data(self,values=None):
        values=list(self.df.iloc[:,0]) if values is None else values
        lo,hi=_limits(values,self.xlim,'xlim')
        edges=np.linspace(lo,hi,self.bins+1) if self.breaks is None else self.breaks.copy()
        counts=[]
        for value in values:
            samples=_num(value)
            if self.right:
                ids=np.searchsorted(edges,samples,side='left')-1
                if self.include_lowest:ids[samples==edges[0]]=0
                ids=ids[(ids>=0)&(ids<len(edges)-1)]
                count=np.bincount(ids,minlength=len(edges)-1)
            else:count=np.histogram(samples,bins=edges)[0]
            counts.append(count)
        return {'breaks':edges,'counts':np.asarray(counts,dtype=int).reshape(len(values),len(edges)-1)}

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        from .graphics import gp_value
        data=self.histogram_data(values);edges=data['breaks'];lo,hi=edges[[0,-1]]
        counts={i:data['counts'][i] for i in positions}
        maximum = max((int(c.max()) for c in counts.values()), default=1) or 1
        for i, counts_i in counts.items():
            for j, count in enumerate(counts_i):
                if count == 0:
                    continue
                p1 = self._point(positions[i] - .4 * pixel * count/maximum,
                                 (edges[j]-lo)/(hi-lo), cross, height, direction)
                p2 = self._point(positions[i] + .4 * pixel * count/maximum,
                                 (edges[j+1]-lo)/(hi-lo), cross, height, direction)
                _svg(f, 'rect', x=min(p1[0], p2[0]), y=min(p1[1], p2[1]),
                     width=abs(p2[0]-p1[0]), height=abs(p2[1]-p1[1]), fill=gp_value(self.gp,'fill',self._style_index(i),self.color),stroke=gp_value(self.gp,'col',self._style_index(i),'none'),stroke_width=gp_value(self.gp,'lwd',self._style_index(i),.5))


class DensityAnnotation(_Track):
    """Gaussian KDE curves per item; ``type='lines'`` or filled ``'violin'``.

    KDE is evaluated on 64 shared support points; singleton/constant samples use
    an explicit Gaussian fallback of 5% of the common range. No random jitter.
    """
    auto_height_ratio = 3.0

    def __init__(self,x,*,xlim=None,type='lines',bandwidth=None,axis=True,border=True,max_density=None,heatmap_colors=None,joyplot_scale=None,**kwargs):
        if joyplot_scale is not None:
            if isinstance(joyplot_scale,(bool,np.bool_)) or not isinstance(joyplot_scale,(int,float,np.integer,np.floating)) or not np.isfinite(joyplot_scale) or joyplot_scale<=0:raise ValueError('joyplot_scale must be positive finite')
            if type!='lines' and joyplot_scale!=1:raise ValueError('joyplot_scale applies to density lines only')
        self.joyplot_scale=None if joyplot_scale is None else float(joyplot_scale)
        if type not in ('lines','violin','heatmap'):raise ValueError("type must be lines, violin or heatmap")
        if max_density is not None and (not np.isfinite(max_density) or max_density<=0):raise ValueError('max_density must be positive and finite')
        self.max_density=max_density
        self.heatmap_colors=list(heatmap_colors) if heatmap_colors is not None else ['#313695','#4575b4','#74add1','#abd9e9','#e0f3f8','#ffffbf','#fee090','#fdae61','#f46d43','#d73027','#a50026']
        if len(self.heatmap_colors)<2:raise ValueError('heatmap_colors needs at least two colors')
        _limits([], xlim, 'xlim')
        if bandwidth is not None and (not np.isfinite(bandwidth) or bandwidth <= 0):
            raise ValueError('bandwidth must be finite and positive')
        super().__init__(x,axis=axis,border=border,**kwargs)
        self.xlim, self.type, self.bandwidth = xlim, type, bandwidth

    def _estimate(self,values,positions):
        from scipy.stats import gaussian_kde
        lo,hi=_limits(values,self.xlim)
        support=np.linspace(lo,hi,64)
        densities={}
        for i in positions:
            samples=_num(values[i])
            if not samples.size:continue
            if samples.size>1 and np.ptp(samples)>0:
                density=gaussian_kde(samples,bw_method=self.bandwidth)(support)
            else:
                sigma=self.bandwidth or (hi-lo)*.05
                density=np.exp(-.5*((support-samples[0])/sigma)**2)/(sigma*np.sqrt(2*np.pi))
            densities[i]=density
        maximum=self.max_density or max((float(d.max()) for d in densities.values()),default=1) or 1
        return support,densities,maximum

    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        from .graphics import gp_value
        support,densities,maximum=self._estimate(values,positions)
        if self.type=='heatmap':
            self._heatmap(f,panels,positions,densities,maximum,cross,height,pixel,direction)
            return
        for i,density in densities.items():
            widths=.4*pixel*np.clip(density/maximum,0,1)
            fill=gp_value(self.gp,'fill',self._style_index(i),self.color)
            stroke=gp_value(self.gp,'col',self._style_index(i),self.color)
            if self.type=='violin':
                points=[self._point(positions[i]-widths[j],j/63,cross,height,direction) for j in range(64)]
                points += [self._point(positions[i]+widths[j],j/63,cross,height,direction) for j in range(63,-1,-1)]
                _svg(f,'polygon',points=' '.join(f'{x},{y}' for x,y in points),fill=fill,stroke=stroke,stroke_width=gp_value(self.gp,'lwd',self._style_index(i),.5))
            else:
                if self.joyplot_scale is not None:
                    widths=widths*self.joyplot_scale
                    owner=next((panel for panel in panels if i in panel.indices),None)
                    if owner is not None:
                        far=owner.y+owner.height if direction in ('left','right') else owner.x+owner.width
                        widths=np.minimum(widths,max(0,far-positions[i]))
                points=[self._point(positions[i]+w,j/63,cross,height,direction) for j,w in enumerate(widths)]
                _svg(f,'polyline',points=' '.join(f'{x},{y}' for x,y in points),stroke=stroke,fill='none',stroke_width=gp_value(self.gp,'lwd',self._style_index(i),1))

    def _heatmap(self,f,panels,positions,densities,maximum,cross,height,pixel,direction):
        import cv2
        from .style import ColorMapping
        minimum=0. if self.max_density is not None else min((float(d.min()) for d in densities.values()),default=0.)
        if maximum<=minimum:maximum=minimum+1
        cmap=ColorMapping(np.linspace(minimum,maximum,len(self.heatmap_colors)),self.heatmap_colors)
        vertical=direction in ('left','right')
        p0=self._point(0,0,cross,height,direction);p1=self._point(0,1,cross,height,direction)
        low=min(p0[0],p1[0]) if vertical else min(p0[1],p1[1])
        depth=abs(p1[0]-p0[0]) if vertical else abs(p1[1]-p0[1])
        flip=(p1[0]<p0[0]) if vertical else (p1[1]<p0[1])
        for panel in panels:
            along=panel.y if vertical else panel.x
            span=panel.height if vertical else panel.width
            display=max(1,int(np.ceil(span)))
            for tile in range(0,display,1024):
                size=min(1024,display-tile)
                selected=np.minimum(len(panel.indices)-1,((np.arange(tile,tile+size)+.5)*len(panel.indices)/display).astype(int))
                profiles=np.asarray([densities.get(panel.indices[k],np.full(64,np.nan)) for k in selected])
                if flip:profiles=profiles[:,::-1]
                rgb=cmap(profiles,bytes=True)
                if not vertical:rgb=rgb.transpose(1,0,2)
                _,encoded=cv2.imencode('.png',np.ascontiguousarray(rgb[:,:,::-1]))
                pos=along+tile*span/display;length=size*span/display
                x,y,w,h=(low,pos,depth,length) if vertical else (pos,low,length,depth)
                if hasattr(f,'write_image'):f.write_image(x,y,w,h,encoded.tobytes())
                else:
                    data=base64.b64encode(encoded).decode()
                    f.write(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" href="data:image/png;base64,{data}"/>')


class JoyplotAnnotation(DensityAnnotation):
    """Filled overlapping KDE ridges, clipped at their heatmap slice boundary."""
    def __init__(self,x,*,scale=2,transparency=.6,**kwargs):
        if 'joyplot_scale' in kwargs:raise TypeError('joyplot_scale belongs to anno_density; use native joyplot scale')
        if not np.isfinite(scale) or scale<=0:raise ValueError('scale must be positive and finite')
        if not np.isfinite(transparency) or not 0<=transparency<=1:raise ValueError('transparency must lie in [0,1]')
        self.scale=float(scale);self.transparency=float(transparency)
        kwargs.setdefault('color','black');kwargs.setdefault('border',False)
        super().__init__(x,**kwargs)
    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        if self.type!='lines':return super()._render(f,values,panels,positions,cross,height,pixel,direction,font)
        from .graphics import gp_value
        _,densities,maximum=self._estimate(values,positions)
        vertical=direction in ('left','right')
        for panel in panels:
            far=panel.y+panel.height if vertical else panel.x+panel.width
            for i in panel.indices:
                if i not in densities:continue
                baseline=positions[i]-.4*pixel
                widths=.8*pixel*self.scale*np.clip(densities[i]/maximum,0,1)
                points=[self._point(baseline,0,cross,height,direction)]
                points += [self._point(min(far,baseline+w),j/63,cross,height,direction) for j,w in enumerate(widths)]
                points += [self._point(baseline,1,cross,height,direction)]
                fill=gp_value(self.gp,'fill',self._style_index(i),self.color)
                _svg(f,'polygon',points=' '.join(f'{x},{y}' for x,y in points),fill=fill,fill_opacity=1-self.transparency,stroke=gp_value(self.gp,'col',self._style_index(i),'none'),stroke_width=gp_value(self.gp,'lwd',self._style_index(i),1))


class TextAnnotation(_Track):
    """One escaped label per item, retaining centered native defaults.

    ``location`` is a cross-band fraction: left-to-right for row annotations,
    bottom-to-top for column annotations. ``offset`` is its deprecated alias;
    explicit location wins. ``just`` is a grid-style name or local x/y fraction
    pair. Existing ``rot`` remains clockwise canvas degrees, not R grid degrees.
    Locations can extend outside a band; its automatic thickness is unchanged.
    """
    auto_height_ratio = 1.0

    def __init__(self,x,*,rot=0,just=None,offset=None,location=None,**kwargs):
        if type(self)._render is not TextAnnotation._render and any(v is not None for v in (just,offset,location)):
            raise TypeError('just/offset/location apply to anno_text; this specialized text annotation uses its own positioning')
        kwargs.setdefault('color','black')
        super().__init__(x,**kwargs)
        self.rot=float(rot)
        if not np.isfinite(self.rot):raise ValueError('rot must be finite')
        self.just=self._justification('center' if just is None else just)
        self._text_just_side=just if isinstance(just,str) and just in ('left','right') else None
        if offset is not None:self._fraction(offset,'offset')
        self.location=self._fraction(location if location is not None else offset if offset is not None else .5,'location')

    @staticmethod
    def _fraction(value,label):
        if isinstance(value,(bool,np.bool_)) or not isinstance(value,(int,float,np.integer,np.floating)) or not np.isfinite(value):
            raise ValueError(label+' must be a finite numeric band fraction')
        return float(value)

    @staticmethod
    def _justification(value):
        """Grid-style local text anchoring: left/bottom0, center.5, right/top1."""
        if isinstance(value,str):
            options={'left':(0.,.5),'right':(1.,.5),'bottom':(.5,0.),'top':(.5,1.),'center':(.5,.5),'centre':(.5,.5)}
            if value not in options:raise ValueError('unknown text justification: '+value)
            return options[value]
        values=np.atleast_1d(value)
        if values.ndim!=1 or len(values) not in (1,2):raise ValueError('justification must have one or two entries')
        if all(isinstance(v,str) for v in values):
            if len(values)!=2:raise ValueError('justification needs horizontal and vertical names')
            horizontal={'left':0.,'center':.5,'centre':.5,'right':1.}
            vertical={'bottom':0.,'center':.5,'centre':.5,'top':1.}
            if values[0] not in horizontal or values[1] not in vertical:raise ValueError('invalid horizontal/vertical justification')
            return horizontal[values[0]],vertical[values[1]]
        result=[TextAnnotation._fraction(v,'justification') for v in values]
        return (result[0],result[0]) if len(result)==1 else tuple(result)

    @staticmethod
    def _justify_position(x,y,text,size,just,rotation,a,bold=False,italic=False,family=None):
        from .style import text_width
        width=text_width(text,size,bold,family=family or a.font_family,italic=italic)
        # Centered native glyphs shifted in their rotated local coordinate frame.
        dx=(.5-just[0])*width;dy=(just[1]-.5)*size
        theta=np.deg2rad(rotation)
        return x+dx*np.cos(theta)-dy*np.sin(theta),y+dx*np.sin(theta)+dy*np.cos(theta)

    def _text_style(self,i,a,font):
        from .graphics import gp_value,font_face
        index=self._style_index(i)
        size=a.pt(float(gp_value(self.gp,'fontsize',index))) if self.fontsize is None and 'fontsize' in self.gp else font
        bold,italic=font_face(gp_value(self.gp,'fontface',index,'plain'))
        return size,gp_value(self.gp,'col',index,self.color),bold,italic

    def _preferred_thickness(self,p):
        from .text_boxes import _text_size
        vertical=self.side in ('left','right');theta=np.deg2rad(self.rot)
        font=self.resolved_fontsize(p);depth=0
        if self.df is not None:
            for i,value in enumerate(self.df.iloc[:,0]):
                if value is None or pd.isna(value):continue
                size,_,bold,italic=self._text_style(i,p._appearance,font)
                width,h=_text_size(value,size,self._font_family(p._appearance.font_family),bold,italic);h=max(h,size)
                depth=max(depth,abs(np.cos(theta))*width+abs(np.sin(theta))*h if vertical else abs(np.sin(theta))*width+abs(np.cos(theta))*h)
        return max(depth,font)+p._appearance.mm(2)

    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        from .style import Appearance
        a=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        for i,along in positions.items():
            v=values[i]
            if v is None or pd.isna(v):continue
            near=cross-height if direction in ('up','left') else cross
            x,y=(near+self.location*height,along) if direction in ('left','right') else (along,near+(1-self.location)*height)
            size,rgb,bold,italic=self._text_style(i,a,font)
            if direction not in ('left','right') and self._text_just_side is not None:
                # R anno_text adjusts the column location for the glyph height
                # before applying named left/right justification. Native rot
                # remains canvas-clockwise; convert only for this grid rule.
                r_rotation=(-self.rot)%360
                sign=(1 if self._text_just_side=='right' else -1)*(1 if r_rotation<180 else -1)
                y+=sign*.5*size*abs(np.cos(np.deg2rad(r_rotation)))
            x,y=self._justify_position(x,y,v,size,self.just,self.rot,a,bold,italic,family=self._font_family(a.font_family))
            _text(f,x,y,v,size,rgb,self.rot,bold=bold,italic=italic,family=self._font_family())


class TextboxAnnotation(TextAnnotation):
    """Explicit newline-separated text; no automatic word wrapping/reflow."""
    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        from .style import Appearance
        a=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        for i,along in positions.items():
            if values[i] is None or pd.isna(values[i]):continue
            lines=str(values[i]).splitlines()
            x,y=self._point(along,.5,cross,height,direction)
            size,rgb,bold,italic=self._text_style(i,a,font)
            for j,text in enumerate(lines):
                _text(f,x,y+(j-(len(lines)-1)/2)*size*1.15,text,size,rgb,self.rot,bold=bold,italic=italic,family=self._font_family())


class MarkAnnotation(TextAnnotation):
    """Selected labels with bounded collision alignment and identity-safe styles.

    Integer ``at`` positions are zero-based and require ``n``. Named positions
    bind identifiers. Padding/link sizes/extend use mm; labels_rot follows R's
    counterclockwise convention. Existing rot retains SVG canvas degrees.
    """
    def __init__(self,at,labels,*,n=None,avoid_overlap=True,labels_gp=None,lines_gp=None,
                 link_gp=None,labels_rot=None,padding=1,link_width=5,link_height=None,
                 extend=0,**kwargs):
        from .graphics import validate_gp
        if not np.isfinite([padding,link_width,extend]).all() or min(padding,link_width,extend)<0:raise ValueError('mark spacing must be finite and nonnegative')
        if link_height is not None and (not np.isfinite(link_height) or link_height<0):raise ValueError('link_height must be finite and nonnegative')
        at,labels=list(at),list(labels)
        if len(at)!=len(labels) or len(set(at))!=len(at):raise ValueError('at and labels must have equal length and unique positions')
        positional=all(isinstance(v,(int,np.integer)) for v in at)
        if positional:
            if n is None:raise ValueError('n is required for integer positions')
            if any(v<0 or v>=n for v in at):raise ValueError('mark position outside n items')
            values=[None]*n
            for i,text in zip(at,labels):values[i]=text
        else:values=pd.Series(labels,index=at,dtype=object)
        gp=kwargs.pop('gp',None)
        kwargs['gp']=labels_gp if labels_gp is not None else gp if gp is not None else {'fontsize':9}
        super().__init__(values,**kwargs)
        if positional:
            indices=np.zeros(n,dtype=int)
            for k,i in enumerate(at):indices[i]=k
            self._graphical_ids=pd.Series(indices,index=self.df.index.map(str))
        self.avoid_overlap=bool(avoid_overlap);self.padding=float(padding);self.extend=float(extend)
        self.link_width=float(link_width);self.link_height=float(link_width if link_height is None else link_height)
        self.labels_rot=None if labels_rot is None else float(labels_rot)
        if self.labels_rot is not None and not np.isfinite(self.labels_rot):raise ValueError('labels_rot must be finite')
        self._explicit_rot='rot' in kwargs
        self.lines_gp=validate_gp(lines_gp,{'col','lwd'});self.link_gp=validate_gp(link_gp if link_gp is not None else lines_gp,{'col','lwd'})

    def _rotation(self,vertical):
        if self.labels_rot is not None:return -self.labels_rot
        return self.rot if self._explicit_rot else 0 if vertical else -90

    def _preferred_thickness(self,p):
        from .style import text_width
        vertical=self.side in ('left','right');theta=np.deg2rad(self._rotation(vertical))
        font=self.resolved_fontsize(p)
        depths=[]
        for i,v in enumerate(self.df.iloc[:,0]):
            if v is None or pd.isna(v):continue
            size,_,bold,italic=self._text_style(i,p._appearance,font)
            width=text_width(v,size,bold,self._font_family(p._appearance.font_family),italic)
            depths.append(abs(np.cos(theta))*width+abs(np.sin(theta))*size if vertical else abs(np.sin(theta))*width+abs(np.cos(theta))*size)
        depth=max(depths,default=font)
        return depth+p._appearance.mm(self.link_width if vertical else self.link_height)+p._appearance.mm(2)

    def axis_padding(self,p):
        padding=super().axis_padding(p)
        # Fixed-width/height bands may be narrower than the actual mark text.
        # Reserve its outward overflow so neighbouring legends stay clear.
        height=p._annot_height(self)
        if height>0:
            overflow=max(0.,self._preferred_thickness(p)-height)
            if overflow:padding[self.side]=max(padding.get(self.side,0),overflow)
        if self.extend:
            extent=p._appearance.mm(self.extend)
            padding.update({side:max(padding.get(side,0),extent) for side in (('top','bottom') if self.side in ('left','right') else ('left','right'))})
        return padding

    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        import warnings
        from .style import Appearance,text_width
        from .graphics import gp_value
        from .appearance import _text as put_text
        from .text_layout import smartAlign2
        p=getattr(f,'plotter',None);a=getattr(p,'_appearance',Appearance(96))
        vertical=direction in ('left','right');rotation=self._rotation(vertical);theta=np.deg2rad(rotation)
        sign=-1 if direction in ('up','left') else 1
        link=a.mm(self.link_width if vertical else self.link_height)
        label_cross=cross+sign*link
        for panel in panels:
            ids=[i for i in panel.indices if values[i] is not None and not pd.isna(values[i])]
            if not ids:continue
            labels=[str(values[i]) for i in ids]
            styles=[self._text_style(i,a,font) for i in ids]
            fonts=np.array([style[0] for style in styles])
            widths=np.array([text_width(label,size,bold,self._font_family(a.font_family),italic) for label,(size,_,bold,italic) in zip(labels,styles)])
            sizes=np.abs(np.sin(theta))*widths+abs(np.cos(theta))*fonts if vertical else abs(np.cos(theta))*widths+abs(np.sin(theta))*fonts
            pad=a.mm(self.padding);ext=a.mm(self.extend)
            start=(panel.y if vertical else panel.x)-ext;end=(panel.y+panel.height if vertical else panel.x+panel.width)+ext
            anchors=np.asarray([positions[i] for i in ids])
            if self.avoid_overlap:
                if np.sum(sizes)+max(0,len(ids)-1)*pad>end-start:warnings.warn('mark labels exceed the available space; increase figure size, extend, or select fewer labels',UserWarning,stacklevel=2)
                bounds=smartAlign2(anchors-(sizes+pad)/2,anchors+(sizes+pad)/2,range=[start,end])
                aligned=bounds.mean(axis=1).to_numpy()
            else:aligned=anchors
            for k,i in enumerate(ids):
                style=self._style_index(i)
                first=self._point(positions[i],0,cross,height,direction)
                middle=(cross+sign*link/2,positions[i]) if vertical else (positions[i],cross+sign*link/2)
                last=(label_cross,aligned[k]) if vertical else (aligned[k],label_cross)
                for begin,finish,gp in ((first,middle,self.lines_gp),(middle,last,self.link_gp)):
                    _svg(f,'line',x1=begin[0],y1=begin[1],x2=finish[0],y2=finish[1],stroke=gp_value(gp,'col',style,'black'),stroke_width=a.pt(float(gp_value(gp,'lwd',style,.75))))
                anchor='end' if direction in ('left','down') else 'start'
                size,rgb,bold,italic=styles[k]
                put_text(f,last[0],last[1],labels[k],size,anchor,rotation=rotation or None,color=rgb,bold=bold,italic=italic,family=self._font_family(None))


class BlockAnnotation(_Track):
    """Contiguous groups or heatmap slices, with optional native panel callbacks.

    Existing group-vector behavior is retained. Omitting groups with n creates
    one block per displayed slice. align_to uses the ZoomAnnotation identity
    mapping but fragmented runs stay separate, never bridging split gaps.
    ``labels_offset`` is a cross-band fraction and ``labels_just`` uses local
    text justification. ``labels_rot`` retains counterclockwise R-style degrees.
    """
    def __init__(self,groups=None,*,n=None,align_to=None,labels=None,colors=None,
                 panel_fun=None,labels_gp=None,labels_rot=None,labels_offset=.5,labels_just='center',**kwargs):
        if align_to is not None:
            if groups is not None:raise ValueError('provide groups or align_to')
            groups=ZoomAnnotation(align_to,n=n).df.iloc[:,0]
            if all(isinstance(i,(int,np.integer)) for v in align_to.values() for i in v):groups=groups.tolist()
        self._slice_mode=groups is None
        if groups is None:
            if n is not None and (not isinstance(n,int) or n<0):raise ValueError('n must be a nonnegative integer')
            groups=None if n is None else [0]*n
        if panel_fun is not None and not callable(panel_fun):raise TypeError('panel_fun must be callable')
        self._automatic_labels_rot=labels_rot is None
        if labels_rot is None:labels_rot=90 if kwargs.get('which')=='row' or kwargs.get('side') in ('left','right') else 0
        if not np.isfinite(labels_rot):raise ValueError('labels_rot must be finite')
        from .graphics import validate_gp
        self.labels_gp=validate_gp(labels_gp,{'col','fontsize','fontface'})
        self.labels_rot=float(labels_rot);self.panel_fun=panel_fun
        self.labels_offset=TextAnnotation._fraction(labels_offset,'labels_offset')
        self.labels_just=TextAnnotation._justification(labels_just)
        super().__init__(groups,**kwargs)
        self.labels,self.colors=labels,colors or {}
        self._show_legend=False

    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        from .graphics import gp_value,font_face
        from .style import Appearance
        a=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        run_number=0
        for slice_number,panel in enumerate(panels):
            runs=[]
            if self._slice_mode:runs=[list(panel.indices)]
            else:
                for i in panel.indices:
                    if pd.isna(values[i]):continue
                    if runs and runs[-1][-1]==i-1 and values[runs[-1][0]]==values[i]:runs[-1].append(i)
                    else:runs.append([i])
            lookup=dict(zip(panel.indices,panel.names))
            for run in runs:
                group=slice_number if self._slice_mode else values[run[0]]
                start=positions[run[0]]-pixel/2;span=len(run)*pixel
                near=cross-height if direction in ('up','left') else cross
                box=(near,start,height,span) if direction in ('left','right') else (start,near,span,height)
                ctx=AnnotationPanel(f,*box,tuple(run),tuple(lookup[i] for i in run),tuple(values[i] for i in run),direction,font,group,fontfamily=self._font_family())
                if self.panel_fun is not None:self.panel_fun(ctx)
                else:
                    fill=gp_value(self.gp,'fill',run_number,self.colors.get(group,self.color))
                    ctx.rect(fill=fill,stroke=gp_value(self.gp,'col',run_number,'none'),stroke_width=gp_value(self.gp,'lwd',run_number,1))
                    if self.labels is not False:
                        if isinstance(self.labels,dict):label=self.labels.get(group,group)
                        elif isinstance(self.labels,(list,tuple,np.ndarray)):
                            if run_number>=len(self.labels):raise ValueError('block labels need one entry per displayed block')
                            label=self.labels[run_number]
                        else:label=group
                        bold,italic=font_face(gp_value(self.labels_gp,'fontface',run_number,'plain'))
                        size=a.pt(float(gp_value(self.labels_gp,'fontsize',run_number))) if 'fontsize' in self.labels_gp else font
                        x,y=(ctx.x+self.labels_offset*ctx.width,ctx.y+ctx.height/2) if direction in ('left','right') else (ctx.x+ctx.width/2,ctx.y+(1-self.labels_offset)*ctx.height)
                        rotation=(90 if direction in ('left','right') else 0) if self._automatic_labels_rot else self.labels_rot
                        x,y=TextAnnotation._justify_position(x,y,label,size,self.labels_just,-rotation,a,bold,italic,family=self._font_family(a.font_family))
                        _text(f,x,y,label,size,gp_value(self.labels_gp,'col',run_number,'#222222'),-rotation,bold=bold,italic=italic,family=self._font_family())
                run_number+=1


class NumericAnnotation(PointsAnnotation):
    """Per-item numeric bars and labels (also supports columns as a Python extension).

    ``rg`` maps to the bar scale; ``formatter`` takes a scalar and returns text.
    Explicit x_convert/labels_format receive private vectors of native per-item
    means; labels format original values before conversion. align_to chooses
    left/right/zero anchoring. labels_offset and r use mm; bar_width is an item
    fraction. Omitted controls retain the native zero-baseline centered labels.
    """
    def __init__(self, x, *, rg=None, formatter=None, x_convert=None, labels_gp=None,
                 labels_format=None, labels_offset=None, bg_gp=None, bar_width=None,
                 round_corners=None, r=None, align_to=None, **kwargs):
        controls=(x_convert,labels_gp,labels_format,labels_offset,bg_gp,bar_width,round_corners,r,align_to)
        if type(self)._render is not NumericAnnotation._render and any(v is not None for v in controls):
            raise TypeError('numeric controls apply to anno_numeric; specialized summary rendering uses its own controls')
        if x_convert is not None and not callable(x_convert):raise TypeError('x_convert must be callable(vector)')
        if labels_format is not None and not callable(labels_format):raise TypeError('labels_format must be callable(vector)')
        if formatter is not None and not callable(formatter):raise TypeError('formatter must be callable(scalar)')
        if formatter is not None and labels_format is not None:raise TypeError('formatter and labels_format conflict')
        from .graphics import validate_gp
        self.labels_gp=validate_gp(labels_gp,{'col','fontsize','fontface'})
        self.bg_gp=validate_gp(bg_gp,{'fill','col','lwd'})
        self._numeric_controls=any(v is not None for v in controls)
        self.x_convert,self.labels_format=x_convert,labels_format
        self.labels_offset=None if labels_offset is None else TextAnnotation._fraction(labels_offset,'labels_offset')
        if self.labels_offset is not None and self.labels_offset<0:raise ValueError('labels_offset must be nonnegative mm')
        self.bar_width=.7 if bar_width is None else TextAnnotation._fraction(bar_width,'bar_width')
        if not 0<self.bar_width<=1:raise ValueError('bar_width must be an item fraction in (0,1]')
        if round_corners is not None and not isinstance(round_corners,(bool,np.bool_)):raise TypeError('round_corners must be boolean')
        if r is not None and round_corners is not None and not round_corners:raise ValueError('r conflicts with round_corners=False')
        self.round_corners=bool(round_corners) if round_corners is not None else r is not None
        self.corner_radius=.5 if r is None else TextAnnotation._fraction(r,'r')
        if self.corner_radius<0:raise ValueError('r must be nonnegative mm')
        if align_to is not None and (isinstance(align_to,(bool,np.bool_)) or align_to not in ('left','right',0)):raise ValueError('align_to must be left, right or numeric zero')
        self.align_to=align_to
        kwargs.setdefault('axis',False);kwargs.setdefault('border',False);kwargs.setdefault('extend',0)
        super().__init__(x, ylim=rg, **kwargs)
        if self._numeric_controls and (self.axis or self.background) and (self.align_to is not None or self.x_convert is not None):
            raise ValueError('transformed/aligned numeric bars do not support the inherited point-axis scale')
        self.formatter = formatter or (lambda v: f'{v:g}')

    def _converted_values(self,values):
        original=np.asarray([float(v.mean()) if len(v) else np.nan for v in map(_num,values)])
        lo,hi=self._data_limits(values,self.ylim)
        converted=original.copy()
        if self.x_convert is not None:
            def convert(vector):
                result=np.asarray(self.x_convert(vector.copy()),dtype=float)
                if result.shape!=vector.shape or np.any(~np.isfinite(result[np.isfinite(vector)])):
                    raise ValueError('x_convert must return a finite same-length numeric vector for finite inputs')
                return result
            converted=convert(original)
            limits=convert(np.array([lo,hi]));lo,hi=float(limits.min()),float(limits.max())
            if hi<=lo:raise ValueError('x_convert must give distinct transformed rg endpoints')
        if self.align_to==0 and not lo<=0<=hi:raise ValueError('align_to=0 requires a range containing zero')
        return original,converted,lo,hi

    def _labels(self,original):
        if self.labels_format is None:return [self.formatter(v) if np.isfinite(v) else None for v in original]
        labels=self.labels_format(original.copy())
        if isinstance(labels,(str,bytes)) or np.ndim(labels)!=1 or len(labels)!=len(original):raise ValueError('labels_format must return one label per input value')
        return list(labels)

    def _preferred_thickness(self,p):
        # Defining this hook must retain the original automatic 10mm band when
        # all new controls are omitted, including specialized summary tracks.
        a=p._appearance
        if not self._numeric_controls:return a.mm(getattr(self,'_default_height_mm',10))
        from .graphics import gp_value,font_face
        from .style import text_width
        values=[] if self.df is None else list(self.df.iloc[:,0])
        original=np.asarray([float(v.mean()) if len(v) else np.nan for v in map(_num,values)])
        labels=self._labels(original);font=self.resolved_fontsize(p);extent=0.
        for i,label in enumerate(labels):
            if not np.isfinite(original[i]):continue
            index=self._style_index(i)
            size=a.pt(float(gp_value(self.labels_gp,'fontsize',index))) if 'fontsize' in self.labels_gp else font
            bold,italic=font_face(gp_value(self.labels_gp,'fontface',index,'plain'))
            extent=max(extent,text_width(label,size,bold,family=self._font_family(a.font_family),italic=italic) if self.side in ('left','right') else size)
        offset=0 if self.labels_offset is None and self.align_to is None else a.mm(self.labels_offset if self.labels_offset is not None else 4*25.4/72)
        # Zero-aligned labels can occupy opposite halves of the band.
        needed=(2*extent+4*offset) if self.align_to==0 else extent+2*offset
        return max(a.mm(getattr(self,'_default_height_mm',10)),needed)

    @staticmethod
    def _rounded_bar(f,x,y,w,h,r,style):
        radius=min(r,w/2,h/2)
        if radius<=0:
            _svg(f,'rect',x=x,y=y,width=w,height=h,**style);return
        points=[]
        for cx,cy,start in ((x+radius,y+radius,270),(x+w-radius,y+radius,270),(x+w-radius,y+h-radius,0),(x+radius,y+h-radius,90),(x+radius,y+radius,180)):
            angles=[start] if not points else np.linspace(start,start+90,9)
            points.extend((cx+radius*np.cos(np.deg2rad(theta)),cy+radius*np.sin(np.deg2rad(theta))) for theta in angles)
        _svg(f,'polygon',points=' '.join(f'{xx},{yy}' for xx,yy in points),**style)

    def _render_controls(self,f,values,panels,positions,cross,height,pixel,direction,font):
        from .graphics import gp_value,font_face
        from .style import Appearance
        a=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        original,converted,lo,hi=self._converted_values(values)
        labels=self._labels(original)
        vertical=direction in ('left','right');near=cross-height if direction in ('left','up') else cross
        def point(along,fraction):
            if self.align_to is None:return self._point(along,fraction,cross,height,direction)
            coordinate=near+np.clip(fraction,0,1)*height
            return (coordinate,along) if vertical else (along,near+(1-np.clip(fraction,0,1))*height)
        for i,along in positions.items():
            if not np.isfinite(original[i]):continue
            value=np.clip(converted[i],lo,hi);fraction=(value-lo)/(hi-lo)
            if self.align_to=='left':start,end=0,fraction
            elif self.align_to=='right':start,end=1-fraction,1
            else:start,end=(np.clip(0,lo,hi)-lo)/(hi-lo),fraction
            p1=point(along-self.bar_width*pixel/2,start);p2=point(along+self.bar_width*pixel/2,end)
            x,y=min(p1[0],p2[0]),min(p1[1],p2[1]);w,h=abs(p1[0]-p2[0]),abs(p1[1]-p2[1])
            index=self._style_index(i)
            style=dict(fill=gp_value(self.bg_gp,'fill',index,self.color),stroke=gp_value(self.bg_gp,'col',index,'none'),stroke_width=gp_value(self.bg_gp,'lwd',index,1))
            if self.round_corners:self._rounded_bar(f,x,y,w,h,a.mm(self.corner_radius),style)
            else:_svg(f,'rect',x=x,y=y,width=w,height=h,**style)
            size=a.pt(float(gp_value(self.labels_gp,'fontsize',index))) if 'fontsize' in self.labels_gp else font
            bold,italic=font_face(gp_value(self.labels_gp,'fontface',index,'plain'))
            anchor=(.5,.5)
            if self.align_to is None and self.labels_offset is None:x,y=self._point(along,.5,cross,height,direction)
            else:
                offset=a.mm(self.labels_offset if self.labels_offset is not None else 4*25.4/72)
                target=0 if self.align_to=='left' else 1 if self.align_to=='right' else (np.clip(0,lo,hi)-lo)/(hi-lo)
                x,y=point(along,target);sign=-1 if self.align_to=='right' or self.align_to not in ('left','right') and value<=0 else 1
                if self.align_to is None:
                    # Native growth direction depends on band side *and* axis
                    # reversal. Anchor the label toward the bar from zero using
                    # the actual coordinate derivative, not a fixed direction.
                    coordinate=0 if vertical else 1
                    derivative=point(along,1)[coordinate]-point(along,0)[coordinate]
                    movement=sign*np.sign(derivative)
                    if vertical:x+=movement*offset;anchor=(1.,.5) if movement<0 else (0.,.5)
                    else:y+=movement*offset;anchor=(.5,0.) if movement<0 else (.5,1.)
                elif vertical:x+=sign*offset;anchor=(1.,.5) if sign<0 else (0.,.5)
                else:y-=sign*offset;anchor=(.5,0.) if sign<0 else (.5,1.)
            label=labels[i]
            x,y=TextAnnotation._justify_position(x,y,label,size,anchor,0,a,bold,italic,family=self._font_family(a.font_family))
            _text(f,x,y,label,size,gp_value(self.labels_gp,'col',index,'#222222'),bold=bold,italic=italic,family=self._font_family())

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        if self._numeric_controls:return self._render_controls(f,values,panels,positions,cross,height,pixel,direction,font)
        lo, hi = self._data_limits(values, self.ylim)
        for i, along in positions.items():
            samples = _num(values[i])
            if samples.size == 0:
                continue
            v = float(samples.mean())
            p1 = self._point(along-.35*pixel, (np.clip(0,lo,hi)-lo)/(hi-lo), cross, height, direction)
            p2 = self._point(along+.35*pixel, (v-lo)/(hi-lo), cross, height, direction)
            _svg(f, 'rect', x=min(p1[0],p2[0]), y=min(p1[1],p2[1]),
                 width=abs(p2[0]-p1[0]), height=abs(p2[1]-p1[1]), fill=self.color)
            x, y = self._point(along, .5, cross, height, direction)
            _text(f, x, y, self.formatter(v), font, '#222222',family=self._font_family())


class SummaryAnnotation(NumericAnnotation):
    """Mean/median/min/max/sum bars from explicit item samples or finalized heatmap.

    This is a numeric item summary, not R's categorical within-slice proportions
    or its within-slice boxplot summary. Those semantics remain unsupported.
    """
    def __init__(self, x=None, *, agg='mean', show_labels=False, **kwargs):
        if agg not in ('mean', 'median', 'min', 'max', 'sum'):
            raise ValueError('unsupported agg')
        super().__init__(x, **kwargs)
        self.agg, self.show_labels = agg, show_labels

    def _items(self, renderer, vertical, n):
        values, names = super()._items(renderer, vertical, n)
        result = []
        for v in values:
            samples = _num(v)
            result.append(getattr(np, self.agg)(samples) if samples.size else np.nan)
        return result, names

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        if self.show_labels:
            return super()._render(f, values, panels, positions, cross, height, pixel, direction, font)
        # Reuse the numeric drawing while omitting its label fragments.
        class NoText:
            def write(_, fragment):
                if not fragment.startswith('<text'):
                    f.write(fragment)
        super()._render(NoText(), values, panels, positions, cross, height, pixel, direction, font)


class ImageAnnotation(_Track):
    """Embed local paths or Pillow images as PNG; missing items reserve empty slots.

    Images preserve aspect ratio via explicit fitted geometry; no remote fetch or
    image format pass-through is performed. Pillow supported local formats work.
    Explicit ``space`` reserves physical mm on every slot edge before fitting;
    a four-vector selects top, right, bottom and left margins independently.
    the native omitted default remains zero. Infeasible margins raise at draw.
    """
    def __init__(self, image, *, space=0, **kwargs):
        super().__init__(image, **kwargs)
        if np.ndim(space)==0:
            self.space=TextAnnotation._fraction(space,'space')
            margins=(self.space,)*4
        else:
            if np.ndim(space)!=1 or len(space)!=4:
                raise ValueError('space must be a scalar or four top/right/bottom/left margins in mm')
            margins=tuple(TextAnnotation._fraction(v,'space') for v in space)
            self.space=margins
        if any(v<0 for v in margins):raise ValueError('space must be nonnegative physical mm')

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        for i, along in positions.items():
            value = values[i]
            if value is None or (isinstance(value, float) and np.isnan(value)):
                continue
            if isinstance(value, Image.Image):
                image = value.copy()
            else:
                with Image.open(Path(value)) as loaded:
                    image = loaded.copy()
            limit_w, limit_h = (height, pixel) if direction in ('left', 'right') else (pixel, height)
            from .style import Appearance
            a=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
            margins=(self.space,)*4 if np.ndim(self.space)==0 else self.space
            top,right,bottom,left=map(a.mm,margins)
            limit_w-=left+right;limit_h-=top+bottom
            if min(limit_w,limit_h)<=0:raise ValueError('image space leaves no positive area in the annotation slot')
            scale = min(limit_w / image.width, limit_h / image.height)
            w, h = image.width*scale, image.height*scale
            x, y = self._point(along, .5, cross, height, direction)
            x+=(left-right)/2;y+=(top-bottom)/2
            buf = BytesIO()
            image.save(buf, format='PNG')
            uri = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
            _svg(f, 'image', x=x-w/2, y=y-h/2, width=w, height=h, href=uri)


class EmptyAnnotation(_Track):
    """Reserve a band; explicit zoom equalizes slice panels with native links.

    Zoom reserves 35% of the band for correspondence lines, retaining the total
    thickness and along-axis gap. Omitted/False uses the original geometry.
    """
    def __init__(self,*args,zoom=False,**kwargs):
        if not isinstance(zoom,(bool,np.bool_)):raise TypeError('zoom must be boolean')
        super().__init__(*args,**kwargs)
        self.zoom=bool(zoom)

    def draw(self,f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer):
        active=[(a,b) for a,b in bounds if b>a]
        if not self.zoom or len(active)<2:
            return super().draw(f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer)
        if direction not in ('up','down','left','right'):raise ValueError('invalid empty zoom direction')
        import copy
        height=float(self.height if self.height is not None else renderer._auto_annot_height(self) if hasattr(renderer,'_auto_annot_height') else _resolve_height(renderer,self))
        if height==0:return
        vertical=direction in ('left','right');sign=-1 if direction in ('up','left') else 1
        cross=float(start_x if vertical else start_y);along=float(start_y if vertical else start_x)
        span=sum(b-a for a,b in active)*pixel_size/len(active)
        shadow=copy.copy(self);shadow.height=height*.65;shadow._zoom_height_float=shadow.height
        near=cross+sign*height*.35
        # Base draw handles borders, names and physical styles on a private copy.
        super(EmptyAnnotation,shadow).draw(f,near if vertical else start_x,
            start_y if vertical else near,span,[(i,i+1) for i in range(len(active))],
            gap_pixels,direction,renderer)
        source=target=along
        for slice_index,(a,b) in enumerate(active):
            length=(b-a)*pixel_size
            for origin,destination in ((source,target),(source+length,target+span)):
                _svg(f,'line',x1=cross if vertical else origin,y1=origin if vertical else cross,
                    x2=near if vertical else destination,y2=destination if vertical else near,
                    stroke=self.color,stroke_width=.75)
            source+=length+gap_at(gap_pixels,slice_index);target+=span+gap_at(gap_pixels,slice_index)

    def _items(self, renderer, vertical, n):
        return [None]*n, tuple(range(n))

    def _render(self, *args):
        pass


class CustomAnnotation(_Track):
    """Run ``panel_fun(context)`` once per item, with no hidden viewport state."""
    def __init__(self, x=None, *, panel_fun: Callable=None, graphics=None, **kwargs):
        if graphics is not None:
            from collections.abc import Mapping
            if panel_fun is not None:raise TypeError('graphics conflicts with panel_fun')
            if not isinstance(graphics,Mapping):raise TypeError('graphics must be a mapping of categories to callable functions')
            if any(not callable(fun) for fun in graphics.values()):raise TypeError('every graphics entry must be callable')
            self.graphics=dict(graphics)
            panel_fun=self._category_panel
        if not callable(panel_fun):
            raise TypeError('panel_fun must be callable')
        super().__init__(x, **kwargs)
        self.panel_fun = panel_fun

    def _category_panel(self,context):
        value=context.values[0]
        try:callback=self.graphics.get(value)
        except TypeError:raise TypeError('graphics category values must be hashable scalars') from None
        if callback is not None:callback(context)

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        for panel in panels:
            for j, i in enumerate(panel.indices):
                along = positions[i]-pixel/2
                near = cross-height if direction in ('up', 'left') else cross
                box = (near, along, height, pixel) if direction in ('left', 'right') else (along, near, pixel, height)
                self.panel_fun(AnnotationPanel(f, *box, (i,), (panel.names[j],),
                                              (values[i],), direction, font,fontfamily=self._font_family()))


class ZoomAnnotation(_Track):
    """Connect selected items to disjoint group panels and run a panel callback.

    ``align_to`` maps group names to zero-based indices (requires ``n``), or to
    item identifiers. Groups may be noncontiguous, but cannot overlap. Each panel
    gets equal along-axis space; automatic label/panel collision solving, external
    panel placement and R viewport units are not supported. ``anno_link`` is an
    alias for this mapping, matching R's shared implementation family.
    """
    auto_height_ratio = 3.0

    def __init__(self,align_to,*,n=None,panel_fun=None,size=None,gap=None,link_width=None,link_gp=None,link_height=None,extend=None,internal_line=None,**kwargs):
        if internal_line is not None and not isinstance(internal_line,(bool,np.bool_)):raise TypeError('internal_line must be boolean')
        self.internal_line=None if internal_line is None else bool(internal_line)
        self.zoom_extend=None if extend is None else np.atleast_1d(extend).astype(float)
        if self.zoom_extend is not None:
            if self.zoom_extend.shape not in ((1,),(2,)) or not np.isfinite(self.zoom_extend).all() or np.any(self.zoom_extend<0):raise ValueError('extend must contain one or two finite nonnegative fractions')
            if len(self.zoom_extend)==1:self.zoom_extend=np.repeat(self.zoom_extend,2)
        if link_height is not None and (isinstance(link_height,(bool,np.bool_)) or not np.isscalar(link_height) or not np.isfinite(link_height) or link_height<0):raise ValueError('link_height must be finite nonnegative mm')
        self.link_height=link_height
        if not isinstance(align_to, dict):
            raise TypeError('align_to must map names to item lists')
        from .graphics import validate_gp
        self.link_gp=validate_gp(link_gp,{'col','lwd'})
        for value,name in ((gap,'gap'),(link_width,'link_width')):
            if value is not None and (not np.isscalar(value) or not np.isfinite(value) or value<0):raise ValueError(name+' must be finite nonnegative mm')
        self.panel_size=None if size is None else np.atleast_1d(size).astype(float)
        if self.panel_size is not None and (not len(self.panel_size) or not np.isfinite(self.panel_size).all() or np.any(self.panel_size<=0)):raise ValueError('size must contain positive finite mm')
        if self.panel_size is not None and len(self.panel_size) not in (1,len(align_to)):raise ValueError('size must be scalar or one value per group')
        self.panel_gap=gap;self.link_width=link_width;self._group_order=list(align_to)
        groups, at = [], []
        for group, indices in align_to.items():
            for index in indices:
                at.append(index)
                groups.append(group)
        if len(set(at)) != len(at):
            raise ValueError('groups cannot overlap')
        if all(isinstance(i, (int, np.integer)) for i in at):
            if n is None:
                raise ValueError('n is required for integer positions')
            if any(i < 0 or i >= n for i in at):
                raise ValueError('group position outside n items')
            values = [None]*n
            for i, group in zip(at, groups):
                values[i] = group
        else:
            values = pd.Series(groups, index=at, dtype=object)
        super().__init__(values, **kwargs)
        if link_height is not None and self.side in ('left','right'):raise ValueError('link_height is a column annotation control; use link_width for rows')
        self.panel_fun = panel_fun or (lambda ctx: ctx.rect(stroke='#333333'))
        if not callable(self.panel_fun):
            raise TypeError('panel_fun must be callable')

    def axis_padding(self,renderer):
        padding=super().axis_padding(renderer)
        if self.zoom_extend is not None:
            vertical=self.side in ('left','right')
            n=len(renderer.row_names if vertical else renderer.col_names)
            cell=renderer._cell_h if vertical else renderer._cell_w
            breaks=renderer.row_breaks if vertical else renderer.col_breaks
            gap=slice_gaps(renderer,'row' if vertical else 'column')
            span=n*cell+gap_total(gap,len(breaks))
            for side,fraction in zip(('top','bottom') if vertical else ('left','right'),self.zoom_extend):
                padding[side]=max(padding.get(side,0),span*fraction)
        return padding

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        from .graphics import gp_value
        active = {}
        name_lookup = {i: name for p in panels for i, name in zip(p.indices, p.names)}
        for i in positions:
            if values[i] is not None and not pd.isna(values[i]):
                active.setdefault(values[i], []).append(i)
        if not active:
            return
        if self.panel_size is not None or self.panel_gap is not None or self.link_width is not None or self.link_height is not None or self.zoom_extend is not None or self.internal_line is not None:
            return self._render_sized(f,values,active,name_lookup,positions,cross,height,pixel,direction,font)
        start = min(positions.values())-pixel/2
        end = max(positions.values())+pixel/2
        span = (end-start)/len(active)
        for j, (group, indices) in enumerate(active.items()):
            along = start+j*span
            far = cross-height if direction in ('up', 'left') else cross+height*.35
            depth = height*.65
            box = (far, along+1, depth, max(0,span-2)) if direction in ('left','right') else (along+1, far, max(0,span-2), depth)
            ctx = AnnotationPanel(f, *box, tuple(indices), tuple(name_lookup[i] for i in indices),
                                  tuple(values[i] for i in indices), direction, font, group,fontfamily=self._font_family())
            target = along+span/2
            for i in indices:
                p1 = self._point(positions[i], 0, cross, height, direction)
                p2 = self._point(target, .3, cross, height, direction)
                _svg(f, 'line', x1=p1[0], y1=p1[1], x2=p2[0], y2=p2[1], stroke=gp_value(self.link_gp,'col',j,self.color), stroke_width=gp_value(self.link_gp,'lwd',j,.75))
            self.panel_fun(ctx)

    def _render_sized(self,f,values,active,names,positions,cross,height,pixel,direction,font):
        from .style import Appearance
        from .graphics import gp_value
        a=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        start=min(positions.values())-pixel/2;end=max(positions.values())+pixel/2
        if self.zoom_extend is not None:
            original=end-start
            start-=original*self.zoom_extend[0];end+=original*self.zoom_extend[1]
        groups=[g for g in self._group_order if g in active]
        gap=a.mm(1 if self.panel_gap is None else self.panel_gap)
        available=end-start-gap*max(0,len(groups)-1)
        sizes=np.repeat(available/len(groups),len(groups)) if self.panel_size is None else np.array([a.mm(self.panel_size[self._group_order.index(g)%len(self.panel_size)]) for g in groups])
        depth_option=self.link_height if direction in ('up','down') and self.link_height is not None else self.link_width
        link=a.mm(5 if depth_option is None else depth_option)
        if available<=0 or sizes.sum()>available+1e-7 or link>=height:raise ValueError('zoom panel sizes/gaps/link_width do not fit available annotation space; increase heatmap/track dimensions or reduce size')
        along=start+(available-sizes.sum())/2
        for j,(group,span) in enumerate(zip(groups,sizes)):
            indices=active[group];near=cross-height if direction in ('up','left') else cross+link
            depth=height-link
            box=(near,along,depth,span) if direction in ('left','right') else (along,near,span,depth)
            ctx=AnnotationPanel(f,*box,tuple(indices),tuple(names[i] for i in indices),tuple(values[i] for i in indices),direction,font,group,fontfamily=self._font_family())
            target=along+span/2
            if self.internal_line is None:
                for i in indices:
                    p1=self._point(positions[i],0,cross,height,direction)
                    edge=(cross-link,target) if direction=='left' else (cross+link,target) if direction=='right' else (target,cross-link) if direction=='up' else (target,cross+link)
                    _svg(f,'line',x1=p1[0],y1=p1[1],x2=edge[0],y2=edge[1],stroke=gp_value(self.link_gp,'col',j,self.color),stroke_width=a.pt(float(gp_value(self.link_gp,'lwd',j,.75))))
            else:
                runs=[]
                for i in indices:
                    if runs and i==runs[-1][-1]+1 and np.isclose(positions[i]-positions[runs[-1][-1]],pixel):runs[-1].append(i)
                    else:runs.append([i])
                edge=cross+(-link if direction in ('up','left') else link)
                for run in runs:
                    first=positions[run[0]]-pixel/2;last=positions[run[-1]]+pixel/2
                    pts=[(along,edge),(first,cross),(last,cross),(along+span,edge)]
                    if direction in ('left','right'):pts=[(y,x) for x,y in pts]
                    if self.internal_line:pts.append(pts[0])
                    _svg(f,'polyline',points=' '.join(f'{x},{y}' for x,y in pts),fill='none',stroke=gp_value(self.link_gp,'col',j,self.color),stroke_width=a.pt(float(gp_value(self.link_gp,'lwd',j,.75))))
            self.panel_fun(ctx);along+=span+gap


class HorizonAnnotation(_Track):
    """Native compact folded-amplitude strips, with opt-in R-like controls.

    Items are rows and ordered samples occupy subdivisions along each item slot.
    Omitted normalization retains the shared amplitude scale and three bands.
    Unlike R's interpolated area horizon charts this engine draws sample tiles;
    its optional axis remains the native cross-band amplitude axis.
    ``gap`` is physical mm between item slots; slice_size is amplitude units
    after optional per-item normalization. Negative folds can start at the top.
    """
    def __init__(self, x, *, bands=None, positive='#b2182b', negative='#2166ac',
                 n_slice=None, slice_size=None, normalize=False,
                 negative_from_top=False, gap=0, gp=None, **kwargs):
        from .graphics import validate_gp,gp_value
        if n_slice is not None:
            if isinstance(n_slice,(bool,np.bool_)) or not isinstance(n_slice,(int,np.integer)) or n_slice<1:
                raise ValueError('n_slice must be a positive integer')
            if bands is not None and bands!=n_slice:raise ValueError('bands conflicts with n_slice')
            bands=n_slice
        bands=3 if bands is None else bands
        if isinstance(bands,(bool,np.bool_)) or not isinstance(bands,(int,np.integer)) or bands<1 or bands>4096:
            raise ValueError('bands/n_slice must be an integer in [1,4096]')
        for key,value in [('normalize',normalize),('negative_from_top',negative_from_top)]:
            if not isinstance(value,(bool,np.bool_)):raise TypeError(key+' must be boolean')
        if slice_size is not None and (isinstance(slice_size,(bool,np.bool_)) or not np.isscalar(slice_size) or not np.isfinite(slice_size) or slice_size<=0):
            raise ValueError('slice_size must be finite and positive')
        if isinstance(gap,(bool,np.bool_)) or not np.isscalar(gap) or not np.isfinite(gap) or gap<0:
            raise ValueError('gap must be finite nonnegative mm')
        special={k:v for k,v in dict(gp or {}).items() if k in ('pos_fill','neg_fill')}
        self._sign_gp=validate_gp(special,{'pos_fill','neg_fill'})
        from .style import to_rgb
        for key in self._sign_gp:
            value=self._sign_gp[key]
            vector=not isinstance(value,str) and not np.isscalar(value)
            colors=list(value) if vector else [value]
            if not colors:raise ValueError('gp '+key+' must not be empty')
            for c in colors:to_rgb(c)
        ordinary={k:v for k,v in dict(gp or {}).items() if k not in special}
        super().__init__(x,gp=ordinary,**kwargs)
        self.bands=int(bands);self.slice_size=None if slice_size is None else float(slice_size)
        self.normalize=bool(normalize);self.negative_from_top=bool(negative_from_top);self.gap=float(gap)
        self.positive,self.negative=positive,negative

    def _axis_model(self,values,vertical):
        if not self.normalize and self.slice_size is None:return super()._axis_model(values,vertical)
        from .axes import AnnotationAxis,axis_parameters
        maximum=max((float(np.max(np.abs(_num(v)))) for v in values if _num(v).size),default=1) or 1
        step=self.slice_size if self.slice_size is not None else (1 if self.normalize else maximum)/self.bands
        return AnnotationAxis(scale=(0,step),**axis_parameters(self.axis_param,'row' if vertical else 'column'))

    def _render(self, f, values, panels, positions, cross, height, pixel, direction, font):
        from .graphics import gp_value
        from .style import Appearance
        maximum = max((np.max(np.abs(_num(v))) for v in values if _num(v).size), default=1) or 1
        single_sign=False
        if 'fill' in self.gp:
            nonnegative=nonpositive=True
            for item in values:
                finite=_num(item)
                nonnegative=nonnegative and bool(np.all(finite>=0))
                nonpositive=nonpositive and bool(np.all(finite<=0))
            single_sign=nonnegative or nonpositive
        app=getattr(getattr(f,'plotter',None),'_appearance',Appearance(96))
        gap=app.mm(self.gap)
        if gap>=pixel:raise ValueError('horizon gap leaves no drawable item width')
        for i, along in positions.items():
            try:samples=np.asarray(values[i],dtype=float).ravel()
            except (TypeError,ValueError):samples=np.empty(0)
            finite=samples[np.isfinite(samples)]
            local_max=np.max(np.abs(finite)) if finite.size else 0
            if self.normalize and local_max:samples=samples/local_max
            scale=(1 if self.normalize else maximum)
            step=self.slice_size if self.slice_size is not None else scale/self.bands
            if self.slice_size is not None and scale>4096*step:raise ValueError('horizon slice_size requires more than4096folds')
            shared_folds=self.bands if self.slice_size is None else max(1,int(np.ceil(scale/step)))
            folds=int(np.ceil((1 if self.normalize and local_max else local_max)/step)) if step else 0
            if folds>4096:raise ValueError('horizon slice_size requires more than4096folds')
            for k,v in enumerate(samples):
                if not np.isfinite(v):continue
                subpixel=(pixel-gap)/len(samples)
                # The omitted path retains exactly the original band iteration.
                for band in range(self.bands if self.slice_size is None else folds):
                    amplitude=abs(v)/maximum*self.bands if self.slice_size is None and not self.normalize else abs(v)/step
                    fraction=np.clip(amplitude-band,0,1)
                    if fraction==0:continue
                    a=along-pixel/2+gap/2+k*subpixel
                    flipped=v<0 and self.negative_from_top
                    p1=self._point(a,1 if flipped else 0,cross,height,direction)
                    p2=self._point(a+subpixel,1-fraction if flipped else fraction,cross,height,direction)
                    key='pos_fill' if v>=0 else 'neg_fill'
                    color=gp_value(self._sign_gp,key,self._style_index(i),self.positive if v>=0 else self.negative)
                    if key not in self._sign_gp and 'fill' in self.gp and single_sign:
                        color=gp_value(self.gp,'fill',self._style_index(i),color)
                    _svg(f,'rect',x=min(p1[0],p2[0]),y=min(p1[1],p2[1]),
                         width=abs(p2[0]-p1[0]),height=abs(p2[1]-p1[1]),fill=color,
                         fill_opacity=(band+1)/(self.bands if self.slice_size is None else shared_folds))


# Factories intentionally share explicit class constructors. Unknown R kwargs
# flow to _Track and raise TypeError rather than being silently discarded.
anno_points = PointsAnnotation
anno_lines = LinesAnnotation
anno_histogram = HistogramAnnotation
anno_density = DensityAnnotation
anno_joyplot = JoyplotAnnotation
anno_text = TextAnnotation
anno_mark = MarkAnnotation
anno_block = BlockAnnotation
anno_numeric = NumericAnnotation
def anno_summary(x=None,*,mode='item',**kwargs):
    if mode=='item':return SummaryAnnotation(x,**kwargs)
    if mode!='slice':raise ValueError('summary mode must be item or slice')
    if x is not None:raise ValueError('slice summaries read the owning heatmap; omit x')
    from .slice_summary import SliceSummaryAnnotation
    return SliceSummaryAnnotation(**kwargs)
anno_image = ImageAnnotation
anno_empty = EmptyAnnotation
anno_customize = CustomAnnotation
anno_zoom = ZoomAnnotation
anno_link = ZoomAnnotation
anno_horizon = HorizonAnnotation
def anno_textbox(x=None,text=None,*,align_to=None,**kwargs):
    """One argument retains item text; group + text creates wrapped row boxes."""
    if text is None and align_to is None:return TextboxAnnotation(x,**kwargs)
    if align_to is not None and x is not None:raise ValueError('provide x or align_to, not both')
    from .grouped_textboxes import GroupedTextboxAnnotation
    return GroupedTextboxAnnotation(align_to if align_to is not None else x,text,**kwargs)


def row_anno_points(x, **kwargs):
    """Row counterpart of :func:`anno_points`; default side is left."""
    return PointsAnnotation(x, which='row', **kwargs)


def row_anno_histogram(x, **kwargs):
    """Row counterpart of :func:`anno_histogram`; default side is left."""
    return HistogramAnnotation(x, which='row', **kwargs)


def row_anno_density(x, **kwargs):
    """Row counterpart of :func:`anno_density`; default side is left."""
    return DensityAnnotation(x, which='row', **kwargs)


def row_anno_text(x, **kwargs):
    """Row counterpart of :func:`anno_text`; default side is left."""
    return TextAnnotation(x, which='row', **kwargs)
