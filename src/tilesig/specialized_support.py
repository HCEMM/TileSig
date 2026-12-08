"""Identity and explicit geometry helpers for native specialized scenes."""
from collections import Counter
import copy
import numpy as np
from .slice_geometry import slice_gaps
import pandas as pd
from matplotlib.colors import to_hex


def no_mean_compression(options):
    config=options.get('config')
    for axis in ('row','col'):
        value=options.get(axis+'_compression',getattr(config,axis+'_compression',1))
        if value is not None and value!=1:raise ValueError('mean compression is unsupported for categorical event/membership displays')


def _event_ids(values, supplied, parameter):
    def names(ids):
        if isinstance(ids, (str, bytes)):
            raise TypeError(f'{parameter} must be a sequence of identifiers')
        index = pd.Index(ids, tupleize_cols=False)
        labels = index.map(str)
        if index.isna().any() or any(not label.strip() for label in labels):
            raise ValueError(f'{parameter} must contain nonmissing, nonblank identifiers')
        if not labels.is_unique:
            raise ValueError(f'{parameter} identifiers must be unique after string conversion')
        return labels

    codes, observed = pd.factorize(values)
    if (codes < 0).any():
        raise ValueError(f'event records must have a nonmissing ID for {parameter}')
    observed = names(observed)
    if supplied is None:
        return observed, codes
    axis = names(supplied)
    lookup = axis.get_indexer(observed)
    if (lookup < 0).any():
        raise ValueError(f'{parameter} must include all identifiers present in the event table')
    return axis, lookup[codes]


def onco_table_events(data, *, sample, gene, event, sample_ids, gene_ids):
    """Build one native event tuple per cell from a table of present events."""
    if not isinstance(data, pd.DataFrame):
        raise TypeError('long-form oncoPrint input must be a pandas DataFrame')
    fields = {sample, gene, event}
    if not data.columns.is_unique or len(fields) != 3:
        raise ValueError('long-form oncoPrint requires unique table columns and distinct sample, gene and event fields')
    if not fields <= set(data.columns):
        raise ValueError('sample, gene and event must name columns in the event table')
    rows, row_codes = _event_ids(data[gene], gene_ids, 'gene_ids')
    columns, column_codes = _event_ids(data[sample], sample_ids, 'sample_ids')
    types_by_cell = {}
    for row, column, kind in zip(row_codes, column_codes, data[event]):
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError('event types must be nonempty strings, with one type per record')
        types_by_cell.setdefault((row, column), {})[kind.strip()] = None
    events = np.empty((len(rows), len(columns)), dtype=object)
    events.fill(())
    for cell, types in types_by_cell.items():
        events[cell] = tuple(types)
    return events, rows, columns


def onco_r_orders(events,row_order=None):
    from .api import _order
    counts=np.asarray([[len(cell) for cell in row] for row in events])
    affected=(counts>0).sum(axis=1);totals=counts.sum(axis=1)
    rows=np.asarray(sorted(range(len(counts)),key=lambda i:(-totals[i],-affected[i])),int) if row_order is None else np.asarray(row_order)
    c=counts[rows];rank=np.arange(1,len(c)+1)[:,None]
    # Remove the common 2**n factor to avoid overflow for large gene panels.
    scores=np.sum(np.where(c>0,np.exp2(-rank/np.maximum(c,1)),0),axis=0)
    return rows,np.argsort(-scores,kind='stable')


def onco_layer(plotter,sink,layout,fun,vectorized,with_indices):
    from .appearance import _coord
    p=plotter;nr,nc=p._matrix_sorted.shape;ii,jj=np.indices((nr,nc));i=ii.ravel();j=jj.ravel()
    frame=p.alterations.reindex(index=p.row_names,columns=p.col_names)
    if frame.isna().any().any():raise ValueError('oncoPrint event IDs do not match the displayed source axis')
    cells=frame.to_numpy().ravel();types=list(p.alteration_colors)
    x=layout['heatmap_x']+np.array([_coord(k,layout['cell_w'],p.col_breaks,slice_gaps(p,'column')) for k in j])+layout['cell_w']/2
    y=layout['heatmap_y']+np.array([_coord(k,layout['cell_h'],p.row_breaks,slice_gaps(p,'row')) for k in i])+layout['cell_h']/2
    w=np.full(len(j),layout['cell_w']);h=np.full(len(i),layout['cell_h'])
    active={t:np.asarray([t in cell for cell in cells],bool) for t in types}
    def call(callback,mask,args=()):
        callback(sink,x[mask],y[mask],w[mask],h[mask],*args,*((j[mask],i[mask]) if with_indices else ()))
    if callable(fun):call(fun,np.ones(len(i),bool),(active,))
    else:
        if fun and 'background' in fun:call(fun['background'],np.ones(len(i),bool))
        from .specialized import alter_graphic
        for t in dict.fromkeys([t for t in (fun or {}) if t in types]+types):
            mask=active[t]
            if not mask.any():continue
            if fun and t in fun:call(fun[t],mask)
            else:
                # Retain the original per-cell stacked default geometry.
                for k in np.flatnonzero(mask):
                    cell=cells[k];position=cell.index(t);hh=h[k]*.8/max(1,len(cell));yy=y[k]-h[k]*.4+position*hh
                    sink.write(f'<rect x="{x[k]-w[k]*.4}" y="{yy}" width="{w[k]*.8}" height="{hh}" fill="{p.alteration_colors[t]}"/>')


