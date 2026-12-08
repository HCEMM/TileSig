# Set-overlap function reference

CombinationMatrix stores source membership separately from query bits and query measures. Construct validated objects with make_comb_mat or make_interval_comb_mat, then pass them to UpSet. All exports use the native rendering pipeline.

## make_comb_mat

```python
make_comb_mat(data, mode='distinct', *, top_n_sets=None, min_set_size=0, universal_set=None, complement_size=None, set_on_rows=True, value_fun=None, intervals=False, coordinates='zero_based_half_open', strand_policy='ignore', chrom_order=None, assembly=None)
```

Build and return a new CombinationMatrix with retained membership, codes, measures and policies.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | Required / variadic | Nonempty name-to-iterable mapping of finite sets, or element-by-set DataFrame/2D array. Mapping elements are deduplicated and sorted. DataFrame IDs/set names must be unique; numeric/bool columns containing only 0/1 after dropping missing values are retained, missing values become zero, other columns are excluded. With intervals=True use a name-to-range-DataFrame mapping. |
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

## list_to_matrix

```python
list_to_matrix(data, universal_set=None)
```

Return a sorted element-by-set int8 DataFrame, retaining named-set insertion order.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | Required / variadic | Nonempty mapping of set names to finite iterables; duplicates collapse within sets. |
| `universal_set` | `None` | None uses the input union; otherwise sorted distinct universe both clips sets and adds known outside IDs. |

## matrix_to_list

```python
matrix_to_list(data)
```

Return a copied dictionary of set-name to element-ID lists from accepted binary columns.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | Required / variadic | Nonempty name-to-iterable mapping of finite sets, or element-by-set DataFrame/2D array. Mapping elements are deduplicated and sorted. DataFrame IDs/set names must be unique; numeric/bool columns containing only 0/1 after dropping missing values are retained, missing values become zero, other columns are excluded. With intervals=True use a name-to-range-DataFrame mapping. |

## full_comb_code

```python
full_comb_code(n, complement=False)
```

Return all nonzero query strings, ordered by decreasing degree/bits; optional zero code last.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `n` | Required / variadic | Positive integer number of sets, at most 20; enumeration grows as 2**n. |
| `complement` | `False` | Boolean; include the all-zero code when True. |

## comb_name

```python
comb_name(m, readable=False)
```

Return copied query-code list, or readable expressions using the stored mode.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |
| `readable` | `False` | False returns bit strings. True uses selected positive names plus excluded names in distinct mode, & for intersect, &#124; for union. Non-distinct zero code has an empty readable expression; use the bit code to identify outside. |

## comb_size

```python
comb_size(m, degree=None)
```

Return copied pandas Series indexed by query code, optionally filtered by degree.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |
| `degree` | `None` | None/all, one integer degree or sequence of degrees. Degree zero identifies outside. |

## order_comb_mat

```python
order_comb_mat(m, decreasing=True, on='comb_set')
```

Return a zero-based NumPy permutation for degree/bits or measured set size.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |
| `decreasing` | `True` | Boolean; True descending, False ascending. Set-size ties stay stable. |
| `on` | `'comb_set'` | comb_set sorts by degree then bits, not query size. set sorts by set size; use argsort on comb_size for query size ordering. |

## extract_comb

```python
extract_comb(m, code)
```

Return IDs for a present finite query, or a reduced canonical range DataFrame in interval mode. Absent valid queries return an empty result.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix retaining source membership. |
| `code` | Required / variadic | Complete 0/1 string with one bit per set. Extraction follows mode. Unknown outside identities raise, rather than returning invented IDs. |

## normalize_comb_mat

```python
normalize_comb_mat(*matrices, full_comb_sets=False, complement_set=False)
```

