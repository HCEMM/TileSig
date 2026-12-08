import numpy as np
import pandas as pd
from PIL import Image

import tilesig as ts


NAMES = (
    'verdigris', 'moorland', 'sundial', 'fjord', 'cyclamen', 'highland',
    'anemone', 'abalone', 'shale', 'afterglow', 'sirocco', 'orchard',
    'wisteria', 'juniper', 'cameo', 'horizon', 'celadon', 'nocturne',
    'amethyst', 'briar', 'garnet', 'kingfisher',
)
GARNET = ('#31336D', '#62829E', '#F1F1F1', '#79141F', '#D60A0D')
KINGFISHER = ('#29317F', '#334EBF', '#6EA2E0', '#B78B75', '#FFAD00')
MATRIX = np.array([[-3., -1.5, 0.], [0., 1.5, 3.]], dtype=np.float32)
OPTIONS = dict(z_score=False, vmin=-3, vmax=3, row_cluster=False, col_cluster=False)


def test_numeric_default_uses_garnet_on_native_entry_points():
    expected = ts.colorRamp2(np.linspace(-3, 3, 5), GARNET).lut()
    for plot in (ts.Heatmap(MATRIX, **OPTIONS),
                 ts.Heatmap(MATRIX, col='auto', **OPTIONS),
                 ts.ClusterMapPlotter(df=pd.DataFrame(MATRIX), **OPTIONS),
                 ts.SourceHeatmap(ts.as_matrix_source(MATRIX), **OPTIONS)):
        np.testing.assert_array_equal(plot._generate_lut(), expected)


def test_named_palettes_are_public_and_reversible():
    palettes = ts.heatmap_palettes()
    assert tuple(palettes) == NAMES
    assert palettes['garnet'] == GARNET and palettes['kingfisher'] == KINGFISHER
    for name, colors in palettes.items():
        assert len(colors) == 5
        expected = ts.colorRamp2(np.linspace(-3, 3, 5), colors).lut()
        normal = ts.Heatmap(MATRIX, col=name, **OPTIONS)
        reverse = ts.Heatmap(MATRIX, col=name + '_r', **OPTIONS)
        np.testing.assert_array_equal(normal._generate_lut(), expected)
        np.testing.assert_array_equal(reverse._generate_lut(), expected[::-1])
    palettes.pop('garnet')
    assert ts.heatmap_palettes()['garnet'] == GARNET


def test_named_palette_renders_same_cells_and_legend_as_manual_mapping(tmp_path):
    kwargs = dict(OPTIONS, ordering=None, dpi=72, width_mm=34, height_mm=24)
    named = ts.Heatmap(MATRIX, col='garnet_r', **kwargs)
    manual = ts.Heatmap(MATRIX, col=ts.colorRamp2(np.linspace(-3, 3, 5), GARNET[::-1]), **kwargs)
    for plot, filename in ((named, 'named.png'), (manual, 'manual.png')):
        plot.save(tmp_path / filename)
        np.testing.assert_array_equal(plot._matrix_sorted, MATRIX)
    with Image.open(tmp_path / 'named.png') as a, Image.open(tmp_path / 'manual.png') as b:
        np.testing.assert_array_equal(np.asarray(a), np.asarray(b))


def test_palette_names_work_with_visual_options_and_interpolation_overrides():
    prior = ts.ht_opt()
    try:
        ts.ht_opt(cmap='kingfisher_r')
        expected = ts.colorRamp2(np.linspace(-3, 3, 5), KINGFISHER[::-1]).lut()
        np.testing.assert_array_equal(ts.Heatmap(MATRIX, **OPTIONS)._generate_lut(), expected)
        srgb = ts.Heatmap(MATRIX, config=ts.HeatmapConfig(cmap='garnet'), color_space='sRGB', **OPTIONS)
        expected_srgb = ts.colorRamp2(np.linspace(-3, 3, 5), GARNET, space='sRGB').lut()
        np.testing.assert_array_equal(srgb._generate_lut(), expected_srgb)
    finally:
        ts.ht_opt(RESET=True, **prior)


def test_explicit_complexheatmap_palette_and_legacy_default_remain_available():
    alias = ts.Heatmap(MATRIX, col='complexheatmap', **OPTIONS)
    expected = ts.colorRamp2([-3, 0, 3], ['blue', '#EEEEEE', 'red']).lut()
    np.testing.assert_array_equal(alias._generate_lut(), expected)
    assert ts.Heatmap(MATRIX, style='legacy', **OPTIONS).cmap == 'seismic'
