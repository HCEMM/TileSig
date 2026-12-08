# Built-in clustering and dimensionality reduction

**Work item 4, 2026-11-12.** The additive algorithm interface introduced
`AlgorithmInput`, `AlgorithmResult`, `AlgorithmRegistry`, `run_algorithm`,
`bind_algorithm` and `algorithm_result`. It retained the existing algorithms
and numerical defaults. See [Algorithm interface](ALGORITHM_INTERFACE.md)
for the exact contracts and CPU and sparse-input limits. The following
inventory draws on historical measurements and audits.

**Addendum, 2026-11-12.** The explicit single-cell API from work items 2–3
exposes CPU Leiden (leidenalg/igraph, RBConfiguration) and Louvain (NetworkX)
through `cluster_cells` and `H5Data.cluster_cells`. Both accept an existing
graph or a k-nearest-neighbour graph built from an explicitly selected
embedding. They live in the single-cell API, separate from the
`ClusterMapPlotter.cluster_method` selector and GUI menu. They return labels
and a report. The original algorithms and defaults below still describe the
historical snapshot. See the [single-cell and dot heatmap guide](SINGLE_CELL_DOT_HEATMAP.md).

This inventory reflects the source on 2026-11-11. It covers the `tilesig`
package and the accompanying project scripts. The R ComplexHeatmap and
PyComplexHeatmap reference code and the full capabilities of installed
dependencies are outside that inventory. The inventory work retained the
existing algorithms.

## Main API and configuration

The entry points are `ClusterMapPlotter(df=..., config=HeatmapConfig(...))`,
`Heatmap(...)` and the `pheatmap(...)` compatibility wrapper.
`cluster_method` selects the algorithm, with `row_cluster_method` and
`col_cluster_method` per axis. The corresponding R-style options are
`clustering_method_rows` and `clustering_method_columns`. The `row_cluster`
and `col_cluster` switches, explicit order, external cluster labels and
supplied linkage trees control how an axis uses the selected algorithm.

Relative source paths are from the project root. The main implementation is
in `src/tilesig/renderer.py`, from
`_compute_clustering` to `_run_clustering` (line 1761 onward).
Dimensionality reduction applies to the clustering workspace. The heatmap
displays the underlying matrix.

| Selector | Algorithm | Location in `renderer.py` | Legacy GUI availability |
|---|---|---|---|
| `auto` (default) | Ward on axes with up to 3,000 items, then PCA + MiniBatchKMeans for larger axes | 1795, threshold at line 21 | —. The GUI defaults to `pca_kmeans`. |
| `ward`, `average`, `complete`, `single` | Euclidean hierarchical agglomeration with fastcluster. The exact-linkage path depends on available resources. | 79, 2004 | Ward, average and single |
| `weighted`, `centroid`, `median` | SciPy hierarchical linkage via the explicit helper | 1780, `clustering.py:9` | — |
| `ward_dynamic`, `average_dynamic`, `complete_dynamic`, `single_dynamic` | Cut the corresponding hierarchical tree at the largest jump in merge height | 2004–2054 | Ward, average and single variants |
| `kmeans` | **MiniBatchKMeans**, preceded by automatic randomized TruncatedSVD for many features | 1802 | Yes |
| `pca_kmeans` | scikit-learn PCA + **MiniBatchKMeans** | 1841 | Yes |
| `pca_ward` | PCA + Ward, with optional cuML PCA and CuPy distances | 1869 | — |
| `pca_euclidean` | scikit-learn PCA + Euclidean distances + **average linkage** | 1917 | — |
| `umap_ward` | umap-learn UMAP + Ward | 1947 | — |
| `tsne_ward` | scikit-learn t-SNE + Ward | 1975 | — |

The `_dynamic` selectors use TileSig's largest-height-jump tree cut.
`dynamicTreeCut.cutreeHybrid` is used in the standalone analysis scripts
listed below. An unrecognised `cluster_method` falls back to Ward in the
normal branch. Account for that behaviour in any future selector redesign.

