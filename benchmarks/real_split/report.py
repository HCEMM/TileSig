"""Plot and summarize the saved fetal lung GeneScore split benchmark."""

import argparse
import csv
import html
import json
import math
import os
from pathlib import Path
from urllib.parse import quote

from benchmarks.synthetic.data import canonical_engine
from benchmarks.synthetic.matrix_options_report import chart, metric_value, save, upper_limit
from benchmarks.synthetic.report import COLORS, LABELS, MARKERS, STYLES

FULL_POPULATION = 100_940
TASKS = {
    'control': 'Ordering off · block mean off',
    'block_mean': 'Ordering off · block mean on',
    'ordering': 'Ordering on · block mean off',
    'ordering_block_mean': 'Ordering on · block mean on',
}
FULL_TASKS = ('block_mean', 'ordering_block_mean')
METRICS = (
    ('read_to_png_s', 'Read to PNG (s)', 1, 'read_to_png'),
    ('sampled_tree_rss_lifetime_mib', 'Sampled peak tree RSS (GiB)', 1024, 'rss'),
)
MEASUREMENT_HEADERS = (
    'Input matrix', 'Renderer input', 'Options', 'Library', 'Read (s)', 'Draw and PNG (s)',
    'Read to PNG (s)', 'Peak RSS (GiB)', 'Status', 'Heatmap',
)


def load(directory):
    config = json.loads((directory / 'benchmark_config.json').read_text(encoding='utf-8'))
    engines = tuple(canonical_engine(engine) for engine in config['engines'])
    config['engines'] = engines
    sizes = sorted(config['sizes'])
    if not sizes or len(sizes) != len(set(sizes)) or any(not 0 < size <= FULL_POPULATION for size in sizes):
        raise ValueError('invalid cell counts in the benchmark configuration')
    if not engines or len(engines) != len(set(engines)) or any(engine not in LABELS for engine in engines):
        raise ValueError('invalid libraries in the benchmark configuration')
    expected = [
        (size, task, engine)
        for size in sizes
        for task in (FULL_TASKS if size == FULL_POPULATION else TASKS)
        for engine in engines
    ]
    records = {}
    with (directory / 'benchmark_runs.csv').open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            key = (int(row['columns']), row['task'], canonical_engine(row['engine']))
            if key in records:
                raise ValueError(f'duplicate benchmark observation {key!r}')
            if not row['status'] or row['status'] == 'not_attempted':
                raise ValueError(f'benchmark worker has no observed status for {key!r}')
            if row['status'] == 'success':
                for field in ('read_s', 'render_png_s', *(field for field, _, _, _ in METRICS)):
                    value = float(row[field])
                    if not math.isfinite(value) or value < 0:
                        raise ValueError(f'invalid successful metric {field!r} for {key!r}')
            records[key] = row
    if set(records) != set(expected):
        raise ValueError('saved benchmark records do not match the configured sizes, options and libraries')
    return config, sizes, {key: records[key] for key in expected}


def draw(samples, engines, records, figures, interval_ms):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    handles = [
        Line2D([], [], color=COLORS[key], marker=MARKERS[key], linestyle=STYLES[key],
               label=LABELS[key], linewidth=1.7)
        for key in engines
    ]
    for field, axis_label, divisor, suffix in METRICS:
        fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.3), sharex=True, sharey=True)
        fig.subplots_adjust(left=.11, right=.97, bottom=.20, top=.84, wspace=.22, hspace=.32)
        measure = 'Read-to-PNG time' if suffix == 'read_to_png' else 'Sampled peak memory'
        fig.text(.11, .943, f'{measure} for fetal lung GeneScore', fontsize=16, fontweight='bold')
        fig.text(.11, .903, '8,166 genes in 11 Leiden modules × sampled cells in 66 cell types',
                 fontsize=10, color='#555555')
        for index, (ax, (task, label)) in enumerate(zip(axes.flat, TASKS.items(), strict=True)):
            completed = 0
            for engine in engines:
                values = [metric_value(records[size, task, engine], field, divisor) for size in samples]
                completed += sum(math.isfinite(value) for value in values)
                ax.plot(samples, values, color=COLORS[engine], marker=MARKERS[engine],
                        linestyle=STYLES[engine], linewidth=1.7, markersize=6)
            ax.set_title(label, loc='left', fontsize=11, pad=9)
            planned = len(samples) * len(engines)
            if completed < planned:
                ax.text(.98, .97, f'{completed}/{planned} completed', transform=ax.transAxes,
                        ha='right', va='top', color='#7f3b2f', fontsize=9)
            ax.set_xscale('linear')
            ax.set_yscale('linear')
            ax.set_xticks(samples, [f'{size:,}' for size in samples])
            ax.grid(axis='y', color='#e4e7e5', linewidth=.7)
            ax.set_axisbelow(True)
            if index % 2 == 0:
                ax.set_ylabel(axis_label)
            if index >= 2:
                ax.set_xlabel('Sampled cells')
        axes[0, 0].set_ylim(0, upper_limit(records, field, divisor))
        fig.legend(handles=handles, loc='lower left', bbox_to_anchor=(.101, .070),
                   ncol=len(handles), frameon=False, fontsize=10)
        scope = (
            'Timed from prepared-file read to PNG close. Shared preprocessing is timed separately.'
            if suffix == 'read_to_png' else
            f'Worker process-tree RSS is sampled every {interval_ms:g} ms over its lifetime.'
        )
        fig.text(.11, .031, 'One measurement per size, option and library. ' + scope,
                 fontsize=9, color='#555555')
        save(fig, figures / f'fetal_split_{suffix}')


