# TileSig release validation · 2026-12-01

Version: **0.1.0.dev0**, a development prerelease. This delivery prepares files
for publication; no GitHub, TestPyPI or PyPI upload was performed.

## Checks performed

- Fresh PEP 517 build: sdist followed by a wheel built from that sdist.
- `twine check --strict`: wheel and sdist both passed.
- All 89 runtime Python modules match the current implementation byte for byte.
- Independently built direct wheel and sdist-built wheel have identical member
  names and file contents, including metadata and license.
- Fresh isolated Linux x86_64 / CPython 3.12.3 environment: wheel plus `h5ad`
  dependencies installed from the package index; `pip check` passed.
- Installed-package smoke tests: imports, SVG rasterization, PNG/SVG/PDF export,
  Unicode/spaced paths, CPU clustering, annotations, sparse sources and backed
  H5AD passed. Optional single-cell graph clustering was skipped in this profile.
- All ten existing release-kit examples ran successfully in that environment.
- The first collected User Guide example exported PNG, SVG and PDF from an
  unrelated working directory using the installed package.
- 62 existing targeted packaging, documentation and AI-helper tests passed.
  This is a focused suite, not a new complete scientific/regression benchmark.
- AI helper manifest verified; `doctor --json` matched the installed version
  and all 89 module hashes. The helper includes the text of 16 guide chapters.
- 416 collected figure source/evidence files match their original source hashes;
  327 are User Guide example files. The manuscript collection includes 51
  Python scripts plus R/shell sources, notes, configs and selected measurements.
- All 375 collected figure Python scripts passed syntax parsing.
- Distribution paths, required documentation, license, public guide URLs,
  archive structure and absence of top-level development evidence were checked.
- No collected repository file exceeds GitHub's 100 MB per-file threshold.

The runtime API, renderer and numerical defaults were preserved. One stale
chapter-text test assertion was updated to match the current wording. The
archive exclusion test now distinguishes top-level development evidence from
curated manuscript evidence stored under `figures/`.

## Scope and reproducibility

Native Windows/macOS execution and the full optional graph/GPU/GUI stack were
not tested in this delivery. The included GitHub workflow can run native
Windows/macOS smoke checks. PyPI account/project ownership is checked by the
uploader when publishing; local metadata validation does not establish it.

Scientific analyses and timing measurements were not rerun. Manuscript scripts
need the external data, prepared intermediates and environment described in
`figures/README.md` and the original adjacent README files. Large biological
inputs, NAS data and generated manuscript PDF/SVG panels are excluded.

`artifact-audit.json` records final wheel/sdist hashes and byte counts.
`SHA256SUMS.txt` in each delivery folder covers its delivered files. The runtime
dependency list records the fresh installation used here; it does not pin the
package's declared dependency ranges.

Packaging reference: [Python Packaging User Guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/).
