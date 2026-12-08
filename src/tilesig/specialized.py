"""Specialized heatmaps drawn through the fast engine, not another plotter.

These Python interfaces implement explicit finite-array contracts. R graphical
parameter objects, viewport callbacks and full specialized argument parity are
tracked separately; unknown options are validated by Heatmap.
"""
from collections import Counter
from collections.abc import Mapping
import re

import numpy as np
from .slice_geometry import slice_gaps
import pandas as pd
from matplotlib.colors import to_hex
from scipy.stats import gaussian_kde

from .api import Heatmap
from .annotation import ExpressionAnnotation, AnnotationBase
from .sets import CombinationMatrix,make_comb_mat,set_size,comb_size,comb_name,order_comb_mat
from .renderer import _generate_distinct_colors


def default_get_type(value):
    if pd.isna(value) or str(value).strip()=='':return []
    return [s.strip() for s in re.split(r'[;:,]',str(value)) if s.strip()]


def unify_mat_list(matrices):
    """Align named binary alteration DataFrames to shared row/column IDs."""
    if not isinstance(matrices,Mapping) or not matrices:raise ValueError('provide a nonempty type-to-matrix mapping')
    frames={k:v.copy() if isinstance(v,pd.DataFrame) else pd.DataFrame(v) for k,v in matrices.items()}
    rows=list(dict.fromkeys(i for f in frames.values() for i in f.index))
    cols=list(dict.fromkeys(i for f in frames.values() for i in f.columns))
    out={}
    for name,f in frames.items():
        if not f.index.is_unique or not f.columns.is_unique:raise ValueError('alteration identifiers must be unique')
        if not f.isin([0,1,False,True]).all().all():raise ValueError('alteration matrices must be binary')
        out[name]=f.reindex(index=rows,columns=cols,fill_value=0).astype(bool)
    return out


def alter_graphic(graphic='rect',width=1,height=1,*,horiz_margin=None,vertical_margin=None,fill='red',col=None,pch=16,linewidth=1):
    """Return a portable oncoPrint callback; margins are in physical points.

    Rectangles use relative cell width/height. Points currently support filled
    circles (pch=16); their radius follows the smaller scaled cell dimension.
    """
    if graphic not in ('rect','point'):raise ValueError('graphic must be rect or point')
    if graphic=='point' and pch!=16:raise ValueError('point graphics currently support pch=16')
    if not np.isfinite([width,height,linewidth]).all() or min(width,height)<=0 or linewidth<0:raise ValueError('graphic dimensions must be positive and finite')
    hm=(1 if width==1 else 0) if horiz_margin is None else float(horiz_margin)
    vm=(1 if height==1 else 0) if vertical_margin is None else float(vertical_margin)
    if not np.isfinite([hm,vm]).all() or min(hm,vm)<0:raise ValueError('margins must be finite and nonnegative')
    color=to_hex(fill) if fill is not None else 'none'
    stroke=to_hex(col) if col is not None else 'none'
    def callback(f,x,y,w,h,*indices):
        p=getattr(f,'plotter',None);point=(p.dpi if p is not None else 96)/72
        arrays=np.broadcast_arrays(*[np.asarray(v,float) for v in (x,y,w,h)])
        for xx,yy,ww,hh in zip(*(v.ravel() for v in arrays)):
            ww=max(0,ww*width-2*hm*point);hh=max(0,hh*height-2*vm*point)
            if graphic=='rect':f.write(f'<rect x="{xx-ww/2}" y="{yy-hh/2}" width="{ww}" height="{hh}" fill="{color}" stroke="{stroke}" stroke-width="{linewidth*point}"/>')
            else:f.write(f'<circle cx="{xx}" cy="{yy}" r="{min(ww,hh)/4}" fill="{color}" stroke="{stroke}" stroke-width="{linewidth*point}"/>')
    return callback


def test_alter_fun(fun,type=None,asp_ratio=1,**kwargs):
    """Return an exportable preview of single, paired and triple alterations."""
    from itertools import combinations
    if not isinstance(fun,Mapping) and not callable(fun):raise TypeError('provide a callback or type-to-callback mapping')
    if callable(fun) and type is None:raise ValueError('type names are required for a single callback')
    types=[t for t in (list(fun) if type is None else [type] if isinstance(type,str) else type) if t!='background']
    if not types:raise ValueError('provide at least one alteration type')
    if isinstance(fun,Mapping) and set(types)-set(fun):raise ValueError('missing alteration callbacks')
    cells=[';'.join(c) for n in range(1,min(3,len(types))+1) for c in combinations(types,n)]
    kwargs.setdefault('aspect_ratio',asp_ratio)
    return oncoPrint(pd.DataFrame([cells],index=['Alterations']),alter_fun=fun,**kwargs)