def shape(rows, columns):
    return f'{int(rows):,} × {int(columns):,}'


def number(value, divisor=1):
    return f'{float(value) / divisor:.4f}' if value not in (None, '') else '—'


def file_link(path, directory, label):
    relative = os.path.relpath(path, directory)
    return f'<a href="{quote(Path(relative).as_posix())}">{html.escape(label)}</a>'


def table(headers, groups, class_name):
    fields = ''.join(f'<th scope="col">{label}</th>' for label in headers)
    bodies = ''.join(
        '<tbody>' + ''.join('<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr>' for cells in rows)
        + '</tbody>'
        for rows in groups
    )
    return f'<div class="scroll"><table class="{class_name}"><thead><tr>{fields}</tr></thead>{bodies}</table></div>'


def measurement_table(directory, records):
    groups = {}
    for (cells, task, engine), row in records.items():
        png = Path(row['output_path'])
        if not png.is_absolute():
            png = directory / png
        if not png.is_file():
            png = directory / 'runs' / str(cells) / task / row['engine'] / 'output.png'
        success = row['status'] == 'success'
        link = file_link(png, directory, 'PNG') if success and png.is_file() else '—'
        status = html.escape(row['status'])
        if error := row.get('error'):
            status += f'<small>{html.escape(error)}</small>'
        groups.setdefault(cells, []).append((
            shape(row['rows'], cells), shape(row['render_rows'], row['render_columns']),
            TASKS[task], LABELS[engine],
            number(row.get('read_s')) if success else '—',
            number(row.get('render_png_s')) if success else '—',
            number(row.get('read_to_png_s')) if success else '—',
            number(row.get('sampled_tree_rss_lifetime_mib'), 1024),
            status, link,
        ))
    return table(MEASUREMENT_HEADERS, groups.values(), 'measurements')


def preparation_table(records):
    preparation = {}
    for (size, task, _), row in records.items():
        times = (float(row['shared_order_s']), float(row['shared_block_mean_s']))
        if any(not math.isfinite(value) or value < 0 for value in times):
            raise ValueError(f'invalid shared preparation time for {(size, task)!r}')
        if preparation.setdefault((size, task), times) != times:
            raise ValueError(f'inconsistent shared preparation time for {(size, task)!r}')
    groups = {}
    for (size, task), (order, mean) in preparation.items():
        groups.setdefault(size, []).append((
            f'{size:,}', TASKS[task],
            number(order) if task in ('ordering', 'ordering_block_mean') else '—',
            number(mean) if task in FULL_TASKS else '—',
        ))
    return table(('Cells', 'Options', 'Ordering (s)', 'Block mean (s)'), groups.values(), 'preparation')


