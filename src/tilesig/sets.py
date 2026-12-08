"""Finite-set combination matrices for UpSet.

Matrices contain set-selection bits, not element counts. Columns are combination
sets by default; ``membership`` retains the element-by-set binary source table.
Indexing is Python zero-based. One-dimensional indexing always selects combinations.
"""
from __future__ import annotations
from collections.abc import Mapping
from collections import Counter
from copy import deepcopy
from numbers import Integral
from itertools import combinations
import numpy as np
import pandas as pd

__all__ = ['CombinationMatrix', 'make_comb_mat', 'list_to_matrix', 'matrix_to_list',
           'set_name', 'set_size', 'comb_name', 'comb_size', 'comb_degree',
           'complement_size', 'extract_comb', 'order_comb_mat', 'full_comb_code',
           'normalize_comb_mat', 'comb_summary', 'format_comb_mat']


def _sorted_unique(values):
    values = list(dict.fromkeys(values))
    try:
        return sorted(values)
    except TypeError:
        return sorted(values, key=lambda x: (type(x).__name__, str(x)))


def _measure(value_fun,items):
    raw=value_fun(items)
    # Preserve exact integral coverage even above uint64; never round via float.
    if isinstance(raw,Integral) and not isinstance(raw,(bool,np.bool_)):
        if raw>=0:return int(raw)
    value=np.asarray(raw)
    if value.ndim==0 and value.dtype.kind in 'iuf' and np.isfinite(value) and value>=0:
        return value.item()
    raise ValueError('value_fun must return one finite nonnegative number')


def _count_array(counts,custom):
    values=list(counts)
    if not custom:return np.asarray(values,dtype=int)
    integers=[v for v in values if isinstance(v,Integral)]
    # Mixed signed/unsigned values otherwise silently promote to float64. Mixed
    # fractional/integral measures must likewise retain large exact integers.
    exact=any(abs(int(v))>np.iinfo(np.int64).max for v in integers)
    exact=exact or (len(integers)!=len(values) and any(abs(int(v))>2**53 for v in integers))
    return np.asarray(values,dtype=object if exact else None)


def list_to_matrix(data, universal_set=None):
    """Convert named finite sets to a sorted element-by-set integer DataFrame."""
    if not isinstance(data, Mapping) or not data:
        raise ValueError('data must be a nonempty mapping of set names to iterables')
    items = {name: set(values) for name, values in data.items()}
    universe = _sorted_unique(universal_set if universal_set is not None else
                              (x for values in items.values() for x in values))
    return pd.DataFrame({name: [int(x in values) for x in universe]
                         for name, values in items.items()}, index=universe, dtype=np.int8)


def matrix_to_list(data):
    """Convert a binary element-by-set DataFrame to named element lists."""
    frame = _binary_frame(data)
    return {name: frame.index[frame[name].astype(bool)].tolist() for name in frame.columns}


def _binary_frame(data):
    if not isinstance(data,pd.DataFrame) and np.asarray(data).ndim != 2:
        raise ValueError('data must be two-dimensional')
    frame = data.copy() if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    if not frame.columns.is_unique or not frame.index.is_unique:
        raise ValueError('set names and element identifiers must be unique')
    if frame.ndim != 2:
        raise ValueError('data must be two-dimensional')
    cols = [c for c in frame.columns if (pd.api.types.is_numeric_dtype(frame[c]) or
            pd.api.types.is_bool_dtype(frame[c])) and frame[c].dropna().isin([0,1]).all()]
    if not cols:
        raise ValueError('No binary or logical set columns found')
    frame = frame[cols].fillna(0).astype(np.int8)
    if not frame.columns.is_unique or not frame.index.is_unique:
        raise ValueError('set names and element identifiers must be unique')
    return frame


def full_comb_code(n, complement=False):
    """All codes ordered by decreasing degree, then descending binary bits."""
    if not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError('n must be a positive integer')
    if n > 20:
        raise ValueError('Enumerating all combinations is limited to 20 sets')
    codes = [format(i, f'0{n}b') for i in range(0 if complement else 1, 2**n)]
    return sorted(codes, key=lambda c: (c.count('1'), c), reverse=True)


def _selector(index, labels):
    if isinstance(index, slice):
        return np.arange(len(labels))[index]
    values = np.atleast_1d(index)
    if values.dtype.kind == 'b':
        if len(values) != len(labels):
            raise IndexError('Boolean selector has incorrect length')
        return np.flatnonzero(values)
    if values.dtype.kind in 'iu':
        result = values.astype(int)
        if np.any(result >= len(labels)) or np.any(result < -len(labels)):
            raise IndexError('Index out of range')
        return result % len(labels) if len(labels) else result
    lookup = {name: i for i, name in enumerate(labels)}
    try:
        return np.asarray([lookup[v] for v in values], dtype=int)
    except KeyError as exc:
        raise KeyError(f'Unknown name: {exc.args[0]}') from exc


