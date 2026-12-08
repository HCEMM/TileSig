"""Compare synthetic accessibility and matched-site CpG methylation by window."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


SAMPLES = ["Reference", "Follow-up"]


def synthetic_inputs():
    windows = ts.bin_genome({"chrR": 460, "chrS": 440}, bin_size=100, assembly="toy-assembly")
    accessibility = pd.DataFrame(
        [("chrR", 0, 145, 5.2, 6.0), ("chrR", 145, 315, 2.4, 4.8),
         ("chrR", 315, 460, 3.7, 3.2), ("chrS", 0, 130, 4.8, 3.6),
         ("chrS", 130, 275, 6.1, 4.0), ("chrS", 275, 440, 2.7, 5.6)],
        columns=["chrom", "start", "end", *SAMPLES],
    )
    centers = [(0.71, 0.45), (0.45, 0.56), (0.26, 0.32), (0.56, 0.46), (0.13, 0.13),
               (0.62, 0.35), (0.00, 0.00), (0.37, 0.21), (0.72, 0.81), (0.22, 0.43)]
    paired_counts = [6, 4, 2, 0, 3, 6, 5, 5, 3, 2]
    rng = np.random.default_rng(20261118)
    sites = []
    for window, center, shared in zip(windows.itertuples(index=False), centers, paired_counts, strict=True):
        positions = range(window.start + 8, window.end, 12)
        beta = np.clip(rng.normal(center, 0.034, size=(len(positions), len(SAMPLES))), 0, 1)
        if center == (0.0, 0.0):
            beta[:] = 0
        # A site measured in just one sample cannot contribute to a paired mean.
        beta[shared:shared + 1, 1] = np.nan
        beta[shared + 1:, 0] = np.nan
        for bp, (ref, followup) in zip(positions, beta, strict=True):
            sites.append((window.chrom, bp, bp + 1, ref, followup))
    cpgs = pd.DataFrame(sites, columns=["chrom", "start", "end", *SAMPLES])
    return windows, accessibility, cpgs


def summarize(windows, intervals, cpgs):
    access = ts.normalize_genomic_signals_to_bins(
        intervals, value_column=SAMPLES, method="weighted", window=windows,
    )
    shared = cpgs.loc[np.isfinite(cpgs[SAMPLES]).all(axis=1)]
    methylation = ts.normalize_genomic_signals_to_bins(
        shared, value_column=SAMPLES, method="absolute", window=windows,
    )
    counts = ts.normalize_genomic_signals_to_bins(
        shared, value=np.ones(len(shared)), method=lambda values, widths, bin_width: len(values),
        empty_value=0, window=windows,
    )[0].astype(int)
    return access, methylation, counts


def mark_missing(values):
    def draw(j, i, x, y, w, h, sink):
        row, column = sink.plotter.row_names[i], sink.plotter.col_names[j]
        if pd.isna(values.at[row, column]):
            context = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
            context.rect(fill="#d7dce1", stroke="white")
            context.text("NA", fontsize=9 * sink.plotter.dpi / 72, color="#17354f")
    return draw


def make_figure():
    windows, intervals, cpgs = synthetic_inputs()
    accessibility, methylation, counts = summarize(windows, intervals, cpgs)
    change = methylation["Follow-up"].sub(methylation["Reference"]).mul(100).to_frame("Delta beta")
    beta_labels = methylation.map(lambda value: f"{value:.3f}", na_action="ignore").fillna("")
    change_labels = change.map(lambda value: f"{value:+.1f}" if value else "0.0",
                               na_action="ignore").fillna("")
    splits = pd.Series(windows.chrom.to_numpy(), index=accessibility.index)
    style = dict(
        cluster_rows=False, cluster_cols=False, scale="none", display_numbers=True,
        height=79, dpi=240, use_gpu=False, angle_col=0, border_color="white",
        fontsize=9, fontsize_number=9, number_color="#17354f",
        column_title_gp={"fontsize": 10, "fontface": "bold"}, row_names_side="left",
        heatmap_legend_param={"legend_height": 16, "title_gp": {"fontsize": 9},
                              "labels_gp": {"fontsize": 9}},
    )
    signal = ts.pheatmap(
        accessibility, main="Accessibility", name="Accessibility (a.u.)",
        color=ts.colorRamp2([0, 4, 8], ["#f9fbfc", "#c2d5e7", "#779cbb"]),
        vmin=0, vmax=8, legend_breaks=[0, 4, 8], width=37, number_format="%.1f",
        row_split=splits, row_title=["chrR", "chrS"],
        row_title_gp={"fontsize": 9, "fontface": "bold"}, row_gap_mm=3,
        **style,
    )
    beta = ts.pheatmap(
        methylation.fillna(0), main="Mean methylation", name="Mean β",
        color=ts.colorRamp2([0, .5, 1], ["#f8faf9", "#b7d7ce", "#72a99c"]),
        vmin=0, vmax=1, legend_breaks=[0, .5, 1], width=37,
        cell_fun=mark_missing(methylation), show_rownames=False,
        **dict(style, display_numbers=beta_labels),
    )
    missing = ts.Legend(title="Methylation NA", labels=["No matched sites"],
                        legend_gp={"fill": "#d7dce1"}, labels_gp={"fontsize": 9},
                        title_gp={"fontsize": 9})
    delta = ts.pheatmap(
        change.fillna(0), main="Change (pp)", name="Δβ (pp)",
        color=ts.colorRamp2([-40, 0, 40], ["#91aecd", "#ffffff", "#dbb17a"]),
        vmin=-40, vmax=40, legend_breaks=[-40, 0, 40], width=30,
        cell_fun=mark_missing(change), heatmap_legend_list=[missing],
        show_rownames=False, show_colnames=False,
        **dict(style, display_numbers=change_labels),
    )
    n_cpgs = ts.rowAnnotation(
        CpGs=ts.anno_text(counts.astype(str), which="row", gp={"fontsize": 9, "col": "#17354f"}),
        side="right", annotation_width=23, annotation_name_side="top",
        annotation_label={"CpGs": "Matched CpGs"}, annotation_name_rot=0,
        annotation_name_gp={"fontsize": 10, "fontface": "bold"},
    )
    return ts.HeatmapList(
        signal, beta, delta, n_cpgs, gap_mm=[5, 5, 4], main_heatmap=0,
        column_title="Accessibility and CpG methylation by window",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        padding_mm=2,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.save(output / f"13_ts_methylation__paired_cpgs.{suffix}")
