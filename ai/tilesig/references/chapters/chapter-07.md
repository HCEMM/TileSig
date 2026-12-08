> Bundled User Guide text: Chapter 7, Read multi-event patterns. Original: `EVENTS.md`; website target: `index.html#chapter-7`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 7 Read multi-event patterns

A numeric heatmap assigns one value to a cell. A multi-event matrix can show several named observations in the same cell. TileSig's `oncoPrint` interface draws those event layers with the native heatmap engine, adds summaries and retains named rows and columns for alignment with other panels.

Most examples use eight simulated modules inspected during twelve runs. Shift, Drop and Noise are teaching labels for independent event types. They have no severity ranking or biological meaning. A separate **OncoPrint** example uses genes and simulated samples to show the familiar alteration-table application. Every input is defined locally or generated with a fixed seed. The same representation also describes an equipment log or another collection of binary event flags.

## 7.1 Understand what a cell and a summary count

An event type is either present or absent in a cell. Repeated copies of one token in a string cell are collapsed. Two different types in a cell contribute two type occurrences to a stacked summary, but only one affected cell to its percentage. Mark size is a graphical choice; it does not encode magnitude unless a custom callback explicitly defines that meaning.

### 7.1.1 Start with a named event table

Rows identify modules and columns identify inspection runs. Empty strings mean no supplied event. The default parser also treats missing scalar values as no event. If missing data mean “not measured” in the source, define a separate representation before calling this interface; an empty cell cannot distinguish that state from an observed absence.

The default display keeps input order, hides column names and adds top/right type-count bars and left percentage labels. These examples explicitly enable run names and use readable physical font sizes.

### Read several event types in one cell

Eight simulated modules are inspected over twelve runs. Shift, Drop and Noise are independent event tags. A cell can contain several types; each type contributes once to its count. The percentage counts affected runs once, regardless of co-occurring types.

Complete runnable Python (Guide target: `code/07_ts_first.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_first__metadata.json`)

Read several event types in one cell (Guide figure: `assets/07_ts_first__first_event_view.png`)


### 7.1.2 Separate type occurrences from affected runs

For one module, the default percentage is `100 * affected original runs / all original runs`. A run with three types counts once in the numerator. `pct_include` restricts the types that make a run affected; it does not hide other marks. Count bars instead sum type-presence indicators and can therefore exceed the number of affected cells.

Filtering empty display columns preserves the original percentage denominator. Dynamic fraction bars use the opposite **retained** axis length. Those are different quantities, and the examples below state both denominators explicitly.

### 7.1.3 Read an OncoPrint of gene alterations

An **OncoPrint** places genes in rows and samples in columns. Each cell records which alteration types were supplied for that gene/sample pair. Here a circle means mutation, an upper strip means amplification, and a lower strip means deletion. Several marks can coexist in one cell; their shapes and positions identify types, not alteration magnitude. The matching legend uses the same marks.

The example contains six genes and twelve fully specified **simulated samples**. Light cells mean no alteration in this synthetic table. They do not represent unmeasured or failed assays. Gene names are illustrative; these invented frequencies and combinations describe no patient cohort or biological association.

The top and right stacked bars count type occurrences per sample and gene. A cell with mutation plus deletion contributes two occurrences to those bars. The percentage beside a gene instead counts each affected sample once, using all twelve samples as the denominator. For example, TP53 is affected in six samples and displays 50%, even though its type-occurrence count is seven. Pattern sorting changes display order without changing that denominator.

### Read a gene-by-sample OncoPrint

Six genes and twelve simulated samples illustrate mutation, amplification and deletion. Circles, upper strips and lower strips identify the three types, including co-occurring marks. Stacked bars count type occurrences; percentages count affected samples once out of all twelve. This invented table describes no patient cohort or biological association.

Complete runnable Python (Guide target: `code/07_ts_oncoprint.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_oncoprint__metadata.json`)

Read a gene-by-sample OncoPrint (Guide figure: `assets/07_ts_oncoprint__gene_alterations.png`)


## 7.2 Choose an input representation

`oncoPrint` accepts a two-dimensional event matrix, a mapping from type names to binary matrices, or a long table of individual events. Named pandas objects preserve identity through filtering, ordering and composition. Keep the string forms of row and column IDs unambiguous.

