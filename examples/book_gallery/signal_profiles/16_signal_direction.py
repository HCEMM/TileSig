"""Orient the rows so positive offsets follow a simulated direction of travel."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figure():
    rng = np.random.default_rng(1507)
    positions = np.arange(-40, 41) / 10
    n_regions = 132
    ids = [f"Region {i:03d}" for i in range(1, n_regions + 1)]
    groups = pd.Series(np.repeat(["Forward", "Reverse"], n_regions // 2), index=ids)
    reverse = groups.eq("Reverse").to_numpy()
    # Both groups have a downstream pulse and a weaker shoulder close to zero.
    center = rng.normal(1.45, 0.23, (n_regions, 1))
    amplitude = rng.uniform(0.9, 1.65, (n_regions, 1))
    pulse = np.exp(-0.5 * ((positions - center) / 0.44) ** 2)
    shoulder = 0.36 * np.exp(-0.5 * ((positions - 0.25) / 0.31) ** 2)
    values = amplitude * (pulse + shoulder) + rng.uniform(0.02, 0.06, pulse.shape)
    recorded = values.copy()
    recorded[reverse] = recorded[reverse, ::-1]
    oriented = recorded.copy()
    oriented[reverse] = oriented[reverse, ::-1]
    np.testing.assert_array_equal(oriented, values)
    matrices = {
        "As recorded": pd.DataFrame(recorded, index=ids, columns=positions),
        "Oriented to travel": pd.DataFrame(oriented, index=ids, columns=positions),
    }
    data = ts.prepare_signal_heatmap(matrices, positions=positions, row_groups=groups)
    np.testing.assert_allclose(
        data.profiles["As recorded"]["Reverse"].to_numpy()[::-1],
        data.profiles["Oriented to travel"]["Reverse"],
    )
    plot = ts.SignalHeatmap(
        data, palettes=ts.colorRamp2([0, 0.9, 1.8], ["#f7faf9", "#92c9bd", "#0e6155"]),
        color_limits=(0, 1.8), profile_limits=(0, 1.8),
        shared_color_scale=True, shared_profile_scale=True,
        group_colors={"Forward": "#1d6057", "Reverse": "#745792"},
        position_unit="kb", dpi=220, panel_width_mm=66, height_mm=65, profile_height_mm=22,
        gap_mm=8, row_gap_mm=1.6, render_backend="cpu_tiled",
        column_names_gp={"fontsize": 8.5}, column_title_gp={"fontsize": 11, "fontface": "bold"},
        heatmap_legend_param={"title": "Signal (a.u.)", "at": [0, 0.9, 1.8],
                             "title_gp": {"fontsize": 9}, "labels_gp": {"fontsize": 8}},
    )
    # Mark the shared zero bin in both panels.
    for name in matrices:
        ts.decorate_component(
            plot, f"{name}/heatmap_body",
            lambda ctx: ctx.line(0.5, 0, 0.5, 1, color="#53677a", width=1.5),
        )
    return plot


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    plot = make_figure()
    for extension in ("png", "svg", "pdf"):
        plot.save(output / f"16_signal_direction__oriented.{extension}")
