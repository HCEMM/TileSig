"""Independent axis ordering and dendrogram policies for the native renderer."""
from dataclasses import dataclass
import numpy as np


def initialize(plot, options):
    choices={
        'within_block_order':(None,'auto','svd','hierarchical','input'),
        'item_dendrogram_order':('auto','tree','preserve'),
    }
    for name, allowed in choices.items():
        value=options.get(name,None if name=='within_block_order' else 'auto')
        if value not in allowed:raise ValueError(f'{name} must be one of {allowed}')
        setattr(plot,name,value)
        for prefix in ('row','column'):
            key=prefix+'_'+name;override=options.get(key)
            if override is not None and override not in allowed:raise ValueError(f'{key} must be one of {allowed}')
            setattr(plot,key,override)
    for prefix in ('row','column'):
        key=prefix+'_dendrogram';value=options.get(key,'auto')
        if value not in ('auto','none','groups','items'):raise ValueError(f'{key} must be auto, none, groups or items')
        setattr(plot,key,value)
    limit=options.get('auto_dendrogram_max_items',100)
    if isinstance(limit,(bool,np.bool_)) or not isinstance(limit,(int,np.integer)) or not 0<=limit<=3000:
        raise ValueError('auto_dendrogram_max_items must be an integer from 0 to 3000')
    plot.auto_dendrogram_max_items=int(limit)


@dataclass(frozen=True)
class AxisOrderPolicy:
    within: str | None
    locked: bool
    item: str
    r_tree: bool = False


def resolve_axis_order(plot, axis):
    prefix='row' if axis=='row' else 'column'
    explicit=getattr(plot,'_explicit_axis_orders',{}).get(axis,False)
    science=(getattr(plot,axis+'_split')==1 and getattr(plot,axis+'_cluster_map') is None
             and getattr(plot,axis+'_cluster'))
    item=getattr(plot,prefix+'_item_dendrogram_order') or plot.item_dendrogram_order
    count=getattr(plot,'_source_axis_sizes',{}).get(axis,plot.df.shape[0 if axis=='row' else 1])
    eligible=(2<=count<=plot.auto_dendrogram_max_items or getattr(plot,prefix+'_dendrogram')=='items'
              or plot.split_dendrogram=='full')
    science=science or (item=='tree' and eligible and getattr(plot,axis+'_split') in (None,0,1)
                        and getattr(plot,axis+'_cluster_map') is None)
    supplied=plot._visual_options.get(axis+'_linkage_input') is not None
    bound=axis in getattr(plot,'_algorithm_bindings',{})
    reorder=getattr(plot,'_r_controls',{}).get(axis+'_reorder',False)
    r_tree=not isinstance(reorder,(bool,np.bool_)) or bool(reorder)
    override=getattr(plot,prefix+'_within_block_order')
    mode=override if override is not None else plot.within_block_order
    requested=mode is not None
    if mode is None and getattr(plot,'_uses_default_ordering',False):
        mode='auto'
    if r_tree and not requested:mode=None
    if mode in ('svd','hierarchical') and explicit:
        raise ValueError(f'{prefix}_within_block_order conflicts with explicit {prefix}_order')
    if mode == 'input' and explicit:
        mode = None
    if mode in ('svd','hierarchical') and not getattr(plot,axis+'_cluster'):
        raise ValueError(f'{prefix}_within_block_order conflicts with disabled {prefix} clustering')
    if mode=='auto':
        mode='input' if not getattr(plot,axis+'_cluster') else 'svd'
        if explicit or science or supplied or bound:mode=None
    if mode in ('svd','hierarchical') and hasattr(plot,'_category_labels'):
        if requested:raise ValueError('within_block_order SVD/hierarchy requires numeric cells')
        mode=None
    # A supplied scientific result is preserved by default. Explicit different
    # local order is allowed only as a preserve-order display, never tree drift.
    if item=='auto':
        item='tree' if supplied or (science and not bound) or (bound and getattr(plot,axis+'_linkage') is not None) else 'preserve'
    if requested and mode in ('svd','input') and (supplied or bound) and item=='tree':
        raise ValueError('within_block_order conflicts with a scientific tree; choose item_dendrogram_order="preserve"')
    return AxisOrderPolicy(mode,bool(explicit or science or supplied or bound or r_tree),item,r_tree)


def display_mode(plot, axis):
    prefix='row' if axis=='row' else 'column'
    mode=getattr(plot,prefix+'_dendrogram')
    if mode!='auto':return mode
    cuts=getattr(plot,axis+'_breaks')
    split=cuts is not None and len(cuts)>0
    explicit_full=plot.split_dendrogram=='full' or getattr(plot,'_show_parent_dend_line',None) is True
    if split:return 'items' if explicit_full else ('groups' if plot.cluster_dendrogram else 'none')
    if explicit_full or axis in getattr(plot,'_explicit_tree_axes',()):return 'items'
    if axis in getattr(plot,'_algorithm_bindings',{}) and getattr(plot,axis+'_linkage') is not None:return 'items'
    if getattr(plot,axis+'_compression',1)>1:return 'none'
    count=getattr(plot,'_source_axis_sizes',{}).get(axis,len(getattr(plot,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids',())))
    return 'items' if 1<count<=plot.auto_dendrogram_max_items else 'none'
