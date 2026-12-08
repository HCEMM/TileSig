"""Annotate the full-population GeneScore PNG from the block-mean benchmark."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colorbar import ColorbarBase
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.figure import Figure
from PIL import Image

from benchmarks.synthetic.data import canonical_engine

RUN_CONDITION = '100940/block_mean'
INK = '#171717'
MUTED = '#5e6462'


def groups(source, prepared, axis, rendered_pixels, gap):
    labels = source[f'{axis}_labels']
    counts = source[f'{axis}_counts']
    bins = prepared[f'{axis}_counts']
    drawable = rendered_pixels - gap * (len(labels) - 1)
    if drawable <= 0 or min(bins) <= 0:
        raise ValueError('The heatmap body must have room for every split')
    scale = drawable / sum(bins)
    cursor = 0.0
    result = []
    for index, (label, count, size) in enumerate(zip(labels, counts, bins, strict=True), 1):
        stop = cursor + size * scale
        result.append(dict(axis=axis, split_index=index, label=label, members=count,
                           rendered_bins=size, body_start_px=round(cursor, 3),
                           body_stop_px=round(stop, 3)))
        cursor = stop + gap
    return result


def center(group):
    return (group['body_start_px'] + group['body_stop_px']) / 2


def render(root):
    def metadata(path):
        return json.loads((root / path).read_text(encoding='utf-8'))

    source = metadata('inputs/fetal_100940/manifest.json')
    prepared = metadata('shared/100940/block_mean/prepared.json')
    config = metadata('benchmark_config.json')
    runs = metadata('checkpoint.json')['runs']
    candidate_keys = [key.rsplit('/', 1) for key in runs]
    matches = [f'{condition}/{engine}' for condition, engine in candidate_keys
               if condition == RUN_CONDITION and canonical_engine(engine) == 'tilesig']
    if len(matches) != 1:
        raise ValueError('Expected one full-population TileSig block-mean result')
    run_key, = matches
    run = runs[run_key]
    if run['status'] != 'success' or not (run['row_order_ok'] and run['col_order_ok']):
        raise ValueError('The full-population TileSig export must pass the benchmark checks')

    with Image.open(root / 'runs' / run_key / 'output.png') as image:
        x, y, width, height = run['body_bbox_px']
        box = (round(x), round(y), min(image.width, round(x + width)),
               min(image.height, round(y + height)))
        heatmap = np.asarray(image.crop(box).convert('RGB'))
    height, width = heatmap.shape[:2]
    rows = groups(source, prepared, 'row', height, config['gap_px'])
    columns = groups(source, prepared, 'col', width, config['gap_px'])
    featured = sorted(columns, key=lambda group: group['members'], reverse=True)[:8]
    featured_indices = {group['split_index'] for group in featured}

    dpi = config['dpi']
    left, right = round(.68 * dpi), round(.4 * dpi)
    bottom, top = round(.92 * dpi), round(2.08 * dpi)
    canvas_width = left + width + right
    canvas_height = bottom + height + top
    figure = Figure(figsize=np.nextafter([canvas_width / dpi, canvas_height / dpi], np.inf), dpi=dpi)
    FigureCanvasAgg(figure)

    def axes(x, y, w, h):
        return figure.add_axes([x / canvas_width, y / canvas_height,
                                w / canvas_width, h / canvas_height])

    def heading(x, y, text, **style):
        figure.text(x / canvas_width, y / canvas_height, text, ha='left', va='top',
                    color=style.pop('color', INK), **style)

    heading(left, canvas_height - .22 * dpi, 'Fetal lung GeneScore by gene module and cell type',
            fontsize=16, fontweight='bold')
    heading(left, canvas_height - .55 * dpi,
            f"{source['rows']:,} genes in {len(rows)} Leiden modules · "
            f"{source['columns']:,} cells across {len(columns)} cell types",
            fontsize=10, color=MUTED)

    body = axes(left, bottom, width, height)
    body.imshow(heatmap, interpolation='none', extent=(0, width, height, 0), aspect='auto')
    body.set_axis_off()
    for group in rows:
        body.annotate(group['label'], xy=(0, center(group)), xytext=(-6, 0),
                      textcoords='offset points', ha='right', va='center', fontsize=9.5, color=INK)

    types = axes(left, bottom + height + .045 * dpi, width, 1.30 * dpi)
    types.set(xlim=(0, width), ylim=(0, 1))
    types.set_axis_off()
    for group in columns:
        start, stop = group['body_start_px'], group['body_stop_px']
        is_featured = group['split_index'] in featured_indices
        color = '#566960' if is_featured else '#bdc7c2'
        types.bar(start, .063, width=stop - start, align='edge', color=color, linewidth=0)
        if is_featured:
            types.text(center(group), .098, group['label'], rotation=90, ha='center',
                       va='bottom', fontsize=9.5, color=INK)

    low, high = config['limits']
    palette = LinearSegmentedColormap.from_list('genescore', ['#2166ac', '#ffffff', '#b2182b'], N=257)
    color_axis = axes(left, .35 * dpi, 1.65 * dpi, .085 * dpi)
    colorbar = ColorbarBase(color_axis, cmap=palette, norm=Normalize(low, high),
                            orientation='horizontal', ticks=[low, 0, high])
    colorbar.outline.set_edgecolor('#b6b6b0')
    colorbar.outline.set_linewidth(.55)
    color_axis.tick_params(labelsize=8.5, colors=MUTED, width=.55, length=2.5, pad=2)
    heading(left, .66 * dpi, 'GeneScore z-score', fontsize=9.5)
    heading(left + 2.1 * dpi, .66 * dpi,
            f'Block means preserve the frozen split order. The {len(featured)} largest cell types are labeled.\n'
            'See split_groups.tsv for all labels and counts.', fontsize=9.5, color=MUTED, linespacing=1.45)

    figure.savefig(root / 'split_heatmap.png', dpi=dpi)
    figure.savefig(root / 'split_heatmap.pdf', dpi=dpi)
    with (root / 'split_groups.tsv').open('w', encoding='utf-8', newline='') as stream:
        fields = [*rows[0], 'label_on_plot']
        writer = csv.DictWriter(stream, fields, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for group in rows + columns:
            visible = group['axis'] == 'row' or group['split_index'] in featured_indices
            writer.writerow(dict(group, label_on_plot=int(visible)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='Benchmark output root containing the completed full run')
    render(parser.parse_args().root)
