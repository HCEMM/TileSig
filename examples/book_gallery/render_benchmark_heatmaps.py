"""Render the four archived fetal-lung fixtures with current TileSig defaults.

Run from a checkout with the archived matrices, metadata and within-group orders:
  python examples/book_gallery/render_benchmark_heatmaps.py --columns 2400
This refreshes the previews only. The gallery download excludes the large inputs.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
os.environ.setdefault('OMP_NUM_THREADS', '2')

import cv2
import numpy as np
import pandas as pd
from PIL import Image

import tilesig as ts
from tilesig import r_raster
from tilesig.name_layout import envelope


RESOLUTIONS = (2400, 10000, 50000, 71752)
COLOR_LIMITS = (-1.5, 1.5)
COLOR_ANCHORS = (-1.5, 0, 1.5)
COLORS = ('#0000FF', '#FFFFFF', '#FF0000')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024**2), b''):
            digest.update(block)
    return digest.hexdigest()


def save_checked_block_means(plot, path):
    # Observe the default native raster reducer and independently check an
    # output bin in each reduction tile against the bounded source rectangle.
    reduce_region = r_raster.reduce_region
    checked_regions = set()

    def checked_reduction(values, r0, r1, c0, c1, nr, nc, reducer, **options):
        result = reduce_region(values, r0, r1, c0, c1, nr, nc, reducer, **options)
        assert reducer is True
        row, col = options['out_rows'][0], options['out_columns'][0]
        ra = r0 + (row * (r1 - r0) + nr - 1) // nr
        rb = r0 + ((row + 1) * (r1 - r0) + nr - 1) // nr
        ca = c0 + (col * (c1 - c0) + nc - 1) // nc
        cb = c0 + ((col + 1) * (c1 - c0) + nc - 1) // nc
        mean = np.nanmean(values[ra:rb, ca:cb], dtype=np.float64)
        np.testing.assert_allclose(result[0, 0], mean, rtol=1e-13, atol=1e-13)
        checked_regions.add((r0, r1, c0, c1))
        return result

    assert r_raster.resolved_reducer(plot) is True
    with patch.object(r_raster, 'reduce_region', checked_reduction):
        plot.save(path)
    assert checked_regions
    return len(checked_regions)


def check_figure(plot, path, row_order, row_bounds, col_bounds):
    layout = plot._last_layout
    labels = [node for node in layout['title_nodes'] if node['component'] == 'row_title']
    assert [node['text'] for node in labels] == row_order
    checks = []
    for node, (begin, end) in zip(labels, row_bounds):
        box = envelope(node, plot._appearance.font_family)
        gap = np.searchsorted(plot.row_breaks, begin, side='right') * plot.row_gap_pixels
        origin = layout['heatmap_y'] + begin * layout['cell_h'] + gap
        limit = origin + (end - begin) * layout['cell_h']
        assert node['rotation'] == 0 and node['text'] == node['full_text']
        assert box[1] >= origin and box[3] <= limit, (node['text'], box, origin, limit)
        checks.append(dict(label=node['text'], fontsize_pt=6, complete=True, fits_slice=True))
    assert plot.cluster_border_width > 0 and not plot.heatmap_element_border
    assert all(track.border and not track.element_border for track in plot.all_annotations)

    # The top centre of each visible split block must have a black outline.
    with Image.open(path) as image:
        pixels = np.asarray(image.convert('RGB'))
    borders = 0
    for rb, _ in row_bounds:
        row_gap = np.searchsorted(plot.row_breaks, rb, side='right') * plot.row_gap_pixels
        y = round(layout['heatmap_y'] + rb * layout['cell_h'] + row_gap)
        for cb, ce in col_bounds:
            col_gap = np.searchsorted(plot.col_breaks, cb, side='right') * plot.col_gap_pixels
            x = round(layout['heatmap_x'] + (cb + ce) / 2 * layout['cell_w'] + col_gap)
            assert np.any(np.all(pixels[max(0, y - 2):y + 3, max(0, x - 2):x + 3] < 80, axis=2)), (rb, cb)
            borders += 1
    return checks, borders


def check_values(plot, matrix):
    rows, cols = matrix.shape
    rr, cc = np.asarray(plot._row_order), np.asarray(plot._col_order)
    assert np.array_equal(np.sort(rr), np.arange(rows))
    assert np.array_equal(np.sort(cc), np.arange(cols))
    for r0 in range(0, rows, 64):
        for c0 in range(0, cols, 4096):
            expected = matrix[np.ix_(rr[r0:r0 + 64], cc[c0:c0 + 4096])]
            source = plot._matrix_raw_sorted[r0:r0 + 64, c0:c0 + 4096]
            display = plot._matrix_sorted[r0:r0 + 64, c0:c0 + 4096]
            assert np.array_equal(source, expected)
            assert np.array_equal(display, np.clip(expected, *COLOR_LIMITS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--columns', required=True, type=int, choices=RESOLUTIONS)
    parser.add_argument('--fixtures', type=Path, default=Path('validation/fetal_grid_2026-11-11'))
    parser.add_argument('--orders', type=Path, default=Path('validation/fetal_grid_optimized_2026-11-11/runs'))
    parser.add_argument('--output', type=Path, default=Path('docs/book_gallery_en/benchmark'))
    args = parser.parse_args()
    n = args.columns
    args.output.mkdir(parents=True, exist_ok=True)
    meta_path = args.fixtures / f'meta-{n}.json'
    matrix_path = args.fixtures / f'matrix-{n}.npy'
    order_path = args.orders / str(n) / 'scored-1-native_tiled/order.json'
    meta = json.loads(meta_path.read_text())
    order = np.asarray(json.loads(order_path.read_text()), dtype=int)
    assert np.array_equal(np.sort(order), np.arange(10000))
    matrix_hash = sha256(matrix_path)
    assert matrix_hash == meta['matrix_sha256']
    raw = np.load(matrix_path, mmap_mode='r')
    assert raw.shape == (10000, n) and raw.dtype == np.float32

    # Retain the frozen Ward order within rows of each supplied group. TileSig
    # chooses the displayed order of the row and column groups from this input.
    if np.array_equal(order, np.arange(len(order))):
        matrix = raw
    else:
        matrix = raw[order]
    frame = pd.DataFrame(matrix, index=[meta['gene_names'][i] for i in order],
                         columns=[f'bin{i}' for i in range(n)], copy=False)
    gene_labels = np.asarray(meta['row_leiden'])
    gene_levels = [f'L{value}' for value in sorted(set(gene_labels))]
    rows = pd.Series(pd.Categorical([f'L{value}' for value in gene_labels[order]], categories=gene_levels,
                                    ordered=True), index=frame.index)
    cols = pd.Series(pd.Categorical(meta['column_class'], categories=meta['classes'], ordered=True),
                     index=frame.columns)
    top = ts.HeatmapAnnotation(df=pd.DataFrame({'Cell class': cols}), col={'Cell class': meta['palette']},
                               simple_anno_size=3, border=True)
    left = ts.rowAnnotation(df=pd.DataFrame({'Gene Leiden': rows}),
                            col={'Gene Leiden': {f'L{k}': v for k, v in meta['row_palette'].items()}},
                            simple_anno_size=3, border=True)
    cv2.setNumThreads(2)
    subtitle = f'{n:,} individual cells' if n == 71752 else f'{n:,} mean-bin columns'
    # Reproduce the archived BlockMean exports with current TileSig versions.
    plot = ts.Heatmap(frame, render_backend='cpu_tiled', raster_resize_mat=True,
                      col=ts.colorRamp2(COLOR_ANCHORS, COLORS, space='RGB'),
                      top_annotation=top, left_annotation=left, row_split=rows, column_split=cols,
                      row_cluster=False, col_cluster=False, row_dendro=False, col_dendro=False,
                      z_score=False, use_gpu=False, width_mm=290, height_mm=230, dpi=160,
                      show_rownames=False, show_colnames=False, vmin=COLOR_LIMITS[0], vmax=COLOR_LIMITS[1],
                      symmetric=True, row_split_gap=.6, col_split_gap=.6,
                      heatmap_name='Gene z-score',
                      column_title='Fetal lung | 10,000 variable genes | ' + subtitle,
                      row_title_gp={'fontsize': 6}, row_title_rot=0,
                      cluster_border_width=.75 * 160 / 72, heatmap_element_border=False)
    path = args.output / f'heatmap_{n}.png'
    reduced_slices = save_checked_block_means(plot, path)

    ordering = plot.render_report['diagonal_order']
    assert ordering['applied'] and len(ordering['matched_blocks']) == min(len(gene_levels), len(meta['classes']))
    row_bounds = plot._get_bounds(len(rows), plot.row_breaks)
    col_bounds = plot._get_bounds(len(cols), plot.col_breaks)
    row_order = [rows.iloc[plot._row_order[begin]] for begin, _ in row_bounds]
    col_order = [cols.iloc[plot._col_order[begin]] for begin, _ in col_bounds]
    assert set(row_order) == set(gene_levels) and set(col_order) == set(meta['classes'])
    assert row_order[:len(col_order)] == [pair['row'] for pair in ordering['matched_blocks']]
    assert col_order == [pair['column'] for pair in ordering['matched_blocks']]
    for labels, permutation, bounds in ((rows, plot._row_order, row_bounds), (cols, plot._col_order, col_bounds)):
        for begin, end in bounds:
            group_indices = permutation[begin:end]
            expected = np.flatnonzero(labels == labels.iloc[group_indices[0]])
            np.testing.assert_array_equal(group_indices, expected)
    assert reduced_slices == len(row_bounds) * len(col_bounds)
    label_checks, border_checks = check_figure(plot, path, row_order, row_bounds, col_bounds)
    check_values(plot, matrix)

    report = dict(columns=n, genes=len(rows), source='archived fetal-lung benchmark fixtures',
                  synthetic=False, aggregation_recomputed=False, zscore_recomputed=False,
                  clustering_recomputed=False, benchmark_rerun=False,
                  matrix_sha256=matrix_hash, frozen_order_sha256=sha256(order_path),
                  metadata_sha256=sha256(meta_path), numeric_values_match=True,
                  ordering='auto', row_group_order=row_order, column_group_order=col_order,
                  within_group_input_order_preserved=True, raster_resize_mat=True,
                  display_reducer='split-bounded block mean of colour-clipped values',
                  block_mean_split_checks=reduced_slices, color_limits=COLOR_LIMITS,
                  color_anchors=COLOR_ANCHORS, palette_colors=COLORS, individual_cells=(n == 71752),
                  row_group_label_checks=label_checks, split_border_checks=border_checks,
                  split_border_width_pt=.75, annotation_block_borders=True, individual_cell_borders=False,
                  render_report=plot.render_report, output_sha256=sha256(path))
    (args.output / f'heatmap_{n}_provenance.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Verified default ordering and raster block means for {n:,} archived columns.', flush=True)


if __name__ == '__main__':
    main()
