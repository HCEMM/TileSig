"""Draw the same CrossNN-selected genes in methylation and TCGA RNA-seq."""

from dataclasses import replace
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import tilesig as ts


WORK = Path(__file__).resolve().parent
INPUTS = WORK / "figure1_inputs"
INK = "#17354F"
BLOCKS_PER_CLASS = 5


def class_block_means(matrix, rows, columns, order):
    """Use the same number of contiguous sample blocks for each displayed class."""
    chunks = []
    for label in order:
        indices = np.flatnonzero(columns == label)
        chunks.extend(np.array_split(indices, BLOCKS_PER_CLASS))
    np.testing.assert_array_equal(np.concatenate(chunks), np.arange(matrix.shape[1]))
    sizes = [len(chunk) for chunk in chunks]
    if min(sizes) < 1:
        raise ValueError("Each class needs at least one observation per display block")
    summary = ts.prepare_block_summary(
        matrix, block_shape=(1, max(sizes)), row_groups=rows,
        column_groups=np.repeat(np.arange(len(chunks)), sizes),
    )
    expected = np.column_stack([matrix[:, chunk].mean(axis=1) for chunk in chunks])
    np.testing.assert_allclose(summary.means.to_numpy(), expected, atol=2e-14, rtol=0)
    np.testing.assert_array_equal(summary.measured.to_numpy()[0], sizes)
    np.testing.assert_equal(summary.measured.to_numpy().sum(), matrix.size)
    groups = pd.Series(
        np.repeat(order, BLOCKS_PER_CLASS), index=summary.means.columns, name="column_groups",
    )
    return replace(summary, column_groups=groups), sizes


def panel(summary, colors, *, title, name, anchors, palette, leading_genes=None):
    order = list(colors)
    groups = summary.column_groups
    labels = ts.anno_block(
        groups, colors=dict.fromkeys(order, "#ffffff"), labels_rot=90,
        labels_gp={"col": INK, "fontsize": 8},
    )
    top = ts.HeatmapAnnotation(
        Type=labels, Class=ts.anno_simple(groups, col=colors),
        annotation_height=[14, 2.2], gap=.4, show_legend=False, show_annotation_name=False,
    )
    left = ts.rowAnnotation(
        Class=ts.anno_simple(summary.row_groups, col=colors, width=2, which="row"),
        show_legend=False, show_annotation_name=False,
    )
    titles = [f"{label}  ·  {leading_genes[label]}" for label in order] if leading_genes is not None else ""
    return ts.block_heatmap(
        summary, col=ts.colorRamp2(anchors, palette), name=name,
        column_title=title, column_title_gp={"fontsize": 11.5, "col": INK, "fontface": "bold"},
        row_title=titles, row_title_rot=0, row_title_gp={"fontsize": 7.5, "col": INK},
        top_annotation=top, left_annotation=left, row_gap=.62, column_gap=.45,
        width=121, height=180, dpi=230,
        rasterized=True, use_gpu=False, cluster_border_width=0,
        heatmap_legend_side="bottom", heatmap_legend_param={
            "at": anchors, "labels": [f"{value:g}" for value in anchors],
            "title_gp": {"fontsize": 8, "fontface": "bold"}, "labels_gp": {"fontsize": 7.5},
        },
    )


def main():
    preview = json.loads((INPUTS / "methylation_preview_render.json").read_text())
    order = preview["class_order"]
    colors = {label: preview["class_colors"][label] for label in order}
    markers = pd.read_csv(INPUTS / "crossnn_promoter_top_genes.tsv", sep="\t")
    names = ["row_id", "gene", "marker_Dx"]
    with np.load(INPUTS / "crossnn_promoter_beta.npz") as beta, np.load(INPUTS / "crossnn_promoter_tcga_rna.npz") as rna:
        for key, column in zip(names, ["row_id", "gene", "Dx"], strict=True):
            np.testing.assert_array_equal(beta[key], markers[column].to_numpy())
            np.testing.assert_array_equal(rna[key], beta[key])
        np.testing.assert_array_equal(markers["Dx"].drop_duplicates().to_numpy(), order)
        rows = beta["marker_Dx"]
        a, beta_sizes = class_block_means(beta["beta"], rows, beta["sample_Dx"], order)
        b, rna_sizes = class_block_means(rna["zscore"], rows, rna["sample_Dx"], order)
        sample_counts = [beta["sample_id"].size, rna["sample_id"].size]
    np.testing.assert_array_equal(a.row_groups, b.row_groups)
    np.testing.assert_array_equal(a.column_groups, b.column_groups)
    lead = markers.loc[markers["rank"].eq(1)].set_index("Dx")["gene"].to_dict()
    plots = [
        panel(a, colors, title=f"A  Promoter methylation  ·  {sample_counts[0]:,} samples",
              name="Mean methylation β", anchors=[0, 0.6, 1],
              palette=["#397F99", "#FFFFFF", "#D76E08"], leading_genes=lead),
        panel(b, colors, title=f"B  TCGA RNA-seq  ·  {sample_counts[1]:,} profiles",
              name="Mean expression z-score", anchors=[-2.5, 0, 2.5],
              palette=["#5e3c99", "#f7f7f7", "#e66101"]),
    ]
    figure = ts.HeatmapList(*plots, gap_mm=7, padding_mm=3)
    times = {}
    for fmt in ("pdf", "png"):
        start = perf_counter()
        figure.save(WORK / f"figure1_crossnn_tcga_preview.{fmt}")
        times[fmt] = perf_counter() - start
    report = {
        "class_order": order, "n_marker_rows": len(markers), "n_unique_genes": markers["gene"].nunique(),
        "display_shape_per_panel": list(a.means.shape), "blocks_per_class": BLOCKS_PER_CLASS,
        "methylation_block_sizes": beta_sizes, "rna_block_sizes": rna_sizes, "render_seconds": times,
    }
    (INPUTS / "crossnn_promoter_rna_render.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified exact shared order and block means for both {a.means.shape} panels. Export: {times}")


if __name__ == "__main__":
    main()
