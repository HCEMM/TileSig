"""Opt-in merge-index styling and markers for embedded native hierarchies."""
import numpy as np
from .graphics import validate_gp,_vector,gp_value,draw_marker,color


def validate_nodes(gp):
    if gp is None:return None
    gp=validate_gp(gp,{'col','fill','lwd','pch','size'})
    sizes=np.atleast_1d(gp.get('size',1.5))
    if not np.isfinite(sizes).all() or np.any(sizes<=0):raise ValueError('dendrogram node size must be positive finite mm')
    symbols=gp.get('pch','circle');symbols=list(symbols) if _vector(symbols) else [symbols]
    allowed={0,1,2,3,4,5,6,15,16,17,18,19,20,21,22,23,24,25,'circle','square','triangle','diamond','plus','cross'}
    if not symbols or any(s not in allowed for s in symbols):raise ValueError('unsupported dendrogram node pch')
    return gp


def branch_options(p,axis):
    gp=p._dend_gp[axis];nodes=p._dend_node_gp[axis]
    # Keep the historical default geometry/string path byte-identical.
    if nodes is None and not any(_vector(v,k) for k,v in gp.items()):return {}
    return {'branch_gp':gp,'node_gp':nodes}


def style_branch(p,points,index,gp,node_gp):
    """Linkage-row index drives styles even after a hierarchy is rotated."""
    a=p._appearance
    attrs=f' data-merge="{index+1}" stroke="{color(gp_value(gp or {},"col",index,"black"))}" stroke-width="{a.pt(float(gp_value(gp or {},"lwd",index,.75)))}"'
    polyline='<polyline points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in points)+'"'+attrs+'/>'
    if node_gp is None:return polyline
    import io
    sink=io.StringIO();x=(points[1][0]+points[2][0])/2;y=(points[1][1]+points[2][1])/2
    sink.write(f'<g data-dend-node="{index+1}">')
    draw_marker(sink,x,y,a.mm(float(gp_value(node_gp,'size',index,1.5)))/2,
        pch=gp_value(node_gp,'pch',index,'circle'),col=gp_value(node_gp,'col',index,'black'),
        fill=gp_value(node_gp,'fill',index),linewidth=a.pt(float(gp_value(node_gp,'lwd',index,.75))))
    sink.write('</g>')
    return polyline+sink.getvalue()


def marker_padding(p,axis):
    gp=p._dend_node_gp[axis]
    if gp is None:return 0.
    radius=p._appearance.mm(float(np.max(np.atleast_1d(gp.get('size',1.5)))))/2
    stroke=p._appearance.pt(float(np.max(np.atleast_1d(gp.get('lwd',.75)))))/2
    return radius+stroke
