"""Compare weekly incident counts while retaining chronological order."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(13102)
    zones = ["Harbour", "Valley", "West", "Central", "Forest", "North", "Lakeside", "Island"]
    weeks = [f"W{i:02d}" for i in range(1, 25)]
    rate = np.full((8, 24), 2.0)
    rate[0:3, 3:11] += 7
    rate[3:6, 10:16] += 5
    rate[6:8, 16:21] += 8
    counts = pd.DataFrame(rng.poisson(rate), index=zones, columns=weeks)
    change_index = 12
    weekly = ts.HeatmapAnnotation(
        All_zones=ts.anno_barplot(
            counts.sum(axis=0), colors="#536e87", ylim=(0, 65), border=False, bar_width=.7,
            axis_param={"at": [0, 30, 60], "gp": {"fontsize": 8}},
        ),
        annotation_height=17, annotation_name_rot=0, annotation_name_gp={"fontsize": 9},
        annotation_label={"All_zones": "Weekly total"},
    )
    totals = ts.rowAnnotation(
        All_weeks=ts.anno_barplot(
            counts.sum(axis=1), side="right", colors="#536e87", ylim=(0, 130), border=False,
            axis_param={"side": "top", "at": [0, 60, 120], "gp": {"fontsize": 8}},
        ),
        side="right", annotation_width=27, annotation_name_side="bottom", annotation_name_rot=0,
        annotation_label={"All_weeks": "Zone total"}, annotation_name_gp={"fontsize": 9},
    )
    plot = ts.Heatmap(
        counts, name="Incidents", column_title="Weekly service incidents by zone",
        col=ts.colorRamp2([0, 8, 20], ["#f7faf9", "#9ec8bd", "#226b60"]),
        vmin=0, vmax=20, heatmap_legend_param={"at": [0, 10, 20]},
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False,
        row_names_side="left", row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 9},
        column_names_rot=0, label_policy="all",
        column_labels={w: w if i % 3 == 0 else "" for i, w in enumerate(weeks)},
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        top_annotation=weekly, right_annotation=totals,
        rect_gp={"col": "#ffffff", "lwd": .45}, width=116, height=57, dpi=240,
    )

    def change_marker(context):
        boundary = change_index / len(weeks)
        context.line(boundary, 0, boundary, 1, color="#17354f", width=2.4)

    ts.decorate_heatmap_body(plot, change_marker)
    return plot


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_timeline__incidents.{fmt}")
