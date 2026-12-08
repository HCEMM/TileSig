> Bundled User Guide text: Chapter 15, Signal-profile heatmaps. Original: `SIGNAL_HEATMAP.md`; website target: `index.html#chapter-15`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 15 Signal-profile heatmaps

Open illustrated Chapter 15 (Guide target: `index.html#chapter-15`).

Use `prepare_signal_heatmap` to align matrices and compute group mean curves. Pass the resulting `SignalHeatmapData` to `SignalHeatmap` for display.

All examples use simulated regions and signals in arbitrary units. The positions are relative bin centres in kilobases (kb). The upper curves show the arithmetic mean across regions at each bin, within each displayed group.

## Choose a recipe

| Example | What changes | Complete code |
|---|---|---|
| 15.1. One signal and a pooled mean profile | Start with one simulated signal and no supplied groups. | 16_signal_single.py (Guide target: `code/16_signal_single.py`) |
| 15.2. Known groups across three aligned signals | Keep supplied groups, region order and scales common across panels. | 16_signal_groups.py (Guide target: `code/16_signal_groups.py`) |
| 15.3. Wide parent matrix and an exact centre crop | Change the viewed region by selecting actual columns, with no re-binning. | 16_signal_windows.py (Guide target: `code/16_signal_windows.py`) |
| 15.4. K-means groups from region-level signal means | Generate groups without passing the labels used in the simulation. | 16_signal_kmeans.py (Guide target: `code/16_signal_kmeans.py`) |
| 15.5. Separate and shared scales from one preparation | Reuse one prepared result and change the comparison made by display scales. | 16_signal_scales.py (Guide target: `code/16_signal_scales.py`) |
| 15.6. Trace where a paired signal moves | Show the original measurements and their signed difference. | 16_signal_paired_change.py (Guide target: `code/16_signal_paired_change.py`) |
| 15.7. Orient opposing signals to the same direction | Reverse the bins of the rows recorded in the opposite direction. | 16_signal_direction.py (Guide target: `code/16_signal_direction.py`) |
| 15.8. Reveal the main pulse and its echo by sorting the rows | Build an explicit order from the strongest bin of each region. | 16_signal_peak_order.py (Guide target: `code/16_signal_peak_order.py`) |

## Run a complete example

Install TileSig from a supplied wheel or source (Guide target: `index.html#intro-1-6`). The gallery ZIP can be viewed without Python.

From the extracted gallery directory:

```bash
python code/16_signal_single.py output/signal-single
```

Replace the filename with any other recipe and pass your output directory. Each script uses `import tilesig as ts`, generates its own data and exports PNG, SVG and PDF.

## Read the controls

- **One or several signals:** pass a name-to-matrix mapping. Every matrix has regions in rows and position bins in columns. Named rows align by region ID; the bin columns must already be in the same order.
- **How much of a region to show:** provide equally spaced `positions` and the matching matrix columns. The window recipe selects the actual central columns of a wider parent matrix. Relabelling the x axis alone does not crop or re-bin the signal.
- **Known groups:** use `row_groups` and, when needed, `group_order`. `order_by` selects which signal means determine intensity sorting within each group. All panels share the resulting region order.
- **Generated groups:** `cluster="kmeans"` uses region-by-signal arithmetic bin means, with an explicit cluster count and random seed. It does not cluster full profile shape. `standardize=True` affects only these summary columns; the displayed signal and mean curves stay in the original arbitrary units.
- **Comparable intensities:** `shared_color_scale` and `shared_profile_scale` are independent controls. With separate scales, similar color intensity or curve height across panels need not mean the same numerical value. Read the colorbars and profile axes.
- **Repeated styling:** prepare once, then pass the same `SignalHeatmapData` to several `SignalHeatmap` views. Palette and scale changes reuse the grouping, order and profile data.

## 15.1 One signal and a pooled mean profile

### 15.1.1 Read the figure

A single signal contains 240 artificial regions. The rows are sorted by their arithmetic mean intensity and the upper curve summarizes all regions together. No pattern labels are supplied to the API.

1 panel; 240 regions; 101 bins at 100 bp spacing; −5 to +5 kb; order_by="Pooled signal"; color 0–4 and profile 0–3.5 arbitrary units.

The upper curve is one arithmetic mean, not an individual region or a confidence interval. A pooled profile can conceal differences among the generated region patterns.

One simulated signal: 240 rows, a fixed ±5 kb window and one pooled mean curve. (Guide figure: `assets/16_signal_single__single.png`)

One simulated signal: 240 rows, a fixed ±5 kb window and one pooled mean curve. · PNG (Guide target: `assets/16_signal_single__single.png`) · SVG (Guide target: `assets/16_signal_single__single.svg`) · PDF (Guide target: `assets/16_signal_single__single.pdf`)

### 15.1.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_single.py`).

## 15.2 Known groups across three aligned signals

