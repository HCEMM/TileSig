"""Locate shared OncoPrint genes on the existing 1A TCGA BlockMean raster."""

from io import BytesIO
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from annotate_figure1a import BODY_LEFT, BODY_WIDTH, ORDERS, PREPARED, archive_geometry
from render_figure1a_tcga import ordered_tcga, prepared_blocks


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "manuscript_figure_1_crossnn_2026-11-27/final_figure"))
from render_figure1 import DATA, GENE_FILE, LABELS_PER_ROLE, ROLE_STRIP_COLORS


SOURCE = HERE / "Figure_1_Arial_oncoprint_top_labels.pdf"
OUTPUT = HERE / "Figure_1_Arial_shared_driver_genes.pdf"
FONT = "ArialTCGADriverGenes"
FONT_SIZE = 7.6
ONCOPRINT_SHIFT = 7


def make_label_space(page):
    """Translate the existing 1B PDF layers together to open a lane for 1A labels."""
    data = page.get_contents().get_data()

    def at(anchor):
        if data.count(anchor) != 1:
            raise ValueError(f"Expected one Figure 1 placement for {anchor!r}")
        return data.index(anchor)

    header = (at(b"0.090196 0.207843 0.309804 rg\nBT\n1 0 0 1 396.8504 926.9291 Tm"),
              at(b"0.090196 0.207843 0.309804 rg\nBT\n1 0 0 1 27.30352 860.2211 Tm"))
    top = (at(b"0.294118 0.847059 0.572549 rg\nn\n453.5433 866.9764 2.916744 4.110236 re"),
           at(b"0.090196 0.207843 0.309804 rg\nBT\n1 0 0 1 45.35433 567.7853 Tm"))
    body_start = at(b"q\n0.99999991 0.0 0.0 0.99999997 429.448819 576.244026 cm\n"
                    b"24.0944903 5.71451504 311.811051 282.608396 re")
    depth = 0
    for token in re.finditer(rb"^(q|Q)$", data[body_start:], re.MULTILINE):
        depth += 1 if token[0] == b"q" else -1
        if depth == 0:
            body = (body_start, body_start + token.end() + 1)
            break
    else:
        raise ValueError("The OncoPrint PDF layer is incomplete")
    overlay = (at(b"q\n0.0 0.0 884.4094 952.4409 re\nW\nn\n1 0 0 1 0 0 cm\n"
                  b"0.090196 0.207843 0.309804 rg\nBT\n1 0 0 1 776.6929 892.9134 Tm"), len(data))
    text_counts = [data[start:end].count(b" Tj\n") for start, end in (header, top, body, overlay)]
    assert text_counts == [3, 33, 0, 80], text_counts
    assert data[body[0]:body[1]].count(b" Do\n") == 66

    translate = f"q\n1 0 0 1 {ONCOPRINT_SHIFT * mm:.10f} 0 cm\n".encode("ascii")
    pieces, cursor = [], 0
    for start, end in (header, top, body, overlay):
        assert cursor < start < end
        pieces.extend((data[cursor:start], translate, data[start:end], b"\nQ\n"))
        cursor = end
    stream = DecodedStreamObject()
    stream.set_data(b"".join(pieces))
    page.replace_contents(stream.flate_encode())
    right = float(page.mediabox.right) + ONCOPRINT_SHIFT * mm
    for box in (page.mediabox, page.cropbox):
        box.upper_right = (right, float(box.top))


def shared_genes():
    oncoprint = pd.read_csv(DATA / GENE_FILE, sep="\t")
    highlighted = oncoprint.groupby("role", sort=False).head(LABELS_PER_ROLE)
    assert len(highlighted) == 2 * LABELS_PER_ROLE and highlighted["gene"].is_unique

    genes = pd.read_csv(PREPARED / "genes.tsv", sep="\t")
    assert genes["gene"].is_unique
    with np.load(ORDERS, allow_pickle=False) as saved:
        orders = (saved["tcga_row"], saved["tcga_column"])
    ordered_genes = genes.iloc[orders[0]].reset_index(drop=True)
    (panel,), _ = ordered_tcga.build()
    summary, verification = prepared_blocks(
        panel.matrix_path, panel.row_groups, panel.column_groups, panel.block_shape, orders,
    )
    assert verification["display_shape"] == [632, 656]
    _, _, _, labels, bands = archive_geometry()
    display_groups = summary.row_groups.to_numpy()
    np.testing.assert_array_equal(pd.unique(display_groups), labels)
    spans = dict(zip(labels, bands, strict=True))

    rows_by_gene = pd.Series(ordered_genes.index, index=ordered_genes["gene"])
    ends = [end for _, end in summary.row_bounds]
    marks, missing = [], []
    for gene, role in highlighted[["gene", "role"]].itertuples(index=False, name=None):
        if gene not in rows_by_gene:
            missing.append(gene)
            continue
        row = rows_by_gene[gene]
        block = np.searchsorted(ends, row, side="right")
        start, stop = summary.row_bounds[block]
        group = ordered_genes.at[row, "gene_leiden"]
        in_group = np.flatnonzero(display_groups == group)
        top, height = spans[group]
        assert start <= row < stop and block in in_group
        center = top + height * (block - in_group[0] + .5) / len(in_group)
        marks.append((gene, role, center))
    return sorted(marks, key=lambda mark: mark[2]), missing


def add_marks(page, marks):
    width, height = map(float, (page.mediabox.width, page.mediabox.height))
    pdfmetrics.registerFont(TTFont(FONT, "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf"))
    overlay = BytesIO()
    canvas = Canvas(overlay, pagesize=(width, height), initialFontName=FONT, invariant=1)
    canvas.setFont(FONT, FONT_SIZE)
    edge = BODY_LEFT + BODY_WIDTH
    for gene, role, y in marks:
        color = HexColor(ROLE_STRIP_COLORS[role])
        canvas.setStrokeColor(color)
        canvas.setFillColor(color)
        canvas.setLineCap(1)
        canvas.setLineWidth(.55)
        canvas.line((edge - .28) * mm, height - y * mm, (edge + 3.28) * mm, height - y * mm)
        x = edge + 3.8
        assert x + pdfmetrics.stringWidth(gene, FONT, FONT_SIZE) / mm < 145.0
        canvas.drawString(x * mm, height - (y + .89) * mm, gene)
    canvas.save()
    page.merge_page(PdfReader(overlay).pages[0])


def main():
    marks, missing = shared_genes()
    assert {gene for gene, _, _ in marks} == {"FLT3", "IDH1", "EGFR", "FAT1"}
    assert len(marks) + len(missing) == 2 * LABELS_PER_ROLE
    writer = PdfWriter(clone_from=SOURCE)
    page = writer.pages[0]
    make_label_space(page)
    add_marks(page, marks)
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    writer.write(OUTPUT)
    for gene, _, y in marks:
        print(f"{gene}: {y:.6f} mm from the top edge")
    print("Outside the displayed gene selection:", ", ".join(missing))


if __name__ == "__main__":
    main()
