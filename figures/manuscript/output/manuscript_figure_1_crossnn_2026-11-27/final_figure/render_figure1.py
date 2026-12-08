"""Compose the archived TCGA heatmap, a TileSig OncoPrint and aligned CrossNN heatmaps."""

import argparse
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
from time import perf_counter
from xml.etree import ElementTree

import numpy as np
import pandas as pd
from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.generic import RectangleObject
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from scipy.optimize import isotonic_regression
import tilesig as ts
from tilesig.slice_geometry import gap_offset, slice_gaps

from prepare_oncoprint_prevalence import COUNTS_FILE, GENE_FILE, MATRIX_FILE, SAMPLE_FILE
from prepare_tcga_oncoprint import DISPLAY_N as LEGACY_CASES_PER_TYPE


HERE = Path(__file__).resolve().parent
DATA = HERE / "inputs"
GALLERY = HERE.parents[2] / "docs/book_gallery_en/tcga"
INK = "#17354F"
MUTATION_COLORS = {
    "Missense": "#168579",
    "Protein-disrupting": "#414D78",
    "Splice site": "#A63E63",
    "In-frame indel": "#D78D23",
}
PREVALENCE_MUTATION_COLORS = {
    "Missense": "#21834F",
    "Protein-disrupting": "#C63844",
    "Splice site": "#EC8E16",
    "In-frame indel": "#492660",
}
ROLE_STRIP_COLORS = {"Oncogene": "#3478AD", "Tumor suppressor": "#C34349"}
LABELS_PER_ROLE = 10
METHYLATION = ts.colorRamp2([0, 0.6, 1], ["#397F99", "#FFFFFF", "#D76E08"])
WEIGHT = ts.colorRamp2([-0.12, 0, 0.12], ["#455D9A", "#FCFCFD", "#C75831"])
PAGE_W = 282


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float


def tcga_archive():
    """Keep the exact plotted data and annotation band from the User Guide."""
    with (GALLERY / "block_means_auto.pdf").open("rb") as handle:
        pdf = PdfReader(io.BytesIO(handle.read())).pages[0]
    svg = ElementTree.parse(GALLERY / "block_means_auto.svg").getroot()
    _, _, svg_width, svg_height = map(float, svg.get("viewBox").split())
    images, titles = [], []
    for item in svg.iter():
        tag = item.tag.rsplit("}", 1)[-1]
        if tag == "image":
            images.append(Box(*(float(item.get(field)) for field in ("x", "y", "width", "height"))))
        if tag == "text" and re.fullmatch(r"L\d+", item.text or ""):
            titles.append((item.text, float(item.get("y"))))
    if len(titles) != 13 or len(images) != 13 * 33 + 33:
        raise ValueError("The User Guide heatmap geometry changed")
    band_top = min(item.y for item in images)
    body = [item for item in images if item.y > band_top]
    x, y = min(item.x for item in body), min(item.y for item in body)
    right = max(item.x + item.w for item in body)
    bottom = max(item.y + item.h for item in body)
    source = Box(x, band_top, right - x, bottom - band_top)
    return (pdf, (svg_width, svg_height), source), y - band_top, bottom - y, titles


def aligned_oncoprint_box():
    archive, _, content_height, _ = tcga_archive()
    return Box(160, 31, 110, 118 * content_height / archive[2].w)


def native_tile(plot, path):
    plot.save(path)
    l = plot._last_layout
    box = Box(l["heatmap_x"], l["heatmap_y"], l["heatmap_w"], l["heatmap_h"])
    return PdfReader(path).pages[0], (l["full_w"], l["full_h"]), box


def split_extents(plot, axis, extent):
    layout = plot._last_layout
    row = axis == "row"
    step = layout["cell_h" if row else "cell_w"]
    body = layout["heatmap_h" if row else "heatmap_w"]
    total = layout["n_rows" if row else "n_cols"]
    breaks = plot.row_breaks if row else plot.col_breaks
    gaps = slice_gaps(plot, "row" if row else "column")
    multiplier = extent / body
    extents = []
    for i, (left, right) in enumerate(plot._get_bounds(total, breaks)):
        start = multiplier * (left * step + gap_offset(gaps, i))
        width = multiplier * (right - left) * step
        extents.append((start, width))
    np.testing.assert_allclose(extents[-1][0] + extents[-1][1], extent, atol=1e-8)
    return extents


