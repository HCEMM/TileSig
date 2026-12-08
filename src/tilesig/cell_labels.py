"""Bounded, identity-aware cell labels on the existing native layer protocol."""
from numbers import Real

import numpy as np
from .slice_geometry import slice_gaps
import pandas as pd
from matplotlib.colors import to_hex


class CellLabels:
    def __init__(self,frame,labels,number_format='%.2f',color='#555555',fontsize=8,previous=None,maximum=10000,*,format_custom=False):
        if not isinstance(maximum,(int,np.integer)) or maximum<1:raise ValueError('maximum number-label budget must be positive')
        if frame.size>maximum:raise ValueError('cell label budget exceeded; increase max_number_labels explicitly')
        if not np.isscalar(fontsize) or not np.isfinite(fontsize) or fontsize<=0:raise ValueError('number fontsize must be positive finite points')
        if not isinstance(number_format,str):raise TypeError('number_format must be a percent-format string')
        try:number_format%1.25
        except (ValueError,TypeError) as e:raise ValueError('invalid number_format') from e
        self.data=None
        if labels is not True:
            parameter = 'cell_labels' if format_custom else 'display_numbers'
            if isinstance(labels,pd.DataFrame):
                data=labels.copy();data.index=data.index.map(str);data.columns=data.columns.map(str)
                rows=frame.index.map(str);cols=frame.columns.map(str)
                if not data.index.is_unique or not data.columns.is_unique or set(data.index)!=set(rows) or set(data.columns)!=set(cols):raise ValueError(f'{parameter} matrix IDs/shape must match input')
                data=data.reindex(index=rows,columns=cols)
            else:
                array=np.asarray(labels,dtype=object)
                if array.shape!=frame.shape:raise ValueError(f'{parameter} matrix shape must match input')
                data=pd.DataFrame(array,index=frame.index.map(str),columns=frame.columns.map(str))
            self.data=data
        self.number_format=number_format;self.color=to_hex(color);self.fontsize=float(fontsize)
        self.format_custom = format_custom
        if previous is not None and not callable(previous):raise TypeError('layer_fun must be callable')
        self.previous=previous;self.maximum=int(maximum)

    def __call__(self,jj,ii,sink,layout):
        from .appearance import _text,_coord
        p=sink.plotter
        if len(ii)>self.maximum:raise ValueError('cell label budget exceeded')
        if self.previous is not None:self.previous(jj,ii,sink,layout)
        if self.data is not None:
            if set(map(str,p.row_names))-set(self.data.index) or set(map(str,p.col_names))-set(self.data.columns):raise ValueError('cell-label IDs do not match current heatmap')
        for j,i in zip(jj,ii):
            if self.data is None:
                value=p._matrix_sorted[i,j];text=self.number_format%value if np.isfinite(value) else 'NA'
            else:
                value = self.data.at[str(p.row_names[i]), str(p.col_names[j])]
                if self.format_custom:
                    if not pd.api.types.is_scalar(value):
                        raise TypeError('cell_labels entries must be scalar values or text')
                    if pd.isna(value):
                        continue
                    if isinstance(value, Real) and not isinstance(value, (bool, np.bool_)):
                        if not np.isfinite(value):
                            continue
                        text = self.number_format % value
                    else:
                        text = str(value)
                else:
                    text = str(value)
            x=layout['heatmap_x']+_coord(j,layout['cell_w'],p.col_breaks,slice_gaps(p,'column'))+layout['cell_w']/2
            y=layout['heatmap_y']+_coord(i,layout['cell_h'],p.row_breaks,slice_gaps(p,'row'))+layout['cell_h']/2
            _text(sink,x,y,text,p._appearance.pt(self.fontsize),'middle',color=self.color)

    def transform(self,p,row_map=None,column_map=None,subset=False):
        if self.data is None:return
        if subset:self.data=self.data.reindex(index=p.df.index.map(str),columns=p.df.columns.map(str)).copy()
        else:self.data=self.data.rename(index=row_map or {},columns=column_map or {})
