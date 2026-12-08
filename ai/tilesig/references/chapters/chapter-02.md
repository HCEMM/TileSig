> Bundled User Guide text: Chapter 2, Build and control a heatmap. Original: `SINGLE_HEATMAP.md`; website target: `index.html#chapter-2`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 2 Build and control a heatmap

A useful heatmap preserves the meaning of its values while making its structure visible. This chapter builds that figure step by step: choose a scale, name the axes, decide the order, define groups, add graphical rules and export the result. Every dataset here is simulated. Sensor responses, material properties and QC states are illustrative values, not scientific measurements or evidence of biological groups.

The runnable examples use fixed random seeds. Recipes that focus on colours, labels or layout suppress automatic item trees unless they demonstrate trees. The individual heatmaps export PNG, SVG and PDF. The palette and ordering comparisons each export one PNG. Install TileSig from a wheel or source (Guide target: `index.html#intro-1-6`). The single-heatmap function reference (Guide target: `SINGLE_HEATMAP_REFERENCE.md`) lists call signatures, parameters, defaults, accepted values, attributes and return values.

## 2.1 Choose what the colours mean

Use one fixed mapping when colours need to mean the same thing across figures. `colorRamp2` interpolates between explicit breakpoints; values outside them saturate at the endpoint colours. It does not standardise, transform or discard the input. `space="LAB"` and `space="RGB"` select interpolation spaces, not different numerical scales.

`z_score=True` is the native numeric default. On the dense preparation path it standardises each row using the sample standard deviation; the native sparse path uses its population-variance rule and can be selected automatically for data with more than 50% zeros. The configured percentile limit affects displayed z-scores. Set `z_score=False` to preserve supplied units. In these examples every decision about transformation and clustering is explicit. The original input DataFrame is retained by the caller and not modified.

Categorical data use a colour dictionary or `ColorMapping(colors=...)`. Numeric states can also be categorical: an explicit category mapping now selects that path, so there is no interpolation between state codes. All observed levels need colours. Category labels are separate from the internal rendering codes; missing category cells use `na_col` and are not ordinary categories.

For native numeric cells, pass `na_col` explicitly to give partial `NaN` values a separate colour. Use cell-level rendering or centre sampling with matrix compression off. This preserves the prepared numeric values and leaves all-missing axis removal in place. Pass `mask` when you also want a colour for hidden cells.

Numeric missing values need more care: the default CPU preparation drops entirely missing axes and fills remaining numeric missing entries with zero before clustering and standardisation. Those filled numeric entries do not retain a separate missing-value appearance. This is different from the categorical missing-state example. If a different missing-data model is needed, prepare it explicitly before calling `Heatmap`.

### Preserve a measurement scale or show relative profiles

A simulated sensor panel is shown in its supplied units and as row z-scores. A separate panel injects two extreme values while retaining a fixed colour scale. Colours saturate at the endpoints; clipping colours does not remove measurements.

Complete runnable Python (Guide target: `code/02_ts_scales.py`)

Preserve a measurement scale or show relative profiles (Guide figure: `assets/02_ts_scales__outliers.png`)

Preserve a measurement scale or show relative profiles (Guide figure: `assets/02_ts_scales__raw.png`)

Preserve a measurement scale or show relative profiles (Guide figure: `assets/02_ts_scales__zscore.png`)


### QC states, missing values and discrete numbers

Simulated instrument checks have explicit pass/review/fail colours and missing entries. The second plot treats integers as discrete states through a categorical colour mapping rather than a continuous gradient.

Complete runnable Python (Guide target: `code/02_ts_categories.py`)

QC states, missing values and discrete numbers (Guide figure: `assets/02_ts_categories__numeric.png`)

QC states, missing values and discrete numbers (Guide figure: `assets/02_ts_categories__states.png`)


### Compare interpolation on one fixed scale

An evenly spaced artificial gradient isolates the effect of colour interpolation. LAB and RGB share the same breakpoints, matrix and ordering. Cell and outer borders are controlled independently in the second pair.

Complete runnable Python (Guide target: `code/02_ts_colour_spaces.py`)

Compare interpolation on one fixed scale (Guide figure: `assets/02_ts_colour_spaces__body.png`)

Compare interpolation on one fixed scale (Guide figure: `assets/02_ts_colour_spaces__cells.png`)

Compare interpolation on one fixed scale (Guide figure: `assets/02_ts_colour_spaces__lab.png`)

Compare interpolation on one fixed scale (Guide figure: `assets/02_ts_colour_spaces__rgb.png`)


### 2.1.1 Scale either axis and label the cells

Use `scale="row_zscore"` or `"column_zscore"` to centre each row or column and divide by its sample standard deviation. Use `"row_minmax"` or `"column_minmax"` to map that axis's varying profiles to 0–1. A constant profile or one finite observation yields zero. The explicit modes omit nonfinite observations from the reductions and fill remaining missing positions with zero in the prepared matrix. Pass a display `mask` to mark missing cells visibly.

The transformed matrix drives clustering and colour. `vmin` and `vmax` set the colour domain while the scaled values retain their full range. With no explicit limits, min–max uses 0–1 and z-score uses the scaled range, symmetric about zero by default. `scale="none"` selects raw values. Omitting `scale` uses the existing `z_score` behaviour. Choose one control per call.

Set `cell_labels=True` to print the displayed numbers. A DataFrame supplies values or literal text aligned by row and column ID, while an array follows the input positions. `number_format` formats numeric entries and missing label entries leave the cell blank. The z-score comparison prints z-scores in both panels. The min–max comparison prints scaled values on the left and original readings with a review label on the right.

### Compare row and column scaling with native cell labels

The same four benches are measured at four checkpoints. The z-score panels label the transformed values. The min–max panels share a 0–1 colour scale, with scaled labels on the left and a separate matrix of original values and a review note on the right.

