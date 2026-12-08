# Three-repeat manuscript benchmark methods

This document describes the current Table 1, Supplementary Figure S3A–C and supplementary Table S1 rerun. All measurements finished on 3 December 2026. The consolidated dataset contains 117 completed workflows and 9 full-vector attempts stopped at the original memory guard; the methods and resource limits below were preserved.

## Experimental design and statistics

Each setting uses three technical repetitions of the same input in fresh worker processes, with two requested CPU threads. The source matrices, input orders, rendering settings, output dimensions and package implementations are preserved from the current manuscript benchmark. TileSig is frozen at 0.1.0.dev0, PyComplexHeatmap at 1.8.5 and R ComplexHeatmap at 2.25.3. All 89 frozen TileSig Python module hashes match the retained November 30 benchmark manifest.

The final canonical dataset contains 42 settings and 126 selected records: 54 synthetic PNG observations, 18 matched raster-export observations, 36 fetal lung RNA observations and 18 full-vector attempts. Repetitions quantify variability between executions of the same workload. They are not independent biological samples or independent random datasets.

Tables report medians, including the median of the per-run peak-memory measurements. The earlier convention that used the highest TileSig full-vector RSS across repetitions is replaced by the median of those per-run peaks. Package/TileSig multiples are recomputed from unrounded medians before display rounding. Their display follows the existing two-significant-digit convention, using scientific notation when required; worksheet formulas and caches retain the unrounded ratios. No fold ratio is calculated for an unavailable completed-workflow result.

Small boxplots replace the original observation markers. The median is the central line, the box spans the first and third quartiles using linear interpolation, and whiskers reach the observed minimum and maximum. These ranges are not confidence intervals. Three identical observations produce a collapsed box. Retained connecting lines join medians at the original measured-size positions. Missing completed-workflow results are not connected across an absent point. Numerical plot annotations retain the original rule: maxima of the median series in S3A/S3C and per-setting medians in S3B.

## Workloads

**Synthetic PNG, Table 1 and S3A.** Six square float32 normal matrices have side lengths 10, 100, 1,000, 2,500, 5,000 and 10,000. The dataset seed is 1001. Every package receives the same matrix at each size, in input order, with clustering and numerical BlockMean disabled. Each body contains 2,048 × 2,048 pixels. Table 1 selects the 10,000 × 10,000 case and reports PNG time, peak RAM and file size. S3A retains all six sizes and the three metrics.

**Matched raster PDF/SVG, Table S1 and S3B.** Raster and vector export share a 10,000 × 10,000 float32 fixture, seed 1001, combining Gaussian noise, cosine waves, localized fields, a diagonal band and stripes. The PNG scaling series uses its separate normal-matrix fixtures. Each raster workflow calculates the same arithmetic floor-bin BlockMean inside the measured interval, producing a 2,048 × 2,048 numerical grid, then renders and closes a 72 dpi raster-body PDF or SVG on local disk. The numerical preprocessing is shared across packages; the result is supplied to each renderer. These rows do not measure each package's distinct native matrix-reduction defaults.

**Fetal lung RNA, Table 1 and S3C.** The matrix has 10,000 genes. S3C retains 2,400, 10,000, 50,000 and 71,752 columns for TileSig's native tiled CPU path, PyComplexHeatmap and R ComplexHeatmap. The first three inputs use mean-bin columns; the full-size input retains individual cells. Within-split Ward ordering is computed and applied during the timed window, using the same verified gene- and cell-group arrangement. The timed operation also includes reindexing, annotations, drawing, PNG encoding and file close. No additional BlockMean is applied. Table 1 selects the 71,752-column case and reports PNG time and primary peak RAM.

**Full-vector PDF/SVG, Table S1 and S3B.** Each renderer receives the complete cell grid of the shared structured export fixture and exports at 72 dpi to a RAM-backed memfd output. Table S1 retains the original full-vector time rows. S3B additionally shows peak RAM and completed output sizes. A stopped attempt has no completed-export time or completed file-size measurement; its elapsed time at interruption remains diagnostic provenance.

## Timing and memory scopes

