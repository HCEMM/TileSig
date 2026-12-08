> Bundled User Guide text: Chapter 5, Explain colours and symbols. Original: `LEGENDS.md`; website target: `index.html#chapter-5`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 5 Explain colours and symbols

A useful legend explains the encoding that is actually drawn. Numeric values may need a colour bar, categories need named swatches, and points or traces need matching symbols. These explanations can share a figure without sharing one mapping or one orientation.

This chapter builds the keys first, then attaches them to a simulated instrument-run matrix. Eight modules are measured over twelve runs, with a module-state track and a relative-load track. Numeric deviations use arbitrary simulation units. The data are generated locally with a fixed seed; the examples make no empirical measurement or uncertainty claim.

## 5.1 Start with the colour mapping

Create a continuous mapping with `colorRamp2`, or a categorical mapping with `ColorMapping(colors=...)`. Reuse that object when constructing a standalone legend with `color_mapping_legend`. `Legend` is the lower-level constructor for an explicit numeric bar or categorical key.

The mapping owns the value-to-colour relationship. Legend labels explain it. Changing a printed label does not rename a source category or transform a numeric value. When a physical unit is known, put it in the title; the examples use `a.u.` for arbitrary units.

### Build a key from the same mapping as the cells

A numeric deviation scale and named module states use independent colour mappings. Reusing a mapping object keeps the legend and the plotted values consistent. The units are arbitrary simulation units.

Complete runnable Python (Guide target: `code/05_ts_first_keys.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_first_keys__metadata.json`)

Build a key from the same mapping as the cells (Guide figure: `assets/05_ts_first_keys__numeric_and_categorical.png`)


### 5.1.1 Separate colour anchors from reading marks

Colour anchors define interpolation. Printed ticks help a reader interpret the scale and need not include every anchor. Automatic ticks use rounded native values within the mapping domain. Explicit `at` chooses particular values, and `labels` supplies their printed descriptions.

`label_format` formats implicit numeric labels; explicit labels take precedence. A deliberately chosen semantic label such as “At baseline” should correspond to a defined numeric anchor, rather than suggest a statistical conclusion.

### Distinguish colour anchors from printed ticks

The same three colour anchors can have rounded automatic ticks or an explicit three-label reading guide. Selecting labels does not change the colour mapping.

Complete runnable Python (Guide target: `code/05_ts_breaks.py`)

Distinguish colour anchors from printed ticks (Guide figure: `assets/05_ts_breaks__tick_choices.png`)


### 5.1.2 Keep category identity and missingness explicit

A categorical mapping retains an explicit level order or the insertion order of its colour dictionary. `at` can select and reorder its legend entries. Missing values are separate from valid category levels: `show_na=True` adds the mapping's missing colour and `na_label` names it.

A continuous mapping saturates beyond its outer anchors. Legend ticks and numeric swatch values must lie inside that domain. Missing/nonfinite observations receive the missing colour; they do not become zero-valued observations.

### Set category order and include a missing-value key

The mapping keeps its insertion order. at selects and reorders levels; labels changes the printed names. A missing-value key is an explicit request, independent of the listed categories.

Complete runnable Python (Guide target: `code/05_ts_categories.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_categories__metadata.json`)

Set category order and include a missing-value key (Guide figure: `assets/05_ts_categories__ordered_categories.png`)


## 5.2 Make a numeric key readable

The bar direction and its location in the final figure are separate decisions. A horizontal bar is often useful below a wide matrix; a vertical bar can sit beside a taller panel. Use physical dimensions to reserve room for the scale, then measure the complete object to include its text.

### 5.2.1 Control the bar body and orientation

For a vertical numeric key, `legend_height` sets a minimum body length and `grid_width` sets its width. For a horizontal key, use `legend_width` and `grid_height`. Titles, labels and export padding add to those dimensions. A vertical key can grow to fit its labels; the requested minimum height is not a clipping boundary.

`direction` on a discrete legend does not transpose its category table. The categorical layout uses `nrow`, `ncol` and `by_row` instead.

### Size the scale body independently of its text

Vertical bars use legend_height and grid_width. Horizontal bars use legend_width and grid_height. Text, title gaps and export padding add to the complete measured size; a crowded vertical scale can grow beyond a requested minimum height.

