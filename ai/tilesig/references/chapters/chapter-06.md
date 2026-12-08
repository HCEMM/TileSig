> Bundled User Guide text: Chapter 6, Add marks to resolved views. Original: `DECORATION.md`; website target: `index.html#chapter-6`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 6 Add marks to resolved views

A heatmap already contains its values, names, trees and context tracks. A decoration adds a small drawing operation to one of those measured regions: an outline around a selected slice, a reference line, a source-ID marker or a summary in a reserved band. It changes the explanation drawn on the page, without changing the matrix or its clustering.

The examples use simulated calibration channels, operating fractions and bounded distributions. All inputs are local and reproducible. The marks demonstrate drawing and coordinate handling; they are not fitted thresholds or uncertainty estimates.

## 6.1 Register marks on an object

Define a callable accepting one `DrawingContext`, then pass it to a decoration helper. The helper appends the callback and returns the same heatmap object. `prepare` and measurement queries resolve the layout without running callbacks. Each PNG, SVG or PDF export replays the registered drawing operations after the ordinary figure components.

Copy a source with `copy_all` before registration when both an original and a marked view are needed. Keep drawing callbacks stateless: changing data, registering more callbacks or resizing the plot inside a callback makes repeated exports difficult to reason about.

### 6.1.1 Separate preparation from drawing

Registration can happen before or after preparation, but must happen before exporting the file it should affect. A previously saved image remains a separate file. Re-export the object to include newly registered marks.

### Register a drawing operation and replay it on export

Decoration appends a callback and returns the same object. A copied source can keep an undecorated comparison. Preparation resolves geometry without executing the drawing callback; every export replays it.

Complete runnable Python (Guide target: `code/06_ts_lifecycle.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_lifecycle__metadata.json`)

Register a drawing operation and replay it on export (Guide figure: `assets/06_ts_lifecycle__decorated.png`)

Register a drawing operation and replay it on export (Guide figure: `assets/06_ts_lifecycle__original.png`)


### 6.1.2 Discover the regions that actually exist

`list_components` returns measured component keys. `get_component` returns a dictionary with `x_px`, `y_px`, `width_px`, `height_px`, `width_mm` and `height_mm`; `component_width` and `component_height` default to millimetres. A tree needs a visible hierarchy, a title needs nonempty text, and a hidden component may have zero area. Attempting to decorate a missing or zero-area region raises an error during drawing.

`decorate_heatmap_body`, `decorate_annotation`, `decorate_dend`, `decorate_dimnames` and `decorate_title` target the corresponding regions. The row and column aliases select the axis explicitly. The function reference below lists every helper and its parameters.

### Locate body, names, titles, trees and tracks

Component boxes describe the final measured layout. The atlas outlines visible regions while retaining their original text and data. Qualified annotation names include their side; tree regions exist only when a hierarchy is drawn.

Complete runnable Python (Guide target: `code/06_ts_components.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_components__metadata.json`)

Locate body, names, titles, trees and tracks (Guide figure: `assets/06_ts_components__component_atlas.png`)


## 6.2 Choose the coordinate system deliberately

The ordinary context uses local fractions: `(0, 0)` is the component's top-left corner and `(1, 1)` is its bottom-right corner. These coordinates follow the measured box when the figure changes size. Drawing methods write directly to the native export sink; no separate plotting axes are created.

### 6.2.1 Draw rectangles, lines, circles and text

`rect`, `line`, `circle` and `text` provide the basic marks. Rectangle positions and sizes use local coordinates. Circle radius is a fraction of the smaller physical box dimension. Stroke widths and callback text sizes use **canvas pixels**, independently of the millimetres and points used by most heatmap options.

For a requested point size, convert explicitly with `points * dpi / 72`. The examples keep callback text at least 8 pt at their declared export DPI. A filled shape is painted over the underlying cells, so use outlines for highlights that should retain visible values.

### Use a local coordinate system for simple marks

The default context runs from zero to one, left to right and top to bottom. Rectangles, lines, circles and text share that frame. Marks are drawn after the ordinary heatmap, so an opaque fill could cover cells.

