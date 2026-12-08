"""Array and interval helpers with explicit Python indexing and coordinates.

All array indices are zero-based. Genomic coordinates default to zero-based,
half-open [start,end); optional one_based_closed conversion is explicit for signals
and windows. Genome windows and assembly labels must be passed explicitly.
"""
from __future__ import annotations
from collections.abc import Mapping
import numpy as np
import pandas as pd

__all__ = ['dist2','pindex','restore_matrix','subset_matrix_by_row','subset_vector',
           'bin_genome','normalize_genomic_signals_to_bins']


def dist2(x, pairwise_fun=None, *, condensed=False):
    """Symmetric row-pair distances, square by default or SciPy condensed order.

    Custom functions accept two row objects (including variable-length lists).
    The function must return one finite nonnegative number. No missing-value
    deletion, implicit normalization, or clustering is performed.
    """
    rows = (list(x.to_numpy()) if isinstance(x,pd.DataFrame) else
            list(x.values()) if isinstance(x,Mapping) else list(x))
    n = len(rows)
    if n < 2:
        raise ValueError('x must contain at least two rows')
    result = np.zeros((n,n),dtype=float)
    if pairwise_fun is None:
        pairwise_fun = lambda a,b: np.linalg.norm(np.asarray(a,dtype=float)-np.asarray(b,dtype=float))
    for i in range(n):
        for j in range(i+1,n):
            distance = float(pairwise_fun(rows[i],rows[j]))
            if not np.isfinite(distance) or distance < 0:
                raise ValueError('Pairwise distances must be finite and nonnegative')
            result[i,j] = result[j,i] = distance
    return result[np.triu_indices(n,1)] if condensed else result


def _indices(index,n):
    values = np.atleast_1d(index)
    if values.dtype.kind not in 'iu' or np.any(values < 0) or np.any(values >= n):
        raise IndexError('Indices must be zero-based integers within array bounds')
    return values.astype(int)


def pindex(m,i,j):
    """Extract paired row/column positions from a 2D or 3D array.

    A scalar i or j broadcasts. Unlike ordinary NumPy indexing, negative indices
    are rejected so accidental R-to-Python off-by-one conversions are visible.
    """
    data = np.asarray(m)
    if data.ndim not in (2,3):
        raise ValueError('m must have two or three dimensions')
    rows,cols = _indices(i,data.shape[0]),_indices(j,data.shape[1])
    if len(rows) != len(cols) and len(rows) != 1 and len(cols) != 1:
        raise ValueError('i and j must have equal lengths or be scalar')
    rows,cols = np.broadcast_arrays(rows,cols)
    return data[rows,cols]


def subset_matrix_by_row(x,i):
    """Select rows, preserving a two-dimensional result for scalar selection."""
    if isinstance(x,pd.DataFrame):
        result = x.iloc[i]
        return result.to_frame().T if isinstance(result,pd.Series) else result
    data = np.asarray(x)
    if data.ndim != 2:
        raise ValueError('x must be a matrix')
    return data[np.atleast_1d(i)] if not isinstance(i,slice) else data[i]


def subset_vector(x,i):
    return np.asarray(x)[i]


def restore_matrix(j,i,x,y):
    """Return original zero-based positions arranged top-to-bottom, left-to-right.

    Inputs must describe a complete rectangular Cartesian grid with one cell per
    row/column pair. x increases left-to-right and y increases bottom-to-top.
    """
    j,i,x,y = map(np.asarray,(j,i,x,y))
    if not (j.ndim == i.ndim == x.ndim == y.ndim == 1) or len({len(j),len(i),len(x),len(y)}) != 1:
        raise ValueError('j, i, x and y must be equal-length vectors')
    nr,nc = len(np.unique(i)),len(np.unique(j))
    if not nr or not nc or len(i) != nr*nc or len(set(zip(i,j))) != len(i):
        raise ValueError('Cells must form a complete rectangular grid with unique row/column pairs')
    if not np.isfinite(x.astype(float)).all() or not np.isfinite(y.astype(float)).all():
        raise ValueError('Coordinates must be finite')
    row_y = {row:np.unique(y[i == row]) for row in np.unique(i)}
    col_x = {col:np.unique(x[j == col]) for col in np.unique(j)}
    if any(len(v) != 1 for v in list(row_y.values())+list(col_x.values())):
        raise ValueError('Each row/column must have one consistent coordinate')
    row_order = sorted(row_y,key=lambda r:-row_y[r][0])
    col_order = sorted(col_x,key=lambda c:col_x[c][0])
    lookup = {(row,col):k for k,(row,col) in enumerate(zip(i,j))}
    return np.array([[lookup[row,col] for col in col_order] for row in row_order],dtype=int)


