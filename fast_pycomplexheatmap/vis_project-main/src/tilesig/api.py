"""Python composition API using the existing numerical engine and fast sinks.

R-style constructor names are mapped explicitly. R graphical-parameter/unit
objects are not accepted as Python objects; unsupported keywords raise errors.
"""
import copy
import io
from pathlib import Path
from dataclasses import fields
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb

from .renderer import ClusterMapPlotter, _generate_distinct_colors
from .annotation import AnnotationBase, SimpleAnnotation, ColorAnnotation, ExpressionAnnotation, BoxplotAnnotation
from .config import HeatmapConfig
from .style import ColorMapping, Appearance


class _DefaultAnnotationNA(str):
    """Keep the visible grey default while detecting an explicit NA override."""

_DEFAULT_ANNOTATION_NA = _DefaultAnnotationNA('grey')


class HeatmapAnnotation(list):
    """Collection of simple tracks and custom annotation objects."""
    def __init__(self,df=None,col=None,which='column',side=None,na_col=_DEFAULT_ANNOTATION_NA,show_legend=True,show_annotation_name=True,border=False,annotation_name_gp=None,annotation_name_rot=None,annotation_name_offset=1,annotation_legend_param=None,simple_anno_size=None,annotation_height=None,annotation_width=None,gap=None,annotation_label=None,annotation_name_side=None,height=None,width=None,gp=None,annotation_name_align=False,discrete_palette=None,**tracks):
        super().__init__()
        from .graphics import validate_gp,gp_value
        reserved=set(tracks)&{'name','simple_anno_size_adjust'}
        if reserved:raise TypeError('unsupported HeatmapAnnotation options: '+', '.join(sorted(reserved))+'; data tracks with reserved names can be supplied through df')
        name_gp=validate_gp(annotation_name_gp,{'col','fontsize','fontface','fontfamily'})
        if 'fontfamily' in name_gp:
            family=name_gp['fontfamily'];families=[family] if isinstance(family,str) else list(family) if isinstance(family,(list,tuple,np.ndarray)) else [family]
            if not families or any(not isinstance(v,str) or not v.strip() for v in families):raise ValueError('annotation_name_gp fontfamily must contain nonempty family names')
        if not np.isfinite(annotation_name_offset) or annotation_name_offset<0:raise ValueError('annotation_name_offset must be finite and nonnegative mm')
        side=side or ('left' if which=='row' else 'top')
        self.which=which
        if which not in ('row','column'):raise ValueError('which must be row or column')
        if side not in ('top','bottom','left','right') or (side in ('left','right'))!=(which=='row'):raise ValueError('annotation side conflicts with which')
        if df is not None:
            df=pd.DataFrame(df)
            for c in df:
                if pd.api.types.is_numeric_dtype(df[c]):
                    obj=ColorAnnotation(df=df[[c]],color_mappings={c:(col or {}).get(c)},side=side,label=str(c),border=False)
                else:obj=SimpleAnnotation(df=df[[c]],colors=(col or {}).get(c,{}),cmap=discrete_palette,side=side,label=str(c),border=False)
                self.append(obj)
        for name,value in tracks.items():
            if isinstance(value,AnnotationBase):
                obj=copy.copy(value);obj.side=side
                if obj.label is None:
                    obj.label=name
                    if isinstance(obj,SimpleAnnotation) and obj.df is not None and obj.df.shape[1]==1:
                        column=obj.df.columns[0];obj.df=obj.df.rename(columns={column:name})
                        if hasattr(obj,'color_mappings'):obj.color_mappings={name:obj.color_mappings[column]}
            else:
                series=value if isinstance(value,pd.Series) else pd.Series(value)
                if pd.api.types.is_numeric_dtype(series):
                    obj=ColorAnnotation(df=series.to_frame(name),color_mappings={name:(col or {}).get(name)},side=side,label=name)
                else:obj=SimpleAnnotation(df=series.to_frame(name),colors=(col or {}).get(name,{}),cmap=discrete_palette,side=side,label=name)
                obj._positional=not isinstance(value,pd.Series)
            self.append(obj)
        from collections.abc import Mapping
        if annotation_legend_param is not None:
            if not isinstance(annotation_legend_param,Mapping) or any(not isinstance(v,Mapping) for v in annotation_legend_param.values()):raise TypeError('annotation_legend_param must map track names to parameter mappings')
            unknown=set(annotation_legend_param)-{str(o.label) for o in self}
            if unknown:raise ValueError('unknown annotation legend tracks: '+', '.join(sorted(unknown)))
        from .annotation_layout import _values
        names=[str(obj.label) for obj in self]
        missing=object()
        if show_legend is None:raise TypeError('show_legend must be boolean, vector or mapping')
        if border is None:raise TypeError('border must be boolean, vector or mapping')
        legends=_values(show_legend,names,'show_legend',missing)
        borders=_values(border,names,'border',missing)
        for label,values in [('show_legend',legends),('border',borders)]:
            for value in values:
                if value is not missing and not isinstance(value,(bool,np.bool_)):
                    raise TypeError(label+' values must be boolean')
        explicit_na=na_col is not _DEFAULT_ANNOTATION_NA
        na_rgb=np.asarray(to_rgb(na_col))*255
        override_border=not isinstance(border,(bool,np.bool_)) or bool(border)
        for i,obj in enumerate(self):
            obj._annotation_legend_param=copy.deepcopy((annotation_legend_param or {}).get(str(obj.label),{}))
            obj._annotation_name_gp={key:gp_value(name_gp,key,i) for key in name_gp}
            if annotation_name_rot is not None:
                rotation=float(gp_value({'rot':annotation_name_rot},'rot',i))
                if not np.isfinite(rotation):raise ValueError('annotation_name_rot must be finite')
                obj._annotation_name_rot=rotation
            obj._annotation_name_offset=float(annotation_name_offset)
            obj._show_legend=bool(getattr(obj,'_show_legend',True) and (True if legends[i] is missing else legends[i]))
            if not isinstance(show_legend,(bool,np.bool_)) and legends[i] is not missing:obj._show_legend=bool(legends[i])
            if override_border and borders[i] is not missing:
                if not hasattr(obj,'border') and borders[i]:raise ValueError('border requires a track with native border support')
                obj.border=bool(borders[i])
            obj._show_annotation_name=show_annotation_name
            if explicit_na or not hasattr(obj,'na_col'):obj.na_col=str(na_col)
            if explicit_na and hasattr(obj,'color_mappings'):
                obj.color_mappings=copy.deepcopy(obj.color_mappings)
                for mapping in obj.color_mappings.values():mapping.na_color=na_rgb.copy()
        from .annotation_layout import configure
        configure(self,simple_anno_size=simple_anno_size,annotation_height=annotation_height,
                  annotation_width=annotation_width,gap=gap,annotation_label=annotation_label,
                  annotation_name_side=annotation_name_side,show_annotation_name=show_annotation_name,
                  height=height,width=width,gp=gp,annotation_name_align=annotation_name_align)

    def __add__(self,other):
        if isinstance(other,(ClusterMapPlotter,HeatmapAnnotation,HeatmapList)):return HeatmapList(self,other)
        return super().__add__(other)
    def __or__(self,other):return HeatmapList(self,other,direction='vertical')
    def _as_plot(self,names=None,dpi=300,length_mm=180):
        frames=[h.df for h in self if h.df is not None]
        if not self:raise ValueError('annotation collection is empty')
        if names is None:
            if not frames:raise ValueError('standalone annotations need indexed or positional data')
            names=frames[0].index.map(str)
        names=pd.Index(names).map(str)
        tracks=[]
        row=self.which=='row'
        for source in self:
            obj=copy.copy(source)
            if obj.df is not None:
                obj.df=obj.df.copy()
                if getattr(obj,'_positional',False):
                    if len(obj.df)!=len(names):raise ValueError('annotation length does not match shared axis')
                    obj._bind_item_ids(names);obj._positional=False
                else:
                    obj.df.index=obj.df.index.map(str)
                    if set(obj.df.index)!=set(names):raise ValueError('annotation identifiers must match shared axis')
            tracks.append(obj)
        frame=pd.DataFrame(np.zeros((len(names),1) if row else (1,len(names))),index=names if row else ['_'],columns=['_'] if row else names)
        p=Heatmap(frame,annotations=tracks,dpi=dpi,z_score=False,row_cluster=False,col_cluster=False,show_rownames=False,show_colnames=False,show_heatmap_legend=False)
        p._annotation_only=True
        extent=p._appearance.mm(length_mm)
        p._shared_body=(1.,extent) if row else (extent,1.)
        return p
    def save(self,path,fmt=None,dpi=300,length_mm=180):
        return self._as_plot(dpi=dpi,length_mm=length_mm).save(path,fmt)
    def _repr_svg_(self):return self._as_plot()._render_svg()[0]


