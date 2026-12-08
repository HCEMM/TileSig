"""Compare input order with sorting by the measured peak position."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figures():
    rng = np.random.default_rng(1508)
    positions = np.arange(-64, 65) / 20
    n_regions = 144
    shuffled = rng.permutation(np.linspace(-2.5, 1.95, n_regions))[:, None]
    center = shuffled + rng.normal(0, 0.05, shuffled.shape)
    width = rng.uniform(0.12, 0.20, shuffled.shape)
    main = rng.uniform(1.30, 1.75, shuffled.shape) * np.exp(-0.5 * ((positions - center) / width) ** 2)
    echo = 0.52 * np.exp(-0.5 * ((positions - center - 0.72) / 0.26) ** 2)
    values = main + echo + rng.uniform(0.02, 0.07, main.shape)
    ids = [f"Region {i:03d}" for i in range(1, n_regions + 1)]
    frame = pd.DataFrame(values, index=ids, columns=positions)

    # Measure one peak bin per row, then sort IDs stably to keep tied bins reproducible.
    peak_bin = pd.Series(positions[values.argmax(axis=1)], index=ids)
    order = peak_bin.sort_values(kind="stable").index.tolist()
    signal = {"Pulse signal": frame}
    original = ts.prepare_signal_heatmap(signal, positions=positions)
    sorted_by_peak = ts.prepare_signal_heatmap(signal, positions=positions, row_order=order)
    assert peak_bin.loc[sorted_by_peak.row_order].is_monotonic_increasing
    pd.testing.assert_frame_equal(original.profiles["Pulse signal"], sorted_by_peak.profiles["Pulse signal"])

    options = dict(
        palettes=ts.colorRamp2([0, 0.65, 1.85], ["#f6f9f9", "#82bbb5", "#124e56"]),
        color_limits=(0, 1.85), profile_limits=(0, 0.40), group_colors={"All": "#245764"},
        position_unit="kb", dpi=220, panel_width_mm=80, height_mm=70, profile_height_mm=24,
        row_title="", render_backend="cpu_tiled",
        column_names_gp={"fontsize": 9}, column_title_gp={"fontsize": 11, "fontface": "bold"},
        heatmap_legend_param={"at": [0, 0.65, 1.85], "title_gp": {"fontsize": 9},
                             "labels_gp": {"fontsize": 8}},
    )
    return {
        "input": ts.SignalHeatmap(original, column_title="Input row order", **options),
        "sorted": ts.SignalHeatmap(sorted_by_peak, column_title="Sorted by peak position", **options),
    }


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    output.mkdir(parents=True, exist_ok=True)
    for variant, plot in make_figures().items():
        for extension in ("png", "svg", "pdf"):
            plot.save(output / f"16_signal_peak_order__{variant}.{extension}")
