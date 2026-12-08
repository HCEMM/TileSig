> Bundled User Guide text: Chapter 13, Build complete analytical figures. Original: `APPLICATIONS.md`; website target: `index.html#chapter-13`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 13 Build complete analytical figures

These worked examples combine heatmaps, annotations and legends around a specific question. Each starts from self-contained synthetic data and exports PNG, SVG and PDF. The row and column identities carry through from preparation to the finished figure.

## 13.1 Read expression timing in context

### 13.1.1 Pair relative patterns with observed levels

The same 15 fictional features appear in all panels. The main panel shows a z-score calculated across the nine samples separately for each feature. The adjacent abundance panel uses the arithmetic mean of the original values in arbitrary units. A feature can have a strong relative peak alongside a low overall abundance. The relative colour scale is fixed at −2 to +2.

**Read relative and absolute expression on shared rows**

Download the complete Python script (Guide target: `code/14_ts_expression.py`)

Row z-scores, abundance, feature class and length for fifteen synthetic features (Guide figure: `assets/14_ts_expression__programmes.png`)


### 13.1.2 Align feature categories and lengths

The main heatmap fixes the feature order and the Early peak, Late peak and Broad slices. A categorical heatmap adds the supplied feature class. The aligned point track shows feature length in kilobases. Use the feature IDs as the index of every matrix and annotation Series. The top colour strip follows sample phases A, B and C.

## 13.2 Follow incidents over time

### 13.2.1 Keep the time axis chronological

Each cell gives the number of simulated incidents in one zone during one week. Keep the 24 weeks in their original order and print every third label. The vertical rule marks a scheduled change between weeks 12 and 13. Its position uses the fraction of equally spaced columns preceding the boundary. The synthetic activity moves between zones at different times.

**Follow weekly incidents chronologically**

Download the complete Python script (Guide target: `code/14_ts_timeline.py`)

Weekly incidents with a scheduled-change boundary and totals on both axes (Guide figure: `assets/14_ts_timeline__incidents.png`)


### 13.2.2 Read totals on both margins

The upper bars sum across zones within each week. The right bars sum across weeks within each zone. Both totals are computed from the cells used in the heatmap. Use the independent axes to read each marginal total. The rule records a date on the common axis. The figure describes the simulated counts around that date.

## 13.3 Link single-cell detail to group summaries

### 13.3.1 Retain variation within known groups

Seventy-two synthetic cells have supplied group labels. The first figure shows `log(1 + count)` for each marker and cell. Keeping individual cells on columns exposes variation within each group. The slice titles give the number of cells in each group.

**Compare individual cells with group-level dots**

Download the complete Python script (Guide target: `code/14_ts_single_cell.py`)

Log counts by cell across three observed labels (Guide figure: `assets/14_ts_single_cell__cells.png`)

Mean raw counts and fractions detected for the same synthetic cells (Guide figure: `assets/14_ts_single_cell__groups.png`)


### 13.3.2 Encode mean and detection separately

`aggregate_groups` uses the raw count matrix to compute the mean of all selected cells and the fraction with count above zero. Each group has its own denominator. In the dot heatmap, colour shows the mean count and circle area shows the fraction detected. The individual view uses a log scale, and the dot view reports raw counts.

## 13.4 Align methylation with another assay

### 13.4.1 Preserve paired sample identities

Both assays use the same eight sample IDs and twelve synthetic feature-pair IDs. Explicit indexing fixes a common sample order before plotting. The methylation panel uses beta values on a 0–1 scale and the expression panel uses simulated signal in arbitrary units. The batch strip and feature context use named annotations.

**Align methylation, expression and descriptive correlations**

Download the complete Python script (Guide target: `code/14_ts_multimodal.py`)

Two synthetic assays with matched samples, feature context and row-wise Pearson correlations (Guide figure: `assets/14_ts_multimodal__assays.png`)


### 13.4.2 Add a descriptive association panel

The last panel computes Pearson's `r` across the matched samples for each row. The simulation includes inverse, positive and mixed patterns, which supply the row groups. Signed labels and a diverging scale make direction visible. The displayed values summarize the synthetic associations.

## 13.5 Read methylation profiles around an anchor

### 13.5.1 Use an explicit anchor and signed offsets

Each row represents a synthetic locus, and columns give window centres from −600 to +600 bp relative to its anchor. A thin rule goes through the zero-offset column. The three row groups show simulated dip, peak and flat profiles on a single 0–1 beta scale.

**Compare methylation profiles around an anchor**

Download the complete Python script (Guide target: `code/14_ts_profiles.py`)

Three synthetic methylation profile shapes with supporting CpG counts (Guide figure: `assets/14_ts_profiles__anchored.png`)


### 13.5.2 Include the amount of supporting data

The side track sums the simulated CpG-site counts across the profile windows for each locus. The example gives low-count windows greater variation when simulating the beta values. Total support provides row context, while the colours give the profile values at individual offsets.

## 13.6 Compare paired trials and their distributions

### 13.6.1 Keep changes paired by trial

Six methods have duration measurements under baseline and revised settings for the same sixteen trials. Subtract baseline from revised within each matched trial. Negative values indicate a shorter duration. The heatmap shows where changes are consistent and where they vary across trials.

**Pair duration changes with adjacent boxplots**

Download the complete Python script (Guide target: `code/14_ts_boxplots.py`)

Within-trial duration changes with both original duration distributions (Guide figure: `assets/14_ts_boxplots__paired_trials.png`)


### 13.6.2 Put two boxplots beside each row

Two `anno_boxplot` tracks show the original duration distributions on the same 20–75 ms scale. Each uses the method IDs as its row index. The boxes mark quartiles and medians. The whiskers use the native Tukey convention, and points beyond them are shown as outliers. The heatmap retains the pairing that the two marginal summaries leave implicit.

## 13.7 Three additional applications

### 13.7.1 Draw a signed correlation triangle

Twelve synthetic sensors are organised into Motion, Temperature and Load. Compute Pearson's `r` from the same 60 observations. The triangle shows each distinct pair once and omits self-correlations. Keep the same sensor order and split boundaries on both axes. Colour gives the sign and value of `r`, and dot area gives its absolute magnitude. The larger dots also carry a plus or minus sign when `|r| ≥ 0.45`.

**Show unique sensor pairs in a correlation triangle**

Download the complete Python script (Guide target: `code/14_ts_correlations.py`)

Signed correlations and absolute magnitudes for twelve sensors (Guide figure: `assets/14_ts_correlations__triangle.png`)


### 13.7.2 Read classification errors with their denominators

Rows are actual classes and columns are predicted classes. Each cell prints the count and the percentage of its actual-class row. The outlined diagonal contains correct classifications. The right bars show class recall, which is the diagonal count divided by the corresponding row total. The Cases column gives the denominator, so a similar percentage from a smaller class is visible in context.

**Make error counts and denominators visible**

Download the complete Python script (Guide target: `code/14_ts_confusion.py`)

Confusion matrix with exact counts, row shares, recall and sample sizes (Guide figure: `assets/14_ts_confusion__errors.png`)


### 13.7.3 Align overlapping events with a measured signal

An OncoPrint shows retries, timeouts and fallbacks across two simulated rollout stages. Each event has a fixed slot within its cell, so all three remain visible when they occur in the same run. The top bars count the event types across services. The separate median-latency panel provides the supplied synthetic stage summaries for those same services.

**Trace overlapping service events alongside latency**

Download the complete Python script (Guide target: `code/14_ts_events.py`)

Rollout OncoPrint with fixed event slots and an aligned latency panel (Guide figure: `assets/14_ts_events__rollout.png`)
