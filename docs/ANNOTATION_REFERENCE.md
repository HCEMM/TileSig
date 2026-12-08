# Annotation function reference

This reference describes the current `tilesig` import used by TileSig. Signatures below are read from the installed source when the guide is generated. NATIVE_DEFAULT in a displayed signature denotes an omitted native sentinel, not a keyword value to copy into a call. Python values are used throughout: millimetres and points are ordinary numbers, selectors are zero-based or source-ID based, and graphical parameters are explicit dictionaries.

## Inputs, identities and units

An annotation has observations along one matrix axis. A Series/DataFrame index supplies source IDs; a list or ndarray is positional and binds to the original input axis. Modern multiseries/distribution classes have items in rows and series/replicates in columns. The `anno_boxplot` factory is an exception: column-oriented DataFrame/2D-array input has replicates in rows and items in columns, and is transposed internally; row-oriented factory input and the direct class retain item rows. Series of sample arrays and nested lists contain one distribution per item in either orientation. A per-item sample vector is distinct from a collection of several annotation bands. Empty or matrix-derived tracks may omit explicit x and read the owning heatmap; standalone export needs a resolvable observation count.

| Quantity | Unit / contract |
|---|---|
| Collection `simple_anno_size`, `annotation_width`, `annotation_height`, `width`, `height`, `gap` | Physical millimetres; not the same as direct track height |
| Simple-cell gp/pt_gp `lwd`, bar gp `lwd`, mark leader `lwd` | Physical points in these native paths |
| Modern track `height`, direct `fontsize`, explicit marker `radius`, ordinary modern gp `lwd`, line `linewidth` | Native canvas pixels, subject to the physical stroke exceptions in this table |
| Modern row-track `width` | Positive millimetres, where accepted; conflicts with native height |
| `gp['fontsize']`, collection name gp font sizes, TextBox font sizes | Points |
| `size` for point/boxplot markers, `pt_size` for simple-cell markers | Positive millimetres, unless a class-specific table says otherwise |
| Mark/link spacing, text-box max_width, group-box link_width/gap | Millimetres |
| TextBox padding, text_space, line_space; axis gp lwd; explicitly sized link-panel gp lwd | Points; unsized legacy link-panel lwd remains canvas pixels |
| Bar width, box width, annotation text location/justification | Fractions of the relevant item slot/band |
| AnnotationPanel geometry, indices | Canvas pixels; zero-based displayed positions; source IDs remain in names |

Per-item graphical style vectors follow source identities on supported modern tracks. For a multiseries point/line/bar track, series styles describe series rather than individual observations. Block styles follow displayed blocks. Text gp supports col, fontsize, fontface and a scalar fontfamily; shape/line gp uses the accepted subset of col/fill/lwd. Unknown modern track keywords raise TypeError. A collection intentionally accepts named data tracks through **tracks, so a misspelled collection keyword can create an unintended data track.

Colour values follow native Matplotlib-compatible colour parsing. Common font faces are plain/normal, bold, italic/oblique and bold.italic, including their native numeric equivalents. Native pch symbols include 0–6 and 15–25; names include circle, square, triangle, diamond, plus and cross. Symbols 21–25 allow separate fill and outline. A short style vector cycles rather than creating new observations.

## Create a collection and attach it

