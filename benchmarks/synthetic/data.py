"""Data/configuration layer; dry-run expansion performs no matrix allocation."""
from copy import deepcopy
import itertools
import json
import random
from pathlib import Path
import hashlib

import numpy as np

BASE = Path(__file__).resolve().parent
ENGINES = ('tilesig', 'pycomplexheatmap', 'r_complexheatmap')
SQUARES = (10,25,50,100,250,500,1000,2500,5000,10000)
COMMON_ORDER_TASKS = ('common_ordered', 'common_ordered_mean_overview')
COMMON_MEAN_TASKS = ('common_mean_overview', 'common_ordered_mean_overview')
NATIVE_ORDER_TASKS = ('native_ordered', 'native_ordered_mean_overview')
NATIVE_MEAN_TASKS = ('native_mean_overview', 'native_ordered_mean_overview')
NATIVE_TASKS = ('native_full_input', 'native_mean_overview', *NATIVE_ORDER_TASKS)
TASKS = ('full_input', 'cell_resolution', 'common_mean_overview', *COMMON_ORDER_TASKS, *NATIVE_TASKS)
OPTION_PROFILES = ('matrix_options', 'native_matrix_options')


def identity(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def load_profile(name, path=None):
    cfg = json.loads(Path(path or BASE/'profiles.json').read_text())
    return {**deepcopy(cfg['defaults']), **deepcopy(cfg['profiles'][name]), 'profile': name}


def positive_int(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError('expected positive integer')
    return value


def canonical_engine(engine):
    """Accept the old name when reading saved benchmark inputs."""
    return 'tilesig' if engine == 'signalmap' else engine


def expand(cfg, *, historical_ids=False):
    if cfg['profile'] == 'stress' and not cfg.get('enable_stress'):
        raise ValueError('stress requires enable_stress=true')
    for field in ['repeats','small_repeats','threads','dpi','max_canvas_pixels','max_dimension','max_input_bytes','cluster_max_items']:
        positive_int(cfg[field])
    for field in ['timeout_s','memory_limit_mib','sample_interval_s']:
        if not np.isfinite(cfg[field]) or cfg[field] <= 0:
            raise ValueError(field+' must be positive finite')
    if not cfg['dataset_seeds'] or len(set(cfg['dataset_seeds'])) != len(cfg['dataset_seeds']):
        raise ValueError('dataset seeds must be nonempty and unique')
    engines = [canonical_engine(engine) for engine in cfg['engines']]
    if not engines or len(set(engines)) != len(engines) or set(engines) - set(ENGINES):
        raise ValueError('unknown or duplicate engines')
    saved_engines = cfg['engines'] if historical_ids else engines
    rng = random.Random(cfg['schedule_seed'])
    runs = []
    for shape, family, dtype, mode, feature, task in itertools.product(
            cfg['shapes'],cfg['families'],cfg['dtypes'],cfg['modes'],cfg['feature_levels'],cfg.get('tasks',[cfg['task']])):
        if len(shape)!=2: raise ValueError('shape must have two axes')
        for n in shape: positive_int(n)
        if dtype not in ('float32','float64'): raise ValueError('unsupported dtype')
        if family not in ('uniform','normal','block_structured','zero_inflated','biological_like','edge_cases'): raise ValueError('unknown family')
        if mode not in ('render_png','read_to_png','render_only','clustering_only'): raise ValueError('unknown mode')
        if feature not in ('L0','L1','L2','L3','L4','L5'): raise ValueError('unknown feature level')
        if task not in TASKS: raise ValueError('unknown task')
        params = cfg.get('family_parameters',{}).get(family,{})
        variants = [{**params}]
        if family=='zero_inflated': variants=[{**params,'zero_fraction':z} for z in cfg.get('zero_fractions',[.95])]
        if family=='edge_cases': variants=[{**params,'variant':v} for v in cfg.get('edge_variants',['constant'])]
        counts = cfg['annotation_counts'] if feature in ('L3','L5') else [0]
        resolutions = cfg.get('resolutions',[cfg['body_px'][0]]) if task!='cell_resolution' else [None]
        for parameters, count, resolution in itertools.product(variants,counts,resolutions):
            positive_int(count) if feature in ('L3','L5') else None
            body = list(shape[::-1]) if task=='cell_resolution' else ([resolution,resolution] if 'resolutions' in cfg else cfg['body_px'])
            for n in body: positive_int(n)
            case = dict(shape=list(shape),family=family,requested_dtype=dtype,mode=mode,feature_level=feature,
                        task=task,body_px=list(body),annotation_count=count,parameters=parameters)
            case_id = identity(case)[:16]
            repeats = max(cfg['repeats'],cfg['small_repeats']) if max(shape)<=100 else cfg['repeats']
            for seed in cfg['dataset_seeds']:
                input_config = dict(shape=list(shape),family=family,dtype=dtype,parameters=parameters,dataset_seed=seed)
                input_id = identity(input_config)
                for repeat in range(1,repeats+1):
                    scheduled_engines = list(saved_engines)
                    rng.shuffle(scheduled_engines)
                    for order, engine in enumerate(scheduled_engines):
                        r={**case,'case_id':case_id,'input_id':input_id,'dataset_seed':seed,'repeat_id':repeat,
                           'engine':engine,'schedule_order':order,'profile':cfg['profile'],'planned_repeats':repeats}
                        r['run_id']=identity(r)[:24]
                        runs.append(r)
    if cfg['profile'] in OPTION_PROFILES:
        groups = {}
        for run in runs:
            groups.setdefault((run['input_id'], run['repeat_id']), []).append(run)
        runs = []
        for group in groups.values():
            rng.shuffle(group)
            for order, run in enumerate(group):
                run.pop('run_id')
                run['schedule_order'] = order
                run['run_id'] = identity(run)[:24]
                runs.append(run)
    return runs


def preflight(run, cfg):
    nr,nc=run['shape'];w,h=run['body_px'];size=nr*nc*np.dtype(run['requested_dtype']).itemsize
    if size > cfg['max_input_bytes']: return 'preflight_rejected','raw input exceeds max_input_bytes'
    # Deliberately conservative envelope, not a prediction of measured peak RSS.
    estimate=80*nr*nc+32*w*h+256*(nr+nc)+256*1024**2
    if estimate > cfg['memory_limit_mib']*1024**2: return 'preflight_rejected','conservative workspace estimate exceeds memory limit'
    if (w+1000)*(h+1000)>cfg['max_canvas_pixels'] or max(w,h)+1000>cfg['max_dimension']:
        return 'preflight_rejected','canvas safety bound exceeded'
    if run['mode']=='render_only': return 'unsupported','no common PNG-free timing boundary implemented'
    if run['feature_level'] in ('L4','L5'): return 'unsupported','precomputed dendrogram/split adapters are not yet validated'
    task = run['task']
    if task in COMMON_ORDER_TASKS and run['profile'] != 'matrix_options':
        return 'unsupported', 'common ordering requires the matrix_options profile'
    if task in NATIVE_TASKS and canonical_engine(run['engine']) != 'tilesig':
        return 'unsupported', 'native ordering and raster mean options are specific to TileSig'
    if run['profile'] in OPTION_PROFILES or task in (*COMMON_ORDER_TASKS, *NATIVE_TASKS):
        if (run['family'], run['requested_dtype'], run['mode'], run['feature_level']) != ('normal', 'float32', 'read_to_png', 'L1'):
            return 'unsupported', 'the matrix comparison uses finite normal float32 input, read_to_png and L1'
        if task in (*COMMON_MEAN_TASKS, *NATIVE_MEAN_TASKS) and nr <= h and nc <= w:
            return 'preflight_rejected', 'block means need an input axis larger than the raster'
    if run['mode']=='clustering_only':
        n=nr if cfg['cluster_axis']=='rows' else nc
        if n>cfg['cluster_max_items'] or 24*n*(n-1)/2+size*8>cfg['memory_limit_mib']*1024**2:
            return 'preflight_rejected','clustering size/workspace bound exceeded'
    return 'ready',''


def generate(shape, family, seed, dtype, parameters):
    rng=np.random.default_rng(seed);nr,nc=shape;p=parameters
    if family=='uniform': x=rng.uniform(p.get('low',-3),p.get('high',3),shape)
    elif family=='normal': x=rng.normal(p.get('mean',0),p.get('sd',1),shape)
    elif family=='block_structured':
        rb=np.arange(nr)*4//nr;cb=np.arange(nc)*4//nc
        x=(rb[:,None]==cb[None,:])*p.get('amplitude',3)-1.5+rng.normal(0,p.get('noise_sd',.2),shape)
    elif family=='zero_inflated':
        z=p.get('zero_fraction',.95)
        if not 0<=z<=1: raise ValueError('zero_fraction must be in [0,1]')
        x=rng.lognormal(0,1,shape);x[rng.random(shape)<z]=0
    elif family=='biological_like':
        # Simplified counts: lognormal gene means, 4 column groups and gene-group
        # multipliers, gamma-Poisson overdispersion. Not a validated biology model.
        means=rng.lognormal(-1,1.2,(nr,1));effects=rng.lognormal(0,.6,(nr,4))
        mu=means*effects[:,np.arange(nc)*4//nc]
        dispersion=p.get('dispersion',2.)
        x=rng.poisson(rng.gamma(dispersion,mu/dispersion)).astype(float)
    elif family=='edge_cases':
        variant=p.get('variant','constant');x=np.ones(shape)
        if variant=='nan': x=rng.normal(size=shape);x[0,0]=np.nan
        elif variant=='extreme': x=rng.normal(size=shape);x[0,0]=1e12;x[-1,-1]=-1e12
        elif variant=='negative': x=-rng.uniform(.01,100,shape)
        elif variant!='constant': raise ValueError('unknown edge variant')
    else: raise ValueError('unknown family')
    return np.asarray(x,dtype=dtype,order='C')


def overview(x, body_shape):
    # Reuse the historical exact bin-partition protocol, including NaN behavior.
    from validation.benchmark_suite.protocol import aggregate
    return aggregate(x,'raw',(min(x.shape[0],body_shape[0]),min(x.shape[1],body_shape[1]))).astype(x.dtype)


def mean_orders(matrix):
    """Descending means of each original axis, with ties in source order."""
    return tuple(np.argsort(-matrix.mean(axis=axis, dtype=np.float64), kind='stable') for axis in (1, 0))


def finite_overview(matrix, body_shape):
    """Disjoint floor-ended bins with float64 accumulation and float32 output."""
    bins = [min(n, limit) for n, limit in zip(matrix.shape, body_shape)]
    row_edges, column_edges = (np.arange(k + 1, dtype=np.int64) * n // k for n, k in zip(matrix.shape, bins))
    rows = np.add.reduceat(matrix, row_edges[:-1], axis=0, dtype=np.float64)
    totals = np.add.reduceat(rows, column_edges[:-1], axis=1)
    counts = np.diff(row_edges)[:, None] * np.diff(column_edges)
    return np.asarray(totals / counts, dtype=np.float32, order='C')


def matrix_digest(matrix):
    return hashlib.sha256(np.ascontiguousarray(matrix, dtype='<f4')).hexdigest()