class OncoPrintBarAnnotation(AnnotationBase):
    """Counts/fractions resolved from the owning oncoPrint at render time."""
    n_tracks=1
    _draws_own_border=True
    _default_height_mm=20
    def __init__(self,type=None,which='column',show_fraction=False,**kwargs):
        if which not in ('column','row'):raise ValueError('which must be column or row')
        side=kwargs.get('side','top' if which=='column' else 'right')
        if side not in ('top','bottom','left','right'):raise ValueError('invalid annotation side')
        if (side in ('left','right'))!=(which=='row'):raise ValueError('side conflicts with which')
        width=kwargs.get('width')
        if width is not None:
            if which!='row':raise ValueError('width is a physical mm thickness for row barplots only')
            if kwargs.get('height') is not None:raise TypeError('width and native height both supplied')
            if not np.isscalar(width) or not np.isfinite(width) or width<=0:raise ValueError('width must be positive finite mm')
            self._fixed_height_mm=float(width)
        self.types=None if type is None else [type] if isinstance(type,str) else list(type)
        self.show_fraction=bool(show_fraction)
        self.border=bool(kwargs.get('border',False))
        self.bar_options=dict(kwargs)
        super().__init__(side=kwargs.pop('side','top' if which=='column' else 'right'),height=kwargs.get('height'),fontsize=kwargs.get('fontsize'),label=kwargs.get('label'))
        self.bar_options.pop('side',None)
        self._show_legend=False
    def _bind_item_colors(self,names):
        if self.bar_options.get('item_colors') is not None:
            from .specialized_support import color_by_ids
            self._item_colors_by_id=color_by_ids(self.bar_options['item_colors'],names)
    def _resolved(self,renderer):
        from .barplot import StackedBarAnnotation
        if not hasattr(renderer,'alterations'):raise ValueError('anno_oncoprint_barplot must belong to an oncoPrint')
        frame=renderer.alterations
        types=list(renderer.alteration_colors) if self.types is None else self.types
        if not types or set(types)-set(renderer.alteration_colors):raise ValueError('requested alteration types are absent')
        row=self.side in ('left','right')
        names=renderer.row_names if row else renderer.col_names
        values={}
        for t in types:
            present=frame.map(lambda cell:t in cell)
            values[t]=present.sum(axis=1 if row else 0).reindex(names).to_numpy(dtype=float)
            if self.show_fraction:values[t]/=frame.shape[1 if row else 0]
        opts=dict(self.bar_options);opts['border']=self.border;opts['side']=self.side
        if opts.get('item_colors') is not None:
            from .specialized_support import color_by_ids
            source=getattr(self,'_item_colors_by_id',None)
            if source is None:source=color_by_ids(opts['item_colors'],frame.index if row else frame.columns)
            opts['item_colors']={str(name):source[str(name)] for name in names}
        if row:opts.setdefault('axis_param',{'side':'top','labels_rot':0})
        if not self.show_fraction:
            params=dict(opts.get('axis_param') or {})
            params.setdefault('at',_onco_count_ticks(pd.DataFrame(values).sum(axis=1).max()))
            opts['axis_param']=params
        obj=StackedBarAnnotation(pd.DataFrame(values,index=names),colors={t:renderer.alteration_colors[t] for t in types},**opts)
        obj.side=self.side;obj.label=self.label;obj.height=self.height
        obj._default_height_mm=self._default_height_mm
        for key in ('_fixed_height_mm','_show_annotation_name','_annotation_name_gp','_annotation_name_rot','_annotation_name_offset'):
            if hasattr(self,key):setattr(obj,key,getattr(self,key))
        return obj
    def axis_padding(self,renderer):return self._resolved(renderer).axis_padding(renderer)
    def draw(self,f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer):
        self._resolved(renderer).draw(f,start_x,start_y,pixel_size,bounds,gap_pixels,direction,renderer)


def anno_oncoprint_barplot(type=None,which='column',show_fraction=False,**kwargs):
    return OncoPrintBarAnnotation(type,which,show_fraction,**kwargs)


def _onco_count_ticks(maximum):
    from .appearance import nice_ticks
    ticks=nice_ticks(0,max(1,float(maximum)),n=3)
    return ticks[np.isclose(ticks,np.rint(ticks))]


