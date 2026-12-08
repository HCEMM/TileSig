# HeatmapConfig reference

Generated from the actual dataclass defaults. These are native field names for Python/YAML. R-named constructor extensions are described separately in R_COMPATIBILITY.md. Read USER_GUIDE.md for precedence, exact meanings of None and memory caveats. Original numeric defaults remain unchanged; render_backend is an optional static raster extension.

| Field | Default | Unit / contract |
|---|---|---|
| `col_split` | `None` | group count;None/0 skip axis clustering;1 full tree |
| `row_split` | `None` | group count;None/0 skip axis clustering;1 full tree |
| `row_cluster` | `True` | boolean switch |
| `col_cluster` | `True` | boolean switch |
| `cluster_method` | `'auto'` | native algorithm option; see clustering section |
| `row_cluster_method` | `None` | native algorithm option; see clustering section |
| `col_cluster_method` | `None` | native algorithm option; see clustering section |
| `max_clustering_bytes` | `1073741824` | bytes; explicit pairwise/vote workspace guard |
| `row_distance` | `None` | metric name or callable |
| `col_distance` | `None` | metric name or callable |
| `row_linkage_input` | `None` | SciPy (n-1,4) linkage / native callable |
| `col_linkage_input` | `None` | SciPy (n-1,4) linkage / native callable |
| `cluster_order` | `None` | native algorithm option; see clustering section |
| `row_cluster_order` | `None` | native algorithm option; see clustering section |
| `col_cluster_order` | `None` | native algorithm option; see clustering section |
| `cluster_dendrogram` | `True` | Enables automatic group dendrograms and the existing standard split-ordering path when no within-block mode is selected |
| `dendrogram_mode` | `'hierarchical'` | native algorithm option; see clustering section |
| `split_dendrogram` | `'groups'` | `groups` shows centred leaves for split blocks. `full` requests item-level display. |
| `within_block_order` | `None` | `auto`, `input`, `svd` or `hierarchical`. None follows the calling entry point. |
| `row_within_block_order` | `None` | Row-specific override of `within_block_order`. |
| `column_within_block_order` | `None` | Column-specific override of `within_block_order`. |
| `item_dendrogram_order` | `'auto'` | `auto`, `tree` or `preserve`. Selects the relationship between the item tree and display order. |
| `row_item_dendrogram_order` | `None` | Row-specific override of `item_dendrogram_order`. |
| `column_item_dendrogram_order` | `None` | Column-specific override of `item_dendrogram_order`. |
| `auto_dendrogram_max_items` | `100` | Inclusive threshold after cleaning for automatic item trees on an unsplit, uncompressed axis. Integer 0–3000. Zero disables automatic item trees. |
| `row_dendrogram` | `'auto'` | `auto`, `none`, `groups` or `items` selects row dendrogram display. |
| `column_dendrogram` | `'auto'` | `auto`, `none`, `groups` or `items` selects column dendrogram display. |
| `kmeans_n_init` | `'auto'` | native algorithm option; see clustering section |
| `random_state` | `None` | integer seed or None |
| `use_sparse` | `None` | native algorithm option; see clustering section |
| `kmeans_batch_size` | `None` | native algorithm option; see clustering section |
| `n_pcs` | `None` | native algorithm option; see clustering section |
| `reverse_columns` | `False` | boolean switch |
| `use_gpu` | `None` | native algorithm option; see clustering section |
| `gpu_min_items` | `5000` | observation count |
| `gpu_min_work` | `30000000000.0` | n*n*d work heuristic |
| `render_backend` | `'cpu'` | static raster: cpu, cpu_tiled, cuda; independent of clustering use_gpu |
| `style` | `'complexheatmap'` | native option; see description below or API family contract |
| `dpi` | `None` | dots per inch; None resolves to300 in current appearance |
| `width_mm` | `None` | body mm; None resolves to180mm in current appearance |
| `height_mm` | `None` | body mm; None derives from layout/aspect ratio |
| `row_gap_mm` | `None` | nonnegative millimetres; scalar or one value per adjacent row slice pair |
| `column_gap_mm` | `None` | nonnegative millimetres; scalar or one value per adjacent column slice pair |
| `rect_gp` | `None` | mapping: col/lwd; lwd points |
| `body_border` | `False` | boolean switch |
| `body_border_gp` | `None` | mapping: col/lwd; lwd points |
| `font_family` | `'DejaVu Sans'` | common font family string |
| `heatmap_name` | `None` | native option; see description below or API family contract |
| `na_col` | `'#BEBEBE'` | Colour for categorical missing values and retained numeric cell states |
| `show_heatmap_legend` | `True` | boolean switch |
| `heatmap_legend_side` | `'right'` | side string; allowed orientation depends on component |
| `annotation_legend_side` | `None` | side string; allowed orientation depends on component |
| `heatmap_legend_param` | `None` | parameter mapping; see Legend/annotation family reference |
| `annotation_legend_param` | `None` | parameter mapping; see Legend/annotation family reference |
| `heatmap_legend_list` | `None` | Extra Legend objects or PackedLegends for the heatmap side |
| `annotation_legend_list` | `None` | Extra Legend objects or PackedLegends for the annotation side |
| `merge_legends` | `False` | Places both legend packs on the heatmap legend side when True |
| `legend_max_width_mm` | `None` | millimetres |
| `legend_max_height_mm` | `None` | millimetres |
| `row_title` | `None` | native option; see description below or API family contract |
| `column_title` | `None` | native option; see description below or API family contract |
| `row_title_side` | `'left'` | side string; allowed orientation depends on component |
| `column_title_side` | `'top'` | side string; allowed orientation depends on component |
| `row_title_rot` | `None` | degrees; R-style text CCW |
| `column_title_rot` | `0` | degrees; R-style text CCW |
| `row_title_gp` | `None` | scalar or per-slice text/background mapping; fontsize/lwd points; col, fontface, fontfamily, fill, border |
| `column_title_gp` | `None` | column title text/background mapping; same units and options as rows |
| `row_names_gp` | `None` | mapping; fontsize points, original-ID vectors |
| `column_names_gp` | `None` | mapping; fontsize points, original-ID vectors |
| `row_names_max_width_mm` | `60` | millimetres |
| `column_names_max_height_mm` | `60` | millimetres |
| `row_names_centered` | `False` | boolean switch |
| `column_names_centered` | `False` | boolean switch |
| `row_names_side` | `'right'` | side string; allowed orientation depends on component |
| `column_names_side` | `'bottom'` | side string; allowed orientation depends on component |
| `row_dend_side` | `'left'` | side string; allowed orientation depends on component |
| `column_dend_side` | `'top'` | side string; allowed orientation depends on component |
| `row_names_rot` | `0` | degrees; R-style text CCW |
| `column_names_rot` | `90` | degrees; R-style text CCW |
| `row_labels` | `None` | source-ID label mapping/vector |
| `column_labels` | `None` | source-ID label mapping/vector |
| `label_policy` | `'auto'` | native option; see description below or API family contract |
| `row_dend_width_mm` | `6` | Nonnegative millimetres. Zero hides the row tree. |
| `column_dend_height_mm` | `6` | Nonnegative millimetres. Zero hides the column tree. |
| `row_dend_gp` | `None` | scalar or merge-indexed col/lwd mapping; lwd points |
| `column_dend_gp` | `None` | scalar or merge-indexed col/lwd mapping; lwd points |
| `row_dend_node_gp` | `None` | merge-symbol mapping: pch, col, fill, lwd (pt), size (positive mm); vectors cycle |
| `column_dend_node_gp` | `None` | column merge symbols; same properties and units as rows |
| `max_canvas_pixels` | `20000000` | total pixel count |
| `max_canvas_dimension` | `10000` | pixels per side |
| `output_width` | `None` | body px; None resolves by profile |
| `autoscale` | `False` | boolean switch |
| `autoscale_max_width` | `10000` | native option; see description below or API family contract |
| `aspect_ratio` | `0.75` | height/width ratio or string such as 3:4 |
| `col_split_gap` | `None` | retained multiplier of10px |
| `row_split_gap` | `None` | retained multiplier of10px |
| `row_dendro` | `True` | boolean switch |
| `col_dendro` | `True` | boolean switch |
| `dendro_power` | `1.0` | dimensionless branch-height display exponent |
| `show_rownames` | `None` | native option; see description below or API family contract |
| `show_colnames` | `None` | native option; see description below or API family contract |
| `show_cluster_labels` | `False` | boolean switch |
| `cluster_label_fontsize` | `None` | pixels;None auto |
| `label` | `'values'` | native option; see description below or API family contract |
| `cmap` | `None` | Native numeric default `garnet`. Accepts built-in names with optional `_r` suffix, Matplotlib names, colour lists and `ColorMapping`. |
| `z_score` | `True` | boolean; native row normalization |
| `z_score_size` | `None` | native option; see description below or API family contract |
| `symmetric` | `True` | boolean switch |
| `vmin` | `None` | data/color-domain units;None native inference |
| `vmax` | `None` | data/color-domain units;None native inference |
| `z_clip_percentile` | `1.0` | percentile (0–100), default1 |
| `heatmap_element_border` | `False` | boolean switch |
| `heatmap_element_border_color` | `'#000000'` | native option; see description below or API family contract |
| `heatmap_element_border_width` | `0.5` | pixels |
| `cluster_border_width` | `None` | pixels; profile-dependent None |
| `rasterized` | `None` | Native automatic raster threshold: longer axis over 2,000 and shorter axis over 10. Boolean overrides the selection. |
| `png_compression` | `None` | integer0–9; None auto |
| `row_compression` | `1` | dimensionless INTER_AREA factor |
| `col_compression` | `1` | dimensionless INTER_AREA factor |
| `row_fontsize` | `None` | pixels;None auto |
| `col_fontsize` | `None` | pixels;None auto |
| `legend_fontsize` | `None` | pixels;None auto |
| `scoring_fontsize` | `None` | pixels;None auto |

