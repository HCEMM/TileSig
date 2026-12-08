# Synthetic benchmark

This local benchmark compares **TileSig**, **PyComplexHeatmap**, and **R ComplexHeatmap**, using the current TileSig CPU renderer. It preserves the native package API and all historical measurements. It never uploads results or starts a long run while building the website. Select TileSig with `--engines tilesig`. Saved runs retain the engine IDs used when they were recorded and can be rendered with the current labels using `benchmarks.synthetic.report --presentation-only`.

The original design is preserved in `validation/synthetic_benchmark_2026-11-16/source_plan.md`. The current request limits this experiment to synthetic inputs and the current CPU implementation; original/optimized and CUDA ablations, real-data reruns, and Hungarian documentation are outside this experiment.

## Run it

The active requested size series uses **10 × 10, 100 × 100, 1,000 × 1,000, 2,500 × 2,500, 5,000 × 5,000 and 10,000 × 10,000** normal matrices. All plot axes are linear. The `requested_sizes` profile uses one dataset seed and one technical repeat per size/library (18 planned workers); it is a preliminary size series, separate from the original smoke and from the larger multi-seed profiles. Time/memory limits remain active, and limit failures are shown explicitly.

```bash
.venv/bin/python -m benchmarks.synthetic.run --profile requested_sizes --dry-run
.venv/bin/python -m benchmarks.synthetic.run --profile requested_sizes --output validation/my_six_size_series
.venv/bin/python -m benchmarks.synthetic.report validation/my_six_size_series
```

From the project root, using the existing environment:

```bash
export MPLCONFIGDIR=/tmp/tilesig-synthetic-mpl
.venv/bin/python -m benchmarks.synthetic.run --profile smoke --dry-run
.venv/bin/python -m benchmarks.synthetic.run --profile scaling --dry-run
.venv/bin/python -m benchmarks.synthetic.run --profile smoke --output validation/my_synthetic_smoke
.venv/bin/python -m benchmarks.synthetic.report validation/my_synthetic_smoke
```

The dry-run lists exact cases, run counts, dataset seeds, backend names, output body sizes, and resource limits without creating data or launching workers. Smoke uses 10 × 10, 100 × 100, and 1,000 × 1,000 normal matrices, one seed (1001), one technical repeat, and three libraries: **9 measured workers**. It is technical validation, with no scientific scaling or ranking conclusion. It is never pooled with full profiles.

The following are commands for later explicit execution, **not runs performed during setup**:

```bash
.venv/bin/python -m benchmarks.synthetic.run --profile scaling --output validation/synthetic_scaling_full
.venv/bin/python -m benchmarks.synthetic.report validation/synthetic_scaling_full
.venv/bin/python -m benchmarks.synthetic.run --profile shapes --output validation/synthetic_shapes_full
.venv/bin/python -m benchmarks.synthetic.run --profile distributions --output validation/synthetic_distributions_full
.venv/bin/python -m benchmarks.synthetic.run --profile repeatability --output validation/synthetic_repeatability_full
.venv/bin/python -m benchmarks.synthetic.run --profile resolution --output validation/synthetic_resolution_full
.venv/bin/python -m benchmarks.synthetic.run --profile workflow --output validation/synthetic_workflow_full
.venv/bin/python -m benchmarks.synthetic.run --profile dtype --output validation/synthetic_dtype_full
.venv/bin/python -m benchmarks.synthetic.run --profile correctness --output validation/synthetic_correctness
.venv/bin/python -m benchmarks.synthetic.run --profile features --output validation/synthetic_features_full
.venv/bin/python -m benchmarks.synthetic.run --profile clustering --output validation/synthetic_clustering_full
```

Scaling has **1,080 planned runs**: 10 sizes × 2 families × 3 libraries × 10 independent dataset seeds, with three technical repeats at each size ≤100 and one at larger sizes. Repeatability is a separate 270-run experiment (100, 1,000, 10,000 square; 10 seeds × 3 repeats × 3 libraries). Seeds are 1001–1010. Run order is reproducibly randomized within each input/repeat using schedule_seed=9173. Dataset seeds and technical repeat IDs remain distinct in every record.

The optional extended `scaling` profile retains the original plan's square series of 10, 25, 50, 100, 250, 500, 1,000, 2,500, 5,000 and 10,000. The active user-selected profile is `requested_sizes`, with exactly the six sizes listed above. Shape tests include transposed pairs and 10,000 × 50,000 / 100,000 matrices. The default safety envelope can reject those large cases; this is recorded, never omitted.

To customize, save the resolved JSON from Python, edit it, then supply `--config`:

```bash
.venv/bin/python -c 'import json; from benchmarks.synthetic.data import load_profile; print(json.dumps(load_profile("scaling"), indent=2))' > /tmp/synthetic-config.json
.venv/bin/python -m benchmarks.synthetic.run --config /tmp/synthetic-config.json --dry-run
.venv/bin/python -m benchmarks.synthetic.run --config /tmp/synthetic-config.json --output validation/my_custom_experiment
```

