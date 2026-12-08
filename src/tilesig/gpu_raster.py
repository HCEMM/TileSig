"""Optional CUDA indexed raster tiles; native OpenCV/vector sinks stay unchanged.

No CuPy import on the default CPU path. Dense ordering is a read-only view;
only display-sized compact blocks are uploaded, never source-sized RGB images.
"""
import warnings
import numpy as np
import pandas as pd


def numeric_frame(frame):
    """Same numeric/drop-all-NaN/fill-zero rules without per-column conversion."""
    ordinary=all(isinstance(d,np.dtype) and d.kind in 'biuf' for d in frame.dtypes)
    numeric=frame if ordinary else frame.apply(pd.to_numeric,errors='coerce')
    if ordinary and len(set(frame.dtypes))==1:
        a=frame.to_numpy(copy=False)
        if a.dtype.kind!='f':return numeric
        step=max(1,8*1024**2//max(1,a.shape[1]*a.dtype.itemsize))
        if not any(np.isnan(a[r:r+step]).any() for r in range(0,len(a),step)):
            return numeric
    return numeric.dropna(how='all',axis=0).dropna(how='all',axis=1).fillna(0)


class OrderedMatrix(np.lib.mixins.NDArrayOperatorsMixin):
    """Lazy dense permutation; bounded tile indexing, explicit NumPy conversion.

    This internal view preserves raw and normalized values for annotations and
    callbacks. Whole-array conversion is still supported when explicitly asked.
    """
    ndim=2
    def __init__(self,base,rows,columns):
        self.base=base;self.rows=np.asarray(rows);self.columns=np.asarray(columns)
        self.shape=(len(rows),len(columns));self.size=int(np.prod(self.shape));self.dtype=base.dtype
    def __len__(self):return self.shape[0]
    def __getitem__(self,key):
        if not isinstance(key,tuple):
            if isinstance(key,np.ndarray) and key.ndim==2:
                return np.asarray(self)[key]
            key=(key,slice(None))
        if len(key)!=2 or any(k is None or k is Ellipsis for k in key):return np.asarray(self)[key]
        r,c=key;rr=self.rows[r];cc=self.columns[c]
        if isinstance(r,slice) and not np.isscalar(cc):rr=rr.reshape((-1,)+(1,)*np.ndim(cc))
        elif isinstance(c,slice) and not np.isscalar(rr):rr=rr[...,None]
        return self.base[rr,cc]
    def __array__(self,dtype=None,copy=None):
        out=self.base[np.ix_(self.rows,self.columns)]
        return np.asarray(out,dtype=dtype)
    def __array_ufunc__(self,ufunc,method,*inputs,**kwargs):
        return getattr(ufunc,method)(*[np.asarray(x) if isinstance(x,OrderedMatrix) else x for x in inputs],**kwargs)
    def copy(self,order='C'):return np.array(self,copy=True,order=order)
    def astype(self,dtype,**kwargs):return np.asarray(self).astype(dtype,**kwargs)
    @property
    def T(self):return np.asarray(self).T


def cpu_indices(data,lo,hi):
    """Reference expression used by the native raster path (including infinities)."""
    with np.errstate(invalid='ignore',over='ignore',divide='ignore'):
        normalized=np.clip(np.nan_to_num((data-lo)/(hi-lo),nan=0),0,1)
        indices=(normalized*254+1).astype(np.uint8)
    indices[~np.isfinite(data)]=0
    return indices


def _cupy():
    import cupy as cp
    if cp.cuda.runtime.getDeviceCount()<1:raise RuntimeError('no CUDA device')
    return cp


_KERNEL=None
_SOURCE=r'''
extern "C" __global__ void raster_indices(const float* values,
    const long long* rows,const long long* cols,unsigned char* output,
    long long width,long long nr,long long nc,float lo,float span) {
    long long k=(long long)blockDim.x*blockIdx.x+threadIdx.x;
    if(k>=nr*nc)return;
    float v=values[rows[k/nc]*width+cols[k%nc]];
    if(!isfinite(v)){output[k]=0;return;}
    float q=(v-lo)/span;
    q=fminf(1.0f,fmaxf(0.0f,q));
    output[k]=(unsigned char)(q*254.0f+1.0f);
}
'''


class CudaRaster:
    """Per-export bounded GPU session, with one visible fallback on failure."""
    def __init__(self,report):
        self.report=report;self.failed=False
    def _fallback(self,exc):
        self.failed=True
        self.report['fallback_reason']=str(exc)
        warnings.warn(f'CUDA raster falling back to CPU tiles: {exc}',RuntimeWarning,stacklevel=3)
    def indices(self,matrix,rows,columns,lo,hi):
        # Gathering only the distinct source samples avoids full-matrix uploads
        # and repeated transfers when output pixels duplicate a source cell.
        if isinstance(matrix,OrderedMatrix):
            rr=matrix.rows[rows];cc=matrix.columns[columns];base=matrix.base
            ur,ri=np.unique(rr,return_inverse=True);uc,ci=np.unique(cc,return_inverse=True)
            block=base[np.ix_(ur,uc)]
        else:
            ur,ri=np.unique(rows,return_inverse=True);uc,ci=np.unique(columns,return_inverse=True)
            block=matrix[np.ix_(ur,uc)]
        def cpu():
            self.report['cpu_tiles']=self.report.get('cpu_tiles',0)+1
            return cpu_indices(block[np.ix_(ri,ci)],lo,hi)
        if self.failed:return cpu()
        try:
            # Match NumPy float32 scalar promotion/rounding, without fast-math.
            # Other source dtypes retain the reference expression via fallback.
            if block.dtype!=np.float32 or not np.isfinite([np.float32(lo),np.float32(hi-lo)]).all() or np.float32(hi-lo)<=0:
                raise ValueError('CUDA raster requires finite float32 color range and numeric float32 tiles')
            cp=_cupy()
            global _KERNEL
            if _KERNEL is None:_KERNEL=cp.RawKernel(_SOURCE,'raster_indices',options=('--fmad=false',))
            values=cp.asarray(np.ascontiguousarray(block));rr=cp.asarray(ri,dtype=cp.int64);cc=cp.asarray(ci,dtype=cp.int64)
            result=cp.empty((len(rows),len(columns)),dtype=cp.uint8)
            _KERNEL(((result.size+255)//256,),(256,),
                    (values,rr,cc,result,np.int64(block.shape[1]),np.int64(len(rows)),np.int64(len(columns)),np.float32(lo),np.float32(hi-lo)))
            out=cp.asnumpy(result)  # synchronous: output ready for native sink
            self.report['gpu_tiles']+=1
            self.report['max_upload_bytes']=max(self.report.get('max_upload_bytes',0),int(block.nbytes))
            self.report['uploaded_bytes']=self.report.get('uploaded_bytes',0)+int(block.nbytes)
            return out
        except Exception as exc:
            self._fallback(exc)
            return cpu()
