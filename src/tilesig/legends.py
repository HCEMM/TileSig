"""Measured native legends shared by independent scenes and heatmap layout.

Physical dimensions are mm, font sizes are pt, rotations follow R. No plotting
backend or data-domain inference is involved.
"""
import copy
import math
from functools import lru_cache
import numpy as np
from PIL import ImageFont
from matplotlib.colors import to_hex
from .style import Appearance,font_path,resolved_font_family
from .graphics import validate_gp,gp_value,font_face,color,draw_marker


@lru_cache(maxsize=256)
def _font(family,size,bold,italic):return ImageFont.truetype(font_path(bold,family,italic),max(1,round(size)))


def _bounds(n,a):
    anchor={'start':'l','middle':'m','end':'r'}[n['anchor']]+'m'
    b=_font(a.font_family,n['size'],n['bold'],n['italic']).getbbox(n['text'],anchor=anchor)
    pts=np.array([[b[0],b[1]],[b[0],b[3]],[b[2],b[1]],[b[2],b[3]]],float)
    theta=math.radians(n['rotation']);pts=pts@np.array([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]])
    pts+=[n['x'],n['y']]
    return np.r_[pts.min(axis=0),pts.max(axis=0)]


def _union(boxes):
    boxes=np.asarray(boxes,float)
    return np.r_[boxes[:,:2].min(axis=0),boxes[:,2:].max(axis=0)] if len(boxes) else np.zeros(4)


def _shift(nodes,x,y):return [{**n,'x':n['x']+x,'y':n['y']+y} for n in nodes]


def _words(text,gp,i,a,*,rotation=0,bold_default=False):
    size=a.pt(float(gp_value(gp,'fontsize',i,10)))
    bold,italic=font_face(gp_value(gp,'fontface',i,'bold' if bold_default else 'plain'))
    lines=str(text).split('\n');theta=math.radians(rotation);nodes=[]
    for j,line in enumerate(lines):
        dy=(j-(len(lines)-1)/2)*size*1.2
        nodes.append(dict(text=line,x=-dy*math.sin(theta),y=dy*math.cos(theta),size=size,anchor='start',
                          rotation=rotation,bold=bold,italic=italic,color=color(gp_value(gp,'col',i,'black'))))
    return nodes,_union([_bounds(n,a) for n in nodes])


def _place(nodes,box,x,y,vertical='top',horizontal='left'):
    dx=x-(box[0] if horizontal=='left' else box[2] if horizontal=='right' else (box[0]+box[2])/2)
    dy=y-(box[1] if vertical=='top' else box[3] if vertical=='bottom' else (box[1]+box[3])/2)
    return _shift(nodes,dx,dy)


def _positive(value,name,zero=False):
    if not np.isscalar(value) or not np.isfinite(value) or (value<0 if zero else value<=0):raise ValueError(f'{name} must be finite and '+('nonnegative' if zero else 'positive'))
    return float(value)


