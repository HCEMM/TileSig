# Single-heatmap function reference

This reference describes the TileSig interfaces used in the single-heatmap chapter. Signatures and configuration defaults come from the current source. See the [complete API reference](API_REFERENCE.md) for all exported functions.

## Heatmap: inputs and construction

```python
Heatmap(matrix=None, col=None, name=None, top_annotation=None, bottom_annotation=None, left_annotation=None, right_annotation=None, row_order=None, column_order=None, slice_fun=None, *, ordering='auto', mask=None, mask_col='#F3D8A1', scale=None, cell_labels=None, number_format='%.2f', number_color='#555555', fontsize_number=8, max_number_labels=10000, raster_resize_mat=None, **kwargs)
```

Returns a classic heatmap object. `matrix` accepts a two-dimensional numeric or categorical array or DataFrame. A DataFrame supplies axis identities; an array receives default positional identities. The constructor copies a supplied DataFrame. Axis identifiers must be unique after string conversion. Do not pass an arbitrary disk-backed or sparse matrix here expecting the separate matrix-source memory contract.

`col` and `cmap` are two spellings of one palette option. Supply one as a named palette, colour sequence, `ColorMapping` or explicit categorical mapping. An explicit keyword takes priority over `config.cmap`, followed by the context visual default. The native numeric default is `garnet`. Use `col="kingfisher_r"` for a reversed preset and `heatmap_palettes()` to get each preset's five hex colours from low to high. Presets interpolate in CIELAB across the resolved `vmin` and `vmax`. Use `colorRamp2` for arbitrary colours and breakpoints.

`name` is the legend and heatmap label. An explicit category mapping selects categorical rendering even when the supplied matrix is numeric. Every observed level needs a colour. Numeric integer-valued category keys are canonicalised so `1` matches `1.0`. String labels remain strings.

For uncompressed native numeric heatmaps, use `na_col` to colour partial missing input cells. With cell states present, automatic raster reduction uses centre sampling. Explicit numeric raster reducers operate on the prepared numeric values. `mask` also lets you hide selected cells with a separate colour. These display states preserve the numerical preparation. Axes consisting entirely of missing numeric values are still removed during preparation.

`top_annotation`, `bottom_annotation`, `left_annotation` and `right_annotation` accept annotation objects or lists of objects. The requested side is applied to a private attachment copy. Positional tracks bind once to the original source axis. Annotation rows must align with the corresponding items.

`row_order`/`column_order` accept complete zero-based permutations or source identifiers and disable clustering on that axis. With a split, each group must occupy one contiguous run in the supplied display order. The explicit permutation determines both block order and item order. For selecting fewer items, use `subset_heatmap`. `slice_fun` is `None` or a callable receiving one `HeatmapSliceContext` per displayed slice intersection. `**kwargs` accepts the configuration fields and explicit extensions below. Unknown names and conflicting aliases raise `TypeError`.

Numerical preparation is lazy. It may run during an export, order/tree query or layout measurement. Existing prepared state is reused unless a supported operation creates a new preparation. The caller's original input DataFrame is not modified.

### Automatic and diagonal ordering

`ordering="auto"` is the default for `Heatmap`. For a real numeric matrix with a continuous colour scale, it selects the ordering method from the available splits. The split options determine the visible gaps. Ordering scores use the prepared values before colour clipping. Supply `z_score=False` when displaying a matrix that has already been scaled.

```python
from tilesig import Heatmap, column_order, row_order

unsplit = Heatmap(df, z_score=False)
heatmap = Heatmap(df, ordering="auto", column_split=cell_types, z_score=False)
rows = row_order(heatmap)
columns = column_order(heatmap)
```

| Visible split | Automatic ordering |
|---|---|
| Neither axis | Sorts both axes by angle in a shared two-component SVD projection. Matrices with effective rank below two follow input order. |
| Rows only | Keeps the row groups in sequence and orders each column by the row group in which it has the highest mean. |
| Columns only | Keeps the column groups in sequence and orders each row by the column group in which it has the highest mean. |
| Both axes | Matches row and column groups to maximize the sum of their intersection means. Pairs appear in descending order of their means. Extra groups follow the pairs in input order. |

Angular ordering uses the first two SVD components, scales each coordinate by the square root of its singular value, and sorts both axes from a shared starting angle. Set `random_state` to choose a different deterministic projection. The heatmap uses the prepared matrix in the resulting order.

Pass known memberships as categorical labels in `row_split` or `column_split`. With clustering enabled, an integer split greater than one requests groups from the chosen clustering method. By default, eligible numeric split axes then receive local two-component angular SVD. Each row block uses all retained columns and each column block uses all retained rows from the same prepared source matrix. Singleton and rank-deficient blocks follow source order. The uncompressed `row_order()` and `column_order()` results locate items in the input, including after all-missing rows or columns were dropped. After preparation, `render_report["diagonal_order"]` identifies global angular ordering or reports the block group counts and matched means. The within-block report records the resolved local method separately.

Pass `ordering="diagonal"` explicitly to use discrete block matching on an unsplit matrix. It estimates up to 12 groups on each axis from a bounded sample using a local gap and silhouette. It uses input order when either axis supports a single group.

