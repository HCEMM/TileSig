"""Assemble the TileSig manuscript figures and supplementary PDF from their final exports."""

from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter

from arial_pdf import use_arial


HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"
TABLES = HERE / "tables"
MAIN = (
    (HERE / "main/Graphical_abstract_Arial.pdf", "Graphical abstract | TileSig"),
    (HERE / "main/Figure_1_Arial_compact.pdf", "Figure 1 | TCGA expression, OncoPrint and CrossNN"),
    (HERE / "main/Figure_2_Arial_compact.pdf",
     "Figure 2 | Fetal lung multiome and epithelial ATAC"),
    (HERE / "main/Figure_3_benchmark_table.pdf", "Figure 3 | Heatmap benchmark table"),
)
S3_BOOKMARKS = (
    "Figure S3A | Synthetic PNG scaling",
    "Figure S3B | PDF and SVG export performance",
    "Figure S3C | Fetal lung RNA benchmark",
    "Figure S3D | Real-data ordering",
)
TABLE_BOOKMARKS = (
    "Table S1 | Synthetic PNG benchmark",
    "Table S2 | PDF and SVG export measurements",
    "Table S3 | Fetal lung RNA benchmark",
    "Table S4 | Real-data ordering measurements",
)


def append_group(book, path, title, page_titles):
    source = PdfReader(path)
    if len(source.pages) != len(page_titles):
        raise ValueError(f"Unexpected page count in {path}")
    start = len(book.pages)
    book.append(source, import_outline=False)
    group = book.add_outline_item(title, start)
    for offset, page_title in enumerate(page_titles):
        if page_title:
            book.add_outline_item(page_title, start + offset, parent=group)


def append_supplement(book):
    append_group(book, FIGURES / "S1_capper_heatmap_measured.pdf", "Figure S1 | Capper et al. methylation", (None,))
    append_group(book, FIGURES / "S2_nsclc_multiome_garnet_measured.pdf", "Figure S2 | NSCLC multiome",
                 (None,))
    append_group(book, FIGURES / "S3_benchmark_plots.pdf", "Figure S3 | Detailed heatmap benchmarks",
                 S3_BOOKMARKS)
    append_group(book, TABLES / "Supplementary_Tables_S1-S4.pdf", "Supplementary Tables S1–S4",
                 TABLE_BOOKMARKS)


def main():
    supplement = HERE / "TileSig_supplementary_figures_and_tables.pdf"
    manuscript = HERE.parent / "pdf" / "TileSig_manuscript_compact_2026-12-01.pdf"
    with TemporaryDirectory(dir=HERE, prefix=".assemble-") as folder:
        staged_supplement = Path(folder) / supplement.name
        staged_manuscript = Path(folder) / manuscript.name
        with PdfWriter() as book:
            append_supplement(book)
            use_arial(book)
            book.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
            book.add_metadata({"/Title": "TileSig supplementary figures and tables"})
            book.write(staged_supplement)

        with PdfWriter() as book:
            for path, title in MAIN:
                append_group(book, path, title, (None,))
            book.append(staged_supplement, outline_item="Supplementary figures and tables")
            use_arial(book)
            book.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
            book.add_metadata({"/Title": "TileSig | Graphical abstract, main figures and supplementary material"})
            book.write(staged_manuscript)

        staged_supplement.replace(supplement)
        staged_manuscript.replace(manuscript)


if __name__ == "__main__":
    main()