| Workload | Reported time | Reported primary memory |
|---|---|---|
| Synthetic PNG | Rendering and PNG encoding from resident prepared input through PNG close; imports and input loading excluded | Process-tree RSS sampled every 20 ms during rendering |
| Matched raster PDF/SVG | Loaded full matrix through shared floor-bin BlockMean, rendering and export close | Process-tree RSS sampled every 20 ms over the loaded-input-to-export window |
| Fetal lung RNA PNG | Resident complete inputs through Ward ordering, reindexing, annotation, drawing and PNG close | Linux process VmHWM after a `clear_refs=5` high-water reset at the resident-input boundary |
| Completed full-vector PDF/SVG | Loaded full matrix through export to memfd and file close | GNU time `%M` peak over the export process lifetime, including startup/import/loading |

Reported time and reported memory therefore have workload-specific scopes. In particular, full-vector lifetime peak memory must not be described as a peak restricted to the loaded-input timing window. Reported RSS/RAM excludes the temporary output's separate physical allocation unless the measurement definition explicitly says otherwise. File sizes are MiB, memory values are GiB, and the vector guard threshold below is decimal GB.

## Resource limits and censoring

Synthetic PNG and matched raster workers retain the original 180 s timeout and 32,768 MiB process-tree RSS limit. RNA retains the 48 GiB process limit, 8 GiB host-available-memory reserve, 1,200 s worker timeout and 12 GiB minimum free disk space. The monitored lifetime process-tree peak used to stop an RNA worker is a diagnostic guard measurement; successful RNA primary memory is the reset process VmHWM. These two RSS scopes are not pooled.

The full-vector guarded configurations retain the 55,000,000,000-byte threshold applied to the combined sampled process-tree RSS, observed swap and physical memfd allocation. The cross plotted at a memory-guard stop is the observed process-tree RSS component, not the combined guard quantity. The preserved R full-vector PDF configuration is a separate historical exception: it has a 278 s timeout and no memory guard. Consequently, it is inaccurate to state that every vector setting uses the 55 GB memory guard. Any R PDF interruption must be labelled by its actual recorded cause.

All 36 selected RNA workflows completed successfully and passed numeric/order checks. The separately tested RNA-censoring fallback remained inactive; no incomplete primary RNA HWM observations enter the final tables or plots.

## Retry and preflight provenance

The first PyComplexHeatmap RNA attempt at 71,752 columns, repeat 1, stopped at the unchanged host-available-memory reserve, with a recorded lifetime process-tree peak of approximately 45.339 GiB. This was below the 48 GiB process cap and is not evidence that the process cap was exceeded. Its failed receipt, configuration and log are preserved separately with hashes.

After the user freed host memory, the same case was retried once with identical input, RNG, ordering, software and resource limits. The retry completed, and all 36 selected RNA observations passed numeric and order checks. The canonical RNA comparison therefore retains three completed observations per setting while disclosing the additional excluded guarded attempt. All 18 vector attempts reached a terminal recorded outcome. This gives **127 physical benchmark launches for 126 selected canonical records**. Do not erase the earlier stop or describe 127 physical launches as 126 total attempts.

Three separate preflight adapter smoke processes are validation checks and are not benchmark observations. They are excluded from both the 126 canonical record count and the physical benchmark-launch count above.

## Artwork and final verification

The current Desktop Table 1 has five metric rows and Table S1 has eight; the workbook retains exactly two sheets. S3 retains its one-page A/B/C composition. The SVG templates retain their geometry, Arial text, Set1 mapping, axes and legends. Historical observations are used only to recover unchanged SVG plot coordinates; new reported statistics come exclusively from the fresh consolidated records.

Final checks reconciled all 42 setting keys and repeat IDs against `data/all_runs.json`, independently recomputed the reported statistics and fold ratios, and verified guard reasons and RSS scopes. Source/output table structures, both workbook sheets, final SVG/PDF renders and embedded Arial fonts passed review. All observed extrema and whisker strokes fit the retained axes. Each PDF retains the exact original MediaBox without changing the SVG element scale. The completed-export status legend now uses a small horizontal boxplot at its original position. The XLSX preservation report verifies unchanged rows, columns, merges and page margins.

