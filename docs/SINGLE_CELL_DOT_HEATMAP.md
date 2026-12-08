# Single-cell sources, community clustering and native dot heatmaps

Implemented in the local source during the packages 2–3 workflow, 2026-11-12.
Install from the source checkout with `python -m pip install '.[single-cell]'`.
This optional extra adds AnnData, NetworkX, igraph and leidenalg. DotHeatmap
itself needs no graph library. The pre-existing wheel/colleague kit may predate
these changes; this document does not certify a rebuilt distribution.

## Choose expression storage explicitly

```python
import tilesig as ts

with ts.H5Data('cells.h5ad', backed='r') as ds:
    x = ds.matrix_source()                         # X, unchanged float32 default
    counts = ds.matrix_source(matrix='layer', layer='counts')
    raw = ds.matrix_source(matrix='raw', genes=['GENE_B', 'GENE_A'])
    raw_features = ds.var(matrix='raw')             # raw.var, not adata.var
    raw_annotation = ds.var_annotation('symbol', matrix='raw', side='left')
    cells = ds.obs()                               # copied observation metadata
    pca = ds.obsm('X_pca')                          # existing embedding, no fitting
```

`matrix` is exactly `'X'`, `'layer'` or `'raw'`; supply `layer` only with
`matrix='layer'`. Missing slots, unknown/duplicate selection IDs and mismatched
axes fail explicitly. `genes` and `cells` accept IDs, zero-based positions,
slices or boolean masks. Selection preserves the requested order; a raw source
uses the raw feature axis, which can differ from X/layers. The orientation is
always **features × cells**. `source.provenance` records storage selection.

Reads use the existing block source, without a whole sparse/backed `to_memory`.
Closing/replacing the H5Data owner, closing its backing file, or replacing the
selected storage/axis invalidates dependent reads. Borrowed AnnData files remain
caller-owned. In-place caller edits are visible on later reads; sources are not
immutable snapshots or a new cache. Keep storage stable through rendering.

`block_bytes` reserves 32 bytes per float32 cell, or 64 per explicitly selected
float64 cell (`dtype='float64'`). This bounds supported numeric read working
blocks, not total RSS. AnnData can already load layers/metadata into RAM even
when X is backed. The presence of a backed owner does not mean every slot is
out-of-core. The existing `expr_df` still explicitly materialises X; it is not
the bounded entry point. SourceHeatmap retains its float32 contract and explicit
whole-memory fallback limits; classic Heatmap gains no general sparse guarantee.

## Reuse existing labels, graphs and embeddings

Existing labels are just `ds.obs('known_cluster')`; nothing is recalculated.
Use them directly for grouping or as an existing heatmap cluster map. For
example, use `col_cluster_map=labels`, `col_split=labels.nunique()`,
`row_cluster=False`, and `cluster_dendrogram=False` to retain group/input order
without a new within-group tree. A supplied group map is not a supplied tree.

```python
with ts.H5Data('cells.h5ad', backed='r') as ds:
    adjacency = ds.cell_graph('connectivities', max_bytes=256 * 1024**2)
    result = ds.cluster_cells(
        graph_key='connectivities', method='leiden',
        resolution=1.0, random_state=17, max_bytes=256 * 1024**2,
    )
    labels = result.labels                        # Series indexed by cell IDs
    report = result.report                        # actual backend/versions/seed
```

Exactly one of `graph_key` and `embedding_key` is required. For an explicitly
chosen existing embedding, e.g. `embedding_key='X_pca', n_neighbors=15`, an exact
Euclidean SciPy cKDTree builds an **unweighted union kNN graph**: either directed
neighbor relation creates one undirected edge of weight 1. This does not infer
or fit PCA, UMAP, expression normalisation, or a Scanpy neighbors convention.
`n_neighbors` must be between 1 and n_cells−1. Embeddings must be finite dense
cell × dimension matrices. Sparse adjacency is supported; sparse embeddings are
not silently densified. Tied neighbor order is not promised across versions.

The standalone `ts.cluster_cells(graph, cell_ids=..., ...)` also accepts dense
or SciPy sparse adjacency. A DataFrame graph must have identical row/column IDs
in the same order. Graphs must be square, finite and nonnegative. Diagonal
weights are removed. Symmetry is required unless `symmetrize='max'` is explicitly
chosen; this takes the maximum of each directed pair. Duplicate sparse entries
are summed. Empty graphs return one community per cell; isolated cells remain
represented. Input graphs and AnnData are not modified.

Both algorithms are opt-in **CPU** implementations:

- Leiden: `leidenalg.find_partition` with igraph, weighted
  `RBConfigurationVertexPartition`, specified resolution/seed, two iterations.
- Louvain: NetworkX's explicitly selected CPU backend, weighted modularity,
  specified resolution/seed, threshold 1e−7 and its default convergence depth.

The report records these choices and package versions. Backend failure does not
silently substitute another algorithm or device. Results have `linkage=None`;
community labels are not a hierarchy. Reproducibility is scoped to input/order,
parameters, implementation and recorded versions, not bitwise agreement with R,
Scanpy, another backend or future releases. The memory preflight is a conservative
working-payload estimate (including graph conversion/backend structures), not an
OS-enforced RSS limit or a bound on every native allocator. Rejected H5Data graph
requests are checked before graph copying/conversion.

