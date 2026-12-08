# Look up the installed TileSig API

Run these commands from the pack directory where `SKILL.md`, `api.json`, and `scripts/` are siblings. The script also works when invoked by its full path from elsewhere. API and recipe queries use only the standard library and the supplied JSON catalogs. Use Python 3.10 or later.

```bash
python scripts/tilesig_help.py lookup Heatmap
python scripts/tilesig_help.py lookup Heatmap.save --json
python scripts/tilesig_help.py lookup HeatmapConfig --json
python scripts/tilesig_help.py search "matrix source" --limit 5
python scripts/tilesig_help.py recipes
python scripts/tilesig_help.py recipe fixed_summary
python scripts/tilesig_help.py verify --json
python scripts/tilesig_help.py doctor --json
```

`lookup` accepts exact public export names, aliases, and documented class methods and properties, including inherited members. `HeatmapConfig` exposes the factory configuration fields. For an alias or a `**kwargs` call, read the canonical target and the forwarded parameters in the result. Choose one spelling per option. Factory defaults can resolve through layout or global options, so use the documented conditions alongside the displayed default.

`search` returns relevant inventory entries, and `recipe` displays source code and metadata. Run a chosen recipe separately in an environment with TileSig and its listed requirements. Each accepts an output directory.

`verify` compares listed files with `manifest.json` without executing them. `doctor` imports TileSig in the active environment and compares its version and Python module fingerprint with the catalog. A matching version can have a different fingerprint. For an unmatched build, resolve the public call against that environment's installed code before relying on pack-specific behavior. Neither command installs software or uses the network.

With no Python access, read [api.json](../api.json), [recipes.json](../recipes.json), or the specific recipe in a text-capable client. The [standalone guide](../TILESIG_AI_GUIDE.md) includes examples that need no companion file for reading or adaptation.
