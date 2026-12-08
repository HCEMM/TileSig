> Bundled User Guide text: Chapter 9, Take TileSig into other workflows. Original: `INTEGRATIONS.md`; website target: `index.html#chapter-9`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 9 Take TileSig into other workflows

Use the `pheatmap` entry point for familiar argument names, align a heatmap with a Matplotlib chart, or display a static plot in Streamlit or RStudio.

## 9.1 Build a heatmap with pheatmap

`tilesig.pheatmap` returns a TileSig `Heatmap`. You can query its row and column order, compose it with other TileSig panels, and save it to PNG, SVG or PDF.

### 9.1.1 Cluster and label a calibration matrix

This example clusters sensors and runs with complete linkage and Euclidean distance. `cluster_rows=True` and `cluster_cols=True` request full trees when no split is supplied. The example uses `cutree_rows=1` and `cutree_cols=1` to request them explicitly. Larger counts cut the hierarchy into slices. The indexed `annotation_col` table keeps each run's setting attached to its column after clustering. Cell labels show the original offsets in mV because the example uses `scale="none"`.

**Clustered calibration offsets**

Download the complete Python script (Guide target: `code/10_ts_pheatmap.py`)

Calibration matrix with row and column dendrograms (Guide figure: `assets/10_ts_pheatmap__calibration.png`)


### 9.1.2 Map familiar arguments to TileSig

The wrapper accepts the controls below and forwards compatible native `Heatmap` keywords. Provide a single spelling when a wrapper argument and a native keyword control the same setting. For example, use `color` or `col` and select either `scale` or `z_score`.

| Control | Accepted inputs and behaviour |
|---|---|
| `mat`, `scale` | A matrix-like object or a labelled DataFrame. `"none"` keeps the original values, `"row"` uses the native row transform, and `"column"` uses each column's sample standard deviation. `None` inherits native settings. |
| `color`, `breaks`, `border_color`, `na_col` | Supply a palette or colour mapping. For explicit breaks, use one colour per interval for bins or one per break for interpolation. `border_color` controls the cell outlines. `na_col` colours partial missing values when the native display preserves individual numeric cells. |
| `cluster_rows`, `cluster_cols`, `clustering_method`, `clustering_distance_rows`, `clustering_distance_cols` | Enable an axis or supply its linkage array. Select the linkage method and a distance for each axis. |
| `cutree_rows`, `cutree_cols`, `treeheight_row`, `treeheight_col`, `gaps_row`, `gaps_col` | Set slice counts and tree thicknesses in points. For fixed-order gaps, turn off clustering on that axis and supply sorted interior boundaries. Explicit clustering and gap controls use standard ordering by default. |
| `annotation_row`, `annotation_col`, `annotation`, `annotation_colors`, `drop_levels` | Supply label-indexed metadata. `annotation` is an alias for column metadata. Key colour maps by track and category. Set `drop_levels=False` to keep unused categorical levels in the legend. |
| `annotation_legend`, `annotation_names_row`, `annotation_names_col` | Control annotation legend and track-title visibility. The legend option also accepts per-track switches. |
| `display_numbers`, `number_format`, `number_color`, `fontsize_number`, `max_number_labels` | Show formatted values or pass a same-shape custom label matrix. Set label colour, font size in points and the maximum label count. |
| `main`, `labels_row`, `labels_col`, `show_rownames`, `show_colnames`, `angle_col` | Set the title, visible names, and column-name rotation in degrees. Display labels can differ from the underlying IDs. |
| `fontsize`, `fontsize_row`, `fontsize_col`, `fontfamily`, `fontfamily_row`, `fontfamily_col`, `fontface`, `fontface_row`, `fontface_col` | Set global and per-axis label typography. Font sizes use points. |
| `legend`, `legend_breaks`, `legend_labels` | Toggle the matrix legend and supply tick positions or replacement labels. Keep the ticks inside the colour limits. |
| `cellwidth`, `cellheight` | Set individual cell dimensions in points. The native body `width` and `height` parameters use millimetres. Choose the sizing convention per axis. |
| `kmeans_k`, `clustering_callback` | Aggregate rows into k-means centres or adjust a resolved linkage with a Python callback. Aggregation changes the row identities. |
| `filename`, `run_draw` | Save to the given path or request immediate SVG layout. You can also call `plot.save(path)` on the returned object. |

