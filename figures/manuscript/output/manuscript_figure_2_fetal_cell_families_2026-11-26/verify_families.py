"""Verify merge-first coordinates, family pooling, palettes and the final PDF."""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
from PIL import Image

from family_data import DATA, REFERENCE_DATA, profile_data
from render_families import FAMILY_COLORS, FIGURE, PAIR_PDF, family_palette, gene_colors


def main():
    anchors = pd.read_csv(DATA / "gene_anchors.tsv", sep="\t")
    independent = pd.read_csv(REFERENCE_DATA / "merge_order_comparison.tsv", sep="\t")
    assert len(anchors) == 9820 and anchors.gene.is_unique
    assert anchors.gene.tolist() == independent.gene.tolist()
    for column in ("peak_start", "peak_end", "peak_midpoint"):
        alternate_name = "midpoint" if column == "peak_midpoint" else column
        np.testing.assert_array_equal(anchors[column], independent[f"merge_first_{alternate_name}"])
    filtered = anchors.loc[anchors.status.eq("selected")]
    assert len(filtered) == 9542 and (~filtered.window_hits_promoter).sum() == 184
    np.testing.assert_array_equal(filtered.window_end - filtered.window_start, np.full(len(filtered), 5000))
    rows = pd.read_csv(DATA / "signal_rows.tsv", sep="\t")
    assert rows.in_all_signal_panels.all() and rows.gene.tolist() == filtered.gene.tolist()

    index = pd.read_csv(DATA / "family_index.tsv", sep="\t")
    weights = pd.read_csv(DATA / "family_track_weights.tsv", sep="\t")
    signal_receipts = pd.read_csv(DATA / "signal_receipts.tsv", sep="\t").set_index("cell_type")
    denominator_check = weights.track_reads_in_tss / weights.groupby("display_family").track_reads_in_tss.transform("sum")
    np.testing.assert_allclose(weights.weight_within_family, denominator_check, atol=1e-15)
    assert weights.max_relative_integer_error.max() < 2e-7
    assert len(weights) == len(signal_receipts) == 66 and signal_receipts.checked_windows.sum() == 858
    assert signal_receipts.uncovered_bins.sum() == signal_receipts.partial_bins.sum() == 0
    plot_receipt = json.loads((DATA / "figure_receipt.json").read_text())
    pair_receipt = json.loads((DATA / "pair_receipt.json").read_text())
    assert pair_receipt["original_block_values_and_orders_verified"]
    assert gene_colors(rows.module) == pair_receipt["modules"] == plot_receipt["module_colors"]
    assert pair_receipt["GeneScore_cell_families"] == plot_receipt["family_panels"] == index.display_family.tolist()
    assert set(pair_receipt["RNA_cell_families"]) - set(index.display_family) == {"Chondrocyte"}
    assert index.family_color.tolist() == index.display_family.map(FAMILY_COLORS).tolist()
    expected = np.load(DATA / "family_profiles.npy", allow_pickle=False)
    assert expected.shape == (12, len(rows), 50) and np.isfinite(expected).all()
    for i, entry in enumerate(index.itertuples(index=False)):
        members = weights.loc[weights.display_family == entry.display_family]
        accumulator = np.zeros(expected.shape[1:], dtype=np.float64)
        for row in members.itertuples(index=False):
            with np.load(DATA / "tracks" / signal_receipts.loc[row.cell_type, "matrix"], allow_pickle=False) as raw:
                accumulator += raw["values"].astype(np.float64) * row.track_reads_in_tss
        np.testing.assert_allclose(expected[i], accumulator / members.track_reads_in_tss.sum(), rtol=1e-7, atol=1e-12)
        mapping = family_palette(entry.display_family, plot_receipt["color_limits"])
        rgb = [int(entry.family_color[k:k+2], 16) for k in (1, 3, 5)]
        np.testing.assert_array_equal(mapping(mapping.breaks[1], bytes=True), rgb)

    for page, group in index.groupby("pdf_page", sort=True):
        raw = subprocess.check_output(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(FIGURE), "-"], text=True)
        normalized = " ".join(raw.split())
        assert all(name in normalized for name in group.display_family)
        assert all(re.search(rf"\b{module}\b", raw) for module in pair_receipt["modules"])
    bbox = subprocess.check_output(["pdftotext", "-bbox", str(FIGURE), "-"])
    pages = ET.fromstring(bbox).findall(".//{*}page")
    assert len(pages) == plot_receipt["pages"] == 5
    for page in pages:
        width, height = float(page.get("width")), float(page.get("height"))
        for word in page.findall("{*}word"):
            assert float(word.get("xMin")) >= -.1 and float(word.get("yMin")) >= -.1
            assert float(word.get("xMax")) <= width + .1 and float(word.get("yMax")) <= height + .1
    with tempfile.TemporaryDirectory(prefix="figure2-family-firstpage-") as temp:
        images = []
        for n, p in enumerate((PAIR_PDF, FIGURE)):
            prefix = Path(temp) / str(n)
            subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", "100", "-png", "-singlefile",
                            str(p), str(prefix)], check=True)
            with Image.open(prefix.with_suffix(".png")) as image:
                images.append(np.asarray(image.convert("RGB")))
        np.testing.assert_array_equal(*images)
    report = {
        "status": "PASS", "family_panels": len(index), "source_tracks": len(weights),
        "merge_first_coordinates_checked": len(anchors), "genes_per_profile": len(rows),
        "family_color_anchors_checked": len(index), "identical_module_palette": True,
        "pair_page_consistent": True, "pages_within_size": len(pages),
        "pdf_sha256": profile_data.sha256(FIGURE),
    }
    profile_data.write_json(DATA / "verification.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
