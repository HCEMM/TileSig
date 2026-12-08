# TileSig examples

Install the local source with `python -m pip install .`. Use the
[online User Guide](https://tilesig.hcemm.eu) for illustrated explanations.
The User Guide website is not part of this source repository.

## First Python examples

```bash
python examples/basic_heatmap.py heatmap-output/basic
python examples/sparse_heatmap.py heatmap-output/sparse
python examples/h5ad_heatmap.py heatmap-output/h5ad
```

The H5AD example requires `python -m pip install ".[h5ad]"`.
The larger standalone example collection is in
[`figures/user_guide/code/`](../figures/user_guide/code/), including its Python,
R and notebook clients. Start with `01_first_heatmap.py`; see
[`figures/README.md`](../figures/README.md) for environments and figure sources.

## RStudio and R examples

- [Seurat PBMC3K](book_gallery/ide_workflows/seurat_pbmc3k.R): complete official-data
  Seurat/RStudio example with selected variable genes and marker views.
- [GEO bulk RNA-seq / FPKM](book_gallery/ide_workflows/bulk_geo_fpkm.R): complete
  R dataframe example, grouping, preprocessing and export.
- [Chapter 16 online](https://tilesig.hcemm.eu/#chapter-16): setup, source
  identities, transformations and interpretation.

The examples may download their documented public inputs when run. Research
figure sources require the external data stated in their adjacent notes.
Remaining `book_gallery` reference modules support API/AI catalog generation or
the retained scientific figure code; they do not include a generated website.
