"""Compose timings, volume and outcome mix on a shared service axis."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    queues = ["North", "West", "East", "Oak", "Pine", "Birch"]
    timing = pd.DataFrame(
        [[12, 30], [15, 40], [11, 35], [19, 45], [16, 38], [21, 56]],
        index=queues, columns=["Median", "P90"],
    )
    outcomes = pd.DataFrame(
        [[89, 8, 3], [64, 12, 4], [122, 8, 5], [51, 19, 5], [63, 9, 3], [36, 20, 9]],
        index=queues, columns=["Delivered", "Retried", "Cancelled"],
    )
    totals = outcomes.sum(axis=1)
    proportions = outcomes.div(totals, axis=0)
    # Give each panel its own units. Reverse the auxiliary input order to
    # demonstrate that composition aligns to queue IDs from the main heatmap.
    panel = ts.Heatmap(
        timing,
        name="Time (min)", column_title="Service time",
        col=ts.colorRamp2([10, 60], ["#f5f9fc", "#194c7a"]), vmin=10, vmax=60,
        z_score=False, row_cluster=False, col_cluster=False,
        row_split=["Direct"] * 3 + ["Partner"] * 3,
        row_title=["Direct", "Partner"], row_title_gp={"fontsize": 9, "fontface": "bold"},
        row_gap_mm=3, row_names_side="left", row_names_gp={"fontsize": 9},
        column_names_rot=0, column_names_gp={"fontsize": 9},
        column_title_gp={"fontsize": 10, "fontface": "bold"},
        heatmap_legend_param={"at": [10, 35, 60]},
        width=38, height=54, dpi=240, use_gpu=False,
    )
    track_names = {
        "side": "right",
        "annotation_name_side": "top",
        "annotation_name_rot": 0,
        "annotation_name_gp": {"fontsize": 10, "fontface": "bold"},
    }
    volume = ts.rowAnnotation(
        Volume=ts.anno_barplot(
            totals.iloc[::-1], side="right", colors="#536e87", ylim=(0, 150), border=False,
            axis_param={"at": [0, 75, 150], "side": "bottom", "gp": {"fontsize": 8}},
        ),
        annotation_width=31, **track_names,
    )
    outcome_mix = ts.rowAnnotation(
        Outcome=ts.anno_barplot(
            proportions.iloc[::-1], side="right", ylim=(0, 1), border=False, show_legend=True,
            colors={"Delivered": "#326f67", "Retried": "#a4c8c0", "Cancelled": "#e6edf1"},
            axis_param={"at": [0, .5, 1], "labels": ["0%", "50%", "100%"],
                        "side": "bottom", "gp": {"fontsize": 8}},
        ),
        annotation_label={"Outcome": "Outcome share"},
        annotation_width=43, **track_names,
    )
    return ts.HeatmapList(
        panel, volume, outcome_mix, main_heatmap=0, gap_mm=[7, 6],
        column_title="Service times and delivery outcomes",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        padding_mm=2,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.save(output / f"11_ts_summary__service_queues.{suffix}")
