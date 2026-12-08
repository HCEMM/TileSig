# Multi-event matrix function reference

The native oncoPrint interface represents binary event presence per named cell. Counts, unique affected-column percentages and retained-axis fractions have separate definitions. It returns an ordinary native heatmap without replacing the rendering engine.
For a gene-by-sample application, Chapter7 Section7.1.3, **Read an OncoPrint of gene alterations**, includes a complete downloadable script using six genes and twelve simulated samples, shape-matched alteration marks, count bars and an explicit affected-sample denominator.

## oncoPrint

```python
oncoPrint(mat, col=None, alter_fun=None, get_type=default_get_type, name='Alterations', remove_empty_rows=False, remove_empty_columns=False, show_pct=True, pct_gp=None, pct_digits=0, pct_side='left', pct_include=None, alter_fun_is_vectorized=False, alter_fun_with_indices=False, sort='input', *, sample=None, gene=None, event=None, sample_ids=None, gene_ids=None, **kwargs)
```

Return a native Heatmap with retained event metadata, explicit no-clustering/no-z-score event drawing, default summaries and optional percentage labels. The source input is not mutated.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `mat` | Required / variadic | Cell matrix of scalar event strings, mapping of type names to binary matrices, or long pandas DataFrame with sample, gene and event columns. Binary matrices align on a first-seen union of IDs. Missing scalar cells in the wide input mean no event. |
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
| `kwargs` | Required / variadic | Supported Heatmap settings, including sizes, labels, source orders, named splits/gaps, attached annotations and explicit legends. oncoPrint owns its cell callback; do not pass cell_fun. z_score/row_cluster/col_cluster must be false; mean compression factors must be 1. Unknown Heatmap options fail. Set child split options before constructing a composition. |

## default_get_type

```python
default_get_type(value)
```

Return a list of trimmed nonempty strings. Missing or whitespace-only scalar input returns []. This parser alone retains duplicate tokens; oncoPrint deduplicates its result.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `value` | Required / variadic | One scalar string, missing scalar or string-convertible scalar. Default delimiters are ; , : . For other conventions use get_type. |

## unify_mat_list

```python
unify_mat_list(matrices)
```