Complete runnable Python (Guide target: `code/06_ts_primitives.py`)

Use a local coordinate system for simple marks (Guide figure: `assets/06_ts_primitives__normalized_marks.png`)


### 6.2.2 Relate fractions to physical measurements

`ht_size` reports the complete page size in millimetres. `component_position` translates a local fractional point into a page coordinate in `mm`, `pt` or `px`. These queries are useful when checking placement; they do not run the registered overlay.

The callback's `x`, `y`, `width` and `height` attributes describe its physical pixel box. A body-wide fraction changes with body width, while a two-pixel stroke retains that pixel width.

### Relate local fractions to physical dimensions

A local fraction follows the component when it is resized; font and stroke sizes remain canvas pixels. These two views keep the same data and DPI while changing body width. The recorded dimensions separate the body from the full page.

Complete runnable Python (Guide target: `code/06_ts_measure.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_measure__metadata.json`)

Relate local fractions to physical dimensions (Guide figure: `assets/06_ts_measure__narrow.png`)

Relate local fractions to physical dimensions (Guide figure: `assets/06_ts_measure__wide.png`)


### 6.2.3 Inset a frame and give it numeric domains

`ctx.inset(left=..., right=..., top=..., bottom=...)` returns a new context inside the original box. Insets are finite nonnegative fractions of its dimensions and must leave a positive width and height. The original context is unchanged.

`ctx.scaled(xlim=(low, high), ylim=(low, high))` returns a context whose positions use those data domains. Both domains must be finite and strictly increasing. By default `y_up=True` maps larger numeric y values upwards; use `False` when values should increase down the page. Rectangle widths and heights then use data units, while circle radius, text and stroke sizing keep their original physical conventions.

An empty annotation reserves space for a trace with an explicitly chosen domain. The inset leaves room for its heading. Neither method infers an attached track's numeric scale or adds automatic clipping.

### Draw a custom trace in explicit data coordinates

Reserve an empty annotation, then inset a plotting frame and map numeric coordinates into it. y_up=True makes larger values higher. This explicit domain belongs to the overlay; no annotation range is inferred automatically.

Complete runnable Python (Guide target: `code/06_ts_data_frame.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_data_frame__metadata.json`)

Draw a custom trace in explicit data coordinates (Guide figure: `assets/06_ts_data_frame__explicit_data_trace.png`)


### 6.2.4 Match the scale of an existing numeric track

A guide on an existing annotation must use the same value-to-position relationship as that track. This example deliberately uses a symmetric range with zero at the band's centre. An arbitrary nonzero reference would also need to account for the annotation's internal plotting padding; a generic scaled context alone does not discover that padding.

### Add a zero reference to an existing numeric track

The point track has an explicit symmetric range and no extension. Its zero level is the centre of the band. The decoration uses that same domain for a baseline; arbitrary nonzero guides would also need to respect the track’s internal plotting padding.

Complete runnable Python (Guide target: `code/06_ts_baseline.py`)

Add a zero reference to an existing numeric track (Guide figure: `assets/06_ts_baseline__zero_reference.png`)


## 6.3 Target the final order and selected slices

Clustering and splitting can move observations away from their input positions. Prepare the object and query `row_order` and `column_order` before calculating ID-dependent marks. The returned indices refer to source rows and columns, in displayed order. Decorations do not change those orders.

### 6.3.1 Locate an observation by source identity

An unsplit body can be divided into equal cell fractions after resolving its displayed order. Match the desired source labels against that order before drawing the cell outline. For split views, choose a slice context rather than treating the complete body, including gaps, as a uniform grid.

### Locate a source channel after clustering

Prepare the heatmap, recover the final source order, then find the intended ID in that order. This unsplit example marks one source channel and one source step; initial array positions would identify a different cell after clustering.

Complete runnable Python (Guide target: `code/06_ts_identity.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_identity__metadata.json`)

Locate a source channel after clustering (Guide figure: `assets/06_ts_identity__source_id_target.png`)


