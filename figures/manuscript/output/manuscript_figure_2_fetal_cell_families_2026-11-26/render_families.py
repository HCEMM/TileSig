"""Render colored cell-family profiles alongside the annotated RNA/GeneScore pair."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import pandas as pd
import tilesig as ts

from family_data import BASE, DATA, profile_data
from render_profiles import DPI, MODULE_COLORS, distance_axis, shared_scales

sys.path.insert(0, str(profile_data.REPO / "examples/book_gallery"))
from ordered_fetal_full_population import FAMILY_COLORS, INK, LEGEND_STYLE, TITLE_STYLE, build


PAIR_PDF = BASE / "figure2_RNA_GeneScore_modules.pdf"
PAIR_PNG = PAIR_PDF.with_suffix(".png")
FIGURE = BASE / "figure2_RNA_GeneScore_12_ATAC_families.pdf"
PREVIEW = BASE / "figure2_ATAC_family_preview.png"
FAMILY_COLOR_POINT = .35


def gene_colors(groups):
    return {group: MODULE_COLORS[int(group[1:])] for group in pd.unique(groups)}


def render_pair():
    specs, old_composition = build()
    summaries = {}
    reordered_cols = {}
    with np.load(profile_data.GALLERY_PERMUTATIONS, allow_pickle=False) as order:
        for panel in specs:
            matrix = np.load(panel.matrix_path, mmap_mode="r", allow_pickle=False)
            r, c = order[f"{panel.name}_row"], order[f"{panel.name}_column"]
            reordered_cols[panel.name] = list(pd.unique(panel.column_groups[c]))
            with ts.as_matrix_source(matrix) as source:
                summaries[panel.name] = ts.prepare_block_summary(
                    source.subset(r, c), block_shape=panel.block_shape,
                    row_groups=panel.row_groups[r], column_groups=panel.column_groups[c],
                )
    assert summaries["RNA"].row_bounds == summaries["GeneScore"].row_bounds
    control = old_composition(summaries)
    panels = []
    for specification, original in zip(specs, control.heatmaps, strict=True):
        name = specification.name
        summary = summaries[name]
        groups = summary.row_groups
        modules = gene_colors(groups)
        families = summary.column_groups
        family_colors = {family: FAMILY_COLORS[family] for family in families.unique()}
        cell_strip = ts.HeatmapAnnotation(
            df=pd.DataFrame({"Cell family": families}), col={"Cell family": family_colors},
            simple_anno_size=2.6, show_legend=name == "RNA", show_annotation_name=False,
            annotation_legend_param={"Cell family": {"at": list(family_colors), **LEGEND_STYLE}},
        )
        gene_strip = ts.rowAnnotation(
            df=pd.DataFrame({"Gene module": groups}), col={"Gene module": modules},
            simple_anno_size=2.6, show_legend=name == "RNA", show_annotation_name=False,
            annotation_legend_param={"Gene module": {"at": list(modules), **LEGEND_STYLE}},
        )
        limits = [-1.5, 0, 1.5] if name == "RNA" else [-1, 0, .5]
        ticks = [-1, -.5, 0, .5] if name == "GeneScore" else limits
        panel = ts.block_heatmap(
            summary, view="mean", name=f"{name} z-score",
            col=ts.colorRamp2(limits, ["#0000FF", "#FFFFFF", "#FF0000"], space="RGB"),
            vmin=limits[0], vmax=limits[-1], heatmap_legend_param={"at": ticks, **LEGEND_STYLE},
            row_title_rot=0, row_title_gp={"fontsize": 8.5, "col": INK},
            row_gap=.45, column_gap=.45, top_annotation=cell_strip, left_annotation=gene_strip,
            width=102, height=111, dpi=220, cluster_border_width=0,
            rasterized=True, use_gpu=False, column_title=f"{name} · {len(specification.column_groups):,} cells",
            column_title_gp=TITLE_STYLE,
        )
        np.testing.assert_array_equal(ts.row_order(panel), ts.row_order(original))
        np.testing.assert_array_equal(ts.column_order(panel), ts.column_order(original))
        np.testing.assert_array_equal(panel._matrix_raw_sorted, original._matrix_raw_sorted)
        panels.append(panel)
    combined = ts.HeatmapList(
        *panels, gap_mm=7, padding_mm=3, column_title="Fetal lung · block mean z-score",
        column_title_gp={"fontsize": 16, "fontface": "bold", "col": INK},
    )
    combined.save(PAIR_PDF)
    combined.save(PAIR_PNG)
    profile_data.write_json(DATA / "pair_receipt.json", {
        "modules": dict(gene_colors(summaries["RNA"].row_groups)),
        "RNA_cell_families": reordered_cols["RNA"], "GeneScore_cell_families": reordered_cols["GeneScore"],
        "original_block_values_and_orders_verified": True, "rows_with_strips": ["RNA", "GeneScore"],
        "block_shapes": {name: list(summary.means.shape) for name, summary in summaries.items()},
    })
    print("Both gallery panels rendered with the shared gene-module strip", flush=True)


def family_palette(family, color_limits):
    base = FAMILY_COLORS[family]
    shade = "#" + "".join(f"{round(int(base[i:i+2], 16) * .60):02X}" for i in (1, 3, 5))
    return ts.colorRamp2([color_limits[0], color_limits[1] * FAMILY_COLOR_POINT, color_limits[1]],
                         ["#FFFFFF", base, shade], space="RGB")


def render_profile_page(names, rows, signals, color_limits, profile_limits, path):
    bin_width, half_window = profile_data.BIN_WIDTH, profile_data.HALF_WINDOW
    bin_centres = (np.arange(-half_window, half_window, bin_width) + bin_width / 2) / 1000
    module_colors = gene_colors(rows.module)
    prepared = ts.prepare_signal_heatmap(
        {name: pd.DataFrame(signals[name], index=rows.gene) for name in names},
        positions=bin_centres, row_groups=rows.module.to_list(), row_order=rows.gene.to_list(),
    )
    assert prepared.row_order == rows.gene.to_list() and prepared.group_order == list(module_colors)
    for name, profiles in prepared.profiles.items():
        for group in module_colors:
            expected = signals[name][rows.module.eq(group).to_numpy()].mean(axis=0, dtype=np.float64)
            np.testing.assert_allclose(profiles[group], expected, rtol=1e-6, atol=1e-9)
    axis = ts.HeatmapAnnotation(x=ts.anno_empty(height=7), show_annotation_name=False, show_legend=False)
    graph = ts.SignalHeatmap(
        prepared, palettes={name: family_palette(name, color_limits) for name in names},
        group_colors=module_colors, color_limits=color_limits, profile_limits=profile_limits,
        shared_color_scale=True, shared_profile_scale=True, panel_width_mm=40, height_mm=110,
        profile_height_mm=22, gap_mm=2.5, dpi=DPI, bottom_annotation=axis, show_colnames=False,
        rasterized=True, raster_resize_mat=True, row_gap_mm=.48, cluster_border_width=0,
        row_title_gp={"fontsize": 8.5}, row_title_rot=0,
        column_title_gp={"fontsize": 9, "fontface": "bold", "col": INK},
        heatmap_legend_side="bottom", annotation_legend_side="right",
        heatmap_legend_param={
            "direction": "horizontal", "legend_width": 38, "legend_height": 3,
            "at": [color_limits[0], round(color_limits[1] / 2, 2), color_limits[1]],
            **LEGEND_STYLE,
        },
    )
    for i, (name, panel) in enumerate(zip(names, graph.heatmaps, strict=True)):
        np.testing.assert_array_equal(ts.row_order(panel), np.arange(len(rows)))
        assert list(panel.row_names) == rows.gene.to_list()
        np.testing.assert_array_equal(panel._matrix_raw_sorted, signals[name])
        if i == 0:
            panel.left_annotations[0]._annotation_legend_param = {
                "title": "Gene module", "at": list(module_colors), **LEGEND_STYLE,
            }
        ts.decorate_component(graph, f"{i}/bottom_annotation:x", distance_axis)
    graph.save(
        path, padding_mm=3.5,
        column_title=f"Fetal lung · ATAC signal by cell family · {len(rows):,} genes",
        column_title_gp={"fontsize": 11, "fontface": "bold", "col": INK},
    )


def render_atlas():
    rows = pd.read_csv(DATA / "signal_rows.tsv", sep="\t")
    index = pd.read_csv(DATA / "family_index.tsv", sep="\t")
    arrays = np.load(DATA / "family_profiles.npy", allow_pickle=False)
    assert arrays.shape == (12, len(rows), 50) and rows.in_all_signal_panels.all()
    assert np.isfinite(arrays).all()
    signals = dict(zip(index.display_family, arrays, strict=True))
    color_limits, profile_limits, scale_evidence = shared_scales(rows, signals)
    palette_column = index.display_family.map(FAMILY_COLORS)
    index["family_color"] = palette_column
    index.to_csv(DATA / "family_index.tsv", sep="\t", index=False)
    preview_names = ["Vas endothelial", "Epithelium", "Fibroblast"]
    render_profile_page(preview_names, rows, signals, color_limits, profile_limits, PREVIEW)
    with tempfile.TemporaryDirectory(prefix="figure2-family-pdf-", dir=BASE) as directory:
        pages = [PAIR_PDF]
        for page, group in index.groupby("pdf_page", sort=True):
            path = Path(directory) / f"families_{page}.pdf"
            render_profile_page(group.display_family.tolist(), rows, signals, color_limits, profile_limits, path)
            pages.append(path)
            print(f"Page {page}: {', '.join(group.display_family)}", flush=True)
        output = Path(directory) / "combined.pdf"
        subprocess.run(["pdfunite", *map(str, pages), str(output)], check=True)
        output.replace(FIGURE)
    pair_receipt = pd.read_json(DATA / "pair_receipt.json", typ="series")
    assert pair_receipt["modules"] == gene_colors(rows.module)
    assert pair_receipt["GeneScore_cell_families"] == list(signals)
    profile_data.write_json(DATA / "figure_receipt.json", {
        "pages": len(pages), "figure": FIGURE.name, "family_panels": list(signals),
        "genes_per_family_panel": len(rows), "module_colors": gene_colors(rows.module),
        "family_colors": {name: FAMILY_COLORS[name] for name in signals},
        "color_limits": color_limits, "profile_limits": profile_limits, **scale_evidence,
        "family_color_anchor_fraction": FAMILY_COLOR_POINT, "high_end_hue_shade": .60,
        "raster_block_mean": True,
    })


if __name__ == "__main__":
    cv2.setNumThreads(2)
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["pair", "atlas"])
    arguments = parser.parse_args()
    if arguments.stage == "pair":
        render_pair()
    else:
        render_atlas()
