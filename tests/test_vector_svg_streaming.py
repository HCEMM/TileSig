import io
import xml.etree.ElementTree as ET

import numpy as np
import pytest
from PIL import Image
from resvg_py import svg_to_bytes

import tilesig as ts


def _heatmap(values, **options):
    return ts.Heatmap(
        values, rasterized=False, row_cluster=False, col_cluster=False, z_score=False,
        show_row_names=False, show_column_names=False, show_heatmap_legend=False,
        width=48 * 25.4 / 72, height=48 * 25.4 / 72, dpi=72, **options,
    )


def _tags(root, name):
    return list(root.iter(f'{{http://www.w3.org/2000/svg}}{name}'))


def _pixels(svg):
    with Image.open(io.BytesIO(svg_to_bytes(svg_string=svg, dpi=72.0))) as image:
        return np.array(image)


def test_vector_svg_uses_one_instance_per_cell_and_preserves_subpixel_order(tmp_path):
    values = np.tile([[-1., 1.], [1., -1.]], (48, 48)).astype(np.float32)
    values[0, 0] = np.nan
    plot = _heatmap(values, vmin=-1, vmax=1, col=['#23509e', '#b4202f'])
    path = tmp_path / 'vector.svg'
    plot.save(path)
    saved = path.read_text()
    root = ET.fromstring(saved)
    uses = _tags(root, 'use')
    assert len(uses) == values.size and not _tags(root, 'image')
    ids = {f'#{rect.get("id")}' for rect in _tags(root, 'rect') if rect.get('id')}
    assert all(use.get('{http://www.w3.org/1999/xlink}href') in ids for use in uses)
    baseline = ts.draw(plot)
    assert len(saved) < len(baseline) * 0.60
    np.testing.assert_array_equal(_pixels(saved), _pixels(baseline))


def test_composed_vector_svg_has_independent_palettes_and_unicode_title(tmp_path):
    values = np.arange(72 * 72, dtype=np.float32).reshape(72, 72)
    group = ts.HeatmapList(_heatmap(values, col='viridis'), _heatmap(values, col='magma'),
                           column_title='Árvíz és mérés')
    path = tmp_path / 'composed.svg'
    group.save(path)
    svg = ET.parse(path).getroot()
    ids = [node.get('id') for node in svg.iter() if node.get('id')]
    assert len(ids) == len(set(ids))
    assert len(_tags(svg, 'use')) == 2 * values.size
    assert 'Árvíz és mérés' in list(svg.itertext())


def test_signal_profile_svg_keeps_vector_cells_and_existing_group_images(tmp_path):
    values = np.arange(96 * 96, dtype=np.float32).reshape(96, 96)
    profile = ts.SignalHeatmap({'RNA': values, 'Score': values[::-1]},
                               row_groups=['A'] * 48 + ['B'] * 48,
                               rasterized=False, dpi=72, height_mm=45)
    path = tmp_path / 'profiles.svg'
    profile.save(path)
    svg = ET.parse(path).getroot()
    assert len(_tags(svg, 'use')) == 2 * values.size
    assert len(_tags(svg, 'image')) == 2
    assert _tags(svg, 'polyline') or _tags(svg, 'line')


def test_failed_svg_export_keeps_existing_destination(tmp_path):
    def fail(plotter, sink, layout):
        raise RuntimeError('callback failed')

    path = tmp_path / 'existing.svg'
    path.write_text('original')
    with pytest.raises(RuntimeError, match='callback failed'):
        _heatmap(np.arange(72 * 72).reshape(72, 72), post_fun=fail).save(path)
    assert path.read_text() == 'original'
