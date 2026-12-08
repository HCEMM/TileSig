import sys
import time
import gc
import pandas as pd
import numpy as np
from pathlib import Path

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break

from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation
from tilesig.renderer import ClusterMapPlotter


def main():
    t0 = time.perf_counter()
    project_root = current_dir.parent

    print("Loading var.csv ...")
    var = pd.read_csv(project_root / "data" / "var.csv", index_col=0)
    var.columns = var.columns.str.strip()
    var = var[var["feature_biotype"] == "gene"]
    var = var.sort_values("n_cells", ascending=False)
    top_n = 5000000
    sel_genes = var.index[:top_n].tolist()
    print(f"  selected {len(sel_genes)} genes")

    print("Loading obs.csv ...")
    obs = pd.read_csv(
        project_root / "data" / "obs.csv", index_col=0, on_bad_lines="skip"
    )
    obs.columns = obs.columns.str.strip()
    print(f"  obs shape: {obs.shape}")

    max_cells_total = 10000
    rng = np.random.default_rng(42)
    sampled = rng.choice(obs.index, min(max_cells_total, len(obs)), replace=False)
    obs = obs.loc[sampled]
    sel_cells = set(obs.index.tolist())
    print(f"  sampled {len(sel_cells)} cells")

    # Read expr.csv chunked, selecting only desired columns
    print("Loading expr.csv (selected genes) ...")
    chunks = []
    for chunk in pd.read_csv(
        project_root / "data" / "expr.csv",
        index_col=0,
        chunksize=5000,
        low_memory=False,
    ):
        # Keep only desired columns (genes)
        keep_cols = [c for c in sel_genes if c in chunk.columns]
        if not keep_cols:
            continue
        chunk = chunk[keep_cols]
        # Keep only desired cells
        chunk = chunk.loc[chunk.index.intersection(sel_cells)]
        if len(chunk):
            chunks.append(chunk)
        del chunk
        gc.collect()
    if not chunks:
        print("ERROR: no data loaded!")
        return
    expr = pd.concat(chunks).astype(np.float32)
    del chunks
    gc.collect()
    print(f"  expr shape: {expr.shape}")

    # Transpose: genes as rows, cells as columns
    mat = expr.T
    del expr
    gc.collect()
    print(f"  mat shape (genes x cells): {mat.shape}")

    # Add readable gene names
    gene_names = var.loc[sel_genes].dropna(subset=["feature_name"])["feature_name"]
    common = mat.index.intersection(gene_names.index)
    mat = mat.loc[common]
    new_idx = gene_names.loc[common].str.upper().str.strip()
    mat.index = new_idx.values
    print(f"  final mat shape: {mat.shape}")

    # Build annotations
    obs = obs.loc[mat.columns]
    broad_cts = obs["broad_celltype"].unique()
    broad_colors = {}
    for i, ct in enumerate(broad_cts):
        h = (i * 137) % 360
        c = __import__("colorsys").hsv_to_rgb(h / 360, 0.6, 0.9)
        broad_colors[ct] = f"#{int(c[0]*255):02x}{int(c[1]*255):02x}{int(c[2]*255):02x}"

    ha_celltype = SimpleAnnotation(
        df=obs[["broad_celltype"]],
        label="Cell Type",
        colors=broad_colors,
        side="top",
        height=20,
        fontsize=10,
    )

    ha_right = ExpressionAnnotation(
        agg="mean",
        label="MeanExpr",
        side="right",
        height=30,
        fontsize=10,
        plot_color="steelblue",
    )

    ha_bottom = ExpressionAnnotation(
        agg="max",
        label="MaxExpr",
        side="bottom",
        height=30,
        fontsize=10,
        plot_color="#555555",
    )

    print(f"\nRendering heatmap ({mat.shape[0]} genes x {mat.shape[1]} cells) ...")

    cm = ClusterMapPlotter(
        df=mat,
        annotations=[ha_celltype, ha_right, ha_bottom],
        row_cluster=True,
        col_cluster=True,
        cluster_method="pca_kmeans",
        col_split=5,
        row_split=10,
        col_split_gap=0.5,
        row_split_gap=0.5,
        row_dendro=False,
        col_dendro=False,
        show_colnames=False,
        show_rownames=True,
        cmap="seismic",
        z_score=False,
        row_compression=1,
        col_compression=1,
        row_fontsize=6,
        col_fontsize=6,
        random_state=42,
    )

    output_path = project_root / "examples" / "output" / "show_heatmap.svg"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cm.save(str(output_path))
    elapsed = time.perf_counter() - t0
    print(f"\nDone! Saved: {output_path}")
    print(f"Time: {elapsed:.2f}s")


if __name__ == "__main__":
    main()
