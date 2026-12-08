"""Cluster shuffled synthetic regions using panel-level mean signals.

K-means uses the region-by-panel arithmetic bin means, with population z-scores
of those summary columns; it does not cluster complete positional shapes.
Generated truth labels are deliberately not supplied. The three displayed
clusters are illustrative numerical groups, not discovered biological types.
Output: PNG, SVG and PDF. Run: python 16_signal_kmeans.py [output_directory]
"""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import tilesig as ts

SEED = 20261117
DPI = 180
GROUP_ORDER = ['Narrow', 'Broad', 'Paired']
GROUP_COLORS = {'Narrow': '#145A55', 'Broad': '#457DA8', 'Paired': '#B59038'}


def synthetic_signals(positions, *, n_regions=240, flanks=False):
    """Finite nonnegative illustrative values; these are not assay measurements."""
    rng = np.random.default_rng(SEED)
    ids = pd.Index([f'region_{i + 1:03d}' for i in range(n_regions)], name='region')
    labels = np.repeat(GROUP_ORDER, n_regions // 3)
    groups = pd.Series(labels, index=ids, name='pattern')
    x = np.asarray(positions, dtype=float)[None, :]
    shift = rng.normal(0, 95, (n_regions, 1))
    amplitude = rng.uniform(.84, 1.16, (n_regions, 1))
    width_factor = rng.uniform(.88, 1.12, (n_regions, 1))
    patterns = []
    for i, label in enumerate(labels):
        xx = x[0] - shift[i, 0]
        scale = width_factor[i, 0]
        if label == 'Narrow':
            shape = np.exp(-.5 * (xx / (340 * scale)) ** 2)
        elif label == 'Broad':
            shape = np.exp(-.5 * (xx / (1500 * scale)) ** 2)
        else:
            shape = (.85 * np.exp(-.5 * ((xx - 1100) / (390 * scale)) ** 2)
                     + np.exp(-.5 * ((xx + 1100) / (390 * scale)) ** 2))
        if flanks and label == 'Broad':
            shape += .42 * (np.exp(-.5 * ((xx - 7500) / 1300) ** 2)
                            + np.exp(-.5 * ((xx + 7500) / 1300) ** 2))
        patterns.append(shape)
    patterns = np.asarray(patterns) * amplitude
    # Group-specific panel gains make arithmetic bin means informative.
    gains = np.array([[3.0, .8, 1.0], [.9, 2.7, 1.0], [1.0, .85, 3.1]])
    group_number = np.repeat(np.arange(3), n_regions // 3)
    columns = [f'bin_{int(value):+06d}' for value in positions]
    signals = {}
    for panel, name in enumerate(['Signal A', 'Signal B', 'Signal C']):
        values = (.025 + patterns * gains[group_number, panel, None]
                  + rng.uniform(0, .045, patterns.shape))
        signals[name] = pd.DataFrame(values, index=ids, columns=columns)
    assert all(frame.shape == (n_regions, len(positions)) for frame in signals.values())
    assert all(frame.index.equals(ids) for frame in signals.values())
    assert all(np.isfinite(frame.to_numpy()).all() and frame.to_numpy().min() >= 0
               for frame in signals.values())
    return signals, groups


def digest_array(values):
    values = np.ascontiguousarray(np.asarray(values, dtype='<f8'))
    return hashlib.sha256(values.tobytes()).hexdigest()


def digest_order(values):
    return hashlib.sha256('\n'.join(map(str, values)).encode('utf-8')).hexdigest()


def fingerprint(data):
    return {'matrix_sha256': {key: digest_array(frame.to_numpy())
                              for key, frame in data.matrices.items()},
            'profile_sha256': {key: digest_array(frame.to_numpy())
                               for key, frame in data.profiles.items()},
            'row_order_sha256': digest_order(data.row_order),
            'input_id_sha256': digest_order(next(iter(data.matrices.values())).index),
            'group_counts': {str(key): int(value)
                             for key, value in data.row_groups.value_counts(sort=False).items()}}


def make_plot(data, *, group_colors=GROUP_COLORS, **options):
    # This temporary visual default keeps native group-colored titles at 9 pt.
    # Restore all prior options so running this example leaves no global changes.
    previous = ts.ht_opt()
    ts.ht_opt(row_title_gp={'fontsize': 9})
    try:
        return ts.SignalHeatmap(
            data, palettes='BuGn', group_colors=group_colors,
            panel_width_mm=38, height_mm=80, profile_height_mm=21,
            gap_mm=3, position_unit='kb', dpi=DPI, use_gpu=False,
            render_backend='cpu_tiled', row_gap_mm=1.3,
            column_names_gp={'fontsize': 8.5},
            column_title_gp={'fontsize': 10},
            heatmap_legend_param={'title_gp': {'fontsize': 9},
                                 'labels_gp': {'fontsize': 8.5}},
            annotation_legend_param={'Group': {'at': list(group_colors),
                                             'title_gp': {'fontsize': 9},
                                             'labels_gp': {'fontsize': 8.5}}},
            **options)
    finally:
        ts.ht_opt(RESET=True, **previous)


def export(plot, output, stem):
    # All three formats go through the same native renderer; SVG/PDF retain text.
    for extension in ('png', 'svg', 'pdf'):
        path = output / f'{stem}.{extension}'
        plot.save(path)
        assert path.is_file() and path.stat().st_size > 100
    return {'stem': stem, 'formats': ['png', 'svg', 'pdf'],
            'color_limits': plot.color_limits, 'profile_limits': plot.profile_limits}


output = (Path(sys.argv[1]) if len(sys.argv) > 1
          else Path(__file__).resolve().parent.parent / 'assets')
output.mkdir(parents=True, exist_ok=True)

positions_bp = np.arange(-5000, 5001, 100)
signals, _ = synthetic_signals(positions_bp)
permutation = np.random.default_rng(SEED + 1).permutation(240)
signals = {name: frame.iloc[permutation].copy() for name, frame in signals.items()}
data = ts.prepare_signal_heatmap(signals, positions=positions_bp / 1000,
                                 cluster='kmeans', n_clusters=3,
                                 standardize=True, random_state=17)
assert data.report['representation'] == 'region-by-panel arithmetic bin means'
assert data.report['standardize'] and data.report['random_state'] == 17
assert len(data.group_order) == 3 and len(set(data.row_order)) == 240
assert not np.array_equal(permutation, np.arange(240))
for name, frame in signals.items():
    # Standardization affects cluster features, never the heatmap values.
    np.testing.assert_array_equal(data.matrices[name].to_numpy(), frame.to_numpy())
    np.testing.assert_allclose(data.summary_values[name], frame.mean(axis=1))
colors = dict(zip(data.group_order, GROUP_COLORS.values()))
plot = make_plot(data, group_colors=colors, shared_color_scale=True,
                 shared_profile_scale=True, color_limits=(0, 4), profile_limits=(0, 3.5))
figures = [export(plot, output, '16_signal_kmeans__clusters')]
metadata = {'id': '16_signal_kmeans', 'title': 'K-means groups from panel means',
            'seed': SEED, 'cluster_random_state': 17, 'n_regions': 240, 'n_bins': 101,
            'panel_count': 3, 'bin_spacing_bp': 100,
            'window_bp': [-5000, 5000], 'position_unit': 'kb',
            'group_source': 'kmeans; generated labels never supplied',
            'clustering_representation': data.report['representation'],
            'standardization': 'population z-score of panel summary columns only',
            'group_colors': colors, 'shuffled_input': True,
            'ordering': 'native cluster intensity ranking and within-cluster intensity sort',
            'scaling': 'shared original-unit color 0..4 and profiles 0..3.5',
            'figures': figures, **fingerprint(data)}
print('SIGNAL_EXAMPLE_METADATA=' + json.dumps(metadata, sort_keys=True))
