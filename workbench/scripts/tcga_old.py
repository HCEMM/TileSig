import sys
import time
import pandas as pd
from pathlib import Path

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break

from tilesig.annotation import BoxplotAnnotation, ExpressionAnnotation, SimpleAnnotation
from tilesig.renderer_old import ClusterMapPlotter


def main():
    start = time.time()
    project_root = current_dir.parent

    print("Loading tcga.parquet ...")
    df = pd.read_parquet(project_root / "data" / "tcga.parquet")
    print(f"  shape: {df.shape}")

    # Output size based on cell count — ~1px per column, square cells
    n_rows, n_cols = df.shape
    out_w = n_cols
    ar = n_rows / n_cols

    # Clinical annotations from clinical_data.tsv
    clinical = pd.read_csv(project_root / "data" / "clinical_data.tsv", sep="\t", index_col=0)
    annot_df = clinical[["gender", "type", "ajcc_pathologic_tumor_stage", "vital_status"]].fillna("unknown").astype(str)
    annot_df = annot_df.replace(r"^\[.*\]$", "unknown", regex=True)

    ha_top_annot = SimpleAnnotation(
        df=annot_df,
        side="top",
        height=16,
        fontsize=8,
    )

    ha_top = ExpressionAnnotation(
        label='top_genes',
        side='right',
        agg='mean',
    )

    ha_bottom = BoxplotAnnotation(
        label='bottom_genes',
        side='bottom',
    )

    n_types = annot_df["type"].nunique()

    cmap = ClusterMapPlotter(
        df=df,
        annotations=[ha_top_annot, ha_top, ha_bottom],
        label='expression',
        show_rownames=False,
        show_colnames=False,
        row_cluster=True,
        col_cluster=True,
        row_dendro=False,
        col_dendro=False,
        cmap='inferno',
        rasterized=True,
        z_score=False,
        col_split=5,
        #col_cluster_map=annot_df["type"],
        row_split=5,
        col_split_gap=1,
        row_split_gap=1,
        #cluster_method='pca_kmeans',
        #cluster_order='avg_asc',
        #cluster_dendrogram=False,
        output_width=out_w,
        aspect_ratio=ar,
    )

    out = project_root / "output" / "tcga_old.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmap.save(out)
    print(f"Done! Saved: {out}  ({time.time() - start:.2f}s)")


if __name__ == "__main__":
    main()
