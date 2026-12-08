# TileSig — colleague quick start

**Test release:** 0.1.0.dev0 · **Import:** `tilesig` · **License:** MIT

Extract the **entire ZIP** into a writable folder before running anything.
Do not run scripts from inside the ZIP viewer. Internet access is required to
download Python dependencies. Python is not included. Use **64-bit Python 3.12**
for this test if possible; the package requires Python >=3.10.

The same pure Python wheel is shared by Windows, macOS and Linux. Pip selects
native dependency packages for your actual OS and processor. This is not an
offline installer or a standalone desktop executable.

## Windows

Install Python 3.12, including the Python launcher. Open PowerShell in the
extracted kit folder, then run:

```powershell
.\platforms\windows\install.cmd
```

The launcher tries Python 3.12, then another Python 3 installation. It creates
the kit's `.venv`, installs the **local wheel with H5AD support**, runs `pip check`
and small CPU-only tests. No activation or PowerShell execution-policy change
is needed. It does not install WSL, GPU software or system-wide packages.

Run all ten examples, or just one:

```powershell
.\.venv\Scripts\python.exe run_examples.py
.\.venv\Scripts\python.exe examples\02_annotations.py
```

Repeat the smoke test with `.\.venv\Scripts\python.exe smoke_test.py`.

## macOS

Install a native Python 3.12 interpreter. Use an ARM Python on Apple Silicon or
an Intel Python on an Intel Mac; keep dependency architectures consistent.
In Terminal, change to the extracted kit folder and run:

```bash
sh platforms/macos/install.sh
.venv/bin/python run_examples.py
```

The script prefers `python3.12` when available, otherwise `python3`. If that
points to an older interpreter, explicitly run `python3.12 install.py`.
The tests use CPU rendering; no CUDA, Metal, R or GUI installation is required.

## Linux

Install Python 3.12 and venv support using your distribution's tools.
In the extracted kit folder:

```bash
sh platforms/linux/install.sh
.venv/bin/python run_examples.py
```

Minimal Linux installations may also need OpenCV shared libraries such as
libGL/glib. Ubuntu/Debian package names may include `python3-venv`, `libgl1`
and `libglib2.0-0`; exact prerequisites depend on the distribution.
Tk is optional and is not used here.

## What to inspect and send back

After installation, open `test-results/`:

- `report.json`: OS/Python/dependency versions, pass/fail results and export hashes.
- `figures with spaces – café/`: PNG/SVG/PDF outputs. The path deliberately
  checks spaces and non-ASCII characters on your OS.
- `smoke.log`: detailed output from the synthetic smoke tests.
- `install.log`: installation details if setup fails. Inspect it for private
  package-index/proxy details before sharing; normally only the report is needed.

Please return **report.json**, your OS/CPU type, and visual observations:
Do PNGs show heatmaps? Do PDFs open with readable labels? Are annotations aligned?
Are fonts missing, names clipped or unexpected warnings shown? If something
looks wrong, include the relevant image or screenshot.

Open `test-results/figures with spaces – café/dense.svg` directly in a browser.
Inspect the static figure for readable names, correct colours and aligned
annotations. The automated report checks file generation and structure.

All supplied data are synthetic. Scripts do not read personal files, upload
reports, run scientific benchmarks or start GPU/GUI checks. Report JSON does
not include environment variables, home-directory paths or input data.

## Ten concrete examples

Run `run_examples.py` or individual scripts with the kit's `.venv` Python.
Each writes PNG, SVG and PDF to `example-output/`.

| File in examples/ | Demonstrates |
|---|---|
| `01_first_heatmap.py` | Numeric TSV input and raw-value exports |
| `02_annotations.py` | Categorical sample groups and numeric gene annotation |
| `03_clustering.py` | Full complete-linkage trees and source-ID orders |
| `04_explicit_groups.py` | Metadata-bound column splits and physical gaps |
| `05_composition.py` | Two aligned heatmaps sharing original gene IDs |
| `06_sparse_source.py` | SciPy CSR and bounded numeric rendering |
| `07_backed_h5ad.py` | Backed H5AD and lazy gene/cell selection |
| `08_oncoprint.py` | Mutation/amplification event matrix |
| `09_upset.py` | Distinct gene-set intersections from JSON |
| `10_cell_labels_and_colors.py` | pheatmap controls, colors and cell values |