def bin_genome(chrom_sizes, bins=2000, bin_size=None,*,coordinates='zero_based_half_open',
               chrom_order=None,assembly=None):
    """Tile explicitly supplied chromosome lengths into coordinate windows.

    ``chrom_sizes`` is an insertion-ordered mapping or two-column DataFrame.
    Assembly-name lookup is intentionally unsupported: no network or mutable
    global genome state is used. Last bins are clipped to chromosome length.
    The default coordinates are zero-based and half-open.
    """
    if isinstance(chrom_sizes,pd.DataFrame):
        if chrom_sizes.shape[1] != 2:
            raise ValueError('chrom_sizes DataFrame must have two columns')
        if not chrom_sizes.iloc[:,0].is_unique:raise ValueError('Chromosome names must be unique')
        chrom_sizes = dict(chrom_sizes.itertuples(index=False,name=None))
    if not isinstance(chrom_sizes,Mapping) or not chrom_sizes:
        raise ValueError('Provide explicit chromosome lengths as a mapping or two-column DataFrame')
    if any(not isinstance(v,(int,np.integer)) or v <= 0 for v in chrom_sizes.values()):
        raise ValueError('Chromosome lengths must be positive integers')
    if bin_size is None:
        if bins <= 0:
            raise ValueError('bins must be positive')
        bin_size = max(1,round(sum(int(length) for length in chrom_sizes.values())/bins))
    if not isinstance(bin_size,(int,np.integer)) or bin_size < 1:
        raise ValueError('bin_size must be a positive integer')
    from .genomic import convert_intervals, _chrom_order
    order=_chrom_order(list(chrom_sizes),chrom_order) or list(chrom_sizes)
    result=pd.DataFrame([(chrom,start,min(start+bin_size,chrom_sizes[chrom])) for chrom in order if chrom in chrom_sizes
                         for start in range(0,chrom_sizes[chrom],bin_size)],columns=['chrom','start','end'])
    return convert_intervals(result,output_coordinates=coordinates,chrom_order=chrom_order,assembly=assembly)


def _intervals(frame,coordinates='zero_based_half_open',**options):
    from .genomic import convert_intervals
    result=pd.DataFrame(frame).copy()
    if not {'start','end'}<=set(result.columns) and result.shape[1]>=3:
        result=result.rename(columns=dict(zip(result.columns[:3],['chrom','start','end'])))
    result.attrs=dict(getattr(frame,'attrs',{}))
    result=convert_intervals(result,coordinates=coordinates,**options)
    if (result.end<=result.start).any():raise ValueError('Intervals must have nonnegative start and positive width')
    return result


def _covered_width(starts,ends):
    width = 0
    last_start = last_end = None
    for start,end in sorted(zip(starts,ends)):
        if last_end is None:
            last_start,last_end = start,end
        elif start > last_end:
            width += last_end-last_start
            last_start,last_end = start,end
        else:
            last_end = max(last_end,end)
    return width+(last_end-last_start if last_end is not None else 0)


