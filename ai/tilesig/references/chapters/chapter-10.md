> Bundled User Guide text: Chapter 10, Compare distributions and build summary panels. Original: `SUMMARY_PLOTS.md`; website target: `index.html#chapter-10`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 10 Compare distributions and build summary panels

Use a distribution heatmap when each column contains a collection of observations. Use aligned summary panels when each row has several measures, such as a time, a count and an outcome mix. The examples use synthetic measurements and preserve the usual PNG, SVG and PDF exports.

## 10.1 Read distributions on a common scale

### 10.1.1 Show shape, quantiles and the mean

Pass a dictionary of named sample arrays, a DataFrame with one sample per column, or a numeric array with one sample per column. Unequal sample lengths fit naturally in a dictionary. Both functions discard non-finite observations and require at least one finite value per sample.

In this example the columns are five production lines. The vertical position gives dwell time in seconds. The colour shows Gaussian kernel density in inverse seconds. Lines B and D each mix a main dwell-time regime with a second, slower regime. A common absolute bandwidth of 0.35 seconds keeps smoothing comparable across lines. The recipe hides the row tree to keep the measurement axis clear.

With `show_quantiles=True`, full-width strokes mark the minimum, lower quartile, median, upper quartile and maximum. With `show_mean=True`, a shorter stroke marks the arithmetic mean. `quantile_gp` and `mean_gp` accept `col` and `lwd` in points. These marks use all finite observations in the sample, even when `range` limits the displayed support. Marks outside the displayed support are omitted.

**Compare dwell-time distributions**

Download the complete Python script (Guide target: `code/11_ts_density.py`)

Dwell-time density with sample quantiles and means (Guide figure: `assets/11_ts_density__statistics.png`)

Dwell-time densities clustered by KS distance, with aligned counts (Guide figure: `assets/11_ts_density__ks.png`)


### 10.1.2 Cluster samples and align an observation count

Keep the order of input columns or pass `column_order` with their IDs. The second figure requests a full tree with `cluster_columns=True`, `column_split=1` and complete linkage. Setting `clustering_distance_columns="ks"` uses the two-sample Kolmogorov–Smirnov statistic on the finite observations. It measures the largest absolute gap between their empirical cumulative distributions and is independent of the KDE bandwidth. The rows keep their descending measurement coordinates as the sample columns cluster. Pairwise distances grow quadratically with the number of samples.

Top and bottom tracks can label the samples. Use a vertical `HeatmapList` when the same sample IDs also organize a separate panel. The observation-count track in the example follows the clustered column order.

### 10.1.3 Choose histogram counts, proportions or densities

`frequencyHeatmap` places observations in bins. Use identical edges to compare samples. In this example, Batch C has three times as many observations per bin as Batch A. Their count panels differ in intensity, and their per-bin shares match. Each colourbar gives the unit for its own figure. The example displays the ordered bins and sample columns with both dendrograms hidden.

- `stat="count"` counts observations per bin.
- `stat="proportion"` divides each count by the observations inside the displayed bins for that sample.
- `stat="density"` divides each proportion by its bin width. For a sample with observations inside the displayed bins, the sum of density times width is one.

Observations outside the edges contribute to none of the bins. The endpoint rules include the overall minimum and maximum edges. Set `right=False` to put a value on an interior edge into the bin to its right or `right=True` to put it into the bin to its left. Bins occupy equal physical row heights. When using unequal widths, label the intervals and read their widths from the edge values.

**Compare histogram counts and shares**

Download the complete Python script (Guide target: `code/11_ts_frequency.py`)

Number of cycles per duration bin (Guide figure: `assets/11_ts_frequency__counts.png`)

Share of cycles per duration bin (Guide figure: `assets/11_ts_frequency__shares.png`)


### 10.1.4 Set the support, units and colours

| Control | What it sets |
|---|---|
| `data`, `bins`, `range` | Sample columns, number of KDE grid points or equal-width histogram bins, and the lower and upper limits. The pooled data range is used when `range` is omitted. |
| `density_param` | `n` overrides the number of KDE grid points. `bw` supplies an absolute bandwidth in measurement units. Alternatively use SciPy's `bw_method`. `adjust` multiplies the bandwidth. The supported `kernel` is `"gaussian"`. |
| `show_quantiles`, `quantile_gp`, `show_mean`, `mean_gp` | Independently enable and style the sample-summary strokes on density heatmaps. Both switches default to `False`. A sequence of quantile styles applies in minimum-to-maximum order. |
| `breaks`, `stat`, `right` | Histogram edges, an integer bin count or a NumPy binning rule. Explicit edges set the bins directly. With `right=None`, supplied `breaks` use right-closed bins and default generated bins are left-closed. |
| `use_3d` | Histogram-only flag for the projected cell display described in Chapter 11 (Guide target: `index.html#chapter-11`). The chosen histogram statistic still determines each value. |
| `name`, `title`, `ylab` | Legend name, top title and measurement-axis title. |
| `col`, `color_space` | Palette name, colour mapping or colour sequence. `color_space` controls interpolation when a sequence defines the palette. Use explicit colour limits when comparing panels with the same statistic. |
| `max_distribution_cells`, `**kwargs` | Bound the prepared matrix size and pass native `Heatmap` options for layout, labels, annotations and clustering. |

