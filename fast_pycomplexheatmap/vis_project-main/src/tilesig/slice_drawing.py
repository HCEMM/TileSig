"""Opt-in slice drawing with stable labels and no full-grid coordinates."""
from dataclasses import dataclass, field
from html import escape
import numbers

import numpy as np
from .slice_geometry import slice_gaps
from .graphics import color as svg_color


def _finite(value, name, *, positive=False):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real) or not np.isfinite(value):
        raise ValueError(f'{name} must be finite numeric')
    if positive and value <= 0:
        raise ValueError(f'{name} must be positive')
    return float(value)


@dataclass(frozen=True)
class HeatmapSliceContext:
    """One displayed row-slice/column-slice intersection.

    Slice numbers and cell indices are zero-based. Geometry is in canvas pixels.
    Values are obtained lazily; they are displayed values after transformations,
    with categorical codes decoded to labels, in a read-only array. Keep this
    object only for the duration of its callback. Drawing helper sizes are pt.
    """
    row_slice: int
    column_slice: int
    row_ids: tuple
    column_ids: tuple
    x: float
    y: float
    width: float
    height: float
    _plotter: object = field(repr=False, compare=False)
    _sink: object = field(repr=False, compare=False)
    _bounds: tuple = field(repr=False)

    @property
    def values(self):
        r0, r1, c0, c1 = self._bounds
        values = np.asarray(self._plotter._matrix_sorted[r0:r1, c0:c1])
        labels = getattr(self._plotter, '_category_labels', None)
        if labels is not None:
            values = np.array([[labels.get(int(v), None) if np.isfinite(v) else None
                                for v in row] for row in values], dtype=object)
        else:
            values = values.view()
        values.flags.writeable = False
        return values

    def cell_center(self, row, column):
        """Canvas-pixel centre of one local cell; bounds checked."""
        for index, size in [(row, len(self.row_ids)), (column, len(self.column_ids))]:
            if isinstance(index, (bool, np.bool_)) or not isinstance(index, numbers.Integral) or not 0 <= index < size:
                raise IndexError('slice cell index must be a zero-based integer within the slice')
        return (self.x + (column + .5) * self.width / len(self.column_ids),
                self.y + (row + .5) * self.height / len(self.row_ids))

    def rect(self, *, fill=None, stroke='black', line_width=1):
        """Draw the slice rectangle; line width in points."""
        width = _finite(line_width, 'line_width')
        if width < 0:raise ValueError('line_width must be nonnegative')
        self._sink.write(f'<rect x="{self.x}" y="{self.y}" width="{self.width}" height="{self.height}" '
                         f'fill="{svg_color(fill)}" stroke="{svg_color(stroke)}" '
                         f'stroke-width="{self._plotter._appearance.pt(width)}"/>')

    def text(self, text, *, x=.5, y=.5, font_size=10, color='black'):
        """Draw centred text; x/y are fractions of slice width/height."""
        x = _finite(x, 'x');y = _finite(y, 'y')
        size = self._plotter._appearance.pt(_finite(font_size, 'font_size', positive=True))
        family = escape(self._plotter._appearance.font_family, quote=True)
        self._sink.write(f'<text x="{self.x+x*self.width}" y="{self.y+y*self.height}" '
                         f'font-size="{size}" font-family="{family}" fill="{svg_color(color)}" '
                         f'text-anchor="middle" dominant-baseline="middle">{escape(str(text))}</text>')

    def line(self, x1, y1, x2, y2, *, color='black', line_width=1):
        """Draw a line between fractional slice coordinates; width in points."""
        x1,y1,x2,y2 = [_finite(v,n) for v,n in zip((x1,y1,x2,y2), ('x1','y1','x2','y2'))]
        width = _finite(line_width, 'line_width')
        if width < 0:raise ValueError('line_width must be nonnegative')
        self._sink.write(f'<line x1="{self.x+x1*self.width}" y1="{self.y+y1*self.height}" '
                         f'x2="{self.x+x2*self.width}" y2="{self.y+y2*self.height}" '
                         f'stroke="{svg_color(color)}" stroke-width="{self._plotter._appearance.pt(width)}"/>')


def draw_slices(plotter, sink, x, y, cell_width, cell_height):
    callback = plotter._visual_options.get('slice_fun')
    if callback is None:return
    from .appearance import _coord
    nr,nc = plotter._matrix_sorted.shape
    for ri,(r0,r1) in enumerate(plotter._get_bounds(nr, plotter.row_breaks)):
        for ci,(c0,c1) in enumerate(plotter._get_bounds(nc, plotter.col_breaks)):
            ctx = HeatmapSliceContext(ri,ci,tuple(map(str,plotter.row_names[r0:r1])),
                tuple(map(str,plotter.col_names[c0:c1])),
                x+_coord(c0,cell_width,plotter.col_breaks,slice_gaps(plotter,'column')),
                y+_coord(r0,cell_height,plotter.row_breaks,slice_gaps(plotter,'row')),
                (c1-c0)*cell_width,(r1-r0)*cell_height,plotter,sink,(r0,r1,c0,c1))
            callback(ctx)