### Choose another order

| Desired display order | Settings |
|---|---|
| Source order on both axes | `ordering=None` with neither splits nor other ordering controls. |
| Source order within the existing blocks | `within_block_order="input"`. |
| Local angular order within each numeric block | `within_block_order="svd"`. The deterministic projection uses `random_state` and a stable block identifier. |
| Hierarchical order within each numeric block | `within_block_order="hierarchical"` reuses the resolved axis method and metric. Defaults are Ward and Euclidean. A nonhierarchical method raises an error. |
| Split blocks by descending mean | Supply the splits and set `ordering=None, cluster_order="avg_desc"` with the default `cluster_dendrogram=True`. |
| Full hierarchical order | Set `row_split=1` or `column_split=1` on the clustered axis. Set `clustering_method_rows` or `clustering_method_columns` to select a method such as `"complete"` or `"average"`. |
| A manual or separately calculated order | Supply `row_order` or `column_order` as a complete permutation of source positions or IDs. |

`row_within_block_order` and `column_within_block_order` override `within_block_order` on the corresponding axis. Explicit `"auto"` chooses local SVD for eligible numeric blocks, source order when clustering is disabled, and the fixed order when a complete permutation, supplied tree or algorithm binding controls the axis. Omitting the option also selects this policy for eligible native `Heatmap(ordering="auto")` splits. `ordering=None` and the low-level native `ClusterMapPlotter` retain their existing ordering rules when the option is omitted. Explicit angular or hierarchical order conflicts with disabled clustering or a complete input permutation on the same axis. Fixed-order split groups must be contiguous. An unsplit axis follows its global order.

## Core configuration fields

The first default column is the actual `HeatmapConfig` factory value. `None` may resolve through global options or the native layout profile; it is not synonymous with zero or disabled. Explicit constructor arguments override configuration values, which override global display options. Numeric row z-scoring remains enabled by default. For one complete hierarchy request split `1` explicitly.

