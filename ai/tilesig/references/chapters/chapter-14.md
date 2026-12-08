> Bundled User Guide text: Chapter 14, Keep heatmap comparisons consistent. Original: `TECHNIQUES.md`; website target: `index.html#chapter-14`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 14 Keep heatmap comparisons consistent

Comparable figures use explicit choices about cell dimensions, ordering, and colour scales. These recipes show how to carry those choices into separate exports and how to record them when sharing a figure. All inputs are synthetic and generated inside the downloadable scripts.

## 14.1 Fix the physical size of each cell

### 14.1.1 Size the body from the displayed matrix

The pilot inspection has 5 sensors and 6 time points. The extended inspection uses the full 9 × 9 matrix. For 7 × 5 mm cells, set `width_mm` to the column count times 7 and `height_mm` to the row count times 5. This gives bodies of 42 × 25 mm and 63 × 45 mm. Both use the same 0–1 scale for load fraction.

**Use 7 × 5 mm cells in two independent exports**

Download the complete Python script (Guide target: `code/15_ts_cell_size.py`)

Pilot inspection with five sensors and six time points (Guide figure: `assets/15_ts_cell_size__pilot.png`)

Extended inspection with nine sensors and nine time points at the same cell size (Guide figure: `assets/15_ts_cell_size__extended.png`)


### 14.1.2 Check the geometry at export

`get_component(plot, "heatmap_body")` reports body dimensions in pixels and millimetres. The script divides these dimensions by the corresponding matrix counts and checks both results. At 254 dpi each cell occupies 70 × 50 pixels in the PNG. For split heatmaps, include the sum of the column gaps in the target width and the sum of the row gaps in the target height. Labels, titles and legends add space outside the body. When placing the figures in a document, preserve their physical scale to keep the cells matched.

## 14.2 Carry a reference order to another measurement

### 14.2.1 Save the baseline order as IDs

The baseline has eight sensors and six stages. Cluster its rows once. `row_order(reference)` returns positions in the original baseline input for this complete matrix. Convert them to sensor IDs with `baseline.index.take(...)`. The first figure shows the full baseline and its row dendrogram.

**Use the baseline order for six matched sensors**

Download the complete Python script (Guide target: `code/15_ts_reference_order.py`)

Complete baseline of eight sensors in clustered order (Guide figure: `assets/15_ts_reference_order__baseline.png`)

Baseline and follow-up of the six shared sensors in the original baseline order (Guide figure: `assets/15_ts_reference_order__follow_up.png`)


### 14.2.2 Match the follow-up on both axes

The follow-up arrives with shuffled sensor and stage labels and lacks sensors S03 and S08. Keep the reference IDs that are present in both tables, in reference order, and select the follow-up columns by baseline stage labels. The comparison uses the six matched sensors, the original stage order and the same signal scale. The script reports the absent sensors and displays the retained count in the figure title.

## 14.3 Make exceptions visible on a fixed scale

### 14.3.1 Label readings beyond the colour limits

The residual scale runs from −2 to +2 ms, with zero in the middle. Readings equal to the limits share their colours with more extreme readings. A cell label gives the original signed value only for a strict exceedance. The exact endpoints in Run 3 of Line A and Run 5 of Line B therefore remain unlabelled.

**Distinguish measured zero, missing readings and off-scale values**

Download the complete Python script (Guide target: `code/15_ts_scale_limits.py`)

Fixed −2 to +2 ms colour scale with signed labels on off-scale readings and grey NA cells (Guide figure: `assets/15_ts_scale_limits__residuals.png`)


### 14.3.2 Draw missing cells as an explicit state

Pass a Boolean `mask` to `Heatmap`. `True` gives the cell the `mask_col` fill, including when its input is missing. Unmasked `NaN` or `NA` cells use `na_col`. Observed values keep the ordinary colour mapping. A DataFrame mask follows the original row and column IDs. A Boolean array follows the input positions. An all-False mask shows missing cells on the existing grid.

In the calibration example, warm cells are withheld from display after a quality review. Cool grey cells are missing measurements. Light cells labelled `0` are observed zero residuals. The script checks that the masked plot and its unmasked reference have identical row and column order and linkage arrays. Masking is a display choice. Data preparation, scale limits and clustering use the usual input values, including the existing handling of missing data and removal of entirely missing axes.

**Distinguish observed zeros, missing measurements and masked readings**

Download the complete Python script (Guide target: `code/15_ts_cell_mask.py`)

Clustered residuals with labelled zeros and separate keys for missing and masked cells (Guide figure: `assets/15_ts_cell_mask__residual_states.png`)


The mask works with both native raster and vector cells. Use a one-to-one matrix layout with cell compression and `raster_resize_mat` disabled. `mask` also passes through `pheatmap` when the original cells are retained. Per-cell callbacks and value labels skip missing and masked cells in the masked display.

## 14.4 Export a figure with its settings and order

### 14.4.1 Choose how much to include

`export_bundle(plot, path)` writes the native images and structured metadata about the figure. The default leaves out numeric matrix arrays. Use `include_data=True` to include the retained cleaned and displayed numeric state. Both variants record IDs and settings, and their images show the values through the colour mapping.

For a masked heatmap, `include_data=True` also stores the display-state grid. The retained numeric arrays still contain the values of visually masked cells.

- Download the ZIP with images and metadata (Guide target: `assets/15_ts_bundle_metadata.zip`).
- Download the ZIP with retained numeric arrays (Guide target: `assets/15_ts_bundle_with_values.zip`).

**Share the figure and verify its metadata**

Download the complete Python script (Guide target: `code/15_ts_bundle.py`)

Signal across eight windows with the row order captured in both downloadable bundles (Guide figure: `assets/15_ts_bundle__windows.png`)


### 14.4.2 Verify the files and read the displayed order

`verify_bundle(path)` checks member sizes and hashes against the manifest. Read `panels/0000/order.json` to see how the displayed order differs from the source order. The recipe compares the saved row IDs with the order returned by TileSig. The ZIP is a record of the exports and their settings. To rebuild the plot, retain the original script, inputs and compatible dependencies and fonts.
