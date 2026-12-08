import sys, time
from pathlib import Path

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break

import pandas as pd
from tilesig.annotation import ExpressionAnnotation
from tilesig.renderer import ClusterMapPlotter


def main():
    if len(sys.argv) < 2:
        print("Usage: python visualize.py <parquet_path> [output_svg]")
        sys.exit(1)

    t0 = time.perf_counter()
    parquet_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else parquet_path.with_suffix('.svg')

    print(f"Reading: {parquet_path}")
    df = pd.read_parquet(parquet_path, engine="pyarrow")

    df = df.select_dtypes(include="number").dropna(how="all", axis=0).dropna(how="all", axis=1).fillna(0)
    print(f"  shape: {df.shape}")

    if df.empty:
        print("ERROR: no numeric data")
        sys.exit(1)

    nrows, ncols = df.shape
    out_w = min(ncols, 2000)

    ha_right = ExpressionAnnotation(
        agg="std",
        label="Std",
        side="right",
        height=40,
        fontsize=24,
        plot_color="#00FF00",
    )

    cm = ClusterMapPlotter(
        df=df,
        annotations=[ha_right],
        row_cluster=False,
        col_cluster=False,
        row_dendro=False,
        col_dendro=False,
        rasterized=True,
        show_rownames=False,
        show_colnames=False,
        z_score=False,
        symmetric=False,
        output_width=out_w,
    )

    print(f"Saving: {output_path}")
    cm.save(str(output_path))

    sz_mb = output_path.stat().st_size / 1024 / 1024
    print(f"Done! Size: {sz_mb:.1f}MB  Time: {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()
