"""Keep low-coverage windows visible when comparing two synthetic tracks."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def mark_unmeasured(values):
    def draw(j, i, x, y, w, h, sink):
        row, column = sink.plotter.row_names[i], sink.plotter.col_names[j]
        if pd.isna(values.at[row, column]):
            cell = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
            cell.rect(fill="#d7dce1", stroke="white")
            cell.text("NA", fontsize=8.5 * sink.plotter.dpi / 72, color="#17354f")
    return draw


def make_figure():
    windows = ts.bin_genome({"chrR": 600, "chrS": 570}, bin_size=100, assembly="toy-assembly")
    baseline_width = [95, 100, 35, 80, 100, 90, 90, 100, 85, 40, 70, 70]
    followup_width = [100, 95, 100, 35, 0, 90, 60, 100, 85, 95, 100, 65]
    baseline_value = [3, 4, 2, 6, 5, 4, 4, 3, 5, 1, 3, 5]
    followup_value = [4, 6, 5, 2, 2, 3, 6, 3, 4, 5, 5, 2]

    def aggregate(widths, values):
        lengths = pd.Series(widths, index=windows.index)
        records = windows.assign(end=windows.start + lengths, signal=values).loc[lengths.gt(0)]
        weighted = ts.normalize_genomic_signals_to_bins(records, value_column="signal", window=windows)["signal"]
        coverage = ts.normalize_genomic_signals_to_bins(records, window=windows, method="coverage")["coverage"]
        return weighted, coverage

    baseline, before_covered = aggregate(baseline_width, baseline_value)
    followup, after_covered = aggregate(followup_width, followup_value)
    observed = pd.DataFrame({"Baseline": baseline, "Follow-up": followup})
    coverage = pd.DataFrame({"Baseline": before_covered, "Follow-up": after_covered})
    eligible = coverage.ge(.60).all(axis=1)
    change = (followup - baseline).where(eligible).to_frame("Difference")
    splits = pd.Series(windows.chrom.to_numpy(), index=observed.index)
    style = dict(
        scale="none", cluster_rows=False, cluster_cols=False,
        height=91, dpi=240, use_gpu=False,
        fontsize=9, fontsize_number=8.5, number_color="#17354f",
        angle_col=0, column_title_gp={"fontsize": 10, "fontface": "bold"},
        display_numbers=True, border_color="white", row_names_side="left",
        heatmap_legend_param={"legend_height": 17, "title_gp": {"fontsize": 9},
                              "labels_gp": {"fontsize": 9}},
    )
    levels = ts.pheatmap(
        observed.fillna(0), main="Observed level", name="Signal (a.u.)",
        color=ts.colorRamp2([0, 3, 6], ["#ffffff", "#c6d8e8", "#779dbc"]),
        vmin=0, vmax=6, legend_breaks=[0, 3, 6], number_format="%.0f",
        row_split=splits, row_title=["chrR", "chrS"], row_title_gp={"fontsize": 9, "fontface": "bold"},
        row_gap_mm=3, width=32, cell_fun=mark_unmeasured(observed), **style,
    )
    covered = ts.pheatmap(
        coverage.mul(100), main="Coverage", name="Coverage (%)",
        color=ts.colorRamp2([0, 50, 100], ["#ffffff", "#bddbd2", "#76aa9e"]),
        vmin=0, vmax=100, legend_breaks=[0, 50, 100], number_format="%.0f%%",
        show_rownames=False, width=34, **style,
    )
    masked = ts.Legend(title="Filtered change", labels=["Either track <60%"],
                       legend_gp={"fill": "#d7dce1"}, labels_gp={"fontsize": 9})
    change_labels = change.fillna(0).map(lambda value: f"{value:+.0f}" if value else "0")
    differences = ts.pheatmap(
        change.fillna(0), main="Follow-up minus baseline", name="Change (a.u.)",
        color=ts.colorRamp2([-3, 0, 3], ["#96b4cf", "#ffffff", "#d7ad76"]),
        vmin=-3, vmax=3, legend_breaks=[-3, 0, 3],
        heatmap_legend_list=[masked], show_rownames=False, width=41,
        cell_fun=mark_unmeasured(change), **dict(style, display_numbers=change_labels),
    )
    return ts.HeatmapList(
        levels, covered, differences, gap_mm=[5, 5],
        column_title="Window-level changes with a 60% coverage rule",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        padding_mm=2,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for suffix in ("png", "svg", "pdf"):
        plot.save(output / f"13_ts_contrast__coverage_filter.{suffix}")
