> Bundled User Guide text: Chapter 11, Add depth to a heatmap. Original: `PROJECTED.md`; website target: `index.html#chapter-11`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 11 Add depth to a heatmap

A projected heatmap draws a small prism inside each matrix cell. Colour and front height describe the same nonnegative prepared value. The projection is a fixed arrangement of native rectangle and polygon faces on a normal canvas; there is no 3D camera or rotatable mesh.

This chapter uses synthetic sensor readings and bench measurements. Start with a flat view to check the values, then add projection when its shape cue helps the intended figure. Keep enough room for individual faces to remain readable.

## 11.1 Read values through colour and height

### 11.1.1 Compare the same matrix in two views

`Heatmap3D` accepts a finite nonnegative numeric matrix and returns an ordinary native heatmap. `z_score` defaults to False and explicit True is rejected. Names, colour mappings, labels, annotations and export methods keep their ordinary contracts.

A flat field and a projected field can use exactly the same source. The extra faces add a shape cue; they do not add another measured variable or a third matrix axis.

### Compare a flat field with projected prisms

Six synthetic sensors are read over eight passes. Colour and relative prism height encode the same prepared nonnegative values. Both views use identical source data and colour limits; projection adds a shape cue, without adding another measured variable.

Complete runnable Python (Guide target: `code/12_ts_first.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_first__metadata.json`)

Compare a flat field with projected prisms (Guide figure: `assets/12_ts_first__flat_readout.png`)

Compare a flat field with projected prisms (Guide figure: `assets/12_ts_first__projected_readout.png`)


### 11.1.2 Choose the base behind the prisms

By default, `base_color=None` retains value-coloured matrix tiles under the prisms. An explicit white or very light base makes their heights easier to distinguish. This optional body fill is drawn before faces and includes slice-gap areas. It can cover grids or borders drawn earlier; component decoration can add a final border when needed.

A zero value has zero front height. The low-level primitive still draws its flat cap footprint, so a faint flat mark at zero is expected rather than evidence of a positive value.

### Choose a neutral or value-coloured base

Heatmap3D retains its original coloured cell base when base_color=None. An explicit white base covers the body field before prisms are drawn, making heights easier to distinguish. It includes slice-gap areas; body grids drawn earlier can be covered. A zero value still has a flat cap footprint, with no front height.

Complete runnable Python (Guide target: `code/12_ts_base.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_base__metadata.json`)

Choose a neutral or value-coloured base (Guide figure: `assets/12_ts_base__coloured_cells.png`)

Choose a neutral or value-coloured base (Guide figure: `assets/12_ts_base__white_base.png`)


### 11.1.3 Understand local normalization and clipping

The automatic layer uses the **resolved numeric matrix**, including value-limit clipping and optional mean compression. It divides values by that view's maximum absolute value, using one when every value is zero. The resulting fractions scale front heights inside the available cell geometry.

Consequently, a shared colour legend alone does not create a shared millimetre-per-unit height scale across separate views. Subsetting can also change the local maximum. Explicit `vmin`/`vmax` clipping affects height as well as colour; choose complete value limits when original magnitudes must remain distinct. These are existing native preparation rules.

### Make colour-limit saturation explicit

Native numerical preparation applies explicit value limits before the prism layer. Clipped values affect both colour and height. Heights are normalized by the maximum of each resolved view, so equal physical height across panels does not automatically imply equal original magnitude. Use complete value limits when source magnitudes must remain distinct.

Complete runnable Python (Guide target: `code/12_ts_limits.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_limits__metadata.json`)

Make colour-limit saturation explicit (Guide figure: `assets/12_ts_limits__full_value_range.png`)

Make colour-limit saturation explicit (Guide figure: `assets/12_ts_limits__saturated_at_5.png`)


## 11.2 Control prism geometry and physical size

### 11.2.1 Allocate width, height and depth

`bar_width` is the front width as a fraction of cell width. `bar_height` is the maximum front-height allocation as a fraction of cell height. Their defaults are 0.6 and 0.7; both accept values greater than zero and at most one. The aliases `bar_rel_width` and `bar_rel_height` override their corresponding values when supplied.

`depth` is a fraction of the smaller cell dimension, between zero and 0.4. The renderer reduces it when needed to fit the remaining horizontal footprint. A full-width front can leave no visible projected depth. These fractions control layout rather than measurement units.

### Set the front width and maximum relative height

