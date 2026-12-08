"""Deterministic one-dimensional label alignment without a plotting backend."""
import numpy as np
import pandas as pd


def smartAlign2(start,end=None,range=None,plot=False):
    """Align intervals within a range, retaining lengths and input identities.

    A bounded isotonic fit minimizes squared displacement when nonoverlap is
    feasible. Overfull ranges retain sizes and distribute centers as in R's
    documented fallback, with deterministic tie ordering. Returns start/end
    columns. R's optional diagnostic plotting is not an implicit side effect.
    """
    if plot:raise ValueError('plot=True is unsupported; inspect the returned start/end coordinates')
    if end is None:
        data=np.asarray(start,dtype=float)
        if data.ndim!=2 or data.shape[1]!=2:raise ValueError('provide start/end vectors or a two-column matrix')
        start,end=data[:,0],data[:,1]
    start=np.atleast_1d(np.asarray(start,dtype=float));end=np.atleast_1d(np.asarray(end,dtype=float))
    if start.ndim!=1 or start.shape!=end.shape or not np.isfinite(start).all() or not np.isfinite(end).all() or np.any(end<start):raise ValueError('start/end must be equally sized finite vectors with end>=start')
    if not len(start):return pd.DataFrame({'start':[],'end':[]})
    limits=np.asarray([start.min(),end.max()] if range is None else range,dtype=float)
    if limits.shape!=(2,) or not np.isfinite(limits).all() or limits[1]<limits[0]:raise ValueError('range must be an increasing finite pair')
    target=(start+end)/2;order=np.argsort(target,kind='stable')
    sizes=(end-start)[order];targets=target[order];span=limits[1]-limits[0]
    offsets=np.r_[0.,np.cumsum((sizes[:-1]+sizes[1:])/2)]
    if sizes.sum()>span:
        first=limits[0]+sizes[0]/2;last=limits[1]-sizes[-1]/2
        centers=first+offsets/offsets[-1]*(last-first) if len(offsets)>1 and offsets[-1] else np.full(len(start),(limits[0]+limits[1])/2)
    else:
        means=[];weights=[]
        for value in targets-offsets:
            means.append(float(value));weights.append(1)
            while len(means)>1 and means[-2]>means[-1]:
                weight=weights[-2]+weights[-1]
                average=(means[-2]*weights[-2]+means[-1]*weights[-1])/weight
                means[-2:]=[average];weights[-2:]=[weight]
        z=np.repeat(means,weights)
        low=limits[0]+sizes[0]/2;high=limits[1]-sizes[-1]/2-offsets[-1]
        centers=np.clip(z,low,high)+offsets
    aligned=np.empty((len(start),2));aligned[order,0]=centers-sizes/2;aligned[order,1]=centers+sizes/2
    return pd.DataFrame(aligned,columns=['start','end'])


__all__=['smartAlign2']
