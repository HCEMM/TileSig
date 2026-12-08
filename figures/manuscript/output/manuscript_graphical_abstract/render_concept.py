"""Create the TileSig graphical abstract concept from approved figure excerpts."""

import csv
from io import BytesIO
from pathlib import Path
import subprocess

import numpy as np
from reportlab.graphics import renderPDF
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from svglib.svglib import svg2rlg
import tilesig as ts


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIG1 = HERE.parent / "manuscript_figure_1_crossnn_2026-11-27" / "final_figure" / "figure1C_crossnn_100_CpG.pdf"
FIG2 = HERE.parent / "manuscript_figure_2_epithelial_da_2026-11-26" / "figure2_ABC_epithelial_garnet_wider_A.pdf"
BENCHMARK = ROOT / "docs" / "book_gallery_en" / "synthetic_benchmark" / "benchmark_runs.csv"
W, H = 282, 145
INK, MUTED, RULE = "#211B38", "#57516B", "#DED9EC"
PURPLE, ORANGE = "#1B0B5A", "#CB5C03"
GROUPS = ("#6054C8", "#B59AE8", "#D88644")
REG, BOLD = "ConceptRegular", "ConceptBold"
GARNET = ts.colorRamp2([-1.5, -.75, 0., .75, 1.5], ts.heatmap_palettes()["garnet"])


def y(top):
    return (H - top) * mm


def text(c, value, x, top, size=10, *, bold=False, color=INK, align="left"):
    c.setFillColor(HexColor(color))
    c.setFont(BOLD if bold else REG, size)
    draw = {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align]
    draw(x * mm, y(top), value)


def rect(c, x, top, width, height, fill, *, edge=None, radius=0):
    c.setFillColor(HexColor(fill) if isinstance(fill, str) else fill)
    if edge:
        c.setStrokeColor(HexColor(edge))
        c.setLineWidth(.65)
    if radius:
        c.roundRect(x * mm, y(top + height), width * mm, height * mm, radius * mm, fill=1, stroke=bool(edge))
    else:
        c.rect(x * mm, y(top + height), width * mm, height * mm, fill=1, stroke=bool(edge))


def path(c, points, stroke=RULE, width=.65):
    c.setStrokeColor(HexColor(stroke))
    c.setLineWidth(width)
    line = c.beginPath()
    x, top = points[0]
    line.moveTo(x * mm, y(top))
    for x, top in points[1:]:
        line.lineTo(x * mm, y(top))
    c.drawPath(line)


def arrow(c, x, end, top, color="#7E73A6"):
    path(c, [(x, top), (end, top)], color, 1.)
    path(c, [(end - 1.65, top - 1.35), (end, top), (end - 1.65, top + 1.35)], color, 1.)


def logo(c):
    logo = svg2rlg(str(ROOT / "docs" / "logo.svg"))
    left, bottom, right, top = logo.getBounds()
    scale = 42 * mm / (right - left)
    c.saveState()
    c.translate(10.5 * mm - left * scale, y(11.3) - top * scale)
    c.scale(scale, scale)
    renderPDF.draw(logo, c, 0, 0)
    c.restoreState()


def crop(c, source, region, destination):
    dpi = 360
    factor = dpi / 25.4
    left, top, width, height = region
    px = round(left * factor)
    py = round(top * factor)
    data = subprocess.check_output([
        "pdftoppm", "-png", "-singlefile", "-r", str(dpi), "-x", str(px), "-y", str(py),
        "-W", str(round((left + width) * factor) - px), "-H", str(round((top + height) * factor) - py),
        str(source),
    ])
    x, top, width, height = destination
    c.drawImage(ImageReader(BytesIO(data)), x * mm, y(top + height), width * mm, height * mm)


def grid(c, values, x, top, cell, *, gap=0., groups=None):
    rows, columns = values.shape
    offsets = lambda n: np.arange(n) * cell + np.arange(n) // 4 * gap
    dx, dy = offsets(columns), offsets(rows)
    if groups is not None:
        row_groups, column_groups = groups
        for i, offset in enumerate(dx):
            rect(c, x + offset, top - 2.45, cell, 1.55, GROUPS[column_groups[i]])
        for i, offset in enumerate(dy):
            rect(c, x - 2.4, top + offset, 1.55, cell, GROUPS[row_groups[i]])
    colors = GARNET(values)
    for i, row in enumerate(colors):
        for j, rgb in enumerate(row):
            rect(c, x + dx[j], top + dy[i], cell - .1, cell - .1, Color(*rgb[:3]))


