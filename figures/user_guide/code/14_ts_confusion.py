"""Pair exact classification counts with row-normalised error rates."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    names = ["Normal", "Drift", "Spike", "Dropout", "Saturated"]
    counts = pd.DataFrame(
        [[114, 4, 2, 0, 0], [9, 35, 1, 5, 0], [0, 1, 42, 3, 4],
         [2, 5, 2, 19, 2], [0, 0, 3, 1, 16]],
        index=names, columns=names,
    )
    n = counts.sum(axis=1)
    rate = counts.div(n, axis=0) * 100
    text = pd.DataFrame(
        [[f"{counts.iat[i, j]} · {rate.iat[i, j]:.0f}%" for j in range(len(names))]
         for i in range(len(names))],
        index=names, columns=names,
    )
    recall = pd.Series(np.diag(rate), index=names)
    summary = ts.rowAnnotation(
        Recall=ts.anno_barplot(
            recall, side="right", colors="#536e87", ylim=(0, 100), border=False,
            axis_param={"at": [0, 50, 100], "labels": ["0%", "50%", "100%"],
                        "side": "top", "gp": {"fontsize": 8}},
        ),
        N=ts.anno_text(n.astype(str), which="row", gp={"fontsize": 9, "col": "#17354f"}),
        side="right", annotation_width=[34, 17], gap=4,
        annotation_name_side="top", annotation_name_rot=0,
        annotation_name_gp={"fontsize": 9, "fontface": "bold"},
        annotation_label={"N": "Cases"},
    )
    plot = ts.pheatmap(
        rate, name="Row share (%)", main="Predicted class", scale="none",
        cluster_rows=False, cluster_cols=False, row_title="Actual class", row_names_side="left",
        row_title_gp={"fontsize": 10, "fontface": "bold"},
        column_title_gp={"fontsize": 12, "fontface": "bold", "col": "#17354f"},
        color=ts.colorRamp2([0, 50, 100], ["#f8faf9", "#b5d2ca", "#73a99c"]),
        vmin=0, vmax=100, legend_breaks=[0, 50, 100],
        display_numbers=text, fontsize_number=9, number_color="#132b33",
        fontsize=9, angle_col=0, border_color="white",
        right_annotation=summary, width=102, height=58, dpi=240, use_gpu=False,
    )

    def outline_diagonal(context):
        side = 1 / len(names)
        for i in range(len(names)):
            context.rect(i * side, i * side, side, side, stroke="#2c5b58", stroke_width=2)

    ts.decorate_heatmap_body(plot, outline_diagonal)
    return plot


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_confusion__errors.{fmt}")