Complete runnable Python (Guide target: `code/05_ts_dimensions.py`)

Size the scale body independently of its text (Guide figure: `assets/05_ts_dimensions__horizontal_body.png`)

Size the scale body independently of its text (Guide figure: `assets/05_ts_dimensions__vertical_bodies.png`)


### 5.2.2 Style the text that carries the meaning

`labels_gp` and `title_gp` accept colour, point size, font face and font family. Label properties can be sequences, recycled across entries. The whole scene uses one resolved font family; the native renderer measures the same family it draws.

Titles can sit above the key or beside it, with rotated variants available through `title_position`. Plain Unicode characters can express symbols such as Δ and subscript digits. Strings are not parsed as HTML, Markdown or mathematical expressions, and one label cannot mix multiple inline font styles.

### Style complete labels and use meaningful Unicode

Per-label colours, font faces and sizes can emphasise a reference value. Titles and labels are plain Unicode strings; Δ and subscripts are text, without an expression or HTML parser.

Complete runnable Python (Guide target: `code/05_ts_text.py`)

Style complete labels and use meaningful Unicode (Guide figure: `assets/05_ts_text__emphasise_baseline.png`)

Style complete labels and use meaningful Unicode (Guide figure: `assets/05_ts_text__rotated_title.png`)


### 5.2.3 Resolve nearby labels without moving their values

Closely spaced values can need more room than the gradient itself. The native layout keeps each label centred at the true numeric coordinate and uses additional text lanes to avoid collisions. Increasing the bar length, shortening labels or rotating horizontal labels can reduce the number of lanes.

These lanes are part of the measured legend. No diagonal leader lines or displaced numeric coordinates are introduced. Always inspect the resulting figure when deliberately choosing several nearby ticks.

### Keep crowded labels at their true numeric coordinates

Nearby ticks retain their numeric positions. The native layout adds separate text lanes when needed. A longer bar or rotated horizontal labels can make those lanes easier to read.

Complete runnable Python (Guide target: `code/05_ts_crowding.py`)

Keep crowded labels at their true numeric coordinates (Guide figure: `assets/05_ts_crowding__horizontal_lanes.png`)

Keep crowded labels at their true numeric coordinates (Guide figure: `assets/05_ts_crowding__vertical_lanes.png`)


### 5.2.4 Choose tick bands and precision

Continuous ticks are bands drawn inside the colour bar. `tick_color` is independent of `border`. `tick_width` specifies point thickness; `tick_thickness` instead uses the native 256-step gradient geometry. Supply one thickness interface at a time. An explicit `tick_length` retains the alternative inward-tick style.

`tick_positions` chooses one to five distinct fractions of the full domain. Fractions have at most three decimal places. This is an alternative to `at` and `break_dist`, not an additional transformation of them. Use numeric precision that distinguishes the selected values without implying unsupported measurement precision.

### Set tick bands and numeric precision explicitly

Tick bands span the bar cross-section by default. tick_width uses points, while tick_thickness uses the 256-step gradient geometry. Relative tick_positions is a separate interface and cannot be combined with at or break_dist.

Complete runnable Python (Guide target: `code/05_ts_tick_style.py`)

Set tick bands and numeric precision explicitly (Guide figure: `assets/05_ts_tick_style__point_width.png`)

Set tick bands and numeric precision explicitly (Guide figure: `assets/05_ts_tick_style__relative_ticks.png`)


## 5.3 Explain deliberate changes in scale geometry

Changing a legend's direction of increase or the visual space allocated to intervals can be useful. Both changes must remain consistent with the colour mapping, and a nonuniform visual allocation should be named explicitly.

### 5.3.1 Reverse presentation while retaining the mapping

A strictly decreasing `at` sequence reverses the gradient and the tick coordinates together: low values appear at the top of a vertical key, or at the right of a horizontal one. The data and mapping are unchanged. Reversing only the printed label strings would give a misleading explanation and should be avoided.

### Reverse a scale without reversing the data

Strictly decreasing at reverses the bar and the label coordinates together. The mapping and the heatmap values retain their original meaning.

Complete runnable Python (Guide target: `code/05_ts_reverse.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_reverse__metadata.json`)

Reverse a scale without reversing the data (Guide figure: `assets/05_ts_reverse__horizontal_reverse.png`)

