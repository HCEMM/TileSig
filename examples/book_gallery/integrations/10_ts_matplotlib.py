"""Align a Matplotlib profile with the columns of a TileSig heatmap."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

import tilesig as ts


def make_figure():
    minutes = np.arange(0, 36, 5)
    readings = pd.DataFrame(
        [
            [20, 22, 24, 27, 29, 30, 30, 29],
            [20, 23, 26, 28, 30, 31, 30, 29],
            [21, 23, 25, 29, 32, 32, 31, 30],
            [19, 21, 24, 27, 28, 29, 28, 28],
            [20, 22, 23, 26, 29, 30, 29, 29],
        ],
        index=[f"Probe {i}" for i in range(1, 6)],
        columns=minutes,
    )
    dpi = 240
    teal = "#1f6f5f"
    heatmap = ts.Heatmap(
        readings,
        name="Temperature (°C)",
        col=ts.colorRamp2([18, 25, 32], ["#f5f8f7", "#a1c8c0", teal]),
        vmin=18,
        vmax=32,
        z_score=False,
        row_cluster=False,
        col_cluster=False,
        show_colnames=False,
        column_title="Probe temperatures during warm-up",
        column_title_gp={"fontsize": 11, "fontface": "bold"},
        row_names_side="left",
        row_names_gp={"fontsize": 9},
        heatmap_legend_param={
            "at": [18, 25, 32],
            "title_gp": {"fontsize": 9},
            "labels_gp": {"fontsize": 9},
        },
        width=123,
        height=33,
        dpi=dpi,
    )
    figure = Figure(dpi=dpi, facecolor="white")
    panel = figure.add_axes([0, 0, 1, 1])
    view = heatmap.to_matplotlib(ax=panel)
    image_height, image_width = view.image.get_array().shape[:2]
    left, _, body_width, _ = view.body_bounds

    # Use the PNG at its native physical size. Both axes use figure fractions.
    profile_height = int(1.60 * dpi)
    full_height = image_height + profile_height
    figure.set_size_inches(image_width / dpi, full_height / dpi)
    panel.set_position([0, profile_height / full_height, 1, image_height / full_height])

    # Anchor the line axes to the matrix body, including when the figure resizes.
    profile = panel.inset_axes([
        left / image_width,
        (0.44 * dpi - profile_height) / image_height,
        body_width / image_width,
        0.91 * dpi / image_height,
    ])
    positions = view.column_centers
    means = readings.mean(axis=0).rename(index=str).reindex(positions.index)
    profile.plot(
        positions, means,
        color=teal, linewidth=1.6, marker="o", markersize=3.5,
    )
    profile.set(
        xlim=(left, left + body_width), ylim=(18, 33), yticks=[20, 25, 30],
        xlabel="Elapsed time (min)", ylabel="Mean (°C)",
    )
    profile.set_xticks(positions, labels=positions.index)
    profile.tick_params(labelsize=9, length=3, width=0.7)
    profile.xaxis.label.set_size(9)
    profile.yaxis.label.set_size(9)
    profile.spines[["top", "right"]].set_visible(False)
    profile.spines[["bottom", "left"]].set_color("#7b8583")
    profile.spines[["bottom", "left"]].set_linewidth(0.7)
    profile.set_axisbelow(True)
    profile.grid(axis="y", color="#e4e7e5", linewidth=0.7)
    return figure


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.savefig(output / f"10_ts_matplotlib__warmup.{suffix}")
