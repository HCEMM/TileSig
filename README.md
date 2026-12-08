# TileSig

TileSig is a Python API for annotated heatmaps and aligned matrix panels. It supports dense, sparse and disk-backed inputs and exports PNG, SVG and PDF.

[GitHub source](https://github.com/HCEMM/TileSig) · [PyPI release](https://pypi.org/project/tilesig/0.1.3/) · [User Guide and API reference](https://tilesig.hcemm.eu/) · [bioRxiv preprint](https://doi.org/10.64898/2026.12.03.771100)

## Installation

TileSig 0.1.3 requires Python 3.10 or later.

```sh
python -m pip install "tilesig==0.1.3"
```

Import the package with `import tilesig as ts`. To install from this checkout, run `python -m pip install .`. The User Guide includes runnable examples and a downloadable AI helper.

## Raster downsampling in 0.1.3

The default `raster_resize_mat=None` uses area-weighted averaging when downsampling eligible numeric rasters with at least 1,000,000 cells. Pass `raster_resize_mat=True` to reproduce the previous BlockMean raster reduction.

## Citation and license

If you use TileSig in research, cite the [TileSig preprint](https://doi.org/10.64898/2026.12.03.771100) and report the software version. See [CITATION.cff](CITATION.cff) for citation metadata and [LICENSE](LICENSE) for the MIT License.
