"""Run with Streamlit, or pass --preview to export the example without it."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


BATCHES = {"Batch A": 0.0, "Batch B": 0.65}


def make_heatmap(batch):
    baseline = np.array(
        [[2.3, 2.6, 2.9, 3.4, 3.8, 3.8],
         [2.1, 2.5, 3.0, 3.3, 3.4, 3.7],
         [2.2, 2.4, 2.6, 3.0, 3.2, 3.5],
         [2.4, 2.7, 3.1, 3.2, 3.6, 3.8]],
    )
    data = pd.DataFrame(
        baseline + BATCHES[batch],
        index=[f"Sampler {i}" for i in range(1, 5)],
        columns=[f"Step {i}" for i in range(1, 7)],
    )
    return ts.Heatmap(
        data, name="Pressure (kPa)",
        col=ts.colorRamp2([2, 3.5, 5], ["#f5f9fa", "#a9c7e3", "#164879"]),
        vmin=2,
        vmax=5,
        z_score=False,
        row_cluster=False,
        col_cluster=False,
        column_title=f"{batch} pressure by process step",
        column_title_gp={"fontsize": 13},
        column_names_rot=0,
        row_names_gp={"fontsize": 9},
        column_names_gp={"fontsize": 9},
        heatmap_legend_param={"at": [2, 3.5, 5]},
        width=120,
        height=55,
        dpi=240,
    )


def main():
    import streamlit as st

    st.title("Process pressure")
    batch = st.selectbox("Batch", list(BATCHES))
    svg = ts.draw(make_heatmap(batch))
    st.image(svg, width="stretch")
    st.download_button(
        "Download SVG",
        data=svg,
        file_name=f"{batch.lower().replace(' ', '-')}-pressure.svg",
        mime="image/svg+xml",
    )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        output = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("figures")
        output.mkdir(parents=True, exist_ok=True)
        plot = make_heatmap("Batch A")
        for suffix in ("png", "svg", "pdf"):
            plot.save(output / f"10_ts_streamlit__batch_a.{suffix}")
    else:
        main()
