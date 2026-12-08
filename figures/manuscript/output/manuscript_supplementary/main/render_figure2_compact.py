"""Compact the approved Figure 2 composition and benchmark its shorter heatmaps."""

import argparse
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile
from unittest.mock import patch

from measure_loaded_png import HERE, PANELS, THREADS, measure


SOURCE = HERE / "Figure_2_panel_A_labels_loaded_png.pdf"
OUTPUT = HERE / "Figure_2_Arial_compact.pdf"
RECEIPT = HERE / "loaded_png_measurements_figure2_compact.json"
UPPER_BODY_MM = 45.0
LOWER_BODY_MM = 42.0
COMPACT_PANELS = ("2A", "2B", "2C")


def measure_worker(panel, directory):
    import render_figure2 as upper
    import render_panel_c as lower

    # Render the shorter heatmap bodies through the same scientific pipeline
    # and PNG sinks. The finished PDF retains the exact approved image pixels.
    with patch.object(upper, "BODY_HEIGHT", UPPER_BODY_MM), patch.object(lower, "BODY_HEIGHT", LOWER_BODY_MM):
        measure(panel, directory)


def benchmark(repeats):
    env = dict(os.environ, OPENBLAS_NUM_THREADS=str(THREADS), OMP_NUM_THREADS=str(THREADS),
               MKL_NUM_THREADS=str(THREADS), MPLBACKEND="Agg")
    results = {}
    for panel in COMPACT_PANELS:
        runs = []
        for repeat in range(repeats):
            with tempfile.TemporaryDirectory(prefix="tilesig-figure2-compact-") as directory:
                subprocess.run([sys.executable, __file__, "--worker", panel, directory],
                               env=env, timeout=240, check=True)
                result = json.loads((Path(directory) / "result.json").read_text())
                runs.append(result)
                print(f"{panel} {repeat + 1}/{repeats}: {result['loaded_to_png_s']:.3f} s, "
                      f"{result['peak_rss_mib']:.0f} MiB", flush=True)
        results[panel] = dict(
            heatmaps=PANELS[panel], runs=runs,
            loaded_to_png_s=median(run["loaded_to_png_s"] for run in runs),
            peak_rss_mib=median(run["peak_rss_mib"] for run in runs),
        )
    receipt = dict(
        timing="From loaded in-memory matrices and metadata to closing every PNG heatmap in the panel. "
               "Includes preparation, supplied orders, BlockMean, rendering and encoding. "
               "PDF page composition, line overlays and output verification are outside the timer.",
        memory="Per-process peak RSS; median over fresh worker processes.",
        requested_threads=THREADS, repeats=repeats,
        heatmap_body_height_mm={"2A": UPPER_BODY_MM, "2B": UPPER_BODY_MM, "2C": LOWER_BODY_MM},
        panels=results,
    )
    staged = RECEIPT.with_suffix(".tmp")
    staged.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    staged.replace(RECEIPT)



# Source y coordinates in mm, measured from the bottom. Compress the two
# heatmap bodies, profile plots, and inter-panel gap. Keep text glyphs and
# the white space needed for axes and labels at the approved scale.
COMPRESS = (
    (19.5, 91.5, LOWER_BODY_MM),
    (94.3, 111.0, 11.4),
    (142.0, 145.0, 2.0),
    (170.0, 252.5, UPPER_BODY_MM),
    (254.4, 272.8, 12.4),
)
TIMING_BASELINES = {
    "2A": (53.07876, 422.9291),
    "2B": (427.8189, 410.4567),
    "2C": (475.3701, 11.05509),
}


def compose_matrix(outer, inner):
    a, b, c, d, x, y = outer
    na, nb, nc, nd, nx, ny = inner
    return (a * na + c * nb, b * na + d * nb, a * nc + c * nd, b * nc + d * nd,
            a * nx + c * ny + x, b * nx + d * ny + y)


def compact_y(y):
    from reportlab.lib.units import mm

    old = y / mm
    saved = sum(min(max(old - start, 0), end - start) * (1 - new / (end - start))
                for start, end, new in COMPRESS)
    return y - saved * mm


def relocate_point(x, y, matrix):
    a, b, c, d, _, offset = matrix
    position = b * x + d * y + offset
    change = compact_y(position) - position
    determinant = a * d - b * c
    return x - c * change / determinant, y + a * change / determinant


