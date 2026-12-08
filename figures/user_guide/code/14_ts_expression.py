"""Read simulated expression programmes alongside baseline abundance and gene features."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(13101)
    genes = [f"Feature {i:02d}" for i in range(1, 16)]
    samples = [f"{phase}{i}" for phase in "ABC" for i in range(1, 4)]
    modules = pd.Series(np.repeat(["Early peak", "Late peak", "Broad"], 5), index=genes)
    phase = pd.Series(np.repeat(["A", "B", "C"], 3), index=samples)
    effects = np.repeat([[1.0, .05, -.45], [-.55, .05, .9], [.0, .40, .15]], 5, axis=0)
    raw = pd.DataFrame(
        np.exp(rng.uniform(1.0, 3.2, (15, 1)) + np.repeat(effects, 3, axis=1)
               + rng.normal(0, .19, (15, 9))),
        index=genes, columns=samples,
    )
    patterns = raw.sub(raw.mean(axis=1), axis=0).div(raw.std(axis=1), axis=0)
    levels = raw.mean(axis=1).to_frame("Average")
    kinds = pd.DataFrame({"Class": np.where(np.arange(15) % 4 == 0, "Noncoding", "Coding")}, index=genes)
    length = pd.Series(rng.integers(1, 58, len(genes)), index=genes)
    top = ts.HeatmapAnnotation(
        Phase=phase, col={"Phase": {"A": "#dce7ed", "B": "#79a6bd", "C": "#214971"}},
        show_annotation_name=False, show_legend=False, simple_anno_size=3,
    )
    common = dict(
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False, dpi=240, height=83,
        row_names_side="left", row_names_gp={"fontsize": 8.5}, column_names_rot=0,
        column_names_gp={"fontsize": 8.5}, column_title_gp={"fontsize": 10, "fontface": "bold"},
    )
    relative = ts.Heatmap(
        patterns, name="Row z-score", column_title="Relative expression",
        col=ts.colorRamp2([-2, 0, 2], ["#2e6d9f", "#f9faf9", "#bd813b"]),
        vmin=-2, vmax=2, heatmap_legend_param={"at": [-2, 0, 2]},
        row_split=modules, row_gap_mm=2.5,
        row_title=["Early peak", "Late peak", "Broad"], row_title_gp={"fontsize": 9, "fontface": "bold"},
        top_annotation=top, width=86, **common,
    )
    abundance = ts.Heatmap(
        levels, name="Average (a.u.)", column_title="Abundance",
        col=ts.colorRamp2([0, 20, 40], ["#f7faf9", "#a6cbc1", "#267968"]),
        vmin=0, vmax=40, heatmap_legend_param={"at": [0, 20, 40]},
        show_rownames=False, show_colnames=False, width=20, **common,
    )
    feature_class = ts.Heatmap(
        kinds, name="Feature class", column_title="Class",
        col={"Coding": "#4a6888", "Noncoding": "#ccd8df"},
        show_rownames=False, show_colnames=False, width=13, **common,
    )
    span = ts.rowAnnotation(
        Length=ts.anno_points(
            length, which="row", side="right", ylim=(0, 60), pch=16, size=1.1,
            gp={"col": "#214971"}, border=False, background=False,
            axis_param={"side": "bottom", "at": [0, 30, 60], "gp": {"fontsize": 8}},
        ),
        side="right", annotation_width=26, annotation_name_side="top", annotation_name_rot=0,
        annotation_label={"Length": "Length (kb)"}, annotation_name_gp={"fontsize": 10, "fontface": "bold"},
    )
    return ts.HeatmapList(
        relative, abundance, feature_class, span, gap_mm=[5, 4, 6],
        column_title="Expression timing and feature context",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"}, padding_mm=2,
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_expression__programmes.{fmt}")
