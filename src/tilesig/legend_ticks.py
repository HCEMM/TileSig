"""Display-only rounded ticks; never alters the numeric color domain."""
import math
import numpy as np


def nice_ticks(lo,hi,n=5):
    """Prefer inner, evenly spaced 3/5-label scales with readable values.

    Whole values at magnitude>=5; whole/half values below5 when feasible.
    Narrow/small domains retain adaptive decimal values rather than losing
    resolution. Explicit Legend.at bypasses this automatic choice entirely.
    """
    lo,hi=float(lo),float(hi)
    if not np.isfinite([lo,hi]).all():raise ValueError('legend range must be finite')
    if hi<=lo:return np.array([lo])
    span=hi-lo
    qlo=1. if abs(lo)>=5 else .5;qhi=1. if abs(hi)>=5 else .5
    lower=math.ceil(lo/qlo)*qlo;upper=math.floor(hi/qhi)*qhi
    symmetric=math.isclose(lo,-hi,rel_tol=1e-10,abs_tol=span*1e-12)
    candidates=[]
    for i in range(5):
        for j in range(5):
            left=lower+i*qlo;right=upper-j*qhi
            if left>=right or left<lo or right>hi:continue
            if symmetric and not math.isclose(left,-right,abs_tol=span*1e-10):continue
            for count in dict.fromkeys((max(3,int(n)),3)):
                vals=np.linspace(left,right,count)
                if len(np.unique(vals))!=count:continue
                quantum=np.where(np.abs(vals)>=5,1.,.5)
                if not np.allclose(vals/quantum,np.rint(vals/quantum),rtol=0,atol=1e-9):continue
                coverage=round((right-left)/span,12)
                has_zero=bool(np.any(vals==0))
                score=(coverage,has_zero,-abs(count-n),-abs((left+right-lo-hi)/span))
                candidates.append((score,vals))
    if candidates:
        return max(candidates,key=lambda item:item[0])[1]
    # Preserve meaningful units for ranges too small/narrow for whole/half
    # labels. This fallback also covers offset domains such as5.12..5.18.
    raw=span/max(1,n-1)
    if raw==0:return np.unique([lo,hi])
    exponent=10**math.floor(math.log10(raw))
    if exponent==0:return np.unique([lo,hi])
    normalized=raw/exponent
    step=min((1,2,2.5,5,10),key=lambda value:abs(value-normalized))*exponent
    ticks=np.arange(math.ceil(lo/step),math.floor(hi/step)+.5)*step
    ticks=ticks[(ticks>=lo-span*1e-12)&(ticks<=hi+span*1e-12)]
    # Tolerance-close automatic endpoints must pass the strict Legend range
    # check; explicit user at values are never clipped by this helper.
    ticks=np.unique(np.clip(ticks,lo,hi))
    ticks[np.abs(ticks)<step*1e-10]=0
    return ticks if len(ticks)>=2 else np.array([lo,hi])


def tick_labels(values,spec=None):
    """Format explicit precision or enough significant digits for uniqueness."""
    if spec is not None:return [format(float(v),spec) for v in values]
    for precision in range(6,18):
        labels=[format(float(v),f'.{precision}g') for v in values]
        if len(set(labels))==len(set(map(float,values))):return labels
    return labels
