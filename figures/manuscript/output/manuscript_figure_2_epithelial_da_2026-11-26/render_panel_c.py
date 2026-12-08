"""Render the 15 aligned TileSig block-mean signal panels on one page."""

import argparse
import math
import subprocess
from time import perf_counter

import cv2
from matplotlib import font_manager
from matplotlib.figure import Figure
import numpy as np
import pandas as pd
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
import tilesig as ts

from peak_data import DATA, HERE, EARLY, sha256, write_json
from signal_profiles import TOP, HALF_WINDOW, BIN_WIDTH


PDF = HERE / "figure2C_epithelial_ATAC.pdf"
ABSOLUTE_PDF = HERE / "figure2C_epithelial_ATAC_absolute.pdf"
DPI = 450
BLOCK = (16, 1)
PANEL_LEFT, PANEL_WIDTH, PANEL_GAP = 20.0, 14.8, 1.1
PANEL_RIGHT = PANEL_LEFT + 15 * PANEL_WIDTH + 14 * PANEL_GAP
WIDTH, HEIGHT = PANEL_RIGHT + 6.0, 142.0
PROFILE_TOP, PROFILE_BOTTOM = 31.0, 47.7
BODY_TOP, BODY_HEIGHT = 50.5, 72.0
BODY_BOTTOM = BODY_TOP + BODY_HEIGHT
INK, MUTED, GUIDE = "#17354F", "#49606D", "#D6DDE2"
PALETTE = ("#397F99", "#FFFFFF", "#FF7F00", "#994C00")
ABSOLUTE_LOW_COLOR = "#B0CCD6"
GROUP_COLORS = [
    "#7152A2", "#4169A2", "#50798C", "#2A805E", "#8A9A3C", "#9C5F37", "#956678",
    "#4F544F", "#DB972D", "#A26B31", "#B65050", "#C56738", "#99619E", "#3C8D9B", "#CB7321",
]
TITLE_LINES = {
    "Deuterosomal": ["Deuterosomal"],
    "Ciliated": ["Ciliated"],
    "MUC_16+ Ciliated": ["MUC_16+", "Ciliated"],
    "Club": ["Club"],
    "Secretory 1/2": ["Secretory", "1/2"],
    "GHRL+ NE": ["GHRL+ NE"],
    "Pulmonary NE": ["Pulmonary", "NE"],
    EARLY: ["Early tip/", "stalk/airway", "progenitor*"],
    "Mid tip": ["Mid tip"],
    "Mid stalk": ["Mid stalk"],
    "Basal": ["Basal"],
    "Mid airway progenitor": ["Mid airway", "progenitor"],
    "Late airway progenitor": ["Late airway", "progenitor"],
    "AT1/AT2": ["AT1/AT2"],
    "Late tip": ["Late tip"],
}


def y(top):
    return (HEIGHT - top) * mm


def label(canvas, value, x, top, size=8, *, align="left", bold=False, color=INK):
    canvas.setFillColor(HexColor(color))
    canvas.setFont("Title" if bold else "Text", size)
    draw = {"left": canvas.drawString, "center": canvas.drawCentredString, "right": canvas.drawRightString}[align]
    draw(x * mm, y(top), value)


def line(canvas, x1, t1, x2, t2, *, color=GUIDE, width=.35):
    canvas.setStrokeColor(HexColor(color))
    canvas.setLineWidth(width)
    canvas.line(x1 * mm, y(t1), x2 * mm, y(t2))


def rect(canvas, x, top, width, height, color):
    canvas.setFillColor(HexColor(color))
    canvas.rect(x * mm, y(top + height), width * mm, height * mm, fill=1, stroke=0)


def draw_image(canvas, pixels, x, top, width, height):
    canvas.drawImage(ImageReader(Image.fromarray(pixels)), x * mm, y(top + height),
                     width=width * mm, height=height * mm)


def round_limit(value):
    assert value > 0 and np.isfinite(value)
    order = 10.0 ** math.floor(math.log10(value))
    return next(round(order * f, 8) for f in (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)
                if order * f >= value)


