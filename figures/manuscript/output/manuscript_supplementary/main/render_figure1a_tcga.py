"""Reproduce the gallery TCGA tiles with the manuscript's −2 to +2 display range."""

import argparse
from pathlib import Path
import sys
from unittest.mock import patch

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[3]
GALLERY_SOURCE = ROOT / "examples/book_gallery"
sys.path.insert(0, str(GALLERY_SOURCE))

import ordered_tcga
from render_real_data_block_means import block_plot, prepared_blocks


ORDERS = ROOT / "validation/real_data_ordered_2026-11-25/tcga/auto/orders.npz"
DISPLAY_ANCHORS = [-2, 0, 2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", type=Path, help="Also replay the original gallery scale to this PDF")
    args = parser.parse_args()

    cv2.setNumThreads(2)
    (panel,), compose = ordered_tcga.build()
    with np.load(ORDERS, allow_pickle=False) as archive:
        orders = (archive["tcga_row"], archive["tcga_column"])
    summary, verified = prepared_blocks(
        panel.matrix_path, panel.row_groups, panel.column_groups, panel.block_shape, orders,
    )
    assert verified["source_shape"] == [10_000, 10_205]
    assert verified["display_shape"] == [632, 656]
    assert verified["values_contributing"] == 102_050_000

    def update_scale(blocks, palette, **style):
        return block_plot(blocks, {**palette, "anchors": DISPLAY_ANCHORS}, **style)

    if args.reference:
        compose({panel.name: summary}).save(args.reference)
    with patch.object(ordered_tcga, "block_plot", new=update_scale):
        plot = compose({panel.name: summary})
        plot.save(args.output)
    means = summary.means.to_numpy()
    print(f"Validated {verified['independently_checked_blocks']} direct block means. "
          f"Saturating {np.count_nonzero(means < -2):,} lower and "
          f"{np.count_nonzero(means > 2):,} upper display cells.")


if __name__ == "__main__":
    main()
