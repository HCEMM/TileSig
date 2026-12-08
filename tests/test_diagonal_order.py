import numpy as np
import pandas as pd
import pytest

import tilesig as ts


def matrix_and_groups():
    rows = np.tile([2, 0, 1], 8)
    columns = np.tile([1, 2, 0], 8)
    blocks = np.array([[3.0, -2.0, 0.0], [0.0, 5.0, -2.0], [-2.0, 0.0, 4.0]])
    noise = np.random.default_rng(14).normal(0, .025, (len(rows), len(columns)))
    matrix = pd.DataFrame(blocks[np.ix_(rows, columns)] + noise,
                          index=[f'r{i}' for i in range(len(rows))],
                          columns=[f'c{i}' for i in range(len(columns))])
    return matrix, rows, columns


@pytest.mark.parametrize('row_split,column_split,sequence,ordering_kwargs', [
    (False, False, [1, 2, 0], {'ordering': 'diagonal'}),
    (True, False, [2, 0, 1], {}),
    (True, False, [2, 0, 1], {'ordering': 'diagonal'}),
    (False, True, [1, 2, 0], {}),
    (False, True, [1, 2, 0], {'ordering': 'diagonal'}),
    (True, True, [1, 2, 0], {}),
    (True, True, [1, 2, 0], {'ordering': 'diagonal'}),
])
def test_diagonal_matches_groups_without_adding_split_gaps(row_split, column_split, sequence, ordering_kwargs):
    matrix, rows, columns = matrix_and_groups()
    cluster_kwargs = {'row_cluster': False, 'col_cluster': False} if row_split != column_split else {}
    h = ts.Heatmap(matrix, z_score=False,
                   within_block_order='input',
                   row_split=rows if row_split else None,
                   column_split=columns if column_split else None, **cluster_kwargs, **ordering_kwargs)
    expected_rows = np.concatenate([np.flatnonzero(rows == g) for g in sequence])
    expected_cols = np.concatenate([np.flatnonzero(columns == g) for g in sequence])
    np.testing.assert_array_equal(ts.row_order(h), expected_rows)
    np.testing.assert_array_equal(ts.column_order(h), expected_cols)
    np.testing.assert_array_equal(h.row_breaks, [8, 16] if row_split else [])
    np.testing.assert_array_equal(h.col_breaks, [8, 16] if column_split else [])
    assert h.render_report['diagonal_order']['applied']
    np.testing.assert_allclose(h._matrix_raw_sorted, matrix.iloc[expected_rows, expected_cols], atol=1e-6)


def test_default_angular_order_aligns_an_arc_without_adding_split_gaps():
    angles = np.linspace(-1.3, 1.3, 16)
    points = np.column_stack((np.cos(angles), .65 * np.sin(angles)))
    rng = np.random.default_rng(17)
    rows, columns = (rng.permutation(len(angles)) for _ in range(2))
    matrix = (points[rows] @ points[columns].T).astype(np.float32)
    h = ts.Heatmap(matrix, z_score=False)
    row_order, column_order = ts.row_order(h), ts.column_order(h)

    report = h.render_report['diagonal_order']
    assert report['method'] == 'angular' and report['applied']
    np.testing.assert_array_equal(rows[row_order], columns[column_order])
    steps = np.diff(rows[row_order])
    assert np.all(steps == 1) or np.all(steps == -1)
    assert len(h.row_breaks) == len(h.col_breaks) == 0
    assert ts.row_dend(h) is None and ts.column_dend(h) is None
    np.testing.assert_array_equal(h._matrix_raw_sorted, matrix[np.ix_(row_order, column_order)])


@pytest.mark.parametrize('with_splits', [False, True])
def test_explicit_auto_matches_omitting_ordering(with_splits):
    matrix, rows, columns = matrix_and_groups()
    options = {'row_split': rows, 'column_split': columns} if with_splits else {}
    implicit = ts.Heatmap(matrix, z_score=False, **options)
    explicit = ts.Heatmap(matrix, ordering='auto', z_score=False, **options)

    np.testing.assert_array_equal(ts.row_order(explicit), ts.row_order(implicit))
    np.testing.assert_array_equal(ts.column_order(explicit), ts.column_order(implicit))
    np.testing.assert_array_equal(explicit.row_breaks, implicit.row_breaks)
    np.testing.assert_array_equal(explicit.col_breaks, implicit.col_breaks)