def load_profile_inputs():
    rows = pd.read_csv(DATA / "profile_rows.tsv", sep="\t")
    receipts = pd.read_csv(DATA / "signal_receipts.tsv", sep="\t")
    assert len(rows) == TOP and rows.peak_id.is_unique and len(receipts) == 15
    np.testing.assert_array_equal(rows.display_row, np.arange(1, TOP + 1))
    types = receipts.cell_type.tolist()
    assert len(set(types)) == len(types) and set(types) == set(TITLE_LINES)
    values = {}
    for track in receipts.itertuples(index=False):
        with np.load(DATA / "tracks" / track.matrix) as source:
            data = source["values"].astype(np.float64)
            coverage = source["covered_bp"]
            assert data.shape == coverage.shape == (TOP, 2 * HALF_WINDOW // BIN_WIDTH)
            assert np.isfinite(data).all() and (coverage == BIN_WIDTH).all(), track.cell_type
            assert (data >= 0).all(), track.cell_type
            values[track.cell_type] = data
    return rows, types, values


def load_profiles(*, absolute=False, inputs=None):
    rows, types, values = load_profile_inputs() if inputs is None else inputs
    rows_by_type = rows.strongest_subtype
    if not absolute:
        reference = np.mean(list(values.values()), axis=0)
        values = {name: arr - reference for name, arr in values.items()}
        np.testing.assert_allclose(np.mean(list(values.values()), axis=0), 0, atol=2e-15)
    offsets = (np.arange(-HALF_WINDOW, HALF_WINDOW, BIN_WIDTH) + BIN_WIDTH / 2) / 1000
    data = ts.prepare_signal_heatmap(
        {name: pd.DataFrame(arr, index=rows.peak_id) for name, arr in values.items()},
        positions=offsets, row_groups=rows_by_type.to_list(), row_order=rows.peak_id.to_list(),
    )
    assert data.row_order == rows.peak_id.to_list()
    block_summaries = {
        name: ts.prepare_block_summary(arr, block_shape=BLOCK, row_groups=rows_by_type.to_numpy())
        for name, arr in values.items()
    }
    reference_bounds = block_summaries[types[0]].row_bounds
    for name in types:
        summary = block_summaries[name]
        assert summary.row_bounds == reference_bounds
        assert summary.measured.to_numpy().sum() == values[name].size
        expected = np.array([values[name][i:j].mean(axis=0) for i, j in summary.row_bounds])
        np.testing.assert_allclose(summary.means, expected, rtol=1e-12, atol=1e-14)
        for group in data.group_order:
            expected_profile = values[name][rows_by_type.eq(group)].mean(axis=0)
            np.testing.assert_allclose(data.profiles[name][group], expected_profile, rtol=1e-12, atol=1e-14)
    return types, data, block_summaries, offsets


def make_block_plot(summary, palette):
    return ts.block_heatmap(
        summary, view="mean", col=palette, width_mm=PANEL_WIDTH, height_mm=BODY_HEIGHT,
        dpi=DPI, rasterized=True, row_gap_mm=.30, show_heatmap_legend=False,
        show_cluster_labels=False, show_row_dend=False, show_column_dend=False,
        cluster_border_width=0, heatmap_element_border=False,
    )


def native_block_image(summary, palette):
    panel = make_block_plot(summary, palette)
    native = panel.to_matplotlib(ax=Figure().subplots())
    x, top, w, h = map(round, native.body_bounds)
    pixels = np.asarray(native.image.get_array())[top:top + h, x:x + w]
    assert pixels.shape[:2] == (h, w)
    np.testing.assert_array_equal(ts.row_order(panel), np.arange(len(summary.row_bounds)))
    blocks = summary.row_groups.to_numpy()
    splits = np.flatnonzero(blocks[1:] != blocks[:-1]) + 1
    np.testing.assert_array_equal(panel.row_breaks, splits)
    bounds = np.r_[0, splits, len(blocks)]
    cell_h = panel._last_layout["cell_h"]
    span_start = bounds[:-1] * cell_h + np.arange(len(splits) + 1) * panel.row_gap_pixels
    span_height = np.diff(bounds) * cell_h
    segments = list(zip(blocks[bounds[:-1]], span_start / h, span_height / h, strict=True))
    return pixels, segments


def draw_profiles(canvas, x, offsets, profiles, limits, colors, own_group):
    width = PANEL_WIDTH
    half_kb = HALF_WINDOW / 1000
    position = x + width * (offsets + half_kb) / (2 * half_kb)
    low, high = limits
    scale = (PROFILE_BOTTOM - PROFILE_TOP) / (high - low)
    zero = PROFILE_BOTTOM + low * scale
    line(canvas, x, zero, x + width, zero)
    line(canvas, x + width / 2, PROFILE_TOP, x + width / 2, PROFILE_BOTTOM)
    for group in sorted(profiles.columns, key=lambda label: label == own_group):
        top = zero - profiles[group].to_numpy() * scale
        path = canvas.beginPath()
        path.moveTo(position[0] * mm, y(top[0]))
        for xp, yp in zip(position[1:], top[1:], strict=True):
            path.lineTo(xp * mm, y(yp))
        canvas.setStrokeColor(HexColor(colors[group]))
        canvas.setStrokeAlpha(1. if group == own_group else .53)
        canvas.setLineWidth(.95 if group == own_group else .47)
        canvas.drawPath(path)
    canvas.setStrokeAlpha(1.)
    if x == PANEL_LEFT:
        line(canvas, x, PROFILE_TOP, x, PROFILE_BOTTOM, color=MUTED)
        for value in (high, (high + low) / 2, low):
            top = zero - value * scale
            line(canvas, x - .85, top, x, top, color=MUTED)
            label(canvas, f"{value:g}", x - 1.4, top + .75, 6.1, align="right", color=MUTED)


def main(*, absolute=False, pdf_path=None, draw_legend=None):
    started = perf_counter()
    cv2.setNumThreads(2)
    types, prepared, summaries, offsets = load_profiles(absolute=absolute)
    prepared_at = perf_counter()
    color_by_type = dict(zip(types, GROUP_COLORS, strict=True))
    magnitudes = np.abs(np.concatenate([s.means.to_numpy().ravel() for s in summaries.values()]))
    abs_p99 = float(np.quantile(magnitudes, .99))
    level = round_limit(abs_p99)
    curve_limit = round_limit(max(float(frame.abs().to_numpy().max()) for frame in prepared.profiles.values()))
    positive_breaks = [0., level * .35, level]
    heatmap_limits = (0., level) if absolute else (-level, level)
    profile_limits = (0., curve_limit) if absolute else (-curve_limit, curve_limit)
    if absolute:
        white_fraction = .125
        white_value = level * white_fraction
        palette_breaks = [0., white_value, *positive_breaks[1:]]
        palette_colors = (ABSOLUTE_LOW_COLOR, *PALETTE[1:])
        legend_name = "ATAC signal"
        legend_note = "Original ArchR ReadsInTSS-normalized bigWig signal"
        legend_ticks = [(0., "0"), (white_fraction, f"{white_value:g}"),
                        (.5, f"{level / 2:g}"), (1., f"{level:g}")]
        pdf = ABSOLUTE_PDF
        receipt = DATA / "panel_c_absolute_render.json"
    else:
        palette_breaks = [-level, *positive_breaks]
        palette_colors = PALETTE
        legend_name = "Δ ATAC signal"
        legend_note = "Relative to the mean of the 15 subtype tracks"
        legend_ticks = [(0., f"−{level:g}"), (.5, "0"), (1., f"+{level:g}")]
        pdf = PDF
        receipt = DATA / "panel_c_render.json"
    palette = ts.colorRamp2(palette_breaks, palette_colors, space="RGB")
    for name, weight in [("Text", "normal"), ("Title", "bold")]:
        font = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight=weight))
        pdfmetrics.registerFont(TTFont(name, font))

    pdf = pdf if pdf_path is None else pdf_path
    canvas = Canvas(str(pdf), pagesize=(WIDTH * mm, HEIGHT * mm))
    canvas.setTitle("Figure 2C | Epithelial chromatin accessibility")
    label(canvas, "C", 5.5, 9.2, 14, bold=True)
    label(canvas, "Epithelial chromatin accessibility", PANEL_LEFT, 9.2, 13, bold=True)
    label(canvas, "Fetal lung scATAC-seq  ·  15 epithelial subtypes  ·  10,000 ranked peaks",
          PANEL_LEFT, 14.1, 8, color=MUTED)
    for i, name in enumerate(types):
        x = PANEL_LEFT + i * (PANEL_WIDTH + PANEL_GAP)
        title = TITLE_LINES[name]
        for j, value in enumerate(title):
            size = 6.3 * min(1., PANEL_WIDTH * mm / pdfmetrics.stringWidth(value, "Title", 6.3))
            label(canvas, value, x + PANEL_WIDTH / 2, 23.8 + (j - (len(title)-1)/2) * 2.7,
                  size, align="center", bold=True)
        rect(canvas, x, 28.4, PANEL_WIDTH, .65, color_by_type[name])
        draw_profiles(canvas, x, offsets, prepared.profiles[name], profile_limits, color_by_type, name)
        raster, segments = native_block_image(summaries[name], palette)
        draw_image(canvas, raster, x, BODY_TOP, PANEL_WIDTH, BODY_HEIGHT)
        if i == 0:
            for group, start, span in segments:
                rect(canvas, x - 2.2, BODY_TOP + start * BODY_HEIGHT, 1.6, span * BODY_HEIGHT,
                     color_by_type[group])
            canvas.saveState()
            canvas.translate((x - 6.1) * mm, y(BODY_TOP + BODY_HEIGHT / 2))
            canvas.rotate(90)
            canvas.setFont("Text", 7.4)
            canvas.setFillColor(HexColor(MUTED))
            canvas.drawCentredString(0, 0, "Peaks grouped by strongest fitted subtype")
            canvas.restoreState()
        for fraction, tick in [(0., "−2.5"), (.5, "0"), (1., "+2.5")]:
            tick_x = x + fraction * PANEL_WIDTH
            line(canvas, tick_x, BODY_BOTTOM + .25, tick_x, BODY_BOTTOM + 1.3, color=MUTED, width=.34)
            if i == 0:
                label(canvas, tick, tick_x, BODY_BOTTOM + 4.1, 6.2, align="center", color=MUTED)

    center = (PANEL_RIGHT + PANEL_LEFT) / 2
    label(canvas, "Distance from peak midpoint (kb)", center, BODY_BOTTOM + 4.2, 8, align="center", color=MUTED)
    if draw_legend is None:
        legend_left, legend_width, legend_top = center - 21., 42., 131.3
        ramp = palette(np.linspace(*heatmap_limits, 256), bytes=True)
        draw_image(canvas, np.repeat(ramp[np.newaxis], 4, axis=0), legend_left, legend_top, legend_width, 2.)
        label(canvas, legend_name, legend_left - 3.0, legend_top + 1.9, 7.5, align="right", bold=True)
        for fraction, value in legend_ticks:
            label(canvas, value, legend_left + fraction * legend_width, legend_top + 5., 6.2,
                  align="center", color=MUTED)
        label(canvas, legend_note, legend_left + legend_width + 4.0,
              legend_top + 1.9, 7.1, color=MUTED)
    else:
        legend_left = center - 45.
        legend = ts.Legend(col_fun=palette, title=legend_name, title_position="leftcenter",
                           direction="horizontal", legend_width=42.)
        legend_width = draw_legend(canvas, legend, legend_left, 130.5, HEIGHT)
        label(canvas, legend_note, legend_left + legend_width + 4., 133.4, 7.1, color=MUTED)
    label(canvas, "* Sparse donor support in the peak-ranking model", PANEL_LEFT, 138.7, 6.4, color=MUTED)
    canvas.showPage()
    canvas.save()
    if pdf_path is not None:
        return
    pdf_at = perf_counter()
    subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile", str(pdf), str(pdf.with_suffix(""))], check=True)
    png_at = perf_counter()
    write_json(receipt, {
        "signal_panels": len(types), "unique_peak_rows": TOP, "bins": len(offsets),
        "profile_rows_sha256": sha256(DATA / "profile_rows.tsv"),
        "block_shape": list(BLOCK), "block_rows": len(next(iter(summaries.values())).row_bounds),
        "ordered_groups": prepared.group_order, "subtype_annotation_colors": color_by_type,
        "heatmap_limits": list(heatmap_limits), "profile_limits": list(profile_limits),
        "heatmap_palette_breaks": palette_breaks, "heatmap_palette_colors": palette_colors,
        "heatmap_abs_block_p99": abs_p99, "fraction_block_values_outside_scale": float((magnitudes > level).mean()),
        "reference": None if absolute else "At every peak and bin, subtract the equal-weight mean of all 15 subtype tracks.",
        "source": "Original ArchR ReadsInTSS-normalized bigWig bin averages",
        "profile_curves": "Mean of each peak group. The group matching the track is highlighted.",
        "PDF_width_mm": WIDTH, "PDF_height_mm": HEIGHT,
        "timing_seconds": {
            "load_and_prepare": prepared_at - started,
            "draw_and_write_pdf": pdf_at - prepared_at,
            "png_export": png_at - pdf_at,
            "total_through_png": png_at - started,
        },
    })
    print(f"Rendered {len(types)} subtypes and {TOP:,} shared peak rows: {pdf}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--absolute", action="store_true", help="Use the original normalized bigWig values.")
    main(absolute=parser.parse_args().absolute)
