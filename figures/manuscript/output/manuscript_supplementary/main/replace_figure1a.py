"""Apply the −2 to +2 TCGA color scale to the curated Figure 1 export."""

import re
from collections import Counter
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARCHIVE = ROOT / "docs/book_gallery_en/tcga/block_means_auto.pdf"
ARCHIVED_FIGURE = (HERE.parent / "desktop_before_sync_2026-11-30/Tile_Sig_figures"
                   / "figure1_crossnn_100_CpG_render_metrics.pdf")
UPDATE = HERE / "Figure_1A_TCGA_heatmap_tiles.pdf"
OUTPUT = HERE / "Figure_1_TCGA_minus2_to_plus2.pdf"
ANNOTATIONS = 33
HEATMAP_TILES = 13 * ANNOTATIONS
IMAGE_FIELDS = ("/Width", "/Height", "/BitsPerComponent", "/ColorSpace", "/Subtype")


def image_draws(page):
    operations = page.get_contents().operations
    images = page["/Resources"]["/XObject"].get_object()
    draws = []
    for i, (values, operator) in enumerate(operations):
        if operator != b"Do" or images[values[0]]["/Subtype"] != "/Image":
            continue
        placement, operation = operations[i - 1]
        if operation != b"cm":
            raise ValueError("Expected an image placement transform")
        draws.append((values[0], placement))
    return images, draws


def replace_heatmap_images(writer, page, before, after):
    images, draws = image_draws(page)
    old_images, old_draws = image_draws(before)
    new_images, new_draws = image_draws(after)
    assert len(old_draws) == len(new_draws) == ANNOTATIONS + HEATMAP_TILES
    assert draws[:len(old_draws)] == old_draws
    counts = Counter(name for name, _ in draws)
    for index, ((old_name, placement), (new_name, new_placement)) in enumerate(zip(old_draws, new_draws, strict=True)):
        assert placement == new_placement and counts[old_name] == 1
        original, recolored = old_images[old_name], new_images[new_name]
        assert all(original[key] == recolored[key] for key in IMAGE_FIELDS)
        assert original.get_data() == images[old_name].get_data()
        if index < HEATMAP_TILES:
            images[old_name] = new_images.raw_get(new_name).clone(writer)
        else:
            assert original.get_data() == recolored.get_data()


def replace_scale_labels(page):
    content = page.get_contents().get_data()
    pdfmetrics.registerFont(TTFont("FigureTick", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    center_offset = pdfmetrics.stringWidth(".5", "FigureTick", 7.6) / 2
    for label in (rb"\0032", rb"\0532"):
        tick = re.compile(
            rb"(1 0 0 1 )([\d.]+)( 545\.3916 Tm\n/F3\+0-2 7\.6 Tf\n9\.12 TL\n\()"
            + re.escape(label) + rb"\\0565(\) Tj)"
        )

        def recenter(match):
            x = f"{float(match[2]) + center_offset:.6f}".encode()
            return match[1] + x + match[3] + label + match[4]

        content, matches = tick.subn(recenter, content)
        assert matches == 1

    # The gallery scale is outside the visible crop. Update its embedded tick
    # text as well so PDF text extraction agrees with the visible scale.
    for label in (rb"\0552", b"2"):
        old = b"(" + label + rb"\0565) Tj"
        assert content.count(old) == 1
        content = content.replace(old, b"(" + label + b") Tj", 1)
    stream = DecodedStreamObject()
    stream.set_data(content)
    page.replace_contents(stream.flate_encode())


def main():
    writer = PdfWriter(clone_from=ARCHIVED_FIGURE)
    page = writer.pages[0]
    replace_heatmap_images(writer, page, PdfReader(ARCHIVE).pages[0], PdfReader(UPDATE).pages[0])
    replace_scale_labels(page)
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    writer.write(OUTPUT)


if __name__ == "__main__":
    main()