## Retained field descriptions

### col_split

Number of column clusters (None skips clustering; 1 builds a full tree).

### row_split

Number of row clusters (None skips clustering; 1 builds a full tree).

### row_cluster

Enable row clustering (default True).

### col_cluster

Enable column clustering (default True).

### cluster_method

Algorithm: 'auto', 'ward', 'kmeans', 'pca_kmeans', 'pca_ward', 'pca_euclidean', 'umap_ward', 'tsne_ward', etc.

### cluster_order

Between-block ordering: None, 'cluster_between_groups', 'avg', etc.

### cluster_dendrogram

Enable automatic group dendrograms. For the existing standard split-ordering
path, this also enables the retained legacy within-block controls when a new
within-block mode is omitted. Explicit `within_block_order` does not depend on
this display switch.

### dendrogram_mode

Within-block ordering: 'hierarchical', 'pca_hierarchical', 'avg', 'median'.

### split_dendrogram

`'groups'` shows an order-preserving hierarchy of block mean profiles on each
axis with at least two displayed blocks when `cluster_dendrogram=True`.
`'full'` requests an item-level view. For individual axes, use `row_dendrogram`
or `column_dendrogram`. `row_dendro=False` or `col_dendro=False` hides the
corresponding tree.

### within_block_order

`'input'` restores source order within the current blocks. `'svd'` applies local
angular SVD. `'hierarchical'` uses the selected hierarchical method and metric.
`'auto'` respects a fixed order and uses source order if clustering is disabled.
Otherwise it selects local SVD for eligible numeric splits. The native public
automatic `Heatmap` applies this policy by default to eligible split axes.