| Field | Factory default | Unit / accepted values / contract |
|---|---|---|
| `col_split` | `None` | Column counterpart of row_split; column_split is the public alias |
| `row_split` | `None` | None/0 skip axis clustering; 1 requests a full tree; higher integer requests groups; constructor also accepts explicit metadata |
| `row_cluster` | `True` | boolean switch |
| `col_cluster` | `True` | boolean switch |
| `cluster_method` | `'auto'` | auto; native clustering choices include direct hierarchical/PCA-assisted/UMAP/t-SNE paths; use explicit per-axis method+distance for a specified hierarchy |
| `row_cluster_method` | `None` | None uses cluster_method; explicit linkage: ward, complete, average, single, weighted, centroid, median |
| `col_cluster_method` | `None` | None uses cluster_method; same explicit linkage choices as rows |
| `max_clustering_bytes` | `1073741824` | bytes; explicit pairwise/vote workspace guard |
| `row_distance` | `None` | metric name or callable |
| `col_distance` | `None` | metric name or callable |
| `row_linkage_input` | `None` | SciPy (n-1,4) linkage / native callable |
| `col_linkage_input` | `None` | SciPy (n-1,4) linkage / native callable |
| `cluster_order` | `None` | None or native between-group ordering; use axis-specific settings or cluster_*_slices for an explicit rule |
| `row_cluster_order` | `None` | None inherits cluster_order; cluster_between_groups orders group profiles, dendrogram preserves encountered group sequence |
| `col_cluster_order` | `None` | Column counterpart of row_cluster_order |
| `cluster_dendrogram` | `True` | Enables automatic group dendrograms and the existing standard split-ordering path when no new within-block mode is selected |
| `split_dendrogram` | `'groups'` | groups selects the compact split display; full requests item-level display |
| `within_block_order` | `None` | None follows the entry point; auto, input, svd or hierarchical selects the order within existing split blocks |
| `row_within_block_order` | `None` | None inherits within_block_order; an explicit mode applies to rows |
| `column_within_block_order` | `None` | None inherits within_block_order; an explicit mode applies to columns |
| `item_dendrogram_order` | `'auto'` | auto chooses tree for a scientific hierarchy and preserve for a display request; tree uses hierarchy leaf order; preserve keeps the selected order |
| `row_item_dendrogram_order` | `None` | None inherits item_dendrogram_order; an explicit mode applies to the row tree |
| `column_item_dendrogram_order` | `None` | None inherits item_dendrogram_order; an explicit mode applies to the column tree |
| `auto_dendrogram_max_items` | `100` | Inclusive integer 0–3000 for automatic item display on an unsplit, uncompressed axis, counted after cleaning. Zero disables automatic item trees |
| `row_dendrogram` | `'auto'` | auto, none, groups or items for the row display; auto selects a compact tree for a split or an item tree for an eligible small unsplit axis |
| `column_dendrogram` | `'auto'` | auto, none, groups or items for the column display; follows the same rules independently |
| `dendrogram_mode` | `'hierarchical'` | hierarchical, pca_hierarchical, avg or median within-block ordering |
| `kmeans_n_init` | `'auto'` | auto or positive integer; initialisations for each native partition fit |
| `random_state` | `None` | Integer seed or None; set explicitly for reproducibility |
| `use_sparse` | `None` | None selects the native preparation rule; boolean opts into/out of its sparse preparation; not a generic disk-streaming switch |
| `kmeans_batch_size` | `None` | None resolves to native batch sizing; positive integer for MiniBatchKMeans |
| `n_pcs` | `None` | None uses the native component rule; positive component count for applicable PCA-assisted methods |
| `reverse_columns` | `False` | boolean switch |
| `use_gpu` | `None` | native algorithm option; see clustering section |
| `gpu_min_items` | `5000` | observation count |
| `gpu_min_work` | `30000000000.0` | n*n*d work heuristic |
| `render_backend` | `'cpu'` | cpu (default), cpu_tiled or cuda. cpu_tiled reduces preparation copies for eligible native raster displays, including to_matplotlib(). Raster reduction is selected separately. use_gpu controls clustering. |
| `style` | `'complexheatmap'` | Default native physical-layout profile; legacy is retained for older source workflows. This chapter uses the native profile |
| `dpi` | `None` | None resolves to 300 in the native profile; positive pixels per inch |
| `width_mm` | `None` | None resolves to 180 mm body width; positive millimetres; conflicts with explicit output_width |
| `height_mm` | `None` | None derives body height from the selected geometry/aspect ratio; positive millimetres when specified |
| `row_gap_mm` | `None` | Nonnegative mm: scalar or one value per adjacent row slice pair; None uses native gap |
| `column_gap_mm` | `None` | Nonnegative mm: scalar or one value per adjacent column slice pair; None uses native gap |
| `rect_gp` | `None` | Cell outline gp; native type=none suppresses ordinary body cells before callbacks |
| `body_border` | `False` | False/None disables; True or colour draws slice/body outline |
| `body_border_gp` | `None` | Body outline gp: col and lwd; lwd uses native point conversion |
| `font_family` | `'DejaVu Sans'` | common font family string |
| `heatmap_name` | `None` | native option; see description below or API family contract |
| `na_col` | `'#BEBEBE'` | Cell colour for categorical missing values and native numeric missing states. An explicit setting on Heatmap enables partial numeric missing-cell colouring with compression and explicit raster aggregation off |
| `show_heatmap_legend` | `True` | boolean switch |
| `heatmap_legend_side` | `'right'` | side string; allowed orientation depends on component |
| `annotation_legend_side` | `None` | side string; allowed orientation depends on component |
| `heatmap_legend_param` | `None` | Legend keyword dictionary; title, tick/label and graphical controls; full legend reference follows in its own chapter |
| `annotation_legend_param` | `None` | Annotation legend keyword dictionary, keyed/forwarded according to the annotation interface |
| `heatmap_legend_list` | `None` | None, a list/tuple of Legend objects or PackedLegends; add explicit matrix-side keys independently of automatic legend visibility |
| `annotation_legend_list` | `None` | None, a list/tuple of Legend objects or PackedLegends; add explicit annotation-side keys; see the legend chapter |
| `merge_legends` | `False` | Boolean; False keeps assigned sides, True places all legends on heatmap_legend_side without changing their individual orientation |
| `legend_max_width_mm` | `None` | millimetres |
| `legend_max_height_mm` | `None` | millimetres |
| `row_title` | `None` | None enables automatic slice titles; empty string disables; scalar is a global title; sequence has one title per slice |
| `column_title` | `None` | Column counterpart of row_title |
| `row_title_side` | `'left'` | side string; allowed orientation depends on component |
| `column_title_side` | `'top'` | side string; allowed orientation depends on component |
| `row_title_rot` | `None` | Native default is vertical row title; finite explicit angle uses native title geometry |
| `column_title_rot` | `0` | Finite title rotation in degrees |
| `row_title_gp` | `None` | Text/background gp; scalar or per-slice vectors: col, fontsize(pt), fontface, fontfamily, fill, border, lwd(pt) |
| `column_title_gp` | `None` | Column title text/background gp; same properties as row titles |
| `row_names_gp` | `None` | Text gp dictionary: col, fontsize(pt), fontface, fontfamily; supports identity-bound style vectors |
| `column_names_gp` | `None` | Column text gp; same supported properties as row_names_gp |
| `row_names_max_width_mm` | `60` | millimetres |
| `column_names_max_height_mm` | `60` | millimetres |
| `row_names_centered` | `False` | boolean switch |
| `column_names_centered` | `False` | boolean switch |
| `row_names_side` | `'right'` | side string; allowed orientation depends on component |
| `column_names_side` | `'bottom'` | side string; allowed orientation depends on component |
| `row_dend_side` | `'left'` | side string; allowed orientation depends on component |
| `column_dend_side` | `'top'` | side string; allowed orientation depends on component |
| `row_names_rot` | `0` | Counterclockwise printed row-name angle in degrees |
| `column_names_rot` | `90` | Counterclockwise printed column-name angle in degrees; native default 90 |
| `row_labels` | `None` | None uses source IDs; sequence or identity-to-label dictionary; printed labels may repeat |
| `column_labels` | `None` | Column counterpart of row_labels |
| `label_policy` | `'auto'` | auto selects readable label subset; all requests every name; long text may still be fitted to reserved width |
| `row_dend_width_mm` | `6` | Nonnegative millimetres. Zero hides the row tree. |
| `column_dend_height_mm` | `6` | Nonnegative millimetres. Zero hides the column tree. |
| `row_dend_gp` | `None` | Tree branch gp: scalar or merge-indexed col and lwd(pt) |
| `column_dend_gp` | `None` | Column branch gp: scalar or merge-indexed col and lwd(pt) |
| `row_dend_node_gp` | `None` | None or merge-symbol gp: pch, col, fill, lwd(pt), size(mm); vectors cycle over displayed linkage rows |
| `column_dend_node_gp` | `None` | Column merge-symbol gp; same properties as rows |
| `max_canvas_pixels` | `20000000` | Maximum output canvas area in pixels; checked before allocation |
| `max_canvas_dimension` | `10000` | Maximum output width or height in pixels |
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
| `cmap` | `None` | Native numeric default garnet. Accepts preset names with optional _r suffix, Matplotlib names, colour sequences and ColorMapping. Heatmap also accepts col. |
| `z_score` | `True` | boolean; native row normalization |
| `z_score_size` | `None` | native option; see description below or API family contract |
| `symmetric` | `True` | boolean switch |
| `vmin` | `None` | data/color-domain units;None native inference |
| `vmax` | `None` | data/color-domain units;None native inference |
| `z_clip_percentile` | `1.0` | percentile (0–100), default1 |
| `heatmap_element_border` | `False` | boolean switch |
| `heatmap_element_border_color` | `'#000000'` | native option; see description below or API family contract |
| `heatmap_element_border_width` | `0.5` | pixels |
| `cluster_border_width` | `None` | None resolves to the native border profile; canvas pixels, 0 disables slice outlines |
| `rasterized` | `None` | None uses the native shape threshold: longer axis > 2,000 and shorter axis > 10. False emits individual cell geometry before final encoding |
| `png_compression` | `None` | integer0–9; None auto |
| `row_compression` | `1` | dimensionless INTER_AREA factor |
| `col_compression` | `1` | dimensionless INTER_AREA factor |
| `row_fontsize` | `None` | pixels;None auto |
| `col_fontsize` | `None` | pixels;None auto |
| `legend_fontsize` | `None` | pixels;None auto |
| `scoring_fontsize` | `None` | pixels;None auto |

