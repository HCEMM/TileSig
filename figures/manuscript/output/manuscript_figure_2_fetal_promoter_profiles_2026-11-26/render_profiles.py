"""Render the frozen gallery order with one SignalHeatmap panel per cell type."""

import math
from pathlib import Path
import subprocess
import tempfile

import cv2
import numpy as np
import pandas as pd
import tilesig as ts

from profile_data import BASE, BIN_WIDTH, DATA, EXISTING_PAIR, HALF_WINDOW, write_json


MODULE_COLORS = dict(enumerate([
    "#386CB0", "#147D62", "#82519C", "#BE652B", "#216D8A", "#A3406C",
    "#80632D", "#598234", "#8C473A", "#526382", "#A0529A", "#666666",
]))
DPI = 200
INK = "#17354F"
PREVIEW = ["AT1/AT2", "Alveolar fibro", "SPP1+ Mac"]


def read_signals():
    rows = pd.read_csv(DATA / "signal_rows.tsv", sep="\t")
    common = rows.in_all_signal_panels.to_numpy()
    rows = rows.loc[common].reset_index(drop=True)
    tracks = pd.read_csv(DATA / "track_manifest.tsv", sep="\t")
    receipts = pd.read_csv(DATA / "signal_receipts.tsv", sep="\t").set_index("cell_type")
    signals = {}
    for cell_type in tracks.cell_type:
        with np.load(DATA / "tracks" / receipts.loc[cell_type, "matrix"], allow_pickle=False) as archive:
            matrix = archive["values"][common]
        assert matrix.shape == (len(rows), 2 * HALF_WINDOW // BIN_WIDTH)
        assert np.isfinite(matrix).all() and (matrix >= 0).all()
        signals[cell_type] = matrix
    return rows, tracks, signals


def shared_scales(rows, signals):
    values = np.stack(list(signals.values()))
    upper_quantile = float(np.quantile(values, .995))
    # Round up the single color bound shared by all cell types.
    color_max = max(.05, math.ceil(upper_quantile / .05) * .05)
    max_curve = max(
        values[:, rows.module.eq(module).to_numpy(), :].mean(axis=1, dtype=np.float64).max()
        for module in rows.module.unique()
    )
    curve_max = max(.025, math.ceil(float(max_curve) / .025) * .025)
    return (0., color_max), (0., curve_max), {
        "p99.5": upper_quantile, "raw_maximum": float(values.max()),
        "fraction_raw_bins_over_color_max": float(np.count_nonzero(values > color_max) / values.size),
    }


def distance_axis(context):
    font_size = 8 * DPI / 72
    for x, label, alignment in [
        (0., "−2.5", "start"), (.5, "0", "middle"), (1., "+2.5 kb", "end"),
    ]:
        context.line(x, 0., x, .22, color=INK, width=.55 * DPI / 72)
        context.text(label, x=x, y=.57, fontsize=font_size, color=INK, anchor=alignment)


def render_page(names, rows, signals, color_limits, profile_limits, path):
    group_order = list(pd.unique(rows.module))
    module_colors = {group: MODULE_COLORS[int(group[1:])] for group in group_order}
    bin_centres = (np.arange(-HALF_WINDOW, HALF_WINDOW, BIN_WIDTH) + BIN_WIDTH / 2) / 1000
    prepared = ts.prepare_signal_heatmap(
        {name: pd.DataFrame(signals[name], index=rows.gene) for name in names},
        positions=bin_centres, row_groups=rows.module.to_list(), row_order=rows.gene.to_list(),
    )
    assert prepared.row_order == rows.gene.to_list()
    assert prepared.group_order == group_order
    profiles = prepared.profiles
    for name in names:
        for group in group_order:
            observed = signals[name][rows.module.eq(group).to_numpy()].mean(axis=0, dtype=np.float64)
            np.testing.assert_allclose(profiles[name][group], observed, rtol=1e-6, atol=1e-9)

    axis = ts.HeatmapAnnotation(x=ts.anno_empty(height=7), show_annotation_name=False, show_legend=False)
    legend_ticks = np.unique(np.round(np.linspace(*color_limits, 4) / .05) * .05)
    graph = ts.SignalHeatmap(
        prepared, group_colors=module_colors, color_limits=color_limits, profile_limits=profile_limits,
        shared_color_scale=True, shared_profile_scale=True, panel_width_mm=37, height_mm=108,
        profile_height_mm=21, gap_mm=2.5, dpi=DPI, bottom_annotation=axis, show_colnames=False,
        rasterized=True, raster_resize_mat=True, row_gap_mm=.48, cluster_border_width=0,
        row_title_gp={"fontsize": 8.5}, row_title_rot=0,
        column_title_gp={"fontsize": 9, "fontface": "bold", "col": INK},
        heatmap_legend_param={
            "title": "ATAC signal", "at": legend_ticks.tolist(),
            "labels": [f"{value:.2f}".rstrip("0").rstrip(".") or "0" for value in legend_ticks],
            "labels_gp": {"fontsize": 8.5}, "title_gp": {"fontsize": 9, "fontface": "bold"},
        },
    )
    for index, (name, heatmap) in enumerate(zip(names, graph.heatmaps, strict=True)):
        np.testing.assert_array_equal(ts.row_order(heatmap), np.arange(len(rows)))
        assert list(heatmap.row_names) == rows.gene.to_list()
        np.testing.assert_array_equal(heatmap._matrix_raw_sorted, signals[name])
        ts.decorate_component(graph, f"{index}/bottom_annotation:x", distance_axis)
    graph.save(
        path, padding_mm=3.5,
        column_title=f"Fetal lung · ATAC signal around shared promoter-overlapping peaks · {len(rows):,} genes",
        column_title_gp={"fontsize": 10.5, "fontface": "bold", "col": INK},
    )


def main():
    cv2.setNumThreads(2)
    rows, tracks, signals = read_signals()
    color_limits, profile_limits, scale_evidence = shared_scales(rows, signals)
    preview_out = BASE / "figure2_ATAC_profile_preview.png"
    render_page(PREVIEW, rows, signals, color_limits, profile_limits, preview_out)
    print("Rendered representative ATAC profiles", flush=True)
    pdf_out = BASE / "figure2_RNA_GeneScore_and_ATAC_profiles.pdf"
    page_size = 3
    page_list = tracks[["track_index", "cell_type", "display_family", "cells", "bed_status"]].copy()
    page_list["pdf_page"] = 2 + page_list.track_index // page_size
    page_list["panel_on_page"] = 1 + page_list.track_index % page_size
    page_list.to_csv(DATA / "pdf_panel_index.tsv", sep="\t", index=False)
    with tempfile.TemporaryDirectory(prefix="figure2-pages-", dir=BASE) as work:
        page_paths = [EXISTING_PAIR]
        for offset in range(0, len(tracks), page_size):
            page_number = offset // page_size + 2
            names = list(tracks.cell_type.iloc[offset:offset + page_size])
            path = Path(work) / f"profile_page_{page_number:02d}.pdf"
            render_page(names, rows, signals, color_limits, profile_limits, path)
            page_paths.append(path)
            print(f"PDF page {page_number:02d}: {', '.join(names)}", flush=True)
        combined = Path(work) / "combined.pdf"
        subprocess.run(["pdfunite", *map(str, page_paths), str(combined)], check=True)
        combined.replace(pdf_out)
    write_json(DATA / "figure_receipt.json", {
        "figure": pdf_out.name, "preview": preview_out.name,
        "pages": 1 + math.ceil(len(tracks) / page_size), "profile_panels": len(tracks),
        "profile_rows": len(rows), "module_order": pd.unique(rows.module).tolist(),
        "palette": "SignalHeatmap default Reds",
        "color_limits": color_limits, "profile_limits": profile_limits,
        **scale_evidence, "raster_block_mean": True, "source_page": str(EXISTING_PAIR),
        "preview_cell_types": PREVIEW, "profile_curves": "Arithmetic mean for each displayed RNA Leiden module.",
    })


if __name__ == "__main__":
    main()