Complete runnable Python (Guide target: `code/02_ts_axis_scaling.py`)

Compare row and column scaling with native cell labels (Guide figure: `assets/02_ts_axis_scaling__minmax.png`)

Compare row and column scaling with native cell labels (Guide figure: `assets/02_ts_axis_scaling__zscore.png`)


### 2.1.2 Use a named continuous palette

The native numeric heatmap defaults to `garnet`. Pass a preset name to `col` and append `_r` to reverse its colour sequence. Each preset has five anchors, spaced evenly from the resolved `vmin` to `vmax`, with CIELAB interpolation by default. `heatmap_palettes()` returns the names and their five hex colours in low-to-high order.

```python
import tilesig as ts

limits = dict(z_score=False, vmin=-3, vmax=3)
default_view = ts.Heatmap(matrix, **limits)
named_view = ts.Heatmap(matrix, col="kingfisher", **limits)
reversed_view = ts.Heatmap(matrix, col="kingfisher_r", **limits)

anchors = ts.heatmap_palettes()["garnet"]
manual = ts.colorRamp2([-3, -1, 0, 1, 3], anchors)
manual_view = ts.Heatmap(matrix, col=manual, **limits)
```

Pass your own colour list, a Matplotlib name such as `viridis`, or a `ColorMapping` built with `colorRamp2`. An explicit mapping lets you put the midpoint at zero on an asymmetric scale. Use `col="complexheatmap"` to select the earlier native blue–grey–red scale.

The comparison regenerates the same 1,000 × 1,000 synthetic dataset with seed `4261000`. All panels use the matched diagonal order, four groups on each axis and display limits of −3 and +3.

All built-in continuous palettes on a paired diagonal block matrix (Guide figure: `assets/02_ts_continuous_palettes__overview.png`)

Download the complete palette example (Guide target: `code/02_ts_continuous_palettes.py`). See palette settings for heatmaps and annotations (Guide target: `PALETTES.md`).

## 2.2 Give the figure context

`name` names the heatmap and its legend; `row_title` and `column_title` describe the axes or panel. Titles can be placed on either side of the corresponding axis, with explicit rotation and text style. Plain strings support Unicode characters available in the selected font. Use `row_title_gp` and `column_title_gp` for colour, font size, face and family. Sizes are in points.

Title graphical parameters accept colours, font sizes and faces, plus `fill` and `border` for a measured background. Scalars apply uniformly; short vectors cycle across slices. A native `TextBox`, including one returned by `gt_render`, supplies individually styled text segments. Use Unicode for symbols such as Δ and α; HTML, Markdown and LaTeX formula syntax are not parsed as title markup.

### Titles carry context and units

A sensor panel uses a bottom title and a horizontal row title. A second panel uses a Unicode symbol. Title backgrounds, outlines and segment-level text styles are native. The third view uses a measured TextBox title with independently styled segments; mathematical symbols are Unicode text.

Complete runnable Python (Guide target: `code/02_ts_titles.py`)

Titles carry context and units (Guide figure: `assets/02_ts_titles__placement.png`)

Titles carry context and units (Guide figure: `assets/02_ts_titles__segments.png`)

Titles carry context and units (Guide figure: `assets/02_ts_titles__styled.png`)


## 2.3 Decide what clustering should compare

Ordering changes where an item is drawn, not its identity. For a complete hierarchical tree, explicitly enable clustering and set the corresponding split to `1`. Native split defaults remain unchanged: enabling clustering alone does not request one full-axis hierarchy. A supplied linkage or clustering callable automatically selects the full-tree path unless a split is also supplied.

### 2.3.1 Distances: names, a matrix function or a pairwise function

`clustering_distance_rows` and `clustering_distance_columns` accept metric names or callables. Supported named examples include Euclidean, Manhattan, maximum, Pearson, Spearman and Kendall distances. Correlation distance is one minus the corresponding correlation. A one-argument callable receives an axis matrix and returns a condensed distance vector or a symmetric distance matrix. A two-argument callable receives two row vectors and returns a scalar distance. Column callbacks receive the transposed matrix.

Distances must be finite and nonnegative. Constant profiles can make correlation undefined; choose an explicit distance rule rather than silently accepting NaN. Ward, centroid and median linkage require Euclidean distances. Explicit pairwise distances have quadratic memory requirements and are guarded by `max_clustering_bytes`.

For text categories, calculate meaningful distances from the original states and supply their resulting hierarchy. The mismatch-fraction example compares labels for equality, without treating category codes as a continuous magnitude. A callback on an internally encoded categorical heatmap must not assume it receives the original strings.

### Choose a distance that matches the comparison

Euclidean distance compares absolute responses; correlation distance compares profile shape. Matrix-level and two-vector callbacks are executable. A robust callback clips features to their 10th–90th percentiles. A categorical QC panel uses mismatch fractions calculated from the original strings, with the resulting hierarchy supplied explicitly. Constant correlation profiles need an explicit policy.

Complete runnable Python (Guide target: `code/02_ts_distances.py`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__categorical_distance.png`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__euclidean.png`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__kendall.png`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__pairwise.png`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__pearson.png`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__robust.png`)

Choose a distance that matches the comparison (Guide figure: `assets/02_ts_distances__spearman.png`)


### 2.3.2 Hierarchies and external clustering

Choose `complete`, `average`, `single`, `weighted`, `ward`, `centroid` or `median` for explicit hierarchical linkage. A supplied SciPy linkage is an `(n-1, 4)` numeric array with zero-based leaf/node references. A callable supplied to `cluster_rows` or `cluster_columns` must return such a linkage for that axis. Invalid shapes and nonfinite entries are rejected.

