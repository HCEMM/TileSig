"""Build and time the Capper heatmap in Supplementary Figure 1."""

import gc
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image
from scipy.optimize import isotonic_regression
import tilesig as ts
from tilesig.slice_geometry import gap_offset, slice_gaps


OUTPUT = Path(__file__).resolve().parent
ROOT = OUTPUT.parents[2]
GALLERY = ROOT / "docs/book_gallery_en/capper"
ARCHIVE = ROOT / "validation/real_data_ordered_2026-11-25/capper/auto"
EXAMPLES = ROOT / "examples/book_gallery"
sys.path[:0] = [str(EXAMPLES), str(OUTPUT.parent / "main")]
from measure_loaded_png import rss
from ordered_capper import build
from ordered_real_data import native_orders
from render_real_data_block_means import read_json, track


WIDTH_MM = 178
DPI = 400
INK = "#211C25"
SECONDARY_INK = "#58505C"
EGGPLANT = "#51365F"
OUTPUT_STEM = "S1_capper_heatmap_measured"
DX_LEGEND_SCALE = .5


def load_sources():
    (panel,), _ = build()
    return panel, np.load(panel.matrix_path, allow_pickle=False), read_json(GALLERY / "provenance.json")


def render_heatmap(panel, matrix, provenance):
    groups = (panel.row_groups, panel.column_groups)
    base = panel.base_order if panel.base_order is not None else tuple(np.arange(n) for n in matrix.shape)
    orders, _ = native_orders(matrix, groups, base, ts.HeatmapConfig())
    with ts.as_matrix_source(matrix) as source:
        summary = ts.prepare_block_summary(
            source.subset(*orders), block_shape=panel.block_shape,
            row_groups=groups[0][orders[0]], column_groups=groups[1][orders[1]],
        )
    assert matrix.shape == (100_000, 2_801) and summary.means.shape == (796, 735)
    assert panel.block_shape == (128, 4)
    assert len(set(summary.row_groups)) == 24 and len(set(summary.column_groups)) == 91
    palette = ts.colorRamp2(np.linspace(0, 1, 5), ts.heatmap_palettes()["nocturne"][::-1])
    dx_order = tuple(dict.fromkeys(summary.column_groups))
    dx_colors = provenance["dx_colors"]
    assert len(dx_order) == 91 and set(dx_order) == set(dx_colors)
    assert dx_order == tuple(dict.fromkeys(panel.column_groups[orders[1]]))
    dx_legend = tuple((name, dx_colors[name]) for name in dx_order)
    figure_width = 134.
    scale = figure_width / 245
    plot = ts.block_heatmap(
        summary, view="mean", name="Mean methylation β", column_title="", col=palette,
        top_annotation=track(summary.column_groups, "Source Dx", dx_colors,
                             which="column", size=3 * scale),
        left_annotation=track(summary.row_groups, "CpG Leiden", provenance["community_colors"],
                              which="row", size=3 * scale),
        width=figure_width, height=207 * scale, dpi=DPI,
        row_gap=.67 * scale, column_gap=.27 * scale, row_title="", row_title_rot=0,
        cluster_border_width=0, rasterized=True, use_gpu=False, show_heatmap_legend=False,
    )
    with TemporaryDirectory(prefix="tilesig-s1-") as temp:
        file = Path(temp) / "matrix.png"
        plot.save(file)
        with Image.open(file) as raster:
            matrix_image = np.array(raster.convert("RGB"))

    assert len(plot.row_breaks) == 23 and len(plot.col_breaks) == 90
    np.testing.assert_array_equal(plot._row_order, np.arange(796))
    np.testing.assert_array_equal(plot._col_order, np.arange(735))
    assert plot.vmin == 0 and plot.vmax == 1

    layout = plot._last_layout
    rows = plot._get_bounds(layout["n_rows"], plot.row_breaks)
    gap = slice_gaps(plot, "row")
    band_width = plot._annot_height(plot.left_annotations[0])
    band_left = layout["heatmap_x"] - plot._appearance.mm(1) - band_width
    band_middle = int(band_left + band_width / 2)
    row_anchors = []
    for index, (start, end) in enumerate(rows):
        name = summary.row_groups.iloc[start]
        middle = layout["heatmap_y"] + (start + end) / 2 * layout["cell_h"] + gap_offset(gap, index)
        expected_rgb = np.rint(np.array(to_rgb(provenance["community_colors"][name])) * 255)
        np.testing.assert_array_equal(matrix_image[int(middle), band_middle], expected_rgb)
        row_anchors.append((name, middle / matrix_image.shape[0]))
    assert tuple(name for name, _ in row_anchors) == tuple(dict.fromkeys(panel.row_groups[orders[0]]))
    return (matrix_image, palette, row_anchors, band_left / matrix_image.shape[1], dx_legend), orders