### 9.1.3 Inspect the order and compare a reference

Use `row_order(plot)` and `column_order(plot)` to check the displayed permutations. `row_dend(plot)` and `column_dend(plot)` return the linkage arrays. For an independent comparison, pass a reference image to `compare_pheatmap(matrix, reference=...)` along with the wrapper options. It can include reported values or orders from `reference_data`. Set scaling, distance, linkage and colour limits explicitly so the comparison isolates the settings you want to check.

## 9.2 Align a Matplotlib chart with a heatmap

### 9.2.1 Match the profile to the matrix columns

Five synthetic probes record temperature every five minutes. The heatmap shows individual readings and the Matplotlib line shows the arithmetic mean across probes at each time. The time axis follows the acquisition order. Both panels use degrees Celsius.

Call `heatmap.to_matplotlib(ax=panel)` with an existing linear Matplotlib `Axes`. TileSig draws the panel in memory with its native renderer. The returned `image` is the Matplotlib image artist, and `body_bounds` gives the matrix left edge, top edge, width and height in native pixels. The image axes use the same pixel coordinates, with the origin at the top left.

Place the line axes under the matrix body with `panel.inset_axes(...)` and set its x limits to the left and right body edges. `column_centers` is a Series indexed by displayed column IDs. Use its values as x positions and align the line values by its index. It follows the rendered order and includes any gaps between column groups. The inset stays aligned when the figure is resized.

**Probe readings and their mean temperature**

Download the complete Python script (Guide target: `code/10_ts_matplotlib.py`)

TileSig heatmap aligned to a Matplotlib line chart (Guide figure: `assets/10_ts_matplotlib__warmup.png`)


### 9.2.2 Export the assembled figure

`Figure.savefig` writes the completed figure. In the combined SVG and PDF, the plotted line and its axes are vector graphics and the heatmap panel is an embedded raster. Choose the heatmap's DPI for its intended display size. For an independent native export of the heatmap, use `heatmap.save("temperature.svg")` or `heatmap.save("temperature.pdf")`.

For a composition of TileSig panels with shared row or column alignment, see Chapter 4, Compose aligned views (Guide target: `index.html#chapter-4`).

## 9.3 Style text in native figures

Use a graphics-property dictionary (`gp`) to set whole-label typography. The example uses Unicode for the bank names and the microampere unit. Use `TextBox` when individual segments of a note need their own emphasis.

**Format a test-cycle figure and a reading note**

Download the complete Python script (Guide target: `code/10_ts_text.py`)

Styled titles, dimension names, annotations and legend (Guide figure: `assets/10_ts_text__labels.png`)

A styled reading note with individually formatted segments (Guide figure: `assets/10_ts_text__textbox.png`)


### 9.3.1 Titles and slice titles

`column_title_gp` styles the main title. The split rows use two `row_title` values, styled with `row_title_gp` and positioned with `row_title_rot`. Both title dictionaries support text properties such as `col`, `fontsize`, `fontface` and `fontfamily`, plus background `fill`, `border` and `lwd`.

### 9.3.2 Row and column names

`row_names_gp` makes the unit names italic. `column_names_gp` sets the time-label size and `column_names_rot=0` keeps them horizontal. Use the matching `row_names_rot` to rotate row labels. Where the labels have fixed identities, per-label styles travel with their names as the matrix is ordered.

### 9.3.3 Annotation titles

`annotation_name_gp` styles the track headings Phase and Check. Set the side and angle with `annotation_name_side` and `annotation_name_rot`. Use `annotation_name_offset` for spacing between a track and its title.

### 9.3.4 Annotation text

`anno_text(..., gp=...)` styles the text values inside a track. The example gives the Inspect entry its own colour and weight. An indexed Series aligns the text to row IDs. `location` sets the text anchor across the band, `just` sets its justification, and `rot` sets its angle.

### 9.3.5 Legend text

`heatmap_legend_param` passes `title_gp` and `labels_gp` to the legend. Use distinct sizes or weights for its title and tick labels. For an explicit key, use these same properties on a standalone `Legend`.

### 9.3.6 Format separate segments in a text box

