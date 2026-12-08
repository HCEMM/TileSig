# R compatibility: current native contract

## Feature coverage against R ComplexHeatmap

The 30 November 2026 review checked the released ComplexHeatmap 2.30.0 source
and workflow families in the author's book, with targeted Python probes. It
confirmed seven specific limits for translating workflows. The existing
2.25.3-based register retains its evidence for 210 exported names/method
generics and 1,023 argument records. [Confirmed limits](R_COMPLEXHEATMAP_GAPS.md) · [Bioconductor release](https://bioconductor.org/packages/3.24/bioc/html/ComplexHeatmap.html) · [ComplexHeatmap book](https://jokergoo.github.io/ComplexHeatmap-reference/book/)

| R workflow | Native Python entry points | Differences to account for |
|---|---|---|
| Single heatmaps, splits and dendrograms | `Heatmap`, `row_order`, `column_order`, `Dendrogram` | The default numeric transform, automatic ordering, k-means repeats and slice clustering follow native rules. Pass the scale, order and linkage controls explicitly for comparisons. Uncompressed `Heatmap` and `SourceHeatmap` order queries return zero-based positions in their supplied input. |
| Annotation tracks and custom graphics | `HeatmapAnnotation`, `rowAnnotation`, `columnAnnotation`, `anno_*`, `CustomAnnotation` | For explicit band sizes use millimetres. R collection `name`, `simple_anno_size_adjust`, relative grid units and R drawing closures require adaptation. |
| Horizontal and vertical heatmap lists | `HeatmapList`, `+`, `\|`, `main_heatmap`, `draw`, `make_layout` | Configure clustering, splits and panel legends on the children. R's list-level draw overrides and `legend_grouping` have no direct equivalent. `layout="independent"` retains per-panel labels and trees on the same shared axis. |
| Colour mapping, legends and post-layout decoration | `ColorMapping`, `colorRamp2`, `Legend`, `packLegend`, `decorate_*`, `DrawingContext` | Use native callbacks, layout boxes and supported graphics dictionaries in place of R grid viewports or grobs. Fonts, unit conversion and colour lookup can change appearance across renderers. |
| OncoPrint and UpSet | `oncoPrint`, `alter_graphic`, `UpSet`, `make_comb_mat`, `extract_comb` | Check event inclusion, percentage denominators, combination mode and ordering explicitly when migrating a figure. Callback signatures are Python-specific. |
| Density, frequency and projected 3D heatmaps | `densityHeatmap`, `frequencyHeatmap`, `Heatmap3D`, `bar3D` | Set density support, bins and statistic explicitly. The projected geometry and density estimators follow native rules. |
| Genome-level and regional signal views | `bin_genome`, `convert_intervals`, `normalize_genomic_signals_to_bins`, `SignalHeatmap` | Pass explicit chromosome sizes, coordinate conventions and interval tables or aligned signal matrices. R `GRanges` objects and the EnrichedHeatmap workflow need preprocessing or adaptation. |
| pheatmap and integrations | `pheatmap`, `compare_*`, `to_matplotlib`, the RStudio/reticulate recipe | The wrapper accepts selected R-style options and returns a Python heatmap. Comparison functions take a separately generated reference image. R graphics-device and `silent` behaviour require different calls. |
| Interactive selection and external R graphics | Static SVG/PNG/PDF export and integration examples | InteractiveComplexHeatmap is a separate R package. Shiny click/brush workflows and R graphics device or ImageMagick controls have no equivalent in the current static API. |

Earlier local R 4.3.3 with ComplexHeatmap 2.25.3 drew an annotated two-panel plot,
OncoPrint, UpSet and a frequency heatmap. The tests checked explicit row and
column IDs, a three-intersection fixture, and fixed gaps and tree cuts in the
R `pheatmap` wrapper. See the [Python signatures and examples](API_REFERENCE.md).

## Implemented diagnostics

`compare_heatmap`, `compare_heatmap2` (`getattr(ch, 'compare_heatmap.2')`) and
`compare_pheatmap` create labeled, exportable side-by-side panels and a numerical
report. A separately captured reference image is required. The library never
starts R and never treats a second native call as independent evidence.

```python
result = ts.compare_pheatmap(matrix, reference='R-reference.png',
    reference_data={'source': 'pheatmap::pheatmap, R version and explicit settings',
                    'rows': [...], 'columns': [...], 'values': [...]},
    scale='none', cluster_rows=False, cluster_cols=False)
result.save('comparison.pdf')
result.save_report('comparison.json')
```

Reference rows/columns/values describe the reference's **display order**. Missing
metadata yields `None` comparison results. An image alone cannot establish
numerical equality. Supplied provenance is recorded, not authenticated. Panels
retain their own pixel dimensions without resampling to manufacture a match.
PNG/SVG/PDF are composed by the existing native sinks; the independent panel is
an embedded raster, the native panel retains its scene geometry. Comparisons
have the same canvas budgets as the native plot.

The two stats/gplots diagnostics translate explicit Rowv/Colv, scale, col,
labRow/labCol, cexRow/cexCol (12pt base), main and native Heatmap options.
`compare_pheatmap` executes the actual pheatmap wrapper. R trace, density-key,
expressions/closures and device/layout arguments are not evaluated. These are
usable Python diagnostic adaptations, not automatic replacements for the R
functions that create two R plots in an active device.

Actual current R4.3.3 references: stats and pheatmap raw/unclustered fixtures
agree in displayed IDs/values. The inspected gplots heatmap.2 fixture with
`revC=TRUE` has reversed displayed rows; the diagnostic records False for row
and positional value equality. This is a useful detected difference. No full
R/default/clustered-order or pixel-perfect claim follows from these fixtures.

## Newly implemented pheatmap operations

- `breaks`: finite increasing sequence and explicit color sequence. Equal
  lengths use native continuous LAB ColorMapping; one more break than colors
  uses left-closed bins, matching R ComplexHeatmap's translation. Values outside
  bounds saturate. Other lengths reject. Native rasterization keeps the
  existing 256-entry LUT, so visual bin boundaries have LUT quantization. This
  is different from pheatmap's original right-closed cut boundaries. Use
  explicit `scale='none'` when comparing raw breaks.
- `na_col` explicitly colours partial missing values in the ordinary native
  numeric cell display. It preserves numerical preparation and skips numeric
  labels on those cells. The rule applies to uncompressed cells and centre
  sampling. Use `raster_resize_mat=False` to request sampling explicitly.
- Explicit `cluster_rows=True` or `cluster_cols=True` requests a full tree on
  that axis when no split, k-means or explicit order is supplied. `cutree_*`
  requests a tree cut. `gaps_*` with clustering disabled creates a fixed split
  at the supplied positions. These controls use standard ordering unless an
  explicit native `ordering` is supplied.
- `cellwidth`, `cellheight`: positive **native PDF points per cell**, 1/72 inch.
  Body mm = cell count × points ×25.4/72. Conflicting body/autoscale controls or
  mean compression reject. R grid pt is1/72.27 inch: measured difference0.375%
  (36pt totals12.7mm native versus12.6526mm R). Existing native point units stay.
- `kmeans_k`: real input aggregation, before normalization, with sklearn KMeans,
  n_init10 and native random_state. Returned `kmeans_membership` maps original
  row IDs to center labels; `kmeans_centers` contains original numeric group
  means. This changes row count, unlike row_km. Ambiguous original-row metadata,
  custom number matrices and row annotations reject. R RNG/initialization are
  different; agreement on a separated fixture is limited evidence.
- `clustering_callback(linkage, matrix)`: copied SciPy-format tree and processed
  observations (rows for each clustered axis); returns a valid complete tree.
  A newly constructed plot uses that tree, including order/cutree effects.
  Explicit callback selects full-tree clustering when split was unspecified.
  Compression, categorical splits and nonhierarchical algorithms reject rather
  than silently skipping the operation. R hclust objects/callback syntax differ.
- `annotation` aliases annotation_col with conflict detection. `drop_levels`
  explicitly removes or retains unused pandas categorical levels on private
  annotation copies, including actual legend entries. Omitted retains native
  behavior. `fontface`/fontface_row/fontface_col set real name gp styles.
- `filename` explicitly saves via the native exporter and still returns Heatmap.
  `run_draw=True` performs native scene rendering without opening a browser; a
  supplied filename already performs that draw. Omitted controls remain lazy.

Existing scale semantics are unchanged: None inherits native defaults, row uses
the native transform/clipping and column uses sample-ddof1 explicit scaling.
The native sparse row path uses population moments; constant/NA cleaning and
clipping differ from R. This is a material numerical contract, not hidden parity.

## Newly implemented Heatmap controls

`color_space` explicitly selects LAB/RGB/sRGB palette interpolation without
changing values. A ColorMapping specifies its own space; conflicting overrides
reject. Omitted color behavior remains exactly as before. `post_fun(plotter,
sink, layout)` executes after a native component's labels, legends and existing
decorations. It can write native scene fragments; it is not an R closure or a
Matplotlib axes callback. In a list it runs per heatmap component.

`km` aliases row_km, `split` aliases row_split. Duplicate aliases reject.
row_km/column_km create groups over processed native clustering input without
aggregating or changing displayed values. Repeats use independent seeded native
MiniBatchKMeans partitions, align labels with maximum overlap, then vote (tie:
lowest aligned group). Exposed `_r_km_membership` records original-ID membership.
O(n×k) vote storage avoids an n² consensus matrix. Existing categorical splits
combine with km groups. Supplied trees and numeric tree-cut splits conflict.
This algorithm is **not R clue::cl_consensus** and can yield different groups;
it is a deliberate substantial native algorithm difference, not full R parity.

row_dend_reorder/column_dend_reorder accept False, True (processed item means)
or finite original-ID weights. Child orientation follows recursive child-mean
weights; topology and heights stay. Explicit requests can select a full tree
when native split was unspecified. IDs remain bound through reorder/subset/
rename. cluster_row_slices/cluster_column_slices explicitly choose the existing
native between-group profile ordering or input slice sequence. Native profile
correlation/average linkage differs from R's slice-mean Euclidean policy.
`jitter` adds uniform clustering-only noise, magnitude1e-10 for True, or a
nonnegative explicit magnitude; displayed values stay unchanged. It uses a local
seeded generator; it does not reproduce R's RNG.

## Additional controls implemented during completion

See [R_COMPLETION_CONTROLS.md](R_COMPLETION_CONTROLS.md) for actual behavior,
units, conflicts, defaults and deliberate native adaptations for total component
dimensions, raster sampling/reduction, parent-tree separators, independent axis
fonts, annotation name alignment, text/image/block positioning, bars, curves,
numeric labels, horizon folds and categorical full color mappings.

The eight formerly named capability gaps now have native implementations and
focused behavior evidence. Whole-task semantic closure remains pending: the
historical210symbol/1023formal register includes other unverified behaviors.
The current targeted review identified additional actual annotation gaps; its
scope and remaining findings are in validation/r_completion_2026-11-10/.

## Explicit engine/language differences

R graphics-device selection/device-specific parameters, ImageMagick dispatch,
S4 objects, R grid units/viewports, expressions and global device lifecycle are
not embedded in the native runtime. Python callbacks, physical numeric units,
object operations and native scene sinks are the explicit replacement contracts.
HeatmapAnnotation collection name dispatch, simple_anno_size_adjust fixed/flexible
R resizing and pheatmap silent device semantics remain explicit interface
differences. These do not justify marking unrelated functionality verified.
The own engine and original numerical/data defaults have priority.

## Current continuation evidence (2026-11-11)

Annotation scalar font families, direct simple-track physical sizes and native
empty-slice zoom now have behavior tests. See R_COMPLETION_CONTROLS.md for exact
units/defaults/boundaries, and validation/r_audit_closure_2026-11-11/REPORT.md
for verification. A targeted 70-formal decision ledger resolves the selected
summary/callback/interface questions without promoting all R semantics. The
wider 185-symbol/718-formal re-audit remains incomplete; full_R_parity is false.

## Heatmap formal audit continuation (2026-11-11)

All83Heatmap formals now have individual native source/mapping/boundary decisions
in validation/heatmap_audit_sparse_2026-11-11/heatmap-formal-decisions.json. Fresh
selected probes cover rejected device/Magick controls, alias conflicts and
ordered native PNG/PDF/SVG export; existing behavior tests provide additional
control-specific evidence. These are source decisions with selected runtime
coverage, not proof of every formal's full R semantics. No blanket status
promotion was made. Original25/305source scope plus Heatmap83 is26/388; the
remaining not-source-reaudited queue is184symbols/635formals. Numerical defaults,
algorithms, callback signatures, physical units and device boundaries remain
native. Full_R_parity=False.

## HeatmapAnnotation24 and pheatmap59 audit continuation (2026-11-11)

Individual decisions and exact evidence for all24+59formals are saved in
validation/annotation_pheatmap_audit_2026-11-11/formal-decisions.json. Actual
collection border/NA/legend and annotation-name family gaps were fixed, with
wrapper routing/validation regressions. Details/units/defaults are documented
in R_COMPLETION_CONTROLS.md. All210symbols/1023formal identities and historical
status fields remain; new native control evidence is an addendum, not whole-R
formal acceptance. Source-reviewed scope is now28symbols/471formals;182symbols/
552formals remain not source-reaudited. Even source-reviewed rows can have
unverified R semantics. Full_R_parity=False.
