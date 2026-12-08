"""Native display states must survive the same ordering as the source values."""
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
from PIL import Image
import pytest

import tilesig as ts


def measurements():
    return pd.DataFrame(
        [[0., np.nan, 9.], [-6., 0., 4.], [2., -2., -8.]],
        index=['A', 'B', 'C'], columns=['X', 'Y', 'Z'],
    )


def test_cell_mask_leaves_linkages_order_and_colour_limits_intact():
    data = measurements()
    mask = data.abs().gt(7)
    options = dict(row_split=1, column_split=1, cluster_rows=True, cluster_columns=True,
                   z_score=True, use_sparse=False, dpi=96)
    reference = ts.Heatmap(data, **options)
    masked = ts.Heatmap(data, mask=mask.iloc[::-1, ::-1], **options)
    for order in (ts.row_order, ts.column_order, ts.row_dend, ts.column_dend):
        np.testing.assert_array_equal(order(reference), order(masked))
    assert (reference.vmin, reference.vmax) == (masked.vmin, masked.vmax)
    np.testing.assert_array_equal(reference._matrix_sorted, masked._matrix_sorted)


@pytest.mark.parametrize('rasterized', [False, True])
def test_zero_missing_and_masked_are_three_distinct_rendered_states(tmp_path, rasterized):
    data = measurements()
    mask = pd.DataFrame(False, index=data.index, columns=data.columns)
    mask.loc['A', 'Z'] = True
    mask.loc['B', 'Y'] = True
    data.loc['B', 'Y'] = np.nan
    plot = ts.Heatmap(
        data, mask=mask, na_col='#acb5c3', mask_col='#ffcc5b',
        row_order=['C', 'A', 'B'], column_order=['Z', 'X', 'Y'],
        z_score=False, vmin=-9, vmax=9,
        col=ts.colorRamp2([-9, -1, 1, 9], ['navy', 'white', 'white', 'teal'], space='sRGB'),
        rasterized=rasterized, width=70, height=50, dpi=100,
    )
    plot.save(tmp_path / 'states.png')
    with Image.open(tmp_path / 'states.png') as image:
        pixels = np.asarray(image.convert('RGB'))
    layout = plot._last_layout

    def cell(row, col):
        x = round(layout['heatmap_x'] + (col + .5) * layout['cell_w'])
        y = round(layout['heatmap_y'] + (row + .5) * layout['cell_h'])
        return pixels[y, x].tolist()

    assert cell(1, 1) == [255, 255, 255]  # Observed zero, A/X
    assert cell(1, 2) == [172, 181, 195]  # Missing, A/Y
    assert cell(1, 0) == cell(2, 2) == [255, 204, 91]  # Finite and missing, both masked
    assert {'Missing', 'Masked'} <= set(ET.fromstring(ts.draw(plot)).itertext())


def test_mask_and_missing_cells_do_not_print_pheatmap_numbers():
    data = measurements()
    plot = ts.pheatmap(
        data, mask=data.eq(9), display_numbers=True, number_format='%.1f',
        cluster_rows=False, cluster_cols=False, scale='none', legend=False,
    )
    words = list(ET.fromstring(ts.draw(plot)).itertext())
    assert '9.0' not in words
    assert words.count('0.0') == 2


@pytest.mark.parametrize('constructor', [ts.Heatmap, ts.pheatmap])
def test_explicit_missing_colour_draws_original_nan_without_a_user_mask(constructor):
    data = measurements()
    options = dict(na_col='#21a227', scale='none', row_cluster=False, col_cluster=False,
                   use_raster=False, show_heatmap_legend=False)
    plot = constructor(data, **options)
    svg = ET.fromstring(ts.draw(plot))
    colours = [element.get('fill') for element in svg.iter() if element.tag.endswith('rect')]
    assert colours.count('#21a227') == 1
    reference = constructor(data, **{k: v for k, v in options.items() if k != 'na_col'})
    ts.prepare(reference)
    np.testing.assert_array_equal(plot._matrix_sorted, reference._matrix_sorted)


def test_mask_rejects_invalid_shape_dtype_and_identifiers():
    data = measurements()
    with pytest.raises(ValueError, match='shape'):
        ts.Heatmap(data, mask=np.zeros((3, 2), dtype=bool))
    with pytest.raises(TypeError, match='boolean'):
        ts.Heatmap(data, mask=np.zeros(data.shape))
    with pytest.raises(ValueError, match='identifiers'):
        ts.Heatmap(data, mask=data.eq(0).rename(index={'C': 'D'}))


def test_cell_display_states_follow_selected_and_renamed_axes():
    plot = ts.Heatmap(measurements(), mask=measurements().eq(9), mask_col='#ffcc5b',
                      na_col='#acb5c3', rasterized=False, show_heatmap_legend=False,
                      z_score=False, cluster_rows=False, cluster_columns=False)
    selected = ts.subset_heatmap(plot, rows=['A', 'B'], columns=['Z', 'Y', 'X'])
    renamed = ts.rename_heatmap(selected, rows=['A1', 'B1'], columns=['Z1', 'Y1', 'X1'])
    svg = ET.fromstring(ts.draw(renamed))
    colors = [item.attrib.get('fill') for item in svg.iter() if item.tag.endswith('rect')]
    assert colors.count('#ffcc5b') == colors.count('#acb5c3') == 1
