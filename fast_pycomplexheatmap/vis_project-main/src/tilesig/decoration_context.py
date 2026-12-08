"""Opt-in physical subframes and data coordinates for native drawing callbacks."""
from dataclasses import dataclass,replace
import numpy as np
from .decorations import DrawingContext


def inset(context,*,left=0,right=0,top=0,bottom=0):
    values=np.asarray([left,right,top,bottom],float)
    if not np.isfinite(values).all() or np.any(values<0) or left+right>=1 or top+bottom>=1:
        raise ValueError('inset fractions must be finite, nonnegative and leave positive width/height')
    return replace(context,x=context.x+left*context.width,y=context.y+top*context.height,
        width=context.width*(1-left-right),height=context.height*(1-top-bottom))


def _domain(value,name):
    values=np.asarray(value,float)
    if values.shape!=(2,) or not np.isfinite(values).all() or values[1]<=values[0]:
        raise ValueError(name+' must contain two finite increasing values')
    span=values[1]-values[0]
    if not np.isfinite(span):raise ValueError(name+' span must be finite')
    return tuple(map(float,values))


def scaled(context,*,xlim=(0,1),ylim=(0,1),y_up=True):
    if not isinstance(y_up,(bool,np.bool_)):raise TypeError('y_up must be boolean')
    return _ScaledDrawingContext(context.sink,context.x,context.y,context.width,context.height,
        _domain(xlim,'xlim'),_domain(ylim,'ylim'),bool(y_up))


@dataclass(frozen=True)
class _ScaledDrawingContext(DrawingContext):
    xlim:tuple=(0.,1.)
    ylim:tuple=(0.,1.)
    y_up:bool=True

    def _nx(self,value):return (value-self.xlim[0])/(self.xlim[1]-self.xlim[0])
    def _ny(self,value):
        fraction=(value-self.ylim[0])/(self.ylim[1]-self.ylim[0])
        return 1-fraction if self.y_up else fraction

    def rect(self,x=0,y=0,width=1,height=1,fill='none',stroke='none',stroke_width=1):
        if not np.isfinite([width,height]).all() or min(width,height)<0:raise ValueError('scaled rectangle dimensions must be finite and nonnegative')
        xx,xx2=self._nx(x),self._nx(x+width);yy,yy2=self._ny(y),self._ny(y+height)
        return super().rect(min(xx,xx2),min(yy,yy2),abs(xx2-xx),abs(yy2-yy),fill,stroke,stroke_width)

    def line(self,x1,y1,x2,y2,color='black',width=1):
        return super().line(self._nx(x1),self._ny(y1),self._nx(x2),self._ny(y2),color,width)

    def text(self,text,x=.5,y=.5,fontsize=12,color='black',anchor='middle'):
        return super().text(text,self._nx(x),self._ny(y),fontsize,color,anchor)

    def circle(self,x=.5,y=.5,radius=.05,fill='black'):
        return super().circle(self._nx(x),self._ny(y),radius,fill)