Native automatic, PCA-assisted and large-matrix partitioning options remain available through the configuration fields. They are distinct algorithms; their names do not imply the same tree. Never enable a new method solely to reproduce a pictured order.

### Select a hierarchy or supply a clustering function

A material-response panel compares complete and average linkage. A callable constructs a valid SciPy linkage from the supplied axis matrix. For column clustering, that matrix is transposed by the heatmap interface. A supplied tree and callback must match the axis length.

Complete runnable Python (Guide target: `code/02_ts_linkage.py`)

Select a hierarchy or supply a clustering function (Guide figure: `assets/02_ts_linkage__average.png`)

Select a hierarchy or supply a clustering function (Guide figure: `assets/02_ts_linkage__callable.png`)

Select a hierarchy or supply a clustering function (Guide figure: `assets/02_ts_linkage__complete.png`)


### 2.3.3 Position and style the hierarchy

With two or more displayed blocks on an axis, the native default shows one leaf at the centre of each block. TileSig calculates mean profiles from prepared numeric values or category frequencies from categorical cells and joins adjacent blocks with Euclidean complete linkage. The group tree follows the displayed block order.

On an unsplit, uncompressed axis, the automatic item tree appears for 2–100 retained items after cleaning. Raster reduction leaves that item-count threshold in place. A 99 × 101 matrix shows a row tree only, while a 100 × 100 matrix shows both. A singleton has no branch or reserved band. Set `auto_dendrogram_max_items` to change the inclusive threshold. Zero disables automatic item trees.

Set `row_dendrogram` or `column_dendrogram` to `"auto"`, `"none"`, `"groups"` or `"items"` to choose an axis view. `split_dendrogram="full"` requests the item-level view. Use `item_dendrogram_order="preserve"` to follow the current heatmap order. TileSig rotates a compatible hierarchy or builds a constrained display tree from adjacent profiles. The render report distinguishes those cases. `item_dendrogram_order="tree"` uses an explicitly requested hierarchy to determine the order. The default `"auto"` chooses `"tree"` for a scientific hierarchy and `"preserve"` for a display request alone. A numeric split of `1` requests an item-level hierarchy on the corresponding axis. `row_dend()` and `column_dend()` return the underlying global item linkages when available.

The row band defaults to 6 mm wide and the column band to 6 mm high. Set `row_dend_width` and `column_dend_height` in millimetres, and use `row_dend_side` or `column_dend_side` to move a tree. Set `show_row_dend=False` or `show_column_dend=False` to hide either tree independently of clustering.

Embedded trees accept scalar or merge-indexed `col` and `lwd` in `row_dend_gp` and `column_dend_gp`. Optional `row_dend_node_gp` and `column_dend_node_gp` add native point symbols at merge centres. Their `size` is in millimetres and their `lwd` in points. Styles refer to linkage-row order in the displayed tree and short vectors cycle. A standalone `DendrogramScene`, created with `dendrogramGrob`, exports the hierarchy independently.

### Control the tree separately from matrix values

A supplied hierarchy is placed to the right. Merge-indexed branch styles and optional node symbols are drawn directly in the heatmap; the same hierarchy can also be exported as a standalone native tree.

Complete runnable Python (Guide target: `code/02_ts_tree_style.py`)

Control the tree separately from matrix values (Guide figure: `assets/02_ts_tree_style__branches.png`)

Control the tree separately from matrix values (Guide figure: `assets/02_ts_tree_style__heatmap.png`)


### Compare group and item dendrograms

The same 18 × 12 synthetic matrix, split by cuts of two supplied complete-linkage trees, is shown with the default 6 mm group bands, larger group bands and full item trees at the larger size. All three panels use the same matrix, split boundaries, display order and colour scale.

Complete runnable Python (Guide target: `code/02_ts_split_dendrogram.py`)

Compare group and item dendrograms (Guide figure: `assets/02_ts_split_dendrogram__compact.png`)

Compare group and item dendrograms (Guide figure: `assets/02_ts_split_dendrogram__expanded.png`)

Compare group and item dendrograms (Guide figure: `assets/02_ts_split_dendrogram__full.png`)


### 2.3.4 Rotate branches without changing the hierarchy

`row_dend_reorder` and `column_dend_reorder` accept a boolean or finite weights matching the original axis. `True` uses axis means; an explicit vector defines the native rotation weights. This rotates children at merge nodes. It does not change merge heights or create a new clustering. A manual `row_order` is a separate operation and disables clustering on that axis.

### Rotate a tree without changing its merges

The same material hierarchy is shown with and without explicit leaf-weight rotation. This changes left/right traversal, not the underlying merge heights or cluster membership. A record stores the displayed source-row order for each view.

Complete runnable Python (Guide target: `code/02_ts_tree_rotation.py`)

Rotate a tree without changing its merges (Guide figure: `assets/02_ts_tree_rotation__original.png`)

Rotate a tree without changing its merges (Guide figure: `assets/02_ts_tree_rotation__weighted.png`)


### 2.3.5 Automatically order split and unsplit matrices

Omit `ordering` or pass `ordering="auto"` to let `Heatmap` choose the display order for a numeric matrix. Provide `row_split` and `column_split` as source-indexed label vectors when group memberships are known. A numeric split greater than one requests groups from the selected clustering settings.

| Supplied splits | Automatic display order |
| --- | --- |
| Both axes | Pairs row and column groups to maximise the total mean of the matched blocks. The strongest matched block appears first. |
| Rows only | Keeps the row groups in their input sequence. Each column is placed with the row group in which it has the highest mean. |
| Columns only | Keeps the column groups in their input sequence. Each row is placed with the column group in which it has the highest mean. |
| Neither axis | Orders both axes by angle in a shared two-dimensional SVD projection. A matrix with effective rank below two follows input order. |

