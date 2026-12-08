> Bundled User Guide text: Chapter 8, Explore set overlaps. Original: `SETS.md`; website target: `index.html#chapter-8`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 8 Explore set overlaps

An UpSet view connects a **membership question** to its **measured size**. Filled dots identify selected sets, connectors link those dots, and a count bar shows the size of that query. The side bars show whole-set sizes. This chapter follows synthetic inspection tasks and scan ranges, so every example runs locally and its values can be checked without an external dataset.

A combination's bits and its measure are separate. `110` identifies a query over the first two sets; the meaning of its zero bit depends on the calculation mode. Decide that meaning before comparing the bars.

## 8.1 Start with a small overlap view

The first example has three checks and twelve tasks. A task can require several checks, but under the default `distinct` mode it belongs to exactly one query. Read the column code using the **source set order** returned by `set_name`, even when the displayed set rows are reordered by size.

### Read an overlap pattern as a query

Twelve synthetic tasks require Thermal, Seal or Timing checks. Each column is a bit-coded query; filled dots identify its selected checks. Default distinct counts partition the supplied task union. Set bars summarize whole sets, rather than the sum of the displayed query bars.

Complete runnable Python (Guide target: `code/08_ts_first.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_first__metadata.json`)

Read an overlap pattern as a query (Guide figure: `assets/08_ts_first__task_overlaps.png`)


## 8.2 Prepare membership and its universe

### 8.2.1 Use lists or a binary source table

Pass a mapping of names to element IDs, or a table with elements on rows and sets on columns. `list_to_matrix` deduplicates members and sorts element IDs; the mapping's set insertion order determines the bit positions. `matrix_to_list` converts an accepted binary table back into lists.

For a mixed DataFrame, only numeric or boolean columns containing zero/one values are accepted. Missing values in an accepted binary column become zero. That convention means absence of membership; prepare the source differently when missing means unknown. A metadata field containing only zero and one also qualifies, so select membership columns explicitly when necessary. Element IDs and set names in binary tables must be unique.

### Convert named lists and binary tables

A named mapping deduplicates each set. list_to_matrix sorts element IDs and keeps set insertion order. A mixed DataFrame uses its numeric/bool zero-one columns; other columns are excluded. Missing entries in an accepted binary column mean zero. matrix_to_list reverses the membership representation.

Complete runnable Python (Guide target: `code/08_ts_inputs.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_inputs__metadata.json`)

Convert named lists and binary tables (Guide figure: `assets/08_ts_inputs__from_binary_table.png`)


### 8.2.2 Specify known outside identities

An explicit `universal_set` clips the input to those IDs and supplies rows for IDs outside every set. The all-zero query describes that outside group. A smaller universe can therefore change both set sizes and query sizes. Binary input can carry the same information through all-zero rows.

`comb_degree(m) > 0` selects a view without the outside query. The retained source membership remains available; selecting a query view does not itself redefine the population.

### Define the universe and expose the outside group

An explicit universe both clips the source sets and supplies known outside IDs. The all-zero code contains those IDs. A matrix row with no selected set contributes to the same group. Remove degree-zero queries only when the intended view excludes that group.

Complete runnable Python (Guide target: `code/08_ts_universe.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_universe__metadata.json`)

Define the universe and expose the outside group (Guide figure: `assets/08_ts_universe__all_14_tasks.png`)

Define the universe and expose the outside group (Guide figure: `assets/08_ts_universe__first_8_tasks.png`)


### 8.2.3 Supply an outside count when IDs are unavailable

`complement_size` can supply the measure of the outside group without its identities. When the supplied measure disagrees with observed outside membership, the matrix marks those identities as unknown. Extraction and set recomputation then raise a clear error. An explicit universe takes precedence over `complement_size`.

### Use a known outside count without inventing IDs

complement_size can add a supplied count when outside identities are unavailable. Extraction then raises, and set recomputation is rejected. An explicit universe takes precedence over this count. The all-zero column still has a count bar even though every membership dot is inactive.

Complete runnable Python (Guide target: `code/08_ts_complement_count.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_complement_count__metadata.json`)

Use a known outside count without inventing IDs (Guide figure: `assets/08_ts_complement_count__outside_count_only.png`)


## 8.3 Give each query a precise meaning

### 8.3.1 Compare distinct, intersect and union

