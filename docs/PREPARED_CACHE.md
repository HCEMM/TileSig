# Prepared heatmaps and the in-memory cache

Use an owned prepared result to render one numerical preparation with multiple
appearance settings. A `PreparationCache` can reuse the same preparation
across calls with matching data and options.

```python
import tilesig as ts
import numpy as np

expression = np.array([[1.0, 2.0, 4.0], [3.0, 2.0, 1.0], [2.0, 5.0, 3.0]])
cache = ts.PreparationCache(max_bytes=64 * 1024**2, max_entries=2)
prepared = cache.prepare(expression, z_score=False, use_gpu=False)
prepared.heatmap().save('first.png')
prepared.heatmap(cmap='viridis', width_mm=120).save('alternative.pdf')
print(cache.stats())
```

`prepare_heatmap(matrix, **kwargs)` makes a standalone owned result without a
lookup cache. `PreparationCache.prepare(matrix, **kwargs)` content-checks mutable
raw input and scientific parameters on every lookup. Changed values, axes,
dtypes or scientific settings cause a miss. This full content scan is a real
cost; repeated `prepared.heatmap()` needs neither that scan nor numerical refit.
Visual defaults supplied to a cache hit apply to its returned result wrapper;
shared numeric storage is the same, though wrapper identity can differ.

`PreparedHeatmap.heatmap(**visual_options)` gives a guarded native view. Shared
numeric buffers are read-only; small rendering metadata is private. No full
matrix copy is made per visual variant. The input numeric DataFrame retained by
a normal plot is released from the prepared prototype once only its axes are
needed. The result remains a snapshot if caller data change. To reflect changes,
prepare/lookup the changed input; do not edit a prepared view's scientific state.

Supported visual-only choices are intentionally conservative: palette (`cmap` or
`col`), dpi, width_mm/height_mm, font_family, name/heatmap_name, row/column/legend/
cluster font sizes, titles, show_rownames/show_colnames/show_heatmap_legend/
show_cluster_labels, row_dendro/col_dendro, split_dendrogram, row_dendrogram,
column_dendrogram, auto_dendrogram_max_items, dendrogram band sizes,
label_policy, png_compression, rasterized, name rotations and aspect_ratio.
Use one keyword spelling per setting, such as `col` or `cmap`.
Within-block order and item dendrogram order are preparation settings,
including their axis-specific overrides. Changing them requires a new preparation.
In particular vmin/vmax affect native clipping, so they are scientific here.
Layout/compression/backend/order/normalization/clustering changes never silently
reuse the old numeric state. Direct scalar scientific assignment is rejected;
mutable config, public cluster maps and scientific option changes are checked before native rendering.

Scope: classic real numeric two-dimensional NumPy arrays/DataFrames and portable
parameter values. The usual Heatmap missing-value preparation applies. No automatic source,
backed/sparse object, categorical, DotHeatmap or callable/registry-state cache.
Those existing APIs remain usable separately. SimpleAnnotation and ColorAnnotation
(including HeatmapAnnotation collections of those tracks and native ColorMapping)
can be part of a prepared template. Other custom/complex tracks fail explicitly; this candidate does not offer arbitrary annotation edits
through the small `.heatmap()` option set. New result/normal Heatmap remains the
route for changes outside that set. Prepared view.df exposes immutable axes, not
a mutable numeric DataFrame. Independent deepcopy/subset/rename operations on
prepared views are rejected; existing ordinary Heatmap operations are unchanged.
Native saves, compositions and reproduction export bundles are supported.

Entries are LRU-bounded by max_entries and estimated unique retained numeric
buffer bytes, including nested configuration/linkage and admitted annotation buffers. Oversize results are returned but not cached. `clear()` releases
cache references; live results/views still keep their data. `retained_bytes` is
not process RSS, Python object overhead or a cap on live views/external callbacks.
Caller must keep input stable during a prepare/hash call; this is not a concurrent
mutation or global-state synchronization mechanism. No arbitrary callable/string
execution, pickle or persistent loading is added. Private-attribute tampering is
not an immutable security boundary.

Performance depends on matrix shape, preparation settings and the number of
reuses. A cache lookup hashes the input. Reusing a single plot or a prepared
result avoids that lookup.