def remap_content(page):
    from pypdf.generic import DecodedStreamObject, FloatObject

    content = page.get_contents()
    original = content.operations
    converted = []
    stack = []
    matrix = origin = (1, 0, 0, 1, 0, 0)
    timings = []
    images = 0
    module_anchors = []
    epithelial_axis = None

    def numbers(values):
        return [FloatObject(value) for value in values]

    for index, (operands, operator) in enumerate(original):
        if operator == b"q":
            stack.append(matrix)
        elif operator == b"Q":
            matrix = stack.pop()
        elif operator == b"cm":
            origin = matrix
            matrix = compose_matrix(origin, tuple(map(float, operands)))
        elif operator == b"Do":
            # The archived heatmaps are independent Image XObjects. Shorten
            # their drawn rectangles and keep each pixel and color intact.
            assert converted[-1][1] == b"cm" and original[index + 1][1] == b"Q"
            _, b, c, height, _, bottom = matrix
            assert b == c == 0 and height > 0 and origin[3] > 0
            aa, bb, cc, dd, x, y = map(float, converted[-1][0])
            resized = compact_y(bottom + height) - compact_y(bottom)
            converted[-1] = (numbers((aa, bb, cc, dd * resized / height, x,
                                      y + (compact_y(bottom) - bottom) / origin[3])), b"cm")
            images += 1
        elif operator in (b"m", b"l"):
            operands = numbers(relocate_point(*map(float, operands), matrix))
        elif operator == b"re":
            x, y, width, height = map(float, operands)
            assert matrix[1] == matrix[2] == 0
            _, end = relocate_point(x, y + height, matrix)
            _, start = relocate_point(x, y, matrix)
            operands = numbers((x, start, width, end - start))
        elif operator == b"Tm":
            # Move the anchor. Preserve the font's aspect ratio and size.
            text_origin = compose_matrix(matrix, tuple(map(float, operands)))
            operands = list(operands[:4]) + numbers(relocate_point(*map(float, operands[4:]), matrix))
        elif operator == b"Tj":
            label = str(operands[0])
            if label.startswith("To PNG "):
                timings.append(label)
                continue
            if re.fullmatch(r"L\d+", label):
                from reportlab.lib.units import mm

                module_anchors.append((label, compact_y(text_origin[-1] + .95 * mm)))
                continue
            if label == "Peaks grouped by strongest fitted subtype":
                epithelial_axis = (text_origin[-2], compact_y(matrix[-1]))
                continue
        converted.append((operands, operator))

    assert not stack and len(timings) == len(COMPACT_PANELS) and images == 34
    assert len(module_anchors) == 12 and epithelial_axis is not None
    content.operations = converted
    stream = DecodedStreamObject()
    stream.set_data(content.get_data())
    page.replace_contents(stream.flate_encode())
    return module_anchors, epithelial_axis


def draw_row_labels(canvas, module_anchors, epithelial_axis):
    import numpy as np
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from scipy.optimize import isotonic_regression

    ordered = sorted(module_anchors, key=lambda mark: mark[1])
    origins = np.array([position for _, position in ordered])
    offsets = 8.7 * np.arange(len(ordered))
    low, high = compact_y(170 * mm) + 2.4, compact_y(252.5 * mm) - 2.4
    fitted = isotonic_regression(origins - offsets).x
    centers = np.clip(fitted, low, high - offsets[-1]) + offsets

    canvas.setFont("CompactArial", 7.5)
    canvas.setFillColor(HexColor("#4A5A67"))
    canvas.setStrokeColor(HexColor("#8D9AAA"))
    canvas.setLineWidth(.38)
    for (name, origin), center in zip(ordered, centers, strict=True):
        canvas.drawRightString(34.6, center - 2.0, name)
        canvas.line(35.9, center, 39.5, origin)

    canvas.saveState()
    canvas.translate(*epithelial_axis)
    canvas.rotate(90)
    label = "Peaks by strongest fitted subtype"
    width = pdfmetrics.stringWidth(label, "CompactArial", 7.5)
    canvas.setFont("CompactArial", 7.5 * min(1., (LOWER_BODY_MM - 2.) * mm / width))
    canvas.drawCentredString(0, 0, label)
    canvas.restoreState()


def render_compact():
    from io import BytesIO

    from pypdf import PdfReader, PdfWriter
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas

    sys.path.insert(0, str(HERE.parent))
    from arial_pdf import use_arial

    results = json.loads(RECEIPT.read_text(encoding="utf-8"))["panels"]
    writer = PdfWriter(clone_from=SOURCE)
    page = writer.pages[0]
    width, height = map(float, (page.mediabox.width, page.mediabox.height))
    assert abs(height / mm - 308.0) < .001

    module_anchors, epithelial_axis = remap_content(page)
    height = compact_y(height)
    page.mediabox.upper_right = (width, height)
    page.cropbox.upper_right = (width, height)
    pdfmetrics.registerFont(TTFont("CompactArial", "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf"))
    overlay = BytesIO()
    canvas = Canvas(overlay, pagesize=(width, height), invariant=1, initialFontName="CompactArial")
    draw_row_labels(canvas, module_anchors, epithelial_axis)
    canvas.setFont("CompactArial", 7.5)
    canvas.setFillColor(HexColor("#49606D"))
    labels = []
    for panel, (x, y) in TIMING_BASELINES.items():
        result = results[panel]
        prefix = "Both heatmaps to PNG" if panel == "2A" else "To PNG"
        label = f"{prefix} {result['loaded_to_png_s']:.2f} s · Peak RSS {result['peak_rss_mib']:.0f} MiB"
        canvas.drawString(x, compact_y(y), label)
        labels.append(label)
    canvas.save()
    page.merge_page(PdfReader(overlay).pages[0])
    use_arial(writer)
    writer.add_metadata({"/Title": "Figure 2 | Compact fetal-lung multiome and epithelial ATAC"})
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)

    stage = OUTPUT.with_suffix(".tmp.pdf")
    writer.write(stage)
    check = PdfReader(stage)
    after = check.pages[0].extract_text()
    assert len(check.pages) == 1 and all(label in after for label in labels)
    assert all(text in after for text in (
        "RNA-seq and GeneScore", "ATAC differences between families", "Epithelial chromatin accessibility",
    ))
    preview = OUTPUT.with_suffix("")
    subprocess.run(["pdftoppm", "-png", "-r", "180", "-singlefile", str(stage), str(preview)], check=True)
    stage.replace(OUTPUT)
    print(f"Rendered compact Figure 2 at {width / mm:.1f}×{height / mm:.1f} mm")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", help="Refresh timings of the compact native PNG renders.")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        panel, directory = args.worker
        measure_worker(panel, Path(directory))
    elif args.measure:
        if args.repeats < 1:
            parser.error("--repeats must be positive")
        benchmark(args.repeats)
    else:
        render_compact()


if __name__ == "__main__":
    cli()
