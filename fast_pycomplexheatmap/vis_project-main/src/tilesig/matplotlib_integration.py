"""Place the native heatmap canvas in a Matplotlib axes on demand."""
from typing import Any, NamedTuple

import numpy as np
import pandas as pd

from .appearance import compute_layout, draw_body
from .png_renderer import OrderedPngSink
from .slice_geometry import slice_gaps


class _MatplotlibPanel(NamedTuple):
    image: Any
    body_bounds: tuple[float, float, float, float]
    column_centers: pd.Series


def embed(plot, ax):
    if not callable(getattr(ax, 'imshow', None)):
        raise TypeError('ax must be a Matplotlib Axes')
    if getattr(ax, 'name', None) != 'rectilinear' or ax.get_xscale() != 'linear' or ax.get_yscale() != 'linear':
        raise ValueError('native raster coordinates require a linear, rectilinear Axes')
    if plot.style != 'complexheatmap':
        raise ValueError('to_matplotlib requires native complexheatmap style')

    layout = compute_layout(plot)
    width, height = layout['full_w'], layout['full_h']
    sink = OrderedPngSink(width, height)
    sink.font_family = plot._appearance.font_family
    sink.dpi = plot.dpi
    draw_body(plot, sink, layout)
    sink._draw_ops()
    # imshow accepts the RGB channel view directly. Release the scene ops before
    # Matplotlib stores its image data.
    pixels = sink._canvas[..., ::-1]
    del sink

    image = ax.imshow(pixels, extent=(0, width, height, 0), origin='upper',
                      interpolation='nearest', aspect='equal')
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_axis_off()

    body = tuple(layout[key] for key in ('heatmap_x', 'heatmap_y', 'heatmap_w', 'heatmap_h'))
    columns = np.arange(layout['n_cols'])
    boundaries = np.searchsorted(plot.col_breaks, columns, side='right')
    gaps = slice_gaps(plot, 'column')
    offsets = np.r_[0., np.cumsum(gaps)][boundaries] if np.ndim(gaps) else boundaries * gaps
    centers = body[0] + (columns + .5) * layout['cell_w'] + offsets
    return _MatplotlibPanel(image, body, pd.Series(centers, index=plot.col_names, name='x_px'))
