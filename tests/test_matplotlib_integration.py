"""The optional adapter preserves native pixels and column geometry."""
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import numpy as np
import pandas as pd
from PIL import Image

import tilesig as ts


def test_matplotlib_panel_uses_native_pixels_without_saving(tmp_path, monkeypatch):
    matrix = pd.DataFrame([[0., np.nan, 3.], [2., 1., -1.]], columns=list('abc'))
    plot = ts.Heatmap(matrix, mask=matrix.eq(3), z_score=False,
                      cluster_rows=False, cluster_columns=False, dpi=96, width=50)
    target = tmp_path / 'native.png'
    plot.save(target)
    with Image.open(target) as png:
        expected = np.asarray(png.convert('RGB'))

    def unexpected_save(*args, **kwargs):
        raise AssertionError('The Matplotlib adapter must not call save')

    monkeypatch.setattr(plot, 'save', unexpected_save)
    ax = Figure().subplots()
    result = plot.to_matplotlib(ax=ax)
    assert result.image.axes is ax
    np.testing.assert_array_equal(result.image.get_array(), expected)
    assert ax.get_xlim() == (0, expected.shape[1])
    assert ax.get_ylim() == (expected.shape[0], 0)


def test_matplotlib_column_centers_include_split_gaps_and_match_an_inset_line():
    matrix = pd.DataFrame([[1., 4., 3., 2.], [4., 1., 2., 3.]], columns=list('abcd'))
    groups = pd.Series(['X', 'X', 'Y', 'Y'], index=matrix.columns)
    plot = ts.Heatmap(matrix, column_order=['b', 'a', 'd', 'c'], column_split=groups,
                      column_gap=6, cluster_rows=False, z_score=False, dpi=127,
                      width=50, height=28)
    fig = Figure(figsize=(6, 4))
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([.12, .4, .76, .55])
    panel = plot.to_matplotlib(ax=ax)
    left, top, width, height = panel.body_bounds
    body = ts.get_component(plot, 'heatmap_body')
    assert panel.body_bounds == tuple(body[key] for key in ('x_px','y_px','width_px','height_px'))
    assert list(panel.column_centers.index) == ['b', 'a', 'd', 'c']
    cell_width = (width - 30) / 4  # 6 mm at 127 DPI
    expected = left + (np.arange(4) + .5) * cell_width + [0, 0, 30, 30]
    np.testing.assert_allclose(panel.column_centers, expected)

    raster_width = panel.image.get_array().shape[1]
    profile = ax.inset_axes([left/raster_width, -.32, width/raster_width, .28])
    profile.plot(panel.column_centers, [2, 2, 3, 3])
    profile.set_xlim(left, left + width)
    for size in ((6, 4), (7, 5)):
        fig.set_size_inches(*size)
        canvas.draw()
        points = np.column_stack([expected, np.zeros(4)])
        np.testing.assert_allclose(profile.transData.transform(points)[:, 0],
                                   ax.transData.transform(points)[:, 0], atol=1e-10)
