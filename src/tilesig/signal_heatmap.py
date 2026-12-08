"""Aligned region-by-position signal panels on the native heatmap engine.

No file readers or genomic annotation dependencies are involved. Preparation is
explicit and reusable; profile means always describe the original signal units.
"""
from collections.abc import Mapping
from copy import deepcopy

import numpy as np
import pandas as pd

from .api import Heatmap, HeatmapList, HeatmapAnnotation, rowAnnotation
from .annotations_extra import LinesAnnotation


class SignalHeatmapData:
    """Owned preparation result returned by :func:`prepare_signal_heatmap`.

    Public data properties return copies. Matrices and summary_values retain
    first-panel input row order; row_order describes the display permutation.
    Profiles have bins in rows and group_order in columns. This is an in-memory
    dense snapshot, not a disk cache or a sparse/backed matrix adapter.
    """

    def __init__(self, matrices, positions, groups, order, group_order, profiles,
                 summary_values, report):
        self._matrices = {k: v.copy(deep=True) for k, v in matrices.items()}
        self._positions = np.array(positions, dtype=float, copy=True)
        self._groups = groups.copy(deep=True)
        self._order = tuple(order)
        self._group_order = tuple(group_order)
        self._profiles = {k: v.copy(deep=True) for k, v in profiles.items()}
        self._summary_values = summary_values.copy(deep=True)
        self._report = deepcopy(report)

    @property
    def matrices(self):
        return {k: v.copy(deep=True) for k, v in self._matrices.items()}

    @property
    def positions(self):
        return self._positions.copy()

    @property
    def row_groups(self):
        return self._groups.copy(deep=True)

    @property
    def row_order(self):
        return list(self._order)

    @property
    def group_order(self):
        return list(self._group_order)

    @property
    def profiles(self):
        return {k: v.copy(deep=True) for k, v in self._profiles.items()}

    @property
    def summary_values(self):
        return self._summary_values.copy(deep=True)

    @property
    def report(self):
        return deepcopy(self._report)


def _string_ids(values, name):
    index = pd.Index(values)
    if index.hasnans:
        raise ValueError(name + ' identifiers must not be missing')
    index = index.map(str)
    if not index.is_unique:
        raise ValueError(name + ' identifiers must be unique after string conversion')
    return index


def _signal_matrices(signals):
    if not isinstance(signals, Mapping) or not signals:
        raise ValueError('signals must be a nonempty name-to-matrix mapping')
    names = _string_ids(list(signals), 'panel')
    if any(not name.strip() for name in names):
        raise ValueError('panel names must be nonempty')
    named = [isinstance(value, pd.DataFrame) for value in signals.values()]
    if any(named) and not all(named):
        raise ValueError('cannot mix named DataFrame and positional array panels')
    matrices = {}
    rows = columns = None
    for name, value in zip(names, signals.values()):
        shape = getattr(value, 'shape', None)
        if shape is None:
            shape = np.shape(value)
        if len(shape) != 2 or min(shape) < 1:
            raise ValueError('each signal panel must be a nonempty 2D matrix')
        frame = value.copy(deep=True) if isinstance(value, pd.DataFrame) else pd.DataFrame(value)
        if any(not pd.api.types.is_numeric_dtype(t) or pd.api.types.is_complex_dtype(t)
               or pd.api.types.is_bool_dtype(t) for t in frame.dtypes):
            raise ValueError('signal panels require real numeric values')
        try:
            array = frame.to_numpy(dtype=float, na_value=np.nan)
        except (TypeError, ValueError) as exc:
            raise ValueError('signal panels require finite real numeric values') from exc
        if not np.isfinite(array).all():
            raise ValueError('signal values must be finite; handle missing values explicitly')
        frame = pd.DataFrame(array, index=_string_ids(frame.index, 'region'),
                             columns=_string_ids(frame.columns, 'bin'))
        if rows is None:
            rows, columns = frame.index, frame.columns
        elif set(frame.index) != set(rows):
            raise ValueError('panels must have exactly the same region identifiers')
        elif not frame.columns.equals(columns):
            raise ValueError('panels must have identical bin identifiers in the same order')
        matrices[name] = frame.reindex(rows).copy(deep=True)
    return matrices


