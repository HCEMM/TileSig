"""Transfer a baseline row order by ID to the measured follow-up subset."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figures():
    rng = np.random.default_rng(14201)
    sensors = [f"S{i:02d}" for i in range(1, 9)]
    stages = ["Idle", "Ramp", "Hold", "Vent", "Check", "Rest"]
    profiles = np.array([[0, 1.6, 1.7, 0.3, 0, 0], [0, 0.2, 0.5, 1.3, 1.8, 0.2]])
    baseline = pd.DataFrame(
        profiles[np.arange(len(sensors)) % 2] + rng.normal(0, 0.14, (len(sensors), len(stages))),
        index=sensors, columns=stages,
    ).clip(lower=0)
    later = baseline.add(rng.normal(0, 0.12, baseline.shape)).clip(lower=0)
    later.loc[["S02", "S06"], ["Vent", "Check"]] *= 0.55
    later = later.drop(index=["S03", "S08"]).sample(frac=1, random_state=12)
    later = later.loc[:, ["Check", "Idle", "Vent", "Ramp", "Rest", "Hold"]]

    ramp = ts.colorRamp2([0, 1, 2], ["#f4f9f8", "#85bfb6", "#126054"])
    styles = dict(
        col=ramp, vmin=0, vmax=2, width_mm=70, height_mm=48, dpi=240,
        z_score=False, col_cluster=False, column_names_rot=0, row_names_side="left",
        label_policy="all",
        row_names_gp={"fontsize": 8.5}, column_names_gp={"fontsize": 8.5},
        column_title_gp={"fontsize": 10, "fontface": "bold"},
        heatmap_legend_param={"at": [0, 1, 2]},
    )
    reference = ts.Heatmap(
        baseline, name="Signal (a.u.)", column_title="Baseline order  ·  8 sensors", row_cluster=True,
        row_split=1, row_dendro=True, **styles,
    )
    # row_order returns positions in the original baseline, so resolve IDs there.
    ordered_ids = baseline.index.take(ts.row_order(reference))
    shared_ids = ordered_ids[ordered_ids.isin(later.index)]
    missing_ids = ordered_ids[~ordered_ids.isin(later.index)]
    print(f"Baseline sensors absent from follow-up: {', '.join(missing_ids)}")

    matched_baseline = ts.Heatmap(
        baseline.loc[shared_ids], name="Signal (a.u.)", column_title="Baseline subset",
        row_cluster=False, **styles,
    )
    follow_up = ts.Heatmap(
        later.loc[shared_ids, baseline.columns], name="Follow-up signal", column_title="Follow-up",
        row_cluster=False, show_rownames=False, show_heatmap_legend=False,
        **styles,
    )
    comparison = ts.HeatmapList(
        matched_baseline, follow_up, gap_mm=6,
        column_title=f"Follow-up in baseline order  ·  {len(shared_ids)} of {len(ordered_ids)} sensors",
        column_title_gp={"fontsize": 13, "fontface": "bold"}, padding_mm=2,
    )
    return {"baseline": reference, "follow_up": comparison}


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    for key, figure in make_figures().items():
        for fmt in ("png", "svg", "pdf"):
            figure.save(target / f"15_ts_reference_order__{key}.{fmt}")
