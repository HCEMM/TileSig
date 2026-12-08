# Projected heatmap function reference

The native renderer projects three primitive faces onto a fixed canvas. It has no camera, rotatable mesh or 3D scene state. Numeric preparation remains the ordinary native heatmap pipeline, with nonnegative input and z-score disabled for Heatmap3D.

## Heatmap3D

```python
Heatmap3D(matrix, depth=0.15, bar_width=0.6, bar_height=0.7, *, bar_rel_width=None, bar_rel_height=None, bar_angle=None, bar_max_length=None, max_prisms=100000, base_color=None, **kwargs)
```

Return a native Heatmap with projected prism faces over its resolved numeric matrix. It retains ordinary copy/subset/rename/composition support.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `matrix` | Required / variadic | Nonempty finite nonnegative 2D numeric array/DataFrame. IDs follow Heatmap uniqueness rules. Negative, missing or infinite source values fail; drawing/export also rejects nonfinite or negative prepared values, including those introduced by explicit value limits. The primitive bar3D has a separate signed-height contract. |
| `depth` | `0.15` | Finite fraction in [0,.4] multiplying the smaller cell dimension. Projection reduces it further when needed to fit horizontal clearance. It is a footprint depth, not a data-valued height. |
| `bar_width` | `0.6` | Front-face width fraction in (0,1], default .6. Full width can leave no room for visible projected depth. |
| `bar_height` | `0.7` | Maximum front-height allocation fraction in (0,1], default .7. Projection clearance can reduce the available allocation. bar_max_length overrides this allocation. |
| `bar_rel_width` | `None` | None or width fraction in (0,1]; when present overrides bar_width. |
| `bar_rel_height` | `None` | None or height fraction in (0,1]; when present overrides bar_height. |
| `bar_angle` | `None` | None uses dx=depth and dy=.6*depth. Otherwise finite scalar degrees in [0,90], with dx=depth*cos(angle), dy=depth*sin(angle). This is a fixed projection direction, not camera rotation. |
| `bar_max_length` | `None` | None uses relative allocation. Otherwise positive finite millimetres for the maximum nonzero front height. Requested length must fit the cell after depth projection, otherwise drawing/export raises ValueError. Each resolved view normalizes to its own prepared maximum. |
| `max_prisms` | `100000` | Positive integer input-cell budget, default100000. Checked before constructing the scene; numerical compression does not bypass this input budget. |
| `base_color` | `None` | None preserves the ordinary value-coloured matrix base. An explicit native colour, e.g. white, fills the complete body field before faces, including split-gap areas. Earlier grids/body borders may be covered; add a post-layout border if needed. Does not change numbers, colours on prism faces or legends. |
| `kwargs` | Required / variadic | Supported Heatmap settings, including col/name, physical body dimensions, DPI, labels, clustering, named splits/gaps, annotations and composition. z_score defaults False and explicit True is rejected. Row/column dendrograms default hidden without disabling clustering. row_names_side defaults left. layer_fun is appended after faces; cell_fun follows the ordinary native callback order. Unknown options fail. |

## bar3D

```python
bar3D(sink, x, y, width, height, depth=4, fill='steelblue', *, theta=None, col=None)
```

Write one or several shaded front/side/cap prisms into a native sink. Geometry uses pixels and NumPy broadcasting.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | Required / variadic | Native writer exposing write(SVG primitive text); ordinary layer/cell callbacks receive a compatible sink. Return value is None. The function alone does not create a page or file. |
| `x` | Required / variadic | Front-face left edge in canvas pixels, scalar or NumPy-broadcastable numeric array. Not a bottom-face centre or relative plot fraction. |
| `y` | Required / variadic | Front baseline in downward-positive canvas pixels; scalar or broadcastable array. |
| `width` | Required / variadic | Nonnegative front width in pixels, broadcastable with other geometry. |
| `height` | Required / variadic | Finite signed front height in pixels. Positive rises from baseline; negative extends below. Zero has a flat cap footprint. No data normalization is performed here. |
| `depth` | `4` | Nonnegative footprint-depth length in pixels, scalar or broadcastable; default4. No automatic cell/page clipping. |
| `fill` | `'steelblue'` | Native scalar colour (including one RGB tuple) or a flat colour sequence with one entry per final broadcast bar. Order is NumPy row-major flattening. Front uses original RGB, side .7 times RGB, cap1.2 times RGB with clipping to0..255. |
| `theta` | `None` | None uses dx=depth/dy=.6*depth; otherwise finite scalar or broadcastable angle array with all entries in[0,90] degrees. Angle arrays participate in full geometry broadcasting. |
| `col` | `None` | None omits outlines; otherwise one native colour for face outlines. Per-bar outline vectors and a linewidth argument are not supported by this primitive. |

## frequencyHeatmap

