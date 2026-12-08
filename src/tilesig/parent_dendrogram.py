"""Rendering-only split group trees and opt-in child/parent boundaries.

Scientific linkage/data/order are never replaced. An existing tree boundary is
available when slices are complete subtrees with separated child/parent heights.
Categorical splits can reconstruct private display linkages under the native
hierarchical child and between-profile policy. Display heights are not R's
slice-mean Euclidean clustering distances.
"""
import numpy as np
from scipy.cluster.hierarchy import leaves_list


def child_parent_height(z, breaks):
    if breaks is None or not len(breaks):
        return None
    n=len(z)+1
    cuts=np.asarray(breaks,dtype=int)
    if np.any(cuts<=0) or np.any(cuts>=n) or np.any(np.diff(cuts)<=0):
        return None
    leaves=leaves_list(z)
    groups=np.empty(n,dtype=int)
    groups[leaves]=np.searchsorted(cuts,np.arange(n),side='right')
    counts=np.bincount(groups)
    node_group=np.r_[groups,np.full(n-1,-1,dtype=int)]
    node_size=np.r_[np.ones(n,dtype=int),np.zeros(n-1,dtype=int)]
    roots={int(groups[i]) for i in range(n) if counts[groups[i]]==1}
    child_height=0.
    parent_heights=[]
    for i,(a,b,height,_) in enumerate(z):
        a,b=int(a),int(b);node=n+i
        node_size[node]=node_size[a]+node_size[b]
        if node_group[a]>=0 and node_group[a]==node_group[b]:
            group=node_group[a];node_group[node]=group
            child_height=max(child_height,float(height))
            if node_size[node]==counts[group]:roots.add(int(group))
        else:
            parent_heights.append(float(height))
    if len(roots)!=len(counts) or not parent_heights or min(parent_heights)<=child_height:
        return None
    return child_height


def dashed_separator(start, end, dpi=96):
    """Emit real short polylines; native sinks need no SVG dash support."""
    start=np.asarray(start,dtype=float);end=np.asarray(end,dtype=float)
    length=float(np.linalg.norm(end-start))
    if length<=0:return ''
    step=max(float(dpi)/96.,.01)*3.
    parts=[]
    for offset in np.arange(0.,length,2*step):
        a=start+(end-start)*(offset/length)
        b=start+(end-start)*(min(offset+step,length)/length)
        parts.append(f'<polyline class="parent-dend-separator" points="{a[0]:.3f},{a[1]:.3f} {b[0]:.3f},{b[1]:.3f}" stroke="#666666" fill="none" />')
    return ''.join(parts)


class _DisplayLinkage(np.ndarray):
    """Private drawing coordinates; never replaces scientific linkage state."""


