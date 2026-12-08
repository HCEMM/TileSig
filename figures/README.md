# Figure source code

The illustrated [TileSig User Guide](https://tilesig.hcemm.eu) is the main
reference for the API and downloadable examples.

## User Guide figures

`user_guide/code/` contains the existing downloadable Python/R/notebook examples.
The `CHAPTER_*_MANIFEST.json` files map active examples to their guide figures.
These standalone files were collected from the original guide sources; code
bytes are preserved. The website itself is not included. `previews/` contains
four small ordering/palette illustrations and records used by the references.
Most synthetic examples run with the installed library. Optional H5AD, UMAP,
Streamlit, R/reticulate and IDE examples need their documented environments.

The paired [Lung samples ordering figure](../examples/book_gallery/ordered_nsclc_multiome.py)
uses saved RNA-derived row and column orders for both assays. Reproducing it
requires the prepared RNA and GeneScore inputs and those saved permutations.

From the repository root, after `python -m pip install .`:

```bash
python figures/user_guide/code/01_first_heatmap.py
```

This writes PNG, SVG and PDF files under `heatmap-output/`. See the online
chapter for optional dependencies and the role of each example. Use the hosted guide or its separate offline ZIP to view the complete
illustrated guide. The AI helper includes its own verified chapter text and
can be rebuilt without local website files.

## Manuscript figures

`manuscript/output/` preserves the original workspace subdirectory names and
existing code for Figure 1 (TCGA/CrossNN), Figure 2 (fetal lung), Figure 3
(benchmarks), the graphical abstract and supplementary figures/tables.
Historical preparation and final-layout scripts are both retained. Start with:

| Content | Script under `manuscript/output/` |
| --- | --- |
| Figure 1 | `manuscript_figure_1_crossnn_2026-11-27/final_figure/render_figure1.py` |
| Figure 2 | `manuscript_figure_2_fetal_cell_families_2026-11-26/single_page/render_figure2.py` |
| Benchmark Table 1, Supplementary Figure S3 and Table S1, 3 December 2026 | `manuscript_benchmark_3runs_2026-12-03/render_results.py` |
| Archived Figure 3 benchmark selection | `manuscript_figure_3_benchmark_2026-11-27/render_guide_selection.py` |
| S1, S2 and archived S3 | `manuscript_supplementary/figures/render_s1_capper.py`, `render_s2.py`, `render_s3.py` |
| Archived table assembly | `manuscript_supplementary/render_tables.py` |
| Manuscript assembly / editable export | `manuscript_supplementary/assemble_supplement.py`, `export_arial_bundle.py` |
| Graphical abstract | `manuscript_graphical_abstract/render_concept.py` |

These are research-workspace scripts, not standalone synthetic tutorials. Their
relative paths expect the original workspace layout. For reproduction, copy the
**contents** of `manuscript/` into a separate checkout root so `output/`,
`validation/` and `docs/` occupy their original locations, then restore the
required data and inspect the script before running it. Original guide data
directories referenced by research scripts (for example TCGA, Capper, fetal
lung and synthetic benchmark inputs) must also be restored externally;
removing the website does not make these research workflows self-contained. Do not execute every
preparation script as a batch: some train models or launch lengthy benchmarks.

### Three-repeat benchmark figures and tables

`manuscript_benchmark_3runs_2026-12-03/data/all_runs.json` contains the 126 selected
benchmark records, and `final/summary.json` contains the computed distributions.
The protocol describes the 42 settings and their timing, memory and guard
definitions. [Benchmark methods](manuscript/output/manuscript_benchmark_3runs_2026-12-03/BENCHMARK_METHODS_3RUNS.md)

`render_results.py` patches the original editable SVGs for Table 1, S3 and
Table S1, uses their matching PDFs to recover the page sizes, and fills the
original two-sheet XLSX workbook. For full layout reproduction, pass
`--artwork-dir /path/to/templates` or place the templates in the renderer’s
`source_artwork` directory. Put the SVG and PDF files in their respective
subfolders and the workbook at the template root as listed in `FILES`.
Supply Arial and Arial Bold at the renderer's configured font paths. The
renderer also uses NumPy, pandas, openpyxl, ReportLab, pypdf, librsvg and Cairo.
The archived November observations provide reference coordinates for the S3
layout. The new medians and ranges come from the supplied December records.
The optional workbook verifier uses Node.js and `@oai/artifact-tool`.
The full evidence audit in `verify_final_data.py` also needs the original
run receipts and logs from the research workspace.

### User Guide benchmark figures

The [web benchmark refresh source](manuscript/examples/book_gallery/refresh_benchmark_medians.py)
reuses the established synthetic PNG and fetal lung RNA figure layouts and
computes the displayed values from the three December runs. The synthetic
drawing routines are in [the benchmark reporting module](../benchmarks/synthetic/report.py),
and the fetal plotting source is in `manuscript_figure_3_benchmark_2026-11-27/render_guide_selection.py`.
Compact published tables are under `manuscript/docs/book_gallery_en/`. To run
the refresh command, supply the original benchmark inputs and an output
directory with the guide's benchmark subdirectories and synthetic `report.json`
layout reference. [User Guide benchmark methods](manuscript/examples/book_gallery/benchmark_medians_methods.md)

The original adjacent README files describe data preparation and protocols.
Large methylation/RNA/ATAC matrices, trained CrossNN weights, bigWig tracks,
NAS inputs, prepared binary arrays and generated PDF/SVG panels are excluded.
Some scripts refer to author-specific Linux/remote paths, Arial fonts, Inkscape,
R packages, pyBigWig, pypdf or other analysis dependencies outside TileSig's
runtime requirements. Restore or configure these before reproducing a panel.
The MIT license covers the software; obtain upstream datasets separately under
their own terms. Existing small benchmark CSV/JSON evidence is included where
available. No scientific analysis or timing measurement was rerun for packaging.

`SOURCE_MANIFEST.json` maps every collected figure source/evidence file to its
original repository path and SHA-256 hash.