bar_width and bar_height are relative cell fractions; bar_rel_width and bar_rel_height are aliases that take precedence. Width sets the front face; height sets the available maximum front height. Depth is reduced when necessary to keep the footprint inside a cell.

Complete runnable Python (Guide target: `code/12_ts_footprint.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_footprint__metadata.json`)

Set the front width and maximum relative height (Guide figure: `assets/12_ts_footprint__narrow_low.png`)

Set the front width and maximum relative height (Guide figure: `assets/12_ts_footprint__wide_tall.png`)


### 11.2.2 Set a fixed projection angle

`bar_angle` is a scalar angle from zero to ninety degrees. It controls the direction of the depth offset, rather than rotating a scene. Zero gives a horizontal offset; ninety gives a vertical one, subject to cell-fit constraints. The default None uses `dx=depth` and `dy=0.6*depth`.

### Change the projection angle without changing values

bar_angle is a common angle from zero to ninety degrees. It sets the direction of the depth offset, rather than a camera rotation. Front heights still encode the prepared values. The native default angle=None uses a horizontal depth offset and a vertical offset of 0.6 times depth.

Complete runnable Python (Guide target: `code/12_ts_angles.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_angles__metadata.json`)

Change the projection angle without changing values (Guide figure: `assets/12_ts_angles__angle_20.png`)

Change the projection angle without changing values (Guide figure: `assets/12_ts_angles__angle_50.png`)

Change the projection angle without changing values (Guide figure: `assets/12_ts_angles__angle_80.png`)


### 11.2.3 Give the maximum front height in millimetres

`bar_max_length` replaces the relative front-height allocation with a physical length. A nonzero displayed maximum reaches this length, and the other values follow its local ratios. The requested length must fit the cell after depth clearance; an impossible value raises during drawing or export.

This control does not permit bars to protrude through neighboring rows, titles or legends. It also does not create a common source-value scale between panels with different maxima.

### Specify the maximum front height in millimetres

bar_max_length replaces relative-height allocation with an explicit physical maximum front height. The displayed maximum reaches that length, while other values scale proportionally. The requested length must fit the cell after projection depth; it is not an unconstrained extrusion through neighboring rows.

Complete runnable Python (Guide target: `code/12_ts_physical.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_physical__metadata.json`)

Specify the maximum front height in millimetres (Guide figure: `assets/12_ts_physical__maximum_4_mm.png`)

Specify the maximum front height in millimetres (Guide figure: `assets/12_ts_physical__maximum_7_mm.png`)


### 11.2.4 Separate page resolution from body dimensions

The ordinary native `width` and `height` settings allocate the heatmap body in millimetres. DPI changes raster resolution. Fractions scale with the available cell pixels, while a fixed `bar_max_length` keeps its physical size if the cell can accommodate it.

### Keep physical dimensions separate from cell fractions

Plot width/height allocate the matrix body in millimetres. A larger body with the same fractions produces larger prisms. A fixed bar_max_length retains its physical size, provided the new cell geometry has enough clearance. DPI sets raster resolution while preserving physical dimensions.

Complete runnable Python (Guide target: `code/12_ts_dimensions.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_dimensions__metadata.json`)

Keep physical dimensions separate from cell fractions (Guide figure: `assets/12_ts_dimensions__compact.png`)

Keep physical dimensions separate from cell fractions (Guide figure: `assets/12_ts_dimensions__roomier.png`)


### 11.2.5 Keep titles and keys outside the cell footprints

Automatic faces stay inside their cells, so the figure can reserve ordinary native space for titles and legends. Title styles, legend orientation and `heatmap_legend_side` remain available. The following example also records the error from a physical height that cannot fit.

The global visual options described in Chapter 4 keep their supported native names and reset behavior. Use the documented Python settings for shared styles, and restore prior options after a temporary change.

### Reserve room for titles and legends

Native faces are bounded by their cells, so extra depth does not require pushing prisms through a title or key. Explicit row/column titles and a horizontal legend remain supported. Large physical heights fail clearly when the body is too small, rather than drawing over neighboring components.

Complete runnable Python (Guide target: `code/12_ts_spacing.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_spacing__metadata.json`)

Reserve room for titles and legends (Guide figure: `assets/12_ts_spacing__titles_and_bottom_key.png`)


## 11.3 Retain matrix structure and context

### 11.3.1 Decide whether to show the clustering trees

Clustering and tree visibility are separate decisions. `Heatmap3D` hides dendrograms by default while retaining ordinary native clustering settings. This chapter's simple comparison examples explicitly disable clustering. The paired example below enables it and toggles tree visibility without changing the resulting order.

