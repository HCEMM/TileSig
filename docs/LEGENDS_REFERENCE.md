# Legend and colour-mapping function reference

TileSig measures and exports these objects through its native rendering engine. Geometry lengths are millimetres unless explicitly stated; text font sizes are points, while DrawingContext callback stroke/font sizes are canvas pixels.

## Legend

```python
Legend(at=None, labels=None, col_fun=None, colors=None, title='', direction='vertical', ncol=1, nrow=None, by_row=False, legend_width=None, legend_height=None, labels_gp=None, title_gp=None, legend_gp=None, type='grid', graphics=None, grid_width=4, grid_height=4, gap=None, title_gap=2, border=None, labels_rot=0, title_position='topleft', tick_length=None, row_gap=0, column_gap=None, pch=16, size=2, background='#EEEEEE', break_dist=None, name=None, na_col=None, na_label='NA', tick_color='#e6e6e6ff', tick_width=None, label_format=None, tick_thickness=None, tick_positions=None, discrete_palette=None, **kwargs)
```

Create a standalone continuous bar or discrete key. Returns a Legend; some geometry errors are detected when measuring/drawing.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `at` | `None` | Continuous: finite numeric tick values within the mapping domain; strictly decreasing values reverse the bar. Discrete: source labels when labels is omitted. Nonuniform increasing values retain numeric spacing unless break_dist is supplied. |
| `labels` | `None` | Sequence of printed plain Unicode strings/numbers. Continuous length must match resolved ticks. Explicit labels take precedence over label_format. Newlines create multiple lines; no HTML, Markdown or expression parsing. |
| `col_fun` | `None` | Continuous ColorMapping, usually from colorRamp2. None creates a discrete legend. Categorical mappings use color_mapping_legend instead. |
| `colors` | `None` | Discrete key colours in labels order. A colour string repeats. Omitted: legend_gp fill/col, then the selected discrete palette. A continuous mapping supplies its own colours. |
| `title` | `''` | Plain Unicode title, including optional newlines; None or empty disables. |
| `direction` | `'vertical'` | vertical or horizontal for a continuous bar. A categorical grid is arranged by ncol/nrow/by_row, independently of this property. |
| `ncol` | `1` | Positive integer number of discrete grid columns, unless nrow is supplied. |
| `nrow` | `None` | None or positive integer discrete row count; when supplied this takes precedence over ncol. |
| `by_row` | `False` | False fills down columns; True fills across rows. |
| `legend_width` | `None` | Positive finite mm length of a horizontal continuous bar. None computes a readable length from labels. Ignored for vertical/discrete keys. |
| `legend_height` | `None` | Positive finite mm minimum length of a vertical continuous bar. Labels may require a larger height. Ignored for horizontal/discrete keys. |
| `labels_gp` | `None` | Dictionary: fontsize in pt, col, fontface and fontfamily. Scalars or recycled sequences style complete labels. Supported faces include plain, bold, italic and bold.italic. A scene must use one resolved font family. |
| `title_gp` | `None` | Same text keys; the title uses the first value. Default bold 10 pt, black. No box_fill or inline rich-text styles. |
| `legend_gp` | `None` | Discrete fill, col and lwd; scalar or recycled sequences. lwd is in pt. No lty argument; custom graphics can draw segmented lines. |
| `type` | `'grid'` | grid, points, lines or boxplot. Applies to discrete keys; boxplot is a schematic glyph, not a computed distribution. |
| `graphics` | `None` | None, a callable(ctx), or an ordered list/tuple of one callable per discrete label. DrawingContext coordinates are normalized within the measured key box; keep marks inside. Custom drawing overrides the ordinary glyph. |
| `grid_width` | `4` | Positive finite mm: discrete key width or vertical continuous bar width. |
| `grid_height` | `4` | Positive finite mm: discrete minimum key height or horizontal bar height. Multiline discrete grid labels can expand row/swatches. |
| `gap` | `None` | None uses 1 mm key-to-label clearance. Explicit finite nonnegative mm. Also supplies the default column_gap when specified. |
| `title_gap` | `2` | Finite nonnegative mm between title and body. |
| `border` | `None` | None: light-grey discrete grid outline, no continuous outline. False disables; True uses black; a colour string selects the outline. Tick colour is independent. An explicit legend_gp col can still outline a discrete glyph. |
| `labels_rot` | `0` | Finite counterclockwise rotation in degrees; complete label geometry is measured. |
| `title_position` | `'topleft'` | topleft, topcenter, lefttop, leftcenter, lefttop-rot or leftcenter-rot. The rotated variants place a vertical title beside the key. Native geometry accepts these names in either bar direction. |
| `tick_length` | `None` | None uses bands spanning the complete bar cross-section. Explicit finite nonnegative mm selects the legacy pair of inward end ticks; capped at half the cross-section. |
| `row_gap` | `0` | Finite nonnegative mm between rows of a categorical key grid. |
| `column_gap` | `None` | Finite nonnegative mm between categorical grid columns. None uses 2 mm for a default discrete grid, otherwise gap. |
| `pch` | `16` | Point shape scalar or recycled sequence. Native named/numbered symbols such as 15/square, 16/circle, 17/triangle and 21 are supported by the marker interface. |
| `size` | `2` | Positive finite mm point diameter; symbol footprint and stroke are measured. |
| `background` | `'#EEEEEE'` | Colour of the key background for ordinary points/lines. Set white for a white field. Does not supply the point/line colour. |
| `break_dist` | `None` | None retains numeric spacing. Positive finite scalar makes explicit intervals equally long; positive vector has len(at)-1 entries. Requires monotonic at covering both domain endpoints. Distances follow supplied tick order; changes legend geometry without changing the mapping. |
| `name` | `None` | Optional retained metadata; title controls the visible heading. Does not select a heatmap component. |
| `na_col` | `None` | None omits a continuous missing-value swatch; a colour adds it. Prefer color_mapping_legend(show_na=True) to reuse the mapping missing colour. For categorical legends add an explicit category or use the mapping factory. |
| `na_label` | `'NA'` | Plain text for the optional continuous missing-value swatch. |
| `tick_color` | `'#e6e6e6ff'` | Tick-band colour, independently of border and label colours. |
| `tick_width` | `None` | None or finite nonnegative band thickness in pt. Mutually exclusive with tick_thickness; painted marks remain inside the bar. |
| `label_format` | `None` | None selects honest automatic numeric precision. Otherwise a Python numeric format specifier, such as .2f or .1e, without braces. Explicit labels win. |
| `tick_thickness` | `None` | None uses six gradient steps; otherwise finite nonnegative thickness up to 246 steps out of the native 256-step bar. Mutually exclusive with tick_width. |
| `tick_positions` | `None` | None or 1–5 distinct numeric fractions in [0,1], each with at most three decimals. Continuous only; conflicts with at/break_dist. Labels derive from the unchanged full colour domain. |
| `discrete_palette` | `None` | Optional native palette name, e.g. Set1, Set2 or tab10, when discrete colours are omitted. Explicit colors/legend_gp colours win. |
| `kwargs` | Required / variadic | No additional Legend options; unknown names raise TypeError. |