def place(fig, x, y, width, height):
    height_mm = fig.get_figheight() * 25.4
    return fig.add_axes((x / WIDTH_MM, y / height_mm, width / WIDTH_MM, height / height_mm))


def write(fig, x, y, label, **options):
    return fig.text(x / WIDTH_MM, y / (fig.get_figheight() * 25.4), label, va="center", **options)


def swatch(fig, x, y, width, height, color, **options):
    height_mm = fig.get_figheight() * 25.4
    fig.add_artist(Rectangle((x / WIDTH_MM, y / height_mm), width / WIDTH_MM, height / height_mm,
                             transform=fig.transFigure, facecolor=color, **options))


def draw_leiden_labels(fig, row_anchors, band_left, body_top, body_height):
    names, row_centers = zip(*row_anchors, strict=True)
    centers = np.asarray(row_centers) * body_height
    pitch_offsets = np.arange(len(centers)) * 3.2
    shifted = isotonic_regression(centers - pitch_offsets).x
    label_centers = np.clip(shifted, 1.5, body_height - 1.5 - pitch_offsets[-1]) + pitch_offsets
    height_mm = fig.get_figheight() * 25.4
    labels = []
    for name, center, label_center in zip(names, centers, label_centers, strict=True):
        label_y = body_top - label_center
        labels.append(write(fig, band_left - 5.1, label_y, name, fontsize=8, ha="right"))
        fig.add_artist(Line2D(
            [(band_left - 4.2) / WIDTH_MM, (band_left - .32) / WIDTH_MM],
            [label_y / height_mm, (body_top - center) / height_mm], transform=fig.transFigure,
            color="#8F8793", linewidth=.48, solid_capstyle="round",
        ))
    return labels


