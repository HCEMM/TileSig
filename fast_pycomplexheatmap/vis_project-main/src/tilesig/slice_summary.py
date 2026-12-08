"""Slice-level summary annotation for a one-column or one-row heatmap."""
import numpy as np
from .slice_geometry import gap_total
import pandas as pd

from .annotation import AnnotationBase


class SliceSummaryAnnotation(AnnotationBase):
    """Category proportions or numeric Tukey boxes across orthogonal slices.

    This complements the retained per-item SummaryAnnotation. It reads the
    finalized owning heatmap and requires a single column (column annotation)
    or single row (row annotation). Values and cluster assignments are unchanged.
    """
    n_tracks=1
    _draws_own_border=True
    _default_height_mm=20
    def __init__(self,*,which='column',side=None,bar_width=.8,box_width=.6,
                 axis=True,axis_param=None,border=True,ylim=None,outline=True,
                 height=None,fontsize=None,label=None,gp=None,box_color='#cccccc'):
        if which not in ('column','row'):raise ValueError('which must be column or row')
        side=side or ('left' if which=='row' else 'top')
        if side not in ('top','bottom','left','right'):raise ValueError('invalid summary side')
        if (side in ('left','right'))!=(which=='row'):raise ValueError('side conflicts with which')
        if not 0<bar_width<=1 or not 0<box_width<=1:raise ValueError('bar/box width must lie in (0,1]')
        from .axes import axis_parameters
        axis_parameters(axis_param,which)
        super().__init__(df=None,side=side,height=height,fontsize=fontsize,label=label)
        self.bar_width=bar_width;self.box_width=box_width;self.axis=bool(axis)
        self.axis_param=dict(axis_param or {});self.border=bool(border);self.ylim=ylim
        self.outline=bool(outline);self.gp=gp;self.box_color=box_color
        self._show_legend=False

    def summary_data(self,p):
        p._compute_clustering()
        row=self.side in ('left','right')
        values=np.asarray(p._matrix_sorted).T if row else np.asarray(p._matrix_sorted)
        if values.shape[1]!=1:raise ValueError('slice summary requires a single row or single column heatmap')
        breaks=p.col_breaks if row else p.row_breaks
        bounds=p._get_bounds(len(values),breaks)
        groups=[values[start:end,0] for start,end in bounds]
        labels=[f'Slice {i+1}' for i in range(len(groups))]
        if getattr(p,'_category_colors',None) is not None:
            if self.ylim is not None:raise ValueError('categorical slice summary has fixed proportions in [0,1]; ylim is unsupported')
            codes=list(p._category_labels)
            counts=np.asarray([[np.sum(group==code) for code in codes] for group in groups],dtype=float)
            totals=counts.sum(axis=1,keepdims=True)
            proportions=np.divide(counts,totals,out=np.zeros_like(counts),where=totals>0)
            return pd.DataFrame(proportions,index=labels,columns=[p._category_labels[code] for code in codes])
        return pd.Series([group[np.isfinite(group)] for group in groups],index=labels,dtype=object)

    def _resolved(self,p):
        data=self.summary_data(p)
        options=dict(side=self.side,height=self.height,fontsize=self.fontsize,label=self.label,
                     axis=self.axis,axis_param=self.axis_param,border=self.border)
        if isinstance(data,pd.DataFrame):
            from .barplot import StackedBarAnnotation
            colors={p._category_labels[code]:p._category_colors[code] for code in p._category_labels}
            if self.gp:raise ValueError('categorical slice summary uses the heatmap colors; gp is for numeric summaries')
            obj=StackedBarAnnotation(data,colors=colors,bar_width=self.bar_width,ylim=(0,1),**options)
        else:
            from .annotations_extra import DistributionBoxplotAnnotation
            obj=DistributionBoxplotAnnotation(data,width_frac=self.box_width,show_outliers=self.outline,
                                             ylim=self.ylim,gp=self.gp,box_color=self.box_color,**options)
        obj._default_height_mm=self._default_height_mm
        if hasattr(self,'_fixed_height_mm'):obj._fixed_height_mm=self._fixed_height_mm
        for key in ('_show_annotation_name','_annotation_name_gp','_annotation_name_rot','_annotation_name_offset'):
            if hasattr(self,key):setattr(obj,key,getattr(self,key))
        return obj,len(data)

    def axis_padding(self,p):
        if not self.axis:return {}
        obj,_=self._resolved(p)
        return obj.axis_padding(p)

    def draw(self,f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer):
        obj,count=self._resolved(renderer)
        span=sum((end-start)*pixel_size for start,end in bounds)+gap_total(gap_pixels,max(0,len(bounds)-1))
        obj.draw(f,start_x,start_y,span/count,[(0,count)],0,direction,renderer)
