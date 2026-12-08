"""Fixed-grid statistics over bounded reads from an ordered numeric matrix."""

from dataclasses import dataclass
from numbers import Integral, Real

import numpy as np
import pandas as pd

from .matrix_source import MatrixSource, as_matrix_source


@dataclass(frozen=True)
class BlockSummary:
    """Prepared block matrices with matching IDs and source coordinates.

    Bounds are zero-based, half-open positions after applying any requested
    axis orders. Mean and share are missing when a block has no finite entries.
    Hits and share are available when a threshold was supplied to
    prepare_block_summary.
    """

    means: pd.DataFrame
    measured: pd.DataFrame
    hits: pd.DataFrame | None
    threshold: float | None
    row_bounds: tuple[tuple[int, int], ...]
    column_bounds: tuple[tuple[int, int], ...]
    row_groups: pd.Series | None
    column_groups: pd.Series | None

    @property
    def share(self):
        """Fraction of measured entries strictly above the threshold, or None."""
        if self.hits is None:
            return None
        return self.hits.div(self.measured.where(self.measured > 0))


def _positive_integer(value, option):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or value < 1:
        raise ValueError(f"{option} must be a positive integer")
    return int(value)


def _axis_permutation(order, axis, option):
    if order is None:
        return None
    message = f"{option} must be a complete permutation of source positions or IDs"
    try:
        values = np.asarray(order, dtype=object)
    except (TypeError, ValueError) as error:
        raise ValueError(message) from error
    if values.ndim != 1 or len(values) != len(axis):
        raise ValueError(message)

    if all(isinstance(value, Integral) and not isinstance(value, (bool, np.bool_))
           for value in values):
        if any(value < 0 or value >= len(axis) for value in values):
            raise ValueError(message)
        positions = values.astype(np.intp)
    else:
        positions = axis.get_indexer([str(value) for value in values])
    if np.any(positions < 0) or len(np.unique(positions)) != len(axis):
        raise ValueError(message)
    return positions


def _group_runs(groups, axis, option, positions):
    if groups is None:
        return np.array([0, len(axis)]), None
    if isinstance(groups, pd.Series):
        groups = groups.copy()
        groups.index = groups.index.map(str)
        if not groups.index.is_unique or len(groups) != len(axis) or not axis.isin(groups.index).all():
            raise ValueError(f"{option} IDs must match the source axis")
        labels = groups.reindex(axis)
    else:
        labels = pd.Series(groups)
        if len(labels) != len(axis):
            raise ValueError(f"{option} must provide one label per source item")
        if positions is not None:
            labels = labels.iloc[positions]
    if labels.isna().any():
        raise ValueError(f"{option} labels must be nonmissing")

    codes, unique = pd.factorize(labels)
    names = np.asarray(unique.map(str))
    if len(set(names)) != len(unique):
        raise ValueError(f"{option} labels must be distinct after string conversion")
    starts = np.r_[0, np.flatnonzero(codes[1:] != codes[:-1]) + 1]
    runs = codes[starts]
    if len(np.unique(runs)) != len(runs):
        raise ValueError(f"{option} labels must form contiguous runs in the summary order")
    return np.r_[starts, len(axis)], names[runs]


def _boundaries(run_edges, step):
    starts = np.concatenate([np.arange(first, stop, step) for first, stop in
                             zip(run_edges[:-1], run_edges[1:])])
    return np.r_[starts, run_edges[-1]]


def _tile_axis(boundaries, offset, size):
    first = np.searchsorted(boundaries, offset, side="right") - 1
    stop = np.searchsorted(boundaries, offset + size, side="left")
    starts = boundaries[first:stop] - offset
    starts[0] = 0
    return slice(first, stop), starts


def _reduce_tile(values, rows, columns, dtype):
    partial = np.add.reduceat(values, columns, axis=1, dtype=dtype)
    return np.add.reduceat(partial, rows, axis=0, dtype=dtype)


def _statistics(source, row_edges, column_edges, threshold):
    shape = (len(row_edges) - 1, len(column_edges) - 1)
    sums = np.zeros(shape, dtype=np.float64)
    measured = np.zeros(shape, dtype=np.int64)
    hits = np.zeros(shape, dtype=np.int64) if threshold is not None else None
    for r, c, values in source.blocks():
        row_slice, rows = _tile_axis(row_edges, r, values.shape[0])
        column_slice, columns = _tile_axis(column_edges, c, values.shape[1])
        target = row_slice, column_slice

        valid = np.isfinite(values)
        if valid.all():
            heights = np.diff(rows, append=values.shape[0])
            widths = np.diff(columns, append=values.shape[1])
            measured[target] += np.multiply.outer(heights, widths)
        else:
            measured[target] += _reduce_tile(valid, rows, columns, np.int64)
            values = np.where(valid, values, 0.)

        sums[target] += _reduce_tile(values, rows, columns, np.float64)
        if hits is not None:
            above = np.greater(values, np.float64(threshold))
            above &= valid
            hits[target] += _reduce_tile(above, rows, columns, np.int64)

    with np.errstate(invalid="ignore"):
        np.divide(sums, measured, out=sums, where=measured > 0)
    sums[measured == 0] = np.nan
    return sums, measured, hits


