# Install TileSig

For the colleague ZIP with per-OS launchers and sample data, start with the
[English quick start](QUICK_START_EN.md).

The release handoff includes native Windows and macOS test instructions.

The distribution and import name are both `tilesig`. Install version 0.1.3 with
`python -m pip install "tilesig==0.1.3"`. See the [User Guide](USER_GUIDE.md#install-from-pypi).

From an extracted source archive or this repository root:

```bash
python -m venv .venv
# Linux/macOS:
. .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install .
# AnnData/backed H5AD support:
python -m pip install '.[h5ad]'
# Single-cell Leiden/Louvain workflows:
python -m pip install '.[single-cell]'
# Optional UMAP algorithm:
python -m pip install '.[umap]'
```

For development use `python -m pip install -e '.[dev,h5ad]'`.
To build artifacts: `python -m pip install build`, then `python -m build`.
To install a built wheel use its full path:
`python -m pip install /path/to/tilesig-0.1.3-py3-none-any.whl`.
For optional H5AD install `python -m pip install '/path/to/package.whl[h5ad]'`
using the actual wheel filename. No PYTHONPATH change is needed after install.
`python -m pip check` checks dependency metadata.

```python
import tilesig as ts
print(ts.__version__)
print(ts.__file__)  # site-packages for wheel; source directory for editable
```

Small standalone examples from the extracted source (run anywhere by full path):

```bash
python examples/basic_heatmap.py /tmp/heatmap-basic
python examples/sparse_heatmap.py /tmp/heatmap-sparse
python examples/h5ad_heatmap.py /tmp/heatmap-h5ad
```

All examples export heatmap.png,heatmap.svg,heatmap.pdf without source-path setup.
The last generates its own tiny H5AD and requires the h5ad extra. The first uses
complete row clustering explicitly; the sparse/backed examples disable clustering
and z-score explicitly to demonstrate the bounded source path. Neither is a
performance benchmark.

Base dependencies include NumPy/OpenCV, numerical libraries, Matplotlib
colour and font utilities, Pillow, Parquet/YAML and SVG conversion helpers.
H5AD support is optional. The TileSig engine renders all normal output, and
`to_matplotlib()` can embed its image in an existing axes. R is optional.
System fonts are resolved as before, with the Matplotlib bundled-font fallback.
Optional GPU acceleration uses local CuPy on Linux or the WSL bridge on Windows.
The [Tk GUI script](../workbench/scripts/heatmap_app.py) requires system Tk and
the supporting inputs configured in the workbench.

Python>=3.10 is the syntax floor; current installation evidence covers Linux and
Python3.10/3.11/3.12/3.13 (3.11/3.13 isolated installs and full source suites;
installed-wheel export probes recorded separately). Older dependency combinations/other platforms/hardware are not
validated merely by compatible metadata. Full R semantics remain partial.

## Complete current reference

Use [USER_GUIDE.md](USER_GUIDE.md) for Windows/Linux/macOS instructions, actual
platform evidence, optional GPU/Tk and threads, bounded H5AD/sparse input,
annotations, static exports and troubleshooting. Exact live API signatures
and configuration defaults are in [API_REFERENCE.md](API_REFERENCE.md)
and [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md). Current native R
adaptations and concrete remaining gaps: [R_COMPATIBILITY.md](R_COMPATIBILITY.md).
Historical Linux probes include CUDA, Tk and a separate Python 3.10 environment.
The guide's platform table records the test scope and the prepared native
Windows and macOS procedures.

See the [clustering and reduction inventory](CLUSTERING_DIMENSION_REDUCTION_INVENTORY.md) for supported algorithms and integrations.
