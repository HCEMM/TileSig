"""Add direct tumour-type labels and a Leiden strip to the curated Figure 1."""

import csv
import io
from itertools import groupby
import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from scipy.optimize import isotonic_regression


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GALLERY = ROOT / "docs/book_gallery_en/tcga"
PREPARED = ROOT / "validation/gallery_tcga_2026-11-13/prepared"
ORDERS = ROOT / "validation/real_data_ordered_2026-11-25/tcga/auto/orders.npz"
SOURCE = HERE / "Figure_1_TCGA_minus2_to_plus2.pdf"
OUTPUT = HERE / "Figure_1_TCGA_annotated.pdf"
BODY_LEFT, BODY_TOP, BODY_WIDTH = 15, 31, 118
LABEL_Y, LABEL_PITCH, LABEL_SIZE = 26.2, 2.7, 7.6
FONT = "ArialFigure1Annotation"
INK = HexColor("#17354F")


def group_labels(file, field, order):
    with (PREPARED / file).open(newline="") as handle:
        labels = [row[field] for row in csv.DictReader(handle, delimiter="\t")]
    return [label for label, _ in groupby(np.asarray(labels)[order])]


def archive_geometry():
    svg = ElementTree.parse(GALLERY / "block_means_auto.svg").getroot()
    images = sorted(tuple(float(item.get(key)) for key in ("y", "x", "width", "height"))
                    for item in svg.iter() if item.tag.endswith("}image"))
    band_top = images[0][0]
    bands = [image for image in images if image[0] == band_top]
    tiles = images[len(bands):]
    rows = sorted({(y, h) for y, _, _, h in tiles})
    assert len(bands) == 33 and len(rows) == 13 and len(tiles) == 33 * 13
    left = min(x for _, x, _, _ in tiles)
    right = max(x + width for _, x, width, _ in tiles)
    top = rows[0][0]
    scale = BODY_WIDTH / (right - left)
    with np.load(ORDERS, allow_pickle=False) as saved:
        row_labels = group_labels("genes.tsv", "gene_leiden", saved["tcga_row"])
        col_labels = group_labels("samples.tsv", "tumour_type", saved["tcga_column"])
    svg_labels = [item.text for item in svg.iter() if item.text in set(row_labels)]
    assert svg_labels == row_labels and len(set(col_labels)) == 33
    centers = [BODY_LEFT + scale * (x + width / 2 - left) for _, x, width, _ in bands]
    strip_top = BODY_TOP + scale * (band_top - top)
    row_spans = [(BODY_TOP + scale * (y - top), scale * height) for y, height in rows]
    return col_labels, centers, strip_top, row_labels, row_spans


def draw_annotations(page):
    col_labels, centers, strip_top, row_labels, row_spans = archive_geometry()
    provenance = json.loads((GALLERY / "provenance.json").read_text())
    leiden_colors = provenance["categorical_palettes"]["Gene Leiden"]
    pdfmetrics.registerFont(TTFont(FONT, "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf"))
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=(width, height), initialFontName=FONT, invariant=1)

    for label, (start, span) in zip(row_labels, row_spans, strict=True):
        canvas.setFillColor(HexColor(leiden_colors[label]))
        canvas.rect(13.35 * mm, height - (start + span) * mm, 1.30 * mm, span * mm, stroke=0, fill=1)

    # Keep the same minimum separation as the OncoPrint labels. The fitted
    # centers preserve the column sequence, so the guide lines cannot cross.
    offsets = np.arange(len(centers)) * LABEL_PITCH
    fitted = isotonic_regression(centers - offsets).x
    left = BODY_LEFT + LABEL_PITCH / 2
    right = BODY_LEFT + BODY_WIDTH - LABEL_PITCH / 2
    label_centers = np.clip(fitted, left, right - offsets[-1]) + offsets
    np.testing.assert_array_less(LABEL_PITCH - 1e-8, np.diff(label_centers))
    canvas.setStrokeColor(HexColor("#9AABB9"))
    canvas.setLineWidth(0.35)
    canvas.setFillColor(INK)
    canvas.setFont(FONT, LABEL_SIZE)
    for label, center, label_center in zip(col_labels, centers, label_centers, strict=True):
        canvas.line(center * mm, height - strip_top * mm, label_center * mm, height - (LABEL_Y + .32) * mm)
        canvas.saveState()
        canvas.translate((label_center + .95) * mm, height - LABEL_Y * mm)
        canvas.rotate(90)
        canvas.drawString(0, 0, label)
        canvas.restoreState()

    canvas.save()
    buffer.seek(0)
    return PdfReader(buffer).pages[0]


def remove_tumour_legend(page):
    content = page.get_contents().get_data()
    heading = content.index(b"(TCGA tumour type) Tj")
    start = content.rindex(b"0.090196 0.207843 0.309804 rg\nBT\n", 0, heading)
    end = content.index(b"0.129412 0.513725 0.309804 rg\nn\n453.5433", heading)
    assert content[start:end].count(b" Tj") == 34
    assert content[start:end].count(b" re\n") == 33
    stream = DecodedStreamObject()
    stream.set_data(content[:start] + content[end:])
    page.replace_contents(stream.flate_encode())


def main():
    writer = PdfWriter(clone_from=SOURCE)
    page = writer.pages[0]
    remove_tumour_legend(page)
    page.merge_page(draw_annotations(page))
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    writer.write(OUTPUT)


if __name__ == "__main__":
    main()
