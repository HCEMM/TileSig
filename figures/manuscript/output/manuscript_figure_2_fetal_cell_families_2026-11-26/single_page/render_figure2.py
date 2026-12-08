"""One-page layout of the saved merge-first RNA, GeneScore and ATAC panels."""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess
import sys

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
from tilesig.decorations import components


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from render_families import DATA, FAMILY_COLORS, INK, build, family_palette, gene_colors, profile_data


DPI = 450
HEIGHT = 157.5
BODY_TOP = 55.5
BODY_HEIGHT = 82.5
BODY_BOTTOM = BODY_TOP + BODY_HEIGHT
PROFILE_TOP, PROFILE_BOTTOM = 35.2, 53.6
ASSAYS = ((12.0, 43.0), (60.0, 49.0))
ATAC_LEFT, ATAC_WIDTH, ATAC_GAP = 121.0, 9.6, 1.05
ATAC_RIGHT = ATAC_LEFT + 12 * ATAC_WIDTH + 11 * ATAC_GAP
WIDTH = ATAC_RIGHT + 7.8
PAIR_DOMAINS = ((-1.5, 0., 1.5), (-1., 0., .5))
AXIS_INK = "#4A5A67"
RULE = "#CBD3D9"
RIBBON_WIDTH, RIBBON_GAP = 1.4, .45
FIGURE = HERE / "figure2_single_page.pdf"
CONTRAST_FIGURE = HERE / "figure2_family_contrast.pdf"
BELOW_MEAN_COLOR = "#397F99"


@dataclass(frozen=True)
class UpperLayout:
    assays: tuple[tuple[float, float], tuple[float, float]]
    atac_left: float
    atac_gap: float

    @property
    def atac_width(self):
        return (ATAC_RIGHT - self.atac_left - 11 * self.atac_gap) / 12

    def family_x(self, index):
        return self.atac_left + index * (self.atac_width + self.atac_gap)


STANDARD_LAYOUT = UpperLayout(ASSAYS, ATAC_LEFT, ATAC_GAP)
WIDER_A_LAYOUT = UpperLayout(((12., 56.), (73., 62.)), 147., .85)


def prepare_blocks(*, contrast=False):
    specs, _ = build()
    pair = []
    with np.load(profile_data.GALLERY_PERMUTATIONS, allow_pickle=False) as order:
        for panel in specs:
            raw = np.load(panel.matrix_path, mmap_mode="r", allow_pickle=False)
            row = order[f"{panel.name}_row"]
            col = order[f"{panel.name}_column"]
            with ts.as_matrix_source(raw) as source:
                pair.append(ts.prepare_block_summary(
                    source.subset(row, col), block_shape=panel.block_shape,
                    row_groups=panel.row_groups[row], column_groups=panel.column_groups[col],
                ))
    assert pair[0].row_bounds == pair[1].row_bounds
    pair_receipt = json.loads((DATA / "pair_receipt.json").read_text())
    for panel, block in zip(specs, pair, strict=True):
        assert list(block.means.shape) == pair_receipt["block_shapes"][panel.name]
    atac, families, profiles, modules = prepare_atac(load_atac_inputs(mmap_mode="r"), contrast=contrast)
    for summary in atac:
        assert summary.row_bounds == pair[0].row_bounds
        assert summary.row_groups.equals(pair[0].row_groups)
    return pair, atac, families, profiles, modules


def load_atac_inputs(*, mmap_mode=None):
    all_genes = pd.read_csv(DATA / "gene_anchors.tsv", sep="\t")
    rows = pd.read_csv(DATA / "signal_rows.tsv", sep="\t")
    family_index = pd.read_csv(DATA / "family_index.tsv", sep="\t")
    families = family_index.display_family.tolist()
    arrays = np.load(DATA / "family_profiles.npy", mmap_mode=mmap_mode, allow_pickle=False)
    pair_receipt = json.loads((DATA / "pair_receipt.json").read_text())
    assert families == pair_receipt["GeneScore_cell_families"]
    return all_genes, rows, families, arrays