class CombinationMatrix:
    """Explicit combination codes, counts, membership and source identifiers.

    ``subset_sets`` recomputes counts from source membership. Removing sets using
    two-dimensional indexing is rejected to prevent stale/misleading counts.
    """
    def __init__(self, membership, codes, counts, mode='distinct', set_on_rows=True,
                 unknown_complement=False,value_fun=None):
        self.membership = membership.copy()
        self.mode = mode
        self.set_on_rows = bool(set_on_rows)
        self._codes = tuple(codes)
        self._counts = _count_array(counts,value_fun is not None)
        self._value_fun=value_fun
        self._unknown_complement = unknown_complement
        zero='0'*len(membership.columns)
        self._complement_measure=self._counts[self._codes.index(zero)] if zero in self._codes else 0
        bits = np.asarray([[int(x) for x in c] for c in codes],dtype=np.int8)
        self._bits = bits.reshape(len(codes), len(membership.columns)).T

    def _spawn(self,membership,codes,counts,*,set_on_rows=None,unknown_complement=None):
        result=CombinationMatrix(membership,codes,counts,self.mode,
                                 self.set_on_rows if set_on_rows is None else set_on_rows,
                                 self._unknown_complement if unknown_complement is None else unknown_complement,
                                 self._value_fun)
        if hasattr(self,'_interval_data'):result._interval_data=self._interval_data.copy(deep=True)
        result._complement_measure=self._complement_measure
        return result

    @property
    def matrix(self):
        return (self._bits if self.set_on_rows else self._bits.T).copy()

    @property
    def shape(self):
        return self.matrix.shape

    @property
    def set_names(self):
        return set_name(self)

    @property
    def combination_names(self):
        return comb_name(self)

    @property
    def counts(self):
        return comb_size(self)

    @property
    def T(self):
        return self.transpose()

    def transpose(self):
        return self._spawn(self.membership,self._codes,self._counts,set_on_rows=not self.set_on_rows)

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.matrix,dtype=dtype)

    def __len__(self):
        return self.shape[0]

    def __getitem__(self, index):
        if isinstance(index, tuple):
            if len(index) != 2:
                raise IndexError('Use two-dimensional matrix indexing')
            set_index, index = index if self.set_on_rows else index[::-1]
            selected = _selector(set_index,set_name(self))
            if not np.array_equal(selected,np.arange(len(set_name(self)))):
                raise ValueError('Use subset_sets() to recompute combinations after removing or reordering sets')
        positions = _selector(index,list(self._codes))
        return self._spawn(self.membership,[self._codes[i] for i in positions],self._counts[positions])

    def subset_sets(self, names):
        if self._unknown_complement:
            raise ValueError('Cannot recompute sets when complement identities are unknown')
        positions = _selector(names,set_name(self))
        if len(set(positions.tolist())) != len(positions):
            raise ValueError('Repeated set names are not supported')
        result=make_comb_mat(self.membership.iloc[:,positions],mode=self.mode,
                             set_on_rows=self.set_on_rows,value_fun=self._value_fun)
        if hasattr(self,'_interval_data'):result._interval_data=self._interval_data.copy(deep=True)
        return result

    def __str__(self):
        return format_comb_mat(self)

    def __repr__(self):
        return f'CombinationMatrix({len(set_name(self))} sets, {len(self._codes)} combinations, mode={self.mode!r})'