Do not supply `cluster_rows` together with `row_cluster`, or `cluster_columns` together with `col_cluster`; these are alternative names for the same control.

### Distinguish clustering from dendrogram visibility

Heatmap3D hides dendrograms by default but retains native clustering settings. This recipe explicitly enables row and column clustering, then shows that turning tree visibility on preserves the resolved order. Most other examples use explicit input order for easy comparisons.

Complete runnable Python (Guide target: `code/12_ts_clustering.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_clustering__metadata.json`)

Distinguish clustering from dendrogram visibility (Guide figure: `assets/12_ts_clustering__hidden_trees.png`)

Distinguish clustering from dendrogram visibility (Guide figure: `assets/12_ts_clustering__visible_trees.png`)


### 11.3.2 Use named slices and unequal gaps

Named row/column groups create slices through the existing heatmap pipeline. Gap settings accept a scalar or one physical millimetre value per adjacent boundary. The prism layer reads the final gap-aware coordinates, so unequal spaces do not shift faces into another slice.

### Place prisms inside unequal slice gaps

Named groups determine row and column slices. Explicit source orders make their boundaries predictable; unequal gap vectors are included in the final prism coordinates. The projected faces stay within their own cells, leaving the gaps clear.

Complete runnable Python (Guide target: `code/12_ts_split.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_split__metadata.json`)

Place prisms inside unequal slice gaps (Guide figure: `assets/12_ts_split__unequal_slice_gaps.png`)


### 11.3.3 Add independent metadata on the margins

Top/bottom annotations describe columns, and left/right annotations describe rows. Bind their Series to the same source IDs. Metadata values do not change the prism's height definition unless the user deliberately constructs a different source matrix.

### Keep context on the margins

Top metadata classify passes; an independent right-side measurement uses the sensor IDs. The prism layer uses only matrix values. Margin annotations, legend labels and the title remain ordinary native heatmap components.

Complete runnable Python (Guide target: `code/12_ts_annotations.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_annotations__metadata.json`)

Keep context on the margins (Guide figure: `assets/12_ts_annotations__prisms_with_context.png`)


### 11.3.4 Append a native drawing layer

An additional `layer_fun(j, i, sink, layout)` runs after the automatic prism faces. Indices are final zero-based displayed column and row positions; layout lengths are canvas pixels. An ordinary `cell_fun` subsequently follows the standard native callback order.

`DrawingContext` uses fractional local positions for text, but its `fontsize` is in canvas pixels. Named plot text styles instead use points. The example makes the conversion explicit.

### Add an explanation after the native faces

An additional layer_fun runs after the native projected faces. Its arrays describe final display positions and its layout uses canvas pixels. The DrawingContext text call below uses an explicit pixel font derived from points and plot DPI.

Complete runnable Python (Guide target: `code/12_ts_overlay.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_overlay__metadata.json`)

Add an explanation after the native faces (Guide figure: `assets/12_ts_overlay__faces_and_overlay.png`)


### 11.3.5 Align a numeric companion along sensor rows

A horizontal `HeatmapList` shares row IDs. The companion can arrive in another input order; native alignment resolves one shared display. A second measurement keeps its own units and colour legend.

### Align a projected field with a numeric companion

A horizontal composition shares sensor IDs. The independent companion is supplied in reverse sensor order to make identity alignment explicit. Its units and colour scale remain separate from the projected readout.

Complete runnable Python (Guide target: `code/12_ts_horizontal.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_horizontal__metadata.json`)

Align a projected field with a numeric companion (Guide figure: `assets/12_ts_horizontal__sensor_companion.png`)


### 11.3.6 Stack a flat and projected view along passes

A vertical composition shares column IDs. The body heights and drawing layers remain properties of each child. Matching data and complete limits make the flat panel a convenient value reference for the projected one.

### Stack a flat and projected view with common columns

A vertical composition aligns pass IDs. Each child retains its own body height, palette and native drawing. Both source matrices are equal here, so the flat view is an immediate value reference for the projection.

Complete runnable Python (Guide target: `code/12_ts_vertical.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_vertical__metadata.json`)

Stack a flat and projected view with common columns (Guide figure: `assets/12_ts_vertical__flat_and_projected.png`)


### 11.3.7 Copy, subset and rename a projected object

