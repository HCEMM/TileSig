"""Numerical and native-export contracts for aligned signal panels."""
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

import tilesig as ts


def signals():
    # Hand-derived A means: r1=2, r2=4, r3=8; B means: 20, 40, 80.
    a = pd.DataFrame([[1., 2., 3.], [3., 4., 5.], [7., 8., 9.]],
                     index=['r1', 'r2', 'r3'], columns=['left', 'centre', 'right'])
    return {'A': a, 'B': (a * 10).loc[['r3', 'r1', 'r2']]}


def prepare(*args, **kwargs):
    # A missing API is an assertion failure in the first RED run.
    assert hasattr(ts, 'prepare_signal_heatmap')
    return ts.prepare_signal_heatmap(*args, **kwargs)


def test_preparation_aligns_ids_computes_raw_group_profiles_and_owns_input():
    source = signals()
    groups = pd.Series({'r3': 'Y', 'r2': 'X', 'r1': 'X'})
    data = prepare(source, row_groups=groups, group_order=['Y', 'X'],
                   positions=[-100, 0, 100])
    assert isinstance(data, ts.SignalHeatmapData)
    assert data.row_order == ['r3', 'r1', 'r2']
    assert data.group_order == ['Y', 'X']
    np.testing.assert_array_equal(data.matrices['B'].loc['r1'], [10, 20, 30])
    np.testing.assert_array_equal(data.profiles['A'].to_numpy(), [[7, 2], [8, 3], [9, 4]])
    np.testing.assert_array_equal(data.profiles['B'].to_numpy(), [[70, 20], [80, 30], [90, 40]])
    np.testing.assert_array_equal(data.positions, [-100, 0, 100])
    assert source['B'].index.tolist() == ['r3', 'r1', 'r2']
    source['A'].iloc[0, 0] = 999
    assert data.matrices['A'].loc['r1', 'left'] == 1
    snapshot = data.matrices
    snapshot['A'].iloc[0, 0] = 888
    assert data.matrices['A'].loc['r1', 'left'] == 1
    profile = data.profiles
    profile['A'].iloc[0, 0] = 999
    assert data.profiles['A'].iloc[0, 0] == 7


def test_stable_selected_panel_order_and_summary_standardization():
    source = signals()
    source['B'].loc['r1'] = [200, 200, 200]
    data = prepare(source, order_by='B', standardize=True)
    assert data.row_order == ['r1', 'r3', 'r2']
    np.testing.assert_array_equal(data.summary_values['A'], [2, 4, 8])
    np.testing.assert_array_equal(data.matrices['A'], signals()['A'])
    tied = prepare({'a': [[1, 3], [2, 2], [0, 1]]}, order_by='a')
    assert tied.row_order == ['0', '1', '2']
    assert prepare(signals(), order_by='A', decreasing=False).row_order == ['r1', 'r2', 'r3']


def test_kmeans_uses_region_summaries_is_seeded_and_preserves_signal_values():
    source = {'a': [[0, 0], [0, 0], [10, 10], [10, 10]],
              'constant': [[5, 5]] * 4}
    data = prepare(source, cluster='kmeans', n_clusters=2, standardize=True)
    other = prepare(source, cluster='kmeans', n_clusters=2, standardize=True)
    assert data.row_groups.tolist() == other.row_groups.tolist()
    assert data.row_groups.iloc[0] == data.row_groups.iloc[1]
    assert data.row_groups.iloc[2] == data.row_groups.iloc[3]
    assert data.row_groups.iloc[0] != data.row_groups.iloc[2]
    np.testing.assert_array_equal(data.matrices['a'], source['a'])
    assert data.report['random_state'] == 0