## Explicit constructor extensions and aliases

The following options supplement the configuration dataclass. They are accepted by `Heatmap`; an alias and its canonical name cannot be supplied together.

Use `scale="row_zscore"`, `"column_zscore"`, `"row_minmax"` or `"column_minmax"` for explicit axis scaling. Z-score uses the sample standard deviation. Constant and singleton profiles become zero. `scale="none"` uses raw values and the default `scale=None` retains the existing `z_score` behaviour.

`cell_labels=True` prints displayed values. An ID-aligned DataFrame or a same-shape array can supply numeric values, text and blank entries. The defaults are `number_format="%.2f"`, `number_color="#555555"`, `fontsize_number=8` points and `max_number_labels=10000` input cells.

| Option | Default | Accepted values and meaning |
|---|---|---|
| `cluster_rows`, `cluster_columns` | Native axis switch | Boolean, SciPy linkage array, or callable(axis_matrix) returning linkage; supplied objects select a full tree unless explicitly split |
| `clustering_distance_rows`, `clustering_distance_columns` | `None` | Alias for `row_distance`/`col_distance`: metric name, one-argument matrix-distance function or two-vector scalar-distance function |
| `clustering_method_rows`, `clustering_method_columns` | `None` | Alias for `row_cluster_method`/`col_cluster_method` |
| `row_split`, `column_split` | `None` | Integer group count/tree cut, vector, source-indexed Series or DataFrame; `column_split` aliases `col_split` |
| `split_dendrogram` | `"groups"` | `"groups"` selects the compact split display. `"full"` requests item-level display. |
| `row_dendrogram`, `column_dendrogram` | `"auto"` | `"auto"`, `"none"`, `"groups"` or `"items"`. Sets the corresponding axis display without changing the chosen order. |
| `auto_dendrogram_max_items` | `100` | Inclusive limit for automatic item trees on an unsplit, uncompressed axis, counted after cleaning. Integer 0–3000. Zero disables automatic item trees. |
| `within_block_order` | `None` | `"auto"`, `"input"`, `"svd"` or `"hierarchical"` applies to eligible visible split blocks. The omitted value follows the calling entry point. |
| `row_within_block_order`, `column_within_block_order` | `None` | Override the within-block mode for the corresponding axis. |
| `item_dendrogram_order` | `"auto"` | `"auto"`, `"tree"` or `"preserve"` selects the relationship between an item tree and the heatmap order. |
| `row_item_dendrogram_order`, `column_item_dendrogram_order` | `None` | Override the item-tree order mode for the corresponding axis. |
| `row_km`, `column_km` | `None` | Positive integer no larger than the axis length; native MiniBatchKMeans partitions |
| `row_km_repeats`, `column_km_repeats` | `1` when km is set | Positive integer; requires the matching km option; aligned-label repeated voting |
| `km`, `split` | Unset | Compatibility spelling for `row_km`, `row_split`; duplicate spellings raise errors |
| `row_dend_reorder`, `column_dend_reorder` | Unset | Boolean or finite weight vector matching the original axis; True uses axis means |
| `cluster_row_slices`, `cluster_column_slices` | Unset | Boolean; False preserves encountered slice sequence; True enables native group-profile ordering |
| `jitter` | `0` | Nonnegative finite magnitude or boolean; True means 1e-10; perturbation affects clustering input, not retained displayed values |
| `width`, `height` | Native body defaults | Positive millimetres; aliases for `width_mm`, `height_mm` |
| `heatmap_width`, `heatmap_height` | Unset | Positive millimetres for the complete heatmap component; conflicts with same-axis body constraint or autoscale |
| `row_gap`, `gap`, `column_gap` | Native gap defaults | Nonnegative millimetres: scalar or one value per adjacent slice pair; aliases for `row_gap_mm`, `row_gap_mm`, `column_gap_mm` |
| `show_row_names`, `show_column_names` | Profile default | Boolean aliases for `show_rownames`, `show_colnames` |
| `show_row_dend`, `show_column_dend` | `True` | Boolean aliases for `row_dendro`, `col_dendro`; hiding a tree does not itself disable clustering |
| `row_dend_width`, `column_dend_height` | `6` mm | Nonnegative millimetres. Zero hides that band. These are aliases for the corresponding `_mm` fields. |
| `row_names_max_width`, `column_names_max_height` | `60` mm | Maximum reserved label dimensions; aliases for corresponding `_mm` fields |
| `border`, `border_gp` | `False`, `None` | Alias for `body_border`, `body_border_gp`; border may be boolean or a colour; gp accepts `col` and `lwd` |
| `use_raster` | Native profile | Boolean alias for `rasterized`; does not change the fact that a PNG file is raster output |
| `raster_quality` | `1` | Finite number >=1; supersamples raster payload, subject to image/workspace budgets |
| `raster_resize_mat` | `None` | None selects area-weighted means when shrinking an eligible native raster display with at least 1,000,000 cells. False samples the centre, True applies BlockMean to disjoint bins, 'area' explicitly selects weighting by fractional pixel overlap, and callable(block) returns one real scalar from each bin. Applies to numeric native raster bodies. |
| `color_space` | Unset | LAB, RGB or sRGB for a continuous palette; a supplied ColorMapping controls its own space and conflicts with this option |
| `cell_fun` | `None` | callable(j, i, x, y, w, h, sink); displayed positions and canvas pixels; called per cell |
| `layer_fun` | `None` | callable(j, i, sink, layout); flattened displayed positions, once per whole matrix; full-grid index memory |
| `slice_fun` | `None` | callable(context); one call per displayed slice intersection; classic Heatmap only |
| `post_fun` | `None` | callable(heatmap, sink, layout); called after the native scene; keep drawing deterministic |
| `show_parent_dend_line` | Unset | True requests the native full child/parent display with a dashed boundary when supported. Takes precedence over the group display mode. |
| `df` | Unset | Alternate matrix input when `matrix` is not supplied |
| `config` | `None` | HeatmapConfig instance; constructor keywords take precedence |
| `df_filter` | `None` | Existing native row/label filtering path; prefer an explicit input subset when filtering would complicate identity tracking |
| `annotations` | Empty | Existing native list of annotation objects; side-specific arguments append attachments |
| `row_cluster_map`, `col_cluster_map` | `None` | Dict, indexed Series, indexed one-column DataFrame or two-column table of source IDs and group labels. Keys must remain unique after string conversion. Use the split arguments for a positional vector. |

