"""Bounded native raster bars with explicit baseline, spacing and number styles."""
import base64
import math
from xml.sax.saxutils import escape

import cv2
import numpy as np
from .slice_geometry import gap_at
import pandas as pd
from matplotlib.colors import to_rgb

from .annotation import AnnotationBase, _resolve_fontsize
from .renderer import _generate_distinct_colors


_UNSET=object()


class StackedBarAnnotation(AnnotationBase):
    n_tracks=1
    _draws_own_border=True
    def __init__(self,x,*,colors=None,beside=False,bar_width=.6,ylim=None,baseline=0,
                 border=True,show_values=False,show_legend=False,background_color=_UNSET,axis=True,axis_param=None,which=None,gp=None,item_colors=None,numbers_format=None,add_numbers=None,attach=None,extend=None,numbers_gp=None,numbers_rot=None,numbers_offset=None,background=_UNSET,width=None,**kwargs):
        from .graphics import validate_gp,gp_value
        self.gp=validate_gp(gp,{'fill','col','lwd'})
        self._background_grid=isinstance(background,(bool,np.bool_)) and bool(background)
        if background is not _UNSET:
            if background_color is not _UNSET:raise TypeError('background and background_color both supplied')
            if isinstance(background,(bool,np.bool_)):background_color='#dddddd' if background else 'white'
            elif isinstance(background,str):background_color=background
            else:raise TypeError('background must be boolean or a native color string')
        if background_color is _UNSET:background_color='white'
        to_rgb(background_color)
        self.numbers_gp=validate_gp(numbers_gp,{'col','fontsize','fontface','fontfamily'})
        self._styled_numbers=any(v is not None for v in (numbers_gp,numbers_rot,numbers_offset))
        self._auto_numbers_position=numbers_offset is None
        if numbers_rot is not None and (not np.isscalar(numbers_rot) or not np.isfinite(numbers_rot)):raise ValueError('numbers_rot must be finite')
        if numbers_offset is not None and (not np.isscalar(numbers_offset) or not np.isfinite(numbers_offset) or numbers_offset<0):raise ValueError('numbers_offset must be finite nonnegative mm')
        if extend is not None and (not np.isscalar(extend) or not np.isfinite(extend) or extend<0):raise ValueError('extend must be finite nonnegative')
        if attach is not None and not isinstance(attach,(bool,np.bool_)):raise TypeError('attach must be boolean')
        self.attach=True if attach is None else bool(attach)
        self.extend=extend;self.numbers_rot=0 if numbers_rot is None else float(numbers_rot)
        self.numbers_offset=0 if numbers_offset is None else float(numbers_offset)
        if 'fill' in self.gp:
            if colors is not None and colors!='#cccccc':raise ValueError('supply either colors or gp fill')
            colors=self.gp['fill']
        from .axes import axis_parameters
        if which not in (None,'row','column'):raise ValueError('which must be row or column')
        side=kwargs.setdefault('side','left' if which=='row' else 'top')
        if side not in ('top','bottom','left','right'):raise ValueError('invalid annotation side')
        if which is not None and ((side in ('left','right'))!=(which=='row')):raise ValueError('side conflicts with which')
        if width is not None:
            if side not in ('left','right'):raise ValueError('width is a physical mm thickness for row barplots only')
            if kwargs.get('height') is not None:raise TypeError('width and native height both supplied')
            if not np.isscalar(width) or not np.isfinite(width) or width<=0:raise ValueError('width must be positive finite mm')
        unknown=set(kwargs)-{'side','height','fontsize','label'}
        if unknown:raise TypeError('unsupported barplot options: '+', '.join(sorted(unknown)))
        self.axis=bool(axis);self.axis_param=dict(axis_param or {})
        axis_parameters(self.axis_param,'row' if side in ('left','right') else 'column')
        positional=not isinstance(x,(pd.Series,pd.DataFrame))
        frame=x.to_frame() if isinstance(x,pd.Series) else pd.DataFrame(x).copy()
        frame=frame.apply(pd.to_numeric,errors='raise')
        super().__init__(df=frame,**kwargs)
        if width is not None:self._fixed_height_mm=float(width)
        self._positional=positional
        self._graphical_ids=pd.Series(np.arange(len(frame)),index=frame.index.map(str))
        if add_numbers is not None:show_values=bool(add_numbers)
        if numbers_format is not None and not callable(numbers_format) and not isinstance(numbers_format,str):raise TypeError('numbers_format must be a format spec or callable')
        self.numbers_format=numbers_format
        self.item_colors=None
        if item_colors is not None:
            from .specialized_support import color_by_ids
            if frame.shape[1]!=1:raise ValueError('item_colors requires a single bar series')
            self.item_colors=pd.Series(color_by_ids(item_colors,frame.index))
        if not 0<bar_width<=1:raise ValueError('bar_width must be in (0,1]')
        if isinstance(baseline,str):
            if baseline not in ('min','max'):raise ValueError('baseline must be finite numeric, min or max')
        elif not np.isscalar(baseline) or not np.isfinite(baseline):raise ValueError('baseline must be finite numeric, min or max')
        if frame.shape[1]>1 and not beside and baseline!=0:
            raise ValueError('nonzero baseline is ambiguous for stacked multiseries bars; use beside=True or baseline=0')
        self.baseline=baseline
        if ylim is not None and (len(ylim)!=2 or not np.isfinite(ylim).all() or ylim[1]<=ylim[0]):raise ValueError('ylim must be an increasing finite pair')
        self.beside=bool(beside);self.bar_width=bar_width;self.ylim=ylim
        self.border=bool(border);self.show_values=bool(show_values);self.background_color=background_color
        self._show_legend=bool(show_legend)
        if isinstance(colors,str):colors={c:colors for c in frame.columns}
        if colors is not None and not isinstance(colors,dict):
            if not len(colors):raise ValueError('colors must not be empty')
            colors={c:colors[i%len(colors)] for i,c in enumerate(frame.columns)}
        auto=_generate_distinct_colors(len(frame.columns)) if any(c not in (colors or {}) for c in frame.columns) else []
        self.colors={str(c):colors[c] if colors is not None and c in colors else tuple(v/255 for v in auto[i]) for i,c in enumerate(frame.columns)}
        self.legend_colors=self.colors

    def _bind_item_ids(self,names):
        super()._bind_item_ids(names)
        if self.item_colors is not None:
            self.item_colors=self.item_colors.copy(deep=True)
            self.item_colors.index=pd.Index(names).map(str)

    def _format_number(self,value):
        if callable(self.numbers_format):return str(self.numbers_format(value))
        return format(value,self.numbers_format or 'g')

    def _resolved_baseline(self,values):
        if self.baseline=='min':return float(values.min()) if values.size else 0.
        if self.baseline=='max':return float(values.max()) if values.size else 0.
        return float(self.baseline)

    def _range(self):
        values=self.df.to_numpy(dtype=float)
        if np.isinf(values).any():raise ValueError('bar data contain infinite values')
        values=np.nan_to_num(values,nan=0)
        baseline=self._resolved_baseline(values)
        if values.shape[1]==1:
            low=float(values.min()) if values.size else baseline
            high=float(values.max()) if values.size else baseline
        elif self.beside:
            low=baseline+float(values.min());high=baseline+float(values.max())
        else:
            low=float(np.minimum(values,0).sum(axis=1).min())
            high=float(np.maximum(values,0).sum(axis=1).max())
        lo,hi=self.ylim if self.ylim is not None else (min(baseline,low),max(baseline,high))
        if not np.isfinite([lo,hi]).all():raise ValueError('bar range is not finite')
        if hi<=lo:hi=lo+1
        if self.extend is not None:
            span=hi-lo
            # Explicit extension follows the native axis range with one-sided
            # padding when the baseline is an extreme, otherwise both sides.
            fractions=self.baseline==0 and not self.beside and np.all(np.abs(values.sum(axis=1)-1)<1e-6)
            if fractions:lo,hi=0.,1.
            elif self.baseline=='min' or baseline<=lo:hi+=self.extend*span
            elif self.baseline=='max' or baseline>=hi:lo-=self.extend*span
            else:lo-=self.extend*span;hi+=self.extend*span
        return values,float(lo),float(hi)

    def _axis_model(self,vertical):
        from .axes import AnnotationAxis,axis_parameters
        _,lo,hi=self._range()
        return AnnotationAxis(scale=(lo,hi),**axis_parameters(self.axis_param,'row' if vertical else 'column'))

    def axis_padding(self,renderer):
        padding={}
        if self.axis:
            axis=self._axis_model(self.side in ('left','right'))
            padding[axis.side]=axis.padding(renderer._appearance)
        if self.show_values and self._styled_numbers:
            from .graphics import gp_value,font_face
            from .name_layout import envelope
            a=renderer._appearance
            # Use the same private NA-to-zero values as the drawing path.
            for i,row in enumerate(self._range()[0]):
                for j,value in enumerate(row):
                    style_id=int(self._graphical_ids.get(str(self.df.index[i]),i)) if self.df.shape[1]==1 else j
                    size=a.pt(float(gp_value(self.numbers_gp,'fontsize',style_id))) if 'fontsize' in self.numbers_gp else _resolve_fontsize(renderer,self.fontsize)
                    bold,italic=font_face(gp_value(self.numbers_gp,'fontface',style_id,'plain'))
                    node=dict(text=self._format_number(value),size=size,bold=bold,italic=italic,anchor='middle',rotation=-self.numbers_rot,x=0,y=0)
                    family=gp_value(self.numbers_gp,'fontfamily',style_id,a.font_family)
                    x0,y0,x1,y1=envelope(node,family)
                    for side,extent in [('left',-x0),('right',x1),('top',-y0),('bottom',y1)]:
                        padding[side]=max(padding.get(side,0),extent+a.mm(self.numbers_offset))
        return padding

    def draw(self,f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer):
        vertical=direction in ('left','right')
        height=max(1,round(renderer._annot_height(self)))
        values,lo,hi=self._range()
        baseline=self._resolved_baseline(values)
        cursor=start_y if vertical else start_x
        cross=start_x if vertical else start_y
        if direction in ('up','left'):cross-=height
        bg=np.rint(np.asarray(to_rgb(self.background_color))[::-1]*255).astype(np.uint8)
        colors=[np.rint(np.asarray(to_rgb(self.colors[str(c)]))[::-1]*255).astype(np.uint8) for c in self.df.columns]
        # Stroke parameters are ID-bound for scalar bars and series-bound for
        # multiseries bars. Raster outlines stay within each bar footprint.
        stroke_colors=[];stroke_widths=[]
        from .graphics import gp_value
        styles=len(values) if values.shape[1]==1 else values.shape[1]
        for i in range(styles if any(k in self.gp for k in ('col','lwd')) else 0):
            style_id=int(self._graphical_ids.get(str(self.df.index[i]),i)) if values.shape[1]==1 else i
            col=gp_value(self.gp,'col',style_id,'black') if 'col' in self.gp or 'lwd' in self.gp else None
            stroke_colors.append(None if col is None else np.rint(np.asarray(to_rgb(col))[::-1]*255).astype(np.uint8))
            stroke_widths.append(renderer._appearance.pt(float(gp_value(self.gp,'lwd',style_id,1))))
        stroke_palette=np.asarray([np.zeros(3,np.uint8) if c is None else c for c in stroke_colors])
        stroke_visible=np.asarray([c is not None for c in stroke_colors])
        stroke_width_array=np.asarray(stroke_widths)
        axis_start=cursor
        reverse=self.axis_param.get('direction')=='reverse'
        base_reverse=direction in ('up','left') and not (vertical and getattr(self,'_cartesian_scale',False))
        grid_ticks=self._axis_model(vertical).at if self._background_grid else ()
        for slice_index,(begin,end) in enumerate(bounds):
            length=(end-begin)*pixel_size
            display=max(1,math.ceil(length))
            for start in range(0,display,1024):
                n=min(1024,display-start)
                source=begin+(np.arange(start,start+n)+.5)*(end-begin)/display
                item=np.minimum(end-1,source.astype(int))
                fractional=source-np.floor(source)
                canvas=np.empty((height,n,3),np.uint8);canvas[:]=bg
                if self._background_grid:
                    # The R background is a genuine grid underneath the bars.
                    # Build it inside the same bounded raster tiles, including
                    # when the caller suppresses axis glyphs.
                    half=max(.5,renderer._appearance.pt(.5)/2)
                    centers=np.abs(fractional-.5)*pixel_size<=half+1e-9
                    canvas[:,centers]=255
                    cross_pixels=np.arange(height)+.5
                    for tick in grid_ticks:
                        fraction=(tick-lo)/(hi-lo)
                        if not 0<=fraction<=1:continue
                        if base_reverse!=reverse:fraction=1-fraction
                        line=np.abs(cross_pixels-fraction*height)<=half+1e-9
                        canvas[line,:]=255
                item_palette=None
                if self.item_colors is not None:
                    names=self.df.index.map(str)
                    if not set(names)<=set(self.item_colors.index):raise ValueError('bar item colors do not cover displayed IDs')
                    item_palette=np.asarray([np.rint(np.asarray(to_rgb(self.item_colors.loc[k]))[::-1]*255).astype(np.uint8) for k in names])
                accum_pos=np.zeros(n);accum_neg=np.zeros(n)
                for j in range(values.shape[1]):
                    v=values[item,j]
                    if self.beside:
                        base=np.full(n,baseline)
                        if self.attach:
                            local=(fractional-(1-self.bar_width)/2)/self.bar_width
                            inbar=(local>=j/values.shape[1]) & (local<(j+1)/values.shape[1])
                        else:
                            local=fractional*values.shape[1]-j
                            inbar=np.abs(local-.5)<=self.bar_width/2
                    elif values.shape[1]==1:
                        base=np.full(n,baseline)
                        inbar=np.abs(fractional-.5)<=self.bar_width/2
                    else:
                        base=np.where(v>=0,accum_pos,accum_neg)
                        inbar=np.abs(fractional-.5)<=self.bar_width/2
                        accum_pos+=np.maximum(v,0);accum_neg+=np.minimum(v,0)
                    endpoint=v if values.shape[1]==1 else base+v
                    p0=(base-lo)/(hi-lo);p1=(endpoint-lo)/(hi-lo)
                    y0=np.minimum(p0,p1);y1=np.maximum(p0,p1)
                    normalized=(np.arange(height)+.5)/height
                    if base_reverse!=reverse:normalized=1-normalized
                    mask=(normalized[:,None]>=y0) & (normalized[:,None]<y1) & inbar
                    if item_palette is None:canvas[mask]=colors[j]
                    else:
                        item_rgb=np.broadcast_to(item_palette[item][None,:,:],canvas.shape);canvas[mask]=item_rgb[mask]
                    # Native raster per-bar outlines, independent of band border.
                    if stroke_colors:
                        if values.shape[1]==1:
                            widths=stroke_width_array[item]
                            visible=stroke_visible[item]
                            stroke_rgb=np.broadcast_to(stroke_palette[item][None,:,:],canvas.shape)
                        else:
                            widths=np.full(n,stroke_widths[j]);visible=np.full(n,stroke_colors[j] is not None)
                            stroke_rgb=stroke_colors[j]
                        if np.any(visible & (widths>0)):
                            if self.beside and self.attach:
                                left=(1-self.bar_width)/2+j*self.bar_width/values.shape[1]
                                right=left+self.bar_width/values.shape[1]
                            elif self.beside:
                                left=(j+(1-self.bar_width)/2)/values.shape[1]
                                right=left+self.bar_width/values.shape[1]
                            else:left,right=(1-self.bar_width)/2,(1+self.bar_width)/2
                            along_edge=np.minimum(fractional-left,right-fractional)*pixel_size
                            across_edge=np.minimum(normalized[:,None]-y0,y1-normalized[:,None])*height
                            edge=mask & ((along_edge[None,:]<widths[None,:]) | (across_edge<widths[None,:])) & visible[None,:]
                            if values.shape[1]==1:canvas[edge]=stroke_rgb[edge]
                            else:canvas[edge]=stroke_rgb
                if vertical:canvas=canvas.transpose(1,0,2)
                xx,yy,ww,hh=(cross,cursor+start*length/display,height,n*length/display) if vertical else (cursor+start*length/display,cross,n*length/display,height)
                ok,buf=cv2.imencode('.png',np.ascontiguousarray(canvas),[cv2.IMWRITE_PNG_COMPRESSION,1])
                if not ok:raise RuntimeError('barplot PNG encoding failed')
                if hasattr(f,'write_image'):f.write_image(xx,yy,ww,hh,buf.tobytes())
                else:
                    b64=base64.b64encode(buf).decode()
                    f.write(f'<image x="{xx}" y="{yy}" width="{ww}" height="{hh}" preserveAspectRatio="none" href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/>')
            if self.show_values:
                fontsize=_resolve_fontsize(renderer,self.fontsize)
                # Sample labels to the available display space, while raster
                # bars continue to represent every input item.
                stride=max(1,math.ceil(fontsize*1.5/max(pixel_size,1e-12)))
                for i in range(begin,end,stride):
                    pos=neg=0.
                    for j,v in enumerate(values[i]):
                        base=baseline if self.beside or values.shape[1]==1 else pos if v>=0 else neg
                        if v>=0:pos+=v
                        else:neg+=v
                        if v==0 and not self._styled_numbers:continue
                        along=cursor+(i-begin+.5)*pixel_size
                        if self.beside:along+=((j+.5)/values.shape[1]-.5)*(self.bar_width if self.attach else 1)*pixel_size
                        endpoint=v if values.shape[1]==1 else base+v
                        value=endpoint if self._styled_numbers else (base+endpoint)/2
                        level=np.clip((value-lo)/(hi-lo),0,1)
                        across=cross+height*(1-level if base_reverse!=reverse else level)
                        xx,yy=(across,along) if vertical else (along,across)
                        if self._styled_numbers:
                            from .appearance import _text
                            from .graphics import gp_value,font_face,color
                            from .style import resolved_font_family
                            a=renderer._appearance
                            style_id=int(self._graphical_ids.get(str(self.df.index[i]),i)) if values.shape[1]==1 else j
                            size=a.pt(float(gp_value(self.numbers_gp,'fontsize',style_id))) if 'fontsize' in self.numbers_gp else fontsize
                            rgb=color(gp_value(self.numbers_gp,'col',style_id,'black'))
                            bold,italic=font_face(gp_value(self.numbers_gp,'fontface',style_id,'plain'))
                            family=gp_value(self.numbers_gp,'fontfamily',style_id)
                            family=None if family is None else resolved_font_family(family)
                            offset=a.mm(self.numbers_offset)*(-1 if base_reverse!=reverse else 1)
                            if vertical:xx+=offset
                            else:yy+=offset
                            if self._auto_numbers_position:
                                from .name_layout import envelope
                                box=envelope(dict(text=self._format_number(v),x=xx,y=yy,size=size,
                                    anchor='middle',rotation=-self.numbers_rot,bold=bold,italic=italic),
                                    family or a.font_family)
                                axis=0 if vertical else 1
                                if box[axis+2]-box[axis]>height+1e-9:
                                    raise ValueError('bar number labels do not fit the annotation band; enlarge it, shorten labels, or set an explicit numbers_offset')
                                shift=max(cross-box[axis],min(0,cross+height-box[axis+2]))
                                if vertical:xx+=shift
                                else:yy+=shift
                            _text(f,xx,yy,self._format_number(v),size,'middle',bold=bold,italic=italic,
                                  rotation=-self.numbers_rot or None,color=rgb,family=family)
                        else:
                            f.write(f'<text x="{xx}" y="{yy}" font-family="Arial" font-size="{fontsize}" text-anchor="middle" dominant-baseline="middle" fill="black">{escape(self._format_number(v))}</text>')
            if self.border:
                xx,yy,ww,hh=(cross,cursor,height,length) if vertical else (cursor,cross,length,height)
                f.write(f'<rect x="{xx}" y="{yy}" width="{ww}" height="{hh}" fill="none" stroke="black" stroke-width="0.5"/>')
            cursor+=length+gap_at(gap_pixels,slice_index)
        if self.axis:
            axis=self._axis_model(vertical)
            position=axis_start if axis.side in ('left','top') else cursor-gap_at(gap_pixels,len(bounds)-1)
            start,end=(cross+height,cross) if base_reverse else (cross,cross+height)
            axis.draw_at(f,start,end,position,renderer._appearance)
        if getattr(renderer,'style','legacy')=='complexheatmap':
            from .annotation_names import draw_name
            draw_name(self,f,renderer,axis_start,cursor-gap_at(gap_pixels,len(bounds)-1),cross,height,vertical)


__all__=['StackedBarAnnotation']