def prepare_atac(inputs, *, contrast):
    all_genes, rows, families, arrays = inputs
    assert arrays.shape == (12, len(rows), 50) and rows.in_all_signal_panels.all()
    assert len(all_genes) == 9820 and len(rows) == 9542
    positions = all_genes.index[all_genes.gene.isin(rows.gene)].to_numpy()
    assert all_genes.iloc[positions].gene.tolist() == rows.gene.tolist()
    assert all_genes.iloc[positions].module.tolist() == rows.module.tolist()

    if contrast:
        family_mean = arrays.mean(axis=0, dtype=np.float64)
        differences = arrays - family_mean
        np.testing.assert_allclose(differences.mean(axis=0), 0., atol=2e-15)
        arrays = differences.astype(np.float32)

    modules = gene_colors(all_genes.module)
    prepared = ts.prepare_signal_heatmap(
        {family: pd.DataFrame(values, index=rows.gene) for family, values in zip(families, arrays, strict=True)},
        positions=(np.arange(50) * 100 - 2450) / 1000,
        row_groups=rows.module.to_list(), row_order=rows.gene.to_list(),
    )
    assert prepared.group_order == list(modules)
    assert prepared.row_order == rows.gene.tolist()
    atac = []
    for values in arrays:
        full = np.full((len(all_genes), 50), np.nan, dtype=np.float32)
        full[positions] = values
        summary = ts.prepare_block_summary(full, block_shape=(16, 1), row_groups=all_genes.module.to_numpy())
        assert summary.measured.to_numpy().sum() == len(rows) * 50
        for i, (start, stop) in enumerate(summary.row_bounds):
            sampled = full[start:stop][np.isfinite(full[start:stop, 0])]
            expected = sampled.mean(axis=0, dtype=np.float64) if len(sampled) else np.full(50, np.nan)
            np.testing.assert_allclose(summary.means.iloc[i], expected, rtol=1e-12, atol=1e-14, equal_nan=True)
        atac.append(summary)
    return atac, families, prepared.profiles, modules


def crop(pixels, box):
    x, y, w, h = box
    x0, y0, x1, y1 = map(round, (x, y, x + w, y + h))
    assert 0 <= x0 < x1 <= pixels.shape[1] and 0 <= y0 < y1 <= pixels.shape[0]
    return pixels[y0:y1, x0:x1]


def make_layer_plot(summary, module_colors, palette, width, *, side=False, top=False):
    left = None
    upper = None
    if side:
        left = ts.rowAnnotation(
            summary.row_groups.to_frame("Gene module"), col={"Gene module": module_colors},
            show_annotation_name=False, show_legend=False, simple_anno_size=RIBBON_WIDTH, border=False,
        )
    if top:
        upper = ts.HeatmapAnnotation(
            summary.column_groups.to_frame("Cell family"), col={"Cell family": FAMILY_COLORS},
            show_annotation_name=False, show_legend=False, simple_anno_size=1.65, border=False,
        )
    return ts.block_heatmap(
        summary, view="mean", col=palette, width_mm=width, height_mm=BODY_HEIGHT,
        dpi=DPI, rasterized=True, row_gap_mm=.42, column_gap_mm=.35 if top else 0,
        left_annotation=left, top_annotation=upper, show_heatmap_legend=False,
        show_cluster_labels=False, show_row_dend=False, show_column_dend=False,
        cluster_border_width=0, heatmap_element_border=False, na_col="#EEEEEE",
    )


