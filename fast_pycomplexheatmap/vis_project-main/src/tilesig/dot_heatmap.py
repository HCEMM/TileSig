"""Native dot/bubble heatmap: independent colour values and proportional areas."""
from collections.abc import Mapping

import numpy as np
import pandas as pd

from .api import Heatmap
from .graphics import color, draw_marker
from .slice_geometry import slice_gaps


# Native filled/outlined pch and its geometric area at radius one.
_MARKER_GEOMETRY = {
    'circle': (21, np.pi), 'square': (22, 4.), 'diamond': (23, 2.),
    'triangle': (24, 2.), 'triangle_down': (25, 2.),
}


def _validate_cell_budget(shape, maximum):
    if isinstance(maximum, (bool, np.bool_)) or not isinstance(maximum, (int, np.integer)) or maximum < 1:
        raise ValueError('max_dot_cells must be a positive integer')
    if len(shape) != 2 or min(shape) < 1:
        raise ValueError('colour values must be a nonempty matrix')
    if int(shape[0]) * int(shape[1]) > maximum:
        raise MemoryError('dot matrix exceeds max_dot_cells; aggregate/subset or explicitly raise the limit')


class DotHeatmap(Heatmap):
    """Two numeric matrices on the existing Heatmap layout and export sinks.

    Circle area is size/size_max of the maximum mark area; zero is absent.
    A DataFrame's size IDs may be permuted but must match colour IDs exactly.
    Use ``from_table`` for long-form data with category-specific marker shapes.
    With no explicit config, colour z-scoring and clustering default to False.
    Explicit config/kwargs retain the existing numerical semantics. Mean
    compression, categorical colours, legacy style are not
    dot modes. Aggregate cell data first with aggregate_groups/H5Data.
    """
    def __init__(self,color_values,size_values,*,size_max=1.,dot_max_fraction=.9,
                 dot_edge_color='black',dot_edge_width=.5,size_legend_title='Size',
                 show_size_legend=True,max_dot_cells=100_000,dot_max_size_mm=4.,**kwargs):
        for value,name,upper in ((size_max,'size_max',None),(dot_max_fraction,'dot_max_fraction',1.)):
            if not np.isscalar(value) or not np.isfinite(value) or value<=0 or upper is not None and value>upper:
                raise ValueError(name+' must be positive finite'+(' and <=1' if upper else ''))
        if not np.isscalar(dot_edge_width) or not np.isfinite(dot_edge_width) or dot_edge_width<0:
            raise ValueError('dot_edge_width must be nonnegative and finite')
        if not np.isscalar(dot_max_size_mm) or not np.isfinite(dot_max_size_mm) or dot_max_size_mm<=0:
            raise ValueError('dot_max_size_mm must be positive and finite')
        shape=getattr(color_values,'shape',None)
        if shape is None:shape=np.shape(color_values)
        _validate_cell_budget(shape,max_dot_cells)
        frame=color_values.copy() if isinstance(color_values,pd.DataFrame) else pd.DataFrame(color_values)
        if any(not pd.api.types.is_numeric_dtype(t) or pd.api.types.is_complex_dtype(t) for t in frame.dtypes):
            raise ValueError('DotHeatmap colour values must be real numeric values')
        if not np.isfinite(frame.to_numpy(dtype=float)).all():raise ValueError('DotHeatmap colour values must be finite')
        frame.index=frame.index.map(str);frame.columns=frame.columns.map(str)
        sizes=size_values.copy() if isinstance(size_values,pd.DataFrame) else pd.DataFrame(size_values,index=frame.index,columns=frame.columns)
        sizes.index=sizes.index.map(str);sizes.columns=sizes.columns.map(str)
        if (not sizes.index.is_unique or not sizes.columns.is_unique or
                set(sizes.index)!=set(frame.index) or set(sizes.columns)!=set(frame.columns)):
            raise ValueError('size matrix must have exactly the same unique IDs as colour values')
        self.size_values=sizes.reindex(index=frame.index,columns=frame.columns)
        self.size_max=float(size_max);self.dot_max_fraction=float(dot_max_fraction)
        self.dot_edge_color=None if dot_edge_color is None else color(dot_edge_color)
        self.dot_edge_width=float(dot_edge_width);self.size_legend_title=str(size_legend_title)
        self.show_size_legend=bool(show_size_legend);self.max_dot_cells=int(max_dot_cells)
        self.dot_max_size_mm=float(dot_max_size_mm)
        self._validate_sizes()
        cfg=kwargs.get('config')
        for key,default in [('z_score',False),('row_cluster',False),('col_cluster',False)]:
            if key == 'z_score' and kwargs.get('scale') is not None:
                continue
            alias={'row_cluster':'cluster_rows','col_cluster':'cluster_columns'}.get(key)
            if alias is not None and alias in kwargs:continue
            kwargs.setdefault(key,getattr(cfg,key,default))
        for key in ('row_compression','col_compression'):
            if kwargs.get(key,getattr(cfg,key,1))!=1:raise ValueError('DotHeatmap does not support mean compression; aggregate first')
        if kwargs.get('style',getattr(cfg,'style','complexheatmap'))!='complexheatmap':raise ValueError('DotHeatmap uses native complexheatmap style')
        if kwargs.get('raster_resize_mat',False) is not False and kwargs.get('raster_resize_mat') is not None:
            raise ValueError('DotHeatmap cannot apply raster_resize_mat; aggregate colour and size values explicitly')
        if kwargs.get('raster_quality',1)!=1:raise ValueError('raster_quality is unsupported for native dot geometry')
        self._dot_heatmap=True
        self._dot_category_ids = None
        self._dot_unit_area = np.pi
        super().__init__(frame,**kwargs)

    @classmethod
    def from_table(cls, data, *, row, column, color, size, category, markers,
                   marker_legend_title='Category', max_dot_cells=100_000, **kwargs):
        """Build a dot heatmap from one record per row and column pair.

        - data: Nonempty long-form pandas DataFrame with unique column names.
        - row: Column holding row IDs, in first-appearance order by default.
        - column: Column holding column IDs, in first-appearance order by default.
        - color: Numeric colour column. An absent pair uses the nearest observed median for preparation.
        - size: Numeric area column in [0, size_max]. Zero and absent pairs leave blank cells.
        - category: Column holding the nonmissing category for each pair.
        - markers: Map categories to circle, square, diamond, triangle or triangle_down.
        - marker_legend_title: Title of the separate category shape legend.
        - max_dot_cells: Maximum number of cells in the full row-by-column grid.
        - kwargs: Other DotHeatmap options, including size_max and explicit axis ordering.

        Aggregate duplicate pairs before calling. Equal positive size values
        use the same geometric area across shapes, before outlines. The shape
        legend lists categories of the visible marks in first-appearance order.
        """
        if not isinstance(data, pd.DataFrame):
            raise TypeError('data must be a pandas DataFrame')
        if data.empty or not data.columns.is_unique:
            raise ValueError('data must be nonempty with unique column names')
        table_columns = set(data.columns)
        for field in (row, column, color, size, category):
            if field not in table_columns:
                raise ValueError(f'unknown table column: {field!r}')
        for field in (row, column, category):
            if data[field].isna().any():
                raise ValueError(f'row IDs, column IDs and categories must be nonmissing: {field!r}')
        if data.duplicated(subset=[row, column]).any():
            raise ValueError('data must contain one record per row/column pair; aggregate duplicates first')

        row_ids, rows = pd.factorize(data[row])
        column_ids, columns = pd.factorize(data[column])
        category_ids, categories = pd.factorize(data[category])
        shape = (len(rows), len(columns))
        _validate_cell_budget(shape, max_dot_cells)
        rows, columns, labels = (pd.Index(levels).map(str) for levels in (rows, columns, categories))
        if not all(levels.is_unique for levels in (rows, columns, labels)):
            raise ValueError('row IDs, column IDs and categories must remain unique after string conversion')

        if not isinstance(markers, Mapping):
            raise TypeError('markers must map category values to shape names')
        geometry = []
        for level in categories:
            marker = markers.get(level)
            if not isinstance(marker, str) or marker not in _MARKER_GEOMETRY:
                raise ValueError(f'category {level!r} needs a marker from {", ".join(_MARKER_GEOMETRY)}')
            geometry.append(_MARKER_GEOMETRY[marker])
        for field in (color, size):
            dtype = data[field].dtype
            if not pd.api.types.is_numeric_dtype(dtype) or pd.api.types.is_complex_dtype(dtype):
                raise ValueError(f'{field!r} must contain real numeric values')
        colors = data[color].to_numpy(dtype=float, na_value=np.nan)
        sizes = data[size].to_numpy(dtype=float, na_value=np.nan)
        if not np.isfinite(colors).all() or not np.isfinite(sizes).all():
            raise ValueError('colour and size columns must be finite')

        cells = (row_ids, column_ids)
        color_grid = np.empty(shape, dtype=float)
        if len(data) < color_grid.size:
            color_grid.fill(np.quantile(colors, .5, method='nearest'))
        size_grid = np.zeros(shape, dtype=float)
        category_grid = np.full(shape, -1, dtype=np.int32)
        color_grid[cells] = colors
        size_grid[cells] = sizes
        category_grid[cells] = category_ids
        plot = cls(pd.DataFrame(color_grid, index=rows, columns=columns),
                   pd.DataFrame(size_grid, index=rows, columns=columns),
                   max_dot_cells=max_dot_cells, **kwargs)
        plot._dot_category_ids = pd.DataFrame(category_grid, index=rows, columns=columns)
        plot._dot_category_labels = tuple(labels)
        plot._dot_marker_codes = tuple(code for code, _ in geometry)
        plot._dot_unit_area = min(area for _, area in geometry)
        plot._dot_marker_radius_factors = np.sqrt([plot._dot_unit_area / area for _, area in geometry])
        plot._dot_marker_legend_title = str(marker_legend_title)
        return plot

    def _validate_sizes(self):
        if any(not pd.api.types.is_numeric_dtype(t) or pd.api.types.is_complex_dtype(t) for t in self.size_values.dtypes):
            raise ValueError('size matrix must contain real numeric values')
        values=self.size_values.to_numpy(dtype=float)
        if not np.isfinite(values).all() or np.any(values<0) or np.any(values>self.size_max):
            raise ValueError('size values must be finite and between zero and size_max; choose size_max explicitly for other units')

    def _dot_sizes(self):
        if self._matrix_sorted is None:self._compute_clustering()
        self._validate_sizes()
        try:return self.size_values.loc[self.row_names,self.col_names].to_numpy(dtype=float)
        except KeyError as e:raise ValueError('size IDs no longer match the displayed colour matrix') from e

    def _dot_marker_legend(self):
        from .legends import Legend

        if self._dot_category_ids is None:
            return None
        categories = self._dot_category_ids.loc[self.row_names, self.col_names].to_numpy()
        visible = np.unique(categories[self._dot_sizes() > 0])
        visible = visible[visible >= 0]
        if not len(visible):
            return None
        font_pt = self.legend_fontsize * 72 / self.dpi
        return Legend(
            labels=[self._dot_category_labels[i] for i in visible], colors='#b4bcc5',
            pch=[self._dot_marker_codes[i] for i in visible], type='points', size=2.8,
            title=self._dot_marker_legend_title,
            legend_gp={'col': self.dot_edge_color or '#b4bcc5', 'lwd': self.dot_edge_width},
            labels_gp={'fontsize': font_pt}, title_gp={'fontsize': font_pt, 'fontface': 'bold'},
        )

    def _extra_native_legends(self):
        from .legends import Legend
        if not self.show_size_legend:return []
        ticks=np.array([0.,.25,.5,.75,1.])*self.size_max
        graphics=[]
        maximum=self._dot_max_radius(self._cell_w,self._cell_h)*np.sqrt(self._dot_unit_area/np.pi)
        for value in ticks:
            def key(ctx,value=value):
                if value==0:return
                radius=maximum*np.sqrt(value/self.size_max)
                draw_marker(ctx.sink,ctx.x+ctx.width/2,ctx.y+ctx.height/2,radius,
                    21 if self.dot_edge_color else 16,col=self.dot_edge_color or '#404040',
                    fill='#404040',linewidth=self._appearance.pt(self.dot_edge_width))
            graphics.append(key)
        return [Legend(labels=[f'{v:g}' for v in ticks],colors=['#404040']*len(ticks),
            title=self.size_legend_title,graphics=graphics,
            grid_width=max(1.,2*maximum/self.dpi*25.4),grid_height=max(1.,2*maximum/self.dpi*25.4),
            labels_gp={'fontsize':self.legend_fontsize*72/self.dpi},
            title_gp={'fontsize':self.legend_fontsize*72/self.dpi,'fontface':'bold'})]

    def _dot_max_radius(self,cw,ch):
        return min(self.dot_max_fraction*min(cw,ch),self._appearance.mm(self.dot_max_size_mm))/2