## PackedLegends

```python
PackedLegends(*legends, direction='vertical', gap_mm=None, gap=None, row_gap=None, column_gap=None, max_width=None, max_height=None, list=None)
```

Create a measured pack retaining the supplied legend objects. Returns PackedLegends.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `legends` | Required / variadic | One or more Legend instances, in packing order. PackedLegends cannot be nested as a legend item; use its .legends tuple. |
| `direction` | `'vertical'` | vertical stacks keys then wraps into columns; horizontal places keys across then wraps into rows. Does not rotate an individual legend. |
| `gap_mm` | `None` | Finite nonnegative mm default clearance, 4 when both gap aliases are omitted. |
| `gap` | `None` | Alias for gap_mm; supplying both raises ValueError. |
| `row_gap` | `None` | None inherits gap_mm; otherwise finite nonnegative mm vertical clearance. |
| `column_gap` | `None` | None inherits gap_mm; otherwise finite nonnegative mm horizontal clearance. |
| `max_width` | `None` | None or positive finite total width bound in mm, including requested padding. Oversized categorical grids may reflow when nrow=None/ncol=1. Impossible bounds raise ValueError; categories are not dropped. |
| `max_height` | `None` | None or positive finite total height bound in mm, including requested padding. Vertical packs wrap to new columns. Impossible total bounds raise ValueError. |
| `list` | `None` | Optional list/tuple of Legend objects appended after positional legends. Useful for a dynamically assembled sequence. |

