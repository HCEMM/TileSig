"""Keep missing cells and off-scale readings identifiable on a fixed scale."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    residuals = pd.DataFrame(
        [[-0.7, -1.3, -2.0, -3.7, np.nan, 0.2],
         [0.2, 0.5, 1.0, 1.4, 2.0, 3.4],
         [np.nan, -0.2, 0.4, 0.8, 1.1, 1.5],
         [0.1, -2.6, -1.7, -0.9, 0, np.nan],
         [-0.2, 0.2, 0.6, 2.5, 1.0, 0.4]],
        index=["Line A", "Line B", "Line C", "Line D", "Line E"],
        columns=[f"Run {i}" for i in range(1, 7)],
    )
    lower, upper = -2, 2

    def mark_exception(j, i, x, y, w, h, sink):
        plot = sink.plotter
        value = residuals.at[plot.row_names[i], plot.col_names[j]]
        cell = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
        font_px = 9 * plot.dpi / 72
        if pd.isna(value):
            cell.rect(fill="#e2e7ed", stroke="white", stroke_width=1)
            cell.text("NA", fontsize=font_px, color="#132b3a")
        elif value < lower or value > upper:
            cell.text(f"{value:+.1f}".replace("-", "−"), fontsize=font_px, color="#132b3a")

    # The placeholder is only used in the plotting copy. Each such cell is covered.
    return ts.Heatmap(
        residuals.fillna(0), name="Residual (ms)", column_title="Residuals on a fixed scale",
        col=ts.colorRamp2([lower, 0, upper], ["#749bb1", "#fafafa", "#d5a368"]),
        vmin=lower, vmax=upper, heatmap_legend_param={"at": [lower, 0, upper]},
        cell_fun=mark_exception, z_score=False, row_cluster=False, col_cluster=False,
        row_names_side="left", column_names_rot=0,
        row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 9}, dpi=254,
        width_mm=98, height_mm=48, rasterized=False, rect_gp={"col": "white", "lwd": 0.45},
        column_title_gp={"fontsize": 12, "fontface": "bold"},
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"15_ts_scale_limits__residuals.{fmt}")
