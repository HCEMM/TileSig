import pandas as pd
import numpy as np
from .slice_geometry import gap_at,gap_total as total_slice_gap,slice_gaps
import cv2
import base64

BOXPLOT_MAX_ITEMS = 500

def _escape_xml(s):
    if s is None:
        return ''
    s = str(s)
    s = s.replace('&', '&amp;')
    s = s.replace('<', '&lt;')
    s = s.replace('>', '&gt;')
    s = s.replace('"', '&quot;')
    s = s.replace("'", '&apos;')
    return s

def _canvas_w(renderer):
    """Canvas width used for label fitting — prefers the final layout width."""
    w = getattr(renderer, 'canvas_width', None)
    if w:
        return w
    return getattr(renderer, 'output_width', 0)


def _resolve_fontsize(renderer, explicit):
    """Resolve an annotation text size.

    An explicit ``fontsize`` (set on the annotation) always wins; otherwise the
    size is auto-scaled by the renderer from the rendered heatmap scale.
    """
    if explicit is not None:
        return int(explicit)
    fn = getattr(renderer, '_auto_font', None)
    if fn is not None:
        return int(fn(None))
    return 10


def _resolve_border_width(renderer, explicit, default=0.5):
    """Resolve an annotation border width.

    An explicit width always wins; otherwise it falls back to the heatmap's
    element border width (scaled), so annotation borders match the heatmap by
    default.
    """
    fn = getattr(renderer, '_resolve_border_width', None)
    if fn is not None:
        return fn(explicit)
    if explicit is None:
        return default
    return float(explicit)


def _resolve_border_color(renderer, explicit, default='#000000'):
    """Resolve a border color: explicit wins, else the heatmap element color."""
    if explicit:
        return explicit
    return getattr(renderer, 'heatmap_element_border_color', default) or default


def _resolve_height(renderer, annotation):
    """Resolve an annotation band thickness.

    An explicit ``height`` (set on the annotation) always wins; otherwise the
    band thickness is auto-scaled by the renderer together with the text.
    """
    explicit = getattr(annotation, 'height', None)
    if explicit is not None:
        return int(explicit)
    fn = getattr(renderer, '_auto_annot_height', None)
    if fn is not None:
        return int(fn(annotation))
    return 30


def _truncate_text(text, max_px, fontsize):
    """Roughly truncate `text` so it fits within `max_px` pixels.

    Uses a heuristic char width = fontsize * 0.6. Returns truncated string
    with ellipsis if needed.
    """
    if text is None:
        return ''
    try:
        max_px = int(max_px)
        fontsize = int(fontsize)
    except:
        return text

    char_w = max(1, fontsize * 0.6)
    max_chars = max(1, int(max_px / char_w))
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return text[: max_chars - 3] + '...'

class AnnotationBase:
    """Base class for all annotation types."""
    def __init__(self, df=None, side='top', height=None, fontsize=None, label=None, **kwargs):
        self.df = df
        self.label = label
        self.side = side if side in ['top', 'bottom', 'left', 'right'] else 'top'
        # None = auto-scale together with the heatmap (see _resolve_height).
        self.height = None if height is None else int(height)
        # None = auto-scale from the rendered heatmap (see _resolve_fontsize).
        self.fontsize = None if fontsize is None else int(fontsize)

    def _bind_item_ids(self,names):
        """Bind positional data and its per-item graphical metadata together."""
        index=pd.Index(names).map(str)
        self.df.index=index
        if getattr(self,'_graphical_ids',None) is not None:
            self._graphical_ids=pd.Series(self._graphical_ids.to_numpy(copy=True),index=index)

    def draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer):
        """
        Abstract method: Each annotation type must implement this.
        
        Parameters:
        - f: File object for SVG output
        - start_x, start_y: Starting coordinates
        - pixel_size: Cell size (cw or ch)
        - bounds: Break points (col_bounds or row_bounds)
        - gap_pixels: Gap between clusters
        - direction: 'up', 'down', 'left', 'right'
        - renderer: Reference to renderer (e.g. for color conversion)
        """
        raise NotImplementedError("Subclass must implement this method!")


