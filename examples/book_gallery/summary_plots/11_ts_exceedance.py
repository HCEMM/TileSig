"""Plot observed exceedance percentages and the sample size of each batch."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(20261118)
    measurements = {
        "Batch A": rng.normal(94, 14, 96),
        "Batch B": np.r_[rng.normal(104, 14, 63), 120.0, np.nan],
        "Batch C": np.r_[rng.normal(97, 14, 90), rng.normal(164, 16, 30)],
        "Batch D": rng.normal(131, 19, 40),
    }
    valid = {batch: values[np.isfinite(values)] for batch, values in measurements.items()}
    counts = pd.Series({batch: len(values) for batch, values in valid.items()})
    thresholds = np.arange(80, 201, 20)
    rates = pd.DataFrame(
        {batch: 100 * (values[:, None] > thresholds).mean(axis=0)
         for batch, values in valid.items()},
        index=thresholds,
    )

    sizes = ts.HeatmapAnnotation(
        Samples=ts.anno_text(
            counts.map(lambda count: f"n = {count}"),
            gp={"fontsize": 10, "fontface": "bold", "col": "#17354f"},
        ),
        annotation_height=7,
        show_annotation_name=False,
    )
    return ts.pheatmap(
        rates,
        name="Above threshold",
        main="Response-time exceedance by batch",
        scale="none",
        cluster_rows=False,
        cluster_cols=False,
        row_title="Threshold (ms)",
        row_title_gp={"fontsize": 10},
        row_names_side="left",
        column_names_side="top",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        top_annotation=sizes,
        color=ts.colorRamp2([0, 50, 100], ["#f8fbfa", "#b5d4cd", "#6fa89d"]),
        vmin=0,
        vmax=100,
        legend_breaks=[0, 25, 50, 75, 100],
        legend_labels=["0%", "25%", "50%", "75%", "100%"],
        display_numbers=True,
        number_format="%.1f%%",
        fontsize_number=9,
        number_color="#132b33",
        fontsize=10,
        angle_col=0,
        border_color="#ffffff",
        width=99,
        height=64,
        dpi=240,
        use_gpu=False,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"11_ts_exceedance__response_times.{suffix}")
