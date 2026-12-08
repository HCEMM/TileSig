"""Explicit compatibility conveniences on the existing native Heatmap engine.

This is a partial Python translation, not an R runtime or second plot backend.
Unspecified options retain our project's numerical defaults.
"""
import numpy as np
import pandas as pd
from .api import Heatmap, HeatmapAnnotation, rowAnnotation


def pheatmap(mat, *, color=None, scale=None, cluster_rows=None, cluster_cols=None,
             clustering_method=None, clustering_distance_rows=None,
             clustering_distance_cols=None, annotation_row=None, annotation_col=None,
             annotation_colors=None, legend=None, show_rownames=None, show_colnames=None,
             main=None, labels_row=None, labels_col=None, cutree_rows=None,
             cutree_cols=None, display_numbers=False, number_format='%.2f',
             number_color='#555555',fontsize_number=None,max_number_labels=10000,
             fontsize=None,fontsize_row=None,fontsize_col=None,fontfamily=None,
             angle_col=None,legend_breaks=None,legend_labels=None,border_color=None,
             treeheight_row=None,treeheight_col=None,annotation_legend=None,
             annotation_names_row=None,annotation_names_col=None,gaps_row=None,gaps_col=None,
             breaks=None,cellwidth=None,cellheight=None,kmeans_k=None,
             clustering_callback=None,annotation=None,drop_levels=None,
             fontface=None,fontface_row=None,fontface_col=None,
             fontfamily_row=None,fontfamily_col=None,
             filename=None,run_draw=False,**kwargs):
    """Return a native Heatmap with selected pheatmap-style argument names.

    ``scale=None`` inherits existing Python z-score defaults/configuration.
    Explicit ``'none'`` disables z-score; ``'row'`` uses the original native
    row transform. ``'column'`` explicitly applies sample-ddof1 column scaling
    (constant columns become zero), then disables any second row z-score.
    It is not identical to R for every sparse/NaN/float32 reduction edge case.

    Common colors, clustering flags/distances/methods, annotations, names,
    labels and cutree counts are mapped. Other native Heatmap kwargs remain
    usable. Unsupported R-only arguments raise; nothing is silently ignored.
    An explicit True clustering flag requests a full tree unless a split,
    k-means or order is supplied. Explicit clustering and gap controls use
    standard axis ordering unless ``ordering`` is set by the caller.
    Save the returned object explicitly with ``.save(path)``.
    """
    from .compatibility_extra import (break_mapping,aggregate_kmeans,cell_sizes,
        annotation_levels,prepare_callback,apply_callback)
    if not isinstance(run_draw,(bool,np.bool_)):raise TypeError('run_draw must be boolean')
    if annotation is not None:
        if annotation_col is not None:raise TypeError('annotation and annotation_col both supplied')
        annotation_col=annotation
    annotation_row=annotation_levels(annotation_row,drop_levels)
    annotation_col=annotation_levels(annotation_col,drop_levels)
    membership=None;aggregated_centers=None
    if kmeans_k is not None:
        if kwargs.get('mask') is not None:
            raise ValueError('mask requires the original cells; it cannot be combined with kmeans_k')
        mat,membership=aggregate_kmeans(mat,kmeans_k,kwargs,annotation_row,display_numbers)
        aggregated_centers=mat.copy(deep=True)
    if breaks is not None:color=break_mapping(breaks,color,kwargs)
    if scale not in (None,'none','row','column'):

        raise ValueError("scale must be None, 'none', 'row' or 'column'")
    if scale is not None and 'z_score' in kwargs:
        raise TypeError('scale and z_score both supplied; choose one normalization control')
    if color is not None:
        if 'col' in kwargs or 'cmap' in kwargs:raise TypeError('color and col/cmap both supplied')
        kwargs['col']=color
    mappings=[('cluster_rows','row_cluster',cluster_rows),('cluster_cols','col_cluster',cluster_cols),
              ('clustering_distance_rows','row_distance',clustering_distance_rows),
              ('clustering_distance_cols','col_distance',clustering_distance_cols),
              ('clustering_method','cluster_method',clustering_method),
              ('legend','show_heatmap_legend',legend),('show_rownames','show_rownames',show_rownames),
              ('show_colnames','show_colnames',show_colnames),('main','column_title',main),
              ('labels_row','row_labels',labels_row),('labels_col','column_labels',labels_col),
              ('cutree_rows','row_split',cutree_rows),('cutree_cols','col_split',cutree_cols)]
    for old,new,value in mappings:
        if value is None:continue
        if new in kwargs:raise TypeError(f'{old} and {new} both supplied')
        if old in ('cluster_rows','cluster_cols') and not isinstance(value,(bool,np.bool_)):
            native='row_linkage_input' if old=='cluster_rows' else 'col_linkage_input'
            if native in kwargs:raise TypeError(f'{old} and {native} both supplied')
        # Preserve Heatmap's validated linkage-array handling for these aliases,
        # rather than sending an array to a native Boolean cluster flag.
        target={'cluster_rows':'cluster_rows','cluster_cols':'cluster_columns'}.get(old,new)
        if target in kwargs:raise TypeError(f'{old} and {target} both supplied')
        kwargs[target]=value
    if any(value is not None for value in (cluster_rows, cluster_cols, cutree_rows, cutree_cols, gaps_row, gaps_col)):
        kwargs.setdefault('ordering', None)
    config = kwargs.get('config')
    for flag, split, competing in (
        (cluster_rows, 'row_split', ('row_split', 'split', 'row_km', 'km', 'row_order')),
        (cluster_cols, 'col_split', ('col_split', 'column_split', 'column_km', 'column_order')),
    ):
        if (isinstance(flag, (bool, np.bool_)) and flag and not set(competing).intersection(kwargs)
                and getattr(config, split, None) is None):
            kwargs[split] = 1
    if scale=='column':
        frame=mat.copy() if isinstance(mat,pd.DataFrame) else pd.DataFrame(mat)
        frame=frame.apply(pd.to_numeric,errors='raise')
        sigma=frame.std(axis=0,ddof=1).replace(0,1)
        mat=(frame-frame.mean(axis=0))/sigma
        kwargs['z_score']=False
    elif scale is not None:kwargs['z_score']=scale=='row'
    if fontfamily is not None:
        if 'font_family' in kwargs:raise TypeError('fontfamily and font_family both supplied')
        kwargs['font_family']=fontfamily
    for axis,family in [('row',fontfamily_row),('column',fontfamily_col)]:
        if family is None:continue
        key=axis+'_names_gp';gp=dict(kwargs.get(key) or {})
        if 'fontfamily' in gp:raise TypeError('fontfamily and names gp fontfamily both supplied')
        gp['fontfamily']=family;kwargs[key]=gp
    for axis,size in [('row',fontsize_row if fontsize_row is not None else fontsize),('column',fontsize_col if fontsize_col is not None else fontsize)]:
        if size is None:continue
        key=axis+'_names_gp';gp=dict(kwargs.get(key) or {})
        if 'fontsize' in gp:raise TypeError('font size and names gp fontsize both supplied')
        gp['fontsize']=size;kwargs[key]=gp
    if angle_col is not None:
        angles={'0':0,'45':45,'90':90,'270':90,'315':-45};key=str(angle_col)
        if key not in angles:raise ValueError('angle_col must be0,45,90,270 or315')
        if 'column_names_rot' in kwargs:raise TypeError('angle_col and column_names_rot both supplied')
        kwargs['column_names_rot']=angles[key]
        if angles[key]==0:kwargs.setdefault('column_names_centered',True)
    if legend_breaks is not None or legend_labels is not None:
        gp=dict(kwargs.get('heatmap_legend_param') or {})
        for key,value in [('at',legend_breaks),('labels',legend_labels)]:
            if value is not None:
                if key in gp:raise TypeError('legend settings both supplied: '+key)
                gp[key]=value
        kwargs['heatmap_legend_param']=gp
    if border_color is not None:
        if 'rect_gp' in kwargs:raise TypeError('border_color and rect_gp both supplied')
        kwargs['rect_gp']={'col':None if border_color is False or border_color=='none' else border_color}
    for value,key in [(treeheight_row,'row_dend_width_mm'),(treeheight_col,'column_dend_height_mm')]:
        if value is not None:
            if key in kwargs:raise TypeError('tree size both supplied')
            if not np.isscalar(value) or not np.isfinite(value) or value<0:raise ValueError('treeheight must be nonnegative finite points')
            kwargs[key]=float(value)*25.4/72
    frame=mat if isinstance(mat,pd.DataFrame) else pd.DataFrame(mat)
    cell_sizes(frame,cellwidth,cellheight,kwargs)
    for axis,face in [('row',fontface_row if fontface_row is not None else fontface),('column',fontface_col if fontface_col is not None else fontface)]:
        if face is not None:
            key=axis+'_names_gp';gp=dict(kwargs.get(key) or {})
            if 'fontface' in gp:raise TypeError('fontface and name gp both supplied')
            gp['fontface']=face;kwargs[key]=gp
    for axis,cuts,names in [('row',gaps_row,frame.index),('col',gaps_col,frame.columns)]:
        if cuts is None:continue
        flag=kwargs.get(axis+'_cluster',kwargs.get('cluster_rows' if axis=='row' else 'cluster_columns',getattr(kwargs.get('config'),axis+'_cluster',None)))
        if not isinstance(flag,(bool,np.bool_)) or bool(flag):raise ValueError('gaps require explicit clustering=False on that axis')
        if axis+'_split' in kwargs or ('column_split' if axis=='col' else 'row_split') in kwargs:raise TypeError('gaps and split controls both supplied')
        values=np.asarray(cuts)
        if values.ndim!=1 or values.dtype.kind not in 'iu' or np.any(values<=0) or np.any(values>=len(names)) or np.any(np.diff(values)<=0):raise ValueError('gaps must be sorted unique interior integer boundaries')
        groups=np.searchsorted(values,np.arange(len(names)),side='right').astype(str)
        kwargs[axis+'_split']=pd.Series(groups,index=names)
        kwargs.setdefault(('row' if axis=='row' else 'column')+'_title','')
    from collections.abc import Mapping
    if annotation_legend is not None:
        if isinstance(annotation_legend,Mapping):legend_values=list(annotation_legend.values())
        elif isinstance(annotation_legend,(bool,np.bool_)):legend_values=[annotation_legend]
        elif isinstance(annotation_legend,(list,tuple,np.ndarray)) and np.ndim(annotation_legend)==1:legend_values=list(annotation_legend)
        else:raise TypeError('annotation_legend must be boolean, vector or mapping')
        if any(not isinstance(v,(bool,np.bool_)) for v in legend_values):raise TypeError('annotation_legend values must be boolean')
    if isinstance(annotation_legend,Mapping):
        known=set()
        for value in (annotation_row,annotation_col):
            if value is not None:known.update(pd.DataFrame(value).columns.map(str))
        if set(annotation_legend)-known:raise ValueError('unknown annotation_legend tracks')
    colors={} if annotation_colors is None else annotation_colors
    for value,slot,factory,names_flag in [(annotation_col,'top_annotation',HeatmapAnnotation,annotation_names_col),
                               (annotation_row,'left_annotation',rowAnnotation,annotation_names_row)]:
        if value is None:continue
        if slot in kwargs:raise TypeError(f'{slot} and pheatmap annotation both supplied')
        extra={}
        if annotation_legend is not None:
            extra['show_legend']=({k:v for k,v in annotation_legend.items() if k in pd.DataFrame(value).columns.map(str)}
                if isinstance(annotation_legend,Mapping) else annotation_legend)
        if names_flag is not None:extra['show_annotation_name']=names_flag
        kwargs[slot]=factory(df=value,col=colors,**extra)
    labels=None
    if not isinstance(display_numbers,(bool,np.bool_)) or bool(display_numbers):
        from .cell_labels import CellLabels
        cfg=kwargs.get('config')
        if not isinstance(display_numbers,(bool,np.bool_)) and any(kwargs.get(axis+'_compression',getattr(cfg,axis+'_compression',1))!=1 for axis in ('row','col')):raise ValueError('custom cell labels do not support mean compression')
        labels=CellLabels(frame,True if isinstance(display_numbers,(bool,np.bool_)) else display_numbers,
            number_format,number_color,fontsize_number if fontsize_number is not None else .8*(fontsize if fontsize is not None else 10),
            previous=kwargs.get('layer_fun'),maximum=max_number_labels)
        kwargs['layer_fun']=labels
    prepare_callback(kwargs,clustering_callback)
    result=Heatmap(mat,**kwargs)
    result=apply_callback(result,mat,kwargs,clustering_callback)
    if membership is not None:
        result.kmeans_membership=membership.copy()
        result.kmeans_centers=aggregated_centers
    if labels is not None:result._cell_labels=labels
    if drop_levels is not None and not bool(drop_levels):
        for track in result.all_annotations:track._include_unused_levels=True
    if filename is not None:result.save(filename)
    elif run_draw:result._render_svg()
    return result


__all__=['pheatmap']