def rowAnnotation(df=None,col=None,**kwargs):
    return HeatmapAnnotation(df,col,which='row',**kwargs)


def columnAnnotation(df=None,col=None,**kwargs):
    return HeatmapAnnotation(df,col,which='column',**kwargs)


def _order(order,names):
    if order is None:return np.arange(len(names))
    values=np.asarray(order)
    if values.dtype.kind in 'iu':ids=values.astype(int)
    else:
        lookup={str(n):i for i,n in enumerate(names)}
        try:ids=np.array([lookup[str(v)] for v in values])
        except KeyError as e:raise ValueError(f'unknown order identifier: {e.args[0]}') from e
    if len(ids)!=len(names) or set(ids)!=set(range(len(names))):raise ValueError('order must be a permutation of every axis identifier/index')
    return ids


class Heatmap(ClusterMapPlotter):
    """R-named convenience interface for annotated matrices.

    ``row_order``/``column_order`` accept zero-based permutations or identifiers.
    ``ordering='auto'`` uses angles in a shared two-component SVD projection
    for unsplit numeric matrices and diagonal ordering when either axis has
    a split. Explicit axis orders, tree and block-order controls, and
    algorithm bindings take precedence over automatic ordering.
    Use ``ordering='diagonal'`` to infer groups for an unsplit numeric matrix
    or ``ordering=None`` to use standard ordering.

    With ``ordering=None`` and neither splits nor an explicit order, both axes
    follow the input. To retain supplied splits and keep the input order
    within each group, also set ``cluster_rows=False`` and
    ``cluster_columns=False``.

    To order split blocks by descending mean, use ``ordering=None`` and
    ``cluster_order='avg_desc'`` with the default ``cluster_dendrogram=True``.
    A full hierarchy can be requested with ``row_split=1`` or
    ``column_split=1`` on a clustered axis. Select its method with
    ``clustering_method_rows`` or ``clustering_method_columns``, such as
    ``'complete'`` or ``'average'``. To use a separately calculated order,
    pass the complete permutations as ``row_order`` and ``column_order``.

    Native split heatmaps default to ``split_dendrogram='groups'``: one leaf
    per displayed block, centered on that block, without per-item branches.
    The display-only tree uses Euclidean distances of prepared block means
    and complete linkage constrained to adjacent blocks, preserving the
    selected heatmap order. Categorical cell matrices use category frequencies
    instead of numeric-code means. Equal profiles use topological spacing;
    terminal stems reserve at most one canvas pixel (at most 10% of tree depth)
    for visibility. These are display-only adjustments, not distance-axis
    measurements. Scientific item trees and values are unchanged.
    ``split_dendrogram='full'`` requests item branches at the selected order.
    A compatible source tree is rotated without changing its topology; otherwise
    preserve mode builds a separate, order-constrained display hierarchy.
    ``show_parent_dend_line=True`` also selects the original full-tree display.
    ``row_dend_width`` and ``column_dend_height`` are millimeters (default 6);
    zero or ``show_row_dend=False`` / ``show_column_dend=False`` hides that tree.
    ``cluster_dendrogram=False`` hides the split tree in groups mode.

    ``within_block_order`` selects ``auto``, ``svd``, ``hierarchical`` or
    ``input`` within each displayed split; ``row_within_block_order`` and
    ``column_within_block_order`` override one axis. Public automatic numeric
    split ordering defaults to local SVD; ``input`` keeps source order inside
    blocks. Each row slice uses all columns and each column slice uses all rows,
    before compression and raster reduction. Explicit source orders and supplied
    scientific trees take priority. Legacy ``ordering=None`` is unchanged unless
    a within-block mode is explicitly selected.

    On an unsplit axis ``auto_dendrogram_max_items=100`` shows an item tree for
    2 through 100 cleaned source items, independently for rows and columns,
    before numeric compression; above the limit no automatic item tree is built.
    Splits keep group trees at all sizes. Set the limit to 0 to disable automatic
    item trees. ``row_dendrogram`` / ``column_dendrogram`` accept ``auto``,
    ``none``, ``groups`` or ``items`` and override the default on one axis.
    The explicit items override remains subject to identity and memory limits.
    ``item_dendrogram_order='auto'`` preserves the selected order for automatic
    drawing-only trees and uses scientific tree order for an explicit hierarchy.
    ``tree`` and ``preserve`` select that contract explicitly; per-axis aliases
    are ``row_item_dendrogram_order`` / ``column_item_dendrogram_order``.

    For native numeric heatmaps, ``col=None`` uses the ``garnet`` palette by
    default. Pass a built-in name such as ``col='kingfisher'`` or append
    ``_r`` to reverse its color scale. ``heatmap_palettes()`` lists the built-in
    names and their five colors. Preset anchors are equally spaced between
    ``vmin`` and ``vmax`` and interpolate in CIELAB by default. ``col`` also
    accepts a Matplotlib colormap name, color list, explicit ColorMapping or
    categorical color dictionary.
    Pass ``mask`` to distinguish hidden cells and original missing values in the native display.
    For native numeric cells, an explicit ``na_col`` can colour missing inputs
    with no separate mask when matrix compression and raster aggregation are off.
    Set ``scale`` for explicit numeric axis scaling and ``cell_labels`` for native cell text.
    ``use_raster=None`` selects a raster body when the longer axis exceeds 2000 and
    the shorter exceeds 10. Explicit booleans override this choice.
    ``raster_resize_mat=None`` selects area-weighted means when shrinking eligible
    numeric raster displays with at least 1,000,000 cells. Pass ``'area'`` to select
    this method explicitly, ``True`` for disjoint block means, or ``False`` for
    centre sampling.
    Use ``render_backend='cpu_tiled'`` to reduce preparation copies for eligible
    native raster displays, including the canvas returned by ``to_matplotlib``.
    Existing ClusterMapPlotter remains a supported independent entry point.
    """
    def __init__(self, matrix=None, col=None, name=None, top_annotation=None, bottom_annotation=None,
                 left_annotation=None, right_annotation=None, row_order=None, column_order=None,
                 slice_fun=None, *, ordering='auto', mask=None, mask_col='#F3D8A1', scale=None, cell_labels=None,
                 number_format='%.2f', number_color='#555555', fontsize_number=8,
                 max_number_labels=10000, raster_resize_mat=None, **kwargs):
        if ordering is not None and (not isinstance(ordering, str) or ordering not in ('auto', 'diagonal')):
            raise ValueError("ordering must be 'auto', 'diagonal', or None")
        default_ordering = ordering == 'auto'
        self._explicit_axis_orders={'row':row_order is not None,'col':column_order is not None}
        if ordering is not None and (row_order is not None or column_order is not None):
            if not default_ordering:
                raise ValueError("diagonal ordering conflicts with row_order or column_order")
        if slice_fun is not None and not callable(slice_fun):raise TypeError('slice_fun must be callable(context) or None')
        if slice_fun is not None and kwargs.get('style',getattr(kwargs.get('config'),'style','complexheatmap'))!='complexheatmap':
            raise ValueError('slice_fun requires the native complexheatmap style')
        for alias, value, native in (('matrix', matrix, 'df'), ('col', col, 'cmap'),
                                     ('name', name, 'heatmap_name')):
            if value is not None and native in kwargs:
                raise TypeError(f'{alias} and {native} both supplied')
        if matrix is None:matrix=kwargs.pop('df',None)
        if matrix is None:raise ValueError('matrix is required')
        # Resolve the palette before deciding whether values represent numeric
        # observations or categorical states. All public entry points share
        # the same explicit > config > context priority as the renderer.
        from .options import resolve_options
        palette_options = {}
        if kwargs.get('config') is not None:
            palette_options['cmap'] = getattr(kwargs['config'], 'cmap', None)
        if 'cmap' in kwargs:
            palette_options['cmap'] = kwargs['cmap']
        if col is not None:
            palette_options['cmap'] = col
        col = resolve_options(palette_options).get('cmap')
        self.scale = scale
        if scale is not None:
            from .matrix_scaling import SCALES
            if not isinstance(scale, str) or scale not in SCALES:
                raise ValueError(f'scale must be None or one of {", ".join(SCALES)}')
            if 'z_score' in kwargs:
                raise TypeError('scale and z_score both supplied; choose one normalization control')
            kwargs['z_score'] = False
        self._explicit_color_space=kwargs.pop('color_space',None)
        if self._explicit_color_space is not None:
            self._explicit_color_space=str(self._explicit_color_space).upper()
            if self._explicit_color_space not in ('LAB','RGB','SRGB'):raise ValueError('color_space must be LAB, RGB or sRGB')
            if isinstance(col,(ColorMapping,dict)):raise ValueError('color_space requires a continuous palette; ColorMapping controls its own interpolation')
        self._post_fun=kwargs.pop('post_fun',None)
        if self._post_fun is not None and not callable(self._post_fun):raise TypeError('post_fun must be callable(heatmap, sink, layout)')
        if self._post_fun is not None and kwargs.get('style',getattr(kwargs.get('config'),'style','complexheatmap'))!='complexheatmap':raise ValueError('post_fun requires the native complexheatmap style')
        frame=matrix.copy() if isinstance(matrix,pd.DataFrame) else pd.DataFrame(matrix)
        if any(len(set(axis.map(str)))!=len(axis) for axis in (frame.index,frame.columns)):
            raise ValueError('heatmap axis identifiers must be unique after string conversion')
        if cell_labels is not None and (not isinstance(cell_labels, (bool, np.bool_)) or cell_labels):
            from .cell_labels import CellLabels
            labels = True if isinstance(cell_labels, (bool, np.bool_)) else cell_labels
            if isinstance(kwargs.get('layer_fun'), CellLabels):
                raise TypeError('cell_labels and an existing cell label layer were both supplied')
            self._cell_labels = CellLabels(
                frame, labels, number_format, number_color, fontsize_number,
                previous=kwargs.get('layer_fun'), maximum=max_number_labels, format_custom=True,
            )
            kwargs['layer_fun'] = self._cell_labels
        if mask is not None:
            if getattr(self, '_dot_heatmap', False):
                raise ValueError('mask requires matrix-cell rendering; DotHeatmap uses size zero for absent marks')
            from .cell_mask import CellMask
            self._cell_mask = CellMask.from_input(frame, mask, mask_col)
        from .r_cluster_controls import extract
        self._r_controls=extract(kwargs,frame)
        original_index=frame.index.copy();original_columns=frame.columns.copy()
        self._name_gp_input_ids={'row':original_index.map(str),'column':original_columns.map(str)}
        self._explicit_splits=set()
        for key,names in [('row_labels',original_index),('column_labels',original_columns)]:
            labels=kwargs.get(key)
            if labels is not None and not isinstance(labels,dict):
                if len(labels)!=len(names):raise ValueError(f'{key} length must match the input axis')
                kwargs[key]=dict(zip(names.map(str),labels))
        for key,axis in [('cluster_rows','row'),('cluster_columns','col')]:
            value=kwargs.get(key)
            if value is not None and not isinstance(value,(bool,np.bool_)):
                linkage_key = axis + '_linkage_input'
                if linkage_key in kwargs:
                    raise TypeError(f'{key} and {linkage_key} both supplied')
                kwargs[linkage_key] = value
                kwargs[key]=True
                if axis=='row' or 'column_split' not in kwargs:
                    kwargs.setdefault(axis+'_split',1)
        aliases={'cluster_rows':'row_cluster','cluster_columns':'col_cluster','show_row_names':'show_rownames','show_column_names':'show_colnames','show_row_dend':'row_dendro','show_column_dend':'col_dendro','column_split':'col_split','use_raster':'rasterized','row_dend_width':'row_dend_width_mm','column_dend_height':'column_dend_height_mm','clustering_distance_rows':'row_distance','clustering_distance_columns':'col_distance','clustering_method_rows':'row_cluster_method','clustering_method_columns':'col_cluster_method'}
        for old,new in aliases.items():
            if old in kwargs:
                if new in kwargs:raise TypeError(f'{old} and {new} both supplied')
                kwargs[new]=kwargs.pop(old)
        for old,new in [('row_names_max_width','row_names_max_width_mm'),('column_names_max_height','column_names_max_height_mm'),
                        ('width','width_mm'),('height','height_mm'),('row_gap','row_gap_mm'),('gap','row_gap_mm'),('column_gap','column_gap_mm'),('border','body_border'),('border_gp','body_border_gp')]:
            if old in kwargs:
                if new in kwargs:raise TypeError(f'{old} and {new} both supplied')
                kwargs[new]=kwargs.pop(old)
        from .r_layout_controls import extract as extract_total_dimensions
        from .r_raster import extract as extract_raster_controls
        extract_total_dimensions(self,kwargs)
        extract_raster_controls(self, kwargs, raster_resize_mat)
        self._show_parent_dend_line=kwargs.pop('show_parent_dend_line',None)
        if self._show_parent_dend_line is not None:
            if not isinstance(self._show_parent_dend_line,(bool,np.bool_)):
                raise TypeError('show_parent_dend_line must be boolean')
            self._show_parent_dend_line=bool(self._show_parent_dend_line)
            if kwargs.get('style',getattr(kwargs.get('config'),'style','complexheatmap'))!='complexheatmap':
                raise ValueError('show_parent_dend_line requires native complexheatmap style')
        allowed={f.name for f in fields(HeatmapConfig)}|{'config','df_filter','annotations','row_cluster_map','col_cluster_map','cell_fun','layer_fun'}
        unknown=set(kwargs)-allowed
        if unknown:raise TypeError('unsupported Heatmap options: '+', '.join(sorted(unknown)))
        self._input_row_order=_order(row_order,frame.index)
        self._input_col_order=_order(column_order,frame.columns)
        self._hard_order_ids={
            'row':tuple(original_index[self._input_row_order].map(str)) if row_order is not None else None,
            'col':tuple(original_columns[self._input_col_order].map(str)) if column_order is not None else None}
        if row_order is not None and kwargs.get('row_linkage_input') is None:kwargs['row_cluster']=False
        if column_order is not None and kwargs.get('col_linkage_input') is None:kwargs['col_cluster']=False
        self._input_applied_to_frame=False
        category_colors=None
        numeric_categories=all(pd.api.types.is_numeric_dtype(frame[c]) for c in frame.columns)
        categorical = (not numeric_categories or isinstance(col, dict)
                       or isinstance(col, ColorMapping) and col.is_categorical)
        real_numeric = not categorical and not any(pd.api.types.is_complex_dtype(t) for t in frame.dtypes)
        if ordering is not None and not real_numeric:
            if not default_ordering:
                raise ValueError("diagonal ordering requires a real numeric matrix and continuous colour scale")
            ordering = None
        if scale not in (None, 'none') and not real_numeric:
            raise ValueError('axis scaling requires a real numeric matrix and a continuous colour scale')
        if categorical:
            if self._r_raster_reducer is not False:raise ValueError('raster_resize_mat cannot aggregate categorical codes')
            def category_key(value):
                if numeric_categories and isinstance(value,(int,float,np.integer,np.floating)) and np.isfinite(value) and float(value).is_integer():
                    return str(int(value))
                return str(value)
            values=list(dict.fromkeys(category_key(v) for v in frame.to_numpy().ravel() if pd.notna(v)))
            if isinstance(col,dict):mapping={category_key(k):v for k,v in col.items()}
            elif isinstance(col,ColorMapping):
                if not col.is_categorical:raise ValueError('categorical matrices require a categorical ColorMapping')
                mapping={category_key(k):tuple(c) for k,c in zip(col.levels,col.colors)}
            else:
                auto=_generate_distinct_colors(len(values),palette=col)
                mapping={v:tuple(x/255 for x in auto[i]) for i,v in enumerate(values)}
            missing=set(values)-set(mapping)
            if missing:raise ValueError(f'missing categorical colors: {sorted(missing)}')
            codes={v:i+1 for i,v in enumerate(values)}
            frame=frame.map(lambda v:0 if pd.isna(v) else codes[category_key(v)]).astype(float)
            # R's named grey is #BEBEBE; Python/Matplotlib grey is #808080.
            # Let the shared renderer resolve config/global/explicit priority.
            category_colors={0:'#BEBEBE',**{codes[v]:mapping[v] for v in values}}
            self._category_labels={codes[v]:v for v in values}
            self._category_legend_levels=[v for v in mapping if v in codes]
            kwargs.setdefault('z_score',False);kwargs.setdefault('row_cluster',False);kwargs.setdefault('col_cluster',False)
            kwargs.setdefault('vmin',0);kwargs.setdefault('vmax',max(1,len(values)))
            if kwargs.get('z_score') is not False:raise ValueError('categorical matrices cannot use z_score=True')
        elif col is not None:kwargs['cmap']=col
        if name is not None:kwargs['heatmap_name']=name
        annotations=list(kwargs.pop('annotations',[]) or [])
        for side,value in [('top',top_annotation),('bottom',bottom_annotation),('left',left_annotation),('right',right_annotation)]:
            if value is None:continue
            for obj in value if isinstance(value,(list,tuple)) else [value]:
                obj=copy.copy(obj);obj.side=side;annotations.append(obj)
        # Positional tracks belong to the caller's input axis, before any
        # explicit permutation. Bind identities once, then reindex by names.
        for i,obj in enumerate(annotations):
            if getattr(obj,'_positional',False) and getattr(obj,'df',None) is not None:
                obj=copy.copy(obj);obj.df=obj.df.copy()
                axis=original_index if obj.side in ('left','right') else original_columns
                if len(obj.df)!=len(axis):raise ValueError('positional annotation length does not match original heatmap axis')
                obj._bind_item_ids(axis);obj._positional=False;annotations[i]=obj
        for axis in ('row','col'):
            split=kwargs.get(axis+'_split')
            if split is not None and not np.isscalar(split):
                mapping_key = axis + '_cluster_map'
                if kwargs.get(mapping_key) is not None:
                    raise TypeError(f'{axis}_split and {mapping_key} both supplied')
                names=original_index if axis=='row' else original_columns
                groups=split.copy() if isinstance(split,(pd.Series,pd.DataFrame)) else pd.Series(split,index=names)
                if isinstance(groups,pd.DataFrame):groups=groups.astype(str).agg(' / '.join,axis=1)
                groups.index=groups.index.map(str)
                self._explicit_splits.add(axis)
                kwargs[mapping_key]=groups
                kwargs[axis+'_split']=groups.nunique()
        super().__init__(df=frame,annotations=annotations,**kwargs)
        if ordering is not None:
            orders=(self.cluster_order,self.row_cluster_order,self.col_cluster_order)
            tree_controls=any(
                self._visual_options.get(axis+'_linkage_input') is not None or
                self._r_controls.get(axis+'_reorder',False) is not False
                for axis in ('row','col')
            )
            competing_order = (any(value not in (None, 'dendrogram') for value in orders)
                               or self.reverse_columns
                               or (tree_controls and not default_ordering))
            if default_ordering:
                full_tree = (
                    (self.row_cluster and self.row_split == 1 and self.row_cluster_map is None)
                    or (self.col_cluster and self.col_split == 1 and self.col_cluster_map is None)
                )
                preserve_input = not (self.row_cluster or self.col_cluster or self._explicit_splits)
                if (competing_order or preserve_input or getattr(self, '_dot_heatmap', False)
                        or self.dendrogram_mode != 'hierarchical' or any(value is not None for value in orders)):
                    ordering = None
            elif competing_order:
                raise ValueError("diagonal ordering conflicts with a separate block order, mirror or dendrogram control")
        self.ordering = 'diagonal' if ordering is not None else None
        self._uses_default_ordering = default_ordering
        from .ordering_policy import resolve_axis_order
        for axis in ('row','col'):
            resolve_axis_order(self,axis)
        if slice_fun is not None and self.style!='complexheatmap':
            raise ValueError('slice_fun requires the resolved native complexheatmap style')
        if slice_fun is not None and (self.row_compression!=1 or self.col_compression!=1):
            raise ValueError('slice_fun requires row_compression=col_compression=1 to retain cell source identities')
        if category_colors is not None and (self.row_compression!=1 or self.col_compression!=1):
            raise ValueError('categorical heatmaps require compression=1; averaging category codes is undefined')
        if slice_fun is not None:self._visual_options['slice_fun']=slice_fun
        from .r_layout_controls import validate_resolved as validate_total_dimensions
        from .r_raster import validate_resolved as validate_raster_controls
        validate_total_dimensions(self)
        validate_raster_controls(self)
        label_layer = getattr(self, '_cell_labels', None)
        if label_layer is not None:
            if self.style != 'complexheatmap':
                raise ValueError('cell_labels requires native complexheatmap style')
            if label_layer.data is not None and (self.row_compression != 1 or self.col_compression != 1):
                raise ValueError('custom cell_labels require one-to-one cells; disable mean compression')
        if mask is not None:
            if self.style != 'complexheatmap':
                raise ValueError('mask requires native complexheatmap style')
            if self.row_compression != 1 or self.col_compression != 1 or self._r_raster_reducer is not False:
                raise ValueError('mask requires one-to-one cells; disable matrix compression and raster_resize_mat')
        elif (real_numeric and self.style == 'complexheatmap' and not getattr(self, '_dot_heatmap', False)
              and self.row_compression == self.col_compression == 1 and self._r_raster_reducer is False
              and (self.df_filter is None or self.label not in frame.columns)
              and (kwargs.get('na_col') is not None
                   or self._visual_options.get('na_col') not in (None, HeatmapConfig.na_col))):
            missing = frame.isna()
            if missing.to_numpy().any():
                from .cell_mask import CellMask
                self._cell_mask = CellMask.from_missing(missing, label='Missing')
        if self._show_parent_dend_line is not None and self.style!='complexheatmap':
            raise ValueError('show_parent_dend_line requires native complexheatmap style')
        self._category_colors=category_colors

    def _generate_lut(self):
        space=getattr(self,'_explicit_color_space',None)
        if space is None:return super()._generate_lut()
        from .palettes import _continuous_palette_colors
        palette=self.cmap
        if isinstance(palette,ColorMapping):raise ValueError('color_space conflicts with a ColorMapping; set its space directly')
        colors = _continuous_palette_colors(palette, native=self.style == 'complexheatmap')
        if colors is not None:
            palette = colors
        elif palette is None or isinstance(palette,str) and palette in ('complexheatmap','auto'):
            palette=['blue','#EEEEEE','red']
        elif isinstance(palette,str):
            import matplotlib
            palette=matplotlib.colormaps.get_cmap(palette)(np.linspace(0,1,256))[:,:3]
        return ColorMapping(np.linspace(0,1,len(palette)),palette,space=space).lut()

    def __add__(self,other):return HeatmapList(self,other)
    def __or__(self,other):return HeatmapList(self,other,direction='vertical')
    def _repr_svg_(self):return self._render_svg()[0]
    def __getitem__(self,key):
        from .object_ops import subset_heatmap
        if not isinstance(key,tuple):key=(key,slice(None))
        if len(key)!=2:raise IndexError('heatmap selection needs rows and columns')
        return subset_heatmap(self,*key)


