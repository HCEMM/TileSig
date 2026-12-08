# Explicit clustering and reduction extensions

Workflow point 4 adds six public names without changing existing heatmap
selectors, numerical defaults or the native OpenCV/NumPy PNG/PDF/SVG engine:
`AlgorithmInput`, `AlgorithmResult`, `AlgorithmRegistry`, `run_algorithm`,
`bind_algorithm`, `algorithm_result`. `CellClusteringResult.as_algorithm_result()`
adapts the existing single-cell result. No additional dependency is required.

## Run an algorithm explicitly

```python
import tilesig as ts

# expression is a DataFrame with genes on rows and cells on columns.
pca = ts.run_algorithm(expression, "pca", kind="reduction", item_axis=1,
                       random_state=17, parameters={"n_components": 10})
# Coordinates use pca.item_ids in source order, not pca.ordered_ids.
clusters = ts.run_algorithm(pca.embedding, "kmeans", input_kind="embedding",
                           item_ids=pca.item_ids, random_state=17,
                           parameters={"n_clusters": 4})
plot = ts.Heatmap(expression, z_score=False, row_cluster=False,
                  col_cluster=False)
ts.bind_algorithm(plot, "col", clusters)
plot.save("clusters.svg")
```

`kind` defaults to `clustering`; a reduction needs `kind="reduction"`.
`input_kind` is `matrix` (default), `embedding`, or `graph`. Graph algorithms
accept an explicit graph or an embedding for their documented binary union kNN
construction, never an implicit expression/PCA pipeline. Example:

```python
cells = ts.run_algorithm(adjacency, "leiden", input_kind="graph",
                         item_ids=cell_ids, random_state=17,
                         parameters={"resolution": 1.0})
# Existing point-2 API still returns its original CellClusteringResult type:
cells = ts.cluster_cells(adjacency, cell_ids=cell_ids).as_algorithm_result()
```

No normalization is added by `run_algorithm`. Native clustering wrappers use the
existing float32 CPU preparation with `z_score=False`, no percentile clipping,
no GPU and no display post-ordering. In contrast, an algorithm bound by name to
a heatmap receives that heatmap's **already prepared numeric space**, including
its configured z-score/clipping; the adapter does not normalize it again.
External results assert source IDs, not equality of values or transformations.
The caller must choose the intended representation. The example uses raw-space
clustering and explicitly disables display z-score.

## Input and result contracts

`AlgorithmInput(data, *, input_kind="matrix", item_ids=None, item_axis=0,
random_state=None, max_bytes=256*1024**2)` creates an owned snapshot. Items are
rows internally; `item_axis=1` transposes the selected source orientation.
DataFrame IDs and MatrixSource IDs are inferred on that axis; unlabeled arrays
receive string positions. IDs must be unique after string conversion and cannot
be missing. A labelled graph must have matching row/column/explicit item IDs.
Inputs must be finite real numeric 2D values, without empty dimensions.

Dense data retain their numeric dtype. Sparse data are copied to CSR, without
densification. A MatrixSource is fully materialized **only after** a payload
estimate passes, using its bounded block reader; this is not an out-of-core
algorithm engine. Public `.data` and `.report` return defensive copies;
`.dense()` checks the dense estimate before conversion. Reusing an input object
reuses its chosen snapshot. Calling with raw data creates a new snapshot.
This is not the deferred prepared-result/cache/invalidation package.

`AlgorithmResult(item_ids, *, order=None, labels=None, linkage=None,
embedding=None, kind="clustering", method="external", parameters=None,
random_state=None, report=None)` binds every scientific array to source IDs:

| Field | Meaning |
|---|---|
| `item_ids` | Unique IDs in source position order |
| `labels` | Optional Series, indexed in source order; no missing labels |
| `order` | Complete zero-based permutation of source positions |
| `ordered_ids` | Source IDs in algorithm order |
| `linkage` | Optional valid SciPy-format tree whose leaf indices use `item_ids` and whose traversal equals `order` |
| `embedding` | Optional finite item-by-component array in source order |
| `method`, `kind`, `random_state` | Method and declared result identity |
| `parameters`, `report` | Defensive metadata copies, including actual backend where known |

Default order follows a tree, otherwise stable first-appearance label groups,
otherwise identity. No tree is fabricated for labels, communities or reduction.
Array/Series properties return copies. Factories:
`from_labels(labels, item_ids=None, **metadata)`,
`from_order(order, item_ids, **metadata)`,
`from_embedding(embedding, item_ids=None, **metadata)`,
`from_linkage(linkage_or_Dendrogram, item_ids=None, **metadata)`.
A raw linkage array requires explicit source IDs. A Dendrogram supplies its IDs.
An indexed embedding DataFrame or labels Series is explicitly aligned by ID.

`result.align(ids)` requires the same complete ID set, reindexes scientific
arrays and remaps tree leaves. `subset(ids)` keeps the selected identities,
filters the existing order and prunes tree topology without fitting a new tree.
`rename(mapping)` changes IDs without changing numeric values. These return
new validated results; duplicated/missing IDs, invalid trees and contradictory
orders fail clearly.

## Built-in methods and parameters

`AlgorithmRegistry().available()` lists names, kinds, input kinds and sparse
acceptance. Each registry owns its entries; no global plugin discovery/import,
mutable singleton or silent overwrite is used.

