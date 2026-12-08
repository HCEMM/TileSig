"""Align independent signal and state tables on a synthetic chromosome axis."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    assembly = "toy-assembly"
    sizes = {"chrR": 1120, "chrS": 820, "chrT": 540}
    windows = ts.bin_genome(sizes, bin_size=100, chrom_order=["chrS", "chrR", "chrT"], assembly=assembly)
    rng = np.random.default_rng(20261118)
    signal_intervals = []
    for chrom, length in sizes.items():
        for start in range(0, length, 80):
            if chrom == "chrS" and 240 <= start < 400:
                continue
            location = start / length
            reference = 1.5 + 0.8 * np.sin(2 * np.pi * location)
            perturbed = reference + 2 * np.exp(-((location - .72) / .16) ** 2)
            values = rng.normal([reference, reference, perturbed, perturbed], .16)
            signal_intervals.append([chrom, start, min(start + 68, length), *values])
    samples = ["Ref 1", "Ref 2", "Follow-up 1", "Follow-up 2"]
    signal = pd.DataFrame(signal_intervals, columns=["chrom", "start", "end", *samples])
    states = pd.DataFrame(
        [("chrS", 0, 320, "Neutral"), ("chrS", 320, 720, "Active"),
         ("chrR", 0, 350, "Marked"), ("chrR", 350, 680, "Neutral"), ("chrR", 680, 1120, "Active"),
         ("chrT", 0, 260, "Neutral"), ("chrT", 260, 540, "Marked")],
        columns=["chrom", "start", "end", "State"],
    )
    values = ts.normalize_genomic_signals_to_bins(signal, value_column=samples, window=windows)
    state = ts.normalize_genomic_signals_to_bins(states, value_column="State", window=windows)
    coverage = ts.normalize_genomic_signals_to_bins(signal, method="coverage", window=windows)["coverage"]
    groups = pd.Series(windows.chrom.to_numpy(), index=values.index)

    # Coordinates are zero-based points. Locate the one containing half-open window.
    landmarks = [("chrS", 185, "Site S"), ("chrR", 625, "Site R"), ("chrT", 300, "Site T")]
    site_labels = pd.Series(None, index=values.index, dtype=object)
    for chrom, bp, label in landmarks:
        hit = windows.chrom.eq(chrom) & windows.start.le(bp) & windows.end.gt(bp)
        site_labels.loc[values.index[hit.to_numpy()]] = label
    labels = ts.HeatmapAnnotation(
        Sites=ts.anno_mark(site_labels.index, site_labels, which="column", labels_rot=0,
                          labels_gp={"fontsize": 9, "col": "#17354f"}),
        side="bottom", show_annotation_name=False,
    )
    key = ts.Legend(title="Missing signal", labels=["No record"],
                    legend_gp={"fill": "#d7dce1"}, labels_gp={"fontsize": 9})
    common = dict(
        z_score=False, row_cluster=False, col_cluster=False, show_colnames=False,
        row_names_side="left", row_names_gp={"fontsize": 9}, width=119, dpi=240, use_gpu=False,
    )
    def mark_unmeasured(j, i, x, y, w, h, sink):
        window_id, sample = sink.plotter.col_names[j], sink.plotter.row_names[i]
        if pd.isna(values.at[window_id, sample]):
            ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h).rect(fill="#d7dce1")

    signal_plot = ts.Heatmap(
        values.T.fillna(0), name="Signal (a.u.)",
        col=ts.colorRamp2([0, 1.8, 3.6], ["#f9fbfa", "#a9cbc3", "#1f6f5f"]),
        vmin=0, vmax=3.6,
        column_split=groups, column_title=["chrS", "chrR", "chrT"],
        column_title_gp={"fontsize": 11, "fontface": "bold", "col": "#17354f"},
        column_gap_mm=3, height=29, heatmap_legend_list=[key],
        heatmap_legend_param={"at": [0, 1.8, 3.6]}, cell_fun=mark_unmeasured,
        **common,
    )
    categories = ts.Heatmap(
        state.fillna("Uncalled").T, name="Segment state",
        col={"Neutral": "#e7edea", "Active": "#70aa9e", "Marked": "#315377", "Uncalled": "#c8cbd0"},
        height=7, **common,
    )
    measured = ts.HeatmapAnnotation(
        Coverage=ts.anno_barplot(
            coverage.mul(100), colors="#536e87", ylim=(0, 100), border=False,
            axis_param={"at": [0, 50, 100], "labels": ["0%", "50%", "100%"], "gp": {"fontsize": 8}},
        ),
        annotation_height=21, annotation_name_rot=0, annotation_name_gp={"fontsize": 9},
    )
    spread = ts.HeatmapAnnotation(
        Ref_gap=ts.anno_points(
            (values["Ref 1"] - values["Ref 2"]).abs(), pch=16, size=1.25,
            gp={"col": "#315377"}, ylim=(0, .8), border=False, background=False,
            axis_param={"at": [0, .4, .8], "gp": {"fontsize": 8}},
        ),
        annotation_label={"Ref_gap": "Ref. gap (a.u.)"},
        annotation_height=17, annotation_name_rot=0, annotation_name_gp={"fontsize": 9},
    )
    return ts.HeatmapList(
        signal_plot, categories, measured, spread, labels,
        direction="vertical", gap_mm=[3, 4, 3, 3],
        column_title="Signals and coverage across toy chromosomes",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        padding_mm=2,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.save(output / f"13_ts_atlas__multitrack.{suffix}")