Both `Heatmap` and `SourceHeatmap` accept `raster_resize_mat="area"`. It reduces each slice independently when the raster has fewer pixels than cells along an axis. An axis with enough pixels retains centre sampling. With unscaled, uncompressed inputs the average is calculated before saturation at the colour limits. Scaled or compressed heatmaps use their prepared display values. Raster reduction preserves the retained matrix and its clustering. Explicit cell masks and categorical matrices require their existing cell-wise display.

### Split dendrograms

With `cluster_dendrogram=True` and two or more displayed blocks, `split_dendrogram="groups"` shows a display hierarchy of block mean profiles. It uses Euclidean distance and complete linkage constrained to adjacent blocks, preserving the resolved heatmap order. A row block averages its prepared values per displayed column. A column block averages its prepared values per displayed row. For categorical cells, the profiles describe per-feature category frequencies. The drawing reserves a small terminal stem and may space tied merges visually so every leaf is visible. Read branch lengths as display geometry.

The display option preserves the matrix, permutations, splits and the underlying item linkage returned by `row_dend()` or `column_dend()`. A group tree can show categorical splits with item clustering disabled. One categorical block has no group hierarchy. A numeric split of `1` explicitly requests a full item hierarchy for its axis.

### Automatic item trees and explicit overrides

`row_dendrogram="auto"` and `column_dendrogram="auto"` resolve the native display independently. On an unsplit, uncompressed axis, 0 or 1 retained items reserve no tree band, 2–100 show an item tree and 101 or more hide the tree. Raster reduction alone leaves the threshold in place. Two or more displayed split blocks show the group tree regardless of item count. `auto_dendrogram_max_items` changes the inclusive threshold. Use `show_row_dend=False` or `show_column_dend=False` to hide a tree. `cluster_dendrogram=False` suppresses the automatic group tree.