| Kind | Names | Parameter policy |
|---|---|---|
| Clustering | `auto`, `ward`, `average`, `complete`, `single`, `weighted`, `centroid`, `median`; `ward_dynamic`, `average_dynamic`, `complete_dynamic`, `single_dynamic`; `kmeans`, `pca_kmeans`, `pca_ward`, `pca_euclidean`, `umap_ward`, `tsne_ward` | Native selector, `n_clusters` (default 1), `n_pcs`, `kmeans_n_init`, `kmeans_batch_size` (only `kmeans`); `metric`/`linkage` for plain hierarchical methods |
| Clustering | `leiden`, `louvain` | Existing CPU graph API: `resolution`, `n_neighbors`, `symmetrize` |
| Reduction | `pca`, `truncated_svd`, `umap`, `tsne` | Installed estimator's public constructor parameters; `random_state` belongs exclusively to AlgorithmInput |

Unknown names/parameters fail on the new API; the old renderer's historical
unknown-selector fallback is retained. Legacy selectors and group-tree helpers
are still available. `auto` retains the native size threshold; `kmeans` retains
MiniBatchKMeans and its automatic wide-data SVD; reduced-space pipelines retain
the old policy of not exposing their tree as an original-space dendrogram.
The standalone wrapper treats items as the native **column** axis, retaining
its default batch size 1024 (including `pca_kmeans`); row-native legacy defaults
are unchanged. Hierarchical workspace estimates are conservative.

Only `truncated_svd` among the standalone reducers accepts sparse data. Native
clustering adapters accept sparse input but explicitly preflight and densify
for the retained renderer. Graph adapters retain sparse adjacency. None of this
extends a general sparse/backed memory guarantee to classic Heatmap.
Optional UMAP and graph dependencies retain the `umap` / `single-cell` extras.
No dependency failure silently selects another algorithm. New built-in adapters
are CPU-only; existing heatmap GPU choices still work independently.

Reports expose actual executor route, input representation/dtype, seed,
parameters/versions and estimates where available. Native GPU bridge readout
states that the internal device is unreported: a returned tree does not prove
CUDA. Custom runners must accurately report their own executor and effective
parameters; absent metadata is marked unreported, not guessed. Seeded results
are not a claim of cross-version or cross-platform bitwise reproducibility.
Native wrappers retain the old engine's NumPy seed behavior.

## Add or substitute a method

```python
registry = ts.AlgorithmRegistry(builtins=False)

def reverse_items(inp, parameters):
    # inp.data is a private defensive copy; source IDs remain authoritative.
    return ts.AlgorithmResult.from_order(
        list(range(inp.shape[0] - 1, -1, -1)), inp.item_ids,
        method="reverse_items", parameters=parameters,
        random_state=inp.random_state,
        report={"backend": "example.reverse_items", "device": "cpu"})

registry.register("reverse_items", reverse_items, kind="clustering",
                  input_kinds=("matrix", "embedding"), supports_sparse=True)
result = ts.run_algorithm(expression, "reverse_items", registry=registry)

plot = ts.Heatmap(expression, row_cluster=False, col_cluster=False)
ts.bind_algorithm(plot, "row", "reverse_items", registry=registry)
```

Runner signature: `(AlgorithmInput, parameters_mapping) -> AlgorithmResult`.
Input kind/sparse support, result kind, complete ID set and result payload are
validated. Run parameters are copied; runners cannot silently overwrite built-in
names in a registry. A clustering runner may explicitly run a reduction and
then clustering, returning the same identity-bound result contract. A reduction
result alone cannot be bound as a clustering order.

`bind_algorithm(plot, axis, algorithm, *, parameters=None, registry=None)`
mutates and returns the unprepared plot. Axis is `row` or `col`. It accepts a
registered clustering name or a copied external AlgorithmResult. It snapshots
the selected registry/parameters, enables the axis and sets an inactive split
to 1; native adapters use its numeric split as `n_clusters` unless explicitly
provided. Conflicting explicit orders/maps/trees/distances/per-axis selectors
effective block-order policies and R km/reorder/jitter controls are rejected. Graph/embedding-only runners
must be run separately and their result bound, since the native boundary
supplies a prepared matrix. No binding after preparation: create a new plot.
Bound algorithm order bypasses old extra within/between-block reordering.
Explicit `reverse_columns` remains a display operation.

`algorithm_result(plot, axis)` prepares if necessary and returns an independent
result. A bound result preserves its algorithm order before display reversal.
An unbound result gives the retained IDs in source order and a permutation
into the final display order. Use `report["display_order_steps"]` to inspect
explicit ordering, angular SVD, split-local ordering or display reversal.
The scientific fit keeps its own method and backend. A native `row_km` or
`column_km` records the fitted `sklearn.MiniBatchKMeans`, its cluster count
and repeat settings, also when crossed with supplied categorical groups.
The report explains when it omits a retained tree whose traversal differs
from the final order. Lossy row or column compression raises an error.

Heatmap and DotHeatmap support the same hook, subsets and renames. Result
bindings prune/reindex without refit; runner bindings rerun on the chosen subset.
Composition retains the existing panel alignment rules. SourceHeatmap uses its
existing guarded full-memory path and still rejects independent copying.

## Memory and scope

`max_bytes` is an estimated working-payload budget, not a process RSS cap.
Inputs are checked before copying/materialization; explicit dense requests,
known native/reduction pairwise estimates and returned results are checked.
Custom code and third-party allocator overhead cannot be forcibly bounded.
Graph adapters require a finite budget, as the existing graph API does.
PCA retains valid `n_components=None`, variance fractions and `"mle"`, as well
as positive integer counts; nonempty coordinate results are required.
Unspecified model parameters follow installed estimator defaults; effective
reduction parameters and versions are recorded. Persistent callable/registry
serialization, prepared-result invalidation and reproducible export archives
are separate work packages. Full R parity and a Seurat adapter remain unfinished.

Runnable installed-package example: `examples/algorithm_extensions.py`.
Validation and preservation evidence:
`validation/algorithm_interface_2026-11-12/` (local source checkout only).
