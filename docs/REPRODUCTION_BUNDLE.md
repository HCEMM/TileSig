# Reproduction export bundles

`export_bundle` puts native images and their reproduction records into one ZIP.
`verify_bundle` checks its inventory, file sizes and SHA256 checksums without
extracting files, loading arrays, importing callbacks or executing code.
The existing renderer, numerical defaults and normal `.save()` are unchanged.

```python
import tilesig as ts

plot = ts.Heatmap(expression, row_split=3, col_split=4, random_state=17)
ts.export_bundle(plot, "result.zip")
manifest = ts.verify_bundle("result.zip")
assert manifest["integrity_verified"]
```

The default formats are PNG, PDF and SVG. The exporter uses the existing native
save paths and prepared-plot lifetime, so multiple formats do not refit a prepared
plot. This is not a new cache or invalidation contract: construct a fresh plot
when changing scientific input/preparation settings. For a SourceHeatmap, its
input must remain open and stable until export finishes.

## Public signatures

```python
export_bundle(plot, path, *, formats=("png", "pdf", "svg"),
              include_data=False, max_data_bytes=256*1024**2,
              max_metadata_bytes=32*1024**2, source_metadata=None,
              overwrite=False) -> pathlib.Path

verify_bundle(path, *, max_bytes=1024**3, max_members=10000) -> dict
```

`plot` accepts ClusterMapPlotter, Heatmap, DotHeatmap, SourceHeatmap and
HeatmapList. `path` ends in `.zip`. `formats` is a nonempty sequence of unique
`png`, `pdf`, `svg` names. `source_metadata` is an optional finite JSON dictionary
for user-supplied dataset/accession identifiers, provenance and preprocessing.
These are recorded claims, not an independent validation of a dataset.

```python
ts.export_bundle(plot, "result-with-values.zip", formats=("png", "svg"),
                 include_data=True,
                 source_metadata={"dataset": "example-cohort",
                                  "preprocessing": "provided by caller"})
```

No overwrite occurs by default. Argument/existing-target errors are checked
before preparation. Work is staged beside the destination and the finished ZIP
is published atomically. A failure leaves no partial new bundle and preserves
an existing one. Explicit `overwrite=True` replaces only after success. Atomic
no-clobber publication uses a same-filesystem hardlink; a filesystem without
hardlink support reports its error. No background process or network is used.

## Contents and meanings

| File | Meaning |
|---|---|
| `manifest.json` | Schema version 1; panel inventory, reproduction conditions, every other member's byte count and SHA256 |
| `README.md` | Inspection, data-loading and reconstruction requirements |
| `images/heatmap.png`, `.pdf`, `.svg` | Selected native outputs |
| `versions.json` | Python/platform, installed package versions and library module SHA256 values; installed does not imply executed |
| `resources.json` | Export-scope timing, per-format native render/fallback and existing memory reports, numeric payload estimate when requested, limited thread environment |
| `panels/0000/config.json` | All 112 factory defaults, supplied config/visual options, actual resolved fields, runtime controls, font resolution, geometry and annotation descriptors |
| `panels/0000/order.json` | Cleaned source IDs, actual display IDs, source-position mapping where complete, group labels and breaks; lossy compression explicit |
| `panels/0000/palette.json` | Actual 256 RGB lookup entries, native range/index rule, categorical codes/colours/labels and separate dot-size settings |
| `panels/0000/transforms.json` | Existing cleaning/fill, chosen sparse statistics and ddof, normalization, clipping/range, compression/reversal and R/raster controls |
| `panels/0000/algorithms.json` | Point-4 result identity, source-bound groups/order/full retained linkage, seed, parameters and execution reports; explicit compression unavailability |
| `panels/0000/source.json` | Input IDs, source kind/provenance, retained/display shapes, input permutation and caller metadata |
| `panels/0000/data/*.npy` | Optional numeric payloads described below |