Reverse a scale without reversing the data (Guide figure: `assets/05_ts_reverse__vertical_reverse.png`)


### 5.3.2 Give intervals equal or weighted visual lengths

`break_dist=1` assigns equal visual lengths to the explicit intervals. A positive sequence assigns relative lengths in the order of `at`; it must contain one value per interval. The ticks must be monotonic and include both mapping endpoints.

With unequal numeric intervals this creates a piecewise visual scale. Colours at the labelled values stay attached to those values, but equal millimetres no longer mean equal numeric differences. The example titles distinguish numeric, equal-interval and weighted spacing.

### Allocate visual space to unequal numeric intervals

Three scales represent the same mapping. Equal or weighted break_dist changes the visual distance between the explicit endpoints, so the scale becomes piecewise rather than numerically uniform. State that choice in the title.

Complete runnable Python (Guide target: `code/05_ts_distance.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_distance__metadata.json`)

Allocate visual space to unequal numeric intervals (Guide figure: `assets/05_ts_distance__interval_budgets.png`)


### 5.3.3 Distinguish a colour threshold from a data claim

A deliberate change in colour can be represented by two nearly adjacent anchors. That encodes a display threshold; it does not establish an observed discontinuity, a detection limit or a fitted decision boundary. Show its value explicitly and retain enough room around it to understand the two regimes.

### Show an abrupt colour transition explicitly

Two almost adjacent anchors create a deliberate change at a threshold. This is a colour-encoding demonstration, not a fitted discontinuity in observations. Numeric spacing and a piecewise visual allocation are shown separately.

Complete runnable Python (Guide target: `code/05_ts_transition.py`)

Show an abrupt colour transition explicitly (Guide figure: `assets/05_ts_transition__threshold_numeric.png`)

Show an abrupt colour transition explicitly (Guide figure: `assets/05_ts_transition__threshold_piecewise.png`)


## 5.4 Arrange named keys for categories

Discrete legends can describe categorical observations or selected reference colours from a numeric mapping. In both cases, entry order should have an explicit meaning. Row and column arrangement changes presentation rather than category identity.

### 5.4.1 Sample reference colours without binning the matrix

`color_mapping_legend(mapping, color_bar="discrete")` samples the mapping at the selected `at` values. The result is a set of swatches with printed labels. It does not introduce intervals or convert continuous observations into categories. A title such as “Selected reference colours” makes that distinction clear.

### Sample discrete keys from a continuous mapping

A continuous scale can be explained by selected colour swatches. This changes the legend presentation; it does not bin, round or replace the matrix values.

Complete runnable Python (Guide target: `code/05_ts_sampled.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_sampled__metadata.json`)

Sample discrete keys from a continuous mapping (Guide figure: `assets/05_ts_sampled__gradient_and_samples.png`)


### 5.4.2 Fill rows or columns in a predictable order

`ncol` requests a column count; `nrow`, when supplied, takes precedence. By default entries fill down columns. `by_row=True` fills across rows. Use `row_gap` and `column_gap` to separate grid rows and columns; `gap` is the separate key-to-label clearance.

`colors` supplies explicit colours. If it is omitted, the native discrete palette supplies them; `discrete_palette` selects that palette. An explicit colour mapping is useful when the same categories appear in several figures.

### Choose how categories fill rows and columns

ncol or nrow controls a discrete key grid. Column-major filling is the default; by_row=True fills across rows. Row and column gaps are physical millimetres, separate from the key-to-label gap.

Complete runnable Python (Guide target: `code/05_ts_grids.py`)

Choose how categories fill rows and columns (Guide figure: `assets/05_ts_grids__column_major.png`)

Choose how categories fill rows and columns (Guide figure: `assets/05_ts_grids__one_row.png`)

Choose how categories fill rows and columns (Guide figure: `assets/05_ts_grids__row_major.png`)


### 5.4.3 Allow descriptions to occupy multiple lines

Newline characters create multiline labels and titles. A categorical grid row grows to fit its labels, and the grid swatch shares the row height. This is useful for concise status descriptions. Longer prose belongs in the caption rather than a very wide key.

### Reserve room for multiline category descriptions

Newline characters create multiline text. Discrete grid rows grow to fit the labels; their swatches share the row height. Titles can also use line breaks.

Complete runnable Python (Guide target: `code/05_ts_multiline.py`)

