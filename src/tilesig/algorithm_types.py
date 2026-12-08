"""Owned, identity-bound inputs and results for explicit algorithm extensions."""
from copy import deepcopy
import numpy as np
import pandas as pd
from scipy import sparse

DEFAULT_MAX_BYTES = 256 * 1024**2


def check_budget(required, max_bytes):
    if max_bytes is not None:
        if isinstance(max_bytes, (bool, np.bool_)) or not isinstance(max_bytes, (int, np.integer)) or max_bytes <= 0:
            raise ValueError('max_bytes must be a positive integer or None')
        if required > max_bytes:
            raise MemoryError(f'workspace estimate {required:,} bytes exceeds max_bytes={max_bytes:,}')


def validate_ids(ids, n):
    if ids is None:
        return tuple(str(i) for i in range(n))
    if len(ids) != n:
        raise ValueError('item IDs must match the item count')
    values = tuple(ids)
    if any(not np.isscalar(x) or pd.isna(x) for x in values):
        raise ValueError('item IDs must be nonmissing scalar values')
    values = tuple(map(str, values))
    if len(set(values)) != n:
        raise ValueError('item IDs must be unique after string conversion')
    return values


def _numeric(data):
    if data.dtype.kind not in 'biuf' or not np.isfinite(data.data if sparse.issparse(data) else data).all():
        raise ValueError('algorithm data must be finite real numeric values')


def _readonly(data):
    if sparse.issparse(data):
        for a in (data.data, data.indices, data.indptr):
            a.setflags(write=False)
    else:
        data.setflags(write=False)
    return data


class AlgorithmInput:
    """Private snapshot with items on rows, without implicit normalization.

    max_bytes is an estimated working-payload budget, not a total process RSS
    limit. A MatrixSource is explicitly materialized after preflight; sparse
    inputs stay sparse until a runner explicitly requests dense().
    """
    def __init__(self, data, *, input_kind='matrix', item_ids=None, item_axis=0,
                 random_state=None, max_bytes=DEFAULT_MAX_BYTES):
        from .matrix_source import MatrixSource
        if input_kind not in ('matrix', 'embedding', 'graph'):
            raise ValueError('input_kind must be matrix, embedding or graph')
        if isinstance(item_axis, (bool, np.bool_)) or item_axis not in (0, 1):
            raise ValueError('item_axis must be 0 or 1')
        if random_state is not None and (isinstance(random_state, (bool, np.bool_)) or not isinstance(random_state, (int, np.integer)) or not 0 <= random_state <= 2**32-1):
            raise ValueError('random_state must be an integer in [0, 2**32-1] or None')
        if not hasattr(data, 'shape'):
            data = np.asarray(data)
        if len(data.shape) != 2 or min(data.shape) < 1:
            raise ValueError('algorithm input must have two nonempty dimensions')
        n, d = map(int, data.shape if item_axis == 0 else data.shape[::-1])
        if input_kind == 'graph' and (n != d or item_axis != 0):
            raise ValueError('graph input must be square with item_axis=0')
        is_source = isinstance(data, MatrixSource)
        is_sparse = sparse.issparse(data)
        is_frame = isinstance(data, pd.DataFrame)
        if is_frame:
            if any(not pd.api.types.is_numeric_dtype(dtype) for dtype in data.dtypes):
                raise ValueError('algorithm data must be finite real numeric values')
            dtype = np.result_type(*(getattr(dtype, 'numpy_dtype', dtype) for dtype in data.dtypes))
        else:
            dtype = np.dtype(data.dtype)
        storage = (data.data.nbytes + data.indices.nbytes + data.indptr.nbytes) if is_sparse and data.format in ('csr', 'csc') else (data.nnz * 24 + (n+d+2)*8 if is_sparse else n*d*max(8, dtype.itemsize))
        estimate = int(3*storage + 128*(n+d))
        check_budget(estimate, max_bytes)  # before copies, reads or generated IDs
        if item_ids is None:
            if is_frame or is_source:
                item_ids = data.index if item_axis == 0 else data.columns
        ids = validate_ids(item_ids, n)
        if input_kind == 'graph' and (isinstance(data, pd.DataFrame) or is_source) and validate_ids(data.index, n) != ids:
            raise ValueError('explicit item IDs must match labelled graph row IDs')
        if input_kind == 'graph' and (isinstance(data, pd.DataFrame) or is_source):
            if validate_ids(data.columns, n) != ids:
                raise ValueError('graph row and column IDs must have identical order')
        if is_source:
            owned = np.empty(data.shape, dtype=data.dtype)
            for r, c, block in data.blocks():
                owned[r:r+len(block), c:c+block.shape[1]] = block
            if item_axis:
                owned = np.ascontiguousarray(owned.T)
        elif is_sparse:
            owned = (data.T if item_axis else data).tocsr(copy=True)
        elif is_frame:
            try:
                values = data.to_numpy(dtype=dtype)
            except (ValueError, TypeError) as exc:
                raise ValueError('algorithm data must be finite real numeric values') from exc
            owned = np.array(values.T if item_axis else values, copy=True, order='C')
        else:
            owned = np.array(np.asarray(data).T if item_axis else data, copy=True, order='C')
        _numeric(owned)
        self._data = _readonly(owned)
        self._item_ids = ids
        self.input_kind = input_kind
        self.random_state = None if random_state is None else int(random_state)
        self.max_bytes = max_bytes
        self._report = {'input_kind': input_kind, 'item_axis': item_axis, 'shape': (n,d),
                        'dtype': str(owned.dtype), 'storage': 'csr' if is_sparse else 'dense',
                        'normalization': 'none', 'snapshot': True,
                        'estimated_input_workspace_bytes': estimate}

    @property
    def item_ids(self): return self._item_ids
    @property
    def shape(self): return self._data.shape
    @property
    def data(self): return _readonly(self._data.copy())
    @property
    def report(self): return deepcopy(self._report)

    def dense(self):
        check_budget(int(self.shape[0]*self.shape[1]*max(32, self._data.dtype.itemsize*4) + 128*sum(self.shape)), self.max_bytes)
        return self._data.toarray() if sparse.issparse(self._data) else self._data.copy()