### 6.3.2 Select a row slice, column slice or tile

Slice selectors are zero-based, nonnegative integer indices in final displayed slice order. `None` uses the full region along that axis. A body accepts both `row_slice` and `column_slice`; their intersection is one tile. The selected box excludes adjacent slice gaps, including nonuniform gaps.

Fractions, booleans and negative indices are rejected. Out-of-range indices are detected when the final geometry is available. The callback uses local coordinates within the selected box, rather than offsets into the original full body.

### Constrain a highlight to one final row-and-column tile

Slice indices are zero-based in displayed slice order. The context excludes the neighbouring slice gaps. Nonuniform gaps are part of the resolved layout, so the callback does not estimate offsets from the input array.

Complete runnable Python (Guide target: `code/06_ts_slices.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_slices__metadata.json`)

Constrain a highlight to one final row-and-column tile (Guide figure: `assets/06_ts_slices__selected_tile.png`)


### 6.3.3 Follow visible name envelopes

`decorate_dimnames(..., which="row" or "column", slice=...)` and its aliases follow the actual visible glyph envelopes. Rotation and label thinning can make that envelope differ from the complete axis band. A slice with no visible labels cannot supply a nonempty name region.

### Target visible names inside a selected slice

Name decoration uses the actual glyph envelope, including rotation and the visible label subset. It does not assume that the name band has exactly the same height as the matrix body. The row and column helpers are aliases of decorate_dimnames.

Complete runnable Python (Guide target: `code/06_ts_names.py`)

Target visible names inside a selected slice (Guide figure: `assets/06_ts_names__selected_name_bands.png`)


### 6.3.4 Keep slice titles attached to their own slice

A title vector provides separate slice titles. An empty entry leaves that slice untitled without shifting later indices. A scalar whole-axis title remains one title; it cannot be selected as if it were a vector of titles on a split axis.

### Identify a slice title even when another title is blank

Vector titles bind to their slice geometry. An empty title does not shift later title indices. A single whole-axis title remains one object and cannot be treated as a separate title for each slice.

Complete runnable Python (Guide target: `code/06_ts_titles.py`)

Identify a slice title even when another title is blank (Guide figure: `assets/06_ts_titles__slice_and_overall_titles.png`)


### 6.3.5 Explain spans in an existing hierarchy

A dendrogram decoration uses the tree's measured region. Derive groups from the actual linkage, then reorder their memberships by displayed leaf order. The example outlines contiguous spans from a two-group cut. It retains the original tree geometry and colours.

### Mark leaf-cluster spans on a displayed tree

Cut the actual column linkage and reorder its memberships by the displayed source order. Contiguous cluster spans can then be outlined in the dendrogram region without changing the tree or its colours.

Complete runnable Python (Guide target: `code/06_ts_hierarchy.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_hierarchy__metadata.json`)

Mark leaf-cluster spans on a displayed tree (Guide figure: `assets/06_ts_hierarchy__tree_cluster_spans.png`)


## 6.4 Annotate the context bands precisely

Annotation keys include their side, such as `top_annotation:Phase` or `right_annotation:Rack`. A unique short label can also identify a track. Prefer the qualified key when writing reusable examples so the target remains explicit.

### 6.4.1 Let each annotation follow its own axis

Top and bottom tracks accept column slices; left and right tracks accept row slices. `decorate_annotation(..., slice=i)` selects the appropriate axis automatically. `decorate_component` instead exposes `row_slice` and `column_slice`; selecting the wrong axis raises an error.

### Highlight just one context slice

A row annotation follows row slices; a top annotation follows column slices. The slice selector uses the final shared gaps and the annotation’s own band thickness. A mismatched axis selection raises an error.

Complete runnable Python (Guide target: `code/06_ts_annotation_slices.py`)

Highlight just one context slice (Guide figure: `assets/06_ts_annotation_slices__selected_annotation_slices.png`)


### 6.4.2 Disambiguate repeated track labels