The same 1,000 × 1,000 synthetic matrix and colour scale are used in all four panels. Block means determine the alignment in the split panels, followed by local SVD within visible blocks. The unsplit panel uses one shared projection. Each value stays attached to its source row and column.

The same synthetic heatmap with both splits, either split and no split (Guide figure: `assets/02_ts_automatic_ordering__four_cases.png`)

Download the runnable ordering comparison (Guide target: `code/02_ts_automatic_ordering.py`). It generates the matrix and exports the four-panel PNG.

Set `ordering=None` for standard ordering. With no split or requested hierarchy this draws the input order. Explicit `row_order` or `column_order` takes precedence on the corresponding axis. A full hierarchy requested by `row_split=1` or `column_split=1` also takes precedence. Use `ordering="diagonal"` on an unsplit matrix to infer and match discrete groups.

### 2.3.6 Order items within a fixed split

Numeric `Heatmap(ordering="auto")` uses local two-component SVD on each visible split block where clustering is enabled and no stronger order applies. Each row block uses all retained columns and each column block uses all retained rows. Both use the same prepared matrix. If a block has one item or its effective rank is below two, the items follow source order. Both the displayed block order and the membership of each block stay fixed.

Pass `within_block_order="input"` to restore the order in which items occur in the source, or `"svd"` to request the angular method explicitly. `"hierarchical"` uses the selected axis method and metric. When the method and metric are unspecified, it uses Ward and Euclidean distance. `row_within_block_order` and `column_within_block_order` override the common value. An explicit angular or hierarchical mode conflicts with disabled clustering on that axis. Automatic mode respects a fixed order, supplied hierarchy or algorithm binding.

The recipe compares the three modes on the same synthetic split matrix. A second series uses an unsplit subset and shows the angular order with three dendrogram settings. Its JSON record gives each source ID permutation and the resolved display modes. New constrained item trees must fit `max_clustering_bytes` and are limited to 3,000 items per axis.

### Compare local order and dendrogram display

The split panels use one 24 × 18 simulated matrix and a fixed scale. Local SVD is shown with group trees and with full item trees. The unsplit panels compare the angular order with its trees hidden or visible and show a separately requested hierarchical order. A 99 × 101 example displays the automatic row tree.

Complete runnable Python (Guide target: `code/02_ts_within_block_order.py`)

Group and item trees side by side (Guide target: `assets/02_ts_within_block_order_comparison.png`) · Source orders, dendrogram modes and fixed-bin means (Guide target: `assets/02_ts_within_block_order__records.json`)

Split blocks in source order (Guide figure: `assets/02_ts_within_block_order__01_split_input.png`)

Local SVD with group trees (Guide figure: `assets/02_ts_within_block_order__02_split_svd.png`)

Local Ward order with group trees (Guide figure: `assets/02_ts_within_block_order__03_split_hierarchical.png`)

Local SVD with item trees (Guide figure: `assets/02_ts_within_block_order__04_split_full_preserve.png`)

Angular order with trees hidden (Guide figure: `assets/02_ts_within_block_order__05_unsplit_hidden.png`)

Angular order with item trees (Guide figure: `assets/02_ts_within_block_order__06_unsplit_preserve.png`)

Complete-linkage order (Guide figure: `assets/02_ts_within_block_order__07_unsplit_tree.png`)

Automatic display on a 99 × 101 matrix (Guide figure: `assets/02_ts_within_block_order__08_automatic_threshold.png`)


#### Ordering and dendrogram performance

This archived TileSig source comparison uses five measured subprocesses per variant. From loaded data to PNG includes ordering, dendrogram preparation where enabled, layout, drawing and file close. The ratios span synthetic PNG cases. Peak RSS is the whole-process high-water mark through export. The report includes separate SVG and PDF results.

| Comparison | Cases | From loaded data to PNG (time ratio) | Peak RSS ratio |
|---|---:|---:|---:|
| Matched settings, old → new | 8 | 0.69–1.11× | 1.00–1.01× |
| Default settings, old → new | 11 | 0.89–1.64× | 1.00–1.01× |
| Input → local SVD | 1 | 1.45× | 1.01× |
| Input → local hierarchy | 1 | 1.24× | 1.00× |
| Automatic → explicit item display | 1 | 1.02× | 1.00× |
| Automatic → explicit tree order | 1 | 1.01× | 1.00× |

Benchmark methods, figures and raw data (Guide target: `ordering_benchmark/GUIDE.md`)

## 2.4 Supply an exact row or column order

`row_order` and `column_order` accept a complete permutation of zero-based positions or unique source identifiers. They do not accept an incomplete selection; use subsetting for that. Explicit order takes precedence by disabling the corresponding clustering switch. A display-label change does not rename the underlying source identity.

### Set the order by stable labels or zero-based positions

Devices are arranged in a deliberately chosen order, while alternating time points are grouped. The explicit order disables clustering on that axis. Source identifiers remain distinct from the labels printed on the figure.

Complete runnable Python (Guide target: `code/02_ts_orders.py`)

Set the order by stable labels or zero-based positions (Guide figure: `assets/02_ts_orders__manual.png`)


## 2.5 Compute an order from neighbouring-profile similarity

For a seriation workflow, calculate a genuine ordering and pass its permutation or hierarchy to the heatmap. Here SciPy optimal leaf ordering arranges a fixed hierarchy to improve neighbouring-profile similarity under the chosen distances. This is a real calculated order; it is not a replacement name for a manual permutation. Other algorithms can be integrated by supplying their explicit result, with their assumptions and resource costs documented.

### Arrange similar neighbouring profiles

This example actually computes an optimal leaf ordering with SciPy, then supplies the resulting hierarchy. It is a distance-based seriation workflow, not a manually reversed matrix or a claim to implement every seriation algorithm. Pairwise methods need quadratic distance storage.