### item_dendrogram_order

`'tree'` uses the requested scientific hierarchy for leaf order. `'preserve'`
retains the selected order using a compatible rotated tree or a constrained
adjacent-profile tree. `'auto'` uses `'tree'` for a requested scientific hierarchy
and `'preserve'` for a display request alone.

### auto_dendrogram_max_items

An unsplit, uncompressed axis automatically shows an item tree for 2–100 retained
items at the default setting. Raster reduction leaves that threshold in place.
An axis with multiple displayed blocks shows a group tree.
The threshold applies independently to each axis. Explicit requests can exceed
the automatic threshold, subject to the applicable limits. New constrained
item trees require at most 3,000 items per axis and workspace within
`max_clustering_bytes`.

### kmeans_n_init

KMeans initializations: 'auto' or int.

### random_state

Random seed for reproducibility.

### use_gpu

Use the WSL GPU bridge for exact Ward/complete distances (None = auto).

### gpu_min_items

Minimum item count before the GPU path is attempted (default 5000).

### gpu_min_work

Minimum ``n*n*d`` before the GPU path is attempted (default 3e10). Below this the CPU distance computation is already cheap, so the GPU startup overhead would not pay off.

### output_width

Body width in px (None uses 180 mm at the selected DPI in the new profile; legacy resolves to 3000). With `autoscale=True` it acts as an inclusive MINIMUM width: the autoscaled heatmap is uniformly enlarged until its width reaches it.

### autoscale

Auto-size the heatmap to `aspect_ratio` (default False). Starts from 1 px/cell and stretches only ONE direction to approximate the aspect ratio (a too-wide matrix is scaled up vertically, a too-tall one horizontally). If the result is narrower than `output_width`, it is uniformly upscaled by the smallest integer factor reaching it.

### autoscale_max_width

Upper bound for the autoscaled heatmap width (px). Keeps huge matrices from producing absurdly large canvases (default 10000).

### aspect_ratio

Height/width ratio or string like '3:4', '16:9'.

### col_split_gap