`sample_data/` contains the actual numeric TSV, sample metadata, event TSV,
gene-set JSON and H5AD used above. Its README explains dimensions/orientation.
Additional original examples are in `original_examples/`. Linux-generated
reference images in `reference-previews/` help comparison; they do not establish
Windows/macOS correctness. Each selected preview is the same output format
as the corresponding example; visual differences can reflect fonts/dependencies.

## Minimal manual installation

The local wheel is used, not a similarly named public package.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install "./packages/tilesig-0.1.0.dev0-py3-none-any.whl[h5ad]"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe smoke_test.py
```

macOS/Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install './packages/tilesig-0.1.0.dev0-py3-none-any.whl[h5ad]'
.venv/bin/python -m pip check
.venv/bin/python smoke_test.py
```

To omit AnnData, pass `--base` to the platform launcher or `install.py`, then
also to `run_examples.py` and `smoke_test.py`. For optional UMAP, add `--umap`
to the installer. Pip installs the requested Python dependencies automatically.

## Your own data: first plot

Save as `my_heatmap.py` in the kit folder and run with the kit's `.venv` Python:

```python
from pathlib import Path
import pandas as pd
import tilesig as ts

# Genes/features in rows, samples/cells in columns; first column contains IDs.
matrix = pd.read_csv('sample_data/expression.tsv', sep='\t', index_col=0)
plot = ts.Heatmap(matrix, z_score=False, ordering=None,
                  row_dendrogram="none", column_dendrogram="none",
                  width=85, height=60, dpi=150, use_gpu=False)
output = Path('my-results')
output.mkdir(exist_ok=True)
for extension in ('png', 'svg', 'pdf'):
    plot.save(output / ('my-heatmap.' + extension))
```

Dimensions are body **millimetres**, not pixels. Raw values are explicitly
requested with `z_score=False`; native default normalization is retained.
For full trees, enable clustering and set `row_split=1` / `column_split=1`.
AnnData stores **cells × genes**; H5Data adapts it for the heatmap. For large
backed files, use the source path rather than dense `expr_df`; see examples 06/07.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Python not found / too old | Install Python 3.12 and invoke it explicitly. |
| macOS asks for developer tools | Check native Python architecture and availability of binary dependency wheels for your OS/Python combination. This kit does not provide compilers. |
| No matching dependency distribution | Record Python/OS/architecture and the failed package; try 64-bit Python 3.12. |
| Network/proxy/index failure | Dependencies are not bundled. Use your approved index or a separately prepared wheelhouse. |
| Permission error | Extract to a writable local folder; do not run from the ZIP viewer. |
| Wrong import | Use the kit's `.venv` Python. Correct import: `tilesig`. |
| Missing H5AD | Repeat default installation; `--base` deliberately omits it. |
| Large memory use | Use matrix_source + SourceHeatmap, a smaller view and memory_report. |
| Backed H5Data.subset copy error in the older frozen kit | Use lazy source subset as in example 07. Current development source supports guarded independent copies; the old kit is unchanged. |
| Missing Tk | These tests do not require it. See the full guide for the source GUI. |

Keep the extracted directory in place while using its `.venv`. If moving it,
recreate the environment with the installer.

## Full English documentation and citation

- [Complete English user guide](USER_GUIDE.md)
- [Public functions/classes reference](API_REFERENCE.md)
- [Configuration defaults and units](CONFIGURATION_REFERENCE.md)
- [R-style contracts and remaining differences](R_COMPATIBILITY.md)
- [Maintainer PyPI release instructions](PYPI_RELEASE.md)

The separately built colleague test kit includes browser-readable reference
documents and a copyable `CODEX_TEST_PROMPT.md`. Its source archive is in
`packages/`, with extracted sources in `source/`; run source-workflow/GUI
commands there. This GitHub source repository does not include that generated
test kit or the illustrated website. Read the [online User Guide](https://tilesig.hcemm.eu)
or download its separate complete offline ZIP.

Please cite: **TileSig contributors (2026). TileSig
(version 0.1.0.dev0) [Computer software].** Metadata is in `CITATION.cff`.
MIT permits reuse/modification/redistribution with its notice retained; the
scholarly citation request is not an extra license condition.

**Evidence boundary:** actual maintainer tests were run on Linux. Windows/macOS
launchers are prepared for colleague testing, not already validated on native
machines. This prerelease has not been published to PyPI. GPU/Tk and large-data
performance are outside this quick test.
