> Bundled User Guide text: Chapter 1, Introduction and installation. Original: `INTRODUCTION.md`; website target: `index.html#chapter-1`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# 1 Introduction

**TileSig creates annotated heatmaps and aligned multi-panel figures in Python.**

TileSig brings a matrix, its row and column structure, and the information that explains it into one figure. Use it to explore patterns, compare groups and assemble annotated heatmaps with consistent ordering, colours and legends. It is an independent Python package with its own native rendering engine, designed for fast rendering and efficient memory use.

**Working in RStudio or Seurat? You can use TileSig's Python API from R through reticulate.** Full R compatibility is under development. Keep data loading, Seurat processing and sample annotations in R, then pass the expression matrix to TileSig for split heatmaps, ordering, annotations and PNG, PDF or SVG export. The current workflow calls TileSig in a selected Python environment. Chapter 16 includes a Seurat PBMC example (Guide target: `index.html#development-16-2-1`) and a bulk RNA-seq example starting from R data.frames (Guide target: `index.html#development-16-2-6`), with full code, real data and the resulting figures.

This guide starts with installation and a first figure, then develops complete examples. The examples cover both general matrix visualisation and scientific applications; rows and columns can represent any labelled entities, not only genes and cells.

## 1.1 What is a complex heatmap?

A heatmap encodes matrix values as colours. The order of rows and columns helps reveal patterns, and group splits make it easier to compare subsets. Annotations add context to the rows and columns. A clear colour scale, legible legends and consistent spacing make the figure easier to read and help readers compare aligned panels. A layout that combines several of these elements can be described as a *complex heatmap*.

For example, a matrix of measurements can sit beside a second matrix with the same rows, while coloured tracks identify sample groups and small plots describe row-level distributions.

TileSig provides numeric and categorical heatmaps, continuous and discrete colour mappings, missing-value colours, row and column ordering, hierarchical clustering and explicit group splits. Annotation tracks can carry categories, numbers, text, points, lines, bars, distributions and images. Aligned heatmap lists share the appropriate axis while retaining panel-specific scales and legends.

More specialised interfaces include dot/bubble heatmaps, oncoPrint, UpSet plots and signal-profile heatmaps. Optional single-cell workflows support AnnData/H5AD inputs, group summaries and graph clustering. Matrix-source interfaces provide explicit paths for sparse and disk-backed inputs. Their data-access and memory behaviour depend on the chosen interface; loading an arbitrary large matrix through the basic `Heatmap` call does not automatically select a bounded-memory workflow.

Figures can be saved as PNG, SVG and PDF. PNG is convenient for previews and slides; SVG and PDF suit scalable output. Rasterised heatmap bodies may be embedded in vector documents, depending on the selected rendering settings.

## 1.2 Speed and memory efficiency

TileSig is designed to make large annotated matrices practical to explore and export. Its native rendering and matrix-access workflows provide control over preparation, display resolution and memory use.

The December 3, 2026 benchmark compares CPU export time and peak memory for synthetic matrices and fetal lung RNA. The charts and tables report the median of three technical runs per setting. The methods document the frozen software versions, timing boundaries and memory measurements. Synthetic benchmark (Guide target: `index.html#synthetic-benchmark`) · Fetal lung RNA benchmark (Guide target: `index.html#column-averaging`) · Benchmark methods and data (Guide target: `synthetic_benchmark/METHODS_2026-12-03.md`)

## 1.3 Package names and requirements

| Item | Name or requirement |
|---|---|
| Package | TileSig |
| Current release | `0.1.3` |
| Distribution | `tilesig` |
| Python import | `import tilesig as ts` |
| Python requirement | Python 3.10 or later |
| Basic rendering | CPU; no GPU required |
| Licence | MIT |

This chapter and the matching AI helper target **TileSig 0.1.3**.
When an eligible numeric raster is reduced, TileSig now uses area-weighted means
by default. Set `raster_resize_mat=True` to reproduce the previous BlockMean
behaviour. Raster reduction options (Guide target: `index.html#ch2-2-8-choose-how-much-detail-reaches-the-output`)

