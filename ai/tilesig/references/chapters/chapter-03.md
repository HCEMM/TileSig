> Bundled User Guide text: Chapter 3, Add context around the matrix. Original: `ANNOTATIONS.md`; website target: `index.html#chapter-3`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 3 Add context around the matrix

A heatmap shows the measurements; the bands around it explain which observations they belong to, how they were collected and what deserves attention. TileSig keeps these bands aligned with the matrix while letting categories, numbers, distributions, images and custom drawings use their own visual scales.

This chapter follows a simulated production process. Twelve units are measured at sixteen stages. Production lines describe rows, stage conditions describe columns, and repeated measurements provide small distributions beside the matrix. All data are generated from fixed seeds. These are teaching examples, with no empirical manufacturing or biological claim.

## 3.1 Attach metadata to the correct axis

A `HeatmapAnnotation` collection describes columns by default. `rowAnnotation` describes rows; `columnAnnotation` is an explicit column-oriented spelling. Attach a collection with `top_annotation`, `bottom_annotation`, `left_annotation` or `right_annotation` when constructing a heatmap. A collection may also be saved independently.

A named Series or DataFrame binds observations to source IDs. An unnamed sequence binds positions to the original input axis. Reordering then follows those original items. A printed display label is not an alignment key. Row and column orientation must agree with the side selected.

### Attach context to the axis it describes

Production lines describe rows; stage temperatures describe columns. Both collections can move to the opposite side without changing the shared source identities.

Complete runnable Python (Guide target: `code/03_ts_placement.py`)

Attach context to the axis it describes (Guide figure: `assets/03_ts_placement__bottom_right.png`)

Attach context to the axis it describes (Guide figure: `assets/03_ts_placement__top_left.png`)


## 3.2 Encode categories and continuous metadata

Simple tracks use cells of colour. Give discrete states a category-to-colour dictionary and numeric measurements a continuous `ColorMapping`. `na_col` controls missing entries. Use a separate colour scale when the metadata measure differs from the heatmap values; sharing an axis does not imply sharing a numerical domain.

### Map metadata to explicit colours

Indexed metadata mixes categories, continuous values and a missing category. Explicit colour mappings keep meaning consistent across views; reversing rows keeps each track attached to its unit ID.

Complete runnable Python (Guide target: `code/03_ts_simple.py`)

Map metadata to explicit colours (Guide figure: `assets/03_ts_simple__metadata.png`)

Map metadata to explicit colours (Guide figure: `assets/03_ts_simple__reordered.png`)


A matrix passed through `anno_simple` places its items in rows and related readings in columns. These columns share the supplied mapping. By contrast, `HeatmapAnnotation(df=...)` builds one named track per DataFrame column, so different columns can receive different mappings.

### Share a colour scale across related metadata columns

A matrix annotation groups three calibration readings under one continuous mapping. A separate category track can be combined with it; named DataFrame columns provide the printed track names.

Complete runnable Python (Guide target: `code/03_ts_matrix.py`)

Share a colour scale across related metadata columns (Guide figure: `assets/03_ts_matrix__matrix.png`)


### 3.2.1 Add symbols inside metadata cells

`anno_simple` can overlay `pch` symbols. Set `pt_size` in millimetres; `pt_gp` controls symbol colour, fill and outline. Missing symbol entries leave a cell without a marker. `gp` describes cell outlines, independently of the value colour mapping. A categorical state track does not need to be converted to numeric codes to carry a visible flag.

### Overlay symbols on a simple track

Symbols identify selected checks on top of the colour cells. Physical marker sizes and independent fill/outline styles avoid treating markers as another numerical colour mapping.

Complete runnable Python (Guide target: `code/03_ts_symbols.py`)

Overlay symbols on a simple track (Guide figure: `assets/03_ts_symbols__symbols.png`)


## 3.3 Reserve a band for a later drawing

