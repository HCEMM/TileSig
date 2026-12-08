"""Prepare identical split-preserving inputs for all three renderers."""

from itertools import pairwise

import numpy as np

from benchmarks.synthetic.data import finite_overview


OPTIONS = {
    'control': (False, False),
    'block_mean': (False, True),
    'ordering': (True, False),
    'ordering_block_mean': (True, True),
}


def spans(counts):
    edges = np.cumsum([0, *counts], dtype=np.int64)
    return [slice(int(start), int(stop)) for start, stop in pairwise(edges)]


def split_bins(counts, pixels):
    """Apportion the drawable axis to every slice, giving each at least one bin."""
    counts = np.asarray(counts, dtype=np.int64)
    pixels = min(pixels, int(counts.sum()))
    if pixels < len(counts):
        raise ValueError('insufficient drawable pixels for the split count')
    quotas = pixels * counts / counts.sum()
    allocated = np.maximum(1, quotas.astype(np.int64))
    while allocated.sum() < pixels:
        spare = np.where(allocated < counts, quotas - allocated, -np.inf)
        allocated[np.argmax(spare)] += 1
    while allocated.sum() > pixels:
        excess = np.where(allocated > 1, allocated - quotas, -np.inf)
        allocated[np.argmax(excess)] -= 1
    return allocated.tolist()


def within_split_order(values, counts):
    return np.concatenate([
        part.start + np.argsort(-values[part], kind='stable') for part in spans(counts)
    ])


def activity_orders(matrix, row_counts, col_counts):
    """Rank each axis within its supplied groups by mean absolute GeneScore."""
    rows, columns = matrix.shape
    row_means = np.empty(rows, dtype=np.float64)
    col_totals = np.zeros(columns, dtype=np.float64)
    for first in range(0, rows, 64):
        selected = slice(first, min(first + 64, rows))
        magnitudes = np.abs(matrix[selected])
        row_means[selected] = magnitudes.mean(axis=1, dtype=np.float64)
        col_totals += magnitudes.sum(axis=0, dtype=np.float64)
    return within_split_order(row_means, row_counts), within_split_order(col_totals / rows, col_counts)


def block_mean(matrix, row_counts, col_counts, row_bins, col_bins):
    result = np.empty((sum(row_bins), sum(col_bins)), dtype='<f4')
    for source_rows, result_rows in zip(spans(row_counts), spans(row_bins)):
        for source_cols, result_cols in zip(spans(col_counts), spans(col_bins)):
            result[result_rows, result_cols] = finite_overview(
                matrix[source_rows, source_cols],
                (result_rows.stop - result_rows.start, result_cols.stop - result_cols.start),
            )
    return result
