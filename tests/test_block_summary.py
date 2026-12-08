import numpy as np
import pandas as pd
import pytest

from tilesig.block_summary import prepare_block_summary
from tilesig.matrix_source import MatrixSource


def test_block_mean_and_share_use_the_same_finite_entries():
    matrix = np.array([
        [1., 2., 10., np.inf, -np.inf],
        [3., np.nan, 2., np.nan, np.nan],
        [5., 2., 1., 7., np.nan],
    ])
    result = prepare_block_summary(matrix, block_shape=(2, 2), threshold=2)

    assert result.row_bounds == ((0, 2), (2, 3))
    assert result.column_bounds == ((0, 2), (2, 4), (4, 5))
    np.testing.assert_allclose(result.means, [[2., 6., np.nan], [3.5, 4., np.nan]])
    np.testing.assert_array_equal(result.measured, [[3, 2, 0], [2, 2, 0]])
    np.testing.assert_array_equal(result.hits, [[1, 1, 0], [1, 1, 0]])
    np.testing.assert_allclose(result.share, [[1 / 3, .5, np.nan], [.5, .5, np.nan]])


def test_groups_follow_source_ids_and_keep_remainder_blocks():
    matrix = pd.DataFrame(
        np.arange(20, dtype=float).reshape(4, 5),
        index=["a", "b", "c", "d"],
        columns=list("vwxyz"),
    )
    row_groups = pd.Series(["B", "A", "B", "A"], index=["d", "b", "c", "a"])
    result = prepare_block_summary(
        matrix, block_shape=(3, 3), row_groups=row_groups,
        column_groups=["early", "early", "late", "late", "late"],
    )

    assert result.row_bounds == ((0, 2), (2, 4))
    assert result.column_bounds == ((0, 2), (2, 5))
    assert result.row_groups.tolist() == ["A", "B"]
    assert result.row_groups.index.equals(result.means.index)
    assert result.column_groups.tolist() == ["early", "late"]
    assert result.column_groups.index.equals(result.means.columns)
    assert result.threshold is None and result.hits is None and result.share is None
    np.testing.assert_array_equal(result.means, [[3., 5.5], [13., 15.5]])


def test_backed_source_is_read_once_in_bounded_tiles():
    matrix = np.arange(91, dtype=np.float32).reshape(7, 13) / 10
    visited = np.zeros(matrix.shape, dtype=np.uint8)

    def reader(rows, columns):
        index = np.ix_(rows, columns)
        visited[index] += 1
        return matrix[index]

    source = MatrixSource(matrix.shape, reader, block_bytes=160)
    threshold = float(np.nextafter(np.float64(2), -np.inf))
    result = prepare_block_summary(source, block_shape=(3, 4), threshold=threshold)

    np.testing.assert_array_equal(visited, np.ones(matrix.shape, dtype=np.uint8))
    assert source.read_calls > 1 and source.max_read_cells <= 5
    for i, (r0, r1) in enumerate(result.row_bounds):
        for j, (c0, c1) in enumerate(result.column_bounds):
            block = matrix[r0:r1, c0:c1].astype(np.float64)
            assert result.means.iat[i, j] == pytest.approx(block.mean())
            assert result.hits.iat[i, j] == np.count_nonzero(block > threshold)
            assert result.measured.iat[i, j] == block.size


def test_invalid_groups_and_output_budget_fail_before_reads():
    def forbid_reads(rows, columns):
        pytest.fail("invalid summaries must be rejected before reading the source")

    source = MatrixSource((4, 5), forbid_reads)
    with pytest.raises(ValueError, match="contiguous"):
        prepare_block_summary(source, block_shape=(3, 3), row_groups=["A", "B", "B", "A"])
    with pytest.raises(ValueError, match="IDs"):
        prepare_block_summary(source, block_shape=(3, 3), column_groups=pd.Series(["A"] * 5, index=list("abcde")))
    with pytest.raises(MemoryError, match="max_blocks"):
        prepare_block_summary(source, block_shape=(1, 1), max_blocks=19)
