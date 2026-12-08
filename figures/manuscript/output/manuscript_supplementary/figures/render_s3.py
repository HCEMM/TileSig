"""Collect the four approved benchmark plots in the Set1 palette."""

from io import BytesIO
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


OUT = Path(__file__).resolve().parent
SOURCE = OUT.parents[1] / "manuscript_figure_3_benchmark_2026-11-27" / "final_figure"
TITLE_FONT = "SupplementTitle"
TITLE_INK = "#202020"
PANELS = (
    ("A", "synthetic_scaling", "Synthetic PNG scaling"),
    ("B", "pdf_svg_export", "PDF and SVG export performance"),
    ("C", "real_data_packages", "Fetal lung RNA benchmark"),
    ("D", "real_data_ordering", "Saved and automatic split ordering"),
)
SET1 = {"blue": "#377EB8", "red": "#E41A1C", "green": "#4DAF4A", "orange": "#FF7F00"}
LABEL_INK = {"blue": "#1E5A87", "red": "#AB1116", "green": "#287326", "orange": "#984200"}
PACKAGE_COLORS = {"#552764": "blue", "#8356A8": "red", "#A681BD": "green"}
ORDER_COLORS = {"#785B94": "orange", "#552764": "blue"}
FIXED_COLORS = {
    "#2B1933": TITLE_INK,
    "#5A4B66": "#545454",
    "#E9E0F0": "#E7E7E7",
    "#B6A4C0": "#A6A6A6",
    "#CDBBD9": "#C1C1C1",
    "#65438C": LABEL_INK["red"],
    "#765482": LABEL_INK["green"],
}
RGB_OPERATOR = re.compile(rb"(?<!\S)([.\d]+)\s+([.\d]+)\s+([.\d]+)\s+(rg|RG)\b")
TEXT_START = re.compile(rb"\s+q\s+1 0 -?0 1 [-.\d]+ [-.\d]+ cm\s+BT\b")


def recolor_plot(operators, series):
    def replace(match):
        r, g, b, operator = match.groups()
        source = "#" + "".join(f"{round(float(part) * 255):02X}" for part in (r, g, b))
        if source in series:
            name = series[source]
            is_text = operator == b"rg" and TEXT_START.match(operators, match.end())
            target = LABEL_INK[name] if is_text else SET1[name]
        elif source in FIXED_COLORS:
            target = FIXED_COLORS[source]
        else:
            return match.group()
        channels = (int(target[i:i + 2], 16) / 255 for i in (1, 3, 5))
        return " ".join(f"{value:.10f}" for value in channels).encode("ascii") + b" " + operator

    return RGB_OPERATOR.sub(replace, operators)


def style_panel(page, old_title, new_title, series):
    positions = []

    def find_title(text, matrix, _text_matrix, _font, size):
        if text.strip() == old_title:
            positions.append((matrix[4], matrix[5], size))

    page.extract_text(visitor_text=find_title)
    if len(positions) != 1:
        raise ValueError(f"Expected one title position for {old_title!r}")

    width, height = float(page.mediabox.width), float(page.mediabox.height)
    x, y, font_size = positions[0]
    original = page.get_contents().get_data()
    anchor = f"1 0 -0 1 {x:.10f} {y:.10f} cm\nBT\n".encode("ascii")
    if original.count(anchor) != 1:
        raise ValueError(f"Expected one source title operator for {old_title!r}")
    start = original.index(anchor)
    end = original.index(b"\nET\n", start) + len(b"\nET\n")

    overlay = BytesIO()
    canvas = Canvas(overlay, pagesize=(width, height), invariant=1)
    canvas.setFillColor(HexColor(TITLE_INK))
    canvas.setFont(TITLE_FONT, font_size)
    canvas.drawString(x, y, new_title)
    canvas.save()
    overlay.seek(0)
    page.merge_page(PdfReader(overlay).pages[0])
    title = page["/Contents"][1].get_object().get_data()
    # Keep the archived plot geometry at its original numeric precision.
    plot = recolor_plot(original[:start] + original[end:], series)
    stream = DecodedStreamObject()
    stream.set_data(b"q\n" + plot + b"\nQ\n" + title)
    page.replace_contents(stream.flate_encode())


def main():
    pdfmetrics.registerFont(TTFont(
        TITLE_FONT, "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf",
    ))
    destination = OUT / "S3_benchmark_plots.pdf"
    with PdfWriter() as writer:
        writer.add_metadata({"/Title": "Supplementary Figure S3 | Benchmark plots"})
        for index, (letter, stem, topic) in enumerate(PANELS, start=1):
            with (SOURCE / f"{stem}.pdf").open("rb") as source:
                page = writer.add_page(PdfReader(source).pages[0])
                new_title = f"Figure S3{letter} | {topic}"
                series = ORDER_COLORS if stem == "real_data_ordering" else PACKAGE_COLORS
                style_panel(page, f"Figure S{index} | {topic}", new_title, series)
                writer.add_outline_item(new_title, index - 1)
        writer.write(destination)

    for index, (letter, stem, _) in enumerate(PANELS, start=1):
        subprocess.run(
            ["pdftoppm", "-f", str(index), "-l", str(index), "-singlefile", "-png",
             "-r", "300", str(destination), str(OUT / f"S3{letter}_{stem}")],
            check=True,
        )


if __name__ == "__main__":
    main()
