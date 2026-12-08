"""Passive reproduction metadata over existing prepared native plot state."""
from dataclasses import asdict, fields
from hashlib import sha256
from importlib import metadata
from pathlib import Path
import os
import platform
import sys
import numpy as np
import pandas as pd
from scipy import sparse
from .config import HeatmapConfig


class Metadata:
    def __init__(self): self.requirements=[]

    def safe(self,value,path='metadata',depth=0):
        if depth>20:
            self.requirements.append(path+': nested runtime object required')
            return {'portable':False,'type':'nested object'}
        if value is None or isinstance(value,(str,bool,int)):return value
        if isinstance(value,(float,np.floating)):
            return float(value) if np.isfinite(value) else {'type':'nonfinite','value':str(value)}
        if isinstance(value,np.integer):return int(value)
        if isinstance(value,np.bool_):return bool(value)
        if isinstance(value,Path):return str(value)
        if isinstance(value,np.ndarray):
            if value.size<=4096:return self.safe(value.tolist(),path,depth+1)
            self.requirements.append(path+': large parameter array required')
            return {'portable':False,'type':'ndarray','shape':list(value.shape),'dtype':str(value.dtype)}
        if isinstance(value,pd.Series):
            return {'type':'Series','index':self.safe(value.index.to_numpy(),path+'.index',depth+1),
                    'values':self.safe(value.to_numpy(),path+'.values',depth+1)}
        if isinstance(value,pd.DataFrame):
            self.requirements.append(path+': original table required')
            return {'portable':False,'type':'DataFrame','shape':list(value.shape)}
        if isinstance(value,dict):
            if all(isinstance(k,str) for k in value):
                return {k:self.safe(v,path+'.'+k,depth+1) for k,v in value.items()}
            return {'type':'mapping','entries':[[self.safe(k,path,depth+1),self.safe(v,path,depth+1)] for k,v in value.items()]}
        if isinstance(value,(tuple,list)):
            return [self.safe(v,path+f'[{i}]',depth+1) for i,v in enumerate(value)]
        from .style import ColorMapping
        if isinstance(value,ColorMapping):
            return {'type':'ColorMapping','breaks':self.safe(value.breaks,path,depth+1),
                    'colors_rgb_unit':self.safe(value.colors,path,depth+1),
                    'space':getattr(value,'space',None),'categorical':value.is_categorical,
                    'na_rgb':self.safe(value.na_color,path,depth+1)}
        from functools import partial
        if isinstance(value,partial):
            return {'type':'partial','portable':False,'function':self.safe(value.func,path+'.function',depth+1),
                    'args':self.safe(value.args,path+'.args',depth+1),'keywords':self.safe(value.keywords,path+'.keywords',depth+1)}
        self.requirements.append(path+': original runtime '+('callable' if callable(value) else 'object')+' required')
        return {'portable':False,'type':type(value).__module__+'.'+type(value).__qualname__,
                'module':getattr(value,'__module__',None),'qualified_name':getattr(value,'__qualname__',None)}


def _axis(p,axis):
    row=axis=='row'
    ids=list(map(str,getattr(p,'_dendrogram_source_row_ids' if row else '_dendrogram_source_column_ids')))
    displayed=list(map(str,p.row_names if row else p.col_names))
    lossy=(p.row_compression if row else p.col_compression)!=1 or len(displayed)!=len(ids)
    positions=None
    if not lossy and len(set(ids))==len(ids) and set(displayed)==set(ids):
        lookup={v:i for i,v in enumerate(ids)};positions=[lookup[v] for v in displayed]
    labels=getattr(p,'_row_cluster_labels' if row else '_col_cluster_labels',None)
    # Drawing labels can come from a composition reference. Preserve those
    # separately from each component's scientific labels mapped by source ID.
    original=getattr(p,'_row_labels_original' if row else '_col_labels_original_idx',None)
    source_labels=None
    if original is not None and len(original)==len(ids) and positions is not None:source_labels=np.asarray(original)[positions].tolist()
    return {'source_ids':ids,'display_ids':displayed,'display_source_positions':positions,
            'lossy':bool(lossy),'labels':None if labels is None else np.asarray(labels).tolist(),
            'source_labels_in_display_order':source_labels,
            'breaks':list(map(int,p.row_breaks if row else p.col_breaks))}