For three source sets in the order Thermal, Seal, Timing, code `110` means:

- `distinct`: Thermal and Seal, excluding Timing.
- `intersect`: Thermal and Seal, with Timing unrestricted.
- `union`: Thermal or Seal, with Timing unrestricted.

Only distinct queries partition the source population. Intersect and union bars overlap in membership, so their sum is not a population denominator. Degree is the number of selected bits, independent of how many elements satisfy the query.

### Choose the meaning of a selected bit

For code 110, distinct means Thermal AND Seal AND NOT Timing; intersect means Thermal AND Seal with Timing unrestricted; union means Thermal OR Seal with Timing unrestricted. Overlapping modes do not form a partition. The same fixed source makes their counts directly checkable.

Complete runnable Python (Guide target: `code/08_ts_modes.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_modes__metadata.json`)

Choose the meaning of a selected bit (Guide figure: `assets/08_ts_modes__distinct.png`)

Choose the meaning of a selected bit (Guide figure: `assets/08_ts_modes__intersect.png`)

Choose the meaning of a selected bit (Guide figure: `assets/08_ts_modes__union.png`)


### 8.3.2 Use a measure other than item count

A `value_fun` receives distinct selected IDs and returns one finite nonnegative number. The example sums task minutes. Set sizes, query sizes and filtering thresholds then use minutes. Extraction still returns IDs. For ordinary additive summaries, the empty input must measure zero and the function must use the same units across queries.

### Measure selected identities with a custom value function

value_fun receives distinct selected element IDs. This example sums fixed task minutes, so set sizes and query sizes use minutes rather than item counts. Selection and extraction still return identities. Fractional nonnegative measures are supported; measure(empty) should be zero.

Complete runnable Python (Guide target: `code/08_ts_weighted.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_weighted__metadata.json`)

Measure selected identities with a custom value function (Guide figure: `assets/08_ts_weighted__task_minutes.png`)


## 8.4 Inspect, select and align combination matrices

### 8.4.1 Separate bits, measures and source membership

`make_comb_mat` returns `CombinationMatrix`. Its `matrix` is a copied selection-bit array; `membership` retains element-by-set input. `set_size` and `comb_size` expose the measures. `comb_name(readable=True)`, `comb_summary`, `format_comb_mat` and `extract_comb` make the query definition and its members inspectable.

Treat stored metadata as read-only. Editing `membership` or `mode` directly does not recalculate counts; construct another matrix for a changed source or rule. `m.counts`, `m.set_names`, `m.combination_names` and `m.shape` are convenience properties. `len(m)` follows the first dimension of its oriented bit matrix.

### Inspect the matrix, queries and their members

CombinationMatrix.matrix contains selection bits, not counts. Its membership table retains element-by-set source values. Readable query names, structured summaries and bounded text output make both meanings inspectable. extract_comb returns element IDs selected under the stored mode.

Complete runnable Python (Guide target: `code/08_ts_inspect.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_inspect__metadata.json`)

Inspect the matrix, queries and their members (Guide figure: `assets/08_ts_inspect__inspected_queries.png`)


### 8.4.2 Filter displayed queries

`m[selector]` always selects combinations. Use a size/degree mask, code list, positional list or slice. This also holds after transpose. Indexing is zero-based; valid negative positions are supported. Query selection retains whole-set measures and source membership.

### Select queries by size and degree

One-dimensional indexing always selects combinations, including after transpose. Boolean masks, slices, positions and codes are supported. Selecting queries retains source membership and whole-set sizes; it does not define a new population.

Complete runnable Python (Guide target: `code/08_ts_filter.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_filter__metadata.json`)

Select queries by size and degree (Guide figure: `assets/08_ts_filter__exactly_two_checks.png`)

Select queries by size and degree (Guide figure: `assets/08_ts_filter__size_at_least_2.png`)


### 8.4.3 Rebuild queries when the selected sets change

Removing a set changes the meaning of excluded bits. Use `m.subset_sets(names)` to recalculate from membership, including any elements that now belong to no retained set. The same method supports reordering existing sets. `top_n_sets` and `min_set_size` select sets during construction, using their measured sizes.

Two-axis indexing follows the stored orientation, but its set selector must be the original complete axis in original order. Use `subset_sets` for a changed set axis. Selection does not add unknown names or new empty sets.