def oncoPrint(
    mat, col=None, alter_fun=None, get_type=default_get_type, name='Alterations',
    remove_empty_rows=False, remove_empty_columns=False, show_pct=True,
    pct_gp=None, pct_digits=0, pct_side='left', pct_include=None,
    alter_fun_is_vectorized=False, alter_fun_with_indices=False, sort='input',
    *, sample=None, gene=None, event=None, sample_ids=None, gene_ids=None, **kwargs,
):
    """Draw multiple alterations per gene/sample as stacked colored rectangles.

    Input is a cell matrix, a mapping of binary event matrices, or a long
    DataFrame when sample, gene and event name its columns. Mapped alter
    callbacks receive (sink,x,y,w,h); a single callback
    receives (sink,x,y,w,h,active_type_dict). Percentages use the original input
    sample denominator even when empty columns are omitted. Default
    ordering retains input order; optional row/column orders use Heatmap rules.

    Long-form rows contain one event type each. Duplicate sample/gene/type
    records count once, and distinct types at a cell are kept in input order.
    Supply sample_ids or gene_ids to include entities without any event rows.
    """
    from .specialized_support import no_mean_compression, onco_layer, onco_r_orders, onco_table_events
    no_mean_compression(kwargs)
    if sort not in ('input','r'):raise ValueError('sort must be input or r')
    if not isinstance(alter_fun_is_vectorized,(bool,np.bool_)) or not isinstance(alter_fun_with_indices,(bool,np.bool_)):raise TypeError('callback vectorization/indices flags must be boolean')
    if any(value is not None for value in (sample, gene, event, sample_ids, gene_ids)):
        if any(field is None for field in (sample, gene, event)):
            raise ValueError('long-form oncoPrint requires sample, gene and event column names together')
        if get_type is not default_get_type:
            raise TypeError('get_type applies to cell matrices; the event column supplies complete type names')
        events, index, columns = onco_table_events(
            mat, sample=sample, gene=gene, event=event, sample_ids=sample_ids, gene_ids=gene_ids,
        )
    elif isinstance(mat,Mapping):
        typed=unify_mat_list(mat);first=next(iter(typed.values()))
        events=np.empty(first.shape,dtype=object)
        for i in range(first.shape[0]):
            for j in range(first.shape[1]):events[i,j]=tuple(k for k,f in typed.items() if f.iat[i,j])
        index,columns=first.index,first.columns
    else:
        frame=mat.copy() if isinstance(mat,pd.DataFrame) else pd.DataFrame(mat)
        events=np.empty(frame.shape,dtype=object)
        for i in range(frame.shape[0]):
            for j in range(frame.shape[1]):events[i,j]=tuple(dict.fromkeys(get_type(frame.iat[i,j])))
        index,columns=frame.index,frame.columns
    if not len(index) or not len(columns):raise ValueError('oncoPrint requires nonempty axes')
    if pct_side not in ('left','right'):raise ValueError('pct_side must be left or right')
    if not isinstance(pct_digits,(int,np.integer)) or pct_digits<0:raise ValueError('pct_digits must be a nonnegative integer')
    from .graphics import validate_gp
    percent_gp=validate_gp(pct_gp or {'fontsize':10},{'fontsize','col'})
    presence=np.array([[bool(v) for v in row] for row in events],dtype=float)
    if pct_include is None:percentages=presence.mean(axis=1)*100
    else:
        included={pct_include} if isinstance(pct_include,str) else set(pct_include)
        percentages=np.array([sum(bool(included.intersection(cell)) for cell in row)/len(columns)*100 for row in events])

    original_index=index.copy();original_columns=columns.copy()
    ri=np.flatnonzero(presence.any(axis=1)) if remove_empty_rows else np.arange(len(index))
    ci=np.flatnonzero(presence.any(axis=0)) if remove_empty_columns else np.arange(len(columns))
    if not len(ri) or not len(ci):raise ValueError('no alteration rows/columns remain')
    events=events[np.ix_(ri,ci)];presence=presence[np.ix_(ri,ci)]
    index=index[ri];columns=columns[ci]
    from .api import _order
    import copy
    for axis,old,retained in [('row',original_index,index),('column',original_columns,columns)]:
        key=axis+'_order';order=kwargs.get(key)
        if order is None:kwargs.pop(key,None)
        elif len(order)==len(old):
            source=old[_order(order,old)].map(str);keep=set(retained.map(str));kwargs[key]=[v for v in source if v in keep]
        labels=kwargs.get(axis+'_labels')
        if labels is not None and not isinstance(labels,dict) and len(labels)==len(old):kwargs[axis+'_labels']=dict(zip(old.map(str),labels))
        split_key='row_split' if axis=='row' else 'column_split'
        split=kwargs.get(split_key)
        if split is not None and not np.isscalar(split) and not isinstance(split,(pd.Series,pd.DataFrame)) and len(split)==len(old):kwargs[split_key]=pd.Series(split,index=old).reindex(retained)
    for side in ('top','bottom','left','right'):
        key=side+'_annotation';value=kwargs.get(key)
        if value is None:continue
        annotations=list(value) if isinstance(value,(list,tuple)) else [value];bound=[]
        axis=original_index if side in ('left','right') else original_columns
        kept=index if side in ('left','right') else columns
        for source in annotations:
            obj=copy.deepcopy(source)
            if isinstance(obj,OncoPrintBarAnnotation):obj._bind_item_colors(axis)
            if obj.df is not None and getattr(obj,'_positional',False):
                if len(obj.df)!=len(axis):raise ValueError('annotation length must match original oncoPrint axis')
                obj._bind_item_ids(axis);obj._positional=False;obj.df=obj.df.reindex(kept.map(str))
            bound.append(obj)
        kwargs[key]=bound
    if kwargs.get('annotations') is not None:
        extra=copy.deepcopy(list(kwargs['annotations']))
        for obj in extra:
            if isinstance(obj,OncoPrintBarAnnotation):
                obj._bind_item_colors(original_index if obj.side in ('left','right') else original_columns)
        kwargs['annotations']=extra
    types=list(dict.fromkeys(v for row in events for cell in row for v in cell))
    auto=_generate_distinct_colors(len(types)) if any(t not in (col or {}) for t in types) else []
    colors={t:to_hex(col[t] if col is not None and t in col else tuple(c/255 for c in auto[k])) for k,t in enumerate(types)}
    if alter_fun is not None and not isinstance(alter_fun,Mapping) and not callable(alter_fun):raise TypeError('alter_fun must be a callback or type-to-callback mapping')
    for key in ('z_score','row_cluster','col_cluster'):
        if kwargs.get(key,False):raise ValueError(f'oncoPrint requires {key}=False; use explicit row_order/column_order')
        kwargs[key]=False
    kwargs.setdefault('cmap',['#cccccc','#cccccc']);kwargs.setdefault('vmin',0);kwargs.setdefault('vmax',1)
    # Draw callbacks index the original type matrix by the displayed identifiers.
    event_frame=pd.DataFrame(events,index=index.map(str),columns=columns.map(str))
    from .barplot import StackedBarAnnotation
    col_counts=pd.DataFrame({t:[sum(t in events[i,j] for i in range(events.shape[0])) for j in range(events.shape[1])] for t in types},index=columns)
    row_counts=pd.DataFrame({t:[sum(t in events[i,j] for j in range(events.shape[1])) for i in range(events.shape[0])] for t in types},index=index)
    if types:
        top_bar=StackedBarAnnotation(col_counts,colors=colors,side='top',label='Alterations',show_legend=True,border=False,axis_param={'at':_onco_count_ticks(col_counts.sum(axis=1).max())})
        right_bar=StackedBarAnnotation(row_counts,colors=colors,side='right',label='Alterations',border=False,axis_param={'side':'top','labels_rot':0,'at':_onco_count_ticks(row_counts.sum(axis=1).max())})
        for bar in (top_bar,right_bar):
            bar._default_height_mm=20
            bar._show_annotation_name=False
        top_bar._onco_default_count_axis='column'
        right_bar._onco_default_count_axis='row'
        kwargs.setdefault('top_annotation',top_bar)
        kwargs.setdefault('right_annotation',right_bar)
    kwargs.setdefault('show_heatmap_legend',False)
    if 'show_column_names' not in kwargs and 'show_colnames' not in kwargs:kwargs['show_colnames']=False
    percent_series=pd.Series(percentages[ri],index=index.map(str),name='Percent')
    if show_pct:
        from .annotations_extra import TextAnnotation
        from .graphics import gp_value
        from .style import Appearance,text_width
        def percent_label(v):
            text=f'{v:.{pct_digits}f}'
            if pct_digits:text=text.rstrip('0').rstrip('.')
            return text+'%'
        labels=percent_series.map(percent_label)
        pct_annotation=TextAnnotation(labels,side=pct_side,gp=percent_gp)
        font=Appearance(96).pt(float(gp_value(percent_gp,'fontsize',0,10)))
        pct_annotation._default_height_mm=max((text_width(v,font)/96*25.4 for v in labels),default=5)+2
        pct_annotation._show_annotation_name=False
        annotations=list(kwargs.pop('annotations',[]) or [])
        annotations.append(pct_annotation);kwargs['annotations']=annotations
    if sort=='r':
        from .api import _order
        explicit=kwargs.get('row_order')
        rows,cols=onco_r_orders(events,None if explicit is None else _order(explicit,index))
        kwargs.setdefault('row_order',rows);kwargs.setdefault('column_order',cols)
    holder={}
    def cell(j,i,x,y,w,h,f):
        p=getattr(f,'plotter',None) or holder['plot']
        ev=p.alterations.loc[str(p.row_names[i]),str(p.col_names[j])]
        if callable(alter_fun):
            alter_fun(f,x,y,w,h,{t:t in ev for t in types},*((j,i) if alter_fun_with_indices else ()))
            return
        if alter_fun and 'background' in alter_fun:alter_fun['background'](f,x,y,w,h,*((j,i) if alter_fun_with_indices else ()))
        draw_types=list(dict.fromkeys([t for t in (alter_fun or {}) if t in ev]+list(ev)))
        for t in draw_types:
            k=ev.index(t)
            hh=h*.8/max(1,len(ev));yy=y-h*.4+k*hh
            if alter_fun and t in alter_fun:alter_fun[t](f,x,y,w,h,*((j,i) if alter_fun_with_indices else ()))
            else:f.write(f'<rect x="{x-w*.4}" y="{yy}" width="{w*.8}" height="{hh}" fill="{colors[t]}"/>')
    if alter_fun_is_vectorized:
        previous=kwargs.pop('layer_fun',None)
        def layer(jj,ii,f,l):
            onco_layer(f.plotter,f,l,alter_fun,True,alter_fun_with_indices)
            if previous is not None:previous(jj,ii,f,l)
        kwargs['layer_fun']=layer
    else:kwargs['cell_fun']=cell
    ht=Heatmap(pd.DataFrame(presence,index=index,columns=columns),name=name,**kwargs)
    if sort=='r':
        # Preserve this wrapper's documented, eagerly sorted dataframe view.
        # Classic Heatmap keeps its own canonical source unpermuted instead.
        ht.df=ht.df.iloc[ht._input_row_order,ht._input_col_order]
        ht.raw_matrix=ht.df;ht._input_applied_to_frame=True
    holder['plot']=ht
    if show_pct and ht.show_rownames and pct_side==ht.row_names_side:raise ValueError('percentage values and row names must use different sides')
    ht._specialized_kind='oncoPrint'
    ht._row_names_before_annotation=True
    ht._default_row_fontsize_pt=10
    ht.alterations=event_frame
    ht.alteration_percentages=percent_series
    ht.alteration_counts=Counter(t for row in events for cell in row for t in cell)
    ht.alteration_colors=colors
    return ht