def collect_panel(p,source,meta,*,include_data):
    from .algorithm_binding import algorithm_result
    from .r_raster import resolved_reducer
    raster_reducer = resolved_reducer(p)
    runtime={'color_space':getattr(p,'_explicit_color_space',None),'post_fun':getattr(p,'_post_fun',None),'decorations':getattr(p,'_decorations',[]),
             'r_controls':getattr(p,'_r_controls',{}),'raster_quality':getattr(p,'_r_raster_quality',1.),
             'raster_reducer':raster_reducer}
    config={'factory_defaults':asdict(HeatmapConfig()),
            'config_object':None if p.cfg is None else asdict(p.cfg),
            'requested_visual_options':p._visual_options,
            'resolved':{f.name:getattr(p,f.name,p._visual_options.get(f.name,f.default)) for f in fields(HeatmapConfig)},
            'runtime':runtime,'class':type(p).__module__+'.'+type(p).__qualname__,
            'requested_font':p._requested_font_family,'resolved_font':p._appearance.font_family,
            'geometry':getattr(p,'_last_layout',{})}
    annotations=getattr(p,'all_annotations',[])
    if annotations:meta.requirements.append('annotations: original annotation inputs/runtime objects required')
    config['annotations']=[{'class':type(a).__module__+'.'+type(a).__qualname__,'side':a.side,'label':getattr(a,'label',None)} for a in annotations]
    if getattr(p,'_specialized_kind',None):meta.requirements.append('specialized heatmap: original specialized inputs required')
    order={axis:_axis(p,axis) for axis in ('row','col')}
    palette={'lut_rgb':p._generate_lut().reshape(-1,3)[:,::-1].tolist(),
             'vmin':p.vmin,'vmax':p.vmax,'limit':p._limit,
             'display_range':[-p._limit,p._limit] if p.style=='legacy' and p.z_score else [p.vmin,p.vmax],
             'index_rule':'0 missing; finite floor(clip((value-lo)/(hi-lo)*254+1,1,255)); hi=lo+1e-6 if hi<=lo',
             'categorical_colors':getattr(p,'_category_colors',None),
             'categorical_labels':getattr(p,'_category_labels',None),'requested':p.cmap}
    mask = getattr(p, '_cell_mask', None)
    if mask is not None:
        missing, hidden = mask.colors(p)
        palette['cell_display_states'] = {
            '0': {'label': 'Observed'},
            '1': {'label': mask.missing_label, 'color': missing},
        }
        if mask.only_missing:
            meta.requirements.append('missing-value positions needed to rebuild the display')
        else:
            palette['cell_display_states']['2'] = {'label': 'Masked', 'color': hidden}
            meta.requirements.append('cell mask: original mask and missing-value positions needed to rebuild the display')
    if getattr(p,'_dot_heatmap',False):
        palette['dot']={k:getattr(p,k) for k in ('size_max','dot_max_fraction','dot_max_size_mm','dot_edge_color','dot_edge_width','size_legend_title','show_size_legend')}
        palette['dot']['size_rule']='circle area proportional to size/size_max; zero absent'
        if p._dot_category_ids is not None:
            palette['dot'].update(
                size_rule='equal marker area across categories for equal sizes; zero or absent pair is blank',
                marker_legend_title=p._dot_marker_legend_title,
                category_labels=list(p._dot_category_labels),
                category_marker_pch=list(p._dot_marker_codes),
                missing_category_id=-1,
            )
    memory=getattr(p,'memory_report',{})
    is_sparse=memory.get('use_sparse_statistics',sparse.issparse(p._raw_numeric))
    transforms={'cleaning':'drop all-NaN rows/columns; fill remaining NaN with zero in native numeric preparation',
                'filter':p.df_filter,'working_dtype':'float32','sparse_statistics':bool(is_sparse),
                'z_score':{'enabled':bool(p.z_score),'ddof':0 if is_sparse else 1,
                           'sparse_variance_floor':1e-10 if is_sparse else None,
                           'zero_std_replaced_by':1,'nonfinite_normalized_values':'zero'},
                'clip':{'percentile_parameter':p.z_clip_percentile,'resolved_vmin':p.vmin,'resolved_vmax':p.vmax,'symmetric_limit':p._limit},
                'row_compression':p.row_compression,'col_compression':p.col_compression,
                'compression_rule':'cv2.INTER_AREA or bounded source area integration',
                'reverse_columns':p.reverse_columns,'symmetric':p.symmetric,
                'r_controls':getattr(p,'_r_controls',{}),'raster_reducer':raster_reducer}
    scale = getattr(p, 'scale', None)
    if scale not in (None, 'none'):
        transforms['cleaning'] = 'drop all-nonfinite axes; retained raw missing values use zero'
        transforms['scale'] = {'mode': scale, 'sample_ddof': 1 if scale.endswith('zscore') else None,
                               'missing': 'omit for reductions; fill scaled missing cells with zero'}
        transforms['clip']['percentile_parameter'] = None
        transforms['clip']['scope'] = 'colour mapping only'
    algorithms={}
    for axis in ('row','col'):
        try:r=algorithm_result(source,axis)
        except ValueError as exc:
            algorithms[axis]={'available':False,'reason':str(exc)};continue
        algorithms[axis]={'available':True,'scope':'component algorithm before composition alignment',
            'item_ids':r.item_ids,'ordered_ids':r.ordered_ids,'labels':None if r.labels is None else r.labels.to_list(),
            'linkage':None if r.linkage is None else r.linkage.tolist(),'embedding':None if r.embedding is None else {'shape':list(r.embedding.shape),'included':False},
            'method':r.method,'kind':r.kind,'random_state':r.random_state,'parameters':r.parameters,'report':r.report}
    from .algorithm_types import AlgorithmResult
    from .algorithm_adapters import native_cluster,graph_cluster,reduce_matrix
    from functools import partial
    for axis,binding in getattr(source,'_algorithm_bindings',{}).items():
        if isinstance(binding,AlgorithmResult):
            algorithms[axis]['binding']={'type':'external_result','representation_responsibility':'caller supplied'}
        else:
            name,parameters,registry=binding
            runner,kinds,supports_sparse=registry._entries['clustering',name]
            function=runner.func if isinstance(runner,partial) else runner
            builtin=any(function is f for f in (native_cluster,graph_cluster,reduce_matrix))
            algorithms[axis]['binding']={'type':'registered_runner','registered_name':name,
                'input_parameters':parameters,'input_kinds':kinds,'supports_sparse':supports_sparse,
                'runner':{'builtin':True,'qualified_name':function.__module__+'.'+function.__qualname__} if builtin else runner}
    input_source=getattr(source,'_input_source',None)
    source_info={'kind':getattr(input_source,'kind','in-memory native frame'),'matrix_payload_included':include_data,
                 'numeric_state':'retained cleaned pre-transform numeric state; not original external dataset',
                 'source_shape':list(p._raw_numeric.shape),'display_shape':list(p._matrix_sorted.shape),
                 'input_row_ids':list(map(str,source.df.index)),'input_column_ids':list(map(str,source.df.columns)),
                 'provenance':getattr(input_source,'provenance',None),
                 'matrix_content_hash':'not computed unless included NPY files are hashed',
                 'original_input_permutation':{'row':getattr(source,'_input_row_order',None),'col':getattr(source,'_input_col_order',None)}}
    return {name:meta.safe(value,name) for name,value in [('config',config),('order',order),('palette',palette),('transforms',transforms),('algorithms',algorithms),('source',source_info)]}


def versions():
    names=('tilesig','numpy','pandas','scipy','scikit-learn','fastcluster','opencv-python','matplotlib','bottleneck','numexpr','Pillow','reportlab','resvg-py','anndata','umap-learn','networkx','igraph','leidenalg','cupy-cuda12x')
    packages={}
    for name in names:
        try:packages[name]=metadata.version(name)
        except metadata.PackageNotFoundError:packages[name]=None
    return {'python':sys.version,'platform':{'system':platform.system(),'release':platform.release(),'machine':platform.machine()},
            'packages':packages,'versions_scope':'selected installed distributions, not evidence of execution',
            'module_sha256':{p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(Path(__file__).parent.glob('*.py'))}}


def rss():
    try:
        import resource
        value=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(value if sys.platform=='darwin' else value*1024)
    except (ImportError,AttributeError):return None


def threads():return {k:os.environ.get(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')}
