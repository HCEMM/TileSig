"""Private selected AnnData copies with bounded HDF5 reads and no densification.

The copy budget estimates new array/metadata payload, not total process RSS or
AnnData's already loaded metadata. Sparse storage is scanned in bounded chunks
before output allocation; no AnnData backed copy/to_memory or full strip read.
"""
from __future__ import annotations
import copy
import sys
import numpy as np
import pandas as pd
from scipy import sparse

DEFAULT_MAX_BYTES=256*1024**2
DEFAULT_BLOCK_BYTES=8*1024**2


def limits(max_bytes,block_bytes):
    for value,name in ((max_bytes,'max_subset_bytes'),(block_bytes,'block_bytes')):
        if isinstance(value,(bool,np.bool_)) or not isinstance(value,(int,np.integer)) or value<=0:
            raise ValueError(name+' must be a positive integer number of bytes')
    if block_bytes<64:raise ValueError('block_bytes must be at least 64 bytes')
    return int(max_bytes),int(block_bytes)


class _Budget:
    def __init__(self,maximum):self.maximum=maximum;self.used=0
    def charge(self,size):
        self.used+=int(size)
        if self.used>self.maximum:
            raise MemoryError(f'subset materialization needs at least {self.used:,} estimated payload bytes; max_subset_bytes={self.maximum:,}. Use matrix_source().subset(...) for a lazy selection, or explicitly raise the copy budget.')


def _payload(value,seen=None):
    """Conservative copied metadata size; no backed numeric reads here."""
    seen=set() if seen is None else seen
    if id(value) in seen:return 0
    seen.add(id(value))
    if isinstance(value,(pd.DataFrame,pd.Series)):
        usage=value.memory_usage(index=True,deep=True)
        return int(usage.sum() if hasattr(usage,'sum') else usage)
    if isinstance(value,pd.Index):return int(value.memory_usage(deep=True))
    if sparse.issparse(value):return value.data.nbytes+value.indices.nbytes+value.indptr.nbytes
    if isinstance(value,np.ndarray):
        return value.nbytes+(sum(_payload(v,seen) for v in value.flat) if value.dtype.hasobject else 0)
    if isinstance(value,dict):return sys.getsizeof(value)+sum(_payload(k,seen)+_payload(v,seen) for k,v in value.items())
    if isinstance(value,(tuple,list,set)):return sys.getsizeof(value)+sum(_payload(v,seen) for v in value)
    if value is None or isinstance(value,(str,bytes,int,float,complex,bool,np.generic)):return sys.getsizeof(value)
    raise TypeError(f'unsupported metadata type for budgeted subset: {type(value).__name__}')


def _positions(index,n):
    if isinstance(index,slice):return np.arange(*index.indices(n),dtype=np.int64)
    index=np.asarray(index)
    if index.dtype.kind=='b':return np.flatnonzero(index)
    values=np.atleast_1d(index).astype(np.int64,copy=False)
    return np.where(values<0,values+n,values)


def _backed_base(adata,rows,cols):
    """AnnData collapses view indices onto its reference; never access view.X."""
    if not adata.is_view:return adata,rows,cols
    if not all(hasattr(adata,k) for k in ('_adata_ref','_oidx','_vidx')):
        raise TypeError('unsupported backed AnnData view; wrap its owning AnnData instead')
    base=adata._adata_ref
    rr=_positions(adata._oidx,base.n_obs)[rows]
    cc=_positions(adata._vidx,base.n_vars)[cols]
    return _backed_base(base,rr,cc)


def _storage(adata,name):
    if adata.isbacked:
        if not adata.file.is_open:raise ValueError('H5Data backing file is closed')
        return adata.file[name] if name in adata.file else None
    return adata.X if name=='X' else adata.raw.X


