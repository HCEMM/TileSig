"""Align two independent assays and inspect a descriptive row-wise association."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(13104)
    ids = [f"Pair {i:02d}" for i in range(1, 13)]
    samples = [f"S{i}" for i in range(1, 9)]
    cohorts = pd.Series(np.repeat(["Batch A", "Batch B"], 4), index=samples)
    modules = pd.Series(np.repeat(["Inverse", "Positive", "Mixed"], 4), index=ids)
    beta = pd.DataFrame(rng.uniform(.13, .87, (12, 8)), index=ids, columns=samples)
    slopes = np.repeat([-3, 3, 0], 4)
    signal = beta.sub(.5).mul(slopes, axis=0).add(3) + rng.normal(0, .35, beta.shape)
    signal = signal.loc[ids, samples]
    r = beta.corrwith(signal, axis=1).to_frame("r")
    context = pd.Series(np.where(np.arange(12) % 3 == 0, "Distal", "Near anchor"), index=ids)
    context_track = ts.rowAnnotation(
        Context=context, col={"Context": {"Distal": "#456d92", "Near anchor": "#d5e0e4"}},
        simple_anno_size=4, show_annotation_name=False,
    )
    styles = dict(
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False, dpi=240, height=78,
        row_names_side="left", row_names_gp={"fontsize": 8.5},
        column_names_rot=0, column_names_gp={"fontsize": 8.5},
        column_title_gp={"fontsize": 10, "fontface": "bold"},
    )
    batch_colours = {"Batch": {"Batch A": "#cddce6", "Batch B": "#3c6a89"}}
    batch = ts.HeatmapAnnotation(
        Batch=cohorts, col=batch_colours, show_annotation_name=False, simple_anno_size=3,
    )
    methylation = ts.Heatmap(
        beta, name="Methylation β", column_title="Synthetic methylation",
        col=ts.colorRamp2([0, .5, 1], ["#f7faf9", "#b4d3ca", "#23786a"]),
        vmin=0, vmax=1, heatmap_legend_param={"at": [0, .5, 1]},
        row_split=modules, row_title=["Inverse", "Positive", "Mixed"],
        row_title_gp={"fontsize": 9, "fontface": "bold"},
        row_gap_mm=2.5, left_annotation=context_track, top_annotation=batch, width=62,
        **styles,
    )
    expression = ts.Heatmap(
        signal, name="Signal (a.u.)", column_title="Paired expression signal",
        col=ts.colorRamp2([1, 3, 5], ["#f5f8fb", "#a4bdd3", "#305d87"]),
        vmin=1, vmax=5, heatmap_legend_param={"at": [1, 3, 5]},
        top_annotation=batch, show_rownames=False, width=62, **styles,
    )
    correlations = ts.pheatmap(
        r, name="Pearson r", main="Association",
        color=ts.colorRamp2([-1, 0, 1], ["#8fabca", "#f8faf9", "#d8ad76"]),
        vmin=-1, vmax=1, legend_breaks=[-1, 0, 1], display_numbers=True, number_format="%+.2f",
        fontsize_number=8.5, number_color="#17354f", show_rownames=False, show_colnames=False,
        width=23, **styles,
    )
    return ts.HeatmapList(
        methylation, expression, correlations, gap_mm=[5, 5],
        column_title="Two assays aligned by feature and sample",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"}, padding_mm=2,
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_multimodal__assays.{fmt}")