Defaults: 180 s per worker including imports/audits, sampled tree RSS limit **32,768 MiB (32 GiB)**, 20 ms sampling, two requested BLAS/OpenMP/native threads, maximum raw input 4 GiB and canvas 40 million pixels. The memory limit was raised from 8 GiB at the user's request; the current six-size comparison uses the same 32 GiB limit for every library and size. The previous 8 GiB series is retained separately as historical evidence. These are safety bounds, not promises about fit. A conservative workspace check (`80 × input cells + 32 × body pixels + axis overhead + 256 MiB`) runs before generation. RSS is a sampled watchdog, not a kernel-enforced hard cap; transient allocation can exceed it between samples. Extreme stress is disabled; even `--profile stress --enable-stress` still obeys all memory/image limits. No system caches are flushed.

## Current delivery provenance

The published six-size report retains the fifteen successful observations from the 32 GiB five-size session and adds three new observations at 2,500 × 2,500. They were measured in two sessions on the same environment with the same adapters, renderer, seed and resource settings; only the selected size list in `profiles.json` changed. Each raw row retains its original run/config/code/session identity. The report-only composite checkpoint maps the expanded display schedule to original records; it is not a resumable measurement checkpoint. Component configurations, environments, manifests and checkpoints, together with the record mapping, are retained in the downloadable `provenance/` directory. The reproduction command above runs a fresh six-size experiment; it does not recreate historical timings.

## Shared data and drawing task

One NumPy-generated dataset is serialized once as little-endian column-major float32 or float64 binary. Every library receives the identical values and order; R never regenerates data from a Python seed. The parent records the binary SHA256. Generation and validation are outside the timed windows. A global benchmark lease permits only one worker at a time, and the worker inherits the lease. Timeouts and interruptions kill the whole worker process group.

Families: uniform [−3,3]; normal mean 0/SD 1; four matching row/column blocks (amplitude 3, baseline −1.5, normal noise SD 0.2); lognormal nonzero values with Bernoulli zero masks at 90%, 95%, 99%; and a simplified gamma-Poisson count model with lognormal gene means, four column groups, lognormal group effects and dispersion 2. This last family is **not a validated biological simulation**. Edge controls separately exercise constants, NaN, extremes and negative values. Actual zero proportion is recorded. All these inputs use **dense storage**, including zero-inflated inputs; no claim of sparse storage efficiency is made. Sparse formats are not silently densified.

There is no normalization. The shared continuous heatmap scale interpolates blue–white–red in sRGB, with finite input minimum/maximum as endpoints (constant input uses value ±0.5). Set1 is used consistently for library comparisons and categorical annotations. The current TileSig API converts rendering data to float32; PyComplexHeatmap retains the incoming matrix dtype and R uses float64. Requested/effective dtypes are recorded separately. The dtype profile includes float64 inputs but is not evidence that all three engines compute internally in float64.

- `full_input`: every adapter receives the complete matrix. The heatmap body is fixed at 2048 × 2048 px by default; total canvas and measured numeric body bounds are both recorded. All adapters disable clustering and data reduction. Package rasterization/coverage differs at subpixel resolution; this is a package workflow comparison, **not pixel-identical resampling**. Larger matrices can therefore produce different images even from identical values. Small cell-centre controls check orientation/color with maximum channel tolerance 12/255.
- `common_mean_overview`: the existing historical mean-bin protocol produces a reduced matrix with at most one value per body pixel. The loaded-to-PNG window includes the aggregation. Python and R means are numerically cross-checked at the shared float32 boundary. The records contain the original and effective shapes.
- `cell_resolution`: body width equals columns and height equals rows. At least one body pixel per cell; canvas bounds are checked first. Never pool it with fixed-resolution results.

Labels, annotations and legend layouts belong to the libraries. Exact canvas/body dimensions are validated; decorative placement need not match. The native PNG encoder, Agg/Pillow, and R/Cairo do not expose one common compression control. Requested compression 6 applies to Pillow; native and R encoder defaults are retained and disclosed. File size and timing therefore include actual library export behavior.