Complete runnable Python (Guide target: `code/02_ts_seriation.py`)

Arrange similar neighbouring profiles (Guide figure: `assets/02_ts_seriation__optimal.png`)


## 2.6 Separate readable labels from stable IDs

Input axis identifiers must be unique after conversion to strings. Display labels may repeat. `row_labels` and `column_labels` accept a sequence matching the input axis or an identity-to-label dictionary. They follow explicit reordering and object selection.

Control visibility, side, rotation, maximum reserved width/height and font style independently. `label_policy="auto"` selects a readable subset of labels when space is insufficient; `"all"` requests every label. Long labels can be shortened with an ellipsis. Increasing DPI alone does not create more physical space for text.

### Display labels are not source identifiers

Unique sensor IDs can have repeated readable labels. Unicode, rotations, side placement, maximum label space and per-item text styles are illustrated together. Font size is in points; label_policy="all" requests every label and may need a larger canvas.

Complete runnable Python (Guide target: `code/02_ts_labels.py`)

Display labels are not source identifiers (Guide figure: `assets/02_ts_labels__display.png`)


## 2.7 Build explicit groups without losing individual items

Slices are row/column groups displayed with gaps, titles and aligned annotations. A numeric tree cut, supplied metadata and k-means partitioning are different sources of group assignments. Individual matrix rows and columns remain represented; grouping alone does not average them.

### 2.7.1 Partition profiles with repeated k-means

`row_km`/`column_km` request an integer number of groups. Set a positive repeat count and a fixed `random_state` for reproducibility. The native algorithm uses MiniBatchKMeans and aligns repeated labels before voting; its storage grows with items × groups rather than an item-pair consensus matrix. It is not an implementation of every possible consensus-clustering definition.

### Reproducible repeated partitioning

Simulated material batches are partitioned on both axes with a fixed seed. Repeated partitions use the native aligned-vote procedure with MiniBatchKMeans. Splitting changes grouping and order; it does not replace a batch by a cluster mean.

Complete runnable Python (Guide target: `code/02_ts_kmeans.py`)

Reproducible repeated partitioning (Guide figure: `assets/02_ts_kmeans__partitions.png`)


### 2.7.2 Split by one or several metadata variables

Pass a vector, identity-indexed Series or DataFrame to `row_split`/`column_split`. Multiple metadata columns form observed combinations. The current representation joins their labels with ` / `; use category strings that do not create ambiguous combined names. Metadata must cover the selected source IDs. It can be combined with a k-means partition, but k-means plus a scalar tree cut is rejected as ambiguous.

### Combine supplied categories and inferred groups

A two-column metadata table defines a slice for each observed category combination. The second panel combines a supplied production lot with inferred k-means groups. Metadata is indexed by source identity, so its row order can differ from the matrix.

Complete runnable Python (Guide target: `code/02_ts_metadata_split.py`)

Combine supplied categories and inferred groups (Guide figure: `assets/02_ts_metadata_split__combined.png`)

Combine supplied categories and inferred groups (Guide figure: `assets/02_ts_metadata_split__two_fields.png`)


### 2.7.3 Cut a global tree

An integer split with hierarchical clustering cuts a global tree into groups. A supplied global tree can be reused and remains available through `row_dend()` or `column_dend()`. By default the figure draws the group tree. Set `split_dendrogram="full"` to see the item branches of the global tree.

### Cut one global hierarchy into groups

An integer split cuts a supplied global tree. The figure draws the group tree by default, while the original item linkage remains available for extraction.

Complete runnable Python (Guide target: `code/02_ts_tree_cut.py`)

Cut one global hierarchy into groups (Guide figure: `assets/02_ts_tree_cut__cut.png`)


### 2.7.4 Control the sequence of groups

`cluster_row_slices=False` and `cluster_column_slices=False` preserve the native encountered slice sequence. Arrange the input or supply an explicit order when a fixed sequence is required. Enabling slice clustering uses native correlation/average group-profile ordering. pandas category levels alone do not override that sequence contract.

### Keep a deliberate group sequence or cluster group profiles

Three supplied production lots make the group-order decision visible. With group clustering disabled, the native interface preserves Lot 1, Lot 2, Lot 3. Enabling it produces Lot 2, Lot 1, Lot 3 for these profiles. Within-group clustering is enabled in both panels; pandas category levels are not an independent order rule.

Complete runnable Python (Guide target: `code/02_ts_slice_order.py`)

Keep a deliberate group sequence or cluster group profiles (Guide figure: `assets/02_ts_slice_order__profile.png`)

Keep a deliberate group sequence or cluster group profiles (Guide figure: `assets/02_ts_slice_order__supplied.png`)


### 2.7.5 Write useful group titles

Use a sequence containing one string for each resolved slice. Generate informative titles explicitly in Python, for example a lot name and its item count. A scalar nonempty string is a global axis title; it is not interpreted as a template. `None` allows automatic slice titles; an empty string suppresses the corresponding title.

### Name each observed group

A sequence supplies one title per resolved slice. Titles are bound to source identities after layout. Build these labels explicitly in Python; a scalar string is a global title and does not expand a percent-format template.

Complete runnable Python (Guide target: `code/02_ts_slice_titles.py`)

Name each observed group (Guide figure: `assets/02_ts_slice_titles__titles.png`)


### 2.7.6 Style grouped labels and titles

Per-item name styles support vectors of font sizes, colours and faces bound to original source identities. Title colours, sizes, faces and backgrounds may vary by group. Explicit subsetting retains the styles of surviving groups. Use explicit text to identify groups; colour alone should not carry the only group label.

### Style labels and titles without changing groups

Title styles may vary between slices while label styles follow individual source IDs. This example uses separate title colours, font sizes and backgrounds; group identities remain in text. Subsetting retains surviving group styles.

