# Composition function reference

These contracts describe the current TileSig Python interface. Lengths explicitly use mm, pt or px. Numerical preparation remains configured on the child Heatmap objects. The guide uses fixed-seed synthetic data.

## Constructors, operations and query functions

### HeatmapList

```python
HeatmapList(*heatmaps, direction='horizontal', gap_mm=4, layout='aligned', main_heatmap=None, row_title=None, column_title=None, row_title_gp=None, column_title_gp=None, padding_mm=0)
```

Compose heatmaps and annotation collections.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `heatmaps` | Required / variadic | One or more Heatmap/ClusterMapPlotter or HeatmapAnnotation objects. Same-direction nested lists are flattened; the new outer constructor supplies the composition settings. |
| `direction` | `'horizontal'` | horizontal shares row IDs; vertical shares column IDs. Opposite-direction nested lists raise ValueError. |
| `gap_mm` | `4` | Finite nonnegative scalar millimetres, or one value per adjacent component boundary (N-1 values). No relative-unit interpretation. |
| `layout` | `'aligned'` | aligned shares outer names/hierarchy/titles and packs legends outside the group; independent retains per-component presentation while still aligning shared IDs and body geometry. |
| `main_heatmap` | `None` | None chooses the first actual heatmap. Otherwise a unique heatmap name or zero-based component index, counting annotations; selecting an annotation is invalid. A supplied name is stored as its resolved integer index. |
| `row_title` | `None` | Overall single-line string on the left, rotated vertically; None or empty disables. Separate from child row/slice titles. |
| `column_title` | `None` | Overall single-line string above the group; None or empty disables. Separate from child column/slice titles. |
| `row_title_gp` | `None` | Scalar col, fontsize (positive finite pt), fontface and fontfamily. Default black, 13.2 pt, plain, reference family. Vectors and unsupported keys are rejected. |
| `column_title_gp` | `None` | Same scalar properties as row_title_gp; default size 14.4 pt. Supported faces: plain/normal, bold, italic/oblique, bold.italic and native numeric equivalents. |
| `padding_mm` | `0` | Finite nonnegative scalar or four values in top/right/bottom/left order. Additional outer page margins after all measured content. Default zero preserves the original geometry. |

### HeatmapList.save

```python
HeatmapList.save(self, output_path, fmt=None, **options)
```

Save a native composition; returns None.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `output_path` | Required / variadic | Path-like destination; missing parent directories are created. |
| `fmt` | `None` | None infers format from suffix (or SVG when no suffix); explicit png, svg, pdf, jpg/jpeg or tif/tiff is supported. |
| `options` | Required / variadic | Optional constructor composition settings. They configure a new temporary composition view; the supplied group settings remain intact. Unknown options raise TypeError. |

### add_heatmap

```python
add_heatmap(left, right)
```

Return a newly constructed horizontal HeatmapList with default composition settings. Use a list operator or constructor to preserve/set other settings.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `left` | Required / variadic | Heatmap, annotation collection or compatible horizontal HeatmapList. |
| `right` | Required / variadic | Another compatible component/list. A fresh constructor validates flattened contents. |

### draw

```python
draw(obj, output_path=None, **kwargs)
```

Without a path, return native SVG text for supported plot objects. With a path, delegate to save and return the supplied object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList, heatmap, annotation collection, Legend or PackedLegends. Unsupported objects retain the existing pass-through return behaviour. |
| `output_path` | `None` | None returns SVG text for supported native plot objects; otherwise a path-like save destination. |
| `kwargs` | Required / variadic | With a path, forwarded to save. Without a path, HeatmapList accepts only its explicit composition settings; other objects reject nonempty kwargs. This is not a numerical clustering-options layer. |

### prepare

```python
prepare(obj)
```

Resolve the supplied object in place and return that same object.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList or supported heatmap. Resolves data preparation, ordering and layout without drawing file output; may allocate native preparation state. |

### make_layout

```python
make_layout(obj)
```

Return a copied layout dictionary after preparation.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | For a HeatmapList the result contains full_w and full_h in pixels. A single heatmap has its richer native component layout. |

### heatmap_names

```python
heatmap_names(obj)
```

Return component names as a new list of strings.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList, individual heatmap or annotation collection. An annotation collection name joins its track names with " / ". Names need not be unique until a named operation requires it. |

### get_heatmap

```python
get_heatmap(obj, name)
```

Return an independent copy of one component.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList to select from. |
| `name` | Required / variadic | Exactly one matching component name; unknown or repeated names raise ValueError. Attached tracks are not list components. |

