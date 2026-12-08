"""Draw PNG benchmark medians and interquartile ranges from the paired summary."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from run import RESULTS


CASE_NAMES = {
    "bounds-99": "99 × 99, no split",
    "bounds-100": "100 × 100, no split",
    "bounds-101": "101 × 101, no split",
    "bounds-99x101": "99 × 101, no split",
    "bounds-101x99": "101 × 99, no split",
    "manual-row": "101 × 99, manual rows",
    "manual-column": "99 × 101, manual columns",
    "manual-both": "1,000², manual splits",
    "numeric-both": "1,000², numeric splits",
    "manual-tall": "10,000 × 1,000, manual rows",
    "numeric-wide": "1,000 × 10,000, numeric columns",
    "prepared-view": "1,000², prepared view",
}
TIME_LABEL = "From loaded data to PNG"
METRICS = {"total_s": f"{TIME_LABEL} (s)", "peak_rss_mib": "Process peak RSS (MiB)"}
INK, SECONDARY, NEUTRAL, TEAL = "#171717", "#5E6462", "#8D8D88", "#1F6F5F"
STRUCTURE, WHITE = "#E4E7E5", "#FFFFFF"
BASELINE_MARK = {"color": NEUTRAL, "marker": "o", "markerfacecolor": WHITE}
CANDIDATE_MARK = {"color": TEAL, "marker": "D", "markerfacecolor": TEAL}
FORMATS = ("png", "svg", "pdf")
WIDTH_MM = 184
REFERENCE_IDS = ["OAI-VIS-004", "OAI-VIS-014", "OAI-VIS-217"]


def style():
    plt.rcParams.update({
        "font.family": "Arial", "font.size": 8.25, "axes.labelsize": 8.5,
        "axes.edgecolor": SECONDARY, "axes.linewidth": 0.65, "text.color": INK,
        "xtick.color": SECONDARY, "ytick.color": INK, "axes.labelcolor": INK,
        "figure.facecolor": WHITE, "axes.facecolor": WHITE,
        "svg.fonttype": "none", "pdf.fonttype": 42, "svg.hashsalt": "tilesig-ordering-benchmark",
    })


def axes_panel(count, height_mm):
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(WIDTH_MM / 25.4, height_mm / 25.4))
    fig.subplots_adjust(left=0.330, right=0.971, top=1 - 23 / height_mm,
                        bottom=18 / height_mm, wspace=0.26)
    for axis, label in zip(axes, METRICS.values()):
        for side in ("top", "right", "left"):
            axis.spines[side].set_visible(False)
        axis.yaxis.set_tick_params(length=0, pad=8)
        axis.xaxis.set_tick_params(length=3, pad=3)
        axis.xaxis.set_major_locator(MaxNLocator(4, min_n_ticks=3))
        axis.grid(axis="x", color=STRUCTURE, linewidth=0.55)
        axis.set_axisbelow(True)
        axis.set_xlabel(label)
        axis.set_ylim(count - 0.45, -0.55)
        axis.set_xlim(left=0)
    return fig, axes


def draw_interval(axis, y, row, prefix, mark):
    median = float(row[f"{prefix}_median"])
    low, high = float(row[f"{prefix}_q1"]), float(row[f"{prefix}_q3"])
    axis.errorbar(
        median, y, fmt=mark["marker"], xerr=[[median - low], [high - median]],
        markersize=4.2, markeredgewidth=0.9, markeredgecolor=mark["color"],
        markerfacecolor=mark["markerfacecolor"], ecolor=mark["color"],
        capsize=1.7, elinewidth=0.8, zorder=3,
    )


def write_figure(fig, filename, folder):
    for format_name in FORMATS:
        fig.savefig(folder / f"{filename}.{format_name}", dpi=320, facecolor=WHITE)
    plt.close(fig)


def header_and_footer(fig, title, note, height_mm):
    fig.text(0.045, 1 - 5 / height_mm, title, fontsize=11.0, weight="bold", va="top")
    fig.text(0.045, 5 / height_mm, note, fontsize=8.1, color=SECONDARY, va="bottom")


def paired_figure(summaries, comparison, filename, title, folder, count):
    rows = [row for row in summaries if row["comparison"] == comparison]
    names = list(dict.fromkeys(row["case"] for row in rows))
    signals = {(row["metric"], row["case"]): row for row in rows}
    height_mm = 43 + len(names) * 5.4
    fig, axes = axes_panel(len(names), height_mm)
    axes[0].set_yticks(range(len(names)), [CASE_NAMES[name] for name in names])
    for axis, metric in zip(axes, METRICS):
        max_q3 = max(float(signals[(metric, name)][f"{prefix}_q3"])
                     for name in names for prefix in ("baseline", "candidate"))
        axis.set_xlim(0, max_q3 * 1.10)
        for i, name in enumerate(names):
            row = signals[(metric, name)]
            draw_interval(axis, i - 0.16, row, "baseline", BASELINE_MARK)
            draw_interval(axis, i + 0.16, row, "candidate", CANDIDATE_MARK)
    handles = [
        Line2D([], [], label=name, linestyle="none", markersize=4.6, **mark)
        for name, mark in (("Frozen TileSig", BASELINE_MARK), ("Updated TileSig", CANDIDATE_MARK))
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.037, 1 - 11 / height_mm),
               frameon=False, ncols=2, columnspacing=1.5, handletextpad=0.3)
    note = f"Median and interquartile range from {count} fresh-process measurements per condition."
    header_and_footer(fig, title, note, height_mm)
    write_figure(fig, filename, folder)
    return height_mm, names


def ablation_figure(summaries, folder, count):
    height_mm = 82
    fig, axes = axes_panel(7, height_mm)
    stages = [
        (0, "within", "within-svd", "baseline", "Input", BASELINE_MARK),
        (1, "within", "within-svd", "candidate", "Local SVD", CANDIDATE_MARK),
        (2, "within", "within-hierarchical", "candidate", "Hierarchical", CANDIDATE_MARK),
        (4, "item", "item-preserve", "baseline", "Default visibility", BASELINE_MARK),
        (5, "item", "item-preserve", "candidate", "Explicit row tree, preserve order", CANDIDATE_MARK),
        (6, "item", "item-tree", "candidate", "Explicit row tree, tree order", CANDIDATE_MARK),
    ]
    fig.subplots_adjust(left=0.333, top=1 - 20 / height_mm, wspace=0.23)
    axes[0].set_yticks([stage[0] for stage in stages], [stage[4] for stage in stages])
    for axis, metric in zip(axes, METRICS):
        signal = {(row["comparison"], row["candidate"]): row for row in summaries
                  if row["metric"] == metric and row["comparison"] in ("within", "item")}
        max_q3 = max(float(signal[(family, variant)][f"{side}_q3"])
                     for _, family, variant, side, _, _ in stages)
        axis.set_xlim(0, max_q3 * 1.10)
        axis.axhline(3, color=STRUCTURE, lw=0.8)
        for y, family, variant, side, _, mark in stages:
            draw_interval(axis, y, signal[(family, variant)], side, mark)
    title = "Measured costs of explicit ordering modes"
    note = f"Top, 1,000² manual splits. Bottom, 160 × 80 single row block. Median and IQR of {count} runs."
    header_and_footer(fig, title, note, height_mm)
    write_figure(fig, "explicit_ordering", folder)
    return height_mm, [stage[4] for stage in stages]


def specification(title, height_mm, cases, source, labels, count):
    return {
        "claim": title, "visual_form": "small_multiples",
        "metric": {"name": TIME_LABEL, "unit": "s", "direction": "lower", "aggregation": "median"},
        "secondary_metric": {"name": "Peak resident set size", "unit": "MiB", "direction": "lower"},
        "data_source": {"path_or_identifier": f"{source.name} (format=png)",
                        "checksum": sha256(source.read_bytes()).hexdigest()},
        "series_order": labels, "category_order": cases, "ordering_rationale": "predefined_benchmark",
        "uncertainty": {
            "available": True, "type": "other", "sample_or_seed_count": count,
            "note": "First and third quartiles",
        },
        "target": {"medium": "document", "width": WIDTH_MM, "height": height_mm,
                   "unit": "mm", "minimum_text_size_pt": 8},
        "selected_reference_ids": REFERENCE_IDS,
        "output_formats": list(FORMATS),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=RESULTS / "summary.csv")
    parser.add_argument("--output", type=Path, default=RESULTS / "figures")
    args = parser.parse_args()
    with args.summary.open(newline="", encoding="utf-8") as stream:
        summary = [row for row in csv.DictReader(stream) if row["format"] == "png"]
    pair_counts = {int(row["n_pairs"]) for row in summary if row["metric"] in METRICS}
    if len(pair_counts) != 1:
        raise ValueError("Expected a consistent number of measured pairs across the plotted PNG cases")
    count = pair_counts.pop()
    args.output.mkdir(parents=True, exist_ok=True)
    style()
    specifications = {}
    for comparison, filename, title in (
        ("parity", "same_work", "TileSig performance with matching ordering and tree visibility"),
        ("default", "defaults", "TileSig performance with each version’s defaults"),
    ):
        if not any(row["comparison"] == comparison for row in summary):
            continue
        height, cases = paired_figure(summary, comparison, filename, title, args.output, count)
        specifications[filename] = specification(
            title, height, cases, args.summary, ["Frozen TileSig", "Updated TileSig"], count
        )
    if any(row["comparison"] == "within" for row in summary) and any(row["comparison"] == "item" for row in summary):
        height, cases = ablation_figure(summary, args.output, count)
        specifications["explicit_ordering"] = specification(
            "Measured costs of explicit ordering modes", height, cases, args.summary, ["Updated TileSig"], count
        )
    (args.output / "specifications.json").write_text(
        json.dumps(specifications, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