Explicit item-level requests such as `row_dendrogram="items"`, `column_dendrogram="items"`, `split_dendrogram="full"` or a supplied hierarchy can override the automatic item-count threshold. Changing visibility alone keeps the numerical order. With `item_dendrogram_order="tree"`, the hierarchy determines the leaf order when explicitly selected for ordering. A fixed permutation can be paired with tree mode only if branch rotation reproduces it. Each subtree's leaves must occupy a contiguous interval in the requested order.

`item_dendrogram_order="preserve"` first attempts to rotate an available hierarchy. If the requested order is incompatible or there is no hierarchy, the renderer constructs a constrained item tree by joining adjacent display intervals with complete linkage. These numeric distances are Euclidean. For categorical cells the distance depends on category equality. `render_report["dendrograms"]` records each axis's chosen representation, such as a compatible source-tree rotation or adjacency-constrained linkage in prepared profile space. The constrained tree is separate from the scientific linkage. `"auto"` chooses `"tree"` for a requested scientific hierarchy and `"preserve"` for a display request alone. Preserve mode respects any input permutation or bound algorithm order.

On a split axis with hierarchical within-block order, the item view can combine the retained child hierarchies with the block tree. The parent merge heights are shifted by the maximum child root height. Child merge heights are preserved. A newly constructed constrained item tree accepts up to 3,000 retained items per axis and requires estimated workspace within `max_clustering_bytes`. This count limit is independent of the automatic display threshold. Existing compatible linkages may be rotated subject to their workspace needs. An item tree requires retained source identities. Automatic item trees that exceed the workspace budget are suppressed with the reason in the render report.

### Fixed-grid summaries in a requested order

```python
prepare_block_summary(matrix, *, block_shape, threshold=None, row_groups=None, column_groups=None, max_blocks=1000000, row_order=None, column_order=None)
```

`row_order` and `column_order` accept complete zero-based permutations or source IDs. Omitted orders keep input order. For integer-valued IDs use their string form. Positional group labels follow the corresponding permutation, while a Series aligns by ID. Groups must be contiguous in the resulting order. Bins are formed after the permutations and stop at group boundaries. Use the corresponding retained source subset with ID-based orders after filtering a heatmap. A complete split-block mean is invariant to a within-block permutation, while fixed-bin and raster BlockMean values can change with neighbouring-item membership.

## Graphical parameter dictionaries

`row_names_gp`/`column_names_gp` support text colour (`col`), font size (`fontsize`, pt), `fontface` and `fontfamily`; text properties may be vectors bound to source identities. Font face accepts plain/normal, bold, italic/oblique and bold.italic, with their native numeric equivalents. Short style vectors cycle. An all-label request still needs enough physical space.

`row_title_gp`/`column_title_gp` accept `col`, `fontsize` (pt), `fontface`, `fontfamily`, `fill`, `border` and `lwd` (pt). Scalars apply to all titles; vectors cycle in resolved slice order and selection retains surviving group styles. Filled/outlined plain titles have 3 pt padding. Title values can also be native TextBox objects; their segment and background properties control their own appearance.

`row_dend_gp`/`column_dend_gp` accept scalar or merge-indexed `col` and `lwd` (pt). `row_dend_node_gp`/`column_dend_node_gp` default to None and accept `pch`, `col`, `fill`, `lwd` (pt) and `size` (positive mm, default 1.5). The default symbol is circle; named symbols include circle, square, triangle, diamond, plus and cross. Numeric pch options are 0–6, 15–25 except 7–14; 21–25 support separate fill and outline. Branch and node vectors cycle over linkage rows of the displayed hierarchy; they are not identity-bound metadata for the original unpruned tree. These settings require the native physical-layout profile. `rect_gp` supports native cell-border controls and `type="none"` to suppress the standard body drawing before callbacks. More general symbols and grouped text boxes have their own APIs and are not silently accepted as arbitrary gp entries here.


```python
gt_render(text, **kwargs)
```

```python
TextBox(text, *, gp=None, background_gp=None, round_corners=False, r=0.1, line_space=4, text_space=4, max_width=100, padding=4, first_text_from='top', add_new_line=False, word_wrap=False)
```