Complete runnable Python (Guide target: `code/02_ts_slice_style.py`)

Style labels and titles without changing groups (Guide figure: `assets/02_ts_slice_style__style.png`)


### 2.7.7 Choose gaps and borders

`row_gap` and `column_gap` accept a nonnegative scalar in millimetres or a vector with one value per adjacent slice pair. Zero is allowed. After subsetting, the gaps between retained groups sum the original intervening gaps; removed cells do not reserve space. Body cells, names, slice titles, trees and annotation tracks use the same gap geometry. `border`/`border_gp` draw slice/body outlines; `rect_gp` controls individual cell outlines. Keep small cells borderless when outlines would dominate the measured signal.

### Make group boundaries explicit

Gaps are millimetres, either one scalar or a sequence with one value per adjacent pair. The three views compare touching groups, uniform spacing and a wider separator before the final group. Cell borders and slice borders are separate controls.

Complete runnable Python (Guide target: `code/02_ts_slice_gaps.py`)

Make group boundaries explicit (Guide figure: `assets/02_ts_slice_gaps__separated.png`)

Make group boundaries explicit (Guide figure: `assets/02_ts_slice_gaps__touching.png`)

Make group boundaries explicit (Guide figure: `assets/02_ts_slice_gaps__unequal.png`)


### 2.7.8 Keep annotation tracks aligned

Attach metadata above, below, left or right. Source-ID alignment keeps it with the corresponding items through grouping and ordering. An annotation does not determine groups unless it is also supplied as a split. The next chapter covers annotation constructors in full; this example demonstrates their interaction with heatmap slices.

### Keep metadata aligned when the heatmap is split

A supplied assay family is shown above the columns and material lot labels beside rows. Both tracks follow the heatmap slices and identities automatically. Annotation construction is introduced here and expanded in the next chapter.

Complete runnable Python (Guide target: `code/02_ts_split_annotations.py`)

Keep metadata aligned when the heatmap is split (Guide figure: `assets/02_ts_split_annotations__tracks.png`)


## 2.8 Choose how much detail reaches the output

Vector cells describe each rectangle separately; a raster body embeds image tiles while labels and other scene elements retain their native geometry. `use_raster` selects the cell representation. `raster_quality` increases raster payload resolution without changing the requested canvas dimensions. PNG is always a raster file even when cells were described individually in the scene.

With `use_raster=None`, the native body becomes a raster when the longer axis has more than 2,000 items and the shorter axis has more than 10. If the raster has fewer pixels than cells, `raster_resize_mat=None` uses area-weighted means for eligible numeric matrices with at least 1,000,000 cells. `False` explicitly samples the centre cell. `True` takes the mean within disjoint bins (BlockMean). A callable receives a private numeric block and returns one real scalar. Categorical cells, cell states and per-cell callbacks use their applicable cell-level paths.

The final item order is applied before numeric compression and raster reduction. Changing the local order can change the items contributing to each pixel. A mean over the whole split block stays the same. To use a heatmap's order for a fixed numerical summary, pass a complete `row_order` or `column_order` to `prepare_block_summary` before the bins are built.

The fetal-lung example shows both upstream column averaging and raster BlockMean. Column averaging at four resolutions (Guide target: `index.html#column-averaging`)

The native engine handles its own raster exports. External graphics-device and image-filter arguments are not part of this interface. Array copies and callback costs still matter; use the separate matrix-source workflows for a bounded input-access contract rather than assuming any dense Heatmap call streams its input.

### Control detail and numerical reduction explicitly

A deliberately small heatmap body maps many measurements to each output pixel. Mean and maximum reduction are applied to numeric blocks before colouring. Supersampling changes raster payload resolution, not the matrix or canvas size. The vector panel uses a smaller matrix so individual cells remain meaningful.

Complete runnable Python (Guide target: `code/02_ts_raster.py`)

Control detail and numerical reduction explicitly (Guide figure: `assets/02_ts_raster__maximum.png`)

Control detail and numerical reduction explicitly (Guide figure: `assets/02_ts_raster__mean.png`)

Control detail and numerical reduction explicitly (Guide figure: `assets/02_ts_raster__quality.png`)

Control detail and numerical reduction explicitly (Guide figure: `assets/02_ts_raster__sample.png`)

Control detail and numerical reduction explicitly (Guide figure: `assets/02_ts_raster__vector.png`)


### 2.8.1 Average the values covered by each pixel

Area weighting uses the fraction of each cell that falls inside the output pixel. It reduces only the axes with fewer pixels than cells and works within each heatmap slice. The matrix, ordering, clustering and scale limits retain their original roles. Pass `raster_resize_mat="area"` to `Heatmap` or `SourceHeatmap` to request this method explicitly, including for matrices below the automatic size threshold.

### Compare centre sampling and area-weighted averaging

A simulated sensor field combines broad response bands with narrow alternating columns. At the same image size, area weighting reveals the broad bands and reduces the stripes caused by sampling.

Complete runnable Python (Guide target: `code/02_ts_area_raster.py`)

Compare centre sampling and area-weighted averaging (Guide figure: `assets/02_ts_area_raster__area.png`)

Compare centre sampling and area-weighted averaging (Guide figure: `assets/02_ts_area_raster__centre.png`)


The six panels use the same 10,000 × 10,000 synthetic input, colour scale and 2,048 × 2,048 pixel body. PyComplexHeatmap 1.8.5 uses its cell-grid renderer. Its API has no built-in area-weighted matrix reduction.

In R ComplexHeatmap 2.25.3, the Lanczos panel uses `use_raster=TRUE` and `raster_by_magick=TRUE`. The device raster panel uses `use_raster=TRUE` and `raster_by_magick=FALSE`. The direct-cell panel uses `use_raster=FALSE` and draws the cells straight to the Cairo PNG device. All three use `raster_resize_mat=FALSE`.