Return a new dictionary of boolean DataFrames on the first-seen union of row/column IDs. Values missing from one matrix are false-filled. Source matrices are copied.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrices` | Required / variadic | Nonempty mapping: type name to binary DataFrame/2D-convertible array. Values must be 0/1/bool; nonbinary/missing values and duplicate per-matrix IDs fail. The mapping is not a missing-data inference method. |

## alter_graphic

```python
alter_graphic(graphic='rect', width=1, height=1, *, horiz_margin=None, vertical_margin=None, fill='red', col=None, pch=16, linewidth=1)
```

Return a native alteration callback accepting scalar or broadcastable array centre coordinates. Extra j,i arguments are accepted and ignored. No scene is drawn until called by an owner.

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

## test_alter_fun

```python
test_alter_fun(fun, type=None, asp_ratio=1, **kwargs)
```

Return a real exportable oncoPrint preview enumerating singles, pairs and triples in selected order. Deterministic, with no sampling of combinations of four or more types.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `fun` | Required / variadic | Callable or type-to-callback mapping, including optional background. Same callback protocol as oncoPrint. |
| `type` | `None` | None uses mapping keys except background. Required for a single function. A string selects one type; a sequence selects ordered types. Mapping selections require matching callbacks. |
| `asp_ratio` | `1` | Ordinary positive heatmap aspect-ratio setting, used when no overriding aspect_ratio is supplied. Explicit physical size controls can determine the final body geometry. |
| `kwargs` | Required / variadic | oncoPrint keyword options, such as col, sizes, names and callback mode flags. Returned object has ordinary save/draw behavior. |

## anno_oncoprint_barplot

```python
anno_oncoprint_barplot(type=None, which='column', show_fraction=False, **kwargs)
```

Return OncoPrintBarAnnotation, resolved from its event owner during layout/drawing. It does not contain standalone measurement data before attachment.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `type` | `None` | None selects all owner event-colour types; one string or sequence selects known types. Empty or absent type selection fails during owner resolution. Selection changes summaries, not cell marks. |
| `which` | `'column'` | column summarizes rows within each column; row summarizes columns within each row. Must agree with side. |
| `show_fraction` | `False` | Boolean; divide each type count by the opposite retained-axis length. Types can co-occur, so stacked totals can exceed 1. |
| `kwargs` | Required / variadic | Native StackedBarAnnotation options listed below. Colours come from the owner; no separate colors override. Size/border settings from an annotation collection are retained by the resolved bar. Unknown forwarded options fail when resolving its owner. |

## OncoPrintBarAnnotation

```python
OncoPrintBarAnnotation(type=None, which='column', show_fraction=False, **kwargs)
```

Concrete constructor counterpart of anno_oncoprint_barplot; returns the same kind of dynamic annotation.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `type` | `None` | None selects all owner event-colour types; one string or sequence selects known types. Empty or absent type selection fails during owner resolution. Selection changes summaries, not cell marks. |
| `which` | `'column'` | column summarizes rows within each column; row summarizes columns within each row. Must agree with side. |
| `show_fraction` | `False` | Boolean; divide each type count by the opposite retained-axis length. Types can co-occur, so stacked totals can exceed 1. |
| `kwargs` | Required / variadic | Native StackedBarAnnotation options listed below. Colours come from the owner; no separate colors override. Size/border settings from an annotation collection are retained by the resolved bar. Unknown forwarded options fail when resolving its owner. |

## OncoPrintBarAnnotation.axis_padding

```python
OncoPrintBarAnnotation.axis_padding(self, renderer)
```

Resolve the owner-derived bar and return its native numeric-axis padding in pixels. Ordinary layout calls this method; it does not export a figure.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `renderer` | Required / variadic | Owning prepared event heatmap exposing alterations, names, colours and native appearance. An unrelated numeric plot is rejected. |

## OncoPrintBarAnnotation.draw

```python
OncoPrintBarAnnotation.draw(self, f, start_x, start_y, pixel_size, bounds, gap_pixels, direction, renderer)
```

Low-level native drawing hook; returns None. Ordinary annotation layout supplies this geometry and resolves counts/fractions from the owner.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `f` | Required / variadic | Native primitive writer/sink. |
| `start_x` | Required / variadic | Band baseline x in canvas pixels. |
| `start_y` | Required / variadic | Band baseline y in canvas pixels. |
| `pixel_size` | Required / variadic | Along-item cell extent in pixels. |
| `bounds` | Required / variadic | Displayed half-open slice index ranges. |
| `gap_pixels` | Required / variadic | Scalar or per-adjacent-slice pixel gap geometry. |
| `direction` | Required / variadic | Native up/down/left/right band direction consistent with side. |
| `renderer` | Required / variadic | Owning native event heatmap with resolved data/layout. This is not a standalone data constructor. |

## Heatmap.save

```python
Heatmap.save(self, output_path, fmt=None)
```

Export the native event view, including its callbacks, annotations and legends. Return None. Parent directories are created.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `output_path` | Required / variadic | Destination path-like. |
| `fmt` | `None` | None infers suffix; native png, svg or pdf, with retained jpg/jpeg/tif/tiff. DPI is configured on the plot rather than passed to this method. |

## copy_all

```python
copy_all(obj)
```

Return an independent data/configuration copy retaining event metadata and drawing callbacks. Function closures keep references to external mutable state; keep callbacks deterministic.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native heatmap or HeatmapList. |

## subset_heatmap

```python
subset_heatmap(obj, rows=None, columns=None)
```

Return a selected event view, retaining source percentage values while recomputing selected-cell type counts. Object indexing plot[rows,columns] uses this operation.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native event heatmap. |
| `rows` | `None` | None/all, slice, boolean mask, zero-based indices or source IDs; selection must be nonempty and unique. |
| `columns` | `None` | Same selector forms for source columns. Reconstruct oncoPrint from a selected source table if a new percentage denominator is intended. |

## rename_heatmap

```python
rename_heatmap(obj, *, name=None, rows=None, columns=None)
```

Return a copy with updated heatmap/row/column identities, including the event metadata used by callbacks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native event heatmap. |
| `name` | `None` | None keeps heatmap name; otherwise new name. |
| `rows` | `None` | None, complete new ID sequence or supported partial old-to-new mapping. Resulting IDs must be unique. |
| `columns` | `None` | Same for column IDs. |

## prepare

```python
prepare(obj)
```

Resolve clustering/layout without exporting. Return the same plot. For event views, resolve geometry before querying displayed names/components.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native event heatmap or HeatmapList. |

## draw

```python
draw(obj, output_path=None, **kwargs)
```

Without a path return native SVG text; with a path save then return the supplied object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native event heatmap or composition. |
| `output_path` | `None` | None or destination path-like. |
| `kwargs` | Required / variadic | With a path forwarded to save (e.g. fmt). Without a path, only a HeatmapList accepts temporary supported composition settings. Set row/column splits on children before assembly. |

## row_order

```python
row_order(obj, *, name=None)
```

Return copied source row indices in final displayed order; named composition queries select the corresponding child.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native event heatmap or HeatmapList. |
| `name` | `None` | None for one heatmap/list query default; otherwise one composition child name. Non-None is rejected for a single heatmap. |

## column_order

```python
column_order(obj, *, name=None)
```

Return copied source column indices in final displayed order; named composition queries select the corresponding child.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Native event heatmap or HeatmapList. |
| `name` | `None` | None for one heatmap/list query default; otherwise one composition child name. Non-None is rejected for a single heatmap. |

## Dynamic bar forwarded options

anno_oncoprint_barplot and OncoPrintBarAnnotation forward these options to the native StackedBarAnnotation resolved from their owner. The event object supplies the type colours; pass col to oncoPrint to set them. Use HeatmapAnnotation.annotation_height or rowAnnotation.annotation_width for per-track millimetre allocations.

| Option | Accepted values and native units |
|---|---|
| `side` | top/bottom for column; left/right for row. Default top or right. Orientation conflicts fail at construction. |
| `height` | None uses 20 mm dynamic-band default; explicit height is native canvas pixels. Conflicts with direct width. |
| `width` | None or positive finite row-band thickness in mm. Invalid for a column bar. Collection annotation_width can replace the final allocation. |
| `fontsize` | Direct legacy number font size in canvas pixels; prefer numbers_gp fontsize in points for physical text sizing. |
| `label` | Retained track key/name; an annotation collection can supply its keyword label. |
| `beside` | False stacks type segments; True places selected types beside each other. |
| `bar_width` | Fraction in (0,1] of each item slot. |
| `ylim` | None infers numeric range; otherwise finite increasing pair. Bars/axis use that declared range. |
| `baseline` | Finite numeric baseline or min/max. Stacked multitype bars require zero; use beside=True for other baselines. |
| `border` | Boolean, default False for dynamic bars. One native frame per displayed slice. Collection per-track override propagates to the resolved object. |
| `show_values` | Boolean number labels for native bar values; default False. |
| `add_numbers` | None or boolean alias taking precedence over show_values. |
| `numbers_format` | None, Python numeric format specifier or callable(value)->text. |
| `numbers_gp` | col/fontsize(pt)/fontface/fontfamily for bar numbers. Font family must agree with the scene. |
| `numbers_rot` | None or finite counterclockwise degrees for number labels. |
| `numbers_offset` | None uses automatic in-band positioning; explicit finite nonnegative mm selects an offset. Crowded in-band labels raise an error instead of silently clipping. |
| `axis` | Boolean, default True. Integer automatic ticks for counts; normal numeric ticks for fractions. |
| `axis_param` | Dictionary: at, labels, labels_rot, gp(fontsize pt/col/lwd), side, facing, direction. Row bars use top/bottom axes; column bars left/right. direction=reverse reverses numeric placement. |
| `gp` | Native bar outline col/lwd(pt). The owner supplies fill colours; a competing fill setting conflicts. |
| `background_color` | Native band background colour. Conflicts with explicitly supplied background. |
| `background` | Boolean grid/background switch or native colour string. True adds light grid context; False uses white. |
| `attach` | Boolean; controls attached multiseries stacks through native bar layout. |
| `extend` | None or finite nonnegative proportional range extension. |
| `item_colors` | Optional per-source-item colours for a single selected type only; binding follows source IDs. |
| `show_legend` | Native resolved-bar option; does not infer a semantic key for arbitrary event marks. Use an explicit Legend/heatmap_legend_list for custom shapes. |

## Callback protocol

| Mode | Function signature and inputs |
|---|---|
| Mapped scalar | callback(sink, x, y, w, h): one active cell for its named type. background is called for every cell first. Mapping insertion order controls painting. |
| Single scalar | callback(sink, x, y, w, h, active): every cell; active maps observed type names to booleans. The function owns background/no-event drawing. |
| Mapped vectorized | Same argument names, with arrays for active cells of that type; background receives all cells. Generated callbacks handle broadcastable arrays. No callback is made for an entirely inactive type. |
| Single vectorized | Arrays for every cell plus active[name] boolean arrays, in displayed row-major order. |
| Indexed | alter_fun_with_indices=True appends j,i after the ordinary arguments. These are final zero-based displayed column,row indices, scalar or array according to mode. |
| Coordinates | x,y are cell-centre canvas pixels; w,h are full cell pixel extents. Split gaps are already included. Construct DrawingContext(sink,x-w/2,y-h/2,w,h) to draw with local top-left fractions. |
| Ownership | Callback return values are ignored. Callbacks run for every export; copies retain functions and their closures. Do not mutate the plot or register more drawing inside them. Cell footprints are not automatically clipped. |

DrawingContext construction and its rect/line/circle/text/inset/scaled methods are fully described in the [component decoration reference](DECORATION_REFERENCE.md). Native heatmap, annotation, legend and composition parameters retain their preceding chapter contracts.

## Exposed state and denominator rules

| Attribute / rule | Meaning |
|---|---|
| plot.df | Numeric zero/one presence field on retained source IDs; the actual multitype representation lives in alterations. Do not infer event count from a presence value of one. |
| plot.alterations | Identity-bound DataFrame of tuples of active types. Names are the string forms used by callbacks. Treat as read-only metadata. |
| plot.alteration_colors | Observed type-to-RGB-hex dictionary, in first-seen type order. Custom callbacks can draw other shapes/colours, requiring their own matching keys. |
| plot.alteration_counts | Counter of type occurrences in retained cells, once per type per cell. Object subsetting recomputes it. |
| plot.alteration_percentages | Per-row percentage from the original constructor input column denominator and pct_include rule. Empty-column filtering and subsequent object subsetting preserve source values. Reconstruct from a selected table to define a new cohort. |
| Dynamic bar types, show_fraction, bar_options | Stored type selection, fraction flag and forwarded option dictionary. Attached owner names/data determine actual bar values; it is not a standalone data table. |
| Dynamic bar fractions | Count for one type / opposite retained-axis length. Selected types may co-occur, so summed segments can exceed 1. |
| Filtering | Uses presence of any supplied type, including secondary tags. It does not use pct_include or selected summary types. Removing every axis item raises. |
| Composition | Filter the event object, then explicitly match retained shared IDs in companion matrices. Configure child splits before HeatmapList assembly; numeric mean compression and hierarchical clustering of the event field are unsupported. |
| Custom keys | Default bars can supply ordinary type-colour swatches. Arbitrary alter_fun drawing has no inferred shape legend. Supply explicit native Legend objects when needed. |
