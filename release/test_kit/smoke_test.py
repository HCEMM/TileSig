"""Small installed-package CPU tests. Always write a report; never run benchmarks."""
import argparse
import contextlib
import hashlib
import importlib.metadata as md
import io
import json
from pathlib import Path
import platform
import struct
import sys
import time

ROOT = Path(__file__).resolve().parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument('--base', action='store_true', help='skip optional H5AD and graph clustering')
    profiles.add_argument('--single-cell', action='store_true', help='also test the installed single-cell extra')
    args = parser.parse_args(argv)
    profile = 'base' if args.base else 'single-cell' if args.single_cell else 'h5ad'
    out = ROOT / 'test-results'
    out.mkdir(exist_ok=True)
    figures = out / 'figures with spaces – café'
    figures.mkdir(exist_ok=True)
    report = {'software': 'tilesig', 'platform': platform.system(),
              'os_release': platform.release(), 'machine': platform.machine(),
              'python': platform.python_version(), 'python_implementation': platform.python_implementation(),
              'python_bitness': 8 * struct.calcsize('P'), 'profile': profile, 'cpu_only': True,
              'checks': {}, 'packages': {}, 'artifacts': [],
              'not_tested': ['GPU', 'Tk GUI', 'browser interaction', 'large data/performance',
                             'full R equivalence'], 'user_data_used': False}
    for name in ('tilesig', 'numpy', 'pandas', 'scipy', 'opencv-python',
                 'scikit-learn', 'fastcluster', 'resvg-py', 'reportlab', 'matplotlib', 'Pillow',
                 'anndata', 'h5py', 'networkx', 'igraph', 'leidenalg'):
        try:
            report['packages'][name] = md.version(name)
        except md.PackageNotFoundError:
            report['packages'][name] = None
    capture = io.StringIO()

    def check(name, operation):
        started = time.monotonic()
        try:
            detail = operation()
            result = {'status': 'passed', 'detail': detail}
        except Exception as error:
            result = {'status': 'failed', 'error': type(error).__name__ + ': ' + str(error)}
        result['seconds'] = round(time.monotonic() - started, 3)
        report['checks'][name] = result

    with contextlib.redirect_stdout(capture), contextlib.redirect_stderr(capture):
        def imports():
            global ts, np, pd
            import tilesig as ts
            import numpy as np
            import pandas as pd
            assert ts.__version__ == md.version('tilesig')
            assert not any(name.startswith(('matplotlib.pyplot', 'PyComplexHeatmap')) for name in sys.modules)
            return {'version': ts.__version__, 'native_backend': 'OpenCV/NumPy + native SVG/PDF'}
        check('installed_api_import', imports)

        if report['checks']['installed_api_import']['status'] == 'passed':
            frame = pd.DataFrame(np.random.default_rng(12).normal(size=(12, 8)),
                                 index=[f'Gene α {i}' for i in range(12)],
                                 columns=[f'Sample {i}' for i in range(8)])
            opts = dict(z_score=False, row_cluster=False, col_cluster=False,
                        dpi=120, width=70, height=45, use_gpu=False)

            def svg_rasterization():
                from PIL import Image
                from resvg_py import svg_to_bytes
                svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="8" height="4">'
                       '<rect width="4" height="4" fill="#153c61"/></svg>')
                payload = svg_to_bytes(svg_string=svg, dpi=96.0, background='#ffffff',
                                       shape_rendering='crisp_edges', image_rendering='optimize_speed')
                with Image.open(io.BytesIO(payload)) as image:
                    assert image.format == 'PNG' and image.size == (8, 4)
                    rgb = image.convert('RGB')
                    assert rgb.getpixel((1, 1)) == (21, 60, 97)
                    assert rgb.getpixel((6, 1)) == (255, 255, 255)
                return 'resvg-py rendered a vector SVG to a PNG with the expected dimensions and colors.'
            check('svg_rasterization', svg_rasterization)

            def dense():
                import xml.etree.ElementTree as ET
                plot = ts.Heatmap(frame, name='Signal', show_rownames=True, show_colnames=True, **opts)
                for extension in ('png', 'svg', 'pdf'):
                    plot.save(figures / ('dense.' + extension))
                svg = ET.parse(figures / 'dense.svg')
                assert 'Gene α 0' in ''.join(svg.getroot().itertext())
                return 'Dense PNG/SVG/PDF; spaces and Unicode in output path and labels; static SVG saved.'
            check('dense_exports_unicode_paths', dense)

            def clustered():
                plot = ts.Heatmap(frame, z_score=False, row_split=1, column_split=1,
                                  cluster_method='complete', dpi=120, width=70, height=45,
                                  use_gpu=False, random_state=12)
                np.testing.assert_array_equal(np.sort(ts.row_order(plot)), np.arange(len(frame)))
                assert ts.row_dend(plot).shape == (len(frame) - 1, 4)
                plot.save(figures / 'clustered.svg')
                return 'Full complete-linkage row/column clustering on CPU; permutation/linkage shape checked.'
            check('cpu_clustering', clustered)

            def annotation():
                metadata = pd.DataFrame({'Group': ['A'] * 4 + ['B'] * 4}, index=frame.columns)
                top = ts.HeatmapAnnotation(df=metadata, col={'Group': {'A': '#4477AA', 'B': '#EE6677'}})
                ts.Heatmap(frame, top_annotation=top, **opts).save(figures / 'annotated.pdf')
                cfg = ts.HeatmapConfig(z_score=False, row_cluster=False, col_cluster=False, use_gpu=False)
                path = out / 'configuration.yaml'
                cfg.to_yaml(path)
                assert ts.HeatmapConfig.from_yaml(path) == cfg
                return 'Source-ID-bound annotation and UTF-8 YAML roundtrip.'
            check('annotations_configuration', annotation)

            def sparse():
                from scipy.sparse import csr_matrix
                with ts.as_matrix_source(csr_matrix(frame.to_numpy()), row_names=frame.index,
                                         column_names=frame.columns) as source:
                    plot = ts.SourceHeatmap(source, z_score=False, row_cluster=False,
                                            col_cluster=False, use_gpu=False, dpi=120,
                                            width_mm=70, height_mm=45)
                    plot.save(figures / 'sparse.png')
                    assert plot.memory_report['path'] == 'bounded source'
                return 'Sparse bounded-source PNG; memory path checked.'
            check('sparse_source', sparse)

            if args.base:
                report['checks']['backed_h5ad'] = {'status': 'skipped', 'reason': '--base installation'}
            else:
                def h5ad():
                    import anndata as ad
                    from scipy.sparse import csr_matrix
                    path = out / 'synthetic-input.h5ad'
                    ad.AnnData(csr_matrix(frame.to_numpy().T),
                               obs=pd.DataFrame(index=frame.columns),
                               var=pd.DataFrame(index=frame.index)).write_h5ad(path)
                    with ts.H5Data(path, backed='r') as data:
                        source = data.matrix_source().subset(rows=slice(0, 6), columns=slice(0, 4))
                        plot = ts.SourceHeatmap(source, z_score=False, row_cluster=False,
                                                col_cluster=False, use_gpu=False, dpi=120,
                                                width_mm=70, height_mm=45)
                        plot.save(figures / 'backed-h5ad.pdf')
                        assert plot.memory_report['path'] == 'bounded source'
                    return 'Synthetic backed H5AD -> lazy source subset -> native PDF.'
                check('backed_h5ad', h5ad)

            if args.single_cell:
                def single_cell_clustering():
                    from scipy.sparse import csr_matrix
                    members = np.repeat([0, 1], 3)
                    weights = (members[:, None] == members).astype(float)
                    np.fill_diagonal(weights, 0)
                    graph = csr_matrix(weights)
                    ids = pd.Index([f'Cell α {i}' for i in range(len(members))])
                    for method, backend in (('leiden', 'leidenalg/igraph'), ('louvain', 'networkx')):
                        result = ts.cluster_cells(graph, cell_ids=ids, method=method, random_state=14)
                        assert result.labels.index.equals(ids)
                        assert result.labels.tolist() == members.astype(str).tolist()
                        assert result.report['backend'] == backend
                    return 'Leiden and Louvain recovered two disconnected communities with their cell IDs.'
                check('single_cell_clustering', single_cell_clustering)
            else:
                report['checks']['single_cell_clustering'] = {
                    'status': 'skipped', 'reason': 'enable --single-cell with the optional dependencies installed',
                }

            def files():
                import xml.etree.ElementTree as ET
                from PIL import Image
                expected = ['dense.png', 'dense.svg', 'dense.pdf', 'clustered.svg',
                            'annotated.pdf', 'sparse.png'] + ([] if args.base else ['backed-h5ad.pdf'])
                for name in expected:
                    path = figures / name
                    payload = path.read_bytes()
                    assert len(payload) > 100, name
                    if path.suffix == '.svg':
                        assert ET.parse(path).getroot().tag.endswith('svg')
                    elif path.suffix == '.pdf':
                        assert payload.startswith(b'%PDF-')
                    else:
                        image = np.asarray(Image.open(path).convert('RGB'))
                        assert np.ptp(image) > 0, name
                    report['artifacts'].append({'path': str(path.relative_to(ROOT)),
                                                'bytes': len(payload),
                                                'sha256': hashlib.sha256(payload).hexdigest()})
                return 'Nonempty PNGs, valid SVG XML and PDF headers; visual inspection still required.'
            check('export_files', files)

    report['success'] = all(item['status'] != 'failed' for item in report['checks'].values())
    def redact(text):
        return text.replace(str(ROOT), '<test-kit>').replace(str(Path.home()), '<home>')
    def redact_values(value):
        if isinstance(value, str):
            return redact(value)
        if isinstance(value, dict):
            return {key: redact_values(item) for key, item in value.items()}
        if isinstance(value, list):
            return [redact_values(item) for item in value]
        return value
    (out / 'smoke.log').write_text(redact(capture.getvalue()), encoding='utf-8')
    (out / 'report.json').write_text(json.dumps(redact_values(report), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('PASS' if report['success'] else 'FAIL', '- report:', out / 'report.json')
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
