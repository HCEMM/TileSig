"""Show both pass rate and its denominator with a native dot heatmap."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    done = pd.DataFrame(
        [[100, 90, 28, 0, 62], [72, 20, 83, 90, 34],
         [86, 53, 100, 20, 78], [35, 75, 62, 73, 54]],
        index=["Bench A", "Bench B", "Bench C", "Bench D"],
        columns=["Timing", "Load", "Seal", "Reset", "Drift"],
    )
    passed = pd.DataFrame(
        [[99, 73, 28, 0, 59], [62, 20, 61, 69, 26],
         [80, 42, 92, 0, 73], [30, 62, 56, 55, 50]],
        index=done.index, columns=done.columns,
    )
    # A zero denominator suppresses the mark. Its placeholder colour is unused.
    rate = passed.div(done.where(done != 0)).mul(100).fillna(0)
    return ts.DotHeatmap(
        rate, done, name="Passed (%)", size_legend_title="Completed tests",
        size_max=100, dot_max_size_mm=7.5, dot_edge_color="#234148", dot_edge_width=.55,
        col=ts.colorRamp2([0, 50, 100], ["#f7faf9", "#adcfc7", "#1f6f5f"]),
        vmin=0, vmax=100, heatmap_legend_param={"at": [0, 50, 100]},
        column_title="Pass rate and testing coverage",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        row_names_side="left", row_names_gp={"fontsize": 9},
        column_names_rot=0, column_names_gp={"fontsize": 9},
        rect_gp={"col": "#e5ebee", "lwd": .5},
        width=102, height=55, dpi=240, use_gpu=False,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"11_ts_coverage__pass_rate.{suffix}")
