"""Check coordinate selection, complete track alignment and the exported atlas."""

import json
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
import pandas as pd
from PIL import Image

from profile_data import BASE, BIN_WIDTH, DATA, EXISTING_PAIR, GALLERY_PERMUTATIONS, gallery_order, sha256, write_json


def verify_coordinates():
    src = json.loads((DATA / "coordinates_receipt.json").read_text())
    anchors = pd.read_csv(DATA / "gene_anchors.tsv", sep="\t")
    genes, ordered_cells = gallery_order()
    assert len(anchors) == 9820 and anchors.gene.is_unique
    assert anchors.gene.tolist() == genes.gene.tolist()
    assert anchors.module.tolist() == genes.gene_Leiden.tolist()
    assert anchors.module.drop_duplicates().tolist() == src["modules"]
    assert sha256(GALLERY_PERMUTATIONS) == src["gallery_permutations_sha256"]
    assert sha256(EXISTING_PAIR) == src["existing_pair_sha256"]

    start = np.where(anchors.strand == "+", anchors.tss_0based - 2000, anchors.tss_0based - 199)
    end = np.where(anchors.strand == "+", anchors.tss_0based + 200, anchors.tss_0based + 2001)
    np.testing.assert_array_equal(anchors.promoter_start, np.maximum(0, start))
    np.testing.assert_array_equal(anchors.promoter_end, np.minimum(anchors.chromosome_length, end))
    peaks = pd.read_csv(DATA / "merged_promoter_peaks.bed", sep="\t", header=None, names=[
        "chrom", "start", "end", "peak_records", "bed_files",
    ])
    assert (peaks.end > peaks.start).all() and peaks.bed_files.between(1, src["bed_files"]).all()
    by_chrom = {}
    for chrom, chr_peaks in peaks.groupby("chrom", sort=False):
        starts, ends = chr_peaks.start.to_numpy(), chr_peaks.end.to_numpy()
        assert (starts[1:] >= ends[:-1]).all()
        by_chrom[chrom] = starts, ends
    for row in anchors.itertuples(index=False):
        starts, ends = by_chrom[row.chrom]
        first = np.searchsorted(ends, row.promoter_start, side="right")
        stop = np.searchsorted(starts, row.promoter_end, side="left")
        if first == stop:
            assert row.status == "no_promoter_peak"
            continue
        candidates = []
        for left, right in zip(starts[first:stop], ends[first:stop], strict=True):
            overlap = min(right, row.promoter_end) - max(left, row.promoter_start)
            midpoint = (left + right) // 2
            candidates.append((-overlap, abs(midpoint - row.tss_0based), left, right))
        negative_overlap, _, left, right = min(candidates)
        assert (row.peak_start, row.peak_end, row.overlap_bp) == (left, right, -negative_overlap)
        assert row.peak_midpoint == (left + right) // 2
        assert row.window_start == row.peak_midpoint - 2500
        assert row.window_end == row.peak_midpoint + 2500
        if row.status == "selected":
            assert row.window_start >= 0 and row.window_end <= row.chromosome_length
            assert row.window_start < row.promoter_end and row.window_end > row.promoter_start
        else:
            assert row.status == "window_outside_reference"
    return anchors, ordered_cells


def verify_tracks(anchors, ordered_cells):
    rows = pd.read_csv(DATA / "signal_rows.tsv", sep="\t")
    support = anchors.loc[anchors.status.eq("selected")]
    assert rows.gene.tolist() == support.gene.tolist()
    assert rows.module.tolist() == support.module.tolist()
    tracks = pd.read_csv(DATA / "track_manifest.tsv", sep="\t")
    assert len(tracks) == 66 and tracks.cell_type.is_unique
    assert tracks.cell_type.tolist() == pd.unique(ordered_cells.cell_type).tolist()
    assert tracks.cells.sum() == len(ordered_cells) == 100940
    receipts = pd.read_csv(DATA / "signal_receipts.tsv", sep="\t")
    assert receipts.cell_type.tolist() == tracks.cell_type.tolist()
    assert receipts.anchor_sha256.eq(sha256(DATA / "signal_windows.bed")).all()
    assert receipts.checked_windows.sum() == 66 * 13
    common = np.ones(len(rows), dtype=bool)
    finite_count = 0
    for record in receipts.itertuples(index=False):
        with np.load(DATA / "tracks" / record.matrix, allow_pickle=False) as z:
            signal, coverage = z["values"], z["covered_bp"]
        assert signal.shape == (len(rows), 50) == coverage.shape
        assert coverage.max() <= BIN_WIDTH
        np.testing.assert_array_equal(np.isnan(signal), coverage == 0)
        assert not np.isinf(signal).any() and not (signal < 0).any()
        assert int((coverage == 0).sum()) == record.uncovered_bins
        assert int(((coverage > 0) & (coverage < BIN_WIDTH)).sum()) == record.partial_bins
        common &= np.isfinite(signal).all(axis=1)
        finite_count += int(np.isfinite(signal).sum())
    np.testing.assert_array_equal(common, rows.in_all_signal_panels)
    return receipts, finite_count, int(common.sum())


def verify_pdf():
    figure = json.loads((DATA / "figure_receipt.json").read_text())
    target = BASE / figure["figure"]
    info = subprocess.check_output(["pdfinfo", str(target)], text=True)
    assert int(re.search(r"^Pages:\s*(\d+)", info, re.MULTILINE)[1]) == figure["pages"]
    index = pd.read_csv(DATA / "pdf_panel_index.tsv", sep="\t")
    for page, members in index.groupby("pdf_page", sort=True):
        text = subprocess.check_output(
            ["pdftotext", "-f", str(page), "-l", str(page), "-layout", str(target), "-"], text=True,
        )
        normalized = " ".join(text.split())
        assert all(name in normalized for name in members.cell_type), (page, members.cell_type.tolist())
        assert all(re.search(rf"\b{module}\b", text) for module in figure["module_order"]), page
    with tempfile.TemporaryDirectory(prefix="figure2-qa-") as scratch:
        images = []
        for i, source in enumerate((EXISTING_PAIR, target)):
            prefix = Path(scratch) / str(i)
            subprocess.run(
                ["pdftoppm", "-f", "1", "-l", "1", "-r", "100", "-png", "-singlefile",
                 str(source), str(prefix)], check=True,
            )
            with Image.open(prefix.with_suffix(".png")) as rendered:
                images.append(np.asarray(rendered.convert("RGB")))
        np.testing.assert_array_equal(*images)
    return sha256(target)


if __name__ == "__main__":
    anchors, cells = verify_coordinates()
    receipts, finite_bins, rendered_genes = verify_tracks(anchors, cells)
    digest = verify_pdf()
    result = {
        "status": "PASS", "coordinates_checked": len(anchors),
        "gallery_first_page_pixel_identical": True, "tracks_checked": len(receipts),
        "direct_source_windows_checked": int(receipts.checked_windows.sum()),
        "finite_bigwig_bins": finite_bins, "rendered_genes_per_track": rendered_genes,
        "pdf_sha256": digest,
    }
    write_json(DATA / "verification.json", result)
    print(json.dumps(result, indent=2))