`anno_empty` reserves annotation space. With no drawing callback, the space remains empty. `decorate_annotation(heatmap, name, callback)` registers a drawing rule against the named component after layout; it mutates and returns that heatmap. This decoration context uses normalised component coordinates for rectangles/text and canvas-size font/stroke controls. It differs from `AnnotationPanel`, whose line endpoints are canvas coordinates.

Explicit `zoom=True` equalises the reserved slice panels and shows their connections. It is a layout operation, not a data transformation. A physical collection width/height controls the reserved band thickness.

### Reserve space before adding a drawing rule

An empty band reserves a measured region. A decoration can address that region after layout. A second example uses the empty-band zoom option to equalise displayed group panels.

Complete runnable Python (Guide target: `code/03_ts_empty.py`)

Reserve space before adding a drawing rule (Guide figure: `assets/03_ts_empty__reserved.png`)

Reserve space before adding a drawing rule (Guide figure: `assets/03_ts_empty__zoom.png`)


## 3.4 Give groups their own graphical regions

A block can identify a contiguous run of metadata or use the current heatmap slices. Runs on opposite sides of a split boundary remain separate. A block callback receives the final region, source names and group value, so it can calculate an independent summary without changing the matrix.

### 3.4.1 Label the groups actually being displayed

Supply a group Series, or omit groups and let `anno_block` use displayed slices. Explicit labels may be a mapping or a sequence in displayed block order. The `colors` input is a group-to-colour dictionary; `gp['fill']` can instead cycle over block colours. Label colour, point-sized font size, face, rotation, offset and justification have separate controls.

### Name groups in their own band

A block track labels displayed row slices. The metadata supplies explicit group names and colours; a second track demonstrates automatic blocks from the current slice boundaries.

Complete runnable Python (Guide target: `code/03_ts_block_labels.py`)

Name groups in their own band (Guide figure: `assets/03_ts_block_labels__automatic.png`)

Name groups in their own band (Guide figure: `assets/03_ts_block_labels__named.png`)


### 3.4.2 Draw a summary inside each block

`panel_fun(context)` receives an `AnnotationPanel`. `names` identifies the original observations in the displayed run; `x`, `y`, `width` and `height` describe its canvas rectangle. `rect`, `text` and `line` append portable primitives. The callback must draw deterministically and avoid changing source data.

`align_to` can describe explicitly selected groups instead of a complete group vector. Named IDs preserve identity. Integer item positions are zero-based and require the total `n`; overlapping groups are rejected. Fragmented runs produce separate block regions rather than spanning unrelated items.

### Use group blocks as plotting regions

A block callback receives the final group bounds and source names. It can calculate a small group summary in Python and draw it without relying on viewport state.

Complete runnable Python (Guide target: `code/03_ts_block_panels.py`)

Use group blocks as plotting regions (Guide figure: `assets/03_ts_block_panels__panels.png`)


## 3.5 Place small local images beside observations

`anno_image` accepts local paths or Pillow image objects, with `None` entries reserving empty slots. Images are fitted without changing aspect ratio and encoded for the native output. `space` gives nonnegative millimetres of clearance on the four sides; a scalar applies to all edges and a four-value sequence controls them individually.

The runnable example generates its own instrument icons locally. It requires no image download. The margins and available band size determine the resulting image dimensions; a dense layout should use recognisable images rather than tiny text embedded in an icon.

### Put small local images beside observations

Deterministically generated instrument icons illustrate image inputs. Local PNG paths, Pillow images and missing entries are accepted. Physical margins preserve the aspect ratio inside each slot.

Complete runnable Python (Guide target: `code/03_ts_images.py`)

Put small local images beside observations (Guide figure: `assets/03_ts_images__objects.png`)

Put small local images beside observations (Guide figure: `assets/03_ts_images__paths.png`)


## 3.6 Put measurements on a point scale