def native_layers(summary, module_colors, palette, width, *, side=False, top=False):
    panel = make_layer_plot(summary, module_colors, palette, width, side=side, top=top)
    ax = Figure().subplots()
    native = panel.to_matplotlib(ax=ax)
    pixels = np.asarray(native.image.get_array())
    boxes = components(panel)
    body = crop(pixels, native.body_bounds)
    assert body.shape[0] >= summary.means.shape[0] and body.shape[1] >= summary.means.shape[1]
    np.testing.assert_array_equal(ts.row_order(panel), np.arange(len(summary.row_bounds)))
    expected_splits = np.flatnonzero(summary.row_groups.to_numpy()[1:] != summary.row_groups.to_numpy()[:-1]) + 1
    np.testing.assert_array_equal(panel.row_breaks, expected_splits)
    breaks = np.r_[0, panel.row_breaks, len(summary.row_bounds)]
    centres = ((breaks[:-1] + breaks[1:]) * panel._last_layout["cell_h"] / 2
               + np.arange(len(breaks) - 1) * panel.row_gap_pixels) / native.body_bounds[3]
    result = {"body": body, "module_centres": centres}
    if side:
        ribbon = crop(pixels, boxes["left_annotation:Gene module"])
        for label, at in zip(module_colors, centres, strict=True):
            rgb = [int(module_colors[label][i:i+2], 16) for i in (1, 3, 5)]
            np.testing.assert_array_equal(ribbon[round(at * ribbon.shape[0]), ribbon.shape[1] // 2], rgb)
        result["side"] = ribbon
    if top:
        result["top"] = crop(pixels, boxes["top_annotation:Cell family"])
    return result


def y(mm_from_top):
    return (HEIGHT - mm_from_top) * mm


def label(canvas, value, x, top, *, size=8, bold=False, align="left", color=INK):
    canvas.setFillColor(HexColor(color))
    canvas.setFont("FigureBold" if bold else "FigureRegular", size)
    draw = {"left": canvas.drawString, "center": canvas.drawCentredString, "right": canvas.drawRightString}[align]
    draw(x * mm, y(top), value)


def line(canvas, x1, top1, x2, top2, *, color=AXIS_INK, width=.35):
    canvas.setLineWidth(width)
    canvas.setStrokeColor(HexColor(color))
    canvas.line(x1 * mm, y(top1), x2 * mm, y(top2))


def rect(canvas, x, top, width, height, color):
    canvas.setFillColor(HexColor(color))
    canvas.rect(x * mm, y(top + height), width * mm, height * mm, fill=1, stroke=0)


def draw_image(canvas, pixels, x, top, width, height):
    canvas.drawImage(
        ImageReader(Image.fromarray(pixels)), x * mm, y(top + height),
        width=width * mm, height=height * mm, preserveAspectRatio=False,
    )


def draw_layers(canvas, layers, x, width):
    draw_image(canvas, layers["body"], x, BODY_TOP, width, BODY_HEIGHT)
    if "side" in layers:
        draw_image(canvas, layers["side"], x - RIBBON_GAP - RIBBON_WIDTH, BODY_TOP, RIBBON_WIDTH, BODY_HEIGHT)
    if "top" in layers:
        draw_image(canvas, layers["top"], x, BODY_TOP - 2.1, width, 1.65)


def draw_gradient(canvas, mapping, x, top, width, height):
    # Generate the actual ramp, including the same interpolation and intermediate anchors.
    colors = mapping(np.linspace(mapping.breaks[0], mapping.breaks[-1], 132), bytes=True)
    strip = np.repeat(colors[np.newaxis], 3, axis=0)
    draw_image(canvas, strip, x, top, width, height)


def header(canvas, letter, title, subtitle, left):
    label(canvas, letter, left, 8.4, size=12, bold=True)
    label(canvas, title, left + 6.3, 8.4, size=10, bold=True)
    if subtitle:
        label(canvas, subtitle, left + 6.3, 12.8, size=8, color=AXIS_INK)


def draw_family_key(canvas, families):
    x0 = ASSAYS[0][0]
    label(canvas, "Cell family", x0, 20.8, bold=True, size=8.5)
    for i, name in enumerate([*families, "Chondrocyte"]):
        x = x0 + (i // 5) * 30.8
        top = 25.0 + (i % 5) * 4.6
        rect(canvas, x, top - 2.1, 2.2, 2.2, FAMILY_COLORS[name])
        label(canvas, name, x + 3.6, top, size=8)


def draw_profiles(canvas, families, profiles, module_colors, limits, layout):
    low, high = limits

    def top_at(value):
        return PROFILE_BOTTOM - (value - low) * (PROFILE_BOTTOM - PROFILE_TOP) / (high - low)

    for i, family in enumerate(families):
        x = layout.family_x(i)
        width = layout.atac_width
        middle = x + width / 2
        label_x = middle - .45
        rect(canvas, middle - .75, 33.3, 1.5, 1.1, FAMILY_COLORS[family])
        canvas.saveState()
        canvas.translate(label_x * mm, y(32.1))
        canvas.rotate(59)
        canvas.setFillColor(HexColor(INK))
        canvas.setFont("FigureRegular", 8)
        canvas.drawString(0, 0, family)
        canvas.restoreState()
        line(canvas, middle, PROFILE_TOP, middle, PROFILE_BOTTOM, color=RULE, width=.25)
        line(canvas, x, PROFILE_BOTTOM, x + width, PROFILE_BOTTOM, color=RULE, width=.25)
        if low < 0:
            zero = top_at(0.)
            line(canvas, x, zero, x + width, zero, color=RULE, width=.35)
        for module, series in profiles[family].items():
            canvas.setStrokeColor(HexColor(module_colors[module]))
            canvas.setLineWidth(.38)
            path = canvas.beginPath()
            for j, value in enumerate(series):
                xpos = (x + (j + .5) * width / len(series)) * mm
                ypos = y(top_at(value))
                if j == 0:
                    path.moveTo(xpos, ypos)
                else:
                    path.lineTo(xpos, ypos)
            canvas.drawPath(path)
    left = layout.atac_left
    line(canvas, left, PROFILE_TOP, left, PROFILE_BOTTOM)
    ticks = (low, 0., high) if low < 0 else (0., .05, .10)
    for value in ticks:
        top = top_at(value)
        line(canvas, left - .9, top, left, top)
        text = f"{value:g}".replace("-", "−")
        if low < 0 < value:
            text = "+" + text
        label(canvas, text, left - 1.5, top + .95, align="right", size=8, color=AXIS_INK)


def draw_distance_scale(canvas, families, layout):
    left, width = layout.atac_left, layout.atac_width
    for i in range(len(families)):
        x = layout.family_x(i)
        for fraction in (0, .5, 1):
            mark = x + fraction * width
            line(canvas, mark, BODY_BOTTOM, mark, BODY_BOTTOM + .9, width=.30)
    label(canvas, "−2.5", left + .15, 142.0, align="right", size=8, color=AXIS_INK)
    label(canvas, "0", left + width / 2, 142.0, align="center", size=8, color=AXIS_INK)
    label(canvas, "+2.5", left + width - .15, 142.0, size=8, color=AXIS_INK)
    center = (left + ATAC_RIGHT) / 2
    label(canvas, "Distance from merged peak midpoint (kb)", center, 142.0, align="center", size=8, color=AXIS_INK)


def draw_footer(canvas, pair_palettes, families, palettes, color_limits):
    draw_distance_scale(canvas, families, STANDARD_LAYOUT)
    for (x, width), domain, mapping, assay in zip(ASSAYS, PAIR_DOMAINS, pair_palettes, ("RNA", "GeneScore"), strict=True):
        left, span = x + 2, width - 4
        label(canvas, f"{assay} z-score", x + width / 2, 143.1, align="center", bold=True, size=8)
        draw_gradient(canvas, mapping, left, 145.1, span, 1.95)
        for value in domain:
            frac = (value - domain[0]) / (domain[-1] - domain[0])
            marker = left + frac * span
            line(canvas, marker, 147.05, marker, 147.9, width=.28)
            rendered = f"{value:g}".replace("-", "−")
            label(canvas, rendered, marker, 151.2, align="center", size=8, color=AXIS_INK)
    for i, family in enumerate(families):
        x = ATAC_LEFT + i * (ATAC_WIDTH + ATAC_GAP)
        draw_gradient(canvas, palettes[family], x, 146.0, ATAC_WIDTH, 1.8)
    center = (ATAC_LEFT + ATAC_RIGHT) / 2
    low, high = color_limits
    if low < 0:
        for f, tick, align in [(0., f"−{abs(low):g}", "right"), (.5, "0", "center"),
                               (1., f"+{high:g}", "left")]:
            x = ATAC_LEFT + f * ATAC_WIDTH
            line(canvas, x, 147.8, x, 148.65, width=.28)
            label(canvas, tick, x, 152.0, align=align, size=8, color=AXIS_INK)
        label(canvas, "ATAC signal − mean of the 12 families at the same gene and position",
              center + 10, 152.0, align="center", size=8, color=AXIS_INK)
    else:
        label(canvas, f"ATAC signal  ·  0–{high:.2f}  ·  ReadsInTSS-normalized", center, 152.0,
              align="center", size=8, color=AXIS_INK)


def contrast_limits(summaries, profiles):
    magnitude = np.concatenate([np.abs(s.means.to_numpy().ravel()) for s in summaries])
    nonmissing = magnitude[np.isfinite(magnitude)]
    quantile = float(np.quantile(nonmissing, .99))
    limit = math.ceil(quantile / .005) * .005
    max_profile = max(float(np.abs(values).to_numpy().max()) for values in profiles.values())
    profile_limit = math.ceil(max_profile / .01) * .01
    return (-limit, limit), (-profile_limit, profile_limit), {
        "reference": "Equal-weight mean of the 12 cell families, independently for each gene and 100 bp bin",
        "heatmap_limits_from_absolute_block_p99": quantile,
        "fraction_blocks_above_limit": float(np.mean(nonmissing > limit)),
    }


def signal_palette(family, limits):
    if limits[0] == 0.:
        return family_palette(family, limits)
    positive = family_palette(family, (0., limits[1]))
    return ts.colorRamp2(
        [limits[0], *positive.breaks],
        [BELOW_MEAN_COLOR, *[tuple(rgb) for rgb in positive.colors]],
        space="RGB",
    )


def draw_native_footer(canvas, pair_palettes, families, palettes, draw_legend, layout, *, wider_a=False):
    draw_distance_scale(canvas, families, layout)
    for (x, width), palette, name in zip(layout.assays, pair_palettes, ("RNA", "GeneScore"), strict=True):
        ticks = PAIR_DOMAINS[1] if wider_a and name == "GeneScore" else None
        legend = ts.Legend(col_fun=palette, title=f"{name} z-score", direction="horizontal",
                           legend_width=width - 9, at=ticks)
        draw_legend(canvas, legend, x + width / 2, 141.2, HEIGHT, center=True)
    for i, family in enumerate(families):
        x = layout.family_x(i)
        legend = ts.Legend(col_fun=palettes[family], direction="horizontal", legend_width=layout.atac_width)
        draw_legend(canvas, legend, x, 145.5, HEIGHT, ramp_only=True)
    # The aligned family ramps share one native numerical legend.
    legend = ts.Legend(col_fun=palettes["Meg-ery"], direction="horizontal", legend_width=42 if wider_a else 53)
    width = draw_legend(canvas, legend, layout.atac_left, 151.5, HEIGHT)
    text_x = layout.atac_left + width + (4 if wider_a else 5)
    title = "ATAC signal − 12-family mean" if wider_a else "ATAC signal − mean of the 12 families"
    note = "Mean computed per gene and bin" if wider_a else "Mean computed at each gene and position"
    label(canvas, title, text_x, 154.3, bold=True, size=8)
    label(canvas, note, text_x, 158.0, size=8, color=AXIS_INK)


def main(*, contrast=False, pdf_path=None, draw_legend=None, wider_a=False):
    if wider_a and draw_legend is None:
        raise ValueError("The wider A layout uses the native legend renderer")
    layout = WIDER_A_LAYOUT if wider_a else STANDARD_LAYOUT
    cv2.setNumThreads(2)
    for name, weight in (("FigureRegular", "regular"), ("FigureBold", "bold")):
        file = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight=weight))
        pdfmetrics.registerFont(TTFont(name, file))
    pair, atac, families, profiles, module_colors = prepare_blocks(contrast=contrast)
    previous = json.loads((DATA / "figure_receipt.json").read_text())
    assert families == previous["family_panels"] and module_colors == previous["module_colors"]
    vlimits, profile_limits = previous["color_limits"], previous["profile_limits"]
    evidence = {}
    if contrast:
        vlimits, profile_limits, evidence = contrast_limits(atac, profiles)
    assert all(values.to_numpy().max() <= profile_limits[1] and values.to_numpy().min() >= profile_limits[0]
               for values in profiles.values())
    if draw_legend is None:
        pair_palettes = [ts.colorRamp2(domain, ["#0000FF", "#FFFFFF", "#FF0000"], space="RGB")
                         for domain in PAIR_DOMAINS]
    else:
        garnet = ts.heatmap_palettes()["garnet"]
        pair_palettes = [ts.colorRamp2(np.linspace(domain[0], domain[-1], len(garnet)), garnet)
                         for domain in PAIR_DOMAINS]
        if wider_a:
            low, zero, high = PAIR_DOMAINS[1]
            pair_palettes[1] = ts.colorRamp2([low, (low + zero) / 2, zero, (zero + high) / 2, high], garnet)
    palettes = {family: signal_palette(family, vlimits) for family in families}

    figure = pdf_path if pdf_path is not None else (CONTRAST_FIGURE if contrast else FIGURE)
    stage = figure.with_suffix(".tmp.pdf")
    extra_footer = 5.5 if draw_legend is not None else 0.
    canvas = Canvas(str(stage), pagesize=(WIDTH * mm, (HEIGHT + extra_footer) * mm),
                    pageCompression=1, invariant=1)
    if extra_footer:
        canvas.translate(0, extra_footer * mm)
    canvas.setTitle(
        "Figure 2. Fetal lung RNA-seq, GeneScore and ATAC deviations"
        if contrast else "Figure 2. Fetal lung RNA-seq, GeneScore and ATAC cell-family profiles"
    )
    rna_x, score_x = (box[0] for box in layout.assays)
    if wider_a:
        header(canvas, "A", "RNA-seq and GeneScore", None, rna_x)
        label(canvas, "RNA-seq, 71,752 cells", rna_x, 12.8, size=8, color=AXIS_INK)
        label(canvas, "GeneScore, 100,940 cells", score_x, 12.8, size=8, color=AXIS_INK)
    else:
        header(canvas, "A", "RNA-seq", "71,752 cells", rna_x)
        header(canvas, "B", "GeneScore", "100,940 cells", score_x)
    atac_title = "ATAC differences between families" if contrast else "ATAC signal by cell family"
    header(canvas, "B" if wider_a else "C", atac_title, None, layout.atac_left)
    if wider_a:
        label(canvas, "9,542 genes", layout.atac_left, 12.8, size=8, color=AXIS_INK)
    else:
        heading_width = pdfmetrics.stringWidth(atac_title, "FigureBold", 10) / mm
        count_position = layout.atac_left + (6.3 + heading_width + 5.2 if contrast else 63.5)
        label(canvas, "9,542 genes", count_position, 8.4, size=8, color=AXIS_INK)
    draw_family_key(canvas, families)
    label(canvas, "9,820 genes across 12 modules", rna_x, 49.7, size=8, color=AXIS_INK)
    draw_profiles(canvas, families, profiles, module_colors, profile_limits, layout)
    module_centres = None
    for i, (summary, palette, (x, width)) in enumerate(zip(pair, pair_palettes, layout.assays, strict=True)):
        layers = native_layers(summary, module_colors, palette, width, side=True, top=True)
        draw_layers(canvas, layers, x, width)
        if i == 0:
            module_centres = layers["module_centres"]
            for label_value, center in zip(module_colors, module_centres, strict=True):
                label(canvas, label_value, x - 2.3, BODY_TOP + center * BODY_HEIGHT + .95,
                      align="right", size=8, color=AXIS_INK)
        else:
            np.testing.assert_array_equal(module_centres, layers["module_centres"])
    for i, (family, summary) in enumerate(zip(families, atac, strict=True)):
        left = layout.family_x(i)
        layers = native_layers(summary, module_colors, palettes[family], layout.atac_width, side=i == 0)
        np.testing.assert_array_equal(module_centres, layers["module_centres"])
        draw_layers(canvas, layers, left, layout.atac_width)
    if draw_legend is None:
        draw_footer(canvas, pair_palettes, families, palettes, vlimits)
    else:
        draw_native_footer(canvas, pair_palettes, families, palettes, draw_legend, layout, wider_a=wider_a)
    canvas.showPage()
    canvas.save()
    stage.replace(figure)
    if pdf_path is not None:
        return
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "360", str(figure), str(figure.with_suffix(""))],
                   check=True)
    profile_data.write_json(HERE / ("contrast_receipt.json" if contrast else "layout_receipt.json"), {
        "pdf": figure.name, "size_mm": [WIDTH, HEIGHT], "shared_row_blocks": len(pair[0].row_bounds),
        "genes_in_pair": 9820, "genes_in_atac": 9542,
        "atac_rows_without_signal_left_missing": 278, "all_panel_row_boundaries_verified": True,
        "profile_axis_labels": ["B"], "family_order": families,
        "color_limits": vlimits, "profile_limits": profile_limits, "pdf_sha256": profile_data.sha256(figure),
        **evidence,
    })
    print(f"One page with 14 aligned panels and {len(pair[0].row_bounds)} matching row blocks", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--family-contrast", action="store_true")
    main(contrast=parser.parse_args().family_contrast)