def _groups(row_groups, rows):
    if row_groups is None:
        return pd.Series('All', index=rows, name='group')
    if isinstance(row_groups, (pd.Series, Mapping)):
        group = pd.Series(row_groups).copy()
        group.index = _string_ids(group.index, 'row_groups')
        if set(group.index) != set(rows):
            raise ValueError('row_groups must cover exactly the region IDs')
        group = group.reindex(rows)
    else:
        if isinstance(row_groups, str) or np.ndim(row_groups) != 1 or len(row_groups) != len(rows):
            raise ValueError('row_groups must have one label per region')
        group = pd.Series(row_groups, index=rows)
    if group.isna().any():
        raise ValueError('row_groups must not contain missing labels')
    labels = pd.unique(group)
    _string_ids(labels, 'row_groups label')
    return group.map(str).rename('group')


def _permutation(order, rows):
    if isinstance(order, str):
        raise ValueError('row_order must be a complete permutation')
    values = list(order)
    if values and all(isinstance(v, (int, np.integer)) and not isinstance(v, (bool, np.bool_))
                      for v in values):
        if sorted(values) != list(range(len(rows))):
            raise ValueError('row_order must be a complete zero-based permutation')
        return rows[np.asarray(values, dtype=int)].tolist()
    values = list(map(str, values))
    if len(values) != len(rows) or len(set(values)) != len(values) or set(values) != set(rows):
        raise ValueError('row_order must contain each region ID exactly once')
    return values


