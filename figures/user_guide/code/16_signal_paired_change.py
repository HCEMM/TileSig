"""Show where the same simulated regions lose and gain signal."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(1506)
    positions = np.arange(-40, 41) / 10
    region_ids = [f"Region {i:03d}" for i in range(1, 121)]
    group_names = ["Earlier shift", "Later shift"]
    groups = pd.Series(np.repeat(group_names, 60), index=region_ids)
    location = rng.normal(0, 0.18, (len(region_ids), 1))
    width = rng.uniform(0.42, 0.57, (len(region_ids), 1))
    amplitude = rng.uniform(1.35, 1.85, (len(region_ids), 1))
    background = rng.uniform(0.03, 0.08, (len(region_ids), len(positions)))
    shift = np.where(groups.eq(group_names[0]), -1.25, 1.25)[:, None]

    def pulse(center):
        return background + amplitude * np.exp(-0.5 * ((positions - center) / width) ** 2)

    baseline = pd.DataFrame(pulse(location), index=region_ids, columns=positions)
    follow_up = pd.DataFrame(pulse(location + shift), index=region_ids, columns=positions)
    follow_up = follow_up.sample(frac=1, random_state=1506)
    change = follow_up.loc[baseline.index, baseline.columns] - baseline
    panels = {"Baseline": baseline, "Follow-up": follow_up, "Change": change}
    data = ts.prepare_signal_heatmap(panels, positions=positions, row_groups=groups)
    means = data.profiles
    for group in group_names:
        np.testing.assert_allclose(
            means["Change"][group], means["Follow-up"][group] - means["Baseline"][group],
            atol=1e-12,
        )
    signal_ramp = ts.colorRamp2([0, 1, 2], ["#f7faf9", "#90c8bb", "#125d53"])
    change_ramp = ts.colorRamp2([-2, 0, 2], ["#a8542f", "#f8f9f9", "#16756b"])
    plot = ts.SignalHeatmap(
        data,
        palettes={"Baseline": signal_ramp, "Follow-up": signal_ramp, "Change": change_ramp},
        color_limits={"Baseline": (0, 2), "Follow-up": (0, 2), "Change": (-2, 2)},
        profile_limits={"Baseline": (0, 2), "Follow-up": (0, 2), "Change": (-2, 2)},
        group_colors={"Earlier shift": "#344d70", "Later shift": "#a75e37"},
        position_unit="kb", dpi=220, panel_width_mm=49, height_mm=64, profile_height_mm=24,
        gap_mm=7, row_gap_mm=1.6, render_backend="cpu_tiled",
        column_names_gp={"fontsize": 8.5}, column_title_gp={"fontsize": 11, "fontface": "bold"},
        heatmap_legend_param={"title_gp": {"fontsize": 9}, "labels_gp": {"fontsize": 8}},
    )
    # Baseline and follow-up share an identical colour mapping.
    plot.heatmaps[0].heatmap_name = "Signal (a.u.)"
    plot.heatmaps[1].show_heatmap_legend = False
    return plot


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for extension in ("png", "svg", "pdf"):
        plot.save(output / f"16_signal_paired_change__paired.{extension}")