class HeatmapList:
    """Compose heatmaps with shared row (horizontal) or column (vertical) IDs."""
    def __init__(self,*heatmaps,direction='horizontal',gap_mm=4,layout='aligned',main_heatmap=None,
                 row_title=None,column_title=None,row_title_gp=None,column_title_gp=None,padding_mm=0):
        if direction not in ('horizontal','vertical'):raise ValueError('direction must be horizontal or vertical')
        if layout not in ('aligned','independent'):raise ValueError('layout must be aligned or independent')
        self.heatmaps=[]
        for h in heatmaps:
            if isinstance(h,HeatmapList) and h.direction!=direction:raise ValueError('nested composition direction must match; draw opposite directions separately')
            self.heatmaps.extend(h.heatmaps if isinstance(h,HeatmapList) else [h])
        if not self.heatmaps or not all(isinstance(h,(ClusterMapPlotter,HeatmapAnnotation)) for h in self.heatmaps):raise TypeError('HeatmapList requires heatmaps')
        from .composition_controls import lengths,initialize
        self.direction=direction;self.gap_mm=lengths(gap_mm,len(self.heatmaps)-1,'gap_mm');self.layout=layout
        initialize(self,main_heatmap,row_title,column_title,row_title_gp,column_title_gp,padding_mm)

    def __len__(self):return len(self.heatmaps)
    def __getitem__(self,key):
        from .object_ops import get_heatmap,subset_heatmap_list
        if isinstance(key,str):return get_heatmap(self,key)
        if not isinstance(key,tuple):return subset_heatmap_list(self,heatmaps=key)
        if len(key)!=2:raise IndexError('list selection needs shared axis and components')
        return subset_heatmap_list(self,rows=key[0],heatmaps=key[1]) if self.direction=='horizontal' else subset_heatmap_list(self,heatmaps=key[0],columns=key[1])

    def _append(self,other,direction):
        from .composition_controls import appended_settings
        count=len(self.heatmaps)+(len(other) if isinstance(other,HeatmapList) else 1)
        return HeatmapList(*self.heatmaps,other,**appended_settings(self,count,direction))
    def __add__(self,other):return self._append(other,self.direction)
    def __or__(self,other):return self._append(other,'vertical')
    def _repr_svg_(self):return draw(self)

    def _scene(self,render=True,*,writer=None):
        from .appearance import compute_layout,draw_body,prepare
        from .pdf_renderer import PdfSink
        horizontal=self.direction=='horizontal'
        from .composition_controls import reference,frame_scene
        ref=reference(self)
        if ref is None:ref=self.heatmaps[0]._as_plot()
        compute_layout(ref)
        ids=list(ref.row_names if horizontal else ref.col_names)
        if len(set(ids))!=len(ids):raise ValueError('shared axis identifiers must be unique')
        self.aligned_names=ids
        views=[];layouts=[]
        heatmap_indices=[i for i,h in enumerate(self.heatmaps) if isinstance(h,ClusterMapPlotter)]
        for index,source in enumerate(self.heatmaps):
            if isinstance(source,HeatmapAnnotation):
                if (source.which=='row')!=horizontal:raise ValueError('annotation orientation conflicts with composition direction')
                input_names=np.asarray(ref.df.index if horizontal else ref.df.columns,dtype=object)
                input_order=getattr(ref,'_input_row_order' if horizontal else '_input_col_order',None)
                if input_order is not None and getattr(ref,'_input_applied_to_frame',True):
                    original_names=input_names.copy();original_names[input_order]=input_names;input_names=original_names
                source=source._as_plot(input_names,dpi=ref.dpi)
            if self.layout=='aligned' and source is not ref:
                # The reference supplies the shared tree. Size a private view
                # without calculating a tree that will immediately be discarded.
                prepare(source)
                sizing=copy.copy(source);sizing._visual_options=dict(source._visual_options)
                sizing.all_annotations=[copy.copy(h) for h in source.all_annotations]
                for side in ('top','bottom','left','right'):
                    setattr(sizing,side+'_annotations',[h for h in sizing.all_annotations if h.side==side])
                setattr(sizing,'row_dendro' if horizontal else 'col_dendro',False)
                source_layout=compute_layout(sizing)
            else:
                source_layout=compute_layout(source)
            names=list(source.row_names if horizontal else source.col_names)
            if set(names)!=set(ids) or len(names)!=len(ids):raise ValueError('heatmaps must have identical shared-axis identifiers')
            p=copy.copy(source);p._visual_options=dict(source._visual_options)
            p.all_annotations=[copy.copy(h) for h in source.all_annotations]
            for side in ('top','bottom','left','right'):setattr(p,side+'_annotations',[h for h in p.all_annotations if h.side==side])
            order=[names.index(n) for n in ids]
            if horizontal:
                p._matrix_sorted=source._matrix_sorted[order,:];p.row_names=np.asarray(ids);p.row_linkage=ref.row_linkage;p.row_breaks=list(ref.row_breaks)
                p._matrix_raw_sorted=source._matrix_raw_sorted[order,:] if source._matrix_raw_sorted.shape==source._matrix_sorted.shape else source._matrix_raw_sorted
            else:
                p._matrix_sorted=source._matrix_sorted[:,order];p.col_names=np.asarray(ids);p.col_linkage=ref.col_linkage;p.col_breaks=list(ref.col_breaks)
                p._matrix_raw_sorted=source._matrix_raw_sorted[:,order] if source._matrix_raw_sorted.shape==source._matrix_sorted.shape else source._matrix_raw_sorted
            # Reindex views from original sources using the new shared names.
            p._appearance=Appearance(ref.dpi,source._appearance.body_width_mm,source._appearance.font_family);p.dpi=ref.dpi
            # Normalize geometry before sharing an axis, including slice gaps.
            scale=ref.dpi/source.dpi
            p._visual_options['dpi']=ref.dpi
            if horizontal:
                p._shared_body=(source_layout['heatmap_w']*scale,ref._last_layout['heatmap_h'])
                p._visual_options['row_split_gap']=ref.row_gap_pixels/10
                p._visual_options['row_gap_mm']=ref._visual_options.get('row_gap_mm')
            else:
                p._shared_body=(ref._last_layout['heatmap_w'],source_layout['heatmap_h']*scale)
                p._visual_options['col_split_gap']=ref.col_gap_pixels/10
                p._visual_options['column_gap_mm']=ref._visual_options.get('column_gap_mm')
            if self.layout=='aligned':
                from .composition_layout import shared_view
                shared_view(p,ref,index,heatmap_indices,horizontal,len(self.heatmaps))
            p._r_shared_axis='height' if horizontal else 'width'
            layout=compute_layout(p);views.append(p);layouts.append(layout)
        self._reference=ref
        self._composed_views=views
        self._component_boxes={}
        gaps=[self.gap_mm]*(len(self.heatmaps)-1) if np.isscalar(self.gap_mm) else self.gap_mm
        anchor=max(l['heatmap_y' if horizontal else 'heatmap_x'] for l in layouts)
        offset=0;sink=PdfSink()
        width=height=0;placements=[]
        for index,(p,l) in enumerate(zip(views,layouts)):
            shift=anchor-l['heatmap_y' if horizontal else 'heatmap_x']
            tx,ty=(offset,shift) if horizontal else (shift,offset)
            from .decorations import components
            from .object_ops import heatmap_names
            # Numeric prefixes are always unambiguous; unique names are aliases.
            names=heatmap_names(self)
            for component,(cx,cy,cw,ch) in components(p).items():
                box=(cx+tx,cy+ty,cw,ch)
                self._component_boxes[f'{index}/{component}']=box
                if names.count(names[index])==1:self._component_boxes[f'{names[index]}/{component}']=box
            placements.append((p,l,tx,ty))
            width=max(width,tx+l['full_w']);height=max(height,ty+l['full_h'])
            # Aligned groups share the adjacent outer padding; gap_mm is the
            # clearance between measured content rather than two padded pages.
            gap=ref._appearance.mm(gaps[index]) if index<len(gaps) else 0
            offset+=(l['full_w'] if horizontal else l['full_h'])+gap-(ref._appearance.mm(4) if self.layout=='aligned' else 0)
        shared_scenes=[]
        if self.layout=='aligned':
            from .composition_layout import external_legends
            placements,width,height,shared_scenes=external_legends(self,placements,width,height,ref)
        placements,width,height,title_nodes=frame_scene(self,placements,width,height,shared_scenes,ref)
        if width*height>ref.max_canvas_pixels or max(width,height)>ref.max_canvas_dimension:raise ValueError('combined canvas exceeds pixel budget; lower each heatmap dpi/width')
        self._shared_legend_scenes=shared_scenes
        width,height=int(np.ceil(width)),int(np.ceil(height))
        self._last_layout={'full_w':width,'full_h':height}
        if render:
            def draw_scene(target):
                for p,l,tx,ty in placements:
                    target.write(f'<g transform="translate({tx},{ty})">')
                    draw_body(p,target,l)
                    target.write('</g>')
                for scene in shared_scenes:
                    sx,sy,_,_=scene['box'];scene['packed']._draw(target,sx,sy,ref._appearance,scene['layout'])
                from .titles import draw_title
                for node in title_nodes:draw_title(ref,target,node)
                from .decorations import render_decorations
                render_decorations(self,target)

            if writer is None:
                draw_scene(sink)
            else:
                writer(width,height,ref.dpi,ref._appearance.font_family,draw_scene)
        return sink,width,height,ref

    def save(self,output_path,fmt=None,**options):
        if options:
            from .composition_controls import configured
            return configured(self,options).save(output_path,fmt=fmt)
        fmt=(fmt or Path(output_path).suffix.lstrip('.') or 'svg').lower()
        if fmt in ('pdf','svg') and any(getattr(h,'rasterized',None) is False or getattr(h,'_dot_heatmap',False)
                                      for h in self.heatmaps):
            self._scene(writer=_vector_file_writer(fmt,output_path))
            return
        sink,w,h,ref=self._scene()
        _save_ops(sink,w,h,ref.dpi,ref._appearance.font_family,output_path,fmt)


