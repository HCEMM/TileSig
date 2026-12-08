"""Replace the Figure 2A family key with Arial labels on the archived strips."""

from ast import Assign, Name, literal_eval, parse
from io import BytesIO
from itertools import groupby
import json
from math import isclose
from pathlib import Path
import re

import numpy as np
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from scipy.optimize import isotonic_regression


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = (ROOT / "output/manuscript_figure_2_epithelial_da_2026-11-26"
          / "figure2_ABC_epithelial_garnet_wider_A_render_metrics.pdf")
RECEIPT = ROOT / "output/manuscript_figure_2_fetal_cell_families_2026-11-26/data/pair_receipt.json"
PALETTE = ROOT / "examples/book_gallery/ordered_fetal_full_population.py"
OUTPUT = HERE / "Figure_2_panel_A_labels.pdf"
INK = "#17354F"
MUTED = "#4A5A67"
LEADER = "#8D9AAA"
FONT = "ArialFigure2Regular"
FONT_SIZE = 8.5
TOP_STRIP_ORIGIN = 411.023637 + 15.59055


def family_palette():
    module = parse(PALETTE.read_text())
    for assignment in module.body:
        if isinstance(assignment, Assign) and any(
            isinstance(target, Name) and target.id == "FAMILY_COLORS"
            for target in assignment.targets
        ):
            return {tuple(bytes.fromhex(color[1:])): family
                    for family, color in literal_eval(assignment.value).items()}
    raise ValueError("Could not identify the archived family palette")


def family_strips(page, palette):
    operations = page.get_contents().operations
    images = page["/Resources"]["/XObject"].get_object()
    strips = []
    for i, (operands, operator) in enumerate(operations):
        if operator != b"Do" or operations[i - 1][1] != b"cm":
            continue
        width, _, _, height, x, y = map(float, operations[i - 1][0])
        if not (isclose(height, 4.677165) and isclose(y, 290.4094)):
            continue
        x += 11.126
        y += TOP_STRIP_ORIGIN + height
        image = images[operands[0]]
        assert image["/ColorSpace"] == "/DeviceRGB"
        pixels_w, pixels_h = int(image["/Width"]), int(image["/Height"])
        colors = np.frombuffer(image.get_data(), dtype=np.uint8).reshape(pixels_h, pixels_w, 3)
        center_row = colors[pixels_h // 2]
        left = 0
        centers = {}
        for color, run in groupby(map(tuple, center_row.tolist())):
            count = sum(1 for _ in run)
            if color != (255, 255, 255):
                family = palette[color]
                assert family not in centers
                centers[family] = x + (left + count / 2) * width / pixels_w
            left += count
        assert left == pixels_w
        strips.append((x, x + width, y, centers))
    assert len(strips) == 2
    archived = json.loads(RECEIPT.read_text())
    for strip, assay in zip(strips, ("RNA", "GeneScore"), strict=True):
        assert list(strip[3]) == archived[f"{assay}_cell_families"]
    return strips


def remove_family_key(page):
    data = page.get_contents().get_data()
    # Bound the removed operations to the key and shared gene-count label.
    pattern = (rb"0\.090196 0\.207843 0\.309804 rg\nBT\n1 0 0 1 34\.01575 387\.4961 Tm\n"
               rb"/F2\+0 8\.5 Tf\n10\.2 TL\n\(Cell family\) Tj\nT\*\nET\n"
               rb".*?\(9\\054820 genes across 12 modules\) Tj\nT\*\nET\n")
    match = re.search(pattern, data, flags=re.DOTALL)
    assert match is not None, "The curated source layout changed"
    assert match[0].count(b" re\n") == 13
    assert match[0].count(b" Tj\n") == 15
    updated = DecodedStreamObject()
    updated.set_data(data[:match.start()] + data[match.end():])
    page.replace_contents(updated.flate_encode())


def label_strip(canvas, bounds):
    left, right, top, labels = bounds
    anchors = np.fromiter(labels.values(), dtype=float)
    pitch = 10.6
    offsets = np.arange(len(anchors)) * pitch
    # The order-preserving fit minimizes horizontal displacement while ensuring
    # readable text intervals and a distinct lead for every color segment.
    fit = isotonic_regression(anchors - offsets).x
    centers = np.clip(fit, left + pitch / 2, right - pitch / 2 - offsets[-1]) + offsets
    assert np.diff(centers).min() >= pitch - 1e-8
    baseline = top + 16
    canvas.setStrokeColor(HexColor(LEADER))
    canvas.setLineWidth(.52)
    canvas.setFillColor(HexColor(INK))
    canvas.setFont(FONT, FONT_SIZE)
    for family, x, anchor in zip(labels, centers, anchors, strict=True):
        assert baseline + pdfmetrics.stringWidth(family, FONT, FONT_SIZE) < 814
        canvas.line(anchor, top + .8, x, baseline - 2.3)
        canvas.saveState()
        canvas.translate(x + 2.7, baseline)
        canvas.rotate(90)
        canvas.drawString(0, 0, family)
        canvas.restoreState()


def main():
    writer = PdfWriter(clone_from=SOURCE)
    page = writer.pages[0]
    strips = family_strips(page, family_palette())
    remove_family_key(page)
    pdfmetrics.registerFont(TTFont(FONT, "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf"))
    overlay = BytesIO()
    canvas = Canvas(overlay, pagesize=(float(page.mediabox.width), float(page.mediabox.height)), invariant=1)
    canvas.setFont(FONT, 8.0)
    canvas.setFillColor(HexColor(MUTED))
    canvas.drawString(strips[0][0], 820.0, "9,820 genes across 12 modules")
    for strip in strips:
        label_strip(canvas, strip)
    canvas.save()
    page.merge_page(PdfReader(overlay).pages[0])
    writer.write(OUTPUT)


if __name__ == "__main__":
    main()
