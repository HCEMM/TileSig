"""Summarize saved synthetic ordering and block-mean runs."""

import argparse
import csv
import html
import json
import math
from pathlib import Path

from benchmarks.synthetic.data import canonical_engine
from benchmarks.synthetic.report import COLORS, LABELS, MARKERS, STYLES


TASKS = {
    'full_input': 'Ordering off · block mean off',
    'common_mean_overview': 'Ordering off · block mean on',
    'common_ordered': 'Ordering on · block mean off',
    'common_ordered_mean_overview': 'Ordering on · block mean on',
}
NATIVE_TASKS = dict(zip(
    ('native_full_input', 'native_mean_overview', 'native_ordered', 'native_ordered_mean_overview'),
    TASKS.values(),
))
FORMATS = ('png', 'svg', 'pdf')
FIELDS = {
    'shape': 'Input shape',
    'effective_shape': 'Render input shape',
    'task': 'Options',
    'engine': 'Library',
    'status': 'Status',
    'read_s': 'Read (s)',
    'ordering_s': 'Ordering (s)',
    'block_mean_s': 'Block mean (s)',
    'transform_s': 'Transform (s)',
    'render_png_s': 'Draw and PNG (s)',
    'loaded_to_png_s': 'From loaded data to PNG (s)',
    'read_to_png_s': 'Read to PNG (s)',
    'sampled_tree_rss_lifetime_mib': 'Peak tree RSS (GiB)',
    'error': 'Failure detail',
}


def metrics(has_loaded_time):
    timing = 'loaded_to_png' if has_loaded_time else 'read_to_png'
    return ((f'{timing}_s', FIELDS[f'{timing}_s'], 1, timing),
            ('sampled_tree_rss_lifetime_mib', 'Sampled peak tree RSS (GiB)', 1024, 'rss'))


def load(directory, tasks):
    """Return one recorded observation per planned shape, option and library."""
    config = json.loads((directory / 'benchmark_config.json').read_text())
    sizes = [tuple(shape) for shape in config['shapes']]
    engines = [canonical_engine(engine) for engine in config['engines']]
    config['engines'] = engines
    if any(len(s) != 2 or s[0] != s[1] for s in sizes):
        raise ValueError('matrix options plots require square input shapes')
    if (len(config['dataset_seeds']) != 1 or config['repeats'] != 1
            or config['small_repeats'] != 1):
        raise ValueError('matrix options plots require one dataset seed and one repeat')
    configured_tasks = config.get('tasks', [config.get('task')])
    if (not engines or len(engines) != len(set(engines)) or any(engine not in LABELS for engine in engines)
            or len(configured_tasks) != len(tasks) or set(configured_tasks) != set(tasks)):
        raise ValueError('benchmark configuration has incompatible libraries or option levels')
    expected = [(size, task, engine) for size in sizes for task in tasks for engine in engines]
    records = {}
    with (directory / 'benchmark_runs.csv').open(newline='') as stream:
        reader = csv.DictReader(stream)
        report_metrics = metrics('loaded_to_png_s' in reader.fieldnames)
        for row in reader:
            row['engine'] = canonical_engine(row['engine'])
            key = (tuple(json.loads(row['shape'])), row['task'], row['engine'])
            if key in records:
                raise ValueError(f'duplicate benchmark observation {key!r}')
            if not row['status'] or row['status'] == 'not_attempted':
                raise ValueError(f'benchmark has an unrecorded worker for {key!r}')
            if int(row['dataset_seed']) != config['dataset_seeds'][0] or int(row['repeat_id']) != 1:
                raise ValueError(f'benchmark observation does not match configured seed and repeat {key!r}')
            if row['status'] == 'success':
                for field, _, _, _ in report_metrics:
                    value = float(row[field])
                    if not math.isfinite(value) or value < 0:
                        raise ValueError(f'invalid successful benchmark metric {field!r} for {key!r}')
            records[key] = row
    if set(records) != set(expected) or len(records) != len(expected):
        raise ValueError('saved measurement set is incomplete or does not match the configured grid')
    return config, sorted(sizes), {key: records[key] for key in expected}, report_metrics


def metric_value(record, field, divisor):
    return float(record[field]) / divisor if record['status'] == 'success' else math.nan


def upper_limit(records, field, divisor):
    values = (metric_value(row, field, divisor) for row in records.values() if row['status'] == 'success')
    return 1.15 * max(values, default=0) or 1


def save(fig, base):
    import matplotlib.pyplot as plt

    for fmt in FORMATS:
        fig.savefig(base.with_suffix('.' + fmt), dpi=220)
    plt.close(fig)


