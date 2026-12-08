# TileSig distributions

TileSig 0.1.3 is available from [PyPI](https://pypi.org/project/tilesig/0.1.3/).
The distribution and Python import name are both `tilesig`. The [release notes](../RELEASE.md)
describe the automatic area-weighted raster reducer and the explicit BlockMean setting.

```bash
python -m pip install "tilesig==0.1.3"
python -m pip check
python -c "import tilesig; print(tilesig.__version__)"
```

## Build and validate from source

From the repository root with an empty `dist/` directory, build the wheel and source archive.

```bash
python -m pip install build twine
python -m build
python tools/verify_pypi_api.py --dist dist
python -m twine check --strict dist/*
```

The verifier checks the file allowlist, all 89 API modules, and wheel `RECORD` hashes.
Install the resulting wheel in a separate environment, run `python -m pip check`,
and run `python release/test_kit/smoke_test.py --base`.

## Package contents

The wheel contains the API modules and distribution metadata and license. The
source archive also contains the files required to build the package. The public
0.1.3 GitHub source uses `src/tilesig` for the same runtime files. The [examples](../examples/),
[figure code](../figures/README.md), [AI helper](AI_ASSISTANT.md) and documentation
are available from the GitHub source or the [illustrated User Guide](https://tilesig.hcemm.eu).
