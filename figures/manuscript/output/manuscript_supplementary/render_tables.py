"""Publish the approved main benchmark table and restyle its four detail tables."""

from pathlib import Path
import re
from shutil import copyfile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "manuscript_figure_3_benchmark_2026-11-27" / "final_figure"
TABLES = (
    ("table_synthetic.pdf", "Synthetic PNG benchmark"),
    ("table_pdf_svg.pdf", "PDF and SVG export measurements"),
    ("table_real_packages.pdf", "Fetal lung RNA benchmark"),
    ("table_real_ordering.pdf", "Real-data ordering measurements"),
)


def rgb(hex_color):
    return b" ".join(f"{int(hex_color[i:i + 2], 16) / 255:.6f}".encode() for i in (0, 2, 4))


EGGPLANT = rgb("39264C")
WHITE = rgb("FFFFFF")
COLORS = {
    "2B1933": rgb("251E2C"),
    "5A4B66": rgb("51465B"),
    "552764": EGGPLANT,
    "CDBBD9": rgb("D8CBE3"),
    "EFE7F7": rgb("F3EDF8"),
}


def color_key(components):
    return "".join(f"{round(float(component) * 255):02X}" for component in components)


def restyle_table(page):
    original_text = page.extract_text()
    lines = page.get_contents().get_data().splitlines(keepends=True)
    # The approved ReportLab layout draws rules immediately above the column
    # labels and below them. Use those coordinates for the header background.
    strokes = [(index, line.split()) for index, line in enumerate(lines) if line.endswith(b" l S\n")]
    (top, top_rule), (bottom, bottom_rule) = strokes[:2]
    left, upper, right = map(float, (top_rule[1], top_rule[2], top_rule[4]))
    lower = float(bottom_rule[2])
    assert sum(b" Tj " in line for line in lines[top + 1:bottom]) == 6
    themed = []
    for index, line in enumerate(lines):
        match = re.fullmatch(rb"([.\d]+) ([.\d]+) ([.\d]+) (rg|RG)\n", line)
        if match:
            *components, operator = match.groups()
            color = COLORS[color_key(components)]
            if operator == b"rg" and top < index < bottom:
                color = WHITE
            line = b" ".join((color, operator)) + b"\n"
        themed.append(line)
        if index == top:
            bounds = f"{left:.5f} {lower:.5f} {right - left:.5f} {upper - lower:.5f}".encode()
            themed.append(b"q\n" + EGGPLANT + b" rg\n" + bounds + b" re f\nQ\n")
    content = DecodedStreamObject()
    content.set_data(b"".join(themed))
    page.replace_contents(content)
    assert page.extract_text() == original_text


def main():
    (HERE / "main").mkdir(exist_ok=True)
    (HERE / "tables").mkdir(exist_ok=True)
    for suffix in ("pdf", "png"):
        copyfile(SOURCE / f"figure3.{suffix}", HERE / "main" / f"Figure_3_benchmark_table.{suffix}")
    with PdfWriter() as combined:
        for number, (filename, title) in enumerate(TABLES, 1):
            path = HERE / "tables" / f"Table_S{number}_{filename.removeprefix('table_')}"
            with PdfWriter() as writer:
                page = writer.add_page(PdfReader(SOURCE / filename).pages[0])
                restyle_table(page)
                writer.add_metadata({"/Title": f"Table S{number} | {title}"})
                writer.write(path)
            combined.append(path, outline_item=f"Table S{number} | {title}")
        combined.add_metadata({"/Title": "TileSig supplementary benchmark tables"})
        combined.write(HERE / "tables" / "Supplementary_Tables_S1-S4.pdf")


if __name__ == "__main__":
    main()