Reserve room for multiline category descriptions (Guide figure: `assets/05_ts_multiline__multiline_labels.png`)


## 5.5 Match the marks used in the figure

A colour swatch is only one kind of explanation. `type="points"`, `"lines"` or `"boxplot"` provides a matching key for those visual marks. Point shape uses `pch`, point diameter uses `size` in millimetres, and `legend_gp` supplies fill, outline colour and line width in points.

### 5.5.1 Use symbols with distinct visual roles

Point shape provides an additional cue alongside colour. Ordinary point and line keys have a configurable `background`; the examples use white. A boxplot key is a schematic distribution symbol and contains no computed quartiles or whisker statistics.

### Use point, line and schematic distribution keys

A legend key should match the mark it explains. Point shape and size, line colour and width, and box-like distribution keys are independent of the numeric colour scale. A boxplot key is a schematic symbol, not a data summary.

Complete runnable Python (Guide target: `code/05_ts_symbols.py`)

Use point, line and schematic distribution keys (Guide figure: `assets/05_ts_symbols__three_key_types.png`)


### 5.5.2 Draw an explicit custom key

`graphics` accepts one callback or an ordered callback per entry. A callback receives a `DrawingContext` with normalized coordinates increasing rightwards and downwards. Its rectangle, line, circle and text methods draw through the native sink. Stroke widths and callback text sizes use canvas pixels, while the allotted key box uses the legend's physical dimensions.

The callback must keep its painted footprint inside that box; arbitrary external drawing cannot be measured automatically. Segmented traces can be drawn from short line segments. There is no `legend_gp["lty"]` option.

### Draw custom keys in their allotted boxes

A callback receives one DrawingContext with a normalized top-left coordinate system. Keep all marks inside that box. Here a solid trace, segmented trace and crossed sample explain three processing states.

Complete runnable Python (Guide target: `code/05_ts_callbacks.py`)

Draw custom keys in their allotted boxes (Guide figure: `assets/05_ts_callbacks__custom_processing_keys.png`)


## 5.6 Pack and measure a complete explanation

`packLegend(*keys)` and `PackedLegends(*keys)` create the same kind of pack. A dynamic sequence can be supplied through `list=keys`. Packing retains the individual legend objects; layout may use temporary copies when it needs to reflow an otherwise unconstrained categorical grid.

### 5.6.1 Wrap complete legends within physical bounds

A vertical pack flows downwards and can wrap into columns under `max_height`. A horizontal pack can wrap into rows under `max_width`. `row_gap` and `column_gap` set the corresponding clearances. These bounds include the chosen padding. Impossible bounds raise an error instead of dropping entries.

The pack direction does not rotate its members. A horizontal row of vertical numeric bars is therefore valid. Set each bar's `direction` separately when a horizontal bar is intended.

### Wrap a set of keys to a physical budget

The pack direction controls how complete legends flow, independently of the direction of each numeric bar. max_height wraps a vertical pack into columns; max_width wraps a horizontal pack into rows. Bounds include the standard 2 mm export padding.

Complete runnable Python (Guide target: `code/05_ts_packing.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_packing__metadata.json`)

Wrap a set of keys to a physical budget (Guide figure: `assets/05_ts_packing__wrapped_columns.png`)

Wrap a set of keys to a physical budget (Guide figure: `assets/05_ts_packing__wrapped_rows.png`)


### 5.6.2 Measure the object that will actually be exported

`Legend.measure` includes the title and labels without standalone export padding. `legend_body_size` excludes the title but includes body labels and any missing-value key; it is not the size of the gradient rectangle alone. `PackedLegends.measure` includes 2 mm padding per side by default, while `legend_size(pack)` excludes it.

Supported units are `mm`, `pt` and `px`. Physical dimensions can differ slightly across DPI values because native text uses rounded font metrics. The metadata download records the example's resolved sizes.

`save` exports native PNG, SVG or PDF and returns `None`. `draw(key)` returns SVG text; `draw(key, path)` saves and returns the original object. A legend export has a 20-million-pixel area budget and a 10000-pixel dimension limit. Larger physical layouts can need a lower DPI or a different arrangement.

### Measure the key, its body and the exported pack

