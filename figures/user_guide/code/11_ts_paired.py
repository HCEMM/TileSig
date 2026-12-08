"""Show paired observations and their signed changes on consistent axes."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    before = pd.DataFrame(
        [[20, 23, 20], [17, 21, 20], [28, 24, 26], [25, 28, 27], [18, 19, 16]],
        index=[f"Route {i}" for i in range(1, 6)], columns=["AM", "Midday", "PM"],
    )
    after = pd.DataFrame(
        [[18, 20, 19], [18, 21, 21], [23, 20, 22], [22, 24, 25], [17, 20, 16]],
        index=before.index, columns=before.columns,
    )
    common = dict(
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False,
        width=34, height=52, dpi=240, column_names_rot=0,
        row_names_side="left", row_names_gp={"fontsize": 9},
        column_names_gp={"fontsize": 8.5}, column_title_gp={"fontsize": 10, "fontface": "bold"},
    )
    level = dict(
        col=ts.colorRamp2([15, 30], ["#f7faf9", "#2f776a"]),
        vmin=15, vmax=30, heatmap_legend_param={"at": [15, 20, 25, 30]},
    )
    start = ts.Heatmap(before, name="Duration (min)", column_title="Before", **level, **common)
    end = ts.Heatmap(after, name="After", column_title="After",
                     show_rownames=False, show_heatmap_legend=False, **level, **common)
    delta = after - before
    change = ts.pheatmap(
        delta, name="Change (min)", column_title="After minus before",
        col=ts.colorRamp2([-5, 0, 5], ["#6a99bf", "#f7f7f5", "#d5a264"]),
        vmin=-5, vmax=5, show_rownames=False, heatmap_legend_param={"at": [-5, 0, 5]},
        display_numbers=delta.map(lambda value: f"{value:+d}" if value else "0"),
        fontsize_number=9, number_color="#142434",
        **common,
    )
    return ts.HeatmapList(
        start, end, change, gap_mm=[4, 7],
        column_title="Paired route durations by time of day",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        padding_mm=2,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.save(output / f"11_ts_paired__route_change.{suffix}")
