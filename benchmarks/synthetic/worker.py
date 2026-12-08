"""Fresh worker. Timing ends at closed PNG, before numerical/output auditing."""
import time
START=time.perf_counter()
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from benchmarks.synthetic import adapters
from benchmarks.synthetic.data import (
    COMMON_MEAN_TASKS, COMMON_ORDER_TASKS, NATIVE_MEAN_TASKS, NATIVE_ORDER_TASKS, NATIVE_TASKS,
    finite_overview, matrix_digest, mean_orders, overview,
)


def execute(c):
    engine=c['engine'];out=Path(c['run_dir']);result={}
    t=time.perf_counter()
    if engine=='tilesig':
        import tilesig as package
        import cv2
        cv2.setNumThreads(c['threads'])
    else:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import PyComplexHeatmap as package
    result.update(import_s=time.perf_counter()-t,library_version=package.__version__)
    task = c['task']
    output_format = c.get('output_format', 'png')
    shared = c['profile'] == 'matrix_options'
    clustering_only = c['mode'] == 'clustering_only'
    (out/'phase.json').write_text(json.dumps({'phase':'read','time':time.time()}))
    read_start = time.perf_counter()
    x=np.fromfile(c['input_path'],dtype='<f4' if c['requested_dtype']=='float32' else '<f8').reshape(c['shape'],order='F').copy(order='C')
    result['read_s'] = time.perf_counter() - read_start
    if not clustering_only:
        (out/'phase.json').write_text(json.dumps({'phase':'render','time':time.time()}))
    loaded = time.perf_counter()
    orders = None
    if shared:
        result.update(ordering_s=0., block_mean_s=0.)
        if task in COMMON_ORDER_TASKS:
            orders = mean_orders(x)
            x = x[np.ix_(*orders)]
            result['ordering_s'] = time.perf_counter() - loaded
        if task in COMMON_MEAN_TASKS:
            mean_start = time.perf_counter()
            x = finite_overview(x, c['body_px'][::-1])
            result['block_mean_s'] = time.perf_counter() - mean_start
    elif task=='common_mean_overview':
        x=overview(x,c['body_px'][::-1])
    draw_start = time.perf_counter()
    result['transform_s'] = draw_start - loaded
    if clustering_only:
        import scipy.cluster.hierarchy as sch
        import pandas as pd
        matrix=x if c['cluster_axis']=='rows' else x.T
        (out/'phase.json').write_text(json.dumps({'phase':'clustering','time':time.time()}))
        t=time.perf_counter()
        if engine=='tilesig':
            tree=package.run_algorithm(pd.DataFrame(matrix),'complete',parameters={'n_clusters':1}).linkage
        else:
            tree=package.clustermap.DendrogramPlotter(pd.DataFrame(matrix),method='complete',metric='euclidean').linkage
        result['clustering_s']=time.perf_counter()-t
        (out/'phase.json').write_text(json.dumps({'phase':'validation','time':time.time()}))
        reference=sch.linkage(matrix.astype(np.float64),method='complete',metric='euclidean')
        if not np.allclose(sch.cophenet(tree),sch.cophenet(reference),rtol=1e-5,atol=1e-6):raise ValueError('clustering hierarchy mismatch')
        np.save(out/'linkage.npy',tree)
        result.update(numeric_pass=True,order_pass=True)
    else:
        target = out / f'output.{output_format}'
        if engine=='tilesig':
            plot=adapters.native(x,c)
            plot.save(target)
            closed = time.perf_counter()
            layout=plot._last_layout
            result['canvas_px']=[int(layout['full_w']),int(layout['full_h'])]
            result['body_bbox_px']=[float(layout[k]) for k in ('heatmap_x','heatmap_y','heatmap_w','heatmap_h')]
            result['opencv_threads']=cv2.getNumThreads()
        else:
            fig,plot=adapters.pycomplex(x,c)
            png_options = {'pil_kwargs': {'compress_level': c['png_compression']}} if output_format == 'png' else {}
            # savefig forces drawing and closes the encoded file before return.
            fig.savefig(target, dpi=c['dpi'], bbox_inches=None, facecolor='white', **png_options)
            closed = time.perf_counter()
            result['canvas_px']=list(fig.canvas.get_width_height())
            b=plot.heatmap_axes[0,0].get_window_extent()
            result['body_bbox_px']=[b.x0,c['canvas_px'][1]-b.y1,b.width,b.height]
        result[f'render_{output_format}_s'] = closed - draw_start
        result[f'loaded_to_{output_format}_s'] = closed - loaded
        result[f'read_to_{output_format}_s'] = result['read_s'] + (closed - loaded)
        result[f'script_start_to_{output_format}_s'] = closed - START
        (out/'phase.json').write_text(json.dumps({'phase':'validation','time':time.time()}))
        if engine=='tilesig':
            rr=np.asarray(plot._row_order);cc=np.asarray(plot._col_order)
            if task in NATIVE_TASKS:
                from tilesig.r_raster import resolved_reducer

                ordered = task in NATIVE_ORDER_TASKS
                mean = task in NATIVE_MEAN_TASKS
                decision = plot.render_report.get('diagonal_order', {})
                if ordered and not (decision.get('method') == 'angular' and decision.get('applied')):
                    raise ValueError('requested angular ordering did not change the display order')
                if not ordered and decision:
                    raise ValueError('angular ordering was active in a control case')
                if resolved_reducer(plot) is not mean:
                    raise ValueError('native block-mean setting mismatch')
                if mean and not any(n > limit for n, limit in zip(x.shape, c['body_px'][::-1])):
                    raise ValueError('native block-mean case did not shrink either axis')
                result.update(native_ordering=ordered, native_block_mean=mean)
                if ordered:
                    orders = (rr, cc)
                    if not all(np.array_equal(np.sort(order), np.arange(n)) for order, n in zip(orders, x.shape)):
                        raise ValueError('native display does not use a complete axis permutation')
            for i in range(0,len(x),64):
                actual=np.asarray(plot._matrix_raw_sorted[i:i+64,:])
                expected = x[np.ix_(rr[i:i+64], cc)] if task in NATIVE_ORDER_TASKS else x[i:i+64]
                if not np.allclose(actual,expected,rtol=1e-6,atol=1e-7,equal_nan=True):raise ValueError('native raw matrix mismatch')
            result['render_report']=plot.render_report
        else:
            rr=np.concatenate(plot.row_order);cc=np.concatenate(plot.col_order)
            if not np.allclose(plot.data2d.to_numpy(),x,rtol=0,atol=0,equal_nan=True):raise ValueError('PyComplexHeatmap matrix mismatch')
            plt.close(fig)
        if task not in NATIVE_ORDER_TASKS and (not np.array_equal(rr,np.arange(x.shape[0])) or not np.array_equal(cc,np.arange(x.shape[1]))):
            raise ValueError('row/column order changed')
        if orders is not None:
            np.concatenate(orders).astype('<i4').tofile(out/'source_order.i32')
        if shared:
            result['effective_input_sha256'] = matrix_digest(x)
        result.update(numeric_pass=True,order_pass=True)
    result.update(effective_shape=list(x.shape), zero_fraction=float(np.mean(x == 0)),
                  effective_dtype='float32' if engine=='tilesig' else str(x.dtype))
    from threadpoolctl import threadpool_info
    result['threadpools']=threadpool_info()
    return result


if __name__=='__main__':
    cfg=json.loads(Path(sys.argv[1]).read_text());out=Path(cfg['run_dir'])
    try:
        r=execute(cfg);r['status']='success'
    except Exception as exc:
        import traceback
        traceback.print_exc()
        r={'status':'missing_dependency' if isinstance(exc,ModuleNotFoundError) else 'validation_failed' if isinstance(exc,ValueError) else 'error',
           'error':str(exc)}
    (out/'worker.json').write_text(json.dumps(r,indent=2)+'\n')
