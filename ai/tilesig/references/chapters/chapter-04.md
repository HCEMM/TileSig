> Bundled User Guide text: Chapter 4, Compose aligned views. Original: `COMPOSITION.md`; website target: `index.html#chapter-4`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 4 Compose aligned views

Several measurements can describe the same observations without sharing the same scale, number of variables or colour mapping. A composition places those measurements together and gives their shared axis one consistent meaning. TileSig aligns the actual matrix bodies and carries reference ordering through the other panels.

The examples follow a simulated monitoring campaign: twelve stations have ten air measurements, six water visits and regional metadata. All values are generated locally from fixed seeds. Anomalies use arbitrary simulation units; these figures illustrate software behaviour and do not describe environmental evidence.

## 4.1 Establish which observations the panels share

Use `left + right` for a horizontal composition with shared row IDs. Use `top | bottom` for a vertical composition with shared column IDs. `HeatmapList(*components, direction=...)` makes the arrangement explicit. Continuous and categorical matrices may coexist, and their independent axes can have different lengths.

The shared identifiers must be unique and must match exactly as a set. Their initial order may differ. Printed labels can be shortened or repeated without changing the alignment keys. Equal row counts alone do not establish that observations correspond: supply meaningful DataFrame indices before constructing the heatmaps.

### 4.1.1 Match source identities rather than source positions

The first actual heatmap is the reference unless `main_heatmap` selects another. A companion matrix is reindexed to its displayed shared-axis identities. Clustering, explicit order, slices and physical shared-body size follow that reference. No union or intersection of partially overlapping station sets is performed automatically.

When the reference has locally ordered split blocks, its final shared-axis IDs carry that order to the other panels. The shared tree follows the reference's resolved visibility and representation. Each nonshared axis resolves its own order and dendrogram.

### Compare two measurements at the same stations

Two independently simulated anomaly matrices share twelve station IDs. The water table starts in reverse order; composition matches the station identities rather than pairing rows by position. Values are arbitrary simulation units.

Complete runnable Python (Guide target: `code/04_ts_paired.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_paired__metadata.json`)

Compare two measurements at the same stations (Guide figure: `assets/04_ts_paired__paired.png`)


### 4.1.2 Assemble a variable number of views

A Python list is a convenient place to accumulate components. Construct `HeatmapList(*parts)` after the list is complete; an empty composition is invalid. `add_heatmap(left, right)` is another horizontal constructor. Give heatmaps distinct names if you want unambiguous named selection or independent-axis query dictionaries.

An independent annotation collection is one component even when it contains several tracks. Its list name is the track names joined with ` / `. Individual tracks inside that collection are addressed through the annotation operations described in Chapter 3.

### Assemble panels from a Python sequence

Collect components in an ordinary Python list, then construct one HeatmapList. A narrow categorical status matrix keeps a different colour mapping and remains aligned with the two continuous panels.

Complete runnable Python (Guide target: `code/04_ts_assembly.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_assembly__metadata.json`)

Assemble panels from a Python sequence (Guide figure: `assets/04_ts_assembly__three_panels.png`)


## 4.2 Choose the reference for ordering and groups

Reference selection and panel placement are separate choices. `main_heatmap` takes a unique heatmap name or a zero-based component index, including annotation positions in that index. It must select a heatmap. An annotation-only composition instead takes its identifiers from the first collection.

### 4.2.1 Keep panel placement while changing the ordering source

Selecting another reference leaves the component sequence intact. In `layout="aligned"`, shared names, hierarchy and shared-axis titles are displayed on the selected outer side. Independently packed legends sit outside the complete group. The original heatmap objects retain their own settings for separate export.

`layout="independent"` keeps each component's own names, titles and legends. The observations and shared body geometry are still aligned; this is a presentation setting, not permission to combine unrelated IDs.

### Choose the ordering source without moving panels

The left panel keeps its place while the right panel can become the ordering reference. Explicit source-ID permutations make the two choices easy to compare without random clustering.

Complete runnable Python (Guide target: `code/04_ts_reference.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_reference__metadata.json`)