class SimpleAnnotation(AnnotationBase):
    """Simple color-coded categorical annotation."""
    def __init__(self, df=None, colors=None, cmap="auto", **kwargs):
        if df is not None and not isinstance(df, (pd.DataFrame, pd.Series)):
            df = pd.DataFrame({kwargs.get('label', 'value'): list(df)})
        elif isinstance(df, pd.Series):
            df = df.to_frame(kwargs.get('label', 'value'))
        super().__init__(df=df, **kwargs)
        self.colors = colors if colors is not None else {}
        from .palettes import resolve_palette
        self.cmap = resolve_palette(cmap)
        # Optional per-element border (small border around each cell)
        self.element_border = bool(kwargs.get('element_border', False))
        self.border = bool(kwargs.get('border', False))
        # None = match the heatmap element border color (resolved at draw time).
        self.element_border_color = kwargs.get('element_border_color')
        # None = match the heatmap element border width (resolved at draw time).
        _ebw = kwargs.get('element_border_width')
        try:
            self.element_border_width = None if _ebw is None else float(_ebw)
        except Exception:
            self.element_border_width = None

    def draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer):
        if getattr(self,'_simple_physical_size',False) and getattr(renderer,'style','legacy')!='complexheatmap':
            raise ValueError('physical simple annotation size requires complexheatmap style')
        if getattr(renderer, 'style', 'legacy') == 'complexheatmap':
            from .appearance import draw_simple_annotation
            return draw_simple_annotation(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
        # Direction-dependent variable setup
        is_vertical = direction in ['left', 'right']
        BAR_SIZE = _resolve_height(renderer, self) # Bar thickness
        TEXT_GAP = getattr(renderer, '_annot_gap_px', 5)
        fontsize = _resolve_fontsize(renderer, self.fontsize)
        elem_bw = _resolve_border_width(renderer, self.element_border_width)
        elem_col = self.element_border_color or getattr(renderer, 'heatmap_element_border_color', '#000000')
        
        current_cursor = start_x if is_vertical else start_y

        # Iterate through columns (annotation rows)
        if getattr(self, 'df', None) is not None:
            cols_iter = list(self.df.columns)
        else:
            cols_iter = [None]
        # If 'up' or 'left': reverse draw order
        if direction in ['up', 'left']:
            cols_iter = reversed(cols_iter)

        for col_name in cols_iter:
            display_name = col_name if col_name is not None else (self.label or '')
            if getattr(self, 'df', None) is not None and col_name is not None:
                vals = self.df[col_name].values
            else:
                try:
                    if is_vertical:
                        vals = np.nanmean(renderer._matrix_sorted, axis=1)
                    else:
                        vals = np.nanmean(renderer._matrix_sorted, axis=0)
                except Exception:
                    vals = np.array([np.nan])
            
            # Label (category name)
            if is_vertical: # Left/Right
                horiz_gap = renderer.col_gap_pixels if hasattr(renderer, 'col_gap_pixels') else 0
                text_x = int(current_cursor + BAR_SIZE/2) if direction == 'right' else int(current_cursor - BAR_SIZE/2 - horiz_gap)
                # Calculate total display height for the annotation span
                total_h = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds])
                gap_total = (total_slice_gap(slice_gaps(renderer,'row'),len(renderer.row_breaks))) if hasattr(renderer, 'row_breaks') else 0
                total_h += gap_total

                # Allocate more space for the rotated label to avoid truncation
                if _canvas_w(renderer):
                    avail_px = max(300, _canvas_w(renderer) - (text_x + 100))
                else:
                    avail_px = 300
                t = _truncate_text(str(display_name), avail_px, fontsize)

                if direction == 'left':
                    # Rotated -90° text extends upwards from `text_y`; anchor it
                    # just below the heatmap (offset by its own length) so it
                    # sits beside the bottom bands without covering anything.
                    lw = int(len(t) * fontsize * 0.6)
                    text_y = int(start_y + total_h + 10 + lw)
                else:
                    text_y = int(start_y - 10)

                f.write(f'<text x="{text_x}" y="{text_y}" transform="rotate(-90, {text_x}, {text_y})" font-family="Arial" font-size="{fontsize}" text-anchor="start" dominant-baseline="middle">{_escape_xml(t)}</text>')
            else: # Top/Bottom
                # Account for the renderer-provided gap so labels align with
                # annotation content that may be shifted by `gap_pixels`.
                if direction in ['bottom', 'down']:
                    # Place label to the right of the annotation span
                    total_w = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds])
                    gap_total = (total_slice_gap(slice_gaps(renderer,'column'),len(renderer.col_breaks))) if hasattr(renderer, 'col_breaks') else 0
                    total_w += gap_total
                    text_x = int(start_x + total_w + 10)
                    # Per-column label position follows current_cursor so
                    # labels in multi-column annotations don't overlap.
                    text_y = int(current_cursor + BAR_SIZE / 2)
                    # Allocate more horizontal space for the right-side label
                    if _canvas_w(renderer):
                        avail_px = max(300, _canvas_w(renderer) - text_x - 40)
                    else:
                        avail_px = 300
                    t = _truncate_text(str(display_name), avail_px, fontsize)
                    f.write(f'<text x="{text_x}" y="{text_y}" font-family="Arial" font-size="{fontsize}" text-anchor="start" dominant-baseline="middle">{_escape_xml(t)}</text>')
                else:
                    # Per-column label position follows current_cursor so
                    # labels in multi-column annotations don't overlap.
                    text_y = int(current_cursor - (BAR_SIZE / 2))
                    f.write(f'<text x="{int(start_x - 10)}" y="{text_y}" font-family="Arial" font-size="{fontsize}" text-anchor="end" dominant-baseline="middle">{_escape_xml(display_name)}</text>')

            # Color mapping
            clean_vals = np.asarray(vals).astype(str)
            clean_vals = np.char.strip(clean_vals)
            # Call renderer's color mapping method
            colors = renderer._map_colors(clean_vals, self.colors,palette=self.cmap)
            
            # Render bars
            draw_pos = start_y if is_vertical else start_x
            
            for slice_index,(b_start, b_end) in enumerate(bounds):
                display_size = int((b_end - b_start) * pixel_size)
                if display_size == 0: continue
                
                slice_cols = colors[b_start:b_end]
                
                # Render annotation: either raster (PNG) or vector (rects)
                raster_mode = getattr(renderer, 'rasterized', False)
                raster_full = (raster_mode is True) or (isinstance(raster_mode, str) and str(raster_mode).lower() == 'full')

                if raster_full:
                    # Generate PNG image (existing behavior)
                    if is_vertical:
                        bgr_data = np.array([slice_cols], dtype=np.uint8).transpose(1, 0, 2)
                        w, h = BAR_SIZE, display_size
                        if direction == 'right':
                            x = current_cursor
                        else:
                            gap_x = renderer.col_gap_pixels if hasattr(renderer, 'col_gap_pixels') else 0
                            x = current_cursor - BAR_SIZE - gap_x
                        y = draw_pos
                    else:
                        bgr_data = np.array([slice_cols], dtype=np.uint8)
                        w, h = display_size, BAR_SIZE
                        x, y = draw_pos, (current_cursor if direction in ['bottom', 'down'] else current_cursor - BAR_SIZE)

                    _, buf = cv2.imencode('.png', bgr_data, [int(cv2.IMWRITE_PNG_COMPRESSION), 1])
                    b64 = base64.b64encode(buf).decode('utf-8')

                    f.write(f'<image x="{int(x)}" y="{int(y)}" width="{w}" height="{h}" preserveAspectRatio="none" style="image-rendering:pixelated" shape-rendering="crispEdges" xlink:href="data:image/png;base64,{b64}" href="data:image/png;base64,{b64}" />')
                    # Outer border for the span
                    if getattr(renderer, 'style', 'legacy') == 'legacy' or self.border:
                        f.write(f'<rect x="{x - 0.5}" y="{y - 0.5}" width="{w + 1}" height="{h + 1}" fill="none" stroke="black" stroke-width="1" shape-rendering="crispEdges"/>')
                    # Optional per-element borders overlayed on the raster image
                    if self.element_border:
                        # compute per-cell rects and draw transparent fills with stroke
                        if is_vertical:
                            for idx in range(display_size // int(pixel_size) if pixel_size>0 else 0):
                                rect_y = int(y + idx * pixel_size)
                                f.write(f'<rect x="{int(x)}" y="{rect_y}" width="{w}" height="{int(pixel_size)}" fill="none" stroke="{elem_col}" stroke-width="{elem_bw}" />')
                        else:
                            for idx in range(display_size // int(pixel_size) if pixel_size>0 else 0):
                                rect_x = int(x + idx * pixel_size)
                                f.write(f'<rect x="{rect_x}" y="{int(y)}" width="{int(pixel_size)}" height="{h}" fill="none" stroke="{elem_col}" stroke-width="{elem_bw}" />')
                else:
                    # Vectorized: draw one rect per cell with fill color
                    if is_vertical:
                        w = BAR_SIZE
                        x = current_cursor if direction == 'right' else current_cursor - BAR_SIZE - (renderer.col_gap_pixels if hasattr(renderer, 'col_gap_pixels') else 0)
                        y = draw_pos
                        for idx, col in enumerate(slice_cols):
                            # col is BGR tuple -> convert to RGB
                            try:
                                r, g, b = int(col[2]), int(col[1]), int(col[0])
                            except Exception:
                                r, g, b = 0, 0, 0
                            rect_y = int(y + idx * pixel_size)
                            if self.element_border:
                                f.write(f'<rect x="{int(x)}" y="{rect_y}" width="{w}" height="{int(pixel_size)}" fill="rgb({r},{g},{b})" stroke="{elem_col}" stroke-width="{elem_bw}" shape-rendering="crispEdges"/>')
                            else:
                                f.write(f'<rect x="{int(x)}" y="{rect_y}" width="{w}" height="{int(pixel_size)}" fill="rgb({r},{g},{b})" stroke="none" shape-rendering="crispEdges"/>')
                        # Border around span
                        total_h = display_size
                        f.write(f'<rect x="{x - 0.5}" y="{y - 0.5}" width="{w + 1}" height="{total_h + 1}" fill="none" stroke="black" stroke-width="1" shape-rendering="crispEdges"/>')
                    else:
                        h = BAR_SIZE
                        x = draw_pos
                        y = (current_cursor if direction in ['bottom', 'down'] else current_cursor - BAR_SIZE)
                        for idx, col in enumerate(slice_cols):
                            try:
                                r, g, b = int(col[2]), int(col[1]), int(col[0])
                            except Exception:
                                r, g, b = 0, 0, 0
                            rect_x = int(x + idx * pixel_size)
                            if self.element_border:
                                f.write(f'<rect x="{rect_x}" y="{int(y)}" width="{int(pixel_size)}" height="{h}" fill="rgb({r},{g},{b})" stroke="{elem_col}" stroke-width="{elem_bw}" shape-rendering="crispEdges"/>')
                            else:
                                f.write(f'<rect x="{rect_x}" y="{int(y)}" width="{int(pixel_size)}" height="{h}" fill="rgb({r},{g},{b})" stroke="none" shape-rendering="crispEdges"/>')
                        total_w = display_size
                        f.write(f'<rect x="{x - 0.5}" y="{y - 0.5}" width="{total_w + 1}" height="{h + 1}" fill="none" stroke="black" stroke-width="1"/>')
                
                draw_pos += display_size + gap_at(gap_pixels,slice_index)

            # Step cursor for next annotation column
            step = BAR_SIZE + TEXT_GAP
            if direction in ['up', 'left']:
                current_cursor -= step
            else:
                current_cursor += step


class ColorAnnotation(SimpleAnnotation):
    """Continuous numeric annotation track with explicit color mappings."""
    def __init__(self, df, color_mappings=None, **kwargs):
        from .style import ColorMapping
        super().__init__(df=df, **kwargs)
        self.color_mappings={}
        for col in self.df:
            vals=pd.to_numeric(self.df[col],errors='raise').to_numpy(dtype=float)
            finite=vals[np.isfinite(vals)]
            mapping=(color_mappings or {}).get(col)
            if mapping is None:
                lo,hi=(float(finite.min()),float(finite.max())) if len(finite) else (0.,1.)
                if lo==hi:lo-=.5;hi+=.5
                mapping=ColorMapping([lo,hi],['white','#4682b4'])
            if not isinstance(mapping,ColorMapping):raise TypeError('numeric annotation colors require ColorMapping / colorRamp2')
            self.color_mappings[col]=mapping


class ExpressionAnnotation(AnnotationBase):
    """
    Numeric barplot annotation (Pixel-Perfect Vectorized).
    Supports dynamic scaling, 4 directions (top, bottom, left, right),
    and fast vectorized rendering.

    If `agg` is set ('avg', 'median', 'min', 'max') and `df` is a matrix
    (multiple rows), the values are aggregated per column using the given
    function before rendering. This allows passing a raw expression matrix
    and automatically summarizing it (e.g. average expression per sample).
    """
    # Barplots get a bit more room than the default auto band thickness.
    auto_height_ratio = 2.1

    def __init__(self, df=None, plot_color='steelblue', background_color='#f0f0f0', ylim=None, force_zero=False, show_border=True, border_color=None, border_width=None, element_border=None, agg=None, show_values=True, **kwargs):
        if df is not None and not isinstance(df, (pd.DataFrame, pd.Series)):
            df = pd.DataFrame({kwargs.get('label', 'value'): list(df)})
        elif isinstance(df, pd.Series):
            df = df.to_frame(kwargs.get('label', 'value'))
        if agg is not None and df is not None and df.shape[0] > 1:
            if kwargs.get('side') in ('top', 'bottom'):
                df = df.T
            if agg == 'avg':
                df = df.agg('mean', axis=1).to_frame(kwargs.get('label', 'value'))
            elif agg == 'median':
                df = df.agg('median', axis=1).to_frame(kwargs.get('label', 'value'))
            elif agg == 'min':
                df = df.agg('min', axis=1).to_frame(kwargs.get('label', 'value'))
            elif agg == 'max':
                df = df.agg('max', axis=1).to_frame(kwargs.get('label', 'value'))
            elif agg == 'std':
                df = df.agg('std', axis=1).to_frame(kwargs.get('label', 'value'))
            elif agg == 'mode':
                df = df.mode(axis=1).iloc[:, 0].to_frame(kwargs.get('label', 'value'))
            df.index = df.index.map(str)
        super().__init__(df=df, **kwargs)
        self.agg = agg
        self.plot_color = plot_color
        self.background_color = background_color
        self.ylim = ylim
        self.force_zero = force_zero
        self.show_values = bool(show_values)
        self.show_border = bool(show_border)
        self.border_color = border_color
        self.border_width = None if border_width is None else float(border_width)
        # None = follow the heatmap's element border setting (per-cell grid).
        self.element_border = element_border

    def _get_bgr(self, color_str):
        """Convert color (Hex/Name -> BGR tuple for OpenCV)."""
        try:
            from matplotlib.colors import to_rgb
            rgb = to_rgb(color_str)
            return (int(rgb[2]*255), int(rgb[1]*255), int(rgb[0]*255))
        except:
            return (128, 128, 128) # Default gray

    def draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer):
        is_vertical = direction in ['left', 'right']
        BAR_SIZE = _resolve_height(renderer, self)
        fontsize = _resolve_fontsize(renderer, self.fontsize)
        band_bw = _resolve_border_width(renderer, self.border_width)
        band_col = _resolve_border_color(renderer, self.border_color)
        use_elem = self.element_border if self.element_border is not None else bool(getattr(renderer, 'heatmap_element_border', False))
        elem_bw = _resolve_border_width(renderer, None)
        elem_col = _resolve_border_color(renderer, None)

        
        fg_bgr = self._get_bgr(self.plot_color)
        bg_bgr = self._get_bgr(self.background_color)
        
        current_cursor = start_x if is_vertical else start_y

        # Outer loop represents annotation columns. If no backing DataFrame
        # is provided, iterate a single placeholder so rendering can derive
        # values from the renderer matrix.
        if getattr(self, 'df', None) is not None:
            cols_iter = list(self.df.columns)
        else:
            cols_iter = [None]
        if direction in ['up', 'left']:
            cols_iter = reversed(cols_iter)

        for col_name in cols_iter:
            display_name = col_name if col_name is not None else (self.label or '')
            # Source values: prefer provided DataFrame column, otherwise use
            # per-axis aggregated values from renderer._matrix_sorted as fallback
            if getattr(self, 'df', None) is not None and col_name is not None:
                vals = self.df[col_name].values
            else:
                try:
                    agg_func = self.agg or 'avg'
                    src = getattr(renderer, '_matrix_raw_sorted', renderer._matrix_sorted)
                    if agg_func == 'mode':
                        from scipy.stats import mode as sp_mode
                        vals = sp_mode(src, axis=1 if is_vertical else 0, keepdims=False)[0]
                    else:
                        fn = {'avg': np.nanmean, 'mean': np.nanmean, 'median': np.nanmedian, 'min': np.nanmin, 'max': np.nanmax, 'std': lambda x, axis: np.nanstd(x, axis=axis, ddof=1)}[agg_func]
                        vals = fn(src, axis=1 if is_vertical else 0)
                except Exception:
                    vals = np.array([np.nan])
            
            # Label (Gene/Sample name)
            if is_vertical:
                horiz_gap = renderer.col_gap_pixels if hasattr(renderer, 'col_gap_pixels') else 0
                text_x = int(current_cursor + BAR_SIZE/2) if direction == 'right' else int(current_cursor - BAR_SIZE/2 - horiz_gap)
                total_h = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds])
                gap_total = (total_slice_gap(slice_gaps(renderer,'row'),len(renderer.row_breaks))) if hasattr(renderer, 'row_breaks') else 0
                total_h += gap_total

                # allocate more horizontal space to avoid truncation of rotated label
                if _canvas_w(renderer):
                    avail_px = max(300, _canvas_w(renderer) - (text_x + 100))
                else:
                    avail_px = 300
                t = _truncate_text(str(display_name), avail_px, fontsize)

                if direction == 'left':
                    # Anchor just below the heatmap, offset by the rotated
                    # label's own length (text extends upwards from `text_y`).
                    lw = int(len(t) * fontsize * 0.6)
                    text_y = int(start_y + total_h + 10 + lw)
                else:
                    text_y = int(start_y - 10)

                f.write(f'<text x="{text_x}" y="{text_y}" transform="rotate(-90, {text_x}, {text_y})" font-family="Arial" font-size="{fontsize}" text-anchor="start" dominant-baseline="middle">{_escape_xml(t)}</text>')
            else:
                if direction in ['bottom', 'down']:
                    total_w = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds])
                    gap_total = (total_slice_gap(slice_gaps(renderer,'column'),len(renderer.col_breaks))) if hasattr(renderer, 'col_breaks') else 0
                    total_w += gap_total
                    text_x = int(start_x + total_w + 10)
                    base_y = getattr(self, '_band_pre_y', start_y)
                    band_h = getattr(self, '_band_annot_size', BAR_SIZE)
                    text_y = int(base_y + band_h / 2)
                    if _canvas_w(renderer):
                        avail_px = max(300, _canvas_w(renderer) - text_x - 40)
                    else:
                        avail_px = 300
                    t = _truncate_text(str(display_name), avail_px, fontsize)
                    f.write(f'<text x="{text_x}" y="{text_y}" font-family="Arial" font-size="{fontsize}" text-anchor="start" dominant-baseline="middle">{_escape_xml(t)}</text>')
                else:
                    # Top annotations: center label inside the reserved band above
                    base_top = getattr(self, '_band_pre_y', start_y)
                    band_h = getattr(self, '_band_annot_size', BAR_SIZE)
                    text_y = int(base_top - band_h / 2)
                    f.write(f'<text x="{int(start_x - 10)}" y="{text_y}" font-family="Arial" font-size="{fontsize}" text-anchor="end" dominant-baseline="middle">{_escape_xml(display_name)}</text>')

            # Data preparation
            try: num_vals = vals.astype(float)
            except: num_vals = np.zeros(len(vals))
            
            # Scaling (Min-Max)
            if np.all(np.isnan(num_vals)):
                v_min, v_max = 0, 1
            else:
                d_min, d_max = np.nanmin(num_vals), np.nanmax(num_vals)
                if self.ylim: v_min, v_max = self.ylim
                else: 
                    # Dynamic scale
                    span = d_max - d_min
                    v_min = d_min - (span * 0.05) if span > 0 else d_min
                    v_max = d_max
            
            if self.force_zero and self.ylim is None:
                v_min = min(0, v_min)
                v_max = max(0, v_max)
            if v_min == v_max: v_max += 1e-9
            norm_vals = (num_vals - v_min) / (v_max - v_min)
            norm_vals = np.nan_to_num(np.clip(norm_vals, 0, 1))

            draw_pos = start_y if is_vertical else start_x
            
            for slice_index, (b_start, b_end) in enumerate(bounds):
                i=slice_index
                chunk = norm_vals[b_start:b_end]
                orig_chunk = num_vals[b_start:b_end] # Original values for display
                
                n_items = len(chunk)
                if n_items == 0: continue

                display_len_px = int(n_items * pixel_size)
                if display_len_px == 0: continue

                # Pixel indexing
                pixel_indices = np.arange(display_len_px)
                data_indices = np.floor(pixel_indices / pixel_size).astype(int)
                data_indices = np.clip(data_indices, 0, n_items - 1)
                
                expanded_vals = chunk[data_indices]
                bar_lens = (expanded_vals * BAR_SIZE).astype(int)

                # Draw bars (render to PNG)
                if is_vertical:
                    canvas = np.full((display_len_px, BAR_SIZE, 3), bg_bgr, dtype=np.uint8)
                    X_grid = np.arange(BAR_SIZE).reshape(1, -1)
                    bar_lens_col = bar_lens.reshape(-1, 1)
                    
                    mask = X_grid < bar_lens_col
                else:
                    canvas = np.full((BAR_SIZE, display_len_px, 3), bg_bgr, dtype=np.uint8)
                    Y_grid = np.arange(BAR_SIZE).reshape(-1, 1)
                    bar_lens_row = bar_lens.reshape(1, -1)
                    
                    if direction == 'up': mask = Y_grid >= (BAR_SIZE - bar_lens_row)
                    else:                 mask = Y_grid < bar_lens_row

                canvas[mask] = fg_bgr
                raster_mode = getattr(renderer, 'rasterized', False)
                raster_full = (raster_mode is True) or (isinstance(raster_mode, str) and str(raster_mode).lower() == 'full')

                if raster_full:
                    _, buf = cv2.imencode('.png', canvas, [int(cv2.IMWRITE_PNG_COMPRESSION), 1])
                    b64 = base64.b64encode(buf).decode('utf-8')
                    # Coordinates
                    if is_vertical:
                        gap_x = renderer.col_gap_pixels if hasattr(renderer, 'col_gap_pixels') else 0
                        final_x = int(current_cursor - BAR_SIZE - gap_x) if direction == 'left' else int(current_cursor)
                        final_y = int(draw_pos)
                        w, h = BAR_SIZE, display_len_px
                    else:
                        final_x = int(draw_pos)
                        final_y = int(current_cursor - BAR_SIZE) if direction == 'up' else int(current_cursor)
                        w, h = display_len_px, BAR_SIZE

                    f.write(f'<image x="{final_x}" y="{final_y}" width="{w}" height="{h}" preserveAspectRatio="none" style="image-rendering:pixelated" shape-rendering="crispEdges" xlink:href="data:image/png;base64,{b64}" href="data:image/png;base64,{b64}" />')
                    if self.show_border:
                        f.write(f'<rect x="{final_x - band_bw/2}" y="{final_y - band_bw/2}" width="{w + band_bw}" height="{h + band_bw}" fill="none" stroke="{band_col}" stroke-width="{band_bw}"/>')
                else:
                    # Vectorized rendering: draw per-data-cell background + filled portion
                    if is_vertical:
                        gap_x = renderer.col_gap_pixels if hasattr(renderer, 'col_gap_pixels') else 0
                        final_x = int(current_cursor - BAR_SIZE - gap_x) if direction == 'left' else int(current_cursor)
                        final_y = int(draw_pos)
                        w = BAR_SIZE
                        for j in range(n_items):
                            # background rect for this data cell
                            rect_y = int(final_y + j * pixel_size)
                            br, bg, bb = int(bg_bgr[2]), int(bg_bgr[1]), int(bg_bgr[0])
                            f.write(f'<rect x="{final_x}" y="{rect_y}" width="{w}" height="{int(pixel_size)}" fill="rgb({br},{bg},{bb})" stroke="none" shape-rendering="crispEdges"/>')
                            # filled portion
                            fill_len = int(bar_lens[j])
                            if fill_len > 0:
                                fx = final_x
                                fr, fg, fb = int(fg_bgr[2]), int(fg_bgr[1]), int(fg_bgr[0])
                                f.write(f'<rect x="{int(fx)}" y="{rect_y}" width="{int(fill_len)}" height="{int(pixel_size)}" fill="rgb({fr},{fg},{fb})" stroke="none" shape-rendering="crispEdges"/>')
                            # Internal grid line only (drawn on top of the
                            # fill); the outer edges come from the band border
                            # so the first/last row is never reduced.
                            if use_elem and j < n_items - 1:
                                yline = int(final_y + (j + 1) * pixel_size)
                                f.write(f'<line x1="{final_x}" y1="{yline}" x2="{final_x + w}" y2="{yline}" stroke="{elem_col}" stroke-width="{elem_bw}" shape-rendering="crispEdges"/>')
                        # border
                        if self.show_border:
                            f.write(f'<rect x="{final_x - band_bw/2}" y="{final_y - band_bw/2}" width="{w + band_bw}" height="{display_len_px + band_bw}" fill="none" stroke="{band_col}" stroke-width="{band_bw}"/>')
                    else:
                        final_x = int(draw_pos)
                        final_y = int(current_cursor - BAR_SIZE) if direction == 'up' else int(current_cursor)
                        h = BAR_SIZE
                        for j in range(n_items):
                            rect_x = int(final_x + j * pixel_size)
                            br, bg, bb = int(bg_bgr[2]), int(bg_bgr[1]), int(bg_bgr[0])
                            f.write(f'<rect x="{rect_x}" y="{final_y}" width="{int(pixel_size)}" height="{h}" fill="rgb({br},{bg},{bb})" stroke="none" shape-rendering="crispEdges"/>')
                            fill_len = int(bar_lens[j])
                            if fill_len > 0:
                                if direction == 'up':
                                    fy = final_y + (h - fill_len)
                                else:
                                    fy = final_y
                                fr, fg, fb = int(fg_bgr[2]), int(fg_bgr[1]), int(fg_bgr[0])
                                f.write(f'<rect x="{rect_x}" y="{int(fy)}" width="{int(pixel_size)}" height="{int(fill_len)}" fill="rgb({fr},{fg},{fb})" stroke="none" shape-rendering="crispEdges"/>')
                            # Internal grid line only (drawn on top of the
                            # fill); the outer edges come from the band border
                            # so the first/last column is never reduced.
                            if use_elem and j < n_items - 1:
                                xline = int(final_x + (j + 1) * pixel_size)
                                f.write(f'<line x1="{xline}" y1="{final_y}" x2="{xline}" y2="{final_y + h}" stroke="{elem_col}" stroke-width="{elem_bw}" shape-rendering="crispEdges"/>')
                        # border
                        if self.show_border:
                            f.write(f'<rect x="{final_x - band_bw/2}" y="{final_y - band_bw/2}" width="{display_len_px + band_bw}" height="{h + band_bw}" fill="none" stroke="{band_col}" stroke-width="{band_bw}"/>')
                
                # Render numeric labels (only if enough space)
                # Only write if pixel_size > 10
                if self.show_values and pixel_size > 12:
                    for idx, val in enumerate(orig_chunk):
                        # Calculate position
                        center_pos = draw_pos + (idx * pixel_size) + (pixel_size / 2)
                        
                        val_str = f"{val:.1f}"
                        if is_vertical:
                            # Right-side bar: text at bar center
                            txt_x = final_x + (BAR_SIZE / 2)
                            txt_y = center_pos
                            f.write(f'<text x="{txt_x}" y="{txt_y}" font-family="Arial" font-size="{fontsize}" fill="black" text-anchor="middle" dominant-baseline="middle">{_escape_xml(val_str)}</text>')
                        else:
                            # Bottom bar
                            txt_x = center_pos
                            txt_y = final_y + (BAR_SIZE / 2)
                            # Rotated 90 degrees if too dense
                            f.write(f'<text x="{txt_x}" y="{txt_y}" transform="rotate(-90, {txt_x}, {txt_y})" font-family="Arial" font-size="{fontsize}" fill="black" text-anchor="middle" dominant-baseline="middle">{_escape_xml(val_str)}</text>')

                draw_pos += (n_items * pixel_size) + gap_at(gap_pixels,slice_index)

            # Step cursor for next annotation column
            step = BAR_SIZE + getattr(renderer, '_annot_gap_px', 5)
            if direction in ['up', 'left']: current_cursor -= step
            else:                           current_cursor += step


