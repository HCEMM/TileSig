# Test TileSig on native Windows or macOS

Test the supplied TileSig development release on the native computer available to you. The requested targets are 64-bit Windows on x86-64, macOS on Apple Silicon with ARM64 Python, and macOS on Intel with x86-64 Python. Run the checks on each target you actually have. Mark the other targets **NOT RUN** and give the reason. Identify WSL, a container, or a process running under Rosetta explicitly if you encounter one. A result from one of those environments does not fill a native target row.

The ZIP contains `START_HERE.html`, an offline User Guide and API reference at `user-guide/index.html`, a local wheel and source distribution under `packages/`, `install.py`, `smoke_test.py`, `run_examples.py`, and ten small examples with synthetic inputs. Use Python 3.12 if available. The supported Python floor in the package metadata is 3.10. Keep the tests local and CPU-only. Use the bundled artifacts for TileSig and regular dependency downloads as needed. Keep all work within writable kit copies and their virtual environments. This assignment ends with a local test report. Leave publishing, uploads, system-wide changes, GPU work, and performance benchmarks outside its scope.

## Record the test environment

Record the OS and its exact version or build, host CPU architecture, Python version and process architecture, and the wheel and source distribution filenames and SHA-256 values. Note virtualization or translation if relevant. On macOS, use `sw_vers` for the OS version and check whether `sysctl -in sysctl.proc_translated` returns `1`. On Windows, use the OS build shown in Settings or reported by the OS. The following command is useful with the Python interpreter that will create the virtual environments. Use `py -3.12` or `python3.12` in place of `python` as appropriate.

```text
python -c "import platform, struct, sys, sysconfig; print(platform.platform()); print(platform.machine(), sysconfig.get_platform(), struct.calcsize('P') * 8); print(sys.version)"
```

## Install and run the kit

Make three fresh extractions named `wheel-base`, `wheel-h5ad`, and `sdist-base`. Run each block from the root of its own extraction. The installers and scripts write `test-results/` and `example-output/` relative to the kit, so separate copies also keep the evidence separate. Use a clean shell and the virtual environment's Python for checks. If the launcher name below differs on your computer, use the available native interpreter and record the actual version.

### Windows PowerShell

In `wheel-base`:

```powershell
py -3.12 install.py --base
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe run_examples.py --base
```

In `wheel-h5ad`:

```powershell
py -3.12 install.py
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe run_examples.py
.\.venv\Scripts\python.exe user-guide\code\01_first_heatmap.py
```

In `sdist-base`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir ".\packages\tilesig-0.1.0.dev0.tar.gz"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe smoke_test.py --base
.\.venv\Scripts\python.exe run_examples.py --base
```

### macOS Terminal

In `wheel-base`:

```bash
python3.12 install.py --base
.venv/bin/python -m pip check
.venv/bin/python run_examples.py --base
```

In `wheel-h5ad`:

```bash
python3.12 install.py
.venv/bin/python -m pip check
.venv/bin/python run_examples.py
.venv/bin/python user-guide/code/01_first_heatmap.py
```

In `sdist-base`:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-cache-dir './packages/tilesig-0.1.0.dev0.tar.gz'
.venv/bin/python -m pip check
.venv/bin/python smoke_test.py --base
.venv/bin/python run_examples.py --base
```

If the supplied source distribution filename differs, substitute the exact local filename from `packages/`. `install.py` installs the local wheel and runs the smoke test automatically. Base mode skips the optional backed H5AD check and example 07 by design. In the H5AD environment, check that the `backed_h5ad` smoke entry passed and example 07 produced an export. If an example fails, preserve its output. The example runner stops on the first failure, so run any remaining scripts individually in the same environment if possible and record each outcome.

For each environment, check installed-package provenance using its Python interpreter and `-I -c "import importlib.metadata as m; import tilesig as ts; print(ts.__version__, m.version('tilesig')); print(ts.__file__)"`. The reported versions should agree, and `ts.__file__` should resolve inside that environment's `site-packages`. Record the evidence with personal directory components redacted. Record whether `pip check` succeeded and retain the first useful error if an install, import, or dependency check fails.

For an additional single-cell check, use a fresh extraction and run
`install.py --single-cell` with the same native Python launcher. The profile
includes backed H5AD and runs small Leiden and Louvain graph checks. Report
this profile separately from the H5AD-only run.

## Check the offline guide and exports

Open `START_HERE.html` directly from the extracted folder in a browser. Follow its relative link to `user-guide/index.html`, then find the first heatmap example and the API reference entry for `Heatmap`. Check that chapter links and API anchors scroll to the intended content, a local image opens, and a downloadable example link resolves. Verify that local `href` and `src` paths in the two HTML pages resolve from the extracted tree. Prefer checking all local paths and fragment targets programmatically, and say how many you checked. The guide is a static documentation site. Its local pages, images and code should load through `file:` without a server or internet access. Treat any external reference links separately.

The guide's `01_first_heatmap.py` should write `first_heatmap.png`, `first_heatmap.svg`, and `first_heatmap.pdf` under `heatmap-output/`. Also open the smoke test's `dense.png`, `dense.svg` and `annotated.pdf` under `test-results/figures with spaces – café/`. Look for readable labels, expected colours, aligned annotations, legible Unicode and clipping or blank output. Inspect at least one example export, preferably the optional backed H5AD output when it ran. Automated checks establish file structure and presence. If a browser or PDF viewer is unavailable, record the corresponding visual checks as **NOT RUN** and describe the structural checks you could perform.

## Report results

Return one Markdown report for each host tested. List all three target architectures in the summary and use **PASS**, **FAIL**, or **NOT RUN** for each check. Give the exact command and concise reason or evidence for each failure or unrun step. A base environment can pass with the expected H5AD skip. Keep a failure distinct from a later successful retry and record what changed.

| Check | Status | Evidence or reason |
| --- | --- | --- |
| Wheel base install, package provenance and `pip check` | | |
| Wheel base smoke and nine examples | | |
| Wheel with H5AD install, package provenance and `pip check` | | |
| Wheel with H5AD smoke and ten examples | | |
| Source distribution build/install, package provenance and `pip check` | | |
| Source distribution base smoke and nine examples | | |
| Offline guide links, images, downloads and API anchors | | |
| Guide example PNG, SVG and PDF export | | |
| Visual inspection of smoke and example exports | | |

Include each environment's `test-results/report.json` and list the names of representative output files. Keep the three results directories separate. Include a concise log excerpt or screenshot when it explains a finding. Review any material before sharing for home-directory paths, usernames, private index or proxy details, tokens, and unrelated data. Limit compatibility claims to the exact OS, architecture, Python version and checks you observed.
