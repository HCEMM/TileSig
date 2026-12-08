"""
Demonstrate native PDF export using the same drawing pipeline as SVG.

PdfSink writes directly to a ReportLab canvas and bypasses SVG-to-PDF
conversion with svglib. Raster heatmap blocks are embedded as PNG images.
Dendrograms, annotations, and text remain vector graphics.
"""

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break

from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation
from tilesig.renderer import ClusterMapPlotter

project_root = current_dir.parent
out_dir = current_dir / "output"
out_dir.mkdir(exist_ok=True)

rng = np.random.default_rng(42)
n_rows, n_cols = 400, 200
df = pd.DataFrame(
    rng.standard_normal((n_rows, n_cols)),
    index=[f"gene_{i}" for i in range(n_rows)],
    columns=[f"sample_{i}" for i in range(n_cols)],
)

df_cluster = pd.DataFrame(
    {"Cluster": [f"C{int(v)}" for v in rng.integers(0, 4, n_cols)]},
    index=df.columns,
)
ha = SimpleAnnotation(df=df_cluster, label="Cluster", height=20, side="top")

cm = ClusterMapPlotter(
    df=df,
    annotations=[ha],
    col_split=4,
    row_split=4,
    show_colnames=True,
    show_rownames=True,
    cmap="seismic",
    z_score=True,
    rasterized=True,
    cluster_method="kmeans",
    cluster_order="mean",
    autoscale=True,
    z_score_size=2,
)

out = out_dir / "save_pdf_demo"
for fmt in ("svg", "pdf"):
    t0 = time.perf_counter()
    cm.save(str(out) + f".{fmt}")
    print(f"[{fmt}] save: {time.perf_counter() - t0:.2f}s")
