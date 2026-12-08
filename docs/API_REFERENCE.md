# TileSig API reference

Browse TileSig functions and classes, their parameters, properties and methods.

[Compare workflows with R ComplexHeatmap](R_COMPATIBILITY.md).

[`Heatmap`](#heatmap) · [`HeatmapConfig`](#heatmapconfig) · [`HeatmapAnnotation`](#heatmapannotation) · [`HeatmapList`](#heatmaplist) · [`Legend`](#legend) · [`SourceHeatmap`](#sourceheatmap) · [`prepare_heatmap`](#prepare_heatmap) · [`draw`](#draw)

```python
import tilesig as ts
```

## Heatmaps and composition

### add_heatmap

Return a newly constructed horizontal HeatmapList with default composition settings. Use a list operator or constructor to preserve/set other settings.

```python
ts.add_heatmap(left, right)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `left` | `Required` | Heatmap, annotation collection or compatible horizontal HeatmapList. |
| `right` | `Required` | Another compatible component/list. A fresh constructor validates flattened contents. |

### anno_barplot

Create a value bar track. A matrix input supports stacked or side-by-side series.

```python
ts.anno_barplot(x=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Primary value or item-aligned data for the operation. |
| `kwargs` | `Optional keywords` | StackedBarAnnotation settings for explicit x, or ExpressionAnnotation settings for an implicit matrix-derived track. |

### anno_boxplot

Create one Tukey boxplot per aligned item.

```python
ts.anno_boxplot(x=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Primary value or item-aligned data for the operation. |
| `kwargs` | `Optional keywords` | DistributionBoxplotAnnotation settings for explicit x, or BoxplotAnnotation settings for an implicit matrix-derived track. |

### anno_simple

Create a single or multicolumn colour strip with optional per-cell symbols.

```python
ts.anno_simple(x, col=None, *, which='column', gp=None, pch=None, pt_size=2, pt_gp=None, na_col='#BEBEBE', **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Primary value or item-aligned data for the operation. |
| `col` | `None` | Colour specification or the mapping used to encode values and categories. |
| `which` | `'column'` | Axis orientation, either row or column. |
| `gp` | `None` | Graphical parameters mapping for the element, such as col, fill, lwd or fontsize where supported. |
| `pch` | `None` | Marker symbol code or supported marker string. |
| `pt_size` | `2` | Physical size of the simple-annotation point marker. |
| `pt_gp` | `None` | Graphical parameters for the annotation markers. |
| `na_col` | `'#BEBEBE'` | Colour assigned to missing values where the selected component retains a missing state. |
| `kwargs` | `Optional keywords` | SimpleAnnotation settings such as physical thickness, labels and outlines. |

### block_heatmap

Draw block means, exceedance shares, or both on the same fixed grid.

```python
ts.block_heatmap(summary, *, view='mean', show_counts=False, mean_options=None, share_options=None, gap_mm=7, **heatmap_options)
```

Draw block means, exceedance shares, or both on the same fixed grid.

Use :func:`prepare_block_summary` once, then keep its result for multiple
views or export sizes. Each panel uses the prepared row and column order.
Empty blocks are drawn in the missing-cell colour.
Colour limits affect drawing only. In the share view colours use fractions
and legend labels use percentages.

Example:
    import tilesig as ts

    summary = ts.prepare_block_summary(matrix, block_shape=(4, 8), threshold=2.)
    plot = ts.block_heatmap(summary, view="both", show_counts=True)
    plot.save("blocks.png")

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `summary` | `Required` | A BlockSummary from prepare_block_summary. Reusing it can draw new views without reading the input matrix again. |
| `view` | `'mean'` | 'mean' and 'share' return one Heatmap. 'both' returns an aligned horizontal HeatmapList. |
| `show_counts` | `False` | Print hits / measured in the share panel. Empty blocks have the missing colour and no text. Uses the native cell-label budget. |
| `mean_options` | `None` | Optional mapping of native Heatmap styling arguments for the mean panel. cell_labels=True prints the original block means. |
| `share_options` | `None` | Optional styling for the share panel. Colour limits use fractions within [0, 1] and legends use percentages. cell_labels=True prints percentages. |
| `gap_mm` | `7` | Physical gap between the panels when view='both'. |
| `heatmap_options` | `Optional keywords` | Common native Heatmap styling such as width, height, dpi and names. Panel-specific options take precedence. The prepared grid controls order, splits, missing blocks and scaling. |

The share view requires a threshold in the prepared summary. Pass annotations indexed by the output block IDs. Native clustering, reordering, compression and scale transforms are controlled by the block workflow.

### BlockSummary

Prepared block matrices with matching IDs and source coordinates.

```python
ts.BlockSummary(means: pandas.DataFrame, measured: pandas.DataFrame, hits: pandas.DataFrame | None, threshold: float | None, row_bounds: tuple[tuple[int, int], ...], column_bounds: tuple[tuple[int, int], ...], row_groups: pandas.Series | None, column_groups: pandas.Series | None) -> None
```

Prepared block matrices with matching IDs and source coordinates.

Bounds are zero-based, half-open positions after applying any requested
axis orders. Mean and share are missing when a block has no finite entries.
Hits and share are available when a threshold was supplied to
prepare_block_summary.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `means` (pandas.DataFrame) | `Required` | DataFrame of arithmetic block means from finite source values. An empty block is NaN. |
| `measured` (pandas.DataFrame) | `Required` | DataFrame of finite observation counts on the same block grid. |
| `hits` (pandas.DataFrame &#124; None) | `Required` | DataFrame counting finite values strictly above the threshold. None for mean-only summaries. |
| `threshold` (float &#124; None) | `Required` | The strict exceedance threshold or None. |
| `row_bounds` (tuple[tuple[int, int], ...]) | `Required` | Bounds of each output row bin in the ordered row axis, as zero-based (start, exclusive stop) pairs. |
| `column_bounds` (tuple[tuple[int, int], ...]) | `Required` | Bounds of each output column bin in the ordered column axis, in the same form as row_bounds. |
| `row_groups` (pandas.Series &#124; None) | `Required` | Series of row group labels on block IDs, or None. |
| `column_groups` (pandas.Series &#124; None) | `Required` | Series of column group labels on block IDs, or None. |

- `column_bounds` (Read-only field). Bounds of each output column bin in the ordered column axis, in the same form as row_bounds.
- `column_groups` (Read-only field). Series of column group labels on block IDs, or None.
- `hits` (Read-only field). DataFrame counting finite values strictly above the threshold. None for mean-only summaries.
- `means` (Read-only field). DataFrame of arithmetic block means from finite source values. An empty block is NaN.
- `measured` (Read-only field). DataFrame of finite observation counts on the same block grid.
- `row_bounds` (Read-only field). Bounds of each output row bin in the ordered row axis, as zero-based (start, exclusive stop) pairs.
- `row_groups` (Read-only field). Series of row group labels on block IDs, or None.
- `share` (Read-only property). Fraction of measured entries strictly above the threshold, or None.
- `threshold` (Read-only field). The strict exceedance threshold or None.

### ClusterMapPlotter

Prepare, cluster and render a matrix with the native engine. Use save to export the result, or from_source for bounded block access.

```python
ts.ClusterMapPlotter(df=None, config=None, df_filter=None, annotations=None, row_cluster_map=None, col_cluster_map=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `config` | `None` | HeatmapConfig or the supported native configuration mapping. |
| `df_filter` | `None` | Optional retained filter for values from the named matrix field. |
| `annotations` | `None` | Annotation tracks with a resolved side and item identities aligned to that axis. |
| `row_cluster_map` | `None` | External group labels as a dict, indexed Series, indexed one-column DataFrame or ID-and-label DataFrame. Keys are converted to strings and must remain unique. For positional group labels use the corresponding split argument. |
| `col_cluster_map` | `None` | External group labels as a dict, indexed Series, indexed one-column DataFrame or ID-and-label DataFrame. Keys are converted to strings and must remain unique. For positional group labels use the corresponding split argument. |
| `kwargs` | `Optional keywords` | Native settings documented under HeatmapConfig. |

- `all_annotations` (Instance attribute). Resolved annotation tracks on the indicated side, or the combined track sequence.
- `aspect_ratio` (Instance attribute). height/width ratio or string such as 3:4
- `autoscale` (Instance attribute). boolean switch
- `autoscale_max_width` (Instance attribute). native option; see description below or API family contract
- `bottom_annotations` (Instance attribute). Resolved annotation tracks on the indicated side, or the combined track sequence.
- `canvas_height` (Runtime state). Dimensions of the last resolved output canvas in pixels.
- `canvas_width` (Runtime state). Dimensions of the last resolved output canvas in pixels.
- `center` (Instance attribute). Reference level supplied for native centred rendering where applicable.
- `cfg` (Instance attribute). Resolved native HeatmapConfig.
- `cluster_border_width` (Instance attribute). None resolves to the native border profile; canvas pixels, 0 disables slice outlines
- `cluster_dendrogram` (Instance attribute). Enables automatic group dendrograms and the existing standard split-ordering path when no new within-block mode is selected
- `cluster_label_fontsize` (Instance attribute). pixels;None auto
- `cluster_method` (Instance attribute). auto; native clustering choices include direct hierarchical/PCA-assisted/UMAP/t-SNE paths; use explicit per-axis method+distance for a specified hierarchy
- `cluster_order` (Instance attribute). None or native between-group ordering; use axis-specific settings or cluster_*_slices for an explicit rule
- `cmap` (Instance attribute). Native numeric default garnet. Accepts preset names with optional _r suffix, Matplotlib names, colour sequences and ColorMapping. Heatmap also accepts col.
- `col_breaks` (Instance attribute). Prepared boundaries between displayed slices.
- `col_cluster` (Instance attribute). boolean switch
- `col_cluster_map` (Instance attribute). External group labels as a dict, indexed Series, indexed one-column DataFrame or ID-and-label DataFrame. Keys are converted to strings and must remain unique. For positional group labels use the corresponding split argument.
- `col_cluster_order` (Instance attribute). Column counterpart of row_cluster_order
- `col_compression` (Instance attribute). dimensionless INTER_AREA factor
- `col_dendro` (Instance attribute). boolean switch
- `col_fontsize` (Instance attribute). pixels;None auto
- `col_gap_pixels` (Instance attribute). Resolved gaps between displayed slices in canvas pixels.
- `col_linkage` (Instance attribute). Computed linkage for the relevant axis, when hierarchical clustering was used.
- `col_names` (Runtime state). Displayed row or column names after preparation.
- `col_split` (Instance attribute). Column counterpart of row_split; column_split is the public alias
- `column_dend_side` (Instance attribute). Side of the column dendrogram.
- `column_names_rot` (Instance attribute). Resolved column-name rotation in degrees.
- `column_names_side` (Instance attribute). top or bottom placement of printed column names.
- `column_title` (Instance attribute). Column-axis or column-slice title setting.
- `dendro_power` (Instance attribute). dimensionless branch-height display exponent
- `dendrogram_mode` (Instance attribute). hierarchical, pca_hierarchical, avg or median within-block ordering
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `df_filter` (Instance attribute). Existing native row/label filtering path; prefer an explicit input subset when filtering would complicate identity tracking
- `dpi` (Instance attribute). Resolved canvas resolution.
- `gpu_min_items` (Instance attribute). observation count
- `gpu_min_work` (Instance attribute). n*n*d work heuristic
- `heatmap_element_border` (Instance attribute). boolean switch
- `heatmap_element_border_color` (Instance attribute). native option; see description below or API family contract
- `heatmap_element_border_width` (Instance attribute). pixels
- `heatmap_name` (Instance attribute). Display name used in the default heatmap key.
- `kmeans_batch_size` (Instance attribute). None resolves to native batch sizing; positive integer for MiniBatchKMeans
- `kmeans_n_init` (Instance attribute). auto or positive integer; initialisations for each native partition fit
- `label` (Instance attribute). Resolved track or component label.
- `label_policy` (Instance attribute). auto for automatic thinning, or all to request all item labels.
- `left_annotations` (Instance attribute). Resolved annotation tracks on the indicated side, or the combined track sequence.
- `legend_fontsize` (Instance attribute). pixels;None auto
- `max_canvas_dimension` (Instance attribute). Maximum permitted raster canvas width or height.
- `max_canvas_pixels` (Instance attribute). Maximum permitted raster canvas area.
- `n_pcs` (Instance attribute). None uses the native component rule; positive component count for applicable PCA-assisted methods
- `output_width` (Instance attribute). body px; None resolves by profile
- `png_compression` (Instance attribute). integer0–9; None auto
- `random_state` (Instance attribute). Integer seed or None; set explicitly for reproducibility
- `rasterized` (Property). Use a raster body; an unset value selects by matrix size in native style.
- `raw_matrix` (Instance attribute). Input matrix retained for preparation.
- `render_backend` (Instance attribute). cpu (default), cpu_tiled or cuda. cpu_tiled reduces preparation copies for eligible native raster displays, including to_matplotlib(). Raster reduction is selected separately. use_gpu controls clustering.
- `render_report` (Instance attribute). Diagnostics for the operation, including the selected rendering or data-access path where available.
- `reverse_columns` (Instance attribute). boolean switch
- `right_annotations` (Instance attribute). Resolved annotation tracks on the indicated side, or the combined track sequence.
- `row_breaks` (Instance attribute). Prepared boundaries between displayed slices.
- `row_cluster` (Instance attribute). boolean switch
- `row_cluster_map` (Instance attribute). External group labels as a dict, indexed Series, indexed one-column DataFrame or ID-and-label DataFrame. Keys are converted to strings and must remain unique. For positional group labels use the corresponding split argument.
- `row_cluster_order` (Instance attribute). None inherits cluster_order; cluster_between_groups orders group profiles, dendrogram preserves encountered group sequence
- `row_compression` (Instance attribute). dimensionless INTER_AREA factor
- `row_dend_side` (Instance attribute). Side of the row dendrogram.
- `row_dendro` (Instance attribute). boolean switch
- `row_fontsize` (Instance attribute). pixels;None auto
- `row_gap_pixels` (Instance attribute). Resolved gaps between displayed slices in canvas pixels.
- `row_linkage` (Instance attribute). Computed linkage for the relevant axis, when hierarchical clustering was used.
- `row_names` (Runtime state). Displayed row or column names after preparation.
- `row_names_rot` (Instance attribute). Resolved row-name rotation in degrees.
- `row_names_side` (Instance attribute). left or right placement of printed row names.
- `row_split` (Instance attribute). None/0 skip axis clustering; 1 requests a full tree; higher integer requests groups; constructor also accepts explicit metadata
- `row_title` (Instance attribute). Row-axis or row-slice title setting.
- `scoring_fontsize` (Instance attribute). pixels;None auto
- `show_cluster_labels` (Instance attribute). boolean switch
- `show_colnames` (Instance attribute). native option; see description below or API family contract
- `show_heatmap_legend` (Instance attribute). Whether to draw the automatic heatmap key.
- `show_rownames` (Instance attribute). native option; see description below or API family contract
- `split_dendrogram` (Instance attribute). `"groups"` selects the compact split display. `"full"` requests item-level display.
- `style` (Instance attribute). Native complexheatmap or retained legacy appearance profile.
- `symmetric` (Instance attribute). boolean switch
- `top_annotations` (Instance attribute). Resolved annotation tracks on the indicated side, or the combined track sequence.
- `use_gpu` (Instance attribute). native algorithm option; see clustering section
- `use_sparse` (Instance attribute). None selects the native preparation rule; boolean opts into/out of its sparse preparation; not a generic disk-streaming switch
- `vmax` (Instance attribute). data/color-domain units;None native inference
- `vmin` (Instance attribute). data/color-domain units;None native inference
- `z_clip_percentile` (Instance attribute). percentile (0–100), default1
- `z_score` (Instance attribute). boolean; native row normalization
- `z_score_size` (Instance attribute). native option; see description below or API family contract

#### ClusterMapPlotter.from_source

Explicit bounded-source entry point; existing DataFrame path is unchanged.

```python
ClusterMapPlotter.from_source(source, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `source` | `Required` | Input matrix source or other supported source data, aligned to its supplied item IDs. |
| `kwargs` | `Optional keywords` | SourceHeatmap constructor options. |

#### ClusterMapPlotter.save

Export native graphics to a path or path-like value. The filename suffix supplies the format unless fmt is set.

```python
ClusterMapPlotter.save(self, output_path, fmt=None)
```

Main rendering pipeline: cluster, normalize, and save heatmap.

Parameters:
-----------
output_path : str
    File path (extension infers format if fmt not given)
fmt : str, optional
    Output format: 'svg', 'png', 'jpg', 'jpeg', 'pdf', 'tiff', 'tif'.
    If None, inferred from output_path extension.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `output_path` | `Required` | File-system path or path-like destination. |
| `fmt` | `None` | Case-insensitive format name. None uses the filename suffix, falling back to SVG without a suffix. Supported names are png, svg, pdf, jpg, jpeg, tif and tiff. |

#### ClusterMapPlotter.show

Render and display the heatmap in the default web browser.

```python
ClusterMapPlotter.show(self)
```

Render and display the heatmap in the default web browser.

Serves the SVG from memory via a temporary HTTP server on localhost
— no files are written to disk.

#### ClusterMapPlotter.to_matplotlib

Embed the in-memory native heatmap raster in an existing Matplotlib Axes.

```python
ClusterMapPlotter.to_matplotlib(self, *, ax)
```

Embed the in-memory native heatmap raster in an existing Matplotlib Axes.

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

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `ax` | `Required` | Linear, rectilinear Matplotlib Axes to receive the image. The view adopts native pixel limits with y increasing downwards and hides the axes decorations. |

### column_dend

Return a copy of the actual column linkage, or None when absent. Query after preparing before deriving displayed leaf groups.

```python
ts.column_dend(obj, *, name=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `None` | None for one heatmap or list default; otherwise select a composition child. Single heatmaps reject non-None. |

### column_order

Return copied source column indices in resolved display order.

```python
ts.column_order(obj, *, name=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList; prepares it. |
| `name` | `None` | None for a single heatmap; composition child name can select a native query result. See composition reference for shared-axis semantics. |

### columnAnnotation

Collect named column tracks. The default side is top.

```python
ts.columnAnnotation(df=None, col=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `col` | `None` | Colour specification or the mapping used to encode values and categories. |
| `kwargs` | `Optional keywords` | Track and collection settings accepted by HeatmapAnnotation. |

### compare_heatmap

Compare a native stats-style translation to an independent reference image.

```python
ts.compare_heatmap(matrix, *, reference=None, reference_data=None, output_path=None, rtol=1e-05, atol=1e-07, **kwargs)
```

Compare a native stats-style translation to an independent reference image.

Common explicit Rowv/Colv, scale, col, labRow/labCol, cexRow/cexCol, main
controls are translated. Remaining kwargs are validated native Heatmap
options. R closures/expressions/device settings are not interpreted.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `reference` | `None` | Independent reference image used for visual comparison. |
| `reference_data` | `None` | Optional reference provenance and displayed row IDs, column IDs and values. |
| `output_path` | `None` | Destination file path, or None for the operation's in-memory result. |
| `rtol` | `1e-05` | Relative or absolute numeric comparison tolerance, respectively. |
| `atol` | `1e-07` | Relative or absolute numeric comparison tolerance, respectively. |
| `kwargs` | `Optional keywords` | Explicit comparison-wrapper settings such as Rowv, Colv and scale, plus native Heatmap controls. |

### compare_heatmap.2

Alias for compare_heatmap2.

```python
getattr(ts, 'compare_heatmap.2')
```

[See `compare_heatmap2`](#compare_heatmap2).

### compare_heatmap2

gplots-style comparison; same explicit common controls as compare_heatmap.

```python
ts.compare_heatmap2(matrix, *, reference=None, reference_data=None, output_path=None, rtol=1e-05, atol=1e-07, **kwargs)
```

gplots-style comparison; same explicit common controls as compare_heatmap.

R trace/density/add.expr/layout/device semantics are outside this Python
diagnostic. Supply an original heatmap.2 image; the native side keeps the
project's own renderer and numerical defaults. Explicitly select scale and
clustering when comparing to a system with different defaults.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `reference` | `None` | Independent reference image used for visual comparison. |
| `reference_data` | `None` | Optional reference provenance and displayed row IDs, column IDs and values. |
| `output_path` | `None` | Destination file path, or None for the operation's in-memory result. |
| `rtol` | `1e-05` | Relative or absolute numeric comparison tolerance, respectively. |
| `atol` | `1e-07` | Relative or absolute numeric comparison tolerance, respectively. |
| `kwargs` | `Optional keywords` | Explicit comparison-wrapper settings such as Rowv, Colv and scale, plus native Heatmap controls. |

### compare_pheatmap

Compare the real native pheatmap wrapper to an independent raster capture.

```python
ts.compare_pheatmap(matrix, *, reference=None, reference_data=None, output_path=None, rtol=1e-05, atol=1e-07, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `reference` | `None` | Independent reference image used for visual comparison. |
| `reference_data` | `None` | Optional reference provenance and displayed row IDs, column IDs and values. |
| `output_path` | `None` | Destination file path, or None for the operation's in-memory result. |
| `rtol` | `1e-05` | Relative or absolute numeric comparison tolerance, respectively. |
| `atol` | `1e-07` | Relative or absolute numeric comparison tolerance, respectively. |
| `kwargs` | `Optional keywords` | Options accepted by pheatmap. |

### component_position

Prepare and return (page_x, page_y) for a normalized point inside a component. It does not adopt any scaled callback domain. Finite fractions outside [0,1] extrapolate.

```python
ts.component_position(obj, name, x, y, unit='mm')
```

Normalized component coordinates to explicit parent-canvas coordinates.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `Required` | Exact measured component key. |
| `x` | `Required` | Finite normalized horizontal position. |
| `y` | `Required` | Finite normalized vertical position, increasing downwards. |
| `unit` | `'mm'` | mm, pt or px. |

### concat_color_mappings

Combine categorical mappings into a mapping with a common level-to-colour dictionary.

```python
ts.concat_color_mappings(*objects, name=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `objects` | `Optional sequence` | Compatible objects to combine in the given order. |
| `name` | `None` | Name for the created object, or exact identifier selecting a named input. |

### copy_all

Return an independent native data/configuration copy retaining projection callbacks and controls.

```python
ts.copy_all(obj)
```

Independent data, annotation and configuration copy (callbacks retained).

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList. External mutable state referenced by user callback closures remains external; use deterministic callbacks. |

### draw

Without path return native SVG text; with path save then return the supplied object.

```python
ts.draw(obj, output_path=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList. |
| `output_path` | `None` | None or destination path-like. |
| `kwargs` | `Optional keywords` | With path forwarded to save, e.g. fmt. Without path only HeatmapList accepts supported temporary composition settings. |

### draw_component

Draw only the selected component of one heatmap plus callbacks registered for that exact key. With no path return SVG text; with a path save and return None. Body has no added padding; other supported components add 1 mm per side. The page crop limits external marks.

```python
ts.draw_component(obj, name='heatmap_body', output_path=None, fmt=None)
```

Export a body, label/title, dendrogram or automatic legend component.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native heatmap. HeatmapList is rejected; select/copy a child before standalone export. |
| `name` | `'heatmap_body'` | heatmap_body, row_names, column_names, row_title, column_title, row_dend, column_dend, or a measured automatic legend key. Annotation bands have their own native export. Missing/zero-area/unsupported targets fail. |
| `output_path` | `None` | None or destination path-like; parent directories created. |
| `fmt` | `None` | None infers suffix, default svg without suffix. Native png/svg/pdf; retained jpg/jpeg/tif/tiff also accepted. Ignored when output_path=None (returns SVG). |

### get_component

Prepare and return a dictionary: x_px, y_px, width_px, height_px, width_mm and height_mm. Position is in the complete parent page. Missing keys raise KeyError.

```python
ts.get_component(obj, name='heatmap_body')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `'heatmap_body'` | Exact component key; lists accept measured numeric/name-qualified keys. |

### get_heatmap

Return an independent copy of one component.

```python
ts.get_heatmap(obj, name)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | HeatmapList to select from. |
| `name` | `Required` | Exactly one matching component name; unknown or repeated names raise ValueError. Attached tracks are not list components. |

### gt_render

Native styled text segments; R gridtext HTML/Markdown is not parsed.

```python
ts.gt_render(text, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | Text string or a sequence of text segments accepted by the drawing operation. |
| `kwargs` | `Optional keywords` | Native text-box options, such as graphical parameters, width and wrapping. |

### Heatmap

Build an annotated heatmap from a labelled or positional matrix, with optional clustering and splits. See HeatmapConfig for native keyword settings.

```python
ts.Heatmap(matrix=None, col=None, name=None, top_annotation=None, bottom_annotation=None, left_annotation=None, right_annotation=None, row_order=None, column_order=None, slice_fun=None, *, ordering='auto', mask=None, mask_col='#F3D8A1', scale=None, cell_labels=None, number_format='%.2f', number_color='#555555', fontsize_number=8, max_number_labels=10000, raster_resize_mat=None, **kwargs)
```

R-named convenience interface for annotated matrices.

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

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `None` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `col` | `None` | Native numeric default garnet. Accepts a name from heatmap_palettes() with optional _r suffix, a Matplotlib name, a colour sequence, ColorMapping or category-to-colour mapping. |
| `name` | `None` | Name for the created object, or exact identifier selecting a named input. |
| `top_annotation` | `None` | Annotation collection attached to this side. Align named items to the corresponding matrix axis. |
| `bottom_annotation` | `None` | Annotation collection attached to this side. Align named items to the corresponding matrix axis. |
| `left_annotation` | `None` | Annotation collection attached to this side. Align named items to the corresponding matrix axis. |
| `right_annotation` | `None` | Annotation collection attached to this side. Align named items to the corresponding matrix axis. |
| `row_order` | `None` | Zero-based permutation or ordered list of unique item IDs for the corresponding axis. |
| `column_order` | `None` | Zero-based permutation or ordered list of unique item IDs for the corresponding axis. |
| `slice_fun` | `None` | Callback taking one HeatmapSliceContext per displayed slice. Requires uncompressed native cells. |
| `ordering` | `'auto'` | 'auto' uses angular SVD on unsplit numeric matrices and block matching with local angular SVD when eligible axes are split. 'diagonal' uses inferred groups on unsplit matrices. Explicit axis order, scientific hierarchies, block-order controls and algorithm bindings take precedence. None uses standard ordering. |
| `mask` | `None` | Boolean array matching the input shape or a DataFrame matching its row and column IDs. True hides a cell visually, including missing cells. Passing a mask also renders unmasked missing inputs in na_col. Data, colour limits and clustering are preserved. Requires native uncompressed cells. |
| `mask_col` | `'#F3D8A1'` | Solid display colour for masked cells. The separate cell-status key uses the same colour. Applies when mask is supplied. |
| `scale` | `None` | None uses the existing z_score controls. 'none' uses raw values. 'row_zscore' and 'column_zscore' use sample standard deviation, and 'row_minmax' and 'column_minmax' map each varying axis slice to 0–1. Reductions omit missing inputs and degenerate slices yield zero. Explicit scale conflicts with a z_score keyword. |
| `cell_labels` | `None` | True prints the displayed values. A shape-matched array or ID-aligned DataFrame supplies numeric values or literal text. Missing supplied labels are blank. False or None disables labels. Custom label matrices require uncompressed cells. |
| `number_format` | `'%.2f'` | Percent-format string for automatic values or supplied numeric label entries. Text strings are printed as supplied. |
| `number_color` | `'#555555'` | Text colour for native cell labels. |
| `fontsize_number` | `8` | Cell label size in points. |
| `max_number_labels` | `10000` | Upper bound on input cells when cell labels are enabled. |
| `raster_resize_mat` | `None` | None selects area-weighted means when shrinking an eligible native raster display with at least 1,000,000 cells. False selects centre sampling. True applies BlockMean to disjoint bins. 'area' explicitly selects weighting by pixel overlap. A callable receives a private block and returns one real number. Applies to numeric native raster bodies. |
| `kwargs` | `Optional keywords` | Native appearance and preparation fields in HeatmapConfig, including accepted constructor aliases. |

Use one spelling for each option, such as col or cmap. Palette precedence is the explicit keyword, then config, then the context visual default. With an explicit order, items in each displayed split group must form one contiguous run in that permutation. The permutation takes priority over the automatic between-group sort. Explicit na_col colours partial missing numeric inputs in the native cell-level and centre-sampled paths. A separate mask can override the colour of hidden cells.

Inherited methods and attributes are documented under `ClusterMapPlotter`.

`Heatmap.from_source` → `ClusterMapPlotter.from_source`, `Heatmap.save` → `ClusterMapPlotter.save`, `Heatmap.show` → `ClusterMapPlotter.show`, `Heatmap.to_matplotlib` → `ClusterMapPlotter.to_matplotlib`

- `ordering` (Instance attribute). Joint ordering strategy selected for numerical preparation.
- `scale` (Instance attribute). None uses the existing z_score controls. 'none' uses raw values. 'row_zscore' and 'column_zscore' use sample standard deviation, and 'row_minmax' and 'column_minmax' map each varying axis slice to 0–1. Reductions omit missing inputs and degenerate slices yield zero. Explicit scale conflicts with a z_score keyword.

#### Heatmap.__add__

Compose aligned panels horizontally.

```python
Heatmap.__add__(self, other)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `other` | `Required` | Heatmap, HeatmapList or compatible annotation component to append. |

#### Heatmap.__getitem__

Create an independently prepared subset by selecting rows and columns.

```python
Heatmap.__getitem__(self, key)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `key` | `Required` | Exact key in the selected collection or source. |

#### Heatmap.__or__

Compose aligned panels vertically.

```python
Heatmap.__or__(self, other)
```

Return self|value.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `other` | `Required` | Heatmap, HeatmapList or compatible annotation component to append. |

### heatmap_names

Return component names as a new list of strings.

```python
ts.heatmap_names(obj)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | HeatmapList, individual heatmap or annotation collection. An annotation collection name joins its track names with " / ". Names need not be unique until a named operation requires it. |

### heatmap_summary

Return a lightweight structural dictionary; it is not a complete serialization of every option.

```python
ts.heatmap_summary(obj)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | For a list, returns direction, names and child summaries. Individual heatmap summaries include name, shape, prepared state and DPI. Annotation summaries include track names and observation count. |

### HeatmapAnnotation

Collect named tracks along the row or column axis. A DataFrame supplies simple tracks and named keyword arguments add custom tracks.

```python
ts.HeatmapAnnotation(df=None, col=None, which='column', side=None, na_col='grey', show_legend=True, show_annotation_name=True, border=False, annotation_name_gp=None, annotation_name_rot=None, annotation_name_offset=1, annotation_legend_param=None, simple_anno_size=None, annotation_height=None, annotation_width=None, gap=None, annotation_label=None, annotation_name_side=None, height=None, width=None, gp=None, annotation_name_align=False, discrete_palette=None, **tracks)
```

Collection of simple tracks and custom annotation objects.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `col` | `None` | Colour specification or the mapping used to encode values and categories. |
| `which` | `'column'` | Axis orientation, either row or column. |
| `side` | `None` | Track side, consistent with which: left/right for rows or top/bottom for columns. |
| `na_col` | `'grey'` | Colour assigned to missing values where the selected component retains a missing state. |
| `show_legend` | `True` | Boolean or per-track visibility mapping for annotation keys. |
| `show_annotation_name` | `True` | Boolean or per-track setting for printed names. |
| `border` | `False` | Outline control for simple tracks. |
| `annotation_name_gp` | `None` | Graphical settings for track names. |
| `annotation_name_rot` | `None` | Track-name rotation in degrees, scalar or track-specific. |
| `annotation_name_offset` | `1` | Clearance between the name and its band in millimetres. |
| `annotation_legend_param` | `None` | Legend settings keyed by track name. |
| `simple_anno_size` | `None` | Physical size in millimetres for simple bands. |
| `annotation_height` | `None` | Track sizes in millimetres, for column or row collections respectively. |
| `annotation_width` | `None` | Track sizes in millimetres, for column or row collections respectively. |
| `gap` | `None` | Gap between successive tracks in millimetres. |
| `annotation_label` | `None` | Alternate printed labels for tracks. |
| `annotation_name_side` | `None` | Side of the track on which its name is placed. |
| `height` | `None` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `width` | `None` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `gp` | `None` | Graphical parameters mapping for the element, such as col, fill, lwd or fontsize where supported. |
| `annotation_name_align` | `False` | Whether to align track names along a shared edge. |
| `discrete_palette` | `None` | Named or explicit palette for automatically assigned categorical colours. |
| `tracks` | `Optional keywords` | Named annotation objects or simple item-aligned vectors. Keys become track names. |

Use native millimetre controls for track size. The R simple_anno_size_adjust mode is unsupported.

- `which` (Instance attribute). Axis orientation, either row or column.

#### HeatmapAnnotation.__add__

Combine compatible annotations or add the collection to a horizontal heatmap composition.

```python
HeatmapAnnotation.__add__(self, other)
```

Return self+value.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `other` | `Required` | Heatmap, HeatmapList or compatible annotation component to append. |

#### HeatmapAnnotation.__or__

Add the collection to a vertical heatmap composition.

```python
HeatmapAnnotation.__or__(self, other)
```

Return self|value.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `other` | `Required` | Heatmap, HeatmapList or compatible annotation component to append. |

#### HeatmapAnnotation.save

Render the annotation collection on its own and write it to the requested path.

```python
HeatmapAnnotation.save(self, path, fmt=None, dpi=300, length_mm=180)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `fmt` | `None` | Optional output format. When omitted, infer it from the output path. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `length_mm` | `180` | Length of the standalone band along the item axis in millimetres. |

### HeatmapComparison

Independent reference + native plot, with inspectable comparison results.

```python
ts.HeatmapComparison(heatmap, reference, *, kind, reference_data=None, rtol=1e-05, atol=1e-07)
```

Independent reference + native plot, with inspectable comparison results.

``reference_data`` keys: source (provenance string), rows, columns and values
in the reference's *display order*. ID comparison is exact; values compare
positionally with rtol/atol. Missing evidence is None, never inferred True.
Both panels retain their own size; no resampling/image error threshold is
used to declare equivalence. PNG/SVG/PDF use the existing native sinks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `heatmap` | `Required` | Native heatmap or heatmap composition required by the operation. |
| `reference` | `Required` | Independent reference image used for visual comparison. |
| `kind` | `Required` | Kind or mode identifying the supported data or operation family. |
| `reference_data` | `None` | Optional reference provenance and displayed row IDs, column IDs and values. |
| `rtol` | `1e-05` | Relative or absolute numeric comparison tolerance, respectively. |
| `atol` | `1e-07` | Relative or absolute numeric comparison tolerance, respectively. |

- `heatmap` (Instance attribute). Native heatmap or heatmap composition required by the operation.
- `kind` (Instance attribute). Resolved storage or operation kind.
- `report` (Instance attribute). Structured diagnostics and provenance produced or supplied with the result.

#### HeatmapComparison.save

Export the labeled side-by-side panel through native PNG/SVG/PDF sinks.

```python
HeatmapComparison.save(self, path, fmt=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `fmt` | `None` | Optional output format. When omitted, infer it from the output path. |

#### HeatmapComparison.save_report

Save numerical/order comparisons separately from the visual panel.

```python
HeatmapComparison.save_report(self, path)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |

### HeatmapConfig

Supply native preparation, clustering, rendering and layout settings. All fields are optional.

```python
ts.HeatmapConfig(col_split: Optional[int] = None, row_split: Optional[int] = None, row_cluster: bool = True, col_cluster: bool = True, cluster_method: str = 'auto', row_cluster_method: Optional[str] = None, col_cluster_method: Optional[str] = None, max_clustering_bytes: Optional[int] = 1073741824, row_distance: object = None, col_distance: object = None, row_linkage_input: object = None, col_linkage_input: object = None, cluster_order: Optional[str] = None, row_cluster_order: Optional[str] = None, col_cluster_order: Optional[str] = None, cluster_dendrogram: bool = True, split_dendrogram: str = 'groups', within_block_order: Optional[str] = None, row_within_block_order: Optional[str] = None, column_within_block_order: Optional[str] = None, item_dendrogram_order: str = 'auto', row_item_dendrogram_order: Optional[str] = None, column_item_dendrogram_order: Optional[str] = None, auto_dendrogram_max_items: int = 100, row_dendrogram: str = 'auto', column_dendrogram: str = 'auto', dendrogram_mode: str = 'hierarchical', kmeans_n_init: str = 'auto', random_state: Optional[int] = None, use_sparse: Optional[bool] = None, kmeans_batch_size: Optional[int] = None, n_pcs: Optional[int] = None, reverse_columns: bool = False, use_gpu: Optional[bool] = None, gpu_min_items: int = 5000, gpu_min_work: float = 30000000000.0, render_backend: str = 'cpu', style: str = 'complexheatmap', dpi: Optional[float] = None, width_mm: Optional[float] = None, height_mm: Optional[float] = None, row_gap_mm: object = None, column_gap_mm: object = None, rect_gp: object = None, body_border: object = False, body_border_gp: object = None, font_family: str = 'DejaVu Sans', heatmap_name: Optional[str] = None, na_col: str = '#BEBEBE', show_heatmap_legend: bool = True, heatmap_legend_side: str = 'right', annotation_legend_side: Optional[str] = None, heatmap_legend_param: object = None, annotation_legend_param: object = None, heatmap_legend_list: object = None, annotation_legend_list: object = None, merge_legends: bool = False, legend_max_width_mm: Optional[float] = None, legend_max_height_mm: Optional[float] = None, row_title: object = None, column_title: object = None, row_title_side: str = 'left', column_title_side: str = 'top', row_title_rot: object = None, column_title_rot: float = 0, row_title_gp: object = None, column_title_gp: object = None, row_names_gp: object = None, column_names_gp: object = None, row_names_max_width_mm: float = 60, column_names_max_height_mm: float = 60, row_names_centered: bool = False, column_names_centered: bool = False, row_names_side: str = 'right', column_names_side: str = 'bottom', row_dend_side: str = 'left', column_dend_side: str = 'top', row_names_rot: float = 0, column_names_rot: float = 90, row_labels: object = None, column_labels: object = None, label_policy: str = 'auto', row_dend_width_mm: float = 6, column_dend_height_mm: float = 6, row_dend_gp: object = None, column_dend_gp: object = None, row_dend_node_gp: object = None, column_dend_node_gp: object = None, max_canvas_pixels: int = 20000000, max_canvas_dimension: int = 10000, output_width: Optional[int] = None, autoscale: bool = False, autoscale_max_width: int = 10000, aspect_ratio: object = 0.75, col_split_gap: Optional[float] = None, row_split_gap: Optional[float] = None, row_dendro: bool = True, col_dendro: bool = True, dendro_power: float = 1.0, show_rownames: Optional[bool] = None, show_colnames: Optional[bool] = None, show_cluster_labels: bool = False, cluster_label_fontsize: Optional[int] = None, label: str = 'values', cmap: object = None, z_score: bool = True, z_score_size: Optional[float] = None, symmetric: bool = True, vmin: Optional[float] = None, vmax: Optional[float] = None, z_clip_percentile: float = 1.0, heatmap_element_border: bool = False, heatmap_element_border_color: str = '#000000', heatmap_element_border_width: float = 0.5, cluster_border_width: Optional[float] = None, rasterized: Optional[bool] = None, png_compression: Optional[int] = None, row_compression: int = 1, col_compression: int = 1, row_fontsize: Optional[int] = None, col_fontsize: Optional[int] = None, legend_fontsize: Optional[int] = None, scoring_fontsize: Optional[int] = None) -> None
```

Configuration for ClusterMapPlotter heatmap generation.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `col_split` (Optional[int]) | `None` | Column counterpart of row_split; column_split is the public alias |
| `row_split` (Optional[int]) | `None` | None/0 skip axis clustering; 1 requests a full tree; higher integer requests groups; constructor also accepts explicit metadata |
| `row_cluster` (bool) | `True` | boolean switch |
| `col_cluster` (bool) | `True` | boolean switch |
| `cluster_method` (str) | `'auto'` | auto; native clustering choices include direct hierarchical/PCA-assisted/UMAP/t-SNE paths; use explicit per-axis method+distance for a specified hierarchy |
| `row_cluster_method` (Optional[str]) | `None` | None uses cluster_method; explicit linkage: ward, complete, average, single, weighted, centroid, median |
| `col_cluster_method` (Optional[str]) | `None` | None uses cluster_method; same explicit linkage choices as rows |
| `max_clustering_bytes` (Optional[int]) | `1073741824` | bytes; explicit pairwise/vote workspace guard |
| `row_distance` (object) | `None` | metric name or callable |
| `col_distance` (object) | `None` | metric name or callable |
| `row_linkage_input` (object) | `None` | SciPy (n-1,4) linkage / native callable |
| `col_linkage_input` (object) | `None` | SciPy (n-1,4) linkage / native callable |
| `cluster_order` (Optional[str]) | `None` | None or native between-group ordering; use axis-specific settings or cluster_*_slices for an explicit rule |
| `row_cluster_order` (Optional[str]) | `None` | None inherits cluster_order; cluster_between_groups orders group profiles, dendrogram preserves encountered group sequence |
| `col_cluster_order` (Optional[str]) | `None` | Column counterpart of row_cluster_order |
| `cluster_dendrogram` (bool) | `True` | Enables automatic group dendrograms and the existing standard split-ordering path when no new within-block mode is selected |
| `split_dendrogram` (str) | `'groups'` | `"groups"` selects the compact split display. `"full"` requests item-level display. |
| `within_block_order` (Optional[str]) | `None` | `"auto"`, `"input"`, `"svd"` or `"hierarchical"` applies to eligible visible split blocks. The omitted value follows the calling entry point. |
| `row_within_block_order` (Optional[str]) | `None` | None inherits within_block_order; an explicit mode applies to rows |
| `column_within_block_order` (Optional[str]) | `None` | None inherits within_block_order; an explicit mode applies to columns |
| `item_dendrogram_order` (str) | `'auto'` | `"auto"`, `"tree"` or `"preserve"` selects the relationship between an item tree and the heatmap order. |
| `row_item_dendrogram_order` (Optional[str]) | `None` | None inherits item_dendrogram_order; an explicit mode applies to the row tree |
| `column_item_dendrogram_order` (Optional[str]) | `None` | None inherits item_dendrogram_order; an explicit mode applies to the column tree |
| `auto_dendrogram_max_items` (int) | `100` | Inclusive limit for automatic item trees on an unsplit, uncompressed axis, counted after cleaning. Integer 0–3000. Zero disables automatic item trees. |
| `row_dendrogram` (str) | `'auto'` | auto, none, groups or items for the row display; auto selects a compact tree for a split or an item tree for an eligible small unsplit axis |
| `column_dendrogram` (str) | `'auto'` | auto, none, groups or items for the column display; follows the same rules independently |
| `dendrogram_mode` (str) | `'hierarchical'` | hierarchical, pca_hierarchical, avg or median within-block ordering |
| `kmeans_n_init` (str) | `'auto'` | auto or positive integer; initialisations for each native partition fit |
| `random_state` (Optional[int]) | `None` | Integer seed or None; set explicitly for reproducibility |
| `use_sparse` (Optional[bool]) | `None` | None selects the native preparation rule; boolean opts into/out of its sparse preparation; not a generic disk-streaming switch |
| `kmeans_batch_size` (Optional[int]) | `None` | None resolves to native batch sizing; positive integer for MiniBatchKMeans |
| `n_pcs` (Optional[int]) | `None` | None uses the native component rule; positive component count for applicable PCA-assisted methods |
| `reverse_columns` (bool) | `False` | boolean switch |
| `use_gpu` (Optional[bool]) | `None` | native algorithm option; see clustering section |
| `gpu_min_items` (int) | `5000` | observation count |
| `gpu_min_work` (float) | `30000000000.0` | n*n*d work heuristic |
| `render_backend` (str) | `'cpu'` | cpu (default), cpu_tiled or cuda. cpu_tiled reduces preparation copies for eligible native raster displays, including to_matplotlib(). Raster reduction is selected separately. use_gpu controls clustering. |
| `style` (str) | `'complexheatmap'` | Default native physical-layout profile; legacy is retained for older source workflows. This chapter uses the native profile |
| `dpi` (Optional[float]) | `None` | None resolves to 300 in the native profile; positive pixels per inch |
| `width_mm` (Optional[float]) | `None` | None resolves to 180 mm body width; positive millimetres; conflicts with explicit output_width |
| `height_mm` (Optional[float]) | `None` | None derives body height from the selected geometry/aspect ratio; positive millimetres when specified |
| `row_gap_mm` (object) | `None` | Nonnegative mm: scalar or one value per adjacent row slice pair; None uses native gap |
| `column_gap_mm` (object) | `None` | Nonnegative mm: scalar or one value per adjacent column slice pair; None uses native gap |
| `rect_gp` (object) | `None` | Cell outline gp; native type=none suppresses ordinary body cells before callbacks |
| `body_border` (object) | `False` | False/None disables; True or colour draws slice/body outline |
| `body_border_gp` (object) | `None` | Body outline gp: col and lwd; lwd uses native point conversion |
| `font_family` (str) | `'DejaVu Sans'` | common font family string |
| `heatmap_name` (Optional[str]) | `None` | native option; see description below or API family contract |
| `na_col` (str) | `'#BEBEBE'` | Cell colour for categorical missing values and native numeric missing states. An explicit setting on Heatmap enables partial numeric missing-cell colouring with compression and explicit raster aggregation off |
| `show_heatmap_legend` (bool) | `True` | boolean switch |
| `heatmap_legend_side` (str) | `'right'` | side string; allowed orientation depends on component |
| `annotation_legend_side` (Optional[str]) | `None` | side string; allowed orientation depends on component |
| `heatmap_legend_param` (object) | `None` | Legend keyword dictionary; title, tick/label and graphical controls; full legend reference follows in its own chapter |
| `annotation_legend_param` (object) | `None` | Annotation legend keyword dictionary, keyed/forwarded according to the annotation interface |
| `heatmap_legend_list` (object) | `None` | None, a list/tuple of Legend objects or PackedLegends; add explicit matrix-side keys independently of automatic legend visibility |
| `annotation_legend_list` (object) | `None` | None, a list/tuple of Legend objects or PackedLegends; add explicit annotation-side keys; see the legend chapter |
| `merge_legends` (bool) | `False` | Boolean; False keeps assigned sides, True places all legends on heatmap_legend_side without changing their individual orientation |
| `legend_max_width_mm` (Optional[float]) | `None` | millimetres |
| `legend_max_height_mm` (Optional[float]) | `None` | millimetres |
| `row_title` (object) | `None` | None enables automatic slice titles; empty string disables; scalar is a global title; sequence has one title per slice |
| `column_title` (object) | `None` | Column counterpart of row_title |
| `row_title_side` (str) | `'left'` | side string; allowed orientation depends on component |
| `column_title_side` (str) | `'top'` | side string; allowed orientation depends on component |
| `row_title_rot` (object) | `None` | Native default is vertical row title; finite explicit angle uses native title geometry |
| `column_title_rot` (float) | `0` | Finite title rotation in degrees |
| `row_title_gp` (object) | `None` | Text/background gp; scalar or per-slice vectors: col, fontsize(pt), fontface, fontfamily, fill, border, lwd(pt) |
| `column_title_gp` (object) | `None` | Column title text/background gp; same properties as row titles |
| `row_names_gp` (object) | `None` | Text gp dictionary: col, fontsize(pt), fontface, fontfamily; supports identity-bound style vectors |
| `column_names_gp` (object) | `None` | Column text gp; same supported properties as row_names_gp |
| `row_names_max_width_mm` (float) | `60` | millimetres |
| `column_names_max_height_mm` (float) | `60` | millimetres |
| `row_names_centered` (bool) | `False` | boolean switch |
| `column_names_centered` (bool) | `False` | boolean switch |
| `row_names_side` (str) | `'right'` | side string; allowed orientation depends on component |
| `column_names_side` (str) | `'bottom'` | side string; allowed orientation depends on component |
| `row_dend_side` (str) | `'left'` | side string; allowed orientation depends on component |
| `column_dend_side` (str) | `'top'` | side string; allowed orientation depends on component |
| `row_names_rot` (float) | `0` | Counterclockwise printed row-name angle in degrees |
| `column_names_rot` (float) | `90` | Counterclockwise printed column-name angle in degrees; native default 90 |
| `row_labels` (object) | `None` | None uses source IDs; sequence or identity-to-label dictionary; printed labels may repeat |
| `column_labels` (object) | `None` | Column counterpart of row_labels |
| `label_policy` (str) | `'auto'` | auto selects readable label subset; all requests every name; long text may still be fitted to reserved width |
| `row_dend_width_mm` (float) | `6` | Nonnegative millimetres. Zero hides the row tree. |
| `column_dend_height_mm` (float) | `6` | Nonnegative millimetres. Zero hides the column tree. |
| `row_dend_gp` (object) | `None` | Tree branch gp: scalar or merge-indexed col and lwd(pt) |
| `column_dend_gp` (object) | `None` | Column branch gp: scalar or merge-indexed col and lwd(pt) |
| `row_dend_node_gp` (object) | `None` | None or merge-symbol gp: pch, col, fill, lwd(pt), size(mm); vectors cycle over displayed linkage rows |
| `column_dend_node_gp` (object) | `None` | Column merge-symbol gp; same properties as rows |
| `max_canvas_pixels` (int) | `20000000` | Maximum output canvas area in pixels; checked before allocation |
| `max_canvas_dimension` (int) | `10000` | Maximum output width or height in pixels |
| `output_width` (Optional[int]) | `None` | body px; None resolves by profile |
| `autoscale` (bool) | `False` | boolean switch |
| `autoscale_max_width` (int) | `10000` | native option; see description below or API family contract |
| `aspect_ratio` (object) | `0.75` | height/width ratio or string such as 3:4 |
| `col_split_gap` (Optional[float]) | `None` | retained multiplier of10px |
| `row_split_gap` (Optional[float]) | `None` | retained multiplier of10px |
| `row_dendro` (bool) | `True` | boolean switch |
| `col_dendro` (bool) | `True` | boolean switch |
| `dendro_power` (float) | `1.0` | dimensionless branch-height display exponent |
| `show_rownames` (Optional[bool]) | `None` | native option; see description below or API family contract |
| `show_colnames` (Optional[bool]) | `None` | native option; see description below or API family contract |
| `show_cluster_labels` (bool) | `False` | boolean switch |
| `cluster_label_fontsize` (Optional[int]) | `None` | pixels;None auto |
| `label` (str) | `'values'` | native option; see description below or API family contract |
| `cmap` (object) | `None` | Native numeric default garnet. Accepts preset names with optional _r suffix, Matplotlib names, colour sequences and ColorMapping. Heatmap also accepts col. |
| `z_score` (bool) | `True` | boolean; native row normalization |
| `z_score_size` (Optional[float]) | `None` | native option; see description below or API family contract |
| `symmetric` (bool) | `True` | boolean switch |
| `vmin` (Optional[float]) | `None` | data/color-domain units;None native inference |
| `vmax` (Optional[float]) | `None` | data/color-domain units;None native inference |
| `z_clip_percentile` (float) | `1.0` | percentile (0–100), default1 |
| `heatmap_element_border` (bool) | `False` | boolean switch |
| `heatmap_element_border_color` (str) | `'#000000'` | native option; see description below or API family contract |
| `heatmap_element_border_width` (float) | `0.5` | pixels |
| `cluster_border_width` (Optional[float]) | `None` | None resolves to the native border profile; canvas pixels, 0 disables slice outlines |
| `rasterized` (Optional[bool]) | `None` | None uses the native shape threshold: longer axis > 2,000 and shorter axis > 10. False emits individual cell geometry before final encoding |
| `png_compression` (Optional[int]) | `None` | integer0–9; None auto |
| `row_compression` (int) | `1` | dimensionless INTER_AREA factor |
| `col_compression` (int) | `1` | dimensionless INTER_AREA factor |
| `row_fontsize` (Optional[int]) | `None` | pixels;None auto |
| `col_fontsize` (Optional[int]) | `None` | pixels;None auto |
| `legend_fontsize` (Optional[int]) | `None` | pixels;None auto |
| `scoring_fontsize` (Optional[int]) | `None` | pixels;None auto |

- `annotation_legend_list` (Configuration field). None, a list/tuple of Legend objects or PackedLegends; add explicit annotation-side keys; see the legend chapter
- `annotation_legend_param` (Configuration field). Annotation legend keyword dictionary, keyed/forwarded according to the annotation interface
- `annotation_legend_side` (Configuration field). side string; allowed orientation depends on component
- `aspect_ratio` (Configuration field). height/width ratio or string such as 3:4
- `auto_dendrogram_max_items` (Configuration field). Inclusive limit for automatic item trees on an unsplit, uncompressed axis, counted after cleaning. Integer 0–3000. Zero disables automatic item trees.
- `autoscale` (Configuration field). boolean switch
- `autoscale_max_width` (Configuration field). native option; see description below or API family contract
- `body_border` (Configuration field). False/None disables; True or colour draws slice/body outline
- `body_border_gp` (Configuration field). Body outline gp: col and lwd; lwd uses native point conversion
- `cell_fun` (Configuration field). callable(j, i, x, y, w, h, sink); displayed positions and canvas pixels; called per cell
- `cluster_border_width` (Configuration field). None resolves to the native border profile; canvas pixels, 0 disables slice outlines
- `cluster_dendrogram` (Configuration field). Enables automatic group dendrograms and the existing standard split-ordering path when no new within-block mode is selected
- `cluster_label_fontsize` (Configuration field). pixels;None auto
- `cluster_method` (Configuration field). auto; native clustering choices include direct hierarchical/PCA-assisted/UMAP/t-SNE paths; use explicit per-axis method+distance for a specified hierarchy
- `cluster_order` (Configuration field). None or native between-group ordering; use axis-specific settings or cluster_*_slices for an explicit rule
- `cmap` (Configuration field). Native numeric default garnet. Accepts preset names with optional _r suffix, Matplotlib names, colour sequences and ColorMapping. Heatmap also accepts col.
- `col_cluster` (Configuration field). boolean switch
- `col_cluster_method` (Configuration field). None uses cluster_method; same explicit linkage choices as rows
- `col_cluster_order` (Configuration field). Column counterpart of row_cluster_order
- `col_compression` (Configuration field). dimensionless INTER_AREA factor
- `col_dendro` (Configuration field). boolean switch
- `col_distance` (Configuration field). metric name or callable
- `col_fontsize` (Configuration field). pixels;None auto
- `col_linkage_input` (Configuration field). SciPy (n-1,4) linkage / native callable
- `col_split` (Configuration field). Column counterpart of row_split; column_split is the public alias
- `col_split_gap` (Configuration field). retained multiplier of10px
- `column_dend_gp` (Configuration field). Column branch gp: scalar or merge-indexed col and lwd(pt)
- `column_dend_height_mm` (Configuration field). Nonnegative millimetres. Zero hides the column tree.
- `column_dend_node_gp` (Configuration field). Column merge-symbol gp; same properties as rows
- `column_dend_side` (Configuration field). side string; allowed orientation depends on component
- `column_dendrogram` (Configuration field). auto, none, groups or items for the column display; follows the same rules independently
- `column_gap_mm` (Configuration field). Nonnegative mm: scalar or one value per adjacent column slice pair; None uses native gap
- `column_item_dendrogram_order` (Configuration field). None inherits item_dendrogram_order; an explicit mode applies to the column tree
- `column_labels` (Configuration field). Column counterpart of row_labels
- `column_names_centered` (Configuration field). boolean switch
- `column_names_gp` (Configuration field). Column text gp; same supported properties as row_names_gp
- `column_names_max_height_mm` (Configuration field). millimetres
- `column_names_rot` (Configuration field). Counterclockwise printed column-name angle in degrees; native default 90
- `column_names_side` (Configuration field). side string; allowed orientation depends on component
- `column_title` (Configuration field). Column counterpart of row_title
- `column_title_gp` (Configuration field). Column title text/background gp; same properties as row titles
- `column_title_rot` (Configuration field). Finite title rotation in degrees
- `column_title_side` (Configuration field). side string; allowed orientation depends on component
- `column_within_block_order` (Configuration field). None inherits within_block_order; an explicit mode applies to columns
- `config` (Configuration field). HeatmapConfig instance; constructor keywords take precedence
- `dendro_power` (Configuration field). dimensionless branch-height display exponent
- `dendrogram_mode` (Configuration field). hierarchical, pca_hierarchical, avg or median within-block ordering
- `df_filter` (Configuration field). Existing native row/label filtering path; prefer an explicit input subset when filtering would complicate identity tracking
- `dpi` (Configuration field). None resolves to 300 in the native profile; positive pixels per inch
- `font_family` (Configuration field). common font family string
- `gpu_min_items` (Configuration field). observation count
- `gpu_min_work` (Configuration field). n*n*d work heuristic
- `heatmap_element_border` (Configuration field). boolean switch
- `heatmap_element_border_color` (Configuration field). native option; see description below or API family contract
- `heatmap_element_border_width` (Configuration field). pixels
- `heatmap_legend_list` (Configuration field). None, a list/tuple of Legend objects or PackedLegends; add explicit matrix-side keys independently of automatic legend visibility
- `heatmap_legend_param` (Configuration field). Legend keyword dictionary; title, tick/label and graphical controls; full legend reference follows in its own chapter
- `heatmap_legend_side` (Configuration field). side string; allowed orientation depends on component
- `heatmap_name` (Configuration field). native option; see description below or API family contract
- `height_mm` (Configuration field). None derives body height from the selected geometry/aspect ratio; positive millimetres when specified
- `item_dendrogram_order` (Configuration field). `"auto"`, `"tree"` or `"preserve"` selects the relationship between an item tree and the heatmap order.
- `jitter` (Configuration field). Nonnegative finite magnitude or boolean; True means 1e-10; perturbation affects clustering input, not retained displayed values
- `kmeans_batch_size` (Configuration field). None resolves to native batch sizing; positive integer for MiniBatchKMeans
- `kmeans_n_init` (Configuration field). auto or positive integer; initialisations for each native partition fit
- `label` (Configuration field). native option; see description below or API family contract
- `label_policy` (Configuration field). auto selects readable label subset; all requests every name; long text may still be fitted to reserved width
- `layer_fun` (Configuration field). callable(j, i, sink, layout); flattened displayed positions, once per whole matrix; full-grid index memory
- `legend_fontsize` (Configuration field). pixels;None auto
- `legend_max_height_mm` (Configuration field). millimetres
- `legend_max_width_mm` (Configuration field). millimetres
- `max_canvas_dimension` (Configuration field). Maximum output width or height in pixels
- `max_canvas_pixels` (Configuration field). Maximum output canvas area in pixels; checked before allocation
- `max_clustering_bytes` (Configuration field). bytes; explicit pairwise/vote workspace guard
- `merge_legends` (Configuration field). Boolean; False keeps assigned sides, True places all legends on heatmap_legend_side without changing their individual orientation
- `n_pcs` (Configuration field). None uses the native component rule; positive component count for applicable PCA-assisted methods
- `na_col` (Configuration field). Cell colour for categorical missing values and native numeric missing states. An explicit setting on Heatmap enables partial numeric missing-cell colouring with compression and explicit raster aggregation off
- `output_width` (Configuration field). body px; None resolves by profile
- `png_compression` (Configuration field). integer0–9; None auto
- `post_fun` (Configuration field). callable(heatmap, sink, layout); called after the native scene; keep drawing deterministic
- `random_state` (Configuration field). Integer seed or None; set explicitly for reproducibility
- `raster_quality` (Configuration field). Finite number >=1; supersamples raster payload, subject to image/workspace budgets
- `raster_resize_mat` (Configuration field). None selects area-weighted means when shrinking an eligible native raster display with at least 1,000,000 cells. False samples the centre, True applies BlockMean to disjoint bins, 'area' explicitly selects weighting by fractional pixel overlap, and callable(block) returns one real scalar from each bin. Applies to numeric native raster bodies.
- `rasterized` (Configuration field). None uses the native shape threshold: longer axis > 2,000 and shorter axis > 10. False emits individual cell geometry before final encoding
- `rect_gp` (Configuration field). Cell outline gp; native type=none suppresses ordinary body cells before callbacks
- `render_backend` (Configuration field). cpu (default), cpu_tiled or cuda. cpu_tiled reduces preparation copies for eligible native raster displays, including to_matplotlib(). Raster reduction is selected separately. use_gpu controls clustering.
- `reverse_columns` (Configuration field). boolean switch
- `row_cluster` (Configuration field). boolean switch
- `row_cluster_method` (Configuration field). None uses cluster_method; explicit linkage: ward, complete, average, single, weighted, centroid, median
- `row_cluster_order` (Configuration field). None inherits cluster_order; cluster_between_groups orders group profiles, dendrogram preserves encountered group sequence
- `row_compression` (Configuration field). dimensionless INTER_AREA factor
- `row_dend_gp` (Configuration field). Tree branch gp: scalar or merge-indexed col and lwd(pt)
- `row_dend_node_gp` (Configuration field). None or merge-symbol gp: pch, col, fill, lwd(pt), size(mm); vectors cycle over displayed linkage rows
- `row_dend_side` (Configuration field). side string; allowed orientation depends on component
- `row_dend_width_mm` (Configuration field). Nonnegative millimetres. Zero hides the row tree.
- `row_dendro` (Configuration field). boolean switch
- `row_dendrogram` (Configuration field). auto, none, groups or items for the row display; auto selects a compact tree for a split or an item tree for an eligible small unsplit axis
- `row_distance` (Configuration field). metric name or callable
- `row_fontsize` (Configuration field). pixels;None auto
- `row_gap_mm` (Configuration field). Nonnegative mm: scalar or one value per adjacent row slice pair; None uses native gap
- `row_item_dendrogram_order` (Configuration field). None inherits item_dendrogram_order; an explicit mode applies to the row tree
- `row_labels` (Configuration field). None uses source IDs; sequence or identity-to-label dictionary; printed labels may repeat
- `row_linkage_input` (Configuration field). SciPy (n-1,4) linkage / native callable
- `row_names_centered` (Configuration field). boolean switch
- `row_names_gp` (Configuration field). Text gp dictionary: col, fontsize(pt), fontface, fontfamily; supports identity-bound style vectors
- `row_names_max_width_mm` (Configuration field). millimetres
- `row_names_rot` (Configuration field). Counterclockwise printed row-name angle in degrees
- `row_names_side` (Configuration field). side string; allowed orientation depends on component
- `row_split` (Configuration field). None/0 skip axis clustering; 1 requests a full tree; higher integer requests groups; constructor also accepts explicit metadata
- `row_split_gap` (Configuration field). retained multiplier of10px
- `row_title` (Configuration field). None enables automatic slice titles; empty string disables; scalar is a global title; sequence has one title per slice
- `row_title_gp` (Configuration field). Text/background gp; scalar or per-slice vectors: col, fontsize(pt), fontface, fontfamily, fill, border, lwd(pt)
- `row_title_rot` (Configuration field). Native default is vertical row title; finite explicit angle uses native title geometry
- `row_title_side` (Configuration field). side string; allowed orientation depends on component
- `row_within_block_order` (Configuration field). None inherits within_block_order; an explicit mode applies to rows
- `scoring_fontsize` (Configuration field). pixels;None auto
- `show_cluster_labels` (Configuration field). boolean switch
- `show_colnames` (Configuration field). native option; see description below or API family contract
- `show_heatmap_legend` (Configuration field). boolean switch
- `show_rownames` (Configuration field). native option; see description below or API family contract
- `slice_fun` (Configuration field). callable(context); one call per displayed slice intersection; classic Heatmap only
- `split_dendrogram` (Configuration field). `"groups"` selects the compact split display. `"full"` requests item-level display.
- `style` (Configuration field). Default native physical-layout profile; legacy is retained for older source workflows. This chapter uses the native profile
- `symmetric` (Configuration field). boolean switch
- `use_gpu` (Configuration field). native algorithm option; see clustering section
- `use_sparse` (Configuration field). None selects the native preparation rule; boolean opts into/out of its sparse preparation; not a generic disk-streaming switch
- `vmax` (Configuration field). data/color-domain units;None native inference
- `vmin` (Configuration field). data/color-domain units;None native inference
- `width_mm` (Configuration field). None resolves to 180 mm body width; positive millimetres; conflicts with explicit output_width
- `within_block_order` (Configuration field). `"auto"`, `"input"`, `"svd"` or `"hierarchical"` applies to eligible visible split blocks. The omitted value follows the calling entry point.
- `z_clip_percentile` (Configuration field). percentile (0–100), default1
- `z_score` (Configuration field). boolean; native row normalization
- `z_score_size` (Configuration field). native option; see description below or API family contract

#### HeatmapConfig.from_yaml

Load native HeatmapConfig names from a safe YAML mapping.

```python
HeatmapConfig.from_yaml(path)
```

Load native HeatmapConfig names from a safe YAML mapping.

Empty files use existing defaults. R-like aliases are accepted by the
Heatmap constructor, not by YAML or this native configuration schema.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |

#### HeatmapConfig.to_yaml

Save portable settings; rich objects/callables belong in Python.

```python
HeatmapConfig.to_yaml(self, path)
```

Save portable settings; rich objects/callables belong in Python.

Validate before opening the destination so an unsupported object cannot
truncate an existing configuration or emit unsafe Python YAML tags.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |

### HeatmapList

Compose heatmaps and annotation collections.

```python
ts.HeatmapList(*heatmaps, direction='horizontal', gap_mm=4, layout='aligned', main_heatmap=None, row_title=None, column_title=None, row_title_gp=None, column_title_gp=None, padding_mm=0)
```

Compose heatmaps with shared row (horizontal) or column (vertical) IDs.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `heatmaps` | `Optional sequence` | One or more Heatmap/ClusterMapPlotter or HeatmapAnnotation objects. Same-direction nested lists are flattened; the new outer constructor supplies the composition settings. |
| `direction` | `'horizontal'` | horizontal shares row IDs; vertical shares column IDs. Opposite-direction nested lists raise ValueError. |
| `gap_mm` | `4` | Finite nonnegative scalar millimetres, or one value per adjacent component boundary (N-1 values). No relative-unit interpretation. |
| `layout` | `'aligned'` | aligned shares outer names/hierarchy/titles and packs legends outside the group; independent retains per-component presentation while still aligning shared IDs and body geometry. |
| `main_heatmap` | `None` | None chooses the first actual heatmap. Otherwise a unique heatmap name or zero-based component index, counting annotations; selecting an annotation is invalid. A supplied name is stored as its resolved integer index. |
| `row_title` | `None` | Overall single-line string on the left, rotated vertically; None or empty disables. Separate from child row/slice titles. |
| `column_title` | `None` | Overall single-line string above the group; None or empty disables. Separate from child column/slice titles. |
| `row_title_gp` | `None` | Scalar col, fontsize (positive finite pt), fontface and fontfamily. Default black, 13.2 pt, plain, reference family. Vectors and unsupported keys are rejected. |
| `column_title_gp` | `None` | Same scalar properties as row_title_gp; default size 14.4 pt. Supported faces: plain/normal, bold, italic/oblique, bold.italic and native numeric equivalents. |
| `padding_mm` | `0` | Finite nonnegative scalar or four values in top/right/bottom/left order. Additional outer page margins after all measured content. Default zero preserves the original geometry. |

- `aligned_names` (Runtime state). Resolved shared IDs after preparation or rendering.
- `column_title` (Instance attribute). Overall column-axis title.
- `column_title_gp` (Instance attribute). Typography for the overall column-axis title.
- `direction` (Instance attribute). horizontal or vertical alignment.
- `gap_mm` (Instance attribute). Inter-panel gap or gaps in millimetres.
- `heatmaps` (Instance attribute). Flat ordered component sequence.
- `layout` (Instance attribute). aligned or independent presentation.
- `main_heatmap` (Instance attribute). Zero-based reference component position, or None for automatic selection.
- `padding_mm` (Instance attribute). Outer margins in millimetres.
- `row_title` (Instance attribute). Overall row-axis title.
- `row_title_gp` (Instance attribute). Typography for the overall row-axis title.

#### HeatmapList.__add__

Append a component along this list's current direction.

```python
HeatmapList.__add__(self, other)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `other` | `Required` | Heatmap, HeatmapList or compatible annotation component to append. |

#### HeatmapList.__getitem__

Select components or shared-axis IDs. A unique name returns an independent component.

```python
HeatmapList.__getitem__(self, key)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `key` | `Required` | Exact key in the selected collection or source. |

#### HeatmapList.__len__

Return the number of composed components.

```python
HeatmapList.__len__(self)
```

#### HeatmapList.__or__

Compose along the vertical direction.

```python
HeatmapList.__or__(self, other)
```

Return self|value.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `other` | `Required` | Heatmap, HeatmapList or compatible annotation component to append. |

#### HeatmapList.save

Save a native composition; returns None.

```python
HeatmapList.save(self, output_path, fmt=None, **options)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `output_path` | `Required` | Path-like destination; missing parent directories are created. |
| `fmt` | `None` | None infers format from suffix (or SVG when no suffix); explicit png, svg, pdf, jpg/jpeg or tif/tiff is supported. |
| `options` | `Optional keywords` | Optional constructor composition settings. They configure a new temporary composition view; the supplied group settings remain intact. Unknown options raise TypeError. |

### height

Return the complete measured page height, not only the matrix body.

```python
ts.height(obj, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList. |
| `unit` | `'mm'` | mm, pt or px. |

### ht_global_opt

Alias for ht_opt.

[See `ht_opt`](#ht_opt).

### ht_opt

Get/set copied context-local visual defaults. ht_global_opt is the same callable.

```python
ts.ht_opt(name=None, *, RESET=False, **settings)
```

Get/set visual defaults in the current context; RESET restores defaults.

Python keys use HeatmapConfig's names/units. This never changes z-score,
clustering, filtering, numerical compression or color-domain defaults.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `name` | `None` | None returns a copied dictionary of stored overrides. A key returns its stored value or None; this is not the fully resolved HeatmapConfig. |
| `RESET` | `False` | True clears stored overrides before applying settings. Restore a snapshot with ht_opt(RESET=True, **previous). |
| `settings` | `Optional keywords` | Supported visual keys listed below. Explicit heatmap settings win. Numerical settings and unknown/constructor-alias keys raise ValueError. Existing constructed objects are not restyled. |

### intrinsic_size

Measure a native text box or annotation axis with explicit length/DPI.

```python
ts.intrinsic_size(obj, *, dpi=300, length_mm=40, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Native object operated on by this function. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `length_mm` | `40` | Length of the standalone band along the item axis in millimetres. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |

### is_abs_unit

Check whether a dimension can resolve to an absolute length using the supported native units.

```python
ts.is_abs_unit(value, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `value` | `Required` | Value to convert, test or apply in the units described by this operation. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |

### make_layout

Resolve layout without executing decoration callbacks. Return a copied native layout dictionary; full_w/full_h are complete page pixels. Internal keys are diagnostic, not mutable layout controls.

```python
ts.make_layout(obj)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

### pheatmap

Return a native Heatmap with selected pheatmap-style argument names.

```python
ts.pheatmap(mat, *, color=None, scale=None, cluster_rows=None, cluster_cols=None, clustering_method=None, clustering_distance_rows=None, clustering_distance_cols=None, annotation_row=None, annotation_col=None, annotation_colors=None, legend=None, show_rownames=None, show_colnames=None, main=None, labels_row=None, labels_col=None, cutree_rows=None, cutree_cols=None, display_numbers=False, number_format='%.2f', number_color='#555555', fontsize_number=None, max_number_labels=10000, fontsize=None, fontsize_row=None, fontsize_col=None, fontfamily=None, angle_col=None, legend_breaks=None, legend_labels=None, border_color=None, treeheight_row=None, treeheight_col=None, annotation_legend=None, annotation_names_row=None, annotation_names_col=None, gaps_row=None, gaps_col=None, breaks=None, cellwidth=None, cellheight=None, kmeans_k=None, clustering_callback=None, annotation=None, drop_levels=None, fontface=None, fontface_row=None, fontface_col=None, fontfamily_row=None, fontfamily_col=None, filename=None, run_draw=False, **kwargs)
```

Return a native Heatmap with selected pheatmap-style argument names.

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

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mat` | `Required` | Heatmap input matrix, typically a numeric DataFrame. Row and column IDs remain available for the layout. |
| `color` | `None` | Built-in or Matplotlib palette name, colour sequence or TileSig ColorMapping. Append _r to reverse a built-in palette. With breaks, supply the matching colour sequence. |
| `scale` | `None` | None inherits native settings. none preserves original values; row applies native row scaling; column uses sample-standardised columns. |
| `cluster_rows` | `None` | Boolean clustering switch, or a supplied linkage on the corresponding axis. |
| `cluster_cols` | `None` | Boolean clustering switch, or a supplied linkage on the corresponding axis. |
| `clustering_method` | `None` | Common default linkage method such as complete, average or ward. |
| `clustering_distance_rows` | `None` | Distance metric for the corresponding clustering operation. |
| `clustering_distance_cols` | `None` | Distance metric for the corresponding clustering operation. |
| `annotation_row` | `None` | DataFrame of row or column tracks indexed by source IDs. |
| `annotation_col` | `None` | DataFrame of row or column tracks indexed by source IDs. |
| `annotation_colors` | `None` | Mapping from annotation names to their category or continuous colour mappings. |
| `legend` | `None` | Whether to show the heatmap colour key. |
| `show_rownames` | `None` | Whether to show item names on the relevant axis. |
| `show_colnames` | `None` | Whether to show item names on the relevant axis. |
| `main` | `None` | Overall title above the matrix. |
| `labels_row` | `None` | Alternative printed labels in source axis order. |
| `labels_col` | `None` | Alternative printed labels in source axis order. |
| `cutree_rows` | `None` | Cut the row or column tree into the requested number of groups. |
| `cutree_cols` | `None` | Cut the row or column tree into the requested number of groups. |
| `display_numbers` | `False` | False, True to print values, or a same-shaped positional or ID-aligned matrix of custom labels. |
| `number_format` | `'%.2f'` | Printf-style numeric format such as %.2f. |
| `number_color` | `'#555555'` | Colour for text in the cells. |
| `fontsize_number` | `None` | Positive font size in points. |
| `max_number_labels` | `10000` | Maximum cell label count. Excess labels raise instead of rendering. |
| `fontsize` | `None` | Positive font size in points. |
| `fontsize_row` | `None` | Positive font size in points. |
| `fontsize_col` | `None` | Positive font size in points. |
| `fontfamily` | `None` | Installed font family name. Text uses that family when available. |
| `angle_col` | `None` | Rotation in degrees using the native convention for the selected side. |
| `legend_breaks` | `None` | Explicit numeric ticks for the colour key. |
| `legend_labels` | `None` | One printed label for each requested legend tick. |
| `border_color` | `None` | Cell outline colour. |
| `treeheight_row` | `None` | Requested row/column dendrogram band size, in points. |
| `treeheight_col` | `None` | Requested row/column dendrogram band size, in points. |
| `annotation_legend` | `None` | Default visibility flag or per-track visibility mapping. |
| `annotation_names_row` | `None` | Show names for the supplied row/column tracks. |
| `annotation_names_col` | `None` | Show names for the supplied row/column tracks. |
| `gaps_row` | `None` | With explicit clustering=False on the relevant axis, split after these sorted interior positions. The standard ordering path keeps the axis in input order. |
| `gaps_col` | `None` | With explicit clustering=False on the relevant axis, split after these sorted interior positions. The standard ordering path keeps the axis in input order. |
| `breaks` | `None` | Strictly increasing finite colour breaks. Match the number of colours for interpolation or supply one more break for bins. |
| `cellwidth` | `None` | Fixed physical dimensions of each cell in points. |
| `cellheight` | `None` | Fixed physical dimensions of each cell in points. |
| `kmeans_k` | `None` | Optional positive K-means cluster count for replacing input rows with their centres. |
| `clustering_callback` | `None` | Callable accepting (linkage, matrix) and returning a complete SciPy-format linkage. |
| `annotation` | `None` | Alias for annotation_col. Supply just one of the two arguments. |
| `drop_levels` | `None` | Whether to drop unused categorical annotation levels before resolving the legend. |
| `fontface` | `None` | Font face such as plain, bold, italic or bold italic. |
| `fontface_row` | `None` | Font face such as plain, bold, italic or bold italic. |
| `fontface_col` | `None` | Font face such as plain, bold, italic or bold italic. |
| `fontfamily_row` | `None` | Optional font family override for this axis's labels. |
| `fontfamily_col` | `None` | Optional font family override for this axis's labels. |
| `filename` | `None` | Destination file path, or None for the operation's in-memory result. |
| `run_draw` | `False` | Whether to render the scene immediately. Setting filename also renders. |
| `kwargs` | `Optional keywords` | Native Heatmap settings. Aliases that conflict with explicit wrapper arguments are rejected. |

Use scale='none' for raw values. Explicit clustering flags select native trees or fixed axis order, and explicit gap positions select fixed splits. Native na_col is accepted through kwargs. Filename exports through the native renderer.

- `kmeans_centers` (Result attribute). With kmeans_k, original-unit group centres supplied to the new heatmap.
- `kmeans_membership` (Result attribute). With kmeans_k, Series mapping original row IDs to centre labels.

### PreparationCache

Bounded in-memory cache of prepared dense numeric heatmaps, keyed by values, IDs and data-affecting options.

```python
ts.PreparationCache(*, max_bytes=1073741824, max_entries=2)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `max_bytes` | `1073741824` | Byte budget for the operation's accounted workspace or payload. |
| `max_entries` | `2` | Maximum number of cached preparations. |

- `last_lookup_seconds` (Instance attribute). Elapsed wall time of the last cache lookup in seconds.
- `max_bytes` (Instance attribute). Byte budget for the operation's accounted workspace or payload.
- `max_entries` (Instance attribute). Maximum number of cached preparations.

#### PreparationCache.clear

Drop retained entries and release the cache's references to their buffers.

```python
PreparationCache.clear(self)
```

#### PreparationCache.prepare

Return a PreparedHeatmap for the matching snapshot, preparing and caching it on a miss.

```python
PreparationCache.prepare(self, matrix, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `kwargs` | `Optional keywords` | Same cache-compatible settings as prepare_heatmap. |

#### PreparationCache.stats

Return cache counters and current accounted payload size.

```python
PreparationCache.stats(self)
```

### prepare

Resolve numeric preparation, order and layout without exporting; return same object.

```python
ts.prepare(obj)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList. |

### prepare_block_summary

Reduce a numeric matrix to fixed contiguous blocks in the supplied order.

```python
ts.prepare_block_summary(matrix, *, block_shape, threshold=None, row_groups=None, column_groups=None, max_blocks=1000000, row_order=None, column_order=None)
```

Reduce a numeric matrix to fixed contiguous blocks in the supplied order.

matrix: Numeric ndarray, DataFrame, scipy sparse matrix, or MatrixSource.
block_shape: Maximum numbers of source rows and columns per block.
threshold: Finite scalar for strict exceedance counts, or None for means.
row_groups: Optional contiguous group labels by position or Series by row ID.
column_groups: Optional contiguous group labels by position or Series by column ID.
max_blocks: Maximum number of output blocks, checked before source reads.
row_order: Complete permutation of zero-based row positions or source row IDs.
column_order: Complete permutation of zero-based column positions or source column IDs.

Omitted orders retain the source order for their respective axes. Use string
IDs for integer-valued axis labels. Positional group labels follow the axis
permutations and Series align by ID. Contiguous groups split bins at their
boundaries in the resulting order. Shorter trailing bins are retained.
Means and counts use finite entries, including sparse implicit zeros.
Source reads preserve float32 arrays or use float64 for other numeric inputs.
All sums accumulate in float64.
Reuse the returned BlockSummary to draw multiple views from one source pass.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Real numeric ndarray, DataFrame, SciPy sparse matrix or MatrixSource. The source order is used on each axis without an explicit order. |
| `block_shape` | `Required` | Two positive integers giving the maximum row and column sizes. Short final blocks and group boundaries are retained. |
| `threshold` | `None` | Finite cutoff. Counts use the strict rule value > threshold. None calculates means and denominators. |
| `row_groups` | `None` | Contiguous groups given by position or as a Series indexed by source row ID. Each block stays inside one group. |
| `column_groups` | `None` | Contiguous groups given by position or as a Series indexed by source column ID. |
| `max_blocks` | `1000000` | Positive cap on the total number of output blocks, checked before source reads. |
| `row_order` | `None` | Complete permutation of zero-based row positions or source IDs, applied before binning. Positional row groups follow the permutation and Series align by ID. |
| `column_order` | `None` | Complete permutation of zero-based column positions or source IDs, applied before binning. Positional column groups follow the permutation and Series align by ID. |

Reduces each source entry once through bounded reads. Missing and infinite values are excluded. Sparse implicit zeros are finite observations. Group boundaries are evaluated after applying the axis orders. Blocks stay fixed when figure size or DPI changes.

### prepare_heatmap

Prepare one private classic numeric snapshot, using unchanged defaults.

```python
ts.prepare_heatmap(matrix, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `kwargs` | `Optional keywords` | Supported Heatmap controls for dense, real numeric DataFrames and arrays. The ordinary Heatmap missing-value rules apply. |

### PreparedHeatmap

Owned numeric snapshot; live views keep it alive independently of a cache.

```python
ts.PreparedHeatmap(prototype, visuals)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `prototype` | `Required` | Prepared native Heatmap serving as the immutable snapshot's template. |
| `visuals` | `Required` | Appearance-only overrides for the prepared view. |

- `report` (Instance attribute). Details of the prepared snapshot and its reuse boundaries.
- `retained_bytes` (Instance attribute). Accounted retained payload size in bytes.

#### PreparedHeatmap.heatmap

Construct a plottable view reusing the prepared matrix and order, with optional appearance overrides such as split_dendrogram.

```python
PreparedHeatmap.heatmap(self, **visual_options)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `visual_options` | `Optional keywords` | Appearance-only overrides for the prepared view. |

### re_size

Return a copied view with changed physical body dimensions and/or DPI; retain callbacks. It changes body size, not the complete page size.

```python
ts.re_size(obj, *, width=None, height=None, unit='mm', dpi=None, heatmap=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `width` | `None` | None keeps body width, otherwise positive finite size in unit. |
| `height` | `None` | None keeps body height, otherwise positive finite size in unit. |
| `unit` | `'mm'` | mm, pt or px. Pixel inputs use the new DPI when dpi is provided. |
| `dpi` | `None` | None preserves source; otherwise positive finite rendering DPI. |
| `heatmap` | `None` | None resizes all matrix children in a list; otherwise one unique child heatmap name. Does not resize independent annotation bands. |

### rename_heatmap

Return a native copy with updated display IDs; values and projection controls are retained.

```python
ts.rename_heatmap(obj, *, name=None, rows=None, columns=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native heatmap. |
| `name` | `None` | None retains name, otherwise replacement. |
| `rows` | `None` | None, complete unique new-ID sequence or complete old-to-new mapping. |
| `columns` | `None` | Same forms for column IDs. |

### rename_heatmap_list

Return a copied list with renamed heatmap components.

```python
ts.rename_heatmap_list(obj, names)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | HeatmapList containing heatmaps. Annotation components raise TypeError; use rename_annotations for their tracks. |
| `names` | `Required` | One unique name per component. Length mismatch or duplicate names raises ValueError. A selected reference remains bound to its component position. |

### rename_sets

Copy a combination matrix with consistently renamed sets.

```python
ts.rename_sets(obj, names)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Native object operated on by this function. |
| `names` | `Required` | Sequence of replacement names or a mapping from old to new identifiers where supported. |

### row_anno_barplot

Create a row-oriented value bar track.

```python
ts.row_anno_barplot(x=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Primary value or item-aligned data for the operation. |
| `kwargs` | `Optional keywords` | anno_barplot options. The helper selects the row axis. |

### row_anno_boxplot

Create a row-oriented track of Tukey boxplots.

```python
ts.row_anno_boxplot(x=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Primary value or item-aligned data for the operation. |
| `kwargs` | `Optional keywords` | anno_boxplot options. The helper selects the row axis. |

### row_dend

Return copied native linkage arrays or None

```python
ts.row_dend(obj, *, name=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | For a single heatmap, return its linkage data when a tree was prepared. HeatmapList: returns one reference result on the shared axis, or a dictionary by unique heatmap name on the independent axis. Queries prepare the composition. |
| `name` | `None` | None returns the default shared result or independent-axis dictionary. A unique heatmap name selects an independent-axis result. On the shared axis the result still uses reference-original input positions/linkage leaf indices; it does not switch reference. |

### row_order

Return copied source row indices in resolved display order.

```python
ts.row_order(obj, *, name=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList; prepares it. |
| `name` | `None` | None for a single heatmap; composition child name can select a native query result. See composition reference for shared-axis semantics. |

### rowAnnotation

Collect named row tracks. The default side is right.

```python
ts.rowAnnotation(df=None, col=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `col` | `None` | Colour specification or the mapping used to encode values and categories. |
| `kwargs` | `Optional keywords` | Track and collection settings accepted by HeatmapAnnotation. |

### select_indices

Resolve unique nonempty positions from a slice, boolean mask or IDs.

```python
ts.select_indices(selector, index)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `selector` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `index` | `Required` | Current ordered item index against which the selector is resolved. |

### set_component_height

Return a heatmap with a supported height constraint for the named component.

```python
ts.set_component_height(obj, name, value, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Native object operated on by this function. |
| `name` | `Required` | Name for the created object, or exact identifier selecting a named input. |
| `value` | `Required` | Value to convert, test or apply in the units described by this operation. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |

### set_component_width

Return a heatmap with a supported width constraint for the named component.

```python
ts.set_component_width(obj, name, value, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Native object operated on by this function. |
| `name` | `Required` | Name for the created object, or exact identifier selecting a named input. |
| `value` | `Required` | Value to convert, test or apply in the units described by this operation. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |

### subset_heatmap

Return a native selected view retaining the projection callback. Heights normalize to its own resolved maximum; source values are selected without creating a common physical scale across panels.

```python
ts.subset_heatmap(obj, rows=None, columns=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native heatmap. |
| `rows` | `None` | None/all, slice, boolean mask, unique zero-based positions or source IDs. Nonempty selection required. |
| `columns` | `None` | Same forms for columns. |

### subset_heatmap_list

Return a copied nonempty composition with retained settings.

```python
ts.subset_heatmap_list(obj, *, heatmaps=None, rows=None, columns=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | HeatmapList. Selection resolves against source IDs rather than final displayed positions. |
| `heatmaps` | `None` | None keeps all; otherwise nonempty zero-based positions, unique names, slice or boolean mask selecting whole components. Duplicate/unknown selections raise an error. |
| `rows` | `None` | Horizontal: shared-row selector, with positions in current reference df. Vertical: independent-row selector, with positions in each retained child df. IDs, zero-based positions, slices or boolean masks. An explicit constructor permutation has already changed df order; prefer IDs in that case. |
| `columns` | `None` | Vertical: shared-column selector (positions in current reference df). Horizontal: independent-column selector (positions in each retained child df). A selector on an annotation incompatible with its orientation is rejected. |

### subset_no

R's explicit non-subsetting identity helper.

```python
ts.subset_no(obj, indices=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Native object operated on by this function. |
| `indices` | `None` | Axis selection or zero-based position. Use the selector forms defined by the object. |

### subset_textbox

Create a TextBox containing the selected segments.

```python
ts.subset_textbox(obj, indices)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Native object operated on by this function. |
| `indices` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |

### width

Return the complete measured page width, not only the matrix body.

```python
ts.width(obj, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | Heatmap or HeatmapList. |
| `unit` | `'mm'` | mm, pt or px. |

## Annotations and axes

### anno_block

Alias for BlockAnnotation.

[See `BlockAnnotation`](#blockannotation).

### anno_customize

Alias for CustomAnnotation.

[See `CustomAnnotation`](#customannotation).

### anno_density

Alias for DensityAnnotation.

[See `DensityAnnotation`](#densityannotation).

### anno_empty

Alias for EmptyAnnotation.

[See `EmptyAnnotation`](#emptyannotation).

### anno_histogram

Alias for HistogramAnnotation.

[See `HistogramAnnotation`](#histogramannotation).

### anno_horizon

Alias for HorizonAnnotation.

[See `HorizonAnnotation`](#horizonannotation).

### anno_image

Alias for ImageAnnotation.

[See `ImageAnnotation`](#imageannotation).

### anno_joyplot

Alias for JoyplotAnnotation.

[See `JoyplotAnnotation`](#joyplotannotation).

### anno_lines

Alias for LinesAnnotation.

[See `LinesAnnotation`](#linesannotation).

### anno_link

Alias for ZoomAnnotation.

[See `ZoomAnnotation`](#zoomannotation).

### anno_mark

Alias for MarkAnnotation.

[See `MarkAnnotation`](#markannotation).

### anno_numeric

Alias for NumericAnnotation.

[See `NumericAnnotation`](#numericannotation).

### anno_points

Alias for PointsAnnotation.

[See `PointsAnnotation`](#pointsannotation).

### anno_summary

Create a summary track from the aligned matrix or its slices.

```python
ts.anno_summary(x=None, *, mode='item', **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `mode` | `'item'` | Mode selector for the chosen summary or combination operation. |
| `kwargs` | `Optional keywords` | SummaryAnnotation or slice-summary controls for the selected mode. |

### anno_text

Alias for TextAnnotation.

[See `TextAnnotation`](#textannotation).

### anno_textbox

One argument retains item text; group + text creates wrapped row boxes.

```python
ts.anno_textbox(x=None, text=None, *, align_to=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `text` | `None` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `align_to` | `None` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `kwargs` | `Optional keywords` | TextBox or grouped text-box settings, depending on whether grouped notes were supplied. |

### anno_zoom

Alias for ZoomAnnotation.

[See `ZoomAnnotation`](#zoomannotation).

### annotation_axis_grob

Build an annotation axis with explicit tick, label and style controls.

```python
ts.annotation_axis_grob(**kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `kwargs` | `Optional keywords` | Keyword controls accepted by AnnotationAxis. |

### annotation_size

Return width_mm and height_mm of the annotation data band.

```python
ts.annotation_size(object, *, dpi=300, length_mm=180)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Annotation collection or supported annotation object. |
| `dpi` | `300` | Positive export/layout resolution used by the annotation adapter. |
| `length_mm` | `180` | Shared item-axis length in millimetres. Reported band thickness excludes annotation names/axes/outer page clearance. |

### AnnotationAxis

Numeric ticks, labels and physical text measurements.

```python
ts.AnnotationAxis(at=None, labels=None, labels_rot=0, gp=None, side='left', facing='outside', direction='normal', scale=None)
```

Numeric ticks, labels and physical text measurements.

``gp`` maps fontsize (points), col and lwd (points). All text/line geometry
is portable to SVG, PNG and PDF. Explicit native values are never rescaled.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `at` | `None` | Mark source IDs or zero-based integer positions; axis tick vector in measurement units. |
| `labels` | `None` | Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions. |
| `labels_rot` | `0` | Finite family-specific label rotation in degrees; axis/mark/block conventions described per section. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `side` | `'left'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `facing` | `'outside'` | Axis tick/label placement: inside or outside. |
| `direction` | `'normal'` | Axis value direction: normal or reverse. |
| `scale` | `None` | Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain. |

- `at` (Instance attribute). Mark source IDs or zero-based integer positions; axis tick vector in measurement units.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `direction` (Instance attribute). Axis value direction: normal or reverse.
- `facing` (Instance attribute). Axis tick/label placement: inside or outside.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `labels` (Instance attribute). Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions.
- `labels_rot` (Instance attribute). Finite family-specific label rotation in degrees; axis/mark/block conventions described per section.
- `linewidth` (Instance attribute). Native canvas-pixel line width; gp lwd can supply the relevant vector of line styles.
- `scale` (Instance attribute). Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### AnnotationAxis.draw_at

Draw along a value axis; start/end are coordinates for min/max.

```python
AnnotationAxis.draw_at(self, f, start, end, position, a=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start` | `Required` | Coordinates along the current axis or rendering geometry. |
| `end` | `Required` | Coordinates along the current axis or rendering geometry. |
| `position` | `Required` | Coordinates along the current axis or rendering geometry. |
| `a` | `None` | Appearance object used to convert physical measurements to canvas pixels. |

#### AnnotationAxis.padding

Measure the extra outward space required for the axis ticks and labels in canvas pixels.

```python
AnnotationAxis.padding(self, a)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `a` | `Required` | Appearance object used to convert physical measurements to canvas pixels. |

#### AnnotationAxis.save

Export this axis as a standalone native graphic.

```python
AnnotationAxis.save(self, path, fmt=None, dpi=300, length_mm=40)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `fmt` | `None` | Optional output format. When omitted, infer it from the output path. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `length_mm` | `40` | Length of the standalone band along the item axis in millimetres. |

### AnnotationPanel

Callback panel in final canvas coordinates; indices are zero-based display positions.

```python
ts.AnnotationPanel(sink: 'object', x: 'float', y: 'float', width: 'float', height: 'float', indices: 'tuple', names: 'tuple', values: 'tuple', direction: 'str', fontsize: 'float', group: 'object' = None, fontfamily: 'str' = 'Arial') -> None
```

Callback panel in final canvas coordinates; indices are zero-based display positions.

``names`` are item identifiers and ``values`` follow the same order. ``rect``
fills the whole panel; ``text`` places a centered escaped label; ``line`` takes
canvas coordinates. ``sink.write`` is available for advanced SVG primitives,
but only primitives supported by the native sinks are portable to all formats.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` (object) | `Required` | Active native drawing sink supplied by the renderer. |
| `x` (float) | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `y` (float) | `Required` | Second coordinate or companion value, interpreted in the operation's geometry. |
| `width` (float) | `Required` | Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported. |
| `height` (float) | `Required` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `indices` (tuple) | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `names` (tuple) | `Required` | Sequence of replacement names or a mapping from old to new identifiers where supported. |
| `values` (tuple) | `Required` | Input values accepted by the operation, keeping the documented item or bin alignment. |
| `direction` (str) | `Required` | Axis value direction: normal or reverse. |
| `fontsize` (float) | `Required` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `group` (object) | `None` | Label of the current group or slice. |
| `fontfamily` (str) | `'Arial'` | Installed font family name. Text uses that family when available. |

- `direction` (Read-only field). Axis value direction: normal or reverse.
- `fontfamily` (Read-only field). Installed font family name. Text uses that family when available.
- `fontsize` (Read-only field). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `group` (Read-only field). Label of the current group or slice.
- `height` (Read-only field). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `indices` (Read-only field). Axis selection or zero-based position. Use the selector forms defined by the object.
- `names` (Read-only field). Sequence of replacement names or a mapping from old to new identifiers where supported.
- `sink` (Read-only field). Active native drawing sink supplied by the renderer.
- `values` (Read-only field). Input values accepted by the operation, keeping the documented item or bin alignment.
- `width` (Read-only field). Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported.
- `x` (Read-only field). Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below.
- `y` (Read-only field). Second coordinate or companion value, interpreted in the operation's geometry.

#### AnnotationPanel.line

Draw a line segment in the local annotation panel.

```python
AnnotationPanel.line(self, x1, y1, x2, y2, color='#222222', width=1)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x1` | `Required` | Start/end coordinates in the current drawing context. |
| `y1` | `Required` | Start/end coordinates in the current drawing context. |
| `x2` | `Required` | Start/end coordinates in the current drawing context. |
| `y2` | `Required` | Start/end coordinates in the current drawing context. |
| `color` | `'#222222'` | Native colour specification. Drawing operations distinguish fill and outline. |
| `width` | `1` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |

#### AnnotationPanel.rect

Draw a rectangle in the local annotation panel.

```python
AnnotationPanel.rect(self, fill='none', stroke='none', stroke_width=1)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `fill` | `'none'` | Native colour specification. Drawing operations distinguish fill and outline. |
| `stroke` | `'none'` | Native colour specification. Drawing operations distinguish fill and outline. |
| `stroke_width` | `1` | Thickness of the outline or line in the units specified by the drawing operation. |

#### AnnotationPanel.text

Draw text in the local annotation panel.

```python
AnnotationPanel.text(self, text, color='#222222')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | Text string or a sequence of text segments accepted by the drawing operation. |
| `color` | `'#222222'` | Native colour specification. Drawing operations distinguish fill and outline. |

### attach_annotation

Return a copy of one ClusterMapPlotter or Heatmap with copied annotation tracks attached to the requested side.

```python
ts.attach_annotation(object, annotation, *, side=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | A single ClusterMapPlotter, such as a Heatmap. |
| `annotation` | `Required` | Tracks with one observation per item. Labelled observations match the source IDs, and positional observations follow source order. |
| `side` | `None` | Left or right for row tracks, top or bottom for column tracks. None uses right for rows and top for columns. |

### BlockAnnotation

Contiguous groups or heatmap slices, with optional native panel callbacks.

```python
ts.BlockAnnotation(groups=None, *, n=None, align_to=None, labels=None, colors=None, panel_fun=None, labels_gp=None, labels_rot=None, labels_offset=0.5, labels_just='center', **kwargs)
```

Contiguous groups or heatmap slices, with optional native panel callbacks.

Existing group-vector behavior is retained. Omitting groups with n creates
one block per displayed slice. align_to uses the ZoomAnnotation identity
mapping but fragmented runs stay separate, never bridging split gaps.
``labels_offset`` is a cross-band fraction and ``labels_just`` uses local
text justification. ``labels_rot`` retains counterclockwise R-style degrees.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `groups` | `None` | Group vector/Series; omitted block groups use displayed slices. Grouped text uses align_to instead. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `align_to` | `None` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `labels` | `None` | Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `panel_fun` | `None` | Callable(AnnotationPanel) appending portable drawing primitives; return value ignored. |
| `labels_gp` | `None` | Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily. |
| `labels_rot` | `None` | Finite family-specific label rotation in degrees; axis/mark/block conventions described per section. |
| `labels_offset` | `0.5` | Block: cross-band fraction. Numeric labels: nonnegative millimetres. |
| `labels_just` | `'center'` | Named or local text justification for block labels. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `colors` (Instance attribute). Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `labels` (Instance attribute). Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions.
- `labels_gp` (Instance attribute). Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily.
- `labels_just` (Instance attribute). Named or local text justification for block labels.
- `labels_offset` (Instance attribute). Block: cross-band fraction. Numeric labels: nonnegative millimetres.
- `labels_rot` (Instance attribute). Finite family-specific label rotation in degrees; axis/mark/block conventions described per section.
- `panel_fun` (Instance attribute). Callable(AnnotationPanel) appending portable drawing primitives; return value ignored.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### BlockAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
BlockAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### BlockAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
BlockAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### BlockAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
BlockAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### BoxplotAnnotation

Boxplot-style annotation.

```python
ts.BoxplotAnnotation(df=None, box_data=None, box_color='#444444', whisker_color='#222222', outlier_color='#cc0000', width_frac=0.5, show_outliers=True, outlier_radius='auto', ylim=None, border=True, border_color=None, border_width=None, border_padding=2, whisker_padding=8, inner_spacing=4, **kwargs)
```

Boxplot-style annotation.

Renders a compact boxplot for each `bounds` block for every column in
`self.df`. For top/bottom the boxplot is drawn vertically within the
annotation height; for left/right it is drawn horizontally.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `box_data` | `None` | Retained implicit BoxplotAnnotation box-data input instead of owning-matrix derivation. |
| `box_color` | `'#444444'` | Default numeric box fill; gp fill can override in the modern sample path. |
| `whisker_color` | `'#222222'` | Default box/whisker stroke colour. |
| `outlier_color` | `'#cc0000'` | Default colour for unstyled outlier points. |
| `width_frac` | `0.5` | Positive box width as a fraction of an item slot, at most 1. |
| `show_outliers` | `True` | Boolean selecting displayed outlier observations; outline is the explicit alias. |
| `outlier_radius` | `'auto'` | Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `border_color` | `None` | Retained band-outline colour; None resolves through native defaults. |
| `border_width` | `None` | Retained native canvas-pixel band-outline width. |
| `border_padding` | `2` | Retained implicit boxplot border clearance in native pixels. |
| `whisker_padding` | `8` | Retained implicit boxplot whisker clearance in native pixels. |
| `inner_spacing` | `4` | Retained implicit boxplot internal spacing in native pixels. |
| `kwargs` | `Optional keywords` | Common annotation controls, including side, height, fontsize and label, subject to subclass validation. |

- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `border_color` (Instance attribute). Retained band-outline colour; None resolves through native defaults.
- `border_padding` (Instance attribute). Retained implicit boxplot border clearance in native pixels.
- `border_width` (Instance attribute). Retained native canvas-pixel band-outline width.
- `box_color` (Instance attribute). Default numeric box fill; gp fill can override in the modern sample path.
- `box_data` (Instance attribute). Retained implicit BoxplotAnnotation box-data input instead of owning-matrix derivation.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `inner_spacing` (Instance attribute). Retained implicit boxplot internal spacing in native pixels.
- `label` (Instance attribute). Resolved track or component label.
- `outlier_color` (Instance attribute). Default colour for unstyled outlier points.
- `outlier_radius` (Instance attribute). Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes.
- `show_outliers` (Instance attribute). Boolean selecting displayed outlier observations; outline is the explicit alias.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `whisker_color` (Instance attribute). Default box/whisker stroke colour.
- `whisker_padding` (Instance attribute). Retained implicit boxplot whisker clearance in native pixels.
- `width_frac` (Instance attribute). Positive box width as a fraction of an item slot, at most 1.
- `ylim` (Instance attribute). Increasing finite two-value range for a value axis; None infers native data limits.

#### BoxplotAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
BoxplotAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### ColorAnnotation

Continuous numeric annotation track with explicit color mappings.

```python
ts.ColorAnnotation(df, color_mappings=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `Required` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `color_mappings` | `None` | ColourAnnotation column-name to continuous ColorMapping inputs. |
| `kwargs` | `Optional keywords` | Common annotation controls, including side, height, fontsize and label, subject to subclass validation. |

Inherited methods and attributes are documented under `SimpleAnnotation`.

`ColorAnnotation.draw` → `SimpleAnnotation.draw`

- `color_mappings` (Instance attribute). ColourAnnotation column-name to continuous ColorMapping inputs.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

### concat_annotations

Combine compatible annotation collections in order, copying the tracks.

```python
ts.concat_annotations(*objects)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `objects` | `Optional sequence` | Compatible objects to combine in the given order. |

### CustomAnnotation

Run ``panel_fun(context)`` once per item, with no hidden viewport state.

```python
ts.CustomAnnotation(x=None, *, panel_fun: 'Callable' = None, graphics=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `panel_fun` (Callable) | `None` | Callable(AnnotationPanel) appending portable drawing primitives; return value ignored. |
| `graphics` | `None` | Category-to-callable drawing mapping; conflicts with panel_fun. Keys must be hashable. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `graphics` (Instance attribute). Category-to-callable drawing mapping; conflicts with panel_fun. Keys must be hashable.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `panel_fun` (Instance attribute). Callable(AnnotationPanel) appending portable drawing primitives; return value ignored.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### CustomAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
CustomAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### CustomAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
CustomAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### CustomAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
CustomAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### default_axis_param

Return a fresh dictionary of annotation axis defaults.

```python
ts.default_axis_param(which='column')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `which` | `'column'` | row or column; orientation must agree with side and attached axis. |

### DensityAnnotation

Gaussian KDE curves per item; ``type='lines'`` or filled ``'violin'``.

```python
ts.DensityAnnotation(x, *, xlim=None, type='lines', bandwidth=None, axis=True, border=True, max_density=None, heatmap_colors=None, joyplot_scale=None, **kwargs)
```

Gaussian KDE curves per item; ``type='lines'`` or filled ``'violin'``.

KDE is evaluated on 64 shared support points; singleton/constant samples use
an explicit Gaussian fallback of 5% of the common range. No random jitter.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `xlim` | `None` | Increasing finite sample/support range; None infers the family sample domain. |
| `type` | `'lines'` | Density encoding: lines, violin or heatmap. |
| `bandwidth` | `None` | Positive KDE factor for varying samples; singleton/constant fallback sigma in data units. None uses the native rule. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `max_density` | `None` | Positive fixed reference maximum for density amplitude; None resolves across supplied items. |
| `heatmap_colors` | `None` | Density-strip palette sequence containing at least two colours. |
| `joyplot_scale` | `None` | Positive density-lines amplitude multiplier; non-line modes only permit omitted/1. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `bandwidth` (Instance attribute). Positive KDE factor for varying samples; singleton/constant fallback sigma in data units. None uses the native rule.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `heatmap_colors` (Instance attribute). Density-strip palette sequence containing at least two colours.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `joyplot_scale` (Instance attribute). Positive density-lines amplitude multiplier; non-line modes only permit omitted/1.
- `label` (Instance attribute). Resolved track or component label.
- `max_density` (Instance attribute). Positive fixed reference maximum for density amplitude; None resolves across supplied items.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `type` (Instance attribute). Density encoding: lines, violin or heatmap.
- `xlim` (Instance attribute). Increasing finite sample/support range; None infers the family sample domain.

#### DensityAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
DensityAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### DensityAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
DensityAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### DensityAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
DensityAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### DistributionBoxplotAnnotation

Tukey boxplots in every orientation; one finite distribution per item.

```python
ts.DistributionBoxplotAnnotation(x=None, *, ylim=None, box_color='#cccccc', whisker_color='#222222', outlier_color='#222222', width_frac=None, show_outliers=None, outlier_radius=1.5, extend=0.05, axis=True, border=True, outline=None, box_width=None, add_points=False, pch=None, size=None, pt_gp=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `box_color` | `'#cccccc'` | Default numeric box fill; gp fill can override in the modern sample path. |
| `whisker_color` | `'#222222'` | Default box/whisker stroke colour. |
| `outlier_color` | `'#222222'` | Default colour for unstyled outlier points. |
| `width_frac` | `None` | Positive box width as a fraction of an item slot, at most 1. |
| `show_outliers` | `None` | Boolean selecting displayed outlier observations; outline is the explicit alias. |
| `outlier_radius` | `1.5` | Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes. |
| `extend` | `0.05` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `outline` | `None` | Boxplot alias for show_outliers, never both; slice summary forwards outlier visibility. |
| `box_width` | `None` | Modern boxplot alias for width_frac; slice-summary box fraction directly. |
| `add_points` | `False` | Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted. |
| `pch` | `None` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `size` | `None` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pt_gp` | `None` | Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `add_points` (Instance attribute). Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted.
- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `box_color` (Instance attribute). Default numeric box fill; gp fill can override in the modern sample path.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `extend` (Instance attribute). Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `outlier_color` (Instance attribute). Default colour for unstyled outlier points.
- `outlier_radius` (Instance attribute). Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes.
- `pt_gp` (Instance attribute). Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract.
- `show_outliers` (Instance attribute). Boolean selecting displayed outlier observations; outline is the explicit alias.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `whisker_color` (Instance attribute). Default box/whisker stroke colour.
- `width_frac` (Instance attribute). Positive box width as a fraction of an item slot, at most 1.
- `ylim` (Instance attribute). Increasing finite two-value range for a value axis; None infers native data limits.

#### DistributionBoxplotAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
DistributionBoxplotAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### DistributionBoxplotAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
DistributionBoxplotAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### DistributionBoxplotAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
DistributionBoxplotAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### draw_annotation

Render a track collection on its own. Return SVG text without a path, or export to the supplied path.

```python
ts.draw_annotation(object, output_path=None, *, items=None, dpi=300, length_mm=180)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `output_path` | `None` | Destination file path, or None for the operation's in-memory result. |
| `items` | `None` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `length_mm` | `180` | Length of the standalone band along the item axis in millimetres. |

### draw_annotation_legend

Return PackedLegends for visible annotation keys, or None; optional path also saves.

```python
ts.draw_annotation_legend(object, output_path=None, *, dpi=300, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Annotation collection/track or one heatmap. A collection uses its native annotation-only adapter. |
| `output_path` | `None` | None or destination path-like. |
| `dpi` | `300` | Positive rendering DPI for adapter/export. Returned pack save/measure methods have their own defaults. |
| `kwargs` | `Optional keywords` | PackedLegends constructor settings. |

### EmptyAnnotation

Reserve a band; explicit zoom equalizes slice panels with native links.

```python
ts.EmptyAnnotation(*args, zoom=False, **kwargs)
```

Reserve a band; explicit zoom equalizes slice panels with native links.

Zoom reserves 35% of the band for correspondence lines, retaining the total
thickness and along-axis gap. Omitted/False uses the original geometry.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `args` | `Optional sequence` | Optional positional input x accepted by the annotation base. |
| `zoom` | `False` | Boolean; empty bands equalise their displayed slice panels and reserve 35 percent for correspondence lines. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `zoom` (Instance attribute). Boolean; empty bands equalise their displayed slice panels and reserve 35 percent for correspondence lines.

#### EmptyAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
EmptyAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### EmptyAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
EmptyAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### EmptyAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
EmptyAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### ExpressionAnnotation

Numeric barplot annotation (Pixel-Perfect Vectorized). Supports dynamic scaling, 4 directions (top, bottom, left, right), and fast vectorized rendering.

```python
ts.ExpressionAnnotation(df=None, plot_color='steelblue', background_color='#f0f0f0', ylim=None, force_zero=False, show_border=True, border_color=None, border_width=None, element_border=None, agg=None, show_values=True, **kwargs)
```

Numeric barplot annotation (Pixel-Perfect Vectorized).
Supports dynamic scaling, 4 directions (top, bottom, left, right),
and fast vectorized rendering.

If `agg` is set ('avg', 'median', 'min', 'max') and `df` is a matrix
(multiple rows), the values are aggregated per column using the given
function before rendering. This allows passing a raw expression matrix
and automatically summarizing it (e.g. average expression per sample).

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `plot_color` | `'steelblue'` | Retained implicit matrix-derived bar colour. |
| `background_color` | `'#f0f0f0'` | Bar background colour/alias; an omitted sentinel preserves the native default. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `force_zero` | `False` | Retained implicit bar range includes zero when enabled. |
| `show_border` | `True` | Retained implicit bar band-border flag. |
| `border_color` | `None` | Retained band-outline colour; None resolves through native defaults. |
| `border_width` | `None` | Retained native canvas-pixel band-outline width. |
| `element_border` | `None` | Boolean simple-cell/retained element outlines. |
| `agg` | `None` | Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path. |
| `show_values` | `True` | Retained value-label flag; explicit add_numbers controls bar labels when supplied. |
| `kwargs` | `Optional keywords` | Common annotation controls, including side, height, fontsize and label, subject to subclass validation. |

- `agg` (Instance attribute). Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path.
- `background_color` (Instance attribute). Bar background colour/alias; an omitted sentinel preserves the native default.
- `border_color` (Instance attribute). Retained band-outline colour; None resolves through native defaults.
- `border_width` (Instance attribute). Retained native canvas-pixel band-outline width.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `element_border` (Instance attribute). Boolean simple-cell/retained element outlines.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `force_zero` (Instance attribute). Retained implicit bar range includes zero when enabled.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `plot_color` (Instance attribute). Retained implicit matrix-derived bar colour.
- `show_border` (Instance attribute). Retained implicit bar band-border flag.
- `show_values` (Instance attribute). Retained value-label flag; explicit add_numbers controls bar labels when supplied.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `ylim` (Instance attribute). Increasing finite two-value range for a value axis; None infers native data limits.

#### ExpressionAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
ExpressionAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### get_annotation

Return an independent copy of one uniquely identified annotation track.

```python
ts.get_annotation(object, name)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `name` | `Required` | Name for the created object, or exact identifier selecting a named input. |

### get_annotation_names

Return the resolved display names of the tracks in order.

```python
ts.get_annotation_names(object)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |

### get_color_mapping_list

Return resolved colour mappings by track and data column. A complex drawing may have no inferable semantic key.

```python
ts.get_color_mapping_list(object)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Annotation collection or supported track. |

### get_legend_param_list

Return copied per-track dictionaries of explicit annotation legend settings, not every resolved default.

```python
ts.get_legend_param_list(object)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Annotation collection or supported track. |

### grid_annotation_axis

Draw an axis onto a portable sink instead of R's implicit viewport.

```python
ts.grid_annotation_axis(sink, *, start, end, position, appearance=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | `Required` | Active native drawing sink supplied by the renderer. |
| `start` | `Required` | Coordinates along the current axis or rendering geometry. |
| `end` | `Required` | Coordinates along the current axis or rendering geometry. |
| `position` | `Required` | Coordinates along the current axis or rendering geometry. |
| `appearance` | `None` | Native Appearance for measuring and drawing the axis. None uses the default appearance. |
| `kwargs` | `Optional keywords` | Additional AnnotationAxis settings such as tick positions, labels and style. |

### GroupedTextboxAnnotation

Row-group text, connected to contiguous displayed runs.

```python
ts.GroupedTextboxAnnotation(align_to, text, *, n=None, which='row', side='right', by='anno_link', background_gp=None, gp=None, max_width=40, word_wrap=False, link_width=5, gap=1, max_groups=500, overflow='warn', height=None, fontsize=None, label=None, **textbox_options)
```

Row-group text, connected to contiguous displayed runs.

``align_to`` is an item group vector/Series, or a mapping from group labels
to zero-based row indices (requires ``n``). Text is a mapping keyed by group;
values may be strings, text vectors or DataFrames with a first text column
and col/fontsize/fontface/fontfamily columns. Disjoint displayed runs each
receive a box; connections never bridge heatmap slice gaps. ``anno_link``
repels boxes within each slice, ``anno_block`` keeps their group centers.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `align_to` | `Required` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `text` | `Required` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `which` | `'row'` | row or column; orientation must agree with side and attached axis. |
| `side` | `'right'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `by` | `'anno_link'` | Grouped note placement: anno_link or anno_block. |
| `background_gp` | `None` | TextBox/background fill/col/lwd dictionary; TextBox lwd is points. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `max_width` | `40` | Positive mm content width for native wrapping; unbreakable words can enlarge a TextBox. |
| `word_wrap` | `False` | Boolean word wrapping within measured TextBox content width. |
| `link_width` | `5` | Nonnegative mm correspondence depth for row link/grouped notes and mark leaders. |
| `gap` | `1` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `max_groups` | `500` | Positive integer budget for grouped boxes/displayed runs. |
| `overflow` | `'warn'` | Grouped textbox crowding policy: warn or error; a box taller than its whole slice always errors. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |
| `textbox_options` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `background_gp` (Instance attribute). TextBox/background fill/col/lwd dictionary; TextBox lwd is points.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `boxes` (Instance attribute). Group-name-to-TextBox mapping used for connected notes.
- `by` (Instance attribute). Grouped note placement: anno_link or anno_block.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gap` (Instance attribute). Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `link_width` (Instance attribute). Nonnegative mm correspondence depth for row link/grouped notes and mark leaders.
- `max_groups` (Instance attribute). Positive integer budget for grouped boxes/displayed runs.
- `overflow` (Instance attribute). Grouped textbox crowding policy: warn or error; a box taller than its whole slice always errors.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `text` (Instance attribute). Stored text or text segments.

#### GroupedTextboxAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
GroupedTextboxAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### GroupedTextboxAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
GroupedTextboxAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### GroupedTextboxAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
GroupedTextboxAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### HistogramAnnotation

Per-item sample histograms: shared bin edges and globally scaled counts.

```python
ts.HistogramAnnotation(x, *, bins=10, n_breaks=None, xlim=None, breaks=None, right=False, include_lowest=True, axis=True, **kwargs)
```

Per-item sample histograms: shared bin edges and globally scaled counts.

Samples lie along band depth; count controls width within each item slot.
``bins``/``n_breaks`` specify an integer number of equal-width bins.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `bins` | `10` | Positive equal-width histogram bin count when explicit boundaries are omitted. |
| `n_breaks` | `None` | Histogram boundary count; creates n_breaks-1 bins and takes precedence over bins. |
| `xlim` | `None` | Increasing finite sample/support range; None infers the family sample domain. |
| `breaks` | `None` | Increasing finite explicit histogram boundary vector, length at least two. |
| `right` | `False` | Boolean histogram closed-side convention; False uses left-closed bins. |
| `include_lowest` | `True` | With right=True, include the first lower edge. With right=False, the final upper edge is always included and this flag has no effect. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `bins` (Instance attribute). Positive equal-width histogram bin count when explicit boundaries are omitted.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `breaks` (Instance attribute). Increasing finite explicit histogram boundary vector, length at least two.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `include_lowest` (Instance attribute). With right=True, include the first lower edge. With right=False, the final upper edge is always included and this flag has no effect.
- `label` (Instance attribute). Resolved track or component label.
- `right` (Instance attribute). Boolean histogram closed-side convention; False uses left-closed bins.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `xlim` (Instance attribute). Increasing finite sample/support range; None infers the family sample domain.

#### HistogramAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
HistogramAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### HistogramAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
HistogramAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### HistogramAnnotation.histogram_data

Compute finite histogram counts and bin edges for each item.

```python
HistogramAnnotation.histogram_data(self, values=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `values` | `None` | Input values accepted by the operation, keeping the documented item or bin alignment. |

#### HistogramAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
HistogramAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### HorizonAnnotation

Native compact folded-amplitude strips, with opt-in R-like controls.

```python
ts.HorizonAnnotation(x, *, bands=None, positive='#b2182b', negative='#2166ac', n_slice=None, slice_size=None, normalize=False, negative_from_top=False, gap=0, gp=None, **kwargs)
```

Native compact folded-amplitude strips, with opt-in R-like controls.

Items are rows and ordered samples occupy subdivisions along each item slot.
Omitted normalization retains the shared amplitude scale and three bands.
Unlike R's interpolated area horizon charts this engine draws sample tiles;
its optional axis remains the native cross-band amplitude axis.
``gap`` is physical mm between item slots; slice_size is amplitude units
after optional per-item normalization. Negative folds can start at the top.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `bands` | `None` | Horizon fold count, integer 1-4096, default 3; conflicts with a different n_slice. |
| `positive` | `'#b2182b'` | Default positive horizon-band colour. |
| `negative` | `'#2166ac'` | Default negative horizon-band colour. |
| `n_slice` | `None` | Horizon alias for bands; positive integer, at most 4096. |
| `slice_size` | `None` | Positive horizon amplitude units per fold, after optional normalisation; fold budget remains enforced. |
| `normalize` | `False` | Boolean; horizon traces divide each item by its own finite absolute maximum. |
| `negative_from_top` | `False` | Boolean; flips the vertical origin of negative horizon folds. |
| `gap` | `0` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `bands` (Instance attribute). Horizon fold count, integer 1-4096, default 3; conflicts with a different n_slice.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gap` (Instance attribute). Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `negative` (Instance attribute). Default negative horizon-band colour.
- `negative_from_top` (Instance attribute). Boolean; flips the vertical origin of negative horizon folds.
- `normalize` (Instance attribute). Boolean; horizon traces divide each item by its own finite absolute maximum.
- `positive` (Instance attribute). Default positive horizon-band colour.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `slice_size` (Instance attribute). Positive horizon amplitude units per fold, after optional normalisation; fold budget remains enforced.

#### HorizonAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
HorizonAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### HorizonAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
HorizonAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### HorizonAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
HorizonAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### ImageAnnotation

Embed local paths or Pillow images as PNG; missing items reserve empty slots.

```python
ts.ImageAnnotation(image, *, space=0, **kwargs)
```

Embed local paths or Pillow images as PNG; missing items reserve empty slots.

Images preserve aspect ratio via explicit fitted geometry; no remote fetch or
image format pass-through is performed. Pillow supported local formats work.
Explicit ``space`` reserves physical mm on every slot edge before fitting;
a four-vector selects top, right, bottom and left margins independently.
the native omitted default remains zero. Infeasible margins raise at draw.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `image` | `Required` | One local path/Pillow image per item; missing entries reserve blank image slots. |
| `space` | `0` | Image margins in mm: scalar or top/right/bottom/left four-vector, nonnegative. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `space` (Instance attribute). Image margins in mm: scalar or top/right/bottom/left four-vector, nonnegative.

#### ImageAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
ImageAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### ImageAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
ImageAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### ImageAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
ImageAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### JoyplotAnnotation

Filled overlapping KDE ridges, clipped at their heatmap slice boundary.

```python
ts.JoyplotAnnotation(x, *, scale=2, transparency=0.6, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `scale` | `2` | Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain. |
| `transparency` | `0.6` | Joyplot transparent fraction in [0,1]; native opacity is 1 minus this value. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

Inherited methods and attributes are documented under `DensityAnnotation`.

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `scale` (Instance attribute). Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `transparency` (Instance attribute). Joyplot transparent fraction in [0,1]; native opacity is 1 minus this value.

#### JoyplotAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
JoyplotAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### JoyplotAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
JoyplotAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### JoyplotAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
JoyplotAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### LinesAnnotation

Series lines; optional local quadratic smoothing, independent marker gp.

```python
ts.LinesAnnotation(x, *, linewidth=1, add_points=None, smooth=False, pt_gp=None, **kwargs)
```

Series lines; optional local quadratic smoothing, independent marker gp.

Smoothing fits 100 points per finite run with a .75 span and tricube
weights. This native direct local fit does not reproduce R loess's
interpolated kd-tree surface. Split gaps and missing runs remain separate.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `linewidth` | `1` | Native canvas-pixel line width; gp lwd can supply the relevant vector of line styles. |
| `add_points` | `None` | Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted. |
| `smooth` | `False` | Boolean selecting the native local quadratic fit; does not imply error bars or a new input dataset. |
| `pt_gp` | `None` | Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

Inherited methods and attributes are documented under `PointsAnnotation`.

- `add_points` (Instance attribute). Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted.
- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `linewidth` (Instance attribute). Native canvas-pixel line width; gp lwd can supply the relevant vector of line styles.
- `pt_gp` (Instance attribute). Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `smooth` (Instance attribute). Boolean selecting the native local quadratic fit; does not imply error bars or a new input dataset.

#### LinesAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
LinesAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### LinesAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
LinesAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### LinesAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
LinesAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### MarkAnnotation

Selected labels with bounded collision alignment and identity-safe styles.

```python
ts.MarkAnnotation(at, labels, *, n=None, avoid_overlap=True, labels_gp=None, lines_gp=None, link_gp=None, labels_rot=None, padding=1, link_width=5, link_height=None, extend=0, **kwargs)
```

Selected labels with bounded collision alignment and identity-safe styles.

Integer ``at`` positions are zero-based and require ``n``. Named positions
bind identifiers. Padding/link sizes/extend use mm; labels_rot follows R's
counterclockwise convention. Existing rot retains SVG canvas degrees.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `at` | `Required` | Mark source IDs or zero-based integer positions; axis tick vector in measurement units. |
| `labels` | `Required` | Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `avoid_overlap` | `True` | Boolean bounded alignment for mark labels; sufficient physical space is still required. |
| `labels_gp` | `None` | Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily. |
| `lines_gp` | `None` | Retained mark leader col/lwd dictionary, used as fallback when link_gp omitted. |
| `link_gp` | `None` | Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels. |
| `labels_rot` | `None` | Finite family-specific label rotation in degrees; axis/mark/block conventions described per section. |
| `padding` | `1` | Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values. |
| `link_width` | `5` | Nonnegative mm correspondence depth for row link/grouped notes and mark leaders. |
| `link_height` | `None` | Nonnegative mm correspondence depth for column links/marks; rows use link_width. |
| `extend` | `0` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

Inherited methods and attributes are documented under `TextAnnotation`.

- `avoid_overlap` (Instance attribute). Boolean bounded alignment for mark labels; sufficient physical space is still required.
- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `extend` (Instance attribute). Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `labels_rot` (Instance attribute). Finite family-specific label rotation in degrees; axis/mark/block conventions described per section.
- `lines_gp` (Instance attribute). Retained mark leader col/lwd dictionary, used as fallback when link_gp omitted.
- `link_gp` (Instance attribute). Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels.
- `link_height` (Instance attribute). Nonnegative mm correspondence depth for column links/marks; rows use link_width.
- `link_width` (Instance attribute). Nonnegative mm correspondence depth for row link/grouped notes and mark leaders.
- `padding` (Instance attribute). Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### MarkAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
MarkAnnotation.axis_padding(self, p)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `p` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### MarkAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
MarkAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### MarkAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
MarkAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### nobs

Return the common observed item count of the annotation collection.

```python
ts.nobs(object)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |

### NumericAnnotation

Per-item numeric bars and labels (also supports columns as a Python extension).

```python
ts.NumericAnnotation(x, *, rg=None, formatter=None, x_convert=None, labels_gp=None, labels_format=None, labels_offset=None, bg_gp=None, bar_width=None, round_corners=None, r=None, align_to=None, **kwargs)
```

Per-item numeric bars and labels (also supports columns as a Python extension).

``rg`` maps to the bar scale; ``formatter`` takes a scalar and returns text.
Explicit x_convert/labels_format receive private vectors of native per-item
means; labels format original values before conversion. align_to chooses
left/right/zero anchoring. labels_offset and r use mm; bar_width is an item
fraction. Omitted controls retain the native zero-baseline centered labels.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `rg` | `None` | Increasing finite bar range in original data units; x_convert also transforms these endpoints. |
| `formatter` | `None` | Callable(scalar) returning display text; conflicts with vector labels_format. |
| `x_convert` | `None` | Callable(private numeric vector) returning same-length finite numeric bar values; labels retain original values. |
| `labels_gp` | `None` | Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily. |
| `labels_format` | `None` | Callable(private numeric vector) returning same-length label sequence; conflicts with formatter. |
| `labels_offset` | `None` | Block: cross-band fraction. Numeric labels: nonnegative millimetres. |
| `bg_gp` | `None` | Numeric-bar background fill/col/lwd dictionary; shape stroke uses the native family unit. |
| `bar_width` | `None` | Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry. |
| `round_corners` | `None` | Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless. |
| `r` | `None` | Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5]. |
| `align_to` | `None` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

Inherited methods and attributes are documented under `PointsAnnotation`.

- `align_to` (Instance attribute). Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract.
- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `bar_width` (Instance attribute). Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry.
- `bg_gp` (Instance attribute). Numeric-bar background fill/col/lwd dictionary; shape stroke uses the native family unit.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `corner_radius` (Instance attribute). Resolved corner-rounding setting for the numeric annotation bar.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `formatter` (Instance attribute). Callable(scalar) returning display text; conflicts with vector labels_format.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `labels_format` (Instance attribute). Callable(private numeric vector) returning same-length label sequence; conflicts with formatter.
- `labels_gp` (Instance attribute). Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily.
- `labels_offset` (Instance attribute). Block: cross-band fraction. Numeric labels: nonnegative millimetres.
- `round_corners` (Instance attribute). Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `x_convert` (Instance attribute). Callable(private numeric vector) returning same-length finite numeric bar values; labels retain original values.

#### NumericAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
NumericAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### NumericAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
NumericAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### NumericAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
NumericAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### PointsAnnotation

Scatter track, with each item's scalar/vector drawn at that item's center.

```python
ts.PointsAnnotation(x, *, ylim=None, radius=None, size=2, pch=16, extend=0.05, axis=True, border=True, background=False, **kwargs)
```

Scatter track, with each item's scalar/vector drawn at that item's center.

``ylim`` clips values to the stated range; missing/nonfinite points are omitted.
Matrix series share a scale and color. Marker radius uses canvas units.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `radius` | `None` | Points: nonnegative canvas-pixel marker radius overriding size. |
| `size` | `2` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pch` | `16` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `extend` | `0.05` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `background` | `False` | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `background` (Instance attribute). Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `extend` (Instance attribute). Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `pch` (Instance attribute). Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries.
- `radius` (Instance attribute). Points: nonnegative canvas-pixel marker radius overriding size.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `size_mm` (Instance attribute). Optional physical marker size in millimetres.
- `ylim` (Instance attribute). Increasing finite two-value range for a value axis; None infers native data limits.

#### PointsAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
PointsAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### PointsAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
PointsAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### PointsAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
PointsAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### rename_annotations

Return a collection with updated track names.

```python
ts.rename_annotations(object, names)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `names` | `Required` | Sequence of replacement names or a mapping from old to new identifiers where supported. |

### resize_annotation

Return an annotation with the requested physical track thicknesses.

```python
ts.resize_annotation(object, *, size)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Annotation collection or supported annotation object. |
| `size` | `Required` | Positive finite total thickness in millimetres; divided equally across all bands, not proportionally across previously unequal bands. |

### row_anno_density

Row counterpart of :func:`anno_density`; default side is left.

```python
ts.row_anno_density(x, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `kwargs` | `Optional keywords` | DensityAnnotation options with the row axis selected. |

### row_anno_histogram

Row counterpart of :func:`anno_histogram`; default side is left.

```python
ts.row_anno_histogram(x, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `kwargs` | `Optional keywords` | HistogramAnnotation options with the row axis selected. |

### row_anno_points

Row counterpart of :func:`anno_points`; default side is left.

```python
ts.row_anno_points(x, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `kwargs` | `Optional keywords` | PointsAnnotation options with the row axis selected. |

### row_anno_text

Row counterpart of :func:`anno_text`; default side is left.

```python
ts.row_anno_text(x, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `kwargs` | `Optional keywords` | TextAnnotation options with the row axis selected. |

### SimpleAnnotation

Simple color-coded categorical annotation.

```python
ts.SimpleAnnotation(df=None, colors=None, cmap='auto', **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `cmap` | `'auto'` | Native named/list categorical palette fallback for unmapped levels. |
| `kwargs` | `Optional keywords` | Common annotation controls, including side, height, fontsize and label, subject to subclass validation. |

- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `cmap` (Instance attribute). Native named/list categorical palette fallback for unmapped levels.
- `colors` (Instance attribute). Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `element_border` (Instance attribute). Boolean simple-cell/retained element outlines.
- `element_border_color` (Instance attribute). Simple-cell outline colour; None follows the heatmap element style.
- `element_border_width` (Instance attribute). Simple-cell outline width in canvas pixels for this retained direct option.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### SimpleAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
SimpleAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### StackedBarAnnotation

Display one or more numeric series per item as stacked or side-by-side bars.

```python
ts.StackedBarAnnotation(x, *, colors=None, beside=False, bar_width=0.6, ylim=None, baseline=0, border=True, show_values=False, show_legend=False, background_color=NATIVE_DEFAULT, axis=True, axis_param=None, which=None, gp=None, item_colors=None, numbers_format=None, add_numbers=None, attach=None, extend=None, numbers_gp=None, numbers_rot=None, numbers_offset=None, background=NATIVE_DEFAULT, width=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `beside` | `False` | Boolean: matrix bar components adjacent instead of stacked. |
| `bar_width` | `0.6` | Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `baseline` | `0` | Bars: finite scalar, min or max. Multicomponent stacked bars require zero baseline. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `show_values` | `False` | Retained value-label flag; explicit add_numbers controls bar labels when supplied. |
| `show_legend` | `False` | Boolean or collection-specific per-track sequence/name mapping; explicit bar legends default off. |
| `background_color` | `NATIVE_DEFAULT` | Bar background colour/alias; an omitted sentinel preserves the native default. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `axis_param` | `None` | Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides. |
| `which` | `None` | row or column; orientation must agree with side and attached axis. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `item_colors` | `None` | Source-ID-bound colours for single-series bars; rejected for several component columns. |
| `numbers_format` | `None` | Bar scalar callable(value) or Python format specification string. |
| `add_numbers` | `None` | Optional explicit boolean selecting bar value labels. |
| `attach` | `None` | Boolean selecting attached beside-bar geometry; retained native default when omitted. |
| `extend` | `None` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `numbers_gp` | `None` | Bar number col/fontsize(pt)/fontface/fontfamily dictionary. |
| `numbers_rot` | `None` | Finite bar-number rotation in degrees. |
| `numbers_offset` | `None` | Explicit nonnegative mm offset from the endpoint; omitted styled labels fit within the band. Explicit zero preserves endpoint centring. |
| `background` | `NATIVE_DEFAULT` | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |
| `width` | `None` | Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported. |
| `kwargs` | `Optional keywords` | Common annotation controls, including side, height, fontsize and label, subject to subclass validation. |

- `attach` (Instance attribute). Boolean selecting attached beside-bar geometry; retained native default when omitted.
- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `background_color` (Instance attribute). Bar background colour/alias; an omitted sentinel preserves the native default.
- `bar_width` (Instance attribute). Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry.
- `baseline` (Instance attribute). Bars: finite scalar, min or max. Multicomponent stacked bars require zero baseline.
- `beside` (Instance attribute). Boolean: matrix bar components adjacent instead of stacked.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `colors` (Instance attribute). Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `extend` (Instance attribute). Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `item_colors` (Instance attribute). Source-ID-bound colours for single-series bars; rejected for several component columns.
- `label` (Instance attribute). Resolved track or component label.
- `legend_colors` (Instance attribute). Named series colours used by the bar legend.
- `numbers_format` (Instance attribute). Bar scalar callable(value) or Python format specification string.
- `numbers_gp` (Instance attribute). Bar number col/fontsize(pt)/fontface/fontfamily dictionary.
- `numbers_offset` (Instance attribute). Explicit nonnegative mm offset from the endpoint; omitted styled labels fit within the band. Explicit zero preserves endpoint centring.
- `numbers_rot` (Instance attribute). Finite bar-number rotation in degrees.
- `show_values` (Instance attribute). Retained value-label flag; explicit add_numbers controls bar labels when supplied.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `ylim` (Instance attribute). Increasing finite two-value range for a value axis; None infers native data limits.

#### StackedBarAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
StackedBarAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### StackedBarAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
StackedBarAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### subset_annotation

Return copied tracks restricted to the selected items and tracks.

```python
ts.subset_annotation(object, items=None, tracks=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `items` | `None` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `tracks` | `None` | Axis selection or zero-based position. Use the selector forms defined by the object. |

### SummaryAnnotation

Mean/median/min/max/sum bars from explicit item samples or finalized heatmap.

```python
ts.SummaryAnnotation(x=None, *, agg='mean', show_labels=False, **kwargs)
```

Mean/median/min/max/sum bars from explicit item samples or finalized heatmap.

This is a numeric item summary, not R's categorical within-slice proportions
or its within-slice boxplot summary. Those semantics remain unsupported.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `agg` | `'mean'` | Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path. |
| `show_labels` | `False` | Boolean controlling numeric text on an item-summary track. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

Inherited methods and attributes are documented under `NumericAnnotation`, `PointsAnnotation`.

- `agg` (Instance attribute). Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path.
- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `show_labels` (Instance attribute). Boolean controlling numeric text on an item-summary track.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### SummaryAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
SummaryAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### SummaryAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
SummaryAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### SummaryAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
SummaryAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### TextAnnotation

One escaped label per item, retaining centered native defaults.

```python
ts.TextAnnotation(x, *, rot=0, just=None, offset=None, location=None, **kwargs)
```

One escaped label per item, retaining centered native defaults.

``location`` is a cross-band fraction: left-to-right for row annotations,
bottom-to-top for column annotations. ``offset`` is its deprecated alias;
explicit location wins. ``just`` is a grid-style name or local x/y fraction
pair. Existing ``rot`` remains clockwise canvas degrees, not R grid degrees.
Locations can extend outside a band; its automatic thickness is unchanged.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |
| `just` | `None` | Named text justification (left/right/top/bottom/centre/center) or two-number local pair. |
| `offset` | `None` | Older anno_text location alias; explicit location wins. |
| `location` | `None` | Finite cross-band fraction, row left-to-right / column bottom-to-top; caller reserves overflow space. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `just` (Instance attribute). Named text justification (left/right/top/bottom/centre/center) or two-number local pair.
- `label` (Instance attribute). Resolved track or component label.
- `location` (Instance attribute). Finite cross-band fraction, row left-to-right / column bottom-to-top; caller reserves overflow space.
- `rot` (Instance attribute). Finite clockwise native text rotation in degrees.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### TextAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
TextAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### TextAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
TextAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### TextAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
TextAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### TextboxAnnotation

Explicit newline-separated text; no automatic word wrapping/reflow.

```python
ts.TextboxAnnotation(x, *, rot=0, just=None, offset=None, location=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |
| `just` | `None` | Named text justification (left/right/top/bottom/centre/center) or two-number local pair. |
| `offset` | `None` | Older anno_text location alias; explicit location wins. |
| `location` | `None` | Finite cross-band fraction, row left-to-right / column bottom-to-top; caller reserves overflow space. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

Inherited methods and attributes are documented under `TextAnnotation`.

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `label` (Instance attribute). Resolved track or component label.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.

#### TextboxAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
TextboxAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### TextboxAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
TextboxAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### TextboxAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
TextboxAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

### ZoomAnnotation

Connect selected items to disjoint group panels and run a panel callback.

```python
ts.ZoomAnnotation(align_to, *, n=None, panel_fun=None, size=None, gap=None, link_width=None, link_gp=None, link_height=None, extend=None, internal_line=None, **kwargs)
```

Connect selected items to disjoint group panels and run a panel callback.

``align_to`` maps group names to zero-based indices (requires ``n``), or to
item identifiers. Groups may be noncontiguous, but cannot overlap. Each panel
gets equal along-axis space; automatic label/panel collision solving, external
panel placement and R viewport units are not supported. ``anno_link`` is an
alias for this mapping, matching R's shared implementation family.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `align_to` | `Required` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `panel_fun` | `None` | Callable(AnnotationPanel) appending portable drawing primitives; return value ignored. |
| `size` | `None` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `gap` | `None` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `link_width` | `None` | Nonnegative mm correspondence depth for row link/grouped notes and mark leaders. |
| `link_gp` | `None` | Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels. |
| `link_height` | `None` | Nonnegative mm correspondence depth for column links/marks; rows use link_width. |
| `extend` | `None` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `internal_line` | `None` | Optional boolean selecting correspondence lines inside linked panels. |
| `kwargs` | `Optional keywords` | Common track controls, including side, which, thickness, label, gp, border and axis options. |

- `axis` (Instance attribute). Boolean; draw the family numeric value axis where it has meaningful geometry.
- `axis_param` (Instance attribute). Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `color` (Instance attribute). Base drawing colour used when a relevant gp col/fill is not supplied.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `height` (Instance attribute). Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.
- `internal_line` (Instance attribute). Optional boolean selecting correspondence lines inside linked panels.
- `label` (Instance attribute). Resolved track or component label.
- `link_gp` (Instance attribute). Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels.
- `link_height` (Instance attribute). Nonnegative mm correspondence depth for column links/marks; rows use link_width.
- `link_width` (Instance attribute). Nonnegative mm correspondence depth for row link/grouped notes and mark leaders.
- `panel_fun` (Instance attribute). Callable(AnnotationPanel) appending portable drawing primitives; return value ignored.
- `panel_gap` (Instance attribute). Spacing between linked zoom panels.
- `panel_size` (Instance attribute). Requested size of the linked zoom panel.
- `side` (Instance attribute). top/bottom for column observations; left/right for row observations; omitted follows orientation.
- `zoom_extend` (Instance attribute). Resolved extra leading/trailing zoom extent.

#### ZoomAnnotation.axis_padding

Measure the additional space needed outside the band for its axis or labels in canvas pixels.

```python
ZoomAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### ZoomAnnotation.draw

Draw the annotation using resolved band coordinates, slice boundaries and direction. This is a low-level renderer hook.

```python
ZoomAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Active native drawing sink supplied by the renderer. |
| `start_x` | `Required` | Top-left origin of the band in canvas pixels. |
| `start_y` | `Required` | Top-left origin of the band in canvas pixels. |
| `pixel_size` | `Required` | Pitch in pixels for one matrix cell along the annotation's item axis. |
| `bounds` | `Required` | Resolved slice boundaries used to position the aligned items. |
| `gap_pixels` | `Required` | Clearance between adjacent displayed slices in pixels. |
| `direction` | `Required` | Drawing direction along the band: up, down, left or right. |
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

#### ZoomAnnotation.resolved_fontsize

Resolve the annotation font size against the supplied renderer.

```python
ZoomAnnotation.resolved_fontsize(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Native plotter that resolves units, layout and track appearance. |

## Colour and legends

### annotation_legend_size

Return width_<unit>/height_<unit> dictionary enclosing annotation keys; zeros when none.

```python
ts.annotation_legend_size(object, *, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | One Heatmap/ClusterMapPlotter, with attached annotation keys; prepares layout. |
| `unit` | `'mm'` | mm, pt or px, using the heatmap DPI. |

### Appearance

Native rendering dimensions and font context, with conversions from physical units to canvas pixels.

```python
ts.Appearance(dpi: float = 300, body_width_mm: float = 180, font_family: str = 'DejaVu Sans') -> None
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` (float) | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `body_width_mm` (float) | `180` | Physical heatmap body width in millimetres. |
| `font_family` (str) | `'DejaVu Sans'` | Installed font family name. Text uses that family when available. |

- `body_width_mm` (Read-only field). Physical heatmap body width in millimetres.
- `dpi` (Read-only field). None resolves to 300 in the native profile; positive pixels per inch
- `font_family` (Read-only field). common font family string

#### Appearance.mm

Convert millimetres to pixels at this appearance's DPI.

```python
Appearance.mm(self, value)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `value` | `Required` | Length in millimetres. |

#### Appearance.pt

Convert points (1/72 inch) to pixels at this appearance's DPI.

```python
Appearance.pt(self, value)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `value` | `Required` | Length in points (1/72 inch). |

### color_mapping_legend

Return a Legend using the exact mapping colours. Categorical mappings always produce discrete keys.

```python
ts.color_mapping_legend(object, at=None, labels=None, title=None, show_na=False, na_label='NA', color_bar='continuous', **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | ColorMapping returned by ColorMapping/colorRamp2. |
| `at` | `None` | None uses mapping levels or rounded numeric ticks. Explicit values select/reorder levels; numeric values must be finite and inside the mapping domain. |
| `labels` | `None` | None derives labels; otherwise one printed label per selected value. |
| `title` | `None` | None uses mapping.name; string overrides it. |
| `show_na` | `False` | True appends a key in mapping.na_color. False omits it. |
| `na_label` | `'NA'` | Printed missing-value label. |
| `color_bar` | `'continuous'` | continuous or discrete for a numeric mapping. discrete samples colours at selected values without binning data. |
| `kwargs` | `Optional keywords` | Legend settings except colours supplied by the mapping. label_format also formats implicit numeric swatch labels. |

### ColorMapping

Create a continuous/categorical mapping, or copy a mapping with col_fun.

```python
ts.ColorMapping(breaks=None, colors=None, space='LAB', na_col=None, *, levels=None, name='', col_fun=None, full_col=None)
```

Piecewise colorRamp2-like mapping with LAB or RGB interpolation.

Values outside breaks saturate. Missing values receive na_col. Breaks are
explicit; this object never normalizes data or infers quantile limits.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `breaks` | `None` | Continuous numeric anchor values; omitted for a categorical mapping or col_fun copy. |
| `colors` | `None` | Continuous colour sequence or insertion-ordered category-to-colour mapping. |
| `space` | `'LAB'` | LAB, RGB or sRGB for continuous interpolation. |
| `na_col` | `None` | None gives grey for a continuous mapping, white for a categorical mapping. A col_fun wrapper also uses white when omitted; pass it explicitly to retain another missing colour. |
| `levels` | `None` | Optional explicit nonempty unique categorical level order with matching colours. |
| `name` | `''` | Retained mapping name; factory legends use it as their default title. |
| `col_fun` | `None` | Existing ColorMapping to copy; conflicts with breaks/colors/levels/full_col. |
| `full_col` | `None` | Categorical full mapping including visible levels; supports mapping known levels outside the visible legend subset. |

- `breaks` (Instance attribute). Continuous numeric anchor values; omitted for a categorical mapping or col_fun copy.
- `colors` (Instance attribute). Continuous colour sequence or insertion-ordered category-to-colour mapping.
- `is_categorical` (Instance attribute). True for discrete level mapping.
- `levels` (Instance attribute). Optional explicit nonempty unique categorical level order with matching colours.
- `na_color` (Instance attribute). Resolved missing-value RGB colour.
- `name` (Instance attribute). Retained mapping name; factory legends use it as their default title.
- `space` (Instance attribute). LAB, RGB or sRGB for continuous interpolation.

#### ColorMapping.__call__

Return RGB colours with input shape plus a final length-3 colour axis. Unknown categorical levels raise ValueError; continuous values outside anchors saturate.

```python
ColorMapping.__call__(self, values, *, bytes=False)
```

Call self as a function.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `values` | `Required` | Numeric array-like for continuous mapping; source level values or missing values for categorical mapping. |
| `bytes` | `False` | False returns floating RGB in [0,1]; True returns uint8 RGB in [0,255]. |

#### ColorMapping.lut

Sample a continuous colour lookup table for rendering, including the reserved missing-value entry.

```python
ColorMapping.lut(self, n=256, bgr=True)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `n` | `256` | Lookup-table size, including the missing-value entry. |
| `bgr` | `True` | True returns BGR channel order for native raster work. |

### colorRamp2

Return native continuous ColorMapping. Colour anchors and displayed legend ticks are separate controls.

```python
ts.colorRamp2(breaks, colors, space='LAB', na_col='grey')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `breaks` | `Required` | Finite strictly increasing numeric anchor sequence, matching colors. |
| `colors` | `Required` | Native RGB colour sequence matching breaks. |
| `space` | `'LAB'` | LAB by default; RGB or sRGB also supported by native interpolation. |
| `na_col` | `'grey'` | Native missing-value colour; defaultgrey. Heatmap3D itself requires finite input. |

### draw_heatmap_legend

Return PackedLegends for a single heatmap’s matrix-side keys, or None. Optional path also saves the pack.

```python
ts.draw_heatmap_legend(object, output_path=None, *, dpi=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | One heatmap; select a uniquely named child from HeatmapList first. |
| `output_path` | `None` | None or destination path-like. |
| `dpi` | `None` | None uses source heatmap DPI for a saved file; otherwise positive rendering DPI. |
| `kwargs` | `Optional keywords` | PackedLegends constructor settings for the returned pack. |

### heatmap_legend_size

Return width_<unit>/height_<unit> dictionary enclosing matrix-side keys; zeros when none.

```python
ts.heatmap_legend_size(object, *, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | One Heatmap/ClusterMapPlotter; prepares layout. Select a child before calling on a composition. |
| `unit` | `'mm'` | mm, pt or px, using the heatmap DPI. |

### heatmap_palettes

Return the built-in numeric heatmap palettes and their five hex colors.

```python
ts.heatmap_palettes() -> dict[str, tuple[str, ...]]
```

Return the built-in numeric heatmap palettes and their five hex colors.

Colors run from the low to the high end of the display range. Pass a
name to ``Heatmap(..., col=name)`` and append ``_r`` to reverse its scale.
The result is a copy, so changes to it do not affect TileSig defaults.

| Name | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| `verdigris` | `#174F59` | `#78AFB2` | `#F5F2EA` | `#D59B76` | `#9F4524` |
| `moorland` | `#623870` | `#AB87B7` | `#F4F1E8` | `#B5BA78` | `#566426` |
| `sundial` | `#3D4285` | `#8F96CC` | `#F5F2ED` | `#DDB269` | `#976010` |
| `fjord` | `#394150` | `#959DAA` | `#F2F2EE` | `#77C0B7` | `#00776E` |
| `cyclamen` | `#1C5846` | `#82B39E` | `#F4F1ED` | `#CB91B4` | `#862E64` |
| `highland` | `#576541` | `#A6B394` | `#F2F1E7` | `#8BA9DA` | `#28549C` |
| `anemone` | `#512D65` | `#9C80B4` | `#F7F0ED` | `#E9A095` | `#AE4A51` |
| `abalone` | `#116775` | `#7DC0C2` | `#F1F3EF` | `#B59BCD` | `#674382` |
| `shale` | `#795848` | `#BA9B88` | `#F3F1EA` | `#9AABBC` | `#3E5770` |
| `afterglow` | `#9BE8D8` | `#427E76` | `#252830` | `#955D60` | `#FFBA91` |
| `sirocco` | `#194B69` | `#799FB3` | `#ECD394` | `#C5785C` | `#8C3450` |
| `orchard` | `#54305D` | `#986B9E` | `#E7B098` | `#7F9F83` | `#286443` |
| `wisteria` | `#29496A` | `#748BB7` | `#CEBDE6` | `#C2886A` | `#8B4B22` |
| `juniper` | `#65304D` | `#A16F8E` | `#BDCCA2` | `#7295AE` | `#2B4F74` |
| `cameo` | `#743D31` | `#B17963` | `#E4AFC8` | `#8188BC` | `#363F7F` |
| `horizon` | `#3D4551` | `#738797` | `#ADD0E7` | `#AC8054` | `#735036` |
| `celadon` | `#0D4965` | `#608DA5` | `#9AD0B8` | `#B2809F` | `#722F60` |
| `nocturne` | `#F3CE79` | `#9A7541` | `#202C48` | `#497CA5` | `#9FE5ED` |
| `amethyst` | `#A2DEE2` | `#44747B` | `#361F45` | `#A35978` | `#F9B9C6` |
| `briar` | `#C9BBF3` | `#746EAC` | `#2B4029` | `#A5794A` | `#F7D7A8` |
| `garnet` | `#31336D` | `#62829E` | `#F1F1F1` | `#79141F` | `#D60A0D` |
| `kingfisher` | `#29317F` | `#334EBF` | `#6EA2E0` | `#B78B75` | `#FFAD00` |

### Legend

Create a standalone continuous bar or discrete key. Returns a Legend; some geometry errors are detected when measuring/drawing.

```python
ts.Legend(at=None, labels=None, col_fun=None, colors=None, title='', direction='vertical', ncol=1, nrow=None, by_row=False, legend_width=None, legend_height=None, labels_gp=None, title_gp=None, legend_gp=None, type='grid', graphics=None, grid_width=4, grid_height=4, gap=None, title_gap=2, border=None, labels_rot=0, title_position='topleft', tick_length=None, row_gap=0, column_gap=None, pch=16, size=2, background='#EEEEEE', break_dist=None, name=None, na_col=None, na_label='NA', tick_color='#e6e6e6ff', tick_width=None, label_format=None, tick_thickness=None, tick_positions=None, discrete_palette=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `at` | `None` | Continuous: finite numeric tick values within the mapping domain; strictly decreasing values reverse the bar. Discrete: source labels when labels is omitted. Nonuniform increasing values retain numeric spacing unless break_dist is supplied. |
| `labels` | `None` | Sequence of printed plain Unicode strings/numbers. Continuous length must match resolved ticks. Explicit labels take precedence over label_format. Newlines create multiple lines; no HTML, Markdown or expression parsing. |
| `col_fun` | `None` | Continuous ColorMapping, usually from colorRamp2. None creates a discrete legend. Categorical mappings use color_mapping_legend instead. |
| `colors` | `None` | Discrete key colours in labels order. A colour string repeats. Omitted: legend_gp fill/col, then the selected discrete palette. A continuous mapping supplies its own colours. |
| `title` | `''` | Plain Unicode title, including optional newlines; None or empty disables. |
| `direction` | `'vertical'` | vertical or horizontal for a continuous bar. A categorical grid is arranged by ncol/nrow/by_row, independently of this property. |
| `ncol` | `1` | Positive integer number of discrete grid columns, unless nrow is supplied. |
| `nrow` | `None` | None or positive integer discrete row count; when supplied this takes precedence over ncol. |
| `by_row` | `False` | False fills down columns; True fills across rows. |
| `legend_width` | `None` | Positive finite mm length of a horizontal continuous bar. None computes a readable length from labels. Ignored for vertical/discrete keys. |
| `legend_height` | `None` | Positive finite mm minimum length of a vertical continuous bar. Labels may require a larger height. Ignored for horizontal/discrete keys. |
| `labels_gp` | `None` | Dictionary: fontsize in pt, col, fontface and fontfamily. Scalars or recycled sequences style complete labels. Supported faces include plain, bold, italic and bold.italic. A scene must use one resolved font family. |
| `title_gp` | `None` | Same text keys; the title uses the first value. Default bold 10 pt, black. No box_fill or inline rich-text styles. |
| `legend_gp` | `None` | Discrete fill, col and lwd; scalar or recycled sequences. lwd is in pt. No lty argument; custom graphics can draw segmented lines. |
| `type` | `'grid'` | grid, points, lines or boxplot. Applies to discrete keys; boxplot is a schematic glyph, not a computed distribution. |
| `graphics` | `None` | None, a callable(ctx), or an ordered list/tuple of one callable per discrete label. DrawingContext coordinates are normalized within the measured key box; keep marks inside. Custom drawing overrides the ordinary glyph. |
| `grid_width` | `4` | Positive finite mm: discrete key width or vertical continuous bar width. |
| `grid_height` | `4` | Positive finite mm: discrete minimum key height or horizontal bar height. Multiline discrete grid labels can expand row/swatches. |
| `gap` | `None` | None uses 1 mm key-to-label clearance. Explicit finite nonnegative mm. Also supplies the default column_gap when specified. |
| `title_gap` | `2` | Finite nonnegative mm between title and body. |
| `border` | `None` | None: light-grey discrete grid outline, no continuous outline. False disables; True uses black; a colour string selects the outline. Tick colour is independent. An explicit legend_gp col can still outline a discrete glyph. |
| `labels_rot` | `0` | Finite counterclockwise rotation in degrees; complete label geometry is measured. |
| `title_position` | `'topleft'` | topleft, topcenter, lefttop, leftcenter, lefttop-rot or leftcenter-rot. The rotated variants place a vertical title beside the key. Native geometry accepts these names in either bar direction. |
| `tick_length` | `None` | None uses bands spanning the complete bar cross-section. Explicit finite nonnegative mm selects the legacy pair of inward end ticks; capped at half the cross-section. |
| `row_gap` | `0` | Finite nonnegative mm between rows of a categorical key grid. |
| `column_gap` | `None` | Finite nonnegative mm between categorical grid columns. None uses 2 mm for a default discrete grid, otherwise gap. |
| `pch` | `16` | Point shape scalar or recycled sequence. Native named/numbered symbols such as 15/square, 16/circle, 17/triangle and 21 are supported by the marker interface. |
| `size` | `2` | Positive finite mm point diameter; symbol footprint and stroke are measured. |
| `background` | `'#EEEEEE'` | Colour of the key background for ordinary points/lines. Set white for a white field. Does not supply the point/line colour. |
| `break_dist` | `None` | None retains numeric spacing. Positive finite scalar makes explicit intervals equally long; positive vector has len(at)-1 entries. Requires monotonic at covering both domain endpoints. Distances follow supplied tick order; changes legend geometry without changing the mapping. |
| `name` | `None` | Optional retained metadata; title controls the visible heading. Does not select a heatmap component. |
| `na_col` | `None` | None omits a continuous missing-value swatch; a colour adds it. Prefer color_mapping_legend(show_na=True) to reuse the mapping missing colour. For categorical legends add an explicit category or use the mapping factory. |
| `na_label` | `'NA'` | Plain text for the optional continuous missing-value swatch. |
| `tick_color` | `'#e6e6e6ff'` | Tick-band colour, independently of border and label colours. |
| `tick_width` | `None` | None or finite nonnegative band thickness in pt. Mutually exclusive with tick_thickness; painted marks remain inside the bar. |
| `label_format` | `None` | None selects honest automatic numeric precision. Otherwise a Python numeric format specifier, such as .2f or .1e, without braces. Explicit labels win. |
| `tick_thickness` | `None` | None uses six gradient steps; otherwise finite nonnegative thickness up to 246 steps out of the native 256-step bar. Mutually exclusive with tick_width. |
| `tick_positions` | `None` | None or 1–5 distinct numeric fractions in [0,1], each with at most three decimals. Continuous only; conflicts with at/break_dist. Labels derive from the unchanged full colour domain. |
| `discrete_palette` | `None` | Optional native palette name, e.g. Set1, Set2 or tab10, when discrete colours are omitted. Explicit colors/legend_gp colours win. |
| `kwargs` | `Optional keywords` | No additional Legend options; unknown names raise TypeError. |

- `at` (Instance attribute). Continuous: finite numeric tick values within the mapping domain; strictly decreasing values reverse the bar. Discrete: source labels when labels is omitted. Nonuniform increasing values retain numeric spacing unless break_dist is supplied.
- `background` (Instance attribute). Colour of the key background for ordinary points/lines. Set white for a white field. Does not supply the point/line colour.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `break_dist` (Instance attribute). None retains numeric spacing. Positive finite scalar makes explicit intervals equally long; positive vector has len(at)-1 entries. Requires monotonic at covering both domain endpoints. Distances follow supplied tick order; changes legend geometry without changing the mapping.
- `by_row` (Instance attribute). False fills down columns; True fills across rows.
- `col_fun` (Instance attribute). Continuous ColorMapping, usually from colorRamp2. None creates a discrete legend. Categorical mappings use color_mapping_legend instead.
- `colors` (Instance attribute). Discrete key colours in labels order. A colour string repeats. Omitted: legend_gp fill/col, then the selected discrete palette. A continuous mapping supplies its own colours.
- `column_gap` (Instance attribute). Finite nonnegative mm between categorical grid columns. None uses 2 mm for a default discrete grid, otherwise gap.
- `direction` (Instance attribute). vertical or horizontal for a continuous bar. A categorical grid is arranged by ncol/nrow/by_row, independently of this property.
- `graphics` (Instance attribute). None, a callable(ctx), or an ordered list/tuple of one callable per discrete label. DrawingContext coordinates are normalized within the measured key box; keep marks inside. Custom drawing overrides the ordinary glyph.
- `label_format` (Instance attribute). None selects honest automatic numeric precision. Otherwise a Python numeric format specifier, such as .2f or .1e, without braces. Explicit labels win.
- `label_size` (Instance attribute). Resolved text size used for layout.
- `labels` (Instance attribute). Sequence of printed plain Unicode strings/numbers. Continuous length must match resolved ticks. Explicit labels take precedence over label_format. Newlines create multiple lines; no HTML, Markdown or expression parsing.
- `labels_gp` (Instance attribute). Dictionary: fontsize in pt, col, fontface and fontfamily. Scalars or recycled sequences style complete labels. Supported faces include plain, bold, italic and bold.italic. A scene must use one resolved font family.
- `labels_rot` (Instance attribute). Finite counterclockwise rotation in degrees; complete label geometry is measured.
- `legend_gp` (Instance attribute). Discrete fill, col and lwd; scalar or recycled sequences. lwd is in pt. No lty argument; custom graphics can draw segmented lines.
- `na_col` (Instance attribute). None omits a continuous missing-value swatch; a colour adds it. Prefer color_mapping_legend(show_na=True) to reuse the mapping missing colour. For categorical legends add an explicit category or use the mapping factory.
- `na_label` (Instance attribute). Plain text for the optional continuous missing-value swatch.
- `name` (Instance attribute). Optional retained metadata; title controls the visible heading. Does not select a heatmap component.
- `ncol` (Instance attribute). Positive integer number of discrete grid columns, unless nrow is supplied.
- `nrow` (Instance attribute). None or positive integer discrete row count; when supplied this takes precedence over ncol.
- `pch` (Instance attribute). Point shape scalar or recycled sequence. Native named/numbered symbols such as 15/square, 16/circle, 17/triangle and 21 are supported by the marker interface.
- `tick_color` (Instance attribute). Tick-band colour, independently of border and label colours.
- `tick_length` (Instance attribute). None uses bands spanning the complete bar cross-section. Explicit finite nonnegative mm selects the legacy pair of inward end ticks; capped at half the cross-section.
- `tick_positions` (Instance attribute). None or 1–5 distinct numeric fractions in [0,1], each with at most three decimals. Continuous only; conflicts with at/break_dist. Labels derive from the unchanged full colour domain.
- `tick_thickness` (Instance attribute). None uses six gradient steps; otherwise finite nonnegative thickness up to 246 steps out of the native 256-step bar. Mutually exclusive with tick_width.
- `tick_width` (Instance attribute). None or finite nonnegative band thickness in pt. Mutually exclusive with tick_thickness; painted marks remain inside the bar.
- `title` (Instance attribute). Plain Unicode title, including optional newlines; None or empty disables.
- `title_gp` (Instance attribute). Same text keys; the title uses the first value. Default bold 10 pt, black. No box_fill or inline rich-text styles.
- `title_position` (Instance attribute). topleft, topcenter, lefttop, leftcenter, lefttop-rot or leftcenter-rot. The rotated variants place a vertical title beside the key. Native geometry accepts these names in either bar direction.
- `title_size` (Instance attribute). Resolved text size used for layout.
- `type` (Instance attribute). grid, points, lines or boxplot. Applies to discrete keys; boxplot is a schematic glyph, not a computed distribution.

#### Legend.measure

Return (width, height) including title/labels but without export padding.

```python
Legend.measure(self, *, dpi=300, unit='mm', font_family=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` | `300` | Positive finite rendering DPI. Physical dimensions are nearly DPI-independent; font raster rounding can cause small differences. |
| `unit` | `'mm'` | mm, pt or px. |
| `font_family` | `None` | None resolves from text settings/default; otherwise one installed native family shared by the scene. |

#### Legend.save

Save a native figure and return None.

```python
Legend.save(self, path, fmt=None, dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | Destination path-like; parent directories are created. |
| `fmt` | `None` | None infers filename suffix (default SVG without suffix); native svg/png/pdf and retained jpg/jpeg/tif/tiff formats. |
| `dpi` | `300` | Positive rendering DPI. Default 300; scripts explicitly use 160. Pixel/dimension budgets can reject large exports. |

### legend_body_size

Return (width, height) of one legend body, including labels/missing key but excluding the title. This is wider/taller than the gradient rectangle alone.

```python
ts.legend_body_size(object, *, unit='mm', dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | One Legend; a PackedLegends object is not accepted. |
| `unit` | `'mm'` | mm, pt or px. |
| `dpi` | `300` | Positive finite rendering DPI. |

### legend_size

Return (width, height) of a Legend or pack in the requested unit, without standalone export padding.

```python
ts.legend_size(object, *, unit='mm', dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Legend or PackedLegends. |
| `unit` | `'mm'` | mm, pt or px. |
| `dpi` | `300` | Positive finite rendering DPI. |

### map_to_colors

Return an RGB array, or a same-shape array of hex strings.

```python
ts.map_to_colors(object, values, *, bytes=False, hex=False)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Continuous or categorical ColorMapping. |
| `values` | `Required` | Mapping input values; category errors and continuous saturation follow the mapping. |
| `bytes` | `False` | False floating RGB; True uint8 RGB, when hex=False. |
| `hex` | `False` | True returns hex strings and takes precedence over bytes. |

### PackedLegends

Create a measured pack retaining the supplied legend objects. Returns PackedLegends.

```python
ts.PackedLegends(*legends, direction='vertical', gap_mm=None, gap=None, row_gap=None, column_gap=None, max_width=None, max_height=None, list=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `legends` | `Optional sequence` | One or more Legend instances, in packing order. PackedLegends cannot be nested as a legend item; use its .legends tuple. |
| `direction` | `'vertical'` | vertical stacks keys then wraps into columns; horizontal places keys across then wraps into rows. Does not rotate an individual legend. |
| `gap_mm` | `None` | Finite nonnegative mm default clearance, 4 when both gap aliases are omitted. |
| `gap` | `None` | Alias for gap_mm; supplying both raises ValueError. |
| `row_gap` | `None` | None inherits gap_mm; otherwise finite nonnegative mm vertical clearance. |
| `column_gap` | `None` | None inherits gap_mm; otherwise finite nonnegative mm horizontal clearance. |
| `max_width` | `None` | None or positive finite total width bound in mm, including requested padding. Oversized categorical grids may reflow when nrow=None/ncol=1. Impossible bounds raise ValueError; categories are not dropped. |
| `max_height` | `None` | None or positive finite total height bound in mm, including requested padding. Vertical packs wrap to new columns. Impossible total bounds raise ValueError. |
| `list` | `None` | Optional list/tuple of Legend objects appended after positional legends. Useful for a dynamically assembled sequence. |

- `column_gap` (Instance attribute). None inherits gap_mm; otherwise finite nonnegative mm horizontal clearance.
- `direction` (Instance attribute). vertical stacks keys then wraps into columns; horizontal places keys across then wraps into rows. Does not rotate an individual legend.
- `gap_mm` (Instance attribute). Finite nonnegative mm default clearance, 4 when both gap aliases are omitted.
- `legends` (Instance attribute). One or more Legend instances, in packing order. PackedLegends cannot be nested as a legend item; use its .legends tuple.
- `max_height` (Instance attribute). None or positive finite total height bound in mm, including requested padding. Vertical packs wrap to new columns. Impossible total bounds raise ValueError.
- `max_width` (Instance attribute). None or positive finite total width bound in mm, including requested padding. Oversized categorical grids may reflow when nrow=None/ncol=1. Impossible bounds raise ValueError; categories are not dropped.
- `row_gap` (Instance attribute). None inherits gap_mm; otherwise finite nonnegative mm vertical clearance.

#### PackedLegends.measure

Return (width, height) for the complete pack, including requested padding.

```python
PackedLegends.measure(self, *, dpi=300, unit='mm', font_family=None, padding_mm=2)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` | `300` | Positive finite rendering DPI. |
| `unit` | `'mm'` | mm, pt or px. |
| `font_family` | `None` | None infers one shared family; incompatible legend families raise ValueError. |
| `padding_mm` | `2` | Finite nonnegative outer mm on every side; default 2. Zero matches legend_size(pack). |

#### PackedLegends.save

Save a native figure and return None.

```python
PackedLegends.save(self, path, fmt=None, dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | Destination path-like; parent directories are created. |
| `fmt` | `None` | None infers filename suffix (default SVG without suffix); native svg/png/pdf and retained jpg/jpeg/tif/tiff formats. |
| `dpi` | `300` | Positive rendering DPI. Default 300; scripts explicitly use 160. Pixel/dimension budgets can reject large exports. |

### packLegend

Convenience factory returning PackedLegends.

```python
ts.packLegend(*legends, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `legends` | `Optional sequence` | One or more Legend instances, in packing order. PackedLegends cannot be nested as a legend item; use its .legends tuple. |
| `kwargs` | `Optional keywords` | Keyword settings of PackedLegends, including list, direction, gaps and bounds. |

## Drawing and text

### component_height

Prepare and return the component height in the requested unit, without running callbacks.

```python
ts.component_height(obj, name='heatmap_body', unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `'heatmap_body'` | Exact component key; hidden components can return zero. |
| `unit` | `'mm'` | mm, pt or px. |

### component_width

Prepare and return the component width in the requested unit, without running callbacks.

```python
ts.component_width(obj, name='heatmap_body', unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `'heatmap_body'` | Exact component key; hidden components can return zero. |
| `unit` | `'mm'` | mm, pt or px. |

### decorate_annotation

Append an overlay for a named annotation band; return the same object.

```python
ts.decorate_annotation(obj, name, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `Required` | A side-qualified key such as top_annotation:Trace or right_annotation:Group, or an unambiguous short annotation label. Missing/ambiguous names fail during drawing. For compositions prefer decorate_component with a child-qualified key. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Top/bottom follow columns; left/right follow rows. |

### decorate_column_dend

Axis-specific alias of decorate_dend with which='column'; returns the same object.

```python
ts.decorate_column_dend(obj, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_column_names

Axis-specific alias of decorate_dimnames with which='column'; returns the same object.

```python
ts.decorate_column_names(obj, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_column_title

Axis-specific alias of decorate_title with which='column'; returns the same object.

```python
ts.decorate_column_title(obj, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_component

Append a callback for a measured component and return the same object.

```python
ts.decorate_component(obj, name, fun, *, row_slice=None, column_slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `Required` | Exact key from list_components. For a list, use a numeric child prefix (0/heatmap_body) or a unique child name (Response/heatmap_body). Name prefixes bind to the current child position at registration. Unprefixed group keys support only unsliced overlays. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `row_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Only valid for body or a row-oriented region. |
| `column_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Only valid for body or a column-oriented region. |

### decorate_dend

Append an overlay to the selected tree; return the same object.

```python
ts.decorate_dend(obj, fun, which='column', *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `which` | `'column'` | Exactly row or column; default column. Unknown axes fail immediately. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_dimnames

Append an overlay to the selected visible name envelope; return the same object.

```python
ts.decorate_dimnames(obj, fun, which='column', *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `which` | `'column'` | Exactly row or column; default column. Unknown axes fail immediately. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Names use the selected visible glyphs. Titles require an existing corresponding slice title; a scalar whole-axis title on a split axis is not slice-selectable. |

### decorate_heatmap_body

Append an overlay to the body or selected tile; return the same object.

```python
ts.decorate_heatmap_body(obj, fun, row_slice=None, column_slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `row_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |
| `column_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_row_dend

Axis-specific alias of decorate_dend with which='row'; returns the same object.

```python
ts.decorate_row_dend(obj, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_row_names

Axis-specific alias of decorate_dimnames with which='row'; returns the same object.

```python
ts.decorate_row_names(obj, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_row_title

Axis-specific alias of decorate_title with which='row'; returns the same object.

```python
ts.decorate_row_title(obj, fun, *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

### decorate_title

Append an overlay to the selected title envelope; return the same object.

```python
ts.decorate_title(obj, fun, which='column', *, slice=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | `Required` | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `which` | `'column'` | Exactly row or column; default column. Unknown axes fail immediately. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Names use the selected visible glyphs. Titles require an existing corresponding slice title; a scalar whole-axis title on a split axis is not slice-selectable. |

### DrawingContext

Create a local primitive-writing context over a pixel rectangle, used by example overlays.

```python
ts.DrawingContext(sink: object, x: float, y: float, width: float, height: float) -> None
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` (object) | `Required` | Native write-capable sink. |
| `x` (float) | `Required` | Box left edge in canvas pixels. |
| `y` (float) | `Required` | Box top edge in canvas pixels. |
| `width` (float) | `Required` | Context width in pixels. |
| `height` (float) | `Required` | Context height in pixels. |

- `height` (Read-only field). Context height in pixels.
- `sink` (Read-only field). Native write-capable sink.
- `width` (Read-only field). Context width in pixels.
- `x` (Read-only field). Box left edge in canvas pixels.
- `y` (Read-only field). Box top edge in canvas pixels.

#### DrawingContext.circle

Draw a filled circle; return None. Scaling changes the centre coordinates, not the radius convention.

```python
DrawingContext.circle(self, x=0.5, y=0.5, radius=0.05, fill='black')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `0.5` | Box left edge in canvas pixels. |
| `y` | `0.5` | Box top edge in canvas pixels. |
| `radius` | `0.05` | Fraction of min(physical width, physical height), including on a scaled context. |
| `fill` | `'black'` | Native fill colour. |

#### DrawingContext.inset

Return a new smaller frozen context; original unchanged. Insets use fractions of the current physical box, even on a scaled context. Domains are retained.

```python
DrawingContext.inset(self, *, left=0, right=0, top=0, bottom=0)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `left` | `0` | Finite nonnegative real fraction. left+right must be less than 1. |
| `right` | `0` | Finite nonnegative real fraction. |
| `top` | `0` | Finite nonnegative real fraction. top+bottom must be less than 1. |
| `bottom` | `0` | Finite nonnegative real fraction. |

#### DrawingContext.line

Draw one line segment; return None.

```python
DrawingContext.line(self, x1, y1, x2, y2, color='black', width=1)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x1` | `Required` | Start x in local fractions or scaled data units. |
| `y1` | `Required` | Start y in local fractions or scaled data units. |
| `x2` | `Required` | End x in local fractions or scaled data units. |
| `y2` | `Required` | End y in local fractions or scaled data units. |
| `color` | `'black'` | Native stroke colour. |
| `width` | `1` | Canvas pixel stroke width. |

#### DrawingContext.rect

Draw a rectangle; return None. Positions/sizes use local fractions, or data units after scaled. Scaled rectangles require finite nonnegative width/height and map upward y correctly.

```python
DrawingContext.rect(self, x=0, y=0, width=1, height=1, fill='none', stroke='none', stroke_width=1)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `0` | Box left edge in canvas pixels. |
| `y` | `0` | Box top edge in canvas pixels. |
| `width` | `1` | Width in local fractions or scaled x units. The default 1 is one local unit, not an automatic full-domain width. |
| `height` | `1` | Height in local fractions or scaled y units. The default 1 is one local unit. |
| `fill` | `'none'` | Native colour or none. Opaque fill can cover cells. |
| `stroke` | `'none'` | Outline colour or none. |
| `stroke_width` | `1` | Canvas pixel width of outline. |

#### DrawingContext.scaled

Return a new frozen context mapping explicit numeric positions into the same physical box. Calling again replaces domains. No automatic clipping, range inference or matrix transformation.

```python
DrawingContext.scaled(self, *, xlim=(0, 1), ylim=(0, 1), y_up=True)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `xlim` | `(0, 1)` | Exactly two finite strictly increasing numeric endpoints with finite span. x grows rightwards. |
| `ylim` | `(0, 1)` | Exactly two finite strictly increasing numeric endpoints with finite span. |
| `y_up` | `True` | Boolean (including NumPy bool). True maps larger y upwards; False maps larger y downwards. A plain context without scaled always increases y downwards. |

#### DrawingContext.text

Write escaped native text. Return None.

```python
DrawingContext.text(self, text, x=0.5, y=0.5, fontsize=12, color='black', anchor='middle')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | Text content. |
| `x` | `0.5` | Box left edge in canvas pixels. |
| `y` | `0.5` | Box top edge in canvas pixels. |
| `fontsize` | `12` | Canvas pixel font size; convert physical points by dpi/72. This differs from named text-gp fontsize in points. |
| `color` | `'black'` | Native text colour. |
| `anchor` | `'middle'` | start, middle or end text anchor. |

### grid_textbox

Draw at explicit top-left pixel coordinates instead of R viewport state.

```python
ts.grid_textbox(sink, text, *, x=0, y=0, dpi=300, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | `Required` | Active native drawing sink supplied by the renderer. |
| `text` | `Required` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `x` | `0` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `y` | `0` | Second coordinate or companion value, interpreted in the operation's geometry. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `kwargs` | `Optional keywords` | TextBox formatting and layout settings. |

### HeatmapSliceContext

One displayed row-slice/column-slice intersection.

```python
ts.HeatmapSliceContext(row_slice: int, column_slice: int, row_ids: tuple, column_ids: tuple, x: float, y: float, width: float, height: float, _plotter: object, _sink: object, _bounds: tuple) -> None
```

One displayed row-slice/column-slice intersection.

Slice numbers and cell indices are zero-based. Geometry is in canvas pixels.
Values are obtained lazily; they are displayed values after transformations,
with categorical codes decoded to labels, in a read-only array. Keep this
object only for the duration of its callback. Drawing helper sizes are pt.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `row_slice` (int) | `Required` | Zero-based displayed slice index for the relevant axis. |
| `column_slice` (int) | `Required` | Zero-based displayed slice index for the relevant axis. |
| `row_ids` (tuple) | `Required` | Displayed item IDs in local slice order. |
| `column_ids` (tuple) | `Required` | Displayed item IDs in local slice order. |
| `x` (float) | `Required` | Primary value or item-aligned data for the operation. |
| `y` (float) | `Required` | Second coordinate or companion value, interpreted in the operation's geometry. |
| `width` (float) | `Required` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `height` (float) | `Required` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `_plotter` (object) | `Required` | Owning native heatmap. Supplied to callbacks by the renderer. |
| `_sink` (object) | `Required` | Active native drawing sink. |
| `_bounds` (tuple) | `Required` | Resolved local drawing bounds supplied by the renderer. |

- `column_ids` (Read-only field). Displayed item IDs in local slice order.
- `column_slice` (Read-only field). Zero-based displayed slice index for the relevant axis.
- `height` (Read-only field). Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres.
- `row_ids` (Read-only field). Displayed item IDs in local slice order.
- `row_slice` (Read-only field). Zero-based displayed slice index for the relevant axis.
- `values` (Read-only property). Input values accepted by the operation, keeping the documented item or bin alignment.
- `width` (Read-only field). Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres.
- `x` (Read-only field). Primary value or item-aligned data for the operation.
- `y` (Read-only field). Second coordinate or companion value, interpreted in the operation's geometry.

#### HeatmapSliceContext.cell_center

Canvas-pixel centre of one local cell; bounds checked.

```python
HeatmapSliceContext.cell_center(self, row, column)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `row` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `column` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |

#### HeatmapSliceContext.line

Draw a line between fractional slice coordinates; width in points.

```python
HeatmapSliceContext.line(self, x1, y1, x2, y2, *, color='black', line_width=1)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x1` | `Required` | Start/end coordinates in the current drawing context. |
| `y1` | `Required` | Start/end coordinates in the current drawing context. |
| `x2` | `Required` | Start/end coordinates in the current drawing context. |
| `y2` | `Required` | Start/end coordinates in the current drawing context. |
| `color` | `'black'` | Native colour specification. Drawing operations distinguish fill and outline. |
| `line_width` | `1` | Thickness of the outline or line in the units specified by the drawing operation. |

#### HeatmapSliceContext.rect

Draw the slice rectangle; line width in points.

```python
HeatmapSliceContext.rect(self, *, fill=None, stroke='black', line_width=1)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `fill` | `None` | Native colour specification. Drawing operations distinguish fill and outline. |
| `stroke` | `'black'` | Native colour specification. Drawing operations distinguish fill and outline. |
| `line_width` | `1` | Thickness of the outline or line in the units specified by the drawing operation. |

#### HeatmapSliceContext.text

Draw centred text; x/y are fractions of slice width/height.

```python
HeatmapSliceContext.text(self, text, *, x=0.5, y=0.5, font_size=10, color='black')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | Text string or a sequence of text segments accepted by the drawing operation. |
| `x` | `0.5` | Primary value or item-aligned data for the operation. |
| `y` | `0.5` | Second coordinate or companion value, interpreted in the operation's geometry. |
| `font_size` | `10` | Positive text size in points for slice drawing. |
| `color` | `'black'` | Native colour specification. Drawing operations distinguish fill and outline. |

### ht_size

Prepare and return {width_mm, height_mm} for the complete page, including titles, legends and padding.

```python
ts.ht_size(obj)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

### list_components

Prepare without executing callbacks, then return a list of component keys. Hidden components can have zero extent. Annotation short aliases exist only when unique; built-in keys keep priority.

```python
ts.list_components(obj)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | `Required` | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

### max_text_height

Measure the greatest rendered text height with the given style and rotation.

```python
ts.max_text_height(text, gp=None, rot=0, *, unit='mm', dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |

### max_text_width

Measure the greatest rendered text width with the given style and rotation.

```python
ts.max_text_width(text, gp=None, rot=0, *, unit='mm', dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |

### smartAlign2

Align intervals within a range, retaining lengths and input identities.

```python
ts.smartAlign2(start, end=None, range=None, plot=False)
```

Align intervals within a range, retaining lengths and input identities.

A bounded isotonic fit minimizes squared displacement when nonoverlap is
feasible. Overfull ranges retain sizes and distribute centers as in R's
documented fallback, with deterministic tie ordering. Returns start/end
columns. R's optional diagnostic plotting is not an implicit side effect.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `start` | `Required` | Interval starts, or an array of start/end pairs when end is omitted. |
| `end` | `None` | Interval ends matching the supplied starts. |
| `range` | `None` | Finite lower and upper bounds for the placement or display calculation. |
| `plot` | `False` | Compatibility flag. The native helper computes interval positions. |

### subset_gp

Subset vector parameters by zero-based indices; retain scalar entries.

```python
ts.subset_gp(gp, i)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `gp` | `Required` | Graphical parameters mapping for the element, such as col, fill, lwd or fontsize where supported. |
| `i` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |

### TextBox

Flow text segments with physical font sizes and measured backgrounds.

```python
ts.TextBox(text, *, gp=None, background_gp=None, round_corners=False, r=0.1, line_space=4, text_space=4, max_width=100, padding=4, first_text_from='top', add_new_line=False, word_wrap=False)
```

Flow text segments with physical font sizes and measured backgrounds.

``max_width`` is content width in mm; padding/line_space/text_space are
points. A long unbreakable word can expand the content width, matching R's
textbox intent. Per-segment colors/font sizes/bold faces are supported.
Mixed font families in one box and R viewport objects are not supported.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `background_gp` | `None` | TextBox/background fill/col/lwd dictionary; TextBox lwd is points. |
| `round_corners` | `False` | Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless. |
| `r` | `0.1` | Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5]. |
| `line_space` | `4` | Nonnegative physical points between TextBox lines. |
| `text_space` | `4` | Nonnegative physical points between TextBox text segments. |
| `max_width` | `100` | Positive mm content width for native wrapping; unbreakable words can enlarge a TextBox. |
| `padding` | `4` | Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values. |
| `first_text_from` | `'top'` | TextBox line origin: top or bottom. |
| `add_new_line` | `False` | Boolean placing each TextBox text segment on a new line. |
| `word_wrap` | `False` | Boolean word wrapping within measured TextBox content width. |

- `add_new_line` (Instance attribute). Boolean placing each TextBox text segment on a new line.
- `background_gp` (Instance attribute). TextBox/background fill/col/lwd dictionary; TextBox lwd is points.
- `first_text_from` (Instance attribute). TextBox line origin: top or bottom.
- `font_family` (Instance attribute). common font family string
- `gp` (Instance attribute). Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.
- `line_space` (Instance attribute). Nonnegative physical points between TextBox lines.
- `max_width` (Instance attribute). Positive mm content width for native wrapping; unbreakable words can enlarge a TextBox.
- `padding` (Instance attribute). Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values.
- `r` (Instance attribute). Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5].
- `round_corners` (Instance attribute). Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless.
- `text` (Instance attribute). Stored text or text segments.
- `text_space` (Instance attribute). Nonnegative physical points between TextBox text segments.
- `word_wrap` (Instance attribute). Boolean word wrapping within measured TextBox content width.

#### TextBox.draw

Draw the box at a top-left position on a native drawing sink.

```python
TextBox.draw(self, sink, x=0, y=0, *, dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | `Required` | Active native drawing sink supplied by the renderer. |
| `x` | `0` | Primary value or item-aligned data for the operation. |
| `y` | `0` | Second coordinate or companion value, interpreted in the operation's geometry. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |

#### TextBox.measure

Measure the box, including padding, in the requested unit.

```python
TextBox.measure(self, *, dpi=300, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |

#### TextBox.save

Export this box as a standalone native graphic.

```python
TextBox.save(self, path, fmt=None, dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `fmt` | `None` | Optional output format. When omitted, infer it from the output path. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |

### textbox_grob

Build a TextBox for measured, wrapped or styled text.

```python
ts.textbox_grob(text, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | `Required` | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `kwargs` | `Optional keywords` | TextBox formatting and layout settings. |

## Clustering and dendrograms

### adjust_dend_by_x

Return a dendrogram with the requested leaf positions.

```python
ts.adjust_dend_by_x(dend, leaf_pos=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |
| `leaf_pos` | `None` | Numeric x coordinates in source leaf order. |

### algorithm_result

Return an identity-bound copy of a bound algorithm result or the final source display order with its reported ordering steps.

```python
ts.algorithm_result(plot, axis)
```

Read a defensive source-indexed result; lossy compression is rejected.

Explicit bindings return their algorithm order before display reversal.
Unbound plots return the final order over retained source IDs and report
the applied display-order steps. A linkage is returned only when its leaf
order agrees with that final order.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `plot` | `Required` | Native heatmap or heatmap composition required by the operation. |
| `axis` | `Required` | Axis identifying the relevant items. Numeric axes use 0 for rows and 1 for columns when accepted. |

An unbound result stores the retained source IDs in source order and a permutation into final display order. The display_order_steps report records reordering. Native row_km and column_km report their fitted sklearn.MiniBatchKMeans method, cluster count and repeats, including when combined with supplied groups. A bound result retains the algorithm order before display reversal.

### AlgorithmInput

Private snapshot with items on rows, without implicit normalization.

```python
ts.AlgorithmInput(data, *, input_kind='matrix', item_ids=None, item_axis=0, random_state=None, max_bytes=268435456)
```

Private snapshot with items on rows, without implicit normalization.

max_bytes is an estimated working-payload budget, not a total process RSS
limit. A MatrixSource is explicitly materialized after preflight; sparse
inputs stay sparse until a runner explicitly requests dense().

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Finite numeric dense, sparse or MatrixSource values. Snapshot creation checks the workspace first. |
| `input_kind` | `'matrix'` | One of matrix, embedding or graph. A graph is square and uses the same IDs on both axes. |
| `item_ids` | `None` | Unique item identifiers in source order. |
| `item_axis` | `0` | Item orientation, 0 for rows and 1 for columns. Graph input uses 0. |
| `random_state` | `None` | None or an integer from 0 through 2**32 - 1. |
| `max_bytes` | `268435456` | Byte budget for the operation's accounted workspace or payload. |

- `data` (Read-only property). Finite numeric dense, sparse or MatrixSource values. Snapshot creation checks the workspace first.
- `input_kind` (Instance attribute). One of matrix, embedding or graph. A graph is square and uses the same IDs on both axes.
- `item_ids` (Read-only property). Unique item identifiers in source order.
- `max_bytes` (Instance attribute). Byte budget for the operation's accounted workspace or payload.
- `random_state` (Instance attribute). None or an integer from 0 through 2**32 - 1.
- `report` (Read-only property). Structured diagnostics and provenance produced or supplied with the result.
- `shape` (Read-only property). Object dimensions in source axis order.

#### AlgorithmInput.dense

Make an independent dense array after checking the workspace budget.

```python
AlgorithmInput.dense(self)
```

### AlgorithmRegistry

Register Python clustering and dimension-reduction runners and resolve them by name.

```python
ts.AlgorithmRegistry(*, builtins=True)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `builtins` | `True` | Register TileSig's built-in runners when True. |

#### AlgorithmRegistry.available

List registered methods, optionally restricted by kind.

```python
AlgorithmRegistry.available(self, *, kind=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `kind` | `None` | Kind or mode identifying the supported data or operation family. |

#### AlgorithmRegistry.register

Register a named runner with its accepted input representations.

```python
AlgorithmRegistry.register(self, name, runner, *, kind='clustering', input_kinds=('matrix',), supports_sparse=False)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `name` | `Required` | Name for the created object, or exact identifier selecting a named input. |
| `runner` | `Required` | Callable implementing the registry contract. It receives AlgorithmInput and a parameter mapping. |
| `kind` | `'clustering'` | Kind or mode identifying the supported data or operation family. |
| `input_kinds` | `('matrix',)` | Allowed representations chosen from matrix, graph and embedding. |
| `supports_sparse` | `False` | Allow the runner to receive sparse input without automatic densification. |

#### AlgorithmRegistry.run

Validate or prepare input, execute the selected runner and return an AlgorithmResult.

```python
AlgorithmRegistry.run(self, data, name, *, kind='clustering', parameters=None, **input_options)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Input values accepted by the operation, keeping the documented item or bin alignment. |
| `name` | `Required` | Name for the created object, or exact identifier selecting a named input. |
| `kind` | `'clustering'` | Kind or mode identifying the supported data or operation family. |
| `parameters` | `None` | Mapping of options passed to the selected algorithm runner. |
| `input_options` | `Optional keywords` | AlgorithmInput construction settings for a raw matrix, graph or embedding. |

### AlgorithmResult

A complete source-indexed order with optional labels, tree or embedding.

```python
ts.AlgorithmResult(item_ids, *, order=None, labels=None, linkage=None, embedding=None, kind='clustering', method='external', parameters=None, random_state=None, report=None)
```

A complete source-indexed order with optional labels, tree or embedding.

Public array/Series/dict properties return defensive copies. Linkage leaves
refer to item_ids in source order; embedding and labels use that same order.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `item_ids` | `Required` | Unique item identifiers in source order. |
| `order` | `None` | Zero-based permutation of the corresponding items. |
| `labels` | `None` | Optional nonmissing group labels as a vector or a Series keyed by source item ID. |
| `linkage` | `None` | SciPy-format linkage array with one row per merge. |
| `embedding` | `None` | Optional finite array with one row per source item and one column per component. |
| `kind` | `'clustering'` | clustering or reduction. |
| `method` | `'external'` | Nonempty algorithm name recorded as provenance. |
| `parameters` | `None` | Mapping of options passed to the selected algorithm runner. |
| `random_state` | `None` | Integer random seed for repeatable stochastic preparation. |
| `report` | `None` | Structured diagnostics and provenance produced or supplied with the result. |

- `embedding` (Read-only property). Optional finite array with one row per source item and one column per component.
- `item_ids` (Read-only property). Unique item identifiers in source order.
- `kind` (Instance attribute). Resolved storage or operation kind.
- `labels` (Read-only property). Optional nonmissing group labels as a vector or a Series keyed by source item ID.
- `linkage` (Read-only property). SciPy-format linkage array with one row per merge.
- `method` (Instance attribute). Nonempty algorithm name recorded as provenance.
- `order` (Read-only property). Zero-based permutation of the corresponding items.
- `ordered_ids` (Read-only property). Item IDs in the result's display order.
- `parameters` (Read-only property). Mapping of options passed to the selected algorithm runner.
- `random_state` (Instance attribute). Integer seed or None; set explicitly for reproducibility
- `report` (Read-only property). Structured diagnostics and provenance produced or supplied with the result.

#### AlgorithmResult.align

Realign a result to a permutation of the complete item identity set.

```python
AlgorithmResult.align(self, item_ids)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `item_ids` | `Required` | Unique item identifiers in source order. |

#### AlgorithmResult.from_embedding

Build a dimensionality-reduction result from an embedding tied to item IDs.

```python
AlgorithmResult.from_embedding(embedding, item_ids=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `embedding` | `Required` | Optional finite array with one row per source item and one column per component. |
| `item_ids` | `None` | Unique item identifiers in source order. |
| `kwargs` | `Optional keywords` | Compatible AlgorithmResult fields and provenance. |

#### AlgorithmResult.from_labels

Build an identity-bound result from labels and their stable group order.

```python
AlgorithmResult.from_labels(labels, item_ids=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `labels` | `Required` | Optional nonmissing group labels as a vector or a Series keyed by source item ID. |
| `item_ids` | `None` | Unique item identifiers in source order. |
| `kwargs` | `Optional keywords` | Compatible AlgorithmResult fields and provenance. |

#### AlgorithmResult.from_linkage

Build a result whose order follows the supplied hierarchical tree.

```python
AlgorithmResult.from_linkage(linkage, item_ids=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `linkage` | `Required` | SciPy-format linkage array with one row per merge. |
| `item_ids` | `None` | Unique item identifiers in source order. |
| `kwargs` | `Optional keywords` | Compatible AlgorithmResult fields and provenance. |

#### AlgorithmResult.from_order

Build an identity-bound result from an explicit permutation.

```python
AlgorithmResult.from_order(order, item_ids, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `order` | `Required` | Zero-based permutation of the corresponding items. |
| `item_ids` | `Required` | Unique item identifiers in source order. |
| `kwargs` | `Optional keywords` | Compatible AlgorithmResult fields and provenance. |

#### AlgorithmResult.rename

Bind the same results to renamed item IDs.

```python
AlgorithmResult.rename(self, mapping)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mapping` | `Required` | Mapping of old IDs to new IDs. |

#### AlgorithmResult.subset

Create a result for selected item IDs, pruning the hierarchy where applicable.

```python
AlgorithmResult.subset(self, item_ids)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `item_ids` | `Required` | Unique item identifiers in source order. |

### as_dendrogram

Convert a SciPy linkage or existing tree to a native Dendrogram.

```python
ts.as_dendrogram(object, labels=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `labels` | `None` | One label per item or tick in the corresponding input order. |

### bind_algorithm

Bind a registered clustering method or source-ID-bound external result.

```python
ts.bind_algorithm(plot, axis, algorithm, *, parameters=None, registry=None)
```

Bind a registered clustering method or source-ID-bound external result.

Mutates and returns an unprepared plot. External results assert identity,
not equality of data values/transformations: the caller selects their numeric
representation. This is not the deferred prepared-result/cache feature.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `plot` | `Required` | Native heatmap or heatmap composition required by the operation. |
| `axis` | `Required` | Axis identifying the relevant items. Numeric axes use 0 for rows and 1 for columns when accepted. |
| `algorithm` | `Required` | Registered algorithm name, callable or previously computed AlgorithmResult. |
| `parameters` | `None` | Mapping of options passed to the selected algorithm runner. |
| `registry` | `None` | AlgorithmRegistry supplying method lookup and validation. |

### cluster_between_groups

Cluster the group profiles into a hierarchy while preserving input order within each group.

```python
ts.cluster_between_groups(mat, factor, *, axis=1, labels=None, between_method='complete', metric='euclidean', max_bytes=1073741824)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mat` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `factor` | `Required` | Group labels for the aligned items. |
| `axis` | `1` | Axis identifying the relevant items. Numeric axes use 0 for rows and 1 for columns when accepted. |
| `labels` | `None` | One label per item or tick in the corresponding input order. |
| `between_method` | `'complete'` | Linkage method for the within-group or between-group part of the hierarchy. |
| `metric` | `'euclidean'` | Distance metric for the corresponding clustering operation. |
| `max_bytes` | `1073741824` | Byte budget for the operation's accounted workspace or payload. |

### cluster_within_group

Compute group-specific hierarchies and connect them with a tree of group profiles.

```python
ts.cluster_within_group(mat, factor, *, axis=1, labels=None, within_method='complete', between_method='complete', metric='euclidean', max_bytes=1073741824)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mat` | `Required` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `factor` | `Required` | Group labels for the aligned items. |
| `axis` | `1` | Axis identifying the relevant items. Numeric axes use 0 for rows and 1 for columns when accepted. |
| `labels` | `None` | One label per item or tick in the corresponding input order. |
| `within_method` | `'complete'` | Linkage method for the within-group or between-group part of the hierarchy. |
| `between_method` | `'complete'` | Linkage method for the within-group or between-group part of the hierarchy. |
| `metric` | `'euclidean'` | Distance metric for the corresponding clustering operation. |
| `max_bytes` | `1073741824` | Byte budget for the operation's accounted workspace or payload. |

### dend_heights

Read maximum merge heights from one tree or from multiple trees.

```python
ts.dend_heights(object)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |

### dend_segments

Return the line segments used to draw each dendrogram merge.

```python
ts.dend_segments(dend)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |

### dend_xy

Return the x and y coordinates of dendrogram nodes in native tree geometry.

```python
ts.dend_xy(dend)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |

### Dendrogram

Validated SciPy-format hierarchy with source leaf IDs and optional explicit display coordinates.

```python
ts.Dendrogram(linkage, labels=None, *, leaf_positions=None, leaf_heights=None, metadata=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `linkage` | `Required` | SciPy linkage of shape (n−1, 4), with leaves indexed in source order. |
| `labels` | `None` | One label per item or tick in the corresponding input order. |
| `leaf_positions` | `None` | Numeric x coordinates in source leaf order. |
| `leaf_heights` | `None` | Optional y coordinates in source leaf order. |
| `metadata` | `None` | User-provided descriptive information stored with the result. |

- `height` (Read-only property). Maximum tree height.
- `labels` (Instance attribute). One label per item or tick in the corresponding input order.
- `leaf_labels` (Read-only property). Labels in displayed tree order.
- `leaf_order` (Read-only property). Zero-based source positions in displayed tree order.
- `linkage` (Read-only property). Read-only copy of the SciPy-format tree.
- `metadata` (Instance attribute). User-provided descriptive information stored with the result.

#### Dendrogram.to_linkage

Return a copy of the linkage matrix, optionally reindexed against a requested leaf-ID order.

```python
Dendrogram.to_linkage(self, labels=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `labels` | `None` | One label per item or tick in the corresponding input order. |

### dendrogramGrob

Create a standalone native scene for a dendrogram.

```python
ts.dendrogramGrob(dend, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |
| `kwargs` | `Optional keywords` | DendrogramScene options including facing, order, gp, width and height. |

### DendrogramScene

Measure or export a dendrogram with the selected orientation and appearance.

```python
ts.DendrogramScene(dend, *, facing='bottom', order='normal', gp=None, width=80, height=30)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |
| `facing` | `'bottom'` | Orientation of the scene or direction relative to the band. |
| `order` | `'normal'` | Zero-based permutation of the corresponding items. |
| `gp` | `None` | Graphical parameters mapping for the element, such as col, fill, lwd or fontsize where supported. |
| `width` | `80` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `height` | `30` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |

- `facing` (Instance attribute). Orientation of the scene or direction relative to the band.
- `gp` (Instance attribute). Graphical parameters mapping for the element, such as col, fill, lwd or fontsize where supported.
- `height` (Instance attribute). Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres.
- `order` (Instance attribute). Zero-based permutation of the corresponding items.
- `tree` (Instance attribute). Validated Dendrogram used for standalone rendering.
- `width` (Instance attribute). Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres.

#### DendrogramScene.measure

Measure the tree component in the requested unit.

```python
DendrogramScene.measure(self, *, dpi=300, unit='mm')
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `unit` | `'mm'` | Physical or canvas unit: mm, pt (1/72 inch) or px, as applicable to the method. |

#### DendrogramScene.save

Export this tree as a native graphic.

```python
DendrogramScene.save(self, path, fmt=None, dpi=300)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `fmt` | `None` | Optional output format. When omitted, infer it from the output path. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |

### draw_dend

Create a dendrogram scene and export it if an output path is given.

```python
ts.draw_dend(dend, output_path=None, *, dpi=300, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |
| `output_path` | `None` | Destination file path, or None for the operation's in-memory result. |
| `dpi` | `300` | Positive finite dots per inch for conversion from physical lengths to canvas pixels. |
| `kwargs` | `Optional keywords` | DendrogramScene options including facing, order, gp, width and height. |

### grid_dendrogram

Draw a dendrogram by forwarding the inputs to draw_dend.

```python
ts.grid_dendrogram(dend, output_path=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dend` | `Required` | Native Dendrogram or a SciPy linkage that can be converted. |
| `output_path` | `None` | Destination file path, or None for the operation's in-memory result. |
| `kwargs` | `Optional keywords` | Rendering options forwarded to draw_dend. |

### make_column_cluster

Return a column dendrogram from a matrix or query a prepared heatmap's column tree.

```python
ts.make_column_cluster(object, *, method='complete', metric='euclidean', max_bytes=1073741824)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `method` | `'complete'` | Method name selected from the algorithms supported by the operation. |
| `metric` | `'euclidean'` | Distance metric for the corresponding clustering operation. |
| `max_bytes` | `1073741824` | Byte budget for the operation's accounted workspace or payload. |

### make_row_cluster

Return a row dendrogram from a matrix or query a prepared heatmap's row tree.

```python
ts.make_row_cluster(object, *, method='complete', metric='euclidean', max_bytes=1073741824)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | `Required` | Native object operated on by this function. |
| `method` | `'complete'` | Method name selected from the algorithms supported by the operation. |
| `metric` | `'euclidean'` | Distance metric for the corresponding clustering operation. |
| `max_bytes` | `1073741824` | Byte budget for the operation's accounted workspace or payload. |

### merge_dendrogram

Attach child hierarchies under a parent hierarchy to build a single tree.

```python
ts.merge_dendrogram(parent, children, only_parent=False)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `parent` | `Required` | Hierarchy of the child groups. |
| `children` | `Required` | One dendrogram per group represented in the parent. |
| `only_parent` | `False` | Collapse rendering of child merges while retaining the parent hierarchy. |

### run_algorithm

Run one named method; raw data creates a fresh owned input snapshot.

```python
ts.run_algorithm(data, name, *, kind='clustering', parameters=None, registry=None, **input_options)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Input values accepted by the operation, keeping the documented item or bin alignment. |
| `name` | `Required` | Name for the created object, or exact identifier selecting a named input. |
| `kind` | `'clustering'` | Kind or mode identifying the supported data or operation family. |
| `parameters` | `None` | Mapping of options passed to the selected algorithm runner. |
| `registry` | `None` | AlgorithmRegistry supplying method lookup and validation. |
| `input_options` | `Optional keywords` | AlgorithmInput construction settings for a raw matrix, graph or embedding. |

## Events, sets and UpSet

### alter_graphic

Return a native alteration callback accepting scalar or broadcastable array centre coordinates. Extra j,i arguments are accepted and ignored. No scene is drawn until called by an owner.

```python
ts.alter_graphic(graphic='rect', width=1, height=1, *, horiz_margin=None, vertical_margin=None, fill='red', col=None, pch=16, linewidth=1)
```

Return a portable oncoPrint callback; margins are in physical points.

Rectangles use relative cell width/height. Points currently support filled
circles (pch=16); their radius follows the smaller scaled cell dimension.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `graphic` | `'rect'` | rect or point. point currently supports only filled-circle pch=16. |
| `width` | `1` | Positive finite fraction multiplying full cell width. Default 1 gets a default one-point horizontal margin; other values default to zero margin. It is not constrained to <=1, so keep the footprint appropriate. |
| `height` | `1` | Positive finite cell-height fraction; the same default-margin convention applies vertically. |
| `horiz_margin` | `None` | None uses the dimension-dependent default; otherwise finite nonnegative physical points on each horizontal side. Remaining extent is clamped at zero. |
| `vertical_margin` | `None` | Same, on each vertical side. |
| `fill` | `'red'` | Native RGB colour; None creates no fill. Use None rather than a transparent colour string for an outline-only rectangle. |
| `col` | `None` | None omits outline; a native colour adds it. |
| `pch` | `16` | 16 for point. Other point symbols raise ValueError; ignored for rectangles. |
| `linewidth` | `1` | Finite nonnegative outline width in points. Point radius is min(remaining scaled width,height)/4; not a data-valued radius. |

### anno_oncoprint_barplot

Return OncoPrintBarAnnotation, resolved from its event owner during layout/drawing. It does not contain standalone measurement data before attachment.

```python
ts.anno_oncoprint_barplot(type=None, which='column', show_fraction=False, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `type` | `None` | None selects all owner event-colour types; one string or sequence selects known types. Empty or absent type selection fails during owner resolution. Selection changes summaries, not cell marks. |
| `which` | `'column'` | column summarizes rows within each column; row summarizes columns within each row. Must agree with side. |
| `show_fraction` | `False` | Boolean; divide each type count by the opposite retained-axis length. Types can co-occur, so stacked totals can exceed 1. |
| `kwargs` | `Optional keywords` | Native StackedBarAnnotation options listed below. Colours come from the owner; no separate colors override. Size/border settings from an annotation collection are retained by the resolved bar. Unknown forwarded options fail when resolving its owner. |

### comb_degree

Return a pandas Series giving number of selected bits per query.

```python
ts.comb_degree(m)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |

### comb_name

Return copied query-code list, or readable expressions using the stored mode.

```python
ts.comb_name(m, readable=False)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |
| `readable` | `False` | False returns bit strings. True uses selected positive names plus excluded names in distinct mode, & for intersect, &#124; for union. Non-distinct zero code has an empty readable expression; use the bit code to identify outside. |

### comb_size

Return copied pandas Series indexed by query code, optionally filtered by degree.

```python
ts.comb_size(m, degree=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |
| `degree` | `None` | None/all, one integer degree or sequence of degrees. Degree zero identifies outside. |

### comb_summary

Return independent structured metadata: set/query names, sizes, degrees, mode/orientation, membership shape, complement status and interval policy.

```python
ts.comb_summary(m)
```

Independent structured equivalent of R str.comb_mat metadata.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix; mutable metadata are copied. |

### CombinationMatrix

Low-level explicit container; prefer make_comb_mat for validated source/count consistency. Direct constructor does not recompute supplied measures.

```python
ts.CombinationMatrix(membership, codes, counts, mode='distinct', set_on_rows=True, unknown_complement=False, value_fun=None)
```

Explicit combination codes, counts, membership and source identifiers.

``subset_sets`` recomputes counts from source membership. Removing sets using
two-dimensional indexing is rejected to prevent stale/misleading counts.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `membership` | `Required` | Element-by-set DataFrame copied into the object; caller owns binary validation when using this low-level constructor. |
| `codes` | `Required` | Ordered iterable of binary query strings with one bit per membership column. |
| `counts` | `Required` | Measures matching codes; copied into the container. Low-level caller must keep lengths/semantics consistent. |
| `mode` | `'distinct'` | distinct (default): selected bits present and zero bits absent. intersect: all selected bits present, zero bits ignored. union: at least one selected bit present, zero bits ignored. Only distinct partitions the supplied population. |
| `set_on_rows` | `True` | Boolean stored bit-matrix orientation; True: sets on rows, queries on columns. Source membership always remains element-by-set. UpSet has a separate orientation option. |
| `unknown_complement` | `False` | Boolean provenance flag; True means outside identities cannot be extracted/recomputed. |
| `value_fun` | `None` | None counts distinct IDs. Callable(ids) returns one finite nonnegative scalar, possibly fractional. It may receive an empty list, whose measure should be zero. Interval mode instead passes reduced canonical range DataFrames and defaults to their total width. Use consistent additive units if partition totals/fractions are intended. |

- `T` (Read-only property). A transposed view of the combination matrix with the same set identities.
- `combination_names` (Read-only property). Selected bit-pattern identifiers in display order.
- `counts` (Read-only property). Measures matching codes; copied into the container. Low-level caller must keep lengths/semantics consistent.
- `matrix` (Read-only property). Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities.
- `membership` (Instance attribute). Element-by-set DataFrame copied into the object; caller owns binary validation when using this low-level constructor.
- `mode` (Instance attribute). distinct (default): selected bits present and zero bits absent. intersect: all selected bits present, zero bits ignored. union: at least one selected bit present, zero bits ignored. Only distinct partitions the supplied population.
- `set_names` (Read-only property). Set names in source bit order.
- `set_on_rows` (Instance attribute). Boolean stored bit-matrix orientation; True: sets on rows, queries on columns. Source membership always remains element-by-set. UpSet has a separate orientation option.
- `shape` (Read-only property). Object dimensions in source axis order.

#### CombinationMatrix.__getitem__

Select combination patterns. Use subset_sets to change the set axis and recompute patterns.

```python
CombinationMatrix.__getitem__(self, index)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `index` | `Required` | Current ordered item index against which the selector is resolved. |

#### CombinationMatrix.__len__

Return the length of the first matrix axis.

```python
CombinationMatrix.__len__(self)
```

#### CombinationMatrix.subset_sets

Recompute queries from selected/reordered existing sets on retained membership. Unknown complement identities or duplicate selected sets fail.

```python
CombinationMatrix.subset_sets(self, names)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `names` | `Required` | Nonempty existing-name/position/slice/bool selector. Source elements losing all selected sets become known outside. To add an empty set, construct a new source zero column or mapping entry. |

#### CombinationMatrix.transpose

Return an independent combination object with toggled bit orientation, preserving membership, measures and interval metadata.

```python
CombinationMatrix.transpose(self)
```

### complement_size

Return selected zero-query measure, or zero if no outside query is present.

```python
ts.complement_size(m)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |

### default_get_type

Return a list of trimmed nonempty strings. Missing or whitespace-only scalar input returns []. This parser alone retains duplicate tokens; oncoPrint deduplicates its result.

```python
ts.default_get_type(value)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `value` | `Required` | One scalar string, missing scalar or string-convertible scalar. Default delimiters are ; , : . For other conventions use get_type. |

### extract_comb

Return IDs for a present finite query, or a reduced canonical range DataFrame in interval mode. Absent valid queries return an empty result.

```python
ts.extract_comb(m, code)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix retaining source membership. |
| `code` | `Required` | Complete 0/1 string with one bit per set. Extraction follows mode. Unknown outside identities raise, rather than returning invented IDs. |

### format_comb_mat

Return bounded human-readable text; str(m) uses this formatter.

```python
ts.format_comb_mat(m, *, max_combinations=8)
```

Readable bounded combination summary, a Python print.comb_mat equivalent.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |
| `max_combinations` | `8` | Nonnegative integer maximum query rows to print; default 8. Full sizes remain in comb_size. |

### full_comb_code

Return all nonzero query strings, ordered by decreasing degree/bits; optional zero code last.

```python
ts.full_comb_code(n, complement=False)
```

All codes ordered by decreasing degree, then descending binary bits.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `n` | `Required` | Positive integer number of sets, at most 20; enumeration grows as 2**n. |
| `complement` | `False` | Boolean; include the all-zero code when True. |

### list_to_matrix

Return a sorted element-by-set int8 DataFrame, retaining named-set insertion order.

```python
ts.list_to_matrix(data, universal_set=None)
```

Convert named finite sets to a sorted element-by-set integer DataFrame.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty mapping of set names to finite iterables; duplicates collapse within sets. |
| `universal_set` | `None` | None uses the input union; otherwise sorted distinct universe both clips sets and adds known outside IDs. |

### make_comb_mat

Build and return a new CombinationMatrix with retained membership, codes, measures and policies.

```python
ts.make_comb_mat(data, mode='distinct', *, top_n_sets=None, min_set_size=0, universal_set=None, complement_size=None, set_on_rows=True, value_fun=None, intervals=False, coordinates='zero_based_half_open', strand_policy='ignore', chrom_order=None, assembly=None)
```

Build combinations from finite sets, a binary matrix, or explicit intervals.

Nonbinary DataFrame columns are excluded. Missing binary values become zero.
Intersect/union enumerate at most 20 sets; distinct supports arbitrary set
counts. ``complement_size`` may supply a count without known element identities.
``value_fun`` measures a list of distinct selected element identifiers instead
of counting it. ``intervals=True`` accepts chrom/start/end DataFrames, uses
zero-based half-open regions, and passes reduced range frames to value_fun.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty name-to-iterable mapping of finite sets, or element-by-set DataFrame/2D array. Mapping elements are deduplicated and sorted. DataFrame IDs/set names must be unique; numeric/bool columns containing only 0/1 after dropping missing values are retained, missing values become zero, other columns are excluded. With intervals=True use a name-to-range-DataFrame mapping. |
| `mode` | `'distinct'` | distinct (default): selected bits present and zero bits absent. intersect: all selected bits present, zero bits ignored. union: at least one selected bit present, zero bits ignored. Only distinct partitions the supplied population. |
| `top_n_sets` | `None` | None or infinity keeps all eligible sets; positive integer selects the largest measured sets after min_set_size filtering, with stable ties and original set order. Selection changes queries and recomputes counts. |
| `min_set_size` | `0` | Minimum measured set size, inclusive; default 0. Uses value_fun units when supplied, otherwise element count or interval coverage. |
| `universal_set` | `None` | None or finite iterable of known IDs. Both clips the source and supplies all-zero rows. In interval mode a compatible range DataFrame clips coordinates and defines known outside ranges. Takes precedence over complement_size. |
| `complement_size` | `None` | None or finite nonnegative supplied outside measure; integer for unweighted finite sets. If different from observed outside measure, extraction of outside IDs and set recomputation fail because identities are unknown. Does not create synthetic members. |
| `set_on_rows` | `True` | Boolean stored bit-matrix orientation; True: sets on rows, queries on columns. Source membership always remains element-by-set. UpSet has a separate orientation option. |
| `value_fun` | `None` | None counts distinct IDs. Callable(ids) returns one finite nonnegative scalar, possibly fractional. It may receive an empty list, whose measure should be zero. Interval mode instead passes reduced canonical range DataFrames and defaults to their total width. Use consistent additive units if partition totals/fractions are intended. |
| `intervals` | `False` | False for finite IDs. True dispatches to native interval construction; range inputs require chrom/start/end or explicit start/end unnamed ranges. |
| `coordinates` | `'zero_based_half_open'` | zero_based_half_open by default; one_based_closed converts input starts. Interval-only policy. Returned/extracted coordinates are canonical zero-based half-open. |
| `strand_policy` | `'ignore'` | ignore by default; separate keeps +, -, * in independent lanes. Interval-only; wildcard is a separate lane, not an overlap wildcard. |
| `chrom_order` | `None` | None uses native validated ordering/metadata; otherwise complete unique chromosome order. Interval-only. No remote lookup. |
| `assembly` | `None` | None or explicit checked assembly label. Interval-only; inconsistent declared labels fail. No reference download or coordinate lift. |

### make_interval_comb_mat

Build interval combination coverage through native endpoint sweep, returning a CombinationMatrix with canonical range provenance.

```python
ts.make_interval_comb_mat(data, mode='distinct', *, top_n_sets=None, min_set_size=0, universal_set=None, complement_size=None, set_on_rows=True, value_fun=None, max_segments=1000000, max_membership_bytes=268435456, coordinates='zero_based_half_open', strand_policy='ignore', chrom_order=None, assembly=None)
```

Build combinations measured by nonredundant base-pair coverage.

Inputs map set names to chrom/start/end DataFrames. Optional universal_set
both clips the inputs and defines known complement ranges. value_fun receives
the reduced selected ranges, defaulting to their total length. Extraction
returns canonical half-open ranges. coordinates='one_based_closed' converts
inputs explicitly; strand_policy='separate' gives +, -, * distinct lanes.
No-chromosome start/end frames use the explicit __ranges__ lane. Assembly
labels are checked, never looked up or lifted. Repeated/overlapping
input ranges count once; touching endpoints have no positive-width overlap.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty mapping to compatible chrom/start/end DataFrames, or explicit unnamed start/end frames. Overlapping/adjacent input ranges reduce within chromosome/strand lanes; touching endpoints alone give no overlap. |
| `mode` | `'distinct'` | distinct (default): selected bits present and zero bits absent. intersect: all selected bits present, zero bits ignored. union: at least one selected bit present, zero bits ignored. Only distinct partitions the supplied population. |
| `top_n_sets` | `None` | None or infinity keeps all eligible sets; positive integer selects the largest measured sets after min_set_size filtering, with stable ties and original set order. Selection changes queries and recomputes counts. |
| `min_set_size` | `0` | Minimum measured set size, inclusive; default 0. Uses value_fun units when supplied, otherwise element count or interval coverage. |
| `universal_set` | `None` | None or finite iterable of known IDs. Both clips the source and supplies all-zero rows. In interval mode a compatible range DataFrame clips coordinates and defines known outside ranges. Takes precedence over complement_size. |
| `complement_size` | `None` | None or finite nonnegative supplied outside measure; integer for unweighted finite sets. If different from observed outside measure, extraction of outside IDs and set recomputation fail because identities are unknown. Does not create synthetic members. |
| `set_on_rows` | `True` | Boolean stored bit-matrix orientation; True: sets on rows, queries on columns. Source membership always remains element-by-set. UpSet has a separate orientation option. |
| `value_fun` | `None` | None counts distinct IDs. Callable(ids) returns one finite nonnegative scalar, possibly fractional. It may receive an empty list, whose measure should be zero. Interval mode instead passes reduced canonical range DataFrames and defaults to their total width. Use consistent additive units if partition totals/fractions are intended. |
| `max_segments` | `1000000` | Positive integer atomic-segment budget; default 1,000,000. Raising it is explicit. |
| `max_membership_bytes` | `268435456` | Positive integer dense membership work budget in bytes; default 268,435,456. The endpoint sweep never expands to one entry per base. |
| `coordinates` | `'zero_based_half_open'` | zero_based_half_open by default; one_based_closed converts input starts. Interval-only policy. Returned/extracted coordinates are canonical zero-based half-open. |
| `strand_policy` | `'ignore'` | ignore by default; separate keeps +, -, * in independent lanes. Interval-only; wildcard is a separate lane, not an overlap wildcard. |
| `chrom_order` | `None` | None uses native validated ordering/metadata; otherwise complete unique chromosome order. Interval-only. No remote lookup. |
| `assembly` | `None` | None or explicit checked assembly label. Interval-only; inconsistent declared labels fail. No reference download or coordinate lift. |

### matrix_to_list

Return a copied dictionary of set-name to element-ID lists from accepted binary columns.

```python
ts.matrix_to_list(data)
```

Convert a binary element-by-set DataFrame to named element lists.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty name-to-iterable mapping of finite sets, or element-by-set DataFrame/2D array. Mapping elements are deduplicated and sorted. DataFrame IDs/set names must be unique; numeric/bool columns containing only 0/1 after dropping missing values are retained, missing values become zero, other columns are excluded. With intervals=True use a name-to-range-DataFrame mapping. |

### normalize_comb_mat

Return one aligned object for one input, or a list for multiple inputs. Queries are evaluated against retained sources; union queries involving newly empty sets can still be nonzero.

```python
ts.normalize_comb_mat(*matrices, full_comb_sets=False, complement_set=False)
```

Align queries and evaluate them against each retained source membership.

Missing sets are empty. New union queries may therefore have nonzero sizes.
Combination subsets retain source membership: requested queries can restore
previously omitted combinations. Unknown complement identities stay unknown.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrices` | `Optional sequence` | Variadic CombinationMatrix objects or one list/tuple; same orientation and mode required. Set names align in sorted native order, missing sets are empty. Selected-away queries can reappear because source membership is retained. |
| `full_comb_sets` | `False` | False uses the union of supplied query names; True enumerates all nonzero queries for at most 20 aligned sets. |
| `complement_set` | `False` | Boolean; include the zero query. With full_comb_sets=False, existing zero queries are retained even when this flag is False. With full_comb_sets=True, nonzero enumeration omits outside unless this flag is explicitly True. |

### oncoPrint

Return a native Heatmap with retained event metadata, explicit no-clustering/no-z-score event drawing, default summaries and optional percentage labels. The source input is not mutated.

```python
ts.oncoPrint(mat, col=None, alter_fun=None, get_type=default_get_type, name='Alterations', remove_empty_rows=False, remove_empty_columns=False, show_pct=True, pct_gp=None, pct_digits=0, pct_side='left', pct_include=None, alter_fun_is_vectorized=False, alter_fun_with_indices=False, sort='input', *, sample=None, gene=None, event=None, sample_ids=None, gene_ids=None, **kwargs)
```

Draw multiple alterations per gene/sample as stacked colored rectangles.

Input is a cell matrix, a mapping of binary event matrices, or a long
DataFrame when sample, gene and event name its columns. Mapped alter
callbacks receive (sink,x,y,w,h); a single callback
receives (sink,x,y,w,h,active_type_dict). Percentages use the original input
sample denominator even when empty columns are omitted. Default
ordering retains input order; optional row/column orders use Heatmap rules.

Long-form rows contain one event type each. Duplicate sample/gene/type
records count once, and distinct types at a cell are kept in input order.
Supply sample_ids or gene_ids to include entities without any event rows.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mat` | `Required` | Cell matrix of scalar event strings, mapping of type names to binary matrices, or long pandas DataFrame with sample, gene and event columns. Binary matrices align on a first-seen union of IDs. Missing scalar cells in the wide input mean no event. |
| `col` | `None` | None or type-to-native-colour mapping. Unspecified observed types receive generated RGB colours. This affects native default marks, summary colours and stored alteration_colors; custom callbacks choose their own marks. It does not select which types count. |
| `alter_fun` | `None` | None uses native per-cell stacked rectangles. Mapping: background callback first, then active keys in insertion order; unhandled types use default rectangles. Single callable handles every cell with an active-type dictionary. See callback protocol below. Keep background as a reserved drawing key, not an event name. |
| `get_type` | `default_get_type` | Parser for scalar cell matrices. Return an iterable of complete type names; the default splits on semicolons, commas and colons, and trims. The long-form event column already supplies complete type names. |
| `name` | `'Alterations'` | Retained native heatmap name used for composition queries. Default Alterations; examples use Inspection events. |
| `remove_empty_rows` | `False` | Boolean; remove rows with no event of any type. If an axis becomes empty, raise ValueError. Filtering does not inherit pct_include. |
| `remove_empty_columns` | `False` | Boolean; remove columns with no event. Percentages keep the original prefilter column count; dynamic fraction bars use retained dimensions. |
| `show_pct` | `True` | Boolean; add an identity-bound text annotation of affected-column percentages. |
| `pct_gp` | `None` | None uses 10 pt; otherwise text dictionary accepting fontsize in points and col. No arbitrary inline markup or font-face parameter here. |
| `pct_digits` | `0` | Nonnegative integer maximum decimal places. Formatting removes trailing fractional zeros and appends %. Not a statistical precision claim. |
| `pct_side` | `'left'` | left or right. If row names and percentages are both visible, their sides must differ. |
| `pct_include` | `None` | None counts any event. A type string or iterable counts a cell once when any selected type is present. Unseen/empty selections contribute zero. Does not filter cell marks, row/column emptiness or summary types. |
| `alter_fun_is_vectorized` | `False` | Boolean. False sends scalar centre coordinates per cell/type. True sends arrays per active type, or all cells to one combined callback. Generated alter_graphic callbacks accept both modes. |
| `alter_fun_with_indices` | `False` | Boolean. Append j,i: zero-based final displayed column and row positions, scalars or arrays matching callback mode. They are not original input indices. |
| `sort` | `'input'` | input retains source order by default. r selects native frequency/pattern ordering: row total occurrences, affected cells and stable ties; stable column-pattern score in resolved row order. Explicit row_order/column_order take precedence for their axes. |
| `sample` | `None` | Sample ID column in a long DataFrame. Set together with gene and event. IDs must be nonblank and nonmissing. |
| `gene` | `None` | Gene ID column in a long DataFrame. Set together with sample and event. IDs must be nonblank and nonmissing. |
| `event` | `None` | One nonempty event type string per record. Surrounding whitespace is trimmed and punctuation is retained. Repeated sample/gene/type records count once. |
| `sample_ids` | `None` | Optional complete ordered sample universe for long-form input. Must include every recorded sample and may include samples with no events. Its length is the original percentage denominator. None uses first appearance. |
| `gene_ids` | `None` | Optional complete ordered gene universe for long-form input. Must include every recorded gene and may include genes with no events. None uses first appearance. |
| `kwargs` | `Optional keywords` | Supported Heatmap settings, including sizes, labels, source orders, named splits/gaps, attached annotations and explicit legends. oncoPrint owns its cell callback; do not pass cell_fun. z_score/row_cluster/col_cluster must be false; mean compression factors must be 1. Unknown Heatmap options fail. Set child split options before constructing a composition. |

- `alteration_colors` (Result attribute). Resolved event-type-to-colour mapping.
- `alteration_counts` (Result attribute). Total count for each event type over the retained cells.
- `alteration_percentages` (Result attribute). Per-row affected-sample percentage using the original sample denominator, including any event-free samples supplied through sample_ids.
- `alterations` (Result attribute). Event tuples in the retained rows and columns.

### OncoPrintBarAnnotation

Concrete constructor counterpart of anno_oncoprint_barplot; returns the same kind of dynamic annotation.

```python
ts.OncoPrintBarAnnotation(type=None, which='column', show_fraction=False, **kwargs)
```

Counts/fractions resolved from the owning oncoPrint at render time.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `type` | `None` | None selects all owner event-colour types; one string or sequence selects known types. Empty or absent type selection fails during owner resolution. Selection changes summaries, not cell marks. |
| `which` | `'column'` | column summarizes rows within each column; row summarizes columns within each row. Must agree with side. |
| `show_fraction` | `False` | Boolean; divide each type count by the opposite retained-axis length. Types can co-occur, so stacked totals can exceed 1. |
| `kwargs` | `Optional keywords` | Native StackedBarAnnotation options listed below. Colours come from the owner; no separate colors override. Size/border settings from an annotation collection are retained by the resolved bar. Unknown forwarded options fail when resolving its owner. |

- `bar_options` (Instance attribute). Track-specific bar layout and drawing settings.
- `border` (Instance attribute). Controls whether the object or track draws an outline.
- `df` (Instance attribute). DataFrame carrying the component's data and aligned item IDs, when supplied.
- `fontsize` (Instance attribute). Positive font size in points.
- `height` (Instance attribute). Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres.
- `label` (Instance attribute). Resolved track or component label.
- `show_fraction` (Instance attribute). Boolean; divide each type count by the opposite retained-axis length. Types can co-occur, so stacked totals can exceed 1.
- `side` (Instance attribute). Resolved side of the parent OncoPrint.
- `types` (Instance attribute). Optional selection of event types to include.

#### OncoPrintBarAnnotation.axis_padding

Resolve the owner-derived bar and return its native numeric-axis padding in pixels. Ordinary layout calls this method; it does not export a figure.

```python
OncoPrintBarAnnotation.axis_padding(self, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | `Required` | Owning prepared event heatmap exposing alterations, names, colours and native appearance. An unrelated numeric plot is rejected. |

#### OncoPrintBarAnnotation.draw

Low-level native drawing hook; returns None. Ordinary annotation layout supplies this geometry and resolves counts/fractions from the owner.

```python
OncoPrintBarAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | `Required` | Native primitive writer/sink. |
| `start_x` | `Required` | Band baseline x in canvas pixels. |
| `start_y` | `Required` | Band baseline y in canvas pixels. |
| `pixel_size` | `Required` | Along-item cell extent in pixels. |
| `bounds` | `Required` | Displayed half-open slice index ranges. |
| `gap_pixels` | `Required` | Scalar or per-adjacent-slice pixel gap geometry. |
| `direction` | `Required` | Native up/down/left/right band direction consistent with side. |
| `renderer` | `Required` | Owning native event heatmap with resolved data/layout. This is not a standalone data constructor. |

### order_comb_mat

Return a zero-based NumPy permutation for degree/bits or measured set size.

```python
ts.order_comb_mat(m, decreasing=True, on='comb_set')
```

Return zero-based order by degree/bits, or by set size (stable ties).

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |
| `decreasing` | `True` | Boolean; True descending, False ascending. Set-size ties stay stable. |
| `on` | `'comb_set'` | comb_set sorts by degree then bits, not query size. set sorts by set size; use argsort on comb_size for query size ordering. |

### set_name

Return source set names as a copied Python list.

```python
ts.set_name(m)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |

### set_size

Return measured whole-set sizes as a pandas Series, independent of the selected query subset.

```python
ts.set_size(m)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix. |

### test_alter_fun

Return a real exportable oncoPrint preview enumerating singles, pairs and triples in selected order. Deterministic, with no sampling of combinations of four or more types.

```python
ts.test_alter_fun(fun, type=None, asp_ratio=1, **kwargs)
```

Return an exportable preview of single, paired and triple alterations.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `fun` | `Required` | Callable or type-to-callback mapping, including optional background. Same callback protocol as oncoPrint. |
| `type` | `None` | None uses mapping keys except background. Required for a single function. A string selects one type; a sequence selects ordered types. Mapping selections require matching callbacks. |
| `asp_ratio` | `1` | Ordinary positive heatmap aspect-ratio setting, used when no overriding aspect_ratio is supplied. Explicit physical size controls can determine the final body geometry. |
| `kwargs` | `Optional keywords` | oncoPrint keyword options, such as col, sizes, names and callback mode flags. Returned object has ordinary save/draw behavior. |

### unify_mat_list

Return a new dictionary of boolean DataFrames on the first-seen union of row/column IDs. Values missing from one matrix are false-filled. Source matrices are copied.

```python
ts.unify_mat_list(matrices)
```

Align named binary alteration DataFrames to shared row/column IDs.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrices` | `Required` | Nonempty mapping: type name to binary DataFrame/2D-convertible array. Values must be 0/1/bool; nonbinary/missing values and duplicate per-matrix IDs fail. The mapping is not a missing-data inference method. |

### UpSet

Return an ordinary native Heatmap with identity-bound membership marks, query metadata and count summaries. Source data are copied.

```python
ts.UpSet(m, comb_order=None, set_order=None, comb_col='#000000', set_on_rows=True, *, pt_size=None, lwd=None, bg_col=None, bg_pt_col='#cccccc', queries=None, comb_select=None, set_select=None, **kwargs)
```

Identity-bound membership dots/bars with opt-in physical style/queries.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix or finite-set input passed to make_comb_mat with default measure/mode. Build the combination object first for custom modes, universes, weights or intervals. Empty query selections fail. |
| `comb_order` | `None` | None orders by decreasing degree then binary bits; otherwise a complete zero-based query permutation after comb_select and set_select. Names are not accepted here; derive positions from comb_name. |
| `set_order` | `None` | None orders by decreasing set size with stable ties; otherwise complete zero-based set permutation after selections. For source order use range(len(set_name(m))). |
| `comb_col` | `'#000000'` | Native scalar colour, cycling sequence or complete query-code-to-colour mapping. Binds active dots, connectors and default combination bars to source query identities before display ordering. |
| `set_on_rows` | `True` | True puts sets on rows even when m was transposed. Set False explicitly for combination rows. Custom annotations must be constructed from the matching orientation. |
| `pt_size` | `None` | None scales diameter from cell geometry with a native minimum. Positive finite explicit diameter in millimetres must fit every cell or export raises; it is not a radius or value encoding. |
| `lwd` | `None` | None derives connector width from dot radius; otherwise positive finite width in points. |
| `bg_col` | `None` | None leaves the light native field visible. Native scalar colour, cycling sequence or complete set-ID mapping paints set bands below connectors/dots. Binding follows source set identities. |
| `bg_pt_col` | `'#cccccc'` | Native colour for inactive dots; default #cccccc. An all-zero query has only inactive dots, but its count bar can be nonzero. |
| `queries` | `None` | None or ordered sequence of dictionaries using sets OR combinations, plus optional exact/color/label. sets accepts one complete string or iterable of existing names; exact=True matches exactly those active bits, otherwise includes them. combinations accepts supported source selectors. Later overlapping queries win; default highlight red. Labels are stored only, not an automatic legend. |
| `comb_select` | `None` | None or query selector (codes, zero-based positions, slice, bool mask). Applied after set_select and before display order; retains source membership for selected queries. |
| `set_select` | `None` | None or selector for existing source sets. Calls subset_sets, recomputing bit meanings/counts; fails if outside identities are unknown. |
| `kwargs` | `Optional keywords` | Supported Heatmap constructor options: dimensions, names/labels, annotations, splits/gaps, cell_fun and an added layer_fun. UpSet draws native marks first, then the custom layer. It owns its binary palette/range, disables clustering/z-score and rejects mean compression. Explicit top_annotation/right_annotation=None suppresses those defaults. Supplying left_annotation suppresses an unspecified right default and defaults row labels to the right. No arbitrary unknown options. |

- `combination_matrix` (Result attribute). Source combination provenance. Use upset_source_matrix for an independent copy.
- `combination_sizes` (Result attribute). Counts or interval measures ordered by displayed combination.
- `upset_colors` (Result attribute). Colour mapping keyed by displayed combination ID.
- `upset_queries` (Result attribute). Resolved highlight query metadata.

### upset_left_annotation

Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.

```python
ts.upset_left_annotation(m, gp=None, *, width_mm=None, show_annotation_name=True, annotation_name_gp=None, annotation_name_offset=1, annotation_name_rot=None, annotation_name_side=None, axis_param=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite. |
| `gp` | `None` | None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill. |
| `width_mm` | `None` | None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres. |
| `show_annotation_name` | `True` | Boolean label visibility. |
| `annotation_name_gp` | `None` | None/native text style; fontsize points, col, fontface/fontfamily per collection contract. |
| `annotation_name_offset` | `1` | Nonnegative label distance in millimetres. |
| `annotation_name_rot` | `None` | None/native default or finite angle in degrees. |
| `annotation_name_side` | `None` | None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout. |
| `axis_param` | `None` | None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale. |
| `kwargs` | `Optional keywords` | Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation. |

### upset_right_annotation

Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.

```python
ts.upset_right_annotation(m, gp=None, *, width_mm=None, show_annotation_name=True, annotation_name_gp=None, annotation_name_offset=1, annotation_name_rot=None, annotation_name_side=None, axis_param=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite. |
| `gp` | `None` | None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill. |
| `width_mm` | `None` | None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres. |
| `show_annotation_name` | `True` | Boolean label visibility. |
| `annotation_name_gp` | `None` | None/native text style; fontsize points, col, fontface/fontfamily per collection contract. |
| `annotation_name_offset` | `1` | Nonnegative label distance in millimetres. |
| `annotation_name_rot` | `None` | None/native default or finite angle in degrees. |
| `annotation_name_side` | `None` | None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout. |
| `axis_param` | `None` | None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale. |
| `kwargs` | `Optional keywords` | Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation. |

### upset_source_matrix

Return a deep independent copy of the supplied combination provenance, preserving original bit identities after display-only editing.

```python
ts.upset_source_matrix(plot)
```

Independent source-provenance copy; displayed membership is plot.df.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `plot` | `Required` | A native UpSet heatmap; another plot kind raises TypeError. plot.df describes the displayed bit field, while this helper returns source semantics. |

### upset_top_annotation

Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.

```python
ts.upset_top_annotation(m, gp=None, *, height_mm=None, show_annotation_name=True, annotation_name_gp=None, annotation_name_offset=1, annotation_name_rot=None, annotation_name_side=None, axis_param=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite. |
| `gp` | `None` | None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill. |
| `height_mm` | `None` | None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres. |
| `show_annotation_name` | `True` | Boolean label visibility. |
| `annotation_name_gp` | `None` | None/native text style; fontsize points, col, fontface/fontfamily per collection contract. |
| `annotation_name_offset` | `1` | Nonnegative label distance in millimetres. |
| `annotation_name_rot` | `None` | None/native default or finite angle in degrees. |
| `annotation_name_side` | `None` | None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout. |
| `axis_param` | `None` | None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale. |
| `kwargs` | `Optional keywords` | Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation. |

## Distributions and projected 3D

### bar3D

Write one or several shaded front/side/cap prisms into a native sink. Geometry uses pixels and NumPy broadcasting.

```python
ts.bar3D(sink, x, y, width, height, depth=4, fill='steelblue', *, theta=None, col=None)
```

Draw broadcast signed prisms in canvas pixels; optional angle in degrees.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | `Required` | Native writer exposing write(SVG primitive text); ordinary layer/cell callbacks receive a compatible sink. Return value is None. The function alone does not create a page or file. |
| `x` | `Required` | Front-face left edge in canvas pixels, scalar or NumPy-broadcastable numeric array. Not a bottom-face centre or relative plot fraction. |
| `y` | `Required` | Front baseline in downward-positive canvas pixels; scalar or broadcastable array. |
| `width` | `Required` | Nonnegative front width in pixels, broadcastable with other geometry. |
| `height` | `Required` | Finite signed front height in pixels. Positive rises from baseline; negative extends below. Zero has a flat cap footprint. No data normalization is performed here. |
| `depth` | `4` | Nonnegative footprint-depth length in pixels, scalar or broadcastable; default4. No automatic cell/page clipping. |
| `fill` | `'steelblue'` | Native scalar colour (including one RGB tuple) or a flat colour sequence with one entry per final broadcast bar. Order is NumPy row-major flattening. Front uses original RGB, side .7 times RGB, cap1.2 times RGB with clipping to0..255. |
| `theta` | `None` | None uses dx=depth/dy=.6*depth; otherwise finite scalar or broadcastable angle array with all entries in[0,90] degrees. Angle arrays participate in full geometry broadcasting. |
| `col` | `None` | None omits outlines; otherwise one native colour for face outlines. Per-bar outline vectors and a linewidth argument are not supported by this primitive. |

### densityHeatmap

Evaluate per-distribution Gaussian KDE on a shared descending support and return a native Heatmap with optional quantile and mean marks.

```python
ts.densityHeatmap(data, bins=100, range=None, name='Density', *, density_param=None, show_quantiles=False, quantile_gp=None, show_mean=False, mean_gp=None, col=None, color_space='LAB', title=None, ylab=None, max_distribution_cells=2000000, **kwargs)
```

Estimate Gaussian densities on shared support and optionally mark sample summaries.

Quantile marks span a column; the mean mark spans its central 60 percent.
Both use the finite input observations, including values outside the displayed
range. Values beyond the displayed support do not produce a mark.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty name-to-sample mapping, a numeric DataFrame (one sample column per distribution), or numeric array with columns as distributions. Nonfinite samples are removed; a distribution with no remaining finite samples fails. |
| `bins` | `100` | Positive integer default number of bins/support points. Frequency default100 bins; KDE default100 points. Explicit histogram breaks or density_param.n can override the grid, but bins must still be a positive integer. |
| `range` | `None` | None derives a shared finite range from samples; a constant sample gets native range expansion. Otherwise an explicit finite increasing (low,high) pair. Histogram derived/equally spaced edges use this range; an explicit breaks vector overrides its inclusion extent with the first/last supplied edges. Only observations within the effective edges enter histogram denominators. KDE evaluates on the chosen support without truncating input samples. |
| `name` | `'Density'` | Native heatmap name and default legend identity. Use a label reflecting count/proportion/density units. |
| `density_param` | `None` | None or dictionary: n positive support count, bw positive absolute bandwidth or bw_method accepted by scipy.stats.gaussian_kde (mutually exclusive), adjust positive finite multiplier, kernel=gaussian only. Constant/singleton data use a native Gaussian fallback. Uses the native SciPy estimator and the explicitly listed settings. |
| `show_quantiles` | `False` | Boolean, defaultFalse; draw within-range min/quartile/median/max markers for each source distribution. Quantiles are retained as metadata even when hidden. |
| `quantile_gp` | `None` | None or native col/lwd dictionary for markers; lwd is physical points. Colours/widths may cycle over the five quantiles. |
| `show_mean` | `False` | Boolean, default False. Draw an arithmetic mean marker within the displayed support. |
| `mean_gp` | `None` | None or a dictionary of col and lwd in points for the shorter mean marker. |
| `col` | `None` | None uses native palette. A native mapping/cmap/colour list follows distribution styling. Conflicts with explicit cmap. A colour list is mapped from zero to the current distribution-matrix maximum. |
| `color_space` | `'LAB'` | Native interpolation space for a colour list; default LAB. Existing explicit ColorMapping retains its own interpolation. |
| `title` | `None` | None or column-title text; conflicts with explicit column_title. |
| `ylab` | `None` | None or row-title text; conflicts with explicit row_title. |
| `max_distribution_cells` | `2000000` | Output bin/support-by-distribution cell budget, default2000000. Histogram explicit edges and inferred grids are checked. A projected histogram also has Heatmap3D.max_prisms. |
| `kwargs` | `Optional keywords` | Supported native Heatmap options. Native style defaults z_score=False and clustering off unless supplied explicitly. Frequency use_3d=True forwards projection controls to Heatmap3D. Mean compression and explicit value limits retain their native preparation effects. |

The default row order follows the descending measurement support while explicit sample clustering orders the columns.

- `distribution_means` (Result attribute). Arithmetic sample mean per distribution.
- `distribution_quantiles` (Result attribute). Estimated quantile guides when requested.
- `distribution_support` (Result attribute). Numeric support used for density evaluation.
- `distribution_value_by_id` (Result attribute). Mapping between rendered support row IDs and numeric coordinates.

### frequencyHeatmap

Construct an explicit histogram matrix, retain bin metadata and return flat or projected native Heatmap.

```python
ts.frequencyHeatmap(data, bins=100, range=None, name='Frequency', *, breaks=None, stat='count', right=None, use_3d=False, col=None, color_space='LAB', title=None, ylab=None, max_distribution_cells=2000000, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty name-to-sample mapping, a numeric DataFrame (one sample column per distribution), or numeric array with columns as distributions. Nonfinite samples are removed; a distribution with no remaining finite samples fails. |
| `bins` | `100` | Positive integer default number of bins/support points. Frequency default100 bins; KDE default100 points. Explicit histogram breaks or density_param.n can override the grid, but bins must still be a positive integer. |
| `range` | `None` | None derives a shared finite range from samples; a constant sample gets native range expansion. Otherwise an explicit finite increasing (low,high) pair. Histogram derived/equally spaced edges use this range; an explicit breaks vector overrides its inclusion extent with the first/last supplied edges. Only observations within the effective edges enter histogram denominators. KDE evaluates on the chosen support without truncating input samples. |
| `name` | `'Frequency'` | Native heatmap name and default legend identity. Use a label reflecting count/proportion/density units. |
| `breaks` | `None` | None uses equally spaced bins over range. Positive integer selects a bin count; a supported NumPy bin-rule string infers edges; an explicit finite strictly increasing vector defines edges and overrides range for sample inclusion. Bins are displayed in descending support order. |
| `stat` | `'count'` | count, proportion or density. Proportion divides by the number of included samples in each distribution (denominator at least1 for empty in-range samples). Density also divides by the actual bin width. Sums of densities need not equal1; width-weighted integrals do when samples are included. |
| `right` | `None` | None means False for default bins, True when breaks is supplied. True assigns interior edge values to the preceding bin; False to the following bin. Both retain the exact lowest/highest endpoints in the first/last bin. |
| `use_3d` | `False` | Boolean; False returns the flat frequency field, True returns projected prisms over the identical constructed numeric matrix. Projection is static. |
| `col` | `None` | None uses native palette. A native mapping/cmap/colour list follows distribution styling. Conflicts with explicit cmap. A colour list is mapped from zero to the current distribution-matrix maximum. |
| `color_space` | `'LAB'` | Native interpolation space for a colour list; default LAB. Existing explicit ColorMapping retains its own interpolation. |
| `title` | `None` | None or column-title text; conflicts with explicit column_title. |
| `ylab` | `None` | None or row-title text; conflicts with explicit row_title. |
| `max_distribution_cells` | `2000000` | Output bin/support-by-distribution cell budget, default2000000. Histogram explicit edges and inferred grids are checked. A projected histogram also has Heatmap3D.max_prisms. |
| `kwargs` | `Optional keywords` | Supported native Heatmap options. Native style defaults z_score=False and clustering off unless supplied explicitly. Frequency use_3d=True forwards projection controls to Heatmap3D. Mean compression and explicit value limits retain their native preparation effects. |

The default row order follows the descending histogram support. Supply explicit ordering options when another order is intended.

- `distribution_stat` (Result attribute). Requested count or normalized frequency statistic.
- `distribution_value_by_id` (Result attribute). Mapping between histogram row IDs and bin centres.

### Heatmap3D

Return a native Heatmap with projected prism faces over its resolved numeric matrix. It retains ordinary copy/subset/rename/composition support.

```python
ts.Heatmap3D(matrix, depth=0.15, bar_width=0.6, bar_height=0.7, *, bar_rel_width=None, bar_rel_height=None, bar_angle=None, bar_max_length=None, max_prisms=100000, base_color=None, **kwargs)
```

Own projected prisms, with optional physical length and angle controls.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `Required` | Nonempty finite nonnegative 2D numeric array/DataFrame. IDs follow Heatmap uniqueness rules. Negative, missing or infinite source values fail; drawing/export also rejects nonfinite or negative prepared values, including those introduced by explicit value limits. The primitive bar3D has a separate signed-height contract. |
| `depth` | `0.15` | Finite fraction in [0,.4] multiplying the smaller cell dimension. Projection reduces it further when needed to fit horizontal clearance. It is a footprint depth, not a data-valued height. |
| `bar_width` | `0.6` | Front-face width fraction in (0,1], default .6. Full width can leave no room for visible projected depth. |
| `bar_height` | `0.7` | Maximum front-height allocation fraction in (0,1], default .7. Projection clearance can reduce the available allocation. bar_max_length overrides this allocation. |
| `bar_rel_width` | `None` | None or width fraction in (0,1]; when present overrides bar_width. |
| `bar_rel_height` | `None` | None or height fraction in (0,1]; when present overrides bar_height. |
| `bar_angle` | `None` | None uses dx=depth and dy=.6*depth. Otherwise finite scalar degrees in [0,90], with dx=depth*cos(angle), dy=depth*sin(angle). This is a fixed projection direction, not camera rotation. |
| `bar_max_length` | `None` | None uses relative allocation. Otherwise positive finite millimetres for the maximum nonzero front height. Requested length must fit the cell after depth projection, otherwise drawing/export raises ValueError. Each resolved view normalizes to its own prepared maximum. |
| `max_prisms` | `100000` | Positive integer input-cell budget, default100000. Checked before constructing the scene; numerical compression does not bypass this input budget. |
| `base_color` | `None` | None preserves the ordinary value-coloured matrix base. An explicit native colour, e.g. white, fills the complete body field before faces, including split-gap areas. Earlier grids/body borders may be covered; add a post-layout border if needed. Does not change numbers, colours on prism faces or legends. |
| `kwargs` | `Optional keywords` | Supported Heatmap settings, including col/name, physical body dimensions, DPI, labels, clustering, named splits/gaps, annotations and composition. z_score defaults False and explicit True is rejected. Row/column dendrograms default hidden without disabling clustering. row_names_side defaults left. layer_fun is appended after faces; cell_fun follows the ordinary native callback order. Unknown options fail. |

## Genomic and signal profiles

### bin_genome

Tile explicitly supplied chromosome lengths into coordinate windows.

```python
ts.bin_genome(chrom_sizes, bins=2000, bin_size=None, *, coordinates='zero_based_half_open', chrom_order=None, assembly=None)
```

Tile explicitly supplied chromosome lengths into coordinate windows.

``chrom_sizes`` is an insertion-ordered mapping or two-column DataFrame.
Assembly-name lookup is intentionally unsupported: no network or mutable
global genome state is used. Last bins are clipped to chromosome length.
The default coordinates are zero-based and half-open.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `chrom_sizes` | `Required` | Chromosome-name-to-length mapping, or an equivalent table. |
| `bins` | `2000` | Requested bin count or bin width, subject to the operation's binning rules. |
| `bin_size` | `None` | Requested bin count or bin width, subject to the operation's binning rules. |
| `coordinates` | `'zero_based_half_open'` | Coordinate representation: zero_based_half_open or one_based_closed. |
| `chrom_order` | `None` | Explicit chromosome order to use in grouping or binning. |
| `assembly` | `None` | Optional reference assembly label used to check coordinate compatibility. |

### convert_intervals

Copy and validate ranges, retaining row order and extra value columns.

```python
ts.convert_intervals(frame, *, coordinates='zero_based_half_open', output_coordinates='zero_based_half_open', strand_policy='ignore', chrom_order=None, assembly=None)
```

Copy and validate ranges, retaining row order and extra value columns.

No chromosome input uses the explicit synthetic lane ``__ranges__`` (IRanges
equivalent). In separate mode missing strand is ``*``; +, -, * are distinct
lanes, with no wildcard overlap. Assembly is a checked label, never inferred
or lifted. Returned attrs declare coordinates, assembly, strand and order.
Metadata describing a conflicting input coordinate system is rejected.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `frame` | `Required` | Interval DataFrame with chromosome, start and end columns and optional strand. |
| `coordinates` | `'zero_based_half_open'` | Coordinate representation: zero_based_half_open or one_based_closed. |
| `output_coordinates` | `'zero_based_half_open'` | Coordinate representation: zero_based_half_open or one_based_closed. |
| `strand_policy` | `'ignore'` | Strand filtering or alignment policy for interval operations. |
| `chrom_order` | `None` | Explicit chromosome order to use in grouping or binning. |
| `assembly` | `None` | Optional reference assembly label used to check coordinate compatibility. |

### normalize_genomic_signals_to_bins

Aggregate interval overlaps into an explicitly supplied window DataFrame.

```python
ts.normalize_genomic_signals_to_bins(gr, value=None, *, value_column=None, method='weighted', empty_value=nan, window=None, coordinates='zero_based_half_open', window_coordinates='zero_based_half_open', strand_policy='ignore', assembly=None)
```

Aggregate interval overlaps into an explicitly supplied window DataFrame.

``weighted`` averages by overlap width; overlapping signals count separately.
``absolute`` averages records. ``w0`` blends the weighted mean across the
union-covered fraction with ``empty_value`` across uncovered bases. Categorical
signals select the label with greatest total overlap (lexical tie break).
With no values, the default returns overlap booleans. Use method='coverage'
without values for a 'coverage' column of union-covered fractions in [0, 1],
with 0 for windows without overlaps. A callable receives (values,widths,bin_width).
Signals/windows may be one-based closed via ``coordinates``/``window_coordinates``.
Separate strand mode matches +, -, * literally; default ignores strand. Runtime is O(windows * signals per chromosome).

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `gr` | `Required` | Signal interval DataFrame with chromosome, start, end and values or an explicit value vector. |
| `value` | `None` | Value to convert, test or apply in the units described by this operation. |
| `value_column` | `None` | Column containing the signal values. |
| `method` | `'weighted'` | Method name selected from the algorithms supported by the operation. |
| `empty_value` | `nan` | Value emitted for a target window with no contributing values. |
| `window` | `None` | Target interval/bin table that receives the summarized values. |
| `coordinates` | `'zero_based_half_open'` | Coordinate representation: zero_based_half_open or one_based_closed. |
| `window_coordinates` | `'zero_based_half_open'` | Coordinate representation: zero_based_half_open or one_based_closed. |
| `strand_policy` | `'ignore'` | Strand filtering or alignment policy for interval operations. |
| `assembly` | `None` | Optional reference assembly label used to check coordinate compatibility. |

### prepare_signal_heatmap

Prepare matching region-by-bin matrices and their group mean profiles.

```python
ts.prepare_signal_heatmap(signals, *, positions=None, row_groups=None, group_order=None, row_order=None, order_by=None, decreasing=True, cluster=None, n_clusters=3, standardize=False, random_state=0)
```

Prepare matching region-by-bin matrices and their group mean profiles.

``signals`` maps panel names to dense finite numeric DataFrames or 2D arrays.
Named rows align by ID, with no bin-column reordering. ``positions`` gives
strictly increasing, equally spaced bin centres; omitted values are 0..n-1.
``row_groups`` is an ID-indexed Series/mapping or labels in first-panel order.
Within each group the input order is retained, unless ``order_by`` selects
panel names whose region bin-means define a stable intensity order.

``cluster='kmeans'`` groups those same region-by-panel mean signals, using
n_init=10 and random_state=0 by default. It does not cluster bin shapes.
``standardize`` applies population z-scores to summary columns only (constant
columns become zero); it never normalizes the displayed signal or profiles.
Existing groups and clustering are mutually exclusive. Explicit ``row_order``
cannot be combined with sorting/clustering and must keep groups contiguous.
Group order defaults to first appearance, or cluster mean intensity descending.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `signals` | `Required` | Name-to-matrix mapping. Matrices contain finite numeric regions × bins, with identical ordered bin IDs and the same region IDs. |
| `positions` | `None` | Increasing, evenly spaced finite bin centres. Defaults to zero-based bin numbers. |
| `row_groups` | `None` | Region-ID-to-group mapping, Series or vector in first-panel order. |
| `group_order` | `None` | Optional order containing every group exactly once. |
| `row_order` | `None` | Explicit region IDs or zero-based permutation, grouped contiguously. Excludes order_by and cluster. |
| `order_by` | `None` | Single panel name or panel names used for sorting by region-level bin means. |
| `decreasing` | `True` | Sort the selected region means in descending order when True. |
| `cluster` | `None` | None uses supplied groups. kmeans uses region-by-panel arithmetic means to generate labels. |
| `n_clusters` | `3` | Positive K-means group count. |
| `standardize` | `False` | Apply population z-score to summary columns for ordering/clustering. Displayed signals retain original units. |
| `random_state` | `0` | Integer random seed for repeatable stochastic preparation. |

### SignalHeatmap

Native aligned signal heatmaps with group mean profiles above each panel.

```python
ts.SignalHeatmap(signals, *, palettes='Reds', color_limits=None, shared_color_scale=False, profile_limits=None, shared_profile_scale=False, group_colors=None, show_profiles=True, profile_height_mm=20, panel_width_mm=35, height_mm=140, gap_mm=4, position_unit='', **kwargs)
```

Native aligned signal heatmaps with group mean profiles above each panel.

Accept a :class:`SignalHeatmapData` or raw signals; raw input also accepts
prepare_signal_heatmap's keyword options. Preparation options are rejected
for an existing prepared result. ``prepared`` exposes the reusable snapshot.

``palettes`` is a Heatmap palette or an exact panel-name mapping of palettes.
``color_limits`` and ``profile_limits`` accept None (automatic), a finite
(low, high) pair, or an exact panel-name mapping. Automatic heatmap limits
use original matrix extrema; automatic profile limits include zero. Constant
domains receive symmetric padding. Each shared_*_scale independently uses
the union of the corresponding panel limits, including explicit limits.
Changing limits clips only the display, never the signal/profile data.

``group_colors`` maps every group to a color; omitted colors are generated
deterministically. A group stripe/legend on the first panel matches curves.
Sizes are mm. Position labels show first/middle/last bin centres and an
optional unit suffix; omitted positions denote zero-based bin numbers.
Remaining kwargs are native Heatmap appearance options, such as dpi,
render_backend, font_family, legend controls and side annotations. Controls
that regroup, normalize, filter or reorder prepared values are rejected.
SVG/PNG/PDF, save() and draw() use the existing native HeatmapList path.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `signals` | `Required` | SignalHeatmapData or a raw name-to-matrix mapping accepted by prepare_signal_heatmap. |
| `palettes` | `'Reds'` | Colour palette, or a complete name-to-palette mapping for multiple panels. |
| `color_limits` | `None` | None for automatic limits, a (low, high) pair, or a complete panel-name-to-range mapping. |
| `shared_color_scale` | `False` | Share the union of panel ranges for the selected scale. |
| `profile_limits` | `None` | None for automatic limits, a (low, high) pair, or a complete panel-name-to-range mapping. |
| `shared_profile_scale` | `False` | Share the union of panel ranges for the selected scale. |
| `group_colors` | `None` | Complete mapping of prepared group names to native colours. |
| `show_profiles` | `True` | Display the arithmetic group mean profiles above the heatmap panels. |
| `profile_height_mm` | `20` | Height of the profile band in millimetres. |
| `panel_width_mm` | `35` | Width of each heatmap body in millimetres. |
| `height_mm` | `140` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `gap_mm` | `4` | Nonnegative spacing in millimetres between adjacent elements. |
| `position_unit` | `''` | Optional unit suffix for the printed position labels, for example kb. Values are displayed as supplied. |
| `kwargs` | `Optional keywords` | Native Heatmap appearance options. Raw inputs can also pass preparation controls. Settings that contradict a prepared snapshot are rejected. |

All panels share the prepared region order and render bins in the supplied order. Use a new prepare_signal_heatmap call to change grouping, positions or order.

Inherited methods and attributes are documented under `HeatmapList`.

`SignalHeatmap.__add__` → `HeatmapList.__add__`, `SignalHeatmap.__getitem__` → `HeatmapList.__getitem__`, `SignalHeatmap.__len__` → `HeatmapList.__len__`, `SignalHeatmap.__or__` → `HeatmapList.__or__`, `SignalHeatmap.save` → `HeatmapList.save`

- `color_limits` (Instance attribute). None for automatic limits, a (low, high) pair, or a complete panel-name-to-range mapping.
- `group_colors` (Instance attribute). Complete mapping of prepared group names to native colours.
- `prepared` (Instance attribute). Reusable SignalHeatmapData snapshot.
- `profile_limits` (Instance attribute). None for automatic limits, a (low, high) pair, or a complete panel-name-to-range mapping.

### SignalHeatmapData

Owned preparation result returned by :func:`prepare_signal_heatmap`.

```python
ts.SignalHeatmapData(matrices, positions, groups, order, group_order, profiles, summary_values, report)
```

Owned preparation result returned by :func:`prepare_signal_heatmap`.

Public data properties return copies. Matrices and summary_values retain
first-panel input row order; row_order describes the display permutation.
Profiles have bins in rows and group_order in columns. This is an in-memory
dense snapshot, not a disk cache or a sparse/backed matrix adapter.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrices` | `Required` | Named, aligned region-by-bin value tables. |
| `positions` | `Required` | Numeric position of each bin centre. |
| `groups` | `Required` | Group labels for the aligned items. |
| `order` | `Required` | Zero-based permutation of the corresponding items. |
| `group_order` | `Required` | Group labels in the desired display order. |
| `profiles` | `Required` | Named bin-by-group arithmetic mean profile tables. |
| `summary_values` | `Required` | Region-by-panel matrix of bin means. |
| `report` | `Required` | Structured diagnostics and provenance produced or supplied with the result. |

- `group_order` (Read-only property). Displayed group names in order.
- `matrices` (Read-only property). Copied name-to-DataFrame mapping of the aligned signal matrices.
- `positions` (Read-only property). Copy of the ordered bin centres.
- `profiles` (Read-only property). Copy of the bin-by-group mean signal tables.
- `report` (Read-only property). Copied preparation inputs and decisions.
- `row_groups` (Read-only property). Copy of the ID-indexed group labels.
- `row_order` (Read-only property). Displayed region IDs in order.
- `summary_values` (Read-only property). Copy of the arithmetic bin means per region and panel.

## Matrix sources and single-cell data

### aggregate_groups

Arithmetic mean and fraction(value > threshold), including sparse zeros.

```python
ts.aggregate_groups(source, groups, *, detection_threshold=0.0, group_order=None, max_bytes=268435456)
```

Arithmetic mean and fraction(value > threshold), including sparse zeros.

Every selected cell is in the denominator. Nonfinite expression and missing
labels fail explicitly; nothing is log transformed or imputed here. The
budget is a conservative numeric payload/workspace estimate, not an RSS cap.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `source` | `Required` | Input matrix source or other supported source data, aligned to its supplied item IDs. |
| `groups` | `Required` | Group labels for the aligned items. |
| `detection_threshold` | `0.0` | Count a finite value as detected when it is strictly above this threshold. |
| `group_order` | `None` | Group labels in the desired display order. |
| `max_bytes` | `268435456` | Byte budget for the operation's accounted workspace or payload. |

### as_matrix_source

Adapt a numeric ndarray, DataFrame or SciPy sparse array/matrix.

```python
ts.as_matrix_source(data, *, row_names=None, column_names=None, block_bytes=8388608, dtype=None)
```

Adapt a numeric ndarray, DataFrame or SciPy sparse array/matrix.

Sparse formats without Cartesian indexing (COO, DIA and BSR) are
converted once to independent CSR storage without densifying.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Input values accepted by the operation, keeping the documented item or bin alignment. |
| `row_names` | `None` | Explicit stable labels for the matrix source's rows or columns. |
| `column_names` | `None` | Explicit stable labels for the matrix source's rows or columns. |
| `block_bytes` | `8388608` | Maximum block payload size in bytes. |
| `dtype` | `None` | Numeric data type for returned or retained values. |

### CellClusteringResult

Keep cell IDs, cluster labels and algorithm evidence together.

```python
ts.CellClusteringResult(labels: pandas.Series, report: dict, linkage: object = None) -> None
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `labels` (pandas.Series) | `Required` | One label per item or tick in the corresponding input order. |
| `report` (dict) | `Required` | Structured diagnostics and provenance produced or supplied with the result. |
| `linkage` (object) | `None` | SciPy-format linkage array with one row per merge. |

- `labels` (Data field). One label per item or tick in the corresponding input order.
- `linkage` (Data field). SciPy-format linkage array with one row per merge.
- `report` (Data field). Structured diagnostics and provenance produced or supplied with the result.

#### CellClusteringResult.as_algorithm_result

Copy this identity-bound partition into the common extension contract.

```python
CellClusteringResult.as_algorithm_result(self)
```

### cluster_cells

Explicit CPU community detection with no implicit expression/reduction step.

```python
ts.cluster_cells(graph=None, *, embedding=None, cell_ids=None, method='leiden', resolution=1.0, random_state=0, n_neighbors=15, symmetrize=None, max_bytes=268435456)
```

Explicit CPU community detection with no implicit expression/reduction step.

Leiden: weighted RBConfiguration partition via leidenalg/igraph, two
iterations. Louvain: NetworkX weighted modularity. Labels are communities,
not a hierarchy; no dendrogram is manufactured. Cross-version bitwise
reproducibility and a total-RSS memory guarantee are not implied.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `graph` | `None` | Square adjacency matrix with one row and column per cell. |
| `embedding` | `None` | Finite numeric cell-by-component embedding. |
| `cell_ids` | `None` | Unique item identifiers in source order. |
| `method` | `'leiden'` | Method name selected from the algorithms supported by the operation. |
| `resolution` | `1.0` | Positive community-detection resolution. |
| `random_state` | `0` | Integer random seed for repeatable stochastic preparation. |
| `n_neighbors` | `15` | Number of neighbours used to construct a graph from the supplied embedding. |
| `symmetrize` | `None` | Policy for resolving directed weights into an undirected graph. |
| `max_bytes` | `268435456` | Byte budget for the operation's accounted workspace or payload. |

### DotHeatmap

Two numeric matrices on the existing Heatmap layout and export sinks.

```python
ts.DotHeatmap(color_values, size_values, *, size_max=1.0, dot_max_fraction=0.9, dot_edge_color='black', dot_edge_width=0.5, size_legend_title='Size', show_size_legend=True, max_dot_cells=100000, dot_max_size_mm=4.0, **kwargs)
```

Two numeric matrices on the existing Heatmap layout and export sinks.

Circle area is size/size_max of the maximum mark area; zero is absent.
A DataFrame's size IDs may be permuted but must match colour IDs exactly.
Use ``from_table`` for long-form data with category-specific marker shapes.
With no explicit config, colour z-scoring and clustering default to False.
Explicit config/kwargs retain the existing numerical semantics. Mean
compression, categorical colours, legacy style are not
dot modes. Aggregate cell data first with aggregate_groups/H5Data.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `color_values` | `Required` | Item-aligned numeric matrix encoded by dot colour. |
| `size_values` | `Required` | Item-aligned nonnegative matrix encoded by dot area. |
| `size_max` | `1.0` | Upper size-domain value for mapping areas. |
| `dot_max_fraction` | `0.9` | Maximum dot diameter as a fraction of the available cell size. |
| `dot_edge_color` | `'black'` | Dot outline colour or stroke width. |
| `dot_edge_width` | `0.5` | Dot outline colour or stroke width. |
| `size_legend_title` | `'Size'` | Printed title of the dot-size key. |
| `show_size_legend` | `True` | Whether to display the dot-size key. |
| `max_dot_cells` | `100000` | Maximum total dot matrix cell count. |
| `dot_max_size_mm` | `4.0` | Optional maximum dot diameter in millimetres. |
| `kwargs` | `Optional keywords` | Native Heatmap appearance settings and the options compatible with aligned colour and size data. |

Inherited methods and attributes are documented under `Heatmap`, `ClusterMapPlotter`.

`DotHeatmap.__add__` → `Heatmap.__add__`, `DotHeatmap.__getitem__` → `Heatmap.__getitem__`, `DotHeatmap.__or__` → `Heatmap.__or__`, `DotHeatmap.from_source` → `ClusterMapPlotter.from_source`, `DotHeatmap.save` → `ClusterMapPlotter.save`, `DotHeatmap.show` → `ClusterMapPlotter.show`, `DotHeatmap.to_matplotlib` → `ClusterMapPlotter.to_matplotlib`

- `dot_edge_color` (Instance attribute). Dot outline colour or stroke width.
- `dot_edge_width` (Instance attribute). Dot outline colour or stroke width.
- `dot_max_fraction` (Instance attribute). Maximum dot diameter as a fraction of the available cell size.
- `dot_max_size_mm` (Instance attribute). Optional maximum dot diameter in millimetres.
- `max_dot_cells` (Instance attribute). Maximum total dot matrix cell count.
- `show_size_legend` (Instance attribute). Whether to display the dot-size key.
- `size_legend_title` (Instance attribute). Printed title of the dot-size key.
- `size_max` (Instance attribute). Upper size-domain value for mapping areas.
- `size_values` (Instance attribute). Item-aligned nonnegative matrix encoded by dot area.

#### DotHeatmap.from_table

Build a dot heatmap from one record per row and column pair.

```python
DotHeatmap.from_table(data, *, row, column, color, size, category, markers, marker_legend_title='Category', max_dot_cells=100000, **kwargs)
```

Build a dot heatmap from one record per row and column pair.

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

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | `Required` | Nonempty long-form pandas DataFrame with unique column names. |
| `row` | `Required` | Column holding row IDs, in first-appearance order by default. |
| `column` | `Required` | Column holding column IDs, in first-appearance order by default. |
| `color` | `Required` | Numeric colour column. An absent pair uses the nearest observed median for preparation. |
| `size` | `Required` | Numeric area column in [0, size_max]. Zero and absent pairs leave blank cells. |
| `category` | `Required` | Column holding the nonmissing category for each pair. |
| `markers` | `Required` | Map categories to circle, square, diamond, triangle or triangle_down. |
| `marker_legend_title` | `'Category'` | Title of the separate category shape legend. |
| `max_dot_cells` | `100000` | Maximum number of cells in the full row-by-column grid. |
| `kwargs` | `Optional keywords` | Other DotHeatmap options, including size_max and explicit axis ordering. |

### GroupSummary

Store feature-by-group mean expression, detection fractions and group sample counts.

```python
ts.GroupSummary(mean_expression: pandas.DataFrame, fraction_detected: pandas.DataFrame, group_sizes: pandas.Series, report: dict) -> None
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mean_expression` (pandas.DataFrame) | `Required` | Feature-by-group table of mean expression or detected fraction. |
| `fraction_detected` (pandas.DataFrame) | `Required` | Feature-by-group table of mean expression or detected fraction. |
| `group_sizes` (pandas.Series) | `Required` | Number of observations contributing to each group. |
| `report` (dict) | `Required` | Structured diagnostics and provenance produced or supplied with the result. |

- `fraction_detected` (Data field). Feature-by-group table of mean expression or detected fraction.
- `group_sizes` (Data field). Number of observations contributing to each group.
- `mean_expression` (Data field). Feature-by-group table of mean expression or detected fraction.
- `report` (Data field). Structured diagnostics and provenance produced or supplied with the result.

#### GroupSummary.dot_heatmap

Create a DotHeatmap using mean expression for colour and detection fraction for dot size.

```python
GroupSummary.dot_heatmap(self, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `kwargs` | `Optional keywords` | Style and layout options forwarded to DotHeatmap. |

### H5Data

Wraps an AnnData object (loaded from an h5ad file) and provides convenience methods for the ClusterMapPlotter pipeline.

```python
ts.H5Data(path_or_adata: 'str | Path | Any' = None, backed: 'str | None' = None) -> 'None'
```

Wraps an AnnData object (loaded from an h5ad file) and provides
convenience methods for the ClusterMapPlotter pipeline.

Parameters
----------
path_or_adata : str, Path, or anndata.AnnData
    Path to an ``.h5ad`` file, or an already-loaded ``AnnData`` object.
backed : str or None
    If ``"r"``, open the h5ad in backed (read-only, on-demand HDF5) mode.
    Ignored when *path_or_adata* is already an ``AnnData``.
    See :func:`anndata.read_h5ad` for details.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path_or_adata` (str &#124; Path &#124; Any) | `None` | Path to an ``.h5ad`` file, or an already-loaded ``AnnData`` object. |
| `backed` (str &#124; None) | `None` | If ``"r"``, open the h5ad in backed (read-only, on-demand HDF5) mode. Ignored when *path_or_adata* is already an ``AnnData``. See :func:`anndata.read_h5ad` for details. |

- `adata` (Read-only property). Underlying AnnData object.
- `expr_df` (Read-only property). The expression matrix as a **genes × cells** DataFrame (rows = genes,
columns = cells), ready to pass to :class:`~tilesig.renderer.ClusterMapPlotter`.

.. note::
    AnnData stores data as cells × genes.  This property transposes
    the matrix so that each **row** is one gene / feature.
- `gene_names` (Read-only property). Gene / variable names.
- `n_cells` (Read-only property). Number of observations (cells).
- `n_genes` (Read-only property). Number of variables (genes / features).
- `obs_columns` (Read-only property). Column names of observation metadata.
- `obs_names` (Read-only property). Cell / observation names.
- `obsm_keys` (Read-only property). Keys in ``adata.obsm`` (dimensionality reductions).
- `shape` (Read-only property). ``(n_cells, n_genes)`` — anndata convention (cells × genes).
- `var_columns` (Read-only property). Column names of variable / gene metadata.

#### H5Data.__enter__

Enter the AnnData wrapper's managed lifetime.

```python
H5Data.__enter__(self)
```

#### H5Data.__exit__

Close this wrapper on leaving the context.

```python
H5Data.__exit__(self, *args)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `args` | `Optional sequence` | Positional arguments passed by the context manager or the documented base constructor. |

#### H5Data.aggregate_groups

Blockwise means/detection fractions; groupby is an obs key or labels.

```python
H5Data.aggregate_groups(self, groupby, *, matrix='X', layer=None, genes=None, cells=None, block_bytes=8388608, dtype=<class 'numpy.float64'>, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `groupby` | `Required` | Observation metadata key or explicit labels aligned to cells. |
| `matrix` | `'X'` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `layer` | `None` | Name of the AnnData layer when the expression selector is layer. |
| `genes` | `None` | Optional feature IDs or zero-based positions to include. |
| `cells` | `None` | Optional cell IDs or zero-based positions to include. |
| `block_bytes` | `8388608` | Maximum block payload size in bytes. |
| `dtype` | `float64` | Numeric data type for returned or retained values. |
| `kwargs` | `Optional keywords` | Group aggregation controls such as detection_threshold, group_order and max_bytes. |

#### H5Data.cell_graph

Return a budgeted CSR copy of an existing observation graph.

```python
H5Data.cell_graph(self, key, *, max_bytes=268435456)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `key` | `Required` | Exact key in the selected collection or source. |
| `max_bytes` | `268435456` | Byte budget for the operation's accounted workspace or payload. |

#### H5Data.close

Release this wrapper; close only a backing file opened by it.

```python
H5Data.close(self) -> 'None'
```

Release this wrapper; close only a backing file opened by it.

A caller-provided AnnData/file is borrowed and remains usable by its owner.
Dependent MatrixSource views are invalid after this wrapper is closed.

#### H5Data.cluster_cells

Explicit graph/embedding selection; return labels without editing obs.

```python
H5Data.cluster_cells(self, *, graph_key=None, embedding_key=None, **kwargs)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `graph_key` | `None` | Key in adata.obsp or adata.obsm, respectively. |
| `embedding_key` | `None` | Key in adata.obsp or adata.obsm, respectively. |
| `kwargs` | `Optional keywords` | Cell clustering controls forwarded to cluster_cells. |

#### H5Data.matrix_source

Lazy genes x cells source from explicit X, layer or raw selection.

```python
H5Data.matrix_source(self, *, matrix='X', layer=None, genes=None, cells=None, block_bytes=8388608, dtype=<class 'numpy.float32'>)
```

Lazy genes x cells source from explicit X, layer or raw selection.

Unlike expr_df this never materializes the full backed/sparse X. Close
the source view independently; closing/replacing H5Data invalidates reads.
A caller-provided AnnData file remains owned by the caller.

Select a layer with matrix='layer', layer='counts', or raw with
matrix='raw'. Raw retains its own var axis. genes/cells accept unique
IDs or zero-based positions. External storage must remain stable until
the last read. In-place edits to caller arrays are visible to later
reads; replacing the selected slot invalidates the source.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | `'X'` | Expression selector: X, layer or raw. Specify layer when selecting a named layer. |
| `layer` | `None` | Name of the AnnData layer when the expression selector is layer. |
| `genes` | `None` | Optional feature names or indices for the matrix source's row axis. |
| `cells` | `None` | Optional observation names or indices for the matrix source's column axis. |
| `block_bytes` | `8388608` | Maximum block payload size in bytes. |
| `dtype` | `float32` | Numeric data type for returned or retained values. |

#### H5Data.obs

Return observation (cell) metadata.

```python
H5Data.obs(self, column: 'str | list[str] | None' = None) -> 'pd.DataFrame | pd.Series'
```

Return observation (cell) metadata.

Parameters
----------
column : str or list of str, optional
    One or more column names from :attr:`obs_columns`.  If None,
    the full ``DataFrame`` is returned.

Returns
-------
pd.DataFrame or pd.Series

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `column` (str &#124; list[str] &#124; None) | `None` | One or more column names from :attr:`obs_columns`.  If None, the full ``DataFrame`` is returned. |

#### H5Data.obs_annotation

Create a :class:`~tilesig.annotation.SimpleAnnotation` from an ``obs`` (cell metadata) column.  The annotation is aligned to **columns** of the heatmap (cells / samples); use ``side="top"`` or ``side="bottom"``.

```python
H5Data.obs_annotation(self, column: 'str', colors: 'dict | None' = None, palette_key: 'str | None' = None, **kwargs) -> 'SimpleAnnotation'
```

Create a :class:`~tilesig.annotation.SimpleAnnotation` from an
``obs`` (cell metadata) column.  The annotation is aligned to **columns**
of the heatmap (cells / samples); use ``side="top"`` or ``side="bottom"``.

Parameters
----------
column : str
    Name of an ``obs`` column (e.g. ``"cell_type"``, ``"batch"``).
colors : dict, optional
    Manual colour mapping ``{category: hex_or_name}``.
palette_key : str, optional
    Key in ``adata.uns`` that holds a colour mapping (e.g.
    ``"cell_type_colors"``).  The value must be a list or array of
    hex colour strings aligned to the categories in ``column``.
    Ignored when *colors* is given explicitly.
**kwargs
    Passed through to :class:`~tilesig.annotation.SimpleAnnotation`
    (e.g. ``side``, ``height``, ``fontsize``, ``label``, ``cmap``).

Returns
-------
SimpleAnnotation

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `column` (str) | `Required` | Name of an ``obs`` column (e.g. ``"cell_type"``, ``"batch"``). |
| `colors` (dict &#124; None) | `None` | Manual colour mapping ``{category: hex_or_name}``. |
| `palette_key` (str &#124; None) | `None` | Key in ``adata.uns`` that holds a colour mapping (e.g. ``"cell_type_colors"``).  The value must be a list or array of hex colour strings aligned to the categories in ``column``. Ignored when *colors* is given explicitly. |
| `kwargs` | `Optional keywords` | Additional SimpleAnnotation settings for observation metadata. |

#### H5Data.obsm

Return an embedding from ``adata.obsm`` as a DataFrame.

```python
H5Data.obsm(self, key: 'str') -> 'pd.DataFrame'
```

Return an embedding from ``adata.obsm`` as a DataFrame.

Parameters
----------
key : str
    e.g. ``"X_pca"``, ``"X_umap"``.

Returns
-------
pd.DataFrame
    Indexed by cell names.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `key` (str) | `Required` | e.g. ``"X_pca"``, ``"X_umap"``. |

#### H5Data.subset

Subset or sample cells and/or genes, **in-place** by default.

```python
H5Data.subset(self, *, n_cells: 'int | None' = None, n_genes: 'int | None' = None, genes: 'list[str] | None' = None, hv_genes: 'int | None' = None, cell_subset: 'list[str] | pd.Index | None' = None, gene_subset: 'list[str] | pd.Index | None' = None, random_seed: 'int' = 42, inplace: 'bool' = True, max_subset_bytes: 'int | None' = None, block_bytes: 'int' = 8388608) -> 'H5Data | None'
```

Subset or sample cells and/or genes, **in-place** by default.

Parameters
----------
n_cells : int, optional
    Randomly sample *n_cells* cells (without replacement).
n_genes : int, optional
    Take the first *n_genes* genes (sorted by mean expression descending).
    Ignored when *hv_genes* is given.
genes : list of str, optional
    Explicit list of gene names to select (intersection with available
    genes). When given, *n_genes* and *hv_genes* are ignored.
hv_genes : int, optional
    Select top *hv_genes* highly-variable genes using ``var.mean_counts``
    or ``var.log1p_mean_counts``.  Falls back to ``var.n_cells``.
cell_subset : list of str or pd.Index, optional
    Exact cell names to keep.
gene_subset : list of str or pd.Index, optional
    Exact gene names to keep.
random_seed : int
    Seed for random cell sampling.
inplace : bool
    If True (default), modify this object in-place.  If False, return
    a new :class:`H5Data` with an independent subsetted AnnData.
max_subset_bytes : int or None
    Copied-array/metadata payload budget in bytes. None uses256MiB for
    backed input; in-memory input keeps its existing unguarded copy
    behavior unless a budget is explicitly supplied. This is not a
    process-RSS limit. Backed ranking workspace is also preflighted.
block_bytes : int
    Maximum individual numeric HDF5 read, default8MiB (minimum64bytes).
    AnnData's preloaded metadata and HDF5 caches are outside this limit.

Notes
-----
Backed selections become independent in-memory AnnData objects; sparse
CSR/CSC and stored dtype are preserved. Both axes are selected before
copying. All aligned metadata/layers/raw are retained; raw keeps its full
original feature axis and contributes to the budget. Oversized copies
raise MemoryError; use matrix_source().subset(...) for a lazy view.
In-place success closes an original file opened by this wrapper and
invalidates its old MatrixSource views. Borrowed AnnData files are never
closed here. Failed selection/copy leaves this object/file unchanged.
An in-place call with no effective selection remains a no-op.

Returns
-------
H5Data or None
    New object when *inplace=False*, otherwise None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `n_cells` (int &#124; None) | `None` | Randomly sample *n_cells* cells (without replacement). |
| `n_genes` (int &#124; None) | `None` | Take the first *n_genes* genes (sorted by mean expression descending). Ignored when *hv_genes* is given. |
| `genes` (list[str] &#124; None) | `None` | Explicit list of gene names to select (intersection with available genes). When given, *n_genes* and *hv_genes* are ignored. |
| `hv_genes` (int &#124; None) | `None` | Select top *hv_genes* highly-variable genes using ``var.mean_counts`` or ``var.log1p_mean_counts``.  Falls back to ``var.n_cells``. |
| `cell_subset` (list[str] &#124; pd.Index &#124; None) | `None` | Exact cell names to keep. |
| `gene_subset` (list[str] &#124; pd.Index &#124; None) | `None` | Exact gene names to keep. |
| `random_seed` (int) | `42` | Seed for random cell sampling. |
| `inplace` (bool) | `True` | If True (default), modify this object in-place.  If False, return a new :class:`H5Data` with an independent subsetted AnnData. |
| `max_subset_bytes` (int &#124; None) | `None` | Copied-array/metadata payload budget in bytes. None uses256MiB for backed input; in-memory input keeps its existing unguarded copy behavior unless a budget is explicitly supplied. This is not a process-RSS limit. Backed ranking workspace is also preflighted. |
| `block_bytes` (int) | `8388608` | Maximum individual numeric HDF5 read, default8MiB (minimum64bytes). AnnData's preloaded metadata and HDF5 caches are outside this limit. |

#### H5Data.var

Return variable (gene) metadata.

```python
H5Data.var(self, column: 'str | list[str] | None' = None, *, matrix='X', layer=None) -> 'pd.DataFrame | pd.Series'
```

Return variable (gene) metadata.

Parameters
----------
column : str or list of str, optional
    One or more column names from :attr:`var_columns`.  If None,
    the full ``DataFrame`` is returned.

Returns
-------
pd.DataFrame or pd.Series

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `column` (str &#124; list[str] &#124; None) | `None` | One or more column names from :attr:`var_columns`.  If None, the full ``DataFrame`` is returned. |
| `matrix` | `'X'` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `layer` | `None` | Name of the AnnData layer when the expression selector is layer. |

#### H5Data.var_annotation

Create a :class:`~tilesig.annotation.SimpleAnnotation` from a ``var`` (gene metadata) column.  The annotation is aligned to **rows** of the heatmap (genes); use ``side="left"`` or ``side="right"``.

```python
H5Data.var_annotation(self, column: 'str', colors: 'dict | None' = None, palette_key: 'str | None' = None, *, matrix='X', layer=None, **kwargs) -> 'SimpleAnnotation'
```

Create a :class:`~tilesig.annotation.SimpleAnnotation` from a
``var`` (gene metadata) column.  The annotation is aligned to **rows**
of the heatmap (genes); use ``side="left"`` or ``side="right"``.

Parameters
----------
column : str
    Name of a ``var`` column (e.g. ``"feature_biotype"``).
colors : dict, optional
    Manual colour mapping ``{category: hex_or_name}``.
palette_key : str, optional
    Key in ``adata.uns`` that holds a colour mapping.
**kwargs
    Passed through to :class:`~tilesig.annotation.SimpleAnnotation`.

Returns
-------
SimpleAnnotation

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `column` (str) | `Required` | Name of a ``var`` column (e.g. ``"feature_biotype"``). |
| `colors` (dict &#124; None) | `None` | Manual colour mapping ``{category: hex_or_name}``. |
| `palette_key` (str &#124; None) | `None` | Key in ``adata.uns`` that holds a colour mapping. |
| `matrix` | `'X'` | Input data matrix with one row and column per item. Use a DataFrame to supply explicit identities. |
| `layer` | `None` | Name of the AnnData layer when the expression selector is layer. |
| `kwargs` | `Optional keywords` | Additional SimpleAnnotation settings for feature metadata. |

### MatrixSource

Numeric rows x columns with stable IDs and bounded dense read buffers.

```python
ts.MatrixSource(shape, reader, *, row_names=None, column_names=None, block_bytes=8388608, kind='custom', check_open=None, dtype=<class 'numpy.float32'>)
```

Numeric rows x columns with stable IDs and bounded dense read buffers.

block_bytes reserves32bytes per float32 cell (the retained default), or
64bytes per opt-in float64 cell, for selection and transform temporaries.
Caller-owned input storage is additional. Use subset() to retain a lazy view.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `shape` | `Required` | Two-element (number of rows, number of columns) shape. |
| `reader` | `Required` | Callable (rows, columns) supplying the requested dense or sparse matrix block. |
| `row_names` | `None` | Explicit stable labels for the matrix source's rows or columns. |
| `column_names` | `None` | Explicit stable labels for the matrix source's rows or columns. |
| `block_bytes` | `8388608` | Maximum block payload size in bytes. |
| `kind` | `'custom'` | Kind or mode identifying the supported data or operation family. |
| `check_open` | `None` | Optional callback guarding the availability of the underlying store. |
| `dtype` | `float32` | Numeric data type for returned or retained values. |

Use zero-based integer positions, slices or full-length boolean masks on the source's logical axes. Keep the parent source and any caller-owned backing store open while reading a view.

- `block_bytes` (Instance attribute). Maximum block payload size in bytes.
- `closed` (Instance attribute). True once the source view has been closed.
- `columns` (Instance attribute). Axis selection or zero-based position. Use the selector forms defined by the object.
- `dtype` (Instance attribute). Numeric data type for returned or retained values.
- `index` (Instance attribute). Current ordered item index against which the selector is resolved.
- `io_report` (Instance attribute). Diagnostics for the operation, including the selected rendering or data-access path where available.
- `kind` (Instance attribute). Resolved storage or operation kind.
- `max_block_cells` (Instance attribute). Maximum number of values that fit in a source block at its current dtype.
- `max_read_cells` (Instance attribute). Largest block size observed so far, measured in values.
- `read_calls` (Instance attribute). Number of completed source reads.
- `shape` (Instance attribute). Object dimensions in source axis order.

#### MatrixSource.__enter__

Enter the matrix source's managed lifetime.

```python
MatrixSource.__enter__(self)
```

#### MatrixSource.__exit__

Close this source on leaving the context.

```python
MatrixSource.__exit__(self, *exc)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `exc` | `Optional sequence` | Exception information supplied by Python on context exit. |

#### MatrixSource.blocks

Yield (row offset, column offset, array) triples for private dense tiles. Offsets refer to the selected view.

```python
MatrixSource.blocks(self, rows=None, columns=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `rows` | `None` | None, a zero-based integer position or sequence, a slice, or a full-length row boolean mask. |
| `columns` | `None` | None, a zero-based integer position or sequence, a slice, or a full-length column boolean mask. |

#### MatrixSource.close

Close this source view so it can no longer be read.

```python
MatrixSource.close(self)
```

#### MatrixSource.read

Return a private dense block from the selected positions within the configured byte limit.

```python
MatrixSource.read(self, rows=None, columns=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `rows` | `None` | None, a zero-based integer position or sequence, a slice, or a full-length row boolean mask. |
| `columns` | `None` | None, a zero-based integer position or sequence, a slice, or a full-length column boolean mask. |

#### MatrixSource.subset

Create a lazy view over nonempty selections of unique row and column positions. The parent source must remain open.

```python
MatrixSource.subset(self, rows=None, columns=None)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `rows` | `None` | None, a zero-based integer position or sequence, a slice, or a full-length row boolean mask. |
| `columns` | `None` | None, a zero-based integer position or sequence, a slice, or a full-length column boolean mask. |

### read_h5ad

Convenience: read an h5ad file and return a pre-subsetted :class:`H5Data`.

```python
ts.read_h5ad(path: 'str | Path', *, n_cells: 'int | None' = None, n_genes: 'int | None' = None, hv_genes: 'int | None' = None, backed: 'str | None' = None) -> 'H5Data'
```

Convenience: read an h5ad file and return a pre-subsetted :class:`H5Data`.

Parameters
----------
path : str or Path
    Path to the ``.h5ad`` file.
n_cells : int, optional
    Randomly sample this many cells.
n_genes : int, optional
    Keep the top *n_genes* by mean expression.
hv_genes : int, optional
    Keep the top *hv_genes* highly-variable genes.
backed : str or None
    If ``"r"``, open in backed mode (on-demand HDF5). Effective selections
    return a detached in-memory subset, under the256MiB default copy budget;
    opening without an effective selection retains backed mode.

Returns
-------
H5Data

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` (str &#124; Path) | `Required` | Path to the ``.h5ad`` file. |
| `n_cells` (int &#124; None) | `None` | Randomly sample this many cells. |
| `n_genes` (int &#124; None) | `None` | Keep the top *n_genes* by mean expression. |
| `hv_genes` (int &#124; None) | `None` | Keep the top *hv_genes* highly-variable genes. |
| `backed` (str &#124; None) | `None` | If ``"r"``, open in backed mode (on-demand HDF5). Effective selections return a detached in-memory subset, under the256MiB default copy budget; opening without an effective selection retains backed mode. |

### SourceHeatmap

Opt-in source heatmap; bounded unclustered path, preflighted legacy fallback.

```python
ts.SourceHeatmap(source, *, row_order=None, column_order=None, workspace_bytes=67108864, max_clustering_bytes=None, height_mm=None, config=None, raster_resize_mat=None, **kwargs)
```

Opt-in source heatmap; bounded unclustered path, preflighted legacy fallback.

Uses existing HeatmapConfig names (row_cluster/col_cluster), not R aliases.
Whole-memory clustering keeps original algorithms and needs a permitted
max_clustering_bytes workspace. Simple indexed annotations stay lazy;
data-dependent annotations, splits and legacy style use that same preflight.
Input source must remain open/stable until the last render.
Use ``rasterized`` and ``raster_resize_mat`` to override automatic raster
selection and numeric reduction, respectively.
``raster_resize_mat=None`` selects area-weighted means when shrinking eligible
rasters with at least 1,000,000 cells. Pass ``'area'`` to select this method
explicitly, ``True`` for disjoint block means, or ``False`` for centre sampling.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `source` | `Required` | Input matrix source or other supported source data, aligned to its supplied item IDs. |
| `row_order` | `None` | Zero-based permutation or ordered list of unique item IDs for the corresponding axis. |
| `column_order` | `None` | Zero-based permutation or ordered list of unique item IDs for the corresponding axis. |
| `workspace_bytes` | `67108864` | Byte budget for the operation's accounted workspace or payload. |
| `max_clustering_bytes` | `None` | Maximum estimated clustering workspace in bytes. |
| `height_mm` | `None` | Physical dimension of the object or element. For heatmap bodies and measured component scenes, use millimetres. |
| `config` | `None` | HeatmapConfig or the supported native configuration mapping. |
| `raster_resize_mat` | `None` | None selects area-weighted means when shrinking an eligible native raster display with at least 1,000,000 cells. False selects centre sampling. True applies BlockMean to disjoint bins. 'area' explicitly selects weighting by pixel overlap. A callable receives a private block and returns one real number. Applies to numeric native raster bodies. |
| `kwargs` | `Optional keywords` | Native rendering settings supported by bounded-source rendering. |

The source-based renderer supports bounded block reads. Clustering and summaries have their own explicit workspace requirements. Uncompressed order queries return positions in the supplied MatrixSource.

Inherited methods and attributes are documented under `ClusterMapPlotter`.

`SourceHeatmap.from_source` → `ClusterMapPlotter.from_source`, `SourceHeatmap.save` → `ClusterMapPlotter.save`, `SourceHeatmap.show` → `ClusterMapPlotter.show`, `SourceHeatmap.to_matplotlib` → `ClusterMapPlotter.to_matplotlib`

- `col_names` (Runtime state). Displayed row or column names after preparation.
- `df_filter` (Runtime state). Existing native row/label filtering path; prefer an explicit input subset when filtering would complicate identity tracking
- `memory_report` (Instance attribute). Diagnostics for the operation, including the selected rendering or data-access path where available.
- `raw_matrix` (Runtime state). Input matrix retained for preparation.
- `row_names` (Runtime state). Displayed row or column names after preparation.
- `source_clustering_bytes` (Instance attribute). Accounted source-clustering workspace limit in bytes.
- `vmax` (Runtime state). data/color-domain units;None native inference
- `vmin` (Runtime state). data/color-domain units;None native inference
- `workspace_bytes` (Instance attribute). Byte budget for the operation's accounted workspace or payload.

## Numerical and matrix utilities

### dist2

Symmetric row-pair distances, square by default or SciPy condensed order.

```python
ts.dist2(x, pairwise_fun=None, *, condensed=False)
```

Symmetric row-pair distances, square by default or SciPy condensed order.

Custom functions accept two row objects (including variable-length lists).
The function must return one finite nonnegative number. No missing-value
deletion, implicit normalization, or clustering is performed.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Numeric matrix with one observation per row. |
| `pairwise_fun` | `None` | Optional callable comparing two observations. |
| `condensed` | `False` | Return the upper-triangular distances as a SciPy-style condensed vector when True. |

### pindex

Extract paired row/column positions from a 2D or 3D array.

```python
ts.pindex(m, i, j)
```

Extract paired row/column positions from a 2D or 3D array.

A scalar i or j broadcasts. Unlike ordinary NumPy indexing, negative indices
are rejected so accidental R-to-Python off-by-one conversions are visible.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | `Required` | Source matrix or combination matrix. |
| `i` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `j` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |

### restore_matrix

Return original zero-based positions arranged top-to-bottom, left-to-right.

```python
ts.restore_matrix(j, i, x, y)
```

Return original zero-based positions arranged top-to-bottom, left-to-right.

Inputs must describe a complete rectangular Cartesian grid with one cell per
row/column pair. x increases left-to-right and y increases bottom-to-top.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `j` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `i` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |
| `x` | `Required` | Primary value or item-aligned data for the operation. |
| `y` | `Required` | Second coordinate or companion value, interpreted in the operation's geometry. |

### subset_matrix_by_row

Select rows, preserving a two-dimensional result for scalar selection.

```python
ts.subset_matrix_by_row(x, i)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Primary value or item-aligned data for the operation. |
| `i` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |

### subset_vector

Select vector elements by zero-based position.

```python
ts.subset_vector(x, i)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `Required` | Primary value or item-aligned data for the operation. |
| `i` | `Required` | Axis selection or zero-based position. Use the selector forms defined by the object. |

## Export and version

### __version__

Installed TileSig package version as a string.

```python
ts.__version__
```

### export_bundle

Export existing native artifacts and metadata; numeric matrices are opt-in.

```python
ts.export_bundle(plot, path, *, formats=('png', 'pdf', 'svg'), include_data=False, max_data_bytes=268435456, max_metadata_bytes=33554432, source_metadata=None, overwrite=False)
```

Export existing native artifacts and metadata; numeric matrices are opt-in.

This records reproduction requirements, not automatic executable restoration.
Source-backed inputs must remain open; normal prepared-plot lifetime applies.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `plot` | `Required` | Native heatmap or heatmap composition required by the operation. |
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `formats` | `('png', 'pdf', 'svg')` | Sequence drawn from png, pdf and svg. |
| `include_data` | `False` | Include original-order and displayed numeric arrays when the plot supports them. False includes figures and metadata. |
| `max_data_bytes` | `268435456` | Maximum estimated numeric payload in bytes when including data. |
| `max_metadata_bytes` | `33554432` | Maximum serialized metadata payload in bytes. |
| `source_metadata` | `None` | User-provided descriptive information stored with the result. |
| `overwrite` | `False` | Allow replacement of an existing destination. |

### verify_bundle

Validate inventory and streamed SHA256 without extraction or code loading.

```python
ts.verify_bundle(path, *, max_bytes=1073741824, max_members=10000)
```

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | `Required` | File-system path. For a graphic export, the suffix normally determines the format. |
| `max_bytes` | `1073741824` | Maximum total uncompressed byte count allowed during verification. |
| `max_members` | `10000` | Maximum number of ZIP members allowed during verification. |

Check the saved manifest, member sizes and hashes. The archive is passive metadata and figures.
