"""Draw one already prepared fetal GeneScore split matrix."""

import json
from pathlib import Path
import sys
import time

import numpy as np


def tilesig_png(matrix, request):
    import cv2
    import pandas as pd
    import tilesig as ts

    cv2.setNumThreads(request['threads'])
    dpi = request['dpi']
    axes = [np.arange(n).astype(str) for n in matrix.shape]
    row_labels = np.repeat(np.arange(len(request['row_counts'])), request['row_counts'])
    col_labels = np.repeat(np.arange(len(request['col_counts'])), request['col_counts'])
    low, high = request['limits']
    heatmap = ts.Heatmap(
        pd.DataFrame(matrix, index=axes[0], columns=axes[1], copy=False),
        row_split=pd.Series(pd.Categorical(row_labels, ordered=True), index=axes[0]),
        column_split=pd.Series(pd.Categorical(col_labels, ordered=True), index=axes[1]),
        ordering=None, row_cluster=False, col_cluster=False, row_dendro=False, col_dendro=False,
        row_title='', column_title='', show_cluster_labels=False,
        show_rownames=False, show_colnames=False, show_heatmap_legend=False,
        render_backend='cpu_tiled', use_gpu=False, use_sparse=False, z_score=False,
        rasterized=True, raster_resize_mat=False, cluster_border_width=0,
        row_split_gap=request['gap_px'] / 10, col_split_gap=request['gap_px'] / 10,
        dpi=dpi, width_mm=request['width'] * 25.4 / dpi, height=request['height'] * 25.4 / dpi,
        vmin=low, vmax=high,
        col=ts.colorRamp2([low, 0, high], ['#2166ac', '#ffffff', '#b2182b'], space='sRGB'),
    )
    heatmap.save(request['output_path'])
    closed_time = time.perf_counter()
    layout = heatmap._last_layout
    geometry = [float(layout['heatmap_' + suffix]) for suffix in ('x', 'y', 'w', 'h')]

    def valid(actual_order, breaks, counts):
        expected_breaks = np.cumsum(counts)[:-1]
        return bool(np.array_equal(actual_order, np.arange(sum(counts)))
                    and np.array_equal(breaks, expected_breaks))

    return {
        'closed_time': closed_time,
        'body_bbox_px': geometry,
        'row_order_ok': valid(heatmap._row_order, heatmap.row_breaks, request['row_counts']),
        'col_order_ok': valid(heatmap._col_order, heatmap.col_breaks, request['col_counts']),
    }


def execute(request, directory):
    if request['engine'] == 'tilesig':
        import cv2
        import pandas
        import tilesig
        version = tilesig.__version__
        render = tilesig_png
    else:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot
        import PyComplexHeatmap
        from benchmarks.real_split.pycomplex import render
        version = PyComplexHeatmap.__version__

    (directory / 'phase.json').write_text('{"phase":"read"}\n')
    start = time.perf_counter()
    matrix = np.fromfile(request['source_path'], dtype='<f4').reshape(request['rows'], request['columns'])
    read_end = time.perf_counter()
    result = render(matrix, request)
    closed = result.pop('closed_time')
    return dict(result, library_version=version, read_s=read_end - start,
                render_png_s=closed - read_end, read_to_png_s=closed - start)


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    config = json.loads((directory / 'request.json').read_text())
    print(json.dumps(execute(config, directory)), flush=True)
