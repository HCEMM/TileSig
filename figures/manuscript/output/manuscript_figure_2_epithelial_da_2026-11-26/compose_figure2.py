"""Assemble the fetal-lung figure with panels A and B above panel C."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import FloatObject, TextStringObject


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "manuscript_figure_2_fetal_cell_families_2026-11-26"
AB_PDF = OLD / "single_page/figure2_family_contrast.pdf"
C_PDF = HERE / "figure2C_epithelial_ATAC_absolute.pdf"
DEST = HERE / "figure2_ABC_epithelial.pdf"
GARNET_DEST = HERE / "figure2_ABC_epithelial_garnet.pdf"
WIDER_A_DEST = HERE / "figure2_ABC_epithelial_garnet_wider_A.pdf"
MM = 72 / 25.4
ROW_GAP = 3.0 * MM


def relabel_upper_row(page):
    # Match the approved PDF's heading text and its horizontal position in mm.
    replacements = {
        (18.3, "RNA-seq"): (18.3, "RNA-seq and GeneScore"),
        (18.3, "71,752 cells"): (12.0, "RNA-seq, 71,752 cells"),
        (60.0, "B"): (60.0, ""),
        (66.3, "GeneScore"): (66.3, ""),
        (66.3, "100,940 cells"): (60.0, "GeneScore, 100,940 cells"),
        (121.0, "C"): (121.0, "B"),
    }
    contents = page.get_contents()
    text_matrix = None
    applied = set()
    for operands, operator in contents.operations:
        if operator == b"Tm":
            text_matrix = operands
        if operator == b"ET":
            text_matrix = None
        if operator == b"Tj" and text_matrix is not None:
            key = (round(float(text_matrix[4]) / MM, 1), str(operands[0]))
            if key in replacements:
                assert key not in applied, key
                left, label = replacements[key]
                text_matrix[4] = FloatObject(left * MM)
                operands[0] = TextStringObject(label)
                applied.add(key)
    assert applied == replacements.keys(), replacements.keys() - applied
    page.replace_contents(contents)


def paint_legend(canvas, legend, x, top, page_height, *, center=False, ramp_only=False):
    """Draw TileSig's measured legend on the manuscript's vector PDF canvas."""
    from tilesig.style import Appearance
    from tilesig.unicode_pdf import UnicodePdfSink

    dpi = 300
    appearance = Appearance(dpi)
    layout = legend._layout(appearance)
    sink = UnicodePdfSink(layout["width"], layout["height"], dpi, appearance.font_family)
    legend._draw(sink, 0, 0, appearance, layout)
    left, y = 0., 0.
    width = layout["width"]
    if ramp_only:
        ramp = layout["keys"][0]
        left, y, width = ramp["x"], ramp["y"], ramp["w"]
    width_mm = width * 25.4 / dpi
    if center:
        x -= width_mm / 2
    canvas.saveState()
    canvas.translate(x * MM, (page_height - top) * MM)
    canvas.scale(72 / dpi, 72 / dpi)
    canvas.translate(-left, y)
    for operation in sink._ops:
        if not ramp_only or operation[0] != "text":
            sink._draw_op(canvas, 0., operation)
    canvas.restoreState()
    return width_mm


def compose(upper_path, c_path, destination, temporary, *, relabel=True):
    upper_writer = PdfWriter(clone_from=upper_path)
    upper = upper_writer.pages[0]
    if relabel:
        relabel_upper_row(upper)
    panel_c = PdfReader(c_path).pages[0]
    upper_width = float(upper.mediabox.width)
    c_width = float(panel_c.mediabox.width)
    total_width = max(upper_width, c_width)
    lower_height = float(panel_c.mediabox.height)
    total_height = float(upper.mediabox.height) + ROW_GAP + lower_height

    writer = PdfWriter()
    page = writer.add_blank_page(width=total_width, height=total_height)
    page.merge_translated_page(upper, (total_width - upper_width) / 2, lower_height + ROW_GAP)
    page.merge_translated_page(panel_c, (total_width - c_width) / 2, 0)
    writer.add_metadata({"/Title": "Figure 2 | Fetal lung RNA-seq, GeneScore and epithelial ATAC"})
    staged = temporary / destination.name
    writer.write(staged)
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "300",
                    str(staged), str(staged.with_suffix(""))], check=True)
    staged.replace(destination)
    staged.with_suffix(".png").replace(destination.with_suffix(".png"))


def main(*, garnet=False, wider_a=False):
    with tempfile.TemporaryDirectory(dir=HERE, prefix=".figure2-") as directory:
        temporary = Path(directory)
        if garnet or wider_a:
            from render_panel_c import main as render_epithelial

            sys.path.insert(0, str(AB_PDF.parent))
            from render_figure2 import main as render_families

            upper_path = temporary / "upper.pdf"
            c_path = temporary / "epithelial.pdf"
            render_families(contrast=True, pdf_path=upper_path, draw_legend=paint_legend, wider_a=wider_a)
            render_epithelial(absolute=True, pdf_path=c_path, draw_legend=paint_legend)
            compose(upper_path, c_path, WIDER_A_DEST if wider_a else GARNET_DEST, temporary, relabel=not wider_a)
        else:
            compose(AB_PDF, C_PDF, DEST, temporary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--garnet", action="store_true", help="Use Garnet for RNA and GeneScore and native legends.")
    parser.add_argument("--wider-a", action="store_true", help="Widen panel A and center GeneScore at zero.")
    args = parser.parse_args()
    main(garnet=args.garnet, wider_a=args.wider_a)
