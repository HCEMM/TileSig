"""Explicit Python graphical parameters and portable point markers."""
from copy import deepcopy
from collections.abc import Mapping
import math
import numpy as np
from matplotlib.colors import to_hex


def _vector(value,key=None):
    if isinstance(value,(str,bytes)) or value is None or np.isscalar(value):return False
    if key in ('col','fill') and isinstance(value,tuple) and len(value) in (3,4) and all(np.isscalar(v) and not isinstance(v,str) for v in value):return False
    return True


def gp_value(gp,key,index=0,default=None):
    value=gp.get(key,default)
    if _vector(value,key):
        if not len(value):raise ValueError(f'gp {key} must not be empty')
        return value[index%len(value)]
    return value


def font_face(value):
    key=str(value).lower()
    if key not in ('plain','normal','1','bold','2','italic','oblique','3','bold.italic','bolditalic','4'):
        raise ValueError('fontface must be plain, bold, italic or bold.italic')
    return key in ('bold','2','bold.italic','bolditalic','4'),key in ('italic','oblique','3','bold.italic','bolditalic','4')


def validate_gp(gp,allowed):
    if gp is None:return {}
    if not isinstance(gp,Mapping):raise TypeError('gp must be a mapping')
    unknown=set(gp)-set(allowed)
    if unknown:raise TypeError('unknown or unsupported gp parameters: '+', '.join(sorted(unknown)))
    result=deepcopy(dict(gp))
    for key,value in result.items():
        values=list(value) if _vector(value,key) else [value]
        if not values:raise ValueError(f'gp {key} must not be empty')
        if key in ('col','fill'):
            normalized=[to_hex(v) if v is not None else None for v in values]
            result[key]=normalized if _vector(value,key) else normalized[0]
        elif key=='fontface':
            for v in values:font_face(v)
        elif key in ('lwd','fontsize'):
            if not np.isfinite(values).all() or any(v<0 if key=='lwd' else v<=0 for v in values):raise ValueError(f'gp {key} must have valid finite sizes')
    return result


def subset_gp(gp,i):
    """Subset vector parameters by zero-based indices; retain scalar entries."""
    if not isinstance(gp,Mapping):raise TypeError('gp must be a mapping')
    ids=np.atleast_1d(i)
    if ids.dtype.kind not in 'iu' or np.any(ids<0):raise IndexError('gp indices must be zero-based nonnegative integers')
    result={}
    for key,value in gp.items():
        if _vector(value,key):
            if np.any(ids>=len(value)):raise IndexError('gp index out of bounds')
            result[key]=[deepcopy(value[int(j)]) for j in ids]
        else:result[key]=deepcopy(value)
    return result


def color(value):return 'none' if value is None else to_hex(value)


def draw_marker(f,x,y,r,pch=16,col='black',fill=None,linewidth=.75):
    """R's common pch symbols expressed as primitive geometry."""
    from .annotations_extra import _svg
    aliases={'circle':16,'square':15,'triangle':17,'diamond':18,'plus':3,'cross':4}
    pch=aliases.get(pch,pch)
    if pch not in (0,1,2,3,4,5,6,15,16,17,18,19,20,21,22,23,24,25):raise ValueError(f'unsupported pch: {pch}')
    stroke=color(col)
    filled=pch in (15,16,17,18,19,20)
    inside=stroke if filled else color(fill) if pch>=21 else 'none'
    if pch in (3,4):
        for a,b,c,d in ((-1,0,1,0),(0,-1,0,1)) if pch==3 else ((-1,-1,1,1),(-1,1,1,-1)):
            _svg(f,'line',x1=x+a*r,y1=y+b*r,x2=x+c*r,y2=y+d*r,stroke=stroke,stroke_width=linewidth)
    elif pch in (1,16,19,20,21):
        rr=r*.6 if pch==20 else r
        _svg(f,'circle',cx=x,cy=y,r=rr,fill=inside,
             stroke='none' if filled else stroke,stroke_width=0 if filled else linewidth)
    elif pch in (0,15,22):
        _svg(f,'rect',x=x-r,y=y-r,width=2*r,height=2*r,fill=inside,stroke=stroke,stroke_width=0 if filled else linewidth)
    else:
        if pch in (5,18,23):points=[(x,y-r),(x+r,y),(x,y+r),(x-r,y)]
        else:
            sign=-1 if pch in (6,25) else 1
            points=[(x,y-sign*r),(x+r,y+sign*r),(x-r,y+sign*r)]
        _svg(f,'polygon',points=' '.join(f'{xx},{yy}' for xx,yy in points),fill=inside,stroke=stroke,stroke_width=0 if filled else linewidth)


__all__=['subset_gp']