## packLegend

```python
packLegend(*legends, **kwargs)
```

Convenience factory returning PackedLegends.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `legends` | Required / variadic | One or more Legend instances, in packing order. PackedLegends cannot be nested as a legend item; use its .legends tuple. |
| `kwargs` | Required / variadic | Keyword settings of PackedLegends, including list, direction, gaps and bounds. |

## Legend.measure

```python
Legend.measure(self, *, dpi=300, unit='mm', font_family=None)
```

Return (width, height) including title/labels but without export padding.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` | `300` | Positive finite rendering DPI. Physical dimensions are nearly DPI-independent; font raster rounding can cause small differences. |
| `unit` | `'mm'` | mm, pt or px. |
| `font_family` | `None` | None resolves from text settings/default; otherwise one installed native family shared by the scene. |

## PackedLegends.measure

```python
PackedLegends.measure(self, *, dpi=300, unit='mm', font_family=None, padding_mm=2)
```

Return (width, height) for the complete pack, including requested padding.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `dpi` | `300` | Positive finite rendering DPI. |
| `unit` | `'mm'` | mm, pt or px. |
| `font_family` | `None` | None infers one shared family; incompatible legend families raise ValueError. |
| `padding_mm` | `2` | Finite nonnegative outer mm on every side; default 2. Zero matches legend_size(pack). |

## colorRamp2

```python
colorRamp2(breaks, colors, space='LAB', na_col='grey')
```

Return a continuous ColorMapping without normalizing input values.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `breaks` | Required / variadic | At least two finite strictly increasing numeric colour anchors. |
| `colors` | Required / variadic | One valid colour per anchor. |
| `space` | `'LAB'` | LAB by default; RGB is linear-light interpolation, sRGB interpolates channel values. |
| `na_col` | `'grey'` | Missing/nonfinite-value colour; default grey. |

## ColorMapping

```python
ColorMapping(breaks=None, colors=None, space='LAB', na_col=None, *, levels=None, name='', col_fun=None, full_col=None)
```

Create a continuous/categorical mapping, or copy a mapping with col_fun.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `breaks` | `None` | Continuous numeric anchor values; omitted for a categorical mapping or col_fun copy. |
| `colors` | `None` | Continuous colour sequence or insertion-ordered category-to-colour mapping. |
| `space` | `'LAB'` | LAB, RGB or sRGB for continuous interpolation. |
| `na_col` | `None` | None gives grey for a continuous mapping, white for a categorical mapping. A col_fun wrapper also uses white when omitted; pass it explicitly to retain another missing colour. |
| `levels` | `None` | Optional explicit nonempty unique categorical level order with matching colours. |
| `name` | `''` | Retained mapping name; factory legends use it as their default title. |
| `col_fun` | `None` | Existing ColorMapping to copy; conflicts with breaks/colors/levels/full_col. |
| `full_col` | `None` | Categorical full mapping including visible levels; supports mapping known levels outside the visible legend subset. |

## ColorMapping.__call__

```python
ColorMapping.__call__(self, values, *, bytes=False)
```

Return RGB colours with input shape plus a final length-3 colour axis. Unknown categorical levels raise ValueError; continuous values outside anchors saturate.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `values` | Required / variadic | Numeric array-like for continuous mapping; source level values or missing values for categorical mapping. |
| `bytes` | `False` | False returns floating RGB in [0,1]; True returns uint8 RGB in [0,255]. |

## color_mapping_legend

```python
color_mapping_legend(object, at=None, labels=None, title=None, show_na=False, na_label='NA', color_bar='continuous', **kwargs)
```

Return a Legend using the exact mapping colours. Categorical mappings always produce discrete keys.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | ColorMapping returned by ColorMapping/colorRamp2. |
| `at` | `None` | None uses mapping levels or rounded numeric ticks. Explicit values select/reorder levels; numeric values must be finite and inside the mapping domain. |
| `labels` | `None` | None derives labels; otherwise one printed label per selected value. |
| `title` | `None` | None uses mapping.name; string overrides it. |
| `show_na` | `False` | True appends a key in mapping.na_color. False omits it. |
| `na_label` | `'NA'` | Printed missing-value label. |
| `color_bar` | `'continuous'` | continuous or discrete for a numeric mapping. discrete samples colours at selected values without binning data. |
| `kwargs` | Required / variadic | Legend settings except colours supplied by the mapping. label_format also formats implicit numeric swatch labels. |

## map_to_colors

```python
map_to_colors(object, values, *, bytes=False, hex=False)
```

Return an RGB array, or a same-shape array of hex strings.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Continuous or categorical ColorMapping. |
| `values` | Required / variadic | Mapping input values; category errors and continuous saturation follow the mapping. |
| `bytes` | `False` | False floating RGB; True uint8 RGB, when hex=False. |
| `hex` | `False` | True returns hex strings and takes precedence over bytes. |

## legend_size

```python
legend_size(object, *, unit='mm', dpi=300)
```

Return (width, height) of a Legend or pack in the requested unit, without standalone export padding.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Legend or PackedLegends. |
| `unit` | `'mm'` | mm, pt or px. |
| `dpi` | `300` | Positive finite rendering DPI. |

## legend_body_size

```python
legend_body_size(object, *, unit='mm', dpi=300)
```

Return (width, height) of one legend body, including labels/missing key but excluding the title. This is wider/taller than the gradient rectangle alone.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | One Legend; a PackedLegends object is not accepted. |
| `unit` | `'mm'` | mm, pt or px. |
| `dpi` | `300` | Positive finite rendering DPI. |

## heatmap_legend_size

```python
heatmap_legend_size(object, *, unit='mm')
```

Return width_<unit>/height_<unit> dictionary enclosing matrix-side keys; zeros when none.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | One Heatmap/ClusterMapPlotter; prepares layout. Select a child before calling on a composition. |
| `unit` | `'mm'` | mm, pt or px, using the heatmap DPI. |

## annotation_legend_size

```python
annotation_legend_size(object, *, unit='mm')
```

Return width_<unit>/height_<unit> dictionary enclosing annotation keys; zeros when none.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | One Heatmap/ClusterMapPlotter, with attached annotation keys; prepares layout. |
| `unit` | `'mm'` | mm, pt or px, using the heatmap DPI. |

## draw_heatmap_legend

```python
draw_heatmap_legend(object, output_path=None, *, dpi=None, **kwargs)
```

Return PackedLegends for a single heatmap’s matrix-side keys, or None. Optional path also saves the pack.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | One heatmap; select a uniquely named child from HeatmapList first. |
| `output_path` | `None` | None or destination path-like. |
| `dpi` | `None` | None uses source heatmap DPI for a saved file; otherwise positive rendering DPI. |
| `kwargs` | Required / variadic | PackedLegends constructor settings for the returned pack. |

## draw_annotation_legend

```python
draw_annotation_legend(object, output_path=None, *, dpi=300, **kwargs)
```

Return PackedLegends for visible annotation keys, or None; optional path also saves.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Annotation collection/track or one heatmap. A collection uses its native annotation-only adapter. |
| `output_path` | `None` | None or destination path-like. |
| `dpi` | `300` | Positive rendering DPI for adapter/export. Returned pack save/measure methods have their own defaults. |
| `kwargs` | Required / variadic | PackedLegends constructor settings. |

## get_legend_param_list

```python
get_legend_param_list(object)
```

Return copied per-track dictionaries of explicit annotation legend settings, not every resolved default.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Annotation collection or supported track. |

## get_color_mapping_list

```python
get_color_mapping_list(object)
```

Return resolved colour mappings by track and data column. A complex drawing may have no inferable semantic key.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Annotation collection or supported track. |

## draw

```python
draw(obj, output_path=None, **kwargs)
```

Without a path return native SVG text for legend objects; with a path save then return the original supplied object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Legend/PackedLegends, or another supported native plot object. |
| `output_path` | `None` | None for SVG text; otherwise destination path-like. |
| `kwargs` | Required / variadic | With a path forwarded to save (fmt,dpi for legends). Legend draw without a path rejects nonempty kwargs. No viewport x/y/just interface. |

## Legend.save

```python
Legend.save(self, path, fmt=None, dpi=300)
```

Save a native figure and return None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | Required / variadic | Destination path-like; parent directories are created. |
| `fmt` | `None` | None infers filename suffix (default SVG without suffix); native svg/png/pdf and retained jpg/jpeg/tif/tiff formats. |
| `dpi` | `300` | Positive rendering DPI. Default 300; scripts explicitly use 160. Pixel/dimension budgets can reject large exports. |

## PackedLegends.save

```python
PackedLegends.save(self, path, fmt=None, dpi=300)
```

Save a native figure and return None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `path` | Required / variadic | Destination path-like; parent directories are created. |
| `fmt` | `None` | None infers filename suffix (default SVG without suffix); native svg/png/pdf and retained jpg/jpeg/tif/tiff formats. |
| `dpi` | `300` | Positive rendering DPI. Default 300; scripts explicitly use 160. Pixel/dimension budgets can reject large exports. |

## DrawingContext.rect

```python
DrawingContext.rect(self, x=0, y=0, width=1, height=1, fill='none', stroke='none', stroke_width=1)
```

Draw into the supplied key context; returns None. Origin is top-left; caller controls the mark footprint.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `0` | Normalized left coordinate. |
| `y` | `0` | Normalized top coordinate. |
| `width` | `1` | Normalized width. |
| `height` | `1` | Normalized height. |
| `fill` | `'none'` | Fill colour or none. |
| `stroke` | `'none'` | Outline colour or none. |
| `stroke_width` | `1` | Canvas pixel stroke width. |

## DrawingContext.text

```python
DrawingContext.text(self, text, x=0.5, y=0.5, fontsize=12, color='black', anchor='middle')
```

Draw into the supplied key context; returns None. Origin is top-left; caller controls the mark footprint.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | Required / variadic | Plain Unicode string. |
| `x` | `0.5` | Normalized horizontal anchor. |
| `y` | `0.5` | Normalized vertical centre. |
| `fontsize` | `12` | Canvas pixel font size. |
| `color` | `'black'` | Text colour. |
| `anchor` | `'middle'` | start, middle or end. |

## DrawingContext.line

```python
DrawingContext.line(self, x1, y1, x2, y2, color='black', width=1)
```

Draw into the supplied key context; returns None. Origin is top-left; caller controls the mark footprint.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x1` | Required / variadic | Normalized start x. |
| `y1` | Required / variadic | Normalized start y. |
| `x2` | Required / variadic | Normalized end x. |
| `y2` | Required / variadic | Normalized end y. |
| `color` | `'black'` | Line colour. |
| `width` | `1` | Canvas pixel stroke width. |

