"""Explicit identity-bound tree utilities and native dendrogram scenes.

These opt-in helpers never replace the original automatic clustering engine.
Linkage uses SciPy's zero-based leaf/node references; labels bind original IDs.
"""
import copy
import math
from collections.abc import Mapping
import numpy as np
import pandas as pd
from .style import Appearance
from .graphics import validate_gp,gp_value,color


class Dendrogram:
    def __init__(self,linkage,labels=None,*,leaf_positions=None,leaf_heights=None,metadata=None):
        z=np.asarray(linkage,dtype=float)
        if z.ndim!=2 or z.shape[1]!=4:raise ValueError('linkage must have shape (n-1,4)')
        n=len(z)+1
        labels=tuple(str(i) for i in range(n)) if labels is None else tuple(map(str,labels))
        if len(labels)!=n:raise ValueError('labels must identify every leaf; empty trees are unsupported')
        if len(set(labels))!=n:raise ValueError('leaf labels must be unique after string conversion')
        if not np.isfinite(z).all() or np.any(z[:,2]<0):raise ValueError('linkage heights/values must be finite and heights nonnegative')
        counts=np.ones(2*n-1,dtype=np.int64);used=np.zeros(2*n-1,dtype=bool)
        for i,(left,right,height,count) in enumerate(z):
            if left!=int(left) or right!=int(right) or min(left,right)<0 or max(left,right)>=n+i:raise ValueError('linkage child reference must identify an earlier node')
            left,right=int(left),int(right)
            if left==right or used[left] or used[right]:raise ValueError('linkage tree reuses a child reference')
            expected=counts[left]+counts[right]
            if count!=expected:raise ValueError('linkage member count is inconsistent with tree topology')
            counts[n+i]=expected;used[left]=used[right]=True
        self._linkage=z.copy();self.labels=labels
        self._order=self._traversal(z,n)
        positions=np.arange(n,dtype=float)+.5 if leaf_positions is None else np.asarray(leaf_positions,dtype=float)
        if positions.shape!=(n,) or not np.isfinite(positions).all() or np.any(np.diff(positions)<=0):raise ValueError('displayed leaf positions must be finite and strictly increasing')
        heights=np.zeros(n) if leaf_heights is None else np.asarray(leaf_heights,float)
        if heights.shape!=(n,) or not np.isfinite(heights).all() or np.any(heights<0):raise ValueError('leaf heights must be finite and nonnegative')
        self._positions=positions.copy();self._leaf_heights=heights.copy();self.metadata=copy.deepcopy(metadata or {})

    @staticmethod
    def _traversal(z,n):
        order=[];stack=[2*n-2]
        while stack:
            node=stack.pop()
            if node<n:order.append(node)
            else:
                left,right=z[node-n,:2].astype(int);stack.extend((right,left))
        return np.asarray(order,dtype=int)

    @property
    def linkage(self):return self._linkage.copy()
    @property
    def leaf_order(self):return self._order.copy()
    @property
    def leaf_labels(self):return tuple(self.labels[i] for i in self._order)
    @property
    def height(self):return float(self._linkage[-1,2]) if len(self._linkage) else float(self._leaf_heights[0])
    def to_linkage(self,labels=None):
        if np.any(self._leaf_heights):raise ValueError('nonzero leaf heights cannot be represented by a plain SciPy linkage')
        result=self.linkage
        if labels is not None:
            labels=tuple(map(str,labels))
            if len(labels)!=len(self.labels) or len(set(labels))!=len(labels) or set(labels)!=set(self.labels):raise ValueError('requested linkage labels must match every unique source ID')
            lookup={label:i for i,label in enumerate(labels)};n=len(labels)
            for row in result:
                for j in (0,1):
                    if row[j]<n:row[j]=lookup[self.labels[int(row[j])]]
        return result


def as_dendrogram(object,labels=None):
    if isinstance(object,Dendrogram):
        if labels is not None and tuple(map(str,labels))!=object.labels:raise ValueError('labels conflict with the existing tree IDs; use to_linkage(labels=...)')
        return Dendrogram(object._linkage,object.labels,leaf_positions=object._positions,leaf_heights=object._leaf_heights,metadata=object.metadata)
    return Dendrogram(object,labels)


def dend_heights(object):
    if object is None:return 0.
    if isinstance(object,Dendrogram) or isinstance(object,np.ndarray) and object.ndim==2:return as_dendrogram(object).height
    # A numeric nested linkage is one tree; a sequence of tree objects is many.
    try:
        arr=np.asarray(object,dtype=float)
        if arr.ndim==2 and arr.shape[1]==4:return Dendrogram(arr).height
    except (ValueError,TypeError):pass
    return np.asarray([as_dendrogram(t).height for t in object],dtype=float)


