"""Compare dwell-time distributions on a common measurement scale."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figures():
    rng = np.random.default_rng(20261118)
    dwell = {
        "Line A": rng.normal(6.0, .6, 160),
        "Line B": np.r_[rng.normal(6.1, .5, 115), rng.normal(9.8, .7, 45)],
        "Line C": rng.normal(6.2, .7, 180),
        "Line D": np.r_[rng.normal(6.0, .5, 95), rng.normal(9.6, .7, 35)],
        "Line E": rng.normal(7.7, .85, 140),
    }
    limits = (3, 13)
    support = np.linspace(*limits, 61)[::-1]
    options = dict(
        range=limits, density_param={"n": len(support), "bw": .35},
        col=ts.colorRamp2([0, .35, .70], ["#ffffff", "#add1c9", "#659b90"]),
        vmin=0, vmax=.70, name="Density (1/s)", ylab="Dwell time (s)",
        row_labels=[f"{x:.0f}" if i % 12 == 0 else "" for i, x in enumerate(support)],
        row_names_side="left", row_names_gp={"fontsize": 9}, label_policy="all",
        row_dendrogram="none",
        column_names_rot=0, column_names_gp={"fontsize": 9},
        column_title_gp={"fontsize": 12, "fontface": "bold"},
        heatmap_legend_param={"at": [0, .35, .70]},
        width=100, height=66, dpi=240, use_gpu=False,
    )
    by_line = ts.densityHeatmap(
        dwell, title="A second dwell-time peak on lines B and D",
        column_dendrogram="none",
        show_quantiles=True, quantile_gp={"col": "#3b5059", "lwd": .55},
        show_mean=True, mean_gp={"col": "#113a63", "lwd": 1.7},
        heatmap_legend_list=[ts.Legend(
            labels=["Quantiles", "Mean"], title="Sample summaries", type="lines",
            legend_gp={"col": ["#3b5059", "#113a63"], "lwd": [.55, 1.7]},
        )],
        **options,
    )
    clustered = ts.densityHeatmap(
        dwell, title="Group lines by distribution shape",
        cluster_columns=True, clustering_distance_columns="ks",
        clustering_method_columns="complete", column_split=1,
        **options,
    )
    counts = pd.Series({line: len(values) for line, values in dwell.items()})
    depth = ts.HeatmapAnnotation(
        Observations=ts.anno_barplot(
            counts, colors="#536e87", ylim=(0, 200), border=False,
            axis_param={"at": [0, 100, 200], "gp": {"fontsize": 8}},
        ),
        annotation_height=17, annotation_name_side="right",
        annotation_name_rot=0, annotation_name_gp={"fontsize": 9},
    )
    return {
        "statistics": by_line,
        "ks": ts.HeatmapList(clustered, depth, direction="vertical", gap_mm=4),
    }


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    for name, plot in make_figures().items():
        for suffix in ("png", "svg", "pdf"):
            plot.save(output / f"11_ts_density__{name}.{suffix}")
