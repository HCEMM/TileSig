"""Serial, restartable split-heatmap benchmark on frozen fetal lung GeneScore."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import time

import numpy as np
from PIL import Image

from benchmarks.real_split.input import prepare
from benchmarks.real_split.matrix import OPTIONS, activity_orders, block_mean, split_bins
from benchmarks.synthetic.data import ENGINES, canonical_engine
from benchmarks.synthetic.run import environment, supervise
from validation.benchmark_suite.runner import atomic, fingerprint, runner_lease


def file_hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def transformed(source, task, config, directory):
    order, mean = OPTIONS[task]
    metadata_file = directory / 'prepared.json'
    binary = directory / 'matrix.f32'
    axes = ('row_counts', 'col_counts')
    source_shape = source['rows'], source['columns']
    counts = [source[axis] for axis in axes]
    if metadata_file.is_file():
        prepared = json.loads(metadata_file.read_text())
        if file_hash(prepared['source_path']) == prepared['effective_sha256']:
            return prepared
    directory.mkdir(parents=True, exist_ok=True)
    matrix = np.memmap(source['source_path'], dtype='<f4', mode='r', shape=source_shape)
    ordering_time = mean_time = 0
    if order:
        start = time.perf_counter()
        rr, cc = activity_orders(matrix, *counts)
        matrix = matrix[np.ix_(rr, cc)]
        ordering_time = time.perf_counter() - start
        np.savez(directory / 'source_order.npz', row=rr, column=cc)
    if mean:
        start = time.perf_counter()
        bins = [split_bins(sizes, pixels - config['gap_px'] * (len(sizes) - 1))
                for sizes, pixels in zip(counts, (config['height'], config['width']))]
        matrix = block_mean(matrix, *counts, *bins)
        counts = bins
        mean_time = time.perf_counter() - start
    path = Path(source['source_path'])
    if order or mean:
        temp = binary.with_suffix('.tmp')
        np.asarray(matrix, dtype='<f4', order='C').tofile(temp)
        temp.replace(binary)
        path = binary
    result = dict(
        source_path=str(path), rows=matrix.shape[0], columns=matrix.shape[1],
        row_counts=counts[0], col_counts=counts[1],
        shared_order_s=ordering_time, shared_block_mean_s=mean_time,
        effective_sha256=file_hash(path),
    )
    atomic(metadata_file, result)
    return result


def check_png(path, geometry, config, engine):
    x, y, width, height = geometry
    if abs(width - config['width']) > 1 or abs(height - config['height']) > 1:
        raise ValueError(f'unexpected body size {geometry}')
    with Image.open(path) as frame:
        if (x < 0 or y < 0 or x + width > frame.width + 1 or y + height > frame.height + 1):
            raise ValueError('body crosses canvas')
        # TileSig's standard export includes a 2 mm pad and horizontal 1 mm gap on each side.
        expected_outer_pad = math.ceil(6 * config['dpi'] / 25.4) + 1 if engine == 'tilesig' else 0
        if frame.width - width > expected_outer_pad or frame.height - height > expected_outer_pad:
            raise ValueError('unexpected excess canvas pixels')
        if max(high - low for low, high in frame.convert('RGB').getextrema()) < 4:
            raise ValueError('empty PNG')
        return list(frame.size)


def run_worker(directory, config, source, prepared, task, engine):
    directory.mkdir(parents=True, exist_ok=True)
    output_file = directory / 'output.png'
    request = dict(config, **prepared, engine=engine, output_path=str(output_file))
    atomic(directory / 'request.json', request)
    if engine == 'r_complexheatmap':
        command = ['Rscript', '--vanilla', str(Path(__file__).with_name('worker.R')), str(directory)]
    else:
        command = [sys.executable, '-m', 'benchmarks.real_split.worker', str(directory)]
    log = directory / 'worker.log'
    (directory / 'phase.json').unlink(missing_ok=True)
    process = supervise(command, log, config)
    process.pop('sampled_tree_rss_measured_mib')
    process.pop('sampled_phases')
    record = dict(process, task=task, engine=engine, columns=source['columns'],
                  rows=source['rows'], render_rows=prepared['rows'], render_columns=prepared['columns'],
                  shared_order_s=prepared['shared_order_s'], shared_block_mean_s=prepared['shared_block_mean_s'],
                  effective_sha256=prepared['effective_sha256'], output_path=str(output_file),
                  row_groups=len(source['row_counts']), column_groups=len(source['col_counts']))
    if process['status'] == 'success':
        try:
            result = json.loads(log.read_text().strip().splitlines()[-1])
            if not result['row_order_ok'] or not result['col_order_ok']:
                raise ValueError('rendered split or item order changed')
            if not 0 < result['render_png_s'] <= result['read_to_png_s']:
                raise ValueError('inconsistent wall times')
            geometry = result.get('body_bbox_px', [0, 0, config['width'], config['height']])
            record['canvas_px'] = check_png(output_file, geometry, config, engine)
            record.update(result, output_sha256=file_hash(output_file), png_bytes=output_file.stat().st_size)
        except (OSError, ValueError, KeyError, IndexError) as exc:
            record.update(status='validation_failed', error=str(exc))
    return record


def run(args):
    import csv

    output = args.output.resolve()
    config = dict(width=args.pixels, height=args.pixels, dpi=192, gap_px=2, limits=[-1, 1],
                  threads=2, memory_limit_mib=32768, timeout_s=240, sample_interval_s=.020,
                  mode='read_to_png')
    sizes = args.targets + ([100940] if args.full else [])
    eng = tuple(canonical_engine(engine) for engine in args.engines)
    if len(eng) != len(set(eng)):
        raise ValueError('benchmark libraries must be unique')
    state_path = output / 'checkpoint.json'
    source_hashes = {path.name: file_hash(path) for path in Path(__file__).parent.iterdir()
                     if path.name in ('run.py', 'input.py', 'worker.py', 'worker.R', 'pycomplex.py', 'matrix.py')}
    if len(source_hashes) != 6:
        raise ValueError('benchmark workers are incomplete')
    manifest = {**config, 'sizes': sizes, 'engines': eng, 'full_block_mean_only': args.full,
                'ordering': 'descending mean absolute GeneScore within each split, ties in source order',
                'source_hashes': source_hashes, 'schedule_seed': 9421}
    with runner_lease(output):
        if state_path.exists():
            state = json.loads(state_path.read_text())
            if state['identity'] != fingerprint(manifest):
                raise ValueError('benchmark configuration changed')
        else:
            state = dict(identity=fingerprint(manifest), runs={})
            atomic(output / 'benchmark_config.json', manifest)
            atomic(output / 'benchmark_environment.json', environment())
        schedule = random.Random(manifest['schedule_seed'])
        for cells in sizes:
            source, = prepare('fetal', output / 'inputs', [cells])
            tasks = [task for task, (_, mean) in OPTIONS.items() if cells != 100940 or mean]
            jobs = [(task, engine) for task in tasks for engine in eng]
            schedule.shuffle(jobs)
            prepared = {}
            for task, engine in jobs:
                label = f'{cells}/{task}/{engine}'
                prior = state['runs'].get(label, {})
                path = Path(prior.get('output_path', ''))
                if prior.get('status') == 'success' and path.is_file() and file_hash(path) == prior['output_sha256']:
                    continue
                if task not in prepared:
                    prepared[task] = transformed(source, task, config, output / 'shared' / str(cells) / task)
                result = run_worker(output / 'runs' / label, config, source, prepared[task], task, engine)
                state['runs'][label] = result
                atomic(state_path, state)
                print(label, result['status'], result.get('read_to_png_s', result.get('error', '')), flush=True)
        records = list(state['runs'].values())
        fields = list(dict.fromkeys(key for row in records for key in row))
        with (output / 'benchmark_runs.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
        counts = Counter(row['status'] for row in records)
        print(json.dumps(counts), flush=True)
        if counts.get('success') != len(records):
            raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--targets', type=int, nargs='+', default=[2500, 5000, 10000])
    parser.add_argument('--full', action='store_true', help='also measure both block-mean cases on all cells')
    parser.add_argument('--pixels', type=int, default=2048)
    parser.add_argument('--engines', nargs='+', type=canonical_engine, choices=ENGINES, default=ENGINES)
    run(parser.parse_args())
