# TileSig

<p align="center">
  <img src="docs/logo-readme.png" alt="TileSig logo" width="560">
</p>

**Fast, memory-efficient heatmaps for large datasets.**

TileSig is a Python library for creating annotated heatmaps and aligned matrix
panels. Its API is the collection of Python functions and classes you call to
turn a labelled matrix into a figure: transform values, group and order rows
and columns, add annotations, and export PNG, SVG or PDF.

**Install TileSig 0.1.3.**

```bash
python -m pip install "tilesig==0.1.3"
```

> [!TIP]
> **R integration under development**
>
> TileSig is currently distributed as a Python package. You can use its Python
> API from RStudio through `reticulate` while full R compatibility is in
> development. The [RStudio setup and examples](examples/README.md#rstudio-and-r-examples)
> include complete [Seurat PBMC3K](examples/book_gallery/ide_workflows/seurat_pbmc3k.R)
> and [bulk RNA-seq](examples/book_gallery/ide_workflows/bulk_geo_fpkm.R) workflows.

**[User Guide and searchable API: tilesig.hcemm.eu](https://tilesig.hcemm.eu)**

## ✨ What the API offers

- **Large matrix workflows:** dense, sparse and disk-backed inputs through
  matrix-source workflows, with bounded rendering and BlockMean summaries.
- **Ordering and layout:** grouping, clustering, SVD or explicit row/column
  orders, annotation tracks, legends and multiple aligned panels.
- **Specialised displays:** oncoPrints, UpSet plots, dot heatmaps and
  signal-profile heatmaps alongside standard heatmaps.
- **Export and integration:** native PNG, SVG and PDF output, with optional
  bridges for Matplotlib, Jupyter notebooks and RStudio through reticulate.

This repository includes the [library source](src/tilesig/), [runnable examples](examples/),
[tests](tests/), and [figure source code](figures/README.md). The [workbench](workbench/)
contains optional GUI and data-preparation scripts. The illustrated User Guide website
is hosted separately at <https://tilesig.hcemm.eu>. This source repository
contains Markdown documentation and runnable figure examples; website HTML,
CSS, JavaScript and page-generation scripts are maintained separately.

## 🤖 AI helper

The repository includes the [TileSig AI helper](docs/AI_ASSISTANT.md): a
standalone [Markdown guide](TILESIG_AI_GUIDE.md), a local API lookup tool,
runnable recipes and the text of all 16 guide chapters in [ai/tilesig/](ai/tilesig/).
The GitHub repository also collects the User Guide examples and
manuscript figure code in [figures/](figures/README.md), with source mappings and input requirements.
Download the [portable AI helper ZIP](releases/tilesig-ai-helper-0.1.3.zip)
or give an assistant the included `ai/tilesig/SKILL.md` file.
This helper targets the `0.1.3` release build and accompanies the
[online User Guide](https://tilesig.hcemm.eu/index.html#intro-1-11), including
all 16 chapter texts and the API catalog from the same 89 Python modules.

## 🚀 Installation

Create a Python 3.10+ environment and activate it. Install the
[0.1.3 release on PyPI](https://pypi.org/project/tilesig/0.1.3/) and check the environment.

```bash
python -m pip install "tilesig==0.1.3"
python -m pip check
python -c "import tilesig as ts; print(ts.__version__)"
```

For AnnData/H5AD use `python -m pip install "tilesig[h5ad]==0.1.3"`.
The `single-cell`, `umap` and `dev` extras enable additional workflows.
The PyPI wheel and source archive contain the API and required packaging/license
metadata. Examples, figure sources, AI helper and documentation remain in this
repository. To install a development checkout, use `python -m pip install .`.

Version `0.1.3` uses area-weighted averaging to downsample eligible numeric
rasters with at least 1,000,000 cells. To reproduce the earlier BlockMean
output, pass `raster_resize_mat=True`. See the [release notes](RELEASE.md).
Linux runtime evidence and prepared Windows/macOS instructions are in the
[installation guide](docs/INSTALLATION.md). The [colleague quick start](docs/QUICK_START_EN.md)
describes the separate test kit.

## 🧩 First heatmap

```python
from pathlib import Path
import pandas as pd
import tilesig as ts

matrix = pd.DataFrame(
    [[-2, 0, 2], [1, -1, 0], [0, 2, -2]],
    index=["Feature A", "Feature B", "Feature C"],
    columns=["Sample 1", "Sample 2", "Sample 3"],
)
plot = ts.Heatmap(
    matrix, name="Value", z_score=False, ordering=None,
    row_dendrogram="none", column_dendrogram="none",
    width_mm=80, height_mm=55, dpi=160,
)
output = Path("heatmap-output")
output.mkdir(exist_ok=True)
for suffix in ("png", "svg", "pdf"):
    plot.save(output / f"heatmap.{suffix}")
```

Rows and columns carry stable source identities. This example preserves
the supplied axis order and original values. For numeric `Heatmap` calls, the
default applies row z-scoring and uses `ordering="auto"`. Supplied groups guide
the automatic order, and an unsplit matrix can use angular SVD order. Use
`row_order` and `column_order` for exact permutations, or request a clustering
tree with `row_split=1` or `column_split=1`. The
[ordering reference](docs/SINGLE_HEATMAP_REFERENCE.md#automatic-and-diagonal-ordering)
describes how these controls interact.

## 📚 Documentation

- Complete RStudio examples: [Seurat PBMC3K](examples/book_gallery/ide_workflows/seurat_pbmc3k.R)
  and [GEO bulk RNA-seq / FPKM](examples/book_gallery/ide_workflows/bulk_geo_fpkm.R).
  Setup, input provenance, transformations and interpretation are documented in
  [RStudio examples](examples/README.md#rstudio-and-r-examples) and the hosted guide.

- Start with the [User Guide](docs/USER_GUIDE.md) and [working examples](examples/basic_heatmap.py).
  The illustrated guide and searchable API are hosted at
  **[tilesig.hcemm.eu](https://tilesig.hcemm.eu)**. An offline User Guide ZIP
  can be downloaded from the guide; extract it and open `index.html`.
- Look up signatures in the [API reference](docs/API_REFERENCE.md) and settings
  in the [configuration reference](docs/CONFIGURATION_REFERENCE.md).
- Give a coding assistant the standalone guide or the extracted helper pack for
  build-specific signatures and runnable recipes. [TileSig AI helper](docs/AI_ASSISTANT.md)
- See the [annotation](docs/ANNOTATION_REFERENCE.md),
  [composition](docs/COMPOSITION_REFERENCE.md), [legend](docs/LEGENDS_REFERENCE.md)
  and [drawing](docs/DECORATION_REFERENCE.md) references for figure design.
  The [event](docs/EVENTS_REFERENCE.md), [sets](docs/SETS_REFERENCE.md) and
  [projected 3D](docs/PROJECTED_REFERENCE.md) references cover specialised panels.
- Use [matrix sources and bounded rendering](docs/USER_GUIDE.md#sparse-disk-backed-and-bounded-rendering)
  for large sparse or backed data. See [single-cell workflows](docs/SINGLE_CELL_DOT_HEATMAP.md),
  [algorithm extensions](docs/ALGORITHM_INTERFACE.md) and [prepared results](docs/PREPARED_CACHE.md).
- Compare [R ComplexHeatmap workflows](docs/R_COMPATIBILITY.md), including
  semantic differences and remaining gaps.

See the [project principles](PROJECT_PRINCIPLES.md) and [MIT license](LICENSE).

## Citation

If you use TileSig in research, please cite the bioRxiv preprint and report the
software version you used. [TileSig enables rapid atlas-scale heatmap visualization of multi-omics data](https://doi.org/10.64898/2026.12.03.771100)
· [Citation metadata](CITATION.cff)

## Authors and contact

Bence Gatyas, Kolos Nemes, Lorinc S. Pongor.
Contact: [Lorinc S. Pongor](mailto:lorinc.pongor@hcemm.eu).
