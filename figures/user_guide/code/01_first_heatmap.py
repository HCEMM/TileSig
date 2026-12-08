"""Chapter 1: installation check and first heatmap."""
from pathlib import Path
import pandas as pd
import tilesig as ts

values = pd.DataFrame(
    [[-2, -1, 0, 1, 2],
     [2, 1, 0, -1, -2],
     [-1, 0, 2, 0, -1],
     [0, 1, -1, 2, 0]],
    index=["Feature A", "Feature B", "Feature C", "Feature D"],
    columns=["Sample 1", "Sample 2", "Sample 3", "Sample 4", "Sample 5"],
    dtype=float,
)
colours = ts.colorRamp2([-2, 0, 2], ["#2166ac", "#ffffff", "#b2182b"])
plot = ts.Heatmap(
    values, name="Value", col=colours,
    z_score=False, ordering=None,
    row_dendrogram="none", column_dendrogram="none",
    width=90, height=55, dpi=160, use_gpu=False,
)
output = Path("heatmap-output")
output.mkdir(parents=True, exist_ok=True)
for extension in ("png", "svg", "pdf"):
    plot.save(output / f"first_heatmap.{extension}")
