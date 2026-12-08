"""Opt-in owned prepared numeric state and guarded, storage-sharing views."""
import copy
from dataclasses import asdict,fields,is_dataclass
import numpy as np
import pandas as pd
from scipy import sparse
from .api import Heatmap
from .config import HeatmapConfig

# Conservative: anything not listed is a preparation dependency, including
# vmin/vmax, compression, ordering and backend selection.
VISUAL=frozenset(('cmap','dpi','width_mm','height_mm','font_family','heatmap_name',
    'show_rownames','show_colnames','row_fontsize','col_fontsize','legend_fontsize',
    'scoring_fontsize','cluster_label_fontsize','row_title','column_title','show_heatmap_legend','show_cluster_labels',
    'row_dendro','col_dendro','split_dendrogram','row_dendrogram','column_dendrogram',
    'auto_dendrogram_max_items','row_dend_width_mm','column_dend_height_mm','label_policy','png_compression','rasterized',
    'row_names_rot','column_names_rot','aspect_ratio'))
ALIASES={'col':'cmap','name':'heatmap_name','show_row_names':'show_rownames','show_column_names':'show_colnames',
    'width':'width_mm','height':'height_mm','show_row_dend':'row_dendro','show_column_dend':'col_dendro','use_raster':'rasterized',
    'row_dend_width':'row_dend_width_mm','column_dend_height':'column_dend_height_mm'}
from .options import _allowed as _DISPLAY_FIELDS
SCIENTIFIC=frozenset(f.name for f in fields(HeatmapConfig) if f.name not in (_DISPLAY_FIELDS | VISUAL)-{'style'}) | {'scale','ordering'}
_SHARED={'_matrix_sorted','_matrix_raw_sorted','_raw_numeric','_cell_mask'}


class _Axes:
    """Prepared views expose axes, never a silently mutable input matrix."""
    __slots__=('_rows','_columns')
    def __init__(self,rows,columns):
        object.__setattr__(self,'_rows',pd.Index(rows).copy(deep=True));object.__setattr__(self,'_columns',pd.Index(columns).copy(deep=True))
    def __setattr__(self,name,value):raise TypeError('prepared axes are immutable; prepare new data')
    @property
    def index(self):return self._rows.copy(deep=True)
    @property
    def columns(self):return self._columns.copy(deep=True)
    @property
    def shape(self):return len(self._rows),len(self._columns)
    def __len__(self):return len(self._rows)
    def __deepcopy__(self,memo):return self


def _continuous_visuals(settings):
    from .style import ColorMapping
    palette=settings.get('cmap')
    if isinstance(palette,dict) or isinstance(palette,ColorMapping) and palette.is_categorical:
        raise ValueError('prepared numeric views do not support categorical palettes; use Heatmap for discrete states')
    return settings


def _normalize_visual_aliases(kwargs, *, skip_none_aliases=False):
    result = {}
    for k,v in kwargs.items():
        key = ALIASES.get(k, k)
        if skip_none_aliases and k in ('col', 'name') and v is None:
            continue
        if key != k and key in kwargs:
            raise TypeError(f'{k} and {key} both supplied')
        result[key] = v
    return result


def visual_settings(kwargs):
    from .options import resolve_options
    config=kwargs.get('config')
    result={} if config is None else {f.name:getattr(config,f.name) for f in fields(config) if f.name in VISUAL}
    resolved = _normalize_visual_aliases(kwargs, skip_none_aliases=True)
    result.update({k:copy.deepcopy(v) for k,v in resolved.items() if k in VISUAL})
    # Preserve native explicit-None/global-default priority before clearing the
    # context to construct a tiny display template later.
    return _continuous_visuals({k:v for k,v in resolve_options(result).items() if k in VISUAL})


def _buffers(value,seen=None):
    seen=set() if seen is None else seen
    if id(value) in seen:return []
    seen.add(id(value))
    if sparse.issparse(value):return sum((_buffers(a,seen) for a in (value.data,value.indices,value.indptr)),[])
    if isinstance(value,np.ndarray):
        root=value
        while isinstance(root.base,np.ndarray):root=root.base
        return [root]
    if hasattr(value,'base') and hasattr(value,'rows') and hasattr(value,'columns'):
        return sum((_buffers(a,seen) for a in (value.base,value.rows,value.columns)),[])
    if isinstance(value,pd.DataFrame):return sum((_buffers(value[c].to_numpy(copy=False),seen) for c in value),[])
    if isinstance(value,pd.Series):return _buffers(value.to_numpy(copy=False),seen)
    if is_dataclass(value):return sum((_buffers(getattr(value,f.name),seen) for f in fields(value)),[])
    if isinstance(value,dict):return sum((_buffers(v,seen) for v in value.values()),[])
    if isinstance(value,(tuple,list)):return sum((_buffers(v,seen) for v in value),[])
    from .annotation import SimpleAnnotation,ColorAnnotation
    from .style import ColorMapping
    if type(value) in (SimpleAnnotation,ColorAnnotation,ColorMapping):return _buffers(vars(value),seen)
    return []