### 7.2.1 Parse scalar strings deliberately

`default_get_type` splits on semicolons, commas and colons and trims whitespace. A custom `get_type(value)` returns an iterable of type names for one scalar cell. It should return an empty iterable for a no-event cell. Returning a bare string would iterate its characters, so return a list or tuple of complete tokens.

### Choose the token separator explicitly

The default parser accepts semicolons, commas and colons, trims whitespace, and treats missing or blank scalars as no event. A custom scalar parser handles a pipe-separated source. Duplicate tokens in one string cell are collapsed.

Complete runnable Python (Guide target: `code/07_ts_parser.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_parser__metadata.json`)

Choose the token separator explicitly (Guide figure: `assets/07_ts_parser__custom_separator.png`)


### 7.2.2 Use a binary matrix for each type

Each type matrix contains only zero/one or boolean values. The mapping key names the event. The combined result stores a tuple of active types at each named row-column intersection. This avoids a delimiter convention when the data already consist of separate flags.

### Provide one binary matrix per type

Named binary matrices describe the same events without delimited strings. Row and column identities bind the matrices. The three arrays below share the same labels, and their combined event tuples equal the string representation.

Complete runnable Python (Guide target: `code/07_ts_binary.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_binary__metadata.json`)

Provide one binary matrix per type (Guide figure: `assets/07_ts_binary__binary_input.png`)


### 7.2.3 Align incomplete identity sets explicitly

`unify_mat_list` returns copied boolean DataFrames on a first-seen union of row and column IDs. Missing intersections are filled with false. `oncoPrint` also applies this alignment when it receives the mapping directly. This fill rule describes absence of a supplied event; it is not a missing-data imputation model.

Binary validation rejects nonbinary values and duplicate IDs inside an input matrix. Source IDs and first-seen ordering determine the union, rather than an alphabetical sort.

### Align partially overlapping binary tables by ID

unify_mat_list takes a first-seen union of source row and column IDs, preserves their order, and fills absent entries with false. Fill means no supplied event at that ID, so use it only when that convention matches the source, not for unknown measurements.

Complete runnable Python (Guide target: `code/07_ts_align.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_align__metadata.json`)

Align partially overlapping binary tables by ID (Guide figure: `assets/07_ts_align__aligned_binary_tables.png`)


### 7.2.4 Import a local tabular source without losing labels

When reading a table, preserve its row-ID column and decide how blank cells and textual labels should be interpreted. This recipe writes and reads its own synthetic TSV, so it runs without a remote dataset. The generated input table (Guide target: `assets/07_ts_table_import__events.tsv`) is also available for inspection.

### Read a local event table and retain its IDs

This example writes its own synthetic table, then reads it with the first column as row IDs. keep_default_na=False preserves blank cells as empty strings and prevents labels such as NA from being silently interpreted as missing data. Define source missingness before encoding events.

Complete runnable Python (Guide target: `code/07_ts_table_import.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_table_import__metadata.json`)

Read a local event table and retain its IDs (Guide figure: `assets/07_ts_table_import__local_table.png`)


### 7.2.5 Build an OncoPrint from long-form event records

Pass the sample, gene and event type column names as `sample`, `gene` and `event`. Each record supplies one event type. Repeated records for the same sample, gene and type count once. Different types in the same sample and gene are drawn together. The event type is a complete name, so punctuation within a name is preserved.

By default, rows and columns follow the first occurrence of each identifier in the table. Use `sample_ids` and `gene_ids` to supply the full ordered axes, including samples and genes with no event records. The example supplies ten samples. Its event-free samples occupy empty columns and are included in the percentage denominator. Use this convention when an absent record means no supplied event, and track unknown measurements separately.

### Build an OncoPrint directly from event records

Each synthetic event row identifies a sample, a panel gene and one type. Two types share the Panel A and S02 cell. A repeated Variant record counts once. The full list retains ten samples, including those with no events, so Panel A is affected in two out of ten samples.

Complete runnable Python (Guide target: `code/07_ts_long_table.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_long_table__metadata.json`)

Build an OncoPrint directly from event records (Guide figure: `assets/07_ts_long_table__full_cohort.png`)


## 7.3 Design event marks and their explanation

