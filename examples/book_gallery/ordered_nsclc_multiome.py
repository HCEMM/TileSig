"""Use the same RNA-derived display permutations for both lung multiome assays."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts

from ordered_real_data import FORMATS, Panel
from render_real_data_block_means import (
    LUNG_SAMPLES_TITLE, VALIDATION, block_plot, prepared_blocks, read_json, track,
)


def build():
    work = VALIDATION / "nsclc_multiome_heatmaps_2026-11-16"
    metadata = read_json(work / "metadata.json")
    rows = pd.read_csv(work / "gene_order.tsv", sep="\t", usecols=["gene_Leiden"])["gene_Leiden"].to_numpy()
    columns = pd.read_csv(work / "cell_order.tsv.gz", sep="\t", usecols=["CellType"])["CellType"].to_numpy()
    assays = (("RNA", [-1.5, 0, 1.5]), ("GeneScore", [-1, 0, .5]))
    panels = [
        Panel(name=assay, matrix_path=work / f"{assay}_zscore.npy", row_groups=rows,
              column_groups=columns, block_shape=(16, 128),
              align_to="RNA" if assay == "GeneScore" else None)
        for assay, _ in assays
    ]

    def compose(summaries):
        rna, genescore = summaries["RNA"], summaries["GeneScore"]
        if rna.row_bounds != genescore.row_bounds or rna.column_bounds != genescore.column_bounds:
            raise ValueError("The paired lung summaries must share the same block grid")
        plots = []
        for assay, limits in assays:
            summary = summaries[assay]
            palette = {"anchors": limits, "colors": ["#0000FF", "#FFFFFF", "#FF0000"], "space": "RGB"}
            plots.append(block_plot(
                summary, palette, title=assay, name=f"{assay} mean z-score",
                size=(108, 113), gaps=(.48, .4),
                ticks=[-1, -.5, 0, .5] if assay == "GeneScore" else None,
                top=track(summary.column_groups, "Cell type", metadata["class_palette"],
                          which="column", size=2.7, legend=assay == "RNA"),
            ))
        return ts.HeatmapList(
            *plots, gap_mm=7, padding_mm=3,
            column_title=LUNG_SAMPLES_TITLE,
            column_title_gp={"fontsize": 15, "fontface": "bold"},
        )

    return panels, compose


def render_saved_order(orders_path, target):
    """Export the presentation figure from the saved benchmark permutations."""
    panels, compose = build()
    summaries = {}
    with np.load(orders_path, allow_pickle=False) as saved:
        rna_order = (saved["RNA_row"], saved["RNA_column"])
        for panel in panels:
            orders = (saved[f"{panel.name}_row"], saved[f"{panel.name}_column"])
            for order, expected in zip(orders, rna_order):
                np.testing.assert_array_equal(order, expected)
            summaries[panel.name], _ = prepared_blocks(
                panel.matrix_path, panel.row_groups, panel.column_groups,
                panel.block_shape, orders,
            )
    figure = compose(summaries)
    target.mkdir(parents=True, exist_ok=True)
    for extension in FORMATS:
        figure.save(target / f"figure.{extension}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=render_saved_order.__doc__)
    parser.add_argument("orders_path", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    render_saved_order(args.orders_path, args.target)
