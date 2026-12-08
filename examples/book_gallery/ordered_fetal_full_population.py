"""Share gene and cell-family order across independent fetal lung assay axes."""

import pandas as pd
import tilesig as ts

from ordered_real_data import Panel
from render_real_data_block_means import VALIDATION


FAMILY_COLORS = {
    "Fibroblast": "#E41A1C",
    "Myofibro & SMC": "#377EB8",
    "Chondrocyte": "#4DAF4A",
    "Mesothelial": "#984EA3",
    "Epithelium": "#FF7F00",
    "Vas endothelial": "#FFFF33",
    "Lymph endothelial": "#A65628",
    "PNS": "#F781BF",
    "Meg-ery": "#666666",
    "Other myeloid": "#1B9E77",
    "B": "#D95F02",
    "NK": "#7570B3",
    "T & ILC": "#E7298A",
}
INK = "#17354f"
TITLE_STYLE = {"fontsize": 13, "fontface": "bold", "col": INK}
LEGEND_STYLE = {"labels_gp": {"fontsize": 8.5}, "title_gp": {"fontsize": 9}}


def build():
    work = VALIDATION / "fetal_full_population_heatmaps_2026-11-16"
    rows = pd.read_csv(work / "gene_order.tsv", sep="\t", usecols=["gene_Leiden"])["gene_Leiden"].to_numpy()
    assays = (("RNA", [-1.5, 0, 1.5]), ("GeneScore", [-1, 0, .5]))
    panels = []
    for assay, _ in assays:
        columns = pd.read_csv(
            work / f"{assay}_cell_order.tsv.gz", sep="\t", usecols=["display_family"],
        )["display_family"].to_numpy()
        panels.append(Panel(
            name=assay, matrix_path=work / f"{assay}_zscore.npy", row_groups=rows,
            column_groups=columns, block_shape=(16, 128),
            align_to="RNA" if assay == "GeneScore" else None, align_axes=("row",),
            align_column_groups=assay == "GeneScore",
        ))

    def compose(summaries):
        if summaries["RNA"].row_bounds != summaries["GeneScore"].row_bounds:
            raise ValueError("The fetal lung summaries must share the gene block boundaries")
        plots = []
        for panel, (assay, limits) in zip(panels, assays, strict=True):
            summary = summaries[assay]
            families = summary.column_groups
            family_colors = {family: FAMILY_COLORS[family] for family in families.unique()}
            strip = ts.HeatmapAnnotation(
                df=pd.DataFrame({"Cell family": families}), col={"Cell family": family_colors},
                simple_anno_size=2.6, show_legend=assay == "RNA", show_annotation_name=False,
                annotation_legend_param={"Cell family": {"at": list(family_colors), **LEGEND_STYLE}},
            )
            ticks = [-1, -.5, 0, .5] if assay == "GeneScore" else limits
            plots.append(ts.block_heatmap(
                summary, view="mean", name=f"{assay} z-score",
                col=ts.colorRamp2(limits, ["#0000FF", "#FFFFFF", "#FF0000"], space="RGB"),
                vmin=limits[0], vmax=limits[-1],
                heatmap_legend_param={"at": ticks, **LEGEND_STYLE},
                row_title_rot=0, row_title_gp={"fontsize": 8.5, "col": INK},
                row_gap=.45, column_gap=.45, top_annotation=strip,
                width=102, height=111, dpi=220, cluster_border_width=0,
                rasterized=True, use_gpu=False,
                column_title=f"{assay} · {len(panel.column_groups):,} cells",
                column_title_gp=TITLE_STYLE,
            ))
        return ts.HeatmapList(
            *plots, gap_mm=7, padding_mm=3, column_title="Fetal lung · block mean z-score",
            column_title_gp={"fontsize": 16, "fontface": "bold", "col": INK},
        )

    return panels, compose