def paint_tile(page, tile, target, page_h):
    source, (native_w, native_h), box = tile
    px = float(source.mediabox.width) / native_w
    py = float(source.mediabox.height) / native_h
    left, bottom = box.x * px, (native_h - box.y - box.h) * py
    source.cropbox = RectangleObject((left, bottom, left + box.w * px, bottom + box.h * py))
    transform = Transformation().translate(-left, -bottom).scale(
        target.w * mm / (box.w * px), target.h * mm / (box.h * py),
    ).translate(target.x * mm, (page_h - target.y - target.h) * mm)
    page.merge_transformed_page(source, transform, over=True)


def load_oncoprint(prevalence):
    genes = pd.read_table(DATA / (GENE_FILE if prevalence else "tcga_oncoprint_genes.tsv"))
    samples = pd.read_table(DATA / (SAMPLE_FILE if prevalence else "tcga_oncoprint_samples.tsv"))
    event_table = pd.read_table(
        DATA / (MATRIX_FILE if prevalence else "tcga_oncoprint_matrix.tsv"), index_col=0, keep_default_na=False,
    )
    return genes, samples, event_table


def make_oncoprint(target, *, prevalence=False, inputs=None):
    genes, samples, event_table = load_oncoprint(prevalence) if inputs is None else inputs
    np.testing.assert_array_equal(event_table.index, genes["gene"])
    np.testing.assert_array_equal(event_table.columns, samples["patient_barcode"])
    if not samples["patient_barcode"].is_unique:
        raise ValueError("Expected unique case identifiers")
    options = {}
    if prevalence:
        presence = event_table.ne("")
        if not presence.any(axis=0).all():
            raise ValueError("Every displayed case must have a mutation in at least one panel gene")
        np.testing.assert_array_equal(presence.sum(axis=1), genes["cohort_mutated_cases"])
        options.update(row_split=genes["role"].to_numpy(), row_gap=2.2)
    else:
        np.testing.assert_array_equal(samples["tumour_type"].drop_duplicates(), genes["tumour_type"])
        if samples["tumour_type"].value_counts().max() > LEGACY_CASES_PER_TYPE:
            raise ValueError("Too many cases in a tumour type for the original 33-gene figure")
    # Only the uniform background is rasterized. TileSig draws each alteration as a vector.
    plot = ts.oncoPrint(
        event_table, col=PREVALENCE_MUTATION_COLORS if prevalence else MUTATION_COLORS,
        column_split=samples["tumour_type"].to_numpy(),
        ordering=None, show_pct=False, show_row_names=False, row_title="", column_title="",
        top_annotation=None, right_annotation=None, cmap=["#EFF1F2", "#EFF1F2"],
        rasterized=prevalence, width=target.w, height=target.h, dpi=230, use_gpu=False,
        column_gap=.42, cluster_border_width=0, show_heatmap_legend=False, **options,
    )
    return plot, genes, samples


def load_crossnn(data_dir):
    manifest = pd.read_table(data_dir / "crossnn_island_markers.tsv")
    weight = pd.read_table(data_dir / "crossnn_island_weight_matrix.tsv", index_col=0)
    audit = json.loads((data_dir / "crossnn_island_markers.json").read_text())
    with np.load(data_dir / "crossnn_island_marker_beta.npz", allow_pickle=False) as archive:
        names = ("row_id", "marker_Dx", "probe_id", "beta", "sample_Dx", "sample_id")
        arrays = {name: archive[name] for name in names}
    return manifest, weight, audit, arrays


