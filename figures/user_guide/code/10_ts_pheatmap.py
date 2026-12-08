"""Cluster a synthetic calibration matrix with pheatmap-style arguments."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_heatmap():
    offsets = pd.DataFrame(
        [
            [0.2, 0.1, 0.3, 0.4, 1.5, 1.6, 1.8, 1.7],
            [0.3, 0.2, 0.5, 0.4, 1.6, 1.7, 1.9, 1.8],
            [1.6, 1.7, 1.5, 1.4, 0.4, 0.3, 0.1, 0.2],
            [1.8, 1.6, 1.7, 1.5, 0.5, 0.4, 0.2, 0.1],
            [0.9, 1.0, 0.8, 0.9, 0.8, 0.9, 1.1, 1.0],
            [0.7, 0.9, 0.8, 1.0, 0.9, 1.1, 1.0, 1.2],
        ],
        index=[f"Sensor {i}" for i in range(1, 7)],
        columns=[f"Run {i}" for i in range(1, 9)],
    )
    runs = pd.DataFrame(
        {"Setting": ["Standard"] * 4 + ["Elevated"] * 4},
        index=offsets.columns,
    )
    return ts.pheatmap(
        offsets,
        color=ts.colorRamp2([0, 1, 2], ["#f7faf9", "#9cc7bf", "#43847a"]),
        vmin=0,
        vmax=2,
        name="Offset (mV)",
        main="Calibration offsets by sensor and run",
        scale="none",
        cluster_rows=True,
        cluster_cols=True,
        clustering_method="complete",
        clustering_distance_rows="euclidean",
        clustering_distance_cols="euclidean",
        cutree_rows=1,
        cutree_cols=1,
        annotation_col=runs,
        annotation_colors={"Setting": {"Standard": "#b0bed1", "Elevated": "#174b82"}},
        display_numbers=True,
        number_format="%.1f",
        fontsize_number=9,
        number_color="#101b23",
        fontsize=10,
        angle_col=0,
        legend_breaks=[0, 1, 2],
        cellwidth=39,
        cellheight=26,
        dpi=240,
        use_gpu=False,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_heatmap()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"10_ts_pheatmap__calibration.{suffix}")