`copy_all`, `subset_heatmap` and `rename_heatmap` retain the native projection callback. A selected view uses its own visible maximum for relative height. Complete replacement ID sequences or complete rename mappings update labels without changing the selected source values.

### Copy, subset and rename the projected view

Native object operations preserve the prism callback and its explicit controls. Subsetting selects values and the resulting view normalizes heights to its own visible maximum. Complete replacement IDs rename the display without changing the selected values.

Complete runnable Python (Guide target: `code/12_ts_copy_subset.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_copy_subset__metadata.json`)

Copy, subset and rename the projected view (Guide figure: `assets/12_ts_copy_subset__copied_selection.png`)


## 11.4 Project a distribution matrix

### 11.4.1 Distinguish smoothed density from binned frequency

`densityHeatmap` evaluates Gaussian KDE on a common descending support. `frequencyHeatmap` builds a histogram on common edges and displays its bin centres in descending order. Both accept named distributions or numeric sample columns, discard nonfinite samples and reject distributions with no finite observations.

A KDE is a continuous estimate. A histogram is a collection of bin measures. Their colours need truthful, separate units even when both are displayed as nonnegative heatmap values.

### Compare smoothed density and binned counts

Four benches provide fixed-seed synthetic measurements. densityHeatmap evaluates Gaussian KDE on a common support, while frequencyHeatmap counts observations into bins. These are different estimators. Their matrices are nonnegative, but their units and normalizations differ.

Complete runnable Python (Guide target: `code/12_ts_estimates.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_estimates__metadata.json`)

Compare smoothed density and binned counts (Guide figure: `assets/12_ts_estimates__flat_bin_counts.png`)

Compare smoothed density and binned counts (Guide figure: `assets/12_ts_estimates__smooth_density.png`)


### 11.4.2 Choose count, proportion or density

`frequencyHeatmap(use_3d=True)` projects the same numeric histogram matrix used by the flat mode. Its `stat` determines the measure:

- `count`: number of included observations in each bin.
- `proportion`: bin count divided by that distribution's included observation count.
- `density`: bin proportion divided by the bin width.

Values outside the effective first and last histogram edges do not enter these denominators. Derived or equally spaced edges use `range`; an explicit `breaks` vector defines the inclusion extent itself. For unequal bins, density values integrate to one when weighted by bin widths and at least one sample is included; their unweighted sum need not be one. Projection controls do not change binning statistics.

### Project counts, proportions and densities

The frequency constructor uses the same binned values in flat and projected modes. count uses included observations, proportion divides by each distribution's included count, and density additionally divides by bin width. Out-of-range observations are excluded from these denominators.

Complete runnable Python (Guide target: `code/12_ts_statistics.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_statistics__metadata.json`)

Project counts, proportions and densities (Guide figure: `assets/12_ts_statistics__count.png`)

Project counts, proportions and densities (Guide figure: `assets/12_ts_statistics__density.png`)

Project counts, proportions and densities (Guide figure: `assets/12_ts_statistics__proportion.png`)


### 11.4.3 State edge membership for explicit bins

Supply explicit increasing `breaks` for unequal bins. Default bins use left-closed interior membership; supplying breaks defaults to right-closed membership. `right=True` or False makes this choice explicit. The exact lowest and highest endpoints are included in the first and last bins in both cases.

Explicit edges also take precedence over `range` for inclusion. For example, `breaks=[0, 2, 4]` includes all five observations `[0, 1, 2, 3, 4]` even with `range=(1, 3)`. With default right-closed membership, the ascending-bin proportions are `3/5` and `2/5`; matrix rows appear in descending bin order. The runnable example checks this boundary case without changing the existing binning rules.

The stored `distribution_edges` are ascending, while `distribution_support` and the numeric matrix rows are descending. Inspect the retained metadata rather than inferring bin edges from rounded row labels.

### Declare unequal bins and edge membership

Explicit edges default to right-closed membership, including the lowest endpoint in the first bin. right=False makes internal edges join the following bin; the highest endpoint still belongs to the last bin. Unequal widths change density values even when bin proportions match. Explicit edges also override range for inclusion; the script verifies this with a separate five-observation boundary check.

Complete runnable Python (Guide target: `code/12_ts_bins.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_bins__metadata.json`)

Declare unequal bins and edge membership (Guide figure: `assets/12_ts_bins__left_closed.png`)

Declare unequal bins and edge membership (Guide figure: `assets/12_ts_bins__right_closed.png`)


## 11.5 Draw custom prisms through the native primitives

### 11.5.1 Use explicit front-face coordinates