def _freeze(value):
    for buffer in _buffers(value):buffer.setflags(write=False)
    if isinstance(value,np.ndarray):value.setflags(write=False)
    elif sparse.issparse(value):
        # Existing component views need their own flags: freezing a root alone
        # does not retroactively freeze an already-created ndarray view.
        for array in (value.data,value.indices,value.indptr):array.setflags(write=False)
    elif hasattr(value,'base') and hasattr(value,'rows') and hasattr(value,'columns'):
        for array in (value.base,value.rows,value.columns):_freeze(array)


def _signature(plot):
    from .preparation_cache import fingerprint
    config=None if plot.cfg is None else {k:v for k,v in asdict(plot.cfg).items() if k not in VISUAL}
    return fingerprint({'attributes':{k:getattr(plot,k,None) for k in SCIENTIFIC},
        'options':{k:v for k,v in plot._visual_options.items() if k in SCIENTIFIC},'config':config,
        'cluster_maps':[plot.row_cluster_map,plot.col_cluster_map]})


class PreparedHeatmapView(Heatmap):
    """Native renderer view; scientific changes require a new prepared result."""
    def __setattr__(self,name,value):
        if getattr(self,'_prepared_active',False) and (name in SCIENTIFIC or name in ('df','cfg','row_cluster_map','col_cluster_map')):
            raise ValueError('prepared scientific state is immutable; prepare a new result')
        object.__setattr__(self,name,value)
    def _compute_clustering(self):
        if _signature(self)!=self._prepared_signature:raise ValueError('prepared calculation settings changed; prepare a new result')
        if self._matrix_sorted is None:raise ValueError('prepared numeric state was removed')
    def __deepcopy__(self,memo):
        raise TypeError('prepared views share numeric state; use prepared.heatmap() or prepare a selected input instead of copying/subsetting')


class PreparedHeatmap:
    """Owned numeric snapshot; live views keep it alive independently of a cache."""
    def __init__(self,prototype,visuals):
        self._prototype=prototype;self._visuals=copy.deepcopy(visuals)
        prototype.df=_Axes(prototype.df.index,prototype.df.columns)
        unique={}
        for key,value in prototype.__dict__.items():
            for buffer in _buffers(value):unique[id(buffer)]=buffer
            if isinstance(value,np.ndarray) or key in _SHARED:_freeze(value)
        self.retained_bytes=sum(b.nbytes for b in unique.values())
        self.report={'retained_numeric_bytes':self.retained_bytes,'input_dataframe_released':True,
                     'scope':'owned classic numeric Heatmap; no disk/source cache','views_share_numeric_storage':True}
    def _with_visuals(self,visuals):
        out=object.__new__(PreparedHeatmap);out.__dict__=self.__dict__.copy();out._visuals=copy.deepcopy(visuals);return out
    def heatmap(self,**visual_options):
        overrides = _normalize_visual_aliases(visual_options)
        unknown=set(overrides)-VISUAL
        if unknown:raise ValueError('not a supported visual-only option: '+', '.join(sorted(unknown))+'; prepare a new result')
        from .options import _options
        # Resolve display defaults through the existing constructor, on one cell;
        # never construct/copy a full numeric DataFrame for a new appearance.
        seed={**self._visuals,**copy.deepcopy(overrides)}
        _continuous_visuals(seed)
        token=_options.set({})
        try:template=Heatmap(np.zeros((1,1),dtype=np.float32),style=self._prototype.style,**seed)
        finally:_options.reset(token)
        view=object.__new__(PreparedHeatmapView)
        view.__dict__={k:(v if k in _SHARED or k=='df' else copy.deepcopy(v)) for k,v in self._prototype.__dict__.items()}
        for k in VISUAL:
            if k in template.__dict__:view.__dict__[k]=copy.deepcopy(template.__dict__[k])
        options={k:copy.deepcopy(v) for k,v in view._visual_options.items() if k not in VISUAL}
        options.update({k:v for k,v in template._visual_options.items() if k in VISUAL})
        from .appearance import initialize
        initialize(view,options)
        view.__dict__['_prepared_signature']=_signature(view)
        view.__dict__['_prepared_owner']=self
        view.__dict__['_prepared_active']=True
        return view


def prepare_heatmap(matrix,**kwargs):
    """Prepare one private classic numeric snapshot, using unchanged defaults."""
    if not isinstance(matrix,(pd.DataFrame,np.ndarray)) or getattr(matrix,'ndim',None)!=2:
        raise TypeError('prepare_heatmap supports numeric DataFrame/ndarray; use existing source/dot APIs separately')
    dtypes=list(matrix.dtypes) if isinstance(matrix,pd.DataFrame) else [matrix.dtype]
    if any(not pd.api.types.is_numeric_dtype(t) or pd.api.types.is_complex_dtype(t) for t in dtypes):
        raise ValueError('prepared candidate requires real numeric values')
    from .preparation_cache import fingerprint
    # Reject runtime controls whose identity/content cannot be safely tracked.
    fingerprint({k:v for k,v in kwargs.items() if ALIASES.get(k,k) not in VISUAL})
    visuals=visual_settings(kwargs)
    plot=Heatmap(matrix,**copy.deepcopy(kwargs));plot._compute_clustering()
    return PreparedHeatmap(plot,visuals)
