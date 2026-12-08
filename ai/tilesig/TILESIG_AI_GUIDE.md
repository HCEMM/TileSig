# TileSig AI guide

> Target: `tilesig 0.1.3`. Runtime source SHA-256: `15e2fcbd744d8c9419578ffaaed6af7660a74be892cb5d306fd8de09962721fe` (89 Python modules).

This guide describes an exact build. The optional local helper can compare it with the installed package.

Give this document to the assistant and ask for Python code using the public `tilesig` API. Include the matrix orientation, a few source IDs or a safe sample, the names of any metadata columns, the value representation, and the intended figure formats. State any required split memberships, display order, colour limits and tree policy. The examples below run independently with TileSig installed in the active Python 3.10+ environment.

TileSig is currently distributed as a Python package. For RStudio or Seurat, use the Chapter 16 examples that call the Python API through `reticulate`. Full R compatibility is under development.

For research using TileSig, cite the [bioRxiv preprint](https://doi.org/10.64898/2026.12.03.771100) and report the software version or development snapshot used.

## Work from a User Guide chapter

Name the chapter, numbered section, example or figure you want to adapt. A guide URL with its `#anchor` also identifies the section. The full helper pack includes a chapter index at `references/user-guide.md` and the corresponding chapter text. When sharing this Markdown on its own, paste or attach the relevant guide excerpt, script or figure if its details matter.

For example, “Use TileSig guide §3.1, Attach metadata to the correct axis. Align my `cohort` metadata to the sample IDs, add a top track, keep my splits and write a PDF.” Describe your input and intended output in plain language. Use the chapter to choose a workflow and verify the calls against the installed TileSig build.

## Contracts for writing TileSig code

- **Inputs and identities.** Ordinary heatmaps take rows × columns, often features × samples. AnnData is cells × features, and `H5Data.matrix_source()` exposes features × cells. Use DataFrame axes for source IDs. Array axes get positional IDs. IDs must be unique after string conversion. Index split Series and annotation tables by the source IDs on their own axis. Positional vectors follow input order. For numeric heatmaps, all-missing axes can be dropped during cleaning. After preparation, `ts.row_order(plot)` and `ts.column_order(plot)` map uncompressed display order to zero-based positions in the original input. A compressed axis returns display positions.
- **Values and colours.** Numeric `Heatmap` defaults to row z-score (`z_score=True`) with the native clipping and range rules. Pass `z_score=False` for already processed values or requested original units. Specify any log transform, imputation, normalisation or feature selection explicitly. Preserve the user's supplied measurements and interpretation. Use one spelling per option and choose limits explicitly when panels must share a scale. For native heatmaps, `vmin` and `vmax` participate in clipping, so include them in the preparation plan.
- **Ordering with and without groups.** The public numeric `Heatmap` defaults to `ordering="auto"`. With no splits it chooses a shared two-component angular SVD order, with source order for insufficient rank. With one known split axis it uses the strongest group mean to order the opposite axis. With two known split axes it matches groups by their intersection means. Eligible numeric split blocks also get local SVD ordering when clustering is enabled and the axis lacks a fixed order. Use `within_block_order="input"` for source order inside the selected blocks, `ordering=None` with no other ordering controls for unsplit source order, or complete `row_order` and `column_order` permutations for an exact order. With fixed splits, groups must be contiguous in that permutation.
- **Clustering and trees.** In the standard clustering path, a `None` or `0` split skips fitting on that axis. Use `row_split=1` or `column_split=1` with clustering enabled when that axis needs a full scientific hierarchy. Larger integer splits request partitions. Visibility alone preserves order. The default tree policy acts per axis after cleaning. An unsplit, uncompressed axis has an automatic item tree at 2–100 retained items, including 100, subject to the workspace guard. At 0–1 or 101+ the automatic item tree is hidden. Multiple displayed blocks get a group tree by default. Choose `row_dendrogram` / `column_dendrogram` from `"auto"`, `"none"`, `"groups"` or `"items"`. A visible tree may be an order-preserving display tree. Check `plot.render_report["dendrograms"]` after rendering and `ts.row_dend(plot)` / `ts.column_dend(plot)` for available global linkage. Choose `item_dendrogram_order="tree"` when a scientific hierarchy should determine the leaf order.
- **Native output and layouts.** `plot.save()` selects PNG, SVG or PDF from the suffix. `width_mm` and `height_mm` specify body size in millimetres, `dpi` controls raster resolution, and fonts are normally specified in points. Legends and text can add to the final scene. `ts.HeatmapList(a, b, direction="horizontal")` aligns rows by ID. Use `direction="vertical"` to align columns. `main_heatmap` can select the shared-axis reference panel.
- **Raster downsampling.** `raster_resize_mat=None` selects area-weighted averaging for eligible native numeric rasters with at least 1,000,000 cells when the display shrinks the matrix. Each pixel weights the contributing values by their overlap. Use `raster_resize_mat="area"` to request this method explicitly, `True` for BlockMean from earlier releases, or `False` for centre sampling. Chapter 2 covers the eligibility and examples.

## Three complete examples

### Preserve input order and values

```python
from pathlib import Path
import pandas as pd
import tilesig as ts

matrix = pd.DataFrame(
    [[-2, 0, 2], [1, -1, 0], [0, 2, -2]],
    index=["g3", "g1", "g2"], columns=["s2", "s3", "s1"],
)
plot = ts.Heatmap(
    matrix, name="Value", ordering=None, z_score=False,
    row_cluster=False, col_cluster=False, use_gpu=False,
    row_dendrogram="none", column_dendrogram="none",
    vmin=-2, vmax=2, width_mm=70, height_mm=45, dpi=150,
)
output = Path("example-basic")
output.mkdir(exist_ok=True)
for suffix in ("png", "svg", "pdf"):
    plot.save(output / f"values.{suffix}")
assert matrix.index.take(ts.row_order(plot)).tolist() == ["g3", "g1", "g2"]
assert matrix.columns.take(ts.column_order(plot)).tolist() == ["s2", "s3", "s1"]
```

### Align known groups and annotations to columns

```python
import pandas as pd
import tilesig as ts

matrix = pd.DataFrame(
    [[9, 1, 8, 2], [2, 8, 1, 9], [6, 2, 5, 1]],
    index=["g1", "g2", "g3"], columns=["s3", "s1", "s4", "s2"],
)
group = pd.Series({"s1": "A", "s2": "A", "s3": "B", "s4": "B"}, name="Group")
top = ts.HeatmapAnnotation(df=group.to_frame(),
                           col={"Group": {"A": "#4477AA", "B": "#EE6677"}})
plot = ts.Heatmap(matrix, column_split=group, top_annotation=top,
                  within_block_order="input", z_score=False, use_gpu=False)
plot.save("example-groups.svg")
display_ids = matrix.columns.take(ts.column_order(plot)).tolist()
for label in ("A", "B"):
    positions = [i for i, item in enumerate(display_ids) if group[item] == label]
    assert len(positions) == 2 and positions[1] == positions[0] + 1
    assert [display_ids[i] for i in positions] == [item for item in matrix if group[item] == label]
```

### Reuse a fixed grid for means and shares

```python
import pandas as pd
import tilesig as ts

matrix = pd.DataFrame([[1, 2, 3, 4], [5, 6, 7, 8]],
                      index=["g1", "g2"], columns=["s1", "s2", "s3", "s4"])
summary = ts.prepare_block_summary(matrix, block_shape=(2, 2), threshold=6,
                                   column_order=["s4", "s3", "s2", "s1"])
assert summary.means.to_numpy().tolist() == [[5.5, 3.5]]
assert summary.measured.to_numpy().tolist() == [[4, 4]]
assert summary.hits.to_numpy().tolist() == [[2, 0]]
ts.block_heatmap(summary, view="both", show_counts=True).save("example-fixed.svg")
ts.block_heatmap(summary, view="both", width_mm=90).save("example-fixed.pdf")
```

## Choose the right workflow for larger or repeated work

- **Fixed summaries.** `prepare_block_summary()` bins the ordered source, stops bins at group boundaries, and counts finite entries. A threshold share counts values strictly greater than the cutoff and divides by measured entries. Align to the retained source IDs before reusing an order from a heatmap that filtered items. Whole-group means survive within-group permutations. Fixed-bin means can change when those permutations change which entries share a bin. Raster downsampling depends on display geometry, so reuse a `BlockSummary` when numerical bins must stay identical across output sizes.
- **Sparse and backed inputs.** Use `ts.as_matrix_source(...)` for sparse arrays and `H5Data(path, backed="r").matrix_source()` for H5AD. Install the `h5ad` extra and choose X, `layer`, or `raw` deliberately. Keep the owner and source open and stable through export. Pass a workspace budget to `ts.SourceHeatmap(source, ...)` and check `plot.memory_report` after rendering. Clustering, categorical groups and some annotations can select a preflighted full-memory fallback. Workspace and block budgets estimate specific allocations. `H5Data.expr_df` is an explicit dense export.
- **External algorithms.** Use an `AlgorithmResult` bound to complete source IDs, then call `ts.bind_algorithm(plot, "row", result)` or bind on `"col"` before preparation. Record the representation, method, parameters and seed. An external result can supply labels, order and optional linkage. A reduction embedding does not supply a clustering tree. `ts.algorithm_result()` has a separate algorithm-order contract from display reversal.
- **Visual reuse and reproduction.** Use `ts.prepare_heatmap(matrix, **options)` and `prepared.heatmap(**visual_options)` for supported visual variants of one owned numeric preparation. Use a new preparation for new order, scale, clipping, input values or scientific options. `ts.export_bundle(plot, "figure.zip")` records outputs, settings, order and provenance and omits numeric payloads by default. `ts.verify_bundle()` checks integrity. Even with `include_data=True`, original data and preprocessing, external objects, annotations, code, dependencies and fonts may be needed to recreate the result. Compatible builds and a recorded seed support reproduction without guaranteeing byte-identical output.

If a companion pack is available, use its API catalog, recipe index and local lookup script to confirm exact signatures and defaults. When using this document by itself, rely on the examples for these core calls and inspect the public signature of any additional function in the locally installed build.

## User Guide chapter and section map

Name a chapter or exact section number, title, or `index.html#anchor` from the illustrated guide. With the full helper pack, read the matching bundled chapter text and verify calls against `api.json`. With this document alone, use the map to identify the section and request its text or example when needed. A section reference identifies a workflow; it does not give the assistant access to your browser or data.

The complete User Guide contains the figures and downloadable scripts referenced by these texts. Supply the relevant figure or script when an exact visual example is required. Paths beginning `index.html`, `assets/` or `code/` are relative to that full guide, not this helper.

### Chapters

- [Chapter 1: Introduction and installation](#user-guide-chapter-01)
- [Chapter 2: Build and control a heatmap](#user-guide-chapter-02)
- [Chapter 3: Add context around the matrix](#user-guide-chapter-03)
- [Chapter 4: Compose aligned views](#user-guide-chapter-04)
- [Chapter 5: Explain colours and symbols](#user-guide-chapter-05)
- [Chapter 6: Add marks to resolved views](#user-guide-chapter-06)
- [Chapter 7: Read multi-event patterns](#user-guide-chapter-07)
- [Chapter 8: Explore set overlaps](#user-guide-chapter-08)
- [Chapter 9: Take TileSig into other workflows](#user-guide-chapter-09)
- [Chapter 10: Compare distributions and build summary panels](#user-guide-chapter-10)
- [Chapter 11: Add depth to a heatmap](#user-guide-chapter-11)
- [Chapter 12: Map signals along chromosomes](#user-guide-chapter-12)
- [Chapter 13: Build complete analytical figures](#user-guide-chapter-13)
- [Chapter 14: Keep heatmap comparisons consistent](#user-guide-chapter-14)
- [Chapter 15: Signal-profile heatmaps](#user-guide-chapter-15)
- [Chapter 16: Development environments](#user-guide-chapter-16)

<a id="user-guide-chapter-01"></a>

### Chapter 1: Introduction and installation

- **1.1 What is a complex heatmap?** — `index.html#intro-1-1`
- **1.2 Speed and memory efficiency** — `index.html#intro-1-2`
- **1.3 Package names and requirements** — `index.html#intro-1-3`
- **1.4 Create a Python environment** — `index.html#intro-1-4`
- **1.5 Install from PyPI** — `index.html#intro-1-5`
- **1.6 GitHub, source and local wheel installation** — `index.html#intro-1-6`
- **1.7 Check the installation** — `index.html#intro-1-7`
- **1.8 Your first heatmap** — `index.html#intro-1-8`
- **1.9 Common installation questions** — `index.html#intro-1-9`
- **1.10 Continue through the guide** — `index.html#intro-1-10`
- **1.11 TileSig AI helper** — `index.html#intro-1-11`

<a id="user-guide-chapter-02"></a>

### Chapter 2: Build and control a heatmap

- **2.1 Choose what the colours mean** — `index.html#ch2-2-1-choose-what-the-colours-mean`
- **2.1.1 Scale either axis and label the cells** — `index.html#ch2-2-1-1-scale-either-axis-and-label-the-cells`
- **2.1.2 Use a named continuous palette** — `index.html#ch2-2-1-2-use-a-named-continuous-palette`
- **2.2 Give the figure context** — `index.html#ch2-2-2-give-the-figure-context`
- **2.3 Decide what clustering should compare** — `index.html#ch2-2-3-decide-what-clustering-should-compare`
- **2.3.1 Distances: names, a matrix function or a pairwise function** — `index.html#ch2-2-3-1-distances-names-a-matrix-function-or-a-pairwise-function`
- **2.3.2 Hierarchies and external clustering** — `index.html#ch2-2-3-2-hierarchies-and-external-clustering`
- **2.3.3 Position and style the hierarchy** — `index.html#ch2-2-3-3-position-and-style-the-hierarchy`
- **2.3.4 Rotate branches without changing the hierarchy** — `index.html#ch2-2-3-4-rotate-branches-without-changing-the-hierarchy`
- **2.3.5 Automatically order split and unsplit matrices** — `index.html#ch2-2-3-5-automatically-order-split-and-unsplit-matrices`
- **2.3.6 Order items within a fixed split** — `index.html#ch2-2-3-6-order-items-within-a-fixed-split`
- **2.4 Supply an exact row or column order** — `index.html#ch2-2-4-supply-an-exact-row-or-column-order`
- **2.5 Compute an order from neighbouring-profile similarity** — `index.html#ch2-2-5-compute-an-order-from-neighbouring-profile-similarity`
- **2.6 Separate readable labels from stable IDs** — `index.html#ch2-2-6-separate-readable-labels-from-stable-ids`
- **2.7 Build explicit groups without losing individual items** — `index.html#ch2-2-7-build-explicit-groups-without-losing-individual-items`
- **2.7.1 Partition profiles with repeated k-means** — `index.html#ch2-2-7-1-partition-profiles-with-repeated-k-means`
- **2.7.2 Split by one or several metadata variables** — `index.html#ch2-2-7-2-split-by-one-or-several-metadata-variables`
- **2.7.3 Cut a global tree** — `index.html#ch2-2-7-3-cut-a-global-tree`
- **2.7.4 Control the sequence of groups** — `index.html#ch2-2-7-4-control-the-sequence-of-groups`
- **2.7.5 Write useful group titles** — `index.html#ch2-2-7-5-write-useful-group-titles`
- **2.7.6 Style grouped labels and titles** — `index.html#ch2-2-7-6-style-grouped-labels-and-titles`
- **2.7.7 Choose gaps and borders** — `index.html#ch2-2-7-7-choose-gaps-and-borders`
- **2.7.8 Keep annotation tracks aligned** — `index.html#ch2-2-7-8-keep-annotation-tracks-aligned`
- **2.8 Choose how much detail reaches the output** — `index.html#ch2-2-8-choose-how-much-detail-reaches-the-output`
- **2.8.1 Average the values covered by each pixel** — `index.html#ch2-2-8-1-average-the-values-covered-by-each-pixel`
- **2.8.2 Compare means and shares on a fixed grid** — `index.html#ch2-2-8-2-compare-means-and-shares-on-a-fixed-grid`
- **2.9 Add graphical rules to the heatmap body** — `index.html#ch2-2-9-add-graphical-rules-to-the-heatmap-body`
- **2.9.1 Draw cell by cell** — `index.html#ch2-2-9-1-draw-cell-by-cell`
- **2.9.2 Draw whole layers or use the new slice context** — `index.html#ch2-2-9-2-draw-whole-layers-or-use-the-new-slice-context`
- **2.10 Specify physical dimensions** — `index.html#ch2-2-10-specify-physical-dimensions`
- **2.11 Prepare, render and save deliberately** — `index.html#ch2-2-11-prepare-render-and-save-deliberately`
- **2.12 Recover orders and hierarchies** — `index.html#ch2-2-12-recover-orders-and-hierarchies`
- **2.13 Select part of an existing heatmap** — `index.html#ch2-2-13-select-part-of-an-existing-heatmap`

<a id="user-guide-chapter-03"></a>

### Chapter 3: Add context around the matrix

- **3.1 Attach metadata to the correct axis** — `index.html#ch3-3-1-attach-metadata-to-the-correct-axis`
- **3.2 Encode categories and continuous metadata** — `index.html#ch3-3-2-encode-categories-and-continuous-metadata`
- **3.2.1 Add symbols inside metadata cells** — `index.html#ch3-3-2-1-add-symbols-inside-metadata-cells`
- **3.3 Reserve a band for a later drawing** — `index.html#ch3-3-3-reserve-a-band-for-a-later-drawing`
- **3.4 Give groups their own graphical regions** — `index.html#ch3-3-4-give-groups-their-own-graphical-regions`
- **3.4.1 Label the groups actually being displayed** — `index.html#ch3-3-4-1-label-the-groups-actually-being-displayed`
- **3.4.2 Draw a summary inside each block** — `index.html#ch3-3-4-2-draw-a-summary-inside-each-block`
- **3.5 Place small local images beside observations** — `index.html#ch3-3-5-place-small-local-images-beside-observations`
- **3.6 Put measurements on a point scale** — `index.html#ch3-3-6-put-measurements-on-a-point-scale`
- **3.7 Show trends across the displayed item sequence** — `index.html#ch3-3-7-show-trends-across-the-displayed-item-sequence`
- **3.8 Distinguish counts, signed offsets and proportions** — `index.html#ch3-3-8-distinguish-counts-signed-offsets-and-proportions`
- **3.9 Retain replicate variation with boxes** — `index.html#ch3-3-9-retain-replicate-variation-with-boxes`
- **3.10 Make histogram binning explicit** — `index.html#ch3-3-10-make-histogram-binning-explicit`
- **3.11 Choose a density encoding deliberately** — `index.html#ch3-3-11-choose-a-density-encoding-deliberately`
- **3.12 Use overlap to compare distribution profiles** — `index.html#ch3-3-12-use-overlap-to-compare-distribution-profiles`
- **3.13 Fold ordered traces into horizon bands** — `index.html#ch3-3-13-fold-ordered-traces-into-horizon-bands`
- **3.14 Give text enough space and a clear anchor** — `index.html#ch3-3-14-give-text-enough-space-and-a-clear-anchor`
- **3.15 Combine a number with its bar length** — `index.html#ch3-3-15-combine-a-number-with-its-bar-length`
- **3.16 Assign your own graphics to explicit states** — `index.html#ch3-3-16-assign-your-own-graphics-to-explicit-states`
- **3.17 Mark a few observations without labelling every row** — `index.html#ch3-3-17-mark-a-few-observations-without-labelling-every-row`
- **3.18 Connect item groups to a separate panel** — `index.html#ch3-3-18-connect-item-groups-to-a-separate-panel`
- **3.19 Use measured text boxes for longer notes** — `index.html#ch3-3-19-use-measured-text-boxes-for-longer-notes`
- **3.19.1 Construct and measure the note** — `index.html#ch3-3-19-1-construct-and-measure-the-note`
- **3.19.2 Connect notes to displayed row groups** — `index.html#ch3-3-19-2-connect-notes-to-displayed-row-groups`
- **3.20 Summarise items or orthogonal slices** — `index.html#ch3-3-20-summarise-items-or-orthogonal-slices`
- **3.21 Assemble and control complete annotation collections** — `index.html#ch3-3-21-assemble-and-control-complete-annotation-collections`
- **3.21.1 Set common appearance and track visibility** — `index.html#ch3-3-21-1-set-common-appearance-and-track-visibility`
- **3.21.2 Choose physical band sizes** — `index.html#ch3-3-21-2-choose-physical-band-sizes`
- **3.21.3 Set display headings without changing track IDs** — `index.html#ch3-3-21-3-set-display-headings-without-changing-track-ids`
- **3.22 Inspect and reuse annotation objects** — `index.html#ch3-3-22-inspect-and-reuse-annotation-objects`
- **3.23 Build a reusable annotation from a small Python rule** — `index.html#ch3-3-23-build-a-reusable-annotation-from-a-small-python-rule`
- **3.23.1 Use one callback for every displayed item** — `index.html#ch3-3-23-1-use-one-callback-for-every-displayed-item`

<a id="user-guide-chapter-04"></a>

### Chapter 4: Compose aligned views

- **4.1 Establish which observations the panels share** — `index.html#ch4-4-1-establish-which-observations-the-panels-share`
- **4.1.1 Match source identities rather than source positions** — `index.html#ch4-4-1-1-match-source-identities-rather-than-source-positions`
- **4.1.2 Assemble a variable number of views** — `index.html#ch4-4-1-2-assemble-a-variable-number-of-views`
- **4.2 Choose the reference for ordering and groups** — `index.html#ch4-4-2-choose-the-reference-for-ordering-and-groups`
- **4.2.1 Keep panel placement while changing the ordering source** — `index.html#ch4-4-2-1-keep-panel-placement-while-changing-the-ordering-source`
- **4.2.2 Propagate a partition through every view** — `index.html#ch4-4-2-2-propagate-a-partition-through-every-view`
- **4.2.3 Configure the analysis before arranging the figure** — `index.html#ch4-4-2-3-configure-the-analysis-before-arranging-the-figure`
- **4.3 Budget physical space for the cells** — `index.html#ch4-4-3-budget-physical-space-for-the-cells`
- **4.3.1 Separate cell-body dimensions from total component dimensions** — `index.html#ch4-4-3-1-separate-cell-body-dimensions-from-total-component-dimensions`
- **4.3.2 Allocate a body-width budget by weights** — `index.html#ch4-4-3-2-allocate-a-body-width-budget-by-weights`
- **4.3.3 Set clearances between neighbouring components** — `index.html#ch4-4-3-3-set-clearances-between-neighbouring-components`
- **4.4 Give the composition a clear heading** — `index.html#ch4-4-4-give-the-composition-a-clear-heading`
- **4.5 Keep context tracks and cell bodies aligned** — `index.html#ch4-4-5-keep-context-tracks-and-cell-bodies-aligned`
- **4.5.1 Preserve physical track sizes** — `index.html#ch4-4-5-1-preserve-physical-track-sizes`
- **4.5.2 Place long annotation names before adding empty space** — `index.html#ch4-4-5-2-place-long-annotation-names-before-adding-empty-space`
- **4.6 Treat metadata as independent components** — `index.html#ch4-4-6-treat-metadata-as-independent-components`
- **4.6.1 Compose a metadata-only overview** — `index.html#ch4-4-6-1-compose-a-metadata-only-overview`
- **4.7 Stack views along a shared column axis** — `index.html#ch4-4-7-stack-views-along-a-shared-column-axis`
- **4.7.1 Move observation identity onto the column axis** — `index.html#ch4-4-7-1-move-observation-identity-onto-the-column-axis`
- **4.7.2 Combine independent column tracks with attached row context** — `index.html#ch4-4-7-2-combine-independent-column-tracks-with-attached-row-context`
- **4.8 Select observations and components explicitly** — `index.html#ch4-4-8-select-observations-and-components-explicitly`
- **4.8.1 Select rows and panels in a horizontal composition** — `index.html#ch4-4-8-1-select-rows-and-panels-in-a-horizontal-composition`
- **4.8.2 Select panels and columns in a vertical composition** — `index.html#ch4-4-8-2-select-panels-and-columns-in-a-vertical-composition`
- **4.9 Render the figure and inspect its resolved structure** — `index.html#ch4-4-9-render-the-figure-and-inspect-its-resolved-structure`
- **4.9.1 Save files or obtain SVG text** — `index.html#ch4-4-9-1-save-files-or-obtain-svg-text`
- **4.9.2 Recover source positions, IDs and linkage arrays** — `index.html#ch4-4-9-2-recover-source-positions-ids-and-linkage-arrays`
- **4.10 Apply visual defaults within a controlled context** — `index.html#ch4-4-10-apply-visual-defaults-within-a-controlled-context`
- **4.11 Add final margins without stretching the data** — `index.html#ch4-4-11-add-final-margins-without-stretching-the-data`

<a id="user-guide-chapter-05"></a>

### Chapter 5: Explain colours and symbols

- **5.1 Start with the colour mapping** — `index.html#ch5-5-1-start-with-the-colour-mapping`
- **5.1.1 Separate colour anchors from reading marks** — `index.html#ch5-5-1-1-separate-colour-anchors-from-reading-marks`
- **5.1.2 Keep category identity and missingness explicit** — `index.html#ch5-5-1-2-keep-category-identity-and-missingness-explicit`
- **5.2 Make a numeric key readable** — `index.html#ch5-5-2-make-a-numeric-key-readable`
- **5.2.1 Control the bar body and orientation** — `index.html#ch5-5-2-1-control-the-bar-body-and-orientation`
- **5.2.2 Style the text that carries the meaning** — `index.html#ch5-5-2-2-style-the-text-that-carries-the-meaning`
- **5.2.3 Resolve nearby labels without moving their values** — `index.html#ch5-5-2-3-resolve-nearby-labels-without-moving-their-values`
- **5.2.4 Choose tick bands and precision** — `index.html#ch5-5-2-4-choose-tick-bands-and-precision`
- **5.3 Explain deliberate changes in scale geometry** — `index.html#ch5-5-3-explain-deliberate-changes-in-scale-geometry`
- **5.3.1 Reverse presentation while retaining the mapping** — `index.html#ch5-5-3-1-reverse-presentation-while-retaining-the-mapping`
- **5.3.2 Give intervals equal or weighted visual lengths** — `index.html#ch5-5-3-2-give-intervals-equal-or-weighted-visual-lengths`
- **5.3.3 Distinguish a colour threshold from a data claim** — `index.html#ch5-5-3-3-distinguish-a-colour-threshold-from-a-data-claim`
- **5.4 Arrange named keys for categories** — `index.html#ch5-5-4-arrange-named-keys-for-categories`
- **5.4.1 Sample reference colours without binning the matrix** — `index.html#ch5-5-4-1-sample-reference-colours-without-binning-the-matrix`
- **5.4.2 Fill rows or columns in a predictable order** — `index.html#ch5-5-4-2-fill-rows-or-columns-in-a-predictable-order`
- **5.4.3 Allow descriptions to occupy multiple lines** — `index.html#ch5-5-4-3-allow-descriptions-to-occupy-multiple-lines`
- **5.5 Match the marks used in the figure** — `index.html#ch5-5-5-match-the-marks-used-in-the-figure`
- **5.5.1 Use symbols with distinct visual roles** — `index.html#ch5-5-5-1-use-symbols-with-distinct-visual-roles`
- **5.5.2 Draw an explicit custom key** — `index.html#ch5-5-5-2-draw-an-explicit-custom-key`
- **5.6 Pack and measure a complete explanation** — `index.html#ch5-5-6-pack-and-measure-a-complete-explanation`
- **5.6.1 Wrap complete legends within physical bounds** — `index.html#ch5-5-6-1-wrap-complete-legends-within-physical-bounds`
- **5.6.2 Measure the object that will actually be exported** — `index.html#ch5-5-6-2-measure-the-object-that-will-actually-be-exported`
- **5.7 Attach keys to their source tracks** — `index.html#ch5-5-7-attach-keys-to-their-source-tracks`
- **5.7.1 Configure numeric and categorical context together** — `index.html#ch5-5-7-1-configure-numeric-and-categorical-context-together`
- **5.7.2 Hide a key while retaining its observations** — `index.html#ch5-5-7-2-hide-a-key-while-retaining-its-observations`
- **5.7.3 Change automatic key presentation without changing cells** — `index.html#ch5-5-7-3-change-automatic-key-presentation-without-changing-cells`
- **5.8 Place and share explanations across panels** — `index.html#ch5-5-8-place-and-share-explanations-across-panels`
- **5.8.1 Separate the location from each key's direction** — `index.html#ch5-5-8-1-separate-the-location-from-each-key-s-direction`
- **5.8.2 Move annotations into the matrix-key region** — `index.html#ch5-5-8-2-move-annotations-into-the-matrix-key-region`
- **5.8.3 Share only definitions that mean the same thing** — `index.html#ch5-5-8-3-share-only-definitions-that-mean-the-same-thing`
- **5.9 Add and reuse custom explanations** — `index.html#ch5-5-9-add-and-reuse-custom-explanations`
- **5.9.1 Add semantic keys for complex marks** — `index.html#ch5-5-9-1-add-semantic-keys-for-complex-marks`
- **5.9.2 Extract a key from a configured source** — `index.html#ch5-5-9-2-extract-a-key-from-a-configured-source`

<a id="user-guide-chapter-06"></a>

### Chapter 6: Add marks to resolved views

- **6.1 Register marks on an object** — `index.html#ch6-6-1-register-marks-on-an-object`
- **6.1.1 Separate preparation from drawing** — `index.html#ch6-6-1-1-separate-preparation-from-drawing`
- **6.1.2 Discover the regions that actually exist** — `index.html#ch6-6-1-2-discover-the-regions-that-actually-exist`
- **6.2 Choose the coordinate system deliberately** — `index.html#ch6-6-2-choose-the-coordinate-system-deliberately`
- **6.2.1 Draw rectangles, lines, circles and text** — `index.html#ch6-6-2-1-draw-rectangles-lines-circles-and-text`
- **6.2.2 Relate fractions to physical measurements** — `index.html#ch6-6-2-2-relate-fractions-to-physical-measurements`
- **6.2.3 Inset a frame and give it numeric domains** — `index.html#ch6-6-2-3-inset-a-frame-and-give-it-numeric-domains`
- **6.2.4 Match the scale of an existing numeric track** — `index.html#ch6-6-2-4-match-the-scale-of-an-existing-numeric-track`
- **6.3 Target the final order and selected slices** — `index.html#ch6-6-3-target-the-final-order-and-selected-slices`
- **6.3.1 Locate an observation by source identity** — `index.html#ch6-6-3-1-locate-an-observation-by-source-identity`
- **6.3.2 Select a row slice, column slice or tile** — `index.html#ch6-6-3-2-select-a-row-slice-column-slice-or-tile`
- **6.3.3 Follow visible name envelopes** — `index.html#ch6-6-3-3-follow-visible-name-envelopes`
- **6.3.4 Keep slice titles attached to their own slice** — `index.html#ch6-6-3-4-keep-slice-titles-attached-to-their-own-slice`
- **6.3.5 Explain spans in an existing hierarchy** — `index.html#ch6-6-3-5-explain-spans-in-an-existing-hierarchy`
- **6.4 Annotate the context bands precisely** — `index.html#ch6-6-4-annotate-the-context-bands-precisely`
- **6.4.1 Let each annotation follow its own axis** — `index.html#ch6-6-4-1-let-each-annotation-follow-its-own-axis`
- **6.4.2 Disambiguate repeated track labels** — `index.html#ch6-6-4-2-disambiguate-repeated-track-labels`
- **6.4.3 Draw brackets in a reserved side band** — `index.html#ch6-6-4-3-draw-brackets-in-a-reserved-side-band`
- **6.5 Add explanations to complete compositions** — `index.html#ch6-6-5-add-explanations-to-complete-compositions`
- **6.5.1 Use the same target in horizontal and vertical layouts** — `index.html#ch6-6-5-1-use-the-same-target-in-horizontal-and-vertical-layouts`
- **6.5.2 Reserve margins before adding headings** — `index.html#ch6-6-5-2-reserve-margins-before-adding-headings`
- **6.5.3 Make the summary calculation explicit** — `index.html#ch6-6-5-3-make-the-summary-calculation-explicit`
- **6.6 Keep marks consistent with exported data** — `index.html#ch6-6-6-keep-marks-consistent-with-exported-data`
- **6.6.1 Place distribution quantiles on value bins** — `index.html#ch6-6-6-1-place-distribution-quantiles-on-value-bins`
- **6.6.2 Export the full page or a measured crop** — `index.html#ch6-6-6-2-export-the-full-page-or-a-measured-crop`
- **6.6.3 Make repeated exports reproducible** — `index.html#ch6-6-6-3-make-repeated-exports-reproducible`
- **6.7 Drawing contract and practical limits** — `index.html#ch6-6-7-drawing-contract-and-practical-limits`

<a id="user-guide-chapter-07"></a>

### Chapter 7: Read multi-event patterns

- **7.1 Understand what a cell and a summary count** — `index.html#ch7-7-1-understand-what-a-cell-and-a-summary-count`
- **7.1.1 Start with a named event table** — `index.html#ch7-7-1-1-start-with-a-named-event-table`
- **7.1.2 Separate type occurrences from affected runs** — `index.html#ch7-7-1-2-separate-type-occurrences-from-affected-runs`
- **7.1.3 Read an OncoPrint of gene alterations** — `index.html#ch7-7-1-3-read-an-oncoprint-of-gene-alterations`
- **7.2 Choose an input representation** — `index.html#ch7-7-2-choose-an-input-representation`
- **7.2.1 Parse scalar strings deliberately** — `index.html#ch7-7-2-1-parse-scalar-strings-deliberately`
- **7.2.2 Use a binary matrix for each type** — `index.html#ch7-7-2-2-use-a-binary-matrix-for-each-type`
- **7.2.3 Align incomplete identity sets explicitly** — `index.html#ch7-7-2-3-align-incomplete-identity-sets-explicitly`
- **7.2.4 Import a local tabular source without losing labels** — `index.html#ch7-7-2-4-import-a-local-tabular-source-without-losing-labels`
- **7.2.5 Build an OncoPrint from long-form event records** — `index.html#ch7-7-2-5-build-an-oncoprint-from-long-form-event-records`
- **7.3 Design event marks and their explanation** — `index.html#ch7-7-3-design-event-marks-and-their-explanation`
- **7.3.1 Generate rectangles and circles** — `index.html#ch7-7-3-1-generate-rectangles-and-circles`
- **7.3.2 Make the layer order visible** — `index.html#ch7-7-3-2-make-the-layer-order-visible`
- **7.3.3 Distinguish the base field from a background callback** — `index.html#ch7-7-3-3-distinguish-the-base-field-from-a-background-callback`
- **7.3.4 Handle the whole active combination in one callback** — `index.html#ch7-7-3-4-handle-the-whole-active-combination-in-one-callback`
- **7.3.5 Preview the combinations before building a large view** — `index.html#ch7-7-3-5-preview-the-combinations-before-building-a-large-view`
- **7.4 Add secondary information without double-counting it** — `index.html#ch7-7-4-add-secondary-information-without-double-counting-it`
- **7.4.1 Select the primary types for bars and percentages** — `index.html#ch7-7-4-1-select-the-primary-types-for-bars-and-percentages`
- **7.4.2 Batch callbacks with the same semantics** — `index.html#ch7-7-4-2-batch-callbacks-with-the-same-semantics`
- **7.4.3 Interpret optional indices after layout** — `index.html#ch7-7-4-3-interpret-optional-indices-after-layout`
- **7.5 Control the displayed structure** — `index.html#ch7-7-5-control-the-displayed-structure`
- **7.5.1 Give names and percentages their own space** — `index.html#ch7-7-5-1-give-names-and-percentages-their-own-space`
- **7.5.2 Filter empty display axes with a stated denominator** — `index.html#ch7-7-5-2-filter-empty-display-axes-with-a-stated-denominator`
- **7.5.3 Choose input, pattern or explicit order** — `index.html#ch7-7-5-3-choose-input-pattern-or-explicit-order`
- **7.5.4 Use named groups and physical gaps** — `index.html#ch7-7-5-4-use-named-groups-and-physical-gaps`
- **7.6 Configure the event summaries** — `index.html#ch7-7-6-configure-the-event-summaries`
- **7.6.1 Select types and dimensions independently on each axis** — `index.html#ch7-7-6-1-select-types-and-dimensions-independently-on-each-axis`
- **7.6.2 Read stacked fractions as co-occurring type fractions** — `index.html#ch7-7-6-2-read-stacked-fractions-as-co-occurring-type-fractions`
- **7.6.3 Move a summary and reverse its numeric axis** — `index.html#ch7-7-6-3-move-a-summary-and-reverse-its-numeric-axis`
- **7.6.4 Combine summaries with identity-bound metadata** — `index.html#ch7-7-6-4-combine-summaries-with-identity-bound-metadata`
- **7.7 Assemble related panels with matching identities** — `index.html#ch7-7-7-assemble-related-panels-with-matching-identities`
- **7.7.1 Compare events with a numeric module panel** — `index.html#ch7-7-7-1-compare-events-with-a-numeric-module-panel`
- **7.7.2 Compare events with numeric run metrics** — `index.html#ch7-7-7-2-compare-events-with-numeric-run-metrics`
- **7.7.3 Apply shared row groups to the composition** — `index.html#ch7-7-7-3-apply-shared-row-groups-to-the-composition`
- **7.7.4 Preserve source meaning through object operations** — `index.html#ch7-7-7-4-preserve-source-meaning-through-object-operations`
- **7.7.5 Rebuild when the intended cohort changes** — `index.html#ch7-7-7-5-rebuild-when-the-intended-cohort-changes`
- **7.8 Export and inspect the source contract** — `index.html#ch7-7-8-export-and-inspect-the-source-contract`

<a id="user-guide-chapter-08"></a>

### Chapter 8: Explore set overlaps

- **8.1 Start with a small overlap view** — `index.html#ch8-8-1-start-with-a-small-overlap-view`
- **8.2 Prepare membership and its universe** — `index.html#ch8-8-2-prepare-membership-and-its-universe`
- **8.2.1 Use lists or a binary source table** — `index.html#ch8-8-2-1-use-lists-or-a-binary-source-table`
- **8.2.2 Specify known outside identities** — `index.html#ch8-8-2-2-specify-known-outside-identities`
- **8.2.3 Supply an outside count when IDs are unavailable** — `index.html#ch8-8-2-3-supply-an-outside-count-when-ids-are-unavailable`
- **8.3 Give each query a precise meaning** — `index.html#ch8-8-3-give-each-query-a-precise-meaning`
- **8.3.1 Compare distinct, intersect and union** — `index.html#ch8-8-3-1-compare-distinct-intersect-and-union`
- **8.3.2 Use a measure other than item count** — `index.html#ch8-8-3-2-use-a-measure-other-than-item-count`
- **8.4 Inspect, select and align combination matrices** — `index.html#ch8-8-4-inspect-select-and-align-combination-matrices`
- **8.4.1 Separate bits, measures and source membership** — `index.html#ch8-8-4-1-separate-bits-measures-and-source-membership`
- **8.4.2 Filter displayed queries** — `index.html#ch8-8-4-2-filter-displayed-queries`
- **8.4.3 Rebuild queries when the selected sets change** — `index.html#ch8-8-4-3-rebuild-queries-when-the-selected-sets-change`
- **8.4.4 Include empty sets and absent queries** — `index.html#ch8-8-4-4-include-empty-sets-and-absent-queries`
- **8.4.5 Normalize several sources to shared queries** — `index.html#ch8-8-4-5-normalize-several-sources-to-shared-queries`
- **8.5 Control orientation, order and marks** — `index.html#ch8-8-5-control-orientation-order-and-marks`
- **8.5.1 Set the plot orientation explicitly** — `index.html#ch8-8-5-1-set-the-plot-orientation-explicitly`
- **8.5.2 Build complete display permutations** — `index.html#ch8-8-5-2-build-complete-display-permutations`
- **8.5.3 Style dots, connectors and backgrounds** — `index.html#ch8-8-5-3-style-dots-connectors-and-backgrounds`
- **8.5.4 Highlight named query patterns** — `index.html#ch8-8-5-4-highlight-named-query-patterns`
- **8.6 Design summaries and companion panels** — `index.html#ch8-8-6-design-summaries-and-companion-panels`
- **8.6.1 Give bars explicit scales and label space** — `index.html#ch8-8-6-1-give-bars-explicit-scales-and-label-space`
- **8.6.2 Choose the side and count direction** — `index.html#ch8-8-6-2-choose-the-side-and-count-direction`
- **8.6.3 Combine size bars with metadata** — `index.html#ch8-8-6-3-combine-size-bars-with-metadata`
- **8.6.4 Share one dot field across several measures** — `index.html#ch8-8-6-4-share-one-dot-field-across-several-measures`
- **8.6.5 Add a native overlay to resolved geometry** — `index.html#ch8-8-6-5-add-a-native-overlay-to-resolved-geometry`
- **8.6.6 Align set rows with a numeric companion** — `index.html#ch8-8-6-6-align-set-rows-with-a-numeric-companion`
- **8.6.7 Align query columns with a numeric companion** — `index.html#ch8-8-6-7-align-query-columns-with-a-numeric-companion`
- **8.6.8 Distinguish a display edit from a new source** — `index.html#ch8-8-6-8-distinguish-a-display-edit-from-a-new-source`
- **8.7 Compare groups from a local task table** — `index.html#ch8-8-7-compare-groups-from-a-local-task-table`
- **8.7.1 Import a reproducible source** — `index.html#ch8-8-7-1-import-a-reproducible-source`
- **8.7.2 Compare counts with shared ranges** — `index.html#ch8-8-7-2-compare-counts-with-shared-ranges`
- **8.7.3 Compare fractions with named denominators** — `index.html#ch8-8-7-3-compare-fractions-with-named-denominators`
- **8.7.4 Inspect measurements within each query** — `index.html#ch8-8-7-4-inspect-measurements-within-each-query`
- **8.8 Work with covered ranges** — `index.html#ch8-8-8-work-with-covered-ranges`
- **8.8.1 Count coverage rather than input records** — `index.html#ch8-8-8-1-count-coverage-rather-than-input-records`
- **8.8.2 Clip to known coordinates and extract the outside ranges** — `index.html#ch8-8-8-2-clip-to-known-coordinates-and-extract-the-outside-ranges`
- **8.8.3 Add range-level summaries and readable units** — `index.html#ch8-8-8-3-add-range-level-summaries-and-readable-units`
- **8.8.4 Declare coordinate, strand and budget policies** — `index.html#ch8-8-8-4-declare-coordinate-strand-and-budget-policies`
- **8.9 Export and use the function reference** — `index.html#ch8-8-9-export-and-use-the-function-reference`

<a id="user-guide-chapter-09"></a>

### Chapter 9: Take TileSig into other workflows

- **9.1 Build a heatmap with pheatmap** — `index.html#ch9-9-1-build-a-heatmap-with-pheatmap`
- **9.1.1 Cluster and label a calibration matrix** — `index.html#ch9-9-1-1-cluster-and-label-a-calibration-matrix`
- **9.1.2 Map familiar arguments to TileSig** — `index.html#ch9-9-1-2-map-familiar-arguments-to-tilesig`
- **9.1.3 Inspect the order and compare a reference** — `index.html#ch9-9-1-3-inspect-the-order-and-compare-a-reference`
- **9.2 Align a Matplotlib chart with a heatmap** — `index.html#ch9-9-2-align-a-matplotlib-chart-with-a-heatmap`
- **9.2.1 Match the profile to the matrix columns** — `index.html#ch9-9-2-1-match-the-profile-to-the-matrix-columns`
- **9.2.2 Export the assembled figure** — `index.html#ch9-9-2-2-export-the-assembled-figure`
- **9.3 Style text in native figures** — `index.html#ch9-9-3-style-text-in-native-figures`
- **9.3.1 Titles and slice titles** — `index.html#ch9-9-3-1-titles-and-slice-titles`
- **9.3.2 Row and column names** — `index.html#ch9-9-3-2-row-and-column-names`
- **9.3.3 Annotation titles** — `index.html#ch9-9-3-3-annotation-titles`
- **9.3.4 Annotation text** — `index.html#ch9-9-3-4-annotation-text`
- **9.3.5 Legend text** — `index.html#ch9-9-3-5-legend-text`
- **9.3.6 Format separate segments in a text box** — `index.html#ch9-9-3-6-format-separate-segments-in-a-text-box`
- **9.4 Display a static heatmap in Streamlit** — `index.html#ch9-9-4-display-a-static-heatmap-in-streamlit`
- **9.4.1 Run the example app** — `index.html#ch9-9-4-1-run-the-example-app`
- **9.4.2 Hand an SVG to the app** — `index.html#ch9-9-4-2-hand-an-svg-to-the-app`
- **9.5 Draw directly in the RStudio Plots pane** — `index.html#ch9-9-5-draw-directly-in-the-rstudio-plots-pane`
- **9.5.1 Pass an R matrix to TileSig** — `index.html#ch9-9-5-1-pass-an-r-matrix-to-tilesig`
- **9.5.2 Memory after loading a large matrix in R** — `index.html#ch9-9-5-2-memory-after-loading-a-large-matrix-in-r`

<a id="user-guide-chapter-10"></a>

### Chapter 10: Compare distributions and build summary panels

- **10.1 Read distributions on a common scale** — `index.html#ch10-10-1-read-distributions-on-a-common-scale`
- **10.1.1 Show shape, quantiles and the mean** — `index.html#ch10-10-1-1-show-shape-quantiles-and-the-mean`
- **10.1.2 Cluster samples and align an observation count** — `index.html#ch10-10-1-2-cluster-samples-and-align-an-observation-count`
- **10.1.3 Choose histogram counts, proportions or densities** — `index.html#ch10-10-1-3-choose-histogram-counts-proportions-or-densities`
- **10.1.4 Set the support, units and colours** — `index.html#ch10-10-1-4-set-the-support-units-and-colours`
- **10.1.5 Compare threshold exceedance rates** — `index.html#ch10-10-1-5-compare-threshold-exceedance-rates`
- **10.2 Build a multi-metric summary by shared identity** — `index.html#ch10-10-2-build-a-multi-metric-summary-by-shared-identity`
- **10.2.1 Keep time, volume and proportions legible** — `index.html#ch10-10-2-1-keep-time-volume-and-proportions-legible`
- **10.2.2 Align rows, groups and legend keys** — `index.html#ch10-10-2-2-align-rows-groups-and-legend-keys`
- **10.3 Two more views for common summary questions** — `index.html#ch10-10-3-two-more-views-for-common-summary-questions`
- **10.3.1 Show paired changes alongside observed levels** — `index.html#ch10-10-3-1-show-paired-changes-alongside-observed-levels`
- **10.3.2 Show the denominator behind a rate** — `index.html#ch10-10-3-2-show-the-denominator-behind-a-rate`
- **10.3.3 Further plot ideas** — `index.html#ch10-10-3-3-further-plot-ideas`
- **10.4 Show categories on a dot heatmap** — `index.html#ch10-10-4-show-categories-on-a-dot-heatmap`
- **10.4.1 Map columns from a long table** — `index.html#ch10-10-4-1-map-columns-from-a-long-table`
- **10.4.2 Read colour, area and shape separately** — `index.html#ch10-10-4-2-read-colour-area-and-shape-separately`

<a id="user-guide-chapter-11"></a>

### Chapter 11: Add depth to a heatmap

- **11.1 Read values through colour and height** — `index.html#ch11-11-1-read-values-through-colour-and-height`
- **11.1.1 Compare the same matrix in two views** — `index.html#ch11-11-1-1-compare-the-same-matrix-in-two-views`
- **11.1.2 Choose the base behind the prisms** — `index.html#ch11-11-1-2-choose-the-base-behind-the-prisms`
- **11.1.3 Understand local normalization and clipping** — `index.html#ch11-11-1-3-understand-local-normalization-and-clipping`
- **11.2 Control prism geometry and physical size** — `index.html#ch11-11-2-control-prism-geometry-and-physical-size`
- **11.2.1 Allocate width, height and depth** — `index.html#ch11-11-2-1-allocate-width-height-and-depth`
- **11.2.2 Set a fixed projection angle** — `index.html#ch11-11-2-2-set-a-fixed-projection-angle`
- **11.2.3 Give the maximum front height in millimetres** — `index.html#ch11-11-2-3-give-the-maximum-front-height-in-millimetres`
- **11.2.4 Separate page resolution from body dimensions** — `index.html#ch11-11-2-4-separate-page-resolution-from-body-dimensions`
- **11.2.5 Keep titles and keys outside the cell footprints** — `index.html#ch11-11-2-5-keep-titles-and-keys-outside-the-cell-footprints`
- **11.3 Retain matrix structure and context** — `index.html#ch11-11-3-retain-matrix-structure-and-context`
- **11.3.1 Decide whether to show the clustering trees** — `index.html#ch11-11-3-1-decide-whether-to-show-the-clustering-trees`
- **11.3.2 Use named slices and unequal gaps** — `index.html#ch11-11-3-2-use-named-slices-and-unequal-gaps`
- **11.3.3 Add independent metadata on the margins** — `index.html#ch11-11-3-3-add-independent-metadata-on-the-margins`
- **11.3.4 Append a native drawing layer** — `index.html#ch11-11-3-4-append-a-native-drawing-layer`
- **11.3.5 Align a numeric companion along sensor rows** — `index.html#ch11-11-3-5-align-a-numeric-companion-along-sensor-rows`
- **11.3.6 Stack a flat and projected view along passes** — `index.html#ch11-11-3-6-stack-a-flat-and-projected-view-along-passes`
- **11.3.7 Copy, subset and rename a projected object** — `index.html#ch11-11-3-7-copy-subset-and-rename-a-projected-object`
- **11.4 Project a distribution matrix** — `index.html#ch11-11-4-project-a-distribution-matrix`
- **11.4.1 Distinguish smoothed density from binned frequency** — `index.html#ch11-11-4-1-distinguish-smoothed-density-from-binned-frequency`
- **11.4.2 Choose count, proportion or density** — `index.html#ch11-11-4-2-choose-count-proportion-or-density`
- **11.4.3 State edge membership for explicit bins** — `index.html#ch11-11-4-3-state-edge-membership-for-explicit-bins`
- **11.5 Draw custom prisms through the native primitives** — `index.html#ch11-11-5-draw-custom-prisms-through-the-native-primitives`
- **11.5.1 Use explicit front-face coordinates** — `index.html#ch11-11-5-1-use-explicit-front-face-coordinates`
- **11.5.2 Place prisms from ordinary cell callbacks** — `index.html#ch11-11-5-2-place-prisms-from-ordinary-cell-callbacks`
- **11.6 Assemble a small ordered application** — `index.html#ch11-11-6-assemble-a-small-ordered-application`
- **11.6.1 Preserve a time-like axis and selected labels** — `index.html#ch11-11-6-1-preserve-a-time-like-axis-and-selected-labels`
- **11.6.2 Check input and scene budgets** — `index.html#ch11-11-6-2-check-input-and-scene-budgets`
- **11.7 Export and inspect the callable contracts** — `index.html#ch11-11-7-export-and-inspect-the-callable-contracts`

<a id="user-guide-chapter-12"></a>

### Chapter 12: Map signals along chromosomes

- **12.1 Define the coordinate axis** — `index.html#ch12-12-1-define-the-coordinate-axis`
- **12.1.1 Tile a named assembly** — `index.html#ch12-12-1-1-tile-a-named-assembly`
- **12.1.2 Convert coordinates explicitly** — `index.html#ch12-12-1-2-convert-coordinates-explicitly`
- **12.2 Measure signal and coverage separately** — `index.html#ch12-12-2-measure-signal-and-coverage-separately`
- **12.2.1 Choose a numeric overlap summary** — `index.html#ch12-12-2-1-choose-a-numeric-overlap-summary`
- **12.2.2 Keep missing windows distinct from zero** — `index.html#ch12-12-2-2-keep-missing-windows-distinct-from-zero`
- **12.2.3 Discrete states and overlap flags** — `index.html#ch12-12-2-3-discrete-states-and-overlap-flags`
- **12.3 Align tracks on the same genome** — `index.html#ch12-12-3-align-tracks-on-the-same-genome`
- **12.3.1 Stack measurements, segment states and annotations** — `index.html#ch12-12-3-1-stack-measurements-segment-states-and-annotations`
- **12.3.2 Match landmarks and choose an orientation** — `index.html#ch12-12-3-2-match-landmarks-and-choose-an-orientation`
- **12.3.3 Align accessibility and CpG methylation** — `index.html#ch12-12-3-3-align-accessibility-and-cpg-methylation`
- **12.4 Zoom and compare** — `index.html#ch12-12-4-zoom-and-compare`
- **12.4.1 See strand-specific signal in one locus** — `index.html#ch12-12-4-1-see-strand-specific-signal-in-one-locus`
- **12.4.2 Require coverage before showing a difference** — `index.html#ch12-12-4-2-require-coverage-before-showing-a-difference`
- **12.5 Input and output checklist** — `index.html#ch12-12-5-input-and-output-checklist`

<a id="user-guide-chapter-13"></a>

### Chapter 13: Build complete analytical figures

- **13.1 Read expression timing in context** — `index.html#ch13-13-1-read-expression-timing-in-context`
- **13.1.1 Pair relative patterns with observed levels** — `index.html#ch13-13-1-1-pair-relative-patterns-with-observed-levels`
- **13.1.2 Align feature categories and lengths** — `index.html#ch13-13-1-2-align-feature-categories-and-lengths`
- **13.2 Follow incidents over time** — `index.html#ch13-13-2-follow-incidents-over-time`
- **13.2.1 Keep the time axis chronological** — `index.html#ch13-13-2-1-keep-the-time-axis-chronological`
- **13.2.2 Read totals on both margins** — `index.html#ch13-13-2-2-read-totals-on-both-margins`
- **13.3 Link single-cell detail to group summaries** — `index.html#ch13-13-3-link-single-cell-detail-to-group-summaries`
- **13.3.1 Retain variation within known groups** — `index.html#ch13-13-3-1-retain-variation-within-known-groups`
- **13.3.2 Encode mean and detection separately** — `index.html#ch13-13-3-2-encode-mean-and-detection-separately`
- **13.4 Align methylation with another assay** — `index.html#ch13-13-4-align-methylation-with-another-assay`
- **13.4.1 Preserve paired sample identities** — `index.html#ch13-13-4-1-preserve-paired-sample-identities`
- **13.4.2 Add a descriptive association panel** — `index.html#ch13-13-4-2-add-a-descriptive-association-panel`
- **13.5 Read methylation profiles around an anchor** — `index.html#ch13-13-5-read-methylation-profiles-around-an-anchor`
- **13.5.1 Use an explicit anchor and signed offsets** — `index.html#ch13-13-5-1-use-an-explicit-anchor-and-signed-offsets`
- **13.5.2 Include the amount of supporting data** — `index.html#ch13-13-5-2-include-the-amount-of-supporting-data`
- **13.6 Compare paired trials and their distributions** — `index.html#ch13-13-6-compare-paired-trials-and-their-distributions`
- **13.6.1 Keep changes paired by trial** — `index.html#ch13-13-6-1-keep-changes-paired-by-trial`
- **13.6.2 Put two boxplots beside each row** — `index.html#ch13-13-6-2-put-two-boxplots-beside-each-row`
- **13.7 Three additional applications** — `index.html#ch13-13-7-three-additional-applications`
- **13.7.1 Draw a signed correlation triangle** — `index.html#ch13-13-7-1-draw-a-signed-correlation-triangle`
- **13.7.2 Read classification errors with their denominators** — `index.html#ch13-13-7-2-read-classification-errors-with-their-denominators`
- **13.7.3 Align overlapping events with a measured signal** — `index.html#ch13-13-7-3-align-overlapping-events-with-a-measured-signal`

<a id="user-guide-chapter-14"></a>

### Chapter 14: Keep heatmap comparisons consistent

- **14.1 Fix the physical size of each cell** — `index.html#ch14-14-1-fix-the-physical-size-of-each-cell`
- **14.1.1 Size the body from the displayed matrix** — `index.html#ch14-14-1-1-size-the-body-from-the-displayed-matrix`
- **14.1.2 Check the geometry at export** — `index.html#ch14-14-1-2-check-the-geometry-at-export`
- **14.2 Carry a reference order to another measurement** — `index.html#ch14-14-2-carry-a-reference-order-to-another-measurement`
- **14.2.1 Save the baseline order as IDs** — `index.html#ch14-14-2-1-save-the-baseline-order-as-ids`
- **14.2.2 Match the follow-up on both axes** — `index.html#ch14-14-2-2-match-the-follow-up-on-both-axes`
- **14.3 Make exceptions visible on a fixed scale** — `index.html#ch14-14-3-make-exceptions-visible-on-a-fixed-scale`
- **14.3.1 Label readings beyond the colour limits** — `index.html#ch14-14-3-1-label-readings-beyond-the-colour-limits`
- **14.3.2 Draw missing cells as an explicit state** — `index.html#ch14-14-3-2-draw-missing-cells-as-an-explicit-state`
- **14.4 Export a figure with its settings and order** — `index.html#ch14-14-4-export-a-figure-with-its-settings-and-order`
- **14.4.1 Choose how much to include** — `index.html#ch14-14-4-1-choose-how-much-to-include`
- **14.4.2 Verify the files and read the displayed order** — `index.html#ch14-14-4-2-verify-the-files-and-read-the-displayed-order`

<a id="user-guide-chapter-15"></a>

### Chapter 15: Signal-profile heatmaps

- **15.1 One signal and a pooled mean profile** — `index.html#16_signal_single`
- **15.1.1 Read the figure** — `index.html#ch15-1-read`
- **15.1.2 Run the example** — `index.html#ch15-1-run`
- **15.2 Known groups across three aligned signals** — `index.html#16_signal_groups`
- **15.2.1 Read the figure** — `index.html#ch15-2-read`
- **15.2.2 Run the example** — `index.html#ch15-2-run`
- **15.3 Wide parent matrix and an exact centre crop** — `index.html#16_signal_windows`
- **15.3.1 Read the figure** — `index.html#ch15-3-read`
- **15.3.2 Run the example** — `index.html#ch15-3-run`
- **15.4 K-means groups from region-level signal means** — `index.html#16_signal_kmeans`
- **15.4.1 Read the figure** — `index.html#ch15-4-read`
- **15.4.2 Run the example** — `index.html#ch15-4-run`
- **15.5 Separate and shared scales from one preparation** — `index.html#16_signal_scales`
- **15.5.1 Read the figure** — `index.html#ch15-5-read`
- **15.5.2 Run the example** — `index.html#ch15-5-run`
- **15.6 Trace where a paired signal moves** — `index.html#16_signal_paired_change`
- **15.6.1 Read the figure** — `index.html#ch15-6-read`
- **15.6.2 Run the example** — `index.html#ch15-6-run`
- **15.7 Orient opposing signals to the same direction** — `index.html#16_signal_direction`
- **15.7.1 Read the figure** — `index.html#ch15-7-read`
- **15.7.2 Run the example** — `index.html#ch15-7-run`
- **15.8 Reveal the main pulse and its echo by sorting the rows** — `index.html#16_signal_peak_order`
- **15.8.1 Read the figure** — `index.html#ch15-8-read`
- **15.8.2 Run the example** — `index.html#ch15-8-run`

<a id="user-guide-chapter-16"></a>

### Chapter 16: Development environments

- **16.1 PyCharm** — `index.html#development-16-1`
- **16.2 RStudio** — `index.html#development-16-2`
- **16.2.1 Seurat: PBMC 3K tutorial data** — `index.html#development-16-2-1`
- **16.2.2 Set up RStudio and run the complete example** — `index.html#development-16-2-2`
- **16.2.3 Full R code** — `index.html#development-16-2-3`
- **16.2.4 Read the large split heatmap and marker panel** — `index.html#development-16-2-4`
- **16.2.5 Use your own Seurat object** — `index.html#development-16-2-5`
- **16.2.6 Bulk RNA-seq: an FPKM data.frame with six sample groups** — `index.html#development-16-2-6`
- **16.2.7 Set up and run the bulk example in RStudio** — `index.html#development-16-2-7`
- **16.2.8 Full R code for the bulk data.frame example** — `index.html#development-16-2-8`
- **16.2.9 Read the 10,000-gene bulk heatmap** — `index.html#development-16-2-9`
- **16.2.10 Use expression and annotations already loaded in R** — `index.html#development-16-2-10`
- **16.3 Jupyter notebook** — `index.html#development-16-3`
- **16.4 Compare the same 10,000 × 10,000 PNG export** — `index.html#development-16-4`