def draw_options(sizes, engines, records, figures, interval_ms, report_metrics):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    handles = [Line2D([], [], color=COLORS[key], marker=MARKERS[key], linestyle=STYLES[key],
                      label=LABELS[key], linewidth=1.7) for key in engines]
    for field, axis_label, divisor, suffix in report_metrics:
        fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.3), sharex=True, sharey=True)
        fig.subplots_adjust(left=.11, right=.97, bottom=.20, top=.84, wspace=.22, hspace=.32)
        heading = ('Sampled peak memory across matrix options' if suffix == 'rss'
                   else f'{axis_label.removesuffix(" (s)")} across matrix options')
        fig.text(.11, .943, heading, fontsize=16, fontweight='bold')
        fig.text(.11, .903, 'Shared descending means for ordering and a common disjoint grid for block averages',
                 fontsize=10, color='#555555')
        for index, (ax, (task, label)) in enumerate(zip(axes.flat, TASKS.items())):
            completed_count = 0
            for engine in engines:
                engine_rows = [records[size, task, engine] for size in sizes]
                values = [metric_value(row, field, divisor) for row in engine_rows]
                completed_count += sum(math.isfinite(value) for value in values)
                ax.plot([size[0] for size in sizes], values,
                        color=COLORS[engine], marker=MARKERS[engine], linestyle=STYLES[engine],
                        linewidth=1.7, markersize=6)
            ax.set_title(label, loc='left', fontsize=11, pad=9)
            planned = len(sizes) * len(engines)
            if completed_count < planned:
                ax.text(.98, .97, f'{completed_count}/{planned} completed', transform=ax.transAxes,
                        ha='right', va='top', color='#7f3b2f', fontsize=9)
            ax.set_xscale('linear')
            ax.set_yscale('linear')
            ax.set_xticks([size[0] for size in sizes], [f'{size[0]:,}' for size in sizes])
            ax.grid(axis='y', color='#e4e7e5', linewidth=.7)
            ax.set_axisbelow(True)
            if index % 2 == 0:
                ax.set_ylabel(axis_label)
            if index >= 2:
                ax.set_xlabel('Square input side (cells)')
        axes[0, 0].set_ylim(0, upper_limit(records, field, divisor))
        fig.legend(handles=handles, loc='lower left', bbox_to_anchor=(.101, .070),
                   ncol=len(handles), frameon=False, fontsize=10)
        boundary = {
            'loaded_to_png': 'Timing includes enabled preprocessing from loaded data through PNG file close.',
            'read_to_png': 'Timing includes binary reading and ends when the PNG file closes.',
            'rss': f'Process-tree RSS sampled every {interval_ms:g} ms includes imports and post-run audits.',
        }[suffix]
        fig.text(.11, .031, 'One measurement per matrix size, option and library. ' + boundary,
                 fontsize=9, color='#555555')
        save(fig, figures / f'matrix_options_{suffix}')


def draw_native(size, records, figures, report_metrics):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.3), sharey=True)
    fig.subplots_adjust(left=.29, right=.97, bottom=.25, top=.76, wspace=.23)
    fig.text(.29, .90, 'TileSig native ordering and raster block mean', fontsize=15, fontweight='bold')
    fig.text(.29, .84, f'{size[0]:,} × {size[1]:,} input · one measurement per option',
             fontsize=10, color='#555555')
    for ax, (field, axis_label, divisor, _) in zip(axes, report_metrics):
        for position, task in enumerate(NATIVE_TASKS):
            row = records[size, task, 'tilesig']
            value = metric_value(row, field, divisor)
            if math.isfinite(value):
                ax.plot(value, position, linestyle='None', color=COLORS['tilesig'],
                        marker=MARKERS['tilesig'], markersize=7)
            else:
                ax.text(.02, position, row['status'], transform=ax.get_yaxis_transform(),
                        ha='left', va='center', color='#7f3b2f', fontsize=9)
        ax.set_xlabel(axis_label)
        ax.set_xscale('linear')
        ax.set_yscale('linear')
        ax.set_xlim(0, upper_limit(records, field, divisor))
        ax.grid(axis='x', color='#e4e7e5', linewidth=.7)
        ax.set_axisbelow(True)
    axes[0].set_yticks(range(len(NATIVE_TASKS)), list(NATIVE_TASKS.values()))
    axes[0].set_ylim(len(NATIVE_TASKS) - .65, -.35)
    fig.text(.29, .083, 'Native automatic ordering and raster aggregation are measured inside the heatmap draw.',
             fontsize=9, color='#555555')
    save(fig, figures / 'tilesig_native_options')


def chart(figures, stem, alt):
    name = (figures / stem).as_posix()
    links = ' · '.join(f'<a href="{name}.{fmt}">{fmt.upper()}</a>' for fmt in FORMATS)
    return f'<figure><img src="{name}.svg" alt="{html.escape(alt)}"><figcaption>{links}</figcaption></figure>'


