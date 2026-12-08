"""Compare signal summaries and union coverage on a small synthetic chromosome."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    windows = ts.bin_genome({"chrR": 450}, bin_size=100, assembly="toy-assembly")
    intervals = pd.DataFrame(
        [("chrR", 0, 60, 2.0), ("chrR", 40, 80, 8.0), ("chrR", 120, 160, 0.0),
         ("chrR", 230, 300, 6.0), ("chrR", 400, 450, 4.0)],
        columns=["chrom", "start", "end", "signal"],
    )

    def summarize(method, **kwargs):
        return ts.normalize_genomic_signals_to_bins(
            intervals, window=windows, value_column="signal", method=method, **kwargs,
        )["signal"]

    signals = pd.DataFrame({
        "Record mean": summarize("absolute"),
        "Weighted": summarize("weighted"),
        "Zero fill": summarize("w0", empty_value=0),
        "Maximum": summarize(lambda values, widths, bin_width: values.max(axis=0)),
    })
    coverage = 100 * ts.normalize_genomic_signals_to_bins(intervals, window=windows, method="coverage")
    coverage.columns = ["Covered (%)"]

    def mark_unmeasured(j, i, x, y, w, h, sink):
        row, column = sink.plotter.row_names[i], sink.plotter.col_names[j]
        if pd.isna(signals.at[row, column]):
            cell = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
            cell.rect(fill="#d7dce1", stroke="white")
            cell.text("NA", fontsize=9 * sink.plotter.dpi / 72, color="#17354f")

    options = dict(
        cluster_rows=False, cluster_cols=False, scale="none", display_numbers=True, number_color="#17354f",
        fontsize_number=9, fontsize=9, angle_col=0, height=47, dpi=240, use_gpu=False,
        column_title_gp={"fontsize": 11, "fontface": "bold"},
        row_names_side="left", border_color="white",
    )
    signal_plot = ts.pheatmap(
        signals.fillna(0), main="Interval signal summaries", name="Signal (a.u.)",
        color=ts.colorRamp2([0, 4, 8], ["#ffffff", "#b8d7d1", "#73a79c"]),
        vmin=0, vmax=8, legend_breaks=[0, 4, 8], number_format="%.2f", width=89,
        cell_fun=mark_unmeasured,
        **options,
    )
    coverage_plot = ts.pheatmap(
        coverage, main="Union coverage", name="Coverage (%)",
        color=ts.colorRamp2([0, 50, 100], ["#f7f9fc", "#c9d8e7", "#8eabc8"]),
        vmin=0, vmax=100, legend_breaks=[0, 50, 100], number_format="%.0f%%",
        show_rownames=False, width=28,
        **options,
    )
    return ts.HeatmapList(signal_plot, coverage_plot, gap_mm=6)


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"13_ts_aggregation__window_summaries.{suffix}")
