# Component decoration function reference

TileSig registers explicit drawing operations on native plot objects. All signatures below are checked against the current public API when this document is generated. Decoration does not modify matrix values, clustering or saved files from earlier exports.

Physical heatmap geometry uses millimetres unless a unit is explicit. DrawingContext box attributes, stroke widths and text sizes are canvas pixels. Default local coordinates increase rightwards/downwards; scaled data coordinates use their declared domains.

## decorate_component

```python
decorate_component(obj, name, fun, *, row_slice=None, column_slice=None)
```

Append a callback for a measured component and return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | Required / variadic | Exact key from list_components. For a list, use a numeric child prefix (0/heatmap_body) or a unique child name (Response/heatmap_body). Name prefixes bind to the current child position at registration. Unprefixed group keys support only unsliced overlays. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `row_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Only valid for body or a row-oriented region. |
| `column_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Only valid for body or a column-oriented region. |

## decorate_heatmap_body

```python
decorate_heatmap_body(obj, fun, row_slice=None, column_slice=None)
```

Append an overlay to the body or selected tile; return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `row_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |
| `column_slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_annotation

```python
decorate_annotation(obj, name, fun, *, slice=None)
```

Append an overlay for a named annotation band; return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | Required / variadic | A side-qualified key such as top_annotation:Trace or right_annotation:Group, or an unambiguous short annotation label. Missing/ambiguous names fail during drawing. For compositions prefer decorate_component with a child-qualified key. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Top/bottom follow columns; left/right follow rows. |

## decorate_dend

```python
decorate_dend(obj, fun, which='column', *, slice=None)
```

Append an overlay to the selected tree; return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `which` | `'column'` | Exactly row or column; default column. Unknown axes fail immediately. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_dimnames

```python
decorate_dimnames(obj, fun, which='column', *, slice=None)
```

Append an overlay to the selected visible name envelope; return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `which` | `'column'` | Exactly row or column; default column. Unknown axes fail immediately. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Names use the selected visible glyphs. Titles require an existing corresponding slice title; a scalar whole-axis title on a split axis is not slice-selectable. |

## decorate_title

```python
decorate_title(obj, fun, which='column', *, slice=None)
```

Append an overlay to the selected title envelope; return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `which` | `'column'` | Exactly row or column; default column. Unknown axes fail immediately. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. Names use the selected visible glyphs. Titles require an existing corresponding slice title; a scalar whole-axis title on a split axis is not slice-selectable. |

## decorate_row_dend

```python
decorate_row_dend(obj, fun, *, slice=None)
```

Axis-specific alias of decorate_dend with which='row'; returns the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_row_names

```python
decorate_row_names(obj, fun, *, slice=None)
```

Axis-specific alias of decorate_dimnames with which='row'; returns the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_row_title

```python
decorate_row_title(obj, fun, *, slice=None)
```

Axis-specific alias of decorate_title with which='row'; returns the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_column_dend

```python
decorate_column_dend(obj, fun, *, slice=None)
```

Axis-specific alias of decorate_dend with which='column'; returns the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_column_names

```python
decorate_column_names(obj, fun, *, slice=None)
```

Axis-specific alias of decorate_dimnames with which='column'; returns the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## decorate_column_title

```python
decorate_column_title(obj, fun, *, slice=None)
```

Axis-specific alias of decorate_title with which='column'; returns the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `fun` | Required / variadic | Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it. |
| `slice` | `None` | None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing. |

## DrawingContext

```python
DrawingContext(sink: object, x: float, y: float, width: float, height: float) -> None
```

Frozen physical context passed to callbacks. Normally use the supplied instance rather than constructing one. Local positions start normalized, with origin at top-left.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | Required / variadic | Native primitive writer with write(text). The callback normally uses the drawing methods instead of writing raw sink data. |
| `x` | Required / variadic | Page x coordinate of box origin, in canvas pixels. |
| `y` | Required / variadic | Page y coordinate of box origin, in canvas pixels. |
| `width` | Required / variadic | Physical box width in canvas pixels. |
| `height` | Required / variadic | Physical box height in canvas pixels. |

## DrawingContext.rect

```python
DrawingContext.rect(self, x=0, y=0, width=1, height=1, fill='none', stroke='none', stroke_width=1)
```

Draw a rectangle; return None. Positions/sizes use local fractions, or data units after scaled. Scaled rectangles require finite nonnegative width/height and map upward y correctly.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `0` | Left coordinate; on scaled contexts the lower x endpoint. |
| `y` | `0` | Top coordinate in a normalized context; on a scaled context the lower numeric y endpoint. |
| `width` | `1` | Width in local fractions or scaled x units. The default 1 is one local unit, not an automatic full-domain width. |
| `height` | `1` | Height in local fractions or scaled y units. The default 1 is one local unit. |
| `fill` | `'none'` | Native colour or none. Opaque fill can cover cells. |
| `stroke` | `'none'` | Outline colour or none. |
| `stroke_width` | `1` | Canvas pixel width of outline. |