def group_linkage(plotter, axis, breaks):
    """Complete-linkage hierarchy of adjacent displayed block profiles.

    Adjacency preserves the selected heatmap order and keeps subtrees disjoint.
    Source trees are untouched. Work scales with block count rather than item
    count; reading deferred matrices is bounded by the profile chunk size.
    """
    from scipy.spatial.distance import cdist
    data=plotter._matrix_sorted
    n,features=data.shape if axis=='row' else data.shape[::-1]
    bounds=np.r_[0,np.asarray(breaks,dtype=int),n]
    if np.any(np.diff(bounds)<=0):
        raise ValueError('split dendrogram requires nonempty displayed blocks')
    k=len(bounds)-1
    categories=tuple(getattr(plotter,'_category_labels',{}))
    # Frequencies, rather than means of arbitrary numeric category codes.
    levels=(0,)+categories if categories else ()
    width=features*(len(levels) if levels else 1)
    budget=getattr(plotter,'source_clustering_bytes',plotter._visual_options.get('max_clustering_bytes',1_073_741_824))
    persistent=16*k*width+16*k*k+128*k
    chunk_bytes=min(8*1024**2, max(8, features*8*int(np.max(np.diff(bounds)))))
    if budget is not None:
        if persistent+max(8,features*8)>budget:
            raise ValueError('split dendrogram workspace exceeds max_clustering_bytes')
        chunk_bytes=min(chunk_bytes,budget-persistent)
    chunk=max(1,int(chunk_bytes)//max(1,features*8))
    profiles=np.zeros((k,width),dtype=float)
    for group,(start,end) in enumerate(zip(bounds[:-1],bounds[1:])):
        for offset in range(start,end,chunk):
            stop=min(offset+chunk,end)
            block=data[offset:stop,:] if axis=='row' else data[:,offset:stop].T
            if levels:
                for j,level in enumerate(levels):
                    profiles[group,j*features:(j+1)*features]+=np.count_nonzero(block==level,axis=0)
            else:
                profiles[group]+=np.sum(block,axis=0,dtype=float)
        profiles[group]/=end-start
    if not np.isfinite(profiles).all():
        raise ValueError('split dendrogram block profiles must be finite')
    distances=cdist(profiles,profiles,metric='euclidean')
    active=list(range(k));nodes=list(range(k));sizes=[1]*k;rows=[]
    while len(active)>1:
        # Balanced resolution of exact ties avoids a deep ladder for identical
        # profiles; distance is always the primary merge criterion.
        index=min(range(len(active)-1),key=lambda i:(distances[active[i],active[i+1]],sizes[active[i]]+sizes[active[i+1]],i))
        left,right=active[index:index+2]
        rows.append([nodes[left],nodes[right],distances[left,right],sizes[left]+sizes[right]])
        distances[left,:]=np.maximum(distances[left,:],distances[right,:])
        distances[:,left]=distances[left,:]
        nodes[left]=k+len(rows)-1;sizes[left]+=sizes[right]
        del active[index+1]
    result=np.asarray(rows,dtype=float).view(_DisplayLinkage)
    result._display_block_bounds=bounds
    return result


def display_linkage(plotter, axis):
    shared=getattr(plotter,'_shared_display_linkages',{})
    if axis in shared:return shared[axis]
    native=getattr(plotter,axis+'_linkage')
    breaks=getattr(plotter,axis+'_breaks')
    from .ordering_policy import display_mode
    mode=display_mode(plotter,axis)
    split=breaks is not None and len(breaks)>0
    count=getattr(plotter,'_source_axis_sizes',{}).get(axis,len(getattr(plotter,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids')))
    if mode=='auto':
        explicit_tree=(getattr(plotter,axis+'_split')==1 and getattr(plotter,axis+'_cluster_map') is None and getattr(plotter,axis+'_cluster'))
        if split:mode='groups' if plotter.split_dendrogram=='groups' else 'items'
        else:mode='items' if explicit_tree or plotter.split_dendrogram=='full' or 2<=count<=plotter.auto_dendrogram_max_items else 'none'
        if getattr(plotter,axis+'_compression',1)>1 and mode=='items' and not explicit_tree:mode='none'
    plotter.render_report.setdefault('dendrograms',{})[axis]={'mode':mode,'source_elements':count,'auto_limit':plotter.auto_dendrogram_max_items}
    if mode=='none':return None
    from .ordering_policy import resolve_axis_order
    legacy_parent=(getattr(plotter,'_show_parent_dend_line',None) is True and native is None
                   and resolve_axis_order(plotter,axis).within is None)
    if mode=='items' and not legacy_parent:
        from .item_display_tree import make_item_display_tree
        try:
            result=make_item_display_tree(plotter,axis)
        except ValueError as exc:
            explicit=(getattr(plotter,'row_dendrogram' if axis=='row' else 'column_dendrogram')!='auto'
                      or plotter.split_dendrogram=='full' or axis in getattr(plotter,'_explicit_tree_axes',()))
            if explicit or 'workspace' not in str(exc):raise
            plotter.render_report['dendrograms'][axis].update(mode='none',reason='automatic item tree exceeds workspace')
            return None
        plotter.render_report['dendrograms'][axis]['representation']=getattr(result,'_display_representation','compatible source tree')
        return result
    if (mode=='groups'
            and getattr(plotter,'_show_parent_dend_line',None) is not True
            and breaks is not None and len(breaks)):
        prefix='row' if axis=='row' else 'column'
        enabled=plotter.cluster_dendrogram or getattr(plotter,prefix+'_dendrogram')=='groups'
        plotter.render_report['dendrograms'][axis]['representation']='adjacent complete linkage of block profiles'
        return group_linkage(plotter,axis,breaks) if enabled else None
    if mode=='groups':return None
    if native is not None or getattr(plotter,'_show_parent_dend_line',None) is not True:
        return native
    if breaks is None or not len(breaks):return native
    if not getattr(plotter,axis+'_cluster'):return native
    data=plotter._matrix_sorted if axis=='row' else plotter._matrix_sorted.T
    n=len(data)
    if getattr(plotter,axis+'_compression',1)>1:
        raise ValueError('show_parent_dend_line display trees do not support compressed categorical splits')
    method=plotter._visual_options.get(axis+'_cluster_method') or plotter.cluster_method
    if method=='auto':method='ward'
    if method not in ('ward','average','complete','single','weighted','centroid','median'):
        raise ValueError('show_parent_dend_line requires hierarchical categorical-slice clustering')
    from .clustering import explicit_linkage
    from .dendrograms import Dendrogram, merge_dendrogram
    budget=plotter._visual_options.get('max_clustering_bytes',1_073_741_824)
    bounds=np.r_[0,np.asarray(breaks,dtype=int),n]
    sizes=np.diff(bounds)
    need=24*(int(np.max(sizes))*(int(np.max(sizes))-1)//2+len(sizes)*(len(sizes)-1)//2)+16*data.size
    if budget is not None and need>budget:
        raise ValueError('show_parent_dend_line display-tree workspace exceeds max_clustering_bytes')
    # No cache: subsets, composition copies, resize and ID changes remain bound
    # to the current displayed matrix and current slice boundaries.
    children=[];profiles=[]
    metric=plotter._visual_options.get(axis+'_distance') or 'euclidean'
    for start,end in zip(bounds[:-1],bounds[1:]):
        block=data[start:end]
        z=explicit_linkage(block,method=method,metric=metric,max_bytes=budget) if len(block)>1 else np.empty((0,4))
        children.append(Dendrogram(z,labels=[str(i) for i in range(start,end)]))
        profiles.append(np.mean(block,axis=0))
    profiles=np.asarray(profiles)
    # Native between-group policy is correlation + average linkage. Constant
    # profiles produce undefined correlation and reject rather than inventing it.
    parent=explicit_linkage(profiles,method='average',metric='correlation',max_bytes=budget)
    combined=merge_dendrogram(Dendrogram(parent),children)
    from .item_display_tree import rotated_linkage,make_item_display_tree
    aligned=rotated_linkage(combined.linkage,list(map(str,range(n))),list(map(str,range(n))))
    if aligned is None:
        return make_item_display_tree(plotter,axis)
    result=aligned.view(_DisplayLinkage)
    result._parent_boundary=max(child.height for child in children)
    result._display_leaf_positions=np.arange(n,dtype=float)*10.+5.
    result._display_item_tree=True
    result._preserve_item_heights=True
    return result