Both functions return a native heatmap. Inspect the prepared matrix via `plot.df` and its descending numeric support via `plot.distribution_support`. Density objects also expose `distribution_quantiles` and `distribution_means` keyed by sample ID. Frequency objects expose ascending `distribution_edges` and `distribution_stat`. The examples use sparse measurement labels from the support or the actual bin intervals. Keep rows in their numeric order for a readable measurement axis.

### 10.1.5 Compare threshold exceedance rates

Each column represents a synthetic batch of response times. For a threshold `t` in milliseconds, each cell reports `100 × count(x > t) / n`. The comparison is strict, so an observation exactly at `t` does not count as an exceedance. The label above each column gives `n`, the number of finite observations used at every threshold in that batch. Batch B contains one missing measurement, which is excluded from the calculation.

The thresholds increase from top to bottom, so the share can only stay the same or fall down a column. The colour and the cell label show the observed rate on a common 0–100% scale. Read across a row to compare batches at the same threshold.

**Find which batches exceed a response-time threshold**

Download the complete Python script (Guide target: `code/11_ts_exceedance.py`)

Percentage above each threshold, with the valid sample count above each batch (Guide figure: `assets/11_ts_exceedance__response_times.png`)


## 10.2 Build a multi-metric summary by shared identity

### 10.2.1 Keep time, volume and proportions legible

Six service queues have two timing summaries in minutes, a total number of requests and three mutually exclusive outcomes. Put median and 90th-percentile time in a heatmap. Use a zero-based bar for total volume and a 100% stacked bar for the outcome shares. Outcome share uses each queue's request count as its denominator. The volume panel lets the reader judge how many requests each share represents.

**Summarise six service queues**

Download the complete Python script (Guide target: `code/11_ts_summary.py`)

Service-time heatmap, request volumes and outcome shares by queue (Guide figure: `assets/11_ts_summary__service_queues.png`)


### 10.2.2 Align rows, groups and legend keys

Build `HeatmapList(timing, volume, mix, main_heatmap=0)` with independent `rowAnnotation` components. The timing heatmap supplies the queue order and the Direct/Partner split. Keep queue IDs on every Series and DataFrame so the annotation panels follow the split even when their source order differs. Use `annotation_width` for track thickness in millimetres, `ylim` for the scale and `axis_param` for ticks and labels. `show_legend=True` adds the stacked outcome key. For manually authored keys, use `Legend` and `annotation_legend_list`.

## 10.3 Two more views for common summary questions

### 10.3.1 Show paired changes alongside observed levels

The same routes have timings before and after a scheduling change. Align by route and time of day, show both sets of measured durations on the same scale, and compute `after - before` for a third panel with its own diverging scale centred at zero. A negative change means a shorter duration. The figure describes the paired differences in the synthetic data.

**Compare before and after by route**

Download the complete Python script (Guide target: `code/11_ts_paired.py`)

Paired routes with common duration scales and signed change (Guide figure: `assets/11_ts_paired__route_change.png`)


### 10.3.2 Show the denominator behind a rate

Use `DotHeatmap(rate, completed)` to encode pass rate by colour and completed tests by circle area. Fix both scales across the figure. A bench that completed 28 seal tests and passed all of them has the same rate as one with 20 successful load tests, with a larger circle. A blank cell means no completed tests. A pale outlined dot with positive area can represent an observed zero pass rate.

**Show rate and number of completed tests**

Download the complete Python script (Guide target: `code/11_ts_coverage.py`)

Dot heatmap encoding pass rate by colour and number of tests by area (Guide figure: `assets/11_ts_coverage__pass_rate.png`)


### 10.3.3 Further plot ideas

- **Effect and precision panel.** Pair a signed effect matrix with aligned interval marks and sample sizes. Label whether each interval represents confidence, credible probability or another quantity. This helps readers distinguish large estimates from precise estimates.
- **Coverage timeline.** Colour cells by recorded, missing or invalid status across instruments and time. Align summaries of observed coverage and longest missing run to reveal clustered outages.

## 10.4 Show categories on a dot heatmap

### 10.4.1 Map columns from a long table

Each record describes one inspection station and checkpoint. Use `DotHeatmap.from_table` with `row`, `column`, `color`, `size` and `category` to identify the source columns. Pass `markers` as a mapping from protocol to shape. Supported shapes are `circle`, `square`, `diamond`, `triangle` and `triangle_down`.

A missing station–checkpoint pair leaves an empty cell, as does a size of zero. Summarise repeated measurements to one record per pair before plotting. Axis IDs follow their first appearance unless you provide an order. With clustering or standardisation enabled, the nearest observed median is used as the colour value for absent pairs during matrix preparation.

### 10.4.2 Read colour, area and shape separately

The colour shows the signed median deviation in micrometres. Marker area shows the number of inspected parts. Equal counts give equal geometric areas across shapes. The separate **Protocol** legend maps square to inline inspection, triangle to manual inspection and circle to recheck. Station C at Seal shows a measured zero deviation with a pale square. Station A at Trim has no record, so the cell is empty.

**Compare inspection results and protocols**

Download the complete Python script (Guide target: `code/11_ts_inspection.py`)

Inspection deviation, part counts and protocols with separate colour, area and shape legends (Guide figure: `assets/11_ts_inspection__protocols.png`)