## DrawingContext.circle

```python
DrawingContext.circle(self, x=0.5, y=0.5, radius=0.05, fill='black')
```

Draw into the supplied key context; returns None. Origin is top-left; caller controls the mark footprint.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `x` | `0.5` | Normalized centre x. |
| `y` | `0.5` | Normalized centre y. |
| `radius` | `0.05` | Fraction of the smaller key-box dimension. |
| `fill` | `'black'` | Circle fill colour. |

## Heatmap and annotation legend controls

Set these on Heatmap before creating a HeatmapList. Attached HeatmapAnnotation uses show_legend and annotation_legend_param keyed by exact track name. Heatmap-level matching annotation parameters override track-level values.

| Heatmap option | Default | Contract |
|---|---|---|
| `show_heatmap_legend` | `True` | Boolean controlling only the automatic matrix key; explicit manual keys remain. |
| `heatmap_legend_side` | `'right'` | left, right, top or bottom. Numeric automatic keys follow the side unless direction is explicit. |
| `annotation_legend_side` | `None` | None inherits matrix-key side; otherwise left/right/top/bottom. |
| `heatmap_legend_param` | `None` | Keyword dictionary for color_mapping_legend. Mapping colours come from the heatmap and cannot be replaced through colors/col_fun here. |
| `annotation_legend_param` | `None` | Dictionary keyed by exact annotation name, each value a mapping-legend parameter dictionary. |
| `heatmap_legend_list` | `None` | None, list/tuple of Legend, or PackedLegends. Adds independent copied matrix-side legends in supplied order; empty lists add none. |
| `annotation_legend_list` | `None` | Same accepted types; adds annotation-side legends. Construct semantic keys explicitly for complex marks. |
| `merge_legends` | `False` | Boolean. True moves annotation keys to heatmap_legend_side. It retains individual directions and distinct mappings. Set consistently on child heatmaps for one composed region. |
| `legend_max_width_mm` | `None` | None or positive total pack-width budget. Automatic top/bottom scenes default to at least 60 mm or body width. |
| `legend_max_height_mm` | `None` | None or positive total pack-height budget. Automatic left/right scenes default to at least 60 mm or body height. |