Two TileSig modes, PyComplexHeatmap and three R ComplexHeatmap modes with matching enlarged crops (Guide figure: `assets/02_ts_area_raster_comparison.png`)

The two Cairo paths produced byte-identical PNGs in this example. The device raster path draws to a temporary image and embeds it at the same size. Direct drawing sends the rectangles to the final device. In PDF or SVG, the same switch can determine whether the heatmap body is an embedded image or individual vector cells. Settings and archived measurements for the illustrated modes (Guide target: `assets/02_ts_area_raster_benchmark.json`)

#### Matched BlockMean PNG benchmark

Each package starts from the same loaded 10,000 × 10,000 matrix in source order. All three compute the same 2,048 × 2,048 grid of non-overlapping block means, draw a heatmap body at 72 dpi, and encode and close the PNG. Clustering, labels and legends are off. Each row uses a fresh process. Sampled peak process-tree RAM includes the loaded matrix and covers BlockMean through PNG close.

| Package | From loaded data to PNG (s) | BlockMean within total (s) | Sampled peak RAM (GiB) |
|---|---:|---:|---:|
| TileSig | 0.87 | 0.50 | 1.53 |
| PyComplexHeatmap | 2.95 | 0.63 | 1.45 |
| R ComplexHeatmap | 7.18 | 0.61 | 2.11 |

#### TileSig reduction modes

Each mode starts from the loaded matrix and writes a 2,048 × 2,048-pixel heatmap body. Centre sampling selects one cell per output pixel. Area weighting uses fractional overlap. Fixed-grid BlockMean computes a 2,000 × 2,000 summary of non-overlapping 5 × 5 source-cell blocks inside the same interval. This series reports the median of five fresh workers per mode and the median process high-water mark.

| Mode | From loaded data to PNG (s) | Peak RAM (GiB) | Runs |
|---|---:|---:|---:|
| Centre sampling | 0.94 | 0.69 | 5 |
| Area-weighted mean | 1.67 | 0.71 | 5 |
| Fixed-grid BlockMean | 1.25 | 0.80 | 5 |

Measurements and settings for both benchmarks (JSON) (Guide target: `assets/02_ts_area_raster_loaded_benchmark.json`)

### 2.8.2 Compare means and shares on a fixed grid

Use `prepare_block_summary` when the blocks themselves are the units you want to report. The row and column groups mark boundaries that blocks cannot cross. Each block stores the mean of finite values and the number measured. With a threshold, it also stores the count of values strictly above it. `block_heatmap` keeps both axes in the prepared order when comparing mean and share. The same summary can be exported at different dimensions or DPI.

For example, a single group with values `[0, 10, 1, 11]` has two size-two bin means of `[5, 6]`. A row permutation of `[0, 2, 1, 3]` places the values in the order `[0, 1, 10, 11]` and gives bin means of `[0.5, 10.5]`. The full group mean is 5.5 in both orders.

```python
import numpy as np
import tilesig as ts

matrix = np.array([[1., 4., 6., 2.], [3., 2., 8., np.nan],
                   [2., 1., 3., 9.], [0., 5., 5., 2.]])
summary = ts.prepare_block_summary(
    matrix, block_shape=(2, 2), threshold=3.,
    row_groups=["A", "A", "B", "B"],
    column_groups=["Before", "Before", "After", "After"],
)
ts.block_heatmap(summary, view="both", show_counts=True, dpi=120).save("blocks.svg")
```

The share panel shows hits divided by the measured count. The top-right block has two values above 3 among its three finite observations. Empty blocks are drawn in the missing colour and have no count label.

## 2.9 Add graphical rules to the heatmap body

Choose the smallest callback scope that matches the task. The following interfaces are intentionally distinct and can be used together. They execute during rendering; a callback should be deterministic, should not alter source data, and may run once for each export.

### 2.9.1 Draw cell by cell

`cell_fun(j, i, x, y, w, h, sink)` receives displayed column/row positions and cell-centre geometry in pixels. It does not receive a colour argument. It executes once per displayed cell, so Python overhead scales with the number of cells. A closure referring to an external positional matrix needs explicit alignment after reorder/subset; the example deliberately keeps its input order.

### Mark only measurements that pass a rule

A cell callback adds a small ring only when the displayed source value exceeds a threshold. The example disables reordering so the original-array lookup is unambiguous. With clustering or subsetting, use stable identities through slice_fun instead of capturing positional external arrays.

Complete runnable Python (Guide target: `code/02_ts_cells.py`)

Mark only measurements that pass a rule (Guide figure: `assets/02_ts_cells__threshold.png`)


### 2.9.2 Draw whole layers or use the new slice context

The retained `layer_fun(j, i, sink, layout)` runs once for the whole displayed matrix and receives flattened displayed positions. It builds coordinate-index vectors for all cells; it is not a bounded-memory per-slice protocol.

The new `slice_fun(context)` runs once for each row-slice × column-slice intersection. `HeatmapSliceContext` provides stable `row_ids`/`column_ids`, zero-based slice indices, a read-only lazy `values` property and pixel bounds. Numeric values are the displayed transformed values; categorical values are decoded labels. Reading a large slice may materialise its values for some backends. The context itself does not allocate a full-matrix coordinate grid. It requires both numerical compression factors to remain 1, so aggregate cells are never assigned misleading individual source IDs. Categorical heatmaps also reject numerical compression because averaging category codes has no defined meaning.

`context.rect`, `context.text` and `context.line` draw through the native sinks; line and font sizes use points. Text/line positions use fractions of the slice bounds. `context.cell_center(row, column)` returns a local cell's canvas-pixel centre. Contexts belong to their current render and should not be retained for later drawing. This first implementation is supported by the classic `Heatmap` interface; `SourceHeatmap` rejects it explicitly.

