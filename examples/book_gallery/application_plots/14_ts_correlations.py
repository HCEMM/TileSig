"""Show each unique correlation once, with signed colour and proportional dot area."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(13107)
    sensors = ["Speed", "Travel", "Vibration", "Torque", "Inlet", "Outlet",
               "Housing", "Exhaust", "Load", "Current", "Pressure", "Flow"]
    groups = ["Motion", "Temperature", "Load"]
    blocks = pd.Series(np.repeat(groups, 4), index=sensors)
    motion, thermal, disturbance = rng.normal(size=(3, 60))
    load = -.66 * motion + .34 * thermal + .68 * disturbance
    drivers = np.column_stack((motion, thermal, load))
    readings = np.repeat(drivers, 4, axis=1) + rng.normal(0, .38, (60, 12))
    correlations = pd.DataFrame(readings, columns=sensors).corr()
    area = correlations.abs().where(np.tril(np.ones(correlations.shape, dtype=bool), k=-1), 0)

    def add_sign(j, i, x, y, w, h, sink):
        row, column = sink.plotter.row_names[i], sink.plotter.col_names[j]
        if area.at[row, column] >= .45:
            negative = correlations.at[row, column] < 0
            cell = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
            cell.text("−" if negative else "+", fontsize=9 * sink.plotter.dpi / 72,
                      color="white" if negative else "#17354f")

    return ts.DotHeatmap(
        correlations, area, name="Pearson r", size_legend_title="Absolute r",
        col=ts.colorRamp2([-1, 0, 1], ["#28659b", "#f5f7f7", "#b27634"]),
        vmin=-1, vmax=1, heatmap_legend_param={"at": [-1, -.5, 0, .5, 1]},
        dot_max_size_mm=7.2, dot_edge_color="#4b6173", dot_edge_width=.35,
        row_split=blocks, column_split=blocks, row_gap_mm=2, column_gap_mm=2,
        row_title=groups, column_title=groups,
        row_title_gp={"fontsize": 9, "fontface": "bold", "col": "#17354f"},
        column_title_gp={"fontsize": 10, "fontface": "bold", "col": "#17354f"},
        row_names_side="left", row_names_gp={"fontsize": 9},
        column_names_rot=65, column_names_gp={"fontsize": 9}, label_policy="all",
        rect_gp={"col": "#e5ebee", "lwd": .5},
        width=106, height=99, dpi=240, use_gpu=False, cell_fun=add_sign,
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_correlations__triangle.{fmt}")