def test_explicit_id_and_integer_orders_preserve_contiguous_groups():
    kwargs = dict(row_groups=['X', 'X', 'Y'])
    assert prepare(signals(), row_order=['r2', 'r1', 'r3'], **kwargs).row_order == ['r2', 'r1', 'r3']
    assert prepare(signals(), row_order=[2, 1, 0], **kwargs).group_order == ['Y', 'X']
    with pytest.raises(ValueError, match='contiguous'):
        prepare(signals(), row_order=['r1', 'r3', 'r2'], **kwargs)
    with pytest.raises(ValueError, match='group_order'):
        prepare(signals(), row_order=[2, 1, 0], group_order=['X', 'Y'], **kwargs)


@pytest.mark.parametrize('source,kwargs,match', [
    ({}, {}, 'nonempty'),
    ({'a': np.zeros((0, 2))}, {}, 'nonempty'),
    ({'a': [[1, np.nan]]}, {}, 'finite'),
    ({'a': [[1, np.inf]]}, {}, 'finite'),
    ({'a': [['1', '2']]}, {}, 'numeric'),
    ({'a': [[1j, 2j]]}, {}, 'real'),
    ({'a': pd.DataFrame([[1], [2]], index=[1, '1'])}, {}, 'unique'),
    ({'a': [[1, 2]], 'b': [[1, 2, 3]]}, {}, 'bin'),
    ({'a': pd.DataFrame([[1, 2]]), 'b': [[1, 2]]}, {}, 'mix'),
    (None, {'positions': [0, 0, 1]}, 'increasing'),
    (None, {'positions': [0, 1]}, 'positions'),
    (None, {'row_groups': {'r1': 'X'}}, 'row_groups'),
    (None, {'row_groups': ['X', None, 'Y']}, 'row_groups'),
    (None, {'group_order': ['missing']}, 'group_order'),
    (None, {'row_order': ['r1', 'r1', 'r3']}, 'row_order'),
    (None, {'order_by': 'missing'}, 'order_by'),
    (None, {'row_order': [0, 1, 2], 'order_by': 'A'}, 'row_order'),
    (None, {'cluster': 'auto'}, 'cluster'),
    (None, {'cluster': 'kmeans', 'n_clusters': 4}, 'n_clusters'),
    (None, {'cluster': 'kmeans', 'row_groups': ['X'] * 3}, 'row_groups'),
])
def test_preparation_rejects_ambiguous_or_invalid_inputs(source, kwargs, match):
    with pytest.raises((ValueError, TypeError), match=match):
        prepare(signals() if source is None else source, **kwargs)


def test_named_panels_reject_missing_regions_and_reordered_bins():
    source = signals()
    source['B'] = source['B'].rename(index={'r3': 'other'})
    with pytest.raises(ValueError, match='region'):
        prepare(source)
    source = signals()
    source['B'] = source['B'].iloc[:, ::-1]
    with pytest.raises(ValueError, match='bin'):
        prepare(source)


def plot(*args, **kwargs):
    assert hasattr(ts, 'SignalHeatmap')
    return ts.SignalHeatmap(*args, **kwargs)


def test_native_composition_has_shared_rows_and_matching_group_curves():
    data = prepare(signals(), row_groups=['X', 'X', 'Y'], order_by='A')
    ht = plot(data, group_colors={'X': '#cc0000', 'Y': '#0000cc'}, dpi=96)
    assert isinstance(ht, ts.HeatmapList)
    svg = ts.draw(ht)
    ET.fromstring(svg)
    assert '#cc0000' in svg and '#0000cc' in svg
    assert list(ht.aligned_names) == ['r2', 'r1', 'r3']
    assert [list(view.row_names) for view in ht._composed_views] == [
        ['r2', 'r1', 'r3'], ['r2', 'r1', 'r3']]
    np.testing.assert_array_equal(ht._composed_views[1]._matrix_sorted,
                                  [[30, 40, 50], [10, 20, 30], [70, 80, 90]])
    assert all(not panel.z_score and not panel.col_cluster for panel in ht.heatmaps)
    assert list(ht.heatmaps[0].top_annotations[0].df.iloc[0, 0]) == [2, 7]
    assert data.row_order == ['r2', 'r1', 'r3']