def make_comb_mat(data, mode='distinct', *, top_n_sets=None, min_set_size=0,
                  universal_set=None, complement_size=None, set_on_rows=True,value_fun=None,
                  intervals=False,coordinates='zero_based_half_open',strand_policy='ignore',
                  chrom_order=None,assembly=None):
    """Build combinations from finite sets, a binary matrix, or explicit intervals.

    Nonbinary DataFrame columns are excluded. Missing binary values become zero.
    Intersect/union enumerate at most 20 sets; distinct supports arbitrary set
    counts. ``complement_size`` may supply a count without known element identities.
    ``value_fun`` measures a list of distinct selected element identifiers instead
    of counting it. ``intervals=True`` accepts chrom/start/end DataFrames, uses
    zero-based half-open regions, and passes reduced range frames to value_fun.
    """
    if mode not in ('distinct','intersect','union'):
        raise ValueError('mode must be distinct, intersect or union')
    if value_fun is not None and not callable(value_fun):raise ValueError('value_fun must be callable')
    if intervals:
        from .interval_sets import make_interval_comb_mat
        return make_interval_comb_mat(data,mode=mode,top_n_sets=top_n_sets,min_set_size=min_set_size,
                                     universal_set=universal_set,complement_size=complement_size,
                                     set_on_rows=set_on_rows,value_fun=value_fun,coordinates=coordinates,
                                     strand_policy=strand_policy,chrom_order=chrom_order,assembly=assembly)
    if coordinates!='zero_based_half_open' or strand_policy!='ignore' or chrom_order is not None or assembly is not None:
        raise ValueError('Genomic policies require intervals=True')
    frame = list_to_matrix(data) if isinstance(data,Mapping) else _binary_frame(data)
    if universal_set is not None:
        universe = _sorted_unique(universal_set)
        frame = frame.reindex(universe,fill_value=0)
    sizes = frame.sum(axis=0) if value_fun is None else pd.Series({name:_measure(value_fun,frame.index[frame[name].astype(bool)].tolist()) for name in frame.columns})
    keep = [name for name in frame.columns if sizes[name] >= min_set_size]
    if top_n_sets is not None and np.isfinite(top_n_sets):
        if int(top_n_sets) != top_n_sets or top_n_sets < 1:
            raise ValueError('top_n_sets must be a positive integer')
        largest = set(sorted(keep,key=lambda c:-sizes[c])[:int(top_n_sets)])
        keep = [name for name in keep if name in largest]
    frame = frame[keep]
    if not len(keep):
        raise ValueError('No sets remain after filtering')
    values = frame.to_numpy(dtype=bool)
    observed = [''.join('1' if x else '0' for x in row) for row in values]
    zero = '0'*len(keep)
    observed_counts = Counter(observed)
    if mode == 'distinct':
        if value_fun is None:counts = {code: count for code,count in observed_counts.items() if code != zero}
        else:
            groups={}
            for item,code in zip(frame.index,observed):groups.setdefault(code,[]).append(item)
            counts={code:_measure(value_fun,items) for code,items in groups.items() if code!=zero}
    else:
        counts = {}
        for code in full_comb_code(len(keep)):
            query = np.asarray(list(code),dtype=int).astype(bool)
            mask = np.all(values[:,query],axis=1) if mode == 'intersect' else np.any(values[:,query],axis=1)
            count = int(mask.sum()) if value_fun is None else _measure(value_fun,frame.index[mask].tolist())
            if mask.any():
                counts[code] = count
    zero_count = observed_counts.get(zero,0) if value_fun is None else _measure(value_fun,frame.index[~values.any(axis=1)].tolist())
    unknown = False
    if universal_set is None and complement_size is not None:
        if not np.isscalar(complement_size) or not np.isfinite(complement_size) or complement_size < 0 or (value_fun is None and int(complement_size)!=complement_size):
            raise ValueError('complement_size must be finite and nonnegative (an integer without value_fun)')
        unknown = complement_size != zero_count
        zero_count = int(complement_size) if value_fun is None else complement_size
    if zero_count or universal_set is not None or complement_size is not None:
        counts[zero] = zero_count
    codes = sorted(counts,key=lambda c:(c.count('1'),c),reverse=True)
    return CombinationMatrix(frame,codes,[counts[c] for c in codes],mode,set_on_rows,unknown,value_fun)


def set_name(m):
    return m.membership.columns.tolist()


def set_size(m):
    if m._value_fun is None:return m.membership.sum(axis=0).astype(int)
    values=[_measure(m._value_fun,m.membership.index[m.membership[name].astype(bool)].tolist()) for name in m.membership.columns]
    return pd.Series(_count_array(values,True),index=m.membership.columns)


def comb_name(m, readable=False):
    if not readable:
        return list(m._codes)
    names = set_name(m)
    if m.mode == 'distinct':
        return ['&'.join(str(name) if bit == '1' else f'(!{name})' for name,bit in zip(names,c)) for c in m._codes]
    sep = '&' if m.mode == 'intersect' else '|'
    return [sep.join(str(name) for name,bit in zip(names,c) if bit == '1') for c in m._codes]


def comb_size(m, degree=None):
    result = pd.Series(m._counts.copy(),index=comb_name(m))
    return result if degree is None else result[comb_degree(m).isin(np.atleast_1d(degree))]


def comb_degree(m):
    return pd.Series([c.count('1') for c in m._codes],index=comb_name(m),dtype=int)


def complement_size(m):
    value=comb_size(m).get('0'*len(set_name(m)),0)
    return value.item() if isinstance(value,np.generic) else value