### Recompute after choosing or reordering sets

Dropping a set changes what a zero bit excludes. Use subset_sets to rebuild the queries from retained membership. top_n_sets and min_set_size perform this step during construction. Two-dimensional indexing accepts only the original complete set axis, avoiding stale query semantics.

Complete runnable Python (Guide target: `code/08_ts_set_filter.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_set_filter__metadata.json`)

Recompute after choosing or reordering sets (Guide figure: `assets/08_ts_set_filter__largest_two_sets.png`)

Recompute after choosing or reordering sets (Guide figure: `assets/08_ts_set_filter__two_recomputed_checks.png`)


### 8.4.4 Include empty sets and absent queries

Add an empty list or zero source column before construction when an empty set belongs in the comparison. `normalize_comb_mat(full_comb_sets=True)` supplies a complete query space; absent distinct queries measure zero. `full_comb_code` produces the ordered codes separately.

The query space grows exponentially. Full enumeration for intersect, union and complete normalization is limited to twenty sets. Ordinary distinct construction stores only observed patterns and supports more sets.

### Include empty sets and missing queries explicitly

Add a zero column or an empty named list before construction to include an empty set. normalize_comb_mat(full_comb_sets=True) evaluates all nonzero queries, supplying zeros for absent distinct patterns. This is explicit and bounded to twenty sets; ordinary distinct construction only stores observed patterns.

Complete runnable Python (Guide target: `code/08_ts_empty.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_empty__metadata.json`)

Include empty sets and missing queries explicitly (Guide figure: `assets/08_ts_empty__empty_reserved_check.png`)

Include empty sets and missing queries explicitly (Guide figure: `assets/08_ts_empty__zero_filled_queries.png`)


### 8.4.5 Normalize several sources to shared queries

`normalize_comb_mat` aligns set names and reevaluates the common query list against each retained source. Missing sets are empty. With union mode, a query involving a newly empty set can still have members through another selected set. Normalization can restore previously hidden queries because their source membership is retained.

Inputs must share the mode and orientation. A single matrix returns one matrix; multiple inputs return a list. With the default `full_comb_sets=False`, supplied zero queries remain in the shared query list. Full enumeration (`full_comb_sets=True`) starts from nonzero codes; set `complement_set=True` explicitly to retain or include the outside query in that path.

### Align absent sets and combinations across sources

normalize_comb_mat takes a list or positional matrices with the same mode and orientation. It aligns set names, then reevaluates the shared queries against each retained source. Missing sets are empty. full_comb_sets requests all queries; complement_set includes the zero code.

Complete runnable Python (Guide target: `code/08_ts_normalize.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_normalize__metadata.json`)

Align absent sets and combinations across sources (Guide figure: `assets/08_ts_normalize__source_A.png`)

Align absent sets and combinations across sources (Guide figure: `assets/08_ts_normalize__source_B.png`)


## 8.5 Control orientation, order and marks

### 8.5.1 Set the plot orientation explicitly

`m.T` or `m.transpose()` returns a copied object with swapped bit-matrix orientation. Plot orientation is controlled separately by `UpSet(set_on_rows=...)`; use False explicitly for query rows. Annotation helpers inspect their own input matrix's orientation, so construct them from the matching object.

### Put combinations on rows deliberately

T and transpose return copied combination objects with swapped bit-matrix orientation. UpSet has its own set_on_rows option, so set it to False as well for a row-wise query plot. Top and side summary helpers follow the orientation of the matrix passed to them.

Complete runnable Python (Guide target: `code/08_ts_transpose.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_transpose__metadata.json`)

Put combinations on rows deliberately (Guide figure: `assets/08_ts_transpose__sets_on_columns.png`)

Put combinations on rows deliberately (Guide figure: `assets/08_ts_transpose__sets_on_rows.png`)


### 8.5.2 Build complete display permutations

Default set order is decreasing measured size, with stable ties. Query order is decreasing degree then descending binary bits. `set_order` and `comb_order` accept complete zero-based permutations after any constructor selections. They do not accept label strings.

`order_comb_mat(on="comb_set")` sorts degree/bits. For query size, sort the values from `comb_size`. `on="set"` sorts measured set size. Bit positions always retain source meaning, regardless of the displayed row order.

### Use stable, complete display orders

