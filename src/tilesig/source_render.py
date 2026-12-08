"""Bounded numeric preparation feeding the project's existing native renderer."""
from dataclasses import fields
import numpy as np
import pandas as pd
from .matrix_source import MatrixSource, positions
from .renderer import ClusterMapPlotter
from .config import HeatmapConfig


def _budget(value,name):
    if isinstance(value,bool) or not isinstance(value,(int,np.integer)) or value<1:raise ValueError(name+' must be a positive integer')
    return int(value)


class _SourceArray:
    """Read-only Cartesian block array; implicit whole-array copies are guarded."""
    dtype=np.dtype('float32');ndim=2
    def __init__(self,source,means=None,stds=None,clip=None,workspace_bytes=64*1024**2):
        self.source=source;self.shape=source.shape;self.size=int(np.prod(self.shape))
        self.means=means;self.stds=stds;self.clip=clip;self.workspace_bytes=workspace_bytes
        self.max_gather_cells=0
    def _transform(self,data,rowids):
        data[np.isnan(data)]=0
        if self.means is not None:
            with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
                data-=self.means[rowids,None];data/=self.stds[rowids,None]
            data[~np.isfinite(data)]=0
        if self.clip is not None:np.clip(data,*self.clip,out=data)
        return data
    def blocks(self):
        for r,c,data in self.source.blocks():
            yield r,c,self._transform(data,np.arange(r,r+len(data)))
    def __getitem__(self,key):
        if not isinstance(key,tuple):key=(key,slice(None))
        if len(key)!=2:raise IndexError('use two-dimensional Cartesian source indexing')
        scalar=[np.isscalar(x) for x in key]
        rr=positions(np.asarray(key[0]).ravel() if isinstance(key[0],np.ndarray) else key[0],self.shape[0])
        cc=positions(np.asarray(key[1]).ravel() if isinstance(key[1],np.ndarray) else key[1],self.shape[1])
        if len(rr)*len(cc)*8>self.workspace_bytes:raise MemoryError('display gather exceeds workspace budget')
        self.max_gather_cells=max(self.max_gather_cells,len(rr)*len(cc))
        rr,ri=np.unique(rr,return_inverse=True);cc,ci=np.unique(cc,return_inverse=True)
        out=np.empty((len(rr),len(cc)),dtype=np.float32)
        width=min(len(cc),self.source.max_block_cells,4096);height=max(1,min(256,self.source.max_block_cells//max(1,width)))
        for r in range(0,len(rr),height):
            for c in range(0,len(cc),max(1,width)):
                rids,cids=rr[r:r+height],cc[c:c+width]
                out[r:r+len(rids),c:c+len(cids)]=self._transform(self.source.read(rids,cids),rids)
        out=out[np.ix_(ri,ci)]
        return out[0,0] if all(scalar) else out[0] if scalar[0] else out[:,0] if scalar[1] else out
    def __array__(self,dtype=None,copy=None):
        limit=min(self.workspace_bytes,max(1024,self.source.block_bytes))
        if self.size*max(8,np.dtype(dtype or np.float32).itemsize)>limit:raise MemoryError('whole source materialization exceeds workspace/implicit array budget; request bounded slices')
        return np.asarray(self[:,:],dtype=dtype)
    def __len__(self):return self.shape[0]


def _keys(data):
    bits=np.ascontiguousarray(data,dtype=np.float32).view(np.uint32)
    return np.where(bits&np.uint32(0x80000000),~bits,bits^np.uint32(0x80000000)).astype(np.uint32)


def _percentiles(view,quantiles):
    """Exact order statistics on finite float32 values, bounded radix histograms."""
    high=np.zeros(65536,dtype=np.int64)
    for _,_,data in view.blocks():high+=np.bincount((_keys(data).ravel()>>16),minlength=65536)
    cumulative=np.cumsum(high);n=view.size
    indices=np.asarray(quantiles,dtype=float)/100*(n-1)
    ranks=sorted(set(int(r) for x in indices for r in (np.floor(x),np.ceil(x))))
    buckets={rank:int(np.searchsorted(cumulative,rank,side='right')) for rank in ranks};found={}
    for bucket in set(buckets.values()):
        low=np.zeros(65536,dtype=np.int64)
        for _,_,data in view.blocks():
            keys=_keys(data).ravel();selected=keys[(keys>>16)==bucket]&65535
            low+=np.bincount(selected,minlength=65536)
        cumlow=np.cumsum(low);before=int(cumulative[bucket-1]) if bucket else 0
        for rank,b in buckets.items():
            if b!=bucket:continue
            lowkey=int(np.searchsorted(cumlow,rank-before,side='right'));key=(bucket<<16)|lowkey
            bits=key^0x80000000 if key&0x80000000 else (~key)&0xffffffff
            found[rank]=np.asarray([bits],dtype=np.uint32).view(np.float32)[0]
    result=[]
    for x in indices:
        lo,hi=int(np.floor(x)),int(np.ceil(x));frac=x-lo
        # NumPy's two-point percentile retains its float32 interpolation rules.
        result.append(float(np.percentile(np.asarray([found[lo],found[hi]],dtype=np.float32),frac*100)))
    return result


def _area(view,shape):
    """Area integration equivalent to cv2.INTER_AREA, without a source-sized copy."""
    out=np.zeros(shape,dtype=np.float64)
    sy,sx=view.shape[0]/shape[0],view.shape[1]/shape[1]
    for r,c,data in view.blocks():
        rr=np.arange(r,r+data.shape[0]);cc=np.arange(c,c+data.shape[1])
        ry=np.minimum((rr/sy).astype(int),shape[0]-1);cx=np.minimum((cc/sx).astype(int),shape[1]-1)
        wr=np.minimum(rr+1,(ry+1)*sy)-rr;wc=np.minimum(cc+1,(cx+1)*sx)-cc
        for yi,yw in ((ry,wr/sy),(np.minimum(ry+1,shape[0]-1),(1-wr)/sy)):
            if not np.any(yw):continue
            for xi,xw in ((cx,wc/sx),(np.minimum(cx+1,shape[1]-1),(1-wc)/sx)):
                if np.any(xw):np.add.at(out,(yi[:,None],xi[None,:]),data*yw[:,None]*xw[None,:])
    return out.astype(np.float32)


class SourceHeatmap(ClusterMapPlotter):
    """Opt-in source heatmap; bounded unclustered path, preflighted legacy fallback.

    Uses existing HeatmapConfig names (row_cluster/col_cluster), not R aliases.
    Whole-memory clustering keeps original algorithms and needs a permitted
    max_clustering_bytes workspace. Simple indexed annotations stay lazy;
    data-dependent annotations, splits and legacy style use that same preflight.
    Input source must remain open/stable until the last render.
    Use ``rasterized`` and ``raster_resize_mat`` to override automatic raster
    selection and numeric reduction, respectively.
    ``raster_resize_mat=None`` selects area-weighted means when shrinking eligible
    rasters with at least 1,000,000 cells. Pass ``'area'`` to select this method
    explicitly, ``True`` for disjoint block means, or ``False`` for centre sampling.
    """
    def __init__(self,source,*,row_order=None,column_order=None,workspace_bytes=64*1024**2,
                 max_clustering_bytes=None,height_mm=None,config=None,raster_resize_mat=None,**kwargs):
        if not isinstance(source,MatrixSource):raise TypeError('source must be a MatrixSource; use as_matrix_source or H5Data.matrix_source')
        if source.dtype!=np.dtype('float32'):raise ValueError('SourceHeatmap requires float32 blocks; explicitly select dtype=float32 for rendering, or use float64 sources for aggregate_groups')
        from .r_raster import extract as extract_raster_controls, validate_resolved
        extract_raster_controls(self, kwargs, raster_resize_mat, config=config)
        allowed={f.name for f in fields(HeatmapConfig)}|{'df_filter','annotations','row_cluster_map','col_cluster_map','cell_fun','layer_fun'}
        if set(kwargs)-allowed:raise TypeError('unsupported SourceHeatmap options: '+', '.join(sorted(set(kwargs)-allowed)))
        if max_clustering_bytes is None:max_clustering_bytes=config.max_clustering_bytes if config is not None else 256*1024**2
        self.workspace_bytes=_budget(workspace_bytes,'workspace_bytes')
        self._source_tile_edge=min(1024,max(1,int(np.sqrt(self.workspace_bytes//8))))
        self.source_clustering_bytes=_budget(max_clustering_bytes,'max_clustering_bytes')
        rr=positions(row_order,source.shape[0]);cc=positions(column_order,source.shape[1])
        if len(rr)!=source.shape[0] or len(cc)!=source.shape[1] or len(np.unique(rr))!=len(rr) or len(np.unique(cc))!=len(cc):raise ValueError('orders must be complete zero-based permutations')
        if row_order is not None:kwargs['row_cluster']=False
        if column_order is not None:kwargs['col_cluster']=False
        self._input_source=source
        self._source_order_axes = frozenset(
            axis for axis, order in (('row', row_order), ('col', column_order)) if order is not None
        )
        self._source_rows=rr;self._source_columns=cc;self._source=source.subset(rr,cc)
        self._source_options=dict(kwargs);self._source_config=config
        super().__init__(df=self._source,config=config,**kwargs)
        validate_resolved(self)
        if height_mm is not None:
            if not np.isscalar(height_mm) or not np.isfinite(height_mm) or height_mm<=0:raise ValueError('height_mm must be positive finite')
            if self._visual_options.get('output_width') is not None:raise ValueError('height_mm requires width_mm instead of output_width')
            self._shared_body=(self._appearance.mm(self._appearance.body_width_mm),self._appearance.mm(height_mm))
        self.memory_report={'input_kind':source.kind,'block_bytes':source.block_bytes,'workspace_bytes':self.workspace_bytes,'max_clustering_bytes':self.source_clustering_bytes,'path':None,'max_read_cells':0,'storage_io':source.io_report}
    def __deepcopy__(self,memo):
        raise TypeError('source-backed plots share external data; use MatrixSource.subset() and a new SourceHeatmap instead of independent copy/resize/composition operations')

    def _compute_clustering(self):
        if self._matrix_sorted is not None:return
        source=self._source;source._ensure_open()
        if self.df_filter is not None:
            rows=np.flatnonzero(source.index.str.strip().isin(self.df_filter))
            if not len(rows):raise ValueError('No valid rows after source row-ID filtering')
            source=source.subset(rows,None);self._source_rows=self._source_rows[rows]
            self._source=source;self.df_filter=None
        nr,nc=source.shape
        reasons=[]
        if self.row_cluster or self.col_cluster:reasons.append('clustering')
        if self.style=='legacy':reasons.append('legacy style')
        if self.row_split is not None or self.col_split is not None or self.row_cluster_map is not None or self.col_cluster_map is not None:reasons.append('split/order groups')
        if any(h.df is None for h in self.all_annotations):reasons.append('data-dependent annotations')
        layer_callback=self._visual_options.get('layer_fun') is not None
        if layer_callback:reasons.append('layer_fun callback coordinates')
        if reasons:
            pairs=(nr*(nr-1)//2 if self.row_cluster else 0)+(nc*(nc-1)//2 if self.col_cluster else 0)
            estimate=(80 if layer_callback else 64)*nr*nc+24*pairs+128*(nr+nc)
            if estimate>self.source_clustering_bytes:raise MemoryError(f'{", ".join(reasons)} full-memory workspace estimate {estimate:,} exceeds max_clustering_bytes={self.source_clustering_bytes:,}; explicitly disable row_cluster/col_cluster or reduce/subset the source, supply simpler tracks, or raise the budget')
            frame=np.empty(source.shape,dtype=np.float32)
            for r,c,data in source.blocks():frame[r:r+len(data),c:c+data.shape[1]]=data
            self.raw_matrix=pd.DataFrame(frame,index=source.index,columns=source.columns)
            self.memory_report.update(path='preflighted original dense engine',estimated_workspace_bytes=estimate)
            super()._compute_clustering();self.memory_report['max_read_cells']=self._input_source.max_read_cells
            self._source_rows=self._source_rows[source.index.get_indexer(self.row_names)]
            self._source_columns=self._source_columns[source.columns.get_indexer(self.col_names)]
            return
        if self.z_score and nc>source.max_block_cells:
            raise MemoryError(f'exact legacy z-score reductions require one complete row: raise block_bytes to at least {32*nc:,}, subset columns or explicitly use z_score=False')
        axis_bytes=128*(nr+nc);hist_bytes=2*1024**2
        target=(int(np.ceil(nr/self.row_compression)),int(np.ceil(nc/self.col_compression)))
        compression=self.row_compression>1 or self.col_compression>1
        required=axis_bytes+hist_bytes+(24*target[0]*target[1] if compression else 0)
        if required>self.workspace_bytes:raise MemoryError(f'axis/statistics/compressed display workspace estimate {required:,} exceeds workspace_bytes={self.workspace_bytes:,}; reduce/subset or raise workspace')
        keep_r=np.zeros(source.shape[0],dtype=bool);keep_c=np.zeros(source.shape[1],dtype=bool)
        nonzero=0
        for r,c,data in source.blocks():
            if np.isinf(data).any():raise ValueError('source values must be finite float32 or NaN; infinities/overflow require explicit preprocessing')
            valid=~np.isnan(data);keep_r[r:r+len(data)]|=valid.any(axis=1);keep_c[c:c+data.shape[1]]|=valid.any(axis=0)
            nonzero+=int(np.count_nonzero(np.where(valid,data,0)))
        if not keep_r.any() or not keep_c.any():raise ValueError('No valid numeric data in source')
        self._source_rows=self._source_rows[keep_r];self._source_columns=self._source_columns[keep_c]
        source=source.subset(np.flatnonzero(keep_r),np.flatnonzero(keep_c));nr,nc=source.shape
        use_sp=self.use_sparse if self.use_sparse is not None else 1-nonzero/(nr*nc)>.5
        if not self.z_score:
            means=np.zeros(nr,dtype=np.float32);stds=np.ones(nr,dtype=np.float32)
        elif nc<=source.max_block_cells:
            means=np.empty(nr,dtype=np.float32);stds=np.empty(nr,dtype=np.float32)
            # Preserve the original float32 reduction order exactly whenever
            # complete rows fit a bounded read, including its cancellation rules.
            import bottleneck as bn
            from scipy import sparse
            step=max(1,source.max_block_cells//nc)
            for start in range(0,nr,step):
                data=source.read(slice(start,min(nr,start+step)),None);data[np.isnan(data)]=0
                if use_sp:
                    sp=sparse.csr_matrix(data);mu=np.asarray(sp.mean(axis=1),dtype=np.float32).ravel()
                    sq=sp.copy();sq.data**=2
                    second=np.asarray(sq.mean(axis=1),dtype=np.float32).ravel()
                    sigma=np.sqrt(np.maximum(second-mu**2,np.float32(1e-10)))
                else:
                    mu=bn.nanmean(data,axis=1).astype(np.float32)
                    sigma=bn.nanstd(data,axis=1,ddof=1).astype(np.float32)
                means[start:start+len(data)]=mu;stds[start:start+len(data)]=sigma
        stds[stds==0]=1
        self._source=source
        raw=_SourceArray(source,workspace_bytes=self.workspace_bytes)
        values=_SourceArray(source,means if self.z_score else None,stds if self.z_score else None,workspace_bytes=self.workspace_bytes)
        if self.z_score or (use_sp and (self.vmin is None or self.vmax is None)):
            p=self.z_clip_percentile
            if not 0<=p<=50:raise ValueError('bounded source z_clip_percentile must be between0 and50')
            lo,hi=_percentiles(values,[p,100-p])
        elif self.vmin is not None and self.vmax is not None:lo,hi=float(self.vmin),float(self.vmax)
        else:
            lo=np.inf;hi=-np.inf
            for _,_,data in values.blocks():lo=min(lo,float(data.min()));hi=max(hi,float(data.max()))
        self.vmin,self.vmax=lo,hi;self._limit=max(abs(lo),abs(hi))
        if self.z_score:
            values.clip=(-self._limit,self._limit)
            if self.symmetric:self._limit=self._limit or 1;self.vmin=-self._limit;self.vmax=self._limit
        elif use_sp or (self._visual_options.get('vmin') is not None and self._visual_options.get('vmax') is not None):values.clip=(lo,hi)
        if self.reverse_columns:
            reverse=np.arange(nc-1,-1,-1);source=source.subset(None,reverse);self._source_columns=self._source_columns[reverse]
            raw=_SourceArray(source,workspace_bytes=self.workspace_bytes)
            values=_SourceArray(source,values.means,values.stds,values.clip,self.workspace_bytes)
            self._source=source
            self._display_order_steps = {'col': [{'method': 'reverse_columns', 'backend': 'native'}]}
        self.row_names=source.index.to_numpy();self.col_names=source.columns.to_numpy()
        self._dendrogram_source_row_ids=tuple(self.row_names);self._dendrogram_source_column_ids=tuple(self.col_names)
        self._row_order=np.arange(nr);self._col_order=np.arange(nc)
        self._row_cluster_labels=np.full(nr,'',dtype=object);self._col_cluster_labels=np.full(nc,'',dtype=object)
        self._raw_numeric=raw
        if compression:
            target=(int(np.ceil(nr/self.row_compression)),int(np.ceil(nc/self.col_compression)))
            self._matrix_sorted=_area(values,target);self._matrix_raw_sorted=_area(raw,target)
            ri=np.linspace(0,nr-1,target[0]).astype(int);ci=np.linspace(0,nc-1,target[1]).astype(int)
            self.row_names=self.row_names[ri];self.col_names=self.col_names[ci]
            self._source_rows=self._source_rows[ri];self._source_columns=self._source_columns[ci]
            self._row_order=np.arange(target[0]);self._col_order=np.arange(target[1])
            self._row_cluster_labels=self._row_cluster_labels[ri];self._col_cluster_labels=self._col_cluster_labels[ci]
        else:self._matrix_sorted=values;self._matrix_raw_sorted=raw
        self.memory_report.update(path='bounded source',estimated_workspace_bytes=required,zero_fraction=1-nonzero/(nr*nc),use_sparse_statistics=bool(use_sp),max_read_cells=self._input_source.max_read_cells)


__all__=['SourceHeatmap']
