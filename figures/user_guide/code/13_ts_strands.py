"""Compare strand-specific and strand-pooled signal in a coordinate zoom."""
from pathlib import Path
import sys

import pandas as pd
import tilesig as ts


def make_figure():
    windows = ts.bin_genome(
        {"chrR": 300}, bin_size=50, coordinates="one_based_closed", assembly="toy-assembly",
    )
    records = pd.DataFrame(
        [("chrR", 45, 95, "+", 6.0), ("chrR", 101, 101, "+", 3.0),
         ("chrR", 147, 182, "-", 5.0), ("chrR", 183, 240, "-", 8.0),
         ("chrR", 211, 250, "*", 2.0), ("chrR", 251, 275, "+", 0.0)],
        columns=["chrom", "start", "end", "strand", "signal"],
    )
    records = ts.convert_intervals(records, coordinates="one_based_closed", strand_policy="separate")

    def signal(bins, policy):
        return ts.normalize_genomic_signals_to_bins(
            records, value_column="signal", window=bins,
            window_coordinates="one_based_closed",
            strand_policy=policy,
        )["signal"]

    pooled = signal(windows, "ignore")
    frame = pd.DataFrame({
        "Plus strand": signal(windows.assign(strand="+"), "separate").to_numpy(),
        "Minus strand": signal(windows.assign(strand="-"), "separate").to_numpy(),
        "Pooled": pooled,
    }, index=pooled.index)

    def mark_unmeasured(j, i, x, y, w, h, sink):
        row, column = sink.plotter.row_names[i], sink.plotter.col_names[j]
        if pd.isna(frame.at[row, column]):
            cell = ts.DrawingContext(sink, x - w / 2, y - h / 2, w, h)
            cell.rect(fill="#d7dce1", stroke="white")
            cell.text("NA", fontsize=9 * sink.plotter.dpi / 72, color="#17354f")

    return ts.pheatmap(
        frame.fillna(0), main="Strand-specific signal on chrR", name="Signal (a.u.)",
        scale="none", cluster_rows=False, cluster_cols=False,
        color=ts.colorRamp2([0, 4, 8], ["#ffffff", "#bad7d1", "#74a79d"]),
        vmin=0, vmax=8, legend_breaks=[0, 4, 8],
        display_numbers=True, number_format="%.1f", number_color="#17354f", fontsize_number=9,
        fontsize=9, angle_col=0, row_names_side="left",
        row_title="Zero-based window", row_title_gp={"fontsize": 10},
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        border_color="white", width=82, height=62, dpi=240, use_gpu=False,
        cell_fun=mark_unmeasured,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    figure = make_figure()
    for suffix in ("png", "svg", "pdf"):
        figure.save(output / f"13_ts_strands__locus.{suffix}")