`gt_render` constructs a native TextBox; it does not parse HTML/Markdown/LaTeX. Text is a scalar or segment sequence. Segment gp accepts col, fontsize (pt), fontface and fontfamily. A box requires one font family. background_gp accepts col/fill/lwd; padding has 1, 2 or 4 nonnegative point values. max_width is positive mm; line_space and text_space are nonnegative pt. Explicit newlines are retained; word_wrap and add_new_line control wrapping/segment breaks. first_text_from is top or bottom. round_corners and r configure the standalone box background. A title uses the same measured box, including its segment styling. `measure(dpi=300, unit="mm")` returns width/height; `draw(sink,x=0,y=0,dpi=300)` draws at a top-left pixel position; `save(path,fmt=None,dpi=300)` writes the standalone scene. Rendering a title does not mutate its TextBox.

## Saving, drawing and notebook display

Classic object attributes include `df` (the selected labelled input representation), `row_names`/`col_names` (resolved displayed source IDs after preparation), `row_linkage`/`col_linkage` (global numeric trees or None), `vmin`/`vmax` (resolved display domain), `dpi` and resolved configuration fields. Inspect them for diagnostics; use public getters for copied orders/trees and public constructors or supported view operations for changes. The renderer may release `raw_matrix` after preparation, so it is not a persistent raw-data property.

```python
Heatmap.save(self, output_path, fmt=None)
```

Writes PNG, SVG, PDF, JPEG or TIFF. `output_path` accepts a path-like value, and missing parent directories are created. `fmt=None` infers the format from the suffix and uses SVG for a path with no suffix. An explicit `fmt` accepts a case-insensitive format name. The method returns `None` after preparation, layout, drawing callbacks and export. Set DPI when constructing the heatmap.

```python
draw(obj, output_path=None, **kwargs)
```

With a classic heatmap and no output path, returns SVG text. With an output path, delegates to object saving and then returns the supplied object. Other native scene objects use their own supported dispatch. It does not imply a desktop window is opened.

```python
Heatmap.show(self)
```

Starts the existing local browser-display workflow. Use explicit saving on a server or in a reproducible command-line script. This chapter validates file exports, not GUI/browser interaction.

```python
Heatmap.from_source(source, **kwargs)
```

Creates the separate SourceHeatmap path from a supported matrix source and its own options. It does not retrofit streaming onto an existing classic heatmap. Resource ownership, dtype, selection, clustering and callback budgets follow that interface. The new slice_fun option is deliberately rejected there until its own bounded-input contract is implemented.

## Colours and categorical mappings

```python
colorRamp2(breaks, colors, space='LAB', na_col='grey')
```

Returns a continuous ColorMapping. Breaks are a one-dimensional sequence of at least two finite, strictly increasing numbers. The colours sequence must have the same length. Values outside the breaks saturate; missing values use na_col. LAB/RGB/sRGB select colour interpolation. Invalid breaks or mismatched lengths raise ValueError.

```python
ColorMapping(breaks=None, colors=None, space='LAB', na_col=None, *, levels=None, name='', col_fun=None, full_col=None)
```

Construct a continuous mapping with breaks/colours, or a categorical mapping with `colors={level: colour}` or explicit `levels` and a colour sequence. `name` labels the mapping. `full_col` may supply a larger categorical universe, which must include visible levels. `col_fun` copies an existing ColorMapping and conflicts with independently supplied breaks/colours/levels/full_col. The constructor does not standardise data. Use named arguments for categorical colours; a dictionary is not a numeric breaks sequence.

Important mapping properties include `is_categorical`, `name`, continuous `breaks` or categorical `levels`, `colors`, continuous `space` and `na_color`. Treat the mapping as an explicit colour definition. If it changes after numerical preparation, construct a supported new visual view rather than mutating prepared scientific state.

Calling `mapping(values, bytes=False)` returns an RGB array with shape `values.shape + (3,)`, using float channels in [0,1]. With `bytes=True`, channels are uint8 in [0,255]. `mapping.lut(n=256, bgr=True)` returns a lookup table sampled over continuous breaks; for a categorical mapping it returns its level colours instead. `bgr=True` reverses RGB channel order for the native raster path.

`HeatmapConfig.to_yaml(path)` writes portable settings. `HeatmapConfig.from_yaml(path)` reads a validated configuration; executable callbacks and rich Python objects belong in Python code and are not made executable by YAML. Choose one constructor keyword or its alias rather than storing conflicting spellings.

## Recovering order and trees

```python
row_order(obj, *, name=None)
```

```python
column_order(obj, *, name=None)
```

For uncompressed axes, return copied flat NumPy integer arrays of zero-based source positions for the retained items in display order. A filtered item is absent from the result. An axis with numerical compression returns display positions. A query triggers preparation if necessary.

```python
row_dend(obj, *, name=None)
```

```python
column_dend(obj, *, name=None)
```

Return a copied global SciPy item linkage array or None. Display-only group and parent/child trees are separate from this result. The caller can modify the returned copy independently.

## Selection, size and prepared views

```python
subset_heatmap(obj, rows=None, columns=None)
```

Returns an independent selected classic heatmap. `rows` and `columns` may be omitted (keep all), slices, complete-length boolean masks, zero-based integer positions or source labels. Duplicate/invalid selections and unknown identifiers are rejected according to axis validation. Associated metadata and display labels follow the selected source identities. Existing supported global trees are pruned; grouping settings remain explicit. It cannot rewrite arbitrary arrays captured by Python closures. Source-backed objects reject independent-copy operations.

