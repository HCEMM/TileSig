"""Composable UpSet count bars with explicit physical dimensions."""
import numpy as np
from .sets import CombinationMatrix,comb_size,set_size
from .barplot import StackedBarAnnotation
from .api import HeatmapAnnotation


def _annotation(m,side,gp,size_mm,show_annotation_name,annotation_name_gp,
                annotation_name_offset,annotation_name_rot,annotation_name_side,axis_param,kwargs):
    if not isinstance(m,CombinationMatrix):raise TypeError('m must be a CombinationMatrix')
    combination=m.set_on_rows if side=='top' else not m.set_on_rows
    values=comb_size(m) if combination else set_size(m)
    label=('Union size' if m.mode=='union' else 'Intersection size') if combination else 'Set size'
    if size_mm is None:size_mm=30 if combination else 20
    if not np.isfinite(size_mm) or size_mm<=0:raise ValueError('bar size in millimeters must be positive and finite')
    options=dict(kwargs);options.setdefault('border',False);options.setdefault('bar_width',.6)
    label=options.pop('label',label)
    if gp is not None and not isinstance(gp.get('fill'),(str,type(None))):
        from .specialized_support import color_by_ids
        options['item_colors']=color_by_ids(gp['fill'],values.index)
        gp={k:v for k,v in gp.items() if k!='fill'}
    if gp is None and options.get('colors') is None:gp={'fill':'black'}
    bar=StackedBarAnnotation(values.rename(label),side=side,label=label,gp=gp,axis_param=axis_param,**options)
    bar._default_height_mm=float(size_mm)
    # R row-bar scales use Cartesian left-to-right coordinates before the
    # explicit reverse option. Keep the original general bar contract intact.
    bar._cartesian_scale=True
    return HeatmapAnnotation(which='column' if side=='top' else 'row',side=side,
                              show_legend=False,show_annotation_name=show_annotation_name,
                              annotation_name_gp=annotation_name_gp,
                              annotation_name_offset=annotation_name_offset,
                              annotation_name_side=annotation_name_side,
                              annotation_name_rot=annotation_name_rot,**{label:bar})


def upset_top_annotation(m,gp=None,*,height_mm=None,show_annotation_name=True,
                         annotation_name_gp=None,annotation_name_offset=1,
                         annotation_name_rot=None,annotation_name_side=None,axis_param=None,**kwargs):
    return _annotation(m,'top',gp,height_mm,show_annotation_name,annotation_name_gp,
                       annotation_name_offset,annotation_name_rot,annotation_name_side,axis_param,kwargs)


def upset_right_annotation(m,gp=None,*,width_mm=None,show_annotation_name=True,
                           annotation_name_gp=None,annotation_name_offset=1,
                           annotation_name_rot=None,annotation_name_side=None,axis_param=None,**kwargs):
    return _annotation(m,'right',gp,width_mm,show_annotation_name,annotation_name_gp,
                       annotation_name_offset,annotation_name_rot,annotation_name_side,axis_param,kwargs)


def upset_left_annotation(m,gp=None,*,width_mm=None,show_annotation_name=True,
                          annotation_name_gp=None,annotation_name_offset=1,
                          annotation_name_rot=None,annotation_name_side=None,axis_param=None,**kwargs):
    axis_param={'direction':'reverse',**(axis_param or {})}
    return _annotation(m,'left',gp,width_mm,show_annotation_name,annotation_name_gp,
                       annotation_name_offset,annotation_name_rot,annotation_name_side,axis_param,kwargs)


__all__=['upset_top_annotation','upset_right_annotation','upset_left_annotation']