Choose the ordering source without moving panels (Guide figure: `assets/04_ts_reference__air_reference.png`)

Choose the ordering source without moving panels (Guide figure: `assets/04_ts_reference__water_reference.png`)


### Choose shared outer labels or per-panel presentation

Aligned layout shares the outer station-name band and places legends outside the complete group. Independent layout retains each panel's own names, titles and legend area while the station identities and body geometry still align.

Complete runnable Python (Guide target: `code/04_ts_presentation.py`)

Choose shared outer labels or per-panel presentation (Guide figure: `assets/04_ts_presentation__individual_presentation.png`)

Choose shared outer labels or per-panel presentation (Guide figure: `assets/04_ts_presentation__shared_presentation.png`)


### 4.2.2 Propagate a partition through every view

A row split on a horizontal reference, or a column split on a vertical reference, supplies the common slice boundaries and slice gaps. Only the reference determines this shared partition. Each heatmap continues to control its other axis. A second panel's requested shared-axis body size is replaced by the reference size; its independent-axis size remains its own.

### Carry the reference grouping through every panel

An explicit regional partition and its physical gaps originate in the reference panel. Its companion has a different source order and a deliberately different requested height, yet the displayed row slices and body height follow the reference.

Complete runnable Python (Guide target: `code/04_ts_groups.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_groups__metadata.json`)

Carry the reference grouping through every panel (Guide figure: `assets/04_ts_groups__regions.png`)


### 4.2.3 Configure the analysis before arranging the figure

Clustering distances, linkage methods, k-means partitions, metadata splits and explicit orders belong to the reference `Heatmap`. Configure them there, then compose the panels. For an exact hierarchy, the example requests split `1` explicitly. For a fixed order, `row_order` or `column_order` supplies every source ID and disables clustering on that axis.

`draw` and `HeatmapList.save` accept temporary composition settings such as `main_heatmap`, `gap_mm` and overall titles. They do not accept arbitrary clustering keywords. Unsupported settings raise an error, so a misspelling cannot silently produce a different figure from the one requested.

### Set the analysis before arranging the panels

A clustered reference and a region-defined reference answer different display questions. Each Heatmap is configured before composition; rendering-time composition overrides do not silently change numerical clustering settings.

Complete runnable Python (Guide target: `code/04_ts_configured.py`)

Set the analysis before arranging the panels (Guide figure: `assets/04_ts_configured__clustered.png`)

Set the analysis before arranging the panels (Guide figure: `assets/04_ts_configured__metadata.png`)


## 4.3 Budget physical space for the cells

Horizontal panels share body height; vertical panels share body width. The independent dimensions can differ. Millimetres describe physical layout, while `dpi` sets the corresponding output resolution. The reference DPI is used consistently across the composed scene, including companions originally constructed at another resolution.

### 4.3.1 Separate cell-body dimensions from total component dimensions

`Heatmap(width=..., height=...)` reserves physical millimetres for the cell body. `heatmap_width` and `heatmap_height` constrain the measured component, including its labels, annotations, titles and hierarchy. Legends and outer padding are additional space. Do not supply a body and total-component constraint for the same dimension together.

`re_size` returns a resized copy. On a list, `heatmap="name"` targets one uniquely named heatmap; without that selector it resizes the heatmap children. Independent annotation bands use `resize_annotation` instead.

### Distinguish a body constraint from a component constraint

A total component-width constraint includes measured labels and annotations but excludes independently packed legends and outer page padding. It is solved by adjusting body space, while a body-width request reserves that width for cells alone.

Complete runnable Python (Guide target: `code/04_ts_total_width.py`)

Distinguish a body constraint from a component constraint (Guide figure: `assets/04_ts_total_width__component_constraint.png`)


### 4.3.2 Allocate a body-width budget by weights

Numeric widths are millimetres, not implicit relative units. To create a ratio, divide an explicit available body-width budget by the chosen weights. The resulting figure is wider than that budget because labels, legends, margins and panel clearances still need room. This distinction makes exported dimensions reproducible.

### Allocate physical body widths deliberately

Body width is an absolute millimetre measurement. A second view allocates a 126 mm body-width budget in a 3:2:1 ratio; titles, names, legends and panel clearances add to the final page width.

