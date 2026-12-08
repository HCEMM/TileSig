# Benchmark measurements from 3 December 2026

Each setting used three fresh worker processes, two requested CPU threads and fixed input and rendering settings. The site reports the median of the three measurements for each metric, including the median of the per-run peak RAM. The technical repeats used the same input and quantify execution-to-execution variation. Package versions were TileSig 0.1.0.dev0, PyComplexHeatmap 1.8.5 and R ComplexHeatmap 2.25.3.

## Synthetic PNG

All three packages rendered the same square float32 normal matrices at six sizes, with dataset seed 1001 and a 2,048 × 2,048-pixel heatmap body. The measured `render_png_s` interval starts with the prepared input resident in memory and ends when the PNG file closes. Renderers keep input order with clustering and numerical BlockMean disabled. Peak RSS is the maximum process-tree RSS sampled every 20 ms during the same PNG interval. The raw rows also report whole-worker RSS and the other timing fields. All 54 runs completed.

Download the [individual runs](benchmark_runs.csv), [metric summaries](benchmark_summary.csv), [environment](benchmark_environment.json) and [configuration](benchmark_config.json). The summary includes the interquartile range and observed extrema from the three runs.

## Raster and full-vector PDF and SVG

All three packages used the same 10,000 × 10,000 structured float32 fixture and 72 dpi. The measured raster workflow calculates the same arithmetic floor-bin BlockMean on a 2,048 × 2,048 grid, renders, encodes and writes the file to local disk. It records process-tree peak RSS sampled every 20 ms from the resident input through file close. All 18 raster runs completed.

Full-vector exports preserve the complete cell grid and write to RAM-backed output. The completed-export clock runs from loaded data to file close. The completed peak RAM uses GNU time `%M` over the worker lifetime, including startup, imports and input loading. Three settings reached the 55 GB combined-memory guard on all three attempts. The guard counts sampled RSS, observed swap and the temporary output's physical allocation. The table shows the observed sampled RSS component for these stops. The CSV records elapsed time at interruption separately and leaves completed latency and size empty. R ComplexHeatmap full-vector PDF uses its own 278 s timeout and completed all three runs.

Download the [raster runs](raster_exports/benchmark_runs.csv), [full-vector attempts](raster_exports/vector_runs.csv) and [export medians](raster_exports/export_summary.csv).

## Fetal lung RNA PNG

The resident inputs contain 10,000 genes and 2,400, 10,000, 50,000 or 71,752 columns. The first three inputs contain class-wise mean bins and the fourth retains individual cells. The timed work includes within-split Ward ordering, applying the order, annotations, rendering, encoding and PNG file close. The same verified split arrangement and values are used across packages. Peak RAM is Linux process VmHWM after a high-water mark reset once the inputs are resident. Each renderer writes at 160 dpi and uses its own canvas layout. All 36 selected runs completed and passed numerical and ordering checks.

An additional PyComplexHeatmap attempt at 71,752 columns reached the host-available-memory reserve. The same setting and input were retried successfully, and that completed retry is included among the 36 selected runs. The 126 selected measurements across all workloads therefore came from 127 benchmark-worker launches.

Download the [individual RNA runs](../fetal_rna_benchmark/runs.csv), [median summary](../fetal_rna_benchmark/summary.csv) and [protocol and input hashes](../fetal_rna_benchmark/manifest.json).
