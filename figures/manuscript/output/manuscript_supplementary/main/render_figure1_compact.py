"""Render compact Figure 1 at its intended physical manuscript size."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import pandas as pd
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from scipy.optimize import isotonic_regression
import tilesig as ts

from measure_loaded_png import HERE, block_summary, ordered_inputs
from render_figure1a_tcga import DISPLAY_ANCHORS, ORDERS, ordered_tcga
from render_crossnn_panel_c import BETA_ANCHORS, SOURCE, WEIGHT_ANCHORS
from render_figure1 import (
    Box, COUNTS_FILE, DATA, GALLERY, GENE_FILE, INK, LABELS_PER_ROLE,
    PREVALENCE_MUTATION_COLORS, ROLE_STRIP_COLORS, annotations, load_crossnn,
    load_oncoprint, make_crossnn, make_oncoprint, native_tile, paint_tile, split_extents,
)


PAGE_W, PAGE_H = 205., 148.
A = Box(9., 21.5, 75., 43.5)
B = Box(110., A.y, 65.5, A.h)
LEFT = Box(15.7, 95., 103.5, 42.)
RIGHT = Box(125.9, LEFT.y, 75.6, LEFT.h)
OUTPUT = HERE / "Figure_1_Arial_compact.pdf"
RECEIPT = HERE / "loaded_png_measurements_figure1_compact.json"
REGULAR, BOLD = "FigureRegular", "FigureBold"
MUTED = "#49606D"
LEADER = "#8297A8"


def selected_genes(genes):
    expected = genes.sort_values(["role", "cohort_mutated_cases", "gene"], ascending=[True, False, True])
    for role, group in genes.groupby("role", sort=False):
        np.testing.assert_array_equal(group["gene"], expected.loc[expected["role"].eq(role), "gene"])
    selected = genes.groupby("role", sort=False).head(LABELS_PER_ROLE)
    assert selected.groupby("role").size().tolist() == [10, 10]
    return selected.reset_index(drop=True)


def rna_palette(provenance):
    palette = provenance["palette"]
    return ts.colorRamp2(DISPLAY_ANCHORS, palette["colors"], space=palette["space"])


def crossnn_palettes():
    colors = ts.heatmap_palettes()
    return ts.colorRamp2(BETA_ANCHORS, colors["garnet"]), ts.colorRamp2(WEIGHT_ANCHORS, colors["kingfisher"])


def prepare_panel(panel):
    if panel == "1A":
        specs, _ = ordered_tcga.build()
        (source,) = ordered_inputs(specs, ORDERS)
        metadata = pd.read_table(specs[0].matrix_path.with_name("genes.tsv"))
        driver_metadata = pd.read_table(DATA / GENE_FILE)
        provenance = json.loads((GALLERY / "provenance.json").read_text())

        def build():
            summary = block_summary(source)
            assert summary.means.shape == (632, 656)
            plot = ts.block_heatmap(
                summary, view="mean", col=rna_palette(provenance),
                width_mm=A.w, height_mm=A.h, dpi=500, row_gap_mm=.22, column_gap_mm=.18,
                show_heatmap_legend=False, show_cluster_labels=False,
                rasterized=True, use_gpu=False, cluster_border_width=0, font_family="Arial",
            )
            return (plot,), (summary, metadata.iloc[source[2]].reset_index(drop=True), selected_genes(driver_metadata))

    elif panel == "1B":
        genes, samples, events = load_oncoprint(True)

        def build():
            chosen = selected_genes(genes)
            cells = events.loc[chosen["gene"]]
            patients = cells.columns[cells.ne("").any(axis=0)]
            subset = cells.loc[:, patients]
            sample_subset = samples.set_index("patient_barcode").loc[patients]
            sample_subset.index.name = "patient_barcode"
            inputs = (chosen, sample_subset.reset_index(), subset)
            plot, _, _ = make_oncoprint(B, prevalence=True, inputs=inputs)
            return (plot,), inputs[:2]

    elif panel == "1C":
        source = load_crossnn(SOURCE)

        def build():
            beta, weight = crossnn_palettes()
            plots, classes, colors, metadata = make_crossnn(
                LEFT, RIGHT, inputs=source, beta_palette=beta, weight_palette=weight,
                preserve_raster_rows=True, marker_limit=100,
            )
            return tuple(plots), (classes, colors, metadata)

    else:
        raise ValueError(f"Unknown Figure 1 panel {panel!r}")
    return build


def line(canvas, x1, y1, x2, y2, color=LEADER, width=.32):
    canvas.setStrokeColor(HexColor(color))
    canvas.setLineWidth(width)
    canvas.line(x1 * mm, (PAGE_H - y1) * mm, x2 * mm, (PAGE_H - y2) * mm)


def heading(text, letter, title, x, y):
    text(letter, x, y, 10.4, bold=True)
    text(title, x + 5.3, y, 9.5, bold=True)


def metric(row, *, paired=False):
    seconds = row["loaded_to_png_s"]
    memory = row["peak_rss_mib"]
    return f"{'Both heatmaps to PNG' if paired else 'To PNG'} {seconds:.2f} s · Peak RSS {memory:.0f} MiB"


def draw_top_track(canvas, rect, plot, target, labels, colors, pitch, *, label_gap=2.33):
    bands = split_extents(plot, "column", target.w)
    centers = np.array([target.x + start + span / 2 for start, span in bands])
    offsets = np.arange(len(centers)) * pitch
    fitted = isotonic_regression(centers - offsets).x
    placed = np.clip(fitted, target.x + pitch / 2, target.x + target.w - pitch / 2 - offsets[-1]) + offsets
    np.testing.assert_array_less(pitch - 1e-8, np.diff(placed))
    for label, (start, width), center, dest in zip(labels, bands, centers, placed, strict=True):
        rect(target.x + start, target.y - 1.18, width, .72, colors[label])
        line(canvas, center, target.y - 1.22, dest, target.y - label_gap + .19, width=.25)
        canvas.saveState()
        canvas.translate((dest + .63) * mm, (PAGE_H - target.y + label_gap) * mm)
        canvas.rotate(90)
        canvas.setFont(REGULAR, 5.35)
        canvas.setFillColor(HexColor(INK))
        canvas.drawString(0, 0, label)
        canvas.restoreState()


def draw_scale(text, rect, palette, title, x, y, width, ticks):
    text(title, x, y, 5.95, bold=True)
    low, high = palette.breaks[[0, -1]]
    stride = width / 144
    for i, (red, green, blue) in enumerate(palette(np.linspace(low, high, 144), bytes=True)):
        rect(x + i * stride, y + .95, stride + .012, 1.3, f"#{red:02x}{green:02x}{blue:02x}")
    for value, label in ticks:
        tick = x + width * (value - low) / (high - low)
        rect(tick - .05, y + 2.25, .10, .45, MUTED)
        text(label, tick, y + 4.65, 5.6, align="center")


def draw_rna(canvas, text, rect, plot, data, palette, receipt):
    summary, ordered, drivers = data
    heading(text, "A", "TCGA RNA-seq", 2.6, 6.)
    text("10,000 variable genes · 10,205 profiles", 8., 9.5, 6.05, color=MUTED)
    text(metric(receipt), 8., 12.35, 5.85, color=MUTED)
    groups = summary.row_groups.to_numpy()
    classes = list(dict.fromkeys(groups))
    extents = dict(zip(classes, split_extents(plot, "row", A.h), strict=True))
    for label, (offset, h) in extents.items():
        rect(A.x - 1.08, A.y + offset, .78, h, palette["categorical_palettes"]["Gene Leiden"][label])
        text(label, A.x - 1.49, A.y + offset + h / 2 + .61, 5.55, align="right")

    selected = drivers.set_index("gene")["role"]
    symbols = pd.Series(ordered.index, index=ordered["gene"])
    row_end = [end for _, end in summary.row_bounds]
    anchors = []
    for gene, role in selected.items():
        if gene not in symbols:
            continue
        row = symbols.loc[gene]
        block = np.searchsorted(row_end, row, side="right")
        group = groups[block]
        group_blocks = np.flatnonzero(groups == group)
        offset, height = extents[group]
        y = A.y + offset + (block - group_blocks[0] + .5) * height / len(group_blocks)
        anchors.append((y, gene, role))
    assert {gene for _, gene, _ in anchors} == {"FLT3", "IDH1", "EGFR", "FAT1"}
    anchors.sort()
    points = np.array([y for y, _, _ in anchors])
    offsets = np.arange(len(points)) * 1.96
    fitted = isotonic_regression(points - offsets).x + offsets
    for (y, gene, role), dest in zip(anchors, fitted, strict=True):
        color = ROLE_STRIP_COLORS[role]
        edge = A.x + A.w
        line(canvas, edge - .18, y, edge + .55, y, color, .46)
        line(canvas, edge + .55, y, edge + 1.68, dest, color)
        text(gene, edge + 1.93, dest + .63, 5.7, color=color)
    draw_top_track(canvas, rect, plot, A, list(dict.fromkeys(summary.column_groups)),
                   palette["categorical_palettes"]["Tumour type"], 1.72)
    draw_scale(text, rect, rna_palette(palette), "Block mean expression z-score", A.x + 1.2, 69.5, 34.,
               ((-2, "−2"), (0, "0"), (2, "+2")))


def draw_oncoprint(canvas, text, rect, plot, data, colors, receipt):
    genes, samples = data
    heading(text, "B", "TCGA OncoPrint", 98., 6.)
    text(f"20 driver genes · {len(samples):,} cases with ≥1 panel mutation", 103.35, 9.5, 6.05, color=MUTED)
    text(metric(receipt), 103.35, 12.35, 5.85, color=MUTED)
    draw_top_track(canvas, rect, plot, B, samples["tumour_type"].drop_duplicates().tolist(), colors, 1.68)

    counts = pd.read_table(DATA / COUNTS_FILE, index_col=0).loc[genes["gene"]]
    np.testing.assert_array_equal(genes["cohort_mutated_cases"].to_numpy(), counts.sum(axis=1).to_numpy())
    cohort = int(genes["cohort_cases"].iloc[0])
    x_bar, w_bar, max_pct = 177.8, 20.7, 40.
    factor = w_bar * 100. / (max_pct * cohort)
    text("Prevalence (%)", x_bar, 16.3, 5.9, bold=True)
    text(f"All {cohort:,} cases", x_bar, 19.05, 5.35, color=MUTED)
    for pct in (0, 20, 40):
        tick = x_bar + w_bar * pct / max_pct
        line(canvas, tick, B.y + B.h + .1, tick, B.y + B.h + .64, width=.3)
        text(str(pct), tick, B.y + B.h + 2.45, 5.15, align="center")
    role_text = {"Oncogene": "Oncogenes", "Tumor suppressor": "Tumor suppressors"}
    for role, (offset, height) in zip(genes["role"].drop_duplicates(), split_extents(plot, "row", B.h), strict=True):
        rows = genes[genes["role"].eq(role)]
        top = B.y + offset
        step = height / len(rows)
        rect(B.x - 12.55, top, .83, height, ROLE_STRIP_COLORS[role])
        canvas.saveState()
        canvas.translate((B.x - 13.45) * mm, (PAGE_H - top - height / 2) * mm)
        canvas.rotate(90)
        canvas.setFillColor(HexColor(INK))
        canvas.setFont(BOLD, 5.55)
        canvas.drawCentredString(0, 0, role_text[role])
        canvas.restoreState()
        for pct in (0, 20, 40):
            tick = x_bar + w_bar * pct / max_pct
            line(canvas, tick, top, tick, top + height, "#DCE4E9", .27)
        for i, row in enumerate(rows.itertuples(index=False)):
            y = top + (i + .5) * step
            text(row.gene, B.x - 1.9, y + .63, 5.7, align="right")
            line(canvas, B.x - 1.59, y, B.x - .21, y)
            start = x_bar
            for tumour, affected in counts.loc[row.gene].items():
                if affected:
                    w = factor * affected
                    rect(start, y - .30 * step, w, .60 * step, colors[tumour])
                    start += w
            text(f"{row.prevalence_pct:.1f}", 203.3, y + .60, 5.4, align="right")

    legend_x = B.x
    for label, color in PREVALENCE_MUTATION_COLORS.items():
        rect(legend_x, 70.0, 1.4, 1.4, color)
        text(label, legend_x + 2.23, 71.24, 5.6)
        legend_x += 4.7 + pdfmetrics.stringWidth(label, REGULAR, 5.6) / mm
    assert legend_x < PAGE_W


def draw_crossnn(canvas, text, rect, plots, data, receipt):
    classes, colors, metadata = data
    heading(text, "C", f"CrossNN methylation and model weights · {len(classes)} TCGA-matched tumour types", 2.6, 78.9)
    text(f"{metadata['n_rows']:,} CpG rows · {metadata['markers_per_class']} positive markers per tumour type",
         8., 81.7, 6.0, color=MUTED)
    text(metric(receipt, paired=True), 202., 81.7, 5.85, align="right", color=MUTED)
    text(f"Marker CpG methylation · {metadata['methylation_source_shape'][1]:,} training samples",
         LEFT.x, 84.4, 6.3, bold=True)
    text("Mean CrossNN weight per CpG island", RIGHT.x, 84.4, 6.3, bold=True)

    splits = split_extents(plots[0], "row", LEFT.h)
    np.testing.assert_allclose(splits, split_extents(plots[1], "row", RIGHT.h))
    np.testing.assert_array_equal(plots[0].row_names, plots[1].row_names)
    for target, plot in zip((LEFT, RIGHT), plots, strict=True):
        assert plot._last_layout["n_rows"] == 2100 and plot._last_layout["cell_h"] >= 1. - 1e-9
        draw_top_track(canvas, rect, plot, target, classes, colors, 1.78, label_gap=1.55)
        for label, (offset, h) in zip(classes, splits, strict=True):
            rect(target.x - 1.3, target.y + offset, .92, h, colors[label])
    for label, (offset, h) in zip(classes, splits, strict=True):
        text(label, LEFT.x - 1.64, LEFT.y + offset + h / 2 + .63, 5.45, align="right")

    beta, weight = crossnn_palettes()
    draw_scale(text, rect, beta, "Block mean methylation β", LEFT.x + 1., 140.4, 39.,
               ((0., "0"), (.5, "0.5"), (1., "1")))
    draw_scale(text, rect, weight, "Signed mean model coefficient", RIGHT.x + 1., 140.4, 39.,
               ((-.08, "−0.08"), (0., "0"), (.05, "0.05"), (.10, "0.10")))


def main():
    cv2.setNumThreads(2)
    receipt = json.loads(RECEIPT.read_text())["panels"]
    palette = json.loads((GALLERY / "provenance.json").read_text())
    writer = PdfWriter()
    page = writer.add_blank_page(PAGE_W * mm, PAGE_H * mm)
    canvas, overlay, text, rect, *_ = annotations(PAGE_H, PAGE_W)
    with TemporaryDirectory(prefix="tilesig-figure1-compact-") as directory:
        work = Path(directory)
        for panel, targets in (("1A", (A,)), ("1B", (B,)), ("1C", (LEFT, RIGHT))):
            plots, data = prepare_panel(panel)()
            for i, (plot, target) in enumerate(zip(plots, targets, strict=True)):
                tile = native_tile(plot, work / f"{panel}_{i}.pdf")
                paint_tile(page, tile, target, PAGE_H)
            if panel == "1A":
                draw_rna(canvas, text, rect, plots[0], data, palette, receipt[panel])
            elif panel == "1B":
                draw_oncoprint(canvas, text, rect, plots[0], data,
                               palette["categorical_palettes"]["Tumour type"], receipt[panel])
            else:
                draw_crossnn(canvas, text, rect, plots, data, receipt[panel])
        canvas.save()
        page.merge_page(PdfReader(overlay).pages[0])
        writer.add_metadata({"/Title": "Figure 1 | TCGA expression, 20-gene OncoPrint and CrossNN"})
        writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
        writer.write(OUTPUT)
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "230", str(OUTPUT),
                    str(OUTPUT.with_suffix(""))], check=True)
    print(OUTPUT)


if __name__ == "__main__":
    main()