```python
frequencyHeatmap(data, bins=100, range=None, name='Frequency', *, breaks=None, stat='count', right=None, use_3d=False, col=None, color_space='LAB', title=None, ylab=None, max_distribution_cells=2000000, **kwargs)
```

Construct an explicit histogram matrix, retain bin metadata and return flat or projected native Heatmap.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | Required / variadic | Nonempty name-to-sample mapping, a numeric DataFrame (one sample column per distribution), or numeric array with columns as distributions. Nonfinite samples are removed; a distribution with no remaining finite samples fails. |
| `bins` | `100` | Positive integer default number of bins/support points. Frequency default100 bins; KDE default100 points. Explicit histogram breaks or density_param.n can override the grid, but bins must still be a positive integer. |
| `range` | `None` | None derives a shared finite range from samples; a constant sample gets native range expansion. Otherwise an explicit finite increasing (low,high) pair. Histogram derived/equally spaced edges use this range; an explicit breaks vector overrides its inclusion extent with the first/last supplied edges. Only observations within the effective edges enter histogram denominators. KDE evaluates on the chosen support without truncating input samples. |
| `name` | `'Frequency'` | Native heatmap name and default legend identity. Use a label reflecting count/proportion/density units. |
| `breaks` | `None` | None uses equally spaced bins over range. Positive integer selects a bin count; a supported NumPy bin-rule string infers edges; an explicit finite strictly increasing vector defines edges and overrides range for sample inclusion. Bins are displayed in descending support order. |
| `stat` | `'count'` | count, proportion or density. Proportion divides by the number of included samples in each distribution (denominator at least1 for empty in-range samples). Density also divides by the actual bin width. Sums of densities need not equal1; width-weighted integrals do when samples are included. |
| `right` | `None` | None means False for default bins, True when breaks is supplied. True assigns interior edge values to the preceding bin; False to the following bin. Both retain the exact lowest/highest endpoints in the first/last bin. |
| `use_3d` | `False` | Boolean; False returns the flat frequency field, True returns projected prisms over the identical constructed numeric matrix. Projection is static. |
| `col` | `None` | None uses native palette. A native mapping/cmap/colour list follows distribution styling. Conflicts with explicit cmap. A colour list is mapped from zero to the current distribution-matrix maximum. |
| `color_space` | `'LAB'` | Native interpolation space for a colour list; default LAB. Existing explicit ColorMapping retains its own interpolation. |
| `title` | `None` | None or column-title text; conflicts with explicit column_title. |
| `ylab` | `None` | None or row-title text; conflicts with explicit row_title. |
| `max_distribution_cells` | `2000000` | Output bin/support-by-distribution cell budget, default2000000. Histogram explicit edges and inferred grids are checked. A projected histogram also has Heatmap3D.max_prisms. |
| `kwargs` | Required / variadic | Supported native Heatmap options. Native style defaults z_score=False and clustering off unless supplied explicitly. Frequency use_3d=True forwards projection controls to Heatmap3D. Mean compression and explicit value limits retain their native preparation effects. |

## densityHeatmap

```python
densityHeatmap(data, bins=100, range=None, name='Density', *, density_param=None, show_quantiles=False, quantile_gp=None, show_mean=False, mean_gp=None, col=None, color_space='LAB', title=None, ylab=None, max_distribution_cells=2000000, **kwargs)
```

Evaluate per-distribution Gaussian KDE on a shared descending support and return a native Heatmap with optional quantile and mean marks.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `data` | Required / variadic | Nonempty name-to-sample mapping, a numeric DataFrame (one sample column per distribution), or numeric array with columns as distributions. Nonfinite samples are removed; a distribution with no remaining finite samples fails. |
| `bins` | `100` | Positive integer default number of bins/support points. Frequency default100 bins; KDE default100 points. Explicit histogram breaks or density_param.n can override the grid, but bins must still be a positive integer. |
| `range` | `None` | None derives a shared finite range from samples; a constant sample gets native range expansion. Otherwise an explicit finite increasing (low,high) pair. Histogram derived/equally spaced edges use this range; an explicit breaks vector overrides its inclusion extent with the first/last supplied edges. Only observations within the effective edges enter histogram denominators. KDE evaluates on the chosen support without truncating input samples. |
| `name` | `'Density'` | Native heatmap name and default legend identity. Use a label reflecting count/proportion/density units. |
| `density_param` | `None` | None or dictionary: n positive support count, bw positive absolute bandwidth or bw_method accepted by scipy.stats.gaussian_kde (mutually exclusive), adjust positive finite multiplier, kernel=gaussian only. Constant/singleton data use a native Gaussian fallback. Uses the native SciPy estimator and the explicitly listed settings. |
| `show_quantiles` | `False` | Boolean, defaultFalse; draw within-range min/quartile/median/max markers for each source distribution. Quantiles are retained as metadata even when hidden. |
| `quantile_gp` | `None` | None or native col/lwd dictionary for markers; lwd is physical points. Colours/widths may cycle over the five quantiles. |
| `show_mean` | `False` | Boolean, default False. Draw an arithmetic mean marker within the displayed support. |
| `mean_gp` | `None` | None or a dictionary of col and lwd in points for the shorter mean marker. |
| `col` | `None` | None uses native palette. A native mapping/cmap/colour list follows distribution styling. Conflicts with explicit cmap. A colour list is mapped from zero to the current distribution-matrix maximum. |
| `color_space` | `'LAB'` | Native interpolation space for a colour list; default LAB. Existing explicit ColorMapping retains its own interpolation. |
| `title` | `None` | None or column-title text; conflicts with explicit column_title. |
| `ylab` | `None` | None or row-title text; conflicts with explicit row_title. |
| `max_distribution_cells` | `2000000` | Output bin/support-by-distribution cell budget, default2000000. Histogram explicit edges and inferred grids are checked. A projected histogram also has Heatmap3D.max_prisms. |
| `kwargs` | Required / variadic | Supported native Heatmap options. Native style defaults z_score=False and clustering off unless supplied explicitly. Frequency use_3d=True forwards projection controls to Heatmap3D. Mean compression and explicit value limits retain their native preparation effects. |

