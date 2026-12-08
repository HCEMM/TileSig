"""Explicit numeric matrix sources; every dense input read is budgeted.

Sources own neither caller arrays nor H5Data files. Closing a view invalidates
that view, while closing its parent/file invalidates dependent reads.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import sparse


def positions(selector,n):
    if selector is None:return np.arange(n,dtype=np.int64)
    if isinstance(selector,slice):return np.arange(*selector.indices(n),dtype=np.int64)
    values=np.asarray(selector)
    if values.ndim==0:values=values.reshape(1)
    if values.ndim!=1:raise IndexError('matrix indices must be one-dimensional')
    if not len(values):return np.array([],dtype=np.int64)
    if values.dtype.kind=='b':
        if len(values)!=n:raise IndexError('boolean selector length must match axis')
        return np.flatnonzero(values)
    if values.dtype.kind not in 'iu' or np.any(values<0) or np.any(values>=n):raise IndexError('matrix indices must be zero-based integers within bounds')
    return values.astype(np.int64)


def _length(selector,n):
    if selector is None:return n
    if isinstance(selector,slice):return len(range(*selector.indices(n)))
    values=np.asarray(selector)
    if values.dtype.kind=='b' and values.ndim==1:
        if len(values)!=n:raise IndexError('boolean selector length must match axis')
        return int(values.sum())
    return values.size


def _axis(names,n):
    axis=pd.Index(range(n) if names is None else names).map(str)
    if len(axis)!=n or not axis.is_unique:raise ValueError('axis IDs must be unique and match source shape')
    return axis


def _read_backed_sparse(raw,rr,cc,chunk_entries,io_report):
    """Read H5AD compressed storage directly; no unbounded AnnData row gathers.

    Adjacent requested major vectors share disk reads, with bounded nnz chunks.
    Minor-axis filtering happens before values are retained. CSR duplicates are
    accumulated in storage order, retaining their ordinary sparse semantics.
    """
    csr=raw.format=='csr';major,minor=(rr,cc) if csr else (cc,rr)
    group=raw.group
    starts=np.asarray(group['indptr'][major],dtype=np.int64)
    ends=np.asarray(group['indptr'][major+1],dtype=np.int64)
    out=np.zeros((len(major),len(minor)),dtype=group['data'].dtype)
    runs=np.r_[0,np.flatnonzero(np.diff(major)!=1)+1,len(major)]
    for lo,hi in zip(runs[:-1],runs[1:]):
        for start in range(int(starts[lo]),int(ends[hi-1]),chunk_entries):
            stop=min(int(ends[hi-1]),start+chunk_entries)
            indices=np.asarray(group['indices'][start:stop])
            locations=np.searchsorted(minor,indices)
            hit=locations<len(minor)
            hit[hit]=minor[locations[hit]]==indices[hit]
            loaded=indices.nbytes
            if hit.any():
                stored=np.asarray(group['data'][start:stop])
                loaded+=stored.nbytes
                data=stored
                rows=lo+np.searchsorted(ends[lo:hi],np.arange(start,stop,dtype=np.int64),side='right')
                np.add.at(out,(rows[hit],locations[hit]),data[hit])
            if io_report is not None:
                io_report['max_sparse_chunk_entries']=max(io_report.get('max_sparse_chunk_entries',0),stop-start)
                io_report['max_sparse_read_bytes']=max(io_report.get('max_sparse_read_bytes',0),loaded)
                io_report['sparse_chunks']=io_report.get('sparse_chunks',0)+1
    return out if csr else out.T


def _read_cartesian(raw,rows,cols,*,sparse_chunk_entries=65536,io_report=None,dtype=np.float32):
    """h5py supports one fancy axis; backed sparse uses bounded compressed reads."""
    rr,ri=np.unique(rows,return_inverse=True);cc,ci=np.unique(cols,return_inverse=True)
    if sparse.issparse(raw):
        out=raw[np.ix_(rr,cc)].toarray()
    elif getattr(raw,'format',None) in ('csr','csc') and hasattr(raw,'group'):
        out=_read_backed_sparse(raw,rr,cc,sparse_chunk_entries,io_report)
    elif isinstance(raw,np.ndarray):out=raw[np.ix_(rr,cc)]
    elif isinstance(raw,pd.DataFrame):
        out=raw.iloc[rr,cc].apply(pd.to_numeric,errors='coerce').to_numpy(dtype=dtype,na_value=np.nan)
    else:
        out=np.empty((len(rr),len(cc)),dtype=dtype)
        starts=np.r_[0,np.flatnonzero(np.diff(rr)!=1)+1,len(rr)]
        for lo,hi in zip(starts[:-1],starts[1:]):
            block=raw[int(rr[lo]):int(rr[hi-1])+1,cc]
            out[lo:hi]=block.toarray() if sparse.issparse(block) else np.asarray(block)
    return np.asarray(out,dtype=dtype)[np.ix_(ri,ci)]


class MatrixSource:
    """Numeric rows x columns with stable IDs and bounded dense read buffers.

    block_bytes reserves32bytes per float32 cell (the retained default), or
    64bytes per opt-in float64 cell, for selection and transform temporaries.
    Caller-owned input storage is additional. Use subset() to retain a lazy view.
    """
    def __init__(self,shape,reader,*,row_names=None,column_names=None,block_bytes=8*1024**2,kind='custom',check_open=None,dtype=np.float32):
        if len(shape)!=2 or any(int(n)!=n or n<1 for n in shape):raise ValueError('matrix source must have two nonempty dimensions')
        self.dtype=np.dtype(dtype)
        if self.dtype not in (np.dtype('float32'),np.dtype('float64')):raise ValueError('source dtype must be float32 or float64')
        self._cell_workspace_bytes=32 if self.dtype.itemsize==4 else 64
        if isinstance(block_bytes,bool) or not isinstance(block_bytes,(int,np.integer)) or block_bytes<self._cell_workspace_bytes:raise ValueError(f'block_bytes must be an integer >={self._cell_workspace_bytes}')
        self.shape=tuple(map(int,shape));self.index=_axis(row_names,self.shape[0]);self.columns=_axis(column_names,self.shape[1])
        self.block_bytes=int(block_bytes);self.max_block_cells=self.block_bytes//self._cell_workspace_bytes
        self.kind=kind;self._reader=reader;self._check_open=check_open;self.closed=False
        self._reader_returns_owned_block=False
        self.max_read_cells=0;self.read_calls=0;self.io_report={}
    def _ensure_open(self):
        if self.closed:raise ValueError('matrix source is closed')
        if self._check_open is not None:self._check_open()
    def read(self,rows=None,columns=None):
        self._ensure_open()
        cells=_length(rows,self.shape[0])*_length(columns,self.shape[1])
        if cells>self.max_block_cells:raise MemoryError(f'read needs {cells:,} cells; block budget allows {self.max_block_cells:,}; use bounded row/column slices')
        rows=positions(rows,self.shape[0]);columns=positions(columns,self.shape[1])
        self.read_calls+=1;self.max_read_cells=max(self.max_read_cells,cells)
        if not cells:return np.empty((len(rows),len(columns)),dtype=self.dtype)
        out=np.asarray(self._reader(rows,columns),dtype=self.dtype)
        if out.shape!=(len(rows),len(columns)):raise ValueError('matrix source reader returned wrong block shape')
        # A view's reader is its parent's public read: that result is already a
        # fresh private block. Transfer it instead of copying once per view.
        # Arbitrary/custom root readers retain the defensive ownership copy.
        if (self._reader_returns_owned_block and out.flags.owndata and
                out.flags.c_contiguous and out.flags.writeable):
            return out
        return np.array(out,copy=True,order='C')
    def subset(self,rows=None,columns=None):
        self._ensure_open();rr=positions(rows,self.shape[0]);cc=positions(columns,self.shape[1])
        if len(np.unique(rr))!=len(rr) or len(np.unique(cc))!=len(cc):raise ValueError('subset axis IDs must remain unique')
        out=MatrixSource((len(rr),len(cc)),lambda r,c:self.read(rr[r],cc[c]),row_names=self.index[rr],column_names=self.columns[cc],block_bytes=self.block_bytes,kind=self.kind+' view',check_open=self._ensure_open,dtype=self.dtype)
        out.io_report=self.io_report
        if hasattr(self,'provenance'):out.provenance=self.provenance.copy()
        out._reader_returns_owned_block=True
        return out
    def blocks(self,rows=None,columns=None):
        rr=positions(rows,self.shape[0]);cc=positions(columns,self.shape[1])
        width=min(len(cc),self.max_block_cells,4096)
        height=max(1,min(256,self.max_block_cells//max(1,width)))
        for r in range(0,len(rr),height):
            for c in range(0,len(cc),max(1,width)):
                rids,cids=rr[r:r+height],cc[c:c+width]
                yield r,c,self.read(rids,cids)
    def close(self):self.closed=True
    def __enter__(self):self._ensure_open();return self
    def __exit__(self,*exc):self.close()


def as_matrix_source(data,*,row_names=None,column_names=None,block_bytes=8*1024**2,dtype=None):
    """Adapt a numeric ndarray, DataFrame or SciPy sparse array/matrix.

    Sparse formats without Cartesian indexing (COO, DIA and BSR) are
    converted once to independent CSR storage without densifying.
    """
    if isinstance(data,MatrixSource):
        if row_names is not None or column_names is not None:raise ValueError('source axis IDs are already defined')
        if dtype is not None and np.dtype(dtype)!=data.dtype:raise ValueError('existing source dtype is already defined; construct a new source for another dtype')
        return data
    dtype=np.dtype(np.float32 if dtype is None else dtype)
    if not isinstance(data,(np.ndarray,pd.DataFrame)) and not sparse.issparse(data):raise TypeError('use a numeric ndarray/DataFrame/scipy sparse matrix or H5Data.matrix_source()')
    if isinstance(data,pd.DataFrame):
        if row_names is None:row_names=data.index
        if column_names is None:column_names=data.columns
    elif getattr(data,'dtype',np.dtype('O')).kind not in 'biuf':raise ValueError('matrix source must contain real numeric values')
    storage = data
    if sparse.issparse(data):
        kind = 'sparse ' + data.format
        if data.format in ('coo', 'dia', 'bsr'):
            storage = data.tocsr()
            kind += ' converted to csr'
    else:
        kind = 'dense DataFrame' if isinstance(data, pd.DataFrame) else 'dense ndarray'
    return MatrixSource(data.shape,lambda r,c:_read_cartesian(storage,r,c,dtype=dtype),row_names=row_names,column_names=column_names,block_bytes=block_bytes,kind=kind,dtype=dtype)


__all__=['MatrixSource','as_matrix_source']
