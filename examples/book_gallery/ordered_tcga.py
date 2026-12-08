"""TCGA inputs and presentation for the ordered block-mean rerun."""

import numpy as np
import pandas as pd

from ordered_real_data import Panel
from render_real_data_block_means import GALLERY, VALIDATION, block_plot, read_json, track


def build():
    work = VALIDATION / "gallery_tcga_2026-11-13" / "prepared"
    provenance = read_json(GALLERY / "tcga" / "provenance.json")
    genes = pd.read_csv(work / "genes.tsv", sep="\t")["gene_leiden"].to_numpy()
    samples = pd.read_csv(work / "samples.tsv", sep="\t")["tumour_type"].to_numpy()
    orders = tuple(np.load(work / f"{axis}_order.npy", allow_pickle=False) for axis in ("row", "column"))
    panel = Panel("tcga", work / "zscore.npy", genes, samples, (16, 16), base_order=orders)
    palette = provenance["palette"]
    colors = provenance["categorical_palettes"]["Tumour type"]

    def compose(summaries):
        summary = summaries[panel.name]
        return block_plot(
            summary, palette, title="TCGA expression · block mean z-score", name="Mean z-score",
            size=(245, 207), gaps=(.65, .57),
            top=track(summary.column_groups, "Tumour type", colors, which="column", size=3, legend=True),
        )

    return [panel], compose
