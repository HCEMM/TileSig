> Bundled User Guide text: Chapter 12, Map signals along chromosomes. Original: `GENOME.md`; website target: `index.html#chapter-12`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 12 Map signals along chromosomes

Build a shared coordinate axis first. Each row or column of a genome heatmap represents one window, and measurements, region states and annotations can all use the same window IDs. These examples use fictional chromosomes and synthetic interval signals.

## 12.1 Define the coordinate axis

### 12.1.1 Tile a named assembly

Pass explicit chromosome lengths to `bin_genome`. A mapping uses chromosome names as keys. A two-column DataFrame uses name and length in that order. `bin_size` fixes the nominal window width in bases. With `bin_size=None`, `bins` is a target used to estimate a common width from the total chromosome length. Each chromosome is tiled independently, so the total number of windows can differ from the target.

`chrom_order` supplies the display order, while the default follows the input order. Both retain ascending positions within a chromosome. The last window stops at the chromosome end. For example, a 450 bp chromosome tiled at 100 bp ends with a 50 bp window. The `assembly` label identifies the coordinate system used for the input tables.

### 12.1.2 Convert coordinates explicitly

Use `convert_intervals(frame, coordinates=..., output_coordinates=...)` to convert a table while retaining its row order and value columns. The default interval convention is zero-based and half-open, `[start, end)`. A one-based closed interval `101–150` maps to the half-open interval `[100, 150)`. A one-based interval with equal start and end denotes a single base. Closed output requires a positive width.

Use the `coordinates` and `window_coordinates` arguments to declare the input conventions separately when aggregating. Outputs use canonical zero-based half-open coordinates. A generated window ID such as `chrR:100-150` includes the chromosome and both boundaries. The result retains the input window order.

Tables use `chrom`, `start`, `end` and optionally `strand`. A table with just `start` and `end` belongs to one unnamed range lane. Use consistent chromosome names and assembly labels across inputs. Coordinate conversion changes the representation within an assembly. Reconcile positions across assemblies before the aggregation.

## 12.2 Measure signal and coverage separately

### 12.2.1 Choose a numeric overlap summary

Pass an explicit `window` table to `normalize_genomic_signals_to_bins`. Use `value_column` with one or more numeric column names or pass a vector or matrix as `value` in source-record order. The result has one row per window. Boundary-only contact contributes zero overlapping bases.

| Method | What each window reports |
|---|---|
| `"absolute"` | Mean of the overlapping record values. Every record has equal weight. |
| `"weighted"` | Mean weighted by the number of bases each record shares with the window. Each record contributes its own overlap width, including when records overlap one another. |
| `"w0"` | Blend the weighted mean over the union-covered part of the window with `empty_value` over the uncovered part. Set `empty_value=0` explicitly to model zero background. |
| Callable | Receives `values` (matched records by value column), `widths` (their overlap lengths) and `bin_width` (the actual window width). Return a value per column. The example displays the maximum of the intersecting records. |

In the first 100 bp window, signal 2 contributes 60 bp and signal 8 contributes 40 bp. The record mean is 5, the overlap-weighted mean is 4.4 and the zero-background mean is 3.52 because the union of those records covers 80 bp.

**Measure signal and covered bases**

Download the complete Python script (Guide target: `code/13_ts_aggregation.py`)

Record mean, weighted mean, zero background, maximum and union coverage (Guide figure: `assets/13_ts_aggregation__window_summaries.png`)


### 12.2.2 Keep missing windows distinct from zero

Use `method="coverage"` with the interval coordinates. Its `coverage` column reports union-covered bases divided by actual window width, on a 0–1 scale. Overlapping intervals count once toward coverage. A window without overlaps has coverage zero. Multiply by 100 to report a percentage.

The numeric default `empty_value=np.nan` distinguishes the missing signal from a measured zero in the aggregated table. With `"w0"` and the default NaN background, a partially covered window also yields NaN. The example chooses zero background to demonstrate the effect of that assumption. Its measured zero at `chrR:100-200` has 40% coverage, while `chrR:300-400` has zero coverage and no observed signal.

To keep every genomic position visible in the figures, the examples retain the original summary and its missing mask. They create a display matrix with finite placeholders and draw grey cells over those positions by window ID. This retains the full coordinate axis even for a completely unmeasured window.

### 12.2.3 Discrete states and overlap flags

A single categorical value column returns the state whose records have the greatest total overlap width per window. Ties use the lexical ordering of the labels. When a callable is supplied, its returned state takes precedence. Use `empty_value` to choose the uncalled state, or keep the default NaN and label it explicitly for display.

With no values and the default method, the result is a Boolean overlap flag. Use this to indicate whether any record intersects a window. Use the coverage method when the fraction of bases matters.

## 12.3 Align tracks on the same genome

### 12.3.1 Stack measurements, segment states and annotations

The multi-track example tiles three toy chromosomes and aggregates four numeric sample signals from one interval table. It aggregates segment states from a second table. Both use exactly the same windows, so `HeatmapList(direction="vertical")` can align them by column ID. The numeric signal and categorical states each have their own legend.

