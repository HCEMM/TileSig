#!/usr/bin/env python3
"""Render the website's ordered NSCLC BlockMean pair with the Garnet palette.

Run with the repository's .venv/bin/python. The saved order and prepared
matrices are read in place. Each assay's color scale retains its original
endpoints and zero. The shared gene Leiden groups use their original category
colors. The PDF keeps text, swatches, and color scales as vectors.
"""

from pathlib import Path
import gc
import json
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import cv2
import numpy as np
from PIL import Image
import tilesig as ts


ROOT = Path(__file__).resolve().parents[3]
GALLERY_CODE = ROOT / "examples/book_gallery"
sys.path[:0] = [str(GALLERY_CODE), str(Path(__file__).resolve().parents[1] / "main")]

from measure_loaded_png import block_summary, ordered_inputs, rss
from ordered_nsclc_multiome import build
from ordered_real_data import file_hash
from render_real_data_block_means import read_json, track


GALLERY = ROOT / "docs/book_gallery_en/nsclc_multiome"
ARCHIVE = ROOT / "validation/real_data_ordered_2026-11-25/nsclc_multiome/auto"
OUTPUT = Path(__file__).resolve().with_name("S2_nsclc_multiome_garnet_measured")
INK = "#171717"
DPI = 600
TITLE_GP = {"fontsize": 10, "fontface": "bold", "col": INK}
LEGEND_GP = {
    "title_gp": {"fontsize": 8.5, "fontface": "bold", "col": INK},
    "labels_gp": {"fontsize": 8.5, "col": INK},
}
SCALES = {
    "RNA": (-1.5, 1.5, [-1.5, 0, 1.5]),
    "GeneScore": (-1.0, 0.5, [-1, -0.5, 0, 0.5]),
}


def load_sources():
    """Load both resident assay matrices and the saved website permutations."""
    panels, _ = build()
    published = next(run for run in read_json(GALLERY / "ordering_benchmark.json")["runs"]
                     if run["mode"] == "auto")
    assert file_hash(GALLERY / "block_means_auto.pdf") == published["hashes"]["pdf"]
    ready = ordered_inputs(panels, ARCHIVE / "orders.npz")
    for rna_order, score_order in zip(ready[0][2:], ready[1][2:], strict=True):
        np.testing.assert_array_equal(rna_order, score_order)
    metadata = read_json(panels[0].matrix_path.parent / "metadata.json")
    provenance = read_json(GALLERY / "provenance.json")
    row_colors = provenance["row_palette"]
    assert row_colors == metadata["row_palette"]
    return ready, published["panels"], metadata["class_palette"], row_colors


def verify_summaries(summaries, ready, published, row_colors):
    """Check selected means directly against the source values after timing."""
    for panel, matrix, rows, columns in ready:
        summary = summaries[panel.name]
        archived = published[panel.name]
        means = summary.means.to_numpy()
        assert list(matrix.shape) == archived["source_shape"]
        assert list(means.shape) == archived["display_shape"]
        assert list(panel.block_shape) == archived["max_block_shape"]
        assert np.isfinite(means).all()
        assert summary.measured.to_numpy().sum() == matrix.size == archived["values"]
        for i in np.linspace(0, means.shape[0] - 1, 9, dtype=int):
            lo, hi = summary.row_bounds[i]
            for j in np.linspace(0, means.shape[1] - 1, 9, dtype=int):
                left, right = summary.column_bounds[j]
                values = matrix[np.ix_(rows[lo:hi], columns[left:right])]
                np.testing.assert_allclose(means[i, j], values.mean(dtype=np.float64),
                                           atol=5e-12, rtol=0)
        print(f"{panel.name}: {matrix.size:,} values, 81 independently checked tiles", flush=True)
    rna, gene_score = summaries["RNA"], summaries["GeneScore"]
    assert set(row_colors) == set(rna.row_groups)
    assert rna.row_bounds == gene_score.row_bounds
    assert rna.column_bounds == gene_score.column_bounds
    np.testing.assert_array_equal(rna.row_groups, gene_score.row_groups)
    np.testing.assert_array_equal(rna.column_groups, gene_score.column_groups)


