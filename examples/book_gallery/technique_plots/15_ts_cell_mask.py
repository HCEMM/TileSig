"""Show observed zero, missing measurements and visually masked cells."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    residuals = pd.DataFrame(
        [[-4.0, -3.1, 0.0, 1.5, 2.6, 3.0],
         [-3.2, np.nan, -.2, 1.2, 3.4, 4.1],
         [2.8, 2.0, .3, -1.6, -2.9, -4.0],
         [3.5, 1.2, 0.0, -2.1, np.nan, -3.8],
         [.8, 1.0, 0.0, -.2, .5, -.9],
         [1.2, 1.5, np.nan, -.6, .4, -1.3]],
        index=[f"Bench {label}" for label in "ABCDEF"],
        columns=[f"Step {step}" for step in range(1, 7)],
    )
    mask = pd.DataFrame(False, index=residuals.index, columns=residuals.columns)
    for bench, step in [("Bench B", "Step 6"), ("Bench C", "Step 1"), ("Bench F", "Step 2")]:
        mask.loc[bench, step] = True

    def label_zero(j, i, x, y, w, h, sink):
        plot = sink.plotter
        if residuals.at[plot.row_names[i], plot.col_names[j]] == 0:
            cell = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
            cell.text("0", color="#19334f", fontsize=10 * plot.dpi / 72)

    options = dict(
        name="Residual (ms)", column_title="Residuals after calibration review",
        col=ts.colorRamp2([-4.5, 0, 4.5], ["#2464a7", "#fafcfe", "#a63c60"], space="sRGB"),
        vmin=-4.5, vmax=4.5, heatmap_legend_param={"at": [-4.5, 0, 4.5]},
        z_score=False, cluster_rows=True, cluster_columns=True, row_split=1, column_split=1,
        show_row_dend=True, show_column_dend=True, row_dend_width=10, column_dend_height=9,
        row_names_side="left", column_names_rot=0,
        row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 9},
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        width=100, height=58, dpi=200, rect_gp={"col": "white", "lwd": .55},
    )
    reference = ts.Heatmap(residuals, **options)
    masked = ts.Heatmap(residuals, mask=mask, na_col="#a7b1bf", mask_col="#f3d8a1",
                       cell_fun=label_zero, **options)
    for inspect in (ts.row_order, ts.column_order, ts.row_dend, ts.column_dend):
        np.testing.assert_array_equal(inspect(reference), inspect(masked))
    return masked


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"15_ts_cell_mask__residual_states.{suffix}")
