import numpy as np
import pandas as pd
import pytest
from scipy import sparse

from tilesig import prepare_block_summary
from tilesig.matrix_source import MatrixSource, as_matrix_source


def test_order_is_applied_before_fixed_block_means():
    matrix = np.array([[0.], [10.], [1.], [11.]])
    order = [0, 2, 1, 3]

    original = prepare_block_summary(matrix, block_shape=(2, 1))
    reordered = prepare_block_summary(matrix, block_shape=(2, 1), row_order=order)

    np.testing.assert_array_equal(original.means, [[5.], [6.]])
    np.testing.assert_array_equal(reordered.means, [[.5], [10.5]])
    assert reordered.row_bounds == ((0, 2), (2, 4))
    for row_order in (None, order):
        whole = prepare_block_summary(matrix, block_shape=(4, 1), row_order=row_order)
        assert whole.means.iat[0, 0] == 5.5


def test_reordered_bins_follow_both_group_boundaries():
    matrix = pd.DataFrame(
        np.arange(5)[:, None] * 10 + np.arange(5),
        index=list("abcde"), columns=list("vwxyz"),
    )
    row_groups = pd.Series(["B", "A", "A", "B", "B"], index=list("eadbc"))
    result = prepare_block_summary(
        matrix, block_shape=(2, 2), row_order=list("cebda"),
        column_order=[3, 4, 2, 1, 0], row_groups=row_groups,
        column_groups=["early", "early", "late", "late", "late"],
    )

    assert result.row_groups.tolist() == ["B", "B", "A"]
    assert result.column_groups.tolist() == ["late", "late", "early"]
    assert result.row_bounds == ((0, 2), (2, 3), (3, 5))
    assert result.column_bounds == ((0, 2), (2, 3), (3, 5))
    np.testing.assert_array_equal(result.means, [
        [33.5, 32., 30.5], [13.5, 12., 10.5], [18.5, 17., 15.5],
    ])
    np.testing.assert_array_equal(result.measured, [[4, 2, 4], [2, 1, 2], [4, 2, 4]])


def test_sparse_reordering_keeps_implicit_zeros_and_strict_threshold_counts():
    matrix = sparse.csr_matrix([
        [np.nan, 1., 0., 6.], [0., -1., 2., 0.],
        [np.inf, 4., 0., 5.], [0., 0., 3., -np.inf],
    ])
    result = prepare_block_summary(
        matrix, block_shape=(2, 2), row_order=[0, 2, 1, 3],
        column_order=["3", "0", "2", "1"], threshold=2.,
    )

    np.testing.assert_array_equal(result.means, [[5.5, 1.25], [0., 1.]])
    np.testing.assert_array_equal(result.measured, [[2, 4], [3, 4]])
    np.testing.assert_array_equal(result.hits, [[2, 1], [0, 1]])
    np.testing.assert_array_equal(result.share, [[1., .25], [0., .25]])


def test_reordering_uses_bounded_reads_and_leaves_the_caller_source_open():
    matrix = np.arange(12, dtype=np.float32).reshape(3, 4)
    visited = np.zeros(matrix.shape, dtype=np.uint8)

    def reader(rows, columns):
        index = np.ix_(rows, columns)
        visited[index] += 1
        return matrix[index]

    source = MatrixSource(matrix.shape, reader, row_names=list("xyz"), block_bytes=64)
    options = dict(block_shape=(2, 2), row_order=list("zyx"), column_order=[3, 1, 0, 2])
    result = prepare_block_summary(source, **options)

    np.testing.assert_array_equal(result.means, [[8., 7.], [2., 1.]])
    np.testing.assert_array_equal(visited, np.ones(matrix.shape, dtype=np.uint8))
    assert source.max_read_cells <= 2
    assert source.index.tolist() == ["x", "y", "z"]
    np.testing.assert_array_equal(source.read([0], [0]), [[0.]])
    source.close()
    with pytest.raises(ValueError, match="closed"):
        prepare_block_summary(source, **options)


def test_filtered_order_ids_match_the_supplied_source_view():
    matrix = pd.DataFrame([0., 10., 1., 11.], index=[40, 20, 30, 10])
    source = as_matrix_source(matrix)
    order = ["10", "40", "30"]

    with pytest.raises(ValueError, match="row_order"):
        prepare_block_summary(source, block_shape=(2, 1), row_order=order)

    filtered = source.subset([0, 2, 3])
    result = prepare_block_summary(filtered, block_shape=(2, 1), row_order=order)
    np.testing.assert_array_equal(result.means, [[5.5], [1.]])


@pytest.mark.parametrize("option", ["row_order", "column_order"])
@pytest.mark.parametrize("invalid", [
    [0, 1, 2], [0, 1, 1, 3], [-1, 0, 1, 2], [0, 1, 2, 4],
    ["a", "b", "c"], ["a", "b", "b", "c"], ["a", "b", "c", "unknown"],
    [True, 0, 2, 3], [[0, 1], [2, 3]], "abcd", {0, 1, 2, 3}, 0,
])
def test_invalid_orders_fail_before_reading(option, invalid):
    def forbid_reads(rows, columns):
        pytest.fail("invalid orders must be rejected before reading the source")

    source = MatrixSource((4, 4), forbid_reads, row_names=list("abcd"), column_names=list("abcd"))
    with pytest.raises(ValueError, match=option):
        prepare_block_summary(source, block_shape=(2, 2), **{option: invalid})


def test_reordering_that_splits_a_group_into_separate_runs_is_rejected():
    with pytest.raises(ValueError, match="contiguous"):
        prepare_block_summary(
            np.arange(4).reshape(4, 1), block_shape=(4, 1),
            row_order=[0, 2, 1, 3], row_groups=["A", "A", "B", "B"],
        )
