from dataclasses import dataclass, field, asdict, fields
from pathlib import Path
from typing import Optional


@dataclass
class HeatmapConfig:
    """Configuration for ClusterMapPlotter heatmap generation.

    All parameters are optional — sensible defaults are provided.
    Use ``from_yaml`` to load from a file, ``to_yaml`` to save.

    Clustering
    ----------
    col_split : int, optional
        Number of column clusters (None skips clustering; 1 builds a full tree).
    row_split : int, optional
        Number of row clusters (None skips clustering; 1 builds a full tree).
    row_cluster : bool
        Enable row clustering (default True).
    col_cluster : bool
        Enable column clustering (default True).
    cluster_method : str
        Algorithm: 'auto', 'ward', 'kmeans', 'pca_kmeans', 'pca_ward', 'pca_euclidean', 'umap_ward', 'tsne_ward', etc.
    cluster_order : str, optional
        Between-block ordering: None, 'cluster_between_groups', 'avg', etc.
    cluster_dendrogram : bool
        Run per-block dendrograms (default True).
    split_dendrogram : str
        Native split-tree display: 'groups' (default) draws one leaf at each
        block center; 'full' retains the original item-tree display. This
        visual option does not change ordering or scientific linkage state.
    within_block_order : str, optional
        Local split ordering: auto, svd, hierarchical or input. None keeps the
        legacy path except public Heatmap ordering='auto', which uses local SVD.
        row_within_block_order / column_within_block_order override one axis.
    item_dendrogram_order : str
        auto selects preserve for drawing-only trees and tree for an explicit
        scientific hierarchy. tree uses scientific leaf order; preserve keeps
        the selected order with a compatible rotation or constrained display tree.
        row_item_dendrogram_order / column_item_dendrogram_order override one axis.
    auto_dendrogram_max_items : int
        Maximum cleaned source items per axis for automatic unsplit item trees,
        inclusive, before compression (default 100, 0 disables, maximum 3000).
    row_dendrogram : str
        Drawing override for rows: auto, none, groups or items. items explicitly
        bypasses the automatic limit subject to tree workspace safeguards.
    column_dendrogram : str
        Independent column drawing override: auto, none, groups or items.
    dendrogram_mode : str
        Within-block ordering: 'hierarchical', 'pca_hierarchical', 'avg', 'median'.
    kmeans_n_init : int or str
        KMeans initializations: 'auto' or int.
    random_state : int, optional
        Random seed for reproducibility.
    use_gpu : bool, optional
        Use the WSL GPU bridge for exact Ward/complete distances (None = auto).
    render_backend : str
        Static raster path: 'cpu' (original default), 'cpu_tiled' (deferred
        ordering/preparation) or 'cuda' (same preparation plus fused CUDA tiles).
        Independent of use_gpu. CUDA runtime errors warn and fall back to CPU.
    gpu_min_items : int
        Minimum item count before the GPU path is attempted (default 5000).
    gpu_min_work : float
        Minimum ``n*n*d`` before the GPU path is attempted (default 3e10).
        Below this the CPU distance computation is already cheap, so the GPU
        startup overhead would not pay off.

    Layout / Display
    ----------------
    output_width : int
        Body width in px (None uses 180 mm at the selected DPI in the new profile; legacy resolves to 3000). With `autoscale=True` it acts as an
        inclusive MINIMUM width: the autoscaled heatmap is uniformly enlarged
        until its width reaches it.
    autoscale : bool
        Auto-size the heatmap to `aspect_ratio` (default False). Starts from
        1 px/cell and stretches only ONE direction to approximate the aspect
        ratio (a too-wide matrix is scaled up vertically, a too-tall one
        horizontally). If the result is narrower than `output_width`, it is
        uniformly upscaled by the smallest integer factor reaching it.
    autoscale_max_width : int
        Upper bound for the autoscaled heatmap width (px). Keeps huge matrices
        from producing absurdly large canvases (default 10000).
    aspect_ratio : float or str
        Height/width ratio or string like '3:4', '16:9'.
    col_split_gap : float
        Gap multiplier in 10 px units; None resolves to 1 mm (legacy 0.5).
    row_split_gap : float
        Gap multiplier between row clusters (default 0.5, matching
        ``col_split_gap`` and the annotation gap).
    row_dendro : bool
        Show row dendrogram (default True).
    col_dendro : bool
        Show column dendrogram (default True).
    dendro_power : float
        Dendrogram height power transform 0–1 (default 1.0).
    show_rownames : bool
        Display row labels (None resolves to True; legacy False).
    show_colnames : bool
        Display column labels (None resolves to True; legacy False).
    show_cluster_labels : bool
        Show rotated cluster names above annotations (default False).
    cluster_label_fontsize : int, optional
        Cluster label font size (auto-scaled from the rendered heatmap when None).

    Coloring
    --------
    cmap : object
        Built-in numeric palette name (append _r to reverse), Matplotlib colormap, color list or
        ColorMapping. None uses the current visual default, garnet for native style and seismic for legacy.
    z_score : bool
        Apply row-wise z-score (default True).
    z_score_size : float, optional
        Zoom multiplier for the scoring legend. It scales the gradient, tick
        labels, and "Scoring" title. For example, 2.0 doubles their size
        (default None).
    symmetric : bool
        Symmetric color range around zero (default True).
    vmin : float, optional
        Fixed color scale minimum.
    vmax : float, optional
        Fixed color scale maximum.
    z_clip_percentile : float
        Percentile clipping for z-score outliers (default 1.0).

    Borders / Rasterization
    -----------------------
    heatmap_element_border : bool
        Per-cell border lines (default False).
    heatmap_element_border_color : str
        Border color (default '#000000').
    heatmap_element_border_width : float
        Border width in px (default 0.5).
    cluster_border_width : float
        Cluster block border width (default 1).
    rasterized : bool, optional
        Embed bounded PNG blocks instead of vector rects. None selects raster
        in native style when the longer axis exceeds 2000 and the shorter exceeds 10.
    png_compression : int, optional
        PNG compression level 0–9 (None = auto).

    Compression
    -----------
    row_compression : int
        Downsample rows by this factor (default 1).
    col_compression : int
        Downsample columns by this factor (default 1).

    Fonts
    -----
    row_fontsize : int, optional
        Row label font size (auto if None).
    col_fontsize : int, optional
        Column label font size (auto if None).
    legend_fontsize : int, optional
        Legend font size (auto if None).
    scoring_fontsize : int, optional
        Colorbar label font size (auto if None).

    """
    # Clustering
    col_split: Optional[int] = None
    row_split: Optional[int] = None
    row_cluster: bool = True
    col_cluster: bool = True
    cluster_method: str = 'auto'
    row_cluster_method: Optional[str] = None
    col_cluster_method: Optional[str] = None
    max_clustering_bytes: Optional[int] = 1_073_741_824
    row_distance: object = None
    col_distance: object = None
    row_linkage_input: object = None
    col_linkage_input: object = None
    cluster_order: Optional[str] = None
    row_cluster_order: Optional[str] = None
    col_cluster_order: Optional[str] = None
    cluster_dendrogram: bool = True
    split_dendrogram: str = 'groups'
    within_block_order: Optional[str] = None
    row_within_block_order: Optional[str] = None
    column_within_block_order: Optional[str] = None
    item_dendrogram_order: str = 'auto'
    row_item_dendrogram_order: Optional[str] = None
    column_item_dendrogram_order: Optional[str] = None
    auto_dendrogram_max_items: int = 100
    row_dendrogram: str = 'auto'
    column_dendrogram: str = 'auto'
    dendrogram_mode: str = 'hierarchical'
    kmeans_n_init: str = 'auto'
    random_state: Optional[int] = None
    use_sparse: Optional[bool] = None
    kmeans_batch_size: Optional[int] = None
    n_pcs: Optional[int] = None
    reverse_columns: bool = False
    use_gpu: Optional[bool] = None
    gpu_min_items: int = 5000
    gpu_min_work: float = 3e10
    # Static native raster acceleration; independent of clustering use_gpu.
    render_backend: str = 'cpu'

    # Layout / Display
    style: str = 'complexheatmap'
    dpi: Optional[float] = None
    width_mm: Optional[float] = None
    height_mm: Optional[float] = None
    row_gap_mm: object = None
    column_gap_mm: object = None
    rect_gp: object = None
    body_border: object = False
    body_border_gp: object = None
    font_family: str = 'DejaVu Sans'
    heatmap_name: Optional[str] = None
    na_col: str = '#BEBEBE'
    show_heatmap_legend: bool = True
    heatmap_legend_side: str = 'right'
    annotation_legend_side: Optional[str] = None
    heatmap_legend_param: object = None
    annotation_legend_param: object = None
    heatmap_legend_list: object = None
    annotation_legend_list: object = None
    merge_legends: bool = False
    legend_max_width_mm: Optional[float] = None
    legend_max_height_mm: Optional[float] = None
    row_title: object = None
    column_title: object = None
    row_title_side: str = 'left'
    column_title_side: str = 'top'
    row_title_rot: object = None
    column_title_rot: float = 0
    row_title_gp: object = None
    column_title_gp: object = None
    row_names_gp: object = None
    column_names_gp: object = None
    row_names_max_width_mm: float = 60
    column_names_max_height_mm: float = 60
    row_names_centered: bool = False
    column_names_centered: bool = False
    row_names_side: str = 'right'
    column_names_side: str = 'bottom'
    row_dend_side: str = 'left'
    column_dend_side: str = 'top'
    row_names_rot: float = 0
    column_names_rot: float = 90
    row_labels: object = None
    column_labels: object = None
    label_policy: str = 'auto'
    row_dend_width_mm: float = 6
    column_dend_height_mm: float = 6
    row_dend_gp: object = None
    column_dend_gp: object = None
    row_dend_node_gp: object = None
    column_dend_node_gp: object = None
    max_canvas_pixels: int = 20_000_000
    max_canvas_dimension: int = 10_000
    output_width: Optional[int] = None
    autoscale: bool = False
    autoscale_max_width: int = 10000
    aspect_ratio: object = 0.75
    col_split_gap: Optional[float] = None
    row_split_gap: Optional[float] = None
    row_dendro: bool = True
    col_dendro: bool = True
    dendro_power: float = 1.0
    show_rownames: Optional[bool] = None
    show_colnames: Optional[bool] = None
    show_cluster_labels: bool = False
    cluster_label_fontsize: Optional[int] = None
    label: str = 'values'

    # Coloring
    cmap: object = None
    z_score: bool = True
    z_score_size: Optional[float] = None
    symmetric: bool = True
    vmin: Optional[float] = None
    vmax: Optional[float] = None
    z_clip_percentile: float = 1.0

    # Borders / Rasterization
    heatmap_element_border: bool = False
    heatmap_element_border_color: str = '#000000'
    heatmap_element_border_width: float = 0.5
    cluster_border_width: Optional[float] = None
    rasterized: Optional[bool] = None
    png_compression: Optional[int] = None

    # Compression
    row_compression: int = 1
    col_compression: int = 1

    # Fonts
    row_fontsize: Optional[int] = None
    col_fontsize: Optional[int] = None
    legend_fontsize: Optional[int] = None
    scoring_fontsize: Optional[int] = None


    def to_yaml(self, path):
        """Save portable settings; rich objects/callables belong in Python.

        Validate before opening the destination so an unsupported object cannot
        truncate an existing configuration or emit unsafe Python YAML tags.
        """
        import yaml
        def portable(value, name):
            if value is None or type(value) in (str, bool, int, float):
                return value
            if type(value) in (list, tuple):
                return [portable(v, f'{name}[{i}]') for i,v in enumerate(value)]
            if type(value) is dict:
                result={}
                for key,v in value.items():
                    if type(key) not in (str, bool, int, float) and key is not None:
                        raise TypeError(f'{name}: YAML needs scalar mapping keys; use the Python configuration for rich objects')
                    result[key]=portable(v,f'{name}.{key}')
                return result
            raise TypeError(f'{name}: unsupported YAML value {type(value).__name__}; use portable lists/mappings or the Python configuration for rich objects')
        data={f.name:portable(getattr(self,f.name),f.name) for f in fields(self)}
        text=yaml.safe_dump(data,default_flow_style=False,sort_keys=False,allow_unicode=True)
        Path(path).write_text(text,encoding='utf-8')

    @classmethod
    def from_yaml(cls, path):
        """Load native HeatmapConfig names from a safe YAML mapping.

        Empty files use existing defaults. R-like aliases are accepted by the
        Heatmap constructor, not by YAML or this native configuration schema.
        """
        import yaml
        from collections.abc import Mapping
        with open(path,encoding='utf-8') as f:
            data = yaml.safe_load(f)
        if data is None:data={}
        if not isinstance(data,Mapping):raise TypeError('HeatmapConfig YAML must contain a mapping of option names to values')
        allowed={f.name for f in fields(cls)}
        unknown=set(data)-allowed
        if unknown:
            aliases={'cluster_rows':'row_cluster','cluster_columns':'col_cluster',
                     'show_row_names':'show_rownames','show_column_names':'show_colnames',
                     'use_raster':'rasterized','column_split':'col_split'}
            detail=', '.join(f'{key} (use {aliases[key]})' if key in aliases else str(key) for key in sorted(unknown,key=str))
            raise ValueError('Unknown HeatmapConfig YAML options: '+detail+'; use native HeatmapConfig field names')
        return cls(**data)
