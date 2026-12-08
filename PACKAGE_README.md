# TileSig

**Fast, memory-efficient heatmaps for large datasets.**

TileSig is a Python API for annotated heatmaps and aligned matrix panels.
Its functions and classes let you transform matrix values, group and order
rows and columns, add annotations, and export figures as **PNG, SVG or PDF**.

**[GitHub repository](https://github.com/HCEMM/TileSig)** ·
**[User Guide and searchable API](https://tilesig.hcemm.eu)** ·
**[bioRxiv preprint](https://doi.org/10.64898/2026.12.03.771100)**

The GitHub repository is private; access is granted by its maintainers.

## 🐍 Python and 📊 RStudio

Use TileSig directly in **Python scripts or Jupyter notebooks**, or call its
Python API from **RStudio through reticulate**. RStudio uses a Python environment
with TileSig and its dependencies installed.

## ✨ API features

- Numeric and categorical heatmaps, annotation tracks, legends and aligned panels.
- Grouping, clustering, SVD or explicit row/column ordering, with BlockMean summaries.
- Dense, sparse and disk-backed inputs through matrix-source workflows.
- oncoPrints, UpSet plots, dot heatmaps and signal-profile heatmaps.
- Native PNG, SVG and PDF export, with an optional Matplotlib integration.

In TileSig 0.1.3, the default `raster_resize_mat=None` uses area-weighted
averaging when downsampling eligible numeric rasters with at least 1,000,000
cells. Pass `raster_resize_mat=True` to reproduce the previous BlockMean
raster output.

## 🚀 Installation

Requires **Python 3.10 or later**. Install version **0.1.3**:

```bash
python -m pip install "tilesig==0.1.3"
```

For optional AnnData/H5AD support:

```bash
python -m pip install "tilesig[h5ad]==0.1.3"
```

Other optional extras are `single-cell` and `umap`.
Import the API with `import tilesig as ts`.

## 📚 Documentation

[TileSig User Guide and searchable API](https://tilesig.hcemm.eu)

The PyPI distributions contain the **TileSig API and its package metadata**.
Companion examples, figure sources, AI helper and the illustrated website are
maintained separately from these API distributions.

## Citation

If you use TileSig in research, cite [TileSig enables rapid atlas-scale heatmap
visualization of multi-omics data](https://doi.org/10.64898/2026.12.03.771100)
and report the software version you used.

## License

MIT License.

## Authors and contact

Bence Gatyas, Kolos Nemes, Lorinc S. Pongor.

Contact: [Lorinc S. Pongor](mailto:lorinc.pongor@hcemm.eu).
