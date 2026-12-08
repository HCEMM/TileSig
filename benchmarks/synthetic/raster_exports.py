"""Compare matched raster-body PNG, PDF or SVG exports from loaded synthetic data."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from xml.etree import ElementTree

import numpy as np

from benchmarks.synthetic.data import ENGINES, finite_overview, generate, load_profile, matrix_digest
from benchmarks.synthetic.report import csv_write
from benchmarks.synthetic.run import BASE, atomic, environment, geometry, source_manifest, supervise, validate_png
from validation.benchmark_suite.runner import runner_lease


def digest_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def raster_shapes(path, output_format):
    if output_format == 'pdf':
        lines = subprocess.run(['pdfimages', '-list', str(path)], check=True,
                               capture_output=True, text=True).stdout.splitlines()[2:]
        return [(int(fields[3]), int(fields[4])) for line in lines if (fields := line.split())[2] == 'image']
    svg = ElementTree.parse(path).getroot()
    images = svg.findall('.//{http://www.w3.org/2000/svg}image')
    return [(round(float(image.attrib['width'].removesuffix('px'))),
             round(float(image.attrib['height'].removesuffix('px')))) for image in images]


def validate_export(path, fmt, run_dir, worker, pixels, expected_digest):
    if not np.allclose(worker['body_bbox_px'][2:], [pixels, pixels], rtol=0, atol=1):
        raise ValueError('expected heatmap body size was not retained')
    if fmt == 'png':
        validate_png(path, worker['canvas_px'], worker['body_bbox_px'])
    else:
        shapes = raster_shapes(path, fmt)
        monolithic = any(abs(w - pixels) <= 1 and abs(h - pixels) <= 1 for w, h in shapes)
        tiles = worker.get('render_report', {}).get('cpu_tiles')
        tiled = (len(shapes) == tiles and all(0 < w <= pixels and 0 < h <= pixels for w, h in shapes)
                 and sum(w * h for w, h in shapes) == pixels ** 2)
        if not (monolithic or tiled):
            raise ValueError('expected raster size is absent from output file')
    if worker['engine'] == 'r_complexheatmap':
        raw = run_dir / 'actual.f64'
        matrix = np.fromfile(raw, dtype='<f8').reshape((pixels, pixels), order='F')
        worker['effective_input_sha256'] = matrix_digest(matrix)
        raw.unlink()
    if worker['effective_input_sha256'] != expected_digest:
        raise ValueError('a different float32 block-mean matrix reached the renderer')


def validated_fields(directory, artifact, fmt, worker, status, overview_hash):
    return dict(loaded_to_export_s=worker[f'loaded_to_{fmt}_s'],
                block_mean_s=worker['block_mean_s'], draw_to_export_s=worker[f'render_{fmt}_s'],
                peak_rss_mib=status['sampled_tree_rss_measured_mib'],
                file_bytes=artifact.stat().st_size, package_version=worker['library_version'],
                overview_sha256=overview_hash, output_path=str(artifact.relative_to(directory)),
                output_sha256=digest_file(artifact))


def run(directory, side, pixels, formats=('pdf', 'svg')):
    directory = directory.resolve()
    with runner_lease(Path('/tmp/tilesig-benchmark-lease')):
        directory.mkdir(parents=True, exist_ok=False)
        cfg = load_profile('matrix_options')
        cfg.update(shape=[side, side], body_px=[pixels, pixels], feature_level='L0',
                   limits=[-2.5, 2.5], dpi=72, annotation_count=0, requested_dtype='float32',
                   task='common_mean_overview', mode='loaded_to_export')
        cfg.update(geometry(cfg, cfg, cfg['limits']))
        binary = directory / '.input.bin'
        original = directory / '.source.npy'
        records = []
        try:
            if side == 10_000:
                from output.area_resize_10000.compare_area_resize import create_input

                create_input(original)
                matrix = np.load(original, mmap_mode='r')
                generator_path = Path(sys.modules[create_input.__module__].__file__)
                generator = str(generator_path)
                generator_hash = digest_file(generator_path)
                original_numpy_hash = digest_file(original)
            else:
                matrix = generate((side, side), 'normal', 1001, 'float32', {})
                generator = 'benchmarks.synthetic.data.generate(normal)'
                generator_hash = digest_file(BASE / 'data.py')
                original_numpy_hash = None
            matrix.T.astype('<f4', copy=False).tofile(binary)
            overview_hash = matrix_digest(finite_overview(matrix, (pixels, pixels)))
            del matrix
            input_hash = digest_file(binary)
            manifest = dict(
                session_utc=datetime.now(timezone.utc).isoformat(), seed=1001,
                source_generator=generator, source_generator_sha256=generator_hash,
                source_numpy_file_sha256=original_numpy_hash,
                input_sha256=input_hash, overview_sha256=overview_hash,
                block_mean='disjoint floor-ended two-axis means; float64 sums and float32 mean values',
                output_storage='regular files on the experiment directory filesystem',
                timing='after input load through native output file close, including BlockMean',
                config=cfg, environment=environment(), source_hashes=source_manifest(),
                formats=formats, planned_runs=len(ENGINES) * len(formats),
            )
            atomic(directory / 'manifest.json', manifest)
            schedules = [(fmt, ENGINES[::-1] if index % 2 else ENGINES)
                         for index, fmt in enumerate(formats)]
            for fmt, engines in schedules:
                for engine in engines:
                    name = f'{engine}_{fmt}'
                    run_dir = directory / name
                    run_dir.mkdir()
                    config = run_dir / 'config.json'
                    task = {**cfg, 'engine': engine, 'output_format': fmt,
                            'input_path': str(binary), 'run_dir': str(run_dir)}
                    atomic(config, task)
                    if engine == 'r_complexheatmap':
                        command = [shutil.which('Rscript') or 'Rscript', '--vanilla', str(BASE / 'worker.R')]
                    else:
                        command = [sys.executable, str(BASE / 'worker.py')]
                    status = supervise([*command, str(config)], run_dir / 'process.log', task)
                    row = dict(engine=engine, format=fmt, matrix_side=side, body_pixels=pixels, dpi=cfg['dpi'],
                               input_sha256=input_hash,
                               **status)
                    receipt = run_dir / 'worker.json'
                    artifact = run_dir / f'output.{fmt}'
                    if row['status'] == 'success':
                        if not receipt.exists():
                            row.update(status='error', error='worker receipt missing')
                        else:
                            worker = json.loads(receipt.read_text())
                            row.update(status=worker['status'], error=worker.get('error', ''))
                            if worker['status'] == 'success':
                                try:
                                    validate_export(artifact, fmt, run_dir, {**worker, 'engine': engine},
                                                    pixels, overview_hash)
                                except (ValueError, OSError, subprocess.CalledProcessError, ElementTree.ParseError) as exc:
                                    row.update(status='validation_failed', error=str(exc))
                                else:
                                    row.update(validated_fields(directory, artifact, fmt, worker,
                                                                status, overview_hash))
                    records.append(row)
                    atomic(directory / 'benchmark_runs.json', records)
                    csv_write(directory / 'benchmark_runs.csv', records)
                    print(name, row['status'], row.get('loaded_to_export_s', row['error']), flush=True)
        finally:
            binary.unlink(missing_ok=True)
            original.unlink(missing_ok=True)
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--side', type=int, default=10_000)
    parser.add_argument('--pixels', type=int, default=2_048)
    parser.add_argument('--formats', nargs='+', choices=('png', 'pdf', 'svg'), default=['pdf', 'svg'])
    args = parser.parse_args()
    if not 0 < args.pixels < args.side <= 10_000:
        parser.error('require 0 < pixels < side <= 10000')
    if len(set(args.formats)) != len(args.formats):
        parser.error('specify each format once')
    records = run(args.output, args.side, args.pixels, args.formats)
    sys.exit(any(row['status'] != 'success' for row in records))