def dend_xy(dend):
    t=as_dendrogram(dend)
    return {'x':t._positions.copy(),'y':np.array([0.,t.height])}


def adjust_dend_by_x(dend,leaf_pos=None):
    t=as_dendrogram(dend)
    return Dendrogram(t._linkage,t.labels,leaf_positions=np.arange(len(t.labels))+.5 if leaf_pos is None else leaf_pos,leaf_heights=t._leaf_heights,metadata=t.metadata)


def dend_segments(dend):
    t=as_dendrogram(dend);n=len(t.labels)
    x=np.empty(2*n-1);x[t._order]=t._positions
    y=np.r_[t._leaf_heights,t._linkage[:,2]];segments=[];merges=[]
    for i,row in enumerate(t._linkage):
        left,right=map(int,row[:2]);node=n+i;x[node]=(x[left]+x[right])/2
        segments.extend(((x[left],y[left],x[left],y[node]),(x[right],y[right],x[right],y[node]),(x[left],y[node],x[right],y[node])))
        merges.extend((i,i,i))
    return {'segments':np.asarray(segments,dtype=float).reshape(-1,4),'merge_index':np.asarray(merges,dtype=int),'node_x':x,'node_y':y,'leaf_labels':t.leaf_labels}


def merge_dendrogram(parent,children,only_parent=False):
    p=as_dendrogram(parent)
    if isinstance(children,Mapping):
        if len(set(map(str,children)))!=len(children):raise ValueError('children mapping keys must remain unique after string conversion')
        if set(map(str,children))!=set(p.labels):raise ValueError('children mapping must match parent leaf IDs')
        by_id={str(k):v for k,v in children.items()};children=[by_id[label] for label in p.labels]
    if len(children)!=len(p.labels):raise ValueError('number of children must equal parent leaf count')
    trees=[as_dendrogram(c) for c in children];heights=np.array([t.height for t in trees]);shift=float(heights.max())
    meta={'children_height':heights.tolist(),'parent_height':p.height}
    if only_parent:
        z=p.linkage;z[:,2]+=shift
        return Dendrogram(z,p.labels,leaf_positions=p._positions,leaf_heights=heights,metadata=meta)
    labels=tuple(label for tree in trees for label in tree.labels)
    if len(set(labels))!=len(labels):raise ValueError('merged children need globally unique source leaf IDs')
    n=len(labels);rows=[];roots=[];offset=0;leaf_heights=[]
    for t in trees:
        size=len(t.labels);node_map={i:offset+i for i in range(size)}
        for i,row in enumerate(t._linkage):
            left,right=map(int,row[:2]);node_map[size+i]=n+len(rows)
            rows.append([node_map[left],node_map[right],row[2],row[3]])
        roots.append(node_map[2*size-2]);offset+=size;leaf_heights.extend(t._leaf_heights)
    node_map=dict(enumerate(roots));counts={i:1 for i in range(n)}
    for i,row in enumerate(rows):counts[n+i]=int(row[3])
    for i,row in enumerate(p._linkage):
        left,right=(node_map[int(k)] for k in row[:2]);node_map[len(p.labels)+i]=n+len(rows)
        rows.append([left,right,row[2]+shift,counts[left]+counts[right]]);counts[n+len(rows)-1]=counts[left]+counts[right]
    return Dendrogram(np.asarray(rows).reshape(-1,4),labels,leaf_heights=leaf_heights,metadata=meta)


def _budget(n,max_bytes):
    if max_bytes is None:return
    if not np.isscalar(max_bytes) or not np.isfinite(max_bytes) or max_bytes<=0:raise ValueError('max_bytes must be finite positive or None')
    need=3*8*n*(n-1)//2
    if need>max_bytes:raise ValueError(f'pairwise distance workspace estimate {need:,} bytes exceeds budget {max_bytes:,}; supply a tree or increase max_bytes')


