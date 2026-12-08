# TileSig limits when translating R ComplexHeatmap workflows

This review compared TileSig 0.1.0.dev0 with the ComplexHeatmap 2.30.0 release
source from Bioconductor 3.24 on 30 November 2026. It used the upstream
implementation and book, a review of the native TileSig entry points, and
targeted Python probes. The earlier R rendering examples used ComplexHeatmap
2.25.3. The 2.30.0 release was reviewed from source. The broader argument
inventory retains its individual historical evidence statuses. [Bioconductor release](https://bioconductor.org/packages/3.24/bioc/html/ComplexHeatmap.html) · [Release source](https://bioconductor.org/packages/3.24/bioc/src/contrib/ComplexHeatmap_2.30.0.tar.gz) · [ComplexHeatmap book](https://jokergoo.github.io/ComplexHeatmap-reference/book/)

| Operation requiring adaptation | Available TileSig workflow |
|---|---|
| Retrieve fitted child dendrograms and the slice-level parent from a prepared split heatmap. | `row_dend` and `column_dend` return a copy of the global scientific linkage when available. The display can draw group and item trees, and `Dendrogram` helpers can build separate trees. [R tree queries](https://jokergoo.github.io/ComplexHeatmap-reference/book/a-single-heatmap.html#extract-orders-and-dendrograms) |
| Apply a categorical split directly to a composition containing only annotation components. | Compose standalone tracks with shared IDs. To show groups, use one composition per group or add a matrix panel that defines the splits. [R annotation-only composition](https://jokergoo.github.io/ComplexHeatmap-reference/book/a-list-of-heatmaps.html#concatenate-only-the-annotations) |
| Import existing SVG, PDF or EPS artwork as an annotation and retain its vector content. | `anno_image` embeds raster images. Native drawing callbacks can create vector lines, shapes and text in SVG/PDF exports. [R image annotations](https://jokergoo.github.io/ComplexHeatmap-reference/book/heatmap-annotations.html#image-annotation) |
| Interpret HTML or Markdown inline in ordinary title, label or legend strings. | Use explicit text segments in `TextBox` and supported heatmap titles. Regular label style dictionaries apply to whole labels. [R gridtext integration](https://jokergoo.github.io/ComplexHeatmap-reference/book/integrate-with-other-packages.html#gridtext) |
| Estimate a weighted KDE or a non-Gaussian KDE from raw sample columns in a density heatmap. | `densityHeatmap` estimates Gaussian kernels with configurable bandwidth. An externally calculated density matrix can be displayed with `Heatmap`. [R density plots](https://jokergoo.github.io/ComplexHeatmap-reference/book/other-high-level-plots.html) · [R stats density](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/density.html) |
| Resolve chromosome lengths directly from a genome assembly name. | Pass chromosome sizes explicitly to `bin_genome`. The `assembly` parameter records and checks assembly identity. The other interval windows and coverage operations use the supplied coordinates. [R genome-level heatmaps](https://jokergoo.github.io/ComplexHeatmap-reference/book/genome-level-heatmap.html) |
| Interpolate in additional colour spaces or retain per-category alpha in a colour mapping. | `ColorMapping` supports LAB, RGB and sRGB. A sampled palette can supply additional colour ramps. Native object styles expose transparency where supported. [R circlize colour interpolation](https://jokergoo.github.io/circlize/reference/colorRamp2.html) |

Click and brush selection belongs to the separately released
InteractiveComplexHeatmap companion. TileSig's examples use static exports
or embed the native image in another application, and the Python API exposes
values and order for inspection. [R companion workflow](https://jokergoo.github.io/ComplexHeatmap-reference/book/interactive.html)

See the [workflow comparison](R_COMPATIBILITY.md), [API reference](API_REFERENCE.md)
and [single-heatmap reference](SINGLE_HEATMAP_REFERENCE.md) for TileSig's
default ordering, visual parameters and data-access contracts.
