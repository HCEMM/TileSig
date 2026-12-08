"""Explicit retained numeric state written to NPY in bounded Cartesian tiles."""
import numpy as np
from scipy import sparse


class _DotChannel:
    def __init__(self, plot, grid, dtype):
        self.plot = plot
        self.grid = grid
        self.dtype = np.dtype(dtype)
        self.shape = plot._matrix_sorted.shape

    def __getitem__(self,key):
        rr,cc=key
        return self.grid.loc[self.plot.row_names[rr],self.plot.col_names[cc]].to_numpy(dtype=self.dtype)


def payloads(view,source):
    values=[('retained_numeric',source._raw_numeric),('display_values',view._matrix_sorted)]
    mask = getattr(view, '_cell_mask', None)
    if mask is not None:
        values.append(('cell_display_states', mask.displayed(view)))
    if getattr(view,'_dot_heatmap',False):
        values.append(('dot_sizes', _DotChannel(view, view.size_values, 'float64')))
        if view._dot_category_ids is not None:
            values.append(('dot_category_ids', _DotChannel(view, view._dot_category_ids, 'int32')))
    return values


def preflight_data(views,sources,max_bytes):
    payload=0;count=0
    for view,source in zip(views,sources):
        for _,values in payloads(view,source):
            dtype=np.dtype(values.dtype)
            if dtype.kind not in 'biuf':raise ValueError('bundle data must be real numeric, never object/pickle arrays')
            payload+=int(values.shape[0])*int(values.shape[1])*dtype.itemsize;count+=1
    # Includes output, conservative copy/tile allowance and NPY headers.
    required=2*payload+4096*count
    if required>max_bytes:raise MemoryError(f'retained numeric estimate {required:,} exceeds max_data_bytes={max_bytes:,}')
    return {'payload_bytes':payload,'estimated_workspace_bytes':required,'max_data_bytes':max_bytes}


def early_preflight(sources,max_bytes):
    # Conservative unprepared shape bound, before source reads. Cleaning may
    # later reduce it, so callers can prepare/subset first for a tighter bound.
    required=0
    for source in sources:
        if hasattr(source,'_matrix_sorted') and source._matrix_sorted is not None:
            required+=preflight_data([source],[source],max_bytes)['estimated_workspace_bytes']
            continue
        if not hasattr(source,'df'):continue
        n,d=source.df.shape;dot=getattr(source,'_dot_heatmap',False)
        required+=int(n)*int(d)*(32 if dot else 16)+(12288 if dot else 8192)
        if dot and source._dot_category_ids is not None:
            required += int(n) * int(d) * 8 + 4096
        if getattr(source, '_cell_mask', None) is not None:
            required += int(n) * int(d) * 2 + 4096
    if required>max_bytes:raise MemoryError(f'unprepared numeric shape estimate {required:,} exceeds max_data_bytes={max_bytes:,}; subset or prepare first for a tighter bound')


def write_data(directory,view,source,max_bytes):
    data_dir=directory/'data';data_dir.mkdir()
    for name,values in payloads(view,source):
        cells=min(65536,max(1,max_bytes//64))
        backing=getattr(values,'source',None)
        if backing is not None:cells=min(cells,backing.max_block_cells)
        nr,nc=values.shape;width=max(1,min(nc,cells,1024));height=max(1,min(nr,256,cells//width))
        out=np.lib.format.open_memmap(data_dir/(name+'.npy'),mode='w+',dtype=values.dtype,shape=values.shape)
        try:
            for r in range(0,nr,height):
                for c in range(0,nc,width):
                    block=values[r:min(nr,r+height),c:min(nc,c+width)]
                    if sparse.issparse(block):block=block.toarray()
                    out[r:r+block.shape[0],c:c+block.shape[1]]=block
            out.flush()
        finally:out._mmap.close()