def build(directory):
    directory = directory.resolve()
    config, sizes, records = load(directory)
    samples = [size for size in sizes if size != FULL_POPULATION]
    subset_records = {key: row for key, row in records.items() if key[0] != FULL_POPULATION}
    full_records = {key: row for key, row in records.items() if key[0] == FULL_POPULATION}
    prep_table = preparation_table(records)
    interval_ms = 1000 * config['sample_interval_s']

    if subset_records:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        figures = directory / 'figures'
        figures.mkdir(exist_ok=True)
        with plt.rc_context({
            'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
            'axes.spines.right': False, 'svg.fonttype': 'none', 'savefig.facecolor': 'white',
        }):
            draw(samples, config['engines'], subset_records, figures, interval_ms)

    optional_files = (
        ('METHODS.md', 'Full methods and reproduction instructions'),
        ('benchmark_environment.json', 'Run environment'),
        ('split_groups.tsv', 'Split sizes and labels (TSV)'),
        ('split_heatmap.png', 'Annotated full-population GeneScore heatmap (PNG)'),
        ('split_heatmap.pdf', 'Annotated heatmap (PDF)'),
    )
    links = [
        ('benchmark_runs.csv', 'Raw measurements and statuses (CSV)'),
        ('benchmark_config.json', 'Benchmark configuration (JSON)'),
        *((name, label) for name, label in optional_files if (directory / name).is_file()),
    ]
    links_html = ' · '.join(file_link(directory / name, directory, label) for name, label in links)
    report = [f'''<!doctype html>
<html lang="en">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fetal lung GeneScore split benchmark</title>
<style>
body{{font:16px/1.48 system-ui,sans-serif;color:#171717;max-width:76em;margin:2em auto;padding:0 1.25em}}
h1,h2{{line-height:1.2}}h2{{margin-top:1.7em}}figure{{margin:1.5em 0}}
img{{display:block;width:100%;height:auto}}figcaption{{padding-top:.3em}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.87em;border-block:1px solid #606765}}
thead,tbody+tbody{{border-bottom:1px solid #606765}}tbody+tbody{{border-top:1px solid #c6ccca}}
th,td{{padding:.45em .55em;text-align:left}}th{{vertical-align:bottom}}td{{vertical-align:top}}
.measurements td:nth-child(n+5):nth-child(-n+8),.preparation td:nth-child(n+3){{
text-align:right;font-variant-numeric:tabular-nums}}
.measurements td:nth-child(-n+2),.measurements td:last-child{{white-space:nowrap}}
td small{{display:block;color:#555;max-width:16em;overflow-wrap:anywhere}}
</style>
<h1>Fetal lung GeneScore split benchmark</h1>
<p>The input is the frozen fetal lung GeneScore reference with 8,166 genes in 11 Leiden modules and
100,940 cells in 66 original cell types. Subsamples are near-proportional across cell types, retain
at least one cell from each type and select evenly spaced cells from the frozen order.</p>
<p>Both axes retain the original group order. The ordering option sorts rows and columns within each split
by descending mean absolute double-standardized GeneScore, using scores from the original subset and
preserving input order for ties. Block mean averages disjoint bins with floored boundaries within each split
and allocates at least one bin to each group. When both options are enabled, ordering precedes averaging.</p>
<p>All libraries read the same prepared float32 file, with fixed color limits and a
{config['width']:,} × {config['height']:,} px heatmap body with approximately {config['gap_px']:g} px
split gaps. A sufficiently small slice can have subpixel width in a full-resolution render.
Library clustering and numerical raster aggregation are disabled.</p>
<p>Read-to-PNG measures the time from reading the prepared file to closing the PNG. Shared
ordering and block averaging are timed once per size and option and reported separately.
Sampled peak process-tree RSS covers the worker lifetime, including imports and order audits,
at {interval_ms:g} ms intervals. Each combination has one observation.</p>
<p>{links_html}</p>''']
    if subset_records:
        relative = Path('figures')
        report.extend((
            chart(relative, 'fetal_split_read_to_png', 'Read-to-PNG time across four options in fetal GeneScore subsamples'),
            chart(relative, 'fetal_split_rss', 'Sampled peak memory across four options in fetal GeneScore subsamples'),
            '<h2>Subsample measurements</h2>',
            measurement_table(directory, subset_records),
        ))
    if full_records:
        report.extend((
            '<h2>Full-population measurements</h2>',
            '<p>Both full-population conditions use a shared block-mean overview of all 100,940 cells. '
            'The full-population stage measures the two block-mean options.</p>',
            measurement_table(directory, full_records),
        ))
    report.extend((
        '<h2>Shared preparation</h2>',
        '<p>A dash indicates an inactive step or an unavailable result. Shapes give genes × cells '
        'or, after aggregation, row bins × column bins.</p>',
        prep_table,
    ))
    (directory / 'report.html').write_text('\n'.join(report) + '\n</html>\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='directory containing the saved benchmark CSV and configuration')
    build(parser.parse_args().directory)
