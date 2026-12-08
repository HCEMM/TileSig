import numpy as np
import pandas as pd
import cv2
import base64
import io
import gc
import os
import time
from concurrent.futures import ThreadPoolExecutor
from scipy.cluster.hierarchy import linkage, dendrogram, leaves_list, fcluster
from sklearn.cluster import MiniBatchKMeans
from matplotlib.colors import LinearSegmentedColormap, to_rgb

import fastcluster
import bottleneck as bn
import numexpr as ne
import re
import colorsys

MAX_DENDRO_GENES = 3000

# Guaranteed white margin on the top and left edges, as a fraction of the
# final canvas size. Ensures content is never flush against the border.
EDGE_MARGIN_FRAC = 0.02

# Scale applied to the auto-sized scoring colorbar and its labels (1.0 = the
# colorbar and its text grow with the same auto scale as the legend text).
SCORING_AUTO_SCALE = 1.0

# Divisor turning the physical heatmap size into a font reference for the
# global (legend / scoring) auto scale. Larger = smaller text on big canvases.
PHYS_FONT_DIVISOR = 110.0

# Auto font size = BASE + GAIN * ln(1 + ref / HALF). Logarithmic growth: text
# grows quickly for small heatmaps but flattens out on very large ones, so a
# blown-up autoscaled matrix does not get absurdly large labels.
AUTO_FONT_BASE = 8.0
AUTO_FONT_GAIN = 16.0
AUTO_FONT_HALF = 8.0

# Auto annotation band thickness as a multiple of the auto font size. Bands
# (and the text drawn on them) therefore grow together with the heatmap.
ANNOT_HEIGHT_RATIO = 1.6
ANNOT_HEIGHT_MIN = 8
# ...but never thinner than this multiple of the adjacent cell size, so bands
# stay visible next to large (autoscaled) cells.
ANNOT_HEIGHT_CELL_FACTOR = 1.3
# ...and never thinner than this fraction of the heatmap's shorter side, so
# large dense matrices (small cells, e.g. 2000x2000) still get chunky,
# readable bands instead of hairlines.
ANNOT_HEIGHT_PHYS_FRAC = 0.02

# Border widths grow with the rendered cell size above this reference (below it
# they stay at the configured value, so small/dense heatmaps are unchanged).
# NOTE: borders are intentionally NOT scaled with the physical canvas size —
# only with the cell size — so large dense matrices keep thin borders.
BORDER_CELL_REF = 28.0
BORDER_SCALE_MAX = 5.0

# Gaps (cluster gaps and the gap between annotation columns) also grow with the
# cell size above this reference; below it they keep their configured value.
GAP_CELL_REF = 24.0
# ...and with the physical heatmap size (see BORDER_PHYS_REF).
GAP_PHYS_REF = 1400.0
GAP_SCALE_MAX = 5.0
ANNOT_GAP_BASE = 5


def _available_ram_bytes():
    """Best-effort free RAM in bytes (psutil if available, else conservative)."""
    try:
        import psutil
        return int(psutil.virtual_memory().available)
    except Exception:
        return 8 * 1024 ** 3


