"""Explicit genomic coordinate conversion shared by coverage and signal helpers."""
from decimal import Decimal, InvalidOperation
import numpy as np
import pandas as pd

COORDINATES=('zero_based_half_open','one_based_closed')


def _assembly(frames,assembly=None):
    labels=[f.attrs.get('assembly') for f in frames if isinstance(f,pd.DataFrame)]
    labels=[x for x in labels+[assembly] if x is not None]
    if any(not isinstance(x,str) or not x.strip() for x in labels):
        raise ValueError('assembly must be an explicit nonempty string label')
    if len(set(labels))>1:raise ValueError('assembly labels disagree; conversion is not liftover')
    return labels[0] if labels else None


def _chrom_order(observed,order):
    observed=list(dict.fromkeys(observed))
    if order is None:return None
    if isinstance(order,str):raise ValueError('chrom_order must list unique chromosome names')
    order=list(order)
    if len(set(order))!=len(order) or set(observed)-set(order):
        raise ValueError('chrom_order must contain all observed chromosomes exactly once')
    return order


def convert_intervals(frame,*,coordinates='zero_based_half_open',
                      output_coordinates='zero_based_half_open',strand_policy='ignore',
                      chrom_order=None,assembly=None):
    """Copy and validate ranges, retaining row order and extra value columns.

    No chromosome input uses the explicit synthetic lane ``__ranges__`` (IRanges
    equivalent). In separate mode missing strand is ``*``; +, -, * are distinct
    lanes, with no wildcard overlap. Assembly is a checked label, never inferred
    or lifted. Returned attrs declare coordinates, assembly, strand and order.
    Metadata describing a conflicting input coordinate system is rejected.
    """
    if coordinates not in COORDINATES or output_coordinates not in COORDINATES:
        raise ValueError('coordinates must be zero_based_half_open or one_based_closed')
    if strand_policy not in ('ignore','separate'):raise ValueError('strand_policy must be ignore or separate')
    result=pd.DataFrame(frame).copy(deep=True)
    if not result.columns.is_unique or not {'start','end'}<=set(result.columns):
        raise ValueError('interval coordinates require start and end columns')
    attrs=dict(getattr(frame,'attrs',{}))
    if attrs.get('coordinates',coordinates)!=coordinates:
        raise ValueError('coordinates disagree with declared input coordinates')
    label=_assembly([frame],assembly)
    kind=attrs.get('range_kind','genomic' if 'chrom' in result else 'ranges')
    if 'chrom' not in result:result.insert(0,'chrom','__ranges__')
    if result['chrom'].isna().any():raise ValueError('interval chromosome coordinates must not be missing')
    result['chrom']=result['chrom'].astype(str)
    for column in ('start','end'):
        try:
            numeric=result[column]
            if pd.api.types.is_integer_dtype(numeric.dtype) or pd.api.types.is_float_dtype(numeric.dtype):
                if numeric.isna().any() or (numeric<0).any() or (numeric>np.iinfo(np.int64).max).any():raise ValueError()
                if pd.api.types.is_float_dtype(numeric.dtype):
                    if not np.isfinite(numeric.to_numpy(dtype=float)).all() or (numeric>=2**63).any() or (numeric!=np.floor(numeric)).any():raise ValueError()
                result[column]=numeric.astype('int64')
            else:
                # pd.to_numeric may round integer strings when another row has
                # a decimal/exponent representation. Validate original tokens.
                values=[]
                for raw in numeric:
                    number=Decimal(str(raw))
                    if not number.is_finite() or number!=number.to_integral_value() or number<0 or number>np.iinfo(np.int64).max:raise ValueError()
                    values.append(int(number))
                result[column]=np.asarray(values,dtype=np.int64)
        except (ValueError,TypeError,OverflowError,InvalidOperation) as exc:
            raise ValueError('interval coordinates must be finite nonnegative int64 integers') from exc
    if coordinates=='one_based_closed':
        if (result.start<1).any() or (result.end<result.start).any():raise ValueError('closed intervals require 1 <= start <= end')
        result['start']-=1
    if (result.end<result.start).any():raise ValueError('interval coordinates require end >= start')
    if output_coordinates=='one_based_closed':
        if (result.end==result.start).any():raise ValueError('empty half-open intervals have no closed equivalent')
        result['start']+=1
    if strand_policy=='separate':
        if 'strand' not in result:result['strand']='*'
        if result.strand.isna().any() or not result.strand.isin(['+','-','*']).all():raise ValueError('strand must be +, - or *')
    order=_chrom_order(result.chrom.tolist(),chrom_order if chrom_order is not None else attrs.get('chrom_order'))
    result.attrs.update(coordinates=output_coordinates,strand_policy=strand_policy,assembly=label,chrom_order=order,range_kind=kind)
    return result


__all__=['convert_intervals']