def extract_comb(m, code):
    if not isinstance(code,str) or len(code) != len(set_name(m)) or set(code)-{'0','1'}:
        raise ValueError('Invalid combination name')
    if code not in m._codes:
        if hasattr(m,'_interval_data'):return m._interval_data.iloc[:0].reset_index(drop=True).copy()
        return []
    if set(code) == {'0'}:
        if m._unknown_complement:
            raise ValueError('Complement element identities are unknown; only its size was provided')
        mask = ~m.membership.to_numpy(dtype=bool).any(axis=1)
    else:
        query = np.asarray(list(code),dtype=int).astype(bool)
        values = m.membership.to_numpy(dtype=bool)
        mask = np.all(values == query,axis=1) if m.mode == 'distinct' else (
            np.all(values[:,query],axis=1) if m.mode == 'intersect' else np.any(values[:,query],axis=1))
    ids=m.membership.index[mask].tolist()
    if hasattr(m,'_interval_data'):
        from .interval_sets import reduce_intervals
        return reduce_intervals(m._interval_data.loc[ids])
    return ids


def order_comb_mat(m, decreasing=True, on='comb_set'):
    """Return zero-based order by degree/bits, or by set size (stable ties)."""
    if on == 'set':
        sizes = set_size(m).to_numpy()
        return np.argsort(-sizes if decreasing else sizes,kind='stable')
    if on != 'comb_set':
        raise ValueError('on must be comb_set or set')
    return np.asarray(sorted(range(len(m._codes)),key=lambda i:(m._codes[i].count('1'),m._codes[i]),reverse=decreasing),dtype=int)


def normalize_comb_mat(*matrices, full_comb_sets=False, complement_set=False):
    """Align queries and evaluate them against each retained source membership.

    Missing sets are empty. New union queries may therefore have nonzero sizes.
    Combination subsets retain source membership: requested queries can restore
    previously omitted combinations. Unknown complement identities stay unknown.
    """
    if len(matrices) == 1 and isinstance(matrices[0],(list,tuple)):
        matrices = tuple(matrices[0])
    if not matrices:
        raise ValueError('Provide at least one combination matrix')
    if len({m.set_on_rows for m in matrices}) > 1 or len({m.mode for m in matrices}) > 1:
        raise ValueError('Matrices must have the same orientation and mode')
    names = _sorted_unique(name for m in matrices for name in set_name(m))
    aligned = []
    for m in matrices:
        frame = m.membership.reindex(columns=names,fill_value=0)
        old_names = set_name(m)
        codes = [''.join(c[old_names.index(name)] if name in old_names else '0' for name in names) for c in m._codes]
        aligned.append((m,frame,dict(zip(codes,m._counts))))
    codes = set(full_comb_code(len(names))) if full_comb_sets else set(c for _,_,counts in aligned for c in counts)
    if complement_set:
        codes.add('0'*len(names))
    codes = sorted(codes,key=lambda c:(c.count('1'),c),reverse=True)
    result=[]
    for m,frame,old_counts in aligned:
        values=frame.to_numpy(dtype=bool)
        counts=[]
        for code in codes:
            query=np.array(list(code),dtype=int).astype(bool)
            if not query.any() and m._unknown_complement:
                counts.append(m._complement_measure);continue
            mask=(~values.any(axis=1) if not query.any() else
                  np.all(values==query,axis=1) if m.mode=='distinct' else
                  np.all(values[:,query],axis=1) if m.mode=='intersect' else
                  np.any(values[:,query],axis=1))
            ids=frame.index[mask].tolist()
            counts.append((len(ids) if m._value_fun is None else _measure(m._value_fun,ids)) if ids else 0)
        result.append(m._spawn(frame,codes,counts))
    return result[0] if len(matrices) == 1 else result


def comb_summary(m):
    """Independent structured equivalent of R str.comb_mat metadata."""
    return {'set_names':set_name(m),'combination_names':comb_name(m),
            'set_sizes':set_size(m).to_dict(),'combination_sizes':comb_size(m).to_dict(),
            'degrees':comb_degree(m).to_dict(),'mode':m.mode,'set_on_rows':m.set_on_rows,
            'membership_shape':tuple(m.membership.shape),
            'complement_size':complement_size(m),
            'complement_identities':'unknown' if m._unknown_complement else 'known',
            'interval_policy':deepcopy(getattr(m,'_interval_data',pd.DataFrame()).attrs)}


def format_comb_mat(m,*,max_combinations=8):
    """Readable bounded combination summary, a Python print.comb_mat equivalent."""
    if not isinstance(max_combinations,(int,np.integer)) or max_combinations<0:
        raise ValueError('max_combinations must be a nonnegative integer')
    info=comb_summary(m)
    lines=[f"CombinationMatrix: {len(info['set_names'])} sets, {len(m._codes)} combinations",
           f"mode={m.mode}; sets on {'rows' if m.set_on_rows else 'columns'}",
           f"complement={info['complement_size']}; identities={info['complement_identities']}"]
    lines.extend(f'{code}: {value}' for code,value in list(comb_size(m).items())[:max_combinations])
    if len(m._codes)>max_combinations:lines.append('...')
    lines.append('sets: '+', '.join(f'{name}={value}' for name,value in set_size(m).items()))
    return '\n'.join(lines)