`alter_fun` can be a type-to-callback mapping or a single combined callback. A mapped callback receives `(sink, x, y, width, height)` for an active cell. Coordinates are **canvas pixels at the cell centre**, and width/height describe the full cell. This differs from the top-left fractional `DrawingContext` used for component decoration; construct a context around the cell when that local interface is convenient.

### 7.3.1 Generate rectangles and circles

`alter_graphic` returns a callback for a rectangle or a filled circle. Width and height are fractions of the full cell. Margins and outline width are physical points, converted using the owner's DPI. A default dimension of one receives a one-point margin unless its margin is explicit; another relative dimension receives zero default margin.

The circle's radius is one quarter of the smaller remaining scaled dimension; it supports `pch=16`. A transparent rectangle fill uses `fill=None`, and an outline colour uses `col`. Custom shapes need a key that matches their shape and meaning. A coloured swatch alone may not explain a thin strip or a point.

### Generate distinct marks and a matching key

alter_graphic builds native rectangle or circle callbacks from relative cell dimensions and physical point margins. An explicit custom legend repeats the actual shapes. The ordinary count bars still summarize event presence, independently of mark area.

Complete runnable Python (Guide target: `code/07_ts_generated.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_generated__metadata.json`)

Generate distinct marks and a matching key (Guide figure: `assets/07_ts_generated__generated_event_marks.png`)


### 7.3.2 Make the layer order visible

For a mapping, the special `background` callback runs first. Remaining keys determine the order in which active event callbacks paint. An event absent from the mapping falls back to the native stacked rectangle representation. Default fallback positions retain their event-tuple order.

Two opaque marks can cover one another. Reversing the mapping changes the visible top layer without changing event presence, counts or percentages. Use a preview to check co-occurring combinations, rather than judging each mark in isolation.

### Let the mapping control the painting order

The background is drawn first. The remaining mapping keys determine event-layer order, independently of token order in the cells. Reversing two overlapping opaque rectangles changes what is visible, while counts and percentages remain identical.

Complete runnable Python (Guide target: `code/07_ts_layer_order.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_layer_order__metadata.json`)

Let the mapping control the painting order (Guide figure: `assets/07_ts_layer_order__drop_over_shift.png`)

Let the mapping control the painting order (Guide figure: `assets/07_ts_layer_order__shift_over_drop.png`)


### 7.3.3 Distinguish the base field from a background callback

The ordinary underlying matrix field is grey; this chapter chooses a very light field for its examples. A mapped background callback adds another cell drawing before its events, including at cells with no events. Omitting that callback leaves the underlying field visible. A no-op callback does not erase the base field; choose a white `cmap` as well when white no-event cells are intended.

The key `background` is reserved for the drawing operation, so choose another name for an actual event type. A callback must be callable; use a no-op function to draw nothing.

### Paint a light background or leave no-event cells white

The underlying event heatmap is a light-grey zero-to-one field by default. A background callback paints every cell before its events. A no-op background requires a white underlying palette to make the no-event cells white as well.

Complete runnable Python (Guide target: `code/07_ts_background.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_background__metadata.json`)

Paint a light background or leave no-event cells white (Guide figure: `assets/07_ts_background__light_tiles.png`)

Paint a light background or leave no-event cells white (Guide figure: `assets/07_ts_background__white_gaps.png`)


### 7.3.4 Handle the whole active combination in one callback

A single function receives `(sink, x, y, width, height, active)`. `active` maps each observed type name to a boolean. The function runs for every cell and owns its complete event drawing; it must also handle the all-false case. The example allocates equal strips to active types without implying equal physical effect sizes.

### Build a combined mark from the active-type dictionary

A single callback receives a boolean dictionary for every cell, including cells without events. It draws equal strips only for active types. These strips encode presence; their heights are a display allocation, not event magnitude.

Complete runnable Python (Guide target: `code/07_ts_single.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_single__metadata.json`)

Build a combined mark from the active-type dictionary (Guide figure: `assets/07_ts_single__combined_callback.png`)


### 7.3.5 Preview the combinations before building a large view

`test_alter_fun` produces a normal exportable heatmap. It enumerates singles, pairs and triples in selected type order. With a single callback, supply `type`; a mapping can supply the type names itself. A single type name string selects one type. The reserved background key is omitted from the combinations.