def transform_metadata(out,*,row_map=None,column_map=None,subset=False):
    """Maintain specialized source metadata across the copying object API."""
    from .algorithm_binding import transform_bindings
    transform_bindings(out,row_map=row_map,column_map=column_map,subset=subset)
    if getattr(out,'_dot_heatmap',False):
        for attribute in ('size_values', '_dot_category_ids'):
            frame = getattr(out, attribute)
            if frame is None:
                continue
            if subset:
                frame = frame.reindex(index=out.df.index.map(str), columns=out.df.columns.map(str)).copy()
            else:
                frame = frame.rename(index=row_map, columns=column_map)
            setattr(out, attribute, frame)
    if not subset:
        for h in getattr(out,'all_annotations',[]):
            if getattr(h,'item_colors',None) is not None:h.item_colors=h.item_colors.rename(index=row_map if h.side in ('left','right') else column_map)
    kind=getattr(out,'_specialized_kind',None)
    if kind=='oncoPrint':
        source_rows=set(out.alterations.index);source_columns=set(out.alterations.columns)
        if subset:
            out.alterations=out.alterations.reindex(index=out.df.index.map(str),columns=out.df.columns.map(str)).copy()
            out.alteration_percentages=out.alteration_percentages.reindex(out.df.index.map(str)).copy()
        else:
            out.alterations=out.alterations.rename(index=row_map,columns=column_map)
            out.alteration_percentages=out.alteration_percentages.rename(index=row_map)
        out.alteration_counts=Counter(t for row in out.alterations.to_numpy() for cell in row for t in cell)
        for track in out.all_annotations:
            bound=getattr(track,'_item_colors_by_id',None)
            if bound is not None:
                row=track.side in ('left','right')
                active=set(out.alterations.index if row else out.alterations.columns) if subset else source_rows if row else source_columns
                mapping=(row_map if row else column_map) or {}
                track._item_colors_by_id={mapping.get(key,key):value for key,value in bound.items() if key in active}
            axis=getattr(track,'_onco_default_count_axis',None)
            if subset and axis is not None:
                values={t:out.alterations.map(lambda cell:t in cell).sum(axis=1 if axis=='row' else 0)
                    for t in track.df.columns}
                track.df=pd.DataFrame(values,index=track.df.index)
    elif kind=='UpSet':
        mapping=column_map if out._upset_set_on_rows else row_map
        if mapping is not None:
            out.upset_colors={mapping.get(k,k):v for k,v in out.upset_colors.items()}
            out._upset_size_by_id={mapping.get(k,k):v for k,v in out._upset_size_by_id.items()}
            for query in out.upset_queries:query['combinations']=tuple(mapping.get(k,k) for k in query['combinations'])
        set_map=row_map if out._upset_set_on_rows else column_map
        if set_map is not None and out._upset_backgrounds is not None:out._upset_backgrounds={set_map.get(k,k):v for k,v in out._upset_backgrounds.items()}
        ids=out.df.columns.map(str) if out._upset_set_on_rows else out.df.index.map(str)
        from .sets import _count_array
        out.combination_sizes=_count_array([out._upset_size_by_id[k] for k in ids],True)
    elif kind=='distribution':
        mapping=column_map or {}
        columns=set(out.df.columns.map(str))
        for field in ('distribution_quantiles','distribution_means'):
            values=getattr(out,field,None)
            if values is not None:
                setattr(out,field,{mapping.get(k,k):v for k,v in values.items() if not subset or k in columns})
        if hasattr(out,'distribution_value_by_id') and row_map is not None:
            out.distribution_value_by_id={row_map.get(k,k):v for k,v in out.distribution_value_by_id.items()}


def color_by_ids(value,ids):
    ids=list(map(str,ids))
    if isinstance(value,(dict,pd.Series)):
        if set(map(str,value.keys()))!=set(ids):raise ValueError('colors must cover every source combination ID')
        return {str(k):to_hex(v) for k,v in value.items()}
    from .graphics import _vector
    values=list(value) if _vector(value,'col') else [value]
    if not values:raise ValueError('colors must not be empty')
    return {k:to_hex(values[i%len(values)]) for i,k in enumerate(ids)}