def write_dots(p,f,x,y,cw,ch):
    """Emit the same marker geometry to SVG, OpenCV and native PDF."""
    from .appearance import _coord,write_callbacks
    values=p._dot_sizes();lut=p._generate_lut().reshape(-1,3)
    lo,hi=float(p.vmin),float(p.vmax)
    if hi<=lo:hi=lo+1e-6
    p.render_report.update(gpu_tiles=0,cpu_tiles=0,
        fallback_reason='dot marks use native CPU geometry' if p.render_backend=='cuda' else None,
        body='native dots')
    maximum=p._dot_max_radius(cw,ch)
    stroke=p._appearance.pt(p.dot_edge_width)
    categories = p._dot_category_ids
    if categories is not None:
        categories = categories.loc[p.row_names, p.col_names].to_numpy()
    default_marker = 21 if p.dot_edge_color else 16
    for r0,r1 in p._get_bounds(values.shape[0],p.row_breaks):
        for c0,c1 in p._get_bounds(values.shape[1],p.col_breaks):
            for r in range(r0,r1):
                for c in range(c0,c1):
                    xx=x+_coord(c,cw,p.col_breaks,slice_gaps(p,'column'))
                    yy=y+_coord(r,ch,p.row_breaks,slice_gaps(p,'row'))
                    if p.heatmap_element_border:
                        f.write(f'<rect x="{xx}" y="{yy}" width="{cw}" height="{ch}" fill="none" stroke="{p.heatmap_element_border_color}" stroke-width="{p.heatmap_element_border_width}"/>')
                    if values[r,c]==0:continue
                    radius = maximum*np.sqrt(values[r,c]/p.size_max)
                    marker = default_marker
                    edge = p.dot_edge_color
                    if categories is not None:
                        level = categories[r,c]
                        if level < 0:
                            continue
                        marker = p._dot_marker_codes[level]
                        radius *= p._dot_marker_radius_factors[level]
                    v=float(p._matrix_sorted[r,c])
                    index=int(np.clip((v-lo)/(hi-lo)*254+1,1,255))
                    fill='#%02x%02x%02x'%tuple(lut[index,::-1])
                    if categories is None and edge is None:
                        edge = fill
                    draw_marker(f,xx+cw/2,yy+ch/2,radius,marker,
                                col=edge,fill=fill,linewidth=stroke)
            bx=x+_coord(c0,cw,p.col_breaks,slice_gaps(p,'column'))
            by=y+_coord(r0,ch,p.row_breaks,slice_gaps(p,'row'))
            border=p._visual_options.get('body_border',False)
            if border is not False and border is not None:
                gp=p._body_border_gp;edge=color(border if isinstance(border,str) else gp.get('col','black'))
                f.write(f'<rect x="{bx}" y="{by}" width="{(c1-c0)*cw}" height="{(r1-r0)*ch}" fill="none" stroke="{edge}" stroke-width="{p._appearance.pt(float(gp.get("lwd",.75)))}"/>')
            if p.cluster_border_width>0:
                f.write(f'<rect x="{bx}" y="{by}" width="{(c1-c0)*cw}" height="{(r1-r0)*ch}" fill="none" stroke="black" stroke-width="{p.cluster_border_width}"/>')
    write_callbacks(p,f,x,y,cw,ch)


__all__=['DotHeatmap']
