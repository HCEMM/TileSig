"""Compare the four split configurations on one simulated 1,000 × 1,000 matrix."""

from argparse import ArgumentParser
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colorbar import ColorbarBase
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.figure import Figure


def simulated_matrix():
    """Make matched row and column profiles, then shuffle each axis independently."""
    rng = np.random.default_rng(42)
    group_index = np.repeat(np.arange(4), 250)
    group_names = np.array(list("ABCD"))[group_index]
    centers = np.arange(4) * np.pi / 2
    strengths = np.array([1.12, 0.88, 1.02, 0.76])

    row_angles, column_angles = (
        centers[group_index] + rng.uniform(-0.42, 0.42, 1000) for _ in range(2)
    )
    row_profiles = np.column_stack((np.cos(row_angles), np.sin(row_angles)))
    column_profiles = np.column_stack((np.cos(column_angles), np.sin(column_angles)))
    scale = strengths[group_index, None]
    values = (row_profiles * scale) @ (column_profiles * scale).T
    values += rng.normal(0, 0.10, values.shape)

    rows, columns = (rng.permutation(1000) for _ in range(2))
    matrix = pd.DataFrame(
        values[np.ix_(rows, columns)].astype(np.float32),
        index=[f"row-{i:04d}" for i in rows],
        columns=[f"column-{i:04d}" for i in columns],
    )
    return (
        matrix,
        pd.Series(group_names[rows], index=matrix.index),
        pd.Series(group_names[columns], index=matrix.columns),
    )


def comparison():
    matrix, row_groups, column_groups = simulated_matrix()
    original = matrix.to_numpy(copy=True)
    color = ts.colorRamp2([-1, 0, 1], ["#2166ac", "#ffffff", "#ef8a0c"])
    configurations = [
        ("Rows and columns", "Paired groups and local SVD",
         dict(row_split=row_groups, column_split=column_groups)),
        ("Columns only", "Row alignment and local column SVD", dict(column_split=column_groups)),
        ("Rows only", "Column alignment and local row SVD", dict(row_split=row_groups)),
        ("No splits", "Two-dimensional angular ordering", {}),
    ]

    figure = Figure(figsize=(8.8, 10.6), dpi=180, facecolor="white")
    FigureCanvasAgg(figure)
    ink, secondary = "#171717", "#515965"
    figure.text(0.06, 0.979, "Automatic heatmap ordering", va="top",
                fontsize=21, fontweight="bold", color=ink)
    figure.text(0.06, 0.94, "One simulated 1,000 × 1,000 matrix across four split configurations",
                va="top", fontsize=10.5, color=secondary)

    width = 0.413
    height = width * figure.get_figwidth() / figure.get_figheight()
    for i, (title, description, splits) in enumerate(configurations):
        # Omit ordering to use the automatic rule for the supplied splits.
        plot = ts.Heatmap(
            matrix, **splits, col=color, z_score=False, vmin=-1, vmax=1,
            width=92, height=92, dpi=180, use_raster=True, raster_resize_mat=True,
            row_gap=1.2, column_gap=1.2, show_row_names=False, show_column_names=False,
            show_heatmap_legend=False, row_title="", column_title="", use_gpu=False,
        )
        row_index, column_index = ts.row_order(plot), ts.column_order(plot)
        np.testing.assert_array_equal(np.sort(row_index), np.arange(1000))
        np.testing.assert_array_equal(np.sort(column_index), np.arange(1000))
        gaps = [250, 500, 750]
        np.testing.assert_array_equal(plot.row_breaks, gaps if "row_split" in splits else [])
        np.testing.assert_array_equal(plot.col_breaks, gaps if "column_split" in splits else [])
        if splits:
            np.testing.assert_array_equal(
                row_groups.iloc[row_index].to_numpy(),
                column_groups.iloc[column_index].to_numpy(),
            )
        else:
            assert plot.render_report["diagonal_order"]["method"] == "angular"
            assert not np.array_equal(row_index, np.arange(1000))
            assert not np.array_equal(column_index, np.arange(1000))

        left = (0.06, 0.527)[i % 2]
        bottom = (0.515, 0.103)[i // 2]
        ax = figure.add_axes((left, bottom, width, height))
        native = plot.to_matplotlib(ax=ax)
        x, y, w, h = native.body_bounds
        ax.set_xlim(x, x + w)
        ax.set_ylim(y + h, y)
        figure.text(left, bottom + height + 0.031, title, va="bottom",
                    fontsize=13.5, fontweight="bold", color=ink)
        figure.text(left, bottom + height + 0.013, description, va="bottom",
                    fontsize=10, color=secondary)
    np.testing.assert_array_equal(matrix.to_numpy(), original)

    figure.text(0.5, 0.074, "Simulated value", ha="center", va="center",
                fontsize=10, fontweight="bold", color=ink)
    scale = ColorbarBase(
        figure.add_axes((0.30, 0.048, 0.40, 0.013)),
        cmap=ListedColormap(color(np.linspace(-1, 1, 255))[:, :3]),
        norm=Normalize(-1, 1), orientation="horizontal", ticks=[-1, 0, 1],
    )
    scale.outline.set_visible(False)
    scale.ax.tick_params(labelsize=9, length=0, pad=4, labelcolor=secondary)
    return figure


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path("automatic_heatmap_ordering.png"))
    destination = parser.parse_args().output
    destination.parent.mkdir(parents=True, exist_ok=True)
    comparison().savefig(destination, format="png")
