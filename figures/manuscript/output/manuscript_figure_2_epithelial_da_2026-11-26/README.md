# Figure 2C · Fetal lung epithelial chromatin accessibility

The panel uses 15 original epithelial subtypes from the He et al. human fetal lung scATAC-seq atlas, E-MTAB-11266. Eligibility required both an individual ArchR peak BED and a ReadsInTSS-normalized bigWig. Squamous had a bigWig only. The original subtype names and file identities are recorded in [the track manifest](data/track_manifest.tsv) and [the BED inventory](data/bed_sources.tsv). [He et al., Cell (2022)](https://doi.org/10.1016/j.cell.2022.11.005)

## Differential accessibility

1. Merge overlapping intervals from the 15 subtype BED catalogs with BEDTools `merge -d -1`. Use the merged hg38 intervals as a mask. Take the exact ArchR PeakMatrix features that overlap this mask by at least one base pair into the candidate set.
2. Aggregate the archived integer PeakMatrix counts by donor and subtype. Combine each donor’s libraries within the same subtype. The archived matrix uses a per-cell, per-peak count ceiling of four and retains count values. All 27 Arrow feature axes matched, the coordinates matched the archived BED after 1-based to 0-based conversion, each Arrow cell axis matched the published annotation export, and aggregation reproduced the archived per-chromosome column sums. [ArchR PeakMatrix reference](https://www.archrproject.com/reference/addPeakMatrix.html)
3. Retain donor–subtype groups with at least two nuclei in the 15-subtype model and donors with two or more retained subtypes. Estimate TMM library factors from the full common peak catalog and preserve those offsets in the BED-screened set. Apply edgeR `filterByExpr` with the cell subtype as the grouping variable. Fit `~ donor + cell_type` and test all 14 subtype coefficients with one robust quasi-likelihood F-test per peak. The small-count adjustment uses `glmQLFit(legacy = FALSE)` in edgeR 4.0.16. Report Benjamini–Hochberg FDR over the tested candidate set. [edgeR reference manual](https://bioconductor.org/packages/release/bioc/manuals/edgeR/man/edgeR.pdf), [Teo et al., Nature Communications (2024)](https://doi.org/10.1038/s41467-024-53089-5)
4. Rank by ascending raw omnibus p-value, descending F statistic, and ascending stored feature index. Select the first 10,000 unique peaks with complete 5-kb genomic windows. Record the donor-adjusted strongest fitted subtype and the fitted maximum-minus-minimum log2 range for each peak.
5. Refit the model with a ten-nucleus threshold and 14 supported subtypes to assess robustness to the sparsely represented early progenitor subtype and the small pseudobulks. The full and sensitivity fits, designs, and rankings reside in `data/`.

The early progenitor's original annotation contains 231 nuclei, 224 from BRC2188. That donor contributed a single eligible subtype to the full model, so the full model's comparison for this subtype uses five and two nuclei from two other donors. The marked early progenitor profile is descriptive, and the full peak ranking uses the original cohort for candidate selection and testing. Interpret its FDR values within the screened peak set. The sensitivity ranking evaluates support in the same cohort.

## Results

The 15 BED catalogs contributed 1,991,088 intervals and merged to 298,638 intervals. This mask intersected 352,884 of the 745,716 fixed PeakMatrix features. All candidate features supported complete 5-kb windows.

| Model | Nuclei | Donors | Donor–subtype profiles | Tested peaks | q < 0.05 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 15 subtypes, at least 2 nuclei per profile | 29,612 | 10 | 104 | 152,432 | 148,279 |
| 14 subtypes, at least 10 nuclei per profile | 29,512 | 10 | 75 | 207,519 | 202,569 |

The displayed 10,000 peaks all met q < 0.05 in the 15-subtype model. The two top-10,000 lists shared 8,270 coordinates (82.7%). The two rankings had Spearman ρ = 0.957 across the 145,667 peaks tested by both models. Four displayed peaks had the early progenitor as their strongest fitted subtype.

## Signal profiles

Each track is queried at the midpoint of the same 10,000 exact PeakMatrix intervals. The windows extend 2,500 bp in each direction and use 50 bins of 100 bp in increasing genomic coordinate order. The export preserves the original numeric bigWig values, averaged across the bases in each bin. Rows are grouped by strongest donor-adjusted fitted subtype and ordered by omnibus rank within each group. TileSig summarizes 16 consecutive rows per block within each group. The upper curves represent means within the same peak groups and emphasize the group matching each track.

The C-panel PDF and PNG contain the same 15 aligned signal profiles. In `figure2_ABC_epithelial.pdf`, A contains the RNA-seq and GeneScore heatmaps for 9,820 genes. B shows the previously prepared ATAC signal profiles for 12 cell families at 9,542 promoter-associated regions. A and B sit side by side. C spans the width beneath them and shows the 15 epithelial subtypes across the 10,000 ranked peaks. `data/top_10000_epithelial_peaks.tsv` contains the rank, effect range, p-value, FDR, display row and anchor coordinates. The top-peak BED and the profile-window BED use hg38, 0-based half-open coordinates. The signal matrices and extraction receipts are in `data/tracks/` and `data/signal_receipts.tsv`.

`figure2C_epithelial_ATAC_absolute.pdf` is the C panel used in the combined figure. It shows the original ReadsInTSS-normalized bin averages with a shared blue-to-orange heatmap scale of 0–0.08, with white at 0.01. The shared profile axis spans 0–0.15. The centered comparison export `figure2C_epithelial_ATAC.pdf` subtracts the unweighted mean of the 15 tracks separately at every peak and bin. Both C exports use the same ordered 10,000 peak windows, 100-bp bins and 632 display blocks.

`data/panel_c_absolute_render.json` records elapsed wall-clock timing from loading the saved signal matrices through PDF and 300-dpi PNG export. It reports separate durations for loading and preparing the matrices, drawing and writing the PDF, and exporting the PNG.

## Garnet and native colour legends

The [Garnet PDF](figure2_ABC_epithelial_garnet.pdf) and [300 dpi PNG](figure2_ABC_epithelial_garnet.png) use the default TileSig Garnet palette for both assays in panel A. The display limits are −1.5 to 1.5 for RNA and −1 to 0.5 for GeneScore. TileSig spaces the Garnet anchors evenly across each domain, placing the GeneScore neutral anchor at −0.25.

The numerical colour legends use TileSig's automatic ticks and default tick bands. Panel B uses a shared numerical scale with the Meg-ery ramp and displays the family-specific ramps above it. Panel C uses the shared colour scale for the 15 ReadsInTSS-normalized profiles.

The [wider-A PDF](figure2_ABC_epithelial_garnet_wider_A.pdf) and [300 dpi PNG](figure2_ABC_epithelial_garnet_wider_A.png) give the RNA and GeneScore heatmaps more width within the 263.4 × 308 mm figure. The GeneScore legend uses ticks at −1, 0 and 0.5, with the neutral Garnet colour at 0. Panel C uses the same export as the Garnet version above.

## Reproduction

Run from the repository root with its analysis Python environment and edgeR 4.0.16 available to R. Define `FIG2_PYBIGWIG_MODULE_DIR` when pyBigWig is installed in a separate Python environment. The NAS sources are read through the archived inventory.

```bash
figure2c_dir=output/manuscript_figure_2_epithelial_da_2026-11-26
.venv/bin/python "$figure2c_dir/peak_data.py"
Rscript "$figure2c_dir/differential_peaks.R" "$figure2c_dir" all15
Rscript "$figure2c_dir/differential_peaks.R" "$figure2c_dir" sensitivity14
.venv/bin/python "$figure2c_dir/signal_profiles.py" extract
.venv/bin/python "$figure2c_dir/signal_profiles.py" compare
.venv/bin/python "$figure2c_dir/render_panel_c.py"
.venv/bin/python "$figure2c_dir/render_panel_c.py" --absolute
```

Run `compose_figure2.py` with a Python environment that includes pypdf to regenerate the one-page A–C layout. Use `--garnet` for the original Garnet layout or `--wider-a` for the wider panel A and zero-centred GeneScore scale.