def UpSet(m,comb_order=None,set_order=None,comb_col='#000000',set_on_rows=True,*,pt_size=None,lwd=None,bg_col=None,bg_pt_col='#cccccc',queries=None,comb_select=None,set_select=None,**kwargs):
    """Identity-bound membership dots/bars with opt-in physical style/queries."""
    if kwargs.get('mask') is not None:
        raise ValueError('mask applies to matrix heatmaps; UpSet uses membership marks')
    from .specialized_support import no_mean_compression,color_by_ids
    from .object_ops import select_indices
    no_mean_compression(kwargs)
    if not isinstance(m,CombinationMatrix):m=make_comb_mat(m)
    if set_select is not None:m=m.subset_sets(set_select)
    if comb_select is not None:m=m[select_indices(comb_select,comb_name(m))]
    if not len(m._codes):raise ValueError('UpSet requires at least one combination')
    if m.set_on_rows!=bool(set_on_rows):m=m.T
    combos=np.asarray(order_comb_mat(m) if comb_order is None else comb_order,dtype=int)
    sets=np.asarray(np.argsort(-set_size(m).to_numpy(),kind='stable') if set_order is None else set_order,dtype=int)
    if sorted(combos.tolist())!=list(range(len(comb_name(m)))):raise ValueError('comb_order must be a complete zero-based permutation')
    if sorted(sets.tolist())!=list(range(len(m.set_names))):raise ValueError('set_order must be a complete zero-based permutation')
    for value,name in [(pt_size,'pt_size'),(lwd,'lwd')]:
        if value is not None and (not np.isscalar(value) or not np.isfinite(value) or value<=0):raise ValueError(name+' must be positive finite')
    colors=color_by_ids(comb_col,comb_name(m));resolved=[]
    for query in queries or []:
        if not isinstance(query,Mapping) or set(query)-{'sets','combinations','exact','color','label'}:raise ValueError('query must use sets/combinations/exact/color/label')
        if ('sets' in query)==('combinations' in query):raise ValueError('query requires sets or combinations')
        if 'combinations' in query:
            ids=select_indices(query['combinations'],comb_name(m));selected=[comb_name(m)[i] for i in ids]
        else:
            required={query['sets']} if isinstance(query['sets'],str) else set(query['sets'])
            if not required or required-set(m.set_names):raise ValueError('query sets must identify existing sets')
            selected=[]
            for k,code in enumerate(comb_name(m)):
                active={name for name,bit in zip(m.set_names,m._bits[:,k]) if bit}
                if active==required if query.get('exact',False) else required<=active:selected.append(code)
        color=to_hex(query.get('color','red'))
        colors.update({k:color for k in selected});resolved.append({'label':query.get('label','Query'),'combinations':tuple(selected),'color':color})
    values=m._bits[np.ix_(sets,combos)]
    names=[m.set_names[i] for i in sets];codes=[comb_name(m)[j] for j in combos]
    data=pd.DataFrame(values,index=names,columns=codes) if set_on_rows else pd.DataFrame(values.T,index=codes,columns=names)
    from .upset_annotations import upset_top_annotation,upset_right_annotation
    if 'top_annotation' not in kwargs:kwargs['top_annotation']=upset_top_annotation(m,gp={'fill':[colors[k] for k in comb_name(m)]} if set_on_rows else {'fill':'#777777'})
    if kwargs.get('left_annotation') is not None and 'right_annotation' not in kwargs:
        kwargs['right_annotation']=None
        kwargs.setdefault('row_names_side','right')
    if 'right_annotation' not in kwargs:kwargs['right_annotation']=upset_right_annotation(m,gp={'fill':'#777777'} if set_on_rows else {'fill':[colors[k] for k in comb_name(m)]})
    extra=list(kwargs.pop('annotations',[]) or [])
    kwargs.update(row_cluster=False,col_cluster=False,z_score=False,vmin=0,vmax=1,cmap=['#f2f2f2','#f2f2f2'])
    kwargs.setdefault('show_heatmap_legend',False);kwargs.setdefault('row_names_side','left')
    inactive=to_hex(bg_pt_col)
    backgrounds=None if bg_col is None else color_by_ids(bg_col,m.set_names)
    def layer(jj,ii,f,l):
        from .appearance import _coord
        p=f.plotter;current=p._matrix_sorted;cw,ch=l['cell_w'],l['cell_h']
        radius=max(.8,min(cw,ch)*.18) if pt_size is None else p._appearance.mm(pt_size)/2
        stroke=radius*.7 if lwd is None else p._appearance.pt(lwd)
        if pt_size is not None and radius>min(cw,ch)/2:raise ValueError('UpSet points exceed cell dimensions; increase body size or reduce pt_size')
        xx=np.array([l['heatmap_x']+_coord(k,cw,p.col_breaks,slice_gaps(p,'column'))+cw/2 for k in range(current.shape[1])])
        yy=np.array([l['heatmap_y']+_coord(k,ch,p.row_breaks,slice_gaps(p,'row'))+ch/2 for k in range(current.shape[0])])
        combo_ids=p.col_names if set_on_rows else p.row_names
        set_ids=p.row_names if set_on_rows else p.col_names
        for k in range(current.shape[1] if set_on_rows else current.shape[0]):
            active=np.flatnonzero(current[:,k] if set_on_rows else current[k,:]);color=p.upset_colors[str(combo_ids[k])]
            if len(active)>1:
                if set_on_rows:f.write(f'<line x1="{xx[k]}" x2="{xx[k]}" y1="{yy[active[0]]}" y2="{yy[active[-1]]}" stroke="{color}" stroke-width="{stroke}"/>')
                else:f.write(f'<line y1="{yy[k]}" y2="{yy[k]}" x1="{xx[active[0]]}" x2="{xx[active[-1]]}" stroke="{color}" stroke-width="{stroke}"/>')
        # Backgrounds must precede connectors/dots, so emit them in a separate
        # layer below; the main loop here emits only point primitives.
        for j in range(current.shape[1]):
            for i in range(current.shape[0]):
                fill=p.upset_colors[str(combo_ids[j if set_on_rows else i])] if current[i,j] else inactive
                f.write(f'<circle cx="{xx[j]}" cy="{yy[i]}" r="{radius}" fill="{fill}"/>')
    previous=kwargs.pop('layer_fun',None)
    def decorated_layer(jj,ii,f,l):
        if backgrounds is not None:
            from .appearance import _coord
            p=f.plotter
            for i in range(p._matrix_sorted.shape[0]):
                for j in range(p._matrix_sorted.shape[1]):
                    key=str(p.row_names[i] if set_on_rows else p.col_names[j]);color=p._upset_backgrounds[key]
                    x=l['heatmap_x']+_coord(j,l['cell_w'],p.col_breaks,slice_gaps(p,'column'));y=l['heatmap_y']+_coord(i,l['cell_h'],p.row_breaks,slice_gaps(p,'row'))
                    f.write(f'<rect x="{x}" y="{y}" width="{l["cell_w"]}" height="{l["cell_h"]}" fill="{color}"/>')
        layer(jj,ii,f,l)
        if previous is not None:previous(jj,ii,f,l)
    kwargs['layer_fun']=decorated_layer
    ht=Heatmap(data,name=kwargs.pop('name','Combination'),annotations=extra,**kwargs)
    ht._specialized_kind='UpSet';ht._upset_set_on_rows=bool(set_on_rows);ht.upset_colors=colors;ht.upset_queries=resolved
    import copy
    ht._upset_backgrounds=backgrounds;ht.combination_matrix=copy.deepcopy(m)
    ht._upset_size_by_id=dict(zip(comb_name(m),comb_size(m)))
    from .sets import _count_array
    ht.combination_sizes=_count_array([ht._upset_size_by_id[k] for k in (ht.df.columns if set_on_rows else ht.df.index)],True)
    return ht