`anno_points` places one or several values at each observation. Items occupy matrix rows in a two-dimensional annotation input; columns are series. `ylim` supplies the common measurement range, `extend` pads both inferred and explicit ranges, and nonfinite values produce no marker. `size` is a physical marker diameter; the older explicit `radius` uses canvas pixels and takes precedence.

Use `pch` and `gp` to distinguish series or individual observations. `axis_param` supplies tick values, labels, label rotation, text/line styles, side, inside/outside facing and normal/reversed direction. A reversed annotation scale changes the drawing direction, not the measurements or heatmap order. `default_axis_param` returns a fresh starting dictionary for an orientation.

### Compare measurements with point tracks

Points can show one value per item or several series on a common scale. Marker shape, physical size, range, background and axis direction are explicit. A missing measurement produces no marker.

Complete runnable Python (Guide target: `code/03_ts_points.py`)

Compare measurements with point tracks (Guide figure: `assets/03_ts_points__series.png`)

Compare measurements with point tracks (Guide figure: `assets/03_ts_points__single.png`)


## 3.7 Show trends across the displayed item sequence

`anno_lines` follows the current item order. It keeps slice boundaries and missing runs separate. With several matrix columns, series share a value axis and can have separate styles. Use `add_points` and `pt_gp` for independent point overlays.

`smooth=True` selects the native direct local quadratic fit: up to 100 evaluation positions per finite run, using a 0.75 neighbourhood span. It is a smoothing rule, not an estimate of uncertainty. Keep unsmoothed measurements visible when a smoother could conceal individual observations.

### Show trends while respecting breaks and missing runs

Line tracks follow the displayed item sequence and do not bridge slice gaps or nonfinite runs. Native local quadratic smoothing is opt-in; points retain a separate graphical style.

Complete runnable Python (Guide target: `code/03_ts_lines.py`)

Show trends while respecting breaks and missing runs (Guide figure: `assets/03_ts_lines__segments.png`)

Show trends while respecting breaks and missing runs (Guide figure: `assets/03_ts_lines__smooth.png`)


## 3.8 Distinguish counts, signed offsets and proportions

`anno_barplot(x=...)` supports a vector or an item-by-component matrix. Matrix components stack by default; `beside=True` places them next to one another. For signed values, the native stacked path accumulates positive and negative contributions on their own sides of zero. A single series supports explicit numeric/min/max baseline choices.

`bar_width` is an item-slot fraction. `colors`, `gp`, `item_colors`, background, axis, border, spacing and number labels have separate controls. `add_numbers` activates labels; `numbers_format` receives a scalar or a format specification. Number style, rotation and offset do not change the bar data.

A fraction is a data preparation decision: explicitly divide counts by their row totals when the question concerns composition. No normalisation is silently added by selecting a bar track.

### Separate totals, components and side-by-side bars

Single-series bars, stacked components and adjacent bars answer different questions. Signed values use a zero baseline. A separate proportion example normalises rows explicitly in Python.

Complete runnable Python (Guide target: `code/03_ts_bars.py`)

Separate totals, components and side-by-side bars (Guide figure: `assets/03_ts_bars__beside.png`)

Separate totals, components and side-by-side bars (Guide figure: `assets/03_ts_bars__proportions.png`)

Separate totals, components and side-by-side bars (Guide figure: `assets/03_ts_bars__signed.png`)

Separate totals, components and side-by-side bars (Guide figure: `assets/03_ts_bars__stacked.png`)


## 3.9 Retain replicate variation with boxes

`anno_boxplot(x=...)` takes a finite sample vector per observation. A Series of arrays makes this structure explicit. With `which="row"`, a matrix has items in rows and replicates in columns; the column-oriented factory takes items in columns and replicates in rows. The direct `DistributionBoxplotAnnotation` class always takes items in rows. Native boxes use Tukey hinges, a median and the most extreme observations inside the 1.5-IQR fences. Observations outside the fences are outliers.