def make_crossnn(beta_target, weight_target, *, data_dir=DATA, beta_palette=METHYLATION,
                 weight_palette=WEIGHT, preserve_raster_rows=False, marker_limit=None, trial_dir=None, inputs=None):
    manifest, weight, audit, archive = load_crossnn(data_dir) if inputs is None else inputs
    rows = manifest["Dx"].to_numpy()
    classes = audit["classes"]
    source_markers_per_class = audit["markers_per_class"]
    markers_per_class = source_markers_per_class if marker_limit is None else marker_limit
    if not 1 <= markers_per_class <= source_markers_per_class:
        raise ValueError(f"The marker limit must be between 1 and {source_markers_per_class} per class")
    np.testing.assert_array_equal(rows, np.repeat(classes, source_markers_per_class))
    np.testing.assert_array_equal(
        manifest["positive_rank"], np.tile(np.arange(1, source_markers_per_class + 1), len(classes)),
    )
    np.testing.assert_array_equal(archive["row_id"], manifest["row_id"])
    np.testing.assert_array_equal(archive["row_id"], weight.index)
    np.testing.assert_array_equal(archive["marker_Dx"], rows)
    np.testing.assert_array_equal(archive["probe_id"], manifest["probe_id"])
    beta = archive["beta"]
    sample_types = archive["sample_Dx"]
    train_ids = archive["sample_id"]
    if markers_per_class < source_markers_per_class:
        show = manifest["positive_rank"].le(markers_per_class).to_numpy()
        manifest = manifest.loc[show]
        weight = weight.loc[manifest["row_id"]]
        beta = beta[show]
        rows = rows[show]
        np.testing.assert_array_equal(rows, np.repeat(classes, markers_per_class))
    np.testing.assert_array_equal(list(dict.fromkeys(sample_types)), classes)
    np.testing.assert_array_equal(weight.columns, classes)
    if set(np.unique(sample_types, return_counts=True)[1]) != {45}:
        raise ValueError("Expected 45 balanced samples in each shared class")
    if not np.isfinite(weight.to_numpy()).all():
        raise ValueError("The aligned island weight matrix has missing values")
    trial_metadata = {}
    if trial_dir is None:
        beta_summary = ts.prepare_block_summary(
            pd.DataFrame(beta, index=manifest["row_id"]),
            block_shape=(1, 15), row_groups=rows, column_groups=sample_types,
            max_blocks=len(rows) * (len(sample_types) // 15),
        )
        np.testing.assert_allclose(
            beta_summary.means, beta.reshape(len(rows), -1, 15).mean(axis=2, dtype=np.float64), atol=2e-15,
        )
    else:
        from prepare_crossnn_train_test import summarize_trial

        beta_summary, trial_metadata = summarize_trial(trial_dir, manifest, beta, train_ids, classes)
    weight_summary = ts.prepare_block_summary(
        weight, block_shape=(1, 1), row_groups=rows, column_groups=classes,
    )
    np.testing.assert_array_equal(weight_summary.means, weight)
    np.testing.assert_array_equal(beta_summary.row_groups, weight_summary.row_groups)
    np.testing.assert_array_equal(beta_summary.means.index, weight_summary.means.index)
    plots = []
    for summary, target, palette in (
        (beta_summary, beta_target, beta_palette), (weight_summary, weight_target, weight_palette),
    ):
        dpi = 230
        gap = .42
        native_height = target.h
        canvas_limits = {}
        if preserve_raster_rows:
            # Keep at least one embedded raster row per marker in the final PDF.
            data_height = target.h - gap * (len(classes) - 1)
            stretch = max(1., len(rows) * 25.4 / (dpi * data_height))
            native_height *= stretch
            gap *= stretch
            native_w, native_h = np.ceil(np.array([target.w, native_height]) * dpi / 25.4).astype(int) + 512
            canvas_limits = dict(max_canvas_pixels=int(native_w * native_h),
                                 max_canvas_dimension=int(max(native_w, native_h)))
        plots.append(ts.block_heatmap(
            summary, col=palette, column_title="", row_title="", show_heatmap_legend=False,
            width=target.w, height=native_height, dpi=dpi, row_gap=gap, column_gap=.43,
            rasterized=True, use_gpu=False, cluster_border_width=0, **canvas_limits,
        ))
    weight_values = weight.to_numpy()
    weight_low, weight_high = weight_palette.breaks[[0, -1]]
    diagnostic = beta.reshape(len(classes), markers_per_class, len(classes), 45).mean(axis=(1, 3))
    metadata = {
        "methylation_source_shape": list(beta.shape), "methylation_block_shape": [1, 15],
        "methylation_scale": beta_palette.breaks.tolist(),
        "weight_shape": list(weight.shape), "weight_scale": weight_palette.breaks.tolist(),
        "n_weights_outside_colour_scale": int(np.count_nonzero(
            (weight_values < weight_low) | (weight_values > weight_high)
        )),
        "n_rows": len(rows), "n_unique_marker_CpGs": manifest["probe_id"].nunique(),
        "n_unique_islands": manifest["CpG_island_hg19"].nunique(),
        "markers_per_class": markers_per_class,
        "source_markers_per_class": source_markers_per_class,
        "n_own_class_highest_beta_train": int(np.sum(diagnostic.argmax(axis=1) == np.arange(len(classes)))),
    }
    if trial_dir is None:
        metadata["n_own_class_highest_beta"] = metadata["n_own_class_highest_beta_train"]
    metadata.update(trial_metadata)
    return plots, classes, audit["class_colors"], metadata


def annotations(page_h, page_w=PAGE_W):
    fonts = Path("/usr/share/fonts/truetype/msttcorefonts")
    pdfmetrics.registerFont(TTFont("FigureRegular", str(fonts / "Arial.ttf")))
    pdfmetrics.registerFont(TTFont("FigureBold", str(fonts / "Arial_Bold.ttf")))
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=(page_w * mm, page_h * mm), initialFontName="FigureRegular", invariant=1)

    def text(value, x, y, size=8, *, bold=False, align="left", color=INK):
        canvas.setFont("FigureBold" if bold else "FigureRegular", size)
        canvas.setFillColor(HexColor(color))
        draw = {"left": canvas.drawString, "right": canvas.drawRightString, "center": canvas.drawCentredString}[align]
        draw(x * mm, (page_h - y) * mm, value)

    def rect(x, y, w, h, color):
        canvas.setFillColor(HexColor(color))
        canvas.rect(x * mm, (page_h - y - h) * mm, w * mm, h * mm, fill=1, stroke=0)

    def header(letter, title, subtitle, x, y):
        text(letter, x, y, 15, bold=True)
        text(title, x + 8, y, 12, bold=True)
        if subtitle:
            text(subtitle, x + 8, y + 5, 8.4, color="#465A6C")

    def top_track(plot, placement, labels, colors):
        bands = split_extents(plot, "column", placement.w)
        centers = np.array([placement.x + start + width / 2 for start, width in bands])
        label_centers = centers
        label_pitch = 2.7
        crowded = np.any(np.diff(centers) < label_pitch)
        label_y = placement.y - (4.8 if crowded else 3.45)
        if crowded:
            offsets = np.arange(len(centers)) * label_pitch
            # Minimum displacement of ordered labels subject to a fixed spacing.
            fitted = isotonic_regression(centers - offsets).x
            left = placement.x + label_pitch / 2
            right = placement.x + placement.w - label_pitch / 2
            label_centers = np.clip(fitted, left, right - offsets[-1]) + offsets
        for label, (start, width), center, label_x in zip(labels, bands, centers, label_centers, strict=True):
            start += placement.x
            rect(start, placement.y - 2.3, width, 1.45, colors[label])
            canvas.saveState()
            if crowded:
                canvas.setStrokeColor(HexColor("#9AABB9"))
                canvas.setLineWidth(.35)
                canvas.line(center * mm, (page_h - placement.y + 2.35) * mm,
                            label_x * mm, (page_h - label_y - .32) * mm)
            canvas.translate((label_x + .95) * mm, (page_h - label_y) * mm)
            canvas.rotate(90)
            canvas.setFillColor(HexColor(INK))
            canvas.setFont("FigureRegular", 7.6)
            canvas.drawString(0, 0, label)
            canvas.restoreState()

    def scale(palette, label, x, y, width, ticks):
        text(label, x, y, 8.3, bold=True)
        start, end = palette.breaks[[0, -1]]
        rgb = palette(np.linspace(start, end, 192), bytes=True)
        stride = width / len(rgb)
        for i, (r, g, b) in enumerate(rgb):
            rect(x + i * stride, y + 1.9, stride + .012, 2.0, f"#{r:02x}{g:02x}{b:02x}")
        for value, tick in ticks:
            tick_x = x + width * (value - start) / (end - start)
            rect(tick_x - .055, y + 3.9, .11, .75, "#44515D")
            text(tick, tick_x, y + 7.9, 7.6, align="center")

    return canvas, buffer, text, rect, header, top_track, scale


