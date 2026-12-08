# TileSig API inventory and R ComplexHeatmap correspondence

## Targeted API and R review, 2026-11-30

`tilesig.__all__` exposes 236 names and the API reference lists 237 entries
including the dotted comparison alias. `HeatmapConfig` has 123 dataclass
fields. The targeted review compared ComplexHeatmap 2.30.0 release source and
book workflows and recorded seven specific limits with native alternatives.
The individual historical argument statuses below retain their original meaning.
[Confirmed limits](R_COMPLEXHEATMAP_GAPS.md)

## Earlier API audit, 2026-11-25

At the time of this audit, the Python package exposed 236 names through `__all__`. The searchable reference lists 237 entries including `getattr(ts, 'compare_heatmap.2')`. `HeatmapConfig` has 113 fields. The audit compared the code with the official R ComplexHeatmap 2.28.0 manual and its book's feature families. The earlier detailed register lists all 210 distinct exported names and method generics from the local ComplexHeatmap 2.25.3 namespace. This count describes namespace coverage. The [R compatibility guide](R_COMPATIBILITY.md) documents current parameter and semantic differences.

In a local R probe, the package drew an explicitly ordered annotated composition, an OncoPrint, an UpSet plot, and a frequency heatmap. Python fixes covered original row and column positions, shared grids for block means and shares, explicit clustering and gaps in `pheatmap`, and an explicitly supplied missing-value colour. The [User Guide](USER_GUIDE.md) and [API reference](API_REFERENCE.md) document the verified contracts. Full verification of R semantics remains open.

On Linux with Python 3.12, the source test run passed 2,031 tests and skipped 6 CUDA tests because a device was unavailable. The test that targeted an older wheel in `dist/` was repeated against a fresh temporary local build. All four package tests, the import, and PNG/SVG/PDF export passed. The 15 User Guide chapters and updated fixed-grid material supplied 17 small examples for execution. The local site links, searchable API, and downloadable gallery were also checked.

### Work identified after the audit

1. Create manuscript figures, refresh the real-data User Guide examples, and rerun the benchmarks, including the synthetic measurements.
2. Apply the final name in the package, imports, API, User Guide, and API reference.
3. Prepare a PyPI-compatible distribution and test on native Windows and macOS. At the audit date, the external handoff was planned to contain the User Guide site and a copyable test prompt for another Codex subscription. See [release preparation](PYPI_RELEASE.md) and the [current test prompt](../release/test_kit/CODEX_TEST_PROMPT.md) for the delivered handoff.

The remainder records the source state of 2026-11-11 and the addendum of 2026-11-12. The counts and source line labels in that historical inventory refer to those snapshots.

**Addendum, 2026-11-12.** Work packages 2 and 3 added the public entries `GroupSummary`, `CellClusteringResult`, `aggregate_groups`, `cluster_cells`, and `DotHeatmap`. H5Data gained an explicit X/layer/raw path. These changes followed the inventory below, so its counts retain their historical meaning. Full R parity remained unverified (`full_R_parity=False`). See [single-cell and dot heatmaps](SINGLE_CELL_DOT_HEATMAP.md) for usage and limits.

The 2026-11-11 snapshot describes `tilesig 0.1.0.dev0`, its Python/OpenCV namespace, and retained audit evidence. The R register uses the project's ComplexHeatmap 2.25.3 copy. The snapshot documents an audit of these sources and evidence.

**TileSig provides a broad Python heatmap feature set through its own high-performance renderer. It covers many R ComplexHeatmap tasks and still requires changes for some R workflows.** The audit proposed improving ease of use, direct access to large data, and reproducible re-rendering.

## 1. What the inventory counts

| Metric | 2026-11-11 value | Meaning |
|---|---:|---|
| Exported package names | 211 | Includes version metadata |
| Public callable names | 210 | 151 function names plus 59 class names |
| Distinct Python callable objects | 194 | The other 16 names are aliases |
| HeatmapConfig fields | 112 | The original 111 plus `render_backend`. Some older counts predate that field. |
| R register symbols | 210 | R functions, class constructors, methods, and operators |
| R register argument records | 1,023 | Individual argument records across the registered symbols |
| Identical names in both lists | 128 | Literal name matches only |
| R symbols with itemised native source decisions | 28 | 471 argument records |
| R symbols outside the itemised source review | 182 | 552 argument records |

The two totals of 210 refer to different sets. One R operation can map to several Python methods, and several R methods can use one Python helper. TileSig also provides its own data-source, GPU, and configuration entries. Every registered R symbol resolves to a Python target. That check covers namespace and method availability. Argument behaviour requires separate verification.

Full R parity remains `False` for every registry entry. The audit has yet to verify any complete R contract in all details. Name matches, test counts, and the number of source decisions cannot establish a compatibility percentage.

## 2. Feature families

The counts cover exported names in this inventory's grouping, including classes and aliases. Appendix A lists all 210 names, and Appendix B gives the R correspondences.

| Feature family | Names | Main interfaces | Uses |
|---|---:|---|---|
| Native entry points, data sources, and configuration | 8 | `ClusterMapPlotter`, `HeatmapConfig`, `Appearance`, `H5Data`, `read_h5ad`, `MatrixSource`, `as_matrix_source`, `SourceHeatmap` | Native rendering, configuration, AnnData/H5AD, explicit bounded block reads |
| Heatmaps, composition, and object operations | 31 | `Heatmap`, `HeatmapList`, `draw`, `add_heatmap`, `pheatmap`, `prepare`, `make_layout`, `subset_heatmap`, `heatmap_summary` | Single or multiple panels, composition, subsetting, dimensions, names, and component access |
| Annotations and annotation operations | 66 | `HeatmapAnnotation`, `rowAnnotation`, `columnAnnotation`, `anno_*`, native annotation classes | Four-sided metadata, small charts, images, labels, zoom panels, and custom drawing |
| Colours and legends | 14 | `ColorMapping`, `colorRamp2`, `Legend`, `packLegend`, `map_to_colors`, `ht_opt` | Categorical and continuous mappings, LAB/RGB/sRGB interpolation, legends, and global visual options |
| Dendrograms, clustering, and ordering | 19 | `row_order`, `column_order`, `row_dend`, `column_dend`, `Dendrogram`, `cluster_between_groups`, `make_row_cluster` | Create or inspect orders and trees, group trees, and custom hierarchical trees |
| Sets and UpSet | 22 | `UpSet`, `make_comb_mat`, `CombinationMatrix`, `make_interval_comb_mat`, `comb_size`, `extract_comb` | Intersections, sizes, summaries, interval-based set operations, and UpSet annotations |
| OncoPrint | 7 | `oncoPrint`, `alter_graphic`, `test_alter_fun`, `unify_mat_list`, `anno_oncoprint_barplot` | Multiple alterations per cell, frequency bars, and custom event graphics |
| Distribution and 3D heatmaps | 4 | `densityHeatmap`, `frequencyHeatmap`, `Heatmap3D`, `bar3D` | Distributions, frequencies, and 3D-style cell graphics |
| Decoration, axes, and text | 27 | `decorate_heatmap_body`, `decorate_annotation`, `decorate_*`, `textbox_grob`, `max_text_width`, `annotation_axis_grob` | Follow-up drawing, component dimensions, axes, and grouped text boxes |
| Matrix and genomic helpers | 8 | `dist2`, `pindex`, `restore_matrix`, `bin_genome`, `normalize_genomic_signals_to_bins`, `convert_intervals` | Indexing, matrix restoration, distances, genomic binning, and interval conversion |
| Reference comparison | 4 | `HeatmapComparison`, `compare_heatmap`, `compare_heatmap2`, `compare_pheatmap` | Compare native figures with a supplied reference image, values, or order |