```python
re_size(obj, *, width=None, height=None, unit='mm', dpi=None, heatmap=None)
```

Returns a resized independent classic object. Optional width/height use `unit="mm"`, `"pt"` or `"px"`; DPI can also be changed. For a list, `heatmap` identifies a target component according to the list interface. This operation changes appearance, not measured values.

```python
width(obj, unit='mm')
```

```python
height(obj, unit='mm')
```

Return complete native scene dimensions as floats in mm, pt or px. Measurement may prepare/layout the object. These functions do not mean “number of matrix columns/rows”; use the input/selected matrix shape for that.

```python
prepare_heatmap(matrix, **kwargs)
```

Returns an owned PreparedHeatmap for the classic numeric interface. Preparation options follow Heatmap, with the input limits of the prepared contract. `prepared.heatmap(**visual_options)` returns a PreparedHeatmapView sharing retained numeric storage. It accepts supported visual settings for colours, DPI, body dimensions, fonts, names, title text, visibility, raster mode, label policy and aspect ratio. Tree visibility can be changed with `split_dendrogram`, `row_dendrogram`, `column_dendrogram` or `auto_dendrogram_max_items`. Changing within-block order requires a new preparation. The prepared-view and cache contracts accept numeric matrices, while classic Heatmap also accepts categorical colour mappings. `prepared.report` and `prepared.retained_bytes` describe retained storage within this contract.

## Native dendrogram objects

```python
Dendrogram(linkage, labels=None, *, leaf_positions=None, leaf_heights=None, metadata=None)
```

Returns an identity-bound tree. A valid linkage needs shape `(n-1,4)`, finite nonnegative heights, valid earlier-node references and consistent member counts. Labels are unique source IDs. Optional leaf positions/heights and metadata describe native tree geometry; they do not imply a different numerical clustering.

Properties `linkage`, `leaf_order` and `leaf_labels` return copies/immutable labels; `height` is the root height. `to_linkage(labels=None)` returns a linkage in the requested identity order, requiring the same complete label universe; nonzero leaf heights cannot be represented by a plain SciPy linkage.

```python
dendrogramGrob(dend, **kwargs)
```

Returns a DendrogramScene. Its keyword options are `facing` (bottom/top/left/right), `order` (normal/reverse), `gp` (col/lwd; scalar or merge-indexed vectors), width=80 mm and height=30 mm. `scene.save(path, fmt=None, dpi=300)` writes PNG/SVG/PDF; `scene.measure(dpi=300, unit="mm")` returns scene dimensions including its margin. Canvas budgets remain active.

```python
make_row_cluster(object, *, method='complete', metric='euclidean', max_bytes=1073741824)
```

```python
make_column_cluster(object, *, method='complete', metric='euclidean', max_bytes=1073741824)
```

Return identity-bound Dendrogram objects from an axis of a labelled input. Method and metric select explicit hierarchical clustering; max_bytes guards pairwise workspace. They are opt-in computations, independent of automatic native partitioning.

## HeatmapSliceContext

The renderer constructs this frozen context and passes it to slice_fun; users do not need to instantiate it. Fields are `row_slice` and `column_slice` (zero-based integers), `row_ids`/`column_ids` (tuples of stable source-label strings), `x`, `y`, `width`, `height` (canvas pixels). Display labels do not replace its source IDs.

The slice callback requires numerical row/column compression factors of 1 to preserve individual source identities. The lazy `values` property returns a read-only two-dimensional array for this displayed slice. Numeric data reflect configured transforms; categorical data are decoded strings with None for missing entries. It can materialise a slice for some numeric backends and must not be treated as a zero-copy guarantee. Do not change write flags or mutate internal objects.

`cell_center(row, column)` accepts local zero-based integer positions and returns an `(x, y)` pixel pair. Out-of-bounds, boolean or noninteger indices raise IndexError.

`rect(fill=None, stroke="black", line_width=1)` draws the current slice bounds. `text(text, x=.5, y=.5, font_size=10, color="black")` places centred text at fractional slice coordinates. `line(x1,y1,x2,y2,color="black",line_width=1)` uses fractional endpoints. Font and line sizes are points; sizes and coordinates must be finite and font size positive. Negative line widths are rejected; zero is allowed. XML text is escaped and colours are validated through native graphics utilities. Helpers return None and append drawing primitives to the current render.

## Scope and error handling

This chapter's runtime additions are slice_fun/context and correct categorical handling of explicitly mapped numeric states. Existing cell_fun/layer_fun and numeric defaults retain their protocols. A callable supplied to preparation/cache/bundle workflows follows that workflow's existing portability rules; an executable callback is never made portable simply by writing its name into JSON.

The complete source/API inventory is not proof that every argument combination has been tested. Examples exercise actual paths, including all three native exports. Native title, gap and node options are covered by runnable examples and focused geometry tests. A complete cross-package semantic-equivalence claim would require a separate audit.