### 15.2.1 Read the figure

Three simulated signals share the same 240 region IDs. The synthetic Narrow, Broad and Paired labels define three blocks of 80 regions. Group curves and group titles use the same colors in all panels, with common color and profile ranges.

3 panels; 3 supplied groups × 80 regions; 101 bins; −5 to +5 kb; within-group mean-intensity sorting; shared color 0–4 and profiles 0–3.5 arbitrary units.

The labels describe patterns used to generate the data; they are not discovered biological classes. Shared scales permit numerical intensity comparison across these artificial panels.

Three aligned signals and three supplied synthetic pattern groups, with common numerical scales. (Guide figure: `assets/16_signal_groups__shared.png`)

Three aligned signals and three supplied synthetic pattern groups, with common numerical scales. · PNG (Guide target: `assets/16_signal_groups__shared.png`) · SVG (Guide target: `assets/16_signal_groups__shared.svg`) · PDF (Guide target: `assets/16_signal_groups__shared.pdf`)

### 15.2.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_groups.py`).

## 15.3 Wide parent matrix and an exact centre crop

### 15.3.1 Read the figure

The wide view covers ±15 kb and includes simulated flanking signal. The narrow view selects exactly the existing columns between −3 and +3 kb. Both signals retain the wide-view region order, group assignments, 100 bp spacing and fixed display ranges.

2 panels; 240 regions; wide: 301 bins over ±15 kb; narrow: 61 existing bins over ±3 kb. Identical region order; color 0–4 and profiles 0–3.5 arbitrary units in both views.

The narrow data are a byte-identical central subset of the parent columns. This is an actual window crop, not a change of axis labels or bin width. Outside-window values disappear; the retained values do not change.

Wide parent view: −15 to +15 kb, 301 bins at 100 bp spacing, including synthetic flanking signal. (Guide figure: `assets/16_signal_windows__wide.png`)

Wide parent view: −15 to +15 kb, 301 bins at 100 bp spacing, including synthetic flanking signal. · PNG (Guide target: `assets/16_signal_windows__wide.png`) · SVG (Guide target: `assets/16_signal_windows__wide.svg`) · PDF (Guide target: `assets/16_signal_windows__wide.pdf`)

Exact central crop: −3 to +3 kb, 61 original bins, with the same region order and numerical limits. (Guide figure: `assets/16_signal_windows__narrow.png`)

Exact central crop: −3 to +3 kb, 61 original bins, with the same region order and numerical limits. · PNG (Guide target: `assets/16_signal_windows__narrow.png`) · SVG (Guide target: `assets/16_signal_windows__narrow.svg`) · PDF (Guide target: `assets/16_signal_windows__narrow.pdf`)

### 15.3.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_windows.py`).

## 15.4 K-means groups from region-level signal means

### 15.4.1 Read the figure

The input rows are shuffled and only the three signal matrices are passed to the preparation function. K-means partitions the region-by-signal mean-intensity table into three groups; those groups and the resulting row order are then shared by every heatmap panel.

240 shuffled regions; 3 signals; 101 bins over ±5 kb; cluster="kmeans"; n_clusters=3; standardize=True; random_state=17 (n_init=10). Shared original-unit display ranges.

Clustering uses one arithmetic bin mean per region and signal, not the full profile shape. Standardization affects only these clustering features. Displayed values remain in original arbitrary units; the generated clusters are not a validated biological taxonomy.

Three seed-controlled k-means groups, computed from signal means without supplied pattern labels. (Guide figure: `assets/16_signal_kmeans__clusters.png`)

Three seed-controlled k-means groups, computed from signal means without supplied pattern labels. · PNG (Guide target: `assets/16_signal_kmeans__clusters.png`) · SVG (Guide target: `assets/16_signal_kmeans__clusters.svg`) · PDF (Guide target: `assets/16_signal_kmeans__clusters.pdf`)

### 15.4.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_kmeans.py`).

## 15.5 Separate and shared scales from one preparation

### 15.5.1 Read the figure

Three panels are exact multiplicative copies of one generated signal, with gains 0.45, 1.00 and 2.40. One prepared object supplies both views. The first uses separate color and profile domains; the second takes their shared unions. Matrices, group profiles and row order are identical between views.

One preparation; 240 regions; 3 supplied groups; 3 panels; 101 bins over ±5 kb. Both shared_color_scale and shared_profile_scale switch from False to True. All values remain unchanged.

Separate ranges emphasize within-panel pattern and can make different amplitudes look similar. Shared ranges show the simulated gain differences. Read both colorbars and numeric profile axes; rescaling a display is not data normalization.

Separate color and profile ranges: similar within-panel patterns despite different numerical gains. (Guide figure: `assets/16_signal_scales__separate.png`)