## colorRamp2

```python
colorRamp2(breaks, colors, space='LAB', na_col='grey')
```

Return native continuous ColorMapping. Colour anchors and displayed legend ticks are separate controls.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `breaks` | Required / variadic | Finite strictly increasing numeric anchor sequence, matching colors. |
| `colors` | Required / variadic | Native RGB colour sequence matching breaks. |
| `space` | `'LAB'` | LAB by default; RGB or sRGB also supported by native interpolation. |
| `na_col` | `'grey'` | Native missing-value colour; defaultgrey. Heatmap3D itself requires finite input. |

## Heatmap.save

```python
Heatmap.save(self, output_path, fmt=None)
```

Export the resolved native plot including projected faces, annotations and callbacks. Return None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `output_path` | Required / variadic | Destination path-like; parent folders are created. |
| `fmt` | `None` | None infers suffix; native png/svg/pdf and existing jpg/jpeg/tif/tiff. DPI is a plot setting. |

## copy_all

```python
copy_all(obj)
```

Return an independent native data/configuration copy retaining projection callbacks and controls.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList. External mutable state referenced by user callback closures remains external; use deterministic callbacks. |

## subset_heatmap

```python
subset_heatmap(obj, rows=None, columns=None)
```

Return a native selected view retaining the projection callback. Heights normalize to its own resolved maximum; source values are selected without creating a common physical scale across panels.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native heatmap. |
| `rows` | `None` | None/all, slice, boolean mask, unique zero-based positions or source IDs. Nonempty selection required. |
| `columns` | `None` | Same forms for columns. |

## rename_heatmap

```python
rename_heatmap(obj, *, name=None, rows=None, columns=None)
```

Return a native copy with updated display IDs; values and projection controls are retained.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One native heatmap. |
| `name` | `None` | None retains name, otherwise replacement. |
| `rows` | `None` | None, complete unique new-ID sequence or complete old-to-new mapping. |
| `columns` | `None` | Same forms for column IDs. |

## prepare

```python
prepare(obj)
```

Resolve numeric preparation, order and layout without exporting; return same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList. |

## draw

```python
draw(obj, output_path=None, **kwargs)
```

Without path return native SVG text; with path save then return the supplied object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList. |
| `output_path` | `None` | None or destination path-like. |
| `kwargs` | Required / variadic | With path forwarded to save, e.g. fmt. Without path only HeatmapList accepts supported temporary composition settings. |

## DrawingContext

```python
DrawingContext(sink: object, x: float, y: float, width: float, height: float) -> None
```

Create a local primitive-writing context over a pixel rectangle, used by example overlays.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `sink` | Required / variadic | Native write-capable sink. |
| `x` | Required / variadic | Left origin in canvas pixels. |
| `y` | Required / variadic | Top origin in canvas pixels. |
| `width` | Required / variadic | Context width in pixels. |
| `height` | Required / variadic | Context height in pixels. |

## DrawingContext.text

```python
DrawingContext.text(self, text, x=0.5, y=0.5, fontsize=12, color='black', anchor='middle')
```

Write escaped native text. Return None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `text` | Required / variadic | Text content. |
| `x` | `0.5` | Fraction of context width, default.5. |
| `y` | `0.5` | Fraction of context height, downward-positive, default.5. |
| `fontsize` | `12` | Canvas pixel font size; convert physical points by dpi/72. This differs from named text-gp fontsize in points. |
| `color` | `'black'` | Native text colour. |
| `anchor` | `'middle'` | start, middle or end text anchor. |