def _vector_file_writer(fmt,path):
    from functools import partial
    if fmt=='svg':
        from .streaming_svg import save_vector_svg
        return partial(save_vector_svg,path)
    from .streaming_pdf import save_vector_pdf
    return partial(save_vector_pdf,path)


def _ops_svg(sink,w,h,dpi,family):
    """Serialize supported primitives through SVG for editable composed output."""
    from .pdf_renderer import _IndexedImage
    import base64,cv2
    out=io.StringIO()
    out.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w/dpi*25.4}mm" height="{h/dpi*25.4}mm" viewBox="0 0 {w} {h}" font-family="{family}">')
    def color(c):return 'none' if c is None else '#%02x%02x%02x'%tuple(np.clip(np.round(np.asarray(c)*255),0,255).astype(int))
    for op in sink._ops:
        k=op[0]
        if k=='polygon':
            _,points,fill,stroke,sw,alpha=op
            pts=' '.join(f'{x},{y}' for x,y in points)
            out.write(f'<polygon points="{pts}" fill="{color(fill)}" stroke="{color(stroke)}" stroke-width="{sw or 0}" fill-opacity="{alpha if alpha is not None else 1}"/>')
        elif k=='rect':
            _,x,y,ww,hh,fill,stroke,sw,alpha=op
            out.write(f'<rect x="{x}" y="{y}" width="{ww}" height="{hh}" fill="{color(fill)}" stroke="{color(stroke)}" stroke-width="{sw or 0}" fill-opacity="{alpha if alpha is not None else 1}"/>')
        elif k in ('line','lines'):
            if k=='line':_,x1,y1,x2,y2,stroke,sw=op;segments=[(x1,y1,x2,y2)]
            else:_,segments,stroke,sw=op
            for x1,y1,x2,y2 in segments:out.write(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color(stroke)}" stroke-width="{sw}"/>')
        elif k=='circle':
            _,x,y,r,fill,stroke,sw=op
            out.write(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color(fill)}" stroke="{color(stroke)}" stroke-width="{sw}"/>')
        elif k=='text':
            _,x,y,text,font,size,rgb,anchor,baseline,rot=op
            transform=f' transform="rotate({rot[0]},{rot[1]},{rot[2]})"' if rot else ''
            font_family=getattr(font,'family',None)
            family_attribute=(' font-family="'+escape(font_family,{'"':'&quot;'})+'"') if font_family else ''
            out.write(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor or "start"}" dominant-baseline="{baseline or "auto"}" fill="{color(rgb)}" font-weight="{"bold" if "Bold" in font else "normal"}" font-style="{"italic" if "Oblique" in font or "Italic" in font else "normal"}"{family_attribute}{transform}>{escape(text)}</text>')
        elif k=='image':
            _,x,y,ww,hh,payload=op
            if isinstance(payload,_IndexedImage):
                indices=np.frombuffer(payload.indices,np.uint8).reshape(payload.height,payload.width)
                pal=np.frombuffer(bytes.fromhex(payload.palette_hex.decode()),np.uint8).reshape(-1,3)
                _,encoded=cv2.imencode('.png',pal[indices][:,:,::-1]);payload=encoded.tobytes()
            b64=base64.b64encode(payload).decode()
            out.write(f'<image x="{x}" y="{y}" width="{ww}" height="{hh}" preserveAspectRatio="none" href="data:image/png;base64,{b64}"/>')
    out.write('</svg>');return out.getvalue()


