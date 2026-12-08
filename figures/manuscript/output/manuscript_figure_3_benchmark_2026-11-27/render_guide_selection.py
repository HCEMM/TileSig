"""Render the Figure 3 benchmark selection or publish the approved figure and supplement."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator
import numpy as np
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from guide_benchmark_data import (
    DATASETS, FETAL_PROTOCOL, GUIDE, LABELS, PACKAGES, REAL_SIZES, SIZES, load_exports, load_fetal,
    load_ordering, load_synthetic, source_hashes,
)
from render_benchmark_figures import ENGINES, publication_style, style_axes


HERE = Path(__file__).resolve().parent
OUT = HERE / "guide_selection"
FINAL = HERE / "final_figure"
WIDTH = 205
MARGIN = 7
TABLE_WIDTH = WIDTH - 2 * MARGIN
REGULAR, BOLD = "BenchmarkRegular", "BenchmarkBold"
BODY = 8.7
INK, MUTED, EMPHASIS = "#2B1933", "#5A4B66", "#552764"
RULE, GROUP_FILL, GRID = "#CDBBD9", "#EFE7F7", "#E9E0F0"
PACKAGE_COLORS = {
    "TileSig": EMPHASIS,
    "PyComplexHeatmap": "#8356A8",
    "R ComplexHeatmap": "#A681BD",
}
SERIES = {name: (PACKAGE_COLORS[name], marker, dash) for name, _, marker, dash in ENGINES.values()}
NUMBER_COLORS = dict(zip(PACKAGES, (EMPHASIS, "#65438C", "#765482"), strict=True))

SYNTHETIC_NOTE = "Six square float32 normal matrices. One seed and one run per size and package."
EXPORT_SETUP = "Raster uses matched BlockMean, 72 dpi and disk. Full vector used 72 dpi and RAM-backed output."
EXPORT_STATS = "PDF/SVG: one run per setting, except TileSig full vector (three: median time, highest RSS)."
EXPORT_STOP = "Crosses show RSS at the 55 GB full-vector guard, which also counted the temporary output."
FETAL_NOTES = (
    "The first three inputs used mean-bin columns. The 71,752-column input used individual cells.",
    "Ward ordering, reindexing, annotations, drawing and PNG encoding are timed. No additional BlockMean was used.",
)
ORDERING_NOTES = (
    "One observation per dataset and mode. From loaded matrices to PNG includes ordering and BlockMean.",
    "Peak process-tree RSS is sampled during the PNG measurement window.",
)


def display(value, decimals=2):
    if pd.isna(value):
        return "—"
    return f"{value:,.{decimals}f}"


def group(title, detail, rows):
    return {"title": title, "detail": detail, "rows": rows}


def draw_table(stem, title, subtitle, headers, widths, left_count, groups, notes, *,
               preview=False, out=OUT, main_table=False):
    if sum(widths) != TABLE_WIDTH:
        raise ValueError(f"{stem}: column widths do not fit the page")
    n_rows = sum(len(item["rows"]) for item in groups)
    notes = [line for note in notes for line in simpleSplit(note, REGULAR, 8.2, TABLE_WIDTH * mm)]
    height = 29 + 5.7 * len(groups) + 4.8 * n_rows + 6 + 3.8 * len(notes)
    path = out / f"{stem}.pdf"
    c = Canvas(str(path), pagesize=(WIDTH * mm, height * mm), invariant=1)
    c.setTitle(title)

    def text(value, x, top, *, size=BODY, font=REGULAR, color=INK, right=False):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        draw = c.drawRightString if right else c.drawString
        draw(x * mm, (height - top) * mm, value)

    def line(top, color, weight):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(weight)
        c.line(MARGIN * mm, (height - top) * mm, (WIDTH - MARGIN) * mm, (height - top) * mm)

    edges = np.r_[MARGIN, MARGIN + np.cumsum(widths)]

    def row(values, top, *, header=False, bold_columns=()):
        for i, (value, width) in enumerate(zip(values, widths, strict=True)):
            right = i >= left_count
            x = edges[i + 1] - 2 if right else edges[i] + 2
            is_best = i in bold_columns
            font = BOLD if header or is_best else REGULAR
            if pdfmetrics.stringWidth(value, font, BODY) / mm > width - 3.75:
                raise ValueError(f"{stem}: {value!r} is too wide for column {i+1}")
            color = EMPHASIS if is_best else MUTED if value == "—" else INK
            text(value, x, top, font=font, color=color, right=right)

    text(title, MARGIN, 11.25, size=14, font=BOLD)
    text(subtitle, MARGIN, 17.25, size=9, color=MUTED)
    if main_table:
        text("Bold marks the lowest value or highest completion rate.",
             WIDTH - MARGIN, 17.25, size=8.2, color=MUTED, right=True)
    line(21.8, INK, .75)
    row(headers, 26.25, header=True)
    top = 28.9
    for item in groups:
        line(top, RULE, .55)
        c.setFillColor(HexColor(GROUP_FILL))
        c.rect(MARGIN * mm, (height - top - 5.7) * mm, TABLE_WIDTH * mm, 5.7 * mm, stroke=0, fill=1)
        text(item["title"], MARGIN + 2, top + 3.8, font=BOLD, color=EMPHASIS)
        text(item["detail"], WIDTH - MARGIN - 2, top + 3.8, color=MUTED, right=True)
        top += 5.7
        bold_by_row = item.get("bold_by_row", [()] * len(item["rows"]))
        for values, bold_columns in zip(item["rows"], bold_by_row, strict=True):
            row(values, top + 3.35, bold_columns=bold_columns)
            top += 4.8
    line(top, INK, .65)
    for i, note in enumerate(notes):
        text(note, MARGIN, top + 5.1 + i * 3.8, size=8.2, color=MUTED)
    c.save()
    if preview:
        subprocess.run(["pdftoppm", "-singlefile", "-png", "-r", "300", str(path),
                        str(path.with_suffix(""))], check=True)
    return path


def main_summary(synthetic, exports, real):
    synthetic = synthetic[synthetic.side.eq(10000)].set_index("package").loc[list(PACKAGES)]
    real = real[real["columns"].eq(71752)].set_index("package").loc[list(PACKAGES)]

    def best_columns(values, select=min):
        measured = [(i, value) for i, value in enumerate(values, start=2) if pd.notna(value)]
        best = select((value for _, value in measured), default=None)
        return tuple(i for i, value in measured if value == best)

    def compare(label, metric, values, digits=2, *, missing="—"):
        values = tuple(values)
        cells = [display(value, digits) if pd.notna(value) else missing for value in values]
        return (label, metric, *cells), best_columns(values)

    def comparison_group(title, detail, comparisons):
        rows, bold_by_row = zip(*comparisons, strict=True)
        return {**group(title, detail, rows), "bold_by_row": bold_by_row}

    export_rows = []
    for format_ in ("PDF", "SVG"):
        raster = exports[(exports["format"] == format_) & exports.body.eq("Raster · BlockMean")]
        raster = raster.set_index("package").loc[list(PACKAGES)]
        export_rows.extend((
            compare(f"{format_} · BlockMean", "Loaded to file (s)", raster.export_s),
            compare("", "Peak RAM (GiB)", raster.rss_gib),
            compare("", "File size (MiB)", raster.file_mib),
        ))
    for format_ in ("PDF", "SVG"):
        vector = exports[(exports["format"] == format_) & exports.body.eq("Full vector")]
        vector = vector.set_index("package").loc[list(PACKAGES)]
        export_rows.append(compare(f"{format_} · full vector", "Loaded to file (s)",
                                   vector.export_s, missing="Stopped†"))

    completion = ("", "Completed / planned", *(f"{ok}/{n}" for ok, n in zip(real.completed, real.planned, strict=True)))
    completion_rates = real.completed / real.planned.where(real.planned.gt(0))
    return [
        comparison_group("Synthetic PNG", "10,000 × 10,000 · full input · one run per package", [
            compare("PNG · full matrix", "Loaded to PNG (s)", synthetic.loaded_to_png_s, 3),
            compare("", "Peak RAM (GiB)", synthetic.rss_gib),
            compare("", "File size (MiB)", synthetic.png_mib),
        ]),
        comparison_group("PDF and SVG export", "10,000 × 10,000 · loaded matrix", export_rows),
        comparison_group("Fetal lung RNA", "10,000 × 71,752 · individual cells", [
            compare("PNG · Ward order", "Loaded to PNG (s)", real.loaded_to_png_s),
            compare("", "Ward and reorder (s)", real.ward_and_reorder_s),
            compare("", "Peak RAM (GiB)", real.rss_gib),
            (completion, best_columns(completion_rates, select=max)),
        ]),
    ]


def plot_header(fig, title, subtitle, *, supplement=None):
    if supplement is not None:
        title = f"Figure S{supplement} | {title}"
    fig.text(.035, .944, title, fontsize=14, weight="bold", va="top")
    fig.text(.035, .879, subtitle, fontsize=9, color=MUTED, va="top")


def plot_notes(fig, notes, *, first=.085, gap=.038):
    for i, note in enumerate(notes):
        fig.text(.035, first - gap * i, note, fontsize=8.2, color=MUTED, va="center")


def log_axis(ax, axis):
    value_axis = ax.xaxis if axis == "x" else ax.yaxis
    set_scale = ax.set_xscale if axis == "x" else ax.set_yscale
    set_scale("log")
    value_axis.set_major_locator(LogLocator(base=10))
    value_axis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    value_axis.set_minor_locator(LogLocator(base=10, subs=(2, 5)))


def save_plot(fig, stem, out=OUT):
    destination = out / f"{stem}.pdf"
    fig.savefig(destination, metadata={"Title": stem.replace("_", " ")})
    fig.savefig(destination.with_suffix(".png"), dpi=300)
    plt.close(fig)
    return destination


def engine_key(fig):
    handles = [Line2D([], [], color=color, marker=marker, linestyle=dash, lw=1.35, ms=4.7, label=name)
               for name, (color, marker, dash) in SERIES.items()]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(.026, .834),
               ncols=3, frameon=False, fontsize=8.7, columnspacing=1.8)


def label_peak(ax, points, values, field, package):
    index = int(np.argmax(values))
    value = values[index]
    color = NUMBER_COLORS[package]
    decimals = 3 if field in ("loaded_to_png_s", "png_mib") else 2
    offset, ha, va, leader = (5, 0), "left", "center", None
    if field == "png_mib":
        # All three file-size peaks occur at the same matrix size. Spread the
        # labels around that cluster and use short lines to identify the points.
        offset, ha, va = {
            "TileSig": ((13, -26), "left", "top"),
            "PyComplexHeatmap": ((0, 8), "center", "bottom"),
            "R ComplexHeatmap": ((20, -10), "left", "top"),
        }[package]
        leader = dict(arrowstyle="-", color=color, lw=.55, shrinkA=3, shrinkB=3)
    elif field == "ward_and_reorder_s":
        offset, ha, va = {
            "TileSig": ((5, -4), "left", "top"),
            "PyComplexHeatmap": ((5, 4), "left", "bottom"),
            "R ComplexHeatmap": ((5, 0), "left", "center"),
        }[package]
    elif field == "rss_gib":
        offset, ha, va = {
            "TileSig": ((5, -3), "left", "top"),
            "PyComplexHeatmap": ((5, 0), "left", "center"),
            "R ComplexHeatmap": ((5, 4), "left", "bottom"),
        }[package]
    ax.annotate(
        display(value, decimals), (points[index], value), xytext=offset, textcoords="offset points",
        fontsize=8.2, color=color, ha=ha, va=va, arrowprops=leader, zorder=5,
    ).set_gid("benchmark-value")


def label_dot(ax, x, y, color, decimals=2):
    fraction, _ = ax.transLimits.transform(ax.transScale.transform((x, y)))
    side = 1 if fraction < .62 else -1
    ax.annotate(
        display(x, decimals), (x, y), xytext=(side * 5, 0), textcoords="offset points",
        fontsize=8.2, color=color, ha="left" if side == 1 else "right", va="center", zorder=5,
    ).set_gid("benchmark-value")


def scaling(data, stem, title, subtitle, shapes, size_col, ticks, metrics, x_label, notes, *,
            out=OUT, supplement=None):
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH / 25.4, 113 / 25.4))
    fig.subplots_adjust(left=.077, right=.979, bottom=.235, top=.694, wspace=.34)
    plot_header(fig, title, subtitle, supplement=supplement)
    engine_key(fig)
    position = np.arange(len(shapes))
    for ax, (field, label) in zip(axes, metrics, strict=True):
        ax.set_title(label, fontsize=10, weight="bold", loc="left", pad=9)
        log_axis(ax, "y")
        style_axes(ax, grid_color=GRID)
        for name, (color, marker, dash) in SERIES.items():
            rows = data[data.package.eq(name)].set_index(size_col).loc[list(shapes)]
            values = rows[field].to_numpy()
            ax.plot(position, values, linestyle=dash, color=color, marker=marker, lw=1.35, ms=4.8)
            if supplement is not None:
                label_peak(ax, position, values, field, name)
        ax.set_xticks(position, ticks)
        ax.tick_params(axis="both", labelsize=8.2)
        last = position[-1]
        # Set aside the last quarter of the axis for endpoint labels.
        padding = (last + .31) / 3 if supplement is not None and field != "png_mib" else .31
        ax.set_xlim(-.31, last + padding)
        ax.margins(y=.16 if supplement is not None else .14)
    fig.supxlabel(x_label, y=.151, fontsize=8.7, color=INK)
    plot_notes(fig, notes, first=.102, gap=.034)
    return save_plot(fig, stem, out)


def export_plot(exports, *, out=OUT, supplement=None):
    fig, axes = plt.subplots(2, 3, figsize=(WIDTH / 25.4, 158 / 25.4))
    fig.subplots_adjust(left=.314, right=.977, bottom=.158, top=.746, hspace=.47, wspace=.39)
    plot_header(fig, "PDF and SVG export performance", "10,000 × 10,000 synthetic matrix · 2,048 × 2,048 px heatmap body",
                supplement=supplement)
    handles = [
        Line2D([], [], color=MUTED, marker="o", linestyle="none", label="Completed export"),
        Line2D([], [], color=MUTED, marker="x", linestyle="none", label="55 GB guard stop"),
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(.026, .847), ncols=2, frameon=False, fontsize=8.7)
    for axis_row, format_ in zip(axes, ("PDF", "SVG"), strict=True):
        rows = exports[exports["format"].eq(format_)].reset_index(drop=True)
        for i, (ax, field, title, domain) in enumerate(zip(
            axis_row, ("export_s", "rss_gib", "file_mib"),
            ("Loaded to file (s)", "Peak RAM (GiB)", "File size (MiB)"),
            ((.55, 1550), (0, 56), (1.5, 7400)), strict=True,
        )):
            y = np.arange(len(rows))
            style_axes(ax, direction="x", grid_color=GRID)
            ax.axhline(2.5, color=RULE, lw=.65, zorder=0)
            ax.set_ylim(len(rows) - .36, -.7)
            ax.tick_params(axis="y", length=0, labelsize=8.0)
            labels = [f"{row.package} · {row.body.replace('Raster', 'raster').replace('Full', 'full')}"
                      for row in rows.itertuples()]
            ax.set_yticks(y, labels if i == 0 else [""] * len(y))
            if field in ("export_s", "file_mib"):
                log_axis(ax, "x")
            else:
                ax.xaxis.set_major_locator(MaxNLocator(4))
            ax.set_xlim(*domain)
            for j, row in enumerate(rows.itertuples(index=False)):
                stopped = row.completed == 0
                value = getattr(row, field)
                if pd.notna(value):
                    color = SERIES[row.package][0]
                    ax.plot(value, j, linestyle="none", marker="x" if stopped else "o", color=color,
                            markersize=5.4, markeredgewidth=1.2 if stopped else .6)
                    if supplement is not None:
                        label_dot(ax, value, j, NUMBER_COLORS[row.package])
            ax.set_title(title, loc="left", fontsize=9.6, weight="bold", pad=5)
            ax.tick_params(axis="x", labelsize=8.1)
            ax.spines["left"].set_visible(False)
            if i == 0:
                ax.text(-1.35, 1.025, format_, transform=ax.transAxes, weight="bold", fontsize=10.2)
    plot_notes(fig, (
        "The time and file-size axes are logarithmic. File sizes cover completed exports.",
        EXPORT_SETUP, EXPORT_STOP,
    ), first=.102, gap=.031)
    return save_plot(fig, "pdf_svg_export", out)


def ordering_plot(ordering, *, out=OUT, supplement=None):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH / 25.4, 109 / 25.4))
    fig.subplots_adjust(left=.285, right=.967, bottom=.228, top=.715, wspace=.19)
    plot_header(fig, "Saved and automatic split ordering", "TileSig on five User Guide datasets · one run per dataset and mode",
                supplement=supplement)
    modes = ("Saved", "Automatic")
    colors = ("#785B94", EMPHASIS)
    handles = [Line2D([], [], color=color, marker=marker, linestyle="none", label=mode)
               for color, marker, mode in zip(colors, ("s", "o"), modes, strict=True)]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(.026, .838), frameon=False, ncols=2, fontsize=8.7)
    x_axes = (("loaded_to_png_s", "From loaded data to PNG (s)"), ("rss_gib", "Peak process-tree RSS (GiB)"))
    for i, (ax, (metric, title)) in enumerate(zip(axes, x_axes, strict=True)):
        style_axes(ax, direction="x", grid_color=GRID)
        ax.set_title(title, loc="left", weight="bold", fontsize=10, pad=9)
        ax.set_xlim(0, ordering[metric].max() * 1.09)
        offset = .19 if supplement is not None else .085
        for y, dataset in enumerate(DATASETS):
            pair = ordering[ordering.dataset.eq(dataset)].set_index("order").loc[list(modes)]
            values = pair[metric].to_numpy()
            positions = (y - offset, y + offset)
            ax.plot(values, positions, color=RULE, linewidth=.8, zorder=2)
            for color, marker, value, level in zip(colors, ("s", "o"), values, positions, strict=True):
                ax.plot(value, level, marker=marker, color=color, ms=4.8, linestyle="none")
                if supplement is not None:
                    label_dot(ax, value, level, color, decimals=3 if i == 0 else 2)
        ax.set_ylim(len(DATASETS) - .48, -.48)
        ax.set_yticks(np.arange(len(DATASETS)), list(LABELS.values()) if i == 0 else [""] * len(DATASETS))
        ax.tick_params(axis="y", length=0, labelsize=8.6)
        ax.xaxis.set_major_locator(MaxNLocator(5))
    plot_notes(fig, ORDERING_NOTES, first=.109, gap=.047)
    return save_plot(fig, "real_data_ordering", out)


def detail_tables(synthetic, exports, archive, ordering, *, out=OUT, numbered=False):
    def detail(number, stem, title, *args):
        if numbered:
            title = f"Table S{number} | {title}"
        return draw_table(stem, title, *args, out=out)

    synthetic_rows = []
    for size in SIZES:
        sub = synthetic[synthetic.side.eq(size)]
        synthetic_rows.append(group(f"{size:,} × {size:,}", "Full input", [
            (item.package, display(item.loaded_to_png_s, 3), display(item.rss_gib),
             display(item.png_mib, 3), str(item.dataset_seed), "1/1") for item in sub.itertuples()
        ]))
    png_table = detail(
        1, "table_synthetic", "Synthetic PNG benchmark", "User Guide series · 25 November 2026",
        ("Package", "Loaded to PNG (s)", "Peak RSS (GiB)", "PNG size (MiB)", "Seed", "Runs"),
        (42, 36, 34, 34, 24, 21), 1, synthetic_rows, (
            SYNTHETIC_NOTE,
            "All adapters used input order and a 2,048 × 2,048 px body. Clustering and block averaging were disabled.",
            "Peak RSS is the process-tree maximum sampled every 20 ms during the PNG rendering phase.",
        ),
    )

    export_rows = [group(fmt, "2,048 × 2,048 px heatmap body", [
        (r.package, r.body, display(r.export_s) if r.completed else "Stopped†",
         display(r.rss_gib), display(r.file_mib), f"{r.completed}/{r.planned}")
        for r in exports[exports["format"].eq(fmt)].itertuples(index=False)
    ]) for fmt in ("PDF", "SVG")]
    vector_table = detail(
        2, "table_pdf_svg", "PDF and SVG export measurements", "10,000 × 10,000 matrix · raster and full-vector output",
        ("Package", "Heatmap body", "Loaded to file (s)", "Peak RAM (GiB)", "File (MiB)", "Runs"),
        (38, 41, 34, 32, 25, 21), 2, export_rows,
        ("Export time starts with a loaded matrix and ends at file close.", EXPORT_STATS, EXPORT_SETUP,
         "† Stopped at the 55 GB full-vector guard. Peak RAM is observed process memory."),
    )

    archive_rows = []
    for count in REAL_SIZES:
        items = archive[archive["columns"].eq(count)]
        archive_rows.append(group(f"10,000 × {count:,}", "Individual cells" if count == 71752 else "Mean-bin columns", [
            (r.package, display(r.loaded_to_png_s), display(r.ward_and_reorder_s), display(r.rss_gib), display(r.vram_gib),
             f"{r.completed}/{r.planned}")
            for r in items.itertuples()
        ]))
    archive_table = detail(
        3, "table_real_packages", "Fetal lung RNA benchmark", "From loaded data to PNG · 30 November 2026",
        ("Package / backend", "Loaded to PNG (s)", "Ward + apply (s)", "Peak RSS (GiB)", "Peak VRAM (GiB)", "Runs"),
        (40, 36, 33, 30, 34, 18), 1, archive_rows, (
            "Each configuration used one run per size. Every CPU package verified the same Ward permutation.",
            "Peak RSS is per process from the resident input boundary through PNG close.",
            "Peak VRAM is reported for CUDA. Counts show successful / attempted runs.",
        ),
    )

    ordering_rows = []
    for dataset, (label, dimensions) in DATASETS.items():
        rows = ordering[ordering.dataset.eq(dataset)]
        ordering_rows.append(group(label, dimensions, [
            (r.order, "<0.001" if r.order_s < .001 else display(r.order_s, 3),
             display(r.block_mean_s, 3), display(r.png_s, 3), display(r.loaded_to_png_s, 3), display(r.rss_gib))
            for r in rows.itertuples(index=False)
        ]))
    order_table = detail(
        4, "table_real_ordering", "Real-data ordering measurements", "TileSig · saved versus automatic order",
        ("Order", "Order time (s)", "BlockMean (s)", "PNG draw (s)", "Loaded to PNG (s)", "Peak RSS (GiB)"),
        (35, 30, 29, 28, 36, 33), 1, ordering_rows,
        (*ORDERING_NOTES, "Fetal lung reference means and Lung samples use two aligned panels. All-cell fetal lung has independent cell axes."),
    )
    return png_table, vector_table, archive_table, order_table


def records(frame, fields):
    return json.loads(frame[fields].to_json(orient="values", double_precision=15))


def workbook_inputs(main, synthetic, exports, runs, archive, ordering):
    sheets = []

    def add(title, subtitle, headers, rows, widths, digits, groups=None):
        sheets.append(dict(title=title, subtitle=subtitle, headers=headers, rows=rows,
                           widths=widths, digits=digits, groups=groups))

    headers = ["Workload", "Measure", *PACKAGES]
    add("Main table", "Representative benchmarks from the TileSig User Guide", headers,
        [list(values) for item in main for values in [(item["title"], item["detail"], None, None, None), *item["rows"]]],
        [248, 260, 100, 153, 153], [None] * 5,
        np.cumsum([0] + [1 + len(item["rows"]) for item in main[:-1]]).tolist())
    add("Synthetic PNG", SYNTHETIC_NOTE,
        ["Matrix", "Package", "Seed", "Loaded to PNG (s)", "Peak RSS (GiB)", "PNG size (MiB)", "Completed", "Planned"],
        records(synthetic, ["shape_label", "package", "dataset_seed", "loaded_to_png_s",
                            "rss_gib", "png_mib", "completed", "planned"]),
        [133, 156, 66, 119, 112, 118, 91, 76], [None, None, 0, 3, 3, 3, 0, 0])
    add("PDF SVG", EXPORT_STATS,
        ["Format", "Package", "Heatmap body", "Export (s)", "Stop elapsed (s)", "Peak RAM (GiB)", "File size (MiB)",
         "Completed", "Planned", "Status", "DPI", "Destination"],
        records(exports, ["format", "package", "body", "export_s", "observed_stop_s", "rss_gib",
                          "file_mib", "completed", "planned", "status", "dpi", "storage"]),
        [65, 154, 184, 95, 126, 119, 119, 86, 74, 144, 62, 135],
        [None, None, None, 3, 3, 3, 3, 0, 0, None, 0, None])
    add("Real RNA summary", "Fetal lung RNA · one loaded-to-PNG run per size and setting",
        ["Input columns", "Package / backend", "Completed", "Planned", "Loaded to PNG (s)",
         "Ward and reorder (s)", "RSS (GiB)", "VRAM (GiB)"],
        records(archive, ["columns", "package", "completed", "planned", "loaded_to_png_s", "ward_and_reorder_s",
                          "rss_gib", "vram_gib"]),
        [112, 184, 88, 74, 120, 138, 102, 105], [0, None, 0, 0, 3, 3, 3, 3])
    add("Real RNA runs", "Fetal lung RNA · reported runs and validation outcomes",
        ["Input columns", "Package / backend", "Repeat", "Status", "Loaded to PNG (s)", "Ward and reorder (s)",
         "Peak RSS (GiB)", "PNG (MiB)", "Order verified", "Values verified"],
        records(runs, ["columns", "package", "replicate", "status", "loaded_to_png_s", "ward_and_reorder_s", "rss_gib",
                       "png_mib", "order_pass", "numeric_pass"]),
        [113, 184, 74, 182, 123, 138, 115, 100, 110, 121], [0, None, 0, None, 3, 3, 3, 3, None, None])
    add("Real ordering", ORDERING_NOTES[0],
        ["Dataset", "Input dimensions", "Order", "Ordering (s)", "BlockMean (s)", "PNG draw (s)",
         "Loaded to PNG (s)", "Peak RSS (GiB)"],
        records(ordering, ["label", "dimensions", "order", "order_s", "block_mean_s", "png_s", "loaded_to_png_s",
                           "rss_gib"]),
        [219, 192, 104, 107, 110, 108, 122, 117], [None, None, None, 6, 3, 3, 3, 3])
    add("Sources and notes", "Measurement definitions and original records",
        ["Topic", "Definition or source"], [
            ["Synthetic", SYNTHETIC_NOTE],
            ["Synthetic RAM", "Peak process-tree RSS sampled every 20 ms during the PNG rendering phase."],
            ["Export", EXPORT_STATS], ["Export settings", EXPORT_SETUP], ["Export stops", EXPORT_STOP],
            ["Real RNA", FETAL_NOTES[0]], ["Real RNA timing", FETAL_NOTES[1]],
            ["Ordering time", ORDERING_NOTES[0]], ["Ordering RAM", ORDERING_NOTES[1]],
            ["Missing values", "Blank numeric cells indicate stopped exports or measurements outside that variant's scope."],
            ["Runs", "Successful / planned observations. Fetal lung RNA reports one run per size and setting."],
            *[["Source file", name] for name in source_hashes()],
        ], [160, 960], [None, None])
    (OUT / "table_data.json").write_text(json.dumps(sheets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def publish_fetal_guide(png_plot, runs, summary):
    target = GUIDE / "fetal_rna_benchmark"
    target.mkdir(exist_ok=True)
    series = summary[summary.package.isin(PACKAGES)]
    summary_columns = ["columns", "package", "loaded_to_png_s", "ward_and_reorder_s", "rss_gib", "png_mib",
                       "completed", "planned"]
    series.to_csv(target / "summary.csv", columns=summary_columns, index=False)
    run_columns = ["columns", "replicate", "package", "status", "scope", "loaded_to_png_s", "ward_and_reorder_s",
                   "block_mean_s", "peak_rss_mib", "png_bytes", "renderer_version", "matrix_sha256",
                   "profiles_sha256", "order_sha256", "order_pass", "numeric_pass"]
    runs.loc[runs.package.isin(PACKAGES), run_columns].to_csv(target / "runs.csv", index=False)
    protocol = json.loads(FETAL_PROTOCOL.read_text(encoding="utf-8"))
    for field in ("cwd", "python"):
        protocol.pop(field, None)
    protocol["packages"] = list(PACKAGES)
    protocol["reported_replicate"] = 1
    protocol["attempted"] = int(series.planned.sum())
    protocol["completed"] = int(series.completed.sum())
    (target / "manifest.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    for path in (png_plot, png_plot.with_suffix(".png")):
        shutil.copyfile(path, target / f"fetal_rna_png{path.suffix}")


def main(*, final=False):
    from pypdf import PdfWriter

    out = FINAL if final else OUT
    hashes = source_hashes()
    if final and hashes != json.loads((OUT / "source_sha256.json").read_text(encoding="utf-8")):
        raise ValueError("The benchmark data differs from the approved Figure 3 selection")
    out.mkdir(exist_ok=True)
    synthetic, exports, ordering = load_synthetic(), load_exports(), load_ordering()
    archive_runs, archive = load_fetal()
    publication_style()
    plt.rcParams.update({
        "font.family": "Arial",
        "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": "#B6A4C0",
        "xtick.color": MUTED, "ytick.color": MUTED,
    })
    for name, file in ((REGULAR, "Arial.ttf"), (BOLD, "Arial_Bold.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(Path("/usr/share/fonts/truetype/msttcorefonts") / file)))

    table_data = main_summary(synthetic, exports, archive)
    summary = draw_table(
        "figure3" if final else "figure3_main_table",
        "Figure 3 | Heatmap benchmark", "Representative workloads from the TileSig User Guide",
        ("Output / setting", "Measurement", *PACKAGES), (44, 42, 25, 40, 40), 2, table_data, (
            "PNG time begins with the complete resident inputs and ends at PNG file close.",
            "Fetal lung RNA uses one run per package, including computing and applying Ward order.",
            EXPORT_SETUP,
            EXPORT_STATS,
            "† Full-vector export reached the 55 GB guard for process RAM plus the temporary output.",
        ), preview=True, out=out, main_table=True,
    )
    if final:
        for filename in ("figure3_tables.xlsx", "source_sha256.json"):
            shutil.copyfile(OUT / filename, out / filename)
    else:
        workbook_inputs(table_data, synthetic, exports, archive_runs, archive, ordering)
        (OUT / "source_sha256.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    synth = scaling(
        synthetic, "synthetic_scaling", "Synthetic PNG scaling", "Full matrices in input order · 2,048 × 2,048 px body",
        SIZES, "side", ("10", "100", "1k", "2.5k", "5k", "10k"),
        (("loaded_to_png_s", "Loaded to PNG (s)"), ("rss_gib", "Peak RSS (GiB)"), ("png_mib", "PNG size (MiB)")),
        "Matrix side length · measured sizes", (
            SYNTHETIC_NOTE, "Y-axes are logarithmic. Peak RSS is sampled during the PNG rendering phase.",
        ), out=out, supplement=1 if final else None,
    )
    export = export_plot(exports, out=out, supplement=2 if final else None)
    real = scaling(
        archive, "real_data_packages", "Fetal lung RNA benchmark" if final else "Fetal lung RNA across package implementations",
        "Matched CPU workloads · 10,000 genes · within-split Ward ordering",
        REAL_SIZES, "columns", ("2,400", "10,000", "50,000", "71,752"),
        (("loaded_to_png_s", "Loaded to PNG (s)"), ("ward_and_reorder_s", "Ward and reorder (s)"),
         ("rss_gib", "Peak RSS (GiB)")),
        "Input columns · measured sizes", (
            *FETAL_NOTES, "Y-axes are logarithmic. Each point is one completed run.",
        ), out=out, supplement=3 if final else None,
    )
    order = ordering_plot(ordering, out=out, supplement=4 if final else None)
    tables = detail_tables(synthetic, exports, archive, ordering, out=out, numbered=final)
    if final:
        publish_fetal_guide(OUT / real.name, archive_runs, archive)

    with PdfWriter() as book:
        if not final:
            book.append(summary, outline_item="Figure 3 · Main table")
        for i, (chart, table, name) in enumerate(zip(
            (synth, export, real, order), tables,
            ("Synthetic PNG scaling", "PDF and SVG exports", "Fetal lung RNA · packages", "Real-data ordering"), strict=True,
        ), start=1):
            chart_label = f"Figure S{i} | {name}" if final else name
            table_label = f"Table S{i} | {name}" if final else f"{name} · measurements"
            book.append(chart, outline_item=chart_label)
            book.append(table, outline_item=table_label)
        title = "Supplementary benchmark figures and tables" if final else "TileSig benchmark selection"
        book.add_metadata({"/Title": f"Figure 3 | {title}"})
        filename = "figure3_supplementary.pdf" if final else "figure3_selection.pdf"
        book.write(out / filename)
    print(f"Saved Figure 3 and four chart/table pairs in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="Publish the approved table and labelled supplement.")
    main(final=parser.parse_args().final)