### Annotation families

Most annotations work on either axis under their respective side-selection contracts. The `anno_*` factories have corresponding native classes.

| Type | Examples | Main use |
|---|---|---|
| Categorical or continuous strip | `anno_simple`, `SimpleAnnotation`, `ColorAnnotation` | Sample and group metadata, including continuous values |
| Bar chart | `anno_barplot`, `StackedBarAnnotation` | Simple and stacked quantities |
| Boxplots and distributions | `anno_boxplot`, `anno_histogram`, `anno_density`, `anno_joyplot` | Display differences in distributions |
| Points and lines | `anno_points`, `anno_lines` | Continuous sample attributes and profiles |
| Text and labels | `anno_text`, `anno_mark`, `anno_textbox`, `GroupedTextboxAnnotation` | Names, labels with connector lines, and grouped explanations |
| Blocks and summaries | `anno_block`, `anno_summary`, `anno_numeric`, `ExpressionAnnotation` | Group labels, number formatting, and aggregated sample attributes |
| Images and horizon plots | `anno_image`, `anno_horizon` | External image metadata and compact profiles |
| Zoom panels, custom drawing, and spacing | `anno_zoom`, `anno_link`, `anno_customize`, `anno_empty`, `AnnotationPanel` | Native panel callbacks, linked details, and reserved space |

`SummaryAnnotation` and `anno_summary` already offer a basis for group-summary extensions. `anno_link` and `anno_zoom` use native alias and callback contracts. The full R viewport behaviour remains outside that contract.

### Clustering and reduction

The main `cluster_method` choices are `auto`, `ward`, `average`, `complete`, `single`, `weighted`, `centroid`, `median`, four `_dynamic` variants, `kmeans`, `pca_kmeans`, `pca_ward`, `pca_euclidean`, `umap_ward`, and `tsne_ward`. The renderer generally uses MiniBatchKMeans for `kmeans`. The `pheatmap` argument `kmeans_k` uses full KMeans and aggregates rows. Reduction paths include scikit-learn PCA, optional cuML PCA, automatic TruncatedSVD, UMAP, and t-SNE. Native dynamic tree cutting uses its own algorithm. See the [clustering and reduction inventory](CLUSTERING_DIMENSION_REDUCTION_INVENTORY.md) for parameters, source locations, and GUI availability. CUDA image generation and GPU clustering distances follow separate paths.

## 3. Scope of R ComplexHeatmap correspondence