Complete runnable Python (Guide target: `code/04_ts_widths.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_widths__metadata.json`)

Allocate physical body widths deliberately (Guide figure: `assets/04_ts_widths__fixed.png`)

Allocate physical body widths deliberately (Guide figure: `assets/04_ts_widths__ratio.png`)


### 4.3.3 Set clearances between neighbouring components

`gap_mm` accepts one nonnegative finite length or a sequence with exactly one value per boundary. For three components, a sequence has two entries. Aligned layout shares adjacent outer padding and measures the remaining clearance between content envelopes; it does not promise that cell-body edges are separated by the gap alone.

Selection with a gap vector adds the original intervening boundary gaps between retained components. For example, selecting the first and third components of a three-panel list with gaps `[3, 11]` gives one 14 mm clearance. Reordering uses the sum along the original interval between each newly neighbouring pair. Appending to a vector-configured list keeps its existing gaps and adds 4 mm for each new boundary; reconstruct the list to specify every boundary explicitly.

### Use one clearance or one value per panel boundary

The same three panels use either equal 3 mm clearances or a wider separation before the final check panel. The values describe measured content clearances; label and annotation bands can add visible space between cell bodies.

Complete runnable Python (Guide target: `code/04_ts_gaps.py`)

Use one clearance or one value per panel boundary (Guide figure: `assets/04_ts_gaps__equal.png`)

Use one clearance or one value per panel boundary (Guide figure: `assets/04_ts_gaps__separate_checks.png`)


## 4.4 Give the composition a clear heading

`row_title` and `column_title` on a `HeatmapList` describe the whole figure. The corresponding options on an individual heatmap describe that heatmap or its slices. Overall titles are measured outside child content and legends; they cannot consume space that belongs to cells.

Composition title dictionaries accept scalar `col`, `fontsize` in points, `fontface` and `fontfamily`. Column titles are horizontal above the group; row titles are vertical on the left. Use a single-line string, `None` or an empty string. Rich segmented titles remain available on individual heatmaps through the text-box interface from Chapter 2.

### Give the whole figure its own title

Overall titles frame the complete measured composition, including legends. Panel titles continue to describe the individual matrices. Native text measurement reserves enough space for the group titles.

Complete runnable Python (Guide target: `code/04_ts_titles.py`)

Give the whole figure its own title (Guide figure: `assets/04_ts_titles__campaign.png`)


## 4.5 Keep context tracks and cell bodies aligned

Different top or side annotations require different amounts of space. TileSig aligns matrix-body edges rather than merely aligning outer page rectangles. For horizontal lists, top annotations can differ while row slots remain aligned. In a vertical list, left and right annotations can differ while column slots remain aligned.

### 4.5.1 Preserve physical track sizes

The requested physical thickness of each annotation is retained. Alignment may therefore leave space above a shorter annotation stack. It does not automatically stretch simple tracks, points or bars to equal heights. If equal total thickness is useful, apply `resize_annotation(collection, size=...)` to a copy; this distributes the requested thickness equally across its bands. Specify individual `annotation_height` or `annotation_width` values when the bands should retain different proportions.

### Align cell bodies beneath unequal top tracks

The air panel has a categorical scheduling band and a points track; the water panel has one taller bar track. Body edges align automatically while the requested annotation thicknesses remain physical sizes.

Complete runnable Python (Guide target: `code/04_ts_tracks.py`)

Align cell bodies beneath unequal top tracks (Guide figure: `assets/04_ts_tracks__matched_totals.png`)

Align cell bodies beneath unequal top tracks (Guide figure: `assets/04_ts_tracks__unequal_tracks.png`)


### 4.5.2 Place long annotation names before adding empty space

Annotation labels and axes contribute their measured extents to the layout. A long name on the right may create a visibly wide content envelope. `annotation_name_side`, label rotation, an appropriate font size and concise wording are useful first controls. The layout does not offer a switch that ignores these measured extents: disabling measurement would risk clipping.

### Control annotation label placement before enlarging the page

