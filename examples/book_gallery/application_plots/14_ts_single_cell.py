"""Compare individual synthetic cells with the corresponding group summaries."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figures():
    states = ["State A", "State B", "State C"]
    sizes = [24, 18, 30]
    genes = [f"Marker {i:02d}" for i in range(1, 13)]
    cells = [f"Cell {i:02d}" for i in range(1, sum(sizes) + 1)]
    groups = pd.Series(np.repeat(states, sizes), index=cells)
    families = pd.Series(np.repeat(["Set A", "Set B", "Set C"], 4), index=genes)
    rng = np.random.default_rng(13103)
    rates = np.full((12, len(cells)), .34)
    for state_number, state in enumerate(states):
        selected = groups.eq(state).to_numpy()
        rates[4 * state_number:4 * (state_number + 1), selected] = rng.uniform(.15, 6, selected.sum())
    counts = pd.DataFrame(rng.poisson(rates), index=genes, columns=cells)
    summary = ts.aggregate_groups(counts, groups, group_order=states)
    labels = {state: f"{state} · n={n}" for state, n in summary.group_sizes.items()}
    common = dict(
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False,
        row_split=families, row_gap_mm=2.5, row_names_side="left",
        row_names_gp={"fontsize": 9}, row_title=["Set A", "Set B", "Set C"],
        row_title_gp={"fontsize": 9, "fontface": "bold"},
        column_title_gp={"fontsize": 12, "fontface": "bold", "col": "#17354f"},
        height=77, dpi=240,
    )
    per_cell = ts.Heatmap(
        np.log1p(counts), name="log(1 + count)",
        column_title=[f"{state.removeprefix('State ')} · n={n}" for state, n in summary.group_sizes.items()],
        col=ts.colorRamp2([0, 1.4, 2.8], ["#f6faf9", "#9dc6ba", "#246d60"]),
        vmin=0, vmax=2.8, heatmap_legend_param={"at": [0, 1.4, 2.8]},
        column_split=groups, column_gap_mm=2.5, show_colnames=False, width=103, **common,
    )
    dots = summary.dot_heatmap(
        name="Mean raw count", size_legend_title="Fraction detected", dot_max_size_mm=5.2,
        col=ts.colorRamp2([0, 2, 4], ["#f6faf9", "#9dc6ba", "#246d60"]),
        vmin=0, vmax=4, heatmap_legend_param={"at": [0, 2, 4]},
        column_title="Known cell groups summarised",
        column_labels=labels, column_names_rot=0, column_names_gp={"fontsize": 9},
        rect_gp={"col": "#e5eaec", "lwd": .5}, width=88, **common,
    )
    return {"cells": per_cell, "groups": dots}


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    for stem, figure in make_figures().items():
        for fmt in ("png", "svg", "pdf"):
            figure.save(target / f"14_ts_single_cell__{stem}.{fmt}")
