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