### subset_heatmap_list

```python
subset_heatmap_list(obj, *, heatmaps=None, rows=None, columns=None)
```

Return a copied nonempty composition with retained settings.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList. Selection resolves against source IDs rather than final displayed positions. |
| `heatmaps` | `None` | None keeps all; otherwise nonempty zero-based positions, unique names, slice or boolean mask selecting whole components. Duplicate/unknown selections raise an error. |
| `rows` | `None` | Horizontal: shared-row selector, with positions in current reference df. Vertical: independent-row selector, with positions in each retained child df. IDs, zero-based positions, slices or boolean masks. An explicit constructor permutation has already changed df order; prefer IDs in that case. |
| `columns` | `None` | Vertical: shared-column selector (positions in current reference df). Horizontal: independent-column selector (positions in each retained child df). A selector on an annotation incompatible with its orientation is rejected. |

### copy_all

```python
copy_all(obj)
```

Return an independent data/annotation/configuration copy; callable objects are retained.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList or supported heatmap. List controls, selected reference, titles and padding are preserved; prepared layout is regenerated as needed. |

### rename_heatmap_list

```python
rename_heatmap_list(obj, names)
```

Return a copied list with renamed heatmap components.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList containing heatmaps. Annotation components raise TypeError; use rename_annotations for their tracks. |
| `names` | Required / variadic | One unique name per component. Length mismatch or duplicate names raises ValueError. A selected reference remains bound to its component position. |

### re_size

```python
re_size(obj, *, width=None, height=None, unit='mm', dpi=None, heatmap=None)
```

Return a copy with new physical cell-body dimensions.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList. Annotation collections require resize_annotation. |
| `width` | `None` | None keeps current body width; otherwise positive finite size in unit. |
| `height` | `None` | None keeps current body height; otherwise positive finite size in unit. |
| `unit` | `'mm'` | mm, pt or px. Pixel requests convert using the requested/current DPI. |
| `dpi` | `None` | None keeps current DPI; otherwise positive finite pixels per inch. A composed scene uses its reference DPI consistently. |
| `heatmap` | `None` | List only: None resizes all heatmap children; otherwise one unique heatmap name. It cannot target an annotation collection. Shared-axis size still follows the selected reference. |

### get_component

```python
get_component(obj, name='heatmap_body')
```

Return a component box dictionary with x_px, y_px, width_px, height_px, width_mm and height_mm.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList; prepares it before measuring. |
| `name` | `'heatmap_body'` | List key such as "0/heatmap_body" or unique-name alias "Air/heatmap_body". Overall title keys are "row_title" and "column_title" when present. A missing key raises KeyError. |

### draw_component

```python
draw_component(obj, name='heatmap_body', output_path=None, fmt=None)
```

Extract a measured component from one heatmap into a separate native scene. A whole HeatmapList raises ValueError; first select a named child.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | One heatmap, for example group["Air"]. The extracted child uses its own geometry and configuration. |
| `name` | `'heatmap_body'` | Single-heatmap component key, for example "heatmap_body", "row_dend" or "heatmap_legend". |
| `output_path` | `None` | None returns SVG text; otherwise save the extracted scene and return the native function result. |
| `fmt` | `None` | None infers the output type; explicit native export format when saving. |

### width

```python
width(obj, unit='mm')
```

Return the complete measured page width, not only the matrix body.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList. |
| `unit` | `'mm'` | mm, pt or px. |

### height

```python
height(obj, unit='mm')
```

Return the complete measured page height, not only the matrix body.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | Heatmap or HeatmapList. |
| `unit` | `'mm'` | mm, pt or px. |

### ht_size

```python
ht_size(obj)
```

Return measured page dimensions in millimetres, after resolving the scene.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | HeatmapList or supported native plot object. |

### heatmap_summary

```python
heatmap_summary(obj)
```

Return a lightweight structural dictionary; it is not a complete serialization of every option.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | For a list, returns direction, names and child summaries. Individual heatmap summaries include name, shape, prepared state and DPI. Annotation summaries include track names and observation count. |

### ht_opt

```python
ht_opt(name=None, *, RESET=False, **settings)
```

Get/set copied context-local visual defaults. ht_global_opt is the same callable.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `name` | `None` | None returns a copied dictionary of stored overrides. A key returns its stored value or None; this is not the fully resolved HeatmapConfig. |
| `RESET` | `False` | True clears stored overrides before applying settings. Restore a snapshot with ht_opt(RESET=True, **previous). |
| `settings` | Required / variadic | Supported visual keys listed below. Explicit heatmap settings win. Numerical settings and unknown/constructor-alias keys raise ValueError. Existing constructed objects are not restyled. |