def _save_ops(sink,w,h,dpi,family,path,fmt=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fmt=(fmt or path.suffix.lstrip('.') or 'svg').lower()
    if fmt=='svg':path.write_text(_ops_svg(sink,w,h,dpi,family),encoding='utf-8')
    elif fmt=='pdf':
        from .unicode_pdf import UnicodePdfSink
        pdf=UnicodePdfSink(w,h,dpi,family);pdf._ops=sink._ops;pdf.finalize(str(path),w,h)
    elif fmt in ('png','jpg','jpeg','tif','tiff'):
        from .png_renderer import OrderedPngSink
        raster=OrderedPngSink(w,h);raster._ops=sink._ops;raster.font_family=family;raster.dpi=dpi
        raster.finalize(str(path),w,h,fmt)
    else:raise ValueError(f'Unsupported format: {fmt}')


from .legends import Legend, PackedLegends, packLegend

def draw(obj,output_path=None,**kwargs):
    if output_path is not None:obj.save(output_path,**kwargs)
    elif isinstance(obj,HeatmapList):
        if kwargs:
            from .composition_controls import configured
            obj=configured(obj,kwargs)
        sink,w,h,p=obj._scene();return _ops_svg(sink,w,h,p.dpi,p._appearance.font_family)
    elif kwargs:raise TypeError('draw without output_path accepts composition settings only for HeatmapList')
    elif isinstance(obj,ClusterMapPlotter):return obj._render_svg()[0]
    elif isinstance(obj,HeatmapAnnotation):return obj._repr_svg_()
    elif isinstance(obj,(Legend,PackedLegends)):return obj._repr_svg_()
    return obj

def _axis_order(obj, axis):
    obj._compute_clustering()
    order = np.asarray(getattr(obj, f'_{axis}_order'))
    if getattr(obj, f'{axis}_compression') > 1:
        return order.copy()
    # The bounded source path already keeps positions in final display order.
    source = getattr(obj, '_source_rows' if axis == 'row' else '_source_columns', None)
    if source is not None:
        return source.copy()
    positions = getattr(obj, '_cleaned_source_positions', {}).get(axis)
    return positions[order] if positions is not None else order.copy()


def row_order(obj,*,name=None):
    if isinstance(obj,HeatmapList):
        from .composition_controls import query
        return query(obj,'row','order',name)
    if name is not None:raise TypeError('name selects a HeatmapList component')
    return _axis_order(obj, 'row')
def column_order(obj,*,name=None):
    if isinstance(obj,HeatmapList):
        from .composition_controls import query
        return query(obj,'column','order',name)
    if name is not None:raise TypeError('name selects a HeatmapList component')
    return _axis_order(obj, 'col')
def row_dend(obj,*,name=None):
    if isinstance(obj,HeatmapList):
        from .composition_controls import query
        return query(obj,'row','dend',name)
    if name is not None:raise TypeError('name selects a HeatmapList component')
    obj._compute_clustering();return None if obj.row_linkage is None else obj.row_linkage.copy()
def column_dend(obj,*,name=None):
    if isinstance(obj,HeatmapList):
        from .composition_controls import query
        return query(obj,'column','dend',name)
    if name is not None:raise TypeError('name selects a HeatmapList component')
    obj._compute_clustering();return None if obj.col_linkage is None else obj.col_linkage.copy()
def add_heatmap(left,right):return HeatmapList(left,right)
def anno_simple(x,col=None,*,which='column',gp=None,pch=None,pt_size=2,pt_gp=None,na_col='#BEBEBE',**kwargs):
    # New aliases are physical mm, unlike retained canvas-unit height.
    size=kwargs.pop('simple_anno_size',None)
    width=kwargs.pop('width',None)
    if width is not None and which!='row':raise ValueError('width is only for row annotations')
    if size is not None and width is not None:raise ValueError('simple_anno_size conflicts with width')
    size=width if width is not None else size
    if size is not None:
        if 'height' in kwargs:raise ValueError('physical size conflicts with canvas-unit height')
        if isinstance(size,(bool,np.bool_)) or not isinstance(size,(int,float,np.integer,np.floating)) or not np.isfinite(size) or size<=0:
            raise ValueError('simple annotation size must be positive finite mm')
    from .graphics import validate_gp,draw_marker
    allowed={'side','height','fontsize','label','border','element_border','element_border_color','element_border_width','cmap'}
    if set(kwargs)-allowed:raise TypeError('unsupported anno_simple options: '+', '.join(sorted(set(kwargs)-allowed)))
    if which not in ('row','column'):raise ValueError('which must be row or column')
    kwargs.setdefault('side','left' if which=='row' else 'top')
    if (kwargs['side'] in ('left','right'))!=(which=='row'):raise ValueError('side conflicts with which')
    style=validate_gp(gp,{'col','lwd'});point_style=validate_gp(pt_gp,{'col','fill','lwd'})
    if not np.isscalar(pt_size) or not np.isfinite(pt_size) or pt_size<=0:raise ValueError('pt_size must be positive finite mm')
    markers=None if pch is None else list(pch) if isinstance(pch,(list,tuple,np.ndarray)) else [pch]
    if markers is not None:
        if not markers:raise ValueError('pch must not be empty')
        for marker in markers:
            if marker is not None and not pd.isna(marker):draw_marker(io.StringIO(),0,0,1,marker)
    frame=x.to_frame() if isinstance(x,pd.Series) else pd.DataFrame(x)
    if all(pd.api.types.is_numeric_dtype(frame[c]) for c in frame) and not isinstance(col,dict):
        h=ColorAnnotation(df=frame,color_mappings={c:col for c in frame},**kwargs)
    else:
        if col is not None:kwargs['colors']=col
        h=SimpleAnnotation(df=frame,**kwargs)
    if hasattr(h,'color_mappings'):
        # A per-annotation NA override must not mutate the caller's mapping.
        h.color_mappings={key:ColorMapping(col_fun=mapping,na_col=na_col) for key,mapping in h.color_mappings.items()}
    if size is not None:h._fixed_height_mm=float(size);h._simple_physical_size=True
    h._simple_gp=style;h._point_gp=point_style;h._simple_pch=markers;h._simple_pt_size=float(pt_size);h.na_col=na_col
    h._graphical_ids=pd.Series(np.arange(len(frame)),index=frame.index.map(str))
    h._positional=not isinstance(x,(pd.Series,pd.DataFrame));return h
def anno_barplot(x=None,**kwargs):
    if x is not None:
        from .barplot import StackedBarAnnotation
        kwargs.setdefault('colors','#cccccc')
        return StackedBarAnnotation(x,**kwargs)
    # Preserve legacy implicit matrix-derived bars, but never swallow explicit
    # controls that only the data-driven bar implementation can honor.
    implicit={'side','height','fontsize','label','plot_color','background_color','ylim',
              'force_zero','show_border','border_color','border_width','element_border','agg','show_values'}
    unknown=set(kwargs)-implicit
    if unknown:raise TypeError('barplot controls require explicit x or are unsupported for implicit data: '+', '.join(sorted(unknown)))
    kwargs.setdefault('force_zero',True);kwargs.setdefault('show_values',False)
    h=ExpressionAnnotation(df=x,**kwargs);h._positional=x is not None and not isinstance(x,(pd.Series,pd.DataFrame));return h
def anno_boxplot(x=None,**kwargs):
    from .annotations_extra import DistributionBoxplotAnnotation
    row=kwargs.get('which')=='row' or kwargs.get('side') in ('left','right')
    # Matrix columns are distributions in a column annotation. Lists contain
    # one distribution per item; a DataFrame retains its explicit axis IDs.
    if isinstance(x,pd.DataFrame):x=x if row else x.T
    elif isinstance(x,np.ndarray) and x.ndim==2 and not row:x=x.T
    return DistributionBoxplotAnnotation(x,**kwargs)


def row_anno_barplot(x=None,**kwargs):
    kwargs.setdefault('side','left')
    return anno_barplot(x,**kwargs)

def row_anno_boxplot(x=None,**kwargs):
    kwargs.setdefault('side','left')
    return anno_boxplot(x,**kwargs)


__all__=['Heatmap','HeatmapList','HeatmapAnnotation','Legend','PackedLegends','packLegend','draw','rowAnnotation','columnAnnotation','row_order','column_order','row_dend','column_dend','add_heatmap','anno_simple','anno_barplot','anno_boxplot','row_anno_barplot','row_anno_boxplot']