A descriptive annotation name contributes measured layout space. Moving it to the left changes where that space is reserved; a concise label offers a compact alternative without turning off geometry measurement.

Complete runnable Python (Guide target: `code/04_ts_label_space.py`)

Control annotation label placement before enlarging the page (Guide figure: `assets/04_ts_label_space__concise_name.png`)

Control annotation label placement before enlarging the page (Guide figure: `assets/04_ts_label_space__name_left.png`)

Control annotation label placement before enlarging the page (Guide figure: `assets/04_ts_label_space__name_right.png`)


## 4.6 Treat metadata as independent components

A row-oriented annotation collection may be a component of a horizontal list. A column-oriented collection may be a component of a vertical list. Its orientation must agree with the composition. Indexed Series/DataFrames follow source IDs; positional tracks bind to the reference's original input axis, before its display permutation.

Attached annotations remain part of their heatmap. Independent annotations occupy a component position, contribute to `len(group)` and participate in component selection. This difference matters when selecting panels, changing gaps or placing annotations between matrices.

### Place metadata between matrix panels

Independent row annotations occupy their own component positions. A metadata-only component may precede the first heatmap; the first actual heatmap still supplies the shared station order.

Complete runnable Python (Guide target: `code/04_ts_annotation_components.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_annotation_components__metadata.json`)

Place metadata between matrix panels (Guide figure: `assets/04_ts_annotation_components__between.png`)

Place metadata between matrix panels (Guide figure: `assets/04_ts_annotation_components__leading.png`)


Shared names remain at the outer side in aligned layout, including beside a trailing annotation. When identifiers should be explicit metadata, an `anno_text` band can display them instead. Reserve enough physical width for the text, and suppress the ordinary shared names when duplication would distract.

### Keep station labels readable beside a final annotation

A trailing bar track can share the outer station-name band in aligned mode. A text track provides another explicit representation when names should be part of the metadata itself; labels are attached to station IDs.

Complete runnable Python (Guide target: `code/04_ts_names.py`)

Keep station labels readable beside a final annotation (Guide figure: `assets/04_ts_names__outer_names.png`)

Keep station labels readable beside a final annotation (Guide figure: `assets/04_ts_names__text_track.png`)


### 4.6.1 Compose a metadata-only overview

`HeatmapList` can contain annotation collections without a visible matrix. The first collection supplies the item IDs; the native annotation-only adapter supplies the shared physical length. A collection's ordinary `.save(dpi=..., length_mm=...)` controls its standalone export length. The annotation-only list uses the native 180 mm length at 300 DPI.

For grouped slices, use a configured heatmap reference or prepare separate metadata views per group. The list constructor does not accept `row_split` for an annotation-only composition. No hidden clustering or invented numeric data are added to claim such a partition.

### Build an overview entirely from metadata

A region band, a numerical load track and an explicit station-name track form a composition without a visible matrix. The first indexed annotation supplies station IDs; arbitrary row splitting is configured through a heatmap when needed.

Complete runnable Python (Guide target: `code/04_ts_annotations_only.py`)

Build an overview entirely from metadata (Guide figure: `assets/04_ts_annotations_only__metadata_dashboard.png`)


## 4.7 Stack views along a shared column axis

The vertical operator is `|`. An explicit `HeatmapList(..., direction="vertical")` expresses the same arrangement. Column IDs now form the shared axis: ordering, column splits, column gaps and body width follow the reference. Each panel retains its independent row axis and height.

### 4.7.1 Move observation identity onto the column axis

Transposing a DataFrame is useful when the same stations should become columns in several panels. The measurements themselves are not standardised by this operation. A region Series indexed by station IDs can now supply `column_split`.

### Stack different measurements over shared station columns

Transposition moves station identity onto the horizontal axis. The air and water matrices have different row counts; the vertical composition shares station order and width while preserving each panel height.

Complete runnable Python (Guide target: `code/04_ts_vertical.py`)

Stack different measurements over shared station columns (Guide figure: `assets/04_ts_vertical__regional_columns.png`)

Stack different measurements over shared station columns (Guide figure: `assets/04_ts_vertical__stacked.png`)


### 4.7.2 Combine independent column tracks with attached row context