@pytest.mark.parametrize('matrix', [np.ones((24, 30)), np.outer(np.arange(1, 10), np.arange(1, 13))])
def test_default_angular_order_retains_input_with_fewer_than_two_dimensions(matrix):
    h = ts.Heatmap(matrix, z_score=False)
    np.testing.assert_array_equal(ts.row_order(h), np.arange(matrix.shape[0]))
    np.testing.assert_array_equal(ts.column_order(h), np.arange(matrix.shape[1]))
    report = h.render_report['diagonal_order']
    assert report['method'] == 'angular' and not report['applied']


def test_ordering_none_uses_source_order_without_a_split():
    matrix, _, _ = matrix_and_groups()
    h = ts.Heatmap(matrix, ordering=None, z_score=False)
    np.testing.assert_array_equal(ts.row_order(h), np.arange(len(matrix.index)))
    np.testing.assert_array_equal(ts.column_order(h), np.arange(len(matrix.columns)))


def test_diagonal_uses_unclipped_values_and_original_positions_after_filtering():
    matrix, rows, columns = matrix_and_groups()
    matrix.iloc[3, :] = np.nan
    matrix.iloc[:, 5] = np.nan
    params = dict(ordering='diagonal', row_split=rows, column_split=columns, z_score=False)
    unclipped = ts.Heatmap(matrix, **params)
    clipped = ts.Heatmap(matrix, vmin=-.05, vmax=.05, **params)
    np.testing.assert_array_equal(ts.row_order(clipped), ts.row_order(unclipped))
    np.testing.assert_array_equal(ts.column_order(clipped), ts.column_order(unclipped))
    assert clipped.row_names.tolist() == matrix.index[ts.row_order(clipped)].tolist()
    assert clipped.col_names.tolist() == matrix.columns[ts.column_order(clipped)].tolist()
    assert np.abs(clipped._matrix_sorted).max() <= np.float32(.05)


def test_diagonal_falls_back_on_flat_input():
    h = ts.Heatmap(np.ones((24, 30)), ordering='diagonal', z_score=False)
    np.testing.assert_array_equal(ts.row_order(h), np.arange(24))
    np.testing.assert_array_equal(ts.column_order(h), np.arange(30))
    assert h.render_report['diagonal_order']['row_groups'] == 1
    assert h.render_report['diagonal_order']['column_groups'] == 1
    assert not h.render_report['diagonal_order']['applied']


@pytest.mark.parametrize('kwargs', [
    {'row_order': range(24)}, {'col_cluster_order': 'avg_desc'}, {'cluster_row_slices': True},
    {'reverse_columns': True},
])
def test_diagonal_rejects_competing_orders(kwargs):
    matrix, _, _ = matrix_and_groups()
    with pytest.raises(ValueError, match='diagonal.*conflict'):
        ts.Heatmap(matrix, ordering='diagonal', **kwargs)


def test_diagonal_keeps_unmatched_groups_in_input_sequence():
    matrix = np.array([[0., 5., 1., 0.], [4., 0., 1., 0.]])
    h = ts.Heatmap(matrix, ordering='diagonal', z_score=False,
                   row_split=['a', 'b'], column_split=['c', 'd', 'e', 'f'])
    np.testing.assert_array_equal(ts.row_order(h), [0, 1])
    np.testing.assert_array_equal(ts.column_order(h), [1, 0, 2, 3])
    np.testing.assert_array_equal(h.col_breaks, [1, 2, 3])


def test_diagonal_can_pair_existing_numeric_split_membership():
    matrix, rows, columns = matrix_and_groups()
    h = ts.Heatmap(matrix, ordering='diagonal', row_split=3, column_split=3,
                   z_score=False, use_gpu=False)
    expected = [1, 2, 0]
    np.testing.assert_array_equal(rows[ts.row_order(h)], np.repeat(expected, 8))
    np.testing.assert_array_equal(columns[ts.column_order(h)], np.repeat(expected, 8))
    assert len(h.row_breaks) == len(h.col_breaks) == 2
    assert ts.row_dend(h) is None and ts.column_dend(h) is None
