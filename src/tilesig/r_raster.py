"""Optional native raster supersampling and pre-color numeric bin reduction."""
from math import isqrt
import numbers
import numpy as np


_AUTO_MEAN_CELLS = 1_000_000


def raster_by_shape(shape):
    rows, columns = shape
    return bool(max(rows, columns) > 2000 and min(rows, columns) > 10)


def extract(p, kwargs, reducer, *, config=None):
    quality = kwargs.pop('raster_quality', 1)
    if isinstance(quality, (bool, np.bool_)) or not isinstance(quality, numbers.Real) or not np.isfinite(quality) or quality < 1:
        raise ValueError('raster_quality must be finite numeric and at least 1')
    area = isinstance(reducer, str) and reducer == 'area'
    if reducer is not None and not area and not isinstance(reducer, (bool, np.bool_)) and not callable(reducer):
        raise TypeError("raster_resize_mat must be None, boolean, 'area', or callable(block) returning one numeric scalar")
    active = quality != 1 or area or callable(reducer) or bool(reducer)
    config = kwargs.get('config', config)
    if active:
        if kwargs.get('style', getattr(config, 'style', 'complexheatmap')) != 'complexheatmap':
            raise ValueError('raster controls require native complexheatmap style')
        if kwargs.get('rasterized', getattr(config, 'rasterized', True)) is False:
            raise ValueError('raster controls conflict with use_raster=False/rasterized=False')
    p._r_raster_quality = float(quality)
    p._r_auto_reduce = reducer is None
    p._r_raster_reducer = bool(reducer) if reducer is None or isinstance(reducer, (bool, np.bool_)) else reducer


def validate_resolved(p):
    if p._r_raster_quality==1 and p._r_raster_reducer is False:
        return
    if p.style!='complexheatmap':
        raise ValueError('raster controls require native complexheatmap style')
    if isinstance(p.rasterized,(bool,np.bool_)) and not bool(p.rasterized):
        raise ValueError('raster controls conflict with resolved rasterized=False')


def resolved_reducer(p):
    reducer = getattr(p, '_r_raster_reducer', False)
    if reducer is not False or not getattr(p, '_r_auto_reduce', True):
        return reducer
    if p.style != 'complexheatmap' or not p.rasterized:
        return False
    if (getattr(p, '_category_colors', None) is not None or getattr(p, '_cell_mask', None) is not None
            or getattr(p, '_dot_heatmap', False) or getattr(p, '_cell_labels', None) is not None
            or p._visual_options.get('cell_fun') is not None or p._visual_options.get('layer_fun') is not None):
        return False
    values = p._matrix_sorted if p._matrix_sorted is not None else p.df
    rows, columns = values.shape
    return 'area' if rows * columns >= _AUTO_MEAN_CELLS else False