ComplexHeatmap uses `use_raster=TRUE`, `raster_device='png'`, `raster_quality=dpi/72`, `raster_resize_mat=FALSE`, and `raster_by_magick=FALSE`. Its colourbar labels are 8 pt so longer near-zero midpoint values fit the common canvas without clipping the numeric body. PyComplexHeatmap uses `rasterized=True` and forced Agg PNG export. These settings are based on the installed versions and the official [ComplexHeatmap rasterization guide](https://jokergoo.github.io/ComplexHeatmap-reference/book/a-single-heatmap.html#heatmap-as-raster-image) and [PyComplexHeatmap API](https://dingwb.github.io/PyComplexHeatmap/build/html/PyComplexHeatmap.clustermap.html). They are declared configurations, not a claim of globally optimal settings for every workload.

## Timing and memory

`loaded_to_png_s` starts with the loaded numeric matrix. It includes ordering and BlockMean when enabled, colour mapping, construction, drawing, PNG encoding and file close. Imports, matrix generation and loading, and correctness checks are outside the interval. `render_png_s` starts at construction and ends at the same file close. `read_to_png_s` also includes the time to load the shared binary. The two additional fields preserve comparisons with archived runs where these distinct boundaries were reported.

In the `matrix_options` profile, all three workers start from the same values and run each enabled operation inside the interval. They order both original axes by descending means with source position breaking ties, then compute disjoint block means where selected. The `native_matrix_options` profile measures TileSig angular ordering and native raster BlockMean as package-specific options.

The separate matched raster PDF and SVG comparison uses the original 10,000 × 10,000 synthetic matrix in source order. Each fresh worker starts after loading it, computes the same 2,048 × 2,048 disjoint block means and uses its own raster-body exporter at 72 dpi. The controller saves one measured row per format and library and verifies the float32 block means and the embedded rasters.

```bash
.venv/bin/python -m benchmarks.synthetic.raster_exports validation/my_raster_exports
```

Imports, binary reading, transform, script-start-to-PNG, and parent-observed worker lifetime are separate fields. This is a fresh-process CPU experiment; it does not imply cold operating-system file caches. `render_only` is explicitly unsupported until every backend has a validated common PNG-free boundary. A separate export-only value is unavailable; the report never subtracts independent timing medians.

The controller samples the sum of RSS for the process tree. Shared pages can be counted multiple times; missed transient peaks are possible. Lifetime maxima include imports and post-render audits. Measured-phase maxima include the declared read/render phases only. Both are reported separately, with the 20 ms interval. Observed thread counts and Python threadpool details are recorded, without claiming that two requested threads means two total process threads. RAM is not VRAM; GPU memory/utilization are unavailable because this is CPU-only. The controller is outside the summed tree; monitoring overhead is not subtracted or claimed to be zero.

`clustering_only` is separately bounded to at most 1,000 items on the configured axis, using complete linkage / Euclidean distance; Python adapters use their library clustering path and R uses hclust/dist. It does not run automatically in rendering/scaling tests.

## Status, recovery and interpretation

Every planned run remains visible. Statuses include success, timeout, memory_limit, oom_confirmed, unsupported, missing_dependency, missing_input, preflight_rejected, validation_failed, error and interrupted; unattempted runs appear as not_attempted in reports. A killed process is not called OOM without evidence. Failed runs have no fabricated zero time.

Rerun the same command/output to resume: matching successful output hashes are reused. The configuration, exact adapter and package source hashes, environment, seed/input identity and output hash must agree. A changed identity or changed successful output requires a fresh directory. `--retry-failed` explicitly retries unsuccessful rows; this operational switch does not change scientific identity. Interrupted runs never become successful implicitly.

Output files:

```text
benchmark_runs.csv          # one row per planned library/seed/repeat/task
benchmark_summary.csv       # planned, attempted, successful and status counts
benchmark_speedups.csv      # exact matched-input ratios, separate ratio-of-medians
benchmark_failures.csv
benchmark_config.json
benchmark_environment.json
benchmark_manifest.json
checkpoint.json
report.json, table.html
figures/                   # PNG + SVG + PDF; private grayscale QA excluded from site
logs/<run_id>/             # configuration, process log, worker JSON, PNG
```

Summaries use successful-run medians, IQR, minimum and maximum, alongside success/planned denominators and independent-seed counts. Speedup = reference time / TileSig time. The median of paired ratios and ratio of paired medians are separately named. Pairing requires matching case/input/seed/repeat. A 95% percentile bootstrap resamples dataset-seed clusters and retains technical repeats (2,000 draws; seed 7301); fewer than three independent seeds yields no interval. Smoke results support no scientific inference.

The plots include separate time/RSS dot plots, time/RSS/file-size scaling curves, aligned time/memory panels, a multivariable time–memory plot with input size encoded linearly by point area, paired ratios, and completion rates. All axes use linear scales. Curves never smooth unmeasured sizes or fill failures with tiny positive values. Transposed shapes with equal element counts are shown as points rather than an invented continuous sequence. Source CSVs accompany the figures.

## Implementation and validation limits

Main three-library PNG tasks, data generation, shared inputs, read-to-PNG, resource monitoring, strict recovery, report tables and Set1 plots are implemented. The checked smoke and supplemental probes are identified by their own output roots; no full scaling, shapes, repeatability, stress, or real-data benchmark has been run during setup.

L0/L1 and L3 annotation tasks are implemented. L2 all-label rendering is bounded to ≤100 items per axis; larger L2 tasks are explicitly unsupported pending a validated common sparse label/tick policy. L4/L5 precomputed-dendrogram/grouped feature adapters are configured but explicitly unsupported, and are never reported as measured functionality. `render_only`, export-only, PDF/SVG rendering benchmarks, native sparse-input comparisons, CPU warm/CUDA and additional real-data inputs are not implemented in this synthetic-only CPU increment. PNG/SVG/PDF **analysis figures** are provided; the measured library output is PNG.

The full plan remains available for these extensions. Existing fetal-lung results are preserved as archived evidence and never mixed with new synthetic measurements.