def _block_labels(edges, runs, names, index, option):
    if names is None:
        return None
    indices = np.searchsorted(runs, edges[:-1], side="right") - 1
    return pd.Series(names[indices], index=index, name=option)


def prepare_block_summary(matrix, *, block_shape, threshold=None, row_groups=None,
                          column_groups=None, max_blocks=1_000_000,
                          row_order=None, column_order=None):
    """Reduce a numeric matrix to fixed contiguous blocks in the supplied order.

    matrix: Numeric ndarray, DataFrame, scipy sparse matrix, or MatrixSource.
    block_shape: Maximum numbers of source rows and columns per block.
    threshold: Finite scalar for strict exceedance counts, or None for means.
    row_groups: Optional contiguous group labels by position or Series by row ID.
    column_groups: Optional contiguous group labels by position or Series by column ID.
    max_blocks: Maximum number of output blocks, checked before source reads.
    row_order: Complete permutation of zero-based row positions or source row IDs.
    column_order: Complete permutation of zero-based column positions or source column IDs.

    Omitted orders retain the source order for their respective axes. Use string
    IDs for integer-valued axis labels. Positional group labels follow the axis
    permutations and Series align by ID. Contiguous groups split bins at their
    boundaries in the resulting order. Shorter trailing bins are retained.
    Means and counts use finite entries, including sparse implicit zeros.
    Source reads preserve float32 arrays or use float64 for other numeric inputs.
    All sums accumulate in float64.
    Reuse the returned BlockSummary to draw multiple views from one source pass.
    """
    try:
        row_step, column_step = block_shape
    except (TypeError, ValueError) as error:
        raise ValueError("block_shape must contain two positive integers") from error
    row_step = _positive_integer(row_step, "block_shape row size")
    column_step = _positive_integer(column_step, "block_shape column size")
    max_blocks = _positive_integer(max_blocks, "max_blocks")
    if threshold is not None:
        if isinstance(threshold, (bool, np.bool_)) or not isinstance(threshold, Real):
            raise ValueError("threshold must be a finite real number or None")
        try:
            threshold = float(threshold)
        except OverflowError as error:
            raise ValueError("threshold must be representable as a finite float64 value") from error
        if not np.isfinite(threshold):
            raise ValueError("threshold must be a finite real number or None")
    if isinstance(matrix, pd.DataFrame):
        from pandas.api.types import is_complex_dtype, is_numeric_dtype
        if any(not is_numeric_dtype(dtype) or is_complex_dtype(dtype) for dtype in matrix.dtypes):
            raise ValueError("matrix must contain real numeric values")

    if isinstance(matrix, MatrixSource):
        source = matrix
    else:
        dtype = np.float32 if getattr(matrix, "dtype", None) == np.dtype("float32") else np.float64
        source = as_matrix_source(matrix, dtype=dtype)
    row_positions = _axis_permutation(row_order, source.index, "row_order")
    column_positions = _axis_permutation(column_order, source.columns, "column_order")
    if row_positions is not None or column_positions is not None:
        source = source.subset(row_positions, column_positions)
    row_runs, row_names = _group_runs(row_groups, source.index, "row_groups", row_positions)
    column_runs, column_names = _group_runs(
        column_groups, source.columns, "column_groups", column_positions,
    )
    n_rows = int(((np.diff(row_runs) - 1) // row_step + 1).sum())
    n_columns = int(((np.diff(column_runs) - 1) // column_step + 1).sum())
    if n_rows * n_columns > max_blocks:
        raise MemoryError(f"block grid would exceed max_blocks={max_blocks:,}")

    row_edges = _boundaries(row_runs, row_step)
    column_edges = _boundaries(column_runs, column_step)
    means, measured, hits = _statistics(source, row_edges, column_edges, threshold)
    rows = pd.Index([f"R{i + 1}" for i in range(n_rows)])
    columns = pd.Index([f"C{i + 1}" for i in range(n_columns)])

    return BlockSummary(
        means=pd.DataFrame(means, index=rows, columns=columns),
        measured=pd.DataFrame(measured, index=rows, columns=columns),
        hits=None if hits is None else pd.DataFrame(hits, index=rows, columns=columns),
        threshold=threshold,
        row_bounds=tuple(zip(row_edges[:-1].tolist(), row_edges[1:].tolist())),
        column_bounds=tuple(zip(column_edges[:-1].tolist(), column_edges[1:].tolist())),
        row_groups=_block_labels(row_edges, row_runs, row_names, rows, "row_groups"),
        column_groups=_block_labels(column_edges, column_runs, column_names, columns, "column_groups"),
    )