Gap multiplier in 10 px units; None resolves to 1 mm (legacy 0.5).

### row_split_gap

Gap multiplier between row clusters (default 0.5, matching ``col_split_gap`` and the annotation gap).

### row_dendro

Show row dendrogram (default True).

### col_dendro

Show column dendrogram (default True).

### dendro_power

Dendrogram height power transform 0–1 (default 1.0).

### show_rownames

Display row labels (None resolves to True; legacy False).

### show_colnames

Display column labels (None resolves to True; legacy False).

### show_cluster_labels

Show rotated cluster names above annotations (default False).

### cluster_label_fontsize

Cluster label font size (auto-scaled from the rendered heatmap when None).

### cmap

Built-in preset name, Matplotlib colormap name, color list or `ColorMapping`. Append `_r` to a built-in name to reverse the scale. `None` uses the current visual default, `garnet` for native style and `seismic` for legacy style. `heatmap_palettes()` returns the five anchors for each built-in preset.

### z_score

Apply row-wise z-score (default True).

### z_score_size

Scoring bar (colorbar or legend) zoom multiplier. Scales the gradient bar, tick labels, and "Scoring" title by the specified factor. A value of 2.0 doubles their size. The default is None.

### symmetric

Symmetric color range around zero (default True).

### vmin

Fixed color scale minimum.

### vmax

Fixed color scale maximum.

### z_clip_percentile

Percentile clipping for z-score outliers (default 1.0).

### heatmap_element_border

Per-cell border lines (default False).

### heatmap_element_border_color

Border color (default '#000000').

### heatmap_element_border_width

Border width in px (default 0.5).

### cluster_border_width

Cluster block border width (default 1).

### rasterized

`True` embeds raster tiles in the native scene. `False` draws individual cell
rectangles. The native profile resolves `None` by input shape: the longer axis
must exceed 2,000 items and the shorter axis must exceed 10. The legacy profile
resolves `None` to `False`.

### png_compression

PNG compression level 0–9 (None = auto).

### row_compression

Downsample rows by this factor (default 1).

### col_compression

Downsample columns by this factor (default 1).

### row_fontsize

Row label font size (auto if None).

### col_fontsize

Column label font size (auto if None).

### legend_fontsize

Legend font size (auto if None).

### scoring_fontsize

Colorbar label font size (auto if None).





## Heatmap-only constructor controls

Heatmap matrix/col/name/annotation placement and explicit row_order/column_order
are separate constructor arguments. Aliases include cluster_rows/cluster_columns,
show_row_names/show_column_names, show_row_dend/show_column_dend,
clustering_distance_rows/clustering_distance_columns, clustering_method_rows/
clustering_method_columns, column_split, row_dend_width/column_dend_height,
row_names_max_width/column_names_max_height, width/height, gap/row_gap/column_gap,
border/border_gp and use_raster. They map to the corresponding native fields;
duplicate controls reject.

New explicit controls outside HeatmapConfig/YAML: color_space, post_fun, km/split,
row_km/column_km and repeats, row_dend_reorder/column_dend_reorder,
cluster_row_slices/cluster_column_slices and jitter. Their tested native behavior
and differences from R are in R_COMPATIBILITY.md. They are not global numeric
settings and do not change dataclass defaults.

### render_backend

`cpu` retains the original default. `cpu_tiled` avoids full dense sorted copies for eligible static native rasters. `cuda` adds fused CUDA indexed tiles to that preparation, with optional CuPy and visible CPU fallback. See USER_GUIDE.md#optional-static-raster-acceleration for eligibility, platform limits and render_report.

### Annotation name and axis defaults (13 November 2026)

Row colour-strip names are centred beside their strips with vertical text. Row numeric-plot names are centred above their panels with horizontal text. Row annotation numeric axes default to `side='top'`, `labels_rot=0`; column axes retain `side='left'`, `labels_rot=0`. Automatic numeric labels are thinned to the available length; explicit `axis_param` ticks/labels are retained. Existing `annotation_name_side`, `annotation_name_rot`, `annotation_name_offset` and axis controls override defaults. For the former row numeric-axis style, supply `axis_param={'side':'bottom', 'labels_rot':90}`. Row block labels default to a 90-degree rotation; supply `labels_rot=0` for horizontal block text.

### Mark labels and legend clearance (14 November 2026)

`anno_mark` labels default to 9 pt. Supply `labels_gp={'fontsize': ...}` for an explicit size. When a fixed mark band is narrower than its labels plus connector space, the outward overflow is included in the layout reservation so the legend remains clear. The requested band width, selected IDs and connector positions retain their meaning.
