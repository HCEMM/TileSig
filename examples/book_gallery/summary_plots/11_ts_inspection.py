"""Compare inspection deviation, volume and protocol from a long table."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    checkpoints = ["Intake", "Align", "Seal", "Cure", "Trim", "Dispatch"]
    observations = {
        "Station A": [(-7, 75, "Inline"), (-3, 60, "Inline"), (2, 40, "Manual"),
                      (8, 55, "Inline"), None, (-1, 30, "Recheck")],
        "Station B": [(-9, 65, "Manual"), None, (4, 45, "Inline"),
                      (10, 70, "Inline"), (6, 30, "Recheck"), (2, 45, "Manual")],
        "Station C": [(-6, 45, "Recheck"), (-2, 55, "Manual"), (0, 75, "Inline"),
                      (3, 45, "Inline"), (7, 55, "Manual"), (4, 20, "Recheck")],
        "Station D": [(-3, 25, "Inline"), (-8, 55, "Manual"), (1, 35, "Recheck"),
                      None, (11, 60, "Inline"), (4, 50, "Manual")],
    }
    records = [
        (station, checkpoint, *measurement)
        for station, readings in observations.items()
        for checkpoint, measurement in zip(checkpoints, readings)
        if measurement is not None
    ]
    data = pd.DataFrame(records, columns=["station", "checkpoint", "deviation", "parts", "protocol"])
    return ts.DotHeatmap.from_table(
        data, row="station", column="checkpoint", color="deviation", size="parts",
        category="protocol", markers={"Inline": "square", "Manual": "triangle", "Recheck": "circle"},
        column_order=checkpoints, name="Deviation (µm)", size_legend_title="Parts inspected",
        marker_legend_title="Protocol", size_max=80, dot_max_size_mm=10,
        dot_edge_color="#20364e", dot_edge_width=.55,
        col=ts.colorRamp2([-12, 0, 12], ["#2462a4", "#eff2fa", "#be541a"]),
        vmin=-12, vmax=12, heatmap_legend_param={"at": [-12, 0, 12]},
        column_title="Inspection results by checkpoint",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        row_names_side="left", row_names_gp={"fontsize": 9},
        column_names_rot=0, column_names_gp={"fontsize": 9},
        rect_gp={"col": "#e3e8f1", "lwd": .6},
        width=118, height=65, dpi=200, use_gpu=False,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"11_ts_inspection__protocols.{suffix}")