def test_grouped_signal_preserves_bin_order_in_every_rendered_panel():
    first = pd.DataFrame(
        [[8., 1., 3., 4.], [7., 2., 1., 5.], [1., 8., 3., 4.], [2., 7., 2., 6.]],
        index=['r1', 'r2', 'r3', 'r4'], columns=['left', 'inner left', 'inner right', 'right'],
    )
    second = first.iloc[:, ::-1].set_axis(first.columns, axis=1)
    data = prepare({'A': first, 'B': second}, row_groups=['X', 'X', 'Y', 'Y'])
    combined = plot(data, dpi=96, position_unit='kb')
    ts.draw(combined)
    for source, view in zip(data.matrices.values(), combined._composed_views, strict=True):
        assert list(view.col_names) == list(source.columns)
        np.testing.assert_array_equal(view._matrix_sorted, source.loc[data.row_order].to_numpy())


def test_color_and_profile_scales_are_independently_shared_or_explicit():
    data = prepare(signals(), row_groups=['X', 'X', 'Y'])
    separate = plot(data, dpi=96)
    assert separate.color_limits == {'A': (1., 9.), 'B': (10., 90.)}
    assert separate.profile_limits == {'A': (0., 9.), 'B': (0., 90.)}
    shared = plot(data, shared_color_scale=True, dpi=96)
    assert shared.color_limits == {'A': (1., 90.), 'B': (1., 90.)}
    assert shared.profile_limits == separate.profile_limits
    profiles = plot(data, shared_profile_scale=True, color_limits=(0, 100), dpi=96)
    assert profiles.profile_limits == {'A': (0., 90.), 'B': (0., 90.)}
    assert profiles.color_limits == {'A': (0., 100.), 'B': (0., 100.)}
    explicit = plot(data, color_limits={'A': (0, 5), 'B': (0, 50)},
                    profile_limits=(-1, 100), palettes={'A': 'Reds', 'B': 'Blues'}, dpi=96)
    assert explicit.color_limits['A'] == (0, 5)
    assert explicit.heatmaps[1].cmap == 'Blues'
    np.testing.assert_array_equal(explicit.prepared.profiles['A'], data.profiles['A'])


@pytest.mark.parametrize('values', [[[0., 0.]], [[-5., -5.]], [[2.]]])
def test_constant_negative_and_single_bin_signals_have_valid_scales(values):
    ht = plot({'a': values}, dpi=96)
    assert ht.color_limits['a'][0] < ht.color_limits['a'][1]
    assert ht.profile_limits['a'][0] < ht.profile_limits['a'][1]
    assert '<svg' in ts.draw(ht)


def test_raw_input_preparation_options_positions_and_profile_toggle():
    ht = plot(signals(), row_groups=['X', 'X', 'Y'], group_order=['Y', 'X'],
              positions=[-5000, 0, 5000], position_unit='bp', show_profiles=False, dpi=96)
    assert ht.prepared.row_order == ['r3', 'r1', 'r2']
    assert not ht.heatmaps[0].top_annotations
    svg = ts.draw(ht)
    assert '-5000 bp' in svg and '5000 bp' in svg


def test_signal_heatmap_accepts_raster_overrides_for_each_panel():
    from tilesig.r_raster import resolved_reducer

    values = signals()
    assert all(not panel.rasterized for panel in plot(values).heatmaps)
    h = plot(values, use_raster=True, raster_resize_mat=True)
    assert all(panel.rasterized and resolved_reducer(panel) is True for panel in h.heatmaps)