def draw_prevalence(plot, target, genes, counts, types, canvas, page_h, text, rect):
    np.testing.assert_array_equal(counts.index, genes["gene"])
    if not set(counts.columns).issubset(types) or genes["cohort_cases"].nunique() != 1:
        raise ValueError("The tumour colors and prevalence denominator must match the plotted data")
    cohort_n = int(genes["cohort_cases"].iloc[0])
    np.testing.assert_array_equal(counts.sum(axis=1), genes["cohort_mutated_cases"])
    np.testing.assert_allclose(100 * counts.sum(axis=1) / cohort_n, genes["prevalence_pct"], atol=1e-10)

    bar_x = target.x + target.w + 4
    bar_width = 27
    max_pct = 20 * np.ceil(genes["prevalence_pct"].max() / 20)
    width_per_case = bar_width * 100 / (cohort_n * max_pct)
    text("Prevalence (%)", bar_x, target.y - 10, 8.3, bold=True)
    text(f"All {cohort_n:,} matched cases", bar_x, target.y - 5.7, 7.6, color="#465A6C")
    ticks = (0, max_pct / 2, max_pct)
    for percent in ticks:
        x = bar_x + bar_width * percent / max_pct
        rect(x - .065, target.y + target.h + .35, .13, .9, "#8095A5")
        text(f"{percent:g}", x, target.y + target.h + 4.2, 7.5, align="center")

    roles = genes["role"].drop_duplicates()
    split_bounds = split_extents(plot, "row", target.h)
    role_labels = {"Oncogene": "Oncogenes", "Tumor suppressor": "Tumor suppressors"}
    for role, (top, height) in zip(roles, split_bounds, strict=True):
        group = genes.loc[genes["role"].eq(role)]
        pitch = height / len(group)
        prevalence_label_size = min(7.5, .95 * pitch * mm)
        band_y = target.y + top
        rect(target.x - 17.6, band_y, 1.6, height, ROLE_STRIP_COLORS[role])
        canvas.saveState()
        canvas.setFont("FigureBold", 8)
        canvas.setFillColor(HexColor(INK))
        canvas.translate((target.x - 19.0) * mm, (page_h - band_y - height / 2) * mm)
        canvas.rotate(90)
        canvas.drawCentredString(0, 0, role_labels[role])
        canvas.restoreState()
        for percent in ticks:
            x = bar_x + bar_width * percent / max_pct
            rect(x - .055, band_y, .11, height, "#DCE4E9")
        highlighted = group.head(LABELS_PER_ROLE)
        if len(highlighted) != LABELS_PER_ROLE or not group["cohort_mutated_cases"].is_monotonic_decreasing:
            raise ValueError(f"Expected the highest-prevalence genes first in the {role} slice")
        anchors = band_y + (np.arange(len(highlighted)) + .5) * pitch
        offsets = np.arange(len(highlighted)) * 3.0
        fitted = isotonic_regression(anchors - offsets).x
        label_centers = np.clip(fitted, band_y + 1.5, band_y + height - 1.5 - offsets[-1]) + offsets
        for gene, anchor, center in zip(highlighted["gene"], anchors, label_centers, strict=True):
            text(gene, target.x - 4.35, center + .85, 7.6, align="right")
            canvas.setStrokeColor(HexColor("#8195A7"))
            canvas.setLineWidth(.43)
            canvas.line((target.x - 3.88) * mm, (page_h - center) * mm,
                        (target.x - .34) * mm, (page_h - anchor) * mm)
        for i, row in enumerate(group.itertuples(index=False)):
            y = band_y + (i + .5) * pitch
            offset = bar_x
            for tumour, cases in counts.loc[row.gene].items():
                if cases:
                    width = cases * width_per_case
                    rect(offset, y - pitch * .33, width, pitch * .66, types[tumour])
                    offset += width
            text(f"{row.prevalence_pct:.1f}", bar_x + bar_width + 8.2, y + .66,
                 prevalence_label_size, align="right")


