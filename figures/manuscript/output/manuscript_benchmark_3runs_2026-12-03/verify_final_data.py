"""Independent final audit of selected benchmark records and rendered statistics.

Uses Python's standard library only. Run after all measurements AND rendering.
The script never rehashes source input matrices or invokes renderers/workers.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
PACKAGES = ('TileSig', 'PyComplexHeatmap', 'R ComplexHeatmap')
SYNTHETIC_SIZES = (10, 100, 1000, 2500, 5000, 10000)
RNA_SIZES = (2400, 10000, 50000, 71752)
STAGE_COUNTS = {'synthetic': 54, 'raster': 18, 'fetal': 36, 'vector': 18}
METRICS = ('time_s', 'rss_gib', 'file_mib', 'ward_s')
PRETTY = {'tilesig': 'TileSig', 'signalmap': 'TileSig', 'native_tiled': 'TileSig',
          'pycomplexheatmap': 'PyComplexHeatmap', 'pycomplex': 'PyComplexHeatmap',
          'py': 'PyComplexHeatmap', 'r_complexheatmap': 'R ComplexHeatmap', 'r': 'R ComplexHeatmap'}
INPUT_SUFFIXES = {'.npy', '.h5ad', '.h5mu', '.bin', '.f32', '.f64'}


def load(path):
    with Path(path).open() as stream:
        return json.load(stream)


def rows(payload):
    return payload['runs'] if isinstance(payload, dict) else payload


def key(row):
    return (row['family'], row['package'], int(row['size']), row['format'], row['body'])


def expected_keys():
    return ({('synthetic', p, n, 'PNG', 'full_input') for p in PACKAGES for n in SYNTHETIC_SIZES}
            | {('rna', p, n, 'PNG', 'full_input') for p in PACKAGES for n in RNA_SIZES}
            | {('export', p, 10000, f, b) for p in PACKAGES
               for f in ('PDF', 'SVG') for b in ('BlockMean', 'Full vector')})


def independently_describe(values):
    """Standard-library inclusive quartiles equal linear interpolation at n=3."""
    values = sorted(float(v) for v in values)
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError('Statistics require nonempty finite observations')
    if len(values) == 1:
        q1 = q3 = values[0]
    else:
        q1, _, q3 = statistics.quantiles(values, n=4, method='inclusive')
    return {'n': len(values), 'min': min(values), 'q1': q1,
            'median': statistics.median(values), 'q3': q3, 'max': max(values)}


def close(a, b):
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


class Audit:
    def __init__(self, root):
        self.root = root
        self.errors = []
        self.checks = Counter()
        self.hash_cache = {}
        self.skipped_inputs = []
        self.stage_rows = {}

    def require(self, condition, message, category):
        self.checks[category] += 1
        if not condition:
            self.errors.append(message)
        return bool(condition)

    def sha(self, path):
        path = Path(path).resolve()
        if path not in self.hash_cache:
            with path.open('rb') as stream:
                self.hash_cache[path] = hashlib.file_digest(stream, 'sha256').hexdigest()
        return self.hash_cache[path]

    def resolve(self, name):
        path = Path(name)
        return path if path.is_absolute() else self.root / path

    def marker_checks(self):
        details = {}
        for stage, count in STAGE_COUNTS.items():
            marker_path = self.root / 'data' / f'{stage}_complete.json'
            data_path = self.root / 'data' / f'{stage}_runs.json'
            marker = load(marker_path)
            selected = rows(load(data_path))
            self.stage_rows[stage] = selected
            self.require(len(selected) == count, f'{stage}: selected record count {len(selected)} != {count}', 'stage_counts')
            hashes = marker.get('hashes')
            self.require(isinstance(hashes, dict) and bool(hashes), f'{stage}: completion marker has no generic hashes', 'marker_structure')
            checked = 0
            for name, expected in (hashes or {}).items():
                path = self.resolve(name)
                if path.suffix.lower() in INPUT_SUFFIXES:
                    self.skipped_inputs.append(str(path))
                    continue
                if not self.require(path.is_file(), f'{stage}: marked file missing: {path}', 'marker_hashes'):
                    continue
                self.require(self.sha(path) == expected, f'{stage}: marked SHA mismatch: {path}', 'marker_hashes')
                checked += 1
            self.require(any(self.resolve(name).resolve() == data_path.resolve() for name in (hashes or {})),
                         f'{stage}: selected JSON is absent from completion hashes', 'marker_structure')
            details[stage] = {'selected_records': len(selected), 'hash_entries': len(hashes or {}), 'files_checked': checked}
        return details

    def selected_checks(self, selected):
        self.require(len(selected) == 126, f'all_runs contains {len(selected)} records, expected126', 'selected_counts')
        groups = defaultdict(list)
        for i, row in enumerate(selected):
            missing = set(('family', 'package', 'size', 'format', 'body', 'repeat', 'status', *METRICS)) - set(row)
            if not self.require(not missing, f'record{i}: missing fields {sorted(missing)}', 'schema'):
                continue
            k = key(row); groups[k].append(row)
            status = row['status']
            self.require(status in ('complete', 'guard_stop'), f'{k}: invalid final status {status}', 'statuses')
            self.require(isinstance(row['repeat'], int) and not isinstance(row['repeat'], bool), f'{k}: repeat is not an integer', 'schema')
            self.require(isinstance(row['rss_gib'], (int, float)) and math.isfinite(row['rss_gib']) and row['rss_gib'] > 0,
                         f'{k}: RSS is not finite positive', 'metrics')
            if status == 'complete':
                for field in ('time_s', 'file_mib'):
                    value = row[field]
                    self.require(isinstance(value, (int, float)) and math.isfinite(value) and value > 0,
                                 f'{k}: completed {field} is not finite positive', 'metrics')
            elif status == 'guard_stop':
                self.require(row['time_s'] is None and row['file_mib'] is None,
                             f'{k}: guard stop has completed time or file size', 'censoring')
                self.require(k[0] == 'export' and k[4] == 'Full vector', f'{k}: unexpected guarded workload', 'censoring')
            if k[0] == 'rna' and status == 'complete':
                ward = row['ward_s']
                self.require(isinstance(ward, (int, float)) and 0 <= ward <= row['time_s'], f'{k}: invalid Ward subinterval', 'metrics')
        want = expected_keys()
        self.require(set(groups) == want, f'42-key mismatch: missing={sorted(want-set(groups))}; extra={sorted(set(groups)-want)}', 'group_keys')
        for k, members in groups.items():
            self.require(len(members) == 3 and {r['repeat'] for r in members} == {1, 2, 3}, f'{k}: repeats are not exactly1,2,3', 'group_repeats')
            self.require(len({r['status'] for r in members}) == 1, f'{k}: mixed completion requires explicit censoring review', 'censoring')
        stage_concat = [r for part in self.stage_rows.values() for r in part]
        canonical = lambda r: json.dumps(r, sort_keys=True, separators=(',', ':'))
        self.require(Counter(map(canonical, selected)) == Counter(map(canonical, stage_concat)),
                     'all_runs differs from union of four stage lists', 'stage_union')
        return groups

    def summary_checks(self, groups, summary_path):
        payload = load(summary_path)
        self.require(payload.get('layout_only') is False, 'Renderer summary is a layout rehearsal, not measured output', 'summary')
        summaries = payload.get('settings', [])
        by_key = {}
        for item in summaries:
            k = tuple(item['key'])
            self.require(k not in by_key, f'duplicate renderer-summary key: {k}', 'summary')
            by_key[k] = item
        self.require(set(by_key) == expected_keys(), 'Renderer summary does not contain exactly42 expected settings', 'summary')
        compared = 0
        for k, members in groups.items():
            if k not in by_key:
                continue
            actual = by_key[k]
            completed = [r for r in members if r['status'] == 'complete']
            self.require(actual.get('attempted') == 3 and actual.get('completed') == len(completed), f'{k}: summary attempted/completed count mismatch', 'summary')
            for metric in METRICS:
                eligible = members if metric == 'rss_gib' else completed
                values = [r[metric] for r in eligible if r.get(metric) is not None]
                observed = actual.get(metric)
                if not values:
                    self.require(observed is None, f'{k}/{metric}: absent endpoint became summary data', 'summary_stats')
                    continue
                expected = independently_describe(values)
                self.require(len(values) == 3, f'{k}/{metric}: endpoint has n={len(values)}, expected3', 'summary_stats')
                if not self.require(isinstance(observed, dict), f'{k}/{metric}: missing distribution', 'summary_stats'):
                    continue
                for stat, target in expected.items():
                    self.require(observed.get(stat) == target if stat == 'n' else close(observed.get(stat), target),
                                 f'{k}/{metric}/{stat}: renderer={observed.get(stat)} independent={target}', 'summary_stats')
                compared += 1
        return {'settings': len(by_key), 'distributions_compared': compared, 'method': 'statistics.quantiles(method=inclusive), statistics.median; no renderer/numpy helpers imported'}

    def bools(self, item, fields, label):
        for field in fields:
            self.require(item.get(field) is True, f'{label}: {field} is not boolean true', 'raw_numeric_order')

    def raw_checks(self):
        counts = Counter()
        checkpoint = load(self.root/'synthetic/checkpoint.json')['runs']
        for run in checkpoint.values():
            self.require(run.get('status') == 'success', f'synthetic{run.get("run_id")}: not successful', 'raw_status')
            self.bools(run, ('numeric_pass', 'order_pass', 'validation_pass'), 'synthetic '+run.get('run_id', '?'))
            counts['synthetic'] += 1
        for repeat in (1, 2, 3):
            selected = [r for r in load(self.root/'raster/combined_runs.json') if r['repeat_id'] == repeat]
            for run in selected:
                match = None
                for directory in sorted((self.root/'raster').glob(f'repeat{repeat}*')):
                    receipt = directory/'benchmark_runs.json'
                    if not receipt.exists(): continue
                    candidates = [r for r in load(receipt) if r['engine'] == run['engine'] and r['format'] == run['format']]
                    if any(close(r.get('loaded_to_export_s'), run.get('loaded_to_export_s')) and r.get('output_sha256') == run.get('output_sha256') for r in candidates):
                        match = directory/f'{run["engine"]}_{run["format"]}'/'worker.json'; break
                if not self.require(match is not None and match.is_file(), f'raster{repeat}/{run["engine"]}/{run["format"]}: selected worker receipt absent', 'raw_status'):
                    continue
                self.bools(load(match), ('numeric_pass', 'order_pass'), str(match.relative_to(self.root)))
                counts['raster'] += 1
        for path in sorted((self.root/'fetal_rna/results/receipts').glob('*.json')):
            run = load(path)
            self.require(run.get('status') == 'complete', f'RNA receipt not complete: {path.name}', 'raw_status')
            self.bools(run, ('numeric_pass', 'order_pass'), 'RNA '+path.name)
            counts['fetal'] += 1
        for repeat in (1, 2, 3):
            for engine in ('signalmap', 'py', 'r'):
                for fmt in ('pdf', 'svg'):
                    path = self.root/'vector'/f'repeat{repeat}'/f'{engine}_{fmt}_vector.json'
                    run = load(path)
                    status = run['status']
                    self.require(status in ('success', 'memory_limit'), f'{path.name}: unexpected raw vector status{status}', 'raw_status')
                    if engine == 'r' and fmt == 'pdf':
                        self.require(run.get('time_budget_s') == 278 and run.get('memory_budget_bytes') is None, 'R PDF historical278s/no-memory-guard exception changed', 'raw_guards')
                    else:
                        self.require(run.get('time_budget_s') is None and run.get('memory_budget_bytes') == 55_000_000_000,
                                     f'{path.name}: historical vector guard changed', 'raw_guards')
                    if status == 'success':
                        self.bools(run, ('exact_unclustered_order',), str(path.relative_to(self.root)))
                        if engine == 'signalmap':
                            self.require(run.get('vector_cells') == 100_000_000, f'{path.name}: native vector cell verification missing', 'raw_numeric_order')
                    else:
                        self.require(run.get('observed_worker_and_output_peak_bytes', 0) > 55_000_000_000,
                                     f'{path.name}: memory-limit stop lacks observed threshold crossing', 'raw_guards')
                    counts['vector'] += 1
        for stage, count in STAGE_COUNTS.items():
            self.require(counts[stage] == count, f'{stage}: raw receipt count{counts[stage]} != {count}', 'raw_counts')
        return dict(counts)

    def attempts(self, selected):
        archives = sorted((self.root/'fetal_rna/failed_attempts').glob('*/preservation_manifest.json'))
        failed = []
        for path in archives:
            meta = load(path)
            for item in meta.get('files', []):
                archived = Path(item['archived'])
                self.require(archived.is_file() and self.sha(archived) == item['sha256'], f'preserved failed-attempt evidence changed: {archived}', 'failed_attempt_hashes')
            failed.append({'case': meta.get('case'), 'status': meta.get('status'), 'manifest': str(path.relative_to(self.root))})
        smoke = self.root/'preflight_smoke/approved_adapters/checkpoint.json'
        smoke_count = len(load(smoke)['runs']) if smoke.exists() else None
        self.require(smoke_count == 3, f'actual-adapter preflight worker count{smoke_count} !=3', 'attempt_accounting')
        return {'retained_logical_observations': len(selected),
                'additional_preserved_failed_attempts': len(failed),
                'physical_benchmark_worker_launches': len(selected)+len(failed),
                'separate_actual_adapter_preflight_workers': smoke_count,
                'separate_native_controller_smoke_probe': (self.root/'preflight_smoke/frozen_native.png').exists(),
                'failed_attempts': failed,
                'note': 'Physical benchmark launches are selected logical observations plus preserved failed attempts; preflight workers/probe are excluded. This assumes every nonselected measured attempt is preserved in failed_attempts.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=HERE)
    parser.add_argument('--summary', type=Path)
    parser.add_argument('--output-prefix', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    summary = args.summary.resolve() if args.summary else root/'final/summary.json'
    prefix = args.output_prefix.resolve() if args.output_prefix else root/'qa/final_independent_data_audit'
    audit = Audit(root)
    report = {'created_utc': datetime.now(timezone.utc).isoformat(), 'auditor': str(Path(__file__).resolve()),
              'root': str(root), 'summary': str(summary), 'input_matrices_rehashed': False}
    try:
        state = load(root/'run_state.json')
        if state.get('status') not in ('measurements_complete', 'completed', 'complete'):
            raise RuntimeError(f'Measurements are not final: run_state.status={state.get("status")}')
        if independently_describe([9.,1.,3.]) != {'n':3,'min':1.,'q1':2.,'median':3.,'q3':6.,'max':9.}:
            raise RuntimeError('Independent-statistics analytical self-check failed')
        report['stage_markers'] = audit.marker_checks()
        selected = rows(load(root/'data/all_runs.json'))
        groups = audit.selected_checks(selected)
        report['summary_comparison'] = audit.summary_checks(groups, summary)
        report['raw_success_flags_checked'] = audit.raw_checks()
        report['attempt_accounting'] = audit.attempts(selected)
        report['actual_counts'] = {'selected_records': len(selected), 'settings': len(groups),
                                  'statuses': dict(Counter(r['status'] for r in selected)),
                                  'homogeneous_complete_groups': sum(all(r['status']=='complete' for r in g) for g in groups.values()),
                                  'homogeneous_guarded_groups': sum(all(r['status']=='guard_stop' for r in g) for g in groups.values())}
        report['per_stage_statuses'] = {s: dict(Counter(r['status'] for r in part)) for s, part in audit.stage_rows.items()}
    except Exception as exc:
        audit.errors.append(f'{type(exc).__name__}: {exc}')
    report.update(passed=not audit.errors, errors=audit.errors, check_counts=dict(audit.checks),
                  unique_files_rehashed=len(audit.hash_cache), skipped_input_hashes=audit.skipped_inputs,
                  limitations=['Input matrices are not rehashed; prior preflight/frozen identities are relied upon.',
                               'This audit checks records/statistics/output identity and raw flags, not artwork layout or decoded heatmap values.'])
    prefix.parent.mkdir(parents=True, exist_ok=True)
    prefix.with_suffix('.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    md = ['# Független végső adataudit', '', '**Eredmény: '+('MEGFELELT' if report['passed'] else 'NEM FELELT MEG')+'**', '',
          f"Ellenőrzés ideje: {report['created_utc']}", '',
          'A statisztikai ellenőrzés Python statistics függvényekkel történt, a renderer és NumPy statisztikai segédjeinek importálása nélkül. A teljes inputmátrixokat nem hash-eltük újra.', '']
    if 'actual_counts' in report:
        c=report['actual_counts'];a=report['attempt_accounting']
        md += [f"- Megtartott rekord: {c['selected_records']}; beállításcsoport: {c['settings']}; csoportonként három egyedi ismétlés.",
               f"- Tényleges státuszok: `{json.dumps(c['statuses'],sort_keys=True)}`.",
               f"- Fizikai benchmark-workerindítás: {a['physical_benchmark_worker_launches']}; ebből megőrzött többletkísérlet: {a['additional_preserved_failed_attempts']}.",
               f"- Külön preflight-worker: {a['separate_actual_adapter_preflight_workers']}; a natív controller-smoke külön probe.",
               f"- Önállóan összevetett eloszlások: {report['summary_comparison']['distributions_compared']}.", '']
    md += [f"Egyedi ellenőrzött fájlhashek: {report['unique_files_rehashed']}.", '']
    if audit.errors: md += ['## Hibák', ''] + ['- '+e for e in audit.errors] + ['']
    md += ['## Értelmezési határok', '',
           '- A guard stop nem befejezett export és nem bizonyított OOM; ideje és végleges fájlmérete hiányzó adat.',
           '- Az R PDF történeti kivétel: 278 s időkorlát, memóriaguard nélkül. A többi teljes vektoros eset 55 milliárd bájtos RSS + swap + memfd guardot használ.',
           '- Az egyszeri RNA hostmemória-guard miatti pluszkísérletet a kiválasztott három sikeres megfigyeléstől külön kell közölni.',
           '- A vizuális tördelés külön ellenőrzés tárgya.']
    prefix.with_suffix('.md').write_text('\n'.join(md)+'\n')
    print(json.dumps({'passed':report['passed'],'errors':len(audit.errors),'json':str(prefix.with_suffix('.json')),'markdown':str(prefix.with_suffix('.md'))}))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
