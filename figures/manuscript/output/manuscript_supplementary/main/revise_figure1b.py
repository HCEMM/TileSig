"""Replace the OncoPrint in the curated Figure 1 with the aligned-height panel."""

import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import pandas as pd
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.lib.units import mm

from annotate_figure1a import archive_geometry
from measure_loaded_png import HERE

sys.path.insert(0, str(HERE.parent))
from arial_pdf import use_arial
from render_figure1 import (
    COUNTS_FILE, DATA, GALLERY, LABELS_PER_ROLE, PREVALENCE_MUTATION_COLORS,
    aligned_oncoprint_box, annotations, draw_mutation_legend, draw_prevalence,
    make_oncoprint, native_tile, paint_tile,
)


SOURCE = HERE / "Figure_1_TCGA_annotated_loaded_png.pdf"
OUTPUT = HERE / "Figure_1_Arial_oncoprint_top_labels.pdf"
ONCOPRINT_RECEIPT = HERE / "loaded_png_measurements_oncoprint.json"
OLD_BODY = (
    b"q\n0.99999999 0.0 0.0 1.0000001 445.03937 507.105786 cm\n"
    b"8.50393712 5.96507988 311.811028 351.496029 re\nW\nn\n"
)
OLD_PREVALENCE = b"(Prevalence \\050\\045\\051) Tj"
OLD_FOOTNOTE = b"(\\052 NOTCH1 has context\\055dependent driver roles\\056) Tj\nT*\nET\n"
OLD_TIMING = re.compile(
    rb"BT\n[^\n]+ Tm\n[^\n]+ Tf\n[^\n]+ TL\n\(To PNG 8\\05679 s \\001 Peak RSS 350 MiB\) Tj\nT\*\nET\n"
)


def unique_offset(content, anchor):
    if content.count(anchor) != 1:
        raise ValueError(f"The Figure 1 source changed at {anchor!r}")
    return content.index(anchor)


def remove_old_oncoprint(page):
    data = page.get_contents().get_data()
    start = unique_offset(data, OLD_BODY)
    depth = 0
    for match in re.finditer(rb"^(q|Q)$", data[start:], re.MULTILINE):
        depth += 1 if match[0] == b"q" else -1
        if depth == 0:
            body_end = start + match.end() + 1
            break
    else:
        raise ValueError("The original OncoPrint body has no closing graphics operator")
    body = data[start:body_end]
    assert body.count(b" Do\n") == 66 and body.count(b" re\n") == 21513
    assert body_end < unique_offset(data, OLD_PREVALENCE)
    heading = data.rindex(b"0.090196 0.207843 0.309804 rg\nBT\n", body_end, data.index(OLD_PREVALENCE))
    annotations_end = unique_offset(data, OLD_FOOTNOTE) + len(OLD_FOOTNOTE)
    old_labels = data[heading:annotations_end]
    assert old_labels.count(b" Tj\n") == 108
    assert b"(PIK3CA) Tj" in old_labels and b"(In\\055frame indel) Tj" in old_labels
    edited, count = OLD_TIMING.subn(b"", data[:start] + data[body_end:heading] + data[annotations_end:])
    assert count == 1
    stream = DecodedStreamObject()
    stream.set_data(edited)
    page.replace_contents(stream.flate_encode())


def main():
    cv2.setNumThreads(2)
    measurement = json.loads(ONCOPRINT_RECEIPT.read_text(encoding="utf-8"))
    assert set(measurement["panels"]) == {"1B"} and measurement["repeats"] == 3
    result = measurement["panels"]["1B"]
    time_label = f"To PNG {result['loaded_to_png_s']:.2f} s · Peak RSS {result['peak_rss_mib']:.0f} MiB"
    writer = PdfWriter(clone_from=SOURCE)
    page = writer.pages[0]
    remove_old_oncoprint(page)
    width, height = map(float, (page.mediabox.width, page.mediabox.height))

    target = aligned_oncoprint_box()
    _, _, _, _, rna_spans = archive_geometry()
    assert np.isclose(target.y, rna_spans[0][0], atol=1e-8)
    assert np.isclose(target.y + target.h, sum(rna_spans[-1]), atol=1e-8)
    plot, genes, samples = make_oncoprint(target, prevalence=True)
    counts = pd.read_table(DATA / COUNTS_FILE, index_col=0)
    palette = json.loads((GALLERY / "provenance.json").read_text(encoding="utf-8"))
    colors = palette["categorical_palettes"]["Tumour type"]

    with TemporaryDirectory(prefix="tilesig-oncoprint-aligned-") as directory:
        tile = native_tile(plot, Path(directory) / "oncoprint.pdf")
        np.testing.assert_array_equal(plot.row_names, genes["gene"])
        np.testing.assert_array_equal(plot.col_names, samples["patient_barcode"])
        paint_tile(page, tile, target, height / mm)

        canvas, overlay, text, rect, *_ = annotations(height / mm, width / mm)
        draw_prevalence(plot, target, genes, counts, colors, canvas, height / mm, text, rect)
        draw_mutation_legend(target, PREVALENCE_MUTATION_COLORS, width / mm, text, rect)
        text(time_label, 305, 14, 7.5, align="right", color="#49606D")
        canvas.save()
        page.merge_page(PdfReader(overlay).pages[0])
        new_labels = genes.groupby("role", sort=False).head(LABELS_PER_ROLE)["gene"].to_list()
        page_text = page.extract_text()
        symbols = set(re.findall(r"\b[A-Z][A-Z0-9]+\b", page_text))
        assert set(new_labels) <= symbols, sorted(set(new_labels) - symbols)
        hidden = set(genes["gene"]).difference(new_labels).intersection(symbols)
        assert not hidden, sorted(hidden)
        assert page_text.count(time_label) == 1
        use_arial(writer)
        writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
        writer.write(OUTPUT)
    print(f"{OUTPUT}: {len(genes)} rows, {len(new_labels)} labels, {target.h:.6f} mm body height")


if __name__ == "__main__":
    main()