def draw_mutation_legend(target, colors, page_w, text, rect):
    x, y = target.x, target.y + target.h + 7
    for label, color in colors.items():
        rect(x, y - 2.2, 2.3, 2.3, color)
        text(label, x + 3.4, y, 7.8)
        x += 6.8 + pdfmetrics.stringWidth(label, "FigureRegular", 7.8) / mm
    if x > page_w - 4:
        raise ValueError("The OncoPrint legend extends beyond the figure")


def draw_tumour_legend(types, order, x, y, text, rect):
    text("TCGA tumour type", x, y, 8.3, bold=True)
    for i, label in enumerate(order):
        row, col = divmod(i, 9)
        xx, yy = x + 12.8 * col, y + 4.3 + row * 4.1
        rect(xx, yy - 2.0, 2.1, 2.1, types[label])
        text(label, xx + 2.65, yy, 7.5)


def main(*, prevalence=False, panel_c=None, output=None):
    start = perf_counter()
    stem = "figure1_oncoprint_prevalence" if prevalence else "figure1"
    if panel_c is not None:
        stem = f"figure1_{panel_c.stem.removeprefix('figure1C_')}"
    destination = output if output is not None else HERE / f"{stem}.pdf"
    page_w = 312 if prevalence else PAGE_W
    archive, bands_height, content_height, module_titles = tcga_archive()
    a = Box(15, 31, 118, 118 * content_height / archive[2].w)
    b = Box(160, a.y, 110, a.h) if prevalence else Box(159, a.y, 116, a.h)
    c_title = a.y + max(a.h, b.h) + 25
    c_page = None
    if panel_c is None:
        c_y = c_title + 26
        c_left = Box(20.5, c_y, 159.5 if prevalence else 144.5, 104)
        c_right_x = c_left.x + c_left.w + 9
        c_right = Box(c_right_x, c_y, page_w - 7 - c_right_x, 104)
        page_h = c_left.y + c_left.h + 19
        (left_plot, right_plot), classes, c_colors, qc = make_crossnn(c_left, c_right)
    else:
        reader = PdfReader(panel_c)
        if len(reader.pages) != 1:
            raise ValueError("The replacement C panel must be a single page")
        c_page = reader.pages[0]
        np.testing.assert_allclose(float(c_page.mediabox.width) / mm, page_w, atol=.01)
        page_h = c_title - 8 + float(c_page.mediabox.height) / mm
        qc = {"crossnn_panel_pdf": panel_c.name,
              "crossnn_panel_sha256": hashlib.sha256(panel_c.read_bytes()).hexdigest()}
    provenance = json.loads((GALLERY / "provenance.json").read_text())
    types = provenance["categorical_palettes"]["Tumour type"]
    rna = provenance["palette"]
    rna_palette = ts.colorRamp2(rna["anchors"], rna["colors"], space=rna["space"])
    b_plot, genes, samples = make_oncoprint(b, prevalence=prevalence)

    with tempfile.TemporaryDirectory(dir=HERE, prefix=".render-figure1-") as folder:
        temporary = Path(folder)
        b_tile = native_tile(b_plot, temporary / "oncoprint.pdf")
        np.testing.assert_array_equal(b_plot.row_names, genes["gene"])
        np.testing.assert_array_equal(b_plot.col_names, samples["patient_barcode"])
        writer = PdfWriter()
        page = writer.add_blank_page(page_w * mm, page_h * mm)
        extra = bands_height * a.h / content_height
        paint_tile(page, archive, Box(a.x, a.y - extra, a.w, a.h + extra), page_h)
        paint_tile(page, b_tile, b, page_h)
        if c_page is None:
            for plot, place, name in ((left_plot, c_left, "beta"), (right_plot, c_right, "weight")):
                paint_tile(page, native_tile(plot, temporary / f"{name}.pdf"), place, page_h)
            np.testing.assert_allclose(split_extents(left_plot, "row", c_left.h), split_extents(right_plot, "row", c_right.h))
        else:
            page.merge_page(c_page)

        canvas, overlay, text, rect, header, top_track, scale = annotations(page_h, page_w)
        header("A", "TCGA RNA-seq", "10,000 variable genes · 10,205 profiles", 6, 9)
        if prevalence:
            case_summary = f"{len(samples):,} cases with ≥1 panel mutation"
        else:
            case_summary = f"{len(samples):,} cases · up to {LEGACY_CASES_PER_TYPE} per type"
        header("B", "TCGA OncoPrint", f"{len(genes)} driver genes · {case_summary}", 140, 9)
        if c_page is None:
            header("C", f"CrossNN methylation and model weights · {len(classes)} shared tumour types", None, 6, c_title)
            text("Marker CpG methylation · 945 training samples", c_left.x, c_title + 8, 9.5, bold=True)
            text("Mean CrossNN weight per CpG island", c_right.x, c_title + 8, 9.5, bold=True)

        for label, y in module_titles:
            center = a.y + (y - archive[2].y - bands_height) * a.h / content_height
            text(label, a.x - 2.0, center + .85, align="right")
        b_types = samples["tumour_type"].drop_duplicates().tolist()
        top_track(b_plot, b, b_types, types)
        if prevalence:
            counts = pd.read_table(DATA / COUNTS_FILE, index_col=0)
            draw_prevalence(b_plot, b, genes, counts, types, canvas, page_h, text, rect)
            draw_tumour_legend(types, counts.columns, a.x + 1, a.y + a.h + 17, text, rect)
        else:
            line_height = b.h / len(genes)
            for i, row in enumerate(genes.itertuples(index=False)):
                y = b.y + i * line_height
                rect(b.x - 2.3, y + .30, 1.4, line_height - .60, types[row.tumour_type])
                text(row.gene, b.x - 3.4, y + line_height / 2 + .9, 7.6, align="right")
        colors = PREVALENCE_MUTATION_COLORS if prevalence else MUTATION_COLORS
        draw_mutation_legend(b, colors, page_w, text, rect)
        scale(rna_palette, "Block mean expression z-score", a.x + 1, a.y + a.h + 5, 54,
              [(-2.5, "−2.5"), (0, "0"), (2.5, "+2.5")])

        if c_page is None:
            for plot, place in ((left_plot, c_left), (right_plot, c_right)):
                top_track(plot, place, classes, c_colors)
            for label, (top, height) in zip(classes, split_extents(left_plot, "row", c_left.h), strict=True):
                text(label, c_left.x - 3.5, c_left.y + top + height / 2 + .85, 7.8, align="right")
                for place in (c_left, c_right):
                    rect(place.x - 2.1, place.y + top, 1.35, height, c_colors[label])
            scale(METHYLATION, "Block mean methylation β", c_left.x + 1, c_left.y + c_left.h + 5, 72,
                  [(0, "0"), (.6, "0.6"), (1, "1")])
            scale(WEIGHT, "Signed mean model coefficient", c_right.x + 1, c_right.y + c_right.h + 5, 59,
                  [(-.12, "−0.12"), (0, "0"), (.12, "≥+0.12")])
        canvas.showPage()
        canvas.save()
        page.merge_page(PdfReader(overlay).pages[0])
        writer.add_metadata({"/Title": "Figure 1 | TCGA expression, OncoPrint and CrossNN island markers"})
        staged_pdf = temporary / destination.name
        writer.write(staged_pdf)
        subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "300",
                        str(staged_pdf), str(staged_pdf.with_suffix(""))], check=True)
        staged_pdf.replace(destination)
        staged_pdf.with_suffix(".png").replace(destination.with_suffix(".png"))

    qc.update(
        guide_pdf_sha256=hashlib.sha256((GALLERY / "block_means_auto.pdf").read_bytes()).hexdigest(),
        page_mm=[page_w, page_h], oncoprint_shape=[len(genes), len(samples)],
        oncoprint_alteration_types=dict(b_plot.alteration_counts),
        render_seconds=perf_counter() - start,
    )
    if prevalence:
        qc.update(
            oncoprint_cohort_cases=int(genes["cohort_cases"].iloc[0]),
            oncoprint_display_case_filter="All cases with at least one mutation in the plotted genes and coding classes.",
            oncoprint_role_counts=genes["role"].value_counts(sort=False).to_dict(),
            oncoprint_mutation_colors=colors,
        )
    (DATA / f"{destination.stem}_render.json").write_text(json.dumps(qc, indent=2) + "\n")
    print(json.dumps(qc, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prevalence", action="store_true", help="Use the shared 48-gene panel and cohort prevalence.")
    parser.add_argument("--panel-c", type=Path, help="Use a pre-rendered CrossNN panel PDF.")
    parser.add_argument("--output", type=Path, help="Destination PDF for the combined figure.")
    args = parser.parse_args()
    main(prevalence=args.prevalence, panel_c=args.panel_c, output=args.output)