def upset_source_matrix(plot):
    """Independent source-provenance copy; displayed membership is plot.df."""
    import copy
    if getattr(plot,'_specialized_kind',None)!='UpSet':raise TypeError('expected an UpSet heatmap')
    return copy.deepcopy(plot.combination_matrix)


def _distributions(data):
    if isinstance(data,Mapping):items=list(data.items())
    elif isinstance(data,pd.DataFrame):items=[(c,data[c].to_numpy()) for c in data]
    else:
        arr=np.asarray(data)
        if arr.ndim==1:arr=arr[:,None]
        items=[(str(i),arr[:,i]) for i in range(arr.shape[1])]
    out={}
    for name,value in items:
        v=np.asarray(value,dtype=float).ravel();v=v[np.isfinite(v)]
        if not len(v):raise ValueError(f'distribution {name!r} has no finite values')
        out[name]=v
    if not out:raise ValueError('no distributions supplied')
    return out


from .distribution_heatmaps import frequencyHeatmap,densityHeatmap


def bar3D(sink,x,y,width,height,depth=4,fill='steelblue',*,theta=None,col=None):
    """Draw broadcast signed prisms in canvas pixels; optional angle in degrees."""
    from matplotlib.colors import to_rgb
    from .graphics import _vector
    geometry=[np.asarray(v,dtype=float) for v in (x,y,width,height,depth)]
    if theta is not None:
        angles=np.asarray(theta,dtype=float)
        if not np.isfinite(angles).all() or np.any((angles<0)|(angles>90)):raise ValueError('theta must be in 0..90 degrees')
        geometry.append(angles)
    arrays=np.broadcast_arrays(*geometry)
    if not arrays[0].size or any(not np.isfinite(v).all() for v in arrays):raise ValueError('bar3D requires finite nonempty geometry')
    if np.any(arrays[2]<0) or np.any(arrays[4]<0):raise ValueError('bar width/depth must be nonnegative')
    fills=list(fill) if _vector(fill,'fill') else [fill]
    if len(fills) not in (1,arrays[0].size):raise ValueError('fill must be scalar or match broadcast geometry')
    stroke='none' if col is None else to_hex(col)
    for i,(xx,yy,ww,hh,dd,*angle) in enumerate(zip(*(a.ravel() for a in arrays))):
        rgb=np.asarray(to_rgb(fills[i%len(fills)]))
        def color(factor):return '#%02x%02x%02x'%tuple(np.clip(np.rint(rgb*factor*255),0,255).astype(int))
        top=yy-hh;dx=dd if theta is None else dd*np.cos(np.deg2rad(angle[0]));dy=dd*.6 if theta is None else dd*np.sin(np.deg2rad(angle[0]))
        sink.write(f'<rect x="{xx}" y="{min(yy,top)}" width="{ww}" height="{abs(hh)}" fill="{color(1)}" stroke="{stroke}"/>')
        points=f'{xx+ww},{yy} {xx+ww+dx},{yy-dy} {xx+ww+dx},{top-dy} {xx+ww},{top}'
        sink.write(f'<polygon points="{points}" fill="{color(.7)}" stroke="{stroke}"/>')
        points=f'{xx},{top} {xx+dx},{top-dy} {xx+ww+dx},{top-dy} {xx+ww},{top}'
        sink.write(f'<polygon points="{points}" fill="{color(1.2)}" stroke="{stroke}"/>')


