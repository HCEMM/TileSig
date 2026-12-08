"""Capper methylation inputs and presentation for the ordered block-mean rerun."""

import numpy as np
import pandas as pd

from ordered_real_data import Panel
from render_real_data_block_means import GALLERY, VALIDATION, block_plot, read_json, track


def build():
    work = VALIDATION / "capper_showcase_2026-11-16" / "prepared"
    provenance = read_json(GALLERY / "capper" / "provenance.json")
    probes = pd.read_csv(work / "communities.tsv", sep="\t")["probe_leiden"].to_numpy()
    samples = pd.read_csv(work / "samples.tsv", sep="\t")["Dx"].to_numpy()
    orders = tuple(np.load(work / f"{axis}_order.npy", allow_pickle=False) for axis in ("row", "column"))
    panel = Panel("capper", work / "beta.npy", probes, samples, (128, 4), base_order=orders)
    palette = provenance["palette"]

    def compose(summaries):
        summary = summaries[panel.name]
        return block_plot(
            summary, palette, title="Capper methylation · block mean beta values", name="Mean beta",
            size=(245, 207), gaps=(.67, .27), show_row_titles=False,
            top=track(summary.column_groups, "Source Dx", provenance["dx_colors"], which="column", size=3),
            left=track(summary.row_groups, "CpG Leiden", provenance["community_colors"],
                       which="row", size=3, legend=True),
        )

    return [panel], compose
