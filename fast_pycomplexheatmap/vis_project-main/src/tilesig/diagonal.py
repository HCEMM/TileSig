"""Find a joint source order without clustering the full matrix pairwise."""

import fastcluster
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import cut_tree
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import pdist, squareform
from sklearn.metrics import silhouette_score


def _require_budget(needed, budget):
    if budget is not None and needed > budget:
        raise ValueError("diagonal ordering workspace exceeds max_clustering_bytes")


def _infer_groups(matrix, seed, budget):
    size, features = matrix.shape
    if size < 4:
        return np.zeros(size, dtype=int)
    rng = np.random.default_rng(seed)
    sample_size, feature_count = min(512, size), min(256, features)
    _require_budget(32 * sample_size**2 + 16 * sample_size * feature_count, budget)
    items = np.sort(rng.choice(size, sample_size, replace=False))
    columns = np.sort(rng.choice(features, feature_count, replace=False))
    sample = matrix[np.ix_(items, columns)]
    if not np.isfinite(sample).all():
        raise ValueError("diagonal ordering requires finite prepared values")
    _, singular, directions = np.linalg.svd(sample - sample.mean(axis=0), full_matrices=False)
    if singular[0] == 0:
        return np.zeros(size, dtype=int)
    rank = max(2, min(12, np.count_nonzero(singular > 2 * np.median(singular))))
    projection = np.ascontiguousarray(directions[:rank].T)
    sample = sample @ projection
    condensed = pdist(sample)
    tree = fastcluster.linkage(condensed, method='complete')
    distances = squareform(condensed)
    np.fill_diagonal(distances, np.inf)
    min_size = max(2 if sample_size < 32 else 4, int(.012 * sample_size))
    counts = np.arange(2, min(12, sample_size // min_size) + 1)
    result = cut_tree(tree, n_clusters=counts)
    for labels, count in zip(result.T[::-1], counts[::-1]):
        if np.bincount(labels).min() < min_size:
            continue
        same = labels[:, None] == labels
        own = np.where(same, distances, np.inf).min(axis=1)
        other = np.where(same, np.inf, distances).min(axis=1)
        # A cut through a continuum can have a high silhouette. Require a
        # gap relative to local neighbours around every retained group too.
        if any(other[labels == i].min() <= 2 * np.quantile(own[labels == i], .9) for i in range(count)):
            continue
        np.fill_diagonal(distances, 0)
        score = silhouette_score(distances, labels, metric='precomputed')
        np.fill_diagonal(distances, np.inf)
        if score >= .15:
            break
    else:
        return np.zeros(size, dtype=int)

    centers = np.stack([sample[labels == i].mean(axis=0) for i in range(count)])
    squared_norm = (centers * centers).sum(axis=1)
    groups = np.empty(size, dtype=int)
    for start in range(0, size, 1024):
        block = matrix[start:start + 1024, columns]
        if not np.isfinite(block).all():
            raise ValueError("diagonal ordering requires finite prepared values")
        scores = squared_norm - 2 * (block @ projection) @ centers.T
        groups[start:start + len(block)] = scores.argmin(axis=1)
    return groups


def _group_profiles(matrix, groups, count, budget):
    """Reduce grouped rows in bounded tiles, including a transposed view."""
    sizes = np.bincount(groups, minlength=count)
    order = np.argsort(groups, kind='stable')
    edges = np.r_[0, sizes.cumsum()[:-1]]
    already_ordered = np.all(groups[1:] >= groups[:-1])
    fixed = 8 * count * matrix.shape[1]
    # The gather and reduceat's float64 conversion can both allocate a tile.
    gather_bytes = 0 if already_ordered else matrix.dtype.itemsize
    conversion_bytes = 0 if matrix.dtype == np.float64 else 8
    per_column = matrix.shape[0] * (gather_bytes + conversion_bytes) + 8 * count
    _require_budget(fixed + per_column, budget)
    workspace = min(4 * 1024**2, matrix.nbytes // 4)
    if budget is not None:
        workspace = min(workspace, budget - fixed)
    width = max(1, workspace // per_column)
    out = np.empty((count, matrix.shape[1]), dtype=np.float64)
    for start in range(0, matrix.shape[1], width):
        end = start + width
        block = matrix[:, start:end] if already_ordered else matrix[order, start:end]
        out[:, start:end] = np.add.reduceat(block, edges, axis=0, dtype=np.float64)
    out /= sizes[:, None]
    if not np.isfinite(out).all():
        raise ValueError("diagonal ordering requires finite prepared values")
    return out


def _group_order(groups, ranked):
    rank = np.empty(len(ranked), dtype=int)
    rank[ranked] = np.arange(len(ranked))
    return np.argsort(rank[groups], kind='stable')


def _visible_breaks(groups, order, visible):
    return np.flatnonzero(np.diff(groups[order])) + 1 if visible else []


def _angular_order(matrix, seed, budget):
    """Order both axes by angle in a shared rank-two approximation."""
    nrows, ncols = matrix.shape
    report = {'method': 'angular', 'applied': False, 'matched_blocks': []}
    source_rows, source_columns = np.arange(nrows), np.arange(ncols)
    sketch_rank = min(10, nrows, ncols)
    if sketch_rank < 2:
        return source_rows, source_columns, [], [], report

    # Budget the tall, skinny factors and their QR/SVD work arrays.
    _require_budget(64 * sketch_rank * (nrows + ncols), budget)
    rng = np.random.default_rng(seed)
    sketch = matrix @ rng.standard_normal((ncols, sketch_rank), dtype=np.float32)
    if not np.isfinite(sketch).all():
        raise ValueError("diagonal ordering requires finite prepared values")
    basis = np.linalg.qr(sketch, mode='reduced')[0]
    del sketch
    for _ in range(2):
        right_basis = np.linalg.qr(matrix.T @ basis, mode='reduced')[0]
        basis = np.linalg.qr(matrix @ right_basis, mode='reduced')[0]
    del right_basis
    projected = basis.T @ matrix
    if not np.isfinite(projected).all():
        raise ValueError("diagonal ordering requires finite prepared values")
    rotations, strengths, right = np.linalg.svd(projected, full_matrices=False)
    tolerance = strengths[0] * max(matrix.shape) * np.finfo(strengths.dtype).eps
    if strengths[1] <= tolerance:
        return source_rows, source_columns, [], [], report

    left = basis @ rotations[:, :2]
    signs = np.sign(left[np.abs(left).argmax(axis=0), np.arange(2)])
    scales = signs * np.sqrt(strengths[:2])
    coordinates = (left * scales, right[:2].T * scales)
    turn = 2 * np.pi
    angles = [np.mod(np.arctan2(points[:, 1], points[:, 0]), turn) for points in coordinates]

    # Choose the same low-density seam for both axes, with equal total weight
    # per axis regardless of the number of rows or columns.
    bins = 72
    density = np.zeros(bins)
    for points, angle in zip(coordinates, angles):
        weights = np.square(points).sum(axis=1).astype(np.float64)
        histogram = np.histogram(angle, bins=bins, range=(0, turn), weights=weights)[0]
        density += histogram / histogram.sum()
    smooth = sum(np.roll(density, shift) for shift in range(-2, 3))
    cut = (smooth.argmin() + 0.5) * turn / bins
    rows, columns = (np.argsort(np.mod(angle - cut, turn), kind='stable') for angle in angles)
    report.update(cut_radians=float(cut), applied=not (
        np.array_equal(rows, source_rows) and np.array_equal(columns, source_columns)
    ))
    return rows, columns, [], [], report


def diagonal_order(matrix, row_labels, column_labels, *, random_state, max_bytes, continuous=False):
    """Return two permutations, visible boundaries and the pairing evidence."""
    seed = 42 if random_state is None else random_state
    if continuous and row_labels is None and column_labels is None:
        return _angular_order(matrix, seed, max_bytes)
    report = {'applied': False, 'matched_blocks': []}
    if row_labels is not None and column_labels is None:
        rows, row_levels = pd.factorize(row_labels, sort=False)
        row_rank = col_rank = np.arange(len(row_levels))
        columns = (_group_profiles(matrix, rows, len(row_levels), max_bytes).argmax(axis=0)
                   if len(row_levels) > 1 else np.zeros(matrix.shape[1], dtype=int))
    elif column_labels is not None and row_labels is None:
        columns, col_levels = pd.factorize(column_labels, sort=False)
        row_rank = col_rank = np.arange(len(col_levels))
        rows = (_group_profiles(matrix.T, columns, len(col_levels), max_bytes).argmax(axis=0)
                if len(col_levels) > 1 else np.zeros(matrix.shape[0], dtype=int))
    else:
        rows, row_levels = pd.factorize(row_labels if row_labels is not None else
                                       _infer_groups(matrix, seed, max_bytes), sort=False)
        columns, col_levels = pd.factorize(column_labels if column_labels is not None else
                                          _infer_groups(matrix.T, seed + 1, max_bytes), sort=False)
        nr, nc = len(row_levels), len(col_levels)
        if row_labels is None and min(nr, nc) < 2:
            report.update(row_groups=nr, column_groups=nc)
            return np.arange(matrix.shape[0]), np.arange(matrix.shape[1]), [], [], report
        if nr * matrix.shape[1] <= nc * matrix.shape[0]:
            profiles = _group_profiles(matrix, rows, nr, max_bytes)
            available = None if max_bytes is None else max_bytes - profiles.nbytes
            scores = _group_profiles(profiles.T, columns, nc, available).T
        else:
            profiles = _group_profiles(matrix.T, columns, nc, max_bytes)
            available = None if max_bytes is None else max_bytes - profiles.nbytes
            scores = _group_profiles(profiles.T, rows, nr, available)
        del profiles
        _require_budget(2 * scores.nbytes, max_bytes)
        r, c = linear_sum_assignment(scores, maximize=True)
        strongest = np.argsort(-scores[r, c], kind='stable')
        r, c = r[strongest], c[strongest]
        row_rank = np.r_[r, np.setdiff1d(np.arange(nr), r)]
        col_rank = np.r_[c, np.setdiff1d(np.arange(nc), c)]
        report['matched_blocks'] = [
            {'row': str(row_levels[i]), 'column': str(col_levels[j]), 'mean': float(scores[i, j])}
            for i, j in zip(r, c)
        ]

    row_order = _group_order(rows, row_rank)
    col_order = _group_order(columns, col_rank)
    report.update(applied=not (np.array_equal(row_order, np.arange(len(rows))) and
                              np.array_equal(col_order, np.arange(len(columns)))),
                  row_groups=int(np.unique(rows).size), column_groups=int(np.unique(columns).size))
    return (row_order, col_order, _visible_breaks(rows, row_order, row_labels is not None),
            _visible_breaks(columns, col_order, column_labels is not None), report)