### resize_annotation

```python
resize_annotation(object, *, size)
```

Return a copied annotation with the requested total band thickness.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Annotation collection or supported annotation object. |
| `size` | Required / variadic | Positive finite total thickness in millimetres; divided equally across all bands, not proportionally across previously unequal bands. |

### annotation_size

```python
annotation_size(object, *, dpi=300, length_mm=180)
```

Return width_mm and height_mm of the annotation data band.

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `object` | Required / variadic | Annotation collection or supported annotation object. |
| `dpi` | `300` | Positive export/layout resolution used by the annotation adapter. |
| `length_mm` | `180` | Shared item-axis length in millimetres. Reported band thickness excludes annotation names/axes/outer page clearance. |

### row_order

```python
row_order(obj, *, name=None)
```

Return the displayed axis order

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | For an uncompressed Heatmap or SourceHeatmap, positions are zero-based in the supplied input, including after filtering. A compressed axis uses display positions. HeatmapList: returns one reference result on the shared axis, or a dictionary by unique heatmap name on the independent axis. Queries prepare the composition. |
| `name` | `None` | None returns the default shared result or independent-axis dictionary. A unique heatmap name selects an independent-axis result. On the shared axis the result still uses reference-original input positions/linkage leaf indices; it does not switch reference. |

### row_dend

```python
row_dend(obj, *, name=None)
```

Return copied native linkage arrays or None

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | For a single heatmap, return its linkage data when a tree was prepared. HeatmapList: returns one reference result on the shared axis, or a dictionary by unique heatmap name on the independent axis. Queries prepare the composition. |
| `name` | `None` | None returns the default shared result or independent-axis dictionary. A unique heatmap name selects an independent-axis result. On the shared axis the result still uses reference-original input positions/linkage leaf indices; it does not switch reference. |

### column_order

```python
column_order(obj, *, name=None)
```

Return the displayed axis order

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | For an uncompressed Heatmap or SourceHeatmap, positions are zero-based in the supplied input, including after filtering. A compressed axis uses display positions. HeatmapList: returns one reference result on the shared axis, or a dictionary by unique heatmap name on the independent axis. Queries prepare the composition. |
| `name` | `None` | None returns the default shared result or independent-axis dictionary. A unique heatmap name selects an independent-axis result. On the shared axis the result still uses reference-original input positions/linkage leaf indices; it does not switch reference. |

### column_dend

```python
column_dend(obj, *, name=None)
```

Return copied native linkage arrays or None

| Parameter | Default | Accepted values and behaviour |
|---|---|---|
| `obj` | Required / variadic | For a single heatmap, return its linkage data when a tree was prepared. HeatmapList: returns one reference result on the shared axis, or a dictionary by unique heatmap name on the independent axis. Queries prepare the composition. |
| `name` | `None` | None returns the default shared result or independent-axis dictionary. A unique heatmap name selects an independent-axis result. On the shared axis the result still uses reference-original input positions/linkage leaf indices; it does not switch reference. |

## Public composition state and operators

| Attribute or operation | Meaning |
|---|---|
| `heatmaps` | Flat component sequence, retaining the supplied component objects. Prefer construction, copying or selection over direct mutation. |
| `direction`, `layout`, `gap_mm` | Validated arrangement, presentation and physical-clearance settings. A gap sequence has N-1 entries. |
| `main_heatmap` | None for automatic first-heatmap reference; explicit selections are stored as a zero-based component index. |
| `row_title`, `column_title`, `row_title_gp`, `column_title_gp`, `padding_mm` | Validated overall title and physical-margin settings. Prefer a constructor or temporary draw/save override when changing them. |
| `aligned_names` | Displayed shared IDs after prepare/render/query. Resolve again after a supported structural operation. Treat as read-only result state. |
| `len(group)` | Number of components, including independent annotation collections. |
| `heatmap + heatmap`, `group + component` | Horizontal construction for two heatmaps; an existing group retains its direction and settings when appending. |
| `heatmap &#124; heatmap`, `group &#124; component` | Vertical composition. Same-direction nested lists flatten; opposite-direction nested lists are rejected. |
| `group["name"]` | Independent copy of exactly one uniquely named component. |
| `group[components]` | Copied list selecting whole components. |
| `group[rows, components]` | Horizontal: shared rows and whole components. |
| `group[components, columns]` | Vertical: whole components and shared columns. |
| Gap-vector selection | New neighbouring components receive the sum of original intervening gaps, including reversed selection order. |
| Reference selection | A retained explicit reference follows its new component position. Removing it restores automatic first-remaining-heatmap selection. |
| Appending to a vector-gap group | Existing gaps persist; every added boundary gets 4 mm. Reconstruct to give an explicit new gap vector. |