@pytest.mark.parametrize('fmt', ['svg', 'png', 'pdf'])
def test_signal_heatmap_real_native_exports(tmp_path, fmt):
    ht = plot(signals(), row_groups=['X', 'X', 'Y'], dpi=96,
              panel_width_mm=25, height_mm=35, profile_height_mm=12)
    path = tmp_path / ('signals.' + fmt)
    ts.draw(ht, path)
    assert path.stat().st_size > 100
    if fmt == 'svg':
        root = ET.parse(path).getroot()
        # Check non-flat profiles in both composed SVG representations.
        curves = []
        for element in root.iter():
            if element.get('stroke') not in ht.group_colors.values():
                continue
            tag = element.tag.rsplit('}', 1)[-1]
            if tag == 'line' and element.get('y1') != element.get('y2'):
                curves.append(element)
            elif tag == 'polyline' and len({p.split(',')[1] for p in element.get('points').split()}) > 1:
                curves.append(element)
        assert curves
        assert any(e.tag.endswith('image') for e in root.iter())
    elif fmt == 'png':
        from PIL import Image
        image = np.asarray(Image.open(path).convert('RGB'))
        assert image.std() > 5
    else:
        assert path.read_bytes().startswith(b'%PDF')


@pytest.mark.parametrize('kwargs,match', [
    ({'z_score': True}, 'z_score'),
    ({'cluster_columns': True}, 'cluster_columns'),
    ({'row_split': 2}, 'row_split'),
    ({'row_compression': 2}, 'row_compression'),
    ({'color_limits': (1, 0)}, 'color_limits'),
    ({'profile_limits': (0, np.inf)}, 'profile_limits'),
    ({'color_limits': {'A': (0, 1)}}, 'color_limits'),
    ({'group_colors': {'missing': 'red'}}, 'group_colors'),
    ({'panel_width_mm': 0}, 'panel_width_mm'),
])
def test_plot_rejects_conflicting_or_invalid_controls(kwargs, match):
    with pytest.raises((ValueError, TypeError), match=match):
        plot(signals(), **kwargs)


def test_prepared_input_rejects_repreparation_options_and_reuses_snapshot():
    data = prepare(signals())
    with pytest.raises(ValueError, match='prepared'):
        plot(data, order_by='A')
    a = plot(data, palettes='Reds', dpi=96)
    b = plot(data, palettes='Blues', dpi=96)
    assert a.prepared is data and b.prepared is data
    assert ts.draw(a) != ts.draw(b)


def test_preparation_rejects_unequally_spaced_positions():
    with pytest.raises(ValueError, match='equally spaced'):
        prepare(signals(), positions=[0, 1, 3])


def test_group_titles_match_curve_colors_in_reference_style():
    ht = plot(signals(), row_groups=['Clust1', 'Clust1', 'Clust2'],
              group_colors={'Clust1': '#cc0000', 'Clust2': '#0000cc'}, dpi=96)
    root = ET.fromstring(ts.draw(ht))
    labels = [e for e in root.iter() if e.tag.endswith('text') and e.text == 'Clust1'
              and e.attrib.get('transform', '').startswith('rotate(-90')]
    assert labels
    assert all(e.attrib['fill'] == '#cc0000' for e in labels)


def test_native_appearance_aliases_are_accepted_without_duplicate_defaults():
    ht = plot(signals(), show_row_names=True, show_column_names=False,
              use_raster=True, dpi=96)
    assert '<svg' in ts.draw(ht)
    assert ht.heatmaps[0].show_rownames


def test_global_defaults_cannot_override_prepared_native_semantics():
    ts.ht_opt(style='legacy')
    try:
        ht = plot(signals(), style='complexheatmap', dpi=96)
        assert '<svg' in ts.draw(ht)
        assert ht.heatmaps[0].style == 'complexheatmap'
        assert ht.heatmaps[0].row_compression == 1
        assert ht.heatmaps[0].col_compression == 1
        np.testing.assert_array_equal(ht._composed_views[0]._matrix_sorted,
                                      [[1, 2, 3], [3, 4, 5], [7, 8, 9]])
    finally:
        ts.ht_opt(RESET=True)