The top panel supplies the explicit chromosome split and coordinate order. Keep clustering off on the genomic axis to preserve neighbourhoods. The bar track shows the fraction of each window covered by the numeric signal intervals. The point track shows the absolute difference between two reference replicates in the same window.

**Put four samples and their tracks on one coordinate axis**

Download the complete Python script (Guide target: `code/13_ts_atlas.py`)

Numeric signal, segment state, coverage, replicate gap and landmarks along three chromosomes (Guide figure: `assets/13_ts_atlas__multitrack.png`)


### 12.3.2 Match landmarks and choose an orientation

Find the window with the correct chromosome and `start <= position < end` for each zero-based landmark. Pass the matched window IDs to `anno_mark`. In the shared annotation component, retain one entry per window ID and leave unmarked entries empty. A landmark exactly at a bin's end belongs to the next bin when one exists.

For a left-to-right genome axis, transpose the aggregated matrices and split columns by chromosome. Stack panels vertically. For a top-to-bottom genome axis, keep windows on rows and split rows by chromosome. The coverage-aware example below aligns horizontal panels in this orientation.

### 12.3.3 Align accessibility and CpG methylation

Two synthetic profiles share a coordinate axis across chrR and chrS. The accessibility panel uses the overlap-weighted mean of interval signals in arbitrary units. The methylation panel starts with synthetic per-site beta values on a 0–1 scale. It represents each CpG coordinate as a one-base half-open interval, so each retained site belongs to exactly one window. [GenomeStudio methylation guide](https://www.illumina.com/content/dam/illumina-support/documents/documentation/software_documentation/genomestudio/genomestudio-2011-1/genomestudio-methylation-v1-8-user-guide-11319130-b.pdf)

The two window means give equal weight to each CpG with a finite beta value in both profiles. The change is `100 × (follow-up mean β − reference mean β)` in percentage points on the beta scale, computed before rounding the display values. The rightmost column counts the shared valid sites used for both means. At `chrR:300-400` each profile has measurements at different sites and the matched count is zero, so the methylation and change cells are grey and labelled `NA`. At `chrS:100-200` five matched sites give a measured mean of zero in both profiles.

Accessibility and methylation each use a scale in their own units. The figure compares descriptive summaries across matched sites in two synthetic profiles.

**Compare accessibility and methylation on the same windows**

Download the complete Python script (Guide target: `code/13_ts_methylation.py`)

Accessibility, paired mean beta, change in percentage points and matched CpG counts (Guide figure: `assets/13_ts_methylation__paired_cpgs.png`)


## 12.4 Zoom and compare

### 12.4.1 See strand-specific signal in one locus

The input records and windows start in a one-based closed convention. The recipe uses `convert_intervals` on the input records, and declares the still-closed windows with `window_coordinates`. The plus and minus columns use `strand_policy="separate"` with explicitly stranded windows. Each of `+`, `-` and `*` is its own lane. The pooled column uses `"ignore"` and includes records from all strands.

The single-base plus-strand interval at one-based position 101 falls in `chrR:100-150`. The row labels show the canonical zero-based windows. Grey `NA` cells indicate that no record contributed to the strand and window.

**Zoom into a stranded locus**

Download the complete Python script (Guide target: `code/13_ts_strands.py`)

Plus strand, minus strand and pooled values in six coordinate windows (Guide figure: `assets/13_ts_strands__locus.png`)


### 12.4.2 Require coverage before showing a difference

Compare the baseline and follow-up signal in each window and display their observed coverage side by side. This example displays the signed difference only where both tracks cover at least 60% of the window. The threshold is an explicit rule chosen for the example. A grey difference cell signals that either track falls below that rule. A numeric zero signals an eligible window with equal observed means.

The two means summarize their own observed bases. To compare exactly the same positions, first intersect the covered footprints of the tracks, then aggregate both signals over the shared bases.

**Apply a 60% coverage rule before comparing signals**

Download the complete Python script (Guide target: `code/13_ts_contrast.py`)

Observed signal and coverage alongside differences passing the coverage rule (Guide figure: `assets/13_ts_contrast__coverage_filter.png`)


## 12.5 Input and output checklist

| Helper | Inputs and controls | Result |
|---|---|---|
| `bin_genome` | `chrom_sizes`, target `bins` or explicit `bin_size`, plus `chrom_order`, output `coordinates` and `assembly`. | Window table with chromosome, start and end. Terminal windows can be shorter. |
| `convert_intervals` | `frame`, input `coordinates`, `output_coordinates`, `strand_policy`, `chrom_order` and `assembly`. | A copy with validated coordinates. `attrs` records the convention, strand policy, assembly and chromosome order. |
| `normalize_genomic_signals_to_bins` | Signal intervals `gr`, explicit `window`, either `value` or `value_column` for signal summaries, `method`, `empty_value`, both coordinate conventions, `strand_policy` and `assembly`. | A DataFrame in window order with canonical coordinate IDs and window metadata. Separate-strand IDs include a strand suffix. |

Choose window widths based on the resolution the question needs. The overlap helper scans candidate signal records within each chromosome for each window. Methods that use union width also sort the clipped overlaps within each window. Use the same explicit windows across tracks and preserve the measured units when choosing their colour scales.