The selected reference supplies shared ordering, slices, shared slice gaps, shared body size and DPI. Other axes remain independent. Component IDs must match exactly on the shared axis. Independent dictionary queries exclude annotations and require unique heatmap names. On an annotation-only list, shared queries use its annotation adapter and independent queries return an empty dictionary.

## Supported global visual-option keys

The following is the complete current ht_opt settings inventory. Factory defaults come from HeatmapConfig; None resolves through the native appearance profile. ht_opt() itself reports only stored overrides. Full graphical dictionaries and native field contracts are also described in the [single-heatmap reference](SINGLE_HEATMAP_REFERENCE.md).

| Key | Factory default | Unit or accepted contract |
|---|---|---|
| `annotation_legend_param` | `None` | parameter mapping; see Legend/annotation family reference |
| `annotation_legend_side` | `None` | side string; allowed orientation depends on component |
| `aspect_ratio` | `0.75` | height/width ratio or string such as 3:4 |
| `auto_dendrogram_max_items` | `100` | Inclusive threshold after cleaning for automatic item trees on an unsplit, uncompressed axis. Integer 0–3000. Zero disables automatic item trees. |
| `autoscale` | `False` | boolean switch |
| `autoscale_max_width` | `10000` | Positive maximum automatically derived body width in pixels when autoscale is enabled; default 10000. |
| `body_border` | `False` | boolean switch |
| `body_border_gp` | `None` | mapping: col/lwd; lwd points |
| `cluster_border_width` | `None` | pixels; profile-dependent None |
| `cluster_label_fontsize` | `None` | pixels;None auto |
| `cmap` | `None` | Numeric palette name, colour sequence or continuous ColorMapping. The native default is garnet. Append _r to reverse a built-in name. |
| `col_dendro` | `True` | Boolean visibility of the column hierarchy; does not itself disable column clustering. |
| `col_fontsize` | `None` | pixels;None auto |
| `col_split_gap` | `None` | retained multiplier of10px |
| `column_dend_gp` | `None` | scalar or merge-indexed col/lwd mapping; lwd points |
| `column_dend_height_mm` | `6` | Nonnegative millimetres. Zero hides the column tree. |
| `column_dend_node_gp` | `None` | column merge symbols; same properties and units as rows |
| `column_dend_side` | `'top'` | side string; allowed orientation depends on component |
| `column_dendrogram` | `'auto'` | `auto`, `none`, `groups` or `items` selects column dendrogram display. |
| `column_gap_mm` | `None` | nonnegative millimetres; scalar or one value per adjacent column slice pair |
| `column_names_centered` | `False` | boolean switch |
| `column_names_gp` | `None` | mapping; fontsize points, original-ID vectors |
| `column_names_max_height_mm` | `60` | millimetres |
| `column_names_rot` | `90` | degrees; R-style text CCW |
| `column_names_side` | `'bottom'` | side string; allowed orientation depends on component |
| `column_title` | `None` | Column counterpart of row_title, including automatic slice names and explicit scalar/vector/native TextBox titles. |
| `column_title_gp` | `None` | column title text/background mapping; same units and options as rows |
| `column_title_rot` | `0` | degrees; R-style text CCW |
| `column_title_side` | `'top'` | side string; allowed orientation depends on component |
| `dendro_power` | `1.0` | dimensionless branch-height display exponent |
| `discrete_palette` | `None` | Named palette or colour sequence for categorical annotations lacking explicit colour mappings. |
| `dpi` | `None` | dots per inch; None resolves to300 in current appearance |
| `font_family` | `'DejaVu Sans'` | common font family string |
| `heatmap_element_border` | `False` | boolean switch |
| `heatmap_element_border_color` | `'#000000'` | Native colour name, hex string or RGB colour for cell outlines when heatmap_element_border is enabled. |
| `heatmap_element_border_width` | `0.5` | pixels |
| `heatmap_legend_param` | `None` | parameter mapping; see Legend/annotation family reference |
| `heatmap_legend_side` | `'right'` | side string; allowed orientation depends on component |
| `heatmap_name` | `None` | Default legend/heatmap name string; an explicit name argument overrides it. |
| `height_mm` | `None` | body mm; None derives from layout/aspect ratio |
| `label_policy` | `'auto'` | auto thins dense name bands; all requests every source name. Reserve sufficient body size for legibility. |
| `legend_fontsize` | `None` | pixels;None auto |
| `legend_max_height_mm` | `None` | None or positive mm limit for native legend packing. |
| `legend_max_width_mm` | `None` | None or positive mm limit for native legend packing. |
| `max_canvas_dimension` | `10000` | pixels per side |
| `max_canvas_pixels` | `20000000` | total pixel count |
| `na_col` | `'#BEBEBE'` | Native colour for retained missing matrix values; completely empty axes may be removed during ordinary numerical preparation. |
| `output_width` | `None` | body px; None resolves by profile |
| `png_compression` | `None` | integer0–9; None auto |
| `rasterized` | `None` | None resolves to True in the native profile; False emits ordinary cells as vector primitives for SVG/PDF. PNG remains a raster file. |
| `rect_gp` | `None` | mapping: col/lwd; lwd points |
| `row_dend_gp` | `None` | scalar or merge-indexed col/lwd mapping; lwd points |
| `row_dend_node_gp` | `None` | merge-symbol mapping: pch, col, fill, lwd (pt), size (positive mm); vectors cycle |
| `row_dend_side` | `'left'` | side string; allowed orientation depends on component |
| `row_dend_width_mm` | `6` | Nonnegative millimetres. Zero hides the row tree. |
| `row_dendro` | `True` | Boolean visibility of the row hierarchy; does not itself disable row clustering. |
| `row_dendrogram` | `'auto'` | `auto`, `none`, `groups` or `items` selects row dendrogram display. |
| `row_fontsize` | `None` | pixels;None auto |
| `row_gap_mm` | `None` | nonnegative millimetres; scalar or one value per adjacent row slice pair |
| `row_names_centered` | `False` | boolean switch |
| `row_names_gp` | `None` | mapping; fontsize points, original-ID vectors |
| `row_names_max_width_mm` | `60` | millimetres |
| `row_names_rot` | `0` | degrees; R-style text CCW |
| `row_names_side` | `'right'` | side string; allowed orientation depends on component |
| `row_split_gap` | `None` | retained multiplier of10px |
| `row_title` | `None` | None selects automatic slice titles; empty suppresses; scalar string/TextBox gives a whole-axis title; sequence gives one title per resolved row slice. |
| `row_title_gp` | `None` | scalar or per-slice text/background mapping; fontsize/lwd points; col, fontface, fontfamily, fill, border |
| `row_title_rot` | `None` | degrees; R-style text CCW |
| `row_title_side` | `'left'` | side string; allowed orientation depends on component |
| `scoring_fontsize` | `None` | pixels;None auto |
| `show_cluster_labels` | `False` | boolean switch |
| `show_colnames` | `None` | None resolves through the native profile (names visible); boolean controls column-name visibility. |
| `show_heatmap_legend` | `True` | boolean switch |
| `show_rownames` | `None` | None resolves through the native profile (names visible); boolean controls row-name visibility. |
| `split_dendrogram` | `'groups'` | `groups` shows centred leaves for split blocks. `full` requests item-level display. |
| `style` | `'complexheatmap'` | complexheatmap (native physical profile) or legacy; numerical defaults remain separate. |
| `width_mm` | `None` | body mm; None resolves to180mm in current appearance |
| `z_score_size` | `None` | Retained legacy scoring-colourbar geometry zoom; does not switch numerical z-scoring on/off or set the value range. |

## Failure and ownership boundaries

Unknown keywords, opposite-direction nesting, invalid orientation, missing/mismatched shared IDs, duplicate IDs and ambiguous name queries fail clearly. Lengths must be finite and nonnegative; fixed body dimensions and annotation thicknesses must be positive. Group title graphical parameters are scalar; title strings are single-line. Full output pixel budgets are checked after overall titles and padding.

Composition makes private drawing views and retains child objects for independent export. prepare resolves state on its input; copy/rename/selection/resize operations return copies. Temporary draw/save composition overrides keep the original group settings. An explicit draw path returns the supplied object; save returns None. SVG text is returned only without a destination.

Absolute annotation sizes are preserved during automatic body alignment. Manually match collection totals with resize_annotation when useful. There is no automatic proportional track stretching, general nested two-direction grid, implicit data join or annotation-only split keyword.
