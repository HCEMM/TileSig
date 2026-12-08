"""Explicit bounded LRU with strict mutable-input content checks, no singleton."""
from collections import OrderedDict
from dataclasses import is_dataclass,asdict
import hashlib
import json
import math
import time
import numpy as np
import pandas as pd


def _array_digest(array):
    a=np.asarray(array)
    if a.dtype.kind not in 'biuf':raise TypeError('cache keys require real numeric arrays')
    h=hashlib.sha256();h.update(str(a.dtype).encode());h.update(str(a.shape).encode())
    if a.flags.c_contiguous:h.update(memoryview(a).cast('B'))
    else:
        for block in np.nditer(a,flags=['external_loop','buffered','zerosize_ok'],order='C',buffersize=65536):h.update(block.tobytes())
    return h.hexdigest()


def _portable(value):
    if value is None or isinstance(value,(str,bool,int)):return value
    if isinstance(value,(np.integer,np.bool_)):return value.item()
    if isinstance(value,(float,np.floating)):
        return float(value) if math.isfinite(value) else {'nonfinite':str(value)}
    if isinstance(value,np.ndarray):return {'array':_array_digest(value)}
    if isinstance(value,pd.Series):return {'series_ids':list(map(str,value.index)),'values':[_portable(v) for v in value.to_list()]}
    if isinstance(value,pd.DataFrame):
        # Annotation frames may contain categories; they are metadata, unlike
        # the strictly numeric main matrix admitted by matrix_key().
        return {'frame_ids':[list(map(str,value.index)),list(map(str,value.columns))],
                'dtypes':list(map(str,value.dtypes)),
                'columns':[_portable(value[c]) for c in value]}
    from .annotation import SimpleAnnotation,ColorAnnotation
    from .style import ColorMapping
    if type(value) in (SimpleAnnotation,ColorAnnotation,ColorMapping):
        state=vars(value)
        # Categorical ColorMapping contains object arrays of scalar levels.
        if type(value) is ColorMapping:
            state={k:(v.tolist() if isinstance(v,np.ndarray) and v.dtype.kind in 'OUS' else v) for k,v in state.items()}
        return {'native_type':type(value).__name__,'state':_portable(state)}
    if is_dataclass(value):return _portable(asdict(value))
    if isinstance(value,(list,tuple)):return [_portable(v) for v in value]
    if isinstance(value,dict):return {'mapping':sorted([(_portable(k),_portable(v)) for k,v in value.items()],key=lambda x:json.dumps(x[0],sort_keys=True))}
    raise TypeError('unsupported runtime cache key; use portable parameters and existing non-cache APIs for callables/rich objects')


def fingerprint(value):return hashlib.sha256(json.dumps(_portable(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def matrix_key(matrix):
    if isinstance(matrix,pd.DataFrame):
        ids={'rows':list(map(str,matrix.index)),'columns':list(map(str,matrix.columns))}
        dtypes=list(matrix.dtypes)
        if dtypes and all(t==dtypes[0] for t in dtypes) and isinstance(dtypes[0],np.dtype):
            content=_array_digest(matrix.to_numpy(copy=False))
        else:content=fingerprint([_array_digest(matrix.iloc[:,i].to_numpy(copy=False)) for i in range(matrix.shape[1])])
        return fingerprint({'ids':ids,'content':content})
    if isinstance(matrix,np.ndarray) and matrix.ndim==2:return _array_digest(matrix)
    raise TypeError('cache requires a numeric DataFrame or ndarray')


class PreparationCache:
    def __init__(self,*,max_bytes=1024**3,max_entries=2):
        for value,name in ((max_bytes,'max_bytes'),(max_entries,'max_entries')):
            if isinstance(value,bool) or not isinstance(value,int) or value<1:raise ValueError(name+' must be a positive integer')
        self.max_bytes=max_bytes;self.max_entries=max_entries;self._entries=OrderedDict()
        self._counts=dict(hits=0,misses=0,evictions=0,oversize=0);self.last_lookup_seconds=0.
    def prepare(self,matrix,**kwargs):
        from .prepared import prepare_heatmap,VISUAL,ALIASES,visual_settings
        from .options import ht_opt
        start=time.perf_counter()
        # A complete content scan is intentional for mutable raw input lookups;
        # prepared.heatmap() has no such scan and no matrix duplication.
        settings={k:v for k,v in kwargs.items() if ALIASES.get(k,k) not in VISUAL}
        visuals=visual_settings(kwargs)
        if settings.get('config') is not None:
            settings['config']={k:v for k,v in asdict(settings['config']).items() if k not in VISUAL}
        global_settings={k:v for k,v in ht_opt().items() if k not in VISUAL}
        key=fingerprint({'data':matrix_key(matrix),'settings':settings,'global':global_settings})
        self.last_lookup_seconds=time.perf_counter()-start
        if key in self._entries:
            self._counts['hits']+=1;result=self._entries.pop(key);self._entries[key]=result
            return result._with_visuals(visuals)
        self._counts['misses']+=1;result=prepare_heatmap(matrix,**kwargs)
        if result.retained_bytes>self.max_bytes:self._counts['oversize']+=1
        else:
            while self._entries and (len(self._entries)>=self.max_entries or self.stats()['retained_bytes']+result.retained_bytes>self.max_bytes):
                self._entries.popitem(last=False);self._counts['evictions']+=1
            self._entries[key]=result
        return result
    def clear(self):self._entries.clear()
    def stats(self):return {**self._counts,'entries':len(self._entries),'retained_bytes':sum(x.retained_bytes for x in self._entries.values()),'max_bytes':self.max_bytes,'max_entries':self.max_entries,'last_lookup_seconds':self.last_lookup_seconds}