There is no random combination sampling. With more than three types, combinations containing four or more types are outside the preview and need separate checking if they occur in the real table. `asp_ratio` supplies the preview's ordinary aspect-ratio setting; explicit physical dimensions can determine the final geometry.

### Preview single, paired and triple combinations

test_alter_fun returns a real heatmap containing all singles, pairs and triples for the selected types. The preview is deterministic; it does not sample combinations of four or more types. A single function needs an explicit type sequence.

Complete runnable Python (Guide target: `code/07_ts_preview.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_preview__metadata.json`)

Preview single, paired and triple combinations (Guide figure: `assets/07_ts_preview__combination_preview.png`)


## 7.4 Add secondary information without double-counting it

An event can have a primary class and secondary metadata. Give primary classes prominent marks and secondary tags distinct, smaller symbols. Summary selection must be explicit; a tag is otherwise another event type in the input and contributes to default type totals.

### 7.4.1 Select the primary types for bars and percentages

`anno_oncoprint_barplot(type=...)` selects types for its summary. `pct_include` independently selects types for affected-run percentages. Neither argument removes secondary symbols from the cells. Explicit legend objects explain both groups of marks.

This example includes one tag-only cell. It is visible, but does not make that module affected under the primary-event percentage definition. Empty-axis filtering still considers all supplied event tags; it does not inherit `pct_include` as a filtering rule.

### Keep secondary tags separate from primary event totals

Verified and Review are secondary tags, drawn as a small black dot or cross. Summary bars and percentages explicitly select Shift, Drop and Noise. A tag-only cell is included to show why that selection matters. The key names every mark.

Complete runnable Python (Guide target: `code/07_ts_secondary.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_secondary__metadata.json`)

Keep secondary tags separate from primary event totals (Guide figure: `assets/07_ts_secondary__primary_and_secondary.png`)


### 7.4.2 Batch callbacks with the same semantics

With `alter_fun_is_vectorized=True`, mapped callbacks receive arrays for their active cells, while background receives arrays for all cells. A single combined function instead receives all cell arrays plus a dictionary of boolean arrays. Generated callbacks already handle these arrays.

Array mode is opt-in. A handwritten scalar callback needs to be adapted before using it in this mode. The painting order remains explicit. The following generated marks have identical PNG pixels in the two modes; this example is a correctness check and makes no speed claim.

### Batch event layers without changing their meaning

With alter_fun_is_vectorized=True, a mapped callback receives arrays for the cells where its type is active; background receives every cell. Generated callbacks support those arrays. Scalar and vectorized versions below export identical PNG pixels.

Complete runnable Python (Guide target: `code/07_ts_vector.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_vector__metadata.json`)

Batch event layers without changing their meaning (Guide figure: `assets/07_ts_vector__scalar.png`)

Batch event layers without changing their meaning (Guide figure: `assets/07_ts_vector__vectorized.png`)


### 7.4.3 Interpret optional indices after layout

`alter_fun_with_indices=True` appends `j, i` to the callback signature: displayed column, then displayed row. They are zero-based positions in the final view. They are scalars in ordinary mode and arrays in vectorized mode. Recover original IDs from the resolved names when identity matters.

The positions already include split gaps. The metadata records every batched call, active mask and displayed ID list so that its coordinates can be checked. One batch is replayed for each of the three exports.

### Inspect final displayed positions in a batched callback

The optional j,i arguments are zero-based displayed column and row indices, not original input indices. A vectorized single callback receives arrays plus a dictionary of boolean arrays. Explicit orders and unequal split gaps are already reflected in x,y.

Complete runnable Python (Guide target: `code/07_ts_indices.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_indices__metadata.json`)

Inspect final displayed positions in a batched callback (Guide figure: `assets/07_ts_indices__indexed_batch_callback.png`)


## 7.5 Control the displayed structure

`oncoPrint` returns a native heatmap with the ordinary layout controls. Z-scoring, hierarchical clustering and mean compression are inappropriate for this event encoding and are rejected or disabled. Use explicit source orders or named splits to structure the view.

### 7.5.1 Give names and percentages their own space

`show_row_names`, `show_column_names` and `show_pct` control the corresponding labels. `pct_side` accepts left/right. Visible row names and percentages must use opposite sides. `pct_gp` controls percentage font size in points and text colour; `pct_digits` controls maximum decimal places, with trailing zeros removed.

### Place names and percentages on opposite sides

