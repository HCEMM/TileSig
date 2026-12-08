"""Export differently shaped sensor matrices with the same physical cell pitch."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tilesig as ts


def make_figures():
    rng = np.random.default_rng(14101)
    values = rng.normal(0.25, 0.12, (9, 9))
    values[1:5, 2:5] += 0.47
    values[5:8, 6:9] += 0.57
    readings = pd.DataFrame(
        values.clip(0, 1),
        index=[f"Sensor {i:02d}" for i in range(1, 10)],
        columns=[f"T{i}" for i in range(1, 10)],
    )
    ramp = ts.colorRamp2([0, 0.5, 1], ["#f5f8fa", "#90c4bd", "#126459"])
    cell_width_mm, cell_height_mm = 7, 5
    inputs = [
        ("pilot", "Pilot inspection", readings.iloc[:5, :6]),
        ("extended", "Extended inspection", readings),
    ]
    for key, title, matrix in inputs:
        rows, columns = matrix.shape
        plot = ts.Heatmap(
            matrix, name="Load fraction", col=ramp, vmin=0, vmax=1,
            column_title=f"{title}  ·  {rows} × {columns} cells",
            column_title_gp={"fontsize": 11, "fontface": "bold"},
            width_mm=columns * cell_width_mm, height_mm=rows * cell_height_mm,
            dpi=254, rasterized=False, z_score=False, row_cluster=False, col_cluster=False,
            column_names_rot=0, row_names_side="left",
            row_names_gp={"fontsize": 8.5}, column_names_gp={"fontsize": 8.5},
            heatmap_legend_param={"at": [0, 0.5, 1]},
        )
        body = ts.get_component(plot, "heatmap_body")
        np.testing.assert_allclose(
            [body["width_mm"] / columns, body["height_mm"] / rows],
            [cell_width_mm, cell_height_mm],
        )
        yield key, plot


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("figures")
    target.mkdir(parents=True, exist_ok=True)
    for key, figure in make_figures():
        for fmt in ("png", "svg", "pdf"):
            figure.save(target / f"15_ts_cell_size__{key}.{fmt}")