Legend.measure includes title and labels but no standalone export padding. legend_body_size excludes the title yet includes body labels and any missing-value key. PackedLegends.measure includes 2 mm padding by default; legend_size measures the same pack without padding.

Complete runnable Python (Guide target: `code/05_ts_measure.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_measure__metadata.json`)

Measure the key, its body and the exported pack (Guide figure: `assets/05_ts_measure__measured_pack.png`)


## 5.7 Attach keys to their source tracks

Heatmaps and simple annotations derive automatic legends from their mappings. Configure a matrix key with `heatmap_legend_param`; configure annotation keys by exact track name in `annotation_legend_param`. A heatmap-level matching annotation setting takes precedence over the attached track's setting.

### 5.7.1 Configure numeric and categorical context together

Different annotation tracks can have independent key titles, tick values and entry orders. Their data bands still follow the same source identities as the matrix columns. A numeric annotation's mapping is separate from the matrix mapping even when both use a similar colour family.

### Configure numeric and categorical annotation keys

Automatic legends use the same mapping as their matrix or simple annotation. Track-specific settings change their titles, selected breaks and printed labels. Heatmap-level annotation settings can override matching track settings.

Complete runnable Python (Guide target: `code/05_ts_automatic.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_automatic__metadata.json`)

Configure numeric and categorical annotation keys (Guide figure: `assets/05_ts_automatic__automatic_keys.png`)


### 5.7.2 Hide a key while retaining its observations

`show_heatmap_legend=False` suppresses the automatic matrix key. Annotation `show_legend` accepts a scalar, sequence or per-track mapping. Suppressing a key does not remove or transform the annotation data. Keep enough explanation elsewhere for the resulting figure to remain interpretable.

### Hide explanations independently of the plotted tracks

show_heatmap_legend hides the automatic matrix legend. A per-track show_legend mapping hides selected annotation legends while retaining their data bands. Explicit manual legends have their own opt-in lists.

Complete runnable Python (Guide target: `code/05_ts_visibility.py`)

Hide explanations independently of the plotted tracks (Guide figure: `assets/05_ts_visibility__matrix_and_state.png`)

Hide explanations independently of the plotted tracks (Guide figure: `assets/05_ts_visibility__state_only.png`)


### 5.7.3 Change automatic key presentation without changing cells

The automatic legend factory also accepts `color_bar="discrete"`. Its numeric swatches are sampled from the resolved heatmap mapping, which retains the same domain and values. The two examples use the same original matrix, explicit colour mapping and explicit `vmin=-2, vmax=2` domain. Colour anchors alone do not replace the native heatmap's domain-selection settings; choose limits explicitly when the legend must span specified endpoints.

### Change only an automatic legend to swatches

The exact same deviation matrix is shown with a gradient or discrete reference keys. The explicit colour mapping and z_score=False keep cell colours and values identical.

Complete runnable Python (Guide target: `code/05_ts_automatic_samples.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_automatic_samples__metadata.json`)

Change only an automatic legend to swatches (Guide figure: `assets/05_ts_automatic_samples__continuous_key.png`)

Change only an automatic legend to swatches (Guide figure: `assets/05_ts_automatic_samples__discrete_key.png`)


## 5.8 Place and share explanations across panels

Legend locations are set on the child heatmaps before composition. `heatmap_legend_side` and `annotation_legend_side` independently accept `left`, `right`, `top` or `bottom`. Annotation side `None` inherits the matrix-key side.

### 5.8.1 Separate the location from each key's direction

Automatic numeric keys use a horizontal bar at top/bottom and a vertical bar at left/right unless their own `direction` is explicit. A discrete key can use `nrow=1` to make a compact bottom explanation. Manually supplied legends retain their own direction.

### Place numeric and annotation keys on independent sides

The legend side chooses a packing region; the direction of an individual numeric bar is a separate choice. Automatic bars follow their side unless direction is explicitly supplied. Named categories can be put in one row for a bottom key.

Complete runnable Python (Guide target: `code/05_ts_sides.py`)

Place numeric and annotation keys on independent sides (Guide figure: `assets/05_ts_sides__bottom.png`)

Place numeric and annotation keys on independent sides (Guide figure: `assets/05_ts_sides__left.png`)

Place numeric and annotation keys on independent sides (Guide figure: `assets/05_ts_sides__right.png`)