def normalize_genomic_signals_to_bins(gr,value=None,*,value_column=None,method='weighted',
                                      empty_value=np.nan,window=None,coordinates='zero_based_half_open',
                                      window_coordinates='zero_based_half_open',strand_policy='ignore',assembly=None):
    """Aggregate interval overlaps into an explicitly supplied window DataFrame.

    ``weighted`` averages by overlap width; overlapping signals count separately.
    ``absolute`` averages records. ``w0`` blends the weighted mean across the
    union-covered fraction with ``empty_value`` across uncovered bases. Categorical
    signals select the label with greatest total overlap (lexical tie break).
    With no values, the default returns overlap booleans. Use method='coverage'
    without values for a 'coverage' column of union-covered fractions in [0, 1],
    with 0 for windows without overlaps. A callable receives (values,widths,bin_width).
    Signals/windows may be one-based closed via ``coordinates``/``window_coordinates``.
    Separate strand mode matches +, -, * literally; default ignores strand. Runtime is O(windows * signals per chromosome).
    """
    if window is None:
        raise ValueError('Pass explicit window bins from bin_genome()')
    from .genomic import _assembly
    assembly=_assembly([gr,window],assembly)
    source = _intervals(gr,coordinates,strand_policy=strand_policy,assembly=assembly)
    windows = _intervals(window,window_coordinates,strand_policy=strand_policy,assembly=assembly)
    if source.attrs['range_kind']!=windows.attrs['range_kind']:
        raise ValueError('Cannot mix unnamed ranges and named genomic intervals')
    if value is not None and value_column is not None:
        raise ValueError('Use either value or value_column')
    coverage = isinstance(method,str) and method=='coverage'
    if coverage and (value is not None or value_column is not None):
        raise ValueError('coverage uses interval coordinates without value or value_column')
    columns = ['coverage'] if coverage else None
    if value_column is not None:
        columns = list(np.atleast_1d(value_column))
        value = source.loc[:,columns].to_numpy()
    occupancy = value is None
    if occupancy:
        data = None
        ncols = 1
        categorical = False
    else:
        data = np.asarray(value)
        if data.ndim == 1:
            data = data[:,None]
        if data.ndim != 2 or len(data) != len(source):
            raise ValueError('value must have one row per signal interval')
        ncols = data.shape[1]
        categorical = not (np.issubdtype(data.dtype,np.number) or np.issubdtype(data.dtype,np.bool_))
        if categorical and ncols != 1:
            raise ValueError('Categorical signals require one value column')
    if not callable(method) and method not in ('weighted','w0','absolute','coverage'):
        raise ValueError('method must be weighted, w0, absolute, coverage or a callable')
    empty = np.broadcast_to(np.asarray(empty_value),(ncols,))
    output = np.zeros((len(windows),1),dtype=float if coverage else bool) if occupancy else np.tile(empty,(len(windows),1)).astype(object if categorical else float)
    groups = {chrom:np.flatnonzero(source.chrom.to_numpy() == chrom) for chrom in source.chrom.unique()}
    for k,win in enumerate(windows.itertuples(index=False)):
        ids = groups.get(win.chrom,np.array([],dtype=int))
        if strand_policy=='separate':ids=ids[source.strand.to_numpy()[ids]==win.strand]
        starts = np.maximum(source.start.to_numpy()[ids],win.start)
        ends = np.minimum(source.end.to_numpy()[ids],win.end)
        hit = ends > starts
        ids,starts,ends = ids[hit],starts[hit],ends[hit]
        if not len(ids):
            continue
        if occupancy:
            output[k,0] = _covered_width(starts,ends)/(win.end-win.start) if coverage else True
            continue
        widths = ends-starts
        values = data[ids]
        bin_width = win.end-win.start
        if callable(method):
            output[k] = method(values,widths,bin_width)
        elif categorical:
            totals = {}
            for label,width in zip(values[:,0],widths):
                totals[label] = totals.get(label,0)+int(width)
            output[k,0] = sorted(totals,key=lambda label:(-totals[label],str(label)))[0]
        elif method == 'absolute':
            output[k] = values.mean(axis=0)
        else:
            average = np.average(values,axis=0,weights=widths)
            if method == 'w0':
                covered = _covered_width(starts,ends)
                # Fully covered windows do not acquire NaN from NaN * zero.
                output[k] = average if covered == bin_width else (average*covered+empty*(bin_width-covered))/bin_width
            else:
                output[k] = average
    names = [f'{row.chrom}:{row.start}-{row.end}' for row in windows.itertuples(index=False)]
    if strand_policy=='separate':names=[f'{name}:{strand}' for name,strand in zip(names,windows.strand)]
    result=pd.DataFrame(output,index=names,columns=columns if columns is not None else range(ncols))
    result.attrs=windows.attrs.copy()
    return result
