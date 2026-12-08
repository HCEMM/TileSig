"""One geometry contract for scalar or explicitly unequal slice boundaries."""
import numpy as np


class _GapVector(np.ndarray):
    def __new__(cls,values):
        obj=np.asarray(values,float).view(cls)
        obj.prefix=np.r_[0.,np.cumsum(values)]
        return obj

    def __array_finalize__(self,source):
        self.prefix=getattr(source,'prefix',None)


def slice_gaps(p,axis):
    return getattr(p,'_'+axis+'_slice_gaps',p.row_gap_pixels if axis=='row' else p.col_gap_pixels)


def gap_total(gap,count):
    return float(np.sum(gap)) if np.ndim(gap) else count*gap


def gap_at(gap,index):
    if np.ndim(gap):return float(gap[index]) if index<len(gap) else 0.
    return gap


def gap_offset(gap,count):
    return float(gap.prefix[count]) if isinstance(gap,_GapVector) else float(np.sum(gap[:count])) if np.ndim(gap) else count*gap


def configure(p,axis,raw,breaks):
    key='row_gap_pixels' if axis=='row' else 'col_gap_pixels'
    if raw is None:
        value=getattr(p,key)
        if not np.isfinite(value) or value<0:raise ValueError('slice gaps must be finite and nonnegative')
        setattr(p,'_'+axis+'_slice_gaps',value)
        return value
    values=np.asarray(raw,dtype=float)
    if values.ndim==0:
        if not np.isfinite(values) or values<0:raise ValueError('slice gaps must be finite and nonnegative')
        value=p._appearance.mm(float(values));setattr(p,key,value)
    else:
        if values.ndim!=1 or len(values)!=len(breaks):raise ValueError(axis+' gap vector must have one value per slice boundary')
        if not np.isfinite(values).all() or np.any(values<0):raise ValueError('slice gaps must be finite and nonnegative')
        value=_GapVector(values*p.dpi/25.4)
    setattr(p,'_'+axis+'_slice_gaps',value)
    return value