def workflow(c):
    rng = np.random.default_rng(20261127)
    block_levels = np.array([[.95, -.47, -.12], [-.75, .70, -.38], [-.43, .69, .88]])
    cohort = np.repeat(np.arange(3), 4)
    values = block_levels[np.ix_(cohort, cohort)] + rng.normal(0., .42, size=(12, 12))
    row_order, column_order = rng.permutation(12), rng.permutation(12)

    text(c, "Inputs", 10.5, 40, 13.5, bold=True, color=PURPLE)
    grid(c, values[np.ix_(row_order, column_order)], 14.5, 51, 3.10,
         groups=(cohort[row_order], cohort[column_order]))
    text(c, "Omics matrix", 14.5, 94.4, 9.6, bold=True)

    xpos = np.linspace(14.5, 53.1, 92)
    position = np.linspace(-2.5, 2.5, len(xpos))
    curve = .17 + .77 * np.exp(-((position - .18) / .52)**2) + .13 * np.exp(-((position + 1.36) / .37)**2)
    secondary = .16 + .42 * np.exp(-((position + .24) / .78)**2)
    path(c, [(14.5, 111.), (53.1, 111.)], RULE, .6)
    path(c, [(33.8, 99.4), (33.8, 111.)], RULE, .42)
    path(c, list(zip(xpos, 111. - secondary * 11.6, strict=True)), "#9C8BCE", 1.0)
    path(c, list(zip(xpos, 111. - curve * 11.6, strict=True)), "#5E50B6", 1.3)
    text(c, "Binned genomic signals", 14.5, 117.25, 9.6, bold=True)
    arrow(c, 57.4, 69.35, 68.0)

    text(c, "TileSig workflow", 72, 40, 13.5, bold=True, color=PURPLE)
    rect(c, 72, 45.1, 102, 74.9, "#F7F5FD", edge=RULE, radius=2.2)
    x, top, cell, gap = 81.6, 51.55, 2.68, .78
    grid(c, values, x, top, cell, gap=gap, groups=(cohort, cohort))
    text(c, "Ordered splits", 122.0, 60.1, 11.4, bold=True, color=PURPLE)
    text(c, "Row and column groups", 122.0, 65.6, 8.9, color=MUTED)
    text(c, "Illustrative matrix", 122.0, 74.8, 8.5, color=MUTED)

    # The inset uses exactly the selected sixteen values and its tile equals their mean.
    left = x + 4 * cell + gap
    upper = top + 8 * cell + 2 * gap
    side = 4 * cell
    path(c, [(left, upper), (left + side, upper), (left + side, upper + side),
             (left, upper + side), (left, upper)], ORANGE, 1.05)
    block = values[8:12, 4:8]
    zoom_x, zoom_top, zoom_cell = 83.0, 93.6, 4.52
    path(c, [(left, upper + side), (zoom_x, zoom_top)], "#BA825B", .6)
    path(c, [(left + side, upper + side), (zoom_x + 4 * zoom_cell, zoom_top)], "#BA825B", .6)
    grid(c, block, zoom_x, zoom_top, zoom_cell)
    text(c, "Within one split", zoom_x + 2 * zoom_cell, 117.15, 8.5, align="center")
    text(c, "BlockMean", 123.45, 99.35, 10.7, bold=True, color=PURPLE, align="center")
    arrow(c, 109.0, 137.7, 103.35, ORANGE)
    rect(c, 145.5, 93.6, 18.08, 18.08, Color(*GARNET(float(block.mean()))[:3]))
    text(c, "Mean display tile", 154.54, 117.15, 8.5, align="center")

    path(c, [(175.3, 82.75), (178.55, 82.75), (178.55, 63.0)], "#7E73A6", .9)
    path(c, [(178.55, 82.75), (178.55, 101.75)], "#7E73A6", .9)
    arrow(c, 178.55, 184, 63.0)
    arrow(c, 178.55, 184, 101.75)


