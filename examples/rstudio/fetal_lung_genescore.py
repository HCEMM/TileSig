"""Render the user guide's all-cell GeneScore block grid with TileSig."""

from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts


FAMILY_COLOURS = {
    "Fibroblast": "#E41A1C", "Myofibro & SMC": "#377EB8",
    "Chondrocyte": "#4DAF4A", "Mesothelial": "#984EA3",
    "Epithelium": "#FF7F00", "Vas endothelial": "#FFFF33",
    "Lymph endothelial": "#A65628", "PNS": "#F781BF",
    "Meg-ery": "#666666", "Other myeloid": "#1B9E77",
    "B": "#D95F02", "NK": "#7570B3", "T & ILC": "#E7298A",
}


def prepare_genescore(repo):
    source = Path(repo) / "validation/fetal_full_population_heatmaps_2026-11-16"
    values = np.load(source / "GeneScore_zscore.npy", mmap_mode="r", allow_pickle=False)
    genes = pd.read_csv(source / "gene_order.tsv", sep="\t", usecols=["gene_Leiden"])
    cells = pd.read_csv(source / "GeneScore_cell_order.tsv.gz", sep="\t", usecols=["display_family"])
    if values.shape != (len(genes), len(cells)) or values.shape != (9820, 100940):
        raise ValueError("The ordered matrix and axis files must match the all-cell GeneScore example")

    return summarize_genescore(
        values, genes["gene_Leiden"].to_numpy(), cells["display_family"].to_numpy(),
    )


def summarize_genescore(values, row_groups, column_groups):
    # Fix the same bins as the guide. Group boundaries always split blocks.
    backed = ts.as_matrix_source(values, block_bytes=32 * 1024**2)
    return ts.prepare_block_summary(
        backed, block_shape=(16, 128),
        row_groups=row_groups, column_groups=column_groups,
    )


def build_genescore_heatmap(summary):
    legend_style = {"labels_gp": {"fontsize": 8.5}, "title_gp": {"fontsize": 9}}
    family = summary.column_groups.rename("Cell family")
    top = ts.HeatmapAnnotation(
        df=family.to_frame(), col={"Cell family": {label: FAMILY_COLOURS[label] for label in family.unique()}},
        simple_anno_size=2.6, show_annotation_name=False, show_legend=True,
        annotation_legend_param={"Cell family": legend_style},
    )
    return ts.block_heatmap(
        summary, view="mean", top_annotation=top,
        name="GeneScore z-score", column_title="Fetal lung GeneScore · 100,940 cells",
        column_title_gp={"fontsize": 13, "fontface": "bold", "col": "#17354f"},
        col=ts.colorRamp2([-1, 0, 0.5], ["#0000FF", "#FFFFFF", "#FF0000"], space="RGB"),
        vmin=-1, vmax=0.5, symmetric=False,
        heatmap_legend_param={"at": [-1, -0.5, 0, 0.5], **legend_style},
        row_dendro=False, col_dendro=False, row_title_rot=0,
        row_title_gp={"fontsize": 8.5, "col": "#17354f"},
        show_row_names=False, show_column_names=False,
        row_gap=0.45, column_gap=0.45, cluster_border_width=0,
        width=102, height=111, dpi=220, rasterized=True,
    )


def render_genescore(repo, output):
    plot = build_genescore_heatmap(prepare_genescore(repo))
    output = Path(output)
    plot.save(output)
    return str(output)


def genescore_native_raster(repo):
    return native_raster(build_genescore_heatmap(prepare_genescore(repo)))


def native_raster(plot):
    """Return the rendered canvas as packed pixels for R's graphics device."""
    from matplotlib.figure import Figure

    figure = Figure()
    panel = plot.to_matplotlib(ax=figure.add_subplot())
    rgb = np.asarray(panel.image.get_array(), dtype=np.uint32)
    red, green, blue = rgb.transpose(2, 0, 1)
    packed = red | (green << 8) | (blue << 16) | np.uint32(0xFF000000)
    height, width = packed.shape

    # R reads nativeRaster pixels left to right, then top to bottom.
    return {"pixels": packed.view(np.int32).ravel(), "height": height, "width": width}