```python
HeatmapAnnotation(df=None, col=None, which='column', side=None, na_col='grey', show_legend=True, show_annotation_name=True, border=False, annotation_name_gp=None, annotation_name_rot=None, annotation_name_offset=1, annotation_legend_param=None, simple_anno_size=None, annotation_height=None, annotation_width=None, gap=None, annotation_label=None, annotation_name_side=None, height=None, width=None, gp=None, annotation_name_align=False, discrete_palette=None, **tracks)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `col` | `None` | Continuous ColorMapping or categorical colour dictionary; collection form maps track names to mappings. |
| `which` | `'column'` | row or column; orientation must agree with side and attached axis. |
| `side` | `None` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `na_col` | `'grey'` | Colour for missing simple-cell values; independent of a category legend. |
| `show_legend` | `True` | Boolean or collection-specific per-track sequence/name mapping; explicit bar legends default off. |
| `show_annotation_name` | `True` | Boolean, per-track sequence or name mapping controlling printed headings. |
| `border` | `False` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `annotation_name_gp` | `None` | Heading col/fontsize(pt)/fontface/fontfamily dictionary; vectors address tracks. |
| `annotation_name_rot` | `None` | Finite heading rotation in degrees; scalar or track-wise vector. |
| `annotation_name_offset` | `1` | Finite nonnegative heading offset in millimetres. |
| `annotation_legend_param` | `None` | Known track-name to legend-keyword dictionary mapping. |
| `simple_anno_size` | `None` | Positive mm thickness for simple bands; not a point/distribution band-size override. |
| `annotation_height` | `None` | Column collection per-track mm sizes, scalar/sequence/name mapping; incompatible with row orientation. |
| `annotation_width` | `None` | Row collection per-track mm sizes, scalar/sequence/name mapping; incompatible with column orientation. |
| `gap` | `None` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `annotation_label` | `None` | Printed headings as scalar, sequence or track-name mapping; internal track names remain stable. |
| `annotation_name_side` | `None` | Row headings top/bottom; column headings left/right, scalar or per-track values. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `width` | `None` | Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `annotation_name_align` | `False` | Boolean; align the name positions of the active tracks in a collection. |
| `discrete_palette` | `None` | Native named/list palette for unmapped simple categories; explicit category mappings remain preferable for stable meaning. |

Returns a list-like HeatmapAnnotation containing annotation objects. df columns precede named tracks. A named track value can be data or an existing AnnotationBase-derived object. The collection makes attachment copies, but explicit copying operations should be used when editing independent reusable objects. The collection's which property is row or column. Its contained objects expose df (when data-backed), side, label, height and fontsize. Changing an internal attribute after layout is not a cache-invalidation interface; reconstruct or use the documented copying operation.

show_legend, border and show_annotation_name support the stated scalar/vector/name-mapping controls. Missing keys in named mappings retain the appropriate per-track default. An explicit collection NA colour overrides contained simple mappings on copied objects; the visible default does not unnecessarily overwrite an existing track's own explicit NA mapping. annotation_legend_param must map known track names to dictionaries.

```python
rowAnnotation(df=None, col=None, **kwargs)
```

```python
columnAnnotation(df=None, col=None, **kwargs)
```

These return HeatmapAnnotation with the corresponding orientation. They accept the collection parameters above, excluding a duplicate which argument. Default collection sides are left for rows and top for columns; attachment selects the requested compatible heatmap side. Use Heatmap(..., left_annotation=..., top_annotation=...) or attach_annotation.

```python
HeatmapAnnotation.save(self, path, fmt=None, dpi=300, length_mm=180)
```

save(path,fmt=None,dpi=300,length_mm=180) writes a standalone PNG/SVG/PDF and returns None. length_mm is the along-axis length, not band thickness. The output directory must exist. draw_annotation without a path returns SVG. `_repr_svg_` supplies notebook display; private `_as_plot` is not a separate public plotting contract. Collections support ordinary list inspection; explicit annotation operations below return independent copies.

## Shared modern track options

The following options are accepted through **kwargs by the modern _Track-based annotation families. Family tables add or constrain them. Shared defaults also have these family overrides: TextAnnotation, MarkAnnotation and one-argument TextboxAnnotation use color="black"; JoyplotAnnotation uses color="black" and border=False; NumericAnnotation and item SummaryAnnotation use axis=False, border=False and extend=0. Explicit caller values take precedence. For example, a specialised mark/textbox can intentionally reject the ordinary item-text location controls; accepting **kwargs does not mean every inherited combination has meaningful geometry.

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `side` | `None` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `which` | `None` | row or column; orientation must agree with side and attached axis. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |
| `color` | `'#4682b4'` | Base drawing colour used when a relevant gp col/fill is not supplied. |
| `border` | `False` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `axis` | `False` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `axis_param` | `None` | Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `width` | `None` | Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported. |

Modern track objects provide draw(f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer) for the native renderer. Coordinates are pixels; bounds are displayed half-open index intervals; direction is up/down/left/right. Users normally attach tracks instead of invoking draw directly. Drawing reads the resolved owning heatmap and can run repeatedly across formats. resolved_fontsize(renderer) returns the resolved canvas font size; axis_padding(renderer) returns a side-to-pixel-clearance mapping for native layout. These are renderer-integration methods and do not create a separate export. The owned input representation is df, with one row per item; do not interpret its display order as a persistent source ordering after drawing. Use copying operations for subsetting/renaming.

## Simple colour cells and overlays

```python
anno_simple(x, col=None, *, which='column', gp=None, pch=None, pt_size=2, pt_gp=None, na_col='#BEBEBE', **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `col` | `None` | Continuous ColorMapping or categorical colour dictionary; collection form maps track names to mappings. |
| `which` | `'column'` | row or column; orientation must agree with side and attached axis. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `pch` | `None` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `pt_size` | `2` | Positive physical mm marker size for simple-cell overlays. |
| `pt_gp` | `None` | Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract. |
| `na_col` | `'#BEBEBE'` | Colour for missing simple-cell values; independent of a category legend. |

Returns ColorAnnotation for numeric data with a continuous mapping, or SimpleAnnotation for categorical input/dictionaries. Matrix columns share the supplied mapping. Allowed extra options are side, height, fontsize, label, border, element_border, element_border_color, element_border_width and cmap; simple_anno_size and row-only width provide physical size aliases. The latter conflict with each other or native height. pch may contain missing entries. pt_gp accepts col/fill/lwd; gp accepts cell-border col/lwd. Graphical IDs are bound before later reordering.

```python
SimpleAnnotation(df=None, colors=None, cmap='auto', **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `cmap` | `'auto'` | Native named/list categorical palette fallback for unmapped levels. |
| `side` | `'top'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |

```python
ColorAnnotation(df, color_mappings=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `df` | Required | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `color_mappings` | `None` | ColourAnnotation column-name to continuous ColorMapping inputs. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `cmap` | `'auto'` | Native named/list categorical palette fallback for unmapped levels. |
| `side` | `'top'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |

The lower-level SimpleAnnotation stores df, colors, cmap and cell/band-border attributes; ColorAnnotation adds color_mappings keyed by data column. Their base keywords include side, height, fontsize and label; the simple-cell border options are listed above. These retained low-level constructors can have more permissive keyword forwarding than anno_simple; do not rely on unrecognised arguments having an effect. Use the explicit factory for new examples. Mapping objects describe legends and value colours; a symbol overlay does not automatically create a legend entry for every symbol.

## Empty bands and group blocks

```python
anno_empty(*args, zoom=False, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `zoom` | `False` | Boolean; empty bands equalise their displayed slice panels and reserve 35 percent for correspondence lines. |

EmptyAnnotation returns an empty modern track. x can supply item count/IDs; omitted x can resolve through the owning matrix. zoom=True uses 35% of band depth for correspondence lines and equalises the slice panels. It does not equalise the heatmap slices or aggregate data. Standalone drawing of a completely data-free collection needs explicit resolvable items.

```python
anno_block(groups=None, *, n=None, align_to=None, labels=None, colors=None, panel_fun=None, labels_gp=None, labels_rot=None, labels_offset=0.5, labels_just='center', **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `groups` | `None` | Group vector/Series; omitted block groups use displayed slices. Grouped text uses align_to instead. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `align_to` | `None` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `labels` | `None` | Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `panel_fun` | `None` | Callable(AnnotationPanel) appending portable drawing primitives; return value ignored. |
| `labels_gp` | `None` | Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily. |
| `labels_rot` | `None` | Finite family-specific label rotation in degrees; axis/mark/block conventions described per section. |
| `labels_offset` | `0.5` | Block: cross-band fraction. Numeric labels: nonnegative millimetres. |
| `labels_just` | `'center'` | Named or local text justification for block labels. |

Returns BlockAnnotation. groups is a vector/Series or omitted for slice mode. n gives the positional axis length; align_to is an alternative non-overlapping ID/index group mapping. colors is a group-colour mapping; gp fill/col/lwd can cycle by displayed block. labels is a mapping, a sequence, False to suppress, or None for group labels. panel_fun replaces the default block drawing. labels_gp accepts col/fontsize/fontface; labels_rot is counterclockwise degrees. labels_offset is a band fraction and labels_just accepts named/local justification. Conflicting group inputs and invalid callback values raise errors. Disjoint runs and split boundaries create separate blocks.

## Local image tracks

```python
anno_image(image, *, space=0, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `image` | Required | One local path/Pillow image per item; missing entries reserve blank image slots. |
| `space` | `0` | Image margins in mm: scalar or top/right/bottom/left four-vector, nonnegative. |

Returns ImageAnnotation. Each item is a local path, a Pillow image or a missing entry; data-backed inputs preserve item IDs. Local images are decoded and embedded as PNG, preserving aspect ratio. No remote fetch or source-format pass-through occurs. space is a nonnegative scalar or four edge margins in millimetres (top/right/bottom/left). Margins leaving no positive drawable size raise ValueError when drawn. The image object's pixels are not a numerical matrix colour mapping.

## Points and connected trends

```python
anno_points(x, *, ylim=None, radius=None, size=2, pch=16, extend=0.05, axis=True, border=True, background=False, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `radius` | `None` | Points: nonnegative canvas-pixel marker radius overriding size. |
| `size` | `2` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pch` | `16` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `extend` | `0.05` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `background` | `False` | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |

Returns PointsAnnotation. Numeric matrix columns are series; all use the same range. Nonfinite values are omitted, coordinates are clipped to the final range after extend padding. Set extend=0 for exact explicit endpoints. size is the marker diameter in mm; radius is the retained pixel override. The object exposes ylim, radius, size_mm, extend, pch, background, gp and axis_param. Scalar radius zero is allowed; size must be positive.

```python
anno_lines(x, *, linewidth=1, add_points=None, smooth=False, pt_gp=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `linewidth` | `1` | Native canvas-pixel line width; gp lwd can supply the relevant vector of line styles. |
| `add_points` | `None` | Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted. |
| `smooth` | `False` | Boolean selecting the native local quadratic fit; does not imply error bars or a new input dataset. |
| `pt_gp` | `None` | Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `radius` | `None` | Points: nonnegative canvas-pixel marker radius overriding size. |
| `size` | `2` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pch` | `16` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `extend` | `0.05` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `background` | `False` | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |

Returns LinesAnnotation, inheriting point options including ylim, marker size, pch, extend, axis and background, plus the shared track options. linewidth is native pixels. gp lwd can supply series line widths; pt_gp supplies point col/fill/lwd independently. smooth is boolean; add_points defaults to the value of smooth when omitted. Smoothing fits 100 evaluation points per eligible finite run with direct local quadratic weighted fits and a 0.75 neighbourhood. Missing and slice gaps remain breaks. It is not an uncertainty estimator.

```python
row_anno_points(x, **kwargs)
```

```python
row_anno_histogram(x, **kwargs)
```

```python
row_anno_density(x, **kwargs)
```

```python
row_anno_text(x, **kwargs)
```

These return the corresponding modern track with which='row'. Their **kwargs follow the relevant factory below/above; supplying a duplicate which is an error. Other row tracks can be created with which='row' directly.

## Bars, stacks and sample boxes

```python
anno_barplot(x=None, **kwargs)
```

```python
StackedBarAnnotation(x, *, colors=None, beside=False, bar_width=0.6, ylim=None, baseline=0, border=True, show_values=False, show_legend=False, background_color=NATIVE_DEFAULT, axis=True, axis_param=None, which=None, gp=None, item_colors=None, numbers_format=None, add_numbers=None, attach=None, extend=None, numbers_gp=None, numbers_rot=None, numbers_offset=None, background=NATIVE_DEFAULT, width=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `colors` | `None` | Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping. |
| `beside` | `False` | Boolean: matrix bar components adjacent instead of stacked. |
| `bar_width` | `0.6` | Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `baseline` | `0` | Bars: finite scalar, min or max. Multicomponent stacked bars require zero baseline. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `show_values` | `False` | Retained value-label flag; explicit add_numbers controls bar labels when supplied. |
| `show_legend` | `False` | Boolean or collection-specific per-track sequence/name mapping; explicit bar legends default off. |
| `background_color` | Not supplied (native default) | Bar background colour/alias; an omitted sentinel preserves the native default. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `axis_param` | `None` | Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides. |
| `which` | `None` | row or column; orientation must agree with side and attached axis. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `item_colors` | `None` | Source-ID-bound colours for single-series bars; rejected for several component columns. |
| `numbers_format` | `None` | Bar scalar callable(value) or Python format specification string. |
| `add_numbers` | `None` | Optional explicit boolean selecting bar value labels. |
| `attach` | `None` | Boolean selecting attached beside-bar geometry; retained native default when omitted. |
| `extend` | `None` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `numbers_gp` | `None` | Bar number col/fontsize(pt)/fontface/fontfamily dictionary. |
| `numbers_rot` | `None` | Finite bar-number rotation in degrees. |
| `numbers_offset` | `None` | Explicit nonnegative mm offset from the endpoint; omitted styled labels fit within the band. Explicit zero preserves endpoint centring. |
| `background` | Not supplied (native default) | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |
| `width` | `None` | Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported. |

With explicit x, returns StackedBarAnnotation. x is numeric item-by-component data. Exposed attributes include df, gp, colors, beside, baseline, bar_width, axis_param, numbers_format, numbers_gp and item_colors when specified. colours can be a scalar, sequence or component mapping; item_colors applies to one series and binds source IDs. A stack with several components uses the native signed zero-baseline accumulation. baseline is numeric or min/max; nonzero/min/max baselines require a compatible single-series or beside path. Beside/stack geometry, attach spacing, extension, backgrounds and numbers are independent controls. show_legend is explicit and off by default. background/background_color are aliases with conflict checking; a boolean True enables grid background.

Additional supported kwargs for this data-driven constructor are side, height, fontsize and label; all other kwargs raise TypeError. Unlike collection height, native height is canvas pixels. Width is positive mm for row orientation and conflicts with native height. numbers_gp accepts text styles; numbers_offset is mm; numbers_rot is degrees. numbers_format is a scalar formatter or a format specification; add_numbers selects number display and supersedes show_values when explicit.

Styled bar numbers with omitted numbers_offset are fitted to the annotation band so extreme values do not enter the heatmap or row labels. Labels too wide for that band raise ValueError; enlarge the band or shorten the format. An explicitly supplied numbers_offset, including zero, retains endpoint-centred offset geometry.

Explicit bar extend pads inferred or explicit ylim. A baseline at a range extreme gives one-sided padding; an interior baseline pads both sides. A recognised zero-baseline proportion stack retains the 0..1 range.

With x=None, anno_barplot retains the older matrix-derived ExpressionAnnotation path. It accepts side, height, fontsize, label, plot_color, background_color, ylim, force_zero, show_border, border_color, border_width, element_border, agg and show_values. Data-driven controls such as beside require explicit x. This path defaults force_zero=True and show_values=False; its retained summary/geometry settings are distinct from the data-driven bar class.

```python
anno_boxplot(x=None, **kwargs)
```

```python
DistributionBoxplotAnnotation(x=None, *, ylim=None, box_color='#cccccc', whisker_color='#222222', outlier_color='#222222', width_frac=None, show_outliers=None, outlier_radius=1.5, extend=0.05, axis=True, border=True, outline=None, box_width=None, add_points=False, pch=None, size=None, pt_gp=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `box_color` | `'#cccccc'` | Default numeric box fill; gp fill can override in the modern sample path. |
| `whisker_color` | `'#222222'` | Default box/whisker stroke colour. |
| `outlier_color` | `'#222222'` | Default colour for unstyled outlier points. |
| `width_frac` | `None` | Positive box width as a fraction of an item slot, at most 1. |
| `show_outliers` | `None` | Boolean selecting displayed outlier observations; outline is the explicit alias. |
| `outlier_radius` | `1.5` | Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes. |
| `extend` | `0.05` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `outline` | `None` | Boxplot alias for show_outliers, never both; slice summary forwards outlier visibility. |
| `box_width` | `None` | Modern boxplot alias for width_frac; slice-summary box fraction directly. |
| `add_points` | `False` | Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted. |
| `pch` | `None` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `size` | `None` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pt_gp` | `None` | Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract. |

anno_boxplot always returns DistributionBoxplotAnnotation. Input may be an item-indexed Series of sample arrays, a replicate matrix or nested sample vectors. For the factory, a row annotation takes item rows/replicate columns; a column annotation takes replicate rows/item columns for DataFrame or 2D-array input. The direct DistributionBoxplotAnnotation class always takes item rows. Exposed fields include ylim, width_frac, box_color, whisker_color, outlier_color, show_outliers, outlier_radius, add_points and pt_gp. Native quartiles use Tukey hinges; whiskers stop at the furthest samples within 1.5 IQR and outliers are outside. Nonfinite samples are removed.

outline aliases show_outliers; box_width aliases width_frac. Duplicate spellings raise TypeError. A hidden-outlier view can infer its scale from whiskers; an explicit ylim supplies the base range, with extend padding applied afterwards. add_points uses a deterministic evenly spaced placement within each item slot. pch/size/pt_gp style sample/outlier points. A direct outlier_radius is canvas pixels; styled size is positive mm. Shape gp fill/col/lwd is native, with lwd in canvas pixels.

With x=None, DistributionBoxplotAnnotation resolves samples from the owning matrix. Standalone export therefore needs explicit data. The separately exported BoxplotAnnotation is a retained lower-level class, not the return type of this factory. Prefer explicit x with the orientation contract above.

## Histograms and density profiles

```python
anno_histogram(x, *, bins=10, n_breaks=None, xlim=None, breaks=None, right=False, include_lowest=True, axis=True, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `bins` | `10` | Positive equal-width histogram bin count when explicit boundaries are omitted. |
| `n_breaks` | `None` | Histogram boundary count; creates n_breaks-1 bins and takes precedence over bins. |
| `xlim` | `None` | Increasing finite sample/support range; None infers the family sample domain. |
| `breaks` | `None` | Increasing finite explicit histogram boundary vector, length at least two. |
| `right` | `False` | Boolean histogram closed-side convention; False uses left-closed bins. |
| `include_lowest` | `True` | With right=True, include the first lower edge. With right=False, the final upper edge is always included and this flag has no effect. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |

Returns HistogramAnnotation. bins is an equal-width bin count. n_breaks selects the number of boundaries, resulting in n_breaks-1 bins. Explicit breaks is an increasing finite boundary vector and controls the range. right=False uses NumPy-style left-closed bins, with the last bin also including the upper edge; include_lowest does not change this path. right=True uses right-closed bins and include_lowest selects inclusion of the first lower edge. histogram_data(values) returns {'breaks': ndarray, 'counts': integer ndarray}, with rows following the supplied item order. Samples outside the range or nonfinite values do not enter a bin.

```python
anno_density(x, *, xlim=None, type='lines', bandwidth=None, axis=True, border=True, max_density=None, heatmap_colors=None, joyplot_scale=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `xlim` | `None` | Increasing finite sample/support range; None infers the family sample domain. |
| `type` | `'lines'` | Density encoding: lines, violin or heatmap. |
| `bandwidth` | `None` | Positive KDE factor for varying samples; singleton/constant fallback sigma in data units. None uses the native rule. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `max_density` | `None` | Positive fixed reference maximum for density amplitude; None resolves across supplied items. |
| `heatmap_colors` | `None` | Density-strip palette sequence containing at least two colours. |
| `joyplot_scale` | `None` | Positive density-lines amplitude multiplier; non-line modes only permit omitted/1. |

Returns DensityAnnotation. type is lines/violin/heatmap. KDE uses 64 shared support points. bandwidth is positive; for variable samples it is the SciPy KDE bandwidth factor, while singleton/constant fallback uses it as sigma in data units (default 5% of common range). max_density is a positive common amplitude scale; heatmap_colors needs at least two colours. joyplot_scale is a positive native line amplitude multiplier and conflicts with non-line types unless equal to one. gp describes the appropriate line/fill/outline; support and axis are shared across items.

```python
anno_joyplot(x, *, scale=2, transparency=0.6, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `scale` | `2` | Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain. |
| `transparency` | `0.6` | Joyplot transparent fraction in [0,1]; native opacity is 1 minus this value. |
| `xlim` | `None` | Increasing finite sample/support range; None infers the family sample domain. |
| `type` | `'lines'` | Density encoding: lines, violin or heatmap. |
| `bandwidth` | `None` | Positive KDE factor for varying samples; singleton/constant fallback sigma in data units. None uses the native rule. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `False` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `max_density` | `None` | Positive fixed reference maximum for density amplitude; None resolves across supplied items. |
| `heatmap_colors` | `None` | Density-strip palette sequence containing at least two colours. |

Returns JoyplotAnnotation, inheriting density and shared track options. scale must be positive. transparency lies in [0,1] and fill opacity is 1-transparency. The default line density mode becomes filled overlapping ridges clipped to each displayed slice. Inherited filled/heatmap type modes use their own non-ridge rendering. Use scale here, not joyplot_scale. The object exposes scale and transparency in addition to density fields.

## Horizon traces, text and labelled numbers

```python
anno_horizon(x, *, bands=None, positive='#b2182b', negative='#2166ac', n_slice=None, slice_size=None, normalize=False, negative_from_top=False, gap=0, gp=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `bands` | `None` | Horizon fold count, integer 1-4096, default 3; conflicts with a different n_slice. |
| `positive` | `'#b2182b'` | Default positive horizon-band colour. |
| `negative` | `'#2166ac'` | Default negative horizon-band colour. |
| `n_slice` | `None` | Horizon alias for bands; positive integer, at most 4096. |
| `slice_size` | `None` | Positive horizon amplitude units per fold, after optional normalisation; fold budget remains enforced. |
| `normalize` | `False` | Boolean; horizon traces divide each item by its own finite absolute maximum. |
| `negative_from_top` | `False` | Boolean; flips the vertical origin of negative horizon folds. |
| `gap` | `0` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |

Returns HorizonAnnotation. x holds an ordered numeric trace per item. bands defaults to three and n_slice aliases it; supported counts are integers 1–4096. slice_size is a positive data-unit amplitude per fold, after optional normalisation. normalize=True scales each finite item by its absolute maximum. negative_from_top flips negative folded bands. gap is a nonnegative physical mm item-slot separation and must leave positive drawable slot width. gp may add pos_fill/neg_fill to the common drawing properties. Explicit fold counts beyond 4096 raise errors. This native geometry draws sample tiles; it does not interpolate an external area-chart engine.

```python
anno_text(x, *, rot=0, just=None, offset=None, location=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |
| `just` | `None` | Named text justification (left/right/top/bottom/centre/center) or two-number local pair. |
| `offset` | `None` | Older anno_text location alias; explicit location wins. |
| `location` | `None` | Finite cross-band fraction, row left-to-right / column bottom-to-top; caller reserves overflow space. |

Returns TextAnnotation. Exposes rot, just, location, gp and its data-backed df. rot is clockwise canvas degrees. location is a finite cross-band fraction; left-to-right for row tracks and bottom-to-top for columns. It can extend outside [0,1], so callers must reserve suitable geometry. just accepts left/right/bottom/top/center/centre or a two-number local justification pair. offset is an older alias; explicit location wins. Specialised mark/textbox tracks can reject these ordinary location controls. Text is XML escaped.

```python
anno_numeric(x, *, rg=None, formatter=None, x_convert=None, labels_gp=None, labels_format=None, labels_offset=None, bg_gp=None, bar_width=None, round_corners=None, r=None, align_to=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `rg` | `None` | Increasing finite bar range in original data units; x_convert also transforms these endpoints. |
| `formatter` | `None` | Callable(scalar) returning display text; conflicts with vector labels_format. |
| `x_convert` | `None` | Callable(private numeric vector) returning same-length finite numeric bar values; labels retain original values. |
| `labels_gp` | `None` | Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily. |
| `labels_format` | `None` | Callable(private numeric vector) returning same-length label sequence; conflicts with formatter. |
| `labels_offset` | `None` | Block: cross-band fraction. Numeric labels: nonnegative millimetres. |
| `bg_gp` | `None` | Numeric-bar background fill/col/lwd dictionary; shape stroke uses the native family unit. |
| `bar_width` | `None` | Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry. |
| `round_corners` | `None` | Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless. |
| `r` | `None` | Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5]. |
| `align_to` | `None` | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `radius` | `None` | Points: nonnegative canvas-pixel marker radius overriding size. |
| `size` | `2` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pch` | `16` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `extend` | `0` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `False` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `False` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `background` | `False` | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |

Returns NumericAnnotation, normally axis=False/border=False/extend=0. It inherits ordinary point/shared options only where its bar geometry can honour them. The public controls are rg, formatter, x_convert, labels_gp, labels_format, labels_offset, bg_gp, bar_width, round_corners, r and align_to. rg specifies the original data domain; x_convert transforms both values and rg endpoints; labels_offset and r are mm; bar_width is in (0,1]. labels_gp accepts col/fontsize/fontface; bg_gp accepts fill/col/lwd. formatter is scalar; labels_format and x_convert are vector functions receiving private vectors of item means. Formatting uses original values, conversion controls bar length. align_to accepts left/right/numeric zero. Transformed/aligned geometry conflicts with inherited point axis/background. The specialised SummaryAnnotation rejects inappropriate numeric-only controls.

## Custom item drawing, selected marks and linked groups

```python
anno_customize(x=None, *, panel_fun: 'Callable' = None, graphics=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `panel_fun` | `None` | Callable(AnnotationPanel) appending portable drawing primitives; return value ignored. |
| `graphics` | `None` | Category-to-callable drawing mapping; conflicts with panel_fun. Keys must be hashable. |

Returns CustomAnnotation. Choose callable panel_fun or graphics, never both. graphics maps hashable scalar category values to callables; unmatched categories draw nothing. Callback return values are ignored: drawing is written through the context/sink. Keep numerical preparation and mutable state outside the renderer where possible. These runtime callables must remain available when repeating an export; they are not a portable JSON/YAML program.

```python
AnnotationPanel(sink: 'object', x: 'float', y: 'float', width: 'float', height: 'float', indices: 'tuple', names: 'tuple', values: 'tuple', direction: 'str', fontsize: 'float', group: 'object' = None, fontfamily: 'str' = 'Arial') -> None
```

```python
AnnotationPanel.rect(self, fill='none', stroke='none', stroke_width=1)
```

```python
AnnotationPanel.text(self, text, color='#222222')
```

```python
AnnotationPanel.line(self, x1, y1, x2, y2, color='#222222', width=1)
```

AnnotationPanel fields are sink, x, y, width, height, indices, names, values, direction, fontsize, group and fontfamily. Rectangles are pixels; indices are zero-based displayed indices; names are source IDs. It is a frozen context structure, not an owner of the original matrix. group is supplied where the annotation represents a group; ordinary per-item panels may leave it None.

rect(fill='none',stroke='none',stroke_width=1) draws the complete panel. text(text,color='#222222') centres escaped text with context font size/family. line(x1,y1,x2,y2,color='#222222',width=1) takes absolute canvas endpoints. These helpers return None; font/stroke dimensions are canvas pixels. sink.write allows only the native sink's portable primitive subset when all formats are required.

```python
anno_mark(at, labels, *, n=None, avoid_overlap=True, labels_gp=None, lines_gp=None, link_gp=None, labels_rot=None, padding=1, link_width=5, link_height=None, extend=0, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `at` | Required | Mark source IDs or zero-based integer positions; axis tick vector in measurement units. |
| `labels` | Required | Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `avoid_overlap` | `True` | Boolean bounded alignment for mark labels; sufficient physical space is still required. |
| `labels_gp` | `None` | Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily. |
| `lines_gp` | `None` | Retained mark leader col/lwd dictionary, used as fallback when link_gp omitted. |
| `link_gp` | `None` | Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels. |
| `labels_rot` | `None` | Finite family-specific label rotation in degrees; axis/mark/block conventions described per section. |
| `padding` | `1` | Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values. |
| `link_width` | `5` | Nonnegative mm correspondence depth for row link/grouped notes and mark leaders. |
| `link_height` | `None` | Nonnegative mm correspondence depth for column links/marks; rows use link_width. |
| `extend` | `0` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |

Returns MarkAnnotation, exposing avoid_overlap, padding, extend, link_width/link_height, labels_rot, lines_gp/link_gp and the inherited text fields. at/labels must have equal lengths and unique positions. Named at binds IDs; all-integer at requires n. labels_gp selects text style. link_gp supersedes the lines_gp fallback. labels_rot uses counterclockwise degrees; explicit inherited rot uses clockwise canvas degrees when labels_rot is absent. padding, link dimensions and extend are nonnegative mm. Label alignment is bounded; callers remain responsible for sufficient band/axis space.

```python
anno_link(align_to, *, n=None, panel_fun=None, size=None, gap=None, link_width=None, link_gp=None, link_height=None, extend=None, internal_line=None, **kwargs)
```

```python
anno_zoom(align_to, *, n=None, panel_fun=None, size=None, gap=None, link_width=None, link_gp=None, link_height=None, extend=None, internal_line=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `align_to` | Required | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `panel_fun` | `None` | Callable(AnnotationPanel) appending portable drawing primitives; return value ignored. |
| `size` | `None` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `gap` | `None` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `link_width` | `None` | Nonnegative mm correspondence depth for row link/grouped notes and mark leaders. |
| `link_gp` | `None` | Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels. |
| `link_height` | `None` | Nonnegative mm correspondence depth for column links/marks; rows use link_width. |
| `extend` | `None` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `internal_line` | `None` | Optional boolean selecting correspondence lines inside linked panels. |

Both return ZoomAnnotation. align_to is a dict of non-overlapping group IDs/indices. Integer groups require n; source-ID groups preserve identity. Exposed attributes include panel_fun, panel_size, panel_gap, link_width/link_height, link_gp, zoom_extend and internal_line. size is positive mm, scalar or one per group; gap and link dimensions are nonnegative mm. extend has one/two nonnegative fractions. link_height is a column control; rows use link_width. A panel callback receives final names/values and pixel rectangle; panel output remains native primitives. The default callback draws a box. External plotting-library viewports and unconstrained automatic panel placement are not implicit features.

## Native text boxes and grouped notes

```python
TextBox(text, *, gp=None, background_gp=None, round_corners=False, r=0.1, line_space=4, text_space=4, max_width=100, padding=4, first_text_from='top', add_new_line=False, word_wrap=False)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `text` | Required | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `background_gp` | `None` | TextBox/background fill/col/lwd dictionary; TextBox lwd is points. |
| `round_corners` | `False` | Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless. |
| `r` | `0.1` | Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5]. |
| `line_space` | `4` | Nonnegative physical points between TextBox lines. |
| `text_space` | `4` | Nonnegative physical points between TextBox text segments. |
| `max_width` | `100` | Positive mm content width for native wrapping; unbreakable words can enlarge a TextBox. |
| `padding` | `4` | Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values. |
| `first_text_from` | `'top'` | TextBox line origin: top or bottom. |
| `add_new_line` | `False` | Boolean placing each TextBox text segment on a new line. |
| `word_wrap` | `False` | Boolean word wrapping within measured TextBox content width. |

```python
textbox_grob(text, **kwargs)
```

```python
gt_render(text, **kwargs)
```

These construct TextBox objects. HTML/Markdown/LaTeX are not interpreted. A box uses one family but segment colours, sizes and faces may vary. TextBox exposes text, gp, background_gp, font_family, padding, max_width, line_space, text_space, first_text_from, add_new_line, word_wrap, round_corners and r. A long unbreakable word can expand the effective content width. r is a dimensionless fraction in [0,.5] of the shorter box dimension, unlike anno_numeric r in mm.

```python
TextBox.measure(self, *, dpi=300, unit='mm')
```

```python
TextBox.draw(self, sink, x=0, y=0, *, dpi=300)
```

```python
TextBox.save(self, path, fmt=None, dpi=300)
```

```python
grid_textbox(sink, text, *, x=0, y=0, dpi=300, **kwargs)
```

measure returns (width,height), in mm/cm/pt/px/inches. draw returns pixel width/height after appending primitives at x/y; x/y are canvas pixels. save returns None and observes the standalone box canvas budget. grid_textbox constructs/draws a box and returns it. Font/line sizes and padding are points; max_width is mm. Direct draw/save use the explicit DPI. The box object is reusable.

```python
anno_textbox(x=None, text=None, *, align_to=None, **kwargs)
```

```python
TextboxAnnotation(x, *, rot=0, just=None, offset=None, location=None, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | Required | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `rot` | `0` | Finite clockwise native text rotation in degrees. |

```python
GroupedTextboxAnnotation(align_to, text, *, n=None, which='row', side='right', by='anno_link', background_gp=None, gp=None, max_width=40, word_wrap=False, link_width=5, gap=1, max_groups=500, overflow='warn', height=None, fontsize=None, label=None, **textbox_options)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `align_to` | Required | Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract. |
| `text` | Required | TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations. |
| `n` | `None` | Nonnegative total item count, required for integer mark/link/index-group positions. |
| `which` | `'row'` | row or column; orientation must agree with side and attached axis. |
| `side` | `'right'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `by` | `'anno_link'` | Grouped note placement: anno_link or anno_block. |
| `background_gp` | `None` | TextBox/background fill/col/lwd dictionary; TextBox lwd is points. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `max_width` | `40` | Positive mm content width for native wrapping; unbreakable words can enlarge a TextBox. |
| `word_wrap` | `False` | Boolean word wrapping within measured TextBox content width. |
| `link_width` | `5` | Nonnegative mm correspondence depth for row link/grouped notes and mark leaders. |
| `gap` | `1` | Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table. |
| `max_groups` | `500` | Positive integer budget for grouped boxes/displayed runs. |
| `overflow` | `'warn'` | Grouped textbox crowding policy: warn or error; a box taller than its whole slice always errors. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |
| `round_corners` | `False` | Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless. |
| `r` | `0.1` | Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5]. |
| `line_space` | `4` | Nonnegative physical points between TextBox lines. |
| `text_space` | `4` | Nonnegative physical points between TextBox text segments. |
| `padding` | `4` | Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values. |
| `first_text_from` | `'top'` | TextBox line origin: top or bottom. |
| `add_new_line` | `False` | Boolean placing each TextBox text segment on a new line. |

One argument returns TextboxAnnotation, a simple multiline item label retaining native rot and shared track options; ordinary just/offset/location controls are rejected by the specialised multiline geometry. Supplying text or align_to selects GroupedTextboxAnnotation. Do not pass both x and align_to. Group mapping accepts vector/Series or non-overlapping zero-based index groups with n; grouped notes are row-only, left/right. text maps group names to strings, segment sequences or style DataFrames. Labels are converted to strings and must remain unique.

by is anno_link or anno_block. max_width, link_width and gap are mm; forwarded textbox_options follow TextBox, with explicit grouped defaults. max_groups is a positive run/group budget. overflow is warn/error for crowding. A box taller than the entire available slice raises ValueError. Groups split by displayed runs receive separate boxes and connections do not bridge slice gaps. Font families must agree with the owning native heatmap; an explicit mismatch is rejected. Exposed fields include df, text, boxes, by, link_width, gap, max_groups, overflow and background_gp. The dictionary boxes contains reusable TextBox scenes; layout uses drawing copies rather than modifying caller boxes.

## Per-item and per-slice summaries

```python
anno_summary(x=None, *, mode='item', **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `x` | `None` | Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below. |
| `agg` | `'mean'` | Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path. |
| `show_labels` | `False` | Boolean controlling numeric text on an item-summary track. |
| `rg` | `None` | Increasing finite bar range in original data units; x_convert also transforms these endpoints. |
| `formatter` | `None` | Callable(scalar) returning display text; conflicts with vector labels_format. |
| `radius` | `None` | Points: nonnegative canvas-pixel marker radius overriding size. |
| `size` | `2` | Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation. |
| `pch` | `16` | Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries. |
| `extend` | `0` | Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions. |
| `axis` | `False` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `border` | `False` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `background` | `False` | Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules. |

mode='item' returns SummaryAnnotation. agg accepts mean/median/min/max/sum; show_labels controls native numeric text. x can provide item sample vectors or omit input to read the owning displayed matrix. Inherited general point/shared options follow the class table, but numeric-only conversion/alignment controls are rejected. Exposes agg/show_labels and inherited numeric fields. Empty finite samples yield missing summaries.

```python
SliceSummaryAnnotation(*, which='column', side=None, bar_width=0.8, box_width=0.6, axis=True, axis_param=None, border=True, ylim=None, outline=True, height=None, fontsize=None, label=None, gp=None, box_color='#cccccc')
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `which` | `'column'` | row or column; orientation must agree with side and attached axis. |
| `side` | `None` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `bar_width` | `0.8` | Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry. |
| `box_width` | `0.6` | Modern boxplot alias for width_frac; slice-summary box fraction directly. |
| `axis` | `True` | Boolean; draw the family numeric value axis where it has meaningful geometry. |
| `axis_param` | `None` | Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `outline` | `True` | Boxplot alias for show_outliers, never both; slice summary forwards outlier visibility. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `box_color` | `'#cccccc'` | Default numeric box fill; gp fill can override in the modern sample path. |

mode='slice' requires x omitted and returns the slice-summary implementation. A column annotation requires a one-column owning heatmap and summarises its row slices; a row annotation requires one row and summarises column slices. summary_data(heatmap) returns a DataFrame of categorical proportions or an object Series of finite numeric sample arrays. Missing category codes do not contribute to the category denominator; an entirely missing group yields zero proportions. Numeric boxes use native Tukey statistics. Categorical summaries retain owning heatmap colours; categorical ylim and gp overrides are rejected. The summary does not re-cluster or modify the input.

## Inspection, selection, composition and export operations

```python
get_annotation_names(object)
```

```python
get_annotation(object, name)
```

```python
nobs(object)
```

```python
subset_annotation(object, items=None, tracks=None)
```

```python
rename_annotations(object, names)
```

```python
concat_annotations(*objects)
```

```python
attach_annotation(object, annotation, *, side=None)
```

```python
draw_annotation(object, output_path=None, *, items=None, dpi=300, length_mm=180)
```

```python
annotation_size(object, *, dpi=300, length_mm=180)
```

```python
resize_annotation(object, *, size)
```

```python
get_color_mapping_list(object)
```

```python
get_legend_param_list(object)
```

```python
draw_annotation_legend(object, output_path=None, *, dpi=300, **kwargs)
```

get_annotation_names returns a list of track names, with a generated fallback when label is None. get_annotation returns an independent selected track and rejects missing/ambiguous names. nobs returns the common data-backed item count or None for entirely data-free tracks; mismatched counts raise ValueError.

subset_annotation returns a copy preserving collection versus single-track type. items/tracks select zero-based positions, slices, boolean masks or IDs/names; duplicate items and out-of-range selections are rejected. Data-free tracks cannot be subset by observations. rename_annotations returns a copy and requires a complete unique name sequence or partial known-name mapping. Internal single-column data/mapping keys are updated consistently. concat_annotations returns a new compatible collection, with deep copied track data; orientations, counts and named identity sets must agree.

attach_annotation returns a copied heatmap with independent existing/new attachments. Its optional side must agree with orientation. Named IDs must match the heatmap axis; positional inputs bind to the original pre-permutation input axis. resize_annotation returns an independent object with a positive mm band allocation shared over its bands; collection gaps are retained separately. annotation_size returns {'width_mm':...,'height_mm':...} for the requested along-axis length and aggregate band thickness, excluding gaps/labels/legends/margins.

draw_annotation with a path returns None after saving; without a path it returns SVG text. items applies a copying subset. get_color_mapping_list returns copied mappings by track and data column, after resolving relevant native colours. get_legend_param_list returns copied per-track dictionaries. draw_annotation_legend returns PackedLegends, optionally saving it, or None when there are no annotation legends. Its extra kwargs follow PackedLegends; the dedicated legend chapter develops those options.

## Axes and decorations used with annotations

```python
default_axis_param(which='column')
```

```python
AnnotationAxis(at=None, labels=None, labels_rot=0, gp=None, side='left', facing='outside', direction='normal', scale=None)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `at` | `None` | Mark source IDs or zero-based integer positions; axis tick vector in measurement units. |
| `labels` | `None` | Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions. |
| `labels_rot` | `0` | Finite family-specific label rotation in degrees; axis/mark/block conventions described per section. |
| `gp` | `None` | Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family. |
| `side` | `'left'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `facing` | `'outside'` | Axis tick/label placement: inside or outside. |
| `direction` | `'normal'` | Axis value direction: normal or reverse. |
| `scale` | `None` | Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain. |

```python
annotation_axis_grob(**kwargs)
```

```python
grid_annotation_axis(sink, *, start, end, position, appearance=None, **kwargs)
```

```python
AnnotationAxis.padding(self, a)
```

```python
AnnotationAxis.draw_at(self, f, start, end, position, a=None)
```

```python
AnnotationAxis.save(self, path, fmt=None, dpi=300, length_mm=40)
```

Axis dictionaries accept at, labels, labels_rot, gp, side, facing and direction. Numeric at is finite; labels must match its length. gp accepts fontsize (positive pt), col and lwd (nonnegative pt). Column annotations use left/right value axes; row annotations top/bottom. facing is inside/outside, direction normal/reverse. A standalone AnnotationAxis requires an explicit increasing finite two-value scale. The factory annotation_axis_grob returns it. grid_annotation_axis appends an axis to explicit sink/start/end/position coordinates and returns the constructed AnnotationAxis. padding(appearance) measures the required native exterior depth; draw_at draws against explicit value-axis pixel endpoints; save writes a standalone scene with optional DPI/size. Out-of-range ticks do not draw.

```python
decorate_annotation(obj, name, fun, *, slice=None)
```

Registers a callback for a named annotation component on a native heatmap, mutates and returns that object. It is called after layout when exporting. The DrawingContext protocol uses normalised rectangle/text positions, unlike AnnotationPanel.line's absolute canvas endpoints. Its font/stroke sizes are pixels. The received context exposes sink and its component x/y/width/height in canvas pixels. Its callable methods are:

```python
context.rect(x=0, y=0, width=1, height=1, fill='none', stroke='none', stroke_width=1)
context.text(text, x=.5, y=.5, fontsize=12, color='black', anchor='middle')
context.line(x1, y1, x2, y2, color='black', width=1)
context.circle(x=.5, y=.5, radius=.05, fill='black')
```

Positions and rectangle sizes are component fractions. circle radius is a fraction of the shorter component dimension; stroke/font sizes remain pixels. These methods append primitives and return None. Unknown component names fail when resolving the drawing. Keep callbacks deterministic across repeated exports.

## Retained lower-level constructors

```python
ExpressionAnnotation(df=None, plot_color='steelblue', background_color='#f0f0f0', ylim=None, force_zero=False, show_border=True, border_color=None, border_width=None, element_border=None, agg=None, show_values=True, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `plot_color` | `'steelblue'` | Retained implicit matrix-derived bar colour. |
| `background_color` | `'#f0f0f0'` | Bar background colour/alias; an omitted sentinel preserves the native default. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `force_zero` | `False` | Retained implicit bar range includes zero when enabled. |
| `show_border` | `True` | Retained implicit bar band-border flag. |
| `border_color` | `None` | Retained band-outline colour; None resolves through native defaults. |
| `border_width` | `None` | Retained native canvas-pixel band-outline width. |
| `element_border` | `None` | Boolean simple-cell/retained element outlines. |
| `agg` | `None` | Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path. |
| `show_values` | `True` | Retained value-label flag; explicit add_numbers controls bar labels when supplied. |
| `side` | `'top'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |

```python
BoxplotAnnotation(df=None, box_data=None, box_color='#444444', whisker_color='#222222', outlier_color='#cc0000', width_frac=0.5, show_outliers=True, outlier_radius='auto', ylim=None, border=True, border_color=None, border_width=None, border_padding=2, whisker_padding=8, inner_spacing=4, **kwargs)
```

| Parameter | Effective default | Accepted value / meaning |
|---|---|---|
| `df` | `None` | Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks. |
| `box_data` | `None` | Retained implicit BoxplotAnnotation box-data input instead of owning-matrix derivation. |
| `box_color` | `'#444444'` | Default numeric box fill; gp fill can override in the modern sample path. |
| `whisker_color` | `'#222222'` | Default box/whisker stroke colour. |
| `outlier_color` | `'#cc0000'` | Default colour for unstyled outlier points. |
| `width_frac` | `0.5` | Positive box width as a fraction of an item slot, at most 1. |
| `show_outliers` | `True` | Boolean selecting displayed outlier observations; outline is the explicit alias. |
| `outlier_radius` | `'auto'` | Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes. |
| `ylim` | `None` | Increasing finite two-value range for a value axis; None infers native data limits. |
| `border` | `True` | Band outline flag; collections also accept per-track booleans/name mapping. |
| `border_color` | `None` | Retained band-outline colour; None resolves through native defaults. |
| `border_width` | `None` | Retained native canvas-pixel band-outline width. |
| `border_padding` | `2` | Retained implicit boxplot border clearance in native pixels. |
| `whisker_padding` | `8` | Retained implicit boxplot whisker clearance in native pixels. |
| `inner_spacing` | `4` | Retained implicit boxplot internal spacing in native pixels. |
| `side` | `'top'` | top/bottom for column observations; left/right for row observations; omitted follows orientation. |
| `height` | `None` | Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option. |
| `fontsize` | `None` | Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead. |
| `label` | `None` | Internal track name; collection attachment supplies its named keyword when the object has no label. |

These constructors retain the original matrix-derived bar/box paths. df, box_data and their native styling/padding fields belong to those interfaces. For the retained BoxplotAnnotation, outlier_radius="auto" resolves through native layout; direct numeric radii and border/whisker padding are pixels. Its explicit defaults appear above, including the distinct box/outlier colours. For ExpressionAnnotation, agg=None uses the retained mean summary; explicit aggregation accepts avg/mean, median, min, max, std or mode in its matrix-derived path; arbitrary callables are not supported there. Direct height/font/border dimensions are native canvas units, and their default summaries differ from the explicit modern per-item sample interfaces. Use the modern factories with explicit data for the examples in this chapter. Unknown legacy kwargs may be forwarded permissively; they should never be taken as proof that a feature was applied. The modern tables above enumerate the supported path used here.

The exported class names PointsAnnotation, LinesAnnotation, HistogramAnnotation, DensityAnnotation, JoyplotAnnotation, TextAnnotation, TextboxAnnotation, MarkAnnotation, BlockAnnotation, NumericAnnotation, SummaryAnnotation, ImageAnnotation, EmptyAnnotation, CustomAnnotation, ZoomAnnotation and HorizonAnnotation are the concrete constructor counterparts of their named factories. DistributionBoxplotAnnotation and StackedBarAnnotation are the explicit data-driven box/bar classes. Factory aliases return those objects; they do not introduce a second drawing backend.

## Scope of this chapter

All examples are deterministic synthetic teaching data. These contracts describe the current native interface and deliberate Python selection/callback rules; a shared topic name is not proof of identical semantics with another language. The source module hashes and per-topic executable mapping are kept with the chapter validation material. No real dataset or benchmark is regenerated by this documentation work.