class BoxplotAnnotation(AnnotationBase):
    """Boxplot-style annotation.

    Renders a compact boxplot for each `bounds` block for every column in
    `self.df`. For top/bottom the boxplot is drawn vertically within the
    annotation height; for left/right it is drawn horizontally.
    """
    # Boxplots get a bit more room than the default auto band thickness.
    auto_height_ratio = 1.9

    def __init__(self, df=None, box_data=None, box_color='#444444', whisker_color='#222222', outlier_color='#cc0000', width_frac=0.5, show_outliers=True, outlier_radius='auto', ylim=None, border=True, border_color=None, border_width=None, border_padding=2, whisker_padding=8, inner_spacing=4, **kwargs):
        # Ensure BoxplotAnnotation is always rendered on the bottom side.
        # Remove any user-supplied `side` in kwargs to prevent accidental overrides
        # or duplicate-key errors when calling the base initializer.
        kwargs.pop('side', None)
        if df is not None and not isinstance(df, (pd.DataFrame, pd.Series)):
            df = pd.DataFrame({kwargs.get('label', 'value'): list(df)})
        elif isinstance(df, pd.Series):
            df = df.to_frame(kwargs.get('label', 'value'))
        super().__init__(df=df, side="bottom", **kwargs)
        # Optional custom data source for boxplot distributions.
        # If None, renderer._matrix_sorted is used (current default behavior).
        self.box_data = box_data
        self.box_color = box_color
        self.whisker_color = whisker_color
        self.outlier_color = outlier_color
        self.width_frac = float(width_frac)
        self.show_outliers = bool(show_outliers)
        # `auto` => radius scales with annotation column width (`pixel_size`).
        self.outlier_radius = outlier_radius
        self.ylim = ylim
        self.border = bool(border)
        self.border_color = border_color
        self.border_width = None if border_width is None else float(border_width)
        self.border_padding = int(border_padding)
        self.whisker_padding = int(whisker_padding)
        self.inner_spacing = int(inner_spacing)

    def _get_rgb(self, color_str):
        try:
            from matplotlib.colors import to_rgb
            rgb = to_rgb(color_str)
            return (int(rgb[0]*255), int(rgb[1]*255), int(rgb[2]*255))
        except:
            return (68, 68, 68)

    def _get_box_col_values(self, renderer, col_idx):
        """Return values for one boxplot column from custom `box_data` or renderer matrix."""
        if self.box_data is not None:
            try:
                # Prefer label-based access when DataFrame columns match heatmap columns.
                sorted_cols = np.array(renderer.col_names)[renderer._col_order]
                col_key = sorted_cols[col_idx] if col_idx < len(sorted_cols) else None
            except Exception:
                col_key = None

            if isinstance(self.box_data, pd.DataFrame):
                try:
                    if col_key is not None and col_key in self.box_data.columns:
                        return np.asarray(self.box_data[col_key].values, dtype=float)
                    return np.asarray(self.box_data.iloc[:, col_idx].values, dtype=float)
                except Exception:
                    pass
            else:
                try:
                    arr = np.asarray(self.box_data, dtype=float)
                    if arr.ndim == 2:
                        return arr[:, col_idx]
                    if arr.ndim == 1 and col_idx < len(arr):
                        return np.asarray([arr[col_idx]], dtype=float)
                except Exception:
                    pass

        # Fallback: existing behavior from heatmap matrix
        try:
            return np.asarray(renderer._matrix_sorted[:, col_idx], dtype=float)
        except Exception:
            return np.asarray([np.nan], dtype=float)

    def _resolve_outlier_radius(self, pixel_size):
        """Resolve outlier radius: auto scales with pixel size, numeric stays fixed."""
        if isinstance(self.outlier_radius, str) and self.outlier_radius.lower() == 'auto':
            # Dynamic radius tied to column width.
            # - keep tiny minimum for very narrow columns
            # - grow the radius for wider columns so large columns show larger points
            try:
                p = float(pixel_size)
            except Exception:
                p = 8.0
            if p <= 8:
                r = p * 0.09
            elif p <= 24:
                r = p * 0.12
            else:
                # For wide columns reduce radius to approx. 50% of previous wide multiplier
                r = p * 0.08
            # clamp to reasonable visual bounds
            return max(0.08, min(r, max(6.0, p * 0.5)))
        try:
            return max(0.1, float(self.outlier_radius))
        except Exception:
            return 1.0

    
    def draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer):
        # Force boxplots to render as bottom (horizontal) annotation band.
        # Ignore incoming `direction` and treat as 'bottom'. This fixes cases
        # where caller accidentally requests a different side.
        direction = 'bottom'
        is_vertical = False
        BAR_SIZE = _resolve_height(renderer, self)
        fontsize = _resolve_fontsize(renderer, self.fontsize)
        box_bw = _resolve_border_width(renderer, self.border_width)
        box_col = _resolve_border_color(renderer, self.border_color)
        box_w_frac = max(0.05, min(0.95, self.width_frac))

        box_rgb = self._get_rgb(self.box_color)
        whisker_rgb = self._get_rgb(self.whisker_color)
        out_rgb = self._get_rgb(self.outlier_color)
        outlier_r = self._resolve_outlier_radius(pixel_size)

        current_cursor = start_x if is_vertical else start_y
        # If the underlying matrix is very large, do not attempt to draw
        # boxplots (expensive). Abort early for >1000 items.
        try:
            if is_vertical:
                n_items_total = renderer._matrix_sorted.shape[0]
            else:
                n_items_total = renderer._matrix_sorted.shape[1]
        except Exception:
            n_items_total = 0
        if n_items_total > BOXPLOT_MAX_ITEMS:
            try:
                warn_x = int(start_x + 4)
                warn_y = int(start_y + (BAR_SIZE // 2))
                f.write(f'<text x="{warn_x}" y="{warn_y}" font-family="Arial" font-size="{max(8, fontsize)}" fill="red">Boxplot disabled for &gt;{BOXPLOT_MAX_ITEMS} genes</text>')
            except Exception:
                pass
            return
        # Outer loop represents annotation columns (usually 1). If a backing
        # DataFrame was provided, keep its columns; otherwise use a single
        # placeholder so the annotation still renders while deriving values
        # exclusively from the renderer's matrix.
        if getattr(self, 'df', None) is not None:
            cols_iter = list(self.df.columns)
        else:
            cols_iter = [None]
        if direction in ['up', 'left']:
            cols_iter = reversed(cols_iter)

        for col_name in cols_iter:
            display_name = col_name if col_name is not None else (self.label or '')
            if getattr(self, 'df', None) is not None and col_name is not None:
                vals = self.df[col_name].values
            else:
                try:
                    if is_vertical:
                        vals = np.nanmean(renderer._matrix_sorted, axis=1)
                    else:
                        vals = np.nanmean(renderer._matrix_sorted, axis=0)
                except Exception:
                    vals = np.array([np.nan])
            # Determine global scale for this column (vmin/vmax)
            try:
                num_vals = vals.astype(float)
            except:
                num_vals = np.array([np.nan])

            if self.ylim:
                v_min, v_max = self.ylim
            else:
                if np.all(np.isnan(num_vals)):
                    v_min, v_max = 0.0, 1.0
                else:
                    dmin = np.nanmin(num_vals)
                    dmax = np.nanmax(num_vals)
                    if dmin == dmax:
                        v_min, v_max = dmin - 0.5, dmax + 0.5
                    else:
                        v_min, v_max = dmin, dmax

            if v_min == v_max:
                v_max = v_min + 1e-9

            # Apply a vertical offset equal to the incoming gap so that the
            # border and the actual boxplot are rendered after that gap.
            # This makes the gap appear between the heatmap and the annotation
            # content (vertical shift). For 'down'/'bottom' we shift positively,
            # for 'up'/'top' negatively. For left/right (vertical bands) we
            # still apply the same vertical offset so gaps align with rows.
            base_start_y = start_y
            if direction in ['down', 'bottom']:
                base_start_y = int(start_y + gap_at(gap_pixels,0))
            elif direction in ['up', 'top']:
                base_start_y = int(start_y - gap_at(gap_pixels,0))

            # Iterate over bounds and render a boxplot per block
            draw_pos = base_start_y if is_vertical else start_x

            # Track overall extents so outer border can enclose whiskers.
            if not is_vertical:
                overall_xmin = float('inf')
                overall_xmax = float('-inf')
                overall_ymin = float('inf')
                overall_ymax = float('-inf')

            for slice_index,(b_start, b_end) in enumerate(bounds):
                chunk = num_vals[b_start:b_end]
                clean = chunk[~np.isnan(chunk)]
                n_items = len(clean)
                if n_items == 0:
                    # advance and continue
                    draw_pos += max(1, (b_end - b_start) * pixel_size) + gap_at(gap_pixels,slice_index)
                    continue

                q1, q2, q3 = np.percentile(clean, [25, 50, 75])
                iqr = q3 - q1
                whisk_low = np.min(clean)
                whisk_high = np.max(clean)
                # Tukey-style whiskers (within 1.5 IQR)
                if iqr > 0:
                    w_low = q1 - 1.5 * iqr
                    w_high = q3 + 1.5 * iqr
                    whisk_low = np.max([whisk_low, w_low])
                    whisk_high = np.min([whisk_high, w_high])

                # Map a value to pixel coordinate inside BAR_SIZE
                def map_to_px(v):
                    t = (v - v_min) / (v_max - v_min)
                    t = np.clip(t, 0.0, 1.0)
                    # For top/bottom (vertical plotting) 0 -> bottom, 1 -> top
                    return t

                # Display span in pixels
                display_len_px = int((b_end - b_start) * pixel_size)
                if display_len_px <= 0:
                    draw_pos += gap_at(gap_pixels,slice_index)
                    continue

                # Always render per-column boxplots for horizontal annotations
                if not is_vertical:
                    # Use external box_data or renderer matrix to build per-column matrix
                    if hasattr(renderer, '_matrix_sorted'):
                        try:
                            if self.box_data is not None:
                                # Build per-column matrix from external box_data
                                cols = np.arange(b_start, b_end)
                                sorted_cols = np.array(renderer.col_names)[renderer._col_order]
                                col_list = [np.asarray(
                                    self._get_box_col_values(renderer, c), dtype=float
                                ) for c in cols]
                                # Pad to same length
                                max_len = max(len(c) for c in col_list)
                                M = np.column_stack([
                                    np.pad(c, (0, max_len - len(c)),
                                           constant_values=np.nan)
                                    for c in col_list
                                ])
                            else:
                                mat = np.asarray(renderer._matrix_sorted, dtype=float)
                                if mat.ndim == 1:
                                    mat = mat.reshape(-1, 1)
                                cols = np.arange(b_start, b_end)
                                M = mat[:, cols]
                            # per-column stats
                            q1s = np.nanpercentile(M, 25, axis=0)
                            q2s = np.nanpercentile(M, 50, axis=0)
                            q3s = np.nanpercentile(M, 75, axis=0)
                        except Exception:
                            q1s = q2s = q3s = np.array([np.nan] * (b_end - b_start))

                        # global vmin/vmax for mapping (fast path)
                        if self.ylim is not None:
                            vmin_global, vmax_global = self.ylim
                        else:
                            try:
                                src = self.box_data if self.box_data is not None else renderer._matrix_sorted
                                vmin_global = float(np.nanmin(np.asarray(src, dtype=float)))
                                vmax_global = float(np.nanmax(np.asarray(src, dtype=float)))
                            except Exception:
                                vmin_global, vmax_global = 0.0, 1.0
                        if vmin_global == vmax_global:
                            vmax_global = vmin_global + 1e-9

                        def map_to_t_global(v):
                            t = (v - vmin_global) / (vmax_global - vmin_global)
                            return np.clip(t, 0.0, 1.0)

                        for j in range(b_end - b_start):
                            col = M[:, j]
                            clean_col = col[~np.isnan(col)]
                            if clean_col.size == 0:
                                continue
                            q1 = q1s[j]
                            q2 = q2s[j]
                            q3 = q3s[j]
                            iqr = q3 - q1
                            whisk_low = np.min(clean_col)
                            whisk_high = np.max(clean_col)
                            if iqr > 0:
                                w_low = q1 - 1.5 * iqr
                                w_high = q3 + 1.5 * iqr
                                whisk_low = np.max([whisk_low, w_low])
                                whisk_high = np.min([whisk_high, w_high])

                            final_x = int(draw_pos + j * pixel_size)
                            if direction == 'up':
                                band_top = int(base_start_y - BAR_SIZE)
                            else:
                                band_top = int(base_start_y)
                            inner_v = max(0, int(self.inner_spacing))
                            usable_h = max(2, int(BAR_SIZE - (2 * inner_v)))
                            final_y = int(band_top + inner_v)
                            box_w = max(1, int(pixel_size * box_w_frac))
                            cx = int(final_x + pixel_size / 2)

                            y_q1 = int(final_y + (1.0 - map_to_t_global(q1)) * usable_h)
                            y_q2 = int(final_y + (1.0 - map_to_t_global(q2)) * usable_h)
                            y_q3 = int(final_y + (1.0 - map_to_t_global(q3)) * usable_h)
                            y_wlow = int(final_y + (1.0 - map_to_t_global(whisk_low)) * usable_h)
                            y_whigh = int(final_y + (1.0 - map_to_t_global(whisk_high)) * usable_h)

                            br, bg, bb = box_rgb
                            x0 = int(cx - box_w / 2)
                            f.write(f'<rect x="{x0}" y="{min(y_q1,y_q3)}" width="{box_w}" height="{abs(y_q3 - y_q1)}" fill="rgb({br},{bg},{bb})" fill-opacity="0.9" stroke="{self.whisker_color}" stroke-width="0.6" />')
                            f.write(f'<line x1="{x0}" y1="{y_q2}" x2="{x0+box_w}" y2="{y_q2}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                            f.write(f'<line x1="{cx}" y1="{y_q3}" x2="{cx}" y2="{y_whigh}" stroke="{self.whisker_color}" stroke-width="0.6" />')
                            f.write(f'<line x1="{cx}" y1="{y_q1}" x2="{cx}" y2="{y_wlow}" stroke="{self.whisker_color}" stroke-width="0.6" />')
                            cap_w = max(1, int(box_w * 0.5))
                            f.write(f'<line x1="{cx - cap_w//2}" y1="{y_whigh}" x2="{cx + cap_w//2}" y2="{y_whigh}" stroke="{self.whisker_color}" stroke-width="0.6" />')
                            f.write(f'<line x1="{cx - cap_w//2}" y1="{y_wlow}" x2="{cx + cap_w//2}" y2="{y_wlow}" stroke="{self.whisker_color}" stroke-width="0.6" />')

                            if self.show_outliers:
                                outliers = clean_col[(clean_col < whisk_low) | (clean_col > whisk_high)]
                                for o in outliers:
                                    oy = int(final_y + (1.0 - map_to_t_global(o)) * usable_h)
                                    or_, og, ob = out_rgb
                                    f.write(f'<circle cx="{cx}" cy="{oy}" r="{outlier_r}" fill="rgb({or_},{og},{ob})" />')
                        # advance draw_pos by the span
                        draw_pos += display_len_px + gap_at(gap_pixels,slice_index)
                        continue
                    # else fall through to existing per-column path

                # Center position for the boxplot within the span
                center_pos = draw_pos + display_len_px / 2

                if is_vertical:
                    # Vertical layout: box extends horizontally (width) and values mapped along vertical BAR_SIZE
                    box_w = max(2, int(display_len_px * box_w_frac))
                    # x coordinate (centered)
                    x0 = int(center_pos - box_w / 2)
                    # y coordinate mapping (pixel positions inside BAR_SIZE)
                    # Top baseline for annotation area
                    y_top = int(base_start_y)
                    # Map values to offset inside BAR_SIZE (0..BAR_SIZE)
                    def vpx(v):
                        return int(y_top + (1.0 - map_to_px(v)) * BAR_SIZE)

                    y_q1 = vpx(q1)
                    y_q2 = vpx(q2)
                    y_q3 = vpx(q3)
                    y_wlow = vpx(whisk_low)
                    y_whigh = vpx(whisk_high)

                    # Draw box (q1..q3)
                    br, bg, bb = box_rgb
                    f.write(f'<rect x="{x0}" y="{min(y_q1,y_q3)}" width="{box_w}" height="{abs(y_q3 - y_q1)}" fill="rgb({br},{bg},{bb})" fill-opacity="0.9" stroke="{self.whisker_color}" stroke-width="0.8" />')
                    # Median line
                    f.write(f'<line x1="{x0}" y1="{y_q2}" x2="{x0+box_w}" y2="{y_q2}" stroke="{self.whisker_color}" stroke-width="1.2" />')
                    # Whiskers
                    cx = int(x0 + box_w/2)
                    f.write(f'<line x1="{cx}" y1="{y_q3}" x2="{cx}" y2="{y_whigh}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                    f.write(f'<line x1="{cx}" y1="{y_q1}" x2="{cx}" y2="{y_wlow}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                    # Whisker caps
                    cap_w = max(2, int(box_w * 0.6))
                    f.write(f'<line x1="{cx - cap_w//2}" y1="{y_whigh}" x2="{cx + cap_w//2}" y2="{y_whigh}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                    f.write(f'<line x1="{cx - cap_w//2}" y1="{y_wlow}" x2="{cx + cap_w//2}" y2="{y_wlow}" stroke="{self.whisker_color}" stroke-width="0.9" />')

                    # Outliers
                    if self.show_outliers:
                        outliers = clean[(clean < whisk_low) | (clean > whisk_high)]
                        for o in outliers:
                            oy = vpx(o)
                            or_, og, ob = out_rgb
                            f.write(f'<circle cx="{cx}" cy="{oy}" r="{outlier_r}" fill="rgb({or_},{og},{ob})" />')

                    # Surrounding border for the vertical boxplot span
                    if self.border:
                        pad = max(0, int(self.border_padding))
                        extra = max(0, int(self.whisker_padding))
                        # Include whisker extents in the span and add extra
                        # whisker padding so whiskers don't touch the border.
                        ymin = min(y_q1, y_q3, y_wlow, y_whigh)
                        ymax = max(y_q1, y_q3, y_wlow, y_whigh)
                        inset = pad + extra + self.inner_spacing
                        span_x = x0 - inset
                        span_y = ymin - inset
                        span_w = box_w + (inset * 2)
                        span_h = max(1, (ymax - ymin) + (inset * 2))
                        f.write(f'<rect x="{span_x}" y="{span_y}" width="{span_w}" height="{span_h}" fill="none" stroke="{box_col}" stroke-width="{box_bw}" />')

                else:
                    # Horizontal layout: values mapped along x-axis, box vertically centered in BAR_SIZE
                    box_h = max(2, int(BAR_SIZE * box_w_frac))
                    y0 = int(base_start_y + (BAR_SIZE / 2) - box_h / 2)

                    def vpx_x(v):
                        return int(draw_pos + map_to_px(v) * display_len_px)

                    x_q1 = vpx_x(q1)
                    x_q2 = vpx_x(q2)
                    x_q3 = vpx_x(q3)
                    x_wlow = vpx_x(whisk_low)
                    x_whigh = vpx_x(whisk_high)

                    br, bg, bb = box_rgb
                    f.write(f'<rect x="{min(x_q1,x_q3)}" y="{y0}" width="{abs(x_q3 - x_q1)}" height="{box_h}" fill="rgb({br},{bg},{bb})" fill-opacity="0.9" stroke="{self.whisker_color}" stroke-width="0.8" />')
                    # Median
                    mx = x_q2
                    f.write(f'<line x1="{mx}" y1="{y0}" x2="{mx}" y2="{y0+box_h}" stroke="{self.whisker_color}" stroke-width="1.2" />')
                    # Whiskers
                    cy = int(y0 + box_h/2)
                    f.write(f'<line x1="{x_q3}" y1="{cy}" x2="{x_whigh}" y2="{cy}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                    f.write(f'<line x1="{x_q1}" y1="{cy}" x2="{x_wlow}" y2="{cy}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                    # Caps
                    cap_h = max(2, int(box_h * 0.6))
                    f.write(f'<line x1="{x_whigh}" y1="{cy - cap_h//2}" x2="{x_whigh}" y2="{cy + cap_h//2}" stroke="{self.whisker_color}" stroke-width="0.9" />')
                    f.write(f'<line x1="{x_wlow}" y1="{cy - cap_h//2}" x2="{x_wlow}" y2="{cy + cap_h//2}" stroke="{self.whisker_color}" stroke-width="0.9" />')

                    if self.show_outliers:
                        outliers = clean[(clean < whisk_low) | (clean > whisk_high)]
                        for o in outliers:
                            ox = vpx_x(o)
                            or_, og, ob = out_rgb
                            f.write(f'<circle cx="{ox}" cy="{cy}" r="{outlier_r}" fill="rgb({or_},{og},{ob})" />')

                    # Surrounding border for horizontal boxplot span (per-block)
                    if self.border:
                        pad = max(0, int(self.border_padding))
                        extra = max(0, int(self.whisker_padding))
                        xmin = min(x_q1, x_q3, x_wlow, x_whigh)
                        xmax = max(x_q1, x_q3, x_wlow, x_whigh)
                        # Update overall extents for the whole annotation band
                        try:
                            overall_xmin = min(overall_xmin, xmin)
                            overall_xmax = max(overall_xmax, xmax)
                            overall_ymin = min(overall_ymin, y0)
                            overall_ymax = max(overall_ymax, y0 + box_h)
                        except NameError:
                            overall_xmin = xmin
                            overall_xmax = xmax
                            overall_ymin = y0
                            overall_ymax = y0 + box_h
                        # Draw per-span inner border (pad only)
                        inset = pad + self.inner_spacing
                        span_x = xmin - inset
                        span_y = y0 - inset
                        span_w = max(1, (xmax - xmin) + (inset * 2))
                        span_h = box_h + (inset * 2)
                        f.write(f'<rect x="{span_x}" y="{span_y}" width="{span_w}" height="{span_h}" fill="none" stroke="{box_col}" stroke-width="{box_bw}" />')

                # advance draw_pos
                draw_pos += display_len_px + gap_at(gap_pixels,slice_index)

            # Label text at the right side of the boxplot band
            if direction in ['down', 'bottom']:
                total_w = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds])
                gap_total = (total_slice_gap(slice_gaps(renderer,'column'),len(renderer.col_breaks))) if hasattr(renderer, 'col_breaks') else 0
                total_w += gap_total
                text_x = int(start_x + total_w + 10)
                avail_px = max(300, (_canvas_w(renderer) or 3000) - text_x - 40)
                t = _truncate_text(str(display_name), avail_px, fontsize)
                label_y = int(base_start_y + BAR_SIZE / 2)
                f.write(f'<text x="{text_x}" y="{label_y}" font-family="Arial" font-size="{fontsize}" text-anchor="start" dominant-baseline="middle">{_escape_xml(t)}</text>')

            # step cursor for next annotation column
            step = BAR_SIZE + getattr(renderer, '_annot_gap_px', 5)
            if direction in ['up', 'left']: current_cursor -= step
            else:                           current_cursor += step