show_pct and show_row_names independently control the two text regions. If both are visible, their sides must differ. pct_digits is the maximum decimal precision; redundant trailing zeros are removed. Column names are explicitly enabled in these examples.

Complete runnable Python (Guide target: `code/07_ts_labels.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_labels__metadata.json`)

Place names and percentages on opposite sides (Guide figure: `assets/07_ts_labels__names_left.png`)

Place names and percentages on opposite sides (Guide figure: `assets/07_ts_labels__no_percentages.png`)


### 7.5.2 Filter empty display axes with a stated denominator

`remove_empty_rows` and `remove_empty_columns` remove axes with no event of any type. They do not change the original-sample percentage definition. If no row or column would remain, construction raises an error.

Full original-axis order vectors, labels and positional split/annotation data are adjusted to retained IDs. When composing with another matrix, explicitly select matching retained IDs there too.

### Remove empty axes while retaining source meaning

The source has one deliberately empty module and one empty run. Filtering removes their display positions and adjusts orders and identity-bound annotations. Percentages retain all twelve original runs as their denominator; removal does not turn absence into a smaller source cohort.

Complete runnable Python (Guide target: `code/07_ts_filter.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_filter__metadata.json`)

Remove empty axes while retaining source meaning (Guide figure: `assets/07_ts_filter__all_axes.png`)

Remove empty axes while retaining source meaning (Guide figure: `assets/07_ts_filter__nonempty_axes.png`)


### 7.5.3 Choose input, pattern or explicit order

`sort="input"` is the default. `sort="r"` is the retained option name for frequency/pattern ordering: rows prioritize total type occurrences and then affected cells, with stable ties; columns use the native event-pattern score in that row order. It is a display arrangement, not a test of event association or mutual exclusion.

`row_order` and `column_order` accept full permutations of zero-based positions or source IDs. An explicit axis order takes precedence for that axis; after filtering, a full original-axis permutation is reduced to retained IDs. Named group splits can subsequently collect items into slices.

### Compare input, pattern and explicit ordering

Input order is the default. sort="r" selects the native frequency/pattern ordering. An explicit ID permutation controls a chosen axis and is adjusted when empty axes are removed. Reordering is a presentation choice and does not establish mutual exclusion statistically.

Complete runnable Python (Guide target: `code/07_ts_orders.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_orders__metadata.json`)

Compare input, pattern and explicit ordering (Guide figure: `assets/07_ts_orders__explicit.png`)

Compare input, pattern and explicit ordering (Guide figure: `assets/07_ts_orders__input.png`)

Compare input, pattern and explicit ordering (Guide figure: `assets/07_ts_orders__pattern.png`)


### 7.5.4 Use named groups and physical gaps

Splits organize the final event view without clustering its binary presence field. Callback coordinates follow the resolved cells and their physical gaps. Group labels should describe a supplied grouping variable, rather than a class inferred from these synthetic patterns.

### Split event views without reclustering the binary mask

Named row and column groups create labelled slices. Unequal gap sizes remain physical millimetres. oncoPrint keeps clustering and z-scoring disabled; it uses the event tuples to draw within the resulting final cell geometry.

Complete runnable Python (Guide target: `code/07_ts_split.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_split__metadata.json`)

Split event views without reclustering the binary mask (Guide figure: `assets/07_ts_split__grouped_event_view.png`)


## 7.6 Configure the event summaries

Default top/right bars count occurrences of each type. `anno_oncoprint_barplot` instead creates a dynamic annotation resolved against its owning event plot. It can select types, show fractions and forward native bar styling and axis settings. The type colours come from the event object; use an explicit matching key for custom cell shapes.

### 7.6.1 Select types and dimensions independently on each axis

A column bar summarizes modules within each run. A row bar summarizes runs within each module. The annotation collection can set `annotation_height` or `annotation_width` in millimetres. Direct `height` remains native canvas pixels; direct row-bar `width` is physical millimetres. A collection's explicit band size determines the final measured and drawn allocation.

The dynamic annotation is attached to an event heatmap; standalone drawing without that event owner cannot infer its values. Its input object can be reused because each owning plot resolves its own data.

### Summarize selected event types on either axis

A dynamic bar annotation computes its values from its owning event matrix. The upper band counts Noise by run; the right band counts Shift and Drop by module. The manual mark key still describes every type visible in the cells.