When two annotation bands share a label, their qualified component keys remain available and the ambiguous short alias is omitted. A missing short key raises an error during drawing. Built-in component keys such as `heatmap_body` keep their meaning even if an annotation uses that label.

### Use side-qualified names for repeated track labels

A short annotation name is available only when it identifies one band. The same State label on two sides requires top_annotation:State or right_annotation:State; a short ambiguous name fails rather than silently choosing a band.

Complete runnable Python (Guide target: `code/06_ts_qualified.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_qualified__metadata.json`)

Use side-qualified names for repeated track labels (Guide figure: `assets/06_ts_qualified__qualified_track.png`)


### 6.4.3 Draw brackets in a reserved side band

An empty annotation gives group marks their own space. Decorate each row slice separately to follow its exact height and the actual gaps. The letter labels below identify the three rack groups shown beside the body.

### Group rows with marks in a reserved side band

Each displayed row slice receives a bracket in an empty annotation. The slice helper supplies the exact band rectangle, so unequal gaps need no manual offset calculation. Letter labels refer to the named rack groups in the figure.

Complete runnable Python (Guide target: `code/06_ts_brackets.py`)

Group rows with marks in a reserved side band (Guide figure: `assets/06_ts_brackets__rack_brackets.png`)


## 6.5 Add explanations to complete compositions

Finish structural operations before registering group-level callbacks. `decorate_component` targets a key from the final `HeatmapList`, including a uniquely named child such as `After/heatmap_body` or a numeric prefix such as `1/heatmap_body`. Name prefixes are resolved to the current child position at registration.

The callback receives the final page coordinates after alignment, title placement, legend layout and padding. `copy_all` and temporary draw overrides retain group callbacks. Constructing a new list, appending children or subsetting a list is a structural operation: register the final group overlays after those operations rather than relying on automatic transfer or rebinding.

### 6.5.1 Use the same target in horizontal and vertical layouts

The same local drawing operation can outline a child body in either composition direction. The generic helper also accepts unsliced group regions returned by `list_components`. Slice selection on a composition requires a child-qualified component key.

### Decorate final components in either composition direction

A generic component key can select a uniquely named child or a numeric component prefix. The callback receives final global coordinates after alignment, external legends, overall titles and padding. Size queries do not execute the overlay.

Complete runnable Python (Guide target: `code/06_ts_composition.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_composition__metadata.json`)

Decorate final components in either composition direction (Guide figure: `assets/06_ts_composition__horizontal.png`)

Decorate final components in either composition direction (Guide figure: `assets/06_ts_composition__vertical.png`)


### 6.5.2 Reserve margins before adding headings

Decoration does not enlarge the page to contain arbitrary marks. Reserve an empty band or physical outer padding first. Here a top margin accommodates independent headings for the matrix and a separate row annotation; the annotation's ordinary printed name is disabled to avoid a duplicate heading.

### Reserve page space for independent annotation headings

An independent row annotation occupies its own component. The group reserves a top margin before adding headings just above the matrix and annotation. Decoration itself does not enlarge the canvas; the reserved padding keeps the text inside the page.

Complete runnable Python (Guide target: `code/06_ts_headings.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_headings__metadata.json`)

Reserve page space for independent annotation headings (Guide figure: `assets/06_ts_headings__reserved_headings.png`)


### 6.5.3 Make the summary calculation explicit

A one-column heatmap can accompany an aggregate summary, provided the calculation is defined. Availability is a fraction for each simulated module. Operating hours are positive weights. Each bench's upper bar is `sum(hours * availability) / sum(hours)`, and its height uses the same zero-to-one domain as its labelled axis.

The empty upper annotation supplies a real region for the summary. The downloadable metadata records inputs, weighted means and ordinary means, so the distinction can be checked. These bars summarize the synthetic inputs and carry no confidence interval.

### Summarize a one-column view with duration weights

Twelve simulated modules have availability fractions and positive operating-hour weights. The upper bars show sum(hours × availability) / sum(hours) for each bench, not an unweighted average. A reserved empty annotation provides the drawing region.