## Dimensionality reduction paths and defaults

| Algorithm | Where it is used | Parameters and limits |
|---|---|---|
| scikit-learn PCA | `pca_kmeans`, `pca_ward`, `pca_euclidean`, and within-block `dendrogram_mode='pca_hierarchical'` | Main branches use `min(n_pcs or 50, n_items - 1, n_features - 1)`, with a minimum of one component. Within a block the cap is 50. The main PCA branches fully densify sparse input. |
| cuML PCA | The `pca_ward` GPU bridge in `_gpu_linkage_worker.py:52–71` | `n_comp >= 2`. Import or runtime errors fall back to scikit-learn PCA. The worker's fallback log did not identify the backend separately in this snapshot, so tests need instrumentation. GPU PCA is specific to this worker path. |
| Randomized TruncatedSVD | Automatic preliminary step for `kmeans` in `renderer.py:1808–1826` | Used when `n_features > max(200, 2 * n_samples)`. The component count is `min(50, n_samples - 1, n_features - 1)`, with a minimum of one. Supports sparse input and is exposed through `kmeans`. |
| UMAP | `umap_ward` in `renderer.py:1947–1973` | Optional `[umap]` extra. Uses `max(2, min(10, n_items - 2, n_features - 1))` dimensions, umap-learn defaults and the project's `random_state`. Densifies sparse input. The built-in path supplies a clustering embedding. Small-axis edge cases need separate testing. |
| t-SNE | `tsne_ward` in `renderer.py:1975–2001` | Uses `max(1, min(3, n_items - 2, n_features - 1))` dimensions. The scikit-learn default perplexity of 30 requires at least 31 items on that axis. Densifies sparse input. The selector is available through the API for clustering. |

`random_state`, `n_pcs`, `kmeans_n_init` and `kmeans_batch_size` are near
`config.py:163–179`. The `kmeans` branch honours an explicit batch size.
The main `pca_kmeans` branch uses fixed batch sizes of 4,096 rows and
1,024 columns.

## Other active clustering and ordering controls

| API or source location | Behaviour and role |
|---|---|
| `clustering.py:9`, `explicit_linkage` | Seven hierarchical methods. Distance aliases include manhattan → cityblock, maximum → chebyshev, binary → jaccard and pearson → correlation, as well as spearman, kendall and SciPy metrics or callbacks. Ward, centroid and median require Euclidean distance. Supports supplied trees or callbacks and a pairwise-memory budget. |
| `renderer.py:837`, `_reorder_within_clusters`, `dendrogram_mode` | `hierarchical` applies Ward to the original block. `pca_hierarchical` applies scikit-learn PCA followed by Ward. `avg` and `median` apply a stable scalar sort. Groups found in reduced space can undergo additional block ordering in the original space. |
| `renderer.py:750`, group order | `cluster_between_groups` uses correlation distances between group profiles and average linkage. Other branches order groups by mean, median, minimum or maximum. These branches control group order. |
| `r_cluster_controls.py:53`, `Heatmap(row_km/column_km, *_km_repeats)` and the `km` alias | Repeated MiniBatchKMeans partitions, Hungarian label alignment and voting. This is TileSig's own approximation to consensus clustering. It preserves individual rows and columns. |
| `compatibility.py:49` → `compatibility_extra.py:38`, `pheatmap(kmeans_k=...)` | **Full scikit-learn KMeans** with `n_init=10`. Aggregates rows into cluster means and returns membership and centres. |
| `dendrograms.py:210–238` | Exports `cluster_between_groups`, `cluster_within_group`, `make_row_cluster` and `make_column_cluster`. They use the same explicit SciPy linkage helper on group means or within groups. Their defaults are complete linkage and Euclidean distance. |
| `parent_dendrogram.py:63`, `display_linkage` | Uses the helper above to construct a display tree for categorical slices. The analysis linkage is retained separately. |
| `distribution_heatmaps.py:77`, `_ks_columns` | Density and distribution heatmaps can use two-sample Kolmogorov–Smirnov distances and hierarchical linkage. Select `clustering_distance_columns='ks'`. Complete linkage is the default. |

