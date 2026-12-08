# TileSig User Guide

Guide for **TileSig 0.1.3**.
Authors: Bence Gatyas, Kolos Nemes, Lorinc S. Pongor.
Contact: <lorinc.pongor@hcemm.eu>. License: [MIT](../LICENSE).

This release uses area-weighted means when downsampling eligible numeric rasters.
To reproduce the earlier BlockMean output, pass `raster_resize_mat=True`.

The illustrated guide has downloadable examples and a searchable API reference.
Open the [online User Guide](https://tilesig.hcemm.eu), or download its separate
offline ZIP. The website itself is not included in this source repository. The colleague kit has its own
[quick guide](QUICK_START_EN.md), launchers and sample inputs.

For help writing TileSig code in an AI assistant, share the standalone Markdown
guide or use the portable helper for exact signatures, examples and local
build checks. [TileSig AI helper](AI_ASSISTANT.md)

[Chapter 16: development environments](https://tilesig.hcemm.eu/index.html#chapter-16)
has complete PyCharm, RStudio/reticulate and Jupyter notebook examples, plus
the matched 10,000 × 10,000 loaded-DataFrame-to-PNG timing and RAM comparison.

TileSig uses its own NumPy/OpenCV renderer and native SVG/PDF geometry.
Matplotlib supplies colour and font utilities. The optional `to_matplotlib()`
bridge embeds a native rendering in an existing Matplotlib layout. TileSig is
currently a Python package, and RStudio can call its Python API through
`reticulate`. Full R compatibility is in development. See [the MIT license](../LICENSE)
and [citation metadata](../CITATION.cff).

## Contents

1. [Platform evidence](#platform-evidence)
2. [Installation](#installation)
3. [First plot and runnable examples](#first-plot-and-runnable-examples)
4. [Inputs, orientation and missing values](#inputs-orientation-and-missing-values)
5. [Configuration and units](#configuration-and-units)
6. [Normalization, clustering, order and compression](#normalization-clustering-order-and-compression)
7. [AnnData/H5AD](#anndatah5ad)
8. [Sparse, disk-backed and bounded rendering](#sparse-disk-backed-and-bounded-rendering)
9. [Annotations and callbacks](#annotations-and-callbacks)
10. [Colors, legends and composition](#colors-legends-and-composition)
11. [Specialized plots and helper families](#specialized-plots-and-helper-families)
12. [Exports and notebooks](#exports-and-notebooks)
13. [GPU and thread controls](#gpu-and-thread-controls)
14. [Tk GUI](#tk-gui)
15. [Troubleshooting and reproducibility](#troubleshooting-and-reproducibility)
16. [Reference and compatibility](#reference-and-compatibility)

## Platform evidence

Historical platform probes were recorded on 11 November 2026. Original evidence is retained in
`validation/environment_compatibility/`; incremental Python/UMAP/cuML/GUI
results and exact dependency snapshots are in `validation/optional_paths_2026-11-11/REPORT.md`.
The table distinguishes older probes from current local checks.

| Environment | Actual evidence | What is not implied |
|---|---|---|
| Linux x86_64 / Python3.12.3 | Local package/tests, OpenCV exports, sparse/H5AD, CPU fallback, thread settings, actual Tk window and browser SVG interaction | Other Linux distributions, every dependency combination |
| Linux x86_64 / Python3.10.22 | Separate clean dependency installation, package import and small CPU/export probe; full library suite with optional GUI module skipped (Tk absent) | Other Python minors merely allowed by >=3.10 metadata |
| Linux x86_64 / Python3.11.18 | Separate clean wheel+dev+h5ad installation,1290 passing source regression tests/6 CUDA skips; installed-wheel PNG/PDF/SVG probes | Other minors, other operating systems |
| Linux x86_64 / Python3.13.18 | Separate clean wheel+dev+h5ad+umap installation,1290 passing source regression tests/6 CUDA skips; actual two-axis UMAP and installed-wheel PNG/PDF/SVG | Python3.14+, general UMAP size/data guarantee |
| Linux RTX4090 Laptop16GB / NVIDIA595.99.02 / CuPy14.2.0 | Actual tiled distances and Ward/complete linkage on a29x9 float32 fixture; CPU distance fallback prohibited in dedicated check | Speed, large datasets/VRAM, cuML PCA, all CUDA versions |
| Linux RTX4090 Laptop / Python3.12.3 / cuML26.10.0 | New clean optional environment; actual cuML-PCA + CuPy distances with CPU substitution prohibited; native PNG/PDF/SVG | Other hardware, WSL transport, VRAM stress or speed benefit |
| Windows native | Source/argument-path review and prepared checks only | No Windows installation, Tk or GPU execution was performed |
| WSL | Worker/path review, simulated failures and Windows ntpath checks on Linux | No actual Windows-to-WSL transport or WSL GUI was run |
| macOS Intel/Apple Silicon | Source review and instructions only | No macOS installation, exports or Tk execution was performed |

The CUDA and cuML observations came from dedicated host environments. They
describe those runs and their recorded hardware. The Python 3.10 environment
had no Tk module and skipped the corresponding tests. Use the [release
instructions](PYPI_RELEASE.md) for the native Windows and macOS test procedure.

## Installation

Use Python 3.10 or later and choose an interpreter with wheels available for the
numerical dependencies. Linux has historical evidence on Python 3.10–3.13.
Install TileSig from PyPI in a dedicated environment. The examples below
include the optional H5AD dependencies; use `tilesig` without extras for the
base package. Source and local-wheel alternatives are listed separately below.

### Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install 'tilesig[h5ad]==0.1.3'
.venv/bin/python -m pip check
.venv/bin/python -c 'import tilesig as ts; print(ts.__version__, ts.__file__)'
```

No activation is necessary when invoking the environment's Python explicitly.
If the OS Python lacks venv/Tk or OpenCV cannot find libGL, use your distribution's
corresponding packages. On Ubuntu/Debian, common packages are `python3-venv`,
`python3-tk`, `libgl1` and `libglib2.0-0`; versions depend on the OS/Python build.
Tk is needed only for the legacy GUI, not ordinary file export.

### Windows PowerShell

After installing Python with its standard launcher:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install "tilesig[h5ad]==0.1.3"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import tilesig as ts; print(ts.__version__, ts.__file__)"
```

These commands do not require a PowerShell activation-policy change. Quote paths
with spaces. A Windows wheel's Python code is portable, but native dependency
wheels and runtime libraries still have to match Python/architecture. Windows
itself has not been tested for this package. CPU rendering does not require WSL.

### macOS

Use a matching Python installation and architecture; do not mix Intel and ARM
site-packages. With a python.org installer, current standard installers include
Tk, but verify it separately if using another Python distribution. This is
vendor guidance, not a local package GUI test. [Python's macOS Tk guidance](https://www.python.org/download/mac/tcltk/).

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install 'tilesig[h5ad]==0.1.3'
.venv/bin/python -m pip check
.venv/bin/python -m tkinter
```

The last command opens a small Tk test window; close it after checking. The
library's CUDA route does not implement Apple Metal acceleration; use CPU.

### Wheel, source archive, development and offline use

Use the actual path and filename of the downloaded release in place of the
`VERSION` examples below.

```bash
python -m pip install '/absolute/path/tilesig-VERSION-py3-none-any.whl[h5ad]'
python -m pip install /absolute/path/tilesig-VERSION.tar.gz
# From source root; select only extras needed:
python -m pip install -e '.[dev,h5ad]'
python -m build
```

Windows uses the same pip syntax with double-quoted paths. The PyPI wheel and
source distribution contain the API and required packaging/license metadata.
Documentation, examples, figure code and AI helper are provided in this GitHub
repository and through the separately hosted User Guide.
For offline use, first collect dependency wheels for the target OS/Python and
install with `--no-index --find-links /path/to/wheels`; the package wheel alone
does not bundle NumPy/OpenCV/etc. Dependency preparation is platform-specific.
Official background: [pip and venv](https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/).

### Install from PyPI

Use `python -m pip install "tilesig==0.1.3"` in the same environment, or
`python -m pip install --pre tilesig` to allow prereleases. Use
`"tilesig[h5ad]"` in place of `tilesig` when the workflow uses AnnData.
For the GitHub/source alternatives, see
[Chapter 1](https://tilesig.hcemm.eu/index.html#intro-1-6).

### Dependencies and optional components

| Component | Role | Installation / requirement |
|---|---|---|
| NumPy, Pandas, SciPy, scikit-learn, fastcluster, bottleneck, numexpr | Matrices, retained normalization/clustering/statistics | Base dependencies resolved by pip |
| opencv-python, Pillow | Native raster body, image composition and fonts | Base; system shared libraries may be needed on minimal Linux |
| matplotlib | Colormaps and font resources, and optional integration with Matplotlib axes | Base |
| pyarrow, PyYAML | Parquet data and portable configuration | Base |
| resvg-py, svglib, reportlab | Retained conversion/font/export helpers | Base; primary native SVG/PDF engine stays |
| anndata (and its dependencies including h5py) | AnnData/H5AD input | `.[h5ad]` |
| anndata, NetworkX, igraph, leidenalg | AnnData and CPU Leiden/Louvain workflows | `.[single-cell]` |
| umap-learn | Explicit `umap_ward` option | `.[umap]`; previously exercised on Linux in an isolated Python 3.13 environment |
| pytest, psutil, build | Tests, diagnostics, local builds | `.[dev]` |
| CuPy matching CUDA | GPU pairwise distances | Separate optional installation; no generic gpu extra |
| cuML | Optional worker PCA acceleration, with scikit-learn PCA fallback | Separate optional installation; previously exercised in an isolated Linux CUDA environment |
| Tcl/Tk + tkinter + desktop display | Legacy GUI script | OS/Python distribution component, not a pip tkinter package |
| R, ComplexHeatmap, pheatmap, gplots | Independent reference captures only | Not required by installed library or normal exports |

## First plot and runnable examples

```python
from pathlib import Path
import pandas as pd
import tilesig as ts

matrix = pd.DataFrame([[0., 1., 3.], [2., 5., 4.], [1., 0., 2.]],
                      index=['GeneA', 'GeneB', 'GeneC'],
                      columns=['Sample1', 'Sample2', 'Sample3'])
plot = ts.Heatmap(matrix, name='Signal', z_score=False,
                  cluster_rows=False, cluster_columns=False,
                  width=70, height=45, dpi=150)
for extension in ['png', 'svg', 'pdf']:
    plot.save(Path('output') / ('heatmap.' + extension))
```

Setting raw values/clustering explicitly here is a reproducible example, not a
change to the native defaults. `.save` prepares lazily and reuses numerical
results. Data IDs must be unique after conversion to strings.

Run the packaged, self-contained examples from the extracted source:

```bash
python examples/basic_heatmap.py output/basic
python examples/sparse_heatmap.py output/sparse
python examples/h5ad_heatmap.py output/h5ad
python examples/annotated_heatmap.py output/gallery
python examples/check_environment.py --out output/environment
```

They import the installed library, without source-path setup. H5AD requires the
h5ad extra. `annotated_heatmap.py` produces annotated PNG/SVG/PDF, a YAML config,
aligned composition, UpSet and oncoprint. The environment checker is a small
functional probe, not a benchmark. Add `--gpu` or `--tk` only when those real
resources are available. `compare_reference.py` accepts a matrix TSV and an
independently created reference image; see its command-line usage/docstring.

## Inputs, orientation and missing values

Ordinary Heatmap/ClusterMapPlotter use **rows × columns**. For expression data,
the common choice is genes/features × cells/samples. DataFrame indices/columns
carry identities; plain numeric arrays get positional IDs. Heatmap supports
categorical string matrices with named colors and disables incompatible numeric
normalization/clustering. `na_col` colours missing categorical cells. Pass it
explicitly for partial missing values in an uncompressed native numeric `Heatmap`
or `pheatmap`. This also works in a centre-sampled raster. All-missing axis removal
and numerical preparation follow the usual rules.

The ordinary numerical renderer coerces numeric data, drops all-missing rows and
columns, and retains its existing finite-value cleanup/normalization rules.
Partial NaN values are not imputed by a new biological method. Do not interpret
rendered zeros after normalization cleanup as measured zero expression. Exact
per-input cleaning/float32/clipping contracts are covered by the retained tests.
`SourceHeatmap` has its own bounded numeric cleanup/statistics path; see below.

For a labeled TSV:

```python
matrix = pd.read_csv('matrix.tsv', sep='\t', index_col=0)
ts.Heatmap(matrix, z_score=False, cluster_rows=False,
           cluster_columns=False).save('matrix.pdf')
```

Metadata align by IDs, not by sorted visual position. Rows or columns with IDs
that collide after `str()` conversion reject. Transpose explicitly when your
matrix is samples × features. There is no automatic guess of scientific axes.

## Configuration and units

[CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) lists **every native
HeatmapConfig field**, its default, unit/family and available docstring details.
[API_REFERENCE.md](API_REFERENCE.md) lists every public exported callable and
public class method, including constructor defaults and annotation class chains.

```python
cfg = ts.HeatmapConfig(z_score=False, row_cluster=False, col_cluster=False,
                       width_mm=90, height_mm=60, dpi=150, use_gpu=False)
cfg.to_yaml('heatmap.yaml')
cfg = ts.HeatmapConfig.from_yaml('heatmap.yaml')
plot = ts.ClusterMapPlotter(df=matrix, config=cfg)
```

YAML uses **native field names**: col_cluster, col_split, width_mm, etc. R-like
aliases belong to Heatmap/pheatmap and reject in YAML. YAML is safe-loaded;
unknown fields and rich objects such as callables/ColorMapping/NumPy arrays
reject. Store those in Python; do not serialize unsafe Python YAML objects.

Global `ht_opt`/`ht_global_opt` defaults are context-local and **visual only**:

```python
previous = ts.ht_opt()
try:
    ts.ht_opt(dpi=150, font_family='DejaVu Sans', heatmap_legend_side='bottom')
    ts.Heatmap(matrix, z_score=False).save('styled.svg')
finally:
    ts.ht_opt(RESET=True)
    ts.ht_opt(**previous)
```

Explicit constructor values take precedence over config; config values are
explicit settings and override visual global defaults. Unspecified entries use
retained native defaults. False/zero are meaningful values, not missing settings.
Read `ht_opt()` to inspect current overrides. Numeric algorithms, z-score,
filtering and compression cannot be changed through ht_opt.

| Parameter family | Unit and meaning |
|---|---|
| Heatmap width/height, width_mm/height_mm | Numeric **body millimetres**, not full canvas size |
| output_width | Legacy/native body **pixels**; conflicts with explicit body mm |
| row_gap/column_gap and *_gap_mm | Nonnegative **millimetres**; row/column gaps can differ |
| row_split_gap/col_split_gap | Retained legacy multipliers of **10 pixels** |
| dpi | Dots per physical inch; controls mm/pt-to-pixel conversion |
| gp fontsize/lwd, pheatmap font sizes/treeheight/cellwidth/cellheight | Native PDF **points**, 1/72 inch; R grid pt differs slightly |
| Native row_fontsize/col_fontsize/legend_fontsize/scoring_fontsize, annotation factory fontsize/height | **Pixels**; explicit native font size takes precedence over gp point size |
| HeatmapAnnotation simple_anno_size, annotation_height/width, collection height/width/gap | **Millimetres**; wrapper physical controls override factory pixel bands on copies |
| Legend dimensions, packing gaps/limits; text-box/zoom physical controls | **Millimetres** unless the actual signature explicitly states otherwise |
| rotations | Degrees; R-like text controls use counterclockwise convention translated to native SVG; callback canvas coordinates are native pixels |
| row_compression/col_compression | Dimensionless factors, default1; actual data/display resampling |
| block_bytes/workspace_bytes/max_clustering_bytes | **Bytes**, not MB; use `64*1024**2` for64MiB |
| random_state, indices, counts, km repeats | Seed / zero-based positions / integer counts as named |

The complexheatmap appearance resolves unspecified DPI to 300 and body width to
180 mm. With automatic raster selection, the longer axis must exceed 2,000 items
and the shorter must exceed 10. `use_raster` overrides the representation in
`Heatmap`. `raster_resize_mat=None` selects area-weighted means when shrinking
an eligible numeric raster of at least 1,000,000 cells. Pass `"area"` to select
pixel overlap weighting explicitly, `True` for BlockMean, or `False` for centre
sampling.
`style='legacy'` retains the old pixel layout/profile. These are appearance
profiles; no normalization/clustering defaults are changed by style selection.

## Normalization, clustering, order and compression

The native configuration defaults to `z_score=True`, `z_clip_percentile=1.0`,
`symmetric=True`, `row_cluster=True`, `col_cluster=True`, and no requested
partitions (`row_split=None`, `col_split=None`). In the standard clustering path
a `None` or `0` split skips clustering on that axis. Public
`Heatmap(ordering="auto")` can still choose the display order by SVD and show a
small order-preserving tree. Enable clustering and set the split to `1` to
request a full single-group clustering tree.

```python
plot = ts.Heatmap(matrix, z_score=False, row_split=1, column_split=1,
                  clustering_method_rows='complete',
                  clustering_distance_rows='euclidean', use_gpu=False)
rows = ts.row_order(plot)       # original zero-based positions
columns = ts.column_order(plot)
tree = ts.row_dend(plot)        # SciPy/fastcluster linkage or None
```

Original row z-score, sparse/dense moment behavior, float32 work, symmetric
clipping and color limits stay. It is not automatically R scale(), log1p,
normalization by library size, or a cell-fraction calculation. Preprocess other
transforms explicitly before plotting. `scale=None` in pheatmap inherits these
native defaults; scale='none' disables row z-score; scale='column' explicitly
uses column sample-ddof1 scaling first. In `pheatmap`, explicit `cluster_rows=True`
or `cluster_cols=True` requests a full tree when no split, k-means or explicit
axis order is supplied. With clustering disabled on an axis, `gaps_row` or
`gaps_col` places fixed splits in the standard input order. [R compatibility](R_COMPATIBILITY.md)

Native cluster_method includes auto, Ward/complete/average/single, kmeans,
pca_kmeans, pca_ward/pca_euclidean, umap_ward, tsne_ward and dynamic variants.
Auto retains its small hierarchical / large PCA+MiniBatchKMeans policy. n_pcs,
kmeans_batch_size, kmeans_n_init, random_state, cluster_order and
within-block dendrogram_mode are independent retained controls. Actual UMAP
was verified in the isolated Python3.13 environment on a64x48 fixture, with two
finite embeddings and native PNG/PDF/SVG exports. The two-item UMAP boundary
still fails; t-SNE defaults require more than30 clustered items. Reductions
change the clustering representation, not what biology the values mean.
See the [clustering and reduction inventory](CLUSTERING_DIMENSION_REDUCTION_INVENTORY.md) for algorithms and implementation locations.

Explicit distances support named metrics and pairwise/matrix callables; supplied
SciPy linkage arrays have shape(n-1,4), zero-based leaf IDs, valid topology and
finite heights. Ward/centroid/median require Euclidean distances. Explicit
pairwise distance work has a conservative budget check; the retained automatic
algorithms have different memory behavior. GPU distances are float32 and may
rotate/change tied or near-tied trees despite close distance agreement.

### Automatic ordering and split labels

For a numeric `Heatmap()`, `ordering="auto"` is the default. Supply known row or
column groups through `row_split` or `column_split`. A vector follows the input
axis positions, and a pandas Series can bind labels to source IDs.

| Groups provided | Automatic display order |
|---|---|
| Rows and columns | Pairs the row and column groups to maximize the sum of their block means. Matched pairs appear in descending order of their means. |
| Rows only | Keeps the row group sequence and orders each column by the row group where its mean is highest. |
| Columns only | Keeps the column group sequence and orders each row by the column group where its mean is highest. |
| Neither axis | Orders both axes by angle in a shared two-component SVD projection. Effective rank below two uses the input order. |

The split arguments control the visible gaps. Native `Heatmap(ordering="auto")`
also sorts items inside each visible numeric split block by local two-component
SVD, when clustering is enabled and the axis has no fixed order. Each row block
uses all retained columns, and each column block uses all retained rows. Both
axes use the prepared values before colour clipping. A singleton or a block
with effective rank below two follows its source order.
The figure uses the same **1,000 × 1,000 synthetic matrix** and colour scale in all
four panels.

![Automatic ordering of one synthetic matrix with two splits, one split, or no splits](https://tilesig.hcemm.eu/assets/02_ts_automatic_ordering__four_cases.png)

[Run the synthetic comparison](../examples/automatic_heatmap_ordering.py) ·
[Ordering reference](SINGLE_HEATMAP_REFERENCE.md#automatic-and-diagonal-ordering)

| Choose a different order | How to request it |
|---|---|
| Input order on both axes | Use `Heatmap(matrix, ordering=None)` with no splits or other reordering controls. |
| Source order inside each block | Pass `within_block_order="input"` to keep the chosen block sequence and restore source order within each block. |
| Explicit local SVD | Pass `within_block_order="svd"`. Use `row_within_block_order` or `column_within_block_order` to override the choice for one axis. |
| Hierarchical order inside each block | Pass `within_block_order="hierarchical"` and select the method and distance with `clustering_method_rows` or `clustering_method_columns` and the corresponding distance option. The default is Ward with Euclidean distance. |
| Exact user-supplied order | Pass `row_order` and/or `column_order` with complete permutations. These orders take precedence over automatic ordering. |
| A hierarchical tree | Request `row_split=1` or `column_split=1` on the corresponding clustered axis. A larger numeric split requests a partition. |
| Discrete block matching without supplied groups | Pass `ordering="diagonal"` explicitly to estimate groups from the matrix and match their blocks. |

Automatic within-block order respects a supplied hierarchy or bound algorithm
order. With clustering disabled on an axis, automatic within-block order keeps
source order, and an explicit `"svd"` or `"hierarchical"` on that axis raises an
error. Split labels can still guide the order of the blocks. Omitting the
within-block option with `ordering=None` retains the native ordering contract.

Use `row_order(plot)` and `column_order(plot)` to match the display to input
positions. On an uncompressed `Heatmap` or `SourceHeatmap` these are zero-based
positions in the supplied input, including after filtering. A compressed axis
uses display positions.

Local ordering preserves block membership and whole-block means. It can change
which neighbouring cells contribute to numeric compression or raster downsampling.
To reproduce a heatmap's order on a fixed summary grid, pass its complete
`row_order` and `column_order` to `prepare_block_summary` before rendering with
`block_heatmap`. Use source IDs to align to the corresponding retained input
when rows or columns were filtered. A summary prepared once uses the same bins
for block means and threshold shares across render sizes.
See Chapter 2.8.2 in the illustrated guide for the runnable fixed-grid example.

### Dendrogram visibility and leaf order

The native default resolves each axis independently from its displayed split
and its retained item count after cleaning. The table describes the automatic
display without numerical compression or explicit tree requests. An automatic
item tree follows the already selected heatmap order. Raster reduction alone
does not change the item-count threshold.

| Retained items on the axis | Default dendrogram |
|---|---|
| Unsplit, 0 or 1 | Hidden, with no reserved tree band |
| Unsplit, 2–100 | Item tree |
| Unsplit, 101 or more | Hidden |
| Two or more displayed blocks | Group tree, with one centred leaf per block |

A **99 × 101** unsplit matrix shows only the row tree. A **100 × 100**
matrix shows both. Set `auto_dendrogram_max_items` to an integer from 0 to
3000 to change the inclusive threshold. Zero disables automatic item trees.
The group tree uses numeric means or category frequencies and adjacent
Euclidean complete linkage to preserve block order.

Set `row_dend_width` and `column_dend_height` in millimetres. The native
defaults are 6 mm for each band.

```python
plot = ts.Heatmap(
    matrix, row_split=row_groups, column_split=column_groups,
    row_dend_width=12, column_dend_height=10,
)
```

Use `row_dendrogram` or `column_dendrogram` with `"auto"`, `"none"`,
`"groups"` or `"items"` to choose the representation on one axis. The
`split_dendrogram="full"` setting asks for the item-level view. Use
`show_row_dend=False` or `show_column_dend=False` to hide either tree, or
`cluster_dendrogram=False` to suppress the automatic group tree.

With `item_dendrogram_order="preserve"`, a compatible hierarchy rotates
branches to follow the selected order. When necessary, a display tree joins
adjacent profiles in that order using complete linkage, with Euclidean
distance for numeric values or category mismatches for categorical values.
This second construction is a constrained display hierarchy.
`render_report["dendrograms"]` records the representation by axis. `row_dend(plot)` and
`column_dend(plot)` expose the underlying global item linkage when available.

Use `item_dendrogram_order="tree"` and a hierarchy when the tree should
determine the order. `row_split=1` or `column_split=1` requests a scientific
hierarchy on that axis. The `"auto"` order mode uses `"tree"` for a requested
scientific hierarchy and `"preserve"` for a display request alone. Use
`row_item_dendrogram_order` or `column_item_dendrogram_order` to set the mode
on one axis. Changing tree visibility leaves the selected heatmap order in
place. New constrained item trees are limited to 3,000 items per axis and
must fit `max_clustering_bytes`. An explicit item display can exceed the
automatic 100-item threshold within the applicable limits. An automatic item
view that exceeds the workspace budget is suppressed and recorded in the report.

[Group and item trees side by side](https://tilesig.hcemm.eu/assets/02_ts_within_block_order_comparison.png) ·
[Download the runnable example](https://tilesig.hcemm.eu/code/02_ts_within_block_order.py) ·
[Source orders and fixed-bin values](https://tilesig.hcemm.eu/assets/02_ts_within_block_order__records.json)

### Other ordering and compression controls

`row_order` and `column_order` accept a complete zero-based permutation or
source IDs and disable clustering on that axis. Each split group occupies one
contiguous run in a supplied order. The permutation determines block order
as well as item order. Categorical `row_split` and `column_split` support
positional group vectors and ID-aligned labels. Multi-column split DataFrames
combine the labels. Legacy group maps use a keyed dict, Series or DataFrame,
with unique source IDs after string conversion.
`row_km`/`column_km` create additional real groups using the project's native
algorithm. Repeats use aligned-label voting, not R's consensus implementation.
The vote workspace is checked against max_clustering_bytes. Native slice-mean
ordering differs from R; select explicit controls when comparing systems.

Compression defaults1. Factors >1 use retained OpenCV INTER_AREA mean sampling,
reduce displayed dimensions and resample metadata/names under the native rule.
This is a data/display operation, not mere output PNG compression. Custom literal
cell-number labels and specialized categorical event plots reject incompatible
mean compression. A rasterized display without mean compression preserves native
values even if multiple source cells map to fewer output pixels.

## AnnData/H5AD

AnnData uses **cells × features**. H5Data exposes genes × cells to the renderer.
The following subset workflow loads the entire input into memory first and is
for inputs that fit. Large files should use the source path below:

```python
with ts.H5Data('input.h5ad') as ds:  # small input: load into memory
    print(ds.shape)             # AnnData (cells, features)
    ds.subset(n_cells=500, hv_genes=200, random_seed=42)
    matrix = ds.expr_df         # DENSE genes x cells; explicit materialization
    annotation = ds.obs_annotation('cell_type')
    ts.Heatmap(matrix, top_annotation=annotation,
               z_score=False, cluster_rows=False,
               cluster_columns=False).save('small-h5ad.pdf')
```

Use only metadata keys actually present in the file. hv_genes uses the existing
var metadata ranking/fallback; it is not a new Scanpy HVG computation.
`H5Data(adata)` accepts an existing AnnData; `read_h5ad(...)` is the convenience
factory. obs(...), var(...), obs_annotation(...), subset(...), expr_df,
matrix_source(...) and lifecycle signatures are in the API
reference. `subset` is in-place by default; inplace=False creates another owner.
`H5Data.subset()` supports backed dense/CSR/CSC input. Both axes are selected
before creating an independent **in-memory** AnnData; sparse format and stored
numeric dtype are retained. `expr_df` keeps its original explicit densefloat32
export behavior. In-place success replaces the data and closes a backing file
opened by that H5Data. `inplace=False` leaves the original open; its independent
result remains usable after the original closes. A caller-provided AnnData/file
is borrowed, so closing its wrapper never closes the caller's file. Failed
selection/read/copy leaves the original wrapper and its source views usable.

The default backed copy-payload budget is **256MiB**. Override with positive
`max_subset_bytes`; `None` means the default for backed input and retains the
existing unguarded in-memory copy behavior. `block_bytes` defaults to8MiB and
bounds individual numeric HDF5 reads (minimum64bytes). These limits are not a
process-RSS bound and exclude AnnData metadata already loaded at open and HDF5
caches. Preserved layers, embeddings, pairwise matrices, uns and raw contribute
to the copy estimate; raw retains all its original features. Exact CSC ranking
may need a preflighted per-column reduction buffer. Oversized work raises
MemoryError rather than silently loading the file; precomputed var ranking
metadata avoids a full X scan. No new normalization or Scanpy HVG calculation.

```python
with ts.H5Data('input.h5ad', backed='r') as parent:
    selected = parent.subset(
        cell_subset=list(parent.obs_names[:500]),
        gene_subset=list(parent.gene_names[:200]),
        inplace=False, max_subset_bytes=128*1024**2,
        block_bytes=1024**2,
    )
# The small result is independent of the now-closed original file.
with selected:
    ts.Heatmap(selected.expr_df, z_score=False,
               cluster_rows=False, cluster_columns=False).save('subset.pdf')
```

A standalone synthetic example is `examples/backed_h5ad_subset.py`. For a selection
that should stay lazy/on disk, use `matrix_source().subset(rows=..., columns=...)`
with zero-based positions instead. Keep its H5Data owner open while rendering;
closing or successfully replacing that owner invalidates its old source views.
The prior colleague test ZIP remains a frozen older build and is not updated by
this source repair.

The default input is **adata.X**. Explicit `matrix_source(matrix='layer',
layer='counts')` and `matrix_source(matrix='raw')` are now available, with the
selected feature axis. See [single-cell sources and dot heatmaps](SINGLE_CELL_DOT_HEATMAP.md)
for selection, float64 group summaries and optional CPU Leiden/Louvain. This
is not the full Scanpy plotting API. Do not close a backed
H5Data object before source rendering finishes. Backed mode does not make
expr_df a bounded/lazy dense export; choose matrix_source for that purpose.

## Sparse, disk-backed and bounded rendering

Ordinary Heatmap/ClusterMapPlotter are not a blanket large sparse guarantee.
For numeric sparse arrays or disk data, opt in to MatrixSource/SourceHeatmap:

```python
from scipy import sparse
values = sparse.csr_matrix(matrix.to_numpy())
source = ts.as_matrix_source(values, row_names=matrix.index,
                             column_names=matrix.columns,
                             block_bytes=8*1024**2)
plot = ts.SourceHeatmap(source, row_cluster=False, col_cluster=False,
                        z_score=False, width_mm=90, height_mm=60, dpi=150,
                        workspace_bytes=64*1024**2)
plot.save('sparse.png')
print(plot.memory_report)
source.close()
```

For a backed file:

```python
with ts.H5Data('input.h5ad', backed='r') as ds:
    source = ds.matrix_source(block_bytes=8*1024**2)  # genes x cells
    plot = ts.SourceHeatmap(source, row_cluster=False, col_cluster=False,
                            z_score=False, width_mm=100, height_mm=70,
                            workspace_bytes=64*1024**2,
                            max_clustering_bytes=256*1024**2)
    plot.save('backed.pdf')
    print(plot.memory_report)
```

Use the adapters for ndarray/memmap, DataFrame, SciPy sparse and backed
dense/CSR/CSC data. The sparse adapter converts formats such as COO, DIA and
BSR to CSR once without densifying. A float32 source reserves 32 bytes per
cell for read and selection work, and an explicit float64 source reserves
64 bytes per cell. Caller input storage, displayed canvas and library
allocations are additional.
Backed CSR/CSC compressed storage reads have separate chunk accounting. Read,
subset and blocks are Cartesian operations; read rejects requests exceeding its
budget before dense allocation. Use zero-based integer positions, slices or
full-length boolean masks for `read`, `subset` and `blocks`. A subset keeps
the selected source IDs and remains lazy. Closing the parent source or the
backing file invalidates dependent reads.

The bounded path supports numeric rendering/statistics and simple indexed
annotations. Clustering, categorical splits/group maps, data-dependent/statistical
annotations and legacy style can select a **preflighted whole-memory fallback**;
check memory_report['path']/reasons, not only that export succeeded. A fallback
must fit the configured allowance; increase it knowingly or simplify/select
input. SourceHeatmap uses native config names (col_cluster, not cluster_columns).
It does not support independent deep-copy/list composition/resize over a shared
external owner; create a new source view and plot explicitly. Layer/cell callbacks
can request much more data; keep their own budgets small.

Every public read returns an independent, writable, C-order block in the
source dtype. Nested views can reuse the parent's private read buffer.
Adapter reads from a custom root reader return a defensive copy of its block.

The Seurat adapter is still planned. These guarantees apply to the documented
numeric MatrixSource/SourceHeatmap or H5Data.matrix_source route, not to an
unimplemented Seurat-to-Python transfer. Clustering and unsupported bounded
controls still require the documented budgeted whole-memory fallback.

Large source rendering can need multiple full streaming passes (for exact
float32 percentiles/statistics). Bounded workspace is not a constant-time claim.
The planned repeated real-scATAC benchmark is deferred; its partial directory is
not a completed benchmark, and no speed ranking follows from these examples.

## Annotations and callbacks

Use HeatmapAnnotation for column tracks and rowAnnotation for row tracks.
DataFrames/Series align by source IDs; unindexed values bind positionally to the
original input before reordering. Wrappers copy caller tracks before placement.

```python
meta = pd.DataFrame({'Group': ['A', 'B', 'A']}, index=matrix.columns)
top = ts.HeatmapAnnotation(df=meta,
    col={'Group': {'A': '#4477AA', 'B': '#EE6677'}},
    simple_anno_size=4, annotation_name_side='right')
left = ts.rowAnnotation(Score=ts.anno_points(matrix.mean(axis=1), which='row'))
plot = ts.Heatmap(matrix, top_annotation=top, left_annotation=left,
                  z_score=False, cluster_rows=False, cluster_columns=False)
```

Native annotation families include simple/color/expression/boxplot, points,
lines, barplot, histogram, density, joyplot, horizon, numeric, text/textbox,
mark, block, empty, image, summary, customize, zoom/link and UpSet/oncoprint
summaries. The API reference includes actual factory and target-class signatures.
For distributions, the orientation matters: column annotations take one
observation/distribution per matrix column; row annotations take one per row.
A DataFrame retains explicit IDs. Statistical annotations use their documented
native statistics (e.g. SciPy KDE); R default estimators are not assumed equal.

Common gp keys are col, fill, lwd, fontsize, fontface, depending on the factory;
unsupported keys reject. Vectors recycle over bound original IDs/series under
that annotation's contract. Some track factories use physical mm controls in
addition to retained height/size pixel controls; inspect the named signature.
Collection gap and band size queries exclude different envelopes: annotation_size
is **band only**, not the union of bands+gaps+labels+axes. get_component boxes
provide rendered geometry when the full envelope matters.

Heatmap cell_fun receives `(j,i,x,y,w,h,sink)` in native canvas pixels, once per
cell. layer_fun receives `(jj,ii,sink,layout)` arrays of displayed zero-based
indices. post_fun receives `(plotter,sink,layout)` after the component's labels/
legends/decorations. These callbacks write native SVG-like primitives understood
by the same sinks; no plotting backend is swapped. A callback must bound its
own allocations and keep output inside the intended canvas/component.
Grouped annotation panel_fun receives a native context with IDs and panel
geometry; see the class reference. R callback signatures/closures are different.

Selection and identity helpers: subset_annotation, rename_annotations,
concat_annotations, attach_annotation, get_annotation_names/get_annotation,
resize_annotation, draw_annotation, get_color_mapping_list and legend helpers.
Use original IDs, not names after thinning/compression, to bind custom data.

## Colors, legends and composition

The native numeric heatmap defaults to `garnet`. Pass a name from
`ts.heatmap_palettes()` to `col`, or append `_r` to reverse the palette. The
five preset anchors are evenly spaced between `vmin` and `vmax` and interpolate
in CIELAB by default. Use `HeatmapConfig(cmap=...)` for a reusable configuration
or `ht_opt(cmap=...)` to set a visual default in the current context.

```python
named = ts.Heatmap(matrix, col='kingfisher', vmin=-3, vmax=3, z_score=False)
reversed_view = ts.Heatmap(matrix, col='kingfisher_r', vmin=-3, vmax=3, z_score=False)
manual = ts.colorRamp2([-3, -1, 0, 1, 3], ts.heatmap_palettes()['garnet'])
custom = ts.Heatmap(matrix, col=manual, vmin=-3, vmax=3, z_score=False)
```

See all 22 palettes on one 1,000 × 1,000 synthetic matrix with the same paired
diagonal order in the illustrated guide's Chapter 2. [Run the palette comparison](../examples/continuous_heatmap_palettes.py).

`col` also accepts a Matplotlib name, a colour sequence or a categorical mapping.
Use either `col` or the native keyword `cmap` in a constructor call. An explicit
palette takes priority over a configuration palette and then the current
context visual default.
`colorRamp2(breaks, colors, space='LAB')` saturates outside its explicit domain
and preserves the input units. `RGB` is linear-light, and `sRGB` interpolates
encoded channels. `color_space` chooses interpolation for palette names and
colour lists. A `ColorMapping` controls its own space. Categorical maps require
colours for all observed levels and use `na_col` for missing values.

```python
mapping = ts.colorRamp2([-2, 0, 5], ['blue', 'white', 'red'])
legend = ts.Legend(col_fun=mapping, at=[-2, 0, 5], title='Signal')
legend.save('legend.svg', dpi=150)
classes = ts.Legend(labels=['A', 'B'], colors=['#4477AA', '#EE6677'], title='Group')
ts.packLegend(legend, classes, direction='vertical', max_height=100).save('legends.pdf')
```

Heatmap legends use heatmap_legend_param; annotation_legend_param maps track
names to settings. Show/hide flags and four-side placements are supported.
Explicit ticks must fit the domain; they do not expand the numeric range.
Legends measure text and reject impossible packing bounds before huge rasters.

`left + right` makes aligned horizontal composition (shared row IDs), and
`top | bottom` makes vertical composition (shared column IDs). HeatmapList with
layout='independent' retains individual component presentation. Aligned groups
share measured axis geometry/names/trees and pack/deduplicate legends. They use
private views so caller matrices/annotations/order remain intact. Nested opposite
directions are not supported; compose/export groups separately. Standalone row
or column annotations can participate in lists with matching identities.

Heatmap indexing `plot[rows, columns]`, copy_all, rename_heatmap,
subset_heatmap_list, heatmap_names/get_heatmap, prepare/make_layout,
re_size, component_width/height, get_component/draw_component and decoration
helpers provide explicit object operations. Supplied trees are pruned to selected
IDs; invalid/ambiguous identities reject. SourceHeatmap ownership is different,
as described above. Body resizing is not an R total canvas constraint.

## Specialized plots and helper families

- oncoPrint accepts event strings or mapped boolean event matrices, explicit
  alteration colors, scalar/vectorized native alter_fun callbacks and per-gene/
  per-sample count bars. Percentages retain the documented original denominator
  through empty-column filtering. Keep source biological labels; this is a
  visualization of supplied alterations, not a variant caller.
- make_comb_mat/CombinationMatrix and UpSet preserve native exact/fractional/set
  measures, explicit universal/complement sets, ordering, queries and interval
  set operations. Normalize/recompute selections with the named helpers; merely
  hiding a set is not always the same mathematical operation.
- densityHeatmap/frequencyHeatmap use native SciPy statistics / explicit bin
  rules and bounded distribution work. For density heatmaps, enable
  `show_mean` or `show_quantiles` to mark sample summaries. Measurement rows
  follow descending support by default, including with explicit sample-column
  clustering. The
  worked distribution and summary plots in illustrated Chapter 10 cover KS
  clustering, histogram normalization and aligned compositions.
- Heatmap3D/bar3D use the project's own projected prism geometry and prism-count
  guard. They do not invoke another plotting package.
- Dendrogram helpers use SciPy linkage with stable leaf labels, explicit merge/
  within/between-group trees, standalone export and physical dimensions.
- Textbox/grouped-textbox helpers use measured native text, padding, wrapping
  and explicit overflow policy. Rich R gridtext markup is a limited adaptation.
- bin_genome, convert_intervals, make_interval_comb_mat and
  normalize_genomic_signals_to_bins operate on explicit intervals and assemblies.
  Default genomic coordinates are zero-based half-open unless overridden;
  one-based closed conversion is explicit. Strand and assembly mismatch rules
  matter. Use `method="coverage"` without signal values to measure the fraction
  of each window covered by the union of its intervals. Illustrated Chapter 12
  shows how to keep coverage, measured signal and strand-specific summaries aligned.

All exact current exports and signatures are in API_REFERENCE.md; retained
family contracts under validation/p02–p08 describe detailed edge cases in this
workspace. Guide examples use small data; no new benchmark is run by them.

### Illustrated Chapter 15: Signal-profile heatmaps

Chapter 15 of the illustrated User Guide contains eight runnable synthetic
examples. They cover one signal, known region
groups, an exact central crop, seeded k-means, shared scales, paired differences,
orientation alignment and ordering by peak position. Each example supplies Python
code and native PNG/SVG/PDF exports. See `SIGNAL_HEATMAP.md` in the English guide ZIP.

`prepare_signal_heatmap()` aligns region IDs and prepares the common order and
arithmetic group profiles. `SignalHeatmap()` draws one panel per signal, keeping
position columns ordered. Its `shared_color_scale` and `shared_profile_scale`
controls are independent. Optional k-means groups region-by-signal bin means.
The guide's signals are synthetic, in arbitrary units.

## Exports and notebooks

`.save(path, fmt=None)` infers SVG, PNG, PDF, JPG/JPEG, TIFF/TIF from the suffix;
fmt can select explicitly. SVG/PDF use common native geometry; numeric bodies
may be bounded raster tiles while text, axes, trees and other scene primitives
remain vector. PDF is not a promise that every matrix cell is a vector rectangle.
PNG is the native composed raster. JPEG is lossy. PNG compression0–9 changes
file encoding, not underlying numerical compression. Keep SVG/PDF for editing/
print and PNG for simple embedding.

`dpi`, physical body sizes and common measured geometry apply to exports. Native
max_canvas_pixels=20,000,000 and max_canvas_dimension=10,000 guard total raster
size. The appearance engine may reduce DPI with a warning to fit a canvas;
inspect resulting layout/DPI for publication export. Explicit label_policy='all'
keeps all labels and can require more space; default auto thins dense labels and
reports it. Long measured labels may ellipsize. Fonts vary across machines;
bundled DejaVu fallback exists when fontconfig is absent.

In a notebook, return a Heatmap as the final expression for `_repr_svg_`, or call
`ts.draw(plot)` for its SVG string. `.show()` starts a local browser server and
opens the SVG; keep the Python process alive while viewing. File export works
without a GUI/display/browser. File export and notebook SVG display use the same static native output.

### In-memory plots in RStudio

Pass an R matrix and split vectors to `tilesig.Heatmap` through `reticulate`.
Use `plot.to_matplotlib(ax=...)` to obtain the rendered RGB array in memory,
then draw it in the RStudio Plots pane with `grid::grid.raster(rgb / 255)`.
`render_backend="cpu_tiled"` can reduce preparation copies while keeping the
automatic raster block mean. Illustrated Chapter 9 includes a runnable RStudio
script and a GeneScore memory comparison for this workflow.

## GPU and thread controls

There are two independent GPU controls. `use_gpu` optionally accelerates pairwise
distances for eligible native Ward/complete routes, followed by **CPU hierarchical
merging**. `render_backend` selects the static raster path described below. GPU distances use float32;
near-ties/rounding can change branch orientation. It is not a universal speedup.

`use_gpu=False` disables attempts, True forces an eligible route, None uses the
retained heuristics (gpu_min_items5000 and n*n*d>=3e10). A failed availability
check or worker call returns control to existing CPU clustering. A successful
import alone is no longer readiness: allocation and synchronization are checked.
The worker still has CPU distance fallback after later runtime errors. A regular
successful export is therefore not proof that CUDA performed the distances.
The dedicated checker --gpu disallows that fallback during its numerical test.

The optional PCA-Ward worker path also passed an actual cuML26.10.0 check in a
separate environment, including both axes and PNG/PDF/SVG. A64x48 pipeline fixture
and512x128 tiled worker check are local correctness evidence; no speed or full-VRAM
claim follows. CPU PCA/distance fallback was prohibited during that GPU probe.
Actual CUDA runtime/driver API reported13.2; installed toolkit metadata was13.3.1.
Versions and reproduction are recorded in `validation/optional_paths_2026-11-11/REPORT.md`.
Choose CUDA-family dependencies using the [official NVIDIA installation guide](https://docs.nvidia.com/datascience/install/).

On Linux/inside a Linux environment, install a compatible CuPy build separately
and verify the driver/device. For the CUDA13 family tested on this host:

```bash
python -m pip install cupy-cuda13x
python examples/check_environment.py --gpu --out output/gpu-check
```

Match the installed driver/toolkit/platform to the current official instructions;
do not install multiple incompatible CuPy wheel variants together. The current
probe used CuPy14.2.0; this command is not a dependency lock. See [CuPy installation](https://docs.cupy.dev/en/stable/install.html).

On native Windows the existing bridge invokes WSL's Python (not native Windows
CuPy). Before opting in, set HEATMAP_WSL_PYTHON to the **actual Linux Python
executable in your WSL CUDA environment**, and optionally HEATMAP_WSL_DISTRO.
The built-in historical Python path is machine-specific and is not a portable
default. The workspace/temp paths must be accessible under the usual
/mnt/<drive> mapping. UNC/custom mount paths are not translated; use a local
mapped drive. Paths with spaces use subprocess argument arrays. The worker
protocol does not support tabs/newlines in filenames. WSL transport has **not**
been executed here. Install/verify WSL CUDA according to [NVIDIA's WSL guide](https://docs.nvidia.com/cuda/wsl-user-guide/);
its driver is provided by the Windows host. Use CPU while setting it up.

### Optional static raster acceleration

The default `render_backend='cpu'` retains the original preparation and rendering.
Two opt-in alternatives preserve numerical defaults and the native OpenCV sinks:

```python
plot = ts.Heatmap(matrix, render_backend='cuda', use_gpu=False,
                  row_cluster=False, col_cluster=False, z_score=False,
                  vmin=-2.5, vmax=2.5, rasterized=True)
plot.save('heatmap.png')
print(plot.render_report)
```

- `'cpu_tiled'`: numeric cleaning without redundant per-column conversion and,
  for uncompressed dense static native rasters, deferred row/column permutation.
  Display tiles are gathered without allocating full ordered raw/display copies.
  Preparation makes one owned C-order float32 working copy and only allocates
  the column transpose when column clustering consumes it. Disabled clustering
  and explicit column group maps avoid that additional whole-matrix copy.
- `'cuda'`: the same preparation, plus a CUDA kernel combining compact indexed
  gathering, normalization and uint8 color-index production. Only source samples
  required by bounded display tiles are uploaded. Existing palette, geometry,
  annotation paint order and PNG/PDF/SVG sinks remain in use.

Clustering, z-score, clipping, sparsity decisions and their defaults are unchanged.
Raw and normalized ordered views remain accessible; explicit NumPy conversion or
some optional statistical annotations can still allocate a whole ordered matrix.
This is not a guarantee of bounded total memory for every annotation/callback.

CUDA requires CuPy and a working local CUDA device in the Python process doing
export. This raster path does **not** use the Windows-to-WSL clustering bridge.
It has actual Linux/NVIDIA execution evidence; native Windows/macOS raster CUDA
execution is unverified, and no Apple Metal path is provided. CuPy stays optional.
A missing device/import, allocation or kernel failure warns once per export and
falls back to CPU tiles. Inspect `render_report['gpu_tiles']` and
`render_report['fallback_reason']`; successful export alone does not prove GPU use.
Reports reset each export; uploaded_bytes/max_upload_bytes describe source-tile
transfers, not total CUDA context memory or process RSS. cpu_tiles counts numeric
CPU tiles. Categorical/vector/custom-reducer paths retain CPU behavior
and record the unsupported CUDA path.

A fresh GPU context can make smaller exports slower. Compare against cpu_tiled,
not just the original CPU path: reducing host copies itself can account for most
of the gain. Cold export and already-initialized GPU timing are different cases.
See validation/gpu_raster_2026-11-11/ for pixel parity and measured evidence.
The follow-up in validation/gpu_optimization_2026-11-11/ uses new synthetic inputs:
it measures further preparation copy savings for both opt-in backends. On that
profile cpu_tiled remained faster than cold/warm CUDA. Preparation allocation
peaks fell, while lifetime host RSS stayed similar; VRAM snapshots are separate
from host RAM and are not peak measurements. No general GPU advantage is implied.

Set pool controls **before Python imports** when reproducibility/oversubscription
matters. Linux/macOS example:

```bash
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2 python examples/basic_heatmap.py output/threads2
```

PowerShell:

```powershell
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="2"
$env:MKL_NUM_THREADS="2"
$env:NUMEXPR_NUM_THREADS="2"
python examples/basic_heatmap.py output/threads2
```

OpenCV has a separate runtime control `cv2.setNumThreads(2)`. Native row/column
and within-group work can also use worker threads. A single environment variable
does not bound every thread in the process. The current Linux probes recorded
all detected pools2/NumExpr2 in the limited process; defaults were pools32 and
NumExpr16. No new global thread settings or default speed claims are installed.

## Tk GUI

The retained GUI is a **source/archive script**, not a wheel-installed command:

```bash
python -m tkinter
python workbench/scripts/heatmap_app.py
```

The first checks Tk independently. Run on an actual display, or an explicitly
provisioned virtual display for automated startup checks. DISPLAY being set is
not itself a successful GUI test. On this Linux desktop, an actual window was
created/destroyed and its widget configuration produced a native PNG.

On2026-11-11 actual Tk8.6.14/Xvfb disk-loader→native SVG checks passed for
single-cell and SCLC filtered/full modes, plus NaN cleanup and GeneSymbol/quoted
input cleanup. These used controlled parquet/TSV fixtures; original cohort files
are absent at the expected project path. A failed reload now clears loaded state
and blocks generation. Browser opening was intercepted during these automated checks.

The GUI retains its project-specific data choices/loader. It is not a generic
H5AD file browser; the historical loader expects its corresponding local input
files. For arbitrary files, use the Python examples. GUI settings share
HeatmapConfig, including explicit False/zero values and visual defaults; its
unexposed controls remain configurable through Python. The GUI's Generate action
writes a native SVG and opens it in the browser. Its dataset loader and complete
GUI workflow were not validated in this audit. Windows/macOS Tk remain
unverified. Install no plotting-engine replacement to make the GUI work.

## Troubleshooting and reproducibility

| Symptom | Check / resolution |
|---|---|
| Import fails or wrong package loaded | Use the same environment's `python -m pip`; inspect ts.__file__/__version__. Install tilesig, import tilesig. |
| pip cannot find a native dependency wheel | Check Python version, OS and CPU architecture. Use a version with supported dependency wheels; >=3.10 metadata is not proof for every runtime. Save pip logs. |
| libGL/shared-library failure on minimal Linux | Install appropriate OS runtime libraries. Do not swap rendering engines. |
| Matplotlib cache warning | Give MPLCONFIGDIR a writable directory before import; Matplotlib remains a font/color helper. |
| No module anndata / H5AD cannot open | Install the h5ad extra, check actual file/permissions and matching h5py/AnnData. |
| Memory spike despite backed=True | expr_df materializes. Use matrix_source plus SourceHeatmap, disable unsupported bounded operations, inspect memory_report and budgets. |
| MemoryError / pairwise or vote budget | Select fewer items, use retained reduced/group methods, supply a valid tree, or explicitly increase the relevant budget after assessing memory. |
| No tree despite cluster_rows=True | Native row_split/col_split None skip clustering. Request1 explicitly for a full tree. |
| Invalid correlation distance | Constant profiles produce undefined correlations; select Euclidean or provide an explicit distance rule. |
| Colors/values differ from R | Check orientation, scaling, sparse/dense moments, clipping, limits, LUT quantization, units and order. Use independent compare diagnostics; do not count signature matches as parity. |
| Annotation missing/wrong labels | Check original string IDs, axis/orientation, dimensions and explicit positional binding; do not use post-cluster positions as input IDs. |
| Text too dense/clipped | Increase physical body/canvas allowance, choose shorter labels, configure gp/maximum lengths or deliberate label policy. Check warnings and actual DPI. |
| GPU falls back | Check host device/driver and the exact Python environment, then run --gpu probe. On Windows also inspect WSL executable/distro/path mapping. |
| Tk cannot connect to display | Verify Tk installation and an actual desktop display. Ordinary exports do not need Tk. |
| Unsupported keyword | Use the actual Python signature/native config field, or inspect R_COMPATIBILITY.md. Nothing is silently accepted as full R semantics. |

For a reproducible result save input hashes/axis IDs, exact package/dependency
versions, explicit transform/cluster/seed controls, config, font family, DPI,
output hashes and environment probe report. A seed does not guarantee identical
results across numerical libraries, GPU/CPU precision or thread reductions.
Use independent reference data for scientific/numerical comparisons.

## Reference and compatibility

- [Every public callable and class method](API_REFERENCE.md)
- [Every native configuration field, defaults and units](CONFIGURATION_REFERENCE.md)
- [Current R mappings, diagnostics, tested semantics and concrete remaining gaps](R_COMPATIBILITY.md)
- [Seven confirmed limits when translating R ComplexHeatmap workflows](R_COMPLEXHEATMAP_GAPS.md)
- [Concise installation entry point](INSTALLATION.md)

The 30 November 2026 source review and targeted Python probes used R
ComplexHeatmap 2.30.0 as the reference. They covered split-tree retrieval,
annotation-only splits and vector artwork, inline text markup, KDE kernels
and weights, assembly-to-chromosome-size lookup, and colour spaces/category
alpha. The comparison gives the available TileSig workflow for each limit.
The older argument register keeps its individual evidence statuses.

The Python3.10 stack (NumPy2.2.6/SciPy1.15.3) showed float32-scale differences
against a golden fixture captured under the newer dependency stack. The archived
original engine and final engine produced exactly identical values, limits,
orders and trees **within the same3.10 stack** on that fixture. The portable
regression keeps exact IDs/topology and allows one float32 epsilon of absolute
numeric golden drift; production calculations/defaults were unchanged.


## Per-track collection borders, legends and missing colors

HeatmapAnnotation(..., border={'Group':True,'Score':False},
show_legend={'Group':False,'Score':True}, na_col='#00aa00',
annotation_name_gp={'fontfamily':'DejaVu Serif'}) applies real native drawing
controls. Maps use native track labels; vectors must match the full collection
order. Invalid names/lengths/non-Boolean values reject. Explicit NA colors
privately copy numeric mappings and preserve their class; omitted settings keep
existing custom NA policies. The native grey alias is #808080, so use hex when
matching an exact external color. Existing scalar border=False retains an
explicit track border; a per-track False map can turn it off.

pheatmap(..., annotation_legend={'RowGroup':False,'ColGroup':True}) routes the
shared mapping to row and column collections separately. width/height passed
through pheatmap are native body millimeters; use width_mm/height_mm to make
that unit explicit. R page-inch/device/silent semantics are not implied.


Use the [clustering and reduction extension interface](ALGORITHM_INTERFACE.md)
to run or bind a selected algorithm. `prepare_heatmap` and `PreparationCache`
provide opt-in reuse for supported classic numeric heatmaps. See the
[prepared-result contract and memory limits](PREPARED_CACHE.md).


Reproduction export bundles with optional retained numeric values:
[REPRODUCTION_BUNDLE.md](REPRODUCTION_BUNDLE.md).

## PNG benchmark timing

The PNG stopwatch starts with all required inputs in memory and ends when the
PNG file closes. It includes ordering, applying supplied permutations, BlockMean
whenever enabled, heatmap preparation, drawing and encoding. Comparisons use
the same input values and enabled operations in every package. Standalone
PDF and SVG measurements end at file close for the stated format.

The gallery reports this timing for [five real-data TileSig examples](https://tilesig.hcemm.eu/benchmark/real_data_ordering.csv)
with both saved and automatic orders. The [Lung samples example](https://tilesig.hcemm.eu/index.html#nsclc-multiome)
shows paired RNA and GeneScore from normal lung tissue collected away from the
tumour. The [fetal lung RNA comparison](https://tilesig.hcemm.eu/index.html#column-averaging) is a
separate workload. The 3 December 2026 run reports medians of three completed
repetitions per size and package, including computation and application of a
verified within-split Ward order at all four input resolutions.

## Synthetic benchmark

The synthetic benchmark appendix includes linear-scale Set1 plots, per-library
tables, raw CSV measurements and shared-input PNG controls for TileSig,
PyComplexHeatmap and R ComplexHeatmap. On 3 December 2026, each package
processed square float32 matrices of side 10, 100, 1,000, 2,500, 5,000 and
10,000, in input order with clustering and BlockMean disabled. Each size and
package used three fresh worker processes with the same seed-1001 input. Each
figure and table reports medians. Time covers rendering and PNG encoding from
resident input through PNG close. Peak RAM is the median of process-tree RSS
peaks sampled every 20 ms during rendering, with the input in memory. All 54
workflows completed under the 32 GiB RSS guard. See the [synthetic benchmark
appendix](https://tilesig.hcemm.eu/synthetic_benchmark/GUIDE.md) and [3 December methods](https://tilesig.hcemm.eu/synthetic_benchmark/METHODS_2026-12-03.md).

## PDF and SVG exports at 10,000 × 10,000

The raster comparison starts from the same resident 10,000 × 10,000 float32
fixture in source order. The workflow applies shared arithmetic floor-bin
BlockMean to a 2,048 × 2,048 body, draws at 72 dpi, and closes the PDF or SVG
file on local disk. Each value is the median of three fresh workers. Sampled
peak process-tree RSS covers BlockMean through file close and includes the
loaded matrix. The BlockMean column gives the median duration of that step.

| Format | Package | From loaded data to file close | BlockMean within total | Sampled peak RAM | File size |
|---|---|---:|---:|---:|---:|
| PDF | TileSig | 1.67 s | 0.37 s | 1.53 GiB | 5.33 MiB |
| PDF | PyComplexHeatmap | 1.76 s | 0.36 s | 1.45 GiB | 3.51 MiB |
| PDF | R ComplexHeatmap | 5.52 s | 0.53 s | 2.10 GiB | 6.45 MiB |
| SVG | TileSig | 0.82 s | 0.36 s | 1.53 GiB | 18.77 MiB |
| SVG | PyComplexHeatmap | 2.48 s | 0.38 s | 1.45 GiB | 10.17 MiB |
| SVG | R ComplexHeatmap | 5.81 s | 0.54 s | 2.10 GiB | 10.41 MiB |

The full-vector comparison retains all cells and uses RAM-backed output. All
three TileSig PDF, TileSig SVG and R ComplexHeatmap PDF runs finished. The
PyComplexHeatmap PDF and SVG runs and the R ComplexHeatmap SVG runs reached
the combined memory guard in all three attempts. Those rows have an observed
RSS at interruption and no completed export time or file size. The R
ComplexHeatmap PDF setting used its historical 278 s timeout with no memory
guard. See the [complete PDF and SVG comparison](https://tilesig.hcemm.eu/index.html#export-benchmark-10000).

## Ordering and dendrogram benchmark

The archived 30 November 2026 TileSig source comparison used 13 synthetic
PNG workloads and five measured subprocesses per variant on one CPU host.
From loaded data to PNG includes heatmap construction, ordering, dendrogram
preparation where enabled, layout, drawing, and PNG encoding and close.
Peak RSS is the whole-process high-water mark through the first export.
In all eight matched old–new PNG comparisons, the permutations, split
boundaries, canvas geometry and rendered files matched exactly. All eight
stayed below the investigation criteria. The time criterion requires a
median increase above both 10% and 50 ms. The peak RSS criterion requires
an increase above both 15% and 32 MiB. Four additional workloads measured
SVG or PDF as a separate first export.

The primary campaign overlapped with repository tests. The updated defaults can
add local SVD or an item tree. In a quiet follow-up,
the median PNG time for the 1,000 × 1,000 manual dual split went from 0.308 to
0.362 s. The 1,000 × 10,000 numeric column split went from 2.112 to 2.459 s,
with overlapping interquartile ranges. Both crossed the time criterion.
Peak RSS stayed below its investigation criterion.

The verification against the final source matched PNG hashes and display
geometry in all six bridge settings. On the repeated 99 × 101 unsplit case,
the final-source condition median was 77 ms higher than the frozen candidate's.
The median paired difference was 41 ms and peak RSS was about 285 MiB for
both sources. In one profiled pair, three existing `gc.collect()` calls
accounted for 55 ms of the 63 ms preparation-time difference. The report
records the startup timing and snapshot provenance.

See `ordering_benchmark/GUIDE.md` in the English guide ZIP for the benchmark
methods, figures and raw data.