Separate color and profile ranges: similar within-panel patterns despite different numerical gains. · PNG (Guide target: `assets/16_signal_scales__separate.png`) · SVG (Guide target: `assets/16_signal_scales__separate.svg`) · PDF (Guide target: `assets/16_signal_scales__separate.pdf`)

Shared ranges: the same prepared values expose the 0.45×, 1.00× and 2.40× gains on common axes. (Guide figure: `assets/16_signal_scales__shared.png`)

Shared ranges: the same prepared values expose the 0.45×, 1.00× and 2.40× gains on common axes. · PNG (Guide target: `assets/16_signal_scales__shared.png`) · SVG (Guide target: `assets/16_signal_scales__shared.svg`) · PDF (Guide target: `assets/16_signal_scales__shared.pdf`)

### 15.5.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_scales.py`).

## 15.6 Trace where a paired signal moves

### 15.6.1 Read the figure

A simulated pulse moves towards earlier positions in one group and later positions in the other. The script matches the follow-up to baseline by region and bin before subtracting. The three panels retain the same row order.

120 regions in two groups of 60, with 81 bins at 100 bp spacing over ±4 kb. The baseline and follow-up use 0–2 arbitrary units. The change panel uses a symmetric −2 to +2 scale centred at zero.

In the change panel, teal marks gains and rust marks losses. A pulse can lose signal at its old position and gain signal at its new position with the same underlying amplitude. Each curve averages the regions in its group at each bin.

Baseline, follow-up and within-region change. The opposite shifts produce a pair of gain and loss bands. (Guide figure: `assets/16_signal_paired_change__paired.png`)

Baseline, follow-up and within-region change. The opposite shifts produce a pair of gain and loss bands. · PNG (Guide target: `assets/16_signal_paired_change__paired.png`) · SVG (Guide target: `assets/16_signal_paired_change__paired.svg`) · PDF (Guide target: `assets/16_signal_paired_change__paired.pdf`)

### 15.6.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_paired_change.py`).

## 15.7 Orient opposing signals to the same direction

### 15.7.1 Read the figure

The forward and reverse groups were recorded on the same symmetric position grid. Reverse the bin values for the reverse rows before preparation so positive offsets in the second panel follow the direction of travel for both groups.

132 regions in two groups of 66, with 81 bins at 100 bp spacing over ±4 kb. Both panels use 0–1.8 arbitrary units for colours and profiles. The vertical rule marks the zero bin.

The pulse peaks appear on opposite sides of zero as recorded. Once oriented, both groups peak on the positive side. Simple row reversal gives this mapping because the bin grid is symmetric around zero.

The same regions before and after orientation. The two group profiles peak on the same side after alignment. (Guide figure: `assets/16_signal_direction__oriented.png`)

The same regions before and after orientation. The two group profiles peak on the same side after alignment. · PNG (Guide target: `assets/16_signal_direction__oriented.png`) · SVG (Guide target: `assets/16_signal_direction__oriented.svg`) · PDF (Guide target: `assets/16_signal_direction__oriented.pdf`)

### 15.7.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_direction.py`).

## 15.8 Reveal the main pulse and its echo by sorting the rows

### 15.8.1 Read the figure

The profiles contain a primary pulse and a weaker echo at a later offset. Compute the bin of the maximum observed value in each row and pass the region IDs in ascending peak order to row_order. Ties between regions at the same bin keep their original order.

144 regions and 129 bins at 50 bp spacing over ±3.2 kb. One pooled profile, a fixed heatmap range of 0–1.85 and a fixed curve range of 0–0.40 arbitrary units.

The diagonal describes peak positions across regions. The pooled mean curve stays identical after sorting. The maximum-bin rule uses the single dominant pulse in each synthetic row.

Input order: primary pulses occur at many positions and the pooled curve averages them. (Guide figure: `assets/16_signal_peak_order__input.png`)

Input order: primary pulses occur at many positions and the pooled curve averages them. · PNG (Guide target: `assets/16_signal_peak_order__input.png`) · SVG (Guide target: `assets/16_signal_peak_order__input.svg`) · PDF (Guide target: `assets/16_signal_peak_order__input.pdf`)

Peak order: the main pulse and its weaker echo form two parallel bands. (Guide figure: `assets/16_signal_peak_order__sorted.png`)

Peak order: the main pulse and its weaker echo form two parallel bands. · PNG (Guide target: `assets/16_signal_peak_order__sorted.png`) · SVG (Guide target: `assets/16_signal_peak_order__sorted.svg`) · PDF (Guide target: `assets/16_signal_peak_order__sorted.pdf`)

### 15.8.2 Run the example

Download the complete Python script (Guide target: `code/16_signal_peak_order.py`).

## Scope and verification

See example metadata (Guide target: `signal_heatmap_manifest.json`), checks (Guide target: `signal_heatmap_verification.json`), and the exact library source checkpoint (Guide target: `signal_heatmap_source.json`).