def _fast_linkage(data, method='ward'):
    """Exact hierarchical linkage, preferring ``fastcluster.linkage``.

    ``fastcluster.linkage`` works on stored distances and is ~5x faster than
    ``linkage_vector`` (which is memory-saving but slow), so we use it whenever
    the condensed distance matrix is expected to fit in RAM.  For very large
    ``n`` (or non-ward methods) we fall back to the memory-saving path.
    """
    from scipy.sparse import issparse
    if issparse(data):
        # fastcluster requires a dense observation array. Keep the same method,
        # but reject an unsafe dense conversion before allocating it.
        observations,features=data.shape
        dense_buffers=2*max(data.dtype.itemsize,8)+8
        workspace=dense_buffers*observations*features+3*8*observations*(observations-1)//2
        if workspace>_available_ram_bytes()*.5:
            raise ValueError(f'sparse hierarchical dense/distance memory estimate {workspace:,} bytes exceeds available memory budget; supply a tree or explicitly choose a suitable existing clustering method')
        data=data.toarray()
    n = data.shape[0]
    if n < 2:
        return fastcluster.linkage(data, method=method, metric='euclidean')
    need = (n * (n - 1) // 2) * 8  # condensed float64 distance matrix
    if need <= _available_ram_bytes() * 0.5:
        try:
            return fastcluster.linkage(data, method=method, metric='euclidean')
        except MemoryError:
            pass
    # Memory-saving fallback: linkage_vector only supports ward/single.
    if method in ('ward', 'single'):
        return fastcluster.linkage_vector(data, method=method)
    from scipy.spatial.distance import pdist
    D = pdist(data, metric='euclidean')
    return fastcluster.linkage(D, method=method)


def _generate_distinct_colors(n,palette=None):
    """Set1 categorical colors, with the native hue generator as extension."""
    from .palettes import discrete_colors
    return discrete_colors(n,palette)

_HAS_CUML = None
def _gpu_hierarchical_clustering(data, n_clusters, method='ward', random_state=None):
    """Deprecated: cuML 25.10 dropped the ``cuml.cluster.hierarchical`` module
    (``AgglomerativeClustering`` only supports single linkage), so GPU Ward is
    now provided by :func:`tilesig.gpu_bridge.gpu_linkage`, which
    computes exact pairwise distances on the GPU and runs the merge on the CPU.

    Kept as a no-op for backwards compatibility.
    """
    return None, None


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



class ClusterMapPlotter:
    def __init__(
        self,
        df=None,
        config=None,
        df_filter=None,
        annotations=None,
        row_cluster_map=None,
        col_cluster_map=None,
        **kwargs
    ):
        """Initialize ClusterMapPlotter for heatmap generation.

        Parameters
        ----------
        df : pd.DataFrame
            Expression matrix (genes × samples).
        config : HeatmapConfig, optional
            Configuration object. Explicit keyword arguments override config.
        df_filter : list, optional
            Filter rows to specific samples/conditions.
        annotations : list, optional
            List of SimpleAnnotation / ExpressionAnnotation objects.
        row_cluster_map, col_cluster_map : dict/Series/DataFrame, optional
            User-provided cluster assignments.
        **kwargs
            Any HeatmapConfig field can be passed as keyword argument.
            See ``HeatmapConfig`` for the full list.
        """
        # Merge: config defaults → explicit kwargs (kwargs win)
        if config is not None:
            from .config import HeatmapConfig
            from dataclasses import asdict
            cfg_dict = asdict(config)
            cfg_dict.update(kwargs)
            kwargs = cfg_dict
            self.cfg = config
        else:
            self.cfg = None

        retired = {'interactive', 'interactive_max_cells', 'interactive_precision', 'interactive_fontsize'} & set(kwargs)
        if retired:
            raise TypeError('Unsupported heatmap option(s): ' + ', '.join(sorted(retired)))

        from .options import resolve_options
        kwargs = resolve_options(kwargs)
        from .appearance import initialize
        from .palettes import _DEFAULT_HEATMAP_PALETTE
        initialize(self, kwargs)
        visual_defaults = ({'show_rownames': True, 'show_colnames': True,
                            'cmap': _DEFAULT_HEATMAP_PALETTE,
                            'cluster_border_width': 0}
                           if self.style == 'complexheatmap' else {})

        # Helper: get with default (matching old signature defaults)
        def _get(key, default=None):
            value = kwargs.get(key)
            return visual_defaults.get(key, default) if value is None else value

        # Save data
        if df is None:
            raise ValueError("Data (df) is required.")

        self.df = df
        self.raw_matrix = df
        self.df_filter = df_filter

        # Save configuration parameters
        self.col_split = _get('col_split')
        self.row_split = _get('row_split')
        self.row_cluster = _get('row_cluster', True)
        self.col_cluster = _get('col_cluster', True)
        self.row_dendro = _get('row_dendro', True)
        self.col_dendro = _get('col_dendro', True)
        from .ordering_policy import initialize as initialize_ordering
        initialize_ordering(self,kwargs)
        self.split_dendrogram = kwargs.get('split_dendrogram', 'groups')
        if not isinstance(self.split_dendrogram, str) or self.split_dendrogram not in ('groups', 'full'):
            raise ValueError("split_dendrogram must be 'groups' or 'full'")
        self.dendro_power = max(0.0, min(1.0, _get('dendro_power', 1.0)))
        self.row_cluster_map = row_cluster_map
        self.col_cluster_map = col_cluster_map
        self._explicit_tree_axes={axis for axis in ('row','col')
            if (getattr(self,axis+'_split')==1 and getattr(self,axis+'_cluster_map') is None
                and getattr(self,axis+'_cluster')) or kwargs.get(axis+'_linkage_input') is not None}

        self._base_col_gap = max(1, int(_get('col_split_gap', 0.5) * 10))
        self._base_row_gap = max(1, int(_get('row_split_gap', 0.5) * 10))
        self.col_gap_pixels = self._base_col_gap
        self.row_gap_pixels = self._base_row_gap
        self._gap_scale = 1.0
        self._annot_gap_px = ANNOT_GAP_BASE

        self.label = _get('label', 'values')
        self.show_rownames = _get('show_rownames', False)
        self.show_colnames = _get('show_colnames', False)
        self.cmap = _get('cmap', 'seismic')
        self.vmin = _get('vmin')
        self.vmax = _get('vmax')

        self.heatmap_element_border = bool(_get('heatmap_element_border', False))
        self.heatmap_element_border_color = _get('heatmap_element_border_color', '#000000')
        try:
            self.heatmap_element_border_width = float(_get('heatmap_element_border_width', 0.5))
        except Exception:
            self.heatmap_element_border_width = 0.5
        try:
            self.cluster_border_width = float(_get('cluster_border_width', 1))
        except Exception:
            self.cluster_border_width = 1
        self.show_cluster_labels = bool(_get('show_cluster_labels', False))
        _cfs = _get('cluster_label_fontsize')
        self.cluster_label_fontsize = None if _cfs is None else int(_cfs)

        self.center = None
        self.z_score = _get('z_score', True)
        self.z_score_size = _get('z_score_size')
        self.symmetric = bool(_get('symmetric', True))
        self.rasterized = _get('rasterized')
        self.png_compression = _get('png_compression')
        self.output_width = _get('output_width', 3000)
        self.autoscale = bool(_get('autoscale', False))
        self.autoscale_max_width = max(1, int(_get('autoscale_max_width', 10000)))
        self.aspect_ratio = self._parse_aspect_ratio(_get('aspect_ratio', 0.75))

        self.row_compression = max(1, int(_get('row_compression', 1)))
        self.col_compression = max(1, int(_get('col_compression', 1)))
        self.row_fontsize = _get('row_fontsize')
        self.col_fontsize = _get('col_fontsize')
        self.legend_fontsize = _get('legend_fontsize')
        self.scoring_fontsize = _get('scoring_fontsize')
        # Auto font scaling: every text element without an explicit size is
        # scaled from the rendered cell size so a bigger heatmap gets bigger
        # text. ``_font_ref`` is set from the actual cell sizes in
        # ``_compute_layout``; the defaults here only apply before layout.
        self._font_ref = 12.0
        self._font_min = 10.0
        self._border_scale = 1.0
        self._cell_w = 1
        self._cell_h = 1
        self.random_state = _get('random_state')
        self.cluster_method = _get('cluster_method', 'auto')
        self.use_sparse = _get('use_sparse')
        self.kmeans_batch_size = _get('kmeans_batch_size')
        self.n_pcs = _get('n_pcs')
        # GPU (WSL bridge): exact distances on GPU, CPU merge. None = auto.
        self.use_gpu = _get('use_gpu')
        self.render_backend = _get('render_backend', 'cpu')
        if self.render_backend not in ('cpu', 'cpu_tiled', 'cuda'):
            raise ValueError("render_backend must be 'cpu', 'cpu_tiled' or 'cuda'")
        self.render_report = dict(requested=self.render_backend, gpu_tiles=0, cpu_tiles=0, fallback_reason=None)
        if self.render_backend == 'cuda' and self.style == 'legacy':
            self.render_report['fallback_reason'] = 'legacy style uses the existing CPU renderer'
        self.gpu_min_items = max(100, int(_get('gpu_min_items', 5000)))
        self.gpu_min_work = float(_get('gpu_min_work', 3e10))
        kn = _get('kmeans_n_init', 'auto')
        if kn == 'auto':
            self.kmeans_n_init = 1
        else:
            self.kmeans_n_init = max(1, int(kn))
        self.z_clip_percentile = max(0, float(_get('z_clip_percentile', 1)))
        self.cluster_order = _get('cluster_order')
        self.row_cluster_order = _get('row_cluster_order')
        self.col_cluster_order = _get('col_cluster_order')
        self.cluster_dendrogram = _get('cluster_dendrogram', True)
        self.dendrogram_mode = _get('dendrogram_mode', 'hierarchical')
        self.reverse_columns = bool(_get('reverse_columns', False))

        # Internal variables for clustering results
        self._matrix_sorted = None
        self._row_order = None
        self._col_order = None
        self._limit = 0
        self.row_linkage = None
        self.col_linkage = None
        self.row_breaks = []
        self.col_breaks = []

        # Separate annotations by side
        self.top_annotations = []
        self.bottom_annotations = []
        self.left_annotations = []
        self.right_annotations = []

        input_list = annotations if annotations is not None else []
        if not isinstance(input_list, list):
            input_list = [input_list]

        for ha in input_list:
            side = getattr(ha, 'side', 'top')
            if side == 'top':
                self.top_annotations.append(ha)
            elif side == 'bottom':
                self.bottom_annotations.append(ha)
            elif side == 'left':
                self.left_annotations.append(ha)
            elif side == 'right':
                self.right_annotations.append(ha)
            else:
                print(f" [!] WARNING: Unknown side: '{side}'. Adding to 'top'.")
                self.top_annotations.append(ha)

        self.all_annotations = (
            self.top_annotations +
            self.bottom_annotations +
            self.left_annotations +
            self.right_annotations
        )

    @property
    def rasterized(self):
        """Use a raster body; an unset value selects by matrix size in native style."""
        if self._rasterized_option is not None:
            return self._rasterized_option
        if self.style != 'complexheatmap':
            return False
        if (getattr(self, '_r_raster_quality', 1) != 1
                or getattr(self, '_r_raster_reducer', False) is not False
                or self.render_backend == 'cuda'):
            return True
        from .r_raster import raster_by_shape
        return raster_by_shape(self.df.shape)

    @rasterized.setter
    def rasterized(self, value):
        self._rasterized_option = bool(value) if isinstance(value, (bool, np.bool_)) else value

    @classmethod
    def from_source(cls,source,**kwargs):
        """Explicit bounded-source entry point; existing DataFrame path is unchanged."""
        from .source_render import SourceHeatmap
        return SourceHeatmap(source,**kwargs)

    def _parse_aspect_ratio(self, ar):
        """
        Parse an aspect specification and return height/width (float).

        Supported inputs:
        - float (already height/width)
        - tuple/list (width, height)
        - string like '3:4' or '16x9' (interpreted as width:height)
        - string with orientation, e.g. '16:9 portrait' or '16:9 landscape'
        If orientation is provided, the ratio will be flipped to match.
        """
        if ar is None:
            return None
        # Numeric
        if isinstance(ar, (int, float)):
            try:
                return float(ar)
            except Exception:
                return None

        # Tuple / list: interpret as (width, height)
        if isinstance(ar, (tuple, list)) and len(ar) == 2:
            try:
                w, h = float(ar[0]), float(ar[1])
                return h / w if w != 0 else None
            except Exception:
                return None

        # String parsing
        if isinstance(ar, str):
            s = ar.strip().lower()
            orient = None
            if any(tok in s for tok in ("portrait", "p")):
                orient = 'portrait'
            if any(tok in s for tok in ("landscape", "l")):
                orient = 'landscape'

            # Find width:height like '16:9' or '4x3'
            m = re.search(r"(\d+(?:\.\d+)?)\s*[:x]\s*(\d+(?:\.\d+)?)", s)
            if m:
                w = float(m.group(1))
                h = float(m.group(2))
                # If orientation specified, enforce it
                if orient == 'portrait' and h < w:
                    w, h = h, w
                if orient == 'landscape' and w < h:
                    w, h = h, w
                return h / w if w != 0 else None

            # If only orientation words were provided, return common defaults
            if orient == 'portrait':
                return 4.0 / 3.0
            if orient == 'landscape':
                return 3.0 / 4.0

        return None

    def _auto_font(self, explicit=None, ref=None):
        """Resolve a text size.

        An explicit size always wins (it is never rescaled). Otherwise the font
        is auto-scaled from the rendered cell size (``ref``), so a bigger
        heatmap yields bigger text. ``ref`` defaults to a global reference that
        combines both cell dimensions.
        """
        if self.style == 'complexheatmap':
            return float(explicit) if explicit is not None else self._appearance.pt(10)
        if explicit is not None:
            try:
                return int(explicit)
            except (TypeError, ValueError):
                pass
        r = self._font_ref if ref is None else float(ref)
        if not r or r <= 0:
            r = float(self._font_ref)
        size = AUTO_FONT_BASE + AUTO_FONT_GAIN * float(np.log1p(r / AUTO_FONT_HALF))
        return max(int(self._font_min), int(round(size)))

    def _scale_border(self, width):
        """Scale a border/stroke width with the rendered heatmap scale.

        Small/dense heatmaps keep their configured width (factor 1); heatmaps
        with large cells get proportionally thicker borders.

        The result is rounded to a WHOLE number of pixels: a fractional stroke
        (e.g. 1.28) looks fine anti-aliased in an SVG viewer but the raster
        back-end snaps it half a pixel off the cell grid, which shows up as
        "half rows" along the borders in PNG/JPG/TIFF.
        """
        try:
            w = float(width)
        except (TypeError, ValueError):
            return width
        if w <= 0:
            return 0
        return max(1, int(round(w * float(self._border_scale))))

    def _resolve_border_width(self, explicit):
        """Resolve an annotation border width (scaled, whole pixels).

        ``None`` means "use the heatmap element border width", so annotation
        borders match the heatmap by default.  Like :meth:`_scale_border` the
        value is rounded to whole pixels so raster output stays crisp.
        """
        w = self.heatmap_element_border_width if explicit is None else explicit
        try:
            w = float(w)
        except (TypeError, ValueError):
            w = 0.5
        if w <= 0:
            return 0
        return max(1, int(round(w * float(self._border_scale))))

    def _auto_annot_height(self, ha=None):
        """Auto band thickness for annotations that do not set ``height``.

        Paired with the auto font so the band and its label grow together.
        An annotation type may request a larger factor via its class attribute
        ``auto_height_ratio`` (e.g. barplots/boxplots get more room). The band
        is also never thinner than the adjacent cell size (times a small
        factor), so it stays clearly visible next to large autoscaled cells.
        """
        if self.style == 'complexheatmap':
            from .annotation import SimpleAnnotation
            if ha is not None and hasattr(ha,'_fixed_height_mm'):return self._appearance.mm(ha._fixed_height_mm)
            if ha is not None and hasattr(ha,'_preferred_thickness'):return float(ha._preferred_thickness(self))
            return self._appearance.mm(getattr(ha,'_default_height_mm',5 if ha is None or isinstance(ha,SimpleAnnotation) else 10))
        ratio = getattr(ha, 'auto_height_ratio', None) if ha is not None else None
        if ratio is None:
            ratio = ANNOT_HEIGHT_RATIO
        font_h = self._auto_font(None) * ratio

        side = getattr(ha, 'side', None) if ha is not None else None
        if side in ('top', 'bottom'):
            cell = self._cell_h
        elif side in ('left', 'right'):
            cell = self._cell_w
        else:
            cell = max(self._cell_w, self._cell_h)
        cell_h = cell * ANNOT_HEIGHT_CELL_FACTOR

        # Physical lower bound: on a large canvas even 1-2px cells must not
        # produce a hairline band, so scale with the shorter heatmap side too.
        phys_h = getattr(self, '_phys_short', 0) * ANNOT_HEIGHT_PHYS_FRAC

        return max(ANNOT_HEIGHT_MIN, int(round(max(font_h, cell_h, phys_h))))

    def _annot_height(self, ha):
        """Resolve an annotation's band thickness (explicit wins, else auto)."""
        h = getattr(ha, 'height', None)
        return int(h) if h is not None else self._auto_annot_height(ha)

    def _scoring_geometry(self):
        """Return the scoring colorbar geometry.

        The bar and its text scale with the heatmap (times the explicit
        ``z_score_size`` zoom). The auto scale is deliberately damped
        (``SCORING_AUTO_SCALE``) so the colorbar does not dominate a large
        canvas. An explicit ``scoring_fontsize`` is used verbatim for the text
        and never rescaled.
        """
        zoom = float(self.z_score_size) if self.z_score_size is not None and self.z_score_size > 0 else 1.0
        auto = self._auto_font(None, ref=self._font_ref)
        ratio = max(0.5, (auto / 12.0) * SCORING_AUTO_SCALE) * zoom
        if self.scoring_fontsize is not None:
            font_size = max(1, int(self.scoring_fontsize * zoom))
        else:
            font_size = max(int(self._font_min), int(round(ratio * 12)))
        bar_width = max(1, int(50 * ratio))
        bar_height = max(1, int(256 * ratio))
        spacing = int(20 * ratio)
        return font_size, bar_width, bar_height, spacing, ratio

    def _reorder_clusters_by_mean(self, data, axis='row'):
        """Reorder cluster blocks only (between-block ordering).
        
        For cluster_order modes 'avg'/'median'/'min'/'max' (with optional _asc/_desc):
        sort blocks by aggregate expression.
        
        For 'cluster_between_groups': hierarchically cluster the mean profile
        of each block and use dendrogram leaf order.
        
        Axis-specific override: row_cluster_order / col_cluster_order takes
        precedence over the general cluster_order."""
        raw = self.row_cluster_order if axis == 'row' else self.col_cluster_order
        if raw is None:
            raw = self.cluster_order
        if raw is None or raw == 'dendrogram':
            return
        if raw.endswith('_desc'):
            base_mode = raw[:-5]
            descending = True
        elif raw.endswith('_asc'):
            base_mode = raw[:-4]
            descending = False
        else:
            base_mode = raw
            descending = False
        if base_mode not in ('avg', 'median', 'min', 'max', 'cluster_between_groups'):
            return

        if axis == 'row':
            order = self._row_order
            labels_arr = getattr(self, '_row_cluster_labels', None)
        else:
            order = self._col_order
            labels_arr = getattr(self, '_col_cluster_labels', None)

        if labels_arr is None or len(labels_arr) == 0:
            return

        labels_in_order = labels_arr
        factorized = pd.factorize(labels_in_order)[0]
        break_mask = np.diff(factorized) != 0
        breaks = np.where(break_mask)[0] + 1
        if len(breaks) == 0:
            return
        bounds = self._get_bounds(len(order), breaks)
        n_clusters = len(breaks) + 1

        if base_mode == 'cluster_between_groups':
            # -- Between-groups ordering --
            # For hierarchical methods (linkage exists), the dendrogram leaf order
            # already gives the optimal between-block order — skip re-clustering.
            if axis == 'row' and getattr(self, 'row_linkage', None) is not None:
                sorted_idx = np.arange(n_clusters)
            elif axis == 'col' and getattr(self, 'col_linkage', None) is not None:
                sorted_idx = np.arange(n_clusters)
            else:
                # Non-hierarchical: use correlation distance + average linkage
                # for better block ordering than Euclidean + Ward.
                from scipy.spatial.distance import pdist
                profiles = []
                for s, e in bounds:
                    idxs = order[s:e]
                    if axis == 'row':
                        block = data[idxs]
                        profile_axis = 0
                    else:
                        block = data[:, idxs]
                        profile_axis = 1
                    profiles.append(np.mean(block, axis=profile_axis))
                profile_matrix = np.array(profiles)
                if n_clusters >= 3:
                    D = pdist(profile_matrix, metric='correlation')
                    z_link = fastcluster.linkage(D, method='average')
                    sorted_idx = leaves_list(z_link)
                elif n_clusters == 2:
                    D = pdist(profile_matrix, metric='correlation')
                    z_link = fastcluster.linkage(D, method='average')
                    sorted_idx = leaves_list(z_link)
                else:
                    sorted_idx = np.array([0])
        else:
            if axis == 'row':
                slice_data = data[order]
            else:
                slice_data = data[:, order]

            agg = np.empty(n_clusters)
            for i in range(n_clusters):
                s, e = bounds[i]
                block = slice_data[s:e] if axis == 'row' else slice_data[:, s:e]
                if base_mode == 'avg':
                    agg[i] = np.mean(block)
                elif base_mode == 'median':
                    agg[i] = np.median(block)
                elif base_mode == 'min':
                    agg[i] = np.min(block)
                elif base_mode == 'max':
                    agg[i] = np.max(block)

            sorted_idx = np.argsort(agg)
            if descending:
                sorted_idx = sorted_idx[::-1]

        # Build new order: reorder blocks (within-block order kept as-is for now)
        new_order = []
        new_breaks = []
        for ci, si in enumerate(sorted_idx):
            s, e = bounds[si]
            idxs = order[s:e]
            new_order.extend(idxs)
            if ci < n_clusters - 1:
                new_breaks.append(len(new_order))

        if axis == 'row':
            self._row_order = np.array(new_order)
            self.row_breaks = new_breaks
        else:
            self._col_order = np.array(new_order)
            self.col_breaks = new_breaks

    def _gpu_enabled(self, n, d):
        """Whether the WSL GPU bridge should be used for an n x d matrix.

        ``use_gpu=True`` forces the GPU path; ``use_gpu=False`` disables it;
        ``use_gpu=None`` (auto) applies the size heuristic.
        """
        if self.use_gpu is False:
            return False
        if self.use_gpu is True:
            return True
        return (n >= self.gpu_min_items and (n * n * d) >= self.gpu_min_work)

    def _reorder_within_clusters(self, data, axis='row'):
        """Within each cluster block, run ordering for item ordering.
        Supports multiple modes controlled by self.dendrogram_mode:
          - 'hierarchical'    : fastcluster.linkage on full block data
          - 'pca_hierarchical': PCA 50 → fastcluster.linkage
          - 'avg'             : sort by mean expression per block
          - 'median'          : sort by median expression per block
        Blocks are processed in parallel via ThreadPoolExecutor."""
        if axis == 'row':
            order = self._row_order
            breaks = getattr(self, 'row_breaks', None)
        else:
            order = self._col_order
            breaks = getattr(self, 'col_breaks', None)

        if breaks is None or len(breaks) == 0:
            return

        bounds = self._get_bounds(len(order), breaks)
        mode = self.dendrogram_mode

        def _order_block(ci, s, e):
            idxs = order[s:e]
            block_len = e - s
            if block_len < 2:
                return list(idxs)
            if axis == 'row':
                block_data = data[idxs]
            else:
                block_data = data[:, idxs].T

            if mode == 'pca_hierarchical':
                from sklearn.decomposition import PCA
                n_comp = min(50, block_data.shape[0] - 1, block_data.shape[1] - 1)
                if n_comp >= 2:
                    pca = PCA(n_components=n_comp, random_state=self.random_state)
                    block_reduced = pca.fit_transform(block_data)
                    Z = None
                    if self._gpu_enabled(*block_reduced.shape):
                        from .gpu_bridge import gpu_linkage
                        Z = gpu_linkage(block_reduced, method='ward')
                    if Z is None:
                        Z = fastcluster.linkage(block_reduced, method='ward', metric='euclidean')
                else:
                    Z = fastcluster.linkage(block_data, method='ward', metric='euclidean')
                from .r_cluster_controls import reorder_tree
                source_ids=getattr(self,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids')
                Z=reorder_tree(self,Z,axis,np.asarray(source_ids)[idxs])
                leaf_order = leaves_list(Z)

            elif mode == 'avg':
                if hasattr(block_data, 'toarray'):
                    vals = np.asarray(block_data.mean(axis=1)).ravel()
                else:
                    vals = bn.nanmean(block_data, axis=1)
                leaf_order = np.argsort(vals, kind='stable')

            elif mode == 'median':
                if hasattr(block_data, 'toarray'):
                    vals = np.median(block_data.toarray(), axis=1)
                else:
                    vals = bn.nanmedian(block_data, axis=1)
                leaf_order = np.argsort(vals, kind='stable')

            else:  # 'hierarchical' (default)
                Z = None
                if self._gpu_enabled(*block_data.shape):
                    from .gpu_bridge import gpu_linkage
                    Z = gpu_linkage(block_data, method='ward')
                if Z is None:
                    Z = fastcluster.linkage(block_data, method='ward', metric='euclidean')
                from .r_cluster_controls import reorder_tree
                source_ids=getattr(self,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids')
                Z=reorder_tree(self,Z,axis,np.asarray(source_ids)[idxs])
                leaf_order = leaves_list(Z)

            return [idxs[i] for i in leaf_order]

        from concurrent.futures import ThreadPoolExecutor, as_completed
        with ThreadPoolExecutor(max_workers=None) as pool:
            futures = {pool.submit(_order_block, ci, s, e): ci
                       for ci, (s, e) in enumerate(bounds)}
            results = {}
            for f in as_completed(futures):
                results[futures[f]] = f.result()

        new_order = []
        new_breaks = []
        for ci in sorted(results):
            new_order.extend(results[ci])
            if ci < len(bounds) - 1:
                new_breaks.append(len(new_order))

        if axis == 'row':
            self._row_order = np.array(new_order)
        else:
            self._col_order = np.array(new_order)

    def _compute_layout(self):
        """
        Run clustering + annotation syncing and compute all layout geometry.
        Returns a dict shared by the SVG and PDF writers, or None when empty.
        """
        if self.style == 'complexheatmap':
            from .appearance import compute_layout
            return compute_layout(self)
        # Perform clustering
        self._compute_clustering()

        # Flatten clustering order arrays (handles multi-dimensional indexing)
        if self._col_order is None:
            self._col_order = np.arange(self._matrix_sorted.shape[1])
        else:
            self._col_order = np.array(self._col_order).ravel().astype(int)

        if self._row_order is None:
            self._row_order = np.arange(self._matrix_sorted.shape[0])
        else:
            self._row_order = np.array(self._row_order).ravel().astype(int)

        # Synchronize annotations with sorted column/row order
        t_annot_cols_start = time.time()
        for i, ha in enumerate(self.top_annotations + self.bottom_annotations):
            if ha.df is not None:
                if len(ha.df) == len(self._col_order):
                    ha.df = ha.df.iloc[self._col_order].reset_index(drop=True)
        t_annot_cols_end = time.time()
        print(f" [BENCH] annotation columns reindex time: {t_annot_cols_end - t_annot_cols_start:.4f}s")

        t_annot_rows_start = time.time()
        for i, ha in enumerate(self.left_annotations + self.right_annotations):
            if ha.df is not None:
                if len(ha.df) == len(self._row_order):
                    ha.df = ha.df.iloc[self._row_order].reset_index(drop=True)
        t_annot_rows_end = time.time()
        print(f" [BENCH] annotation rows reindex time: {t_annot_rows_end - t_annot_rows_start:.4f}s")

        # Calculate cell sizes
        n_rows, n_cols = self._matrix_sorted.shape
        if n_cols == 0 or n_rows == 0:
            print(" [ERROR] Heatmap is empty (0 rows or 0 cols)!")
            return None

        if self.autoscale:
            # Start at 1 px per cell and stretch one axis to approach the
            # requested height-to-width ratio. Stretch rows for wide matrices
            # and columns for tall matrices.
            #
            # Scale proportionally by an integer factor to reach the minimum
            # `output_width` (e.g. 3,000 × 3,000 becomes 6,000 × 6,000 when
            # output_width is 4,000). The `autoscale_max_width` is an upper bound.
            ar = self.aspect_ratio if self.aspect_ratio else 1.0
            max_w = self.autoscale_max_width

            # 1) Start with 1 px per cell and stretch a single axis.
            if n_rows <= ar * n_cols:      # Wide matrix: stretch the rows.
                cell_w = 1
                cell_h = max(1, int(round(ar * n_cols / n_rows)))
            else:                          # Tall matrix: stretch the columns.
                cell_w = max(1, int(round(n_rows / (ar * n_cols))))
                cell_h = 1

            # 2) Scale proportionally by an integer to reach output_width.
            base_w = n_cols * cell_w
            if base_w < self.output_width:
                k = -(-self.output_width // base_w)  # Ceiling division
                k = max(1, min(k, max(1, max_w // base_w)))
                cell_w *= k
                cell_h *= k

            # 3) Enforce the maximum width.
            if n_cols * cell_w > max_w:
                cell_w = max(1, max_w // n_cols)
                cell_h = max(1, int(round(ar * n_cols * cell_w / n_rows)))

            self.output_width = max(1, n_cols * cell_w)
        else:
            cell_w = max(1, int(round(self.output_width / n_cols)))
            # Protect aspect ratio
            desired_h = (n_cols * cell_w * self.aspect_ratio) / n_rows
            cell_h = max(1, int(round(desired_h)))

        cell_ref = (cell_w + cell_h) / 2.0
        self._cell_w = cell_w
        self._cell_h = cell_h

        # Approximate physical size of the heatmap body (gaps are negligible for
        # this). Used together with the cell size so that large dense matrices
        # (tiny cells but a huge canvas, e.g. 2000x2000) also get thicker
        # borders, wider gaps and chunkier annotation bands instead of
        # collapsing to the "small heatmap" floor.
        phys_ref = min(n_rows * cell_h, n_cols * cell_w)
        self._phys_short = phys_ref

        # Border widths scale up with the cell size (never below 1.0 factor).
        # Deliberately independent of the physical canvas size so large dense
        # matrices keep thin borders.
        self._border_scale = max(1.0, min(BORDER_SCALE_MAX, cell_ref / BORDER_CELL_REF))

        # Gaps scale up with the cell size and the physical size as well (never
        # below factor 1.0), so large autoscaled cells do not look glued
        # together. This must happen BEFORE computing the heatmap size so the
        # drawn size matches the layout (otherwise annotations overlap the
        # heatmap).
        self._gap_scale = max(
            1.0,
            min(GAP_SCALE_MAX, max(cell_ref / GAP_CELL_REF, phys_ref / GAP_PHYS_REF)),
        )
        self.col_gap_pixels = max(1, int(round(self._base_col_gap * self._gap_scale)))
        self.row_gap_pixels = max(1, int(round(self._base_row_gap * self._gap_scale)))
        self._annot_gap_px = max(1, int(round(ANNOT_GAP_BASE * self._gap_scale)))

        heatmap_w = (n_cols * cell_w) + (len(self.col_breaks) * self.col_gap_pixels)
        heatmap_h = (n_rows * cell_h) + (len(self.row_breaks) * self.row_gap_pixels)

        # Global reference for auto font scaling (legend, scoring, ...). It uses
        # BOTH the cell size and the physical heatmap size: a heatmap with big
        # cells gets big text, but a physically large heatmap with tiny cells
        # (e.g. autoscaled dense matrices) also gets a sensible minimum instead
        # of collapsing to the floor. Explicit font sizes are never rescaled
        # (see ``_auto_font``).
        phys_ref = ((heatmap_w + heatmap_h) / 2.0) / PHYS_FONT_DIVISOR
        self._font_ref = max(cell_ref, phys_ref)

        # Calculate annotation thicknesses
        def get_thickness(annot_list):
            total = 0
            for ha in annot_list:
                if getattr(ha, 'df', None) is not None:
                    ncols = len(ha.df.columns)
                else:
                    ncols = 1
                total += ncols * (self._annot_height(ha) + self._annot_gap_px)
            return total

        top_h = get_thickness(self.top_annotations)
        bottom_h = get_thickness(self.bottom_annotations)
        left_w = get_thickness(self.left_annotations)
        right_w = get_thickness(self.right_annotations)

        def _max_border_pad(ann_list):
            if not ann_list: return 0
            pads = [getattr(a, 'border_padding', 0) for a in ann_list if getattr(a, 'border', False)]
            pads.append(0)
            return max(pads)

        EXTRA_PAD = 6
        if len(self.top_annotations) > 0:
            top_h += self.col_gap_pixels + _max_border_pad(self.top_annotations) + EXTRA_PAD
        if len(self.bottom_annotations) > 0:
            bottom_h += self.col_gap_pixels + _max_border_pad(self.bottom_annotations) + EXTRA_PAD
        if len(self.left_annotations) > 0:
            left_w += self.row_gap_pixels + _max_border_pad(self.left_annotations) + EXTRA_PAD
        if len(self.right_annotations) > 0:
            right_w += self.row_gap_pixels + _max_border_pad(self.right_annotations) + EXTRA_PAD

        # Margins — reserve dendrogram space only if the dendrogram is actually
        # drawn (linkage available + dendro enabled). The old condition also
        # reserved 200px when only a split existed (e.g. cluster_dendrogram=False),
        # which produced large empty white margins. The base padding is kept small.
        dendro_size = 200
        top_dendro = bool(self.col_linkage is not None and self.col_dendro)
        left_dendro = bool(self.row_linkage is not None and self.row_dendro)
        margin_top = 40 + top_h + (dendro_size if top_dendro else 0)
        margin_left = 50 + left_w + (dendro_size if left_dendro else 0)

        # ------------------------------------------------------------------
        # Text extent estimation — guarantee that labels never get clipped.
        # Uses the same rough char-width heuristic as _truncate_text().
        # ------------------------------------------------------------------
        def _est_text_w(text, fontsize):
            return int(len(str(text)) * max(1, int(fontsize)) * 0.6)

        def _annot_labels(ha):
            # Label texts actually drawn for an annotation band: the column
            # names, or the annotation's own label when it has no DataFrame.
            if getattr(ha, 'df', None) is not None:
                return [str(c) for c in ha.df.columns]
            return [str(getattr(ha, 'label', '') or '')]

        # Raw top annotation band height (without the extra gap/padding)
        raw_top_h = sum(
            len(ha.df.columns) * (self._annot_height(ha) + self._annot_gap_px)
            for ha in self.top_annotations if ha.df is not None
        ) if self.top_annotations else 0

        # --- TOP: rotated cluster labels and right-side annotation labels are
        #     drawn above the heatmap and extend upwards by their text width.
        top_text_h = 0
        if self.show_cluster_labels:
            labels_arr = getattr(self, '_col_cluster_labels', None)
            if labels_arr is not None and len(labels_arr) > 0:
                cl_font = self._auto_font(self.cluster_label_fontsize, ref=cell_w)
                top_text_h = max(
                    top_text_h,
                    max(_est_text_w(l, cl_font) for l in labels_arr),
                )
        for ha in self.right_annotations:
            a_font = self._auto_font(ha.fontsize)
            for cn in _annot_labels(ha):
                top_text_h = max(top_text_h, _est_text_w(cn, a_font))
        margin_top = max(
            margin_top,
            self.row_gap_pixels + raw_top_h + 4 + top_text_h + 10,
        )

        # --- LEFT: top annotation labels are drawn left of the heatmap
        #     (text-anchor="end" at heatmap_x - 10).
        left_text_w = 0
        for ha in self.top_annotations:
            a_font = self._auto_font(ha.fontsize)
            for cn in _annot_labels(ha):
                left_text_w = max(left_text_w, _est_text_w(cn, a_font))
        margin_left = max(margin_left, left_text_w + 20)

        heatmap_x = margin_left
        heatmap_y = margin_top

        # Calculate final canvas size
        leg_w, leg_h = self._get_legend_size()

        # Row/column name space: reserve enough for the actual labels (they are
        # drawn rotated for columns, horizontal for rows), not a fixed 150/100.
        row_names_w = 0
        row_names = getattr(self, 'row_names', None)
        if self.show_rownames and row_names is not None and len(row_names) > 0:
            rn_font = self._auto_font(self.row_fontsize, ref=cell_h)
            row_names_w = max(150, max(_est_text_w(n, rn_font) for n in row_names) + 20)

        col_names_h = 0
        col_names = getattr(self, 'col_names', None)
        if self.show_colnames and col_names is not None and len(col_names) > 0:
            cn_font = self._auto_font(self.col_fontsize, ref=cell_w)
            col_names_h = max(100, max(_est_text_w(n, cn_font) for n in col_names) + 20)

        full_w = int(heatmap_x + heatmap_w + right_w + row_names_w + leg_w + 100)
        full_h = int(heatmap_y + heatmap_h + bottom_h + col_names_h + 200)

        # Scoring/legend extents must be included in the canvas size BEFORE the
        # SVG header / PDF page size is emitted, otherwise the colorbar and the
        # legend get clipped on smaller canvases (e.g. autoscaled big matrices).
        # The extents are computed tightly so no large white margins remain.
        raw_top_h = sum(len(ha.df.columns) * (self._annot_height(ha) + self._annot_gap_px) for ha in self.top_annotations if ha.df is not None) if self.top_annotations else 0
        scoring_top_y = heatmap_y - self.row_gap_pixels - raw_top_h
        scoring_x = heatmap_x + heatmap_w + right_w + row_names_w + 30
        # Same geometry as _write_scoring(): bar + value labels + return value.
        font_size, bar_w, bar_h, _spacing, scoring_ratio = self._scoring_geometry()
        scoring_y = scoring_top_y + int(60 * scoring_ratio) + bar_h + int(12 * scoring_ratio)
        # Right edge: colorbar + the widest "+x.xx" value label (same formatting).
        n_label_chars = 5 if self.z_score else 8
        label_w = int(n_label_chars * font_size * 0.62)
        scoring_right_edge = scoring_x + bar_w + int(10 * scoring_ratio) + label_w
        # Bottom edge: the legend sits below the colorbar (see _write_legend).
        legend_bottom = scoring_y + 60 + leg_h
        if scoring_right_edge > full_w:
            full_w = scoring_right_edge
        if legend_bottom > full_h:
            full_h = legend_bottom

        # --- RIGHT: legend box, bottom-annotation labels and row names must all
        #     stay inside the canvas.
        legend_x = heatmap_x + heatmap_w + right_w + row_names_w + 30
        full_w = max(full_w, int(legend_x + leg_w + 20))
        for ha in self.bottom_annotations:
            a_font = self._auto_font(ha.fontsize)
            for cn in _annot_labels(ha):
                bw = _est_text_w(cn, a_font)
                full_w = max(full_w, int(heatmap_x + heatmap_w + 10 + bw + 20))

        # --- BOTTOM: rotated column names extend below the heatmap.
        if self.show_colnames:
            colnames_y = heatmap_y + heatmap_h + bottom_h + 10
            full_h = max(full_h, int(colnames_y + col_names_h + 20))
        # Left-side annotation labels are rotated and drawn just below the
        # heatmap (to the left of the bottom bands), so reserve their length.
        for ha in self.left_annotations:
            a_font = self._auto_font(ha.fontsize)
            for cn in _annot_labels(ha):
                lw = _est_text_w(cn, a_font)
                full_h = max(full_h, int(heatmap_y + heatmap_h + lw + 30))
        full_h = max(full_h, int(legend_bottom + 20))

        # ------------------------------------------------------------------
        # Guaranteed white margin on the top and left edges: shift all content
        # right/down and grow the canvas so nothing is flush to the border.
        # ------------------------------------------------------------------
        pad_x = int(full_w * EDGE_MARGIN_FRAC / (1.0 - EDGE_MARGIN_FRAC))
        pad_y = int(full_h * EDGE_MARGIN_FRAC / (1.0 - EDGE_MARGIN_FRAC))
        heatmap_x += pad_x
        heatmap_y += pad_y
        full_w += pad_x
        full_h += pad_y

        # Expose the final canvas size so annotation label fitting uses the
        # real canvas width instead of the (possibly smaller) output_width.
        self.canvas_width = int(full_w)
        self.canvas_height = int(full_h)

        return {
            'n_rows': n_rows, 'n_cols': n_cols,
            'cell_w': cell_w, 'cell_h': cell_h,
            'heatmap_w': heatmap_w, 'heatmap_h': heatmap_h,
            'top_h': top_h, 'bottom_h': bottom_h,
            'left_w': left_w, 'right_w': right_w,
            'heatmap_x': heatmap_x, 'heatmap_y': heatmap_y,
            'dendro_size': dendro_size, 'row_names_w': row_names_w,
            'full_w': full_w, 'full_h': full_h,
        }

    def _draw_body(self, f, output_path, layout):
        """
        Shared drawing pass used by both the SVG and PDF writers.
        Writes the white background + all heatmap elements through `f`.
        Returns the corrected (full_w, full_h) canvas size.
        """
        if output_path:
            print(f" [RENDER] Saving to: {output_path} ({layout['full_w']}x{layout['full_h']})")

        t_save_start = time.time()
        heatmap_x, heatmap_y = layout['heatmap_x'], layout['heatmap_y']
        cell_w, cell_h = layout['cell_w'], layout['cell_h']
        n_rows, n_cols = layout['n_rows'], layout['n_cols']
        heatmap_w, heatmap_h = layout['heatmap_w'], layout['heatmap_h']
        top_h, bottom_h = layout['top_h'], layout['bottom_h']
        left_w, right_w = layout['left_w'], layout['right_w']
        dendro_size = layout['dendro_size']
        row_names_w = layout['row_names_w']
        full_w, full_h = layout['full_w'], layout['full_h']

        f.write('<rect width="100%" height="100%" fill="white" />')

        # Heatmap
        t_heatmap_start = time.time()
        self._write_heatmap_blocks(f, heatmap_x, heatmap_y, cell_w, cell_h)
        t_heatmap_end = time.time()
        print(f" [BENCH] _write_heatmap_blocks time: {t_heatmap_end - t_heatmap_start:.4f}s")

        # Cluster labels (rotated 90° above annotations)
        self._write_cluster_labels(f, heatmap_x, heatmap_y, cell_w, n_cols)

        # Annotations
        t_annot_draw_start = time.time()
        self._draw_annotations(f, self.top_annotations, heatmap_x, heatmap_y - self.row_gap_pixels, cell_w, n_cols, 'up')
        self._draw_annotations(f, self.bottom_annotations, heatmap_x, heatmap_y + heatmap_h + self.row_gap_pixels, cell_w, n_cols, 'down')
        self._draw_annotations(f, self.left_annotations, heatmap_x - self.col_gap_pixels, heatmap_y, cell_h, n_rows, 'left')
        self._draw_annotations(f, self.right_annotations, heatmap_x + heatmap_w + self.col_gap_pixels, heatmap_y, cell_h, n_rows, 'right')
        t_annot_draw_end = time.time()
        print(f" [BENCH] _draw_annotations total time: {t_annot_draw_end - t_annot_draw_start:.4f}s")

        # Dendrograms
        style = 'stroke="#222222" stroke-width="3" fill="none"'
        f.write(f'<g id="dendro" {style}>')
        if self.col_linkage is not None and self.col_dendro:
            col_base_y = heatmap_y - self.row_gap_pixels - top_h - dendro_size if (top_h > 0) else heatmap_y - dendro_size
            self._write_dendro_paths(f, self.col_linkage, heatmap_w, dendro_size, 'top', heatmap_x, col_base_y, cell_size=cell_w, breaks=self.col_breaks, gap_pixels=self.col_gap_pixels)
        if self.row_linkage is not None and self.row_dendro:
            row_base_x = heatmap_x - self.col_gap_pixels - left_w - dendro_size - 10 if (left_w > 0) else heatmap_x - dendro_size - 20
            self._write_dendro_paths(f, self.row_linkage, dendro_size, heatmap_h, 'left', row_base_x, heatmap_y, cell_size=cell_h, breaks=self.row_breaks, gap_pixels=self.row_gap_pixels)
        f.write('</g>')

        # Row/column names and legend
        t_names_start = time.time()
        if self.show_rownames:
            self._write_rownames(f, heatmap_x + heatmap_w + right_w + 10, heatmap_y, cell_h)
        if self.show_colnames:
            self._write_colnames(f, heatmap_x, heatmap_y + heatmap_h + bottom_h + 10, cell_w)
        t_names_end = time.time()
        print(f" [BENCH] row/col names write time: {t_names_end - t_names_start:.4f}s")

        # Align the scoring bar with the top edge of the top annotations.
        t_scoring_start = time.time()
        raw_top_h = sum(len(ha.df.columns) * (self._annot_height(ha) + self._annot_gap_px) for ha in self.top_annotations if ha.df is not None) if self.top_annotations else 0
        scoring_top_y = heatmap_y - self.row_gap_pixels - raw_top_h
        scoring_y = self._write_scoring(f, heatmap_x + heatmap_w + right_w + row_names_w + 30, scoring_top_y)
        t_scoring_end = time.time()
        print(f" [BENCH] _write_scoring time: {t_scoring_end - t_scoring_start:.4f}s")

        # Legend
        t_legend_start = time.time()
        self._write_legend(f, heatmap_x + heatmap_w + right_w + row_names_w + 30, scoring_y + 60)
        t_legend_end = time.time()
        print(f" [BENCH] _write_legend time: {t_legend_end - t_legend_start:.4f}s")

        t_save_end = time.time()
        print(f" [BENCH] total SVG build time: {t_save_end - t_save_start:.4f}s")

        return full_w, full_h

    def _render_svg(self, output_path=None):
        """
        Internal: run clustering, build SVG, return (svg_text, full_w, full_h).
        """
        if self.style == 'complexheatmap':
            from .appearance import render_svg
            return render_svg(self, output_path)
        layout = self._compute_layout()
        if layout is None:
            return "", 0, 0

        svg_buf = io.StringIO()
        f = svg_buf
        full_w, full_h = layout['full_w'], layout['full_h']
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{full_w}" height="{full_h}" viewBox="0 0 {full_w} {full_h}">')

        full_w, full_h = self._draw_body(f, output_path, layout)


        f.write('</svg>')
        svg_text = svg_buf.getvalue()

        return svg_text, full_w, full_h

    def _render_pdf(self, output_path):
        """
        Internal: run clustering, build a PDF directly via PdfSink.
        Returns (elapsed_seconds, full_w, full_h).
        """
        from .pdf_renderer import PdfSink

        layout = self._compute_layout()
        if layout is None:
            return 0.0, 0, 0

        # The PDF always renders the heatmap body as PNG blocks (standard for
        # print output) — otherwise a non-rasterised 1k×1k heatmap would emit a
        # million individual cell rects into the PDF and be orders of magnitude
        # slower than the SVG path.
        prev_rasterized = self.rasterized
        self.rasterized = True
        try:
            t_start = time.time()
            sink = PdfSink(page_w=layout['full_w'], page_h=layout['full_h'])
            f = sink
            full_w, full_h = self._draw_body(f, output_path, layout)
            sink.finalize(output_path, full_w, full_h)
        finally:
            self.rasterized = prev_rasterized
        elapsed = time.time() - t_start
        print(f" [BENCH] total PDF build time: {elapsed:.4f}s")
        return elapsed, full_w, full_h

    def _render_png_compose(self, output_path, fmt='png'):
        """
        Internal: compose raster blocks directly (no SVG/base64 round-trip) and
        render only the vector overlay via resvg.  Returns (elapsed, full_w, full_h).

        Mirrors _render_pdf: the rasterised blocks are pasted onto an in-memory
        canvas by PngComposeSink while the vector elements are re-rendered once
        on top.  Requires ``self.rasterized`` so the heatmap is emitted as
        raster blocks; the caller falls back to the resvg path otherwise.
        """
        from .png_renderer import PngComposeSink

        layout = self._compute_layout()
        if layout is None:
            return 0.0, 0, 0

        t_start = time.time()
        sink = PngComposeSink(page_w=layout['full_w'], page_h=layout['full_h'])
        if self.png_compression is not None:
            sink.png_compression = self.png_compression
        full_w, full_h = self._draw_body(sink, output_path, layout)
        sink.finalize(output_path, full_w, full_h, fmt=fmt)
        elapsed = time.time() - t_start
        print(f" [BENCH] total {fmt.upper()} compose build time: {elapsed:.4f}s")
        return elapsed, full_w, full_h

    def to_matplotlib(self, *, ax):
        """Embed the in-memory native heatmap raster in an existing Matplotlib Axes.

        - ax: Linear, rectilinear Matplotlib Axes to receive the image. The view
          adopts native pixel limits with y increasing downwards and hides the axes decorations.

        The returned panel exposes ``image`` as an AxesImage, ``body_bounds``
        as (left, top, width, height) in native pixels, and ``column_centers`` as
        a pandas Series of x coordinates indexed by displayed column IDs. The
        coordinates include any gaps between slices. Use an ordinary native
        heatmap or a subclass with native matrix rendering.

        Read the uint8 RGB canvas with ``np.asarray(panel.image.get_array())``.
        The array can be passed to another graphics runtime in memory. The
        RStudio example in Chapter 9.5 uses reticulate and ``grid::grid.raster``.
        The renderer applies the heatmap's backend and raster reduction settings.
        """
        from .matplotlib_integration import embed
        return embed(self, ax)

    def save(self, output_path, fmt=None):
        """
        Main rendering pipeline: cluster, normalize, and save heatmap.
        
        Parameters:
        -----------
        output_path : str
            File path (extension infers format if fmt not given)
        fmt : str, optional
            Output format: 'svg', 'png', 'jpg', 'jpeg', 'pdf', 'tiff', 'tif'.
            If None, inferred from output_path extension.
        """
        if self.style == 'complexheatmap':
            from .appearance import save
            return save(self, output_path, fmt)
        output_path = os.fsdecode(output_path)
        stem, extension = os.path.splitext(output_path)
        fmt = (fmt or extension.lstrip('.') or 'svg').lower()
        if fmt not in ('svg', 'png', 'jpg', 'jpeg', 'tiff', 'tif', 'pdf'):
            raise ValueError(f'Unsupported format: {fmt}')
        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir)

        t_conv = time.time()

        # PDF: native fast path (PdfSink) — no SVG string round-trip.
        if fmt == 'pdf':
            try:
                self._render_pdf(output_path)
                print(f" [BENCH] save ({fmt}): {time.time() - t_conv:.2f}s")
                return
            except Exception as e:
                print(f" [WARN] Native PDF failed ({e}); falling back to svglib")
            svg_text, full_w, full_h = self._render_svg(output_path)
            try:
                from svglib.svglib import svg2rlg
                from reportlab.graphics import renderPDF
                import io as _io
                drawing = svg2rlg(_io.BytesIO(svg_text.encode('utf-8')))
                renderPDF.drawToFile(drawing, output_path)
                print(f" [BENCH] save ({fmt}): {time.time() - t_conv:.2f}s")
                return
            except Exception as e:
                print(f" [WARN] PDF conversion failed: {e}")
                pass
        elif fmt in ('png', 'jpg', 'jpeg', 'tiff', 'tif') and getattr(self, 'rasterized', False):
            # Raster output: compose the already-rasterised blocks directly and
            # re-render only the vector overlay — avoids resvg re-processing the
            # large base64-embedded heatmap images.
            try:
                self._render_png_compose(output_path, fmt)
                print(f" [BENCH] save ({fmt}): {time.time() - t_conv:.2f}s")
                return
            except Exception as e:
                print(f" [WARN] PNG compose fast path failed ({e}); falling back to resvg")
            svg_text, full_w, full_h = self._render_svg(output_path)
        else:
            svg_text, full_w, full_h = self._render_svg(output_path)

        if fmt == 'svg':
            with open(output_path, 'w', encoding='utf-8') as out_f:
                out_f.write(svg_text)
            print(f" [BENCH] save ({fmt}): {time.time() - t_conv:.2f}s")
            return

        if fmt != 'pdf':
            # Raster formats: use resvg-py (pixel-perfect, no anti-aliasing glow)
            try:
                from resvg_py import svg_to_bytes
                import io as _io
                from PIL import Image

                png_data = svg_to_bytes(
                    svg_string=svg_text, dpi=96.0, background='#ffffff',
                    shape_rendering='crisp_edges', image_rendering='optimize_speed',
                )

                if fmt == 'png':
                    with open(output_path, 'wb') as f:
                        f.write(png_data)
                elif fmt in ('jpg', 'jpeg'):
                    Image.open(_io.BytesIO(png_data)).convert('RGB').save(output_path, 'JPEG', quality=95)
                elif fmt in ('tiff', 'tif'):
                    Image.open(_io.BytesIO(png_data)).convert('RGB').save(output_path, 'TIFF')
                else:
                    raise ValueError(f"Unsupported: {fmt}")

                print(f" [BENCH] save ({fmt}): {time.time() - t_conv:.2f}s")
                return
            except Exception as e:
                print(f" [WARN] resvg-py conversion failed: {e}")
                pass

        # Fallback: save as SVG
        svg_path = stem + '.svg'
        with open(svg_path, 'w', encoding='utf-8') as f:
            f.write(svg_text)
        print(f" [WARN] Saved SVG instead: {svg_path}")

    def show(self):
        """
        Render and display the heatmap in the default web browser.
        
        Serves the SVG from memory via a temporary HTTP server on localhost
        — no files are written to disk.
        """
        import threading
        import http.server
        import webbrowser

        svg_text, full_w, full_h = self._render_svg()
        if not svg_text:
            return

        class _SVGHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header('Content-Type', 'image/svg+xml; charset=utf-8')
                self.send_header('Content-Length', str(len(svg_text.encode('utf-8'))))
                self.end_headers()
                self.wfile.write(svg_text.encode('utf-8'))
            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(('127.0.0.1', 0), _SVGHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        print(f" [RENDER] Opening heatmap ({full_w}x{full_h}) in browser...")
        webbrowser.open(f'http://127.0.0.1:{port}/')

    def _compute_clustering(self):
        """
        Perform data filtering, normalization, clustering and compression.
        
        Process:
        1. Filter rows based on df_filter parameter
        2. Clean and validate numeric data
        3. Synchronize annotations with filtered data
        4. Apply z-score normalization with optional percentile clipping
        5. Perform hierarchical clustering (if enabled)
        6. Apply MiniBatchKMeans for large datasets
        7. Compress matrix if compression ratio > 1
        
        Results stored in:
        - self._matrix_sorted : normalized, clustered, compressed matrix
        - self._row_order, self._col_order : reordering indices
        - self.row_linkage, self.col_linkage : clustering dendrograms
        - self._limit : z-score clip threshold
        """
        if self._matrix_sorted is not None: return
        if self.random_state is not None:
            np.random.seed(self.random_state)
        from scipy import sparse as _sp
        print("\n" + "="*50)
        print(" [DEBUG] --- DIAGNOSTICS START ---")
        t_compute_start = time.time()
        
        # Filter data
        if self.df_filter is not None:
            if self.label in self.raw_matrix.columns:
                # Filter the data.
                mask = self.raw_matrix[self.label].astype(str).str.strip().isin(self.df_filter)
                self.raw_matrix = self.raw_matrix[mask]
                
                # Set index to the label column
                self.raw_matrix = self.raw_matrix.set_index(self.label)
                
            else:
                mask = self.raw_matrix.index.astype(str).str.strip().isin(self.df_filter)
                self.raw_matrix = self.raw_matrix[mask]
            
            if self.raw_matrix.shape[0] == 0:
                 print(f" [!] CRITICAL ERROR: Matrix is empty after filtering!")
                 return

        # Data cleaning and conversion

        scale = getattr(self, 'scale', None)
        explicit_scale = scale not in (None, 'none')
        diagonal = getattr(self, 'ordering', None) == 'diagonal'
        if explicit_scale:
            df_numeric = self.raw_matrix.apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan)
            df_cleaned = df_numeric.dropna(how='all', axis=0).dropna(how='all', axis=1)
        elif self.render_backend != 'cpu':
            from .gpu_raster import numeric_frame
            df_cleaned = numeric_frame(self.raw_matrix)
        else:
            df_numeric = self.raw_matrix.apply(pd.to_numeric, errors='coerce')
            df_cleaned = df_numeric.dropna(how='all', axis=0).dropna(how='all', axis=1)
        
        if df_cleaned.empty:
            raise ValueError("ERROR: No valid numeric data!")

        if explicit_scale:
            from .matrix_scaling import scale_matrix, color_limits
            scaled = scale_matrix(df_cleaned, scale)
        if self.render_backend == 'cpu' or explicit_scale:
            df_cleaned = df_cleaned.fillna(0)
        
        # Synchronize all annotations with cleaned data
        valid_cols = df_cleaned.columns.astype(str)
        valid_rows = df_cleaned.index.astype(str)

        if hasattr(self, '_input_row_order'):
            # Heatmap has already applied explicit input permutations. Compose
            # those with filtering and cleaning before display reordering.
            row_positions = self._input_row_order if getattr(self,'_input_applied_to_frame',True) else np.arange(len(self.df))
            column_positions = self._input_col_order if getattr(self,'_input_applied_to_frame',True) else np.arange(len(self.df.columns))
            if self.df_filter is not None:
                row_positions = row_positions[np.asarray(mask)]
            if len(row_positions) != len(valid_rows):
                row_positions = row_positions[self.raw_matrix.index.get_indexer(df_cleaned.index)]
            if len(column_positions) != len(valid_cols):
                column_positions = column_positions[self.df.columns.get_indexer(df_cleaned.columns)]
            self._cleaned_source_positions = {'row': row_positions, 'col': column_positions}

        # Tree leaf references belong to cleaned source order, before display
        # block ordering or lossy name compression. Keep this O(n+m) identity
        # snapshot for explicit dendrogram accessors without changing the tree.
        self._dendrogram_source_row_ids=tuple(valid_rows)
        self._dendrogram_source_column_ids=tuple(valid_cols)

        
        # Horizontal annotations (Top/Bottom) -> align to columns
        for ha in self.top_annotations + self.bottom_annotations:
            if ha.df is not None:
                if ha.df.index.dtype != 'object':
                    ha.df.index = ha.df.index.map(str)
                ha.df = ha.df.reindex(valid_cols)

        # Vertical annotations (Left/Right) -> align to rows
        for ha in self.left_annotations + self.right_annotations:
            if ha.df is not None:
                if ha.df.index.dtype != 'object':
                    ha.df.index = ha.df.index.map(str)
                ha.df = ha.df.reindex(valid_rows)

        # Save row and column names
        self.row_names = df_cleaned.index.astype(str).values
        self.col_names = df_cleaned.columns.astype(str).values

        # Convert and prepare data
        if self.render_backend == 'cpu':
            vals_dense = np.ascontiguousarray(df_cleaned.values.astype(np.float32))
        else:
            # Own the writable working data in one allocation, including F-order
            # pandas blocks. astype followed by ascontiguousarray copies twice.
            vals_dense = np.array(df_cleaned.values, dtype=np.float32, order='C', copy=True)
        del self.raw_matrix; gc.collect()

        # Detect sparsity and possibly use sparse representation
        n_items = vals_dense.size
        n_nonzero = np.count_nonzero(vals_dense)
        zero_frac = 1.0 - n_nonzero / n_items if n_items > 0 else 0.0
        use_sp = self.use_sparse if self.use_sparse is not None else (zero_frac > 0.50)

        if use_sp:
            vals_sparse = _sp.csr_matrix(vals_dense, dtype=np.float32)
            # _raw_numeric stored as sparse to save memory
            # For ExpressionAnnotation that accesses _matrix_raw_sorted,
            # we keep a lightweight row-indexed sparse format.
            self._raw_numeric = vals_sparse.copy()
            print(f" [SPARSE] zero_frac={zero_frac:.1%}  shape={vals_sparse.shape}  "
                  f"nbytes={vals_sparse.data.nbytes/1024/1024:.1f}MB (dense would be {vals_dense.nbytes/1024/1024:.1f}MB)")

            # Compute stats from sparse (mean returns np.matrix (rows,1))
            if not explicit_scale:
                sp_means = np.asarray(vals_sparse.mean(axis=1), dtype=np.float32)
                sq = vals_sparse.copy()
                sq.data **= 2
                sp_means_sq = np.asarray(sq.mean(axis=1), dtype=np.float32)
                sp_stds = np.sqrt(np.maximum(sp_means_sq - sp_means**2, 1e-10))
                sp_stds[sp_stds == 0] = 1.0
                del sq
        else:
            self._raw_numeric = vals_dense if explicit_scale else vals_dense.copy()
            sp_means = sp_stds = vals_sparse = None

        # Normalization: z-score or raw data
        t_cluster_prep_start = time.time()
        clip_bounds = None

        if explicit_scale:
            z = z_cluster_data = scaled
            self.vmin, self.vmax = color_limits(z, scale, self.vmin, self.vmax, self.symmetric)
            self._limit = max(abs(self.vmin), abs(self.vmax))
        elif self.z_score:
            if use_sp:
                z = vals_dense
                np.subtract(z, sp_means, out=z)
                np.divide(z, sp_stds, out=z)
                z[~np.isfinite(z)] = 0
                z_cluster_data = z
            else:
                means = bn.nanmean(vals_dense, axis=1)[:, np.newaxis].astype(np.float32)
                stds = bn.nanstd(vals_dense, axis=1, ddof=1)[:, np.newaxis].astype(np.float32)
                stds[stds == 0] = 1.0
                np.subtract(vals_dense, means, out=vals_dense)
                np.divide(vals_dense, stds, out=vals_dense)
                vals_dense[~np.isfinite(vals_dense)] = 0
                z = vals_dense
                z_cluster_data = z

            p = self.z_clip_percentile
            if p > 0:
                lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
            else:
                lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
            self.vmin = lc
            self.vmax = uc
            self._limit = max(abs(lc), abs(uc))
            clip_bounds = (-self._limit, self._limit)
            z_cluster = z
            t_cluster_prep_end = time.time()
            print(f" [BENCH] z_cluster prep (z_score={self.z_score}): {t_cluster_prep_end - t_cluster_prep_start:.4f}s")
        else:
            if use_sp:
                # Keep sparse for clustering; only need clip info for display
                z = vals_dense  # dense copy for display (clipped raw)
                if self.vmin is not None and self.vmax is not None:
                    self.vmin = float(self.vmin)
                    self.vmax = float(self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                    clip_bounds = (self.vmin, self.vmax)
                else:
                    p = self.z_clip_percentile
                    if p > 0:
                        lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
                    else:
                        lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
                    self.vmin = float(lc)
                    self.vmax = float(uc)
                    clip_bounds = (self.vmin, self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                # Cluster on sparse data directly (MiniBatchKMeans supports CSR)
                z_cluster_data = vals_sparse
            else:
                z = vals_dense
                if self.vmin is not None and self.vmax is not None:
                    self.vmin = float(self.vmin)
                    self.vmax = float(self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                    clip_bounds = (self.vmin, self.vmax)
                else:
                    lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
                    self.vmin = float(lc)
                    self.vmax = float(uc)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                z_cluster_data = z
            t_cluster_prep_end = time.time()
            print(f" [BENCH] z_cluster prep (z_score=False): {t_cluster_prep_end - t_cluster_prep_start:.4f}s")
        
        from .ordering_policy import resolve_axis_order
        new_within=any(resolve_axis_order(self,axis).within in ('svd','hierarchical')
                       and getattr(self,axis+'_split') not in (None,0,1) for axis in ('row','col'))
        within_values=z
        within_reserved=0
        if clip_bounds is not None and not diagonal and new_within:
            budget=getattr(self,'source_clustering_bytes',self._visual_options.get('max_clustering_bytes',1_073_741_824))
            if budget is not None and z.nbytes>=budget:
                raise ValueError('within-block source workspace exceeds max_clustering_bytes')
            within_values=z.copy();within_reserved=z.nbytes
        if clip_bounds is not None and not diagonal:
            np.clip(z, *clip_bounds, out=z)

        # --- Clustering helper ---
        nr, nc = z.shape
        self._source_axis_sizes={'row':nr,'col':nc}
        self._algorithm_trace = {}
        order_steps = {'row': [], 'col': []}
        self._display_order_steps = order_steps

        def _run_clustering(data, n_clusters, data_label):
            from .algorithm_binding import dispatch_bound
            if dispatch_bound(self, data, data_label, n_clusters):
                return
            if data_label == 'row':
                linkage_attr = 'row_linkage'
                order_attr = '_row_order'
                breaks_attr = 'row_breaks'
                labels_attr = '_row_cluster_labels'
            else:
                linkage_attr = 'col_linkage'
                order_attr = '_col_order'
                breaks_attr = 'col_breaks'
                labels_attr = '_col_cluster_labels'

            n_items = data.shape[0]
            method = self._visual_options.get(data_label + '_cluster_method') or self.cluster_method
            if n_clusters==1 and method not in ('auto','ward','average','complete','single','weighted','centroid','median','ward_dynamic','average_dynamic','complete_dynamic','single_dynamic'):
                raise ValueError('explicit full item tree requires a hierarchical clustering method')
            supplied = self._visual_options.get(data_label + '_linkage_input')
            metric = self._visual_options.get(data_label + '_distance')
            trace = {'requested_method': method, 'resolved_method': method, 'backend': 'unreported', 'device': 'unreported'}
            self._algorithm_trace[data_label] = trace
            if n_items < 2:
                trace.update(backend='identity', device='cpu', resolved_method='identity')
                setattr(self, linkage_attr, None)
                setattr(self, order_attr, np.arange(n_items))
                setattr(self, breaks_attr, [])
                setattr(self, labels_attr, np.ones(n_items, dtype=int))
                return
            extra_methods = ('weighted', 'centroid', 'median')
            if supplied is not None or metric is not None or method in extra_methods or (n_clusters==1 and method=='auto'):
                from .clustering import explicit_linkage
                trace.update(backend='supplied_linkage' if supplied is not None else 'scipy.cluster.hierarchy.linkage', device='caller' if supplied is not None else 'cpu')
                chosen = 'ward' if method == 'auto' else method
                trace['resolved_method'] = chosen if supplied is None else 'supplied_linkage'
                Z = explicit_linkage(data, method=chosen, metric=metric or 'euclidean', supplied=supplied, max_bytes=self._visual_options.get('max_clustering_bytes',1_073_741_824))
                from .r_cluster_controls import reorder_tree
                Z=reorder_tree(self,Z,data_label,valid_rows if data_label=='row' else valid_cols)
                order = leaves_list(Z)
                labels = fcluster(Z, n_clusters, criterion='maxclust')[order]
                setattr(self, linkage_attr, Z)
                setattr(self, order_attr, order)
                setattr(self, breaks_attr, np.where(np.diff(labels) != 0)[0] + 1)
                setattr(self, labels_attr, labels)
                return

            # Resolve auto: hierarchical for small, KMeans for large
            if method == 'auto':
                if n_items <= MAX_DENDRO_GENES:
                    method = 'ward'
                else:
                    method = 'pca_kmeans'

            trace['resolved_method'] = method
            if method == 'kmeans':
                trace.update(backend='sklearn.cluster.MiniBatchKMeans', device='cpu')
                if self.kmeans_batch_size is not None:
                    batch = self.kmeans_batch_size
                else:
                    batch = 4096 if data_label == 'row' else 1024
                # Auto reduce dimensions with TruncatedSVD when features >> samples
                n_samp, n_feat = data.shape
                use_svd = n_feat > max(200, n_samp * 2)
                trace['automatic_truncated_svd'] = use_svd
                if use_svd:
                    from sklearn.decomposition import TruncatedSVD
                    n_target = min(50, n_samp - 1, n_feat - 1)
                    if n_target < 1:
                        n_target = 1
                    if hasattr(data, 'toarray'):  # sparse CSR → fast SVD
                        tsvd = TruncatedSVD(n_components=n_target, random_state=self.random_state, algorithm='randomized')
                        data_for_kmeans = tsvd.fit_transform(data)
                    else:  # dense → also use randomized SVD (faster than full KMeans)
                        tsvd = TruncatedSVD(n_components=n_target, random_state=self.random_state, algorithm='randomized')
                        data_for_kmeans = tsvd.fit_transform(data)
                    print(f" [SVD] {data_label} {n_feat}->{n_target}  ({tsvd.explained_variance_ratio_.sum():.0%} var)")
                else:
                    data_for_kmeans = data
                t0 = time.time()
                mbk = MiniBatchKMeans(n_clusters=n_clusters, batch_size=batch, n_init=self.kmeans_n_init, random_state=self.random_state).fit(data_for_kmeans)
                t1 = time.time()
                print(f" [BENCH] {data_label} MiniBatchKMeans.fit : {t1 - t0:.4f}s")
                if hasattr(data, 'toarray'):
                    means_1d = np.asarray(data.mean(axis=1)).ravel()
                else:
                    means_1d = bn.nanmean(data, axis=1)
                order = np.lexsort((means_1d, mbk.labels_))
                labels = mbk.labels_[order]
                setattr(self, linkage_attr, None)
                setattr(self, order_attr, order)
                breaks = np.where(np.diff(labels) != 0)[0] + 1
                setattr(self, breaks_attr, breaks)
                setattr(self, labels_attr, labels)
                return

            if method == 'pca_kmeans':
                trace.update(backend='sklearn.decomposition.PCA + sklearn.cluster.MiniBatchKMeans', device='cpu')
                from sklearn.decomposition import PCA
                batch = 4096 if data_label == 'row' else 1024
                n_pcs = min(self.n_pcs or 50, n_items - 1, data.shape[1] - 1)
                if n_pcs < 1:
                    n_pcs = 1
                # Densify for PCA (sklearn PCA doesn't support CSR)
                if hasattr(data, 'toarray'):
                    data_dense = data.toarray(order='C')
                else:
                    data_dense = data
                t0 = time.time()
                pca = PCA(n_components=n_pcs, random_state=self.random_state)
                data_reduced = pca.fit_transform(data_dense)
                mbk = MiniBatchKMeans(n_clusters=n_clusters, batch_size=batch, n_init=self.kmeans_n_init, random_state=self.random_state).fit(data_reduced)
                t1 = time.time()
                print(f" [BENCH] {data_label} PCA(50)+KMeans.fit : {t1 - t0:.4f}s")
                if hasattr(data, 'toarray'):
                    means_1d = np.asarray(data.mean(axis=1)).ravel()
                else:
                    means_1d = bn.nanmean(data, axis=1)
                order = np.lexsort((means_1d, mbk.labels_))
                labels = mbk.labels_[order]
                setattr(self, linkage_attr, None)
                setattr(self, order_attr, order)
                breaks = np.where(np.diff(labels) != 0)[0] + 1
                setattr(self, breaks_attr, breaks)
                setattr(self, labels_attr, labels)
                return

            if method == 'pca_ward':
                trace.update(backend='sklearn.decomposition.PCA + fastcluster', device='cpu')
                n_pcs = min(self.n_pcs or 50, n_items - 1, data.shape[1] - 1)
                if n_pcs < 1:
                    n_pcs = 1
                if hasattr(data, 'toarray'):
                    data_dense = data.toarray(order='C')
                else:
                    data_dense = data

                # GPU: use PCA and exact Ward through the WSL bridge. Retain
                # the order alone. Explicit use_gpu=True overrides the size heuristic.
                force_gpu = self.use_gpu is True
                use_gpu = self.use_gpu if self.use_gpu is not None else True
                Z = None
                n_g, d_g = data_dense.shape
                gpu_worth = (n_g >= self.gpu_min_items
                             and (n_g * n_g * d_g) >= self.gpu_min_work)
                if use_gpu and (force_gpu or gpu_worth):
                    from .gpu_bridge import gpu_linkage
                    Z = gpu_linkage(data_dense, method='ward', pca_n=n_pcs)
                    if Z is not None:
                        trace.update(backend='tilesig.gpu_bridge', device='unreported by bridge', gpu_requested=True)
                        print(f" [BENCH] {data_label} PCA({n_pcs})+ward (GPU) done")

                if Z is None:
                    from sklearn.decomposition import PCA
                    t0 = time.time()
                    pca = PCA(n_components=n_pcs, whiten=False, random_state=self.random_state)
                    data_reduced = pca.fit_transform(data_dense)
                    t1 = time.time()
                    print(f" [BENCH] {data_label} PCA({n_pcs}) : {t1 - t0:.4f}s (expl.var={pca.explained_variance_ratio_.sum():.2%})")
                    Z = _fast_linkage(data_reduced, method='ward')
                    t2 = time.time()
                    print(f" [BENCH] {data_label} linkage (fastcluster, ward, {n_pcs}D) : {t2 - t1:.4f}s")

                from .r_cluster_controls import reorder_tree
                Z=reorder_tree(self,Z,data_label,valid_rows if data_label=='row' else valid_cols)
                order = leaves_list(Z)
                setattr(self, linkage_attr, None)  # Within-block ordering uses the full data.
                setattr(self, order_attr, order)
                labels = fcluster(Z, n_clusters, criterion='maxclust')[order]
                breaks = np.where(np.diff(labels) != 0)[0] + 1
                setattr(self, breaks_attr, breaks)
                setattr(self, labels_attr, labels)
                return

            if method == 'pca_euclidean':
                trace.update(backend='sklearn.decomposition.PCA + scipy.spatial.distance.pdist + fastcluster', device='cpu')
                from sklearn.decomposition import PCA
                from scipy.spatial.distance import pdist
                n_pcs = min(self.n_pcs or 50, n_items - 1, data.shape[1] - 1)
                if n_pcs < 1:
                    n_pcs = 1
                if hasattr(data, 'toarray'):
                    data_dense = data.toarray(order='C')
                else:
                    data_dense = data
                t0 = time.time()
                pca = PCA(n_components=n_pcs, random_state=self.random_state)
                data_reduced = pca.fit_transform(data_dense)
                t1 = time.time()
                print(f" [BENCH] {data_label} PCA({n_pcs}) : {t1 - t0:.4f}s")
                D = pdist(data_reduced, metric='euclidean')
                Z = fastcluster.linkage(D, method='average')
                t2 = time.time()
                print(f" [BENCH] {data_label} linkage (pdist+fastcluster, average, euclidean, {n_pcs}D) : {t2 - t1:.4f}s")
                from .r_cluster_controls import reorder_tree
                Z=reorder_tree(self,Z,data_label,valid_rows if data_label=='row' else valid_cols)
                order = leaves_list(Z)
                setattr(self, linkage_attr, None)  # Within-block ordering uses the full data.
                setattr(self, order_attr, order)
                labels = fcluster(Z, n_clusters, criterion='maxclust')[order]
                breaks = np.where(np.diff(labels) != 0)[0] + 1
                setattr(self, breaks_attr, breaks)
                setattr(self, labels_attr, labels)
                return

            if method == 'umap_ward':
                trace.update(backend='umap.UMAP + fastcluster', device='cpu')
                import umap
                n_components = min(10, n_items - 2, data.shape[1] - 1)
                if n_components < 2:
                    n_components = 2
                if hasattr(data, 'toarray'):
                    data_dense = data.toarray(order='C')
                else:
                    data_dense = data
                t0 = time.time()
                reducer = umap.UMAP(n_components=n_components, random_state=self.random_state)
                data_reduced = reducer.fit_transform(data_dense)
                t1 = time.time()
                print(f" [BENCH] {data_label} UMAP({n_components}) : {t1 - t0:.4f}s")
                Z = fastcluster.linkage_vector(data_reduced, method='ward')
                t2 = time.time()
                print(f" [BENCH] {data_label} linkage (fastcluster, ward, umap-{n_components}D) : {t2 - t1:.4f}s")
                from .r_cluster_controls import reorder_tree
                Z=reorder_tree(self,Z,data_label,valid_rows if data_label=='row' else valid_cols)
                order = leaves_list(Z)
                setattr(self, linkage_attr, None)  # Within-block ordering uses the full data.
                setattr(self, order_attr, order)
                labels = fcluster(Z, n_clusters, criterion='maxclust')[order]
                breaks = np.where(np.diff(labels) != 0)[0] + 1
                setattr(self, breaks_attr, breaks)
                setattr(self, labels_attr, labels)
                return

            if method == 'tsne_ward':
                trace.update(backend='sklearn.manifold.TSNE + fastcluster', device='cpu')
                from sklearn.manifold import TSNE
                n_components = min(3, n_items - 2, data.shape[1] - 1)
                if n_components < 1:
                    n_components = 1
                if hasattr(data, 'toarray'):
                    data_dense = data.toarray(order='C')
                else:
                    data_dense = data
                t0 = time.time()
                tsne = TSNE(n_components=n_components, random_state=self.random_state, metric='euclidean')
                data_reduced = tsne.fit_transform(data_dense)
                t1 = time.time()
                print(f" [BENCH] {data_label} t-SNE({n_components}) : {t1 - t0:.4f}s")
                Z = fastcluster.linkage_vector(data_reduced, method='ward')
                t2 = time.time()
                print(f" [BENCH] {data_label} linkage (fastcluster, ward, tsne-{n_components}D) : {t2 - t1:.4f}s")
                from .r_cluster_controls import reorder_tree
                Z=reorder_tree(self,Z,data_label,valid_rows if data_label=='row' else valid_cols)
                order = leaves_list(Z)
                setattr(self, linkage_attr, None)  # Within-block ordering uses the full data.
                setattr(self, order_attr, order)
                labels = fcluster(Z, n_clusters, criterion='maxclust')[order]
                breaks = np.where(np.diff(labels) != 0)[0] + 1
                setattr(self, breaks_attr, breaks)
                setattr(self, labels_attr, labels)
                return

            # Hierarchical methods via fastcluster (with optional GPU acceleration)
            linkage_map = {'ward': 'ward', 'average': 'average', 'complete': 'complete', 'single': 'single',
                           'ward_dynamic': 'ward', 'average_dynamic': 'average', 'complete_dynamic': 'complete',
                           'single_dynamic': 'single'}
            fc_method = linkage_map.get(method, 'ward')
            trace.update(backend='fastcluster', device='cpu', resolved_method=method if method in linkage_map else 'ward')
            is_dynamic = 'dynamic' in method

            # The WSL bridge computes exact distances on the GPU and merges
            # clusters on the CPU, retaining the full dendrogram linkage matrix.
            gpu_Z = None
            # Explicit use_gpu=True overrides the size heuristic.
            force_gpu = self.use_gpu is True
            use_gpu = self.use_gpu if self.use_gpu is not None else True
            n_g, d_g = data.shape
            gpu_worth = (n_g >= self.gpu_min_items
                         and (n_g * n_g * d_g) >= self.gpu_min_work)
            if use_gpu and (force_gpu or gpu_worth) and not is_dynamic and fc_method in ('ward', 'complete'):
                from .gpu_bridge import gpu_linkage
                gpu_Z = gpu_linkage(data, method=fc_method)

            t0 = time.time()
            if gpu_Z is not None:
                trace.update(backend='tilesig.gpu_bridge', device='unreported by bridge', gpu_requested=True)
                Z = gpu_Z
                print(f" [BENCH] {data_label} linkage (GPU distances + CPU {fc_method}) : {time.time() - t0:.4f}s")
            elif fc_method == 'single':
                Z = fastcluster.linkage_vector(data, method='single')
            else:
                # _fast_linkage picks fastcluster.linkage (stored distances,
                # ~5x faster than linkage_vector) when it fits in RAM.
                Z = _fast_linkage(data, method=fc_method)
            t1 = time.time()
            if gpu_Z is None:
                print(f" [BENCH] {data_label} linkage (fastcluster, {fc_method}) : {t1 - t0:.4f}s")

            from .r_cluster_controls import reorder_tree
            Z=reorder_tree(self,Z,data_label,valid_rows if data_label=='row' else valid_cols)
            order = leaves_list(Z)
            setattr(self, linkage_attr, Z)
            setattr(self, order_attr, order)

            if is_dynamic:
                # Auto-detect cut height from dendrogram
                heights = Z[:, 2]
                if len(heights) > 1:
                    sorted_h = np.sort(heights)
                    gaps = np.diff(sorted_h)
                    t = sorted_h[np.argmax(gaps) + 1] if len(gaps) > 0 else sorted_h[-1]
                    t = max(t, 1e-10)
                else:
                    t = 1.0
                labels = fcluster(Z, t=t, criterion='distance')[order]
            else:
                labels = fcluster(Z, n_clusters, criterion='maxclust')[order]

            breaks = np.where(np.diff(labels) != 0)[0] + 1
            setattr(self, breaks_attr, breaks)
            setattr(self, labels_attr, labels)

        from .r_cluster_controls import prepare as prepare_r_controls
        z_cluster_data=prepare_r_controls(self,z_cluster_data,valid_rows,valid_cols)
        # --- Apply user-provided cluster map ---
        def _apply_cluster_map(mapping, valid_labels, n_total, axis):
            from .object_ops import _cluster_groups
            s = _cluster_groups(mapping)
            if s is None:
                raise ValueError(f"{axis}_cluster_map must be dict, Series or DataFrame")
            s = s.reindex(valid_labels).astype(object).fillna('__UNASSIGNED__')
            fitted = getattr(self, '_r_km_provenance', {}).get(axis)
            self._algorithm_trace[axis] = dict(fitted) if fitted is not None else {
                'backend': 'cluster_map', 'device': 'cpu', 'resolved_method': 'external_labels',
            }
            order_list = []
            for cat in pd.unique(s):
                idxs = np.where(s.values == cat)[0].tolist()
                if idxs:
                    order_list.extend(idxs)
            if len(order_list) != n_total:
                remaining = [i for i in range(n_total) if i not in order_list]
                order_list.extend(remaining)
            return np.array(order_list, dtype=int), s

        n_clusters_row = self.row_split if self.row_split not in (0, None) else 1
        n_clusters_col = self.col_split if self.col_split not in (0, None) else 1
        explicit_splits = getattr(self, '_explicit_splits', ())
        from .ordering_policy import resolve_axis_order
        axis_policies={axis:resolve_axis_order(self,axis) for axis in ('row','col')}
        active_row = (self.row_cluster or 'row' in explicit_splits) and self.row_split not in (0, None)
        active_col = (self.col_cluster or 'col' in explicit_splits) and self.col_split not in (0, None)
        for axis in ('row','col'):
            prefix='row' if axis=='row' else 'column'
            item_request=(getattr(self,prefix+'_item_dendrogram_order') or self.item_dendrogram_order)=='tree'
            if item_request and axis_policies[axis].locked and getattr(self,axis+'_split') in (None,0):
                if axis=='row':active_row=True
                else:active_col=True
        if diagonal:
            active_row = active_row and (n_clusters_row != 1 or self.row_cluster_map is not None or axis_policies['row'].locked)
            active_col = active_col and (n_clusters_col != 1 or self.col_cluster_map is not None or axis_policies['col'].locked)
        # 0 / None rows_split → no clustering at all (dendrogram + reorder skipped)
        # 1 → still cluster (1 group, items reordered by dendrogram)
        # Skip the opt-in full copy when no column consumer needs it. If needed,
        # keep the snapshot before either parallel task (including callbacks).
        z_T = None
        column_data_needed = active_col and self.col_cluster_map is None
        if (self.render_backend == 'cpu' and not diagonal) or column_data_needed:
            z_T = np.ascontiguousarray(z_cluster_data.T) if not isinstance(z_cluster_data, _sp.spmatrix) else z_cluster_data.T

        # Parallel row + column clustering (both are independent)
        from concurrent.futures import ThreadPoolExecutor, as_completed

        def _cluster_rows():
            if active_row:
                if self.row_cluster_map is not None:
                    self._row_order, s = _apply_cluster_map(self.row_cluster_map, valid_rows, nr, 'row')
                    rlabels = s.values[self._row_order]
                    self._row_cluster_labels = rlabels
                    self.row_breaks = np.where(np.diff(pd.factorize(rlabels)[0]) != 0)[0] + 1
                else:
                    _run_clustering(z_cluster_data, n_clusters_row, 'row')
            else:
                self._row_order = np.arange(nr)
                self._row_cluster_labels = np.full(nr, '', dtype=object)
            self.row_names = self.row_names[self._row_order]

        def _cluster_cols():
            if active_col:
                if self.col_cluster_map is not None:
                    self._col_order, s = _apply_cluster_map(self.col_cluster_map, valid_cols, nc, 'col')
                    clabels = s.values[self._col_order]
                    self._col_cluster_labels = clabels
                    self._col_labels_original = s.values  # labels in original column order
                    self.col_breaks = np.where(np.diff(pd.factorize(clabels)[0]) != 0)[0] + 1
                else:
                    _run_clustering(z_T, n_clusters_col, 'col')
            else:
                self._col_order = np.arange(nc)
                self._col_cluster_labels = np.full(nc, '', dtype=object)

        t_parallel_start = time.time()
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_r = pool.submit(_cluster_rows)
            f_c = pool.submit(_cluster_cols)
            for f in as_completed([f_r, f_c]):
                exc = f.exception()
                if exc:
                    raise exc
        t_parallel_end = time.time()
        print(f" [BENCH] parallel row+col clustering: {t_parallel_end - t_parallel_start:.4f}s")

        del z_T; gc.collect()

        for axis,ids in (('row',valid_rows),('col',valid_cols)):
            hard=getattr(self,'_hard_order_ids',{}).get(axis)
            if hard is None:continue
            lookup={str(value):i for i,value in enumerate(ids)}
            order=np.asarray([lookup[value] for value in hard if value in lookup],dtype=int)
            old=getattr(self,'_'+axis+'_order')
            labels=getattr(self,'_'+axis+'_cluster_labels')
            original=np.empty(len(old),dtype=object);original[old]=labels
            final_labels=original[order]
            codes=pd.factorize(final_labels,sort=False)[0]
            runs=codes[np.r_[True,np.diff(codes)!=0]]
            if len(runs)!=len(np.unique(runs)):
                raise ValueError('explicit axis order conflicts with noncontiguous split groups')
            setattr(self,'_'+axis+'_order',order)
            setattr(self,'_'+axis+'_cluster_labels',final_labels)
            setattr(self,axis+'_breaks',np.flatnonzero(np.diff(codes)!=0)+1)
            order_steps[axis].append({'method': 'explicit_order', 'backend': 'caller'})

        # Map the per-item cluster labels to ORIGINAL item indices. The
        # label arrays are aligned to the current order here; the between/within
        # reordering below changes _row_order/_col_order, so we need this map to
        # re-derive correctly aligned labels afterwards (otherwise a label would
        # change within a drawn block).
        def _labels_to_original(labels, order, n):
            if labels is None:
                return None
            arr = np.empty(n, dtype=object)
            arr[np.asarray(order, dtype=int)] = np.asarray(labels, dtype=object)
            return arr

        self._row_labels_original = _labels_to_original(
            getattr(self, '_row_cluster_labels', None), self._row_order, nr)
        self._col_labels_original_idx = _labels_to_original(
            getattr(self, '_col_cluster_labels', None), self._col_order, nc)

        if diagonal:
            prior={axis:(getattr(self,'_'+axis+'_order').copy(),getattr(self,axis+'_breaks'),getattr(self,axis+'_linkage'))
                   for axis in ('row','col')}
            retained={axis:value for axis,value in prior.items() if axis_policies[axis].locked}
            from .diagonal import diagonal_order
            row_labels = self._row_labels_original if 'row' in explicit_splits or len(self.row_breaks) else None
            col_labels = self._col_labels_original_idx if 'col' in explicit_splits or len(self.col_breaks) else None
            try:
                rows, cols, row_breaks, col_breaks, report = diagonal_order(
                    z, row_labels, col_labels, random_state=self.random_state,
                    max_bytes=self._visual_options.get('max_clustering_bytes', 1_073_741_824),
                    continuous=getattr(self, '_uses_default_ordering', False),
                )
            except ValueError as exc:
                if not retained or 'workspace' not in str(exc) or not self._uses_default_ordering:raise
                # Reading a supplied tree must not demand a fresh SVD workspace
                # on its opposite axis. Keep that automatic axis in input order.
                rows,cols=prior['row'][0],prior['col'][0]
                row_breaks,col_breaks=prior['row'][1],prior['col'][1]
                report={'applied':False,'fallback':'opposite-axis automatic order exceeded workspace','matched_blocks':[]}
            self._row_order, self._col_order = rows, cols
            self.row_breaks, self.col_breaks = row_breaks, col_breaks
            self.render_report['diagonal_order'] = report
            if 'fallback' in report:
                order_stage = {'method': 'input_fallback', 'backend': 'native', 'reason': report['fallback']}
            elif report.get('method') == 'angular' and 'cut_radians' not in report:
                order_stage = {'method': 'input_fallback', 'backend': 'native',
                               'reason': 'angular ordering requires two usable dimensions'}
            elif report.get('method') == 'angular':
                order_stage = {'method': 'svd_angular', 'backend': 'numpy.linalg.svd'}
            else:
                order_stage = {'method': 'diagonal', 'backend': 'native'}
            for axis in prior.keys() - retained.keys():
                order_steps[axis].append(order_stage.copy())
            # A cross-axis permutation need not be a rotation of either tree.
            self.row_linkage = self.col_linkage = None
            for axis,(order,cuts,tree) in retained.items():
                setattr(self,'_'+axis+'_order',order);setattr(self,axis+'_breaks',cuts);setattr(self,axis+'_linkage',tree)
        elif self.cluster_dendrogram:
            for ax in ('row', 'col'):
                if (ax in getattr(self, '_algorithm_bindings', {})
                        or getattr(self, '_hard_order_ids', {}).get(ax) is not None):
                    continue
                co = self.row_cluster_order if ax == 'row' else self.col_cluster_order
                if co is None:
                    co = self.cluster_order
                if co is not None and co != 'dendrogram':
                    self._reorder_clusters_by_mean(z, ax)
                    order_steps[ax].append({'method': 'between_block_order', 'mode': co})

        # Within-block ordering — only needed if clustering was non-hierarchical
        # (hierarchical methods already produce dendrogram-based ordering in _run_clustering)
        if (not diagonal or axis_policies['row'].r_tree) and axis_policies['row'].within is None and self.cluster_dendrogram and self.row_breaks is not None and len(self.row_breaks)>0 and (self.row_cluster or 'row' not in explicit_splits):
            if self.row_linkage is None and 'row' not in getattr(self, '_algorithm_bindings', {}):
                self._reorder_within_clusters(z, 'row')
                order_steps['row'].append({'method': 'legacy_within_block_order', 'mode': self.dendrogram_mode})
        if (not diagonal or axis_policies['col'].r_tree) and axis_policies['col'].within is None and self.cluster_dendrogram and self.col_breaks is not None and len(self.col_breaks)>0 and (self.col_cluster or 'col' not in explicit_splits):
            if self.col_linkage is None and 'col' not in getattr(self, '_algorithm_bindings', {}):
                self._reorder_within_clusters(z, 'col')
                order_steps['col'].append({'method': 'legacy_within_block_order', 'mode': self.dendrogram_mode})

        # A separate stage sorts only within final displayed slices. Display
        # visibility is not an ordering gate. Both axes see the same Z source.
        self._within_children={}
        for axis,policy in axis_policies.items():
            cuts=getattr(self,axis+'_breaks')
            if policy.within is None or cuts is None or not len(cuts):continue
            from .within_block_order import order_within_blocks,WithinOrderPolicy
            method=self._visual_options.get(axis+'_cluster_method') or self.cluster_method
            method='ward' if method=='auto' else method
            result=order_within_blocks(within_values,axis,getattr(self,'_'+axis+'_order'),cuts,
                WithinOrderPolicy(policy.within,method,self._visual_options.get(axis+'_distance') or 'euclidean'),
                source_ids=valid_rows if axis=='row' else valid_cols,random_state=self.random_state,
                max_bytes=None if getattr(self,'source_clustering_bytes',self._visual_options.get('max_clustering_bytes',1_073_741_824)) is None else getattr(self,'source_clustering_bytes',self._visual_options.get('max_clustering_bytes',1_073_741_824))-within_reserved)
            setattr(self,'_'+axis+'_order',result.order)
            self._within_children[axis]=result.children
            self.render_report.setdefault('within_block_order',{})[axis]=result.report
            order_steps[axis].append({'method': 'within_block_order', **{k: v for k, v in result.report.items() if k != 'method'},
                                     'mode': policy.within})
        if clip_bounds is not None and (diagonal or new_within):
            np.clip(z,*clip_bounds,out=z)

        # Re-align the per-item cluster labels with the final item order after
        # the between-/within-block reordering (labels stay constant per block).
        if getattr(self, '_row_labels_original', None) is not None:
            self._row_cluster_labels = self._row_labels_original[np.asarray(self._row_order, dtype=int)]
        if getattr(self, '_col_labels_original_idx', None) is not None:
            self._col_cluster_labels = self._col_labels_original_idx[np.asarray(self._col_order, dtype=int)]

        # Resync column cluster labels after any reordering
        if hasattr(self, '_col_labels_original') and self._col_labels_original is not None:
            self._col_cluster_labels = self._col_labels_original[self._col_order]
            if len(self.col_breaks) > 0:
                self.col_breaks = np.where(np.diff(pd.factorize(self._col_cluster_labels)[0]) != 0)[0] + 1

        # Reverse columns (mirror heatmap on Y axis)
        if self.reverse_columns:
            self._col_order = self._col_order[::-1]
            order_steps['col'].append({'method': 'reverse_columns', 'backend': 'native'})
            if len(self.col_breaks) > 0:
                total = len(self._col_order)
                self.col_breaks = [total - b for b in reversed(self.col_breaks)]
            if hasattr(self, '_col_cluster_labels') and self._col_cluster_labels is not None:
                self._col_cluster_labels = self._col_cluster_labels[::-1]

        # Rebind row labels after any between-block reordering, just as columns
        # are rebound below. The numerical order/tree itself is unchanged.
        self.row_names = np.asarray(valid_rows)[self._row_order]

        # Reorder column names
        self.col_names = self.col_names[self._col_order]

        # Reorder matrix and annotations
        if (self.render_backend != 'cpu' and self.style == 'complexheatmap'
                and self.rasterized is not False
                and self.row_compression == 1 and self.col_compression == 1 and not use_sp):
            from .gpu_raster import OrderedMatrix
            self._matrix_sorted = OrderedMatrix(z, self._row_order, self._col_order)
            self._matrix_raw_sorted = OrderedMatrix(self._raw_numeric, self._row_order, self._col_order)
            self.render_report['deferred_ordering'] = True
        else:
            self._matrix_sorted = z[self._row_order, :][:, self._col_order]
            self._matrix_raw_sorted = self._raw_numeric[self._row_order, :][:, self._col_order]
        if hasattr(self._matrix_raw_sorted, 'toarray'):
            self._matrix_raw_sorted = self._matrix_raw_sorted.toarray(order='C')

        if isinstance(z_cluster_data, _sp.spmatrix):
            del z_cluster_data
        elif z_cluster_data is not z:
            del z_cluster_data
        del z; gc.collect()
        
        # Asymmetric compression (separate row/column scaling)
        if self.row_compression > 1 or self.col_compression > 1:
            print(f" [MATH] Compression: Rows={self.row_compression}x, Cols={self.col_compression}x")
            
            h, w = self._matrix_sorted.shape
            
            # Calculate new dimensions
            new_w = int(np.ceil(w / self.col_compression))
            new_h = int(np.ceil(h / self.row_compression))
            
            # Resize matrix
            resized_matrix = cv2.resize(self._matrix_sorted, (new_w, new_h), interpolation=cv2.INTER_AREA)
            self._matrix_sorted = resized_matrix
            
            # Compress annotations and metadata
            
            # Column compression (affects Top/Bottom annotations)
            if self.col_compression > 1:
                indices_w = np.linspace(0, w - 1, new_w).astype(int)
                for ha in self.top_annotations + self.bottom_annotations:
                    if ha.df is not None:
                        ha.df = ha.df.iloc[indices_w].reset_index(drop=True)
                        
                # Compress column names, cluster labels and cluster breaks
                self.col_names = self.col_names[indices_w]
                if getattr(self, '_col_cluster_labels', None) is not None \
                        and len(self._col_cluster_labels) == w:
                    self._col_cluster_labels = self._col_cluster_labels[indices_w]
                if len(self.col_breaks) > 0:
                    scale_factor_w = new_w / w
                    self.col_breaks = (np.asarray(self.col_breaks, dtype=float) * scale_factor_w).astype(int)
                    self.col_breaks = np.unique(self.col_breaks)
                    self.col_breaks = self.col_breaks[self.col_breaks < new_w]
                    self.col_breaks = self.col_breaks[self.col_breaks > 0]
            
            # Row compression (affects Left/Right annotations)
            if self.row_compression > 1:
                indices_h = np.linspace(0, h - 1, new_h).astype(int)
                for ha in self.left_annotations + self.right_annotations:
                    if ha.df is not None:
                        ha.df = ha.df.iloc[indices_h].reset_index(drop=True)
                
                # Compress row names, cluster labels and cluster breaks
                self.row_names = self.row_names[indices_h]
                if getattr(self, '_row_cluster_labels', None) is not None \
                        and len(self._row_cluster_labels) == h:
                    self._row_cluster_labels = self._row_cluster_labels[indices_h]
                if len(self.row_breaks) > 0:
                    scale_factor_h = new_h / h
                    self.row_breaks = (np.asarray(self.row_breaks, dtype=float) * scale_factor_h).astype(int)
                    self.row_breaks = np.unique(self.row_breaks)
                    self.row_breaks = self.row_breaks[self.row_breaks < new_h]
                    self.row_breaks = self.row_breaks[self.row_breaks > 0]

            # After compression the internal ordering indices no longer
            # refer to the original matrix shape. Reset row/col order to
            # the natural ordering of the compressed matrix so subsequent
            # indexing (e.g. mapping annotation DataFrames) uses valid
            # indices matching the compressed dimensions.
            try:
                if self.col_compression > 1:
                    self._col_order = np.arange(new_w, dtype=int)
                if self.row_compression > 1:
                    self._row_order = np.arange(new_h, dtype=int)
            except Exception:
                pass

            print(f" [MATH] New size: {self._matrix_sorted.shape} (Original: {w}x{h} -> {new_w}x{new_h})")
        
        t_compute_end = time.time()
        # Enforce symmetric color range around zero if requested.
        # Only applies when z-scoring is active (vmin/vmax are symmetric
        # around zero); with z_score=False keep the actual data range.
        try:
            if getattr(self, 'symmetric', False) and self.z_score:
                cur_vmin = float(self.vmin) if self.vmin is not None else 0.0
                cur_vmax = float(self.vmax) if self.vmax is not None else 0.0
                limit = max(abs(cur_vmin), abs(cur_vmax), float(self._limit if hasattr(self, '_limit') else 0.0))
                if limit == 0:
                    limit = 1.0
                self.vmin = -limit
                self.vmax = limit
                self._limit = limit
        except Exception:
            pass
        try:
            print(f" [BENCH] total compute (_compute_clustering): {t_compute_end - t_compute_start:.4f}s")
        except Exception:
            pass
        print(" [DEBUG] --- END DATA PREP ---\n" + "="*50)

    def _write_heatmap_blocks(self, f, start_x, start_y, cw, ch):
        """
        Render heatmap as PNG-embedded blocks in SVG.
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        start_x, start_y : int
            Top-left position of heatmap in SVG coordinates
        cw, ch : int
            Width and height of each cell in pixels
        
        Process:
        1. Generate LUT (Blue-White-Red 256-color gradient)
        2. Normalize matrix values to 0-255 range
        3. Iterate through row/column break points
        4. For each block: encode PNG, embed as base64 data URI
        5. Add black borders for pixel-perfect visualization
        
        Handles cluster gaps via col_gap_pixels and row_gap_pixels.
        """
        
        # Generate color lookup table
        lut = self._generate_lut()
        
        # Normalize and scale values
        if self._limit == 0: self._limit = 1.0
        
        # Determine symmetric range for color mapping
        if self.z_score:
            # Z-score: symmetric range [-limit, limit]
            vmin, vmax = -self._limit, self._limit
        else:
            # Non-z-score: keep asymmetric range from clustering stage.
            # This avoids expensive full-matrix min/max scans for large data.
            if self.vmin is not None and self.vmax is not None:
                vmin, vmax = float(self.vmin), float(self.vmax)
            else:
                # Fallback for backward compatibility if clustering wasn't run.
                vmin = float(np.nanmin(self._matrix_sorted))
                vmax = float(np.nanmax(self._matrix_sorted))

        if not np.isfinite(vmin) or not np.isfinite(vmax) or vmax <= vmin:
            vmax = vmin + 1e-6
        
        # NumExpr optimization
        t_norm_start = time.time()
        m_norm = np.clip(self._matrix_sorted, vmin, vmax)
        s = 254.0 / (vmax - vmin)

        # Scale to 0-255 range
        m_norm = ne.evaluate("(m_norm - vmin) * s + 1")

        m_uint8 = m_norm.astype(np.uint8)
        m_uint8[np.isnan(self._matrix_sorted)] = 0
        t_norm_end = time.time()
        print(f" [BENCH] normalization & scaling time: {t_norm_end - t_norm_start:.4f}s")
        
        del m_norm
        gc.collect()

        row_bounds = self._get_bounds(m_uint8.shape[0], self.row_breaks)
        col_bounds = self._get_bounds(m_uint8.shape[1], self.col_breaks)
        # Disable PNG compression: always use level 0 for faster encoding / no compression.
        # The old auto/parameterized logic removed to ensure PNGs are written
        # without compression. If you want to re-enable configurable levels,
        # restore the previous branch using `self.png_compression`.
        png_level = 0

        encode_param = [int(cv2.IMWRITE_PNG_COMPRESSION), png_level]
        encode_time_total = 0.0
        b64_time_total = 0.0
        write_time_total = 0.0

        # Decide rasterization once.
        raster_mode = getattr(self, 'rasterized', False)
        raster_heatmap = (raster_mode is True) or (isinstance(raster_mode, str) and str(raster_mode).lower() in ('full', 'half'))

        MAX_TILE_PX = 2000  # split blocks larger than this (display pixels)

        compose = False

        if raster_heatmap:
            # Build lightweight job list (slice bounds + target placement) and
            # encode each block in parallel. The matrix is already uint8 once,
            # so workers only read views and avoid repeated dtype conversions.
            jobs = []
            current_y = start_y
            job_idx = 0
            for r_start, r_end in row_bounds:
                display_h = int((r_end - r_start) * ch)
                if display_h == 0:
                    continue
                current_x = start_x
                for c_start, c_end in col_bounds:
                    display_w = int((c_end - c_start) * cw)
                    if display_w == 0:
                        continue

                    # split oversized blocks into tiles so no single PNG
                    # exceeds ~MAX_TILE_PX² pixels
                    if display_w > MAX_TILE_PX or display_h > MAX_TILE_PX:
                        n_ct = max(1, int(np.ceil(display_w / MAX_TILE_PX)))
                        n_rt = max(1, int(np.ceil(display_h / MAX_TILE_PX)))
                        for rt in range(n_rt):
                            tr0 = r_start + (r_end - r_start) * rt // n_rt
                            tr1 = r_start + (r_end - r_start) * (rt + 1) // n_rt
                            ty = current_y + int(rt * display_h / n_rt)
                            th = int((tr1 - tr0) * ch)
                            for ct in range(n_ct):
                                tc0 = c_start + (c_end - c_start) * ct // n_ct
                                tc1 = c_start + (c_end - c_start) * (ct + 1) // n_ct
                                tx = current_x + int(ct * display_w / n_ct)
                                tw = int((tc1 - tc0) * cw)
                                jobs.append((job_idx, tr0, tr1, tc0, tc1, tx, ty, tw, th))
                                job_idx += 1
                    else:
                        jobs.append((job_idx, r_start, r_end, c_start, c_end, current_x, current_y, display_w, display_h))
                        job_idx += 1

                    current_x += display_w + self.col_gap_pixels
                current_y += display_h + self.row_gap_pixels

            MAX_BLOCK_PX = 2000  # max dimension of any encoded PNG tile

            # Compose sinks take the raw data directly, skipping the PNG encode
            # + base64 round-trip entirely.  Prefer the parallel BGR path when
            # the sink supports it; PdfSink (no write_raster) additionally
            # accepts the uint8 LUT indices as an indexed-colour image
            # (1 byte/px instead of 3), which makes the PDF far smaller and
            # faster to compress.
            has_raster = hasattr(f, 'write_raster')
            has_indexed = (not has_raster) and hasattr(f, 'write_indexed_raster')
            compose = has_raster or has_indexed
            palette_rgb = None
            if has_indexed:
                try:
                    palette_rgb = np.ascontiguousarray(
                        lut.reshape(-1, 3)[:, ::-1])  # BGR -> RGB
                except Exception:
                    has_indexed = False
                    compose = has_raster

            def _encode_block(job, m_uint8=m_uint8, encode_param=encode_param, lut=lut):
                idx, r0, r1, c0, c1, x, y, w, h = job
                block_idx = m_uint8[r0:r1, c0:c1]

                def _resize(arr, big_interp=cv2.INTER_NEAREST):
                    # if the display block would be huge, downscale to a
                    # reasonable size and let the viewer stretch it
                    if w * h > MAX_BLOCK_PX * MAX_BLOCK_PX:
                        scale = min(MAX_BLOCK_PX / w, MAX_BLOCK_PX / h, 1.0)
                        tw = max(1, int(w * scale))
                        th = max(1, int(h * scale))
                        return cv2.resize(arr, (tw, th), interpolation=big_interp)
                    if arr.shape[0] != h or arr.shape[1] != w:
                        return cv2.resize(arr, (w, h), interpolation=cv2.INTER_NEAREST)
                    return arr

                if has_indexed:
                    # Keep the uint8 LUT indices; the PDF palette reproduces the
                    # exact colours, so no per-pixel RGB expansion is needed.
                    return (idx, r0, r1, c0, c1, x, y, w, h, None, 0.0, 0.0, _resize(block_idx))

                try:
                    block_bgr = lut[block_idx]
                except Exception:
                    block_bgr = np.take(lut, block_idx, axis=0)

                if compose:
                    if w * h > MAX_BLOCK_PX * MAX_BLOCK_PX:
                        scale = min(MAX_BLOCK_PX / w, MAX_BLOCK_PX / h, 1.0)
                        tw = max(1, int(w * scale))
                        th = max(1, int(h * scale))
                        block_bgr = cv2.resize(block_bgr, (tw, th), interpolation=cv2.INTER_AREA)
                    elif block_bgr.shape[0] != h or block_bgr.shape[1] != w:
                        block_bgr = cv2.resize(block_bgr, (w, h), interpolation=cv2.INTER_NEAREST)
                    return (idx, r0, r1, c0, c1, x, y, w, h, None, 0.0, 0.0, block_bgr)

                block_bgr = _resize(block_bgr, cv2.INTER_AREA)

                t_enc0 = time.time()
                ok, img_enc = cv2.imencode('.png', block_bgr, encode_param)
                t_enc1 = time.time()
                enc_t = t_enc1 - t_enc0
                if not ok:
                    return (idx, r0, r1, c0, c1, x, y, w, h, None, enc_t, 0.0, None)

                t_b640 = time.time()
                data_uri = base64.b64encode(memoryview(img_enc)).decode('ascii')
                t_b641 = time.time()
                b64_t = t_b641 - t_b640
                img_bytes = img_enc.tobytes()
                return (idx, r0, r1, c0, c1, x, y, w, h, data_uri, enc_t, b64_t, img_bytes)

            if jobs:
                # Keep worker count bounded to reduce memory pressure.
                max_workers = min(8, max(1, len(jobs)), max(1, (os.cpu_count() or 4)))
                results = []
                t_parallel0 = time.time()
                with ThreadPoolExecutor(max_workers=max_workers) as pool:
                    for out in pool.map(_encode_block, jobs):
                        results.append(out)
                t_parallel1 = time.time()
                encode_time_total = t_parallel1 - t_parallel0

                t_write0 = time.time()
                for _, r0, r1, c0, c1, x, y, w, h, b64_data, enc_t, b64_t, img_bytes in sorted(results, key=lambda t: t[0]):
                    b64_time_total += b64_t
                    if has_indexed and img_bytes is not None and not isinstance(img_bytes, (bytes, bytearray)):
                        # PDF: embed the uint8 LUT indices as an indexed image.
                        f.write_indexed_raster(x, y, w, h, img_bytes, palette_rgb)
                    elif img_bytes is not None and not isinstance(img_bytes, (bytes, bytearray)):
                        # Compose mode: raw BGR array, paste directly.
                        f.write_raster(x, y, w, h, img_bytes)
                    elif b64_data is None:
                        continue
                    # PDF sink: pass the raw PNG bytes directly (no base64
                    # round-trip, no re-parse); SVG keeps the data-URI fragment.
                    elif hasattr(f, 'write_image'):
                        f.write_image(x, y, w, h, img_bytes)
                    else:
                        # Ensure pixel-perfect rendering in SVG viewers by requesting
                        # nearest-neighbor display (no smoothing).
                        img_style = (
                            "image-rendering:pixelated;"
                            "image-rendering:crisp-edges;"
                            "image-rendering:-moz-crisp-edges"
                        )
                        f.write(
                            f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
                            f'style="{img_style}" preserveAspectRatio="none" '
                            f'shape-rendering="crispEdges" '
                            f'xlink:href="data:image/png;base64,{b64_data}"/>'
                        )
                    cbw = self._scale_border(self.cluster_border_width)
                    if cbw > 0:
                        # Stroke drawn entirely OUTSIDE the block (offset by
                        # cbw/2) so it never eats into the first/last row/col.
                        f.write(f'<rect x="{x - cbw/2}" y="{y - cbw/2}" width="{w + cbw}" height="{h + cbw}" fill="none" stroke="black" stroke-width="{cbw}"/>')
                    # Optional per-element borders overlaying the raster block.
                    # Skipped for the PDF sink — at full matrix resolution these
                    # are thousands of sub-pixel rects that would negate the
                    # whole speed gain.
                    if getattr(self, 'heatmap_element_border', False) and not hasattr(f, 'write_image'):
                        # r0..r1 and c0..c1 are data indices; map to cell positions
                        n_rows_block = r1 - r0
                        n_cols_block = c1 - c0
                        try:
                            bw = self._scale_border(float(self.heatmap_element_border_width))
                        except Exception:
                            bw = 0.5
                        bcol = self.heatmap_element_border_color
                        for rr in range(n_rows_block):
                            for cc in range(n_cols_block):
                                cell_x = int(x + cc * cw)
                                cell_y = int(y + rr * ch)
                                f.write(f'<rect x="{cell_x}" y="{cell_y}" width="{cw}" height="{ch}" fill="none" stroke="{bcol}" stroke-width="{bw}" />')
                t_write1 = time.time()
                write_time_total = t_write1 - t_write0

        else:
            current_y = start_y
            # lut is BGR uint8; convert to RGB once for SVG path.
            try:
                lut_rgb = lut[:, ::-1]
            except Exception:
                lut_rgb = lut

            for r_start, r_end in row_bounds:
                display_h = int((r_end - r_start) * ch)
                if display_h == 0:
                    continue

                row_slice = m_uint8[r_start:r_end, :]
                current_x = start_x

                for c_start, c_end in col_bounds:
                    display_w = int((c_end - c_start) * cw)
                    if display_w == 0:
                        continue

                    block_data = row_slice[:, c_start:c_end]
                    n_r, n_c = block_data.shape
                    for rr in range(n_r):
                        for cc in range(n_c):
                            val_idx = int(block_data[rr, cc])
                            r, g, b = int(lut_rgb[val_idx, 0]), int(lut_rgb[val_idx, 1]), int(lut_rgb[val_idx, 2])
                            cell_x = int(current_x + cc * cw)
                            cell_y = int(current_y + rr * ch)
                            if getattr(self, 'heatmap_element_border', False):
                                try:
                                    bw = self._scale_border(float(self.heatmap_element_border_width))
                                except Exception:
                                    bw = 0.5
                                bcol = self.heatmap_element_border_color
                                extra = f' stroke="{bcol}" stroke-width="{bw}"'
                            else:
                                extra = ' stroke="none"'
                            f.write(f'<rect x="{cell_x}" y="{cell_y}" width="{cw}" height="{ch}" fill="rgb({r},{g},{b})"{extra}/>')

                    cbw = self._scale_border(self.cluster_border_width)
                    if cbw > 0:
                        # Stroke drawn entirely OUTSIDE the block (offset by
                        # cbw/2) so it never eats into the first/last row/col.
                        f.write(f'<rect x="{current_x - cbw/2}" y="{current_y - cbw/2}" width="{display_w + cbw}" height="{display_h + cbw}" fill="none" stroke="black" stroke-width="{cbw}"/>')
                    current_x += display_w + self.col_gap_pixels

                current_y += display_h + self.row_gap_pixels
            
        del m_uint8
        gc.collect()
        try:
            if encode_time_total > 0 and not compose:
                print(f" [BENCH] total PNG encode time: {encode_time_total:.4f}s")
        except Exception:
            pass
        try:
            if b64_time_total > 0:
                print(f" [BENCH] total base64 encode time: {b64_time_total:.4f}s")
        except Exception:
            pass
        try:
            if write_time_total > 0:
                print(f" [BENCH] total file write time (image blocks): {write_time_total:.4f}s")
        except Exception:
            pass

    def _is_raster_heatmap(self):
        """True when the heatmap blocks are drawn as embedded PNG images."""
        rm = getattr(self, 'rasterized', False)
        return (rm is True) or (isinstance(rm, str) and str(rm).lower() in ('full', 'half'))





    def _write_cluster_labels(self, f, heatmap_x, heatmap_y, cell_w, n_cols):
        if not self.show_cluster_labels:
            return
        labels_arr = getattr(self, '_col_cluster_labels', None)
        if labels_arr is None or len(labels_arr) == 0:
            return

        col_bounds = self._get_bounds(n_cols, self.col_breaks)
        font_size = self._auto_font(self.cluster_label_fontsize, ref=cell_w)

        # y position: directly above the top annotation band
        annot_h = sum(len(ha.df.columns) * (self._annot_height(ha) + self._annot_gap_px) for ha in self.top_annotations if ha.df is not None) if self.top_annotations else 0
        label_y = heatmap_y - self.row_gap_pixels - annot_h - 4

        current_x = heatmap_x
        for (b_start, b_end) in col_bounds:
            block_w = int((b_end - b_start) * cell_w)
            if block_w == 0:
                continue
            cx = int(current_x + block_w / 2)
            cluster_val = str(labels_arr[b_start])
            f.write(
                f'<text x="{cx}" y="{label_y}" '
                f'transform="rotate(-90, {cx}, {label_y})" '
                f'font-family="Arial" font-size="{font_size}" '
                f'text-anchor="start" dominant-baseline="middle">'
                f'{_escape_xml(cluster_val)}</text>\n'
            )
            current_x += block_w + self.col_gap_pixels

    def _draw_annotations(self, f, annot_list, start_x, start_y, pixel_size, total_items, direction):
        """
        Coordinate rendering of multiple annotation bars.
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        annot_list : list
            SimpleAnnotation or ExpressionAnnotation objects to render
        start_x, start_y : int
            Base position for annotation bars
        pixel_size : int
            Width/height of each annotation cell
        total_items : int
            Total number of rows or columns (in heatmap coordinates)
        direction : str
            'up', 'down', 'left', 'right' - position relative to heatmap
        
        Passes break points, gaps, and direction to each annotation's draw() method.
        Automatically reverses order for 'up'/'left' for correct visual stacking.
        """
        if not annot_list: return
        from .slice_geometry import gap_total
        
        # Select break points based on direction
        if direction in ['left', 'right']:
            bounds = self._get_bounds(total_items, self.row_breaks)
            from .slice_geometry import slice_gaps
            gap = slice_gaps(self,'row')
        else:
            bounds = self._get_bounds(total_items, self.col_breaks)
            from .slice_geometry import slice_gaps
            gap = slice_gaps(self,'column')

        # Set cursor to starting position
        # If 'up' or 'left': build from heatmap edge outward (negative direction)
        # In coordinate system: start_x/y is heatmap edge
        # Annotation objects calculate exact cursor position internally
        
        # Process list - no reverse needed (annotations handle ordering internally)
        # Annotations render in blocks
        # We direct them where each block should start
        
        current_cursor = start_x if direction in ['left', 'right'] else start_y
        
        # Direction-aware iteration
        # up/left: last element closest to heatmap -> draw first at start position
        # down/right: first element closest -> draw first
        
        iterable = reversed(annot_list) if direction in ['up', 'left'] else annot_list
        
        for ha in iterable:

            # Save starting coordinates for this annotation band
            pre_x, pre_y = start_x, start_y

            # Calculate block size (number of annotation columns). If the
            # annotation has no DataFrame (e.g. BoxplotAnnotation that relies
            # on renderer data), assume a single annotation column.
            if getattr(ha, 'df', None) is not None:
                n_annot_cols = len(ha.df.columns)
            else:
                n_annot_cols = 1
            n_annot_cols = getattr(ha, 'n_tracks', n_annot_cols)
            annot_size = n_annot_cols * (self._annot_height(ha) + self._annot_gap_px)

            # Attach band metadata so annotation can position labels
            # reliably relative to the reserved band area.
            ha._band_pre_x = pre_x
            ha._band_pre_y = pre_y
            ha._band_annot_size = annot_size
            ha._band_direction = direction

            # Call annotation's own draw method
            ha.draw(
                f=f,
                start_x=start_x, # Base line (heatmap edge)
                start_y=start_y, # Base line
                pixel_size=pixel_size,
                bounds=bounds,
                gap_pixels=gap,
                direction=direction,
                renderer=self
            )

            # Draw an overlay border for the annotation band (ensures visibility)
            try:
                if getattr(ha, 'border', False) and not getattr(ha, '_draws_own_border', False):
                    pad = int(getattr(ha, 'border_padding', 0))
                    bcol = getattr(ha, 'border_color', None) or self.heatmap_element_border_color
                    bwidth = self._resolve_border_width(getattr(ha, 'border_width', None))

                    if direction in ['left', 'right']:
                        total_h = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds]) + gap_total(gap,max(0,len(bounds)-1))
                        if direction == 'left':
                            band_x = int(pre_x - annot_size)
                        else:
                            band_x = int(pre_x)
                        band_y = int(pre_y)
                        band_w = int(annot_size)
                        band_h = int(total_h)
                    else:
                        total_w = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds]) + gap_total(gap,max(0,len(bounds)-1))
                        band_x = int(pre_x)
                        band_y = int(pre_y) if direction in ['down', 'bottom'] else int(pre_y - annot_size)
                        band_w = int(total_w)
                        band_h = int(annot_size)

                    f.write(f'<rect x="{band_x - bwidth/2}" y="{band_y - bwidth/2}" width="{band_w + bwidth}" height="{band_h + bwidth}" fill="none" stroke="{bcol}" stroke-width="{bwidth}" />')
            except Exception:
                pass

            if direction == 'up': start_y -= annot_size
            elif direction == 'down': start_y += annot_size
            elif direction == 'left': start_x -= annot_size
            elif direction == 'right': start_x += annot_size

    def _write_dendrograms(self, f, heat_x, heat_y, heat_w, heat_h, col_dendro_h, row_dendro_w):
        """
        Draw hierarchical clustering dendrograms.
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        heat_x, heat_y : int
            Heatmap x, y position in SVG coordinates
        heat_w, heat_h : int
            Heatmap width and height
        col_dendro_h : int
            Height (pixels) reserved for column dendrogram
        row_dendro_w : int
            Width (pixels) reserved for row dendrogram
        
        Draws column dendrogram above heatmap (if col_linkage exists)
        and row dendrogram to the left (if row_linkage exists).
        """
        print(f"[DEBUG] _write_dendrograms called: col_linkage={self.col_linkage is not None}, row_linkage={self.row_linkage is not None}")
        style = 'stroke="black" stroke-width="1" fill="none"'
        f.write(f'<g id="dendro" {style}>')
        if self.col_linkage is not None:
            self._write_dendro_paths(f, self.col_linkage, heat_w, col_dendro_h, 'top', heat_x, heat_y - col_dendro_h - 10)
        if self.row_linkage is not None:
            self._write_dendro_paths(f, self.row_linkage, row_dendro_w, heat_h, 'left', heat_x - row_dendro_w - 10, heat_y)
        f.write('</g>')

    def _write_dendro_paths(self, f, Z, w, h, orient, base_x, base_y, cell_size=None, breaks=None, gap_pixels=0, branch_gp=None, node_gp=None):
        """
        Render dendrogram tree paths to SVG.
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        Z : ndarray
            Linkage matrix from scipy.cluster.hierarchy.linkage
        w, h : int
            Canvas width and height for dendrogram
        orient : str
            'top' (horizontal) or 'left' (vertical) orientation
        base_x, base_y : int
            Canvas translation x, y for dendrogram placement
        cell_size : int, optional
            Heatmap cell width (top) or height (left). Used with breaks/gap_pixels
            to map dendrogram coordinates to actual heatmap cell positions.
        breaks : array-like, optional
            Cluster break indices (col_breaks for top, row_breaks for left).
        gap_pixels : int
            Gap size between clusters.
        """
        group_bounds = getattr(Z, '_display_block_bounds', None)
        group_tree = group_bounds is not None
        item_tree=getattr(Z,'_display_item_tree',False)
        custom_tree=group_tree or item_tree
        ddata = {} if custom_tree else dendrogram(Z, no_plot=True)
        styled = branch_gp is not None or node_gp is not None
        if hasattr(Z, '_display_leaf_positions') or styled or group_tree:
            n = len(Z) + 1
            leaf_positions = getattr(Z,'_display_leaf_positions',None)
            if group_tree:
                # Resolve centers in physical pixels *before* merging nodes.
                # Interpolating tree midpoints through nonuniform gaps would
                # pull internal branches away from their children's midpoint.
                bounds = np.asarray(group_bounds)
                gaps = np.full(n-1,gap_pixels) if np.ndim(gap_pixels)==0 else np.asarray(gap_pixels)
                step = cell_size if cell_size is not None else (h if orient in ('left','right') else w)/bounds[-1]
                leaf_positions = (bounds[:-1]+bounds[1:])*step/2.+np.r_[0.,np.cumsum(gaps)]
            elif item_tree:
                slots=(np.asarray(leaf_positions)-5.)/10.
                if cell_size is not None:
                    counts=np.searchsorted([] if breaks is None else breaks,slots,side='right')
                    offsets=counts*gap_pixels if np.ndim(gap_pixels)==0 else np.r_[0.,np.cumsum(gap_pixels)][counts]
                    leaf_positions=(slots+.5)*cell_size+offsets
                else:
                    leaf_positions=(slots+.5)*(h if orient in ('left','right') else w)/n
            if leaf_positions is None:
                leaf_positions=np.empty(n)
                leaf_positions[np.asarray(ddata['leaves'])]=np.arange(n)*10.+5.
            positions = np.r_[leaf_positions, np.zeros(n - 1)]
            heights = np.r_[np.zeros(n), np.asarray(Z)[:, 2]]
            if custom_tree and not getattr(Z,'_preserve_item_heights',False) and np.any(heights[n:]==0):
                # Equal profiles need visible terminal branches, including ties
                # within an otherwise positive tree. Confine graphical levels
                # below the smallest positive distance; retain real Z heights.
                depths=np.zeros(2*n-1)
                for i,row in enumerate(Z):
                    if heights[n+i]==0:
                        depths[n+i]=1.+max(depths[int(row[0])],depths[int(row[1])])
                positive=heights[heights>0]
                unit=(float(np.min(positive))*.1 if len(positive) else 1.)/max(depths.max(),1.)
                heights+=depths*unit
            if custom_tree and not getattr(Z,'_preserve_item_heights',False):
                # Reserve at most one pixel (and at most 10% of the band) for
                # terminal stems. Otherwise tiny positive distances, or ties
                # beside a very distant group, round into invisible branches.
                depth=w if orient in ('left','right') else h
                fraction=min(1.,max(0.,depth)*.1)/max(float(depth),1e-12)
                heights[n:]=(1.-fraction)*heights[n:]+fraction*np.max(heights)
            icoord, dcoord = [], []
            for i, row in enumerate(Z):
                left, right = map(int, row[:2])
                positions[n + i] = (positions[left] + positions[right]) / 2.
                icoord.append([positions[left], positions[left], positions[right], positions[right]])
                height = heights[n+i]
                dcoord.append([heights[left], height, height, heights[right]])
            ddata = {'icoord': icoord, 'dcoord': dcoord}
        if 'icoord' not in ddata:
            return
        
        xs_arr = np.array(ddata['icoord'])
        ys_arr = np.array(ddata['dcoord'])
        if len(xs_arr) == 0:
            return
        mx, my = (np.max(xs_arr) or 1), (np.max(ys_arr) or 1)
        
        # Build gap-aware position mapping
        # scipy places leaves at 5, 15, 25, ..., 5 + 10*(n-1) (spacing of 10)
        # but heatmap cells have gaps between clusters.
        # Interpolate from uniform space to pixel space.
        if custom_tree:
            def _map_x(x):
                return x
        elif cell_size is not None and breaks is not None and len(xs_arr) > 0:
            n_leaves = Z.shape[0] + 1
            if n_leaves > 0:
                src_pos = np.arange(n_leaves, dtype=float) * 10.0 + 5.0
                counts=np.searchsorted(breaks,np.arange(n_leaves),side='right')
                offsets=counts*gap_pixels if np.ndim(gap_pixels)==0 else np.r_[0,np.cumsum(gap_pixels)][counts]
                dst_pos = np.arange(n_leaves,dtype=float)*cell_size+offsets+cell_size/2.
                def _map_x(x):
                    return np.interp(x, src_pos, dst_pos)
            else:
                def _map_x(x):
                    return x * w / mx
        else:
            def _map_x(x):
                return x * w / mx
        
        path_cmds = []
        shared_options=getattr(self,'_shared_dend_options',{}).get('row' if orient in ('left','right') else 'col',{})
        power = shared_options.get('power',self.dendro_power)
        if power < 1.0 and my > 0:
            cutoff = 0.15 * my
            pow_cut = (cutoff / my) ** power * my
            def _scale(ys):
                a = np.array(ys, dtype=float)
                result = a.copy()
                mask = a >= cutoff
                if np.any(mask):
                    result[mask] = (a[mask] / my) ** power * my
                mask = (a > 0) & (a < cutoff)
                if np.any(mask):
                    t = a[mask] / cutoff
                    result[mask] = a[mask] * (1 - t) + pow_cut * t
                return result
            sy_scale = 1.0
        else:
            def _scale(ys):
                return ys
            sy_scale = 1.0
        if orient in ('top','bottom'):
            sy = h * sy_scale / my
            y_bias = h * (1 - sy_scale)
            for merge_index,(xs, ys) in enumerate(zip(xs_arr, ys_arr)):
                ys_s = _scale(ys)
                y0 = base_y + h - y_bias - ys_s[0] * sy
                y1 = base_y + h - y_bias - ys_s[1] * sy
                y2 = base_y + h - y_bias - ys_s[2] * sy
                y3 = base_y + h - y_bias - ys_s[3] * sy
                if orient=='bottom':
                    y0,y1,y2,y3=(2*base_y+h-value for value in (y0,y1,y2,y3))
                x0_pix = base_x + _map_x(xs[0])
                x1_pix = base_x + _map_x(xs[1])
                x2_pix = base_x + _map_x(xs[2])
                x3_pix = base_x + _map_x(xs[3])
                pts = f"{x0_pix:.1f},{y0:.1f} {x1_pix:.1f},{y1:.1f} {x2_pix:.1f},{y2:.1f} {x3_pix:.1f},{y3:.1f}"
                if styled:
                    from .tree_styles import style_branch
                    points=[tuple(map(float,pair.split(','))) for pair in pts.split()]
                    path_cmds.append(style_branch(self,points,merge_index,branch_gp,node_gp))
                else:path_cmds.append(f'<polyline points="{pts}" />')
        elif orient in ('left','right'):
            sy = h / mx
            sx = w * sy_scale / my
            x_bias = w * (1 - sy_scale)
            for merge_index,(xs, ys) in enumerate(zip(xs_arr, ys_arr)):
                ys_s = _scale(ys)
                x0 = base_x + w - x_bias - ys_s[0] * sx
                x1 = base_x + w - x_bias - ys_s[1] * sx
                x2 = base_x + w - x_bias - ys_s[2] * sx
                x3 = base_x + w - x_bias - ys_s[3] * sx
                if orient=='right':
                    x0,x1,x2,x3=(2*base_x+w-value for value in (x0,x1,x2,x3))
                y0_pix = base_y + _map_x(xs[0])
                y1_pix = base_y + _map_x(xs[1])
                y2_pix = base_y + _map_x(xs[2])
                y3_pix = base_y + _map_x(xs[3])
                pts = f"{x0:.1f},{y0_pix:.1f} {x1:.1f},{y1_pix:.1f} {x2:.1f},{y2_pix:.1f} {x3:.1f},{y3_pix:.1f}"
                if styled:
                    from .tree_styles import style_branch
                    points=[tuple(map(float,pair.split(','))) for pair in pts.split()]
                    path_cmds.append(style_branch(self,points,merge_index,branch_gp,node_gp))
                else:path_cmds.append(f'<polyline points="{pts}" />')
        
        if path_cmds:
            f.write("".join(path_cmds))
        if not group_tree and shared_options.get('separator',getattr(self, '_show_parent_dend_line', None)) is True:
            from .parent_dendrogram import child_parent_height, dashed_separator
            boundary = getattr(Z, "_parent_boundary", None)
            if boundary is None:
                boundary = child_parent_height(Z, breaks)
            if boundary is not None:
                level = float(np.asarray(_scale([boundary]))[0]) / my
                n_leaves = len(Z) + 1
                if item_tree:first,last=float(np.min(leaf_positions)),float(np.max(leaf_positions))
                else:first, last = _map_x(5.), _map_x(5. + 10. * (n_leaves - 1))
                if orient in ('top', 'bottom'):
                    y = base_y + h * (level if orient == 'bottom' else 1. - level)
                    start, end = (base_x + first, y), (base_x + last, y)
                else:
                    x = base_x + w * (level if orient == 'right' else 1. - level)
                    start, end = (x, base_y + first), (x, base_y + last)
                f.write(dashed_separator(start, end, getattr(self, 'dpi', 96)))

    def _generate_lut(self):
        """Sample the selected palette in OpenCV's BGR channel order."""
        from .palettes import _continuous_palette_colors
        colors = _continuous_palette_colors(self.cmap, native=self.style == 'complexheatmap')
        if colors is not None:
            from .style import ColorMapping
            return ColorMapping(np.linspace(0, 1, len(colors)), colors).lut()
        if self.style == 'complexheatmap':
            from .style import ColorMapping
            if isinstance(self.cmap, ColorMapping):
                if self.vmin is not None and self.vmax is not None and self.vmax > self.vmin:
                    rgb = self.cmap(np.linspace(float(self.vmin), float(self.vmax), 256), bytes=True)
                    return rgb[:, ::-1].copy()
                return self.cmap.lut()
        try:
            import matplotlib
            from matplotlib import cm
            from matplotlib.colors import LinearSegmentedColormap, to_rgb
        except ImportError:
            # Fallback: simple BWR mapping as prior behavior
            vals = np.linspace(0, 1, 256)
            cols = np.zeros((256, 3), dtype=np.uint8)
            cols[:, 0] = np.linspace(255, 0, 256).astype(np.uint8)   # B -> 255->0
            cols[:, 1] = np.linspace(255, 255, 256).astype(np.uint8) # G -> 255
            cols[:, 2] = np.linspace(0, 255, 256).astype(np.uint8)   # R -> 0->255
            return cols

        # Determine user-requested colormap
        cmap_spec = getattr(self, 'cmap', None)

        try:
            if cmap_spec is None or cmap_spec == 'auto':
                # Default Blue-White-Red
                colors = ["#0000FF", "#FFFFFF", "#FF0000"]
                cmap = LinearSegmentedColormap.from_list("custom_bwr", colors, N=256)
            elif isinstance(cmap_spec, (list, tuple)):
                # List of colors -> build linear colormap
                cmap = LinearSegmentedColormap.from_list("custom_list", list(cmap_spec), N=256)
            elif isinstance(cmap_spec, str):
                # Named matplotlib cmap
                try:
                    cmap = matplotlib.colormaps.get_cmap(cmap_spec).resampled(256)
                except Exception:
                    # Fallback to default if unknown name
                    colors = ["#0000FF", "#FFFFFF", "#FF0000"]
                    cmap = LinearSegmentedColormap.from_list("custom_bwr", colors, N=256)
            else:
                # If a Colormap instance was passed
                cmap = cmap_spec

            vals = np.linspace(0, 1, 256)
            cols = cmap(vals)
            cols = (cols[:, :3] * 255).astype(np.uint8)
            # RGB -> BGR for OpenCV
            cols = cols[:, ::-1]
            return cols
        except Exception:
            # Safe fallback: zeros
            return np.zeros((256, 1, 3), dtype=np.uint8)
    


    def _get_bounds(self, total, breaks):
        """
        Convert cluster break points to (start, end) index tuples.
        
        Parameters:
        -----------
        total : int
            Total number of items (rows or columns)
        breaks : list
            Sorted list of cluster boundary indices
        
        Returns:
        --------
        list of (start, end) tuples covering full range [0, total]
        with gaps inserted at cluster break points for visualization.
        
        Example: total=100, breaks=[30, 70] -> [(0, 30), (30, 70), (70, 100)]
        """
        bounds = []
        start = 0
        for b in breaks:
            bounds.append((start, b))
            start = b
        bounds.append((start, total))
        return bounds
    
    def _write_rownames(self, f, start_x, start_y, cell_h):
        """
        Render row labels on the right side of heatmap.
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        start_x : int
            X-position for row name text (typically heatmap width + 10)
        start_y : int
            Y-position of first row (baseline for positioning)
        cell_h : int
            Height of each row cell in pixels
        
        Process:
        --------
        1. Determines font size from self.row_fontsize or calculates auto-scale
        2. Gets row name bounds using break points (self.row_breaks)
        3. Iterates through row clusters to render text at center
        4. Each name positioned at vertical center of its row bounds
        5. Writes SVG text element with Arial font, white fill
        
        Notes:
        - Font size auto-scales from cell_h (grows with the heatmap) unless
          ``row_fontsize`` is set explicitly
        - Skips rendering if calculated font_size < 4pt
        - One name per row (even if clustered)
        """
        
        font_size = self._auto_font(self.row_fontsize, ref=cell_h)
        
        if font_size < 4: return

        f.write(f'<g id="row_names" font-family="Arial" font-size="{font_size}" dominant-baseline="middle">')
        
        current_y = start_y
        row_bounds = self._get_bounds(len(self.row_names), self.row_breaks)
        
        for r_start, r_end in row_bounds:
            for i in range(r_start, r_end):
                if i >= len(self.row_names): break
                name = self.row_names[i]
                
                # Text Y position at cell center
                text_y = current_y + (cell_h / 2)
                f.write(f'<text x="{start_x}" y="{text_y}">{_escape_xml(name)}</text>')
                current_y += cell_h
            
            current_y += self.row_gap_pixels
            
        f.write('</g>')

    def _write_colnames(self, f, start_x, start_y, cell_w):
        """
        Render column labels below the heatmap (rotated 90 degrees).
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        start_x : int
            X-position of first column (baseline for positioning)
        start_y : int
            Y-position for column name text (typically heatmap height + margin)
        cell_w : int
            Width of each column cell in pixels
        
        Process:
        --------
        1. Determines font size from self.col_fontsize or auto-scales from cell_w
        2. Gets column bounds using break points (self.col_breaks)
        3. Iterates through column clusters
        4. Positions each name at column center, rotated -90 degrees
        5. Writes SVG text with transform for vertical orientation
        
        Notes:
        - Text rotated -90° (reads bottom-to-top)
        - Font size auto-scales from cell_w (grows with the heatmap) unless
          ``col_fontsize`` is set explicitly
        - One name per column (even if clustered)
        - Uses text-anchor="end" for proper rotation alignment
        """
        
        font_size = self._auto_font(self.col_fontsize, ref=cell_w)
            
        if font_size < 4: return

        f.write(f'<g id="col_names" font-family="Arial" font-size="{font_size}" text-anchor="end">')
        
        current_x = start_x
        col_bounds = self._get_bounds(len(self.col_names), self.col_breaks)
        
        for c_start, c_end in col_bounds:
            for i in range(c_start, c_end):
                if i >= len(self.col_names): break
                name = self.col_names[i]
                
                text_x = current_x + (cell_w / 2)
                # Rotate text -90 degrees around its anchor
                f.write(f'<text x="{text_x}" y="{start_y}" transform="rotate(-90, {text_x}, {start_y})">{_escape_xml(name)}</text>')
                current_x += cell_w
            
            current_x += self.col_gap_pixels
            
        f.write('</g>')

    def _get_legend_size(self):
        """Calculate required pixel space for legend display.

        Returns:
        --------
        (legend_w, legend_h) : tuple
            Width and height in pixels needed to accommodate all annotation legends
        
        Process:
        --------
        1. Returns (0, 0) if no annotations present
        2. Iterates through self.all_annotations (SimpleAnnotation objects)
        3. For each annotation, gets its unique categories and color assignments
        4. Calculates items: one box + label per category
        5. Wraps legend items into rows (max 4 columns per row for width constraint)
        6. Total height = num_rows * (item_height + padding)
        
        Calculation Details:
        ---
        - Item height: 20px (color box + text)
        - Row padding: 10px
        - Column width: 150px per item
        - Layout: 4 columns × n rows
        
        Returns None values handled by caller's safe access pattern.
        """
        if not hasattr(self, 'all_annotations') or not self.all_annotations:
            return 0, 0

        from .annotation import SimpleAnnotation

        max_total_width = 0
        total_height_accumulator = 0

        # Iterate through all annotations (top, bottom, left, right).
        # Only categorical annotations are rendered in the legend (same filter
        # as _write_legend); numeric bars (ExpressionAnnotation etc.) would
        # otherwise inflate the reserved width/height with their many values.
        for ha in self.all_annotations:
            if ha.df is None: continue
            if not isinstance(ha, SimpleAnnotation) and not hasattr(ha, 'colors'):
                continue

            # Process each column in the annotation DataFrame
            for col_name in ha.df.columns:
                vals = ha.df[col_name].astype(str).fillna('').str.strip().values
                unique_vals = sorted(list(set(vals)))

                # Limit legend entries if too many unique values
                if len(unique_vals) > 50: unique_vals = unique_vals[:50]

                # Font size: explicit legend_fontsize wins, else the
                # annotation's own explicit size, else auto-scale from the
                # rendered heatmap.
                font_size = self._auto_font(
                    self.legend_fontsize if self.legend_fontsize is not None
                    else getattr(ha, 'fontsize', None)
                )

                # Width estimation – account for 2-column split
                n_items = len(unique_vals)
                split_cols = 2 if n_items > 12 else 1
                title_len = len(str(col_name))
                max_val_len = 0
                for val in unique_vals:
                    if len(str(val)) > max_val_len: max_val_len = len(str(val))
                
                max_char_len = max(title_len, max_val_len)
                box_size = int(font_size * 1.25)
                text_width = int(max_char_len * (font_size * 0.65))
                col_width = box_size + 15 + text_width + 30
                total_width = col_width * split_cols
                
                if total_width > max_total_width:
                    max_total_width = total_width

                # Height estimation (per-column rows)
                line_height = int(font_size * 2.1)
                items_per_col = (n_items + split_cols - 1) // split_cols
                block_height = int(line_height * 1.2) + (items_per_col * line_height)
                
                total_height_accumulator += block_height + 20

        return max_total_width, total_height_accumulator
    
    def _write_legend(self, f, x, y):
        """
        Render categorical legend for all SimpleAnnotation objects.
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        x, y : int
            Top-left corner position for legend box
        
        Process:
        --------
        1. Iterates through self.all_annotations (SimpleAnnotation objects only)
        2. For each annotation's DataFrame columns:
           - Extracts unique values (capped at 50 for readability)
           - Gets color mapping via annotation.get_color()
        3. Groups legend items into 4-column layout
        4. Renders colored square (12px) + text label for each category
        5. Writes SVG group with title, borders, and item positioning
        
        Layout Details:
        ------
        - Title above legend box
        - Items arranged 4 per row
        - Each item: colored box (12×12px) + category label
        - Row spacing: 20px between rows
        - Box background: light gray (#f0f0f0 fill)
        
        Handles:
        - Missing categories (NaN values)
        - Font size from self.legend_fontsize or annotation.fontsize
        - Long category names (text wrapping via SVG default behavior)
        """
        if not hasattr(self, 'all_annotations') or not self.all_annotations: return
        
        from .annotation import SimpleAnnotation

        current_y = y
        
        for ha in self.all_annotations:
            if ha.df is None: continue
            
            # Skip non-categorical annotations (e.g., Barplot)
            if not isinstance(ha, SimpleAnnotation) and not hasattr(ha, 'colors'):
                continue
            
            # Now safely access .colors attribute
            user_colors = ha.colors if ha.colors is not None else {}
            
            for col_name in ha.df.columns:
                vals = ha.df[col_name].astype(str).fillna('').str.strip().values
                unique_vals = sorted(list(set(vals)))
                PALETTE = None

                # Font size: explicit legend_fontsize wins, else the
                # annotation's own explicit size, else auto-scale from the
                # rendered heatmap.
                font_size = self._auto_font(
                    self.legend_fontsize if self.legend_fontsize is not None
                    else getattr(ha, 'fontsize', None)
                )

                title_size = font_size + 2
                box_size = int(font_size * 1.25)
                line_height = int(font_size * 2.1)
                
                # Category group
                f.write(f'<g transform="translate({x},{current_y})">')
                f.write(f'<text x="0" y="0" font-family="Arial" font-size="{title_size}" font-weight="bold">{_escape_xml(col_name)}</text>')
                
                # Space after title
                row_y = int(line_height * 0.7)

                # Use two columns when there are many distinct values.
                n_items = len(unique_vals)
                split_cols = 2 if n_items > 12 else 1
                items_per_col = (n_items + split_cols - 1) // split_cols

                # Estimate the column width using the longest label.
                max_label_len = max(len(str(v)) for v in unique_vals) if unique_vals else 0
                col_width = int(box_size + 15 + max_label_len * (font_size * 0.65) + 30)

                for col_idx in range(split_cols):
                    start_i = col_idx * items_per_col
                    end_i = min(start_i + items_per_col, n_items)
                    col_x = col_idx * col_width

                    for local_i, global_i in enumerate(range(start_i, end_i)):
                        val = unique_vals[global_i]
                        str_val = str(val).strip()
                        fill_color = "#cccccc"
                        display_val = str_val

                        is_nan = (str_val.lower() == 'nan' or str_val == 'None' or str_val == '')

                        if is_nan and (val not in user_colors):
                            fill_color = "#FFFFFF"
                            display_val = "NA"
                        else:
                            matched = False
                            if val in user_colors:
                                fill_color = user_colors[val]
                                matched = True
                            elif str_val.replace('.','',1).isdigit():
                                try:
                                    if float(str_val) in user_colors: 
                                        fill_color = user_colors[float(str_val)]
                                        matched = True
                                    elif int(float(str_val)) in user_colors:
                                        fill_color = user_colors[int(float(str_val))]
                                        matched = True
                                except: pass

                            if not matched:
                                if PALETTE is None:PALETTE=_generate_distinct_colors(len(unique_vals),getattr(ha,'cmap',None))
                                rgb = PALETTE[global_i % len(PALETTE)]
                                fill_color = f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"

                        if isinstance(fill_color, (tuple, list)) and len(fill_color) >= 3:
                             fill_color = f"rgb({fill_color[0]},{fill_color[1]},{fill_color[2]})"

                        item_y = int(row_y + local_i * line_height)
                        # Whole-pixel outline so the colour swatch is clearly
                        # bordered (also crisp in raster output). Scales a bit
                        # with the swatch so it stays visible on big canvases.
                        sw_border = max(1, int(round(box_size * 0.05)))
                        f.write(f'<rect x="{col_x}" y="{item_y}" width="{box_size}" height="{box_size}" fill="{fill_color}" stroke="black" stroke-width="{sw_border}"/>')
                        f.write(f'<text x="{col_x + box_size + 10}" y="{item_y + font_size}" font-family="Arial" font-size="{font_size}">{_escape_xml(display_val)}</text>')

                    visible_rows = max(items_per_col, end_i - start_i)
                
                f.write('</g>')
                total_block_h = visible_rows * line_height + int(line_height * 0.7)
                current_y += total_block_h + int(line_height * 1.8)

    def _map_colors(self, vals, user_colors, palette=None):
        """
        Map categorical values to RGB color tuples.
        
        Parameters:
        -----------
        vals : array-like
            Values to map (strings or numeric)
        user_colors : dict or None
            User-provided color mapping {value: color_spec}
            Color specs can be: hex strings, RGB tuples, or matplotlib color names
        
        Returns:
        --------
        color_map : dict
            Mapping {value: (R, G, B) tuple} where R,G,B in range [0,255]
        
        Process:
        --------
        1. Defines fallback palette of 9 distinct RGB colors
        2. For each unique value:
           - If user_colors provided, lookup by exact value or numeric variant
           - If NaN/None/empty → white (255,255,255)
           - Otherwise use next palette color
        3. Attempts matplotlib color conversion if available
        
        Handles:
        - String numeric values (e.g., "1.5" vs float 1.5)
                                if direction == 'up': start_y -= annot_size
                                elif direction == 'down': start_y += annot_size
                                elif direction == 'left': start_x -= annot_size
                                elif direction == 'right': start_x += annot_size
        user_colors = user_colors or {}
        """
        unique_vals = sorted(list(set(vals)))
        # Resolve lazily: a complete explicit mapping never depends on a palette.
        PALETTE = None
        def fallback(index):
            nonlocal PALETTE
            if PALETTE is None:
                chosen=palette if palette is not None else getattr(self,'_visual_options',{}).get('discrete_palette')
                PALETTE=_generate_distinct_colors(len(unique_vals),chosen)
            return PALETTE[index]
        
        # Matplotlib color conversion (name -> RGB)
        try:
            from matplotlib.colors import to_rgb
            HAS_MATPLOTLIB = True
        except ImportError:
            HAS_MATPLOTLIB = False

        color_map = {}

        for i, val in enumerate(unique_vals):
            str_val = str(val).strip()
            
            # Handle NaN/missing values - default to white
            if (str_val.lower() == 'nan' or str_val == 'None' or str_val == '') and (val not in user_colors):
                color_map[val] = (255, 255, 255)
                continue

            matched_color = None
            
            # Search in user-provided colors
            if val in user_colors:
                matched_color = user_colors[val]
            elif str_val.replace('.','',1).isdigit(): 
                try:
                    val_num = float(str_val)
                    if val_num in user_colors: matched_color = user_colors[val_num]
                    elif int(val_num) in user_colors: matched_color = user_colors[int(val_num)]
                except: pass

            # Convert color code
            if matched_color:
                try:
                    if HAS_MATPLOTLIB:
                        rgb = to_rgb(matched_color)
                        # RGB to BGR conversion
                        bgr = (int(rgb[2]*255), int(rgb[1]*255), int(rgb[0]*255))
                    else:
                        bgr = (128, 128, 128)
                    color_map[val] = bgr
                except:
                    rgb=fallback(i);color_map[val]=(rgb[2],rgb[1],rgb[0])
            else:
                # Use default palette – convert RGB to BGR to match _map_colors contract
                rgb = fallback(i)
                color_map[val] = (rgb[2], rgb[1], rgb[0])

        return [color_map[v] for v in vals]

    def _write_scoring(self, f, x, y):
        """
        Render color scale bar with actual vmin/vmax labels.
        
        The LUT is always Blue (index 0) → White (index 127) → Red (index 255).
        For z-scored data the range is symmetric around 0, for raw data the
        range follows self.vmin / self.vmax.
        """
        # Determine the actual range used by the heatmap
        if self.z_score:
            if self._limit == 0:
                self._limit = 1.0
            vmin = -self._limit
            vmax = self._limit
            mid_val = 0.0
        else:
            # Ensure vmin/vmax are available
            if self.vmin is None or self.vmax is None:
                mat = self._matrix_sorted
                self.vmin = float(np.nanmin(mat))
                self.vmax = float(np.nanmax(mat))
            vmin = float(self.vmin)
            vmax = float(self.vmax)
            if vmax <= vmin:
                vmax = vmin + 1e-6
            mid_val = (vmin + vmax) / 2.0

        font_size, bar_width, bar_height, spacing, zoom = self._scoring_geometry()

        f.write(f'<text x="{x}" y="{y + spacing}" font-family="Arial" font-size="{font_size + 2}" font-weight="bold">Scoring</text>')

        y_offset = y + int(60 * zoom)

        lut = self._generate_lut()
        try:
            lut_rgb = lut[:, ::-1]
        except Exception:
            lut_rgb = np.zeros((256, 3), dtype=np.uint8)
            lut_rgb[:, 2] = np.linspace(0, 255, 256).astype(np.uint8)
            lut_rgb[:, 1] = 255
            lut_rgb[:, 0] = np.linspace(255, 0, 256).astype(np.uint8)

        # Render the colorbar as a single PNG image instead of 256 individual
        # 1px rects — a run of stacked hairline rects can show a white seam in
        # some PDF rasterisers, and the image is identical but smaller/faster.
        idxs = (255 - (np.arange(bar_height, dtype=np.float64) / bar_height) * 255)
        idxs = np.clip(idxs.astype(int), 0, 255)
        bar_colors_rgb = np.asarray(lut_rgb)[idxs]              # (bar_height, 3) RGB
        bar_img = np.repeat(bar_colors_rgb[:, np.newaxis, ::-1], bar_width, axis=1).astype(np.uint8)  # BGR
        ok, bar_png = cv2.imencode('.png', bar_img, [int(cv2.IMWRITE_PNG_COMPRESSION), 1])
        bar_b64 = base64.b64encode(bar_png).decode('ascii')
        f.write(
            f'<image x="{x}" y="{y_offset}" width="{bar_width}" height="{bar_height}" '
            f'preserveAspectRatio="none" style="image-rendering:pixelated;image-rendering:crisp-edges" '
            f'shape-rendering="crispEdges" xlink:href="data:image/png;base64,{bar_b64}"/>'
        )

        f.write(f'<rect x="{x}" y="{y_offset}" width="{bar_width}" height="{bar_height}" fill="none" stroke="black" stroke-width="1"/>')

        text_x = x + bar_width + int(10 * zoom)

        # Max value (red, top)
        f.write(f'<text x="{text_x}" y="{y_offset - int(5 * zoom)}" font-family="Arial" font-size="{font_size}" fill="black" font-weight="bold" dominant-baseline="hanging">{vmax:+.2f}</text>')

        # Midpoint value (white, middle)
        middle_y = y_offset + bar_height // 2
        f.write(f'<text x="{text_x}" y="{middle_y}" font-family="Arial" font-size="{font_size}" fill="black" dominant-baseline="middle">{mid_val:+.2f}</text>')

        # Min value (blue, bottom)
        f.write(f'<text x="{text_x}" y="{y_offset + bar_height + int(2 * zoom)}" font-family="Arial" font-size="{font_size}" fill="black" font-weight="bold" dominant-baseline="text-after-edge">{vmin:+.2f}</text>')

        # Return the y below the colorbar where the legend starts. Keep it tight
        # (just below the value labels) so no large empty gap remains above the
        # legend when the scaling factor is large.
        return y_offset + bar_height + int(12 * zoom)
