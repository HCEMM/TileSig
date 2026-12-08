"""Explicit axis scaling for ordinary numeric heatmaps."""
import numpy as np


SCALES = ('none', 'row_zscore', 'column_zscore', 'row_minmax', 'column_minmax')


def scale_matrix(frame, mode):
    """Reduce observed values in float64; return the native float32 display matrix."""
    axis = 1 if mode.startswith('row_') else 0
    values = frame.to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
    if mode.endswith('minmax'):
        lower = np.nanmin(values, axis=axis, keepdims=True)
        spread = np.nanmax(values, axis=axis, keepdims=True) - lower
        values -= lower
    else:
        count = np.sum(np.isfinite(values), axis=axis, keepdims=True)
        values -= np.nanmean(values, axis=axis, keepdims=True)
        np.nan_to_num(values, copy=False, nan=0., posinf=0., neginf=0.)
        squares = np.einsum('ij,ij->i' if axis == 1 else 'ij,ij->j', values, values)
        spread = np.sqrt(np.expand_dims(squares, axis) / np.maximum(count - 1, 1))

    np.divide(values, np.where(spread > 0, spread, 1), out=values)
    np.nan_to_num(values, copy=False, nan=0., posinf=0., neginf=0.)
    return np.ascontiguousarray(values, dtype=np.float32)


def color_limits(values, mode, vmin, vmax, symmetric):
    if mode.endswith('minmax'):
        lower, upper = 0., 1.
    else:
        lower, upper = float(values.min()), float(values.max())
        if symmetric and vmin is None and vmax is None:
            limit = max(abs(lower), abs(upper)) or 1.
            lower, upper = -limit, limit
    lower = lower if vmin is None else float(vmin)
    upper = upper if vmax is None else float(vmax)
    if not np.isfinite([lower, upper]).all() or lower > upper:
        raise ValueError('scale requires finite ordered colour limits (vmin <= vmax)')
    return lower, upper
