# TileSig within-block ordering benchmark

The benchmark times a frozen, pre-change TileSig snapshot and a candidate source tree through the native renderer. `cases.json` defines the fixtures, split membership methods, export formats and comparisons. The matching validation directory contains the source hashes, exact float32 arrays, run manifests, raw process measurements and the report.

Run from the project root with the benchmark environment. Select two available logical CPU IDs on separate, equivalent physical cores. The recorded campaign used CPUs 8 and 10 on its Intel Core i9-14900HX host.

```bash
.venv/bin/python benchmarks/ordering_regression/run.py preflight \
  --cpu-ids 8,10 \
  --output /tmp/tilesig-order-preflight \
  --fixtures validation/within_order_benchmark_2026-11-30/fixtures

.venv/bin/python benchmarks/ordering_regression/run.py paired \
  --cpu-ids 8,10 \
  --output /tmp/tilesig-order-paired \
  --fixtures validation/within_order_benchmark_2026-11-30/fixtures

.venv/bin/python benchmarks/ordering_regression/report.py \
  --runs /tmp/tilesig-order-paired/runs.jsonl \
  --output /tmp/tilesig-order-paired

.venv/bin/python benchmarks/ordering_regression/plot.py \
  --summary /tmp/tilesig-order-paired/summary.csv \
  --output /tmp/tilesig-order-paired/figures
```

`--candidate` accepts a source root that directly contains `tilesig/`. The default is the local source root. The `baseline` mode measures only the frozen source, and `candidate-preflight` checks the candidate in isolation. `--cases` accepts comma-separated IDs for targeted runs. Each case and variant runs in a fresh Python subprocess. The runner checks that its actual TileSig import comes from the requested source root, and verifies source and fixture hashes around each campaign. Existing run files are retained and the runner requires a fresh output directory for a repeated campaign.

The worker loads the entire fixture into a NumPy array before timing. From loaded data to PNG includes constructing the public object, ordering, dendrogram preparation where enabled, layout, drawing, and PNG encoding and close. The worker records this interval in `total_s` for the file type in `format`. The SVG and PDF cases measure their own first exports, and `plot.py` charts only the PNG workloads. The layout substage excludes nested preparation. Reuse measures the same already-prepared `Heatmap` instance on a second export. In the prepared-view case, reuse creates and saves a new public view of the same `prepare_heatmap()` state. Peak RSS is the whole-process high-water mark through the first export. The raw results also include RSS before and after loading the input and the high-water mark following reuse. Warm-ups are recorded and excluded from the summary.

`comparison_checks.csv` records exact ID-order and block-boundary equality, geometry, raster options and execution settings for each pair. Default and ablation comparisons may intentionally change both order and the canvas dimensions. The explicit scientific tree benchmark requests a single complete-linkage row tree on the 160 × 80 matrix. The heatmap body dimensions and physical DPI are kept explicit throughout.

The source bridge compares `candidate_final` from the main paired campaign with a separate snapshot of the current worktree, applying the same updated-source settings on both sides. Start it after the primary campaign so both use the same thread limit and CPU affinity. The bridge checks case-level timing and memory alongside exact layout and PNG SHA-256 equality.

```bash
.venv/bin/python benchmarks/ordering_regression/bridge.py \
  --cpu-ids 8,10 \
  --output /tmp/tilesig-order-bridge
```

Run the benchmark harness tests with `.venv/bin/python -m unittest discover -s benchmarks/ordering_regression`.