Complete runnable Python (Guide target: `code/07_ts_selected_bars.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_selected_bars__metadata.json`)

Summarize selected event types on either axis (Guide figure: `assets/07_ts_selected_bars__selected_type_counts.png`)


For a single selected type, `item_colors` can encode an independent item category in the summary. It binds to the original source IDs before filtering, ordering or renaming. Explain that second colour meaning with its own key; it does not replace the cell event palette.

### Bind one-type bar colours to original run IDs

A single-type summary can colour bars by an independent run category. Colours are bound to original IDs before filtering or ordering. The upper bars count Noise, their fill identifies inspection phase, and the cell marks retain the separate event key.

Complete runnable Python (Guide target: `code/07_ts_item_colors.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_item_colors__metadata.json`)

Bind one-type bar colours to original run IDs (Guide figure: `assets/07_ts_item_colors__identity_bound_bar_colors.png`)


### 7.6.2 Read stacked fractions as co-occurring type fractions

With `show_fraction=True`, a type count is divided by the retained opposite-axis length: retained modules for a column bar, retained runs for a row bar. Co-occurrence means stacked totals can exceed one. They should not be read as mutually exclusive proportions or compared with a one-hundred-percent composition chart.

This example deliberately inserts cells with all three types, making that distinction visible. Its printed percentages still count affected original runs once. Metadata records the two denominator definitions.

### Distinguish event fractions from affected-item percentages

Each stacked segment is a type count divided by the opposite retained-axis length. Different types may occur in the same cell, so the stacked total can exceed one. It is not a mutually exclusive composition. The displayed percentages instead count each affected run once using the original run denominator.

Complete runnable Python (Guide target: `code/07_ts_fractions.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_fractions__metadata.json`)

Distinguish event fractions from affected-item percentages (Guide figure: `assets/07_ts_fractions__cooccurring_fractions.png`)


### 7.6.3 Move a summary and reverse its numeric axis

The ordinary annotation side and axis settings apply. A left row bar normally starts at the body edge and grows outwards. `direction="reverse"` moves zero to the outer edge, so bars grow towards the body instead. The two examples make that reversal explicit. `axis_param` accepts ticks, labels, label rotation and text style. Integer count summaries choose integer automatic ticks; fractional summaries use ordinary numeric ticks.

`border` controls one native outline per displayed slice. The wrapper's border and size settings are forwarded to the resolved bar without drawing a second outer frame.

### Compare two directions for a left-hand summary axis

A left row summary normally grows away from the body. Reversing its value axis moves zero to the outer edge and makes larger values extend towards the body. The two views differ only in that axis direction. Direct width is a physical millimetre thickness for a row bar.

Complete runnable Python (Guide target: `code/07_ts_bar_sides.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_bar_sides__metadata.json`)

Compare two directions for a left-hand summary axis (Guide figure: `assets/07_ts_bar_sides__normal_left_summary.png`)

Compare two directions for a left-hand summary axis (Guide figure: `assets/07_ts_bar_sides__reverse_left_summary.png`)


### 7.6.4 Combine summaries with identity-bound metadata

Simple category strips and numeric annotations can share the top, bottom, left or right sides with event summaries. Bind named metadata to source IDs before filtering. Positional arrays refer to the original input axis and must match its length; a shorter arbitrary array does not identify the retained items safely.

### Combine event totals with independent metadata tracks

A category strip and numeric load trace give the runs context. They bind to source run IDs before filtering. Module family is a separate row track. These simulated covariates explain the figure layout and imply no observed association with event frequency.

Complete runnable Python (Guide target: `code/07_ts_context.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_context__metadata.json`)

Combine event totals with independent metadata tracks (Guide figure: `assets/07_ts_context__metadata_context.png`)


## 7.7 Assemble related panels with matching identities

The returned object participates in `HeatmapList`. Horizontal composition shares row identities and vertical composition shares column identities. After filtering, use `plot.df.index` or `plot.df.columns` to select the companion data explicitly. Matching dimension lengths alone are insufficient.

### 7.7.1 Compare events with a numeric module panel

The numeric matrix below is an independent simulation on the same module IDs. Its colours have a separate numeric meaning and legend. The event view provides the main row order, while both panels align to the selected modules.