A composition uses numbered panel directories, regardless of duplicate names.
Display order/geometry and displayed group labels come from actual aligned
composition views; component scientific labels and algorithm order are recorded
separately. Registered-runner binding arguments and passive callable identity are
recorded independently of whatever parameters its result reports. Lossy compression does not manufacture a
full source permutation or falsely label a selected display name as an aggregate's
complete membership. Legacy z-score colour range uses its actual symmetric limit.

## Explicit numeric inclusion and memory

Data are omitted by default. There is no hidden matrix scan, external file hash,
full backed load or original-dataset content fingerprint for provenance alone.
Native rendering itself still reads the values it needs, under existing limits.

With `include_data=True`, each panel saves:

- `retained_numeric.npy`: retained cleaned pre-transform numeric values in the
  cleaned source-ID order from `order.json`;
- `display_values.npy`: transformed/displayed values in display-ID order;
- `dot_sizes.npy`: displayed size values for a DotHeatmap, in the same order.

Arrays use non-object numeric NPY with their retained dtype. Use
`numpy.load(path, allow_pickle=False)` after extracting trusted files yourself.
Source/sparse/deferred numeric values are written in bounded tiles to a disk
memmap; the writer requests no implicit whole-source NumPy conversion. Existing
composition preparation can still gather full panels under its own workspace
limits; impossible aggregate numeric budgets are checked before those gathers.

The aggregate preflight estimates twice the stored numeric payload plus 4096
bytes per array for headers/working allowance. Unprepared inputs also receive a
conservative shape estimate before source reads, together with known raw/display payloads of prepared panels.
Preparation can shrink the input shape, so an explicitly prepared/subset plot
may allow a tighter estimate.
`max_data_bytes` is a payload/working estimate, not a total process RSS cap.
Metadata has a separate aggregate UTF8 JSON byte budget; oversized metadata
fails instead of silently producing a truncated archive. Staging/ZIP storage,
existing plot memory and third-party callback allocations are additional.

These arrays are **retained numeric state, not the original external dataset**.
Filtering, numeric coercion, categorical coding and missing-value replacement may
already have happened. Annotation tables, specialized inputs, single-cell graphs
and external model objects are not silently added by this option. Their original
inputs remain reproduction requirements. Full scientific reconstruction needs
the original inputs/preprocessing, not just the plotted matrix.

## Portability and execution reports

This is a passive artifact and metadata archive, not an automatic plot constructor
or executable snapshot. It never stores pickle or imports an algorithm from a
string. Custom callbacks, decorators, estimators, arbitrary rich objects and
large parameter arrays are explicitly described as nonportable requirements.
Small numeric arrays/Series and ColorMapping settings have JSON representations;
actual palettes and complete result linkage are retained independently.

Original constructor code, annotations/specialized inputs, data (unless the
retained numeric snapshot suffices for the chosen task), compatible dependencies
and fonts are necessary to regenerate an equivalent plot. Seed/version recording
does not promise cross-version/platform byte identity. Export images preserve the
actual output even when later reconstruction needs external material.

Resource wall/CPU times cover preparation, panel metadata, optional numeric files
and native saves; final environment metadata/manifest/ZIP compression/publication
are outside that interval. RSS is optional **process-lifetime high-water**, not
an export delta, allocator attribution or GPU memory measurement. Existing
render reports are captured separately after each format; legacy save fallback
branches are not a new instrumented profiler. A GPU bridge's unknown internal
device remains explicitly unknown; no new CUDA/benchmark claim is made.

## Integrity checking

The verifier enforces a total uncompressed member-byte limit and a member count
before reading payloads. It rejects duplicate/unsafe names, links, missing/extra
inventory entries, wrong sizes/checksums, unsupported/missing required schema fields, nonfinite manifest
JSON (including overflow notation) and duplicate JSON keys. It streams member hashes and performs no extraction
or array/code loading. These limits are not a total-RSS guarantee for JSON parsing.
Checksums establish internal integrity, not authorship, trustworthiness of custom
code or scientific correctness. The manifest is not a signed attestation.

Runnable example: `examples/reproduction_bundle.py`. It produces a metadata-only
archive and an explicitly requested numeric archive and verifies both. No cache,
aesthetic redesign, GUI, Seurat adapter or full R audit is part of this feature.