## DrawingContext.line

```python
DrawingContext.line(self, x1, y1, x2, y2, color='black', width=1)
```

Draw one line segment; return None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x1` | Required / variadic | Start x in local fractions or scaled data units. |
| `y1` | Required / variadic | Start y in local fractions or scaled data units. |
| `x2` | Required / variadic | End x in local fractions or scaled data units. |
| `y2` | Required / variadic | End y in local fractions or scaled data units. |
| `color` | `'black'` | Native stroke colour. |
| `width` | `1` | Canvas pixel stroke width. |

## DrawingContext.text

```python
DrawingContext.text(self, text, x=0.5, y=0.5, fontsize=12, color='black', anchor='middle')
```

Draw plain escaped Unicode text; return None. No inline markup/math parser.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | Required / variadic | Printed value, converted to string. |
| `x` | `0.5` | Horizontal anchor in local fractions or scaled units. Defaults remain literal 0.5 after scaling. |
| `y` | `0.5` | Vertical text centre in local fractions or scaled units. Defaults remain literal 0.5 after scaling. |
| `fontsize` | `12` | Canvas pixels; convert pt with pt*dpi/72. |
| `color` | `'black'` | Native text colour. |
| `anchor` | `'middle'` | start, middle or end horizontal anchoring. |

## DrawingContext.circle

```python
DrawingContext.circle(self, x=0.5, y=0.5, radius=0.05, fill='black')
```

Draw a filled circle; return None. Scaling changes the centre coordinates, not the radius convention.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `0.5` | Centre x in local fractions or scaled units. |
| `y` | `0.5` | Centre y in local fractions or scaled units. |
| `radius` | `0.05` | Fraction of min(physical width, physical height), including on a scaled context. |
| `fill` | `'black'` | Native fill colour. |

## DrawingContext.inset

```python
DrawingContext.inset(self, *, left=0, right=0, top=0, bottom=0)
```

Return a new smaller frozen context; original unchanged. Insets use fractions of the current physical box, even on a scaled context. Domains are retained.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `left` | `0` | Finite nonnegative real fraction. left+right must be less than 1. |
| `right` | `0` | Finite nonnegative real fraction. |
| `top` | `0` | Finite nonnegative real fraction. top+bottom must be less than 1. |
| `bottom` | `0` | Finite nonnegative real fraction. |

## DrawingContext.scaled

```python
DrawingContext.scaled(self, *, xlim=(0, 1), ylim=(0, 1), y_up=True)
```

Return a new frozen context mapping explicit numeric positions into the same physical box. Calling again replaces domains. No automatic clipping, range inference or matrix transformation.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `xlim` | `(0, 1)` | Exactly two finite strictly increasing numeric endpoints with finite span. x grows rightwards. |
| `ylim` | `(0, 1)` | Exactly two finite strictly increasing numeric endpoints with finite span. |
| `y_up` | `True` | Boolean (including NumPy bool). True maps larger y upwards; False maps larger y downwards. A plain context without scaled always increases y downwards. |

## list_components

```python
list_components(obj)
```

Prepare without executing callbacks, then return a list of component keys. Hidden components can have zero extent. Annotation short aliases exist only when unique; built-in keys keep priority.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

## get_component

```python
get_component(obj, name='heatmap_body')
```

Prepare and return a dictionary: x_px, y_px, width_px, height_px, width_mm and height_mm. Position is in the complete parent page. Missing keys raise KeyError.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `'heatmap_body'` | Exact component key; lists accept measured numeric/name-qualified keys. |

## component_position

```python
component_position(obj, name, x, y, unit='mm')
```

Prepare and return (page_x, page_y) for a normalized point inside a component. It does not adopt any scaled callback domain. Finite fractions outside [0,1] extrapolate.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | Required / variadic | Exact measured component key. |
| `x` | Required / variadic | Finite normalized horizontal position. |
| `y` | Required / variadic | Finite normalized vertical position, increasing downwards. |
| `unit` | `'mm'` | mm, pt or px. |

## ht_size

```python
ht_size(obj)
```

Prepare and return {width_mm, height_mm} for the complete page, including titles, legends and padding.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

## prepare

```python
prepare(obj)
```

Resolve clustering/layout without executing decoration callbacks. Return the same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

## make_layout

```python
make_layout(obj)
```

Resolve layout without executing decoration callbacks. Return a copied native layout dictionary; full_w/full_h are complete page pixels. Internal keys are diagnostic, not mutable layout controls.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

## draw_component

```python
draw_component(obj, name='heatmap_body', output_path=None, fmt=None)
```

Draw only the selected component of one heatmap plus callbacks registered for that exact key. With no path return SVG text; with a path save and return None. Body has no added padding; other supported components add 1 mm per side. The page crop limits external marks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native heatmap. HeatmapList is rejected; select/copy a child before standalone export. |
| `name` | `'heatmap_body'` | heatmap_body, row_names, column_names, row_title, column_title, row_dend, column_dend, or a measured automatic legend key. Annotation bands have their own native export. Missing/zero-area/unsupported targets fail. |
| `output_path` | `None` | None or destination path-like; parent directories created. |
| `fmt` | `None` | None infers suffix, default svg without suffix. Native png/svg/pdf; retained jpg/jpeg/tif/tiff also accepted. Ignored when output_path=None (returns SVG). |

## copy_all

```python
copy_all(obj)
```

Return an independent data/configuration copy retaining registered callbacks. Function callbacks retain their Python closure state; external mutable variables are not isolated by copying the plot.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |

## draw

```python
draw(obj, output_path=None, **kwargs)
```

Without a path return SVG text for a native plot. With a path save and return the supplied object. Each draw/export executes the relevant callbacks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `output_path` | `None` | None or destination path-like. |
| `kwargs` | Required / variadic | With a path forwarded to obj.save (e.g. fmt). Without a path only HeatmapList accepts temporary composition settings. Temporary configured groups retain registered callbacks. |

## re_size

```python
re_size(obj, *, width=None, height=None, unit='mm', dpi=None, heatmap=None)
```

Return a copied view with changed physical body dimensions and/or DPI; retain callbacks. It changes body size, not the complete page size.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `width` | `None` | None keeps body width, otherwise positive finite size in unit. |
| `height` | `None` | None keeps body height, otherwise positive finite size in unit. |
| `unit` | `'mm'` | mm, pt or px. Pixel inputs use the new DPI when dpi is provided. |
| `dpi` | `None` | None preserves source; otherwise positive finite rendering DPI. |
| `heatmap` | `None` | None resizes all matrix children in a list; otherwise one unique child heatmap name. Does not resize independent annotation bands. |

## component_width

```python
component_width(obj, name='heatmap_body', unit='mm')
```

Prepare and return the component width in the requested unit, without running callbacks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `'heatmap_body'` | Exact component key; hidden components can return zero. |
| `unit` | `'mm'` | mm, pt or px. |

## component_height

```python
component_height(obj, name='heatmap_body', unit='mm')
```

Prepare and return the component height in the requested unit, without running callbacks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `'heatmap_body'` | Exact component key; hidden components can return zero. |
| `unit` | `'mm'` | mm, pt or px. |

## row_order

```python
row_order(obj, *, name=None)
```

Return source row indices in final displayed order. A single heatmap returns a copied integer array; a composition query may return named results or a selected child array.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `None` | None for one heatmap or the list query default; otherwise a child name accepted by the composition query. A single heatmap rejects non-None. |

## column_order

```python
column_order(obj, *, name=None)
```

Return source column indices in final displayed order. A single heatmap returns a copied integer array; a composition query may return named results or a selected child array.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `None` | None for one heatmap or the list query default; otherwise a child name accepted by the composition query. A single heatmap rejects non-None. |

## column_dend

```python
column_dend(obj, *, name=None)
```

Return a copy of the actual column linkage, or None when absent. Query after preparing before deriving displayed leaf groups.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix. |
| `name` | `None` | None for one heatmap or list default; otherwise select a composition child. Single heatmaps reject non-None. |

## State, ownership and failure timing

| State / rule | Meaning |
|---|---|
| Context sink and physical box | sink, x, y, width and height are frozen context attributes. Use methods to draw; obtain a new context with inset/scaled. |
| Scaled context domains | xlim, ylim and y_up describe the local value transform. The physical box attributes remain pixels. Font/stroke sizes and circle radius keep their original conventions. |
| Registration | Helpers append in order and return the original object. Later opaque marks can cover earlier marks or data. There is no automatic semantic legend. |
| Callback ownership | Plot copies retain function callbacks and their closures. Use deterministic functions; external counters/random state can otherwise change results between formats. |
| Final structure | Register group overlays after list construction, appending/subsetting and renaming. A resolved child-name prefix is bound to its child position. New structural lists need explicit final registration. |
| Slice geometry | Uses final order, breaks and individual gap widths. Body slices use cell regions; names use visible glyph envelopes; titles use their own slice metadata. |
| Annotation names | Side-qualified keys are explicit. A unique short alias is optional; duplicate labels remove that alias. Built-in keys retain priority. |
| Measurement | prepare, make_layout, size, position and component queries do not execute decoration callbacks. A later actual draw can still report a bad target. |
| Errors | Noncallable callbacks, invalid axes and invalid selector types fail at registration. Unknown/zero-area targets, wrong-axis or out-of-range slices and missing slice labels/titles fail during drawing. Callback exceptions propagate. |
| Extents | No automatic clipping to the selected box, no automatic canvas expansion and no inference of an annotation plotting range/padding. Reserve real bands/margins; define numeric domains explicitly. Component export crops to its page. |
| Export | Native PNG/SVG/PDF replay overlays; existing files are unchanged until overwritten. draw_component replays callbacks for its exact selected key, leaving unrelated callbacks unexecuted. |