### Align an event view with a numeric module matrix

First select the retained module IDs, then subset the numeric companion to exactly those IDs. Horizontal composition shares the module axis. The companion contains independent simulated response values, not an estimate derived from the event count.

Complete runnable Python (Guide target: `code/07_ts_horizontal.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_horizontal__metadata.json`)

Align an event view with a numeric module matrix (Guide figure: `assets/07_ts_horizontal__events_and_response.png`)


### 7.7.2 Compare events with numeric run metrics

A vertical companion uses the retained run IDs and the same final column order. Its three rows are separate simulated metrics, so only the shared column axis is aligned.

### Align an event view with a numeric run matrix

Vertical composition shares the run axis. Filter the event display first, then select the same run IDs from an independent numeric panel. Matching names keep both views aligned even when the requested run order differs from source order.

Complete runnable Python (Guide target: `code/07_ts_vertical.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_vertical__metadata.json`)

Align an event view with a numeric run matrix (Guide figure: `assets/07_ts_vertical__events_and_run_metrics.png`)


### 7.7.3 Apply shared row groups to the composition

Configure row splits and gaps on the children before assembly to structure related event views together. The main event plot owns the aligned row order, and the shared grouping variable binds to those source IDs. The list constructor does not accept a `row_split` argument.

### Apply shared groups to an event composition

A horizontal event composition can share row groups. Both children receive the same identity-bound split and physical gaps before assembly. The main event view supplies the aligned ordering source.

Complete runnable Python (Guide target: `code/07_ts_composed_split.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_composed_split__metadata.json`)

Apply shared groups to an event composition (Guide figure: `assets/07_ts_composed_split__shared_groups.png`)


### 7.7.4 Preserve source meaning through object operations

Subsetting, copying and renaming return views with retained event metadata. Subsetting recomputes event counts for selected cells, including the constructor's default count bands. The existing percentage series is retained from the original source; it is not silently redefined for a selected run cohort. Renaming updates IDs used by event callbacks, summary annotations and identity-bound bar colours.

### Retain event identity through copying, subsetting and renaming

The object operations copy their input. A selected subview retains event tuples and recomputes event counts, while its percentage series preserves the original source denominator and values. Renamed IDs update the event metadata used by callbacks.

Complete runnable Python (Guide target: `code/07_ts_copy_subset.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_copy_subset__metadata.json`)

Retain event identity through copying, subsetting and renaming (Guide figure: `assets/07_ts_copy_subset__copied.png`)

Retain event identity through copying, subsetting and renaming (Guide figure: `assets/07_ts_copy_subset__selected_and_renamed.png`)


### 7.7.5 Rebuild when the intended cohort changes

If percentages should describe only a newly selected run cohort, construct a new event object from that selected source table. Its original denominator is then the selected table's column count. State the intended denominator in the title, caption or exported metadata.

### Recompute percentages for a deliberately selected cohort

Subsetting an existing object preserves its source percentage series. Constructing a new oncoPrint from the selected event table computes percentages using that table as a new cohort. Both are valid views when the denominator is stated explicitly.

Complete runnable Python (Guide target: `code/07_ts_recompute.py`)

Resolved example metadata (JSON) (Guide target: `assets/07_ts_recompute__metadata.json`)

Recompute percentages for a deliberately selected cohort (Guide figure: `assets/07_ts_recompute__selected_denominator_4.png`)

Recompute percentages for a deliberately selected cohort (Guide figure: `assets/07_ts_recompute__source_denominator_12.png`)


## 7.8 Export and inspect the source contract

Every complete script exports PNG, SVG and PDF and writes resolved metadata. Event objects expose `alterations`, `alteration_counts`, `alteration_percentages` and `alteration_colors`; treat them as read-only source metadata. `row_order` and `column_order` recover source-index orders, while resolved component queries measure the final page. Normal copy and export operations preserve the event representation.

Opaque custom marks can hide other events. Callbacks control their own footprint and can draw outside a cell; neither shape area nor layer position changes the recorded event count. Use deterministic callbacks and inspect all combinations that matter to the source. No legend is inferred from arbitrary custom drawing.

The function reference below documents input forms, callback signatures, attributes, forwarded bar options, defaults, return values and native limits. Broader heatmap, annotation, legend and composition controls retain the contracts described in the preceding chapters.