## Public state, ownership and limitations

| Object / attribute | Meaning |
|---|---|
| `Legend.at`, `labels`, `colors`, `col_fun` | Stored tick/key configuration. Constructor copies outer label/colour sequences; the continuous mapping object is retained. Treat objects as configured values rather than mutating prepared state. |
| `Legend.title`, `direction`, `type`, `graphics`, graphical/geometry attributes | Validated or retained constructor settings; no public cached node/gradient model is promised. Use measure/size/export functions. |
| `PackedLegends.legends` | Tuple retaining supplied Legend objects. The pack may create layout copies to reflow categories, leaving their original ncol/nrow intact. |
| `PackedLegends.direction`, gaps, bounds | Physical arrangement settings. Individual key direction remains separate. |
| `ColorMapping.breaks`, `colors`, `levels`, `name`, `is_categorical`, `na_color` | Mapping state. Continuous colors are float RGB anchors; categorical levels retain explicit/insertion order. Missing colour is stored on a 0–255 RGB scale. |
| `DrawingContext.x`, `y`, `width`, `height`, `sink` | Supplied pixel box and native sink. Prefer normalized methods; a callback is responsible for staying within its box. Context coordinates increase right/down. |
| Notebook SVG representation | Legend and pack return SVG through their native representation methods. Standalone export uses a white field and 2 mm padding on each side. |