## Replacement publication legends

**Table 1. Heatmap PNG benchmark.** TileSig, PyComplexHeatmap and R ComplexHeatmap were compared on a fixed-order 10,000 × 10,000 synthetic matrix and a 10,000-gene × 71,752-cell fetal lung RNA matrix. The RNA workflow includes computing and applying the same verified within-split Ward order. Time begins with the required inputs resident in memory and ends when the PNG file is closed. Values are medians of three fresh completed worker processes per setting. Synthetic peak RAM is process-tree RSS sampled during rendering; RNA peak RAM is the resident-input-reset process VmHWM. Parentheses give each package's unrounded median divided by the corresponding TileSig median. Bold marks the lowest value in each metric row. Supplementary Figure S3A/C shows the corresponding scaling series.

**Supplementary Figure S3. Benchmark workload details.** **(A)** Synthetic PNG scaling across six square float32 normal matrices with side lengths 10, 100, 1,000, 2,500, 5,000 and 10,000. The same seed-1001 input is used across three packages at each size, in input order without clustering or numerical BlockMean; each heatmap body contains 2,048 × 2,048 pixels. Panels show PNG time, rendering-phase sampled process-tree peak RSS and PNG file size. **(B)** PDF and SVG export from a 10,000 × 10,000 matrix. Raster cases calculate the same floor-bin arithmetic BlockMean inside the measured interval and export a 2,048 × 2,048 body at 72 dpi to disk. Full-vector cases retain all cells and use 72 dpi with RAM-backed output. Time and file size are shown for completed exports; crosses identify observed RSS at the indicated guard stops. Guarded vector configurations use a 55 decimal GB combined-memory limit; R full-vector PDF retains its separate 278 s timeout with no memory guard. **(C)** Fetal lung RNA across 2,400, 10,000, 50,000 and 71,752 columns for 10,000 genes. The first three inputs contain mean-bin columns and the last retains individual cells. Time includes Ward ordering, reindexing, annotations, drawing and PNG close, without further BlockMean. The middle plot isolates Ward ordering and reindexing time; primary memory is reset process VmHWM. Boxes show medians and linearly interpolated first–third quartiles across three technical repeats; whiskers show minima–maxima, not confidence intervals. Lines connect medians. The original log-axis conventions are retained. Completed-output statistics and diagnostic guard RSS have distinct meanings, as defined in Methods.

**Table S1. PDF and SVG export benchmark.** The original raster BlockMean and full-vector settings were repeated in three fresh processes per package and output format. Completed values are medians, with RAM summarized as the median of the per-run peak measurements. Raster workflows include shared numerical BlockMean and 72 dpi disk export; full-vector workflows preserve the complete cell grid and use 72 dpi RAM-backed output. Parentheses give package/TileSig ratios calculated before display rounding. Interrupted exports have no completed latency or completed file size; a dagger identifies the recorded stop condition. Vector memory and stop conditions follow the configuration-specific definitions in Methods, including the R PDF exception.

## Final observed status

- 126 selected canonical records, 42 settings, three unique repeat IDs per setting.
- 117 completed workflows and 9 memory-guard stops; 39 wholly completed settings and 3 wholly guard-stopped settings.
- All 54 synthetic PNG, 18 matched raster-export and 36 selected RNA observations completed successfully.
- Full-vector export: all three TileSig PDF, all three TileSig SVG and all three R PDF workflows completed. PyComplexHeatmap PDF, PyComplexHeatmap SVG and R SVG each reached the original 55 GB combined-memory guard in all three attempts.
- R PDF completed below its historical 278 s timeout in all three attempts; no R PDF timeout occurred.
- 127 measured benchmark-worker launches: 126 selected records plus the one archived initial RNA host-reserve stop. Three preflight adapter-worker processes and the native controller probe remain separate validation checks.
- Independent numerical audit: 132 independently recomputed metric distributions and 257 unique evidence-file hashes passed; see `qa/final_independent_data_audit.json`.