`outline` controls outlier visibility; `add_points` can display all samples. `box_width` is an alias for `width_frac`, both fractions of the item slot; supply only one. Point symbols and `size` use the documented marker controls. Explicit `ylim` and `extend` control the common value scale. The sample overlay is deterministic and does not add random jitter.

### Keep replicate distributions visible

Each row has 45 simulated replicate measurements. Tukey boxes summarise quartiles, median and whiskers; the second view overlays the actual sample points with deterministic native placement.

Complete runnable Python (Guide target: `code/03_ts_boxes.py`)

Keep replicate distributions visible (Guide figure: `assets/03_ts_boxes__column_matrix.png`)

Keep replicate distributions visible (Guide figure: `assets/03_ts_boxes__samples.png`)

Keep replicate distributions visible (Guide figure: `assets/03_ts_boxes__summary.png`)


## 3.10 Make histogram binning explicit

`anno_histogram` uses shared bin edges across items and a common maximum count for the drawing. `bins` supplies the number of equal-width bins; `n_breaks` supplies the number of boundaries (one more than bins). `breaks` supplies actual increasing boundaries. `right` chooses which side is closed, with `include_lowest` controlling the exterior endpoint convention.

The public `histogram_data(values)` method returns the actual `breaks` and a count matrix. Nonfinite samples are omitted. Values outside the supplied range do not belong to a bin. Read the exported records when an endpoint convention matters to the analysis.

### Use explicit binning for comparable distributions

Every unit uses the same bin edges and count scale. The records expose actual counts, making endpoint conventions and out-of-range samples inspectable.

Complete runnable Python (Guide target: `code/03_ts_histograms.py`)

Use explicit binning for comparable distributions (Guide figure: `assets/03_ts_histograms__bins.png`)


## 3.11 Choose a density encoding deliberately

`anno_density` estimates a Gaussian KDE on 64 shared support points. `type='lines'`, `'violin'` or `'heatmap'` chooses outlines, filled shapes or coloured strips. `xlim` fixes support; `max_density` fixes the amplitude reference and `heatmap_colors` controls the strip palette. A KDE is an estimate of sample distribution, not additional measured data.

For varying samples, a numeric `bandwidth` is forwarded as the SciPy KDE bandwidth factor. A singleton or constant sample uses an explicit Gaussian fallback; in that path the same value is the Gaussian scale in data units, or 5% of the common range when omitted. Empty samples have no curve. `joyplot_scale` changes the line-profile amplitude when applicable and does not apply to filled/strip modes.

### Choose lines, violins or density colours

The same replicate data can be displayed as KDE outlines, filled violins or compact density strips. A common support range keeps the views comparable; smoothing is an estimator, not another set of measured observations.

Complete runnable Python (Guide target: `code/03_ts_densities.py`)

Choose lines, violins or density colours (Guide figure: `assets/03_ts_densities__outline.png`)

Choose lines, violins or density colours (Guide figure: `assets/03_ts_densities__strip.png`)

Choose lines, violins or density colours (Guide figure: `assets/03_ts_densities__violin.png`)


## 3.12 Use overlap to compare distribution profiles

`anno_joyplot` draws filled overlapping ridges from the native KDE estimates. `scale` controls overlap and `transparency` is the fraction made transparent, so native opacity is `1 - transparency`. The drawings stay inside their displayed heatmap slice. Use a common support range when comparing several profiles; larger ridges do not imply more observations.

### Layer distribution profiles within group boundaries

Ridgelines trade overlap for compactness. Scale changes the permitted overlap; alpha changes transparency. Curves remain clipped to their own displayed slice.

Complete runnable Python (Guide target: `code/03_ts_ridges.py`)

Layer distribution profiles within group boundaries (Guide figure: `assets/03_ts_ridges__compact.png`)

Layer distribution profiles within group boundaries (Guide figure: `assets/03_ts_ridges__overlap.png`)


## 3.13 Fold ordered traces into horizon bands