`TextBox` takes strings and per-segment `col`, `fontsize` and `fontface` values. A box uses one font family. Set `max_width` in millimetres and padding and spacing in points. `word_wrap` wraps text to the chosen width, and `add_new_line` begins a new line after each segment. `measure()` reports the dimensions and `save()` exports the box. The segment styles are supplied as Python values.

## 9.4 Display a static heatmap in Streamlit

### 9.4.1 Run the example app

Download the complete script below. With TileSig installed in your Python environment, install Streamlit there and run the file from its download directory.

```bash
python -m pip install "streamlit>=1.49"
python -m streamlit run 10_ts_streamlit.py
```

Choose Batch A or Batch B to rebuild a static view of pressure by sampler and process step. Both figures share the same 2–5 kPa colour scale. The gallery preview shows Batch A. To create the preview files directly, run `python 10_ts_streamlit.py --preview figures`.

**Static preview for Batch A**

Download the complete Python script (Guide target: `code/10_ts_streamlit.py`)

The Batch A SVG shown by the example Streamlit app (Guide figure: `assets/10_ts_streamlit__batch_a.png`)


### 9.4.2 Hand an SVG to the app

`ts.draw(plot)` returns SVG text. `st.image` displays it and `st.download_button` offers the same figure with MIME type `image/svg+xml`. The batch selector belongs to the app. The same export pattern works in other frameworks that display SVG images.

- [Streamlit image API](https://docs.streamlit.io/develop/api-reference/media/st.image)
- [Streamlit download button API](https://docs.streamlit.io/develop/api-reference/widgets/st.download_button)

## 9.5 Draw directly in the RStudio Plots pane

### 9.5.1 Pass an R matrix to TileSig

Install `reticulate` with `install.packages("reticulate")` in R. In a fresh RStudio session, run `Sys.setenv(RETICULATE_PYTHON = "path/to/python")` using the executable path of the environment with TileSig installed. Set it before the first Python call. Open the downloaded `.R` script and click **Source**. [Reticulate environment selection](https://rstudio.github.io/reticulate/articles/versions.html#providing-hints)

The script creates a 600 × 3,200 synthetic matrix of sensor readings in R. `row_split` groups the sensors by signal profile and `column_split` groups the readings by shift. `cluster_dendrogram=False` keeps the existing order within each group. The call leaves the palette, row z-scores and raster settings at their defaults.

`render_backend="cpu_tiled"` reduces full-matrix copies for eligible native raster displays. The default `raster_resize_mat=None` uses area-weighted means when this matrix is shrunk for display. TileSig computes each output pixel from the cells it overlaps within the same split. Heatmap options (Guide target: `index.html#api-Heatmap`) · Rendering backend (Guide target: `index.html#api-HeatmapConfig.render_backend`)

`to_matplotlib()` exposes the in-memory RGB canvas through `image.get_array()`. The script passes the array to R and uses `grid::grid.raster(rgb / 255)` to draw in the **Plots** pane without an intermediate PNG. TileSig method (Guide target: `index.html#api-ClusterMapPlotter.to_matplotlib`) · [R raster drawing](https://search.r-project.org/R/refmans/grid/html/grid.raster.html)

**Draw a split sensor matrix in RStudio**

Download the complete R script (Guide target: `code/10_ts_rstudio.R`)


### 9.5.2 Memory after loading a large matrix in R

The fetal lung GeneScore example (Guide target: `index.html#fetal-lung-all-cells`) used the same 9,820 × 100,940 matrix, Leiden row splits, cell-family column splits, and input order in both modes. Both used BlockMean, the automatic reducer in the benchmarked build. One fresh R process per mode loaded the GeneScore values before the measurement. Peak resident RAM was measured from that point through drawing on the R graphics device. Additional RAM is calculated before rounding.

| Backend | RAM with matrix loaded | Peak RAM | Additional RAM |
|---|---:|---:|---:|
| Default `cpu` | 7.57 GiB | 33.85 GiB | 26.27 GiB |
| `cpu_tiled` | 7.57 GiB | 22.66 GiB | 15.08 GiB |

In these runs, `cpu_tiled` used 11.19 GiB less additional RAM. Both backends returned identical RGB pixels. The peak occurred during TileSig preparation or rendering, before the final R drawing call.
