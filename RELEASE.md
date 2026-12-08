# TileSig 0.1.3

The default `raster_resize_mat=None` now uses an area-weighted mean when an
eligible native numeric raster with at least 1,000,000 cells is downsampled.
Each output pixel averages numeric values using the area of its overlap with
each source cell. The raster can therefore look different after an upgrade.

Use `raster_resize_mat=True` for BlockMean, `"area"` to select area-weighted
averaging explicitly, or `False` for centre sampling. Custom callables still
receive disjoint numeric bins. Use `prepare_block_summary()` for fixed
numerical summaries independent of the display resolution.

The [version-matched AI helper](releases/tilesig-ai-helper-0.1.3.zip) includes the
updated API and the User Guide chapters. Install the [published release on PyPI](https://pypi.org/project/tilesig/0.1.3/).

---

# TileSig 0.1.2

TileSig 0.1.2 added the [bioRxiv DOI](https://doi.org/10.64898/2026.12.03.771100)
and selected `python3` on PATH as the portable WSL interpreter default.
Published from [source commit 9250802](https://github.com/HCEMM/TileSig/commit/925080271e921e33b362d2913eae4872d8cc85d1)
through GitHub Actions.
[TileSig 0.1.2 on PyPI](https://pypi.org/project/tilesig/0.1.2/).

---

# TileSig 0.1.1

This release removes an editorial author-order note from the package description.

Authors: Bence Gatyas, Kolos Nemes, Lorinc S. Pongor.
Contact: lorinc.pongor@hcemm.eu. License: MIT.
Homepage and User Guide: <https://tilesig.hcemm.eu>.

All 89 runtime module paths are retained. Relative to `0.1.0.dev1`, 88 modules
are byte-identical; only `_version.py` changes its version string. Dependencies,
extras, plotting behaviour and numerical defaults are unchanged.

The API-only PyPI distributions retain their existing scope. Examples, figure
sources, documentation and the build-matched AI helper are supplied separately
in GitHub. The website is hosted separately.

Published on PyPI from frozen source commit
[`cab6ae18e5ab8929f93bb647e5bc9ea8c2ab5e4f`](https://github.com/HCEMM/TileSig/commit/cab6ae18e5ab8929f93bb647e5bc9ea8c2ab5e4f),
using [GitHub Actions run 46977374406](https://github.com/HCEMM/TileSig/actions/runs/46977374406).
[TileSig 0.1.1 on PyPI](https://pypi.org/project/tilesig/0.1.1/).

The public metadata and both downloaded artifacts were verified. The corrected
package description contains the author names without the editorial note.
All 89 runtime module paths and bytes in the public wheel match the release
source. The downloaded wheel and sdist passed the exact API-only payload audit
and strict Twine check.

---

# TileSig 0.1.0.dev1

Development prerelease correcting package metadata for `pip show`:

```text
Home-page: https://tilesig.hcemm.eu
Author: Bence Gatyas, Kolos Nemes, Lorinc S. Pongor
Author-email: lorinc.pongor@hcemm.eu
License: MIT
```

The 89 runtime module paths are preserved. Compared with dev0, 88 Python files
are byte-identical; only `_version.py` changes its version string. Dependencies,
extras, full MIT license text and numerical defaults remain unchanged.
The source archive now retains `setup.cfg` as required packaging metadata.
The GitHub AI helper is refreshed for this exact build; it remains outside PyPI.

The release workflow builds from its frozen source commit, checks the exact
API-only payload and installed wheel, and publishes through the existing
Trusted Publisher. Publication verification is recorded after that run.

---

# Previous release: TileSig 0.1.0.dev0

**Published and verified on 2 December 2026:**
[TileSig 0.1.0.dev0 on PyPI](https://pypi.org/project/tilesig/0.1.0.dev0/).

```bash
python -m pip install "tilesig==0.1.0.dev0"
```

This development prerelease was built from frozen source commit
[`b7f566a6af2f8f0580310d9e67d8a2f2547d5216`](https://github.com/HCEMM/TileSig/commit/b7f566a6af2f8f0580310d9e67d8a2f2547d5216)
by [GitHub Actions run 46890504882](https://github.com/HCEMM/TileSig/actions/runs/46890504882).
Later repository documentation updates are separate from the published source.

The public wheel and source archive match the successful CI artifacts. A fresh
PyPI installation, `pip check`, PNG/SVG/PDF smoke outputs and byte-for-byte parity
of all 89 API modules passed on Linux/Python 3.12. Python >=3.10 is declared;
native Windows/macOS instructions and the
[platform smoke test workflow template](tools/tilesig-platform-smoke.yml) are
available in the repository.

## Distribution scope

- **PyPI wheel and source distribution:** the TileSig API, required packaging
  metadata, a short project description and the MIT license only.
- **GitHub repository:** implementation, tests, runnable examples,
  research figure sources, AI helper, reference documentation and build tools.
- **Illustrated User Guide:** hosted separately at https://tilesig.hcemm.eu.

The 89 runtime modules and numerical defaults are preserved. The PyPI source
archive contains the API and packaging metadata.

Versions on PyPI retain their published wheel and source archive. See the [package build instructions](docs/PYPI_RELEASE.md).