Close numeric labels use additional text lanes at the true tick coordinate. No leader-line displacement is applied. Strictly decreasing ticks reverse presentation; nonmonotonic tick selections retain ordinary numeric coordinates. Weighted interval spacing is explicit piecewise geometry and must be disclosed.

Legend grouping follows assigned sides. Merged automatic order follows native top-track, matrix, lower/side-track ordering; it does not reproduce a separate orientation-dependent grouping policy. In aligned compositions, complete identical legend state is deduplicated, while matching titles with different domains remain separate. Independent composition layout retains child legend areas.

Text is plain Unicode with whole-label graphical parameters. Inline mixed-format HTML/Markdown, a mathematical expression parser and arbitrary viewport placement are not implemented. Use native standalone exports and custom glyph callbacks where appropriate. Segmented lines are drawn by callbacks; legend_gp does not accept lty.

Measurement may prepare source heatmaps. Extraction uses a single child’s own configuration, rather than a complete composed legend region. Visibility of simple-track legends is controlled by show_legend; custom semantic keys are opt-in. None is returned by extraction when the requested group is empty.

Invalid formats, out-of-domain numeric legend breaks, incompatible font families, impossible physical bounds and oversized export canvases raise errors. Legend exports are limited to 20 million pixels and 10000 pixels in either dimension. The chapter scripts use fixed-seed synthetic values and no external resources.
