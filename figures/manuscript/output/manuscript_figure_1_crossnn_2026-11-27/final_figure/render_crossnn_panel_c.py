"""Render the aligned top-ranked CpG markers and island weights for Figure 1C."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter

import numpy as np
from pypdf import PdfReader, PdfWriter
from reportlab.lib.units import mm
import tilesig as ts

from render_figure1 import Box, DATA, HERE, annotations, make_crossnn, native_tile, paint_tile, split_extents
from prepare_crossnn_train_test import TRIAL


SOURCE = DATA / "crossnn_1000"
PAGE_W, PAGE_H = 312., 164.
LEFT = Box(20.5, 40., 159.5, 104.)
RIGHT = Box(189., 40., 116., 104.)
BETA_ANCHORS = [0., .27, .56, .77, 1.]
WIDE_BETA_ANCHORS = [0., .24, .43, .58, .74, 1.]
WEIGHT_ANCHORS = [-.08, -.02, .022, .042, .10]
LEGEND_PADDING = 2.  # TileSig's standalone legend margins in mm.
COHORT_COLORS = {"train": "#415769", "remaining": "#B6C4CE"}


def add_legend(page, legend, path, x, top):
    legend.save(path)
    source = PdfReader(path).pages[0]
    page.merge_translated_page(
        source, (x - LEGEND_PADDING) * mm,
        (PAGE_H - top + LEGEND_PADDING) * mm - float(source.mediabox.height),
    )


def main(*, per_class=1000, wide_center=False, train_test=False):
    if train_test and per_class != 100:
        raise ValueError("The train/test beta archive covers the top 100 markers per tumour type")
    started = perf_counter()
    suffix = "_wide_center" if wide_center else ""
    if train_test:
        suffix += "_train_test"
    figure = HERE / f"figure1C_crossnn_{per_class}_CpG{suffix}.pdf"
    palettes = ts.heatmap_palettes()
    garnet = palettes["garnet"]
    if wide_center:
        beta_palette = ts.colorRamp2(WIDE_BETA_ANCHORS, (*garnet[:3], garnet[2], *garnet[3:]))
    else:
        beta_palette = ts.colorRamp2(BETA_ANCHORS, garnet)
    weight_palette = ts.colorRamp2(WEIGHT_ANCHORS, palettes["kingfisher"])
    (left, right), classes, colors, result = make_crossnn(
        LEFT, RIGHT, data_dir=SOURCE, beta_palette=beta_palette, weight_palette=weight_palette,
        preserve_raster_rows=True, marker_limit=per_class,
        trial_dir=TRIAL if train_test else None,
    )

    with tempfile.TemporaryDirectory(dir=HERE, prefix=".crossnn-panel-c-") as folder:
        work = Path(folder)
        writer = PdfWriter()
        page = writer.add_blank_page(PAGE_W * mm, PAGE_H * mm)
        for plot, target, name in ((left, LEFT, "methylation"), (right, RIGHT, "weights")):
            tile = native_tile(plot, work / f"{name}.pdf")
            paint_tile(page, tile, target, PAGE_H)
            assert plot._last_layout["cell_h"] >= 1. - 1e-9
            assert plot._last_layout["n_rows"] == result["n_rows"]
        expected_order = np.arange(result["n_rows"])
        np.testing.assert_array_equal(ts.row_order(left), expected_order)
        np.testing.assert_array_equal(ts.row_order(right), expected_order)
        np.testing.assert_array_equal(left.row_names, right.row_names)
        row_layout = split_extents(left, "row", LEFT.h)
        np.testing.assert_allclose(row_layout, split_extents(right, "row", RIGHT.h))

        canvas, overlay, text, rect, header, top_track, _ = annotations(PAGE_H, PAGE_W)
        header(
            "C", f"CrossNN methylation and model weights · {len(classes)} TCGA-matched tumour types",
            f"{result['n_rows']:,} CpG rows · {result['markers_per_class']:,} positive markers per tumour type",
            6., 9.,
        )
        sample_kind = "samples" if train_test else "training samples"
        text(f"Marker CpG methylation · {result['methylation_source_shape'][1]:,} {sample_kind}",
             LEFT.x, 22., 9.5, bold=True)
        text("Mean CrossNN weight per CpG island", RIGHT.x, 22., 9.5, bold=True)
        for plot, place in ((left, LEFT), (right, RIGHT)):
            top_track(plot, place, classes, colors)
        if train_test:
            for start, width in split_extents(left, "column", LEFT.w):
                for i, fill in enumerate(COHORT_COLORS.values()):
                    rect(LEFT.x + start + i * width / 2, LEFT.y - .68, width / 2, .55, fill)
            counts = result["cohort_sample_counts"]
            for i, (split, title) in enumerate((("train", "Balanced train"), ("remaining", "Held-out test"))):
                y = LEFT.y + LEFT.h + 8. + i * 5.
                rect(111., y - 2.25, 2.4, 2.4, COHORT_COLORS[split])
                text(f"{title} · {counts[split]:,} samples", 115., y, 8.4)
        for label, (top, height) in zip(classes, row_layout, strict=True):
            text(label, LEFT.x - 3.5, LEFT.y + top + height / 2 + .85, 7.8, align="right")
            for place in (LEFT, RIGHT):
                rect(place.x - 2.1, place.y + top, 1.35, height, colors[label])
        canvas.showPage()
        canvas.save()
        page.merge_page(PdfReader(overlay).pages[0])
        for name, title, palette, place, width in (
            ("beta", "Block mean methylation β", beta_palette, LEFT, 72.),
            ("weight", "Signed mean model coefficient", weight_palette, RIGHT, 70.),
        ):
            legend = ts.Legend(col_fun=palette, title=title, direction="horizontal", legend_width=width)
            add_legend(page, legend, work / f"legend_{name}.pdf", place.x + 1, place.y + place.h + 4.)
        writer.add_metadata({"/Title": f"Figure 1C | CrossNN methylation and model weights, top {per_class:,} per class"})
        staged = work / figure.name
        writer.write(staged)
        subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "300",
                        str(staged), str(staged.with_suffix(""))], check=True)
        staged.replace(figure)
        staged.with_suffix(".png").replace(figure.with_suffix(".png"))

    result.update(
        pdf=figure.name, page_mm=[PAGE_W, PAGE_H],
        beta_palette="garnet", weight_palette="kingfisher",
        beta_neutral_band=[.43, .58] if wide_center else None,
        row_and_class_order_verified=True,
        native_raster_pixels_per_row=float(left._last_layout["cell_h"]),
        render_seconds=perf_counter() - started,
    )
    render_data = TRIAL if train_test else DATA / f"crossnn_{per_class}"
    render_data.mkdir(exist_ok=True)
    receipt_name = "render_receipt_wide_center.json" if wide_center else "render_receipt.json"
    (render_data / receipt_name).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("methylation_blocks", "cohort_sample_counts_by_type")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-class", type=int, default=1000, help="Top markers per type from the saved 1,000-row lists.")
    parser.add_argument("--wide-center", action="store_true", help="Use a widened light band in the Garnet palette.")
    parser.add_argument("--train-test", action="store_true", help="Include all matched training and held-out samples.")
    args = parser.parse_args()
    main(per_class=args.per_class, wide_center=args.wide_center, train_test=args.train_test)