Default set order is decreasing set size, and default query order is decreasing degree then binary bits. Display permutations are complete zero-based index arrays. Build a size order from comb_size; order_comb_mat sorts by degree/bits, or by set size when on=set.

Complete runnable Python (Guide target: `code/08_ts_orders.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_orders__metadata.json`)

Use stable, complete display orders (Guide figure: `assets/08_ts_orders__degree_increasing.png`)

Use stable, complete display orders (Guide figure: `assets/08_ts_orders__queries_by_size.png`)


### 8.5.3 Style dots, connectors and backgrounds

`pt_size` is an explicit diameter in millimetres and must fit its cells. `lwd` is a connector width in points. `comb_col` accepts one colour, a cycling sequence or a query-code mapping; it controls active marks and default query bars. `bg_col` accepts set-band colours, and `bg_pt_col` sets inactive dots. A light field keeps small inactive dots readable.

### Control physical marks and light background bands

pt_size is the point diameter in millimetres; lwd is connector width in points. A code-to-colour mapping binds active marks and default count bars to query identity. bg_col cycles or maps set bands, while bg_pt_col controls inactive dots. An explicit diameter must fit its cells.

Complete runnable Python (Guide target: `code/08_ts_style.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_style__metadata.json`)

Control physical marks and light background bands (Guide figure: `assets/08_ts_style__degree_colours.png`)

Control physical marks and light background bands (Guide figure: `assets/08_ts_style__larger_marks.png`)


### 8.5.4 Highlight named query patterns

A `queries` dictionary selects either `sets` or `combinations`. A complete string names one set. `exact=True` requires exactly those active bits; otherwise their presence is sufficient. Explicit code/position selectors highlight listed query identities. Later overlapping entries override earlier colours.

Highlights refer to selected bit patterns. They do not change the stored calculation mode or recalculate membership. Query `label` is retained metadata; supply an explicit legend when the figure needs a separate explanatory key.

### Highlight complete set names or explicit codes

A sets query selects codes containing the named sets; exact=True requires exactly that selected-set pattern. Explicit combinations use codes or positional selectors. These are bit-pattern highlights, not a second membership calculation; in union mode selected bits still mean OR. Later overlapping queries win. Labels are stored metadata; add a separate legend when needed.

Complete runnable Python (Guide target: `code/08_ts_queries.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_queries__metadata.json`)

Highlight complete set names or explicit codes (Guide figure: `assets/08_ts_queries__contains_thermal.png`)

Highlight complete set names or explicit codes (Guide figure: `assets/08_ts_queries__thermal_seal_only.png`)


## 8.6 Design summaries and companion panels

### 8.6.1 Give bars explicit scales and label space

`upset_top_annotation`, `upset_right_annotation` and `upset_left_annotation` return ordinary collections with a single size bar. Their values are captured from the supplied matrix. Heights and widths with `_mm` suffix are physical band thicknesses; ranges and ticks remain in measurement units. `annotation_name_side`, rotation and offset reserve ordinary label space.

Use `add_numbers`, `numbers_format`, `numbers_gp`, `numbers_rot` and `numbers_offset` for value labels. Default helper frames are off, avoiding a second border around the same band. A customized bar's colours are explicit; highlights automatically colour the default bars only.

The right-hand summary below sets `numbers_offset=2.5` to keep the numbers clear of the bar ends. This is a physical millimetre offset from the endpoint to the label centre; allow enough distance for half the text width as well as the desired visible gap.

### Set bar ranges, ticks, labels and numbers

Summary helpers return ordinary annotation collections. Their physical height_mm or width_mm sets band thickness. The optional annotation_name_side routes to collection layout. Numbers, ranges and ticks are independent controls; a matching range lets bar lengths be compared across figures. Right-side numbers use an explicit 2.5 mm endpoint-to-centre offset, leaving clear space after each bar.

Complete runnable Python (Guide target: `code/08_ts_bars.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_bars__metadata.json`)

Set bar ranges, ticks, labels and numbers (Guide figure: `assets/08_ts_bars__annotated_counts.png`)


### 8.6.2 Choose the side and count direction

The left helper defaults to a reversed Cartesian scale, with zero at the matrix edge. Set `axis_param.direction="normal"` for increasing left-to-right counts. Supplying a left annotation suppresses the unspecified right default and moves unspecified row-name placement to the right. Pass `right_annotation=None` or `top_annotation=None` to suppress either default explicitly.