### Add a group-level message with a slice callback

slice_fun receives one context per row-slice/column-slice intersection. Its values and identities follow the displayed order. Helpers draw text, outlines and lines in every native format. Existing layer_fun remains a separate whole-matrix callback; its original four-argument protocol is retained.

Complete runnable Python (Guide target: `code/02_ts_layers.py`)

Add a group-level message with a slice callback (Guide figure: `assets/02_ts_layers__groups.png`)

Add a group-level message with a slice callback (Guide figure: `assets/02_ts_layers__whole.png`)


## 2.10 Specify physical dimensions

`width`/`height` describe the heatmap body in millimetres. Labels, titles, annotations and legends need additional space. `heatmap_width`/`heatmap_height` constrain the complete heatmap component rather than just its body; external packed legends add separately. Do not supply body and total constraints for the same axis together. Infeasible sizes are rejected.

Use `width(plot, unit="mm")` and `height(plot, unit="mm")` to measure the complete native scene. `re_size` returns an independently resized classic object. Pixel budgets remain active. Very large vector scenes can be expensive even when the final physical dimensions are small.

### Specify the heatmap body or the complete component

width/height set body dimensions in millimetres. heatmap_width/heatmap_height constrain the complete heatmap component, including its labels and tree tracks, while packed external legends add separately. An impossible constraint raises an error rather than silently shrinking text.

Complete runnable Python (Guide target: `code/02_ts_dimensions.py`)

Specify the heatmap body or the complete component (Guide figure: `assets/02_ts_dimensions__body.png`)

Specify the heatmap body or the complete component (Guide figure: `assets/02_ts_dimensions__component.png`)


## 2.11 Prepare, render and save deliberately

`Heatmap` constructs an object. `plot.save(path)` writes PNG, SVG or PDF; the suffix selects the format unless `fmt` is supplied. `draw(plot)` returns SVG text for a classic heatmap, while `draw(plot, output_path=...)` delegates to saving. A command-line script should call save explicitly. `show()` opens a local browser workflow and is not needed for export on a headless machine.

For repeated visual views, `prepare_heatmap` creates reusable numeric state and `PreparedHeatmap.heatmap` accepts a documented subset of visual-only options. This avoids repeating numerical work for each appearance. Changes to values, groups, transforms or scientific settings require a new preparation; arbitrary in-place mutation of a prepared view is rejected.

### Build once and export three formats

An explicit preparation creates reusable numerical state. Two visual views share that state while using different body widths and palettes. Every plot below is saved as PNG, SVG and PDF by the standalone script. draw(plot) returns SVG text; save writes a file.

Complete runnable Python (Guide target: `code/02_ts_export.py`)

Build once and export three formats (Guide figure: `assets/02_ts_export__blue_red.png`)

Build once and export three formats (Guide figure: `assets/02_ts_export__teal.png`)


## 2.12 Recover orders and hierarchies

`row_order` and `column_order` return copied flat zero-based arrays in source-axis coordinates. They are not lists grouped by slice. Use these permutations on the original selected matrix when exporting ordered labels or values. The getters trigger numerical preparation if it has not happened yet; an already prepared classic object reuses its result.

`row_dend` and `column_dend` return a copied global SciPy linkage or `None`. A tree assembled for display from independently clustered groups is not necessarily a global linkage and is not silently presented as one. A `Dendrogram` binds a valid linkage to unique labels and exposes copied linkage/order properties.

### Recover source order and a reusable tree

The public getters return copies: flat zero-based permutations for orders and a SciPy linkage array or None for a global tree. A display assembled from independently clustered groups need not have a single global linkage. Use the recovered source IDs to export a correctly ordered table.

Complete runnable Python (Guide target: `code/02_ts_extract.py`)

Recover source order and a reusable tree (Guide figure: `assets/02_ts_extract__hierarchy.png`)


## 2.13 Select part of an existing heatmap

`subset_heatmap(plot, rows=..., columns=...)` creates an independent classic heatmap selection and retains aligned metadata, display labels and compatible trees/settings. Selectors may use labels, positions, slices or boolean masks according to the function reference. DataFrame selection before construction is also valid, but it is a different operation.

An arbitrary external array captured by a callback cannot be automatically subset. Use the current slice context for values and identities, or explicitly rebuild such a closure. Source-backed plots have their own ownership and selection contract; do not assume a classic-object copy operation can duplicate their external resources.

### Select an existing heatmap and retain aligned annotations

This example subsets an existing object, not just its input DataFrame. Source-ID-bound metadata and display labels follow the selected items. Callbacks that capture external arrays cannot be automatically rewritten; the slice callback below reads its current context instead.

Complete runnable Python (Guide target: `code/02_ts_subset.py`)

Select an existing heatmap and retain aligned annotations (Guide figure: `assets/02_ts_subset__parent.png`)

Select an existing heatmap and retain aligned annotations (Guide figure: `assets/02_ts_subset__selection.png`)


## Function reference and review notes

Complete Chapter 2 function and option reference (Guide target: `SINGLE_HEATMAP_REFERENCE.md`) · Example manifest (Guide target: `CHAPTER_02_MANIFEST.json`)

Every numbered subsection above has a runnable example, including rich native titles, independently styled groups, unequal gaps and embedded merge symbols. The Python interfaces use explicit callables and source identities for clustering, calculated seriation, native drawing and subsetting. Numerical missing-value handling, repeated-partition voting and callback protocols have their own stated contracts. This is the current Chapter 2 review checkpoint; it does not claim that every possible option combination or every later chapter is complete.

[Working review reference](https://jokergoo.github.io/ComplexHeatmap-reference/book/a-single-heatmap.html) — retained until this chapter's review is closed. This user guide uses independent simulated datasets, code and explanations.