A column annotation can sit between stacked heatmaps. Row annotations describe the individual measurement axes and remain attached to their own heatmaps. Opposite-direction lists cannot be nested into a general grid; export such compositions separately or use attached context bands where that expresses the intended information.

### Insert a column track between stacked matrices

A column-oriented region band becomes an independent vertical component. Row annotations remain attached to their individual time axes. Mixing directions in a nested HeatmapList is not supported; attached side annotations provide the additional context.

Complete runnable Python (Guide target: `code/04_ts_vertical_context.py`)

Insert a column track between stacked matrices (Guide figure: `assets/04_ts_vertical_context__between_rows.png`)


## 4.8 Select observations and components explicitly

A selection returns copies. `subset_heatmap_list` is the named interface; tuple indexing is a compact alternative. Both use zero-based integer positions, source IDs, slices or boolean masks. Selections must be nonempty and cannot repeat an item. Component names must be unique for named selection.

Integer shared-axis selections refer to the current reference `df` order. An explicit constructor `row_order` or `column_order` has already permuted that DataFrame, so these positions can differ from the original-input positions returned by order queries. Use source IDs when selecting after an explicit permutation.

### 4.8.1 Select rows and panels in a horizontal composition

`group[rows, components]` selects shared station rows and whole list components. With the named function, `rows` is shared and `columns` selects each retained heatmap's independent columns; a common independent-column selector must make sense for every selected heatmap. An annotation component rejects an incompatible independent-axis selection.

Selecting a different set of components retains an explicitly selected reference if it survives. If it is removed, the first remaining heatmap becomes the reference. Selecting an attached track requires an annotation operation on its owning heatmap; it is not a separate list component.

### Select shared observations and whole components

Horizontal tuple indexing means shared rows, then components. Attached tracks remain part of their owning heatmap; independent annotation collections are selected by their component name. A selection returns copies.

Complete runnable Python (Guide target: `code/04_ts_subset.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_subset__metadata.json`)

Select shared observations and whole components (Guide figure: `assets/04_ts_subset__all_components.png`)

Select shared observations and whole components (Guide figure: `assets/04_ts_subset__matrices_only.png`)

Select shared observations and whole components (Guide figure: `assets/04_ts_subset__shared_subset.png`)


### 4.8.2 Select panels and columns in a vertical composition

`group[components, columns]` selects components and shared station columns. A single non-tuple selector, such as `group[[0, 1]]`, always selects components. A string by itself, `group["Water"]`, returns an independent copy of that named component; use a one-item component sequence if a one-component `HeatmapList` is wanted.

### Use vertical indexing along its shared axis

For a vertical list the first selector chooses components and the second chooses shared columns. Named selection of one heatmap returns an independent Heatmap object, rather than a one-component list.

Complete runnable Python (Guide target: `code/04_ts_vertical_subset.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_vertical_subset__metadata.json`)

Use vertical indexing along its shared axis (Guide figure: `assets/04_ts_vertical_subset__one_component.png`)

Use vertical indexing along its shared axis (Guide figure: `assets/04_ts_vertical_subset__selected_columns.png`)


## 4.9 Render the figure and inspect its resolved structure

Construction describes the desired figure; preparation resolves ordering and geometry; export draws it. `prepare(group)` returns the same prepared object. `make_layout(group)` returns a copy of the overall canvas dimensions in pixels. `get_component(group, "0/heatmap_body")` returns a measured component box in pixels and millimetres. Unique component names are aliases, for example `"Air/heatmap_body"`.

### 4.9.1 Save files or obtain SVG text

`group.save(path)` infers format from the filename and returns `None`. PNG, SVG and PDF are the chapter's standard exports. `draw(group)` returns SVG text, while `draw(group, path)` saves and returns the supplied object. Notebook SVG representation is also available. A destination path is the explicit choice when running a standalone Python script.

Temporary composition overrides use a new composition view and retain the source object's settings. The accepted names are the constructor's composition settings; an unsupported name raises `TypeError`. This is separate from `prepare`, which resolves and stores layout state on the supplied object.

### Separate figure construction from an individual export