### Move the set summary to the left

The left helper reverses its Cartesian count scale by default, so bars extend left from the matrix edge. Supplying a left annotation suppresses the default right summary and moves default row names to the right. Override direction explicitly for a conventional increasing scale.

Complete runnable Python (Guide target: `code/08_ts_left.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_left__metadata.json`)

Move the set summary to the left (Guide figure: `assets/08_ts_left__increasing_left_to_right.png`)

Move the set summary to the left (Guide figure: `assets/08_ts_left__zero_at_matrix_edge.png`)


### 8.6.3 Combine size bars with metadata

For several tracks, construct `HeatmapAnnotation` or `rowAnnotation` directly. Series IDs bind set metadata to set names and query metadata to bit codes. Physical `annotation_height`/`annotation_width` arrays and `gap` control allocation. Each count track should carry a truthful measure label.

### Attach metadata to sets and queries

A multi-track collection can combine the count bar with categorical query degree, set family and independent measurements. Name Series by set IDs or query codes. Layout binds values to those IDs before ordering; new tracks do not change the combination measure.

Complete runnable Python (Guide target: `code/08_ts_tracks.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_tracks__metadata.json`)

Attach metadata to sets and queries (Guide figure: `assets/08_ts_tracks__counts_and_metadata.png`)


### 8.6.4 Share one dot field across several measures

When several modes use the same source and codes, the bit field can be shown once. Reindex the different measure Series to a shared code list, then attach several bars. The examples demonstrate both top and side arrangements. Keep ranges interpretable: equal numeric lengths mean equal measure units, not equal membership rules.

### Share one membership field across three measures

When every mode uses the same source and query codes, the membership field is identical. Three named count bars can show the different measures without repeating its dots. Reindex each Series to a common code list before constructing the tracks.

Complete runnable Python (Guide target: `code/08_ts_mode_bars.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_mode_bars__metadata.json`)

Share one membership field across three measures (Guide figure: `assets/08_ts_mode_bars__three_side_measures.png`)

Share one membership field across three measures (Guide figure: `assets/08_ts_mode_bars__three_top_measures.png`)


### 8.6.5 Add a native overlay to resolved geometry

An additional `layer_fun(j, i, sink, layout)` runs after the native membership marks. Its index arrays refer to final displayed positions. Coordinates are canvas pixels, and split gaps are already present in the resolved layout. This example adds a short overlay label without replacing dots or connectors. Use component decoration from Chapter 6 for other post-layout marks.

### Add a drawing layer after native membership marks

The ordinary layer_fun runs after the native UpSet dots and connectors. Its indices describe the final display. Split gaps are part of resolved geometry; component decoration can then add a separate border around a selected query slice.

Complete runnable Python (Guide target: `code/08_ts_overlay.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_overlay__metadata.json`)

Add a drawing layer after native membership marks (Guide figure: `assets/08_ts_overlay__membership_and_overlay.png`)


### 8.6.6 Align set rows with a numeric companion

An UpSet result is a native heatmap. A horizontal `HeatmapList` shares set IDs with numeric panels and annotation-only tracks. Match retained IDs explicitly; configure matching named splits on child plots before assembly when grouping is needed.

### Pair set rows with a numeric companion

A horizontal HeatmapList aligns shared set IDs. The companion deliberately arrives in a different row order. The final composition resolves one shared order from these identities.

Complete runnable Python (Guide target: `code/08_ts_horizontal.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_horizontal__metadata.json`)

Pair set rows with a numeric companion (Guide figure: `assets/08_ts_horizontal__set_response_companion.png`)


### 8.6.7 Align query columns with a numeric companion

A vertical composition shares query IDs. Independent numeric scores can arrive in another column order; named identity alignment resolves their positions. A companion score does not redefine the query count.

### Pair query columns with a numeric companion

A vertical HeatmapList shares query codes along columns. Numeric data use those exact codes, even when supplied in reverse order. Combination sizes remain source measures; the companion can represent an independently defined score.

Complete runnable Python (Guide target: `code/08_ts_vertical.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_vertical__metadata.json`)

Pair query columns with a numeric companion (Guide figure: `assets/08_ts_vertical__query_score_companion.png`)


