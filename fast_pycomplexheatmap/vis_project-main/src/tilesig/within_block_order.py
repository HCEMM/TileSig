"""Order items inside fixed display blocks in the prepared source space."""

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import blake2b

import numpy as np
from scipy.sparse import issparse

from .clustering import explicit_linkage
from .dendrograms import Dendrogram


@dataclass(frozen=True)
class WithinOrderPolicy:
    """An already-resolved mode and its optional hierarchical settings."""

    mode: str
    method: str = 'ward'
    metric: str | Callable = 'euclidean'


@dataclass(frozen=True)
class WithinOrderResult:
    order: np.ndarray
    children: tuple[Dendrogram, ...] | None
    report: dict


def _block_seed(random_state, axis, first_id):
    # Disjoint blocks have distinct first source IDs, even when their display
    # positions change. A stable hash avoids Python's process-specific seed.
    label = f'{axis}:{first_id}'.encode('utf-8', errors='surrogatepass')
    key = int.from_bytes(blake2b(label, digest_size=8).digest(), 'little')
    return np.random.SeedSequence([42 if random_state is None else random_state, key])


def _block_selection(indices):
    first, last = int(indices[0]), int(indices[-1])
    if last - first + 1 == len(indices):
        return slice(first, last + 1)
    return indices


def _profile_bytes(profiles, size, selection, sparse):
    features = profiles.shape[1]
    if sparse:
        cells = size * features
        # The sparse gather and its dense block can coexist. In CSC format
        # the index pointer array spans the whole opposite axis.
        nonzero = min(cells, profiles.nnz)
        index_bytes = profiles.indices.dtype.itemsize
        return cells * profiles.dtype.itemsize + nonzero * (profiles.dtype.itemsize + index_bytes) + (size + features + 2) * index_bytes
    if isinstance(selection, slice):
        return 0
    return size * features * profiles.dtype.itemsize


def _preflight(profiles, blocks, policy, max_bytes, sparse):
    if max_bytes is None:
        return
    if not np.isfinite(max_bytes) or max_bytes <= 0:
        raise ValueError('max_clustering_bytes must be positive or None')
    features = profiles.shape[1]
    retained = 0
    for indices in blocks:
        size = len(indices)
        selection = _block_selection(indices)
        if policy.mode == 'svd':
            sketch_rank = min(10, size, features)
            if sketch_rank < 2:
                continue
            gather = _profile_bytes(profiles, size, selection, sparse)
            required = gather + 64 * sketch_rank * (size + features)
        else:
            # Blocks execute serially. Account for the current distance and
            # profile work together with all retained children.
            distances = 24 * size * (size - 1) // 2
            retained += 32 * (size - 1) + 24 * size
            required = retained
            if size > 1:
                gather = _profile_bytes(profiles, size, selection, sparse)
                profile_work = (48 if policy.metric == 'spearman' else 8) * size * features
                callable_matrix = 8 * size * size if callable(policy.metric) else 0
                tree_work = 64 * size
                required += gather + distances + profile_work + callable_matrix + tree_work
        if required > max_bytes:
            raise ValueError(f'within-block {policy.mode} workspace estimate {required:,} bytes exceeds max_clustering_bytes ({max_bytes:,})')


def order_within_blocks(values, axis, order, breaks, policy, *, source_ids, random_state, max_bytes):
    """Return a new permutation and optional children at the existing boundaries.

    ``values`` and ``source_ids`` are in kept source order. ``order`` is the
    full source-index permutation after placing the blocks, with internal
    boundaries in ``breaks``. Row and column calls share that source matrix.
    """
    if axis not in ('row', 'col', 'column'):
        raise ValueError('within-block ordering axis must be row or column')
    axis = 'row' if axis == 'row' else 'col'
    if policy.mode not in ('input', 'svd', 'hierarchical'):
        raise ValueError('within-block ordering requires a resolved input, svd or hierarchical mode')

    current = np.asarray(order, dtype=np.intp)
    result = current.copy()
    report = {'method': policy.mode, 'applied': False, 'blocks': 0, 'changed_blocks': 0}
    if breaks is None or len(breaks) == 0:
        return WithinOrderResult(result, None, report)

    profiles = values if axis == 'row' else values.T
    if len(source_ids) != len(current) or profiles.shape[0] != len(current):
        raise ValueError('within-block ordering requires a complete kept source axis')
    edges = np.asarray([0, *breaks, len(current)], dtype=np.intp)
    if np.any(np.diff(edges) <= 0):
        raise ValueError('within-block ordering requires strictly increasing interior boundaries')
    report['blocks'] = len(edges) - 1

    blocks = np.split(result, edges[1:-1])
    for indices in blocks:
        indices.sort(kind='stable')

    children = None
    if policy.mode != 'input':
        sparse = issparse(profiles)
        if policy.mode == 'hierarchical':
            if policy.method not in ('ward', 'complete', 'average', 'single', 'weighted', 'centroid', 'median'):
                raise ValueError('within-block hierarchical ordering requires a hierarchical linkage method')
            if policy.method in ('ward', 'centroid', 'median') and policy.metric != 'euclidean':
                raise ValueError(f'{policy.method} requires euclidean distances')
            children = []
            report['linkage_method'] = policy.method
            report['distance'] = policy.metric if isinstance(policy.metric, str) else getattr(policy.metric, '__name__', 'callable')
        else:
            from .diagonal import _angular_order

            report['rank_fallback_blocks'] = 0
        _preflight(profiles, blocks, policy, max_bytes, sparse)

        for indices in blocks:
            size = len(indices)
            if policy.mode == 'svd' and min(size, profiles.shape[1]) < 2:
                report['rank_fallback_blocks'] += 1
                continue
            if size > 1:
                block = profiles[_block_selection(indices)]
                if sparse:
                    block = block.toarray()
            if policy.mode == 'svd':
                seed = _block_seed(random_state, axis, source_ids[indices[0]])
                local, _, _, _, angular = _angular_order(block, seed, max_bytes)
                report['rank_fallback_blocks'] += 'cut_radians' not in angular
            else:
                linkage = explicit_linkage(block, method=policy.method, metric=policy.metric, max_bytes=max_bytes) if size > 1 else np.empty((0, 4))
                tree = Dendrogram(linkage, [source_ids[i] for i in indices])
                children.append(tree)
                local = tree.leaf_order
                del linkage
            indices[:] = indices[local]
            if size > 1:
                del block

    report['changed_blocks'] = sum(
        not np.array_equal(result[start:end], current[start:end])
        for start, end in zip(edges[:-1], edges[1:])
    )
    report['applied'] = bool(report['changed_blocks'])
    return WithinOrderResult(result, None if children is None else tuple(children), report)
