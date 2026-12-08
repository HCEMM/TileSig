"""Draw a shared, preprocessed split matrix with PyComplexHeatmap."""

from time import perf_counter

import numpy as np


def _matches_order(groups, counts):
    if len(groups) != len(counts):
        return False
    start = 0
    for indices, count in zip(groups, counts):
        stop = start + count
        if not np.array_equal(indices, np.arange(start, stop)):
            return False
        start = stop
    return True


def render(matrix, cfg):
    import pandas as pd
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.figure import Figure
    from PyComplexHeatmap import ClusterMapPlotter

    row_counts = cfg['row_counts']
    col_counts = cfg['col_counts']
    width, height, dpi = cfg['width'], cfg['height'], cfg['dpi']
    if (sum(row_counts), sum(col_counts)) != matrix.shape:
        raise ValueError('Split counts must cover the rendered matrix')
    gap_px = cfg.get('gap_px', 2)
    if width <= gap_px * (len(col_counts) - 1) or height <= gap_px * (len(row_counts) - 1):
        raise ValueError('Canvas must have room for the split gaps and heatmap body')
    gap_mm = gap_px * 25.4 / dpi
    values = pd.DataFrame(matrix, copy=False)
    row_groups = list(range(len(row_counts)))
    col_groups = list(range(len(col_counts)))
    row_split = pd.Series(np.repeat(row_groups, row_counts), index=values.index, name='row_group')
    col_split = pd.Series(np.repeat(col_groups, col_counts), index=values.columns, name='col_group')

    # Preserve an exact integer pixel canvas despite roundoff in inches.
    figure = Figure(figsize=np.nextafter([width / dpi, height / dpi], np.inf), dpi=dpi)
    FigureCanvasAgg(figure)
    figure.subplots_adjust(left=0, right=1, bottom=0, top=1, wspace=0, hspace=0)
    ax = figure.add_subplot(111)
    cmap = LinearSegmentedColormap.from_list('shared', ['#2166ac', '#ffffff', '#b2182b'], N=257)
    vmin, vmax = cfg['limits']
    plotter = ClusterMapPlotter(
        values,
        plot=False,
        row_split=row_split,
        col_split=col_split,
        row_split_order=row_groups,
        col_split_order=col_groups,
        row_split_gap=gap_mm,
        col_split_gap=gap_mm,
        row_cluster=False,
        col_cluster=False,
        row_dendrogram=False,
        col_dendrogram=False,
        show_rownames=False,
        show_colnames=False,
        xticklabels=False,
        yticklabels=False,
        vmin=vmin,
        vmax=vmax,
        cmap=cmap,
        rasterized=True,
        subplot_gap=0,
        legend=False,
        verbose=0,
    )
    plotter.plot(ax=ax)
    figure.savefig(cfg['output_path'], dpi=dpi, facecolor='white', format='png')
    closed_time = perf_counter()
    return {
        'row_order_ok': _matches_order(plotter.row_order, row_counts),
        'col_order_ok': _matches_order(plotter.col_order, col_counts),
        'body_bbox_px': [0, 0, width, height],
        'closed_time': closed_time,
    }