def aligned_views(c):
    text(c, "Aligned views", 185.6, 40, 13.5, bold=True, color=PURPLE)
    rect(c, 185.6, 45.1, 86, 34.9, "#FCFBFF", edge=RULE, radius=2.2)
    rect(c, 185.6, 82.35, 86, 37.65, "#FCFBFF", edge=RULE, radius=2.2)

    text(c, "CrossNN", 191.2, 51.0, 11.4, bold=True, color=PURPLE)
    text(c, "TCGA-matched tumour types", 266.5, 51.0, 8.8, align="right", color=MUTED)
    crop(c, FIG1, (18.35, 37.7, 286.70, 106.3), (191.05, 54.95, 75.45, 18.3))
    text(c, "CpG methylation", 212.6, 77.4, 8.7, align="center")
    text(c, "Island weights", 251.25, 77.4, 8.7, align="center")

    text(c, "Fetal lung", 191.2, 88.25, 11.4, bold=True, color=PURPLE)
    text(c, "Shared gene order", 266.5, 88.25, 8.8, align="right", color=MUTED)
    rna_x, score_x, epi_x = 15.925, 76.925, 176.325
    target = [(191.6, 29.1), (223.0, 29.6), (255.0, 11.5)]
    crop(c, FIG2, (14.075, 55.5, 1.4, 82.5), (189.65, 96.65, 1.28, 16.75))
    for source, source_width, (x, width), label in zip(
        (rna_x, score_x, epi_x), (56., 62., 7.6167), target, ("RNA-seq", "GeneScore", "ATAC"), strict=True,
    ):
        crop(c, FIG2, (source, 55.5, source_width, 82.5), (x, 96.65, width, 16.75))
        text(c, label, x + width / 2, 117.15, 8.7, align="center")
    for source, source_width, (x, width) in zip((rna_x, score_x), (56., 62.), target[:2], strict=True):
        crop(c, FIG2, (source, 53.4, source_width, 1.65), (x, 95.4, width, .85))
    crop(c, FIG2, (epi_x, 35.2, 7.6167, 18.4), (255., 90.2, 11.5, 4.85))
    rect(c, 255., 95.4, 11.5, .85, "#FF7F00")


def footer(c):
    with BENCHMARK.open(newline="", encoding="utf-8") as stream:
        (run,) = [row for row in csv.DictReader(stream)
                  if row["shape"] == "[10000, 10000]" and row["engine"] == "signalmap"]
    assert run["status"] == "success" and run["repeat_id"] == "1"
    seconds = float(run["render_png_s"])
    rss_gib = float(run["sampled_tree_rss_lifetime_mib"]) / 1024
    path(c, [(10.5, 124.15), (271.6, 124.15)], RULE, .75)
    text(c, "Native export", 10.5, 130.35, 8.8, color=MUTED)
    text(c, "PNG  ·  PDF  ·  SVG", 10.5, 138.2, 12.4, bold=True, color=PURPLE)
    path(c, [(74., 128.1), (74., 139.45)], RULE, .65)
    text(c, "Synthetic PNG benchmark · one run", 81.2, 130.35, 8.8, color=MUTED)
    text(c, "10,000 × 10,000 matrix", 81.2, 138.2, 10.7, bold=True)
    text(c, f"{seconds:.2f} s", 153.8, 138.2, 12.4, bold=True, color=PURPLE)
    text(c, "draw + save", 170.5, 138.2, 9.2, color=MUTED)
    text(c, f"{rss_gib:.2f} GiB", 216., 138.2, 12.4, bold=True, color=PURPLE)
    text(c, "peak RSS", 239.8, 138.2, 9.2, color=MUTED)


def main():
    fonts = Path("/usr/share/fonts/truetype/dejavu")
    pdfmetrics.registerFont(TTFont(REG, str(fonts / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(BOLD, str(fonts / "DejaVuSans-Bold.ttf")))
    dest = HERE / "tilesig_graphical_abstract_concept"
    c = Canvas(str(dest.with_suffix(".pdf")), pagesize=(W * mm, H * mm), invariant=1, pageCompression=1)
    c.setTitle("TileSig | Graphical abstract concept")
    logo(c)
    path(c, [(58.3, 10.6), (58.3, 23.4)], RULE, .75)
    text(c, "Split-aware heatmaps for large omics datasets", 63.6, 19.95, 21., bold=True, color=PURPLE)
    path(c, [(10.5, 28.6), (271.6, 28.6)], RULE, .75)
    workflow(c)
    aligned_views(c)
    footer(c)
    c.save()
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "300", str(dest.with_suffix(".pdf")), str(dest)],
                   check=True)


if __name__ == "__main__":
    main()