`anno_horizon` takes an ordered vector per item. Amplitude is folded into bands, with separate positive and negative colours. `bands`/`n_slice`, explicit `slice_size`, `normalize`, `negative_from_top` and `gap` control the compact encoding. The gap is physical millimetres between item slots, reducing the drawable slot width.

The default preserves a shared amplitude reference. Per-item normalisation answers a shape question and removes absolute amplitude comparability between items; select it explicitly. Keep the original heatmap alongside the folded trace when magnitude is important.

### Fold signed profiles into compact bands

Each row contains an ordered trace. Horizon bands fold amplitude while keeping sign in separate colours. Shared scaling and per-item normalisation are shown separately because they support different comparisons.

Complete runnable Python (Guide target: `code/03_ts_horizons.py`)

Fold signed profiles into compact bands (Guide figure: `assets/03_ts_horizons__normalised.png`)

Fold signed profiles into compact bands (Guide figure: `assets/03_ts_horizons__shared.png`)


## 3.14 Give text enough space and a clear anchor

`anno_text` uses escaped item text and retains source IDs separately. `location` is a cross-band fraction: left-to-right for row annotations, bottom-to-top for column annotations. `just` chooses the text anchor and `rot` is an explicit rotation. `offset` is a retained alias for location, with an explicitly supplied location taking precedence.

Text graphical parameters accept colour, point-sized font size, face and one font family. A direct native `fontsize` argument uses canvas units instead. A readable label may require a larger physical collection width/height; reducing the font indefinitely is not a substitute for space.

### Position readable item labels deliberately

Printed labels can differ from source IDs. Location chooses depth within the band, justification controls text anchoring, and rotations are explicit. XML-sensitive text is escaped.

Complete runnable Python (Guide target: `code/03_ts_text.py`)

Position readable item labels deliberately (Guide figure: `assets/03_ts_text__columns.png`)

Position readable item labels deliberately (Guide figure: `assets/03_ts_text__rows.png`)


## 3.15 Combine a number with its bar length

`anno_numeric` gives each observation a bar and formatted label. `rg` fixes the bar range in the original data units. When `x_convert` is supplied, it transforms both the bar values and the two range endpoints. `formatter` formats one scalar; `labels_format` receives a vector and conflicts with formatter. `x_convert` transforms the vector used for bar length while labels still describe original values. Each callback receives private data.

Use `labels_gp`, `labels_offset` (mm), `bg_gp`, `bar_width`, `round_corners`, `r` (mm) and `align_to` for the bar/label presentation. `align_to` accepts left, right or numeric zero. A transformed/aligned bar cannot silently reuse the inherited point-axis geometry; unsupported axis/background combinations are rejected.

### Combine numbers with a measured bar scale

Numeric labels and bars can share a track. Formatting operates on original values; an optional conversion changes bar length. A second view demonstrates signed zero-anchored values.

Complete runnable Python (Guide target: `code/03_ts_numeric.py`)

Combine numbers with a measured bar scale (Guide figure: `assets/03_ts_numeric__percent.png`)

Combine numbers with a measured bar scale (Guide figure: `assets/03_ts_numeric__signed.png`)


## 3.16 Assign your own graphics to explicit states

`anno_customize` accepts either `panel_fun` or a category-to-function `graphics` mapping. Each callback receives the complete item rectangle and original name. A category without a registered function draws no category-specific symbol. Values used as graphics keys must be hashable.

Native primitive helpers work in PNG, SVG and PDF. A raw `sink.write` escape hatch is available, but arbitrary SVG features or browser scripts do not automatically have a PDF/raster counterpart. Keep portable drawings within the supplied panel bounds.

### Define category-specific native graphics

A graphics dictionary maps states to small drawing functions. The same portable rectangle/line/text primitives reach all three exports. No hidden global drawing state is needed.

Complete runnable Python (Guide target: `code/03_ts_custom.py`)

