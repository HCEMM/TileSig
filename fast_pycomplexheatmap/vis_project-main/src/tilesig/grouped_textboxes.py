"""Identity-bound row text boxes with native wrapping and group connectors."""
from collections.abc import Mapping
import copy
import warnings
import numpy as np
import pandas as pd

from .annotations_extra import _Track
from .text_boxes import TextBox
from .graphics import validate_gp, gp_value, color
from .text_layout import smartAlign2


class GroupedTextboxAnnotation(_Track):
    """Row-group text, connected to contiguous displayed runs.

    ``align_to`` is an item group vector/Series, or a mapping from group labels
    to zero-based row indices (requires ``n``). Text is a mapping keyed by group;
    values may be strings, text vectors or DataFrames with a first text column
    and col/fontsize/fontface/fontfamily columns. Disjoint displayed runs each
    receive a box; connections never bridge heatmap slice gaps. ``anno_link``
    repels boxes within each slice, ``anno_block`` keeps their group centers.
    """
    def __init__(self,align_to,text,*,n=None,which='row',side='right',by='anno_link',
                 background_gp=None,gp=None,max_width=40,word_wrap=False,
                 link_width=5,gap=1,max_groups=500,overflow='warn',height=None,fontsize=None,label=None,
                 **textbox_options):
        if which!='row' or side not in ('left','right'):raise ValueError('grouped textboxes support row annotations on left/right only')
        if overflow not in ('warn','error'):raise ValueError('overflow must be warn or error')
        self.overflow=overflow
        if by not in ('anno_link','anno_block'):raise ValueError('by must be anno_link or anno_block')
        if not isinstance(text,Mapping):raise ValueError('text must map group labels to text')
        if not np.isfinite([link_width,gap]).all() or min(link_width,gap)<0:raise ValueError('link_width/gap must be nonnegative finite millimeters')
        if not isinstance(max_groups,int) or max_groups<=0:raise ValueError('max_groups must be a positive integer')
        if isinstance(align_to,Mapping):
            if n is None or not isinstance(n,int) or n<0:raise ValueError('index groups require a nonnegative integer n')
            vector=np.full(n,None,dtype=object)
            for group,indices in align_to.items():
                raw=np.asarray(indices)
                if raw.ndim!=1 or raw.dtype.kind not in 'iu' or np.any(raw<0) or np.any(raw>=n):raise ValueError('group indices must be zero-based integers below n')
                if len(set(raw.tolist()))!=len(raw) or any(vector[i] is not None for i in raw):raise ValueError('group indices must not overlap')
                vector[raw]=str(group)
            groups=list(vector)
        else:groups=align_to
        super().__init__(groups,which=which,side=side,height=height,fontsize=fontsize,label=label)
        self.df.iloc[:,0]=self.df.iloc[:,0].map(lambda v:None if v is None or pd.isna(v) else str(v))
        self.text={str(k):v for k,v in text.items()}
        if len(self.text)!=len(text):raise ValueError('group labels must remain unique when converted to strings')
        if not set(self.text).intersection(self.df.iloc[:,0].dropna()):raise ValueError('text keys must overlap align_to groups')
        if len(self.text)>max_groups:raise ValueError('too many text groups; increase max_groups explicitly or summarize labels')
        self.by=by;self.link_width=float(link_width);self.gap=float(gap);self.max_groups=max_groups
        self.background_gp=validate_gp(background_gp if background_gp is not None else {'fill':'#DDDDDD','col':'#AAAAAA','lwd':1},{'fill','col','lwd'})
        self.boxes={};self._explicit_families={};gp=dict(gp or {})
        if fontsize is not None:gp.setdefault('fontsize',fontsize)
        for key,words in self.text.items():
            segment_gp=dict(gp)
            if isinstance(words,pd.DataFrame):
                if not words.shape[1]:raise ValueError('text DataFrames require a first text column')
                for name in ('col','fontsize','fontface','fontfamily'):
                    if name in words.columns:segment_gp[name]=words[name].to_numpy(copy=True)
                words=words.iloc[:,0].tolist()
            self._explicit_families[key]='fontfamily' in segment_gp
            self.boxes[key]=TextBox(words,gp=segment_gp,background_gp=self.background_gp,
                                    max_width=max_width,word_wrap=word_wrap,**textbox_options)
        self._show_legend=False

    def _resolved_boxes(self,a):
        boxes={}
        for key,box in self.boxes.items():
            if self._explicit_families[key] and box.font_family!=a.font_family:
                raise ValueError('grouped textbox fontfamily must match the heatmap font_family')
            resolved=copy.copy(box);resolved.font_family=a.font_family
            resolved.gp={**box.gp,'fontfamily':a.font_family};boxes[key]=resolved
        return boxes

    def _preferred_thickness(self,p):
        return max((box.measure(dpi=p._appearance.dpi,unit='px')[0] for box in self._resolved_boxes(p._appearance).values()),default=0)+p._appearance.mm(self.link_width)

    def draw(self,f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer):
        from .style import Appearance
        self._drawing_appearance=getattr(renderer,'_appearance',Appearance(getattr(renderer,'dpi',96)))
        self._drawing_boxes=self._resolved_boxes(self._drawing_appearance)
        try:return super().draw(f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer)
        finally:
            del self._drawing_appearance
            del self._drawing_boxes

    def _render(self,f,values,panels,positions,cross,height,pixel,direction,font):
        a=self._drawing_appearance;boxes=self._drawing_boxes
        for panel in panels:
            runs=[];current=None
            for i in panel.indices:
                key=values[i]
                if key not in boxes:current=None;continue
                if current is not None and current[0]==key:current[2]=i+1
                else:
                    if len(runs)>=self.max_groups:raise ValueError('too many displayed text runs; summarize labels or increase max_groups')
                    current=[key,i,i+1];runs.append(current)
            if len(runs)>self.max_groups:raise ValueError('too many displayed text runs; summarize labels or increase max_groups')
            if not runs:continue
            heights=np.array([boxes[key].measure(dpi=a.dpi,unit='px')[1] for key,_,_ in runs])
            centers=np.array([(positions[start]+positions[end-1])/2 for _,start,end in runs])
            sizes=heights+a.mm(self.gap)
            if np.any(heights>panel.height):raise ValueError('a grouped textbox is taller than its heatmap slice; increase aspect_ratio or reduce text/font sizes')
            if sizes.sum()>panel.height and self.overflow=='error':raise ValueError('grouped textboxes overcrowd available slice height; increase heatmap height or reduce text/font sizes')
            if sizes.sum()>panel.height:warnings.warn('grouped textboxes exceed available slice height; increase heatmap height or reduce text/font sizes',UserWarning,stacklevel=2)
            if self.by=='anno_link':
                aligned=smartAlign2(centers-sizes/2,centers+sizes/2,range=[panel.y,panel.y+panel.height])
                centers=(aligned['start'].to_numpy()+aligned['end'].to_numpy())/2
            elif any(boxheight>(end-start)*pixel for (_,start,end),boxheight in zip(runs,heights)):
                warnings.warn('grouped textbox exceeds its group height; boxes remain bounded to the slice but may overlap neighboring boxes',UserWarning,stacklevel=2)
            centers=np.clip(centers,panel.y+heights/2,panel.y+panel.height-heights/2)
            for (key,start,end),center,boxheight in zip(runs,centers,heights):
                box=boxes[key];width,_=box.measure(dpi=a.dpi,unit='px')
                if width+a.mm(self.link_width)>height+1:
                    raise ValueError('grouped textbox height (track width) is too small for its measured text and link_width')
                # Text always reads left-to-right, even on the left flank.
                x=cross+a.mm(self.link_width) if direction=='right' else cross-a.mm(self.link_width)-width
                y=center-boxheight/2
                edge=x if direction=='right' else x+width
                y0=positions[start]-pixel/2;y1=positions[end-1]+pixel/2
                if self.by=='anno_block':
                    # Keep a group background spanning its actual rows.
                    top,bottom=y0,y1
                else:top,bottom=y,y+boxheight
                pts=f'{cross},{y0} {edge},{top} {edge},{bottom} {cross},{y1}'
                fill=color(gp_value(self.background_gp,'fill',0));stroke=color(gp_value(self.background_gp,'col',0))
                lwd=a.pt(float(gp_value(self.background_gp,'lwd',0,1)))
                f.write(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{lwd}"/>')
                box.draw(f,x,y,dpi=a.dpi)


__all__=['GroupedTextboxAnnotation']