Complete runnable Python (Guide target: `code/06_ts_weighted.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_weighted__metadata.json`)

Summarize a one-column view with duration weights (Guide figure: `assets/06_ts_weighted__duration_weighted_availability.png`)


## 6.6 Keep marks consistent with exported data

A decoration can use derived statistics, but its coordinates and caption must explain the statistic being drawn. It should not silently transform the matrix or imply an uncertainty measure that was never computed.

### 6.6.1 Place distribution quantiles on value bins

The columns below are density histograms on common fixed bins. Horizontal marks show the sample 25th, 50th and 75th percentiles; the median is thicker. They are quantiles of the original simulated samples, rather than quantiles of the histogram heights. The density rows increase from low to high values down the page, so the overlay explicitly uses `y_up=False`.

### Overlay distribution quantiles in value coordinates

Four bounded synthetic distributions become a fixed-bin density matrix. Lines mark their sample quartiles; the median line is thicker. Row order follows ascending value bins, so y_up=False maps low values to the top without reversing the matrix.

Complete runnable Python (Guide target: `code/06_ts_quantiles.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_quantiles__metadata.json`)

Overlay distribution quantiles in value coordinates (Guide figure: `assets/06_ts_quantiles__sample_quantiles.png`)


### 6.6.2 Export the full page or a measured crop

The ordinary `save` method and `draw(obj, path)` include the registered operations in native PNG, SVG and PDF. `draw_component` crops a single heatmap to one measured component. Marks inside that box remain; marks outside are outside the crop. The component box does not grow to include arbitrary external drawing.

The example also writes a body-only SVG (Guide target: `assets/06_ts_extract__body_only.svg`). A composition should be exported as a complete page; component cropping accepts one heatmap.

### Extract a component after applying its overlay

Component export crops a single heatmap to a measured region. A body overlay is retained inside that region; unrelated labels and legends are outside the crop. Extraction does not allocate extra space for marks drawn beyond the component.

Complete runnable Python (Guide target: `code/06_ts_extract.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_extract__metadata.json`)

Extract a component after applying its overlay (Guide figure: `assets/06_ts_extract__complete_figure.png`)


### 6.6.3 Make repeated exports reproducible

Drawing callbacks run separately for each export. They are retained by `copy_all`, and a geometry query does not execute them. Keep the painted result independent of a mutable counter or random state. The diagnostic counter below records executions without influencing the mark; its two PNG exports have identical pixels.

### Keep repeated exports and copying deterministic

A stateless drawing operation is replayed for each format and copied view. The two PNGs have identical geometry and pixels. The counter is diagnostic metadata only and does not affect drawing.

Complete runnable Python (Guide target: `code/06_ts_repeat.py`)

Resolved example metadata (JSON) (Guide target: `assets/06_ts_repeat__metadata.json`)

Keep repeated exports and copying deterministic (Guide figure: `assets/06_ts_repeat__copied.png`)

Keep repeated exports and copying deterministic (Guide figure: `assets/06_ts_repeat__first.png`)


## 6.7 Drawing contract and practical limits

Registration appends operations in order; later operations can cover earlier ones. There is no automatic legend for a decoration. Add an explicit legend when the mark needs a semantic key, and explain derived values in the caption or metadata.

The context is frozen: use `inset` or `scaled` to obtain another frame. Its sink writes native primitives, while `x`, `y`, `width` and `height` remain canvas-pixel box measurements even on a scaled context. `inset` retains a scaled context's domains; calling `scaled` again replaces the domains for its current physical box. No global current viewport is needed.

Callbacks are not automatically clipped to their selected component, and external extents are not measured for page layout. Numeric domains do not normalize data, change the colour mapping or infer a track's internal range. Missing components, zero-area regions, absent selected labels/titles, wrong-axis selection and out-of-range slices fail explicitly, sometimes only during export. Build the final structure, inspect its component keys, reserve enough space, then export the intended result.

The reference below documents the chapter's callable signatures, accepted values, return types, state and coordinate units.