def prepare_signal_heatmap(signals, *, positions=None, row_groups=None,
                           group_order=None, row_order=None, order_by=None,
                           decreasing=True, cluster=None, n_clusters=3,
                           standardize=False, random_state=0):
    """Prepare matching region-by-bin matrices and their group mean profiles.

    ``signals`` maps panel names to dense finite numeric DataFrames or 2D arrays.
    Named rows align by ID, with no bin-column reordering. ``positions`` gives
    strictly increasing, equally spaced bin centres; omitted values are 0..n-1.
    ``row_groups`` is an ID-indexed Series/mapping or labels in first-panel order.
    Within each group the input order is retained, unless ``order_by`` selects
    panel names whose region bin-means define a stable intensity order.

    ``cluster='kmeans'`` groups those same region-by-panel mean signals, using
    n_init=10 and random_state=0 by default. It does not cluster bin shapes.
    ``standardize`` applies population z-scores to summary columns only (constant
    columns become zero); it never normalizes the displayed signal or profiles.
    Existing groups and clustering are mutually exclusive. Explicit ``row_order``
    cannot be combined with sorting/clustering and must keep groups contiguous.
    Group order defaults to first appearance, or cluster mean intensity descending.
    """
    for value, name in [(decreasing, 'decreasing'), (standardize, 'standardize')]:
        if not isinstance(value, (bool, np.bool_)):
            raise TypeError(name + ' must be boolean')
    matrices = _signal_matrices(signals)
    first = next(iter(matrices.values()))
    rows, columns = first.index, first.columns
    if positions is None:
        positions = np.arange(len(columns), dtype=float)
    try:
        positions = np.asarray(positions, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError('positions must be finite numeric bin centres') from exc
    if positions.shape != (len(columns),) or not np.isfinite(positions).all():
        raise ValueError('positions must be finite and match the number of bins')
    if len(positions) > 1 and (np.diff(positions) <= 0).any():
        raise ValueError('positions must be strictly increasing')
    if len(positions) > 2 and not np.allclose(np.diff(positions), np.diff(positions)[0], rtol=1e-7, atol=1e-10):
        raise ValueError('positions must be equally spaced for equal-width heatmap bins')
    summary = pd.DataFrame({name: frame.mean(axis=1) for name, frame in matrices.items()}, index=rows)
    representation = summary.copy()
    if standardize:
        scale = representation.std(axis=0, ddof=0).replace(0, 1)
        representation = (representation - representation.mean(axis=0)) / scale
    if order_by is None:
        selected = list(matrices)
    else:
        selected = [order_by] if isinstance(order_by, str) else list(order_by)
        if not selected or len(set(selected)) != len(selected) or set(selected) - set(matrices):
            raise ValueError('order_by must select unique existing panel names')
    scores = representation[selected].mean(axis=1)
    if cluster not in (None, 'kmeans'):
        raise ValueError("cluster must be None or 'kmeans'; pass external clusters as row_groups")
    if row_order is not None and (order_by is not None or cluster is not None):
        raise ValueError('row_order cannot be combined with order_by or cluster')
    groups = _groups(row_groups, rows)
    if cluster is not None:
        if row_groups is not None:
            raise ValueError('cluster and row_groups are mutually exclusive')
        if (isinstance(n_clusters, (bool, np.bool_)) or not isinstance(n_clusters, (int, np.integer))
                or not 1 <= n_clusters <= len(rows)):
            raise ValueError('n_clusters must be an integer between 1 and the region count')
        if isinstance(random_state, (bool, np.bool_)) or not isinstance(random_state, (int, np.integer)) or not 0 <= random_state < 2**32:
            raise ValueError('random_state must be an integer in [0, 2**32)')
        values = representation[selected].to_numpy()
        if len(np.unique(values, axis=0)) < n_clusters:
            raise ValueError('n_clusters exceeds the number of distinct region summaries')
        from sklearn.cluster import KMeans
        labels = KMeans(n_clusters=int(n_clusters), n_init=10,
                        random_state=int(random_state)).fit_predict(values)
        means = {k: float(scores.iloc[np.flatnonzero(labels == k)].mean()) for k in np.unique(labels)}
        ranked = sorted(means, key=lambda k: (-means[k], k))
        names = {label: 'Cluster ' + str(i + 1) for i, label in enumerate(ranked)}
        groups = pd.Series([names[k] for k in labels], index=rows, name='group')
        default_order = list(names.values())
    else:
        default_order = list(pd.unique(groups))
    if group_order is not None:
        if isinstance(group_order, str):
            raise ValueError('group_order must list every group exactly once')
        wanted = list(_string_ids(group_order, 'group_order'))
        if set(wanted) != set(default_order):
            raise ValueError('group_order must list every group exactly once')
    else:
        wanted = default_order
    if row_order is not None:
        order = _permutation(row_order, rows)
        sequence = groups.loc[order].tolist()
        blocks = [v for i, v in enumerate(sequence) if i == 0 or sequence[i - 1] != v]
        if len(blocks) != len(set(blocks)):
            raise ValueError('row_order must keep each group contiguous')
        if group_order is not None and blocks != wanted:
            raise ValueError('row_order conflicts with group_order')
        wanted = blocks
    else:
        order = []
        for group in wanted:
            members = scores[groups == group]
            if order_by is not None or cluster is not None:
                members = members.sort_values(ascending=not decreasing, kind='stable')
            order.extend(members.index)
    profiles = {name: pd.DataFrame({group: frame.loc[groups == group].mean(axis=0)
                                   for group in wanted}, index=columns)
                for name, frame in matrices.items()}
    return SignalHeatmapData(matrices, positions, groups, order, wanted, profiles, summary,
                             {'cluster': cluster, 'random_state': int(random_state) if cluster else None,
                              'standardize': bool(standardize), 'order_by': selected if order_by is not None else None,
                              'representation': 'region-by-panel arithmetic bin means',
                              'profile_statistic': 'arithmetic mean across group regions per bin',
                              'display_transform': 'none', 'missing_values': 'rejected',
                              'n_regions': len(rows), 'n_bins': len(columns)})


def _panel_options(value, names, name):
    if isinstance(value, Mapping):
        if set(value) != set(names):
            raise ValueError(name + ' mapping must contain exactly the panel names')
        return dict(value)
    return {key: value for key in names}


def _limits(value, arrays, shared, name, zero=False):
    options = _panel_options(value, arrays, name)
    limits = {}
    for key, array in arrays.items():
        pair = options[key]
        if pair is None:
            low, high = float(np.min(array)), float(np.max(array))
            if zero:
                low, high = min(0., low), max(0., high)
            if low == high:
                padding = max(abs(low) * .05, .5)
                low, high = low - padding, high + padding
        else:
            try:
                pair = np.asarray(pair, dtype=float)
            except (TypeError, ValueError) as exc:
                raise ValueError(name + ' must be a finite (min, max) pair') from exc
            if pair.shape != (2,) or not np.isfinite(pair).all() or pair[0] >= pair[1]:
                raise ValueError(name + ' must have finite min < max')
            low, high = map(float, pair)
        limits[key] = (low, high)
    if shared:
        pair = (min(v[0] for v in limits.values()), max(v[1] for v in limits.values()))
        limits = {key: pair for key in arrays}
    return limits


_PREPARATION_OPTIONS = {
    'positions', 'row_groups', 'group_order', 'row_order', 'order_by',
    'decreasing', 'cluster', 'n_clusters', 'standardize', 'random_state',
}


def _visual_options(kwargs):
    """Prevent Heatmap options from contradicting the prepared scientific state."""
    fixed = {'z_score': False, 'symmetric': False, 'row_cluster': False,
             'col_cluster': False, 'cluster_rows': False, 'cluster_columns': False,
             'row_compression': 1, 'col_compression': 1, 'reverse_columns': False,
             'cluster_order': None, 'row_cluster_order': None,
             'col_cluster_order': None, 'style': 'complexheatmap'}
    reserved = {'config', 'df_filter', 'row_split', 'col_split', 'column_split',
                'column_order', 'row_cluster_map', 'col_cluster_map', 'row_km',
                'column_km', 'km', 'split', 'jitter', 'row_distance', 'col_distance',
                'row_linkage_input', 'col_linkage_input', 'cluster_row_slices',
                'cluster_column_slices', 'column_labels', 'cmap', 'col', 'vmin',
                'vmax', 'top_annotation', 'name', 'heatmap_name', 'matrix', 'df',
                'width', 'width_mm', 'height', 'row_dend_reorder', 'column_dend_reorder',
                'row_km_repeats', 'column_km_repeats'}
    for key in reserved & set(kwargs):
        raise ValueError(key + ' conflicts with SignalHeatmap preparation; use its dedicated controls')
    for key, expected in fixed.items():
        if key in kwargs:
            value = kwargs.pop(key)
            if not np.isscalar(value) and value is not None or value != expected:
                raise ValueError(key + ' conflicts with the prepared signal heatmap')
    # Explicit canonical controls also take precedence over ht_opt defaults.
    kwargs.update({key: value for key, value in fixed.items()
                   if key not in ('cluster_rows', 'cluster_columns')})
    return kwargs


class SignalHeatmap(HeatmapList):
    """Native aligned signal heatmaps with group mean profiles above each panel.

    Accept a :class:`SignalHeatmapData` or raw signals; raw input also accepts
    prepare_signal_heatmap's keyword options. Preparation options are rejected
    for an existing prepared result. ``prepared`` exposes the reusable snapshot.

    ``palettes`` is a Heatmap palette or an exact panel-name mapping of palettes.
    ``color_limits`` and ``profile_limits`` accept None (automatic), a finite
    (low, high) pair, or an exact panel-name mapping. Automatic heatmap limits
    use original matrix extrema; automatic profile limits include zero. Constant
    domains receive symmetric padding. Each shared_*_scale independently uses
    the union of the corresponding panel limits, including explicit limits.
    Changing limits clips only the display, never the signal/profile data.

    ``group_colors`` maps every group to a color; omitted colors are generated
    deterministically. A group stripe/legend on the first panel matches curves.
    Sizes are mm. Position labels show first/middle/last bin centres and an
    optional unit suffix; omitted positions denote zero-based bin numbers.
    Remaining kwargs are native Heatmap appearance options, such as dpi,
    render_backend, font_family, legend controls and side annotations. Controls
    that regroup, normalize, filter or reorder prepared values are rejected.
    SVG/PNG/PDF, save() and draw() use the existing native HeatmapList path.
    """

    def __init__(self, signals, *, palettes='Reds', color_limits=None,
                 shared_color_scale=False, profile_limits=None,
                 shared_profile_scale=False, group_colors=None, show_profiles=True,
                 profile_height_mm=20, panel_width_mm=35, height_mm=140,
                 gap_mm=4, position_unit='', **kwargs):
        preparation = {key: kwargs.pop(key) for key in _PREPARATION_OPTIONS if key in kwargs}
        if isinstance(signals, SignalHeatmapData):
            if preparation:
                raise ValueError('prepared signal data cannot accept preparation options; prepare a new result')
            self.prepared = signals
        else:
            self.prepared = prepare_signal_heatmap(signals, **preparation)
        for value, name in [(shared_color_scale, 'shared_color_scale'),
                            (shared_profile_scale, 'shared_profile_scale'),
                            (show_profiles, 'show_profiles')]:
            if not isinstance(value, (bool, np.bool_)):
                raise TypeError(name + ' must be boolean')
        for value, name in [(profile_height_mm, 'profile_height_mm'),
                            (panel_width_mm, 'panel_width_mm'), (height_mm, 'height_mm')]:
            if (isinstance(value, (bool, np.bool_)) or not np.isscalar(value)
                    or not np.isfinite(value) or value <= 0):
                raise ValueError(name + ' must be positive finite mm')
        if not isinstance(position_unit, str):
            raise TypeError('position_unit must be a string')
        kwargs = _visual_options(dict(kwargs))
        data = self.prepared
        matrices, profiles = data._matrices, data._profiles
        self.color_limits = _limits(color_limits, {k: v.to_numpy() for k, v in matrices.items()},
                                    shared_color_scale, 'color_limits')
        self.profile_limits = _limits(profile_limits, {k: v.to_numpy() for k, v in profiles.items()},
                                      shared_profile_scale, 'profile_limits', zero=True)
        palette_options = _panel_options(palettes, matrices, 'palettes')
        if group_colors is None:
            from .palettes import discrete_colors
            from matplotlib.colors import to_hex
            colors = discrete_colors(len(data._group_order))
            group_colors = {group: to_hex(np.asarray(colors[i]) / 255)
                            for i, group in enumerate(data._group_order)}
        elif not isinstance(group_colors, Mapping) or set(group_colors) != set(data._group_order):
            raise ValueError('group_colors must map exactly the prepared group names to colors')
        from .graphics import color
        self.group_colors = {group: color(group_colors[group]) for group in data._group_order}
        bins = next(iter(matrices.values())).columns
        labels = {key: '' for key in bins}
        for i in sorted({0, len(bins) // 2, len(bins) - 1}):
            labels[bins[i]] = f'{data._positions[i]:g}' + (' ' + position_unit if position_unit else '')
        panels = []
        for i, (name, frame) in enumerate(matrices.items()):
            options = dict(kwargs)
            options.setdefault('ordering', None)
            if 'show_row_names' not in options:
                options.setdefault('show_rownames', False)
            if 'show_column_names' not in options:
                options.setdefault('show_colnames', True)
            options.setdefault('column_names_rot', 0)
            options.setdefault('column_title', name)
            if 'show_row_dend' not in options:
                options.setdefault('row_dendro', False)
            if 'show_column_dend' not in options:
                options.setdefault('col_dendro', False)
            # There are at most three labelled position ticks. Preserve all of
            # them instead of applying the dense matrix-name sampling policy.
            options.setdefault('label_policy', 'all')
            left = options.pop('left_annotation', None)
            if i == 0:
                stripe = rowAnnotation(df=data._groups.to_frame('Group'),
                                       col={'Group': self.group_colors},
                                       show_annotation_name=False,
                                       show_legend=len(data._group_order) > 1)
                left = list(stripe) + ([] if left is None else list(left) if isinstance(left, (list, tuple)) else [left])
            annotation = None
            if show_profiles:
                lines = LinesAnnotation(profiles[name], ylim=self.profile_limits[name], extend=0,
                                        gp={'col': [self.group_colors[g] for g in data._group_order]},
                                        add_points=len(bins) == 1, border=False)
                annotation = HeatmapAnnotation(Profile=lines, annotation_height=profile_height_mm,
                                               show_annotation_name=False, show_legend=False)
            lo, hi = self.color_limits[name]
            panel = Heatmap(frame, name=name, col=palette_options[name],
                            row_order=data._order, row_split=data._groups,
                            column_order=bins, column_labels=labels, top_annotation=annotation,
                            left_annotation=left, width_mm=panel_width_mm, height_mm=height_mm,
                            vmin=lo, vmax=hi, **options)
            if 'row_title_gp' not in kwargs:
                panel._slice_title_colors = {'row': dict(self.group_colors)}
            panels.append(panel)
        super().__init__(*panels, direction='horizontal', gap_mm=gap_mm, layout='aligned')

    def _repr_svg_(self):
        from .api import draw
        return draw(self)


__all__ = ['SignalHeatmapData', 'prepare_signal_heatmap', 'SignalHeatmap']