Define category-specific native graphics (Guide figure: `assets/03_ts_custom__graphics.png`)


## 3.17 Mark a few observations without labelling every row

`anno_mark` draws labels and leaders for selected items. Named `at` values bind source IDs; integer positions require `n` and are zero-based. `avoid_overlap` uses bounded label alignment, so the available band and heatmap height still matter.

`labels_gp`, `lines_gp`/`link_gp`, `labels_rot`, `padding`, link size and `extend` control the label geometry. Padding, leader sizes and extension are millimetres. Use unique source IDs when marks must survive reordering or selection.

### Label only selected observations

A mark track identifies a few named units. Leaders and bounded label alignment preserve the connection even after reordering; the source identifier is the binding key.

Complete runnable Python (Guide target: `code/03_ts_marks.py`)

Label only selected observations (Guide figure: `assets/03_ts_marks__original.png`)

Label only selected observations (Guide figure: `assets/03_ts_marks__reverse.png`)


## 3.18 Connect item groups to a separate panel

`anno_link` and `anno_zoom` share the native group-panel implementation. `align_to` maps group names to item IDs or zero-based integer positions with `n`. Groups can be noncontiguous but cannot overlap. The callback receives the actual selected source names in its displayed region.

`size`, `gap`, `link_width` or column-oriented `link_height` are millimetres. `extend` is a nonnegative fraction, and `internal_line` selects the internal correspondence lines. Panel sizing is explicit; this interface does not create an external plotting-library viewport. A callback can calculate and draw a group profile from the original matrix.

### Connect selected items to group panels

Non-overlapping ID groups can link to separate summary panels. The callback receives the final names, so the summary can read the correct original measurements after row reordering.

Complete runnable Python (Guide target: `code/03_ts_links.py`)

Connect selected items to group panels (Guide figure: `assets/03_ts_links__panels.png`)


## 3.19 Use measured text boxes for longer notes

A longer note needs wrapping, padding and a measured background rather than a dense item label. TileSig provides standalone `TextBox` scenes and grouped row annotations that connect those scenes to source observations.

### 3.19.1 Construct and measure the note

`textbox_grob` and `gt_render` return a `TextBox`; they do not parse HTML, Markdown or LaTeX. Text may be a string or a sequence of independently styled segments. One box uses one font family. `max_width` is millimetres; padding, text spacing and line spacing are points.

`word_wrap`, `add_new_line`, `first_text_from`, background style and rounded corners control the native layout. `measure` returns width and height in the requested unit, `draw` appends the scene at a top-left pixel coordinate, and `save` writes an independent PNG/SVG/PDF.

### Construct a measured native text box

TextBox lays out text segments with physical font sizes, padding and optional wrapping. It can be saved independently; mixed segment colours and faces share one font family.

Complete runnable Python (Guide target: `code/03_ts_textboxes.py`)

Construct a measured native text box (Guide figure: `assets/03_ts_textboxes__box.png`)


### 3.19.2 Connect notes to displayed row groups

`anno_textbox(groups, text)` maps group labels to notes; `align_to=...` is an alternative spelling for the group specification. Groups may be a Series/vector or an index-group mapping with `n`. Note values may be strings, text sequences or DataFrames whose first column contains words and whose additional columns specify segment styles.

Grouped text boxes support row orientation on left/right. `by='anno_link'` repels boxes within a slice; `by='anno_block'` keeps group centres. Disjoint runs receive separate boxes. `max_groups` bounds fragmentation; `overflow` chooses warning or error for crowded runs, and a box taller than its whole slice is rejected.

With a single argument, `anno_textbox(labels)` retains the simpler multiline item-text interface. It is a different mode from group-to-note mapping.

### Attach notes to row groups

Group notes are wrapped native boxes connected to contiguous displayed runs. Link placement repels nearby boxes; block placement keeps them centred on their group. A split boundary is never bridged.

Complete runnable Python (Guide target: `code/03_ts_group_text.py`)