Return one aligned object for one input, or a list for multiple inputs. Queries are evaluated against retained sources; union queries involving newly empty sets can still be nonzero.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrices` | Required / variadic | Variadic CombinationMatrix objects or one list/tuple; same orientation and mode required. Set names align in sorted native order, missing sets are empty. Selected-away queries can reappear because source membership is retained. |
| `full_comb_sets` | `False` | False uses the union of supplied query names; True enumerates all nonzero queries for at most 20 aligned sets. |
| `complement_set` | `False` | Boolean; include the zero query. With full_comb_sets=False, existing zero queries are retained even when this flag is False. With full_comb_sets=True, nonzero enumeration omits outside unless this flag is explicitly True. |

## comb_summary

```python
comb_summary(m)
```

Return independent structured metadata: set/query names, sizes, degrees, mode/orientation, membership shape, complement status and interval policy.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix; mutable metadata are copied. |

## format_comb_mat

```python
format_comb_mat(m, *, max_combinations=8)
```

Return bounded human-readable text; str(m) uses this formatter.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |
| `max_combinations` | `8` | Nonnegative integer maximum query rows to print; default 8. Full sizes remain in comb_size. |

## CombinationMatrix

```python
CombinationMatrix(membership, codes, counts, mode='distinct', set_on_rows=True, unknown_complement=False, value_fun=None)
```

Low-level explicit container; prefer make_comb_mat for validated source/count consistency. Direct constructor does not recompute supplied measures.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `membership` | Required / variadic | Element-by-set DataFrame copied into the object; caller owns binary validation when using this low-level constructor. |
| `codes` | Required / variadic | Ordered iterable of binary query strings with one bit per membership column. |
| `counts` | Required / variadic | Measures matching codes; copied into the container. Low-level caller must keep lengths/semantics consistent. |
| `mode` | `'distinct'` | distinct (default): selected bits present and zero bits absent. intersect: all selected bits present, zero bits ignored. union: at least one selected bit present, zero bits ignored. Only distinct partitions the supplied population. |
| `set_on_rows` | `True` | Boolean stored bit-matrix orientation; True: sets on rows, queries on columns. Source membership always remains element-by-set. UpSet has a separate orientation option. |
| `unknown_complement` | `False` | Boolean provenance flag; True means outside identities cannot be extracted/recomputed. |
| `value_fun` | `None` | None counts distinct IDs. Callable(ids) returns one finite nonnegative scalar, possibly fractional. It may receive an empty list, whose measure should be zero. Interval mode instead passes reduced canonical range DataFrames and defaults to their total width. Use consistent additive units if partition totals/fractions are intended. |

## CombinationMatrix.transpose

```python
CombinationMatrix.transpose(self)
```

Return an independent combination object with toggled bit orientation, preserving membership, measures and interval metadata.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|

## CombinationMatrix.subset_sets

```python
CombinationMatrix.subset_sets(self, names)
```

Recompute queries from selected/reordered existing sets on retained membership. Unknown complement identities or duplicate selected sets fail.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `names` | Required / variadic | Nonempty existing-name/position/slice/bool selector. Source elements losing all selected sets become known outside. To add an empty set, construct a new source zero column or mapping entry. |

## UpSet

```python
UpSet(m, comb_order=None, set_order=None, comb_col='#000000', set_on_rows=True, *, pt_size=None, lwd=None, bg_col=None, bg_pt_col='#cccccc', queries=None, comb_select=None, set_select=None, **kwargs)
```

Return an ordinary native Heatmap with identity-bound membership marks, query metadata and count summaries. Source data are copied.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix or finite-set input passed to make_comb_mat with default measure/mode. Build the combination object first for custom modes, universes, weights or intervals. Empty query selections fail. |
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
| `kwargs` | Required / variadic | Supported Heatmap constructor options: dimensions, names/labels, annotations, splits/gaps, cell_fun and an added layer_fun. UpSet draws native marks first, then the custom layer. It owns its binary palette/range, disables clustering/z-score and rejects mean compression. Explicit top_annotation/right_annotation=None suppresses those defaults. Supplying left_annotation suppresses an unspecified right default and defaults row labels to the right. No arbitrary unknown options. |

## upset_source_matrix

```python
upset_source_matrix(plot)
```

Return a deep independent copy of the supplied combination provenance, preserving original bit identities after display-only editing.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `plot` | Required / variadic | A native UpSet heatmap; another plot kind raises TypeError. plot.df describes the displayed bit field, while this helper returns source semantics. |

## Heatmap.save

```python
Heatmap.save(self, output_path, fmt=None)
```

Export the resolved native plot, annotations and custom drawing; return None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `output_path` | Required / variadic | Destination path-like; parent folders are created. |
| `fmt` | `None` | None infers suffix. Native png/svg/pdf, plus existing jpg/jpeg/tif/tiff. Plot DPI is configured at construction. |

## copy_all

```python
copy_all(obj)
```

Return an independent native data/configuration copy retaining specialized metadata and callbacks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native heatmap or HeatmapList. Callback closures can still reference external mutable state; keep them deterministic. |

## subset_heatmap

```python
subset_heatmap(obj, rows=None, columns=None)
```

Return a display subset with retained source query sizes and provenance. Use CombinationMatrix.subset_sets and reconstruct UpSet to redefine queries.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native UpSet heatmap. |
| `rows` | `None` | None/all, slice, bool mask, zero-based positions or unique source IDs; nonempty. Meaning follows displayed orientation. |
| `columns` | `None` | Same forms for the displayed column axis. Display-only hiding of set rows does not recalculate query counts. |

## rename_heatmap

```python
rename_heatmap(obj, *, name=None, rows=None, columns=None)
```

Return a native copy with renamed display identities and bound colours/sizes/query highlights. Original combination source remains provenance.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native heatmap. |
| `name` | `None` | None keeps name; otherwise replacement plot name. |
| `rows` | `None` | None, complete unique new ID sequence, or complete old-to-new mapping. |
| `columns` | `None` | Same for column IDs. |

## prepare

```python
prepare(obj)
```

Resolve native data order and layout without exporting, returning the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native heatmap or HeatmapList. |

## draw

```python
draw(obj, output_path=None, **kwargs)
```

Without a path return native SVG text; with a path save then return the supplied object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native heatmap or HeatmapList. |
| `output_path` | `None` | None or destination path-like. |
| `kwargs` | Required / variadic | With path forwarded to save, e.g. fmt. Without a path only HeatmapList accepts supported temporary composition settings. |

## set_name

```python
set_name(m)
```

Return source set names as a copied Python list.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |

## set_size

```python
set_size(m)
```

Return measured whole-set sizes as a pandas Series, independent of the selected query subset.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |

## comb_degree

```python
comb_degree(m)
```

Return a pandas Series giving number of selected bits per query.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |

## complement_size

```python
complement_size(m)
```

Return selected zero-query measure, or zero if no outside query is present.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix. |

## upset_top_annotation

```python
upset_top_annotation(m, gp=None, *, height_mm=None, show_annotation_name=True, annotation_name_gp=None, annotation_name_offset=1, annotation_name_rot=None, annotation_name_side=None, axis_param=None, **kwargs)
```

Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite. |
| `gp` | `None` | None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill. |
| `height_mm` | `None` | None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres. |
| `show_annotation_name` | `True` | Boolean label visibility. |
| `annotation_name_gp` | `None` | None/native text style; fontsize points, col, fontface/fontfamily per collection contract. |
| `annotation_name_offset` | `1` | Nonnegative label distance in millimetres. |
| `annotation_name_rot` | `None` | None/native default or finite angle in degrees. |
| `annotation_name_side` | `None` | None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout. |
| `axis_param` | `None` | None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale. |
| `kwargs` | Required / variadic | Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation. |

## upset_right_annotation

```python
upset_right_annotation(m, gp=None, *, width_mm=None, show_annotation_name=True, annotation_name_gp=None, annotation_name_offset=1, annotation_name_rot=None, annotation_name_side=None, axis_param=None, **kwargs)
```

Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite. |
| `gp` | `None` | None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill. |
| `width_mm` | `None` | None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres. |
| `show_annotation_name` | `True` | Boolean label visibility. |
| `annotation_name_gp` | `None` | None/native text style; fontsize points, col, fontface/fontfamily per collection contract. |
| `annotation_name_offset` | `1` | Nonnegative label distance in millimetres. |
| `annotation_name_rot` | `None` | None/native default or finite angle in degrees. |
| `annotation_name_side` | `None` | None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout. |
| `axis_param` | `None` | None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale. |
| `kwargs` | Required / variadic | Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation. |

## upset_left_annotation

```python
upset_left_annotation(m, gp=None, *, width_mm=None, show_annotation_name=True, annotation_name_gp=None, annotation_name_offset=1, annotation_name_rot=None, annotation_name_side=None, axis_param=None, **kwargs)
```

Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `m` | Required / variadic | CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite. |
| `gp` | `None` | None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill. |
| `width_mm` | `None` | None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres. |
| `show_annotation_name` | `True` | Boolean label visibility. |
| `annotation_name_gp` | `None` | None/native text style; fontsize points, col, fontface/fontfamily per collection contract. |
| `annotation_name_offset` | `1` | Nonnegative label distance in millimetres. |
| `annotation_name_rot` | `None` | None/native default or finite angle in degrees. |
| `annotation_name_side` | `None` | None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout. |
| `axis_param` | `None` | None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale. |
| `kwargs` | Required / variadic | Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation. |

## make_interval_comb_mat

```python
make_interval_comb_mat(data, mode='distinct', *, top_n_sets=None, min_set_size=0, universal_set=None, complement_size=None, set_on_rows=True, value_fun=None, max_segments=1000000, max_membership_bytes=268435456, coordinates='zero_based_half_open', strand_policy='ignore', chrom_order=None, assembly=None)
```

Build interval combination coverage through native endpoint sweep, returning a CombinationMatrix with canonical range provenance.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | Required / variadic | Nonempty mapping to compatible chrom/start/end DataFrames, or explicit unnamed start/end frames. Overlapping/adjacent input ranges reduce within chromosome/strand lanes; touching endpoints alone give no overlap. |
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

## Forwarded size-bar options

All three UpSet annotation helpers forward these native bar options. Physical helper dimensions and annotation-name settings are explicit parameters above. The side is fixed by the helper.

| Option | Values and units |
|---|---|
| `colors` | Scalar colour, series-colour mapping or sequence. Use gp.fill or colors, not conflicting values. |
| `bar_width` | Relative along-item thickness in (0,1], default .6. |
| `ylim` | None/automatic or finite increasing numeric pair in measurement units. |
| `baseline` | Finite scalar or min/max; zero by default. Nonzero baseline with stacked multiseries bars requires beside=True. |
| `axis` | Boolean, True by default. axis_param configures visible axis. |
| `border` | Boolean frame, False by default in UpSet helpers. |
| `add_numbers` | Optional boolean alias overriding show_values. |
| `show_values` | Boolean numeric labels; default False. |
| `numbers_format` | None, Python numeric format specification or callable(value)->text. |
| `numbers_gp` | Text style including fontsize in points and col/fontface/fontfamily. |
| `numbers_rot` | Finite label angle in degrees. |
| `numbers_offset` | Nonnegative label distance in millimetres; None uses native auto placement. |
| `extend` | Finite nonnegative proportional axis-range extension or None. |
| `background` | Boolean or native colour; True adds light grid context. Conflicts with background_color. |
| `background_color` | Native band background colour when background is absent. |
| `item_colors` | Per-source-item colours for a single bar series, bound to item IDs. |
| `beside` | Boolean multiseries placement; helper data have only one series. |
| `attach` | Boolean stack attachment setting; helper data have only one series. |
| `show_legend` | Bar legend option; helper collection suppresses its legend by default. |
| `which` | Optional row/column orientation, must agree with helper side. |
| `height` | Native pixel thickness override; prefer helper height_mm/width_mm for physical sizes. |
| `width` | Direct row-bar millimetre thickness; prefer helper width_mm and avoid conflicting height. |
| `fontsize` | Native annotation fallback text size in points. |
| `label` | Optional bar label override. |

## Attributes and indexing

| Property / operation | Contract |
|---|---|
| m.membership | Copied element-by-set source DataFrame. Treat as read-only; changing it manually invalidates stored counts. Interval row IDs refer to atomic source segments. |
| m.matrix / np.asarray(m) | Copied zero-one query-bit matrix in stored orientation; values are selection bits, not measures. |
| m.shape / len(m) | Oriented bit-matrix shape; len is its first dimension, not always number of queries. |
| m.set_names / m.combination_names / m.counts | Convenience counterparts of set_name, comb_name and comb_size. |
| m.mode / m.set_on_rows / m.T | Stored query rule/orientation; T returns transpose(). Treat rule/orientation metadata as read-only except through constructors/transpose. |
| m[index] | Select combinations regardless of orientation: slice, positions (including valid negatives), boolean mask or code list. Query source membership remains. |
| m[set_axis, query_axis] | Two-axis indexing follows orientation. Set selector must equal the original complete axis in original order; otherwise use subset_sets to recompute. Unknown names fail; indexing does not insert new empty sets/queries. |
| plot.df | Displayed query-bit DataFrame with source IDs before final display-order resolution. No element-level records are stored here. |
| plot.combination_matrix | Retained supplied source provenance. Use upset_source_matrix for an independent copy; display renaming/subsetting does not redefine its query semantics. |
| plot.combination_sizes | Query measures aligned to displayed source query IDs (columns when sets are rows, rows otherwise); final display permutation can be queried after prepare. |
| plot.upset_colors / plot.upset_queries | ID-bound colour dictionary and resolved query metadata. Highlights describe selected bit patterns, including overlapping-mode patterns. Query labels do not infer a key. |
| Limits | distinct stores observed patterns and supports many sets; full query enumeration for intersect/union/normalization is capped at 20. Ordinary drawing does not mean-compress query bits. No outside identities are synthesized. |

Native annotation primitives, numeric companions, legends, object operations and drawing contexts retain their preceding chapter contracts. See the [annotation reference](ANNOTATION_REFERENCE.md), [composition reference](COMPOSITION_REFERENCE.md), and [decoration reference](DECORATION_REFERENCE.md).