### 8.6.8 Distinguish a display edit from a new source

`copy_all`, `subset_heatmap` and `rename_heatmap` preserve specialized source provenance. A display subset can hide a set row while retaining the original query definition and size. `upset_source_matrix` returns a deep copy of that original combination object. Use its `subset_sets` method and construct a fresh UpSet to change membership meaning.

Rename mappings must cover the complete displayed axis; complete replacement sequences are also accepted. Original source bits remain source bits even when display labels change.

### Keep source provenance distinct from display editing

copy_all and object subsetting retain the supplied combination source. A display subset can hide set rows without redefining the query bits or source sizes. To change membership meaning, call subset_sets on the source matrix and build a new UpSet. Renamed plot labels remain display identities.

Complete runnable Python (Guide target: `code/08_ts_copy_subset.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_copy_subset__metadata.json`)

Keep source provenance distinct from display editing (Guide figure: `assets/08_ts_copy_subset__display_subset.png`)

Keep source provenance distinct from display editing (Guide figure: `assets/08_ts_copy_subset__recomputed_source.png`)


## 8.7 Compare groups from a local task table

### 8.7.1 Import a reproducible source

The synthetic task table (Guide target: `assets/08_ts_table__tasks.tsv`) contains membership flags, phase, minutes and load. Its standalone recipe writes the table before reading it. Select binary membership columns explicitly and preserve the row IDs used for extraction.

### Read a local mixed task table

This runnable example writes and reads its own synthetic TSV. Explicit binary selection keeps phase, load and minutes out of membership. Automatic binary-column detection is convenient, but metadata containing only zeros and ones would also qualify unless excluded.

Complete runnable Python (Guide target: `code/08_ts_table.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_table__metadata.json`)

Read a local mixed task table (Guide figure: `assets/08_ts_table__local_task_table.png`)


### 8.7.2 Compare counts with shared ranges

Calculate a matrix for each phase, normalize them, then use common complete set/query permutations. Set the top and side scales from maxima across the groups. Missing query patterns remain visible as zero bars, rather than shifting the neighboring codes.

### Compare phase counts on common scales

Pilot, Steady and Audit are synthetic phases with thirty tasks each. Their matrices are normalized before stacking. Complete shared permutations and shared top/side ranges keep absent query counts visible as zero and make lengths comparable. No empirical phase trend is implied.

Complete runnable Python (Guide target: `code/08_ts_cohort_counts.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_cohort_counts__metadata.json`)

Compare phase counts on common scales (Guide figure: `assets/08_ts_cohort_counts__phase_counts.png`)


### 8.7.3 Compare fractions with named denominators

Fractions over all tasks include the outside group. Fractions over the selected-set union exclude it. For distinct mode, retained partition measures sum to the corresponding population measure when the measure is additive. The paired examples name both denominators and use a shared zero-to-one scale. Intersect/union bar sums cannot be substituted for that denominator.

### State the fraction denominator explicitly

These distinct-mode fractions divide by all thirty tasks in each phase, including tasks with no selected check. A second view divides by the phase union after excluding the all-zero code. The denominators differ, so the labels state which population each bar describes.

Complete runnable Python (Guide target: `code/08_ts_cohort_fractions.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_cohort_fractions__metadata.json`)

State the fraction denominator explicitly (Guide figure: `assets/08_ts_cohort_fractions__all_tasks.png`)

State the fraction denominator explicitly (Guide figure: `assets/08_ts_cohort_fractions__selected_union.png`)


### 8.7.4 Inspect measurements within each query

Extract task IDs, select their source measurements and build query-indexed boxplots. The same procedure supports points, means or other explicit summaries. Groups of one task contain no distributional detail beyond that observation. All values here are simulated layout examples, without empirical phase or performance claims.

### Extract task measurements by query

extract_comb supplies task IDs for each displayed distinct query. They select minutes and load from the source table before native row-wise boxplots are built. Singleton groups have limited distribution detail. The generated values demonstrate layout only.

Complete runnable Python (Guide target: `code/08_ts_distributions.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_distributions__metadata.json`)

Extract task measurements by query (Guide figure: `assets/08_ts_distributions__task_distributions.png`)


## 8.8 Work with covered ranges

### 8.8.1 Count coverage rather than input records