## row_order

```python
row_order(obj, *, name=None)
```

Return copied source row indices in resolved display order.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList; prepares it. |
| `name` | `None` | None for a single heatmap; composition child name can select a native query result. See composition reference for shared-axis semantics. |

## column_order

```python
column_order(obj, *, name=None)
```

Return copied source column indices in resolved display order.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList; prepares it. |
| `name` | `None` | None for a single heatmap; composition child name can select a native query result. See composition reference for shared-axis semantics. |

## Common native settings

The complete Heatmap, annotation, legend and composition contracts remain in the preceding references. These settings are especially relevant here.

| Setting | Values and units |
|---|---|
| `width, height` | Body dimensions in millimetres for native style, excluding annotations/legends; native width_mm/height_mm also available under their documented precedence. |
| `dpi` | Raster resolution, default native96 unless supplied. Relative geometry rescales with body pixels; physical max-length retains millimetres. |
| `col, vmin, vmax` | Colour mapping and optional value limits. Explicit complete value limits clip the prepared matrix and therefore prism heights as well. ColourMapping anchors alone do not necessarily set clipping limits. |
| `row_order, column_order` | Complete source-name/zero-based permutations. Explicit order takes precedence for that axis; coordinate callbacks use final display positions. |
| `row_cluster, col_cluster` | Native clustering settings; aliases cluster_rows/cluster_columns must not be supplied alongside their native counterparts. |
| `show_row_dend, show_column_dend` | Tree visibility, separate from clustering. Default hidden in Heatmap3D. |
| `row_split, column_split` | Named groups or supported native split controls. Configure matching child splits before composition. |
| `row_gap, column_gap` | Physical millimetres, scalar or one per adjacent slice boundary; unequal gaps affect final face coordinates. |
| `row_names_gp, column_names_gp` | Native named text styles, including physical fontsize in points. row_labels/column_labels can show sparse labels without changing identity. |
| `row_title, column_title` | Ordinary title text with native side/rotation/style settings; faces remain inside cells. |
| `heatmap_legend_param` | Native numeric legend options, e.g. title, at, labels and direction. Ticks describe colour/value scale, not a guaranteed common physical height scale. |
| `heatmap_legend_side` | Native legend placement, e.g. bottom for a horizontal key. |
| `annotations` | Explicit top/bottom/left/right annotation collections and ordinary native track contracts. |
| `layer_fun` | Callable(j,i,sink,layout), runs after automatic 3D faces. j/i are final zero-based column/row arrays. Layout geometry is canvas pixels. |
| `cell_fun` | Callable(j,i,x,y,w,h,sink), ordinary native per-cell drawing after layer_fun; x/y are cell centres in pixels. |
| `row_compression, col_compression` | Existing mean-compression factors. Heights use the prepared compressed matrix. Input prism budget is still checked before compression. |
| `ht_opt` | Context-local visual options retain Chapter4 contracts. Use the documented Python settings and restore prior options or RESET after temporary shared styles. |

## Exposed state and measurement rules

| State / rule | Meaning |
|---|---|
| plot.df | Source DataFrame retained by the ordinary native object. Projection adds a callback rather than converting values into a mesh. Treat source/configuration state as read-only. |
| Prepared values | Native numeric values after filtering, ordering, value-limit clipping and optional mean compression. The face layer uses them for both colour lookup and relative height. |
| Maximum normalization | maximum=maximum absolute prepared value, or1 for all zeros. Front height is prepared_value/maximum times available front-height allocation. All-zero data have zero front height, though caps retain a footprint. |
| Geometry bounds | Automatic width/depth/height are constrained to cell footprints, including split gaps. bar3D itself does not clip arbitrary user geometry. |
| distribution_edges | Copied ascending histogram edges on frequencyHeatmap. Stored matrix rows are descending bin centres. |
| distribution_support | Descending bin centres for histogram, descending evaluation points for KDE. |
| distribution_stat | count, proportion or density for histogram input. These are distinct units. |
| distribution_quantiles | KDE per-source-column min,25%,median,75%,max values; preserved even when markers are hidden. |
| distribution_means | Arithmetic means by source column, using the finite observations for KDE. |
| Composition and subsets | Shared IDs align views. Physical maximum height remains local unless the user explicitly constructs a common external encoding; a common colour legend does not by itself impose one common height-per-unit. |

See the [single heatmap reference](SINGLE_HEATMAP_REFERENCE.md), [annotation reference](ANNOTATION_REFERENCE.md), [composition reference](COMPOSITION_REFERENCE.md), [legend reference](LEGENDS_REFERENCE.md) and [decoration reference](DECORATION_REFERENCE.md).
