"""Render Figure 3 and its two timing supplements from saved measured records."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT / "validation/fetal_genescore_split_benchmark_2026-11-25"
ENGINES = {
    "tilesig": ("TileSig", "#e41a1c", "o", "-"),
    "pycomplexheatmap": ("PyComplexHeatmap", "#377eb8", "s", "--"),
    "r_complexheatmap": ("R ComplexHeatmap", "#4daf4a", "D", "-."),
}
STAGES = {
    "shared_order_s": ("Ordering", "#9A65AF"),
    "shared_block_mean_s": ("BlockMean", "#2A9D80"),
    "read_s": ("Read render input", "#E5A536"),
    "render_png_s": ("Draw and save PNG", "#517EA8"),
}
INK, MUTED, GRID = "#17354F", "#4E6275", "#DCE4EB"


def publication_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK,
        "axes.labelcolor": INK, "axes.edgecolor": "#A8B8C7", "axes.linewidth": .7,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.major.size": 3,
        "ytick.major.size": 3, "xtick.major.width": .55, "ytick.major.width": .55,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
    })


def save(fig, stem):
    fig.savefig(HERE / f"{stem}.pdf", metadata={"Title": stem.replace("_", " ")})
    fig.savefig(HERE / f"{stem}.png", dpi=300)
    plt.close(fig)


def heading(ax, letter, caption):
    ax.text(0, 1.075, letter, transform=ax.transAxes, fontsize=12, fontweight="bold")
    ax.annotate(caption, xy=(0, 1.075), xycoords=ax.transAxes, xytext=(19, 0),
                textcoords="offset points", fontsize=10, fontweight="bold")


def engine_handles(*, lines=True):
    return [
        Line2D([], [], label=title, color=color, marker=marker,
               linestyle=style if lines else "None", linewidth=1.45, markersize=5)
        for title, color, marker, style in ENGINES.values()
    ]


def style_axes(ax, direction="y", *, grid_color=GRID):
    ax.set_axisbelow(True)
    ax.grid(axis=direction, color=grid_color, linewidth=.55)
    ax.spines[["right", "top"]].set_visible(False)


def bracket(values):
    return values.quantile(.25), values.median(), values.quantile(.75)


def recorded(source, expected):
    state = json.loads((HERE / source / "checkpoint.json").read_text())
    rows = pd.DataFrame(state["runs"].values())
    if len(rows) != expected:
        raise ValueError(f"Expected {expected} documented {source} runs, got {len(rows)}")
    return rows


def comparison_rows(synthetic, genescore):
    synthetic = synthetic.assign(
        dataset="Synthetic", size=synthetic["shape"].str[0],
        seconds=synthetic["read_to_png_s"],
    )
    if not synthetic.groupby("size")["input_sha256"].nunique().eq(1).all():
        raise ValueError("The repeated synthetic renders should use identical input within each size")
    genescore = genescore.assign(dataset="GeneScore", size=genescore["columns"],
                                seconds=genescore["source_to_png_s"])
    if not genescore.groupby("size")["effective_sha256"].nunique().eq(1).all():
        raise ValueError("The GeneScore tools did not receive identical blocks within each size")
    both = pd.concat([synthetic, genescore], ignore_index=True)
    both["rss_gib"] = both["sampled_tree_rss_lifetime_mib"] / 1024
    both.to_csv(HERE / "figure3_run_measurements.csv", index=False)
    return both


def scaling(ax, observations, metric, ylabel, xlabel):
    sizes = np.sort(observations["size"].unique())
    positions = np.arange(len(sizes))
    expected = observations.groupby("size").size() // len(ENGINES)
    rows = []
    for dx, (engine, (_, color, marker, line)) in zip((-.055, 0, .055), ENGINES.items(), strict=True):
        engine_data = observations.loc[observations["engine"].eq(engine)]
        medians = []
        for x, size in zip(positions, sizes, strict=True):
            group = engine_data.loc[engine_data["size"].eq(size)]
            values = group.loc[group["status"].eq("success"), metric].dropna()
            if values.empty:
                medians.append(np.nan)
                ax.annotate(f"0/{expected[size]}", (x + dx, .06), xycoords=("data", "axes fraction"),
                            ha="center", color=color, fontsize=7.5)
                continue
            low, median, high = bracket(values)
            medians.append(median)
            ax.scatter(x + dx + np.linspace(-.095, .095, len(values)), values,
                       marker=marker, color=color, s=13, alpha=.33, linewidths=0, zorder=3,
                       clip_on=False)
            ax.errorbar(x + dx, median, yerr=[[median - low], [high - median]], color=color,
                        marker=marker, markersize=5, capsize=2.6, elinewidth=1.05,
                        markeredgecolor="white", markeredgewidth=.4, zorder=5, clip_on=False)
            if len(values) != expected[size]:
                ax.annotate(f"{len(values)}/{expected[size]}", (x + dx, median),
                            xytext=(1, 7), textcoords="offset points", color=color, fontsize=7.5)
            rows.append({
                "dataset": group["dataset"].iloc[0], "size": size, "engine": engine,
                "metric": metric, "n_success": len(values), "n_planned": int(expected[size]),
                "median": median, "q1": low, "q3": high,
            })
        ax.plot(positions + dx, medians, color=color, linestyle=line, linewidth=1.45, zorder=2)
    ax.set(xlim=(-.4, len(sizes) - .57), ylim=(0, None), ylabel=ylabel, xlabel=xlabel)
    ax.set_xticks(positions, [f"{int(s):,}" for s in sizes])
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=3))
    style_axes(ax)
    return rows


def main_figure():
    runs = comparison_rows(recorded("synthetic", 54), recorded("genescore", 36))
    f, ax = plt.subplots(2, 2, figsize=(7.08, 5.85))
    f.subplots_adjust(left=.105, right=.975, top=.863, bottom=.154, hspace=.59, wspace=.315)
    f.legend(handles=engine_handles(), loc="upper center", bbox_to_anchor=(.532, .986),
             ncol=3, frameon=False, columnspacing=2.1, handlelength=2.5)
    metrics = []
    for i, (dataset, x_name) in enumerate((
        ("Synthetic", "Square matrix side length, n"),
        ("GeneScore", "Cells (8,166 genes per matrix)"),
    )):
        for j, (name, y_name, label) in enumerate((
            ("seconds", "Time to PNG (s)", "wall time"),
            ("rss_gib", "Peak tree RSS (GiB)", "peak memory"),
        )):
            axes = ax[i, j]
            heading(axes, "ABCD"[2 * i + j], f"{dataset} {label}")
            metrics.extend(scaling(axes, runs.loc[runs["dataset"].eq(dataset)], name, y_name, x_name))
    f.text(.106, .068, "Three fresh-process repeats per point. Whiskers show the interquartile range.",
           color=MUTED, fontsize=8)
    f.text(.106, .037, "GeneScore timings include shared, split-preserving BlockMean before rendering.",
           color=MUTED, fontsize=8)
    pd.DataFrame(metrics).to_csv(HERE / "figure3_summary.csv", index=False)
    save(f, "figure3_benchmark")


def workflow_supplement():
    runs = pd.read_csv(ARCHIVE / "benchmark_runs.csv").replace({"signalmap": "tilesig"})
    subset = runs.loc[runs["columns"].eq(10000)].copy()
    if len(subset) != 12 or not subset["status"].eq("success").all():
        raise ValueError("Expected the 12 archived 10,000-cell observations")
    subset["rss_gib"] = subset["sampled_tree_rss_lifetime_mib"] / 1024
    subset["sum_recorded_stage_s"] = subset[list(STAGES)].sum(axis=1)
    subset.to_csv(HERE / "figure3_workflow_measurements.csv", index=False)
    options = {
        "control": "Saved order", "ordering": "Ordering",
        "block_mean": "BlockMean", "ordering_block_mean": "Ordering +\nBlockMean",
    }
    f, (a, b) = plt.subplots(1, 2, sharey=True, figsize=(7.08, 4.45),
                             gridspec_kw={"width_ratios": [2.9, 1]})
    f.subplots_adjust(left=.206, right=.973, bottom=.237, top=.750, wspace=.27)
    f.text(.063, .955, "Fetal lung GeneScore · 8,166 genes × 10,000 cells",
           fontsize=11, fontweight="bold")
    legend = [Patch(facecolor=color, label=label, edgecolor="none") for label, color in STAGES.values()]
    f.legend(handles=legend, loc="upper left", bbox_to_anchor=(.064, .907), frameon=False, ncol=4,
             columnspacing=1.35, handlelength=1.15)
    heading(a, "A", "Measured workflow stages")
    heading(b, "B", "Peak RSS")
    for group, setting in enumerate(options):
        for shift, (engine, (_, color, marker, _)) in zip((-.225, 0, .225), ENGINES.items(), strict=True):
            row = subset.loc[subset["task"].eq(setting) & subset["engine"].eq(engine)].iloc[0]
            y = group + shift
            offset = 0
            for stage, (_, stage_color) in STAGES.items():
                duration = row[stage]
                if duration > 0:
                    a.barh(y, duration, left=offset, height=.18, color=stage_color, linewidth=0)
                    offset += duration
            a.annotate(f"{offset:.1f}", (offset, y), textcoords="offset points", xytext=(3, 0),
                       va="center", fontsize=7.5)
            a.scatter(-.027, y, marker=marker, color=color, s=20,
                      transform=a.get_yaxis_transform(), clip_on=False)
            b.scatter(row["rss_gib"], y, marker=marker, color=color, s=32, zorder=3)
    a.set_yticks(np.arange(len(options)), labels=list(options.values()))
    a.tick_params(axis="y", length=0, pad=16)
    b.tick_params(axis="y", length=0, labelleft=False)
    a.set(ylim=(3.47, -.47), xlim=(0, subset["sum_recorded_stage_s"].max() * 1.13),
          xlabel="Sum of recorded stage times (s)")
    b.set(xlim=(0, subset["rss_gib"].max() * 1.18), xlabel="Peak worker RSS (GiB)")
    for axes in (a, b):
        style_axes(axes, "x")
        axes.xaxis.set_major_locator(MaxNLocator(5, min_n_ticks=3))
        axes.spines["left"].set_visible(False)
        for y in (.5, 1.5, 2.5):
            axes.axhline(y, color=GRID, linewidth=.55, zorder=0)
    f.legend(handles=engine_handles(lines=False), loc="lower left",
             bbox_to_anchor=(.06, .071), frameon=False, ncol=3, handletextpad=.45,
             columnspacing=1.8)
    f.text(.067, .035, "One archived observation per setting and library. Peak RSS covers the render worker.",
           color=MUTED, fontsize=7.8)
    save(f, "figure3_supplement_workflow")


def bigwig_supplement():
    bigwig = pd.read_csv(HERE / "bigwig/benchmark_runs.csv")
    if len(bigwig) != 3 or not bigwig["input_and_signal_values_match"].all():
        raise ValueError("Expected three validated bigWig measurements")
    f, (a, b) = plt.subplots(1, 2, figsize=(7.08, 3.15))
    f.subplots_adjust(left=.218, right=.971, bottom=.26, top=.72, wspace=.71)
    f.text(.055, .929, "Fetal lung epithelial ATAC profiles", fontsize=11, fontweight="bold")
    f.text(.055, .853, "15 bigWig tracks · 10,000 peak windows · 50 bins per window", color=MUTED, fontsize=8.5)
    heading(a, "A", "Extraction and total")
    heading(b, "B", "Plotting stages")
    for axes, rows in (
        (a, [
            ("Read and bin\nbigWigs", "extract_stage_s", "#2A9D80"),
            ("Complete\nworkflow", "workflow_to_png_s", "#355474"),
        ]),
        (b, [
            ("Load and\nprepare", "load_and_prepare", "#9A65AF"),
            ("Draw and\nsave PDF", "draw_and_write_pdf", "#517EA8"),
            ("Export PNG", "png_export", "#E5A536"),
        ]),
    ):
        for y, (_, field, color) in enumerate(rows):
            points = bigwig[field]
            low, median, high = bracket(points)
            axes.scatter(points, y + np.linspace(-.095, .095, len(points)),
                         color=color, alpha=.42, s=27, zorder=3, linewidths=0)
            axes.errorbar(median, y, xerr=[[median - low], [high - median]], color=color,
                          fmt="o", markersize=5.3, capsize=3, elinewidth=1.3, zorder=4)
            axes.annotate(f"{median:.1f} s", (median, y), xytext=(0, -12),
                          textcoords="offset points", ha="center", fontsize=7.8)
        max_time = bigwig[[field for _, field, _ in rows]].max().max()
        axes.set(ylim=(len(rows) - .48, -.48), xlim=(0, max_time * 1.18), xlabel="Time (s)")
        axes.set_yticks(range(len(rows)), [title for title, _, _ in rows])
        axes.tick_params(axis="y", length=0, pad=5)
        axes.xaxis.set_major_locator(MaxNLocator(nbins=4, min_n_ticks=3))
        style_axes(axes, "x")
        axes.spines["left"].set_visible(False)
    f.text(.056, .066, "Three repeats. Extraction includes staging from the NAS and writing binned arrays.",
           fontsize=7.8, color=MUTED)
    f.text(.056, .029, "Dark symbols show medians, whiskers show IQRs and faint symbols show individual runs.",
           fontsize=7.8, color=MUTED)
    save(f, "figure3_supplement_bigwig")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", choices=["all", "main", "workflow", "bigwig"], default="all")
    panel = parser.parse_args().panel
    publication_style()
    for key, render in (("main", main_figure), ("workflow", workflow_supplement), ("bigwig", bigwig_supplement)):
        if panel in ("all", key):
            render()