The same native object can be saved in PNG, SVG and PDF. A composition-only draw override applies to a temporary view and leaves the source settings intact. draw without a destination returns SVG text.

Complete runnable Python (Guide target: `code/04_ts_exports.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_exports__metadata.json`)

Separate figure construction from an individual export (Guide figure: `assets/04_ts_exports__base_export.png`)


### 4.9.2 Recover source positions, IDs and linkage arrays

On a horizontal list, `row_order(group)` returns reference-original row positions; `column_order(group)` returns a dictionary of each heatmap's independent column positions. On a vertical list the roles reverse. Optional `name` selects a heatmap's independent-axis result. On the shared axis, even a named query retains reference-original positions. Use the reference's original input IDs to interpret that array, or read `group.aligned_names` for displayed shared IDs.

`row_dend` and `column_dend` follow the same shared/independent distinction. They return linkage arrays, `None` when no single linkage is available, or dictionaries of those values. They do not turn split layouts into a new list-of-slice-trees abstraction. Annotation-only lists have no independent heatmap queries. Duplicate heatmap names make a dictionary query ambiguous; rename or select a uniquely named component first.

### Recover source positions and the trees behind the display

Queries on the shared axis use the reference heatmap original input positions. Independent-axis queries return a mapping by unique heatmap name, or a single result when name is supplied. Linkage arrays are native trees, not lists of slice-specific trees.

Complete runnable Python (Guide target: `code/04_ts_orders.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_orders__metadata.json`)

Recover source positions and the trees behind the display (Guide figure: `assets/04_ts_orders__ordered.png`)


## 4.10 Apply visual defaults within a controlled context

`ht_opt` gets or sets visual defaults for newly constructed objects in the current context. With no arguments it returns a copied dictionary of the explicitly set defaults, rather than every resolved native default. With a name it returns that stored value, or `None`. `ht_global_opt` is an alias.

Explicit object settings override these defaults. Numerical preparation settings such as z-scoring, clustering distance, filtering and compression cannot be changed through this visual-options interface. Native configuration names are used, for example `column_names_gp` and `row_dend_width_mm`, rather than arbitrary constructor aliases.

Save the previous dictionary and restore it in a `finally` block. `RESET=True` clears stored overrides; including `**previous` in that same call reinstates the earlier state. Changing defaults after a heatmap has been constructed does not restyle that existing object automatically.

### Scope visual defaults and restore the previous context

Global settings are context-local visual defaults for newly created objects. Explicit object settings win. The finally block restores the exact previous state, including when figure construction raises an error.

Complete runnable Python (Guide target: `code/04_ts_global_style.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_global_style__metadata.json`)

Scope visual defaults and restore the previous context (Guide figure: `assets/04_ts_global_style__scoped_style.png`)


## 4.11 Add final margins without stretching the data

`padding_mm` adds nonnegative millimetres around the fully measured composition. A scalar applies to every side. Four values mean **top, right, bottom, left**. Padding is additional to the native measured clearance; zero retains the existing layout. Overall titles, legends and all component boxes are translated consistently.

Margins cannot repair an undersized annotation band or an incorrectly supplied identity map. First reserve enough internal space for the actual labels and axes, then add outer padding for page composition. The full native canvas-size guards still apply after padding and titles are included.

### Reserve additional page margins in physical units

Outer padding is added after measuring panels, legends and overall titles. Four values follow top, right, bottom, left order. It enlarges the page without stretching matrix cells or changing the data.

Complete runnable Python (Guide target: `code/04_ts_padding.py`)

Resolved example metadata (JSON) (Guide target: `assets/04_ts_padding__metadata.json`)

Reserve additional page margins in physical units (Guide figure: `assets/04_ts_padding__extra_margins.png`)

Reserve additional page margins in physical units (Guide figure: `assets/04_ts_padding__measured.png`)


The composition function reference (Guide target: `COMPOSITION_REFERENCE.md`) lists constructor options, public attributes, operators, selection rules, return types and all supported global visual-option keys. Each example above includes a standalone script and native PNG/SVG/PDF exports; query examples also save their resolved metadata as JSON.