def compose(matrix_image, palette, row_anchors, band_left, dx_legend):
    for weight in ("normal", "bold"):
        findfont(FontProperties(family="Arial", weight=weight), fallback_to_default=False)
    plt.rcParams.update({"font.family": "Arial", "font.size": 8.5, "text.color": INK,
                         "pdf.fonttype": 42, "savefig.facecolor": "white"})
    legend_scale = DX_LEGEND_SCALE
    legend_margin = 6.
    column_count = 7
    row_count = (len(dx_legend) + column_count - 1) // column_count
    column_pitch = (WIDTH_MM - 2 * legend_margin) / column_count
    row_pitch = 3.45 * legend_scale
    legend_top = 8.85 + (row_count - 1) * row_pitch + 10.4 * legend_scale
    body_left, body_width = 17., 133.
    body_height = body_width * matrix_image.shape[0] / matrix_image.shape[1]
    body_bottom = legend_top + 10.
    body_top = body_bottom + body_height
    height_mm = body_top + 27
    fig = plt.figure(figsize=(WIDTH_MM / 25.4, height_mm / 25.4), dpi=DPI)
    write(fig, 6, body_top + 20.5, "Figure S1", fontsize=8.5, weight="bold", color=EGGPLANT)
    write(fig, 6, body_top + 12, "A", fontsize=10, weight="bold")
    write(fig, 12, body_top + 12, "Capper et al. brain-reference methylation", fontsize=11, weight="bold")
    write(fig, 12, body_top + 6, "100,000 CpG probes × 2,801 samples · automatic split ordering",
          color=SECONDARY_INK)

    heatmap = place(fig, body_left, body_bottom, body_width, body_height)
    heatmap.imshow(matrix_image, interpolation="none", aspect="auto")
    heatmap.axis("off")
    row_labels = draw_leiden_labels(fig, row_anchors, body_left + band_left * body_width, body_top, body_height)

    write(fig, 153, body_top - 4, "Mean beta value", fontsize=8, weight="bold")
    gradient = place(fig, 153, body_top - 10, 20, 2.6)
    gradient.imshow(palette(np.linspace(0, 1, 256))[None, :, :], aspect="auto", extent=(0, 1, 0, 1))
    gradient.set(yticks=[], xticks=[0, .5, 1], xticklabels=["0", "0.5", "1"])
    gradient.tick_params(axis="x", labelsize=8, length=2, width=.55, pad=2, colors=SECONDARY_INK)
    for axis in gradient.spines.values():
        axis.set_visible(False)

    timing_text = write(fig, body_left, body_bottom - 5.4,
                        "To PNG 00.00 s · Peak RSS 00.00 GiB", fontsize=9, weight="bold")
    legend_font_size = 8 * legend_scale
    write(fig, legend_margin, legend_top, "Source Dx column annotation",
          fontsize=9 * legend_scale, weight="bold")
    write(fig, legend_margin, legend_top - 4.5 * legend_scale,
          "91 original Dx labels in the left-to-right split order of panel A",
          fontsize=legend_font_size, color=SECONDARY_INK)

    dx_labels = []
    for index, (name, color) in enumerate(dx_legend):
        column, row = divmod(index, row_count)
        x = legend_margin + column * column_pitch
        y = legend_top - 10.4 * legend_scale - row * row_pitch
        write(fig, x + 3.4 * legend_scale, y, str(index + 1),
              fontsize=legend_font_size, ha="right", color=SECONDARY_INK)
        swatch(fig, x + 4.4 * legend_scale, y - 1.05 * legend_scale,
               2.5 * legend_scale, 2.1 * legend_scale, color,
               edgecolor=SECONDARY_INK, linewidth=.25 * legend_scale)
        label = write(fig, x + 8.2 * legend_scale, y, name, fontsize=legend_font_size)
        dx_labels.append((label, x + column_pitch))

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    row_bounds = [label.get_window_extent(renderer) for label in row_labels]
    assert all(upper.ymin > lower.ymax for upper, lower in zip(row_bounds, row_bounds[1:]))
    for label, right in dx_labels:
        assert label.get_window_extent(renderer).xmax < right / WIDTH_MM * fig.bbox.width, label.get_text()
    return fig, timing_text


if __name__ == "__main__":
    cv2.setNumThreads(2)
    data = load_sources()
    with TemporaryDirectory(prefix="tilesig-s1-timing-") as temp:
        gc.collect()
        Path("/proc/self/clear_refs").write_text("5\n", encoding="ascii")
        baseline = rss("VmRSS")
        start = perf_counter()
        heatmap, orders = render_heatmap(*data)
        figure, timing_text = compose(*heatmap)
        figure.savefig(Path(temp) / "panel.png", dpi=DPI)
        elapsed = perf_counter() - start
        peak = rss("VmHWM")
        with Image.open(Path(temp) / "panel.png") as png:
            assert png.format == "PNG"
            canvas_px = png.size
            png.verify()
    with np.load(ARCHIVE / "orders.npz", allow_pickle=False) as saved:
        for axis, order in zip(("row", "column"), orders, strict=True):
            np.testing.assert_array_equal(order, saved[f"capper_{axis}"])
    label = f"To PNG {elapsed:.2f} s · Peak RSS {peak / 1024:.2f} GiB"
    timing_text.set_text(label)
    for suffix in ("pdf", "png"):
        figure.savefig(OUTPUT / f"{OUTPUT_STEM}.{suffix}", dpi=300)
    plt.close(figure)
    (OUTPUT / f"{OUTPUT_STEM}_measurement.json").write_text(json.dumps(dict(
        label=label, loaded_to_png_s=elapsed, baseline_rss_mib=baseline,
        peak_rss_mib=peak, measured_png_dpi=DPI, measured_png_canvas_px=canvas_px,
        requested_threads=2, runs=1,
        scope="Loaded matrix and annotations to closed panel PNG, including automatic order, BlockMean, "
              "the TileSig raster, and the Arial labels and legend.",
        memory="Absolute process VmHWM reset before timing; the loaded matrix and annotations are included.",
    ), indent=2) + "\n", encoding="utf-8")