def Heatmap3D(matrix,depth=.15,bar_width=.6,bar_height=.7,*,bar_rel_width=None,bar_rel_height=None,bar_angle=None,bar_max_length=None,max_prisms=100000,base_color=None,**kwargs):
    """Own projected prisms, with optional physical length and angle controls."""
    if kwargs.get('mask') is not None:
        raise ValueError('mask applies to planar heatmap cells; Heatmap3D uses projected prisms')
    if bar_rel_width is not None:bar_width=bar_rel_width
    if bar_rel_height is not None:bar_height=bar_rel_height
    if not np.isfinite([depth,bar_width,bar_height]).all() or not 0<=depth<=.4 or not 0<bar_width<=1 or not 0<bar_height<=1:raise ValueError('depth must be 0..0.4 and bar dimensions 0..1')
    if bar_angle is not None and (not np.isfinite(bar_angle) or not 0<=bar_angle<=90):raise ValueError('bar_angle must be in 0..90 degrees')
    if bar_max_length is not None and (not np.isfinite(bar_max_length) or bar_max_length<=0):raise ValueError('bar_max_length must be positive finite mm')
    base_color=None if base_color is None else to_hex(base_color)
    data=np.asarray(matrix,dtype=float)
    if data.ndim!=2 or not data.size or not np.isfinite(data).all() or np.any(data<0):raise ValueError('Heatmap3D requires a finite nonnegative matrix')
    if not isinstance(max_prisms,(int,np.integer)) or max_prisms<1 or data.size>max_prisms:raise ValueError('projected prism count exceeds max_prisms budget')
    if kwargs.get('z_score',False):raise ValueError('Heatmap3D requires z_score=False')
    kwargs.setdefault('z_score',False)
    kwargs.setdefault('row_names_side','left')
    if not {'show_row_dend','row_dendro'}&set(kwargs):kwargs['row_dendro']=False
    if not {'show_column_dend','col_dendro'}&set(kwargs):kwargs['col_dendro']=False
    def layer(jj,ii,f,l):
        p=f.plotter;vals=p._matrix_sorted
        if not np.isfinite(vals).all() or np.any(vals<0):raise ValueError('Heatmap3D requires finite nonnegative prepared values; check value limits')
        maximum=float(np.max(np.abs(vals))) or 1
        lut=p._generate_lut().reshape(-1,3)[:,::-1];lo,hi=float(p.vmin),float(p.vmax)
        from .appearance import _coord
        cw,ch=l['cell_w'],l['cell_h'];d=min(cw,ch)*depth
        dx=d if bar_angle is None else d*np.cos(np.deg2rad(bar_angle))
        if bar_angle==90:dx=0.
        if dx>cw*(1-bar_width)/2 and dx>0:d*=cw*(1-bar_width)/2/dx
        dy=d*.6 if bar_angle is None else d*np.sin(np.deg2rad(bar_angle))
        desired=ch*bar_height if bar_max_length is None else p._appearance.mm(bar_max_length)
        if bar_max_length is not None and desired>ch-dy:raise ValueError('physical bar_max_length exceeds available cell height')
        height=min(desired,ch-dy);baseline=min(ch,max(ch*.85,height+dy))
        if base_color is not None:
            f.write(f'<rect x="{l["heatmap_x"]}" y="{l["heatmap_y"]}" width="{l["heatmap_w"]}" height="{l["heatmap_h"]}" fill="{base_color}"/>')
        for i in range(vals.shape[0]):
            for j in range(vals.shape[1]):
                value=float(vals[i,j]);index=int(np.clip((value-lo)/(hi-lo if hi>lo else 1)*254+1,0,255));fill='#%02x%02x%02x'%tuple(lut[index])
                x=l['heatmap_x']+_coord(j,cw,p.col_breaks,slice_gaps(p,'column'))+cw*(1-bar_width)/2
                y=l['heatmap_y']+_coord(i,ch,p.row_breaks,slice_gaps(p,'row'))+baseline
                bar3D(f,x,y,cw*bar_width,value/maximum*height,d,fill,theta=bar_angle)
    previous=kwargs.pop('layer_fun',None)
    if previous is None:kwargs['layer_fun']=layer
    else:
        def combined(j,i,f,l):layer(j,i,f,l);previous(j,i,f,l)
        kwargs['layer_fun']=combined
    return Heatmap(matrix,**kwargs)


__all__=['oncoPrint','UpSet','densityHeatmap','frequencyHeatmap','default_get_type','unify_mat_list','Heatmap3D','bar3D','alter_graphic','test_alter_fun','anno_oncoprint_barplot','OncoPrintBarAnnotation','upset_source_matrix']