Attach notes to row groups (Guide figure: `assets/03_ts_group_text__centred.png`)

Attach notes to row groups (Guide figure: `assets/03_ts_group_text__linked.png`)


## 3.20 Summarise items or orthogonal slices

`anno_summary(mode='item')` retains the native per-item summary path. `mode='slice'` reads the displayed owning heatmap and requires one column for a column annotation or one row for a row annotation. A categorical heatmap produces within-slice category proportions; numeric values produce a distribution box for each slice. The original values and group membership remain unchanged.

Use `summary_data(heatmap)` on a slice-summary track to inspect its group table. A numeric result contains arrays of group samples; a categorical result is a proportion DataFrame. These are descriptive summaries, not uncertainty estimates or new clustering results.

### Summarise exactly the groups being shown

An item summary and a slice summary are different operations. Slice summaries require a one-column or one-row heatmap. Categorical proportions and numeric distributions are shown in separate examples.

Complete runnable Python (Guide target: `code/03_ts_summaries.py`)

Summarise exactly the groups being shown (Guide figure: `assets/03_ts_summaries__categorical.png`)

Summarise exactly the groups being shown (Guide figure: `assets/03_ts_summaries__items.png`)

Summarise exactly the groups being shown (Guide figure: `assets/03_ts_summaries__numeric.png`)


## 3.21 Assemble and control complete annotation collections

A collection combines simple data and annotation objects under stable track names. Existing objects are attached on the collection's side. `df` columns come first, followed by explicit named tracks. Use `df` when a metadata column name conflicts with a constructor option.

### 3.21.1 Set common appearance and track visibility

Track-wise controls accept a scalar, a sequence of the appropriate length or a mapping keyed by track name, according to the option. `show_legend`, `show_annotation_name` and `border` can therefore target particular tracks. Legends for simple tracks come from their colour mappings; a custom drawing does not automatically define a matching legend.

`annotation_legend_param` maps track names to legend keyword dictionaries. `gp` controls simple-cell outlines at collection level, while annotation objects retain their own point/line/shape properties. Unknown collection keys can look like new data-track names because `**tracks` is an intentional data interface; use the explicit documented keyword names.

### Assemble a small dashboard of aligned tracks

A collection combines category cells, points and text. Track-wise visibility, borders, gaps and legend controls let the reader focus on the relevant metadata. Factory defaults remain unchanged.

Complete runnable Python (Guide target: `code/03_ts_collections.py`)

Assemble a small dashboard of aligned tracks (Guide figure: `assets/03_ts_collections__dashboard.png`)


### 3.21.2 Choose physical band sizes

`simple_anno_size` sets the default thickness of simple tracks in millimetres. `annotation_width` applies to row tracks; `annotation_height` to column tracks. They accept track-specific sizes. `width` or `height` constrains the complete collection's band allocation, after its explicit gaps are reserved. Total and individual size constraints conflict rather than silently overriding one another.

A multicolumn simple annotation has several bands, while a multiseries point/bar/distribution annotation normally remains one band. Native track `height` and collection `height` are different interfaces: direct `_Track` height is canvas pixels; a collection's height is physical millimetres. Prefer a collection size when preparing comparable figures at different DPI.

### Distinguish band thickness from total canvas size

Collection sizes are physical millimetres. A complete thickness is divided across bands after track gaps are reserved. Individual sizes and a total constraint are separate choices.

Complete runnable Python (Guide target: `code/03_ts_sizes.py`)

Distinguish band thickness from total canvas size (Guide figure: `assets/03_ts_sizes__individual.png`)

Distinguish band thickness from total canvas size (Guide figure: `assets/03_ts_sizes__total.png`)


### 3.21.3 Set display headings without changing track IDs

`annotation_label` changes printed headings while the internal track name remains available for selection and decorations. Control the heading side, rotation, point-sized text style, physical offset, visibility and alignment independently. Allowed name sides depend on row/column orientation.