`make_interval_comb_mat` or `make_comb_mat(intervals=True)` accepts named range DataFrames. The native endpoint sweep measures covered length without expanding to one record per base. Overlapping/adjacent input ranges within a lane reduce before measurement. By default, intervals are zero-based half-open: touching endpoints have zero positive-width overlap.

`extract_comb` returns reduced canonical range DataFrames in this mode. A count of original intervals would answer a different question from coverage and is not the default measure.

### Measure overlap by covered length

Three synthetic scans cover intervals on chrQ. Overlapping or adjacent intervals within a scan are reduced, so coverage is counted once. Half-open endpoints that merely touch have zero overlap. Each query size is total covered length; it is not the number of input intervals.

Complete runnable Python (Guide target: `code/08_ts_intervals.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_intervals__metadata.json`)

Measure overlap by covered length (Guide figure: `assets/08_ts_intervals__distinct.png`)

Measure overlap by covered length (Guide figure: `assets/08_ts_intervals__intersect.png`)

Measure overlap by covered length (Guide figure: `assets/08_ts_intervals__union.png`)


### 8.8.2 Clip to known coordinates and extract the outside ranges

An interval universe both clips inputs and defines uncovered coordinates. The all-zero query can therefore return real outside ranges. The small example has total universe length 55 and scan-union coverage 40, leaving 15 uncovered bases.

### Clip scan ranges to a known universe

The interval universe defines covered coordinates under consideration and the known uncovered complement. Extraction returns reduced canonical half-open ranges. Here chrQ:0-55 includes fifteen uncovered bases: ten in the internal gap and five after the union.

Complete runnable Python (Guide target: `code/08_ts_interval_universe.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_interval_universe__metadata.json`)

Clip scan ranges to a known universe (Guide figure: `assets/08_ts_interval_universe__known_scan_universe.png`)


### 8.8.3 Add range-level summaries and readable units

Filter queries by covered length, format ticks with explicit bp units, and add set-family or query-range summaries. The example derives widths and mean widths from extracted ranges. A boxplot of widths describes reduced regions; it does not use covered bases as independent replicate observations.

### Attach summaries of extracted range groups

Filter interval queries by coverage, format axis ticks with units, and attach measurements calculated from the extracted ranges. The bottom boxplots show region widths; the mean track is an independent width summary. Coverage bars and the number of extracted regions answer different questions.

Complete runnable Python (Guide target: `code/08_ts_interval_tracks.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_interval_tracks__metadata.json`)

Attach summaries of extracted range groups (Guide figure: `assets/08_ts_interval_tracks__scan_ranges_and_metadata.png`)


### 8.8.4 Declare coordinate, strand and budget policies

Use `coordinates="one_based_closed"` for explicitly closed input; extraction remains zero-based half-open. `strand_policy="separate"` uses independent plus, minus and wildcard lanes. `chrom_order` supplies ordering, and `assembly` checks declared labels without lookup or coordinate conversion between assemblies. Unnamed start/end ranges use an explicit native lane and cannot be mixed with named chromosome ranges.

The direct interval constructor exposes `max_segments` and `max_membership_bytes`. These bound atomic segments and dense membership work. A custom interval `value_fun` receives reduced selected ranges, rather than finite element IDs.

### Make coordinate and strand policies explicit

One-based closed coordinates are converted explicitly to zero-based half-open output. Separate strand lanes keep plus, minus and wildcard lanes distinct. Assembly is a checked label, not a lookup or coordinate lift. Budgets cap atomic segments and dense membership storage.

Complete runnable Python (Guide target: `code/08_ts_interval_policy.py`)

Resolved example metadata (JSON) (Guide target: `assets/08_ts_interval_policy__metadata.json`)

Make coordinate and strand policies explicit (Guide figure: `assets/08_ts_interval_policy__separate_strands.png`)


## 8.9 Export and use the function reference

Every recipe downloads as a complete Python script with imports, local inputs and native PNG, SVG and PDF exports. DPI belongs to the plot; `save` infers the format from its suffix or accepts `fmt`. Images from the same recipe form their own gallery group, with Escape/X to close and arrows to move between its views.

The complete function reference below lists live signatures, accepted parameters, units, attributes and selection rules. Native heatmap, annotation, composition and decoration options retain the contracts introduced in the preceding chapters.
