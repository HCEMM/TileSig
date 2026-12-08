"""Contrast histogram counts with proportions for unequal sample sizes."""
from pathlib import Path
import sys

import numpy as np
import tilesig as ts


def make_figures():
    edges = np.arange(4, 13)
    midpoints = (edges[:-1] + edges[1:]) / 2
    small = np.array([0, 2, 10, 18, 27, 23, 8, 2])
    data = {
        "Batch A": np.repeat(midpoints, small),
        "Batch B": np.repeat(midpoints, [8, 13, 22, 30, 28, 24, 20, 15]),
        "Batch C": np.repeat(midpoints, 3 * small),
    }
    options = dict(
        breaks=edges, right=False,
        row_labels=[f"{lo}–{hi}" for lo, hi in zip(edges[-2::-1], edges[:0:-1])],
        ylab="Cycle duration bins (s)", row_names_side="left",
        row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 9},
        row_dendrogram="none", column_dendrogram="none",
        column_names_rot=0, column_title_gp={"fontsize": 12, "fontface": "bold"},
        width=83, height=58, dpi=240, use_gpu=False,
    )
    return {
        "counts": ts.frequencyHeatmap(
            data, stat="count", name="Cycles per bin", title="Counts reflect batch size",
            vmin=0, vmax=90, col=ts.colorRamp2([0, 90], ["#f8fbfa", "#1f6f5f"]),
            heatmap_legend_param={"at": [0, 30, 60, 90]}, **options,
        ),
        "shares": ts.frequencyHeatmap(
            data, stat="proportion", name="Share per bin", title="Batches A and C have equal shares",
            vmin=0, vmax=.3, col=ts.colorRamp2([0, .3], ["#f8fbfa", "#1f6f5f"]),
            heatmap_legend_param={"at": [0, .1, .2, .3], "labels": ["0%", "10%", "20%", "30%"]},
            **options,
        ),
    }


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    for name, plot in make_figures().items():
        for suffix in ("png", "svg", "pdf"):
            plot.save(output / f"11_ts_frequency__{name}.{suffix}")
