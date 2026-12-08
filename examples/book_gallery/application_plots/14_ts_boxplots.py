"""Keep paired trial changes and both marginal distributions on the same rows."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(13106)
    methods = ["Batch", "Stream", "Cache", "Queue", "Vector", "Compact"]
    trials = [f"{i:02d}" for i in range(1, 17)]
    before = pd.DataFrame(
        rng.normal([44, 51, 37, 50, 58, 44], [5, 4, 4, 6, 3, 6], (16, 6)).T,
        index=methods, columns=trials,
    )
    delta = rng.normal([-8, 2, -6, 5, -13, -.5], [2, 4, 3, 4, 2, 3], (16, 6)).T
    after = before + delta
    differences = after - before
    settings = dict(
        side="right", ylim=(20, 75), border=False,
        axis_param={"at": [20, 45, 70], "side": "bottom", "gp": {"fontsize": 8}},
    )
    boxes = ts.rowAnnotation(
        Baseline=ts.anno_boxplot(before, box_color="#a5bfd3", **settings),
        Revised=ts.anno_boxplot(after, box_color="#7cb2a4", **settings),
        side="right", annotation_width=[29, 29], gap=4,
        annotation_name_side="top", annotation_name_rot=0,
        annotation_name_gp={"fontsize": 9, "fontface": "bold"},
        annotation_label={"Baseline": "Baseline (ms)", "Revised": "Revised (ms)"},
    )
    return ts.Heatmap(
        differences, name="Change (ms)", column_title="Paired duration changes across sixteen trials",
        col=ts.colorRamp2([-20, 0, 20], ["#3376a7", "#f9faf9", "#b98139"]),
        vmin=-20, vmax=20, heatmap_legend_param={"at": [-20, -10, 0, 10, 20]},
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False, dpi=240,
        row_names_side="left", row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 8.5},
        column_names_rot=0, column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        rect_gp={"col": "#ffffff", "lwd": .55},
        right_annotation=boxes, width=103, height=52,
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_boxplots__paired_trials.{fmt}")