def _matrix(mat,axis,labels):
    if axis not in (0,1):raise ValueError('axis must be0 (rows) or1 (columns)')
    if hasattr(mat,'toarray'):raise TypeError('group tree helpers require dense input; sparse streaming is separate work')
    ids=list(mat.index if axis==0 else mat.columns) if isinstance(mat,pd.DataFrame) else None
    arr=np.asarray(mat,dtype=float)
    if arr.ndim!=2 or min(arr.shape)==0:raise ValueError('matrix axes must be nonempty; empty input is unsupported')
    if not np.isfinite(arr).all():raise ValueError('clustering input must be finite numeric values')
    arr=arr if axis==0 else arr.T
    ids=ids if labels is None else labels
    ids=tuple(map(str,range(len(arr)) if ids is None else ids))
    if len(ids)!=len(arr) or len(set(ids))!=len(ids):raise ValueError('labels must identify every unique matrix observation')
    return arr,ids


def _tree_for(data,ids,method,metric,max_bytes):
    from .clustering import explicit_linkage
    if len(data)==1:return Dendrogram(np.empty((0,4)),ids)
    return Dendrogram(explicit_linkage(data,method=method,metric=metric,max_bytes=max_bytes),ids)


def _flat_linkage(size):
    """Balanced zero-height tree in source order, O(n) work and O(log n) depth.

    This avoids a deep artificial chain reaching the retained recursive SciPy
    geometry adapter when a large group is passed back to a Heatmap.
    """
    rows=[];roots={};stack=[(0,size,False)]
    while stack:
        start,end,visited=stack.pop()
        if end-start==1:roots[start,end]=start;continue
        middle=(start+end)//2
        if visited:
            roots[start,end]=size+len(rows)
            rows.append([roots[start,middle],roots[middle,end],0,end-start])
        else:stack.extend(((start,end,True),(middle,end,False),(start,middle,False)))
    return np.asarray(rows,dtype=float).reshape(-1,4)


def _group_tree(mat,factor,axis,labels,within,within_method,between_method,metric,max_bytes):
    arr,ids=_matrix(mat,axis,labels);groups=np.asarray(factor,dtype=object)
    if groups.ndim!=1 or len(groups)!=len(arr) or pd.isna(groups).any():raise ValueError('groups must supply one nonmissing label per observation')
    categories=factor.categories if isinstance(factor,pd.Categorical) else factor.cat.categories if isinstance(getattr(factor,'dtype',None),pd.CategoricalDtype) else None
    declared=list(categories) if categories is not None else list(dict.fromkeys(groups))
    levels=[g for g in declared if np.any(groups==g)]
    if len(set(map(str,levels)))!=len(levels):raise ValueError('group IDs must remain unique after string conversion')
    members=[np.flatnonzero(groups==g) for g in levels]
    _budget(len(levels),max_bytes)
    if within:
        for indices in members:_budget(len(indices),max_bytes)
    means=np.vstack([arr[index].mean(axis=0) for index in members])
    parent=_tree_for(means,tuple(map(str,levels)),between_method,metric,max_bytes)
    children=[]
    for index in members:
        names=tuple(ids[i] for i in index);size=len(index)
        if within:
            t=_tree_for(arr[index],names,within_method,metric,max_bytes);z=t.linkage;z[:,2]=0
        else:
            z=_flat_linkage(size)
        children.append(Dendrogram(z,names))
    result=merge_dendrogram(parent,children)
    result.metadata.update(group_order=tuple(map(str,levels)),groups={str(g):tuple(ids[i] for i in index) for g,index in zip(levels,members)},mode='within' if within else 'between')
    return result


def cluster_between_groups(mat,factor,*,axis=1,labels=None,between_method='complete',metric='euclidean',max_bytes=1_073_741_824):
    return _group_tree(mat,factor,axis,labels,False,'complete',between_method,metric,max_bytes)


def cluster_within_group(mat,factor,*,axis=1,labels=None,within_method='complete',between_method='complete',metric='euclidean',max_bytes=1_073_741_824):
    return _group_tree(mat,factor,axis,labels,True,within_method,between_method,metric,max_bytes)


def _make_cluster(object,axis,method,metric,max_bytes):
    from .renderer import ClusterMapPlotter
    if isinstance(object,ClusterMapPlotter):
        object._compute_clustering();z=object.row_linkage if axis==0 else object.col_linkage
        if z is None:return None
        key='_dendrogram_source_row_ids' if axis==0 else '_dendrogram_source_column_ids'
        ids=getattr(object,key,None)
        if ids is None:
            # Older prepared owners may lack the new identity snapshot. Raw
            # source IDs are safe only when no cleaning changed axis length.
            raw=object.raw_matrix
            ids=raw.index if axis==0 else raw.columns
            if len(ids)!=len(z)+1:raise ValueError('tree source IDs unavailable on this prepared owner; prepare a fresh Heatmap')
        return Dendrogram(z,ids)
    arr,ids=_matrix(object,axis,None);_budget(len(arr),max_bytes)
    return _tree_for(arr,ids,method,metric,max_bytes)


