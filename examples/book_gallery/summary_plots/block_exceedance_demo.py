"""Render the mean and exceedance share for the same blocks of synthetic data.

Run with a development installation of TileSig:
    python block_exceedance_demo.py [output_directory]
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts


STATIONS = ("Station A", "Station B", "Station C")
WINDOWS = tuple(f"Window {number}" for number in range(1, 6))
BLOCK_SIDE = 10
THRESHOLD = 2.0


def synthetic_measurements():
    """Make a 30 by 50 source matrix with one 10 by 10 block per station and window."""
    baseline = [
        [0.08, 0.29, 0.38, 0.57, 0.42],
        [0.12, 0.15, 0.00, 0.27, 0.44],
        [0.21, 0.31, 0.18, 0.00, 0.46],
    ]
    spikes = [
        [0, 1, 2, 4, 2],
        [0, 0, 5, 1, 3],
        [1, 3, 3, 5, 4],
    ]
    rng = np.random.default_rng(17)
    cells_per_block = BLOCK_SIDE**2
    raw = np.empty((len(STATIONS) * BLOCK_SIDE, len(WINDOWS) * BLOCK_SIDE))
    for row, _ in enumerate(STATIONS):
        for column, _ in enumerate(WINDOWS):
            readings = np.full(cells_per_block, baseline[row][column])
            readings[:spikes[row][column]] = 3.0
            if (row, column) == (2, 3):
                readings[50:] = np.nan
            rng.shuffle(readings)
            rows = slice(row * BLOCK_SIDE, (row + 1) * BLOCK_SIDE)
            columns = slice(column * BLOCK_SIDE, (column + 1) * BLOCK_SIDE)
            raw[rows, columns] = readings.reshape(BLOCK_SIDE, BLOCK_SIDE)
    return raw


def summarize_blocks(raw):
    # Both summaries use the same block boundaries and finite observations.
    blocks = raw.reshape(len(STATIONS), BLOCK_SIDE, len(WINDOWS), BLOCK_SIDE)
    valid = np.isfinite(blocks)
    block_axes = (1, 3)
    measured = valid.sum(axis=block_axes)
    hits = (valid & (blocks > THRESHOLD)).sum(axis=block_axes)
    means = np.where(valid, blocks, 0.).sum(axis=block_axes) / measured
    return means, hits, measured


def outline_examples(column, row, x, y, width, height, sink):
    """Outline the two equal-mean blocks at the same positions in both panels."""
    if row == 1 and column in (1, 2):
        sink.write(
            f'<rect x="{x - .47 * width}" y="{y - .46 * height}" '
            f'width="{.94 * width}" height="{.92 * height}" '
            'fill="none" stroke="#17354f" stroke-width="4"/>'
        )


def make_figure():
    means, hits, measured = summarize_blocks(synthetic_measurements())
    shares = hits / measured
    np.testing.assert_allclose(means[1, 1:3], [0.15, 0.15])
    np.testing.assert_array_equal(hits[1, 1:3], [0, 5])
    np.testing.assert_array_equal(measured[1, 1:3], [100, 100])
    assert hits[2, 3] == 5 and measured[2, 3] == 50

    def frame(values):
        return pd.DataFrame(values, index=STATIONS, columns=WINDOWS)

    counts = frame([
        [f"{hit} / {total}" for hit, total in zip(row_hits, row_totals)]
        for row_hits, row_totals in zip(hits, measured)
    ])
    common = dict(
        scale="none",
        cluster_rows=False,
        cluster_columns=False,
        row_names_side="left",
        column_names_rot=0,
        label_policy="all",
        row_names_gp={"fontsize": 9, "col": "#354454"},
        column_names_gp={"fontsize": 8.5, "col": "#354454"},
        column_title_gp={"fontsize": 12, "fontface": "bold", "col": "#17354f"},
        fontsize_number=10,
        number_color="#141f28",
        cell_fun=outline_examples,
        rect_gp={"col": "white", "lwd": .8},
        rasterized=False,
        width=79,
        height=41,
        dpi=240,
        use_gpu=False,
    )
    legend_text = {"labels_gp": {"fontsize": 8.5}, "title_gp": {"fontsize": 9}}
    average = ts.Heatmap(
        frame(means),
        name="Mean (a.u.)",
        column_title="Block mean",
        col=ts.colorRamp2([0, .7], ["#f6f8f8", "#aab9c4"]),
        vmin=0,
        vmax=.7,
        heatmap_legend_param={"at": [0, .35, .7], **legend_text},
        cell_labels=True,
        number_format="%.2f",
        **common,
    )
    exceedance = ts.Heatmap(
        frame(shares),
        name="Share",
        column_title=f"Above {THRESHOLD:g} (hits / measured)",
        col=ts.colorRamp2([0, .05, .10], ["#f3f8f6", "#a9d8cd", "#65b4a4"]),
        vmin=0,
        vmax=.10,
        heatmap_legend_param={
            "at": [0, .05, .10], "labels": ["0%", "5%", "10%"], **legend_text,
        },
        cell_labels=counts,
        **common,
    )
    return ts.HeatmapList(
        average,
        exceedance,
        gap_mm=8,
        column_title="Same mean, different exceedance",
        column_title_gp={"fontsize": 15, "fontface": "bold", "col": "#17354f"},
        padding_mm=3,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", nargs="?", type=Path, default=Path("block_exceedance"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.save(args.output / f"block_exceedance.{suffix}")