R organises its plots around independent heatmaps, multi-panel HeatmapLists, four-sided annotations, and separate legends. TileSig follows that task model. See the [official ComplexHeatmap documentation](https://jokergoo.github.io/ComplexHeatmap/) and [annotation chapter](https://jokergoo.github.io/ComplexHeatmap-reference/book/heatmap-annotations.html).

| Area | Native implementation | Compatibility boundary |
|---|---|---|
| Single and complex heatmaps | Native implementation and many selected regressions | Native numerical defaults apply |
| `Heatmap`, `HeatmapAnnotation`, and `pheatmap` arguments | Individual native source decisions for all 83, 24, and 59 R formal arguments, respectively | Each decision may specify supported behaviour, a subset, a deliberate difference, or rejection |
| Multiple panels and horizontal or vertical composition | `HeatmapList`, `+`, Python `\|`, subsetting, and panel operations | The full R composition and method-dispatch audit remains open |
| Annotations | Main graphics families, per-track legends and borders, and physical dimensions | R grid/S4/closure behaviour and combined sizing rules have only partial counterparts |
| Colours and legends | Similar colour and layout operations, with selected R references | R takes `colorRamp2` from circlize. TileSig implements its own mapping. LUTs, fonts, and devices can differ. |
| Hierarchical clustering and supplied trees | Distances, linkage, and user-supplied trees are supported | Tie handling, float32/float64 arithmetic, algorithms, and defaults can change the tree and order |
| Repeated `row_km` or `column_km` | Native MiniBatchKMeans, label matching, and voting | R uses a different `clue` consensus contract, RNG, and initialisation |
| OncoPrint and UpSet | Native event graphics, set operations, and selected tests | Full acceptance of R arguments and edge cases remains open |
| Distributions, KS, and genomic helpers | Native subsets with explicit cost and size limits | Support covers the documented subset of Bioconductor/GRanges/IRanges types and dispatch |
| R figure comparison | Reference panels and numerical reports | Supply the reference independently. A comparison validates only the supplied case. |
| R graphics devices and Magick | Independent graphics contract | The native OpenCV/NumPy, SVG, and PDF renderer is the project architecture |

### Recorded R references

Earlier R 4.3.3 and ComplexHeatmap 2.25.3 tests covered selected component dimensions, colours of hidden categories, bar baselines and ranges, normalised horizon values, and text positions. The raw unclustered stats and pheatmap fixtures matched the displayed identifiers and values. The gplots heatmap.2 fixture differed on reversed row order, and the report retained that discrepancy.

The repository evidence is the R-controls report at `validation/r_completion_2026-11-10/REPORT.md` and the annotation/pheatmap audit at `validation/annotation_pheatmap_audit_2026-11-11/REPORT.md`. See also the [R compatibility guide](R_COMPATIBILITY.md). The inventory reviews those saved tests and benchmarks.

### Material differences

- The native z-score, scaling, clipping, and missing-value cleanup follow their own contracts. Dense and sparse row moments can differ from R defaults. Similar figures alone cannot establish equivalent transformations.
- TileSig uses zero-based positions and selection by identifier. Convert R's one-based indices before passing positions.
- The native point is 1/72 inch. An R grid point is 1/72.27 inch. The selected comparison measured a 0.375% size difference.
- The native raster LUT quantises values. Fonts and vector output also affect appearance, so general pixel equality with R remains outside the contract.
- The renderer uses Python objects, physical dimensions, and native callbacks. Its corresponding R features are graphics devices, viewports, S4 objects, and ImageMagick controls.
- The register records seven explicit language or engine differences. These cover four Heatmap raster/device/Magick controls, HeatmapAnnotation `name` and `simple_anno_size_adjust`, and pheatmap `silent`. Further argument semantics remain wholly or partly open.

## 4. What would make TileSig a compelling alternative?

Saved measurements show substantial speed advantages on some large static workflows. Results depend on the task, timing boundary, raster path, input adapter, and repeat count. Lower copy volume in optimised CPU preparation matters, and cold GPU startup can cost more than `cpu_tiled`. R used less host memory in some comparisons.

The audit proposed combining four elements: a fast independent renderer, readable figures, a concise consistent API, and dependable data and computation contracts. Together these should make publication-ready figures easier and more predictable to prepare.

The proposed everyday vocabulary covers data sources, heatmaps, annotations, colour mappings, panel composition, prepared results, themes, and export. The detailed R-inspired interfaces can coexist with these concepts. This was a direction for discussion and did not change the API structure.

## 5. Feature ideas recorded at the audit

The table records proposals as of the historical audit, before the next appearance work. It distinguishes what existed at that point from the suggested extension. See the audit addendum and current references for features added later.

| Idea | Available at the time | Proposed extension | Benefit and estimated effort |
|---|---|---|---|
| Reusable prepared results and cache | `prepare`, order queries, configuration, and several export formats | Persist data, transformation and clustering results, with verified cache invalidation. Change colours, fonts, and legends without reclustering. | High everyday value, medium to large effort |
| Direct single-cell data source | H5Data, MatrixSource, and backed H5AD subsetting | Explicit `X`, `layers`, or `raw` selection, .obs/.var binding, and reuse of groups or embeddings. Explore a separate Seurat/SCE bridge later. | High bioinformatics value, medium to large effort verified per format |
| Native dot/bubble heatmap | Point annotations, colour scales, geometry, and native output | Encode two or three cell properties using colour, point size, and an optional outline. For example, show group mean, detected share, and group size. | Useful visual addition, medium effort |
| Clear clustering and reduction extension interface | External trees, distance callbacks, cluster maps, and internal algorithms | A shared result contract for labels, order, optional tree or embedding, seed, and backend report. Reuse externally computed results directly. | Simplifies planned algorithm changes, medium effort |
| Consistent publication themes and layout checks | Appearance, ComplexHeatmap and legacy styles, mm/DPI, font and legend controls | Save named themes and coordinate their options. Flag clipped labels or legends, and preview using the export geometry. | Supports appearance work directly, small to medium effort depending on detail |
| Reproduction export bundle | YAML configuration, reference reports, and stored hashes and evidence | One export with figure, configuration, IDs and order, palette, transformation, versions, and memory/fallback report. Make numeric data inclusion explicit. | Easier sharing and debugging, medium effort |

AnnData supports layers and a separate raw object. Select the input explicitly because the raw feature axis can differ from the current X axis. Its evolving lazy-read support would require an adapter-specific check before extending the existing H5AD guarantees. [AnnData API](https://anndata.readthedocs.io/en/stable/generated/anndata.AnnData.html), [raw contract](https://anndata.readthedocs.io/en/latest/generated/anndata.AnnData.raw.html), [lazy reading](https://anndata.readthedocs.io/en/stable/generated/anndata.experimental.read_lazy.html).

PyComplexHeatmap already offers dot heatmaps, annotations, and complex composition. The proposed TileSig value was integration with one native renderer and its large-data path. [PyComplexHeatmap dot example](https://dingwb.github.io/PyComplexHeatmap/build/html/notebooks/dotHeatmap.html), [PyComplexHeatmap advanced usage](https://dingwb.github.io/PyComplexHeatmap/build/html/advanced_usage.html).

A longer-term proposal covered linked multi-resolution heatmaps, selection of subsets, and forwarding selected row or column IDs to an analysis. The 2026-11-18 decision deferred interactivity to TileSig 2. The audited API and guide focus on static native exports. R already has a separate Shiny-based interactive package. A future TileSig implementation would need to support a concrete workflow. [InteractiveComplexHeatmap](https://github.com/jokergoo/InteractiveComplexHeatmap).

## 6. Proposed focus and open product questions

The audit proposed fast, reproducible static publication figures for large bioinformatics data through a simple Python API. R migration needs explicit mappings and documented differences. Show memory usage and fallback behaviour, and let theme changes reuse expensive calculations.

A general replacement claim requires resolving selected R contracts, testing the actual target platforms, settling the API boundaries, and checking error handling and realistic examples. At the time of the audit, those tasks remained deferred in favour of the appearance work.

A product question remained open: should initial adoption prioritise existing R ComplexHeatmap users, Python/Scanpy/AnnData users, or both? The suggested focus was large-data Python workflows with retained R-inspired interfaces. This proposal did not constitute a product decision.

## 7. Sources and scope

- [Complete API signatures](API_REFERENCE.md), [configuration reference](CONFIGURATION_REFERENCE.md), and [R compatibility contract](R_COMPATIBILITY.md). The 2026-11-11 snapshot counted 112 configuration fields.
- Repository R register `validation/r_compatibility/argument-audit.json` and audit queue `validation/annotation_pheatmap_audit_2026-11-11/next-audit-queue.json`.
- Recorded optional and platform validation at `validation/optional_paths_2026-11-11/REPORT.md`. Earlier checks under Python 3.11, 3.12, and 3.13 recorded 1,290 passes and 6 CUDA skips. The later cuML/GPU check recorded 1,296 passes and no skips.
- Historical benchmark summary `validation/benchmark_summary_2026-11-11/SUMMARY_HU.md`. Its measurements apply to the recorded protocol.
- Historical machine inventory at `validation/api_inventory_2026-11-11/inventory.json`, with tables `python_exports.csv` and `R_correspondence.csv` in that directory. See the [current machine-readable API inventory](API_REFERENCE.md) for current API names and contracts.

The historical work consisted of source reading, introspection, and documented proposals. It retained the existing code, algorithms, numerical defaults, and distribution. Its evidence came from the recorded audits and runs.

## Appendix A. Public callable Python names in the 2026-11-11 snapshot

The package namespace list covers classes and aliases. The [current API reference](API_REFERENCE.md) and [machine-readable API inventory](API_REFERENCE.md) document exact signatures, native public class members, and relevant operators. Source link labels below retain historical line numbers. The linked files are the corresponding modules in the bundled wheel source.

### Native entry points, data sources, and configuration (8 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `ClusterMapPlotter` | class | [renderer.py:311](../src/tilesig/renderer.py) | — |
| `HeatmapConfig` | class | [config.py:6](../src/tilesig/config.py) | — |
| `H5Data` | class | [h5ad.py:98](../src/tilesig/h5ad.py) | — |
| `read_h5ad` | function | [h5ad.py:628](../src/tilesig/h5ad.py) | — |
| `Appearance` | class | [style.py:12](../src/tilesig/style.py) | — |
| `MatrixSource` | class | [matrix_source.py:95](../src/tilesig/matrix_source.py) | — |
| `as_matrix_source` | function | [matrix_source.py:148](../src/tilesig/matrix_source.py) | — |
| `SourceHeatmap` | class | [source_render.py:104](../src/tilesig/source_render.py) | — |

### Heatmaps, composition, and object operations (31 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `Heatmap` | class | [api.py:164](../src/tilesig/api.py) | — |
| `HeatmapList` | class | [api.py:304](../src/tilesig/api.py) | — |
| `draw` | function | [api.py:476](../src/tilesig/api.py) | — |
| `add_heatmap` | function | [api.py:499](../src/tilesig/api.py) | — |
| `copy_all` | function | [object_ops.py:11](../src/tilesig/object_ops.py) | — |
| `select_indices` | function | [object_ops.py:27](../src/tilesig/object_ops.py) | — |
| `subset_heatmap` | function | [object_ops.py:85](../src/tilesig/object_ops.py) | — |
| `subset_heatmap_list` | function | [object_ops.py:148](../src/tilesig/object_ops.py) | — |
| `heatmap_names` | function | [object_ops.py:135](../src/tilesig/object_ops.py) | — |
| `get_heatmap` | function | [object_ops.py:142](../src/tilesig/object_ops.py) | — |
| `rename_heatmap` | function | [object_ops.py:200](../src/tilesig/object_ops.py) | — |
| `rename_heatmap_list` | function | [object_ops.py:234](../src/tilesig/object_ops.py) | — |
| `prepare` | function | [object_ops.py:244](../src/tilesig/object_ops.py) | — |
| `make_layout` | function | [object_ops.py:251](../src/tilesig/object_ops.py) | — |
| `heatmap_summary` | function | [object_ops.py:257](../src/tilesig/object_ops.py) | — |
| `re_size` | function | [object_ops.py:272](../src/tilesig/object_ops.py) | — |
| `set_component_width` | function | [object_ops.py:322](../src/tilesig/object_ops.py) | — |
| `set_component_height` | function | [object_ops.py:323](../src/tilesig/object_ops.py) | — |
| `width` | function | [object_ops.py:342](../src/tilesig/object_ops.py) | — |
| `height` | function | [object_ops.py:346](../src/tilesig/object_ops.py) | — |
| `get_component` | function | [object_ops.py:355](../src/tilesig/object_ops.py) | — |
| `draw_component` | function | [object_ops.py:361](../src/tilesig/object_ops.py) | — |
| `component_position` | function | [object_ops.py:401](../src/tilesig/object_ops.py) | — |
| `intrinsic_size` | function | [object_ops.py:411](../src/tilesig/object_ops.py) | — |
| `is_abs_unit` | function | [object_ops.py:425](../src/tilesig/object_ops.py) | — |
| `subset_no` | function | [object_ops.py:429](../src/tilesig/object_ops.py) | — |
| `gt_render` | function | [object_ops.py:434](../src/tilesig/object_ops.py) | — |
| `subset_textbox` | function | [object_ops.py:440](../src/tilesig/object_ops.py) | — |
| `concat_color_mappings` | function | [object_ops.py:448](../src/tilesig/object_ops.py) | — |
| `rename_sets` | function | [object_ops.py:458](../src/tilesig/object_ops.py) | — |
| `pheatmap` | function | [compatibility.py:11](../src/tilesig/compatibility.py) | — |

### Annotations and annotation operations (66 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `SimpleAnnotation` | class | [annotation.py:134](../src/tilesig/annotation.py) | — |
| `ColorAnnotation` | class | [annotation.py:345](../src/tilesig/annotation.py) | — |
| `ExpressionAnnotation` | class | [annotation.py:363](../src/tilesig/annotation.py) | — |
| `BoxplotAnnotation` | class | [annotation.py:671](../src/tilesig/annotation.py) | — |
| `StackedBarAnnotation` | class | [barplot.py:18](../src/tilesig/barplot.py) | — |
| `HeatmapAnnotation` | class | [api.py:28](../src/tilesig/api.py) | — |
| `rowAnnotation` | function | [api.py:144](../src/tilesig/api.py) | — |
| `columnAnnotation` | function | [api.py:148](../src/tilesig/api.py) | — |
| `anno_simple` | function | [api.py:500](../src/tilesig/api.py) | — |
| `anno_barplot` | function | [api.py:537](../src/tilesig/api.py) | — |
| `anno_boxplot` | function | [api.py:550](../src/tilesig/api.py) | — |
| `row_anno_barplot` | function | [api.py:560](../src/tilesig/api.py) | — |
| `row_anno_boxplot` | function | [api.py:564](../src/tilesig/api.py) | — |
| `DistributionBoxplotAnnotation` | class | [annotations_extra.py:301](../src/tilesig/annotations_extra.py) | — |
| `PointsAnnotation` | class | [annotations_extra.py:376](../src/tilesig/annotations_extra.py) | — |
| `LinesAnnotation` | class | [annotations_extra.py:436](../src/tilesig/annotations_extra.py) | — |
| `HistogramAnnotation` | class | [annotations_extra.py:514](../src/tilesig/annotations_extra.py) | — |
| `DensityAnnotation` | class | [annotations_extra.py:570](../src/tilesig/annotations_extra.py) | — |
| `JoyplotAnnotation` | class | [annotations_extra.py:666](../src/tilesig/annotations_extra.py) | — |
| `TextAnnotation` | class | [annotations_extra.py:693](../src/tilesig/annotations_extra.py) | — |
| `MarkAnnotation` | class | [annotations_extra.py:802](../src/tilesig/annotations_extra.py) | — |
| `BlockAnnotation` | class | [annotations_extra.py:901](../src/tilesig/annotations_extra.py) | — |
| `NumericAnnotation` | class | [annotations_extra.py:969](../src/tilesig/annotations_extra.py) | — |
| `SummaryAnnotation` | class | [annotations_extra.py:1126](../src/tilesig/annotations_extra.py) | — |
| `ImageAnnotation` | class | [annotations_extra.py:1157](../src/tilesig/annotations_extra.py) | — |
| `EmptyAnnotation` | class | [annotations_extra.py:1195](../src/tilesig/annotations_extra.py) | — |
| `CustomAnnotation` | class | [annotations_extra.py:1239](../src/tilesig/annotations_extra.py) | — |
| `ZoomAnnotation` | class | [annotations_extra.py:1270](../src/tilesig/annotations_extra.py) | — |
| `HorizonAnnotation` | class | [annotations_extra.py:1406](../src/tilesig/annotations_extra.py) | — |
| `TextboxAnnotation` | class | [annotations_extra.py:788](../src/tilesig/annotations_extra.py) | — |
| `AnnotationPanel` | class | [annotations_extra.py:83](../src/tilesig/annotations_extra.py) | — |
| `anno_points` | class | [annotations_extra.py:376](../src/tilesig/annotations_extra.py) | `PointsAnnotation` |
| `anno_lines` | class | [annotations_extra.py:436](../src/tilesig/annotations_extra.py) | `LinesAnnotation` |
| `anno_histogram` | class | [annotations_extra.py:514](../src/tilesig/annotations_extra.py) | `HistogramAnnotation` |
| `anno_density` | class | [annotations_extra.py:570](../src/tilesig/annotations_extra.py) | `DensityAnnotation` |
| `anno_joyplot` | class | [annotations_extra.py:666](../src/tilesig/annotations_extra.py) | `JoyplotAnnotation` |
| `anno_text` | class | [annotations_extra.py:693](../src/tilesig/annotations_extra.py) | `TextAnnotation` |
| `anno_mark` | class | [annotations_extra.py:802](../src/tilesig/annotations_extra.py) | `MarkAnnotation` |
| `anno_block` | class | [annotations_extra.py:901](../src/tilesig/annotations_extra.py) | `BlockAnnotation` |
| `anno_numeric` | class | [annotations_extra.py:969](../src/tilesig/annotations_extra.py) | `NumericAnnotation` |
| `anno_summary` | function | [annotations_extra.py:1515](../src/tilesig/annotations_extra.py) | — |
| `anno_image` | class | [annotations_extra.py:1157](../src/tilesig/annotations_extra.py) | `ImageAnnotation` |
| `anno_empty` | class | [annotations_extra.py:1195](../src/tilesig/annotations_extra.py) | `EmptyAnnotation` |
| `anno_customize` | class | [annotations_extra.py:1239](../src/tilesig/annotations_extra.py) | `CustomAnnotation` |
| `anno_link` | class | [annotations_extra.py:1270](../src/tilesig/annotations_extra.py) | `ZoomAnnotation` |
| `anno_zoom` | class | [annotations_extra.py:1270](../src/tilesig/annotations_extra.py) | `ZoomAnnotation` |
| `anno_horizon` | class | [annotations_extra.py:1406](../src/tilesig/annotations_extra.py) | `HorizonAnnotation` |
| `anno_textbox` | function | [annotations_extra.py:1527](../src/tilesig/annotations_extra.py) | — |
| `row_anno_points` | function | [annotations_extra.py:1535](../src/tilesig/annotations_extra.py) | — |
| `row_anno_density` | function | [annotations_extra.py:1545](../src/tilesig/annotations_extra.py) | — |
| `row_anno_histogram` | function | [annotations_extra.py:1540](../src/tilesig/annotations_extra.py) | — |
| `row_anno_text` | function | [annotations_extra.py:1550](../src/tilesig/annotations_extra.py) | — |
| `GroupedTextboxAnnotation` | class | [grouped_textboxes.py:14](../src/tilesig/grouped_textboxes.py) | — |
| `get_annotation_names` | function | [annotation_ops.py:32](../src/tilesig/annotation_ops.py) | — |
| `get_annotation` | function | [annotation_ops.py:35](../src/tilesig/annotation_ops.py) | — |
| `nobs` | function | [annotation_ops.py:41](../src/tilesig/annotation_ops.py) | — |
| `subset_annotation` | function | [annotation_ops.py:64](../src/tilesig/annotation_ops.py) | — |
| `rename_annotations` | function | [annotation_ops.py:80](../src/tilesig/annotation_ops.py) | — |
| `concat_annotations` | function | [annotation_ops.py:96](../src/tilesig/annotation_ops.py) | — |
| `attach_annotation` | function | [annotation_ops.py:116](../src/tilesig/annotation_ops.py) | — |
| `draw_annotation` | function | [annotation_ops.py:146](../src/tilesig/annotation_ops.py) | — |
| `annotation_size` | function | [annotation_ops.py:152](../src/tilesig/annotation_ops.py) | — |
| `resize_annotation` | function | [annotation_ops.py:159](../src/tilesig/annotation_ops.py) | — |
| `get_color_mapping_list` | function | [annotation_ops.py:168](../src/tilesig/annotation_ops.py) | — |
| `get_legend_param_list` | function | [annotation_ops.py:184](../src/tilesig/annotation_ops.py) | — |
| `draw_annotation_legend` | function | [annotation_ops.py:187](../src/tilesig/annotation_ops.py) | — |

### Colours and legends (14 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `ColorMapping` | class | [style.py:68](../src/tilesig/style.py) | — |
| `colorRamp2` | function | [style.py:147](../src/tilesig/style.py) | — |
| `ht_opt` | function | [options.py:21](../src/tilesig/options.py) | — |
| `ht_global_opt` | function | [options.py:21](../src/tilesig/options.py) | `ht_opt` |
| `Legend` | class | [legends.py:59](../src/tilesig/legends.py) | — |
| `PackedLegends` | class | [legends.py:272](../src/tilesig/legends.py) | — |
| `packLegend` | function | [legends.py:337](../src/tilesig/legends.py) | — |
| `color_mapping_legend` | function | [legends.py:340](../src/tilesig/legends.py) | — |
| `map_to_colors` | function | [legends.py:350](../src/tilesig/legends.py) | — |
| `legend_size` | function | [legends.py:356](../src/tilesig/legends.py) | — |
| `legend_body_size` | function | [legends.py:360](../src/tilesig/legends.py) | — |
| `heatmap_legend_size` | function | [legends.py:461](../src/tilesig/legends.py) | — |
| `annotation_legend_size` | function | [legends.py:464](../src/tilesig/legends.py) | — |
| `draw_heatmap_legend` | function | [legends.py:467](../src/tilesig/legends.py) | — |

### Dendrograms, clustering, and ordering (19 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `row_order` | function | [api.py:485](../src/tilesig/api.py) | — |
| `column_order` | function | [api.py:490](../src/tilesig/api.py) | — |
| `row_dend` | function | [api.py:495](../src/tilesig/api.py) | — |
| `column_dend` | function | [api.py:497](../src/tilesig/api.py) | — |
| `Dendrogram` | class | [dendrograms.py:15](../src/tilesig/dendrograms.py) | — |
| `as_dendrogram` | function | [dendrograms.py:71](../src/tilesig/dendrograms.py) | — |
| `dend_heights` | function | [dendrograms.py:78](../src/tilesig/dendrograms.py) | — |
| `dend_xy` | function | [dendrograms.py:89](../src/tilesig/dendrograms.py) | — |
| `adjust_dend_by_x` | function | [dendrograms.py:94](../src/tilesig/dendrograms.py) | — |
| `dend_segments` | function | [dendrograms.py:99](../src/tilesig/dendrograms.py) | — |
| `merge_dendrogram` | function | [dendrograms.py:110](../src/tilesig/dendrograms.py) | — |
| `cluster_between_groups` | function | [dendrograms.py:210](../src/tilesig/dendrograms.py) | — |
| `cluster_within_group` | function | [dendrograms.py:214](../src/tilesig/dendrograms.py) | — |
| `make_row_cluster` | function | [dendrograms.py:236](../src/tilesig/dendrograms.py) | — |
| `make_column_cluster` | function | [dendrograms.py:238](../src/tilesig/dendrograms.py) | — |
| `DendrogramScene` | class | [dendrograms.py:241](../src/tilesig/dendrograms.py) | — |
| `dendrogramGrob` | function | [dendrograms.py:286](../src/tilesig/dendrograms.py) | — |
| `draw_dend` | function | [dendrograms.py:289](../src/tilesig/dendrograms.py) | — |
| `grid_dendrogram` | function | [dendrograms.py:296](../src/tilesig/dendrograms.py) | — |

### Sets and UpSet (22 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `CombinationMatrix` | class | [sets.py:117](../src/tilesig/sets.py) | — |
| `make_comb_mat` | function | [sets.py:208](../src/tilesig/sets.py) | — |
| `list_to_matrix` | function | [sets.py:52](../src/tilesig/sets.py) | — |
| `matrix_to_list` | function | [sets.py:63](../src/tilesig/sets.py) | — |
| `set_name` | function | [sets.py:277](../src/tilesig/sets.py) | — |
| `set_size` | function | [sets.py:281](../src/tilesig/sets.py) | — |
| `comb_name` | function | [sets.py:287](../src/tilesig/sets.py) | — |
| `comb_size` | function | [sets.py:297](../src/tilesig/sets.py) | — |
| `comb_degree` | function | [sets.py:302](../src/tilesig/sets.py) | — |
| `complement_size` | function | [sets.py:306](../src/tilesig/sets.py) | — |
| `extract_comb` | function | [sets.py:311](../src/tilesig/sets.py) | — |
| `order_comb_mat` | function | [sets.py:333](../src/tilesig/sets.py) | — |
| `full_comb_code` | function | [sets.py:87](../src/tilesig/sets.py) | — |
| `normalize_comb_mat` | function | [sets.py:343](../src/tilesig/sets.py) | — |
| `comb_summary` | function | [sets.py:385](../src/tilesig/sets.py) | — |
| `format_comb_mat` | function | [sets.py:396](../src/tilesig/sets.py) | — |
| `UpSet` | function | [specialized.py:273](../src/tilesig/specialized.py) | — |
| `upset_source_matrix` | function | [specialized.py:360](../src/tilesig/specialized.py) | — |
| `make_interval_comb_mat` | function | [interval_sets.py:74](../src/tilesig/interval_sets.py) | — |
| `upset_top_annotation` | function | [upset_annotations.py:33](../src/tilesig/upset_annotations.py) | — |
| `upset_right_annotation` | function | [upset_annotations.py:40](../src/tilesig/upset_annotations.py) | — |
| `upset_left_annotation` | function | [upset_annotations.py:47](../src/tilesig/upset_annotations.py) | — |

### OncoPrint (7 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `oncoPrint` | function | [specialized.py:130](../src/tilesig/specialized.py) | — |
| `default_get_type` | function | [specialized.py:22](../src/tilesig/specialized.py) | — |
| `unify_mat_list` | function | [specialized.py:27](../src/tilesig/specialized.py) | — |
| `alter_graphic` | function | [specialized.py:41](../src/tilesig/specialized.py) | — |
| `test_alter_fun` | function | [specialized.py:65](../src/tilesig/specialized.py) | — |
| `anno_oncoprint_barplot` | function | [specialized.py:120](../src/tilesig/specialized.py) | — |
| `OncoPrintBarAnnotation` | class | [specialized.py:78](../src/tilesig/specialized.py) | — |

### Distribution and three-dimensional heatmaps (4 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `densityHeatmap` | function | [distribution_heatmaps.py:94](../src/tilesig/distribution_heatmaps.py) | — |
| `frequencyHeatmap` | function | [distribution_heatmaps.py:45](../src/tilesig/distribution_heatmaps.py) | — |
| `Heatmap3D` | function | [specialized.py:408](../src/tilesig/specialized.py) | — |
| `bar3D` | function | [specialized.py:386](../src/tilesig/specialized.py) | — |

### Decoration, axes, and text layout (27 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `DrawingContext` | class | [decorations.py:11](../src/tilesig/decorations.py) | — |
| `decorate_heatmap_body` | function | [decorations.py:86](../src/tilesig/decorations.py) | — |
| `decorate_annotation` | function | [decorations.py:87](../src/tilesig/decorations.py) | — |
| `decorate_dend` | function | [decorations.py:88](../src/tilesig/decorations.py) | — |
| `decorate_row_dend` | function | [decorations.py:89](../src/tilesig/decorations.py) | — |
| `decorate_column_dend` | function | [decorations.py:90](../src/tilesig/decorations.py) | — |
| `decorate_dimnames` | function | [decorations.py:91](../src/tilesig/decorations.py) | — |
| `decorate_row_names` | function | [decorations.py:92](../src/tilesig/decorations.py) | — |
| `decorate_column_names` | function | [decorations.py:93](../src/tilesig/decorations.py) | — |
| `decorate_title` | function | [decorations.py:94](../src/tilesig/decorations.py) | — |
| `decorate_row_title` | function | [decorations.py:95](../src/tilesig/decorations.py) | — |
| `decorate_column_title` | function | [decorations.py:96](../src/tilesig/decorations.py) | — |
| `list_components` | function | [decorations.py:119](../src/tilesig/decorations.py) | — |
| `component_width` | function | [decorations.py:129](../src/tilesig/decorations.py) | — |
| `component_height` | function | [decorations.py:130](../src/tilesig/decorations.py) | — |
| `ht_size` | function | [decorations.py:131](../src/tilesig/decorations.py) | — |
| `AnnotationAxis` | class | [axes.py:33](../src/tilesig/axes.py) | — |
| `default_axis_param` | function | [axes.py:13](../src/tilesig/axes.py) | — |
| `annotation_axis_grob` | function | [axes.py:117](../src/tilesig/axes.py) | — |
| `grid_annotation_axis` | function | [axes.py:119](../src/tilesig/axes.py) | — |
| `subset_gp` | function | [graphics.py:49](../src/tilesig/graphics.py) | — |
| `smartAlign2` | function | [text_layout.py:6](../src/tilesig/text_layout.py) | — |
| `TextBox` | class | [text_boxes.py:57](../src/tilesig/text_boxes.py) | — |
| `textbox_grob` | function | [text_boxes.py:151](../src/tilesig/text_boxes.py) | — |
| `grid_textbox` | function | [text_boxes.py:153](../src/tilesig/text_boxes.py) | — |
| `max_text_width` | function | [text_boxes.py:53](../src/tilesig/text_boxes.py) | — |
| `max_text_height` | function | [text_boxes.py:54](../src/tilesig/text_boxes.py) | — |

### Matrix and genomic helpers (8 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `dist2` | function | [helpers.py:16](../src/tilesig/helpers.py) | — |
| `pindex` | function | [helpers.py:47](../src/tilesig/helpers.py) | — |
| `restore_matrix` | function | [helpers.py:78](../src/tilesig/helpers.py) | — |
| `subset_matrix_by_row` | function | [helpers.py:63](../src/tilesig/helpers.py) | — |
| `subset_vector` | function | [helpers.py:74](../src/tilesig/helpers.py) | — |
| `bin_genome` | function | [helpers.py:102](../src/tilesig/helpers.py) | — |
| `normalize_genomic_signals_to_bins` | function | [helpers.py:157](../src/tilesig/helpers.py) | — |
| `convert_intervals` | function | [genomic.py:28](../src/tilesig/genomic.py) | — |

### Reference comparison diagnostics (4 names)

| Name | Type | Source | Alias |
|---|---|---|---|
| `HeatmapComparison` | class | [comparison.py:16](../src/tilesig/comparison.py) | — |
| `compare_heatmap` | function | [comparison.py:109](../src/tilesig/comparison.py) | — |
| `compare_heatmap2` | function | [comparison.py:122](../src/tilesig/comparison.py) | — |
| `compare_pheatmap` | function | [comparison.py:136](../src/tilesig/comparison.py) | — |

## Appendix B. Correspondence for all 210 R register entries

The audit checked that all Python targets resolved. The check established target availability. Behaviour and R parity require separate testing. The source-decision column marks the scope of the earlier itemised native audit. Rows outside that scope retain their documented feature-family evidence and open semantic questions. Full R parity remains `False` for every register entry.

| R symbol | Native Python operation | R arguments | Itemised native source decision |
|---|---|---:|---|
| `%v%` | `Heatmap.__or__` | 2 | Outside this audit round |
| `+.AdditiveUnit` | `Heatmap.__add__` | 2 | Outside this audit round |
| `AdditiveUnit` | `HeatmapList` | 1 | Outside this audit round |
| `AnnotationFunction` | `CustomAnnotation` | 12 | Recorded |
| `ColorMapping` | `tilesig.ColorMapping` | 7 | Recorded |
| `Heatmap` | `tilesig.Heatmap` | 83 | Recorded |
| `Heatmap3D` | `tilesig.Heatmap3D` | 9 | Outside this audit round |
| `HeatmapAnnotation` | `tilesig.HeatmapAnnotation` | 24 | Recorded |
| `HeatmapList` | `tilesig.HeatmapList` | 1 | Outside this audit round |
| `Legend` | `tilesig.Legend` | 31 | Recorded |
| `Legends` | `PackedLegends` | 1 | Outside this audit round |
| `SingleAnnotation` | `SimpleAnnotation` | 19 | Recorded |
| `UpSet` | `UpSet` | 13 | Outside this audit round |
| `[.AnnotationFunction` | `subset_annotation` | 2 | Outside this audit round |
| `[.Heatmap` | `Heatmap.__getitem__` | 3 | Outside this audit round |
| `[.HeatmapAnnotation` | `subset_annotation` | 3 | Outside this audit round |
| `[.HeatmapList` | `HeatmapList.__getitem__` | 3 | Outside this audit round |
| `[.SingleAnnotation` | `subset_annotation` | 2 | Outside this audit round |
| `[.comb_mat` | `CombinationMatrix.__getitem__` | 4 | Outside this audit round |
| `[.gridtext` | `subset_textbox` | 2 | Outside this audit round |
| `add_heatmap` | `tilesig.add_heatmap` | 2 | Outside this audit round |
| `adjust_dend_by_x` | `tilesig.adjust_dend_by_x` | 2 | Outside this audit round |
| `adjust_heatmap_list` | `prepare` | 2 | Outside this audit round |
| `alter_graphic` | `tilesig.alter_graphic` | 9 | Outside this audit round |
| `anno_barplot` | `tilesig.anno_barplot` | 20 | Recorded |
| `anno_block` | `tilesig.anno_block` | 12 | Recorded |
| `anno_boxplot` | `tilesig.anno_boxplot` | 18 | Recorded |
| `anno_customize` | `tilesig.anno_customize` | 7 | Recorded |
| `anno_density` | `tilesig.anno_density` | 13 | Recorded |
| `anno_empty` | `tilesig.anno_empty` | 6 | Recorded |
| `anno_histogram` | `tilesig.anno_histogram` | 9 | Recorded |
| `anno_horizon` | `tilesig.anno_horizon` | 12 | Recorded |
| `anno_image` | `tilesig.anno_image` | 7 | Recorded |
| `anno_joyplot` | `tilesig.anno_joyplot` | 9 | Recorded |
| `anno_lines` | `tilesig.anno_lines` | 16 | Recorded |
| `anno_link` | `tilesig.anno_link` | 1 | Recorded |
| `anno_mark` | `tilesig.anno_mark` | 12 | Recorded |
| `anno_numeric` | `tilesig.anno_numeric` | 13 | Recorded |
| `anno_oncoprint_barplot` | `tilesig.anno_oncoprint_barplot` | 11 | Recorded |
| `anno_points` | `tilesig.anno_points` | 14 | Recorded |
| `anno_simple` | `tilesig.anno_simple` | 12 | Recorded |
| `anno_summary` | `tilesig.anno_summary` | 14 | Recorded |
| `anno_text` | `tilesig.anno_text` | 10 | Recorded |
| `anno_textbox` | `tilesig.anno_textbox` | 7 | Recorded |
| `anno_zoom` | `tilesig.anno_zoom` | 13 | Recorded |
| `annotation_axis_grob` | `tilesig.annotation_axis_grob` | 8 | Outside this audit round |
| `annotation_legend_size` | `tilesig.annotation_legend_size` | 2 | Outside this audit round |
| `attach_annotation` | `tilesig.attach_annotation` | 2 | Outside this audit round |
| `bar3D` | `tilesig.bar3D` | 9 | Outside this audit round |
| `bin_genome` | `bin_genome` | 4 | Outside this audit round |
| `c.ColorMapping` | `concat_color_mappings` | 2 | Outside this audit round |
| `c.HeatmapAnnotation` | `concat_annotations` | 2 | Outside this audit round |
| `cluster_between_groups` | `tilesig.cluster_between_groups` | 2 | Outside this audit round |
| `cluster_within_group` | `tilesig.cluster_within_group` | 2 | Outside this audit round |
| `color_mapping_legend` | `tilesig.color_mapping_legend` | 2 | Outside this audit round |
| `columnAnnotation` | `tilesig.columnAnnotation` | 1 | Outside this audit round |
| `column_dend` | `tilesig.column_dend` | 2 | Outside this audit round |
| `column_order` | `tilesig.column_order` | 2 | Outside this audit round |
| `comb_degree` | `comb_degree` | 1 | Outside this audit round |
| `comb_name` | `comb_name` | 2 | Outside this audit round |
| `comb_size` | `comb_size` | 2 | Outside this audit round |
| `compare_heatmap` | `compare_heatmap` | 1 | Outside this audit round |
| `compare_heatmap.2` | `compare_heatmap2` | 1 | Outside this audit round |
| `compare_pheatmap` | `compare_pheatmap` | 1 | Outside this audit round |
| `complement_size` | `complement_size` | 1 | Outside this audit round |
| `component_height` | `tilesig.component_height` | 2 | Outside this audit round |
| `component_width` | `tilesig.component_width` | 2 | Outside this audit round |
| `copy_all` | `tilesig.copy_all` | 2 | Outside this audit round |
| `decorate_annotation` | `tilesig.decorate_annotation` | 4 | Outside this audit round |
| `decorate_column_dend` | `tilesig.decorate_column_dend` | 2 | Outside this audit round |
| `decorate_column_names` | `tilesig.decorate_column_names` | 2 | Outside this audit round |
| `decorate_column_title` | `tilesig.decorate_column_title` | 2 | Outside this audit round |
| `decorate_dend` | `tilesig.decorate_dend` | 5 | Outside this audit round |
| `decorate_dimnames` | `tilesig.decorate_dimnames` | 5 | Outside this audit round |
| `decorate_heatmap_body` | `tilesig.decorate_heatmap_body` | 6 | Outside this audit round |
| `decorate_row_dend` | `tilesig.decorate_row_dend` | 2 | Outside this audit round |
| `decorate_row_names` | `tilesig.decorate_row_names` | 2 | Outside this audit round |
| `decorate_row_title` | `tilesig.decorate_row_title` | 2 | Outside this audit round |
| `decorate_title` | `tilesig.decorate_title` | 5 | Outside this audit round |
| `default_axis_param` | `tilesig.default_axis_param` | 1 | Outside this audit round |
| `default_get_type` | `tilesig.default_get_type` | 1 | Outside this audit round |
| `dend_heights` | `tilesig.dend_heights` | 1 | Outside this audit round |
| `dend_xy` | `tilesig.dend_xy` | 1 | Outside this audit round |
| `dendrogramGrob` | `tilesig.dendrogramGrob` | 4 | Outside this audit round |
| `densityHeatmap` | `tilesig.densityHeatmap` | 26 | Outside this audit round |
| `dim.Heatmap` | `heatmap_summary` | 1 | Outside this audit round |
| `dist2` | `tilesig.dist2` | 3 | Outside this audit round |
| `draw` | `tilesig.draw` | 2 | Outside this audit round |
| `draw_annotation` | `tilesig.draw_annotation` | 2 | Outside this audit round |
| `draw_annotation_legend` | `tilesig.draw_annotation_legend` | 2 | Outside this audit round |
| `draw_dend` | `tilesig.draw_dend` | 2 | Outside this audit round |
| `draw_dimnames` | `draw_component` | 2 | Outside this audit round |
| `draw_heatmap_body` | `draw_component` | 2 | Outside this audit round |
| `draw_heatmap_legend` | `tilesig.draw_heatmap_legend` | 2 | Outside this audit round |
| `draw_heatmap_list` | `draw` | 2 | Outside this audit round |
| `draw_title` | `draw_component` | 2 | Outside this audit round |
| `extract_comb` | `extract_comb` | 2 | Outside this audit round |
| `frequencyHeatmap` | `tilesig.frequencyHeatmap` | 22 | Outside this audit round |
| `full_comb_code` | `full_comb_code` | 2 | Outside this audit round |
| `getXY_in_parent_vp` | `component_position` | 2 | Outside this audit round |
| `get_color_mapping_list` | `tilesig.get_color_mapping_list` | 2 | Outside this audit round |
| `get_legend_param_list` | `tilesig.get_legend_param_list` | 2 | Outside this audit round |
| `grid.annotation_axis` | `grid_annotation_axis` | 7 | Outside this audit round |
| `grid.boxplot` | `draw_annotation` | 8 | Outside this audit round |
| `grid.dendrogram` | `grid_dendrogram` | 3 | Outside this audit round |
| `grid.draw.Legends` | `draw` | 2 | Outside this audit round |
| `grid.textbox` | `grid_textbox` | 5 | Outside this audit round |
| `gt_render` | `tilesig.gt_render` | 2 | Outside this audit round |
| `heatmap_legend_size` | `tilesig.heatmap_legend_size` | 2 | Outside this audit round |
| `height.AnnotationFunction` | `annotation_size` | 2 | Outside this audit round |
| `height.Heatmap` | `height` | 2 | Outside this audit round |
| `height.HeatmapAnnotation` | `annotation_size` | 2 | Outside this audit round |
| `height.HeatmapList` | `height` | 2 | Outside this audit round |
| `height.Legends` | `legend_size` | 2 | Outside this audit round |
| `height.SingleAnnotation` | `annotation_size` | 2 | Outside this audit round |
| `height<-.AnnotationFunction` | `resize_annotation` | 3 | Outside this audit round |
| `height<-.HeatmapAnnotation` | `resize_annotation` | 3 | Outside this audit round |
| `height<-.SingleAnnotation` | `resize_annotation` | 3 | Outside this audit round |
| `heightDetails.annotation_axis` | `intrinsic_size` | 1 | Outside this audit round |
| `heightDetails.legend` | `legend_size` | 1 | Outside this audit round |
| `heightDetails.legend_body` | `legend_body_size` | 1 | Outside this audit round |
| `heightDetails.packed_legends` | `legend_size` | 1 | Outside this audit round |
| `heightDetails.textbox` | `intrinsic_size` | 1 | Outside this audit round |
| `ht_global_opt` | `tilesig.ht_global_opt` | 5 | Outside this audit round |
| `ht_opt` | `tilesig.ht_opt` | 5 | Outside this audit round |
| `ht_size` | `tilesig.ht_size` | 1 | Outside this audit round |
| `is_abs_unit` | `tilesig.is_abs_unit` | 1 | Outside this audit round |
| `length.HeatmapAnnotation` | `len` | 1 | Outside this audit round |
| `length.HeatmapList` | `HeatmapList.__len__` | 1 | Outside this audit round |
| `list_components` | `tilesig.list_components` | 1 | Outside this audit round |
| `list_to_matrix` | `list_to_matrix` | 2 | Outside this audit round |
| `make_column_cluster` | `tilesig.make_column_cluster` | 2 | Outside this audit round |
| `make_comb_mat` | `make_comb_mat` | 8 | Outside this audit round |
| `make_layout` | `tilesig.make_layout` | 2 | Outside this audit round |
| `make_row_cluster` | `tilesig.make_row_cluster` | 2 | Outside this audit round |
| `map_to_colors` | `tilesig.map_to_colors` | 2 | Outside this audit round |
| `max_text_height` | `tilesig.max_text_height` | 3 | Outside this audit round |
| `max_text_width` | `tilesig.max_text_width` | 3 | Outside this audit round |
| `merge_dendrogram` | `tilesig.merge_dendrogram` | 4 | Outside this audit round |
| `names.HeatmapAnnotation` | `get_annotation_names` | 1 | Outside this audit round |
| `names.HeatmapList` | `heatmap_names` | 1 | Outside this audit round |
| `names<-.HeatmapAnnotation` | `rename_annotations` | 2 | Outside this audit round |
| `ncol.Heatmap` | `heatmap_summary` | 1 | Outside this audit round |
| `nobs.AnnotationFunction` | `nobs` | 2 | Outside this audit round |
| `nobs.HeatmapAnnotation` | `nobs` | 2 | Outside this audit round |
| `nobs.SingleAnnotation` | `nobs` | 2 | Outside this audit round |
| `normalize_comb_mat` | `normalize_comb_mat` | 3 | Outside this audit round |
| `normalize_genomic_signals_to_bins` | `normalize_genomic_signals_to_bins` | 6 | Outside this audit round |
| `nrow.Heatmap` | `heatmap_summary` | 1 | Outside this audit round |
| `oncoPrint` | `tilesig.oncoPrint` | 32 | Outside this audit round |
| `order.comb_mat` | `order_comb_mat` | 3 | Outside this audit round |
| `packLegend` | `tilesig.packLegend` | 8 | Outside this audit round |
| `pheatmap` | `pheatmap` | 59 | Recorded |
| `pindex` | `tilesig.pindex` | 3 | Outside this audit round |
| `plot.Heatmap` | `draw` | 2 | Outside this audit round |
| `plot.HeatmapAnnotation` | `draw_annotation` | 2 | Outside this audit round |
| `plot.HeatmapList` | `draw` | 2 | Outside this audit round |
| `prepare` | `tilesig.prepare` | 2 | Outside this audit round |
| `print.comb_mat` | `format_comb_mat` | 2 | Outside this audit round |
| `re_size` | `tilesig.re_size` | 2 | Outside this audit round |
| `restore_matrix` | `tilesig.restore_matrix` | 4 | Outside this audit round |
| `rowAnnotation` | `tilesig.rowAnnotation` | 1 | Outside this audit round |
| `row_anno_barplot` | `tilesig.row_anno_barplot` | 1 | Outside this audit round |
| `row_anno_boxplot` | `tilesig.row_anno_boxplot` | 1 | Outside this audit round |
| `row_anno_density` | `tilesig.row_anno_density` | 1 | Outside this audit round |
| `row_anno_histogram` | `tilesig.row_anno_histogram` | 1 | Outside this audit round |
| `row_anno_points` | `tilesig.row_anno_points` | 1 | Outside this audit round |
| `row_anno_text` | `tilesig.row_anno_text` | 1 | Outside this audit round |
| `row_dend` | `tilesig.row_dend` | 2 | Outside this audit round |
| `row_order` | `tilesig.row_order` | 2 | Outside this audit round |
| `set_component_height` | `tilesig.set_component_height` | 2 | Outside this audit round |
| `set_component_width` | `tilesig.set_component_width` | 2 | Outside this audit round |
| `set_name` | `tilesig.set_name` | 1 | Outside this audit round |
| `set_name<-` | `rename_sets` | 3 | Outside this audit round |
| `set_size` | `tilesig.set_size` | 1 | Outside this audit round |
| `size.AnnotationFunction` | `annotation_size` | 2 | Outside this audit round |
| `size.HeatmapAnnotation` | `annotation_size` | 2 | Outside this audit round |
| `size.SingleAnnotation` | `annotation_size` | 2 | Outside this audit round |
| `size<-.AnnotationFunction` | `resize_annotation` | 3 | Outside this audit round |
| `size<-.HeatmapAnnotation` | `resize_annotation` | 3 | Outside this audit round |
| `size<-.SingleAnnotation` | `resize_annotation` | 3 | Outside this audit round |
| `smartAlign2` | `tilesig.smartAlign2` | 4 | Outside this audit round |
| `str.comb_mat` | `comb_summary` | 2 | Outside this audit round |
| `subset_gp` | `tilesig.subset_gp` | 2 | Outside this audit round |
| `subset_matrix_by_row` | `tilesig.subset_matrix_by_row` | 2 | Outside this audit round |
| `subset_no` | `tilesig.subset_no` | 2 | Outside this audit round |
| `subset_vector` | `tilesig.subset_vector` | 2 | Outside this audit round |
| `summary.Heatmap` | `heatmap_summary` | 2 | Outside this audit round |
| `summary.HeatmapList` | `heatmap_summary` | 2 | Outside this audit round |
| `t.comb_mat` | `CombinationMatrix.transpose` | 1 | Outside this audit round |
| `test_alter_fun` | `tilesig.test_alter_fun` | 3 | Outside this audit round |
| `textbox_grob` | `tilesig.textbox_grob` | 15 | Outside this audit round |
| `unify_mat_list` | `tilesig.unify_mat_list` | 2 | Outside this audit round |
| `upset_left_annotation` | `tilesig.upset_left_annotation` | 10 | Outside this audit round |
| `upset_right_annotation` | `tilesig.upset_right_annotation` | 9 | Outside this audit round |
| `upset_top_annotation` | `tilesig.upset_top_annotation` | 9 | Outside this audit round |
| `width.AnnotationFunction` | `annotation_size` | 2 | Outside this audit round |
| `width.Heatmap` | `width` | 2 | Outside this audit round |
| `width.HeatmapAnnotation` | `annotation_size` | 2 | Outside this audit round |
| `width.HeatmapList` | `width` | 2 | Outside this audit round |
| `width.Legends` | `legend_size` | 2 | Outside this audit round |
| `width.SingleAnnotation` | `annotation_size` | 2 | Outside this audit round |
| `width<-.AnnotationFunction` | `resize_annotation` | 3 | Outside this audit round |
| `width<-.HeatmapAnnotation` | `resize_annotation` | 3 | Outside this audit round |
| `width<-.SingleAnnotation` | `resize_annotation` | 3 | Outside this audit round |
| `widthDetails.annotation_axis` | `intrinsic_size` | 1 | Outside this audit round |
| `widthDetails.legend` | `legend_size` | 1 | Outside this audit round |
| `widthDetails.legend_body` | `legend_body_size` | 1 | Outside this audit round |
| `widthDetails.packed_legends` | `legend_size` | 1 | Outside this audit round |
| `widthDetails.textbox` | `intrinsic_size` | 1 | Outside this audit round |
