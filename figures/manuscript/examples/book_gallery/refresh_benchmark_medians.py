"""Update the existing web benchmark figures and data from the audited December 3 runs."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import shutil
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / 'output/manuscript_benchmark_3runs_2026-12-03'
DEFAULT_SITE = ROOT / 'docs/book_gallery_en'
SESSION_DATE = '2026-12-03'
EXPORT_MEDIANS = 'export_summary.csv'
MEDIAN_METHODS = f'METHODS_{SESSION_DATE}.md'
PACKAGES = ('TileSig', 'PyComplexHeatmap', 'R ComplexHeatmap')
ENGINES = dict(zip(('tilesig', 'pycomplexheatmap', 'r_complexheatmap'), PACKAGES, strict=True))
VERSIONS = dict(zip(PACKAGES, ('0.1.0.dev0', '1.8.5', '2.25.3'), strict=True))
RNA_SIZES = (2400, 10000, 50000, 71752)


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def public_manifest(path):
    manifest = load_json(path)
    if 'source_hashes' in manifest:
        hashes = {}
        for key, value in manifest['source_hashes'].items():
            parts = Path(key).parts
            for prefix in ('site-packages', 'Fast_pycomplexheatmap'):
                if prefix in parts:
                    key = '/'.join(parts[parts.index(prefix) + 1:])
                    break
            if Path(key).is_absolute():
                key = Path(key).name
            if key in hashes and hashes[key] != value:
                raise ValueError(f'Cannot distinguish source hash identifiers for {key}')
            hashes[key] = value
        manifest['source_hashes'] = hashes
    manifest.pop('python_executable', None)
    manifest.get('environment', {}).pop('python_executable', None)
    if 'source_generator' in manifest:
        manifest['source_generator'] = Path(manifest['source_generator']).name
    manifest['original_manifest_sha256'] = digest(path)
    return manifest


def median_checked(rows, field, setting, metric, *, divisor=1):
    value = median(row[field] for row in rows) / divisor
    if not isclose(value, setting[metric]['median'], rel_tol=1e-12):
        raise ValueError(f'{setting["key"]}: {field} does not match the final {metric} median')
    return value


def repeat_groups(records, key, *, repeat='repeat_id'):
    groups = defaultdict(list)
    for row in records:
        groups[key(row)].append(row)
    if any(sorted(row[repeat] for row in rows) != [1, 2, 3] for rows in groups.values()):
        raise ValueError('Each benchmark setting must contain repeats 1, 2 and 3')
    return groups


def refresh_synthetic(source, target, settings):
    from benchmarks.synthetic import report
    from benchmarks.synthetic.data import canonical_engine

    receipts = source / 'synthetic/checkpoint.json'
    records = list(load_json(receipts)['runs'].values())
    groups = repeat_groups(records, lambda row: (canonical_engine(row['engine']), row['shape'][0]))
    if len(records) != 54 or any(row['status'] != 'success' for row in records):
        raise ValueError('Expected 54 completed synthetic PNG measurements')
    for (engine, side), rows in groups.items():
        setting = settings['synthetic', ENGINES[engine], side, 'PNG', 'full_input']
        median_checked(rows, 'render_png_s', setting, 'time_s')
        median_checked(rows, 'sampled_tree_rss_measured_mib', setting, 'rss_gib', divisor=1024)
        median_checked(rows, 'png_bytes', setting, 'file_mib', divisor=1024**2)

    config = load_json(source / 'configs/synthetic.json')
    for name in ('benchmark_manifest.json', 'benchmark_environment.json'):
        write_json(target / name, public_manifest(source / 'synthetic' / name))
    write_json(target / 'benchmark_config.json', config)
    # Keep the manuscript's rendering-phase clock as the primary clock. The
    # raw CSV also retains the resident-input transform and read timing fields.
    canonical = [{key: value for key, value in row.items() if key != 'loaded_to_png_s'} for row in records]
    summary = report.summarize(canonical)
    speedups = report.paired_speedups(canonical, config['bootstrap_seed'])
    public = []
    for record in records:
        row = {key: value for key, value in record.items() if key not in ('log_path', 'output_path')}
        if 'threadpools' in row:
            row['threadpools'] = [{key: value for key, value in pool.items() if key != 'filepath'}
                                  for pool in row['threadpools']]
        public.append(row)
    report.csv_write(target / 'benchmark_runs.csv', public)
    report.csv_write(target / 'benchmark_summary.csv', summary)
    report.csv_write(target / 'benchmark_speedups.csv', speedups)
    report.csv_write(target / 'benchmark_failures.csv', [])
    layout = load_json(target / 'report.json')
    figure_dir = target / 'figures'
    artifacts = report.plots(summary, speedups, figure_dir, smoke=False, profile=config['profile'],
                             font_family='Arial', sample_interval_s=config['sample_interval_s'], median_only=True)
    if {a['stem'] for a in artifacts} != {a['stem'] for a in layout['artifacts']}:
        raise ValueError('The median refresh must reproduce the existing website figures')
    for artifact in artifacts:
        stem = artifact['stem']
        (figure_dir / f'{stem}_qa_gray.png').unlink(missing_ok=True)
    (figure_dir / 'visual_spec.json').unlink(missing_ok=True)
    (target / 'table.html').write_text(report.html_table(summary, profile=config['profile']), encoding='utf-8')
    write_json(target / 'report.json', {
        **layout, 'planned_runs': len(records), 'status_counts': {'success': len(records)},
        'display_statistic': 'median_of_three', 'artifacts': artifacts, 'summary': summary,
        'paired_speedups': speedups,
        'interpretation': 'Median of three fresh CPU runs per size and package on the same input.',
        'note': 'Prepared resident input through PNG file close. No clustering or numerical BlockMean.',
        'source_receipt_sha256': digest(receipts),
    })


def refresh_exports(source, target, settings):
    from benchmarks.synthetic.report import csv_write

    raster_file, vector_file = (source / family / 'combined_runs.json' for family in ('raster', 'vector'))
    raster, vector = load_json(raster_file), load_json(vector_file)
    if len(raster) != 18 or len(vector) != 18 or any(row['status'] != 'success' for row in raster):
        raise ValueError('Expected 18 completed raster exports and 18 full-vector attempts')
    raster_groups = repeat_groups(raster, lambda row: (row['format'].upper(), ENGINES[row['engine']]))
    vector_groups = repeat_groups(vector, lambda row: (row['format'].upper(), row['engine_label']))
    summary = []
    for fmt in ('PDF', 'SVG'):
        for package in PACKAGES:
            rows = raster_groups[fmt, package]
            setting = settings['export', package, 10000, fmt, 'BlockMean']
            summary.append(dict(format=fmt, package=package, body='BlockMean', completed=3, planned=3,
                                export_s=median_checked(rows, 'loaded_to_export_s', setting, 'time_s'),
                                block_mean_s=median(row['block_mean_s'] for row in rows),
                                rss_gib=median_checked(rows, 'peak_rss_mib', setting, 'rss_gib', divisor=1024),
                                file_mib=median_checked(rows, 'file_bytes', setting, 'file_mib', divisor=1024**2),
                                observed_stop_s=None))
        for package in (PACKAGES[0], PACKAGES[2], PACKAGES[1]):
            rows = vector_groups[fmt, package]
            setting = settings['export', package, 10000, fmt, 'Full vector']
            completed = setting['completed']
            expected_status = 'success' if completed == 3 else 'memory_limit'
            if completed not in (0, 3) or any(row['status'] != expected_status for row in rows):
                raise ValueError(f'{setting["key"]}: unexpected full-vector status')
            summary.append(dict(format=fmt, package=package, body='Full vector', completed=completed, planned=3,
                                export_s=median_checked(rows, 'total_s', setting, 'time_s') if completed else None,
                                block_mean_s=None,
                                rss_gib=(median_checked(rows, 'peak_rss_mib', setting, 'rss_gib', divisor=1024)
                                         if completed else median_checked(rows, 'observed_rss_peak_bytes', setting,
                                                                          'rss_gib', divisor=1024**3)),
                                file_mib=(median_checked(rows, 'file_bytes', setting, 'file_mib', divisor=1024**2)
                                          if completed else None),
                                observed_stop_s=None if completed else median(row['worker_wall_s'] for row in rows)))
    csv_write(target / 'benchmark_runs.csv', raster)
    csv_write(target / 'vector_runs.csv', [{key: value for key, value in row.items() if key != 'log_tail'}
                                           for row in vector])
    csv_write(target / EXPORT_MEDIANS, summary)
    manifests = [source / f'raster/repeat{repeat}/manifest.json' for repeat in range(1, 4)]
    manifest = public_manifest(manifests[0])
    manifest.update(measurement_date=SESSION_DATE, repetitions=len(manifests),
                    repeat_manifest_sha256=[digest(path) for path in manifests], packages=VERSIONS)
    write_json(target / 'manifest.json', manifest)
    write_json(target / 'validation.json', {
        'date': SESSION_DATE, 'raster_attempts': len(raster), 'raster_completed': len(raster),
        'raster_receipts_sha256': digest(raster_file),
        'vector_attempts': len(vector), 'vector_completed': sum(row['status'] == 'success' for row in vector),
        'vector_receipts_sha256': digest(vector_file),
        'audited_setting_summary_sha256': digest(source / 'final/summary.json'),
    })


def render_fetal(summary, target):
    import pandas as pd

    figure_sources = ROOT / 'output/manuscript_figure_3_benchmark_2026-11-27'
    sys.path.insert(0, str(figure_sources))
    try:
        from render_guide_selection import FETAL_NOTES, INK, MUTED, plt, publication_style, scaling
    finally:
        sys.path.pop(0)
    with plt.rc_context():
        publication_style()
        plt.rcParams.update({'font.family': 'Arial', 'text.color': INK, 'axes.labelcolor': INK,
                             'axes.edgecolor': '#B6A4C0', 'xtick.color': MUTED, 'ytick.color': MUTED})
        scaling(pd.DataFrame(summary), 'fetal_rna_png', 'Fetal lung RNA across package implementations',
                'Matched CPU workloads · 10,000 genes · within-split Ward ordering', RNA_SIZES, 'columns',
                tuple(f'{size:,}' for size in RNA_SIZES),
                (('loaded_to_png_s', 'Loaded to PNG (s)'), ('ward_and_reorder_s', 'Ward and reorder (s)'),
                 ('rss_gib', 'Peak RSS (GiB)')),
                'Input columns · measured sizes',
                (*FETAL_NOTES, 'Y-axes are logarithmic. Each point is the median of three completed runs.'), out=target)


def refresh_fetal(source, target, settings):
    from benchmarks.synthetic.report import csv_write

    receipts = source / 'data/fetal_runs.json'
    records = load_json(receipts)
    groups = repeat_groups(records, lambda row: (row['size'], row['package']), repeat='repeat')
    if len(records) != 36 or not all(row['status'] == 'complete' and row['numeric_pass'] and row['order_pass']
                                     for row in records):
        raise ValueError('Expected 36 completed, numerically verified fetal RNA renders')
    manifest = load_json(source / 'fetal_rna/results/manifest.json')
    for field in ('cwd', 'python'):
        manifest.pop(field, None)
    manifest.update(measurement_date=SESSION_DATE, packages=list(PACKAGES), package_versions=VERSIONS,
                    repetitions=3, completed=len(records), attempted=len(records), physical_attempts=len(records)+1,
                    selected_runs_sha256=digest(receipts),
                    excluded_attempt='Original 71,752-column PyComplexHeatmap repeat 1 stopped at the host-memory '
                                     'reserve. An identical retry is included among the 36 selected completions.')
    raw, summary = [], []
    for columns in RNA_SIZES:
        for package in PACKAGES:
            rows = groups[columns, package]
            setting = settings['rna', package, columns, 'PNG', 'full_input']
            summary.append(dict(columns=columns, package=package,
                                loaded_to_png_s=median_checked(rows, 'time_s', setting, 'time_s'),
                                ward_and_reorder_s=median_checked(rows, 'ward_s', setting, 'ward_s'),
                                rss_gib=median_checked(rows, 'rss_gib', setting, 'rss_gib'),
                                png_mib=median_checked(rows, 'file_mib', setting, 'file_mib'),
                                completed=setting['completed'], planned=setting['attempted']))
            raw.extend(dict(columns=columns, replicate=row['repeat'], package=package, status=row['status'],
                            scope=manifest['scope'], loaded_to_png_s=row['time_s'], ward_and_reorder_s=row['ward_s'],
                            block_mean_s=0, peak_rss_mib=row['rss_gib'] * 1024,
                            png_bytes=round(row['file_mib'] * 1024**2), renderer_version=VERSIONS[package],
                            **{key: row[key] for key in ('matrix_sha256', 'profiles_sha256', 'order_sha256',
                                                       'order_pass', 'numeric_pass')}) for row in rows)
    csv_write(target / 'runs.csv', raw)
    csv_write(target / 'summary.csv', summary)
    render_fetal(summary, target)
    write_json(target / 'manifest.json', manifest)


def refresh(source, site):
    sys.path.insert(0, str(ROOT))
    settings = {tuple(setting['key']): setting for setting in load_json(source / 'final/summary.json')['settings']}
    if len(settings) != 42 or any(setting['attempted'] != 3 for setting in settings.values()):
        raise ValueError('Expected the audited 42 settings with three selected attempts each')
    synthetic = site / 'synthetic_benchmark'
    refresh_synthetic(source, synthetic, settings)
    refresh_exports(source, synthetic / 'raster_exports', settings)
    refresh_fetal(source, site / 'fetal_rna_benchmark', settings)
    shutil.copyfile(Path(__file__).with_name('benchmark_medians_methods.md'), synthetic / MEDIAN_METHODS)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--site', type=Path, default=DEFAULT_SITE)
    args = parser.parse_args()
    refresh(args.source, args.site)