class AlgorithmResult:
    """A complete source-indexed order with optional labels, tree or embedding.

    Public array/Series/dict properties return defensive copies. Linkage leaves
    refer to item_ids in source order; embedding and labels use that same order.
    """
    def __init__(self, item_ids, *, order=None, labels=None, linkage=None,
                 embedding=None, kind='clustering', method='external',
                 parameters=None, random_state=None, report=None):
        from .dendrograms import Dendrogram
        ids = validate_ids(item_ids, len(item_ids))
        n = len(ids)
        if n < 1: raise ValueError('result needs nonempty item IDs')
        if kind not in ('clustering', 'reduction'): raise ValueError('result kind must be clustering or reduction')
        if not isinstance(method, str) or not method: raise ValueError('method must be a nonempty string')
        lab = None
        if labels is not None:
            if isinstance(labels, pd.Series):
                lab_ids = validate_ids(labels.index, len(labels))
                if set(lab_ids) != set(ids): raise ValueError('label IDs must match result IDs')
                labels = labels.copy(); labels.index = lab_ids; labels = labels.reindex(ids).to_numpy()
            values = np.asarray(labels)
            if values.shape != (n,) or pd.isna(values).any(): raise ValueError('labels must be nonmissing scalars for every item')
            try: pd.factorize(values, sort=False)
            except TypeError as exc: raise ValueError('labels must be hashable scalars') from exc
            lab = pd.Series(deepcopy(values), index=pd.Index(ids), name='cluster')
        tree = None if linkage is None else Dendrogram(linkage, ids)
        emb = None
        if embedding is not None:
            if isinstance(embedding, pd.DataFrame):
                emb_ids = validate_ids(embedding.index, len(embedding))
                if set(emb_ids) != set(ids): raise ValueError('embedding IDs must match result IDs')
                embedding = embedding.copy(); embedding.index = emb_ids; embedding = embedding.reindex(ids)
            emb = np.array(embedding, copy=True)
            if emb.ndim != 2 or emb.shape[0] != n or emb.shape[1] < 1: raise ValueError('embedding must be item by component')
            _numeric(emb)
        if order is None:
            order = tree.leaf_order if tree is not None else (np.argsort(pd.factorize(lab, sort=False)[0], kind='stable') if lab is not None else np.arange(n))
        arr = np.asarray(order)
        if arr.shape != (n,) or arr.dtype.kind not in 'iu' or not np.array_equal(np.sort(arr), np.arange(n)):
            raise ValueError('order must be a complete integer permutation of source positions')
        if tree is not None and not np.array_equal(arr, tree.leaf_order): raise ValueError('order must agree with linkage leaf order')
        self._item_ids = ids
        self._order = np.array(arr, dtype=np.intp, copy=True)
        self._labels = lab
        self._linkage = None if tree is None else tree.linkage
        self._embedding = emb
        if random_state is not None and (isinstance(random_state, (bool,np.bool_)) or not isinstance(random_state,(int,np.integer)) or not 0 <= random_state <= 2**32-1):
            raise ValueError('random_state must be an integer in [0, 2**32-1] or None')
        self.kind = kind
        self.method = method
        self.random_state = random_state
        self._parameters = deepcopy(dict(parameters or {}))
        self._report = deepcopy(dict(report or {}))

    @property
    def item_ids(self): return self._item_ids
    @property
    def ordered_ids(self): return tuple(self._item_ids[i] for i in self._order)
    @property
    def order(self): return self._order.copy()
    @property
    def labels(self): return None if self._labels is None else self._labels.copy(deep=True)
    @property
    def linkage(self): return None if self._linkage is None else self._linkage.copy()
    @property
    def embedding(self): return None if self._embedding is None else self._embedding.copy()
    @property
    def parameters(self): return deepcopy(self._parameters)
    @property
    def report(self): return deepcopy(self._report)

    @classmethod
    def from_labels(cls, labels, item_ids=None, **kwargs):
        if item_ids is None:
            item_ids = labels.index if isinstance(labels, pd.Series) else tuple(str(i) for i in range(len(labels)))
        return cls(item_ids, labels=labels, **kwargs)

    @classmethod
    def from_order(cls, order, item_ids, **kwargs): return cls(item_ids, order=order, **kwargs)
    @classmethod
    def from_embedding(cls, embedding, item_ids=None, **kwargs):
        if item_ids is None:
            item_ids = embedding.index if isinstance(embedding, pd.DataFrame) else tuple(str(i) for i in range(len(embedding)))
        return cls(item_ids, embedding=embedding, kind='reduction', **kwargs)
    @classmethod
    def from_linkage(cls, linkage, item_ids=None, **kwargs):
        from .dendrograms import Dendrogram
        if isinstance(linkage, Dendrogram):
            if item_ids is None: item_ids = linkage.labels
            linkage = linkage.to_linkage(labels=item_ids)
        elif item_ids is None: raise ValueError('linkage needs explicit source item IDs')
        return cls(item_ids, linkage=linkage, **kwargs)

    def _select(self, ids):
        ids = validate_ids(ids, len(ids))
        lookup = {v:i for i,v in enumerate(self.item_ids)}
        if not set(ids).issubset(lookup): raise ValueError('requested IDs are missing from result')
        selected = [lookup[v] for v in ids]
        newpos = {v:i for i,v in enumerate(ids)}
        order = [newpos[v] for v in self.ordered_ids if v in newpos]
        z = None
        if self._linkage is not None:
            from .object_ops import _prune_linkage
            z = _prune_linkage(self._linkage, self.item_ids, ids)
        return AlgorithmResult(ids, order=order, labels=None if self._labels is None else self._labels.iloc[selected].to_numpy(),
                               linkage=z, embedding=None if self._embedding is None else self._embedding[selected],
                               kind=self.kind, method=self.method, parameters=self.parameters, random_state=self.random_state, report=self.report)

    def align(self, item_ids):
        ids = validate_ids(item_ids, len(item_ids))
        if set(ids) != set(self.item_ids): raise ValueError('result IDs must match every input ID')
        return self._select(ids)

    def subset(self, item_ids): return self._select(item_ids)

    def rename(self, mapping):
        ids = [mapping.get(v,v) for v in self.item_ids]
        return AlgorithmResult(ids, order=self.order, labels=None if self._labels is None else self._labels.to_numpy(),
                               linkage=self.linkage, embedding=self.embedding, kind=self.kind, method=self.method,
                               parameters=self.parameters, random_state=self.random_state, report=self.report)
