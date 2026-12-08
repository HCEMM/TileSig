"""Resolve decoration slices against final native display geometry."""
import numbers
import numpy as np


def index(value):
    if value is None:return None
    if isinstance(value,(bool,np.bool_)) or not isinstance(value,numbers.Integral):raise TypeError('slice must be a zero-based integer')
    if value<0:raise IndexError('slice must be a nonnegative index')
    return int(value)


def slice_box(p,name,box,selection):
    from .decorations import components
    from .slice_geometry import slice_gaps
    from .appearance import _coord
    from .name_layout import envelope,union
    row=selection.get('row_slice');column=selection.get('column_slice');chosen=selection.get('slice')
    axis=None
    if name in ('row_names','row_title','row_dend'):axis='row'
    elif name in ('column_names','column_title','column_dend'):axis='column'
    elif '_annotation:' in name:axis='row' if name.split('_annotation:')[0] in ('left','right') else 'column'
    elif name!='heatmap_body':
        aliases=[k for k,v in components(p).items() if '_annotation:' in k and tuple(v)==tuple(box)]
        if len(aliases)==1:axis='row' if aliases[0].split('_annotation:')[0] in ('left','right') else 'column'
    if chosen is not None:
        if axis is None:raise ValueError('slice selection requires an axis-specific component')
        if axis=='row':row=chosen
        else:column=chosen
    if row is None and column is None:return box
    if name!='heatmap_body' and (axis is None or row is not None and axis!='row' or column is not None and axis!='column'):
        raise ValueError('slice selection does not match the component axis')
    x,y,w,h=box;layout=p._last_layout
    for current,value in [('row',row),('column',column)]:
        if value is None:continue
        key='row' if current=='row' else 'col';value=index(value)
        n=layout['n_rows' if current=='row' else 'n_cols'];breaks=p.row_breaks if current=='row' else p.col_breaks
        bounds=p._get_bounds(n,breaks)
        if value>=len(bounds):raise IndexError('slice index does not identify an existing '+current+' slice')
        begin,end=bounds[value]
        if name in ('row_names','column_names'):
            nodes=layout['row_name_nodes' if current=='row' else 'column_name_nodes']
            selected=union(envelope(node,p._appearance.font_family) for node in nodes if begin<=node['index']<end)
            if selected is None:raise ValueError('selected slice has no visible names')
            x,y,xx,yy=selected;w=xx-x;h=yy-y
        elif name in ('row_title','column_title'):
            nodes=[node for node in layout['title_nodes'] if node['component']==name and tuple(node.get('slice_bounds',()))==(begin,end)]
            selected=union(envelope(node,p._appearance.font_family) for node in nodes)
            if selected is None:raise ValueError('selected slice has no separate title; use per-slice titles')
            x,y,xx,yy=selected;w=xx-x;h=yy-y
        else:
            cell=layout['cell_h' if current=='row' else 'cell_w']
            start=layout['heatmap_y' if current=='row' else 'heatmap_x']+_coord(begin,cell,breaks,slice_gaps(p,current))
            if current=='row':y=start;h=(end-begin)*cell
            else:x=start;w=(end-begin)*cell
    return x,y,w,h