Place numeric and annotation keys on independent sides (Guide figure: `assets/05_ts_sides__top.png`)


### 5.8.2 Move annotations into the matrix-key region

`merge_legends=True` places annotation keys on `heatmap_legend_side`. It keeps their mark types, mapping domains and individual orientations. The native grouping policy follows assigned sides, with automatic keys ordered from top context through matrix and lower/side context. There is no separate orientation-dependent grouping switch.

When composing several heatmaps, set the intended side/merge policy consistently on those children. A setting on one child does not rewrite the others' configurations.

### Group explanations while retaining their mark types

By default legend groups follow their assigned sides. merge_legends=True moves annotation keys to heatmap_legend_side. It does not rotate manually supplied keys or merge distinct colour domains into one mapping.

Complete runnable Python (Guide target: `code/05_ts_merge.py`)

Group explanations while retaining their mark types (Guide figure: `assets/05_ts_merge__merged.png`)

Group explanations while retaining their mark types (Guide figure: `assets/05_ts_merge__separate.png`)


### 5.8.3 Share only definitions that mean the same thing

Aligned compositions place keys outside the complete group and deduplicate identical complete definitions. The comparison includes mapping domain, title, labels and style. Two keys with the same title and different numeric ranges remain separate. `layout="independent"` retains each child's legend region instead.

### Share identical keys across aligned panels

Aligned compositions deduplicate identical legend definitions, including their mapping domains and styles. A matching title alone does not make two mappings equivalent. Set legend sides on the child heatmaps before composition.

Complete runnable Python (Guide target: `code/05_ts_composition.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_composition__metadata.json`)

Share identical keys across aligned panels (Guide figure: `assets/05_ts_composition__distinct_domains.png`)

Share identical keys across aligned panels (Guide figure: `assets/05_ts_composition__shared_mapping.png`)


## 5.9 Add and reuse custom explanations

Complex tracks can contain information whose meaning cannot be inferred from a colour mapping alone. Construct those keys explicitly, attach them through the appropriate legend list, or export a key as a separate native figure.

### 5.9.1 Add semantic keys for complex marks

`heatmap_legend_list` and `annotation_legend_list` accept a list/tuple of `Legend` objects or a `PackedLegends` object. Its individual legends are copied into the automatic figure layout; pre-existing pack gaps/bounds do not dictate that outer layout. An empty list adds nothing.

Manual keys are independent of automatic legend visibility. They do not change the annotation's drawing style, so the author must use matching symbols and colours. The example adds point and line explanations for two explicit complex tracks.

### Attach explicit keys for complex annotation marks

Point and line tracks do not infer every semantic key from a drawing. Supply Legend objects through annotation_legend_list, or use heatmap_legend_list for additional matrix-side explanations. Their individual orientations are retained.

Complete runnable Python (Guide target: `code/05_ts_manual.py`)

Attach explicit keys for complex annotation marks (Guide figure: `assets/05_ts_manual__explicit_track_keys.png`)


### 5.9.2 Extract a key from a configured source

`draw_heatmap_legend` returns the visible matrix-side keys of a single heatmap as a pack. `draw_annotation_legend` returns annotation keys from a collection or single heatmap. They return `None` when there are none, and can save directly when given a path. The size-query functions report the corresponding resolved source-layout extents.

For a `HeatmapList`, select a uniquely named child first. Its extracted keys use that child's own configuration; they are not a crop of the complete shared composition region. A returned pack has its own export DPI and packing settings.

### Export automatic explanations as independent native figures

draw_heatmap_legend extracts a prepared single heatmap’s matrix-side legends. draw_annotation_legend derives keys from an annotation collection. They return PackedLegends or None, and can also save directly. A complete HeatmapList should first select a named child.

Complete runnable Python (Guide target: `code/05_ts_extract.py`)

Resolved example metadata (JSON) (Guide target: `assets/05_ts_extract__metadata.json`)

Export automatic explanations as independent native figures (Guide figure: `assets/05_ts_extract__matrix_keys.png`)

Export automatic explanations as independent native figures (Guide figure: `assets/05_ts_extract__track_keys.png`)


The function reference below gives every legend/mapping parameter, default, unit, return contract and relevant public attribute, including the native callback methods. This chapter ends at the explanation layer; the following chapter will address drawing additional marks on a prepared figure.
