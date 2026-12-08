"""Opt-in axis transforms and native formatted matrix labels."""
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

import tilesig as ts


@pytest.mark.parametrize('scale,expected', [
    ('row_zscore', [[-1,0,1], [-1,0,1], [-1,0,1]]),
    ('column_zscore', [[-1,-1,-1], [0,0,0], [1,1,1]]),
    ('row_minmax', [[0,.5,1], [0,.5,1], [0,.5,1]]),
    ('column_minmax', [[0,0,0], [.5,.5,.5], [1,1,1]]),
])
def test_explicit_axis_scaling_preserves_raw_values(scale, expected):
    data = np.array([[1.,3.,5.], [2.,6.,10.], [3.,9.,15.]])
    plot = ts.Heatmap(data, scale=scale, cluster_rows=False, cluster_columns=False, use_sparse=True)
    ts.prepare(plot)
    np.testing.assert_allclose(plot._matrix_sorted, expected)
    np.testing.assert_array_equal(plot._matrix_raw_sorted, data)
    if scale.endswith('minmax'):
        assert (plot.vmin, plot.vmax) == (0, 1)


def test_scaling_uses_finite_observations_and_handles_constant_slices():
    data = pd.DataFrame([[2., np.nan, 6.], [5., 5., 5.], [np.nan, 3., np.nan], [np.nan]*3],
                        index=['range', 'flat', 'single', 'missing'])
    plot = ts.Heatmap(data, scale='row_zscore', cluster_rows=False, cluster_columns=False,
                      vmin=-.1, vmax=.1)
    ts.prepare(plot)
    assert list(plot.row_names) == ['range', 'flat', 'single']
    np.testing.assert_allclose(plot._matrix_sorted, [[-2**-.5,0,2**-.5], [0,0,0], [0,0,0]])
    assert (plot.vmin, plot.vmax) == (-.1, .1)


def test_heatmap_can_draw_auto_values_and_a_labelled_table():
    data = pd.DataFrame([[1., 3., 5.], [2., 4., 8.]], index=['a','b'], columns=['x','y','z'])
    labels = pd.DataFrame([[12.34, 'low', None], ['review', 'OK', 5.]],
                          index=data.index, columns=data.columns)
    plot = ts.Heatmap(data, scale='column_minmax', cell_labels=labels.iloc[::-1, ::-1],
                      row_order=['b','a'], column_order=['z','y','x'], number_format='%.1f', dpi=96)
    words = set(ET.fromstring(ts.draw(plot)).itertext())
    assert {'12.3', 'low', 'review', 'OK', '5.0'} <= words and 'None' not in words
    selected = ts.rename_heatmap(plot[['a'],['y','x']], rows=['A'], columns=['New y','New x'])
    words = set(ET.fromstring(ts.draw(selected)).itertext())
    assert {'low','12.3'} <= words and {'OK','review','5.0'}.isdisjoint(words)

    auto = ts.Heatmap(data, scale='row_minmax', cell_labels=True, number_format='%.2f',
                      cluster_rows=False, cluster_columns=False, show_heatmap_legend=False)
    assert {'0.00','0.50','0.33','1.00'} <= set(ET.fromstring(ts.draw(auto)).itertext())


def test_scaling_conflicts_and_label_ids_are_validated():
    frame = pd.DataFrame([[1.,3.],[2.,4.]], index=['r1','r2'])
    with pytest.raises(TypeError, match='scale and z_score'):
        ts.Heatmap(frame, scale='column_zscore', z_score=True)
    with pytest.raises(ValueError, match='scale'):
        ts.Heatmap(frame, scale='unknown')
    with pytest.raises(ValueError, match='IDs'):
        ts.Heatmap(frame, cell_labels=frame.rename(index={'r2':'other'}))