### Separate annotation names from printed headings

Internal track names stay stable while display labels, name sides, offsets, rotation, visibility and text styles can change. Name alignment is a collection setting.

Complete runnable Python (Guide target: `code/03_ts_labels.py`)

Separate annotation names from printed headings (Guide figure: `assets/03_ts_labels__names.png`)


## 3.22 Inspect and reuse annotation objects

`get_annotation_names`, `get_annotation` and `nobs` expose names, an independent selected track and the common item count. `subset_annotation` selects items/tracks by indices, IDs or boolean/slice selectors as documented; `rename_annotations` and `concat_annotations` return independent collections. Concatenation requires compatible orientation, item count and named identities.

`attach_annotation` returns a heatmap with copied attachments. `resize_annotation` returns a copy with a requested total band allocation. `annotation_size` reports aggregate band thickness and the requested along-axis length in millimetres; it excludes collection gaps, labels, legends and canvas margins. This is not a complete exported-canvas bounding box.

`draw_annotation` saves an independent component or returns SVG text. `get_color_mapping_list`, `get_legend_param_list` and `draw_annotation_legend` inspect or export the associated legend configuration. Bare collections also expose `save`; ordinary list indexing selects a contained object, while the explicit copying functions are preferable for independent editing.

### Inspect, select, rename and reuse annotations

Annotation operations return copies. Select observations by ID, select tracks by name, rename them and combine compatible collections. Standalone saving is useful when preparing a separate legend or dashboard component.

Complete runnable Python (Guide target: `code/03_ts_operations.py`)

Inspect, select, rename and reuse annotations (Guide figure: `assets/03_ts_operations__attached.png`)

Inspect, select, rename and reuse annotations (Guide figure: `assets/03_ts_operations__legend.png`)

Inspect, select, rename and reuse annotations (Guide figure: `assets/03_ts_operations__resized.png`)

Inspect, select, rename and reuse annotations (Guide figure: `assets/03_ts_operations__standalone.png`)


## 3.23 Build a reusable annotation from a small Python rule

A custom annotation can be an ordinary factory function that validates data and returns `anno_customize`. The native object then participates in source-ID alignment, collection sizing and export. Keep callback inputs explicit and place numerical transformations before drawing whenever they can be prepared once.

### Package an annotation rule as an ordinary Python function

A reusable factory owns its data validation and returns a native annotation. Its callback receives an explicit panel rather than hidden drawing state. The caller can still combine, reorder and export it.

Complete runnable Python (Guide target: `code/03_ts_factories.py`)

Package an annotation rule as an ordinary Python function (Guide figure: `assets/03_ts_factories__factory.png`)


### 3.23.1 Use one callback for every displayed item

An `AnnotationPanel` carries `indices`, `names`, `values`, `direction`, group information and pixel geometry. Its helper `rect` fills the panel, `text` centres an escaped label, and `line` takes absolute canvas endpoints. Font size and helper stroke widths use canvas pixels. This protocol differs from the normalised decoration context and the heatmap-body slice context introduced earlier.

The callback runs again for every export. An external list used for diagnostics therefore accumulates one visit per item per format. Expensive summaries should be prepared outside the callback. Do not assume a displayed position is the original source position; use `names` for data lookup.

### Draw one item at a time with explicit geometry

The per-item callback exposes the actual item ID, displayed index, value and pixel rectangle. It draws a small gauge with canvas coordinates and records which source items were visited.

Complete runnable Python (Guide target: `code/03_ts_item_callback.py`)

Draw one item at a time with explicit geometry (Guide figure: `assets/03_ts_item_callback__gauges.png`)


## Function reference and next review

The complete annotation reference below expands the Python signatures and inherited options, units, public attributes, return values, selection behaviour and error conditions. The editable chapter, standalone scripts and output records form the review checkpoint for this chapter. Later chapters will develop aligned panels, complete legends and more specialised composition.