Backend API references: [Leiden partition API](https://leidenalg.readthedocs.io/en/latest/reference.html)
and [NetworkX Louvain API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.louvain.louvain_communities.html).

## Group summaries: exact definitions

```python
with ts.H5Data('cells.h5ad', backed='r') as ds:
    summary = ds.aggregate_groups(
        'cell_type', matrix='layer', layer='counts',
        genes=['GENE_B', 'GENE_A'], detection_threshold=0,
        block_bytes=1024**2, max_bytes=256 * 1024**2,
    )

mean = summary.mean_expression
fraction = summary.fraction_detected
counts = summary.group_sizes
```

For each feature and group, `mean_expression` is the arithmetic mean over **all
selected cells in that group**, including zeros. `fraction_detected` is
`count(value > detection_threshold) / group_size`; equality is not detected.
Implicit sparse zeros participate in both definitions, including when the
threshold is negative. No log inversion, scaling, normalisation or imputation is
performed. Nonfinite expression and missing group labels are rejected.

H5Data aggregation and direct array/DataFrame/sparse `ts.aggregate_groups(...)`
use float64 blocks and float64 sums by default. An explicitly supplied
MatrixSource retains its chosen block dtype; choose
`ts.as_matrix_source(values, dtype='float64')` when detection near a threshold
needs the original float64 distinctions. The report records both block and
accumulation dtype. Float32 inputs already rounded by their caller cannot recover
lost precision; float64 does not represent every integer above 2**53 exactly.

Labels supplied as a Series align by cell ID, regardless of Series order; extra
unselected cell IDs are ignored. Positional labels must match the selected cell
count. Observed categorical levels retain category order, excluding unused
levels; other labels retain first occurrence order. `group_order=[...]` overrides
this with an exact permutation of observed groups. H5AD serialization can turn
strings into sorted categorical levels; specify group_order when that matters.
Numeric labels are converted to strings, with collisions rejected.

The summary budget covers result matrices, axes and bounded block temporaries.
Summaries require features × groups storage even when source expression is
sparse. Keep the number of groups appropriate; one group per cell is not a
compression shortcut. The source report and denominator remain attached.

## Native dot/bubble heatmaps

```python
plot = summary.dot_heatmap(
    width=95, height=65, dpi=150,
    col=ts.colorRamp2([0, 5], ['#EEEEEE', '#1F6F5F']),
    vmin=0, vmax=5, dot_edge_color='#404040',
)
for fmt in ('png', 'pdf', 'svg'):
    plot.save(f'group_summary.{fmt}')

# Generic use: values for colour and independent values for area.
plot = ts.DotHeatmap(colour_frame, size_frame, size_max=100,
                     name='Mean signal', size_legend_title='Percent detected')
```

Colour and size DataFrames must have the same unique feature/group IDs; size
axes may be permuted and are aligned by identity. Array sizes are positional.
Both channels must be finite real numeric matrices. Sizes must be nonnegative
and no greater than `size_max` (default 1). Values outside that range fail;
there is no silent clipping. A size of zero produces no mark.

Circle **area**, not radius, is proportional to `size / size_max`. Maximum
diameter is the smaller of `dot_max_fraction * min(cell_width, cell_height)`
(default fraction .9) and `dot_max_size_mm` (default 4 mm). The size legend uses
the **same physical area scale** as the body, with separate numeric labels.
Outlines default to black (`dot_edge_color='black'`); set a colour explicitly
or use `dot_edge_color=None` to omit them. `dot_edge_width` is in points.
The fill and outline share true circle geometry in SVG and PDF; PNG uses
fractional-centre/radius radial edge coverage rather than polygon outlines.
The body uses the existing native export sinks.
It is not delegated to Matplotlib, Scanpy or a separate plotting backend.

Without an explicit config, DotHeatmap defaults to `z_score=False`,
`row_cluster=False`, `col_cluster=False`. Explicit config/kwargs retain their
usual numerical meaning. Existing orders, supplied trees, splits, supported
clustering aliases, annotations, composition, subsetting and renaming are
supported. Mean compression, categorical colour matrices, legacy style,
active raster matrix reducers/quality controls are
explicitly rejected. Circle geometry remains native vector geometry even when
the ordinary Heatmap cell-rasterization default is True. The default
`max_dot_cells=100_000` guards glyph count; aggregate/subset first or explicitly
raise it. CUDA mark acceleration is not claimed.

Run `examples/single_cell_dot_heatmap.py OUTPUT_DIRECTORY` for a fully synthetic
48-cell example, selected counts layer, four known groups, both real graph
algorithms and PNG/PDF/SVG. The example makes no biological inference.

Package 1 cache, generic algorithm plugins (4), reproduction archives (5),
aesthetic restyling (6), final API/distribution work (7), Seurat adapters and
multi-platform validation are separate. `full_R_parity=False` remains unchanged.