The package metadata includes the [bioRxiv preprint DOI](https://doi.org/10.64898/2026.12.03.771100).

**Authors:** Bence Gatyas, Kolos Nemes, Lorinc S. Pongor.
**Contact:** [lorinc.pongor@hcemm.eu](mailto:lorinc.pongor@hcemm.eu).

TileSig targets Linux, macOS and Windows. Choose a Python version with compatible dependency wheels for your operating system and processor. Python 3.12 is the starting point used in this guide. Linux has recorded runtime checks, and the colleague kit includes prepared procedures for native Windows and macOS.

## 1.4 Create a Python environment

Use a separate environment for your project. Run the following commands in a terminal, not at the Python `>>>` prompt.

**Linux and macOS:**

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

**Windows Command Prompt:**

```bat
py --version
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
```

In Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead. If local policy prevents activation, use `.venv\Scripts\python.exe -m pip` in place of `python -m pip`; activation is a convenience, not a requirement. If `python3` or `py` selects a version older than 3.10, choose an installed supported interpreter when creating the environment, for example `python3.12` or `py -3.12`.

The remaining commands assume this environment is active. Internet access is needed to download dependencies unless suitable local packages are already available. Viewing this HTML guide and its bundled figures does not require a Python installation.

## 1.5 Install from PyPI

Install TileSig 0.1.3 in the activated environment. For a local wheel or a source checkout, see Section 1.6.

```bash
python -m pip install --upgrade "tilesig==0.1.3"
```

To include prereleases when selecting a version, use the following command.

```bash
python -m pip install --upgrade --pre tilesig
```

Optional dependency groups select extra workflows. They do not change the Python import name.

| Extra | Intended use | Installation |
|---|---|---|
| `h5ad` | AnnData and H5AD inputs | `python -m pip install "tilesig[h5ad]==0.1.3"` |
| `single-cell` | AnnData plus CPU Leiden/Louvain dependencies | `python -m pip install "tilesig[single-cell]==0.1.3"` |
| `umap` | Optional UMAP embedding | `python -m pip install "tilesig[umap]==0.1.3"` |
| `dev` | Contributor build and test tools | `python -m pip install "tilesig[dev]==0.1.3"` |

Combine extras with `python -m pip install "tilesig[single-cell,umap]==0.1.3"`. Pip installs the declared dependencies automatically. CUDA/CuPy and the operating system's Tk support have separate setup requirements. The example below uses CPU rendering.

## 1.6 GitHub, source and local wheel installation

**GitHub:** [HCEMM/TileSig](https://github.com/HCEMM/TileSig) provides the source code, release history and issue tracker. The repository is private; access is granted by its maintainers. For regular use, install from PyPI as shown in Section 1.5.

**From source:** download or clone the project source from GitHub, or extract a source archive. Open a terminal in the directory containing `pyproject.toml`, activate your environment and run:

```bash
python -m pip install .
```

For optional H5AD inputs, use `python -m pip install ".[h5ad]"`; for the single-cell graph workflows, use `python -m pip install ".[single-cell]"`. Contributors can use `python -m pip install -e ".[dev,h5ad]"` to keep imports connected to the working source tree.

**From a local wheel:** use the actual filename and path of the downloaded wheel. Replace the example filename below with the wheel for your chosen release:

```bash
python -m pip install "/path/to/tilesig-VERSION-py3-none-any.whl"
```

For AnnData, add the extra after the filename inside the quotes, for example
`"/path/to/tilesig-VERSION-py3-none-any.whl[h5ad]"`.
The English User Guide ZIP includes the examples and their outputs. Install TileSig from PyPI or use one of the alternatives above before running them.

## 1.7 Check the installation

```bash
python -m pip check
python -m pip show tilesig
python -c "import tilesig as ts; print(ts.__version__); print(ts.__file__)"
```

For this release, `pip show tilesig` includes the following metadata:

```text
Version: 0.1.3
Home-page: https://tilesig.hcemm.eu
Author: Bence Gatyas, Kolos Nemes, Lorinc S. Pongor
Author-email: lorinc.pongor@hcemm.eu
License: MIT
```

The `pip check` command checks declared dependency compatibility. The final command confirms that the library imports and prints its version and location. A regular wheel installation normally points into the environment's `site-packages`; an editable installation points to your source tree. These checks do not replace rendering a first figure.

## 1.8 Your first heatmap

Save the following code as `first_heatmap.py`, then run `python first_heatmap.py` in the same environment. It creates a small, fully specified matrix and saves all three output formats in `heatmap-output`.

```python
from pathlib import Path
import pandas as pd
import tilesig as ts

values = pd.DataFrame(
    [[-2, -1, 0, 1, 2],
     [2, 1, 0, -1, -2],
     [-1, 0, 2, 0, -1],
     [0, 1, -1, 2, 0]],
    index=["Feature A", "Feature B", "Feature C", "Feature D"],
    columns=["Sample 1", "Sample 2", "Sample 3", "Sample 4", "Sample 5"],
    dtype=float,
)
colours = ts.colorRamp2([-2, 0, 2], ["#2166ac", "#ffffff", "#b2182b"])
plot = ts.Heatmap(
    values, name="Value", col=colours,
    z_score=False, ordering=None,
    row_dendrogram="none", column_dendrogram="none",
    width=90, height=55, dpi=160, use_gpu=False,
)
output = Path("heatmap-output")
output.mkdir(parents=True, exist_ok=True)
for extension in ("png", "svg", "pdf"):
    plot.save(output / f"first_heatmap.{extension}")
```

First heatmap: four features and five samples (Guide figure: `assets/01_first_heatmap.png`)

Download the complete Python example (Guide target: `code/01_first_heatmap.py`) · PNG (Guide target: `assets/01_first_heatmap.png`) · SVG (Guide target: `assets/01_first_heatmap.svg`) · PDF (Guide target: `assets/01_first_heatmap.pdf`)

The example preserves the supplied row and column order and displays the original values. `z_score=False` is explicit because the native interface normally applies row z-scoring. The fixed colour mapping assigns blue to −2, white to 0 and red to +2. `width` and `height` give the heatmap body's dimensions in millimetres; labels and legends add to the complete canvas. `dpi` controls raster resolution. Later chapters introduce clustering, group splits and annotations without making those decisions part of an installation check.

## 1.9 Common installation questions

- **“No matching distribution found.”** Check the package name, the Python version shown by `python --version` and the package index used by pip. For errors naming a dependency, check its platform and Python requirements.
- **“No module named tilesig.”** Install TileSig with the same interpreter you use to run the example. Rerun the import check in Section 1.7.
- **H5AD or graph-clustering dependencies are missing.** Install `python -m pip install "tilesig[h5ad]==0.1.3"` or `python -m pip install "tilesig[single-cell]==0.1.3"` in the same environment. Section 1.6 gives the source and local-wheel alternatives.
- **The terminal example works but a notebook cannot import the package.** Select the notebook kernel that uses the environment where you installed it, then restart that kernel after installation.
- **An example cannot find a function.** Check the installed version in Section 1.7. Run `python -m pip install --upgrade tilesig` in the same environment, or install the version matching the example.
- **Do I need a GPU or a desktop window?** No. The example writes files on the CPU and does not open a GUI. Optional GPU and Tk workflows have separate setup requirements.

## 1.10 Continue through the guide

Chapter 2: Build and control a heatmap (Guide target: `index.html#chapter-2`) introduces colours, labels, ordering, clustering, splits and export dimensions. Continue with annotation tracks in Chapter 3, aligned heatmaps in Chapter 4 and legends in Chapter 5. The running guide (Guide target: `RUNNING.md`) explains how to execute the bundled examples.

Use the searchable API reference (Guide target: `index.html#api-reference`) to look up functions, methods, parameters and defaults. The R ComplexHeatmap comparison (Guide target: `R_COMPATIBILITY.md`) maps common R workflows to Python calls and records differences in ordering, annotations, composition and graphics devices.

## 1.11 TileSig AI helper

Use the **TileSig 0.1.3** helper archive supplied with this build. The helper includes
all 16 User Guide chapters and an API catalog generated from the same 89
Python modules as the matching TileSig wheel. Run `doctor --json` from the pack
when you need to verify that the installed library matches this build.

> **Choose how to share the TileSig helper.**
>
> **In a chat**, attach the standalone Markdown guide with its numbered contents list or paste its full text. **With a coding assistant that can read files**, extract the helper ZIP and point it to `tilesig/SKILL.md`. Read the skill instructions (Guide target: `ai/SKILL.md`)
>
> The full ZIP includes the text of all 16 User Guide chapters and a numbered section index, plus the build-specific API catalog, runnable recipes and local lookup commands. Browse the chapter index (Guide target: `ai/references/user-guide.md`)
>
> **Download AI helper ZIP (Guide target: `tilesig-ai-helper.zip`)** · **AI guide for chat (Guide target: `ai/TILESIG_AI_GUIDE.md`)**

Point to a chapter, section, example or figure by name. You can also share the guide URL with its `#anchor`. If the assistant cannot open the section or see the figure, attach it or paste the relevant excerpt. Describe your matrix orientation and axis IDs, metadata keys, split groups, value scale and export format. You can describe the result in plain language.

**Prompts to try**

- “Use TileSig guide §2.3.2. Apply my supplied row linkage using the gene IDs in the order used to build it. Keep my values and export SVG.” Hierarchies and external clustering (Guide target: `index.html#ch2-2-3-2-hierarchies-and-external-clustering`)
- “Use TileSig guide §3.1. Join `sample_metadata.tsv` by `sample_id`, add a top annotation for `cohort`, keep my existing splits and export PDF.” Attach metadata to the correct axis (Guide target: `index.html#ch3-3-1-attach-metadata-to-the-correct-axis`)
- “Use TileSig guide §16.3. Adapt my script to a Jupyter notebook that saves the native PNG and then displays that file inline.” Jupyter notebook (Guide target: `index.html#development-16-3`)

TileSig is licensed under MIT. The source repository includes `LICENSE` and `CITATION.cff`. For research using TileSig, cite the [bioRxiv preprint](https://doi.org/10.64898/2026.12.03.771100) and report the software version or development snapshot used. Copy the BibTeX citation (Guide target: `index.html#please-cite`)

Installation syntax follows the [pip user guide](https://pip.pypa.io/en/stable/user_guide/).
