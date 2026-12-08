"""Read synthetic methylation around a common anchor with CpG support."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(13105)
    windows = np.arange(-600, 601, 60)
    names = [f"Locus {i:02d}" for i in range(1, 13)]
    classes = pd.Series(np.repeat(["Dip", "Peak", "Flat"], 4), index=names)
    baseline = np.repeat([.72, .32, .48], 4)[:, None]
    center_effect = np.repeat([-.49, .47, .0], 4)[:, None]
    peak = np.exp(-0.5 * (windows / 170) ** 2)
    counts = rng.integers(1, 8, (len(names), len(windows)))
    beta = np.clip(baseline + center_effect * peak
                   + rng.normal(0, .1 / np.sqrt(counts)), 0, 1)
    columns = [str(bp) for bp in windows]
    profile = pd.DataFrame(beta, index=names, columns=columns)
    totals = pd.Series(counts.sum(axis=1), index=names)
    support = ts.rowAnnotation(
        CpGs=ts.anno_barplot(
            totals, side="right", ylim=(0, 130), colors="#536e87", border=False,
            axis_param={"at": [0, 60, 120], "side": "top", "gp": {"fontsize": 8}},
        ),
        side="right", annotation_width=27, annotation_name_side="top", annotation_name_rot=0,
        annotation_name_gp={"fontsize": 9, "fontface": "bold"},
        annotation_label={"CpGs": "CpG sites"},
    )
    plot = ts.Heatmap(
        profile, name="Mean β", column_title="Synthetic methylation around a shared anchor",
        col=ts.colorRamp2([0, .5, 1], ["#f7faf9", "#a4c9be", "#206f60"]),
        vmin=0, vmax=1, heatmap_legend_param={"at": [0, .5, 1]},
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False,
        row_split=classes, row_title=["Dip", "Peak", "Flat"],
        row_title_gp={"fontsize": 9, "fontface": "bold"}, row_gap_mm=2.5,
        row_names_side="left", row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 9},
        column_labels={str(bp): f"{bp:+d} bp" if bp else "Anchor" for bp in (-600, -300, 0, 300, 600)}
                      | {str(bp): "" for bp in windows if bp % 300},
        column_names_rot=0, label_policy="all",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        right_annotation=support, width=116, height=75, dpi=240,
    )
    ts.decorate_heatmap_body(plot, lambda c: c.line(.5, 0, .5, 1, color="#17354f", width=2))
    return plot


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for fmt in ("png", "svg", "pdf"):
        figure.save(target / f"14_ts_profiles__anchored.{fmt}")