`bar3D` writes a front rectangle, a darker side polygon and a lighter cap polygon to a native sink. It does not create a page. Its coordinates differ from the cell callback's centre coordinates:

- `x` is the front face's left edge.
- `y` is its baseline on a downward-positive canvas.
- Positive `height` rises above the baseline; a negative height extends below it.
- Width, height and depth are canvas pixels.

Geometry arrays, including `theta`, use NumPy broadcasting and row-major flattening. Fill is one native colour or one colour per final bar. Outline colour is scalar. Shading multiplies the side RGB by 0.7 and the cap RGB by 1.2, with channel clipping. This is a visual depth cue rather than simulated lighting.

Unlike automatic `Heatmap3D`, this low-level primitive does not constrain geometry to a heatmap cell or page. The caller chooses its placement and units.

### Draw individual prisms with explicit pixel geometry

bar3D writes three shaded faces to a native sink. x is the front face's left edge; y is its baseline in downward-positive canvas coordinates. Positive height rises above that baseline; negative height extends below. Geometry and theta broadcast together. Each bar can have its own colour and angle.

Complete runnable Python (Guide target: `code/12_ts_primitive.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_primitive__metadata.json`)

Draw individual prisms with explicit pixel geometry (Guide figure: `assets/12_ts_primitive__pixel_geometry.png`)


### 11.5.2 Place prisms from ordinary cell callbacks

A custom `cell_fun` receives cell centre coordinates and full width/height in pixels. Convert them to the desired front-left baseline before calling `bar3D`. A fixed fill can encode only height while a separate legend explains the value rule. The example is intentionally simple and writes through the same PNG/SVG/PDF-capable primitive pipeline.

### Use the prism primitive inside a cell callback

An ordinary Heatmap can draw custom prisms from its cell_fun. This low-level example deliberately chooses a constant navy fill and a white field, so height alone carries the value. Cell centres must be converted to front-left baseline coordinates before calling bar3D.

Complete runnable Python (Guide target: `code/12_ts_manual.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_manual__metadata.json`)

Use the prism primitive inside a cell callback (Guide figure: `assets/12_ts_manual__custom_cell_prisms.png`)


## 11.6 Assemble a small ordered application

### 11.6.1 Preserve a time-like axis and selected labels

The session example uses four synthetic stations and twelve ordered passes. Phase metadata, sparse labels, a nonlinear colour mapping and explicit legend ticks demonstrate a complete small figure. The values are simulated; they do not represent an observed temporal response or intervention effect.

### Keep a time-like axis in its supplied order

A synthetic session table demonstrates a larger annotated application without an external historical dataset. Passes remain chronological; selected labels identify every third session. A nonlinear colour mapping and an explicit legend retain the same nonnegative measurement units.

Complete runnable Python (Guide target: `code/12_ts_timeline.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_timeline__metadata.json`)

Keep a time-like axis in its supplied order (Guide figure: `assets/12_ts_timeline__ordered_sessions.png`)


### 11.6.2 Check input and scene budgets

`max_prisms` bounds the input cell count before scene construction. It defaults to 100,000. Distribution construction has its own support/bin cell budget, and a projected histogram must also satisfy the prism budget. Mean compression does not bypass the original input budget.

Keep projected matrices small enough for individual faces to remain readable. Larger flat matrices use the existing native pipeline. Missing, infinite and negative values need an explicit upstream decision before a nonnegative projected representation can be built.

### Check input limits before exporting a dense scene

Heatmap3D accepts finite nonnegative matrices and refuses z_score=True. max_prisms caps the input cell count before a scene is built. Larger numeric heatmaps remain available as flat views; projection is best inspected at a size where each prism stays readable.

Complete runnable Python (Guide target: `code/12_ts_budgets.py`)

Resolved example metadata (JSON) (Guide target: `assets/12_ts_budgets__metadata.json`)

Check input limits before exporting a dense scene (Guide figure: `assets/12_ts_budgets__within_budget.png`)


## 11.7 Export and inspect the callable contracts

Every example downloads as a complete local Python script with imports, synthetic data and native PNG, SVG and PDF exports. `save` infers format from the destination suffix or accepts `fmt`; DPI is a plot setting. Each recipe's images form their own gallery group with the existing Escape/X and arrow controls.

The function reference below lists live signatures, parameter values, defaults, native units, callbacks, attributes and limits. Ordinary matrix, annotation, legend, composition and decoration contracts remain available through the preceding references.