The consensus approximation for `row_km` and `column_km` and the
aggregation in `pheatmap(kmeans_k=...)` are separate workflows. R's `clue`
uses its own consensus method. The exported dendrogram helpers have
independent defaults from the renderer's group-ordering options.

## GPU execution paths

`gpu_bridge.py` calls `_gpu_linkage_worker.py` in-process on local Linux
and through an optional WSL worker on Windows. The main Ward and complete
linkage branches, PCA–Ward and some within-block paths can use the bridge.
**CuPy computes pairwise Euclidean distances. CPU fastcluster or SciPy
performs hierarchical agglomeration.** cuML PCA is used only through the
worker's `pca_n >= 2` path.

`render_backend='cpu'/'cpu_tiled'/'cuda'` and `gpu_raster.py` select how
static image tiles are prepared. The clustering option `use_gpu` controls
a separate stage. Select PCA and the clustering backend independently of
the raster backend.

## GUI and standalone or legacy project code

The GUI menu in
`workbench/scripts/heatmap_app.py:91–100`
contains `pca_kmeans`, `kmeans`, `ward`, `average`, `single`,
`ward_dynamic`, `average_dynamic` and `single_dynamic`. Its
`_plot_config` constructs a `HeatmapConfig` for the same native renderer.
The menu has no dedicated UMAP or cuML PCA selector.

| Location | Algorithm | Role |
|---|---|---|
| `selected/selector.py`, `selected/event_clusterer.py` and `big_selected/event_clusterer.py` under `workbench` | StandardScaler → UMAP → complete linkage → `dynamicTreeCut.cutreeHybrid`, with representative sample selection | Standalone data preparation. These scripts contain the DynamicTreeCut call. |
| `selected/cohort_maker_ComBat.py` | Grouped UMAP + complete linkage/DynamicTreeCut, with additional UMAP QC plots. ComBat and feature selection are separate preprocessing stages. | Standalone cohort workflow. ComBat and ANOVA feature selection belong to preprocessing. |
| `selected/umap_vis.py`, `big_selected/umap_vis.py` | Standardisation and UMAP scatterplots | Standalone analysis visualisation. Heatmaps use the project's OpenCV renderer. |
| `examples/benchmark.py`, `examples/benchmarkcopy.py` under `workbench` | MiniBatchKMeans/SVD and examples using PCA + full KMeans | Historical benchmark and examples. Evaluate the active renderer through its own entry points. |
| `src/tilesig/renderer_old.py` | Legacy hierarchical, KMeans, SVD and PCA branches | Retained historical module. The package and GUI use `renderer.py` as their main implementation. |
| Benchmark-specific annotation and Leiden labels under `validation/` | Predefined groups in benchmark inputs | The benchmark uses the labels as supplied. Choose the explicit single-cell API to compute Leiden or Louvain. |

The main `cluster_method` selector excludes Leiden, Louvain,
DBSCAN/HDBSCAN, spectral clustering, NMF, ICA, MDS and Isomap. Availability
in a dependency is separate from integration into a TileSig entry point.

## Where to change an algorithm later

Identify the layer involved before editing: main row or column grouping,
dimensionality reduction, within-block order, R-style km or pheatmap
aggregation, or the GUI selector. The main implementation points are
`config.py`, `renderer.py:_run_clustering`, the GPU bridge and worker,
`r_cluster_controls.py`, `compatibility_extra.py`, and the GUI combo box
and `_plot_config`. Update the API and configuration guides and targeted
regression coverage for any algorithm change. This inventory documents the
existing behaviour.

The historical runtime evidence and its exact local limits are in
`validation/optional_paths_2026-11-11/REPORT.md`. The source line references
correspond to the snapshot documented here.
