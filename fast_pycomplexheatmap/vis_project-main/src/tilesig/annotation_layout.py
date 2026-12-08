"""Collection band sizes/gaps shared by layout, drawing and component queries."""
from collections.abc import Mapping
import uuid
import numpy as np
from .annotation import SimpleAnnotation


def _values(value,names,label,default=None):
    if value is None:return [default]*len(names)
    if isinstance(value,Mapping):
        if set(value)-set(names):raise ValueError('unknown '+label+' tracks')
        return [value.get(n,default) for n in names]
    if isinstance(value,str) or np.isscalar(value):return [value]*len(names)
    values=list(value)
    if len(values)!=len(names):raise ValueError(label+' must match the annotation track count')
    return values


def configure(collection,*,simple_anno_size=None,annotation_height=None,annotation_width=None,
              gap=None,annotation_label=None,annotation_name_side=None,show_annotation_name=True,height=None,width=None,gp=None,annotation_name_align=False):
    if not isinstance(annotation_name_align,(bool,np.bool_)):raise TypeError('annotation_name_align must be boolean')
    # A value token survives copies without retaining references to source tracks.
    # Name placement resolves only the active members present in the current plot.
    alignment=uuid.uuid4().hex if annotation_name_align else None
    row=collection.which=='row';names=[str(h.label) for h in collection]
    if (row and annotation_height is not None) or (not row and annotation_width is not None):
        raise ValueError('annotation_height is for column orientation; annotation_width is for row orientation')
    if (row and height is not None) or (not row and width is not None):raise ValueError('height is for column annotations; width is for row annotations')
    from .graphics import validate_gp,_vector
    style=validate_gp(gp,{'col','lwd'})
    if any(_vector(v,k) for k,v in style.items()):raise ValueError('collection gp must be uniform; use anno_simple for item styling')
    if simple_anno_size is not None and (not np.isscalar(simple_anno_size) or not np.isfinite(simple_anno_size) or simple_anno_size<=0):raise ValueError('simple_anno_size must be positive finite mm')
    sizes=_values(annotation_width if row else annotation_height,names,'annotation size')
    labels=_values(annotation_label,names,'annotation_label')
    sides=_values(annotation_name_side,names,'annotation_name_side')
    visibility=_values(show_annotation_name,names,'show_annotation_name',True)
    gaps=[]
    if gap is not None:
        gaps=[gap]*max(0,len(names)-1) if np.isscalar(gap) else list(gap)
        if len(gaps)!=max(0,len(names)-1) or any(not np.isscalar(g) or not np.isfinite(g) or g<0 for g in gaps):raise ValueError('gap must be nonnegative finite mm, scalar or one per adjacent pair')
    total=width if row else height
    if total is not None:
        if simple_anno_size is not None or annotation_width is not None or annotation_height is not None:raise ValueError('total size and individual annotation sizes conflict')
        # An explicitly sized collection has an explicit gap in mm, including
        # the unchanged default1pt clearance converted to mm.
        if gap is None:gaps=[25.4/72]*max(0,len(names)-1);gap=25.4/72
        bands=sum(getattr(h,'n_tracks',len(h.df.columns) if h.df is not None else 1) for h in collection)
        if not bands or not np.isscalar(total) or not np.isfinite(total) or total<=sum(gaps):raise ValueError('total annotation size must exceed gaps')
        # Uniform band allocation is an explicit Python subset of R resizing.
        internal=sum(max(0,getattr(h,'n_tracks',len(h.df.columns) if h.df is not None else 1)-1) for h in collection)*25.4/72
        size=(float(total)-sum(gaps)-internal)/bands
        if size<=0:raise ValueError('total annotation size must exceed internal gaps')
        sizes=[size]*len(names)
    token=uuid.uuid4().hex if gap is not None else None
    for i,h in enumerate(collection):
        h._annotation_name_alignment=alignment
        if style and isinstance(h,SimpleAnnotation):h._simple_gp={**getattr(h,'_simple_gp',{}),**style}
        size=sizes[i] if sizes[i] is not None else simple_anno_size if isinstance(h,SimpleAnnotation) else None
        if size is not None:
            if not np.isscalar(size) or not np.isfinite(size) or size<=0:raise ValueError('annotation sizes must be positive finite mm')
            h.height=None;h._fixed_height_mm=float(size)
        if labels[i] is not None:h._annotation_label=str(labels[i])
        if sides[i] is not None:
            if sides[i] not in (('top','bottom') if row else ('left','right')):raise ValueError('annotation name side conflicts with which orientation')
            h._annotation_name_side=sides[i]
        if not isinstance(visibility[i],(bool,np.bool_)):raise TypeError('show_annotation_name values must be boolean')
        h._show_annotation_name=bool(visibility[i])
        if token is not None:
            h._annotation_collection=token;h._annotation_collection_index=i
            if i<len(gaps):h._annotation_gap_after_mm=float(gaps[i])


def between(p,first,second):
    if (getattr(first,'_annotation_collection',None) is not None and
        first._annotation_collection==getattr(second,'_annotation_collection',None) and
        first._annotation_collection_index+1==second._annotation_collection_index):
        return p._appearance.mm(first._annotation_gap_after_mm)
    return p._annot_gap_px


def ordered(p,tracks,backwards=False):
    items=list(reversed(tracks)) if backwards else list(tracks)
    for i,h in enumerate(items):
        gap=p._annot_gap_px
        if i+1<len(items):gap=between(p,items[i+1],h) if backwards else between(p,h,items[i+1])
        yield h,gap


def thickness(p,tracks):
    total=0.
    for i,h in enumerate(tracks):
        n=getattr(h,'n_tracks',len(h.df.columns) if h.df is not None else 1)
        total+=n*p._annot_height(h)+max(0,n-1)*p._annot_gap_px
        if i:total+=between(p,tracks[i-1],h)
    return total


def draw(p,f,tracks,start_x,start_y,pixel_size,total_items,direction):
    backwards=direction in ('up','left');vertical=direction in ('left','right')
    cursor=start_x if vertical else start_y
    for h,gap in ordered(p,tracks,backwards):
        p._draw_annotations(f,[h],cursor if vertical else start_x,start_y if vertical else cursor,pixel_size,total_items,direction)
        n=getattr(h,'n_tracks',len(h.df.columns) if h.df is not None else 1)
        cursor+=(-1 if backwards else 1)*(n*p._annot_height(h)+max(0,n-1)*p._annot_gap_px+gap)