class _Matrix:
    def __init__(self,value,rows,cols,budget,block):
        self.value=value;self.rows=np.asarray(rows,dtype=np.int64);self.cols=np.asarray(cols,dtype=np.int64)
        self.shape=(len(rows),len(cols));self.block=block;self.format=None
        if value is None:self.dtype=None;return
        if sparse.issparse(value):
            if value.format not in ('csr','csc'):raise TypeError('budgeted subset needs CSR/CSC sparse storage')
            self.format=value.format;self.data=value.data;self.indices=value.indices;self.indptr=value.indptr
        elif hasattr(value,'attrs') and value.attrs.get('encoding-type','') in ('csr_matrix','csc_matrix'):
            self.format='csr' if value.attrs['encoding-type']=='csr_matrix' else 'csc'
            self.data=value['data'];self.indices=value['indices'];self.indptr=value['indptr']
        if self.format:
            self.dtype=np.dtype(self.data.dtype)
            self.major,self.minor=(self.rows,self.cols) if self.format=='csr' else (self.cols,self.rows)
            budget.charge((len(self.major)+1)*8+len(self.minor)*16)
            self.order=np.argsort(self.minor,kind='stable');self.sorted_minor=self.minor[self.order]
            self.nnz=0
            for _,_,left,right in self._chunks():self.nnz+=int(np.sum(right-left,dtype=np.int64))
            # Account for output and scipy's possible index dtype conversion.
            budget.charge(self.nnz*(self.dtype.itemsize+16)+(len(self.major)+1)*8)
        else:
            if not isinstance(value,np.ndarray) and not (hasattr(value,'dtype') and hasattr(value,'shape')):
                raise TypeError('unsupported matrix type in budgeted AnnData subset: '+type(value).__name__)
            if len(value.shape)!=2:raise TypeError('numeric AnnData matrix must be two-dimensional')
            self.dtype=np.dtype(value.dtype)
            if self.dtype.hasobject:raise TypeError('object-dtype backed matrices cannot be safely byte-budgeted')
            budget.charge(len(self.rows)*len(self.cols)*self.dtype.itemsize)

    def _chunks(self):
        entries=max(1,self.block//max(self.indices.dtype.itemsize,self.data.dtype.itemsize))
        for major_number,major in enumerate(self.major):
            start=int(self.indptr[int(major)]);stop=int(self.indptr[int(major)+1])
            for lo in range(start,stop,entries):
                hi=min(stop,lo+entries)
                indices=np.asarray(self.indices[lo:hi])
                left=np.searchsorted(self.sorted_minor,indices,'left')
                right=np.searchsorted(self.sorted_minor,indices,'right')
                yield major_number,(lo,hi),left,right

    def read(self):
        if self.dtype is None:return None
        if self.format:
            data=np.empty(self.nnz,dtype=self.dtype);indices=np.empty(self.nnz,dtype=np.int64)
            counts=np.zeros(len(self.major),dtype=np.int64);cursor=0
            for major,(lo,hi),left,right in self._chunks():
                hits=np.flatnonzero(right>left)
                if not len(hits):continue
                values=np.asarray(self.data[lo:hi])
                for hit in hits:
                    n=int(right[hit]-left[hit]);data[cursor:cursor+n]=values[hit]
                    indices[cursor:cursor+n]=self.order[left[hit]:right[hit]]
                    counts[major]+=n;cursor+=n
            indptr=np.r_[0,np.cumsum(counts)]
            constructor=sparse.csr_matrix if self.format=='csr' else sparse.csc_matrix
            return constructor((data,indices,indptr),shape=self.shape)
        if isinstance(self.value,np.ndarray):return self.value[np.ix_(self.rows,self.cols)]
        out=np.empty(self.shape,dtype=self.dtype)
        unique,inverse=np.unique(self.cols,return_inverse=True)
        width=max(1,self.block//max(1,self.dtype.itemsize))
        # A scalar row + selected column chunks never reads an entire row strip.
        for i,row in enumerate(self.rows):
            for start in range(0,len(unique),width):
                stop=min(start+width,len(unique));chosen=unique[start:stop]
                values=np.asarray(self.value[int(row),chosen])
                mask=(inverse>=start)&(inverse<stop)
                out[i,mask]=values[inverse[mask]-start]
        return out


def copy_subset(adata,rows,cols,*,max_bytes,block_bytes):
    """Plan every copied slot before materializing any backed data values."""
    import anndata as ad
    maximum,block=limits(max_bytes,block_bytes);budget=_Budget(maximum)
    budget.charge((len(rows)+len(cols))*16)
    base,physical_rows,physical_cols=_backed_base(adata,rows,cols)
    # Older AnnData disallows a view of a backed view. One direct root view
    # also avoids evaluating any intermediate backed-view numeric property.
    view=base[physical_rows,physical_cols]
    # AnnData's metadata view applies its own category/palette policy.
    metadata={'obs':view.obs,'var':view.var,'uns':dict(view.uns)}
    for value in metadata.values():budget.charge(_payload(value))
    matrices={'X':_Matrix(_storage(base,'X'),physical_rows,physical_cols,budget,block)}
    arrays={}
    for slot,index,pair in [('layers',None,False),('obsm',physical_rows,False),('varm',physical_cols,False),('obsp',physical_rows,True),('varp',physical_cols,True)]:
        arrays[slot]={}
        mapping=getattr(base,slot)
        for key in mapping:
            # AnnData0.13 exposes layers[None] as X itself. Fetching that alias
            # would materialize the full backed X before selected IO planning.
            if slot=='layers' and key is None:continue
            value=mapping[key]
            if slot=='layers':plan=_Matrix(value,physical_rows,physical_cols,budget,block)
            elif pair:plan=_Matrix(value,index,index,budget,block)
            elif sparse.issparse(value):plan=_Matrix(value,index,np.arange(value.shape[1]),budget,block)
            else:
                if not isinstance(value,(np.ndarray,pd.DataFrame)):
                    raise TypeError('unsupported '+slot+' array for budgeted subset: '+type(value).__name__)
                minimum=len(index)*(sum(getattr(dtype,'itemsize',8) for dtype in value.dtypes) if isinstance(value,pd.DataFrame) else int(np.prod(value.shape[1:],dtype=object))*value.dtype.itemsize)
                budget.charge(minimum)
                selected=value.iloc[index] if isinstance(value,pd.DataFrame) else value[index]
                budget.charge(max(0,_payload(selected)-minimum));plan=selected
            arrays[slot][key]=plan
    raw=None
    if base.raw is not None:
        raw={'var':base.raw.var,'varm':{}}
        budget.charge(_payload(raw['var']))
        raw['X']=_Matrix(_storage(base,'raw/X'),physical_rows,np.arange(base.raw.n_vars),budget,block)
        for key,value in base.raw.varm.items():
            budget.charge(_payload(value));raw['varm'][key]=value
    # All numeric allocations and metadata copies occur after the full preflight.
    materialized={slot:{key:(p.read() if isinstance(p,_Matrix) else copy.deepcopy(p)) for key,p in mapping.items()} for slot,mapping in arrays.items()}
    if raw is not None:raw={'X':raw['X'].read(),'var':raw['var'].copy(deep=True),'varm':copy.deepcopy(raw['varm'])}
    return ad.AnnData(X=matrices['X'].read(),obs=metadata['obs'].copy(deep=True),var=metadata['var'].copy(deep=True),uns=copy.deepcopy(metadata['uns']),raw=raw,**materialized)


def gene_sums(adata,*,max_bytes=DEFAULT_MAX_BYTES,block_bytes=DEFAULT_BLOCK_BYTES):
    """Bounded fallback ranking; retain stored dtype's ordinary sum accumulator."""
    maximum,block=limits(max_bytes,block_bytes)
    axis_bytes=32*(adata.n_obs+adata.n_vars)
    if axis_bytes>maximum:raise MemoryError('gene ranking axis workspace exceeds max_subset_bytes')
    base,rows,cols=_backed_base(adata,np.arange(adata.n_obs),np.arange(adata.n_vars))
    value=_storage(base,'X')
    if value is None:raise ValueError('cannot rank genes when AnnData.X is None')
    group=hasattr(value,'attrs') and value.attrs.get('encoding-type','') in ('csr_matrix','csc_matrix')
    dtype=np.dtype(value['data'].dtype if group else value.dtype)
    accumulator=np.asarray([],dtype=dtype).sum().dtype
    if axis_bytes+adata.n_vars*np.dtype(accumulator).itemsize>maximum:raise MemoryError('gene ranking vector exceeds max_subset_bytes')
    result=np.zeros(adata.n_vars,dtype=accumulator)
    if group:
        # CSR accumulates in row/storage order; CSC reduces each selected column.
        csr=value.attrs['encoding-type']=='csr_matrix'
        selected_major,minor=(rows,cols) if csr else (cols,rows)
        order=np.argsort(minor,kind='stable');sorted_minor=minor[order]
        count=max(1,block//max(value['data'].dtype.itemsize,value['indices'].dtype.itemsize))
        for j,major in enumerate(selected_major):
            start=int(value['indptr'][int(major)]);stop=int(value['indptr'][int(major)+1])
            def pieces():
                for lo in range(start,stop,count):
                    hi=min(stop,lo+count);idx=np.asarray(value['indices'][lo:hi])
                    left=np.searchsorted(sorted_minor,idx,'left');right=np.searchsorted(sorted_minor,idx,'right')
                    yield lo,hi,left,right
            if not csr:
                # Match SciPy CSC's np.add.reduceat column reduction, including
                # unsigned integer arithmetic and float32 rounding. A bounded
                # per-column buffer is preflighted instead of changing sums to
                # incremental chunk arithmetic or silently promoting precision.
                length=sum(int(np.sum(right-left,dtype=np.int64)) for _,_,left,right in pieces())
                if axis_bytes+result.nbytes+length*np.dtype(accumulator).itemsize>maximum:
                    raise MemoryError('CSC gene ranking workspace exceeds max_subset_bytes; provide precomputed var mean_counts or use a larger explicit budget')
                column=np.empty(length,dtype=accumulator);cursor=0
                for lo,hi,left,right in pieces():
                    hits=np.flatnonzero(right>left)
                    if not len(hits):continue
                    values=np.asarray(value['data'][lo:hi])
                    for k in hits:
                        repeat=int(right[k]-left[k]);column[cursor:cursor+repeat]=values[k];cursor+=repeat
                if length:result[j]=np.add.reduceat(column,[0])[0]
            else:
                for lo,hi,left,right in pieces():
                    data=np.asarray(value['data'][lo:hi])
                    for k in np.flatnonzero(right>left):np.add.at(result,order[left[k]:right[k]],data[k])
    else:
        width=max(1,block//dtype.itemsize)
        for row in rows:
            for lo in range(0,len(cols),width):
                ids=cols[lo:lo+width];unique,inverse=np.unique(ids,return_inverse=True)
                result[lo:lo+len(ids)]+=np.asarray(value[int(row),unique])[inverse]
    return result
