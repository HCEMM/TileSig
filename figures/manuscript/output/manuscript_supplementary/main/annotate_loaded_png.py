"""Replace the old PDF-only timings on the curated Figures 1 and 2."""

from io import BytesIO
import json
import re

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from measure_loaded_png import HERE, PANELS, RECEIPT


FONT = "ArialBenchmarkLabels"
METRICS = re.compile(rb"0\.286275 0\.376471 0\.427451 rg\n((?:BT\n.*?\nET\n)+)", re.DOTALL)


def remove_old_measurements(page, count):
    original = page.get_contents().get_data()
    match = [item for item in METRICS.finditer(original) if b"(To PDF " in item[1]]
    assert len(match) == 1 and match[0][1].count(b" Tj\n") == count
    stream = DecodedStreamObject()
    item = match[0]
    stream.set_data(original[:item.start()] + original[item.end():])
    page.replace_contents(stream.flate_encode())


def annotate(path, count, positions, data):
    writer = PdfWriter(clone_from=path)
    page = writer.pages[0]
    remove_old_measurements(page, count)
    width, height = map(float, (page.mediabox.width, page.mediabox.height))
    buffer = BytesIO()
    overlay = Canvas(buffer, pagesize=(width, height), invariant=1)
    overlay.setFont(FONT, 7.5)
    overlay.setFillColor(HexColor("#49606D"))
    for panel, x, y, align in positions:
        row = data[panel]
        label = f"To PNG {row['loaded_to_png_s']:.2f} s · Peak RSS {row['peak_rss_mib']:.0f} MiB"
        draw = overlay.drawRightString if align == "right" else overlay.drawString
        draw(x(width / mm) * mm, height - y * mm, label)
    overlay.save()
    page.merge_page(PdfReader(buffer).pages[0])
    assert page.extract_text().count("To PNG ") == len(positions)
    assert "To PDF" not in page.extract_text()
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    writer.write(path.with_stem(path.stem + "_loaded_png"))


def main():
    data = json.loads(RECEIPT.read_text(encoding="utf-8"))["panels"]
    assert {key: row["heatmaps"] for key, row in data.items()} == PANELS
    pdfmetrics.registerFont(TTFont(FONT, "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf"))
    annotate(HERE / "Figure_1_TCGA_annotated.pdf", 4, (
        ("1A", lambda _: 133., 14., "right"), ("1B", lambda _: 305., 14., "right"),
        ("1C", lambda _: 305., 322.6, "right"),
    ), data)
    annotate(HERE / "Figure_2_panel_A_labels.pdf", 44, (
        ("2A", lambda w: (w - 255.55) / 2 + 14.8, 158.8, "left"),
        ("2B", lambda w: (w - 255.55) / 2 + 147., 163.2, "left"),
        ("2C", lambda _: 167.7, 304.1, "left"),
    ), data)


if __name__ == "__main__":
    main()