def compose(summaries, class_colors, row_colors, measurement_text):
    colors = ts.heatmap_palettes()["garnet"]
    heatmaps = []
    for panel_label, (assay, summary) in zip("AB", summaries.items()):
        minimum, maximum, ticks = SCALES[assay]
        mapping = ts.colorRamp2([minimum, minimum / 2, 0, maximum / 2, maximum], colors, space="LAB")
        top = track(summary.column_groups, "Cell type", class_colors, which="column",
                    size=2.3, legend=assay == "RNA")
        left = track(summary.row_groups, "Gene Leiden", row_colors, which="row", size=2.1)
        heatmaps.append(ts.block_heatmap(
            summary, view="mean", col=mapping, name=f"{assay} mean z-score",
            column_title=f"{panel_label}  {assay}", column_title_gp=TITLE_GP,
            top_annotation=top, left_annotation=left, width=54, height=82, dpi=DPI,
            font_family="Arial",
            row_gap=0.4, column_gap=0.23,
            row_title_rot=0, row_title_gp={"fontsize": 8, "col": INK},
            cluster_border_width=0, rasterized=True, use_gpu=False,
            heatmap_legend_side="right", annotation_legend_side="bottom",
            legend_max_width_mm=150,
            heatmap_legend_param={
                **LEGEND_GP, "at": ticks, "labels": [f"{tick:g}".replace("-", "−") for tick in ticks],
                "legend_height": 20, "grid_width": 2.8,
            },
            annotation_legend_param={"Cell type": {
                **LEGEND_GP, "ncol": 6, "by_row": True, "grid_width": 2.7, "grid_height": 3.1,
                "column_gap": 2.8, "title_gap": 1.3,
            }},
        ))
    figure = ts.HeatmapList(
        *heatmaps, gap_mm=4, padding_mm=(1, 1, 7, 1),
        column_title="Figure S2 | NSCLC multiome",
        column_title_gp={**TITLE_GP, "fontsize": 11},
    )

    def footer(context):
        x = figure._last_layout["full_w"] / 2
        y = figure._last_layout["full_h"] - 3.5 * DPI / 25.4
        context.text(measurement_text(), x=(x - context.x) / context.width,
                     y=(y - context.y) / context.height, fontsize=8.5 * DPI / 72, color=INK)

    return ts.decorate_component(figure, "0/heatmap_body", footer)


def main():
    cv2.setNumThreads(2)
    ready, published, class_colors, row_colors = load_sources()
    label = "A + B to PNG 00.00 s · Peak RSS 00.00 GiB"
    with TemporaryDirectory(prefix="tilesig-s2-timing-") as directory:
        png_path = Path(directory) / "panel.png"
        gc.collect()
        Path("/proc/self/clear_refs").write_text("5\n", encoding="ascii")
        baseline = rss("VmRSS")
        start = perf_counter()
        summaries = {item[0].name: block_summary(item) for item in ready}
        figure = compose(summaries, class_colors, row_colors, lambda: label)
        figure.save(png_path)
        elapsed = perf_counter() - start
        peak = rss("VmHWM")
        with Image.open(png_path) as png:
            assert png.format == "PNG"
            canvas_px = png.size
            png.verify()
    verify_summaries(summaries, ready, published, row_colors)
    label = f"A + B to PNG {elapsed:.2f} s · Peak RSS {peak / 1024:.2f} GiB"
    for extension in ("pdf", "png"):
        figure.save(OUTPUT.with_suffix(f".{extension}"))
    OUTPUT.with_name(f"{OUTPUT.name}_measurement.json").write_text(json.dumps(dict(
        label=label, loaded_to_png_s=elapsed, baseline_rss_mib=baseline,
        peak_rss_mib=peak, measured_png_dpi=DPI, measured_png_canvas_px=canvas_px,
        requested_threads=2, runs=1,
        scope="Both loaded assay matrices and saved RNA-derived permutations to one closed panel PNG. "
              "Includes applying the shared permutations, BlockMean, drawing and the Arial annotations, "
              "and PNG encoding.",
        memory="Absolute process VmHWM reset before timing; both loaded matrices and annotations are included.",
    ), indent=2) + "\n", encoding="utf-8")
    print(f"Saved {OUTPUT.name} at {canvas_px[0]:,} × {canvas_px[1]:,} px ({DPI} dpi). {label}")


if __name__ == "__main__":
    main()