def _block_mean(values, row_edges, column_edges, result, workspace_bytes):
    """Accumulate adjacent disjoint bins in bounded read rectangles."""
    cells = (workspace_bytes - result.nbytes) // 32
    max_height = int(np.diff(row_edges).max())
    max_width = int(np.diff(column_edges).max())
    if cells < max_height * max_width:
        return False
    row_count, column_count = result.shape
    columns_per_read = min(column_count, max(1, isqrt(cells) // max_width),
                           cells // (max_height * max_width))
    rows_per_read = cells // (max_height * max_width * columns_per_read)
    for row in range(0, row_count, rows_per_read):
        stop_row = min(row_count, row + rows_per_read)
        top, bottom = row_edges[row], row_edges[stop_row]
        starts_y = row_edges[row:stop_row] - top
        for column in range(0, column_count, columns_per_read):
            stop_column = min(column_count, column + columns_per_read)
            left, right = column_edges[column], column_edges[stop_column]
            starts_x = column_edges[column:stop_column] - left
            block = np.asarray(values[top:bottom, left:right])
            valid = ~np.isnan(block)
            with np.errstate(invalid='ignore', over='ignore'):
                sums = np.add.reduceat(np.where(valid, block, 0), starts_x, axis=1, dtype=np.float64)
                sums = np.add.reduceat(sums, starts_y, axis=0)
            counts = np.add.reduceat(valid, starts_x, axis=1, dtype=np.int64)
            counts = np.add.reduceat(counts, starts_y, axis=0)
            destination = result[row:stop_row, column:stop_column]
            destination.fill(np.nan)
            np.divide(sums, counts, out=destination, where=counts != 0)
    return True


def reduce_region(values, r0, r1, c0, c1, nr, nc, reducer, *, workspace_bytes=64*1024**2,
                  out_rows=None, out_columns=None):
    """Disjoint ceil-ended bins; True is NaN-aware mean, callable gets a copy.

    The local R2.25.3 resize_matrix implementation has a column-end indexing
    defect. This follows its intended two-dimensional bin boundaries, not that
    upstream first-column-only bug. Numeric inputs remain unchanged.
    """
    if nr < 1 or nc < 1 or nr > r1-r0 or nc > c1-c0:
        raise ValueError('raster reduction dimensions must be positive and no larger than source')
    rows = np.arange(nr) if out_rows is None else np.asarray(out_rows, dtype=int)
    columns = np.arange(nc) if out_columns is None else np.asarray(out_columns, dtype=int)
    if len(rows)*len(columns)*32 > workspace_bytes:
        raise MemoryError('raster reduction output exceeds workspace budget')
    result = np.empty((len(rows), len(columns)), dtype=np.float64)
    if (reducer is True and rows.size and columns.size and np.all(np.diff(rows) == 1)
            and np.all(np.diff(columns) == 1)):
        row_edges = r0 + (np.arange(rows[0], rows[-1] + 2) * (r1 - r0) + nr - 1) // nr
        column_edges = c0 + (np.arange(columns[0], columns[-1] + 2) * (c1 - c0) + nc - 1) // nc
        if _block_mean(values, row_edges, column_edges, result, workspace_bytes):
            return result
    for i, row in enumerate(rows):
        ra = r0 + int(np.ceil(row * (r1-r0) / nr))
        rb = r0 + int(np.ceil((row+1) * (r1-r0) / nr))
        for j, column in enumerate(columns):
            ca = c0 + int(np.ceil(column * (c1-c0) / nc))
            cb = c0 + int(np.ceil((column+1) * (c1-c0) / nc))
            if reducer is True:
                count = 0
                total = 0.
                cells = max(1, workspace_bytes // 32)
                stride_c = min(cb-ca, cells, 4096)
                stride_r = max(1, min(rb-ra, cells // stride_c, 256))
                for rr in range(ra, rb, stride_r):
                    for cc in range(ca, cb, stride_c):
                        block = np.asarray(values[np.ix_(np.arange(rr,min(rb,rr+stride_r)),
                                                         np.arange(cc,min(cb,cc+stride_c)))], dtype=float)
                        valid = ~np.isnan(block)
                        with np.errstate(invalid='ignore', over='ignore'):
                            total += np.sum(block[valid], dtype=np.float64)
                        count += int(valid.sum())
                value = total/count if count else np.nan
            else:
                if (rb-ra)*(cb-ca)*32 > workspace_bytes:
                    raise MemoryError('custom raster reducer bin exceeds workspace budget')
                block = np.array(values[np.ix_(np.arange(ra,rb),np.arange(ca,cb))], dtype=float, copy=True)
                value = reducer(block)
                scalar = np.asarray(value)
                if scalar.ndim != 0 or scalar.dtype.kind not in 'biuf':
                    raise ValueError('raster_resize_mat callable must return one numeric scalar')
            result[i,j] = value
    return result


def _area_weights(first, stop, source_size, target_size, target_start, target_stop):
    """Map a bounded strip of source cells to the overlapping target bins."""
    from scipy.sparse import csr_matrix

    # In integer coordinates each source cell is target_size units long
    # and each destination bin is source_size units long.
    coordinate = np.arange(first, stop, dtype=np.int64) * target_size
    bin_index, remainder = np.divmod(coordinate, source_size)
    leading = np.minimum(target_size, source_size - remainder)
    bins = np.concatenate((bin_index, bin_index + 1))
    lengths = np.concatenate((leading, target_size - leading))
    include = (lengths > 0) & (bins >= target_start) & (bins < target_stop)
    bins = bins[include]
    start, end = int(bins.min()), int(bins.max()) + 1
    source = np.tile(np.arange(stop - first), 2)[include]
    matrix = csr_matrix(
        (lengths[include].astype(np.float64), (bins - start, source)),
        shape=(end - start, stop - first),
    )
    return slice(start - target_start, end - target_start), matrix


def _area_tile(values, bounds, target, rows, columns, workspace_bytes):
    """Separable area integration with bounded source reads."""
    r0, r1, c0, c1 = bounds
    height, width = r1 - r0, c1 - c0
    nr, nc = target
    top, bottom = int(rows[0]), int(rows[-1]) + 1
    left, right = int(columns[0]), int(columns[-1]) + 1
    in_top, in_bottom = top * height // nr, (bottom * height + nr - 1) // nr
    in_left, in_right = left * width // nc, (right * width + nc - 1) // nc

    shape = (bottom - top, right - left)
    tile_bytes = np.prod(shape) * 32
    if tile_bytes + 64 > workspace_bytes:
        raise MemoryError('area raster tile exceeds workspace budget')
    cells = min(
        (workspace_bytes - tile_bytes) // 64,
        getattr(getattr(values, 'source', None), 'max_block_cells', workspace_bytes),
    )
    stride_c = min(in_right - in_left, int(cells), 4096)
    stride_r = min(256, int(cells) // stride_c)
    totals = np.zeros(shape, dtype=np.float64)
    covered = np.zeros(shape, dtype=np.float64)
    for first_c in range(in_left, in_right, stride_c):
        end_c = min(first_c + stride_c, in_right)
        target_c, cw = _area_weights(first_c, end_c, width, nc, left, right)
        col_mass = np.asarray(cw.sum(axis=1)).ravel()
        for first_r in range(in_top, in_bottom, stride_r):
            end_r = min(first_r + stride_r, in_bottom)
            target_r, rw = _area_weights(first_r, end_r, height, nr, top, bottom)
            block = np.asarray(values[r0 + first_r:r0 + end_r, c0 + first_c:c0 + end_c])
            valid = np.isfinite(block)
            if valid.all():
                row_mass = np.asarray(rw.sum(axis=1)).ravel()
                covered[target_r, target_c] += np.multiply.outer(row_mass, col_mass)
            else:
                covered[target_r, target_c] += rw @ (cw @ valid.T).T
                block = np.where(valid, block, 0)
            totals[target_r, target_c] += rw @ (cw @ block.T).T
    np.divide(totals, covered, out=totals, where=covered > 0)
    totals[covered == 0] = np.nan
    return totals


def sampled_tile(p, bounds, display, ty, th, tx, tw, *, reducer=None):
    r0,r1,c0,c1 = bounds
    dh,dw = display
    if reducer is None:
        reducer = resolved_reducer(p)
    if reducer is False or dh >= r1-r0 and dw >= c1-c0:
        rr = np.minimum(r1-1,r0+((np.arange(ty,ty+th)+.5)*(r1-r0)/dh).astype(int))
        cc = np.minimum(c1-1,c0+((np.arange(tx,tx+tw)+.5)*(c1-c0)/dw).astype(int))
        return p._matrix_sorted[np.ix_(rr,cc)]
    nr,nc = min(r1-r0,dh),min(c1-c0,dw)
    rr = np.minimum(nr-1,((np.arange(ty,ty+th)+.5)*nr/dh).astype(int))
    cc = np.minimum(nc-1,((np.arange(tx,tx+tw)+.5)*nc/dw).astype(int))
    rows,ri = np.unique(rr,return_inverse=True)
    columns,ci = np.unique(cc,return_inverse=True)
    budget = min(getattr(p, 'workspace_bytes', 64*1024**2), 64*1024**2)
    if isinstance(reducer, str) and reducer == 'area':
        values = p._matrix_sorted
        if (not p.z_score and getattr(p, 'scale', None) in (None, 'none')
                and p.row_compression == p.col_compression == 1):
            # Clip the averaged value to the colour scale, preserving
            # contributions from source values beyond its endpoints.
            values = p._matrix_raw_sorted
        reduced = _area_tile(values, bounds, (nr, nc), rows, columns, budget)
    else:
        reduced = reduce_region(p._matrix_sorted,r0,r1,c0,c1,nr,nc,reducer,
                                workspace_bytes=budget,out_rows=rows,out_columns=columns)
    return reduced[np.ix_(ri,ci)]
