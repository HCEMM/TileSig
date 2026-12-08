"""Order-compatible private item trees; scientific linkages remain immutable."""
import numpy as np


def tree_matches_order(linkage, source_ids, requested_ids):
    return rotated_linkage(linkage,source_ids,requested_ids) is not None


def rotated_linkage(linkage, source_ids, requested_ids):
    n=len(linkage)+1
    lookup={str(v):i for i,v in enumerate(requested_ids)}
    if len(source_ids)!=n or len(lookup)!=n or set(map(str,source_ids))!=set(lookup):return None
    lo=np.r_[[lookup[str(v)] for v in source_ids],np.zeros(n-1,dtype=int)]
    hi=lo.copy();counts=np.r_[np.ones(n,dtype=int),np.zeros(n-1,dtype=int)]
    out=np.asarray(linkage).copy()
    for i,row in enumerate(out):
        a,b=map(int,row[:2]);node=n+i
        lo[node]=min(lo[a],lo[b]);hi[node]=max(hi[a],hi[b]);counts[node]=counts[a]+counts[b]
        if hi[node]-lo[node]+1!=counts[node]:return None
        if lo[a]>lo[b]:row[:2]=[b,a]
    return out


def make_item_display_tree(plot, axis):
    from .parent_dendrogram import _DisplayLinkage,group_linkage
    from .ordering_policy import resolve_axis_order
    source=getattr(plot,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids')
    names=plot.row_names if axis=='row' else plot.col_names
    n=len(names)
    if getattr(plot,axis+'_compression',1)>1:
        raise ValueError('item dendrogram requires uncompressed source identities')
    if n<2:return None
    native=getattr(plot,axis+'_linkage')
    if native is not None:
        compatible=rotated_linkage(native,source,names)
        if compatible is not None:
            result=compatible.view(_DisplayLinkage)
            ranks={str(v):i for i,v in enumerate(names)}
            result._display_leaf_positions=np.array([ranks[str(v)]*10.+5. for v in source])
            result._display_item_tree=True
            result._preserve_item_heights=True
            result._display_representation='compatible source tree rotation'
            return result
    children=getattr(plot,'_within_children',{}).get(axis)
    if resolve_axis_order(plot,axis).item=='tree' and children is None:
        raise ValueError('item dendrogram tree order is unavailable or incompatible; use item_dendrogram_order="preserve"')
    if n>3000:
        raise ValueError('new order-preserving item dendrogram exceeds 3000 elements; use groups or none')
    cuts=getattr(plot,axis+'_breaks')
    if cuts is not None and len(cuts):
        import copy
        from .dendrograms import Dendrogram,merge_dendrogram
        bounds=np.r_[0,np.asarray(cuts,dtype=int),n]
        children=getattr(plot,'_within_children',{}).get(axis)
        if children is None:
            children=[]
            for start,end in zip(bounds[:-1],bounds[1:]):
                if end-start==1:
                    z=np.empty((0,4))
                else:
                    child=copy.copy(plot)
                    child._matrix_sorted=plot._matrix_sorted[start:end,:] if axis=='row' else plot._matrix_sorted[:,start:end]
                    z=group_linkage(child,axis,np.arange(1,end-start))
                children.append(Dendrogram(z,labels=names[start:end]))
        parent=Dendrogram(group_linkage(plot,axis,cuts))
        combined=merge_dendrogram(parent,children)
        result=combined.linkage.view(_DisplayLinkage)
        ranks={str(v):i for i,v in enumerate(names)}
        result._display_leaf_positions=np.array([ranks[str(v)]*10.+5. for v in combined.labels])
        result._display_item_tree=True
        result._parent_boundary=max(child.height for child in children)
        result._display_representation='retained hierarchical children with ordered group parent' if getattr(plot,'_within_children',{}).get(axis) is not None else 'adjacency-constrained item children with ordered group parent'
        return result
    # Every displayed item is a singleton group. Complete linkage only merges
    # adjacent intervals, so its traversal exactly matches the display order.
    result=group_linkage(plot,axis,np.arange(1,n))
    del result._display_block_bounds
    result._display_leaf_positions=np.arange(n)*10.+5.
    result._display_item_tree=True
    result._display_representation='adjacency-constrained complete linkage in prepared profile space'
    return result
