"""Genomic interval combinations by endpoint sweep, without per-base expansion.

Coordinates default to zero-based half-open. Strand lanes, closed conversion,
chromosome order and assembly labels are explicit opt-ins; no assembly lookup.
"""
from collections import defaultdict
from collections.abc import Mapping
import numpy as np
import pandas as pd


def _frame(rows):
    return pd.DataFrame(rows,columns=['chrom','start','end']).astype({'chrom':str,'start':'int64','end':'int64'})


def _validate(frame,**options):
    from .genomic import convert_intervals
    result=convert_intervals(frame,**options)
    columns=['chrom','start','end']+(['strand'] if options.get('strand_policy')=='separate' else [])
    return result.loc[result.end>result.start,columns].reset_index(drop=True)


def reduce_intervals(frame):
    """Union overlapping or adjacent intervals within each chromosome/strand lane."""
    lanes=['chrom']+(['strand'] if 'strand' in frame else [])
    rows=[]
    order=frame.attrs.get('chrom_order')
    for keys,part in frame.groupby(lanes,sort=False):
        if not isinstance(keys,tuple):keys=(keys,)
        start=end=None
        for lo,hi in part.sort_values(['start','end'])[['start','end']].itertuples(index=False,name=None):
            if start is None:start,end=int(lo),int(hi)
            elif lo<=end:end=max(end,int(hi))
            else:rows.append((keys[0],start,end,*keys[1:]));start,end=int(lo),int(hi)
        if start is not None:rows.append((keys[0],start,end,*keys[1:]))
    ranks={name:i for i,name in enumerate(order)} if order else None
    rows.sort(key=lambda r:((ranks[r[0]] if ranks else r[0]),*r[3:],r[1],r[2]))
    result=pd.DataFrame(rows,columns=['chrom','start','end']+lanes[1:]).astype({'chrom':str,'start':'int64','end':'int64'})
    result.attrs=frame.attrs.copy()
    return result


def _sweep(frames,universe,max_segments,max_membership_bytes):
    count=len(frames);events=defaultdict(lambda:defaultdict(list))
    metadata=frames[0].attrs.copy()
    stranded=metadata.get('strand_policy')=='separate'
    for k,frame in enumerate(frames+([universe] if universe is not None else [])):
        for row in reduce_intervals(frame).itertuples(index=False,name=None):
            chrom,start,end=row[:3];lane=(chrom,row[3] if stranded else None)
            events[lane][int(start)].append((k,1));events[lane][int(end)].append((k,-1))
    rows=[];masks=[]
    order=metadata.get('chrom_order');ranks={name:i for i,name in enumerate(order)} if order else None
    for (chrom,strand),points in sorted(events.items(),key=lambda item:((ranks[item[0][0]] if ranks else item[0][0]),item[0][1] or '')):
        active=np.zeros(count+int(universe is not None),dtype=np.int64);previous=None
        for position,deltas in sorted(points.items()):
            if previous is not None and position>previous:
                inside=active[-1]>0 if universe is not None else active.any()
                if inside:
                    mask=(active[:count]>0).astype(np.int8).tobytes()
                    suffix=(strand,) if stranded else ()
                    if rows and rows[-1][0]==chrom and rows[-1][3:]==suffix and rows[-1][2]==previous and masks[-1]==mask:
                        rows[-1]=(chrom,rows[-1][1],position,*suffix)
                    else:
                        if len(rows)>=max_segments or (len(rows)+1)*count*3>max_membership_bytes:
                            raise ValueError('interval membership exceeds segment/memory budget; reduce intervals or raise the explicit budget')
                        rows.append((chrom,previous,position,*suffix));masks.append(mask)
            for k,delta in deltas:active[k]+=delta
            previous=position
    intervals=pd.DataFrame(rows,columns=['chrom','start','end']+(['strand'] if stranded else [])).astype({'chrom':str,'start':'int64','end':'int64'})
    intervals.attrs=metadata
    return intervals,np.frombuffer(b''.join(masks),dtype=np.int8).reshape(len(rows),count)


def make_interval_comb_mat(data,mode='distinct',*,top_n_sets=None,min_set_size=0,
                           universal_set=None,complement_size=None,set_on_rows=True,
                           value_fun=None,max_segments=1_000_000,max_membership_bytes=268_435_456,
                           coordinates='zero_based_half_open',strand_policy='ignore',
                           chrom_order=None,assembly=None):
    """Build combinations measured by nonredundant base-pair coverage.

    Inputs map set names to chrom/start/end DataFrames. Optional universal_set
    both clips the inputs and defines known complement ranges. value_fun receives
    the reduced selected ranges, defaulting to their total length. Extraction
    returns canonical half-open ranges. coordinates='one_based_closed' converts
    inputs explicitly; strand_policy='separate' gives +, -, * distinct lanes.
    No-chromosome start/end frames use the explicit __ranges__ lane. Assembly
    labels are checked, never looked up or lifted. Repeated/overlapping
    input ranges count once; touching endpoints have no positive-width overlap.
    """
    if not isinstance(data,Mapping) or not data:raise ValueError('interval data must map set names to range DataFrames')
    if not isinstance(max_segments,(int,np.integer)) or max_segments<1 or not isinstance(max_membership_bytes,(int,np.integer)) or max_membership_bytes<1:
        raise ValueError('interval budgets must be positive integers')
    if value_fun is not None and not callable(value_fun):raise ValueError('value_fun must be callable')
    from .genomic import _assembly, _chrom_order
    inputs=list(data.values())+([universal_set] if universal_set is not None else [])
    assembly=_assembly(inputs,assembly)
    frames=[_validate(frame,coordinates=coordinates,strand_policy=strand_policy,assembly=assembly) for frame in inputs]
    if len({frame.attrs['range_kind'] for frame in frames})>1:
        raise ValueError('Cannot mix unnamed ranges and named genomic intervals')
    declared=[frame.attrs.get('chrom_order') for frame in frames if frame.attrs.get('chrom_order') is not None]
    if chrom_order is None and declared:
        if any(order!=declared[0] for order in declared):raise ValueError('chrom_order metadata disagree')
        chrom_order=declared[0]
    order=_chrom_order([chrom for frame in frames for chrom in frame.chrom],chrom_order)
    for frame in frames:frame.attrs['chrom_order']=order
    universe=frames.pop() if universal_set is not None else None
    intervals,bits=_sweep(frames,universe,max_segments,max_membership_bytes)
    membership=pd.DataFrame(bits,columns=list(data))
    def measure(ids):
        selected=reduce_intervals(intervals.loc[ids])
        return value_fun(selected) if value_fun is not None else int(sum(selected['end']-selected['start']))
    from .sets import make_comb_mat
    result=make_comb_mat(membership,mode=mode,top_n_sets=top_n_sets,min_set_size=min_set_size,
                         universal_set=list(intervals.index) if universe is not None else None,
                         complement_size=complement_size,set_on_rows=set_on_rows,value_fun=measure)
    result._interval_data=intervals.copy(deep=True)
    return result


__all__=['make_interval_comb_mat']