def make_row_cluster(object,*,method='complete',metric='euclidean',max_bytes=1_073_741_824):return _make_cluster(object,0,method,metric,max_bytes)

def make_column_cluster(object,*,method='complete',metric='euclidean',max_bytes=1_073_741_824):return _make_cluster(object,1,method,metric,max_bytes)


class DendrogramScene:
    def __init__(self,dend,*,facing='bottom',order='normal',gp=None,width=80,height=30):
        if facing not in ('bottom','top','left','right'):raise ValueError('invalid dendrogram facing')
        if order not in ('normal','reverse'):raise ValueError('order must be normal or reverse')
        if not np.isfinite([width,height]).all() or min(width,height)<=0:raise ValueError('dendrogram width/height must be finite positive mm')
        self.tree=as_dendrogram(dend);self.facing=facing;self.order=order;self.width=float(width);self.height=float(height)
        self.gp=validate_gp(gp,{'col','lwd'})

    def measure(self,*,dpi=300,unit='mm'):
        if not np.isfinite(dpi) or dpi<=0:raise ValueError('dpi must be finite positive')
        factor=1 if unit=='mm' else dpi/25.4 if unit=='px' else 72/25.4 if unit=='pt' else None
        if factor is None:raise ValueError('unit must be mm, pt or px')
        return (self.width+4)*factor,(self.height+4)*factor

    def _scene(self,dpi):
        from .pdf_renderer import PdfSink
        a=Appearance(dpi);w,h=map(math.ceil,self.measure(dpi=dpi,unit='px'))
        if max(w,h)>10000 or w*h>20_000_000:raise ValueError('dendrogram canvas exceeds pixel budget; lower DPI or physical size')
        geometry=dend_segments(self.tree);segments=geometry['segments'];n=len(self.tree.labels)
        low,high=float(self.tree._positions[0]-.5),float(self.tree._positions[-1]+.5)
        ymax=max(float(geometry['node_y'].max()),1e-12);sink=PdfSink()
        widths=[a.pt(float(gp_value(self.gp,'lwd',i,1))) for i in range(max(1,n-1))];inset=max(widths)/2
        bw,bh=a.mm(self.width),a.mm(self.height)
        if min(bw,bh)<=2*inset:raise ValueError('dendrogram size is too small for requested stroke width')
        def point(x,y):
            leaf=(x-low)/(high-low);depth=y/ymax
            if self.order=='reverse':leaf=1-leaf
            if self.facing=='bottom':xx,yy=leaf,1-depth
            elif self.facing=='top':xx,yy=leaf,depth
            elif self.facing=='left':xx,yy=depth,1-leaf
            else:xx,yy=1-depth,1-leaf
            return a.mm(2)+inset+xx*(bw-2*inset),a.mm(2)+inset+yy*(bh-2*inset)
        for segment,index in zip(segments,geometry['merge_index']):
            x0,y0,x1,y1=segment;x0,y0=point(x0,y0);x1,y1=point(x1,y1)
            sink.write(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{color(gp_value(self.gp,"col",int(index),"black"))}" stroke-width="{widths[index]}"/>')
        return sink,w,h,a

    def save(self,path,fmt=None,dpi=300):
        from .api import _save_ops
        sink,w,h,a=self._scene(dpi);return _save_ops(sink,w,h,dpi,a.font_family,path,fmt)
    def _repr_svg_(self):
        from .api import _ops_svg
        sink,w,h,a=self._scene(96);return _ops_svg(sink,w,h,a.dpi,a.font_family)


def dendrogramGrob(dend,**kwargs):return DendrogramScene(dend,**kwargs)


def draw_dend(dend,output_path=None,*,dpi=300,**kwargs):
    scene=dend if isinstance(dend,DendrogramScene) else DendrogramScene(dend,**kwargs)
    if output_path is not None:scene.save(output_path,dpi=dpi);return scene
    from .api import _ops_svg
    sink,w,h,a=scene._scene(dpi);return _ops_svg(sink,w,h,dpi,a.font_family)


def grid_dendrogram(dend,output_path=None,**kwargs):return draw_dend(dend,output_path,**kwargs)


__all__=['Dendrogram','as_dendrogram','dend_heights','dend_xy','adjust_dend_by_x','dend_segments','merge_dendrogram','cluster_between_groups','cluster_within_group','make_row_cluster','make_column_cluster','DendrogramScene','dendrogramGrob','draw_dend','grid_dendrogram']