class Legend:
    def __init__(self,at=None,labels=None,col_fun=None,colors=None,title='',direction='vertical',
                 ncol=1,nrow=None,by_row=False,legend_width=None,legend_height=None,
                 labels_gp=None,title_gp=None,legend_gp=None,type='grid',graphics=None,
                 grid_width=4,grid_height=4,gap=None,title_gap=2,border=None,
                 labels_rot=0,title_position='topleft',tick_length=None,row_gap=0,column_gap=None,
                 pch=16,size=2,background='#EEEEEE',break_dist=None,name=None,na_col=None,na_label='NA',
                 tick_color='#e6e6e6ff',tick_width=None,label_format=None,
                 tick_thickness=None,tick_positions=None,discrete_palette=None,**kwargs):
        if kwargs:raise TypeError('unsupported Legend options: '+', '.join(kwargs))
        if direction not in ('vertical','horizontal'):raise ValueError('invalid legend direction')
        if type not in ('grid','points','lines','boxplot'):raise ValueError('invalid legend type')
        if title_position not in ('topleft','topcenter','leftcenter','lefttop','leftcenter-rot','lefttop-rot'):raise ValueError('invalid title_position')
        for v in (ncol,nrow):
            if v is not None and (not np.isscalar(v) or not np.isfinite(v) or int(v)!=v or v<1):raise ValueError('legend rows/columns must be positive integers')
        self.ncol=int(ncol);self.nrow=None if nrow is None else int(nrow);self.by_row=bool(by_row)
        self.labels_gp=validate_gp(labels_gp,{'fontsize','fontface','fontfamily','col'})
        self.title_gp=validate_gp(title_gp,{'fontsize','fontface','fontfamily','col'})
        self.legend_gp=validate_gp(legend_gp,{'fill','col','lwd'})
        self.at=None if at is None else list(at);self.col_fun=col_fun
        self._labels_explicit=labels is not None
        self.labels=None if labels is None else list(labels)
        if self.labels is None and self.at is not None:self.labels=list(self.at)
        if colors is None and legend_gp is not None:colors=self.legend_gp.get('fill',self.legend_gp.get('col'))
        if colors is None and col_fun is None and self.labels is not None:
            from .palettes import discrete_colors
            colors=[to_hex(np.asarray(c)/255) for c in discrete_colors(len(self.labels),discrete_palette)]
        if isinstance(colors,str):colors=[colors]*len(self.labels or [])
        self.colors=None if colors is None else list(colors)
        if col_fun is None and (self.labels is None or self.colors is None or len(self.labels)!=len(self.colors)):raise ValueError('categorical legends need matching labels and colors')
        if self.colors is not None:self.colors=[color(c) for c in self.colors]
        self.title='' if title is None else str(title);self.name=name;self.direction=direction;self.type=type;self.graphics=graphics
        for key,value in [('legend_width',legend_width),('legend_height',legend_height)]:setattr(self,key,None if value is None else _positive(value,key))
        default_gap=gap is None
        if gap is None:gap=1
        for key,value,zero in [('grid_width',grid_width,False),('grid_height',grid_height,False),('gap',gap,True),('title_gap',title_gap,True),('row_gap',row_gap,True),('size',size,False)]:setattr(self,key,_positive(value,key,zero))
        self.column_gap=_positive((2 if default_gap and col_fun is None else gap) if column_gap is None else column_gap,'column_gap',True)
        if not np.isfinite(labels_rot):raise ValueError('labels_rot must be finite')
        self.labels_rot=float(labels_rot);self.title_position=title_position
        if border is None and col_fun is None and type=='grid' and graphics is None:border='#e6e6e6ff'
        self.border=None if border is None or border is False else color('black' if border is True else border);self.background=color(background);self.pch=pch
        self.tick_color=color(tick_color)
        self.tick_length=None if tick_length is None else _positive(tick_length,'tick_length',True)
        self.tick_width=None if tick_width is None else _positive(tick_width,'tick_width',True)
        self.tick_thickness=None if tick_thickness is None else _positive(tick_thickness,'tick_thickness',True)
        if self.tick_thickness is not None and self.tick_thickness>246:raise ValueError('tick_thickness must be between 0 and 246 color steps')
        if self.tick_thickness is not None and self.tick_width is not None:raise ValueError('provide tick_thickness in color steps or tick_width in pt, not both')
        self.tick_positions=None
        if tick_positions is not None:
            positions=np.asarray(tick_positions)
            if positions.ndim!=1 or not 1<=len(positions)<=5 or positions.dtype.kind not in 'iuf':raise ValueError('tick_positions must contain 1 to 5 numeric positions')
            positions=positions.astype(float)
            if not np.isfinite(positions).all() or np.any(positions<0) or np.any(positions>1):raise ValueError('tick_positions must be finite and between 0 and 1')
            if len(np.unique(positions))!=len(positions) or not np.allclose(positions*1000,np.rint(positions*1000),rtol=0,atol=1e-9):raise ValueError('tick_positions must be distinct, with at most 3 decimal places')
            if at is not None or break_dist is not None:raise ValueError('tick_positions conflicts with at or break_dist')
            if col_fun is None:raise ValueError('tick_positions requires a continuous color mapping')
            self.tick_positions=positions.copy()
        if label_format is not None:
            if not isinstance(label_format,str):raise TypeError('label_format must be a numeric format string, e.g. .2f')
            try:format(1.,label_format)
            except (ValueError,TypeError) as exc:raise ValueError('invalid numeric label_format') from exc
        self.label_format=label_format
        self.break_dist=None if break_dist is None else np.asarray(break_dist,float)
        self.na_col=None if na_col is None else color(na_col);self.na_label=str(na_label)
        self.label_size=float(gp_value(self.labels_gp,'fontsize',0,10));self.title_size=float(gp_value(self.title_gp,'fontsize',0,10))

    def _families(self):
        families=set()
        for gp in (self.labels_gp,self.title_gp):
            if 'fontfamily' in gp:
                value=gp['fontfamily'];values=[value] if isinstance(value,str) else value
                families.update(resolved_font_family(str(v)) for v in values)
        return families

    def _category_metrics(self,a):
        entries=[_words(label,self.labels_gp,i,a,rotation=-self.labels_rot) for i,label in enumerate(self.labels)]
        stroke=max((a.pt(float(gp_value(self.legend_gp,'lwd',i,1))) for i in range(len(entries))),default=0)
        # Allocate the complete painted footprint, including thick outlines.
        outlined=self.type=='boxplot' or self.type=='lines' or self.border is not None or 'col' in self.legend_gp
        padding=stroke/2 if outlined and self.type!='points' else 0
        key_width=max(a.mm(self.grid_width),a.mm(self.size)+stroke) if self.type=='points' else a.mm(self.grid_width)+2*padding
        key_height=max(a.mm(self.grid_height),a.mm(self.size)+stroke) if self.type=='points' else a.mm(self.grid_height)+2*padding
        text_margin=a.mm(4*25.4/72.27) if self.type=='grid' else 0
        rowheight=max([key_height]+[e[1][3]-e[1][1]+text_margin for e in entries])
        return entries,key_width,key_height,rowheight,padding

    def _fit_rows(self,a,maxw,maxh,direction):
        """Find a feasible grid without assuming column widths are monotonic.

        Column-major range maxima cost O(n log n) across all row counts.
        Row-major widths are cached for the O(sqrt(n)) distinct column counts.
        Only the selected candidate builds the full native scene.
        """
        metrics=self._category_metrics(a);entries,kw,kh,rh,padding=metrics
        widths=np.array([b[2]-b[0] for _,b in entries]);n=len(widths)
        if not n:return self,self._layout(a,_metrics=metrics)
        heights=np.array([max(kh,b[3]-b[1]+a.mm(4*25.4/72.27)) for _,b in entries]) if self.type=='grid' else np.full(n,rh)
        uniform_height=bool(np.all(heights==heights[0]))
        minheight=heights.min()
        title_w=title_h=0.
        if self.title:
            _,tb=_words(self.title,self.title_gp,0,a,rotation=-90 if self.title_position.endswith('-rot') else 0,bold_default=True)
            title_w,title_h=tb[2]-tb[0],tb[3]-tb[1]
        table=[widths];step=1
        while 2*step<=n:
            prev=table[-1];table.append(np.maximum(prev[:-step],prev[step:]));step*=2
        logs=np.floor(np.log2(np.arange(1,n+1))).astype(int);column_cache={}
        rows=range(n,0,-1) if direction=='vertical' else range(1,n+1)
        for nr in rows:
            nc=math.ceil(n/nr)
            if nr*minheight+max(0,nr-1)*a.mm(self.row_gap)>maxh+1e-7:continue
            if self.by_row:
                if nc not in column_cache:
                    maxima=np.zeros(nc);np.maximum.at(maxima,np.arange(n)%nc,widths);column_cache[nc]=maxima.sum()
                label_width=column_cache[nc]
            else:
                starts=np.arange(0,n,nr);ends=np.minimum(starts+nr,n);lengths=ends-starts
                k=int(logs[nr-1]);last_k=int(logs[lengths[-1]-1])
                label_width=np.maximum(table[k][starts[:-1]],table[k][ends[:-1]-(1<<k)]).sum()
                label_width+=max(table[last_k][starts[-1]],table[last_k][ends[-1]-(1<<last_k)])
            w=label_width+nc*(kw+a.mm(self.gap))+max(0,nc-1)*a.mm(self.column_gap)
            if w>maxw+1e-7:continue
            if uniform_height:h=nr*rh
            else:
                rowids=np.arange(n)//nc if self.by_row else np.arange(n)%nr
                rowheights=np.full(int(rowids.max())+1,kh);np.maximum.at(rowheights,rowids,heights)
                h=rowheights.sum()
            h+=max(0,nr-1)*a.mm(self.row_gap)
            if self.title:
                if self.title_position.startswith('top'):w=max(w,title_w);h+=title_h+a.mm(self.title_gap)
                else:w+=title_w+a.mm(self.title_gap);h=max(h,title_h)
            if w<=maxw+1e-7 and h<=maxh+1e-7:
                candidate=copy.copy(self);candidate.nrow=nr
                return candidate,candidate._layout(a,_metrics=metrics)
        return self,self._layout(a,_metrics=metrics)

    def _layout(self,a,_metrics=None):
        if self._families()-{a.font_family}:raise ValueError('legend fontfamily must match the shared scene font_family')
        nodes=[];keys=[];lines=[];ticks=[];boxes=[];tick_stroke_width=0.
        if self.col_fun is None:
            n=len(self.labels);nc=self.ncol;nr=self.nrow or max(1,math.ceil(n/nc))
            if self.nrow is not None:nc=max(1,math.ceil(n/nr))
            entries,key_width,key_height,rowheight,key_padding=_metrics or self._category_metrics(a)
            positions=[divmod(i,nc) if self.by_row else (i%nr,i//nr) for i in range(n)]
            if positions:nr=max(r for r,c in positions)+1;nc=max(c for r,c in positions)+1
            rowheights=np.full(nr,key_height)
            if self.type=='grid':
                np.maximum.at(rowheights,[r for r,c in positions],[b[3]-b[1]+a.mm(4*25.4/72.27) for _,b in entries])
            else:rowheights[:]=rowheight
            rowstarts=np.r_[0,np.cumsum(rowheights+a.mm(self.row_gap))]
            widths=np.zeros(nc)
            for entry,pos in zip(entries,positions):widths[pos[1]]=max(widths[pos[1]],entry[1][2]-entry[1][0])
            widths=widths+key_width+a.mm(self.gap)
            starts=np.r_[0,np.cumsum(np.asarray(widths)+a.mm(self.column_gap))]
            for i,((text,box),(r,c)) in enumerate(zip(entries,positions)):
                xx=starts[c];yy=rowstarts[r];w=key_width;h=rowheights[r] if self.type=='grid' else key_height
                padding=a.pt(float(gp_value(self.legend_gp,'lwd',i,1)))/2 if self.type=='grid' and key_padding else key_padding
                keys.append(dict(index=i,x=xx+padding,y=yy+(rowheights[r]-h)/2+padding,w=w-2*padding,h=h-2*padding,color=self.colors[i]))
                nodes.extend(_place(text,box,xx+w+a.mm(self.gap),yy+rowheights[r]/2,vertical='center'))
            content_w=sum(widths)+max(0,nc-1)*a.mm(self.column_gap);content_h=sum(rowheights)+max(0,nr-1)*a.mm(self.row_gap)
            boxes.append([0,0,content_w,content_h])
        else:
            if getattr(self.col_fun,'is_categorical',False):raise ValueError('use color_mapping_legend for a categorical ColorMapping')
            from .legend_ticks import nice_ticks
            vals=np.asarray(self.at if self.at is not None else nice_ticks(self.col_fun.breaks[0],self.col_fun.breaks[-1]),float)
            lo,hi=self.col_fun.breaks[[0,-1]]
            if self.tick_positions is not None:vals=lo+self.tick_positions*(hi-lo)
            if vals.ndim!=1 or not len(vals) or not np.isfinite(vals).all() or np.any(vals<lo) or np.any(vals>hi):raise ValueError('legend breaks must be finite and within the color scale range')
            from .legend_ticks import tick_labels
            labels=list(self.labels) if self._labels_explicit else tick_labels(vals,self.label_format)
            if len(labels)!=len(vals):raise ValueError('legend labels and breaks must have equal length')
            # The main scale spans the outer labeled values. Short end sections
            # retain the full original color domain when rounded labels are inner.
            lower,upper=(lo,hi) if self.tick_positions is not None or len(np.unique(vals))<2 else (vals.min(),vals.max())
            fractions=self.tick_positions if self.tick_positions is not None else (vals-lower)/(upper-lower)
            reverse=self.at is not None and len(vals)>1 and np.all(np.diff(vals)<0)
            if reverse:fractions=1-fractions
            if self.break_dist is not None:
                distances=self.break_dist
                if distances.ndim==0:distances=np.full(len(vals)-1,float(distances))
                endpoints=(hi,lo) if reverse else (lo,hi)
                monotonic=np.all(np.diff(vals)<0) if reverse else np.all(np.diff(vals)>0)
                if len(vals)<2 or not monotonic or (vals[0],vals[-1])!=endpoints or distances.shape!=(len(vals)-1,) or not np.isfinite(distances).all() or np.any(distances<=0):raise ValueError('break_dist requires monotonic breaks spanning the scale and a positive scalar or one positive distance per interval')
                fractions=np.r_[0,np.cumsum(distances/distances.max())];fractions=fractions/fractions[-1]
            entries=[_words(label,self.labels_gp,i,a,rotation=-self.labels_rot) for i,label in enumerate(labels)]
            if self.direction=='vertical':
                minimum=sum(b[3]-b[1] for _,b in entries)+a.mm(6*25.4/72.27)*max(0,len(entries)-1)
                bh=max(minimum,a.mm(21.1) if self.legend_height is None else a.mm(self.legend_height),a.mm(.1))
                bw=a.mm(self.grid_width)
            else:
                bw=a.mm(self.legend_width) if self.legend_width is not None else sum(b[2]-b[0] for _,b in entries)+a.mm(2.1)*len(entries)
                bw=max(bw,a.mm(.1));bh=a.mm(self.grid_height)
            span=bw if self.direction=='horizontal' else bh
            cross=bh if self.direction=='horizontal' else bw
            step=span/256
            tick_stroke_width=a.pt(self.tick_width) if self.tick_width is not None else step*(6 if self.tick_thickness is None else self.tick_thickness)
            tick_stroke_width=min(tick_stroke_width,span-10*step)
            # Explicit tick_length retains the pre-band inward-tick API only;
            # the new default band always spans the complete cross-section.
            tick=None if self.tick_length is None else min(a.mm(self.tick_length),cross/2)
            if tick is not None:tick_stroke_width=min(tick_stroke_width,tick/2)
            offset=5*step+tick_stroke_width/2
            center_fraction=offset/span
            if self.break_dist is not None:
                value_positions=np.r_[0,center_fraction+fractions*(1-2*center_fraction),1]
                position_values=np.r_[hi if reverse else lo,vals,lo if reverse else hi]
            else:
                value_positions=np.array([0,center_fraction,1-center_fraction,1])
                position_values=np.array([hi,upper,lower,lo] if reverse else [lo,lower,upper,hi])
            gradient_values=np.interp((np.arange(256)+.5)/256,value_positions,position_values)
            gradient_values[0]=hi if reverse else lo;gradient_values[-1]=lo if reverse else hi
            targets=offset+fractions*(bw-2*offset) if self.direction=='horizontal' else offset+(1-fractions)*(bh-2*offset)
            # Keep each label centered at its true scale coordinate. Close
            # explicit labels use extra text lanes, never displaced values or
            # diagonal leaders. Ordinary automatic ticks occupy one lane.
            along=np.array([b[2]-b[0] if self.direction=='horizontal' else b[3]-b[1] for _,b in entries])
            across=np.array([b[3]-b[1] if self.direction=='horizontal' else b[2]-b[0] for _,b in entries])
            lane_ends=[];lane_sizes=[];lanes=np.zeros(len(entries),dtype=int)
            for i in np.argsort(targets,kind='stable'):
                start=targets[i]-along[i]/2;end=targets[i]+along[i]/2
                lane=next((j for j,last in enumerate(lane_ends) if last+a.mm(.5)<=start),len(lane_ends))
                if lane==len(lane_ends):lane_ends.append(end);lane_sizes.append(across[i])
                else:lane_ends[lane]=end;lane_sizes[lane]=max(lane_sizes[lane],across[i])
                lanes[i]=lane
            offsets=np.r_[0,np.cumsum(np.asarray(lane_sizes)+a.mm(self.gap))]
            half=tick_stroke_width/2
            for i,((text,box),target) in enumerate(zip(entries,targets)):
                gap=a.mm(self.gap);lane=offsets[lanes[i]]
                if self.direction=='horizontal':
                    coordinate=float(np.clip(target,half,bw-half))
                    if tick_stroke_width>0:
                        if tick is None:ticks.append(dict(x=coordinate-half,y=0,w=tick_stroke_width,h=bh))
                        else:ticks.extend([dict(x=coordinate-half,y=0,w=tick_stroke_width,h=tick),dict(x=coordinate-half,y=bh-tick,w=tick_stroke_width,h=tick)])
                    nodes.extend(_place(text,box,target,bh+gap+lane,horizontal='center'))
                else:
                    coordinate=float(np.clip(target,half,bh-half))
                    if tick_stroke_width>0:
                        if tick is None:ticks.append(dict(x=0,y=coordinate-half,w=bw,h=tick_stroke_width))
                        else:ticks.extend([dict(x=0,y=coordinate-half,w=tick,h=tick_stroke_width),dict(x=bw-tick,y=coordinate-half,w=tick,h=tick_stroke_width)])
                    nodes.extend(_place(text,box,bw+gap+lane,target,vertical='center'))
            keys.append(dict(x=0,y=0,w=bw,h=bh,gradient=self.col_fun(gradient_values,bytes=True),gradient_offset=offset,
                             gradient_step=step,gradient_values=gradient_values,value_positions=value_positions,position_values=position_values))
            boxes.append([0,0,bw,bh])
        boxes.extend(_bounds(n,a) for n in nodes)
        for x0,y0,x1,y1 in lines:boxes.append([min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)])
        box=_union(boxes);dx,dy=-box[0],-box[1]
        nodes=_shift(nodes,dx,dy)
        ticks=_shift(ticks,dx,dy)
        for k in keys:k['x']+=dx;k['y']+=dy
        lines=[(x0+dx,y0+dy,x1+dx,y1+dy) for x0,y0,x1,y1 in lines]
        content_w,content_h=box[2]-box[0],box[3]-box[1]
        if self.col_fun is not None and self.na_col is not None:
            yy=content_h+a.mm(2);w,h=a.mm(self.grid_width),a.mm(self.grid_height)
            text,tb=_words(self.na_label,self.labels_gp,0,a)
            rowheight=max(h,tb[3]-tb[1]);keys.append(dict(index=0,x=0,y=yy+(rowheight-h)/2,w=w,h=h,color=self.na_col))
            nodes.extend(_place(text,tb,w+a.mm(self.gap),yy+rowheight/2,vertical='center'))
            content_w=max(content_w,w+a.mm(self.gap)+tb[2]-tb[0]);content_h=yy+rowheight
        body_width,body_height=content_w,content_h
        if self.title:
            rot=-90 if self.title_position.endswith('-rot') else 0
            title,tb=_words(self.title,self.title_gp,0,a,rotation=rot,bold_default=True)
            tw,th=tb[2]-tb[0],tb[3]-tb[1]
            if self.title_position.startswith('top'):
                shift=th+a.mm(self.title_gap);nodes=_shift(nodes,0,shift)
                ticks=_shift(ticks,0,shift)
                for k in keys:k['y']+=shift
                lines=[(x0,y0+shift,x1,y1+shift) for x0,y0,x1,y1 in lines]
                title=_place(title,tb,content_w/2 if self.title_position=='topcenter' else 0,0,horizontal='center' if self.title_position=='topcenter' else 'left')
                content_h+=shift
            else:
                shift=tw+a.mm(self.title_gap);nodes=_shift(nodes,shift,0)
                ticks=_shift(ticks,shift,0)
                for k in keys:k['x']+=shift
                lines=[(x0+shift,y0,x1+shift,y1) for x0,y0,x1,y1 in lines]
                title=_place(title,tb,0,content_h/2 if 'center' in self.title_position else 0,vertical='center' if 'center' in self.title_position else 'top')
                content_w+=shift
            nodes.extend(title)
        box=_union([[0,0,content_w,content_h]]+[_bounds(n,a) for n in nodes])
        nodes=_shift(nodes,-box[0],-box[1])
        ticks=_shift(ticks,-box[0],-box[1])
        for k in keys:k['x']-=box[0];k['y']-=box[1]
        lines=[(x0-box[0],y0-box[1],x1-box[0],y1-box[1]) for x0,y0,x1,y1 in lines]
        return dict(width=box[2]-box[0],height=box[3]-box[1],nodes=nodes,keys=keys,lines=lines,ticks=ticks,body_width=body_width,body_height=body_height,tick_stroke_width=tick_stroke_width)

    def _draw(self,f,x,y,a,l):
        from .appearance import _text
        from .decorations import DrawingContext
        for key in l['keys']:
            xx,yy,w,h=x+key['x'],y+key['y'],key['w'],key['h']
            if 'gradient' in key:
                rgb=key['gradient'] if self.direction=='horizontal' else key['gradient'][::-1]
                for j,c in enumerate(rgb):
                    span=w if self.direction=='horizontal' else h
                    # Equal nominal strip pitch; tiny seam overlap stays inside.
                    start=j*span/len(rgb);length=min(span/len(rgb)+.01,span-start)
                    px,py,pw,ph=(xx+start,yy,length,h) if self.direction=='horizontal' else (xx,yy+start,w,length)
                    f.write(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="{to_hex(c/255)}"/>')
                if self.border:f.write(f'<rect x="{xx}" y="{yy}" width="{w}" height="{h}" fill="none" stroke="{self.border}" stroke-width="{a.pt(.5)}"/>')
            else:
                i=key['index'];fill=key['color'];stroke=color(gp_value(self.legend_gp,'col',i,self.border));sw=a.pt(float(gp_value(self.legend_gp,'lwd',i,1)))
                if self.type in ('points','lines') and self.graphics is None:f.write(f'<rect x="{xx}" y="{yy}" width="{w}" height="{h}" fill="{self.background}"/>')
                if self.graphics is not None:
                    fun=self.graphics[i] if isinstance(self.graphics,(list,tuple)) else self.graphics;fun(DrawingContext(f,xx,yy,w,h))
                elif self.type=='grid':f.write(f'<rect x="{xx}" y="{yy}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
                elif self.type=='points':
                    marker=gp_value({'pch':self.pch},'pch',i,16);draw_marker(f,xx+w/2,yy+h/2,a.mm(self.size)/2,marker,col=gp_value(self.legend_gp,'col',i,None if fill=='none' else fill),fill=None if fill=='none' else fill,linewidth=sw)
                elif self.type=='lines':f.write(f'<line x1="{xx}" x2="{xx+w}" y1="{yy+h/2}" y2="{yy+h/2}" stroke="{stroke if stroke!="none" else fill}" stroke-width="{sw}"/>')
                else:f.write(f'<line x1="{xx+w/2}" x2="{xx+w/2}" y1="{yy}" y2="{yy+h}" stroke="{stroke if stroke!="none" else "black"}" stroke-width="{sw}"/><rect x="{xx}" y="{yy+h/4}" width="{w}" height="{h/2}" fill="{fill}" stroke="{stroke if stroke!="none" else "black"}" stroke-width="{sw}"/>')
        for x0,y0,x1,y1 in l['lines']:f.write(f'<line x1="{x+x0}" y1="{y+y0}" x2="{x+x1}" y2="{y+y1}" stroke="{self.tick_color}" stroke-width="{l['tick_stroke_width']}"/>')
        for mark in l['ticks']:f.write(f'<rect x="{x+mark["x"]}" y="{y+mark["y"]}" width="{mark["w"]}" height="{mark["h"]}" fill="{self.tick_color}"/>')
        for node in l['nodes']:
            n={**node,'x':node['x']+x,'y':node['y']+y};_text(f,**{k:n[k] for k in ('x','y','text','size','anchor','bold','rotation','color','italic')})

    def measure(self,*,dpi=300,unit='mm',font_family=None):return PackedLegends(self).measure(dpi=dpi,unit=unit,font_family=font_family,padding_mm=0)
    def save(self,path,fmt=None,dpi=300):return PackedLegends(self).save(path,fmt,dpi)
    def _repr_svg_(self):return PackedLegends(self)._repr_svg_()


class PackedLegends:
    def __init__(self,*legends,direction='vertical',gap_mm=None,gap=None,row_gap=None,column_gap=None,max_width=None,max_height=None,list=None):
        legends=tuple(legends)+(tuple(list) if list is not None else ())
        if not legends or not all(isinstance(lg,Legend) for lg in legends):raise ValueError('provide at least one Legend')
        if direction not in ('vertical','horizontal'):raise ValueError('invalid legend packing direction')
        if gap is not None and gap_mm is not None:raise ValueError('provide gap or gap_mm, not both')
        self.legends=legends;self.direction=direction
        self.gap_mm=_positive(4 if gap is None and gap_mm is None else gap if gap is not None else gap_mm,'gap',True)
        self.row_gap=_positive(self.gap_mm if row_gap is None else row_gap,'row_gap',True)
        self.column_gap=_positive(self.gap_mm if column_gap is None else column_gap,'column_gap',True)
        self.max_width=None if max_width is None else _positive(max_width,'max_width')
        self.max_height=None if max_height is None else _positive(max_height,'max_height')

    def _appearance(self,dpi,font_family=None):
        _positive(dpi,'dpi');families=set().union(*(lg._families() for lg in self.legends))
        family=resolved_font_family(font_family or (next(iter(families)) if families else 'DejaVu Sans'))
        if families-{family}:raise ValueError('all legends in a scene must share one font_family')
        return Appearance(dpi,font_family=family)

    def _layout(self,a,padding_mm=2):
        _positive(padding_mm,'padding_mm',True)
        pad=a.mm(padding_mm);maxw=float('inf') if self.max_width is None else a.mm(self.max_width)-2*pad
        maxh=float('inf') if self.max_height is None else a.mm(self.max_height)-2*pad
        if min(maxw,maxh)<=0:raise ValueError('legend bounds are too small for padding')
        items=[];x=y=0.;line=0.;right=bottom=0.
        for original in self.legends:
            lg=original;l=lg._layout(a)
            if (l['height']>maxh or l['width']>maxw) and lg.col_fun is None and lg.nrow is None and lg.ncol==1:
                lg,l=lg._fit_rows(a,maxw,maxh,self.direction)
            if l['width']>maxw+1e-7 or l['height']>maxh+1e-7:raise ValueError('a legend cannot fit the requested size bounds; increase bounds or reduce fonts/grid sizes')
            if self.direction=='vertical':
                if y and y+l['height']>maxh:y=0.;x+=line+a.mm(self.column_gap);line=0.
                items.append((lg,x+pad,y+pad,l));right=max(right,x+l['width']);bottom=max(bottom,y+l['height'])
                y+=l['height']+a.mm(self.row_gap);line=max(line,l['width'])
            else:
                if x and x+l['width']>maxw:x=0.;y+=line+a.mm(self.row_gap);line=0.
                items.append((lg,x+pad,y+pad,l));right=max(right,x+l['width']);bottom=max(bottom,y+l['height'])
                x+=l['width']+a.mm(self.column_gap);line=max(line,l['height'])
        if right>maxw+1e-7 or bottom>maxh+1e-7:raise ValueError('packed legends do not fit the requested bounds; increase max_width/max_height')
        return dict(width=right+2*pad,height=bottom+2*pad,items=items)

    def _draw(self,f,x,y,a,l):
        for lg,dx,dy,layout in l['items']:lg._draw(f,x+dx,y+dy,a,layout)

    def measure(self,*,dpi=300,unit='mm',font_family=None,padding_mm=2):
        a=self._appearance(dpi,font_family);l=self._layout(a,padding_mm)
        factor=1 if unit=='px' else 25.4/dpi if unit=='mm' else 72/dpi if unit=='pt' else None
        if factor is None:raise ValueError('unit must be mm, pt or px')
        return l['width']*factor,l['height']*factor

    def _scene(self,dpi=300):
        from .pdf_renderer import PdfSink
        a=self._appearance(dpi);l=self._layout(a)
        w,h=math.ceil(l['width']),math.ceil(l['height'])
        if w*h>20_000_000 or max(w,h)>10000:raise ValueError('legend canvas exceeds pixel budget; lower DPI, wrap or reduce sizes')
        sink=PdfSink();self._draw(sink,0,0,a,l);return sink,w,h,a

    def save(self,path,fmt=None,dpi=300):
        from .api import _save_ops
        sink,w,h,a=self._scene(dpi);return _save_ops(sink,w,h,dpi,a.font_family,path,fmt)

    def _repr_svg_(self):
        from .api import _ops_svg
        sink,w,h,a=self._scene();return _ops_svg(sink,w,h,a.dpi,a.font_family)


def packLegend(*legends,**kwargs):return PackedLegends(*legends,**kwargs)


def color_mapping_legend(object,at=None,labels=None,title=None,show_na=False,na_label='NA',color_bar='continuous',**kwargs):
    if color_bar not in ('continuous','discrete'):raise ValueError('color_bar must be continuous or discrete')
    categorical=getattr(object,'is_categorical',False)
    if categorical or color_bar=='discrete':
        from .legend_ticks import nice_ticks,tick_labels
        levels=(list(object.levels) if categorical else list(nice_ticks(object.breaks[0],object.breaks[-1]))) if at is None else list(at)
        if not categorical:
            values=np.asarray(levels,float)
            if values.ndim!=1 or not len(values) or not np.isfinite(values).all() or np.any(values<object.breaks[0]) or np.any(values>object.breaks[-1]):raise ValueError('discrete legend breaks must be finite and within the color scale range')
        colors=object(levels,bytes=True)
        labels=list((levels if categorical else tick_labels(levels,kwargs.get('label_format'))) if labels is None else labels);colors=[to_hex(c/255) for c in colors]
        if show_na:labels.append(na_label);colors.append(to_hex(object.na_color/255))
        return Legend(labels=labels,colors=colors,title=object.name if title is None else title,**kwargs)
    return Legend(col_fun=object,at=at,labels=labels,title=getattr(object,'name','') if title is None else title,na_col=to_hex(object.na_color/255) if show_na else None,na_label=na_label,**kwargs)


def map_to_colors(object,values,*,bytes=False,hex=False):
    mapped=object(values,bytes=bytes)
    if not hex:return mapped
    rgb=object(values,bytes=False);return np.array([to_hex(c) for c in rgb.reshape(-1,3)]).reshape(rgb.shape[:-1])


def legend_size(object,*,unit='mm',dpi=300):
    return object.measure(unit=unit,dpi=dpi,padding_mm=0) if isinstance(object,PackedLegends) else object.measure(unit=unit,dpi=dpi)


def legend_body_size(object,*,unit='mm',dpi=300):
    a=PackedLegends(object)._appearance(dpi);l=object._layout(a)
    factor=1 if unit=='px' else 25.4/dpi if unit=='mm' else 72/dpi if unit=='pt' else None
    if factor is None:raise ValueError('unit must be mm, pt or px')
    return l['body_width']*factor,l['body_height']*factor


__all__=['Legend','PackedLegends','packLegend','color_mapping_legend','map_to_colors','legend_size','legend_body_size']


def heatmap_legend_scenes(p,entries,body_width,body_height):
    """Resolve automatic legends without changing values, levels or color domains."""
    from .style import ColorMapping
    opt=p._visual_options;a=p._appearance
    side=opt.get('heatmap_legend_side','right');ann_side=opt.get('annotation_legend_side') or side
    if side not in ('left','right','top','bottom') or ann_side not in ('left','right','top','bottom'):raise ValueError('legend side must be left, right, top or bottom')
    merge=opt.get('merge_legends',False)
    if not isinstance(merge,(bool,np.bool_)):raise TypeError('merge_legends must be boolean')
    if merge:ann_side=side
    grouped={};objects=[];ranks={}
    def append(kind,lg,where,source=None):
        objects.append((kind,lg,where))
        ranks[id(lg)]=0 if getattr(source,'side',None)=='top' else 1 if kind in ('heatmap','size','marker','cell_status') else 2
    if p.show_heatmap_legend:
        options=copy.deepcopy(opt.get('heatmap_legend_param') or {})
        if not isinstance(options,dict):raise TypeError('heatmap_legend_param must be a mapping')
        if {'colors','col_fun'}&set(options):raise ValueError('automatic legend colors follow the heatmap; use labels/at to select levels')
        horizontal=side in ('top','bottom')
        options.setdefault('title',p.heatmap_name);options.setdefault('direction','horizontal' if horizontal else 'vertical')
        if getattr(p,'_category_colors',None) is not None:
            colors={p._category_labels[k]:p._category_colors[k] for k in p._category_labels}
            levels=getattr(p,'_category_legend_levels',list(colors))
            mapping=ColorMapping(colors={k:colors[k] for k in levels},name=p.heatmap_name,na_col=opt.get('na_col','#BEBEBE'))
            options.setdefault('labels_gp',{'fontsize':p.legend_fontsize*72/p.dpi})
            options.setdefault('title_gp',{'fontsize':p.legend_fontsize*72/p.dpi,'fontface':'bold'})
            lg=color_mapping_legend(mapping,**options)
        else:
            lo,hi=float(p.vmin),float(p.vmax)
            if hi<=lo:hi=lo+1e-6
            rgb=p._generate_lut().reshape(-1,3)[:,::-1]
            mapping=ColorMapping(np.linspace(lo,hi,len(rgb)),[to_hex(c/255) for c in rgb],space='sRGB',name=p.heatmap_name,na_col=opt.get('na_col','#BEBEBE'))
            zoom=float(p.z_score_size) if p.z_score_size is not None and p.z_score_size>0 else 1
            size=p.scoring_fontsize*zoom*72/p.dpi
            options.setdefault('labels_gp',{'fontsize':size});options.setdefault('title_gp',{'fontsize':size,'fontface':'bold'})
            options.setdefault('legend_height',21.1*zoom);options.setdefault('grid_width',4*zoom)
            # Legend resolves automatic breaks/formatting on the common path.
            # Explicit labels, precision and highlights retain their priority.
            lg=color_mapping_legend(mapping,**options)
        append('heatmap',lg,side)
        mask = getattr(p, '_cell_mask', None)
        if mask is not None:
            font_pt = p.legend_fontsize * 72 / p.dpi
            labels = [mask.missing_label] if mask.only_missing else [mask.missing_label, 'Masked']
            append('cell_status', Legend(title='Cell status', labels=labels,
                colors=mask.colors(p)[:len(labels)], labels_gp={'fontsize': font_pt},
                title_gp={'fontsize': font_pt, 'fontface': 'bold'}), side)
    global_parameters=opt.get('annotation_legend_param') or {}
    if not isinstance(global_parameters,dict):raise TypeError('annotation_legend_param must map annotation names to legend settings')
    category_title=None;category_labels=[];category_colors=[];category_source=None
    def annotation(title,labels=None,colors=None,mapping=None,source=None):
        options={**getattr(source,'_annotation_legend_param',{}),**global_parameters.get(str(title),{})}
        options.setdefault('title',str(title));options.setdefault('direction','horizontal' if ann_side in ('top','bottom') else 'vertical')
        options.setdefault('labels_gp',{'fontsize':p.legend_fontsize*72/p.dpi})
        options.setdefault('title_gp',{'fontsize':p.legend_fontsize*72/p.dpi,'fontface':'bold'})
        if mapping is not None:lg=color_mapping_legend(mapping,**options)
        else:
            at=options.pop('at',None)
            if at is not None:
                lookup=dict(zip(labels,colors))
                if any(v not in lookup for v in at):raise ValueError('unknown annotation legend level')
                labels=list(at);colors=[lookup[v] for v in labels]
            options.setdefault('labels',labels);lg=Legend(colors=colors,**options)
        append('annotation',lg,ann_side,source)
    for entry in entries:
        kind,title,value=entry[:3];source=entry[3] if len(entry)>3 else None
        if kind in ('title','continuous'):
            if category_title is not None:annotation(category_title,category_labels,category_colors,source=category_source)
            category_title=None;category_labels=[];category_colors=[]
            if kind=='continuous':annotation(title,mapping=value,source=source)
            else:category_title=title;category_source=source
        else:category_labels.append(title);category_colors.append(value)
    if category_title is not None:annotation(category_title,category_labels,category_colors,source=category_source)
    for lg in getattr(p,'_extra_native_legends',lambda:[])():append('size',lg,side)
    marker_legend = getattr(p, '_dot_marker_legend', lambda: None)()
    if marker_legend is not None:
        append('marker', marker_legend, side)
    for parameter,kind,where in [('heatmap_legend_list','heatmap',side),('annotation_legend_list','annotation',ann_side)]:
        extra=opt.get(parameter)
        if extra is None:continue
        if isinstance(extra,PackedLegends):extra=extra.legends
        if not isinstance(extra,(list,tuple)) or any(not isinstance(lg,Legend) for lg in extra):raise TypeError(parameter+' must contain Legend objects')
        for lg in extra:append(kind,copy.deepcopy(lg),where)
    # Merged legends follow the visible top-track -> matrix -> lower-track
    # sequence, rather than making annotation legends depend on export order.
    objects.sort(key=lambda item:ranks[id(item[1])])
    for kind,lg,where in objects:grouped.setdefault(where,[]).append(lg)
    scenes=[]
    for where,legends in grouped.items():
        horizontal=where in ('top','bottom')
        maxw=opt.get('legend_max_width_mm');maxh=opt.get('legend_max_height_mm')
        if horizontal and maxw is None:maxw=max(60,body_width/p.dpi*25.4)
        if not horizontal and maxh is None:maxh=max(60,body_height/p.dpi*25.4)
        packed=PackedLegends(*legends,direction='horizontal' if horizontal else 'vertical',max_width=maxw,max_height=maxh)
        layout=packed._layout(a,padding_mm=0)
        scenes.append(dict(side=where,packed=packed,layout=layout,box=(0.,0.,layout['width'],layout['height'])))
    return scenes,objects


def _object_legend_size(object,kind,unit):
    object._compute_layout();a=object._appearance
    if unit not in ('mm','pt','px'):raise ValueError('unit must be mm, pt or px')
    ids={id(lg) for k,lg,side in object._last_layout.get('legend_objects',[]) if k==kind}
    boxes=[]
    for scene in object._last_layout.get('legend_scenes',[]):
        for original,(_,x,y,l) in zip(scene['packed'].legends,scene['layout']['items']):
            if id(original) in ids:boxes.append([x,y,x+l['width'],y+l['height']])
    box=_union(boxes);width,height=box[2]-box[0],box[3]-box[1]
    factor=25.4/a.dpi if unit=='mm' else 72/a.dpi if unit=='pt' else 1
    return {f'width_{unit}':width*factor,f'height_{unit}':height*factor}


def heatmap_legend_size(object,*,unit='mm'):return _object_legend_size(object,'heatmap',unit)


def annotation_legend_size(object,*,unit='mm'):return _object_legend_size(object,'annotation',unit)


def draw_heatmap_legend(object,output_path=None,*,dpi=None,**kwargs):
    object._compute_layout();legends=[lg for kind,lg,side in object._last_layout.get('legend_objects',[]) if kind=='heatmap']
    if not legends:return None
    scene=PackedLegends(*legends,**kwargs)
    if output_path is not None:scene.save(output_path,dpi=object.dpi if dpi is None else dpi)
    return scene


__all__+=['heatmap_legend_size','annotation_legend_size','draw_heatmap_legend']
