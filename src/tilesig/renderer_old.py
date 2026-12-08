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

MAX_DENDRO_GENES = 3000

class ClusterMapPlotter:
    def __init__(
        self,
        df=None,
        df_filter=None,
        annotations=None,
        col_split=None,
        row_split=None,
        row_cluster=True,
        col_cluster=True,
        row_cluster_map=None,
        col_cluster_map=None,
        col_split_gap=0.5,
        row_split_gap=1.0,
        row_dendro=True,
        col_dendro=True,
        dendro_power=1.0,
        label='values',
        show_rownames=False,
        show_colnames=False,
        cmap='seismic',
        row_compression=1,
        col_compression=1,
        vmin=None,
        vmax=None,
        z_score=True,
        symmetric=True,
        heatmap_element_border=False,
        heatmap_element_border_color="#000000",
        heatmap_element_border_width=0.5,
        rasterized=False,
        png_compression=None,
        output_width=3000,
        aspect_ratio=3/4,
        row_fontsize=None,
        col_fontsize=None,
        legend_fontsize=None,
        scoring_fontsize=None,
        random_state=None,
        cluster_method='auto',
        use_sparse=None,
        kmeans_batch_size=None,
        kmeans_n_init='auto',
        z_clip_percentile=1,
    ):
        """
        Initialize ClusterMapPlotter for heatmap generation.
        
        Parameters:
        -----------
        cluster_method : str
            Clustering algorithm to use:
        use_sparse : bool or None
            If True, use sparse matrix internally when data has >50% zeros.
        z_clip_percentile : float
            Percentile for z-score clipping. 1 = clip at 1% and 99%.
            5 = clip at 5% and 95% (narrower range, less contrast).
            0 = no clipping (full range).
            If None, auto-detect. Sparse reduces RAM and speeds up KMeans
            on highly sparse data (e.g. single-cell).
        kmeans_batch_size : int or None
            MiniBatchKMeans batch size. None = auto (4096 rows / 1024 cols).
            Lower = less RAM but slower convergence. Set to 256-512 on slow PCs.
        kmeans_n_init : int or str
            Number of KMeans initializations. 'auto' = 3, lower (1) is faster.
            - 'auto'  : sklearn default (3 init with different seeds)
            - 1       : fastest, single init (slightly less stable)
            - 'auto'             : Ward (≤3000) or MiniBatchKMeans (>3000)
            - 'ward'             : Ward + maxclust cut
            - 'average'          : Average linkage (UPGMA) + maxclust
            - 'complete'         : Complete linkage + maxclust
            - 'single'           : Single linkage + maxclust (fast, no pdist)
            - 'ward_dynamic'     : Ward + dynamic tree cut
            - 'average_dynamic'  : Average + dynamic tree cut
            - 'single_dynamic'   : Single + dynamic tree cut
            - 'kmeans'           : MiniBatchKMeans (always)
            - 'pca_kmeans'       : PCA + MiniBatchKMeans
        
        
        Parameters:
        -----------
        df : pd.DataFrame
            Expression matrix (genes x samples or features x samples)
        df_filter : list, optional
            Filter rows to include specific samples/conditions
        annotations : list, optional
            SimpleAnnotation or ExpressionAnnotation objects
        col_split, row_split : list, optional
            Column/row cluster labels for dendrogram split
        row_cluster_map, col_cluster_map : dict/Series/DataFrame, optional
            Optional user-provided cluster assignments. If provided, these
            mappings (indexed by row/column names with cluster labels as
            values) will be used to order and split clusters instead of
            computing clustering from the data.
        row_cluster, col_cluster : bool
            Enable hierarchical clustering (default: True)
        col_split_gap, row_split_gap : float
            Gap size multipliers between clusters
        label : str
            Column name for filtering (default: 'values')
        show_rownames, show_colnames : bool
            Display row/column names in output
        cmap : str
            Matplotlib colormap name (default: 'seismic')
        row_compression, col_compression : int
            Compression factors for large matrices (>5000 elements)
        vmin, vmax, center : float, optional
            Value scale limits (if None: auto from data)
        z_score : bool
            Apply z-score with 1% percentile clipping (default: True)
        rasterized : bool
            Rasterize heatmap blocks for smaller SVG (default: False)
        png_compression : int, optional
            PNG compression level for rasterized blocks (0..9).
            If None, auto mode is used (faster for very large non-z-score data).
        output_width : int
            Canvas width in pixels (default: 3000)
        aspect_ratio : float
            Height/width ratio (default: 0.75)
        row_fontsize, col_fontsize, legend_fontsize, scoring_fontsize : int, optional
            Font sizes (auto if None)
        """
        # Save data
        if df is None:
            raise ValueError("Data (df) is required.")
        
        self.df = df
        self.raw_matrix = df
        self.df_filter = df_filter
        
        # Save parameters
        self.col_split = col_split
        self.row_split = row_split
        self.row_cluster = row_cluster
        self.col_cluster = col_cluster
        self.row_dendro = row_dendro
        self.col_dendro = col_dendro
        self.dendro_power = max(0.0, min(1.0, dendro_power))
        # User-provided cluster mappings (row/column name -> cluster label)
        self.row_cluster_map = row_cluster_map
        self.col_cluster_map = col_cluster_map
        
        self.col_gap_pixels = int(col_split_gap * 10)
        self.row_gap_pixels = int(row_split_gap * 10)
        
        self.label = label
        self.show_rownames = show_rownames
        self.show_colnames = show_colnames
        
        self.cmap = cmap 
        
        self.vmin = vmin
        self.vmax = vmax
        # Heatmap per-element border options
        self.heatmap_element_border = bool(heatmap_element_border)
        self.heatmap_element_border_color = heatmap_element_border_color
        try:
            self.heatmap_element_border_width = float(heatmap_element_border_width)
        except Exception:
            self.heatmap_element_border_width = 0.5
        self.center = None
        self.z_score = z_score
        # If True, enforce symmetric color range around zero (vmin=-limit, vmax=+limit)
        self.symmetric = bool(symmetric)
        self.rasterized = rasterized
        self.png_compression = png_compression
        self.output_width = output_width
        # Allow simple aspect specification: float, tuple/list (w,h), or strings like
        # '3:4', '16:9', '16:9 portrait', or '16:9 landscape'.
        self.aspect_ratio = self._parse_aspect_ratio(aspect_ratio)
        
        self.row_compression = max(1, int(row_compression))
        self.col_compression = max(1, int(col_compression))
        self.row_fontsize = row_fontsize
        self.col_fontsize = col_fontsize
        self.legend_fontsize = legend_fontsize
        self.scoring_fontsize = scoring_fontsize
        self.random_state = random_state
        self.cluster_method = cluster_method
        self.use_sparse = use_sparse
        self.kmeans_batch_size = kmeans_batch_size
        if kmeans_n_init == 'auto':
            self.kmeans_n_init = 1
        else:
            self.kmeans_n_init = max(1, int(kmeans_n_init))
        self.z_clip_percentile = max(0, float(z_clip_percentile))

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

    def save(self, output_path):
        """
        Main rendering pipeline: cluster, normalize, and save heatmap as SVG.
        
        Parameters:
        -----------
        output_path : str
            File path for SVG output (directories created if needed)
        
        Process:
        1. Call _compute_clustering() to prepare data
        2. Calculate cell dimensions and annotation sizes
        3. Render heatmap blocks, annotations, dendrograms
        4. Draw row/column names, scoring bar, legend
        5. Write complete SVG document
        
        Generates SVG with proper coordinate system, embedded PNG data,
        and scalable vector graphics for legends and labels.
        """
        
        # Create output directory
        import os
        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir)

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
        # Use row_names and col_names from clustering (already filtered)
        sorted_cols = np.array(self.col_names)[self._col_order]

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
            return

        cell_w = max(1, int(round(self.output_width / n_cols)))
        # Protect aspect ratio
        desired_h = (n_cols * cell_w * self.aspect_ratio) / n_rows
        cell_h = max(1, int(round(desired_h)))

        heatmap_w = (n_cols * cell_w) + (len(self.col_breaks) * self.col_gap_pixels)
        heatmap_h = (n_rows * cell_h) + (len(self.row_breaks) * self.row_gap_pixels)

        # Calculate annotation thicknesses
        def get_thickness(annot_list):
            # Compute reserved thickness for annotations. If an annotation
            # has no backing DataFrame (e.g. BoxplotAnnotation using renderer
            # data), assume a single logical column so we still reserve space.
            total = 0
            for ha in annot_list:
                if getattr(ha, 'df', None) is not None:
                    ncols = len(ha.df.columns)
                else:
                    ncols = 1
                total += ncols * (ha.height + 5)
            return total

        top_h = get_thickness(self.top_annotations)
        bottom_h = get_thickness(self.bottom_annotations)
        left_w = get_thickness(self.left_annotations)
        right_w = get_thickness(self.right_annotations)

        # Increase reserved space to include the annotation gap area plus any
        # per-annotation border padding and a small extra safety margin so
        # annotation borders/boxes won't collide with neighboring text.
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

        # Margins
        dendro_size = 200
        margin_top = 60 + top_h + (dendro_size if (self.col_split or self.col_dendro) else 0)
        margin_left = 200 + left_w + (dendro_size if (self.row_split or self.row_dendro) else 0)
        
        heatmap_x = margin_left
        heatmap_y = margin_top

        # Calculate final canvas size
        leg_w, leg_h = self._get_legend_size()
        row_names_w = 150 if self.show_rownames else 0
        col_names_h = 100 if self.show_colnames else 0

        full_w = int(heatmap_x + heatmap_w + right_w + row_names_w + leg_w + 100)
        full_h = int(heatmap_y + heatmap_h + bottom_h + col_names_h + 200)

        print(f" [RENDER] Saving to: {output_path} ({full_w}x{full_h})")
        
        t_save_start = time.time()
        # Build SVG in memory first to drastically reduce many small disk writes.
        # This trades memory for much lower file I/O syscall overhead.
        svg_buf = io.StringIO()
        f = svg_buf
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{full_w}" height="{full_h}" viewBox="0 0 {full_w} {full_h}">')
        f.write('<rect width="100%" height="100%" fill="white" />')

        # Heatmap
        t_heatmap_start = time.time()
        self._write_heatmap_blocks(f, heatmap_x, heatmap_y, cell_w, cell_h)
        t_heatmap_end = time.time()
        print(f" [BENCH] _write_heatmap_blocks time: {t_heatmap_end - t_heatmap_start:.4f}s")
        
        # Annotations
        t_annot_draw_start = time.time()
        # Use configured gap pixels around the heatmap so annotation bands
        # respect the user-provided split gap multipliers.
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

        # Scoring/Colorbar
        t_scoring_start = time.time()
        scoring_y = self._write_scoring(f, heatmap_x + heatmap_w + right_w + row_names_w + 30, margin_top)
        t_scoring_end = time.time()
        print(f" [BENCH] _write_scoring time: {t_scoring_end - t_scoring_start:.4f}s")
        
        # Leave extra space between the scoring bar and the legend.
        t_legend_start = time.time()
        self._write_legend(f, heatmap_x + heatmap_w + right_w + row_names_w + 30, scoring_y + 60)
        t_legend_end = time.time()
        print(f" [BENCH] _write_legend time: {t_legend_end - t_legend_start:.4f}s")
        
        f.write('</svg>')
        svg_text = svg_buf.getvalue()

        t_disk_write_start = time.time()
        with open(output_path, 'w', encoding='utf-8') as out_f:
            out_f.write(svg_text)
        t_disk_write_end = time.time()

        t_save_end = time.time()
        print(f" [BENCH] disk write time (single write): {t_disk_write_end - t_disk_write_start:.4f}s")
        print(f" [BENCH] total save() file write time: {t_save_end - t_save_start:.4f}s")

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

        df_numeric = self.raw_matrix.apply(pd.to_numeric, errors='coerce')
        df_cleaned = df_numeric.dropna(how='all', axis=0).dropna(how='all', axis=1)
        
        if df_cleaned.empty:
            raise ValueError("ERROR: No valid numeric data!")

        df_cleaned = df_cleaned.fillna(0)
        
        # Synchronize all annotations with cleaned data
        valid_cols = df_cleaned.columns.astype(str)
        valid_rows = df_cleaned.index.astype(str)

        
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
        vals_dense = np.ascontiguousarray(df_cleaned.values.astype(np.float32))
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
            sp_means = np.asarray(vals_sparse.mean(axis=1), dtype=np.float32)
            sq = vals_sparse.copy()
            sq.data **= 2
            sp_means_sq = np.asarray(sq.mean(axis=1), dtype=np.float32)
            sp_stds = np.sqrt(np.maximum(sp_means_sq - sp_means**2, 1e-10))
            sp_stds[sp_stds == 0] = 1.0
            del sq
        else:
            self._raw_numeric = vals_dense.copy()
            sp_means = sp_stds = vals_sparse = None

        # Normalization: z-score or raw data
        t_cluster_prep_start = time.time()
        if self.z_score:
            if use_sp:
                # Sparse mean/std computed above; densify for z-score
                z = vals_dense  # reuse the original dense buffer
                np.subtract(z, sp_means, out=z)
                np.divide(z, sp_stds, out=z)
                z[~np.isfinite(z)] = 0
                z_cluster_data = z  # dense, used for clustering too
            else:
                # Dense in-place path (existing)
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
            np.clip(z, -self._limit, self._limit, out=z)
            z_cluster = z
            t_cluster_prep_end = time.time()
            print(f" [BENCH] z_cluster prep (z_score=True): {t_cluster_prep_end - t_cluster_prep_start:.4f}s")
        else:
            if use_sp:
                # Keep sparse for clustering; only need clip info for display
                z = vals_dense  # dense copy for display (clipped raw)
                if self.vmin is not None and self.vmax is not None:
                    self.vmin = float(self.vmin)
                    self.vmax = float(self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                    np.clip(z, self.vmin, self.vmax, out=z)
                else:
                    p = self.z_clip_percentile
                    if p > 0:
                        lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
                    else:
                        lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
                    self.vmin = float(lc)
                    self.vmax = float(uc)
                    np.clip(z, self.vmin, self.vmax, out=z)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                # Cluster on sparse data directly (MiniBatchKMeans supports CSR)
                z_cluster_data = vals_sparse
            else:
                z = vals_dense
                if self.vmin is not None and self.vmax is not None:
                    self.vmin = float(self.vmin)
                    self.vmax = float(self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                    np.clip(z, self.vmin, self.vmax, out=z)
                else:
                    p = self.z_clip_percentile
                    if p > 0:
                        lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
                    else:
                        lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
                    self.vmin = float(lc)
                    self.vmax = float(uc)
                    np.clip(z, self.vmin, self.vmax, out=z)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                c_means = bn.nanmean(z, axis=1)[:, np.newaxis].astype(np.float32)
                c_stds = bn.nanstd(z, axis=1, ddof=1)[:, np.newaxis].astype(np.float32)
                c_stds[c_stds == 0] = 1.0
                z_cluster_data = ne.evaluate("(z - c_means) / c_stds")
                z_cluster_data[~np.isfinite(z_cluster_data)] = 0
            t_cluster_prep_end = time.time()
            print(f" [BENCH] z_cluster prep (z_score=False): {t_cluster_prep_end - t_cluster_prep_start:.4f}s")
        
        # --- Clustering helper ---
        nr, nc = z.shape

        def _run_clustering(data, n_clusters, data_label):
            if data_label == 'row':
                linkage_attr = 'row_linkage'
                order_attr = '_row_order'
                breaks_attr = 'row_breaks'
            else:
                linkage_attr = 'col_linkage'
                order_attr = '_col_order'
                breaks_attr = 'col_breaks'

            n_items = data.shape[0]
            method = self.cluster_method

            # Resolve auto: hierarchical for small, KMeans for large
            if method == 'auto':
                if n_items <= MAX_DENDRO_GENES:
                    method = 'ward'
                else:
                    method = 'kmeans'

            if method == 'kmeans':
                if self.kmeans_batch_size is not None:
                    batch = self.kmeans_batch_size
                else:
                    batch = 4096 if data_label == 'row' else 1024
                # Auto reduce dimensions with TruncatedSVD when features >> samples
                n_samp, n_feat = data.shape
                use_svd = n_feat > max(200, n_samp * 2)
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
                return

            if method == 'pca_kmeans':
                from sklearn.decomposition import PCA
                batch = 4096 if data_label == 'row' else 1024
                n_pcs = min(50, n_items - 1, data.shape[1] - 1)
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
                return

            # Hierarchical methods via fastcluster
            linkage_map = {'ward': 'ward', 'average': 'average', 'complete': 'complete', 'single': 'single',
                           'ward_dynamic': 'ward', 'average_dynamic': 'average', 'complete_dynamic': 'complete',
                           'single_dynamic': 'single'}
            fc_method = linkage_map.get(method, 'ward')
            is_dynamic = 'dynamic' in method

            t0 = time.time()
            # linkage_vector only supports 'single', 'centroid', 'median', 'ward'
            # For 'average' and 'complete', use pdist + linkage instead
            vector_methods = {'ward', 'ward_dynamic', 'single'}
            if fc_method in vector_methods:
                Z = fastcluster.linkage_vector(data, method=fc_method)
            else:
                from scipy.spatial.distance import pdist
                D = pdist(data, metric='euclidean')
                Z = fastcluster.linkage(D, method=fc_method)
            t1 = time.time()
            print(f" [BENCH] {data_label} linkage (fastcluster, {fc_method}) : {t1 - t0:.4f}s")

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

        # --- Apply user-provided cluster map ---
        def _apply_cluster_map(mapping, valid_labels, n_total, axis):
            rc = mapping
            if isinstance(rc, pd.DataFrame):
                if rc.shape[1] >= 2:
                    s = pd.Series(rc.iloc[:, 1].values, index=rc.iloc[:, 0].astype(str).values)
                else:
                    s = rc.iloc[:, 0]
            elif isinstance(rc, pd.Series):
                s = rc
            elif isinstance(rc, dict):
                s = pd.Series(rc)
            else:
                raise ValueError(f"{axis}_cluster_map must be dict, Series or DataFrame")
            s = s.reindex(valid_labels).astype(object).fillna('__UNASSIGNED__')
            order_list = []
            for cat in pd.unique(s):
                idxs = np.where(s.values == cat)[0].tolist()
                if idxs:
                    order_list.extend(idxs)
            if len(order_list) != n_total:
                remaining = [i for i in range(n_total) if i not in order_list]
                order_list.extend(remaining)
            return np.array(order_list, dtype=int), s

        n_clusters_row = self.row_split if self.row_split else 1
        n_clusters_col = self.col_split if self.col_split else 1
        z_T = np.ascontiguousarray(z_cluster_data.T) if not isinstance(z_cluster_data, _sp.spmatrix) else z_cluster_data.T

        # Parallel row + column clustering (both are independent)
        from concurrent.futures import ThreadPoolExecutor, as_completed

        def _cluster_rows():
            if self.row_cluster:
                if self.row_cluster_map is not None:
                    self._row_order, s = _apply_cluster_map(self.row_cluster_map, valid_rows, nr, 'row')
                    rlabels = s.values[self._row_order]
                    self.row_breaks = np.where(np.diff(pd.factorize(rlabels)[0]) != 0)[0] + 1
                else:
                    _run_clustering(z_cluster_data, n_clusters_row, 'row')
            else:
                self._row_order = np.arange(nr)
            self.row_names = self.row_names[self._row_order]

        def _cluster_cols():
            if self.col_cluster:
                if self.col_cluster_map is not None:
                    self._col_order, s = _apply_cluster_map(self.col_cluster_map, valid_cols, nc, 'col')
                    clabels = s.values[self._col_order]
                    self.col_breaks = np.where(np.diff(pd.factorize(clabels)[0]) != 0)[0] + 1
                else:
                    _run_clustering(z_T, n_clusters_col, 'col')
            else:
                self._col_order = np.arange(nc)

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

        # Reorder column names
        self.col_names = self.col_names[self._col_order]

        # Reorder matrix and annotations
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
                        
                # Compress column names and cluster breaks
                self.col_names = self.col_names[indices_w]
                if len(self.col_breaks) > 0:
                    scale_factor_w = new_w / w
                    self.col_breaks = (self.col_breaks * scale_factor_w).astype(int)
                    self.col_breaks = np.unique(self.col_breaks)
                    self.col_breaks = self.col_breaks[self.col_breaks < new_w]
                    self.col_breaks = self.col_breaks[self.col_breaks > 0]
            
            # Row compression (affects Left/Right annotations)
            if self.row_compression > 1:
                indices_h = np.linspace(0, h - 1, new_h).astype(int)
                for ha in self.left_annotations + self.right_annotations:
                    if ha.df is not None:
                        ha.df = ha.df.iloc[indices_h].reset_index(drop=True)
                
                # Compress row names and cluster breaks
                self.row_names = self.row_names[indices_h]
                if len(self.row_breaks) > 0:
                    scale_factor_h = new_h / h
                    self.row_breaks = (self.row_breaks * scale_factor_h).astype(int)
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
        # Enforce symmetric color range around zero if requested. This
        # ensures that vmin/vmax are always +/- the same limit even when
        # the user supplied vmin/vmax manually.
        try:
            if getattr(self, 'symmetric', False):
                # compute current extreme and use symmetric bounds
                cur_vmin = float(self.vmin) if self.vmin is not None else 0.0
                cur_vmax = float(self.vmax) if self.vmax is not None else 0.0
                limit = max(abs(cur_vmin), abs(cur_vmax), float(self._limit if hasattr(self, '_limit') else 0.0))
                # avoid zero-limit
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
                    jobs.append((job_idx, r_start, r_end, c_start, c_end, current_x, current_y, display_w, display_h))
                    job_idx += 1
                    current_x += display_w + self.col_gap_pixels
                current_y += display_h + self.row_gap_pixels

            def _encode_block(job, m_uint8=m_uint8, encode_param=encode_param, lut=lut):
                idx, r0, r1, c0, c1, x, y, w, h = job
                block_idx = m_uint8[r0:r1, c0:c1]
                try:
                    block_bgr = lut[block_idx]
                except Exception:
                    block_bgr = np.take(lut, block_idx, axis=0)

                if block_bgr.shape[0] != h or block_bgr.shape[1] != w:
                    block_bgr = cv2.resize(block_bgr, (w, h), interpolation=cv2.INTER_NEAREST)

                t_enc0 = time.time()
                ok, img_enc = cv2.imencode('.png', block_bgr, encode_param)
                t_enc1 = time.time()
                enc_t = t_enc1 - t_enc0
                if not ok:
                    return (idx, r0, r1, c0, c1, x, y, w, h, None, enc_t, 0.0)

                t_b640 = time.time()
                data_uri = base64.b64encode(memoryview(img_enc)).decode('ascii')
                t_b641 = time.time()
                b64_t = t_b641 - t_b640
                return (idx, r0, r1, c0, c1, x, y, w, h, data_uri, enc_t, b64_t)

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
                for _, r0, r1, c0, c1, x, y, w, h, b64_data, enc_t, b64_t in sorted(results, key=lambda t: t[0]):
                    b64_time_total += b64_t
                    if b64_data is None:
                        continue
                    # Ensure pixel-perfect rendering in SVG viewers by requesting
                    # nearest-neighbor display (no smoothing).
                    img_style = (
                        "image-rendering: pixelated; "
                        "image-rendering: crisp-edges; "
                        "image-rendering: -moz-crisp-edges; "
                        "-webkit-optimize-contrast;"
                    )
                    f.write(
                        f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
                        f'style="{img_style}" preserveAspectRatio="none" '
                        f'xlink:href="data:image/png;base64,{b64_data}"/>'
                    )
                    f.write(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="black" stroke-width="1"/>')
                    # Optional per-element borders overlaying the raster block
                    if getattr(self, 'heatmap_element_border', False):
                        # r0..r1 and c0..c1 are data indices; map to cell positions
                        n_rows_block = r1 - r0
                        n_cols_block = c1 - c0
                        try:
                            bw = float(self.heatmap_element_border_width)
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
                                    bw = float(self.heatmap_element_border_width)
                                except Exception:
                                    bw = 0.5
                                bcol = self.heatmap_element_border_color
                                f.write(f'<rect x="{cell_x}" y="{cell_y}" width="{cw}" height="{ch}" fill="rgb({r},{g},{b})" stroke="{bcol}" stroke-width="{bw}" />')
                            else:
                                f.write(f'<rect x="{cell_x}" y="{cell_y}" width="{cw}" height="{ch}" fill="rgb({r},{g},{b})" stroke="none"/>')

                    f.write(f'<rect x="{current_x}" y="{current_y}" width="{display_w}" height="{display_h}" fill="none" stroke="black" stroke-width="1"/>')
                    current_x += display_w + self.col_gap_pixels

                current_y += display_h + self.row_gap_pixels
            
        del m_uint8
        gc.collect()
        try:
            if encode_time_total > 0:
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
        
        # Select break points based on direction
        if direction in ['left', 'right']:
            bounds = self._get_bounds(total_items, self.row_breaks)
            gap = self.row_gap_pixels
        else:
            bounds = self._get_bounds(total_items, self.col_breaks)
            gap = self.col_gap_pixels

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
            annot_size = n_annot_cols * (ha.height + 5)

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
                if getattr(ha, 'border', False):
                    pad = int(getattr(ha, 'border_padding', 0))
                    bcol = getattr(ha, 'border_color', '#000000')
                    bwidth = getattr(ha, 'border_width', 1)

                    if direction in ['left', 'right']:
                        total_h = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds]) + max(0, (len(bounds)-1)) * gap
                        if direction == 'left':
                            band_x = int(pre_x - annot_size)
                        else:
                            band_x = int(pre_x)
                        band_y = int(pre_y)
                        band_w = int(annot_size)
                        band_h = int(total_h)
                    else:
                        total_w = sum([(b_end - b_start) * pixel_size for (b_start, b_end) in bounds]) + max(0, (len(bounds)-1)) * gap
                        band_x = int(pre_x)
                        band_y = int(pre_y) if direction in ['down', 'bottom'] else int(pre_y - annot_size)
                        band_w = int(total_w)
                        band_h = int(annot_size)

                    f.write(f'<rect x="{band_x}" y="{band_y}" width="{band_w}" height="{band_h}" fill="none" stroke="{bcol}" stroke-width="{bwidth}" />')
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

    def _write_dendro_paths(self, f, Z, w, h, orient, base_x, base_y, cell_size=None, breaks=None, gap_pixels=0):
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
        ddata = dendrogram(Z, no_plot=True)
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
        if cell_size is not None and breaks is not None and len(xs_arr) > 0:
            n_leaves = Z.shape[0] + 1
            if n_leaves > 0:
                src_pos = np.arange(n_leaves, dtype=float) * 10.0 + 5.0
                dst_pos = (np.arange(n_leaves, dtype=float) * cell_size
                           + np.searchsorted(breaks, np.arange(n_leaves)) * gap_pixels
                           + cell_size / 2.0)
                def _map_x(x):
                    return np.interp(x, src_pos, dst_pos)
            else:
                def _map_x(x):
                    return x * w / mx
        else:
            def _map_x(x):
                return x * w / mx
        
        path_cmds = []
        power = self.dendro_power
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
        if orient == 'top':
            sy = h * sy_scale / my
            y_bias = h * (1 - sy_scale)
            for xs, ys in zip(xs_arr, ys_arr):
                ys_s = _scale(ys)
                y0 = base_y + h - y_bias - ys_s[0] * sy
                y1 = base_y + h - y_bias - ys_s[1] * sy
                y2 = base_y + h - y_bias - ys_s[2] * sy
                y3 = base_y + h - y_bias - ys_s[3] * sy
                x0_pix = base_x + _map_x(xs[0])
                x1_pix = base_x + _map_x(xs[1])
                x2_pix = base_x + _map_x(xs[2])
                x3_pix = base_x + _map_x(xs[3])
                pts = f"{x0_pix:.1f},{y0:.1f} {x1_pix:.1f},{y1:.1f} {x2_pix:.1f},{y2:.1f} {x3_pix:.1f},{y3:.1f}"
                path_cmds.append(f'<polyline points="{pts}" />')
        elif orient == 'left':
            sy = h / mx
            sx = w * sy_scale / my
            x_bias = w * (1 - sy_scale)
            for xs, ys in zip(xs_arr, ys_arr):
                ys_s = _scale(ys)
                x0 = base_x + w - x_bias - ys_s[0] * sx
                x1 = base_x + w - x_bias - ys_s[1] * sx
                x2 = base_x + w - x_bias - ys_s[2] * sx
                x3 = base_x + w - x_bias - ys_s[3] * sx
                y0_pix = base_y + _map_x(xs[0])
                y1_pix = base_y + _map_x(xs[1])
                y2_pix = base_y + _map_x(xs[2])
                y3_pix = base_y + _map_x(xs[3])
                pts = f"{x0:.1f},{y0_pix:.1f} {x1:.1f},{y1_pix:.1f} {x2:.1f},{y2_pix:.1f} {x3:.1f},{y3_pix:.1f}"
                path_cmds.append(f'<polyline points="{pts}" />')
        
        if path_cmds:
            f.write("".join(path_cmds))

    def _generate_lut(self):
        """
        Generate Blue-White-Red 256-color lookup table.
        
        Returns:
        --------
        lut : numpy array
            Shape (256, 1, 3) with dtype uint8
            Each row is [B, G, R] color values for value index 0-255
            Index 0 = blue (#0000FF)
            Index 127 ≈ white (#FFFFFF)
            Index 255 = red (#FF0000)
        
        Uses matplotlib LinearSegmentedColormap if available for smooth interpolation.
        Falls back to zeros array if matplotlib not installed (graceful degradation).
        
        OpenCV convention: BGR order (not RGB) for cv2.LUT() compatibility.
        """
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
                    cmap = cm.get_cmap(cmap_spec, 256)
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
        - Font size auto-scales based on cell_h: min 10pt, max 16pt
        - Skips rendering if calculated font_size < 4pt
        - One name per row (even if clustered)
        """
        
        if self.row_fontsize is not None:
            font_size = int(self.row_fontsize)
        else:
            font_size = max(10, int(cell_h * 0.8))
            font_size = min(font_size, 16)
        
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
                f.write(f'<text x="{start_x}" y="{text_y}">{name}</text>')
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
        - Font size auto-scales: min 10pt, max 16pt
        - One name per column (even if clustered)
        - Uses text-anchor="end" for proper rotation alignment
        """
        
        # Font size logic
        if self.col_fontsize is not None:
            font_size = int(self.col_fontsize)
        else:
            # Automatic sizing based on cell width
            font_size = max(10, int(cell_w * 0.8))
            font_size = min(font_size, 16)
            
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
                f.write(f'<text x="{text_x}" y="{start_y}" transform="rotate(-90, {text_x}, {start_y})">{name}</text>')
                current_x += cell_w
            
            current_x += self.col_gap_pixels
            
        f.write('</g>')

    def _get_legend_size(self):
        """
        Calculate required pixel space for legend display.
        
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

        max_total_width = 0
        total_height_accumulator = 0

        # Iterate through all annotations (top, bottom, left, right)
        for ha in self.all_annotations:
            if ha.df is None: continue
            
            # Process each column in the annotation DataFrame
            for col_name in ha.df.columns:
                vals = ha.df[col_name].astype(str).str.strip().values
                unique_vals = sorted(list(set(vals)))
                
                # Limit legend entries if too many unique values
                if len(unique_vals) > 50: unique_vals = unique_vals[:50]

                # Font size
                font_size = 12
                if hasattr(ha, 'fontsize'): font_size = ha.fontsize
                if self.legend_fontsize is not None: font_size = int(self.legend_fontsize)

                # Width estimation
                title_len = len(str(col_name))
                max_val_len = 0
                for val in unique_vals:
                    if len(str(val)) > max_val_len: max_val_len = len(str(val))
                
                max_char_len = max(title_len, max_val_len)
                box_size = int(font_size * 1.25)
                text_width = int(max_char_len * (font_size * 0.7)) 
                block_width = box_size + 15 + text_width + 20
                
                if block_width > max_total_width:
                    max_total_width = block_width

                # Height estimation
                line_height = int(font_size * 2.1)
                block_height = int(line_height * 1.2) + (len(unique_vals) * line_height)
                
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
        
        PALETTE = [
            (255, 100, 100), (100, 255, 100), (100, 100, 255),
            (255, 255, 100), (255, 100, 255), (100, 255, 255),
            (128, 0, 128),   (0, 128, 128),   (128, 128, 0)
        ]

        for ha in self.all_annotations:
            if ha.df is None: continue
            
            # Skip non-categorical annotations (e.g., Barplot)
            if not isinstance(ha, SimpleAnnotation) and not hasattr(ha, 'colors'):
                continue
            
            # Now safely access .colors attribute
            user_colors = ha.colors if ha.colors is not None else {}
            
            for col_name in ha.df.columns:
                vals = ha.df[col_name].astype(str).str.strip().values
                unique_vals = sorted(list(set(vals)))
                
                # Font size
                font_size = 12
                if hasattr(ha, 'fontsize'): font_size = ha.fontsize
                if self.legend_fontsize is not None: font_size = int(self.legend_fontsize)

                title_size = font_size + 2
                box_size = int(font_size * 1.25)
                line_height = int(font_size * 2.1)
                
                # Category group
                f.write(f'<g transform="translate({x},{current_y})">')
                f.write(f'<text x="0" y="0" font-family="Arial" font-size="{title_size}" font-weight="bold">{col_name}</text>')
                
                # Space after title
                row_y = int(line_height * 0.7)

                for i, val in enumerate(unique_vals):
                    str_val = str(val).strip()
                    fill_color = "#cccccc"
                    display_val = str_val
                    
                    # Handle NaN/missing values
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
                            rgb = PALETTE[i % len(PALETTE)]
                            fill_color = f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"

                    if isinstance(fill_color, (tuple, list)) and len(fill_color) >= 3:
                         fill_color = f"rgb({fill_color[0]},{fill_color[1]},{fill_color[2]})"

                    f.write(f'<rect x="0" y="{row_y}" width="{box_size}" height="{box_size}" fill="{fill_color}" stroke="black" stroke-width="0.5"/>')
                    f.write(f'<text x="{box_size + 10}" y="{row_y + font_size}" font-family="Arial" font-size="{font_size}">{display_val}</text>')
                    
                    row_y += line_height
                
                f.write('</g>')
                # Extra spacing between groups
                current_y += row_y + int(line_height * 1.8)

    def _map_colors(self, vals, user_colors):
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
        # Default color palette
        PALETTE = [
            (255, 100, 100), (100, 255, 100), (100, 100, 255),
            (255, 255, 100), (255, 100, 255), (100, 255, 255),
            (128, 0, 128),   (0, 128, 128),   (128, 128, 0)
        ]
        
        # Matplotlib color conversion (name -> RGB)
        try:
            from matplotlib.colors import to_rgb
            HAS_MATPLOTLIB = True
        except ImportError:
            HAS_MATPLOTLIB = False

        unique_vals = sorted(list(set(vals)))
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
                    color_map[val] = PALETTE[i % len(PALETTE)]
            else:
                # Use default palette
                color_map[val] = PALETTE[i % len(PALETTE)]

        return [color_map[v] for v in vals]

    def _write_scoring(self, f, x, y):
        """
        Render color scale bar (value-to-color mapping reference).
        
        Parameters:
        -----------
        f : file
            SVG output file handle
        x, y : int
            Top-left position for color scale bar
        
        Returns:
        --------
        (bar_width, bar_height) : tuple
            Pixel dimensions of rendered bar (used for layout calculation)
        
        Process:
        --------
        1. Creates 256-pixel horizontal gradient bar
           - Blue (0, 0, 255) at left = minimum value
           - White (255, 255, 255) at middle = 0
           - Red (255, 0, 0) at right = maximum value
        2. Renders color scale as SVG rects (each pixel is 2px wide)
        3. Adds text labels:
           - Min value on left
           - "0" at center
           - Max value on right
        4. Returns dimensions for layout spacing
        
        Notes:
        - Uses self._limit to determine range (min=-limit, max=+limit)
        - If limit == 0, defaults to 1.0 to avoid zero-range
        - Bar is 50px tall for visibility
        """
        
        if self._limit == 0: 
            self._limit = 1.0
        
        # Color bar parameters
        bar_width = 50
        bar_height = 200
        font_size = self.scoring_fontsize if self.scoring_fontsize is not None else 12
        
        # Title
        f.write(f'<text x="{x}" y="{y + 20}" font-family="Arial" font-size="{font_size + 2}" font-weight="bold">Scoring</text>')
        
        # Generate color bar gradient
        # Blue-white-red gradient
        y_offset = y + 60
        
        # Use the same LUT/colormap as the heatmap for consistency
        lut = self._generate_lut()
        # lut is BGR uint8; convert to RGB for SVG fill strings
        try:
            lut_rgb = lut[:, ::-1]
        except Exception:
            # Fallback to simple BWR mapping
            lut_rgb = np.zeros((256, 3), dtype=np.uint8)
            lut_rgb[:, 2] = np.linspace(0, 255, 256).astype(np.uint8)
            lut_rgb[:, 1] = 255
            lut_rgb[:, 0] = np.linspace(255, 0, 256).astype(np.uint8)

        # Draw one-pixel-high horizontal stripes for the vertical colorbar
        for i in range(256):
            r, g, b = int(lut_rgb[i, 0]), int(lut_rgb[i, 1]), int(lut_rgb[i, 2])
            color = f"rgb({r},{g},{b})"
            f.write(f'<rect x="{x}" y="{y_offset + i}" width="{bar_width}" height="1" fill="{color}" stroke="none"/>')
        
        # Color bar border
        f.write(f'<rect x="{x}" y="{y_offset}" width="{bar_width}" height="{256}" fill="none" stroke="black" stroke-width="1"/>')
        
        # Value labels
        text_x = x + bar_width + 10
        
        # Max value (red, top)
        max_val_str = f"{self._limit:+.2f}"
        f.write(f'<text x="{text_x}" y="{y_offset - 5}" font-family="Arial" font-size="{font_size}" fill="black" font-weight="bold" dominant-baseline="hanging">{max_val_str}</text>')
        
        # Zero value (white, middle)
        middle_y = y_offset + 128
        f.write(f'<text x="{text_x}" y="{middle_y}" font-family="Arial" font-size="{font_size}" fill="black" dominant-baseline="middle">0.00</text>')
        
        # Min value (blue, bottom)
        min_val_str = f"{-self._limit:+.2f}"
        f.write(f'<text x="{text_x}" y="{y_offset + 256 + 2}" font-family="Arial" font-size="{font_size}" fill="black" font-weight="bold" dominant-baseline="text-after-edge">{min_val_str}</text>')
        
        # Info text
        info_y = y_offset + 256 + 60
        #f.write(f'<text x="{x}" y="{info_y}" font-family="Arial" font-size="{font_size}" fill="#444444">Z-score</text>')
        #f.write(f'<text x="{x}" y="{info_y + 16}" font-family="Arial" font-size="10" fill="#666666">(1% clipped)</text>')
        
        return info_y + 30
