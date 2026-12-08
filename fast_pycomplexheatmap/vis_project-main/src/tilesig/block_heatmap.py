"""Native views of a prepared, resolution-independent block grid."""

from collections.abc import Mapping

import numpy as np
import pandas as pd

from .api import Heatmap, HeatmapList
from .block_summary import BlockSummary
from .style import ColorMapping, colorRamp2


_FIXED_OPTIONS = {
    "matrix", "df", "config", "style", "mask", "mask_col", "scale", "z_score",
    "row_order", "column_order", "row_split", "split", "col_split", "column_split",
    "row_cluster", "col_cluster", "cluster_rows", "cluster_columns",
    "row_km", "column_km", "km", "row_km_repeats", "column_km_repeats",
    "row_cluster_map", "col_cluster_map", "cluster_row_slices", "cluster_column_slices",
    "cluster_dendrogram", "cluster_order", "row_cluster_order", "col_cluster_order", "reverse_columns",
    "row_compression", "col_compression", "raster_resize_mat", "df_filter",
}


def _panel_options(common, specific, name):
    if specific is not None and not isinstance(specific, Mapping):
        raise TypeError(f"{name} must be a mapping of native Heatmap options")
    resolved = {**common, **(specific if specific is not None else {})}
    fixed = _FIXED_OPTIONS.intersection(resolved)
    if resolved.get("ordering") is not None:
        fixed.add("ordering")
    if fixed:
        raise ValueError("Options controlled by the block summary: " + ", ".join(sorted(fixed)))
    resolved["ordering"] = None
    return resolved


def _numeric_palette(options):
    palette = options.get("col", options.get("cmap"))
    if isinstance(palette, Mapping) or isinstance(palette, ColorMapping) and palette.is_categorical:
        raise ValueError("Block heatmaps require a continuous colour mapping")
    return palette


def _panel(summary, values, options):
    missing = values.isna()
    has_missing = missing.to_numpy().any()
    if has_missing:
        # A display mask retains empty axes while keeping the prepared statistics intact.
        values = values.fillna(options["vmin"])
    plot = Heatmap(
        values, scale="none", style="complexheatmap", row_cluster=False, col_cluster=False,
        cluster_dendrogram=False, reverse_columns=False,
        row_compression=1, col_compression=1, row_split=summary.row_groups,
        column_split=summary.column_groups, **options,
    )
    if has_missing:
        from .cell_mask import CellMask
        plot._cell_mask = CellMask.from_missing(missing)
    return plot


def _mean_panel(summary, options):
    values = summary.means
    palette = _numeric_palette(options)
    if isinstance(palette, ColorMapping):
        low, high = palette.breaks[[0, -1]]
    elif values.notna().to_numpy().any():
        low, high = values.min().min(), values.max().max()
    else:
        low, high = 0., 1.
    low = float(low if options.get("vmin") is None else options["vmin"])
    high = float(high if options.get("vmax") is None else options["vmax"])
    if not np.isfinite([low, high]).all() or low > high:
        raise ValueError("Block mean colour limits must be finite and ordered")
    options.update(vmin=low, vmax=high)
    options.setdefault("name", "Block mean")
    options.setdefault("column_title", "Block mean")
    labels = options.get("cell_labels")
    if isinstance(labels, (bool, np.bool_)) and labels:
        options["cell_labels"] = values
    return _panel(summary, values, options)


def _share_panel(summary, options, show_counts):
    values = summary.share
    palette = _numeric_palette(options)
    low, high = palette.breaks[[0, -1]] if isinstance(palette, ColorMapping) else (0., 1.)
    low = float(low if options.get("vmin") is None else options["vmin"])
    high = float(high if options.get("vmax") is None else options["vmax"])
    if not 0 <= low < high <= 1:
        raise ValueError("Share colour limits must increase within [0, 1]")
    options.update(vmin=low, vmax=high)
    if palette is None:
        space = options.pop("color_space", None) or "LAB"
        options["col"] = colorRamp2([low, high], ["#f6faf9", "#68aaa0"], space=space)
    legend = dict(options.get("heatmap_legend_param") or {})
    ticks = list(legend.get("at", np.linspace(low, high, 5)))
    legend["at"] = ticks
    legend.setdefault("labels", [f"{100 * tick:g}%" for tick in ticks])
    options["heatmap_legend_param"] = legend
    threshold_label = str(summary.threshold).removesuffix(".0")
    title = f"Share above {threshold_label}"
    options.setdefault("name", title)
    options.setdefault("column_title", f"{title} (hits / measured)" if show_counts else title)
    options.setdefault("number_format", "%.1f%%")
    labels = options.get("cell_labels")
    if show_counts:
        if labels is not None and (not isinstance(labels, (bool, np.bool_)) or labels):
            raise ValueError("show_counts conflicts with share cell_labels")
        budget = options.get("max_number_labels", 10000)
        if not isinstance(budget, (int, np.integer)) or budget < values.size:
            raise ValueError("cell label budget exceeded; increase max_number_labels explicitly")
        counts = [
            [f"{hit} / {count}" if count else None for hit, count in zip(hits, measured)]
            for hits, measured in zip(summary.hits.to_numpy(), summary.measured.to_numpy())
        ]
        options["cell_labels"] = pd.DataFrame(counts, index=values.index, columns=values.columns)
    elif isinstance(labels, (bool, np.bool_)) and labels:
        options["cell_labels"] = 100 * values
    return _panel(summary, values, options)


def block_heatmap(summary, *, view="mean", show_counts=False, mean_options=None,
                  share_options=None, gap_mm=7, **heatmap_options):
    """Draw block means, exceedance shares, or both on the same fixed grid.

    Use :func:`prepare_block_summary` once, then keep its result for multiple
    views or export sizes. Each panel uses the prepared row and column order.
    Empty blocks are drawn in the missing-cell colour.
    Colour limits affect drawing only. In the share view colours use fractions
    and legend labels use percentages.

    Example:
        import tilesig as ts

        summary = ts.prepare_block_summary(matrix, block_shape=(4, 8), threshold=2.)
        plot = ts.block_heatmap(summary, view="both", show_counts=True)
        plot.save("blocks.png")
    """
    if not isinstance(summary, BlockSummary):
        raise TypeError("summary must come from prepare_block_summary")
    if view not in ("mean", "share", "both"):
        raise ValueError("view must be mean, share or both")
    if not isinstance(show_counts, (bool, np.bool_)):
        raise TypeError("show_counts must be boolean")
    if show_counts and view == "mean":
        raise ValueError("show_counts requires the share panel")
    if view != "mean" and summary.threshold is None:
        raise ValueError("Prepare the block summary with a threshold to show shares")
    common = {"show_row_names": False, "show_column_names": False, **heatmap_options}
    if view != "share":
        mean = _mean_panel(summary, _panel_options(common, mean_options, "mean_options"))
        if view == "mean":
            return mean
    share = _share_panel(summary, _panel_options(common, share_options, "share_options"), show_counts)
    if view == "share":
        return share
    return HeatmapList(mean, share, gap_mm=gap_mm)