def table(records, tasks):
    def display(field, row):
        value = row.get(field, '')
        if field == 'task':
            return tasks[value]
        if field == 'engine':
            return LABELS[value]
        if field in ('shape', 'effective_shape') and value:
            return ' × '.join(f'{n:,}' for n in json.loads(value))
        if field.endswith('_s') and value:
            return f'{float(value):.4f}'
        if field == 'sampled_tree_rss_lifetime_mib' and value:
            return f'{float(value) / 1024:.3f}'
        return value or '—'

    fields = dict(FIELDS)
    if not any('loaded_to_png_s' in row for row in records.values()):
        del fields['loaded_to_png_s']
    if tasks == NATIVE_TASKS:
        for field in ('ordering_s', 'block_mean_s', 'transform_s'):
            del fields[field]
    if all(row['status'] == 'success' for row in records.values()):
        del fields['error']
    headers = ''.join(f'<th scope="col">{label}</th>' for label in fields.values())
    rows = []
    for row in records.values():
        cells = []
        for field in fields:
            style = ' class="numeric"' if field.endswith('_s') or field == 'sampled_tree_rss_lifetime_mib' else ''
            cells.append(f'<td{style}>{html.escape(display(field, row))}</td>')
        rows.append('<tr>' + ''.join(cells) + '</tr>')
    return f'<div class="scroll"><table><thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def build(directory, native=None):
    config, sizes, records, report_metrics = load(directory, TASKS)
    native_run = load(native, NATIVE_TASKS) if native is not None else None
    if native_run is not None and (native_run[0]['engines'] != ['tilesig'] or len(native_run[1]) != 1):
        raise ValueError('native options plots require TileSig and one input size')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    relative_figures = Path('figures')
    figures = directory / relative_figures
    figures.mkdir(exist_ok=True)
    interval_ms = 1000 * config['sample_interval_s']
    with plt.rc_context({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'svg.fonttype': 'none', 'savefig.facecolor': 'white'}):
        draw_options(sizes, config['engines'], records, figures, interval_ms, report_metrics)
        if native_run is not None:
            draw_native(native_run[1][0], native_run[2], figures, native_run[3])

    body = ' × '.join(f'{n:,}' for n in config['body_px'])
    _, primary_label, _, primary_suffix = report_metrics[0]
    timing_prose = ('Time starts with loaded data and ends at PNG file close. Ordered and BlockMean arms '
                    'include those steps in the timed interval.' if primary_suffix == 'loaded_to_png'
                    else 'The archived read-to-PNG interval includes the binary read, preprocessing, drawing and encoding.')
    report = [f'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Synthetic matrix options benchmark</title>
<style>
body{{font:16px/1.45 system-ui,sans-serif;color:#171717;max-width:76em;margin:2em auto;padding:0 1.25em}}
h1,h2{{line-height:1.2}}h2{{margin-top:1.7em}}figure{{margin:1.5em 0}}img{{display:block;width:100%;height:auto}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.86em;border-block:1px solid #606765}}
thead{{border-bottom:1px solid #606765}}th,td{{padding:.4em .55em;text-align:left}}
td{{border-bottom:1px solid #e4e7e5}}td.numeric{{text-align:right;font-variant-numeric:tabular-nums}}
</style>
<h1>Synthetic matrix options benchmark</h1>
<p>Each library starts with the same input for each matrix size. In the shared preprocessing arms, both axes are
ordered by descending means calculated on the original matrix, with source position breaking ties. When both
options are on, ordering precedes block averaging. Each library draws the result on a {body} pixel heatmap body.
There is one measurement per combination.</p>
<p>{timing_prose} The individual ordering and block-mean
columns break down transform time. Sampled peak RSS covers the lifetime of the worker process tree, including
imports and audits. RSS samples are {interval_ms:g} ms apart and can miss brief transient peaks.</p>
<p><a href="benchmark_runs.csv">Full measurements and statuses (CSV)</a> ·
<a href="benchmark_config.json">Benchmark configuration (JSON)</a></p>''',
              chart(relative_figures, f'matrix_options_{primary_suffix}', f'{primary_label} for each matrix option'),
              chart(relative_figures, 'matrix_options_rss', 'Sampled peak tree RSS for each matrix option'),
              '<h2>Shared processing measurements</h2>', table(records, TASKS)]
    if native_run is not None:
        report.extend(('<h2>TileSig native options</h2>',
                       '<p>This series measures TileSig’s own automatic ordering and raster block averaging. '
                       'The native operations are included in draw-and-PNG time.</p>',
                       chart(relative_figures, 'tilesig_native_options', 'TileSig native option time and memory'),
                       table(native_run[2], NATIVE_TASKS)))
    (directory / 'matrix_options.html').write_text('\n'.join(report) + '\n</html>\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--native', type=Path)
    args = parser.parse_args()
    build(args.directory, args.native)
