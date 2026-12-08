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

from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation, BoxplotAnnotation
from tilesig.renderer import ClusterMapPlotter
from matplotlib.colors import LinearSegmentedColormap, ListedColormap

def load_data():
    project_root = current_dir.parent
    t0 = time.perf_counter()
    df = pd.read_parquet(project_root / 'data' / 'combined_expr.parquet', engine='pyarrow')
    df = df.select_dtypes(include=[np.number])
    df = df.dropna(how='all', axis=0).dropna(how='all', axis=1).fillna(0)
    meta = pd.read_csv(project_root / 'data' / 'meta.tsv', sep='\t', index_col='sample_id')
    meta = meta.reindex(df.columns)
    print(f"Data: {df.shape}  Meta: {meta.shape}  Load: {time.perf_counter()-t0:.2f}s")
    return df, meta

def build_annotations(meta):
    histology_colors = {
        'ASTRO': '#66c2a5', 'ENDO': '#fc8d62', 'VLMC': '#8da0cb',
        'L2_3_IT': '#e78ac3', 'L5_6_NP': '#a6d854', 'L5_ET': '#ffd92f',
        'L5_IT': '#e5c494', 'L6B': '#b3b3b3', 'L6_CT': '#fb8072',
        'L6_IT': '#80b1d3', 'L6_IT_CAR3': '#fdb462',
        'LAMP5': '#b3de69', 'PVALB': '#fccde5', 'SNCG': '#d9d9d9',
        'SST': '#bc80bd', 'SST_CHODL': '#ccebc5', 'VIP': '#ffed6f',
        'MICRO_PVM': '#1f78b4', 'OLIGO': '#33a02c', 'OPC': '#e31a1c',
    }
    cell_type_colors = {
        'Astro': '#66c2a5', 'Endo': '#fc8d62', 'Excit': '#e78ac3',
        'Inhib': '#8da0cb', 'Micro': '#1f78b4', 'Oligo': '#33a02c',
        'OPC': '#e31a1c',
    }
    ha_histology = SimpleAnnotation(df=meta[['histology']], label="Histology", colors=histology_colors, side="top", height=20, fontsize=10)
    ha_celltype = SimpleAnnotation(df=meta[['cell_type']], label="Cell Type", colors=cell_type_colors, side="top", height=20, fontsize=10)
    ha_right = ExpressionAnnotation(agg="mean", label="MeanExpr", side="right", height=30, fontsize=10, plot_color="steelblue")
    ha_bottom = ExpressionAnnotation(agg="max", label="MaxExpr", side="bottom", height=30, fontsize=10, plot_color="#555555")
    return [ha_histology, ha_celltype, ha_right, ha_bottom]

def make_cmap():
    import matplotlib.colors as mcolors
    dark_blue = (0 / 255, 0 / 255, 139 / 255)
    white = (1.0, 1.0, 1.0)
    crimson_red = (220 / 255, 20 / 255, 60 / 255)
    return mcolors.LinearSegmentedColormap.from_list("custom", [(0.0, dark_blue), (0.5, white), (1.0, crimson_red)], N=256)

def run_one(df, meta, annotations, cmap, seed=42, cluster_method='pca_kmeans', z_score=False, row_compression=10, col_compression=1, output_path=None):
    cm = ClusterMapPlotter(
        df=df,
        annotations=annotations,
        rasterized=True,
        row_dendro=False,
        col_dendro=False,
        dendro_power=0.5,
        col_split=5,
        row_split=12,
        col_split_gap=0.5,
        row_split_gap=0.5,
        show_colnames=False,
        show_rownames=False,
        cmap=cmap,
        z_score=z_score,
        row_compression=1,
        col_compression=1,
        row_fontsize=8,
        col_fontsize=8,
        random_state=seed,
        cluster_method=cluster_method,
    )
    t0 = time.perf_counter()
    cm._compute_clustering()
    t_comp = time.perf_counter() - t0
    if output_path:
        t0 = time.perf_counter()
        cm.save(str(output_path))
        t_save = time.perf_counter() - t0
    else:
        t_save = 0
    return {'compute_s': t_comp, 'save_s': t_save, 'total_s': t_comp + t_save}

def main(seed=42):
    project_root = current_dir.parent
    df, meta = load_data()
    annotations = build_annotations(meta)
    cmap = make_cmap()

    histology_colors = {
        'ASTRO': '#66c2a5', 'ENDO': '#fc8d62', 'VLMC': '#8da0cb',
        'L2_3_IT': '#e78ac3', 'L5_6_NP': '#a6d854', 'L5_ET': '#ffd92f',
        'L5_IT': '#e5c494', 'L6B': '#b3b3b3', 'L6_CT': '#fb8072',
        'L6_IT': '#80b1d3', 'L6_IT_CAR3': '#fdb462',
        'LAMP5': '#b3de69', 'PVALB': '#fccde5', 'SNCG': '#d9d9d9',
        'SST': '#bc80bd', 'SST_CHODL': '#ccebc5', 'VIP': '#ffed6f',
        'MICRO_PVM': '#1f78b4', 'OLIGO': '#33a02c', 'OPC': '#e31a1c',
    }

    cell_type_colors = {
        'Astro': '#66c2a5', 'Endo': '#fc8d62', 'Excit': '#e78ac3',
        'Inhib': '#8da0cb', 'Micro': '#1f78b4', 'Oligo': '#33a02c',
        'OPC': '#e31a1c',
    }

    ha_histology = SimpleAnnotation(
        df=meta[['histology']],
        label="Histology",
        colors=histology_colors,
        side="top",
        height=20,
        fontsize=10,
    )

    ha_celltype = SimpleAnnotation(
        df=meta[['cell_type']],
        label="Cell Type",
        colors=cell_type_colors,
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
    cmap = make_cmap()
    out_dir = project_root / 'examples' / 'output' / 'seeds'
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f'singlecell_heatmap_{seed}.svg'
    r = run_one(df, meta, annotations, cmap, seed=seed, output_path=out_path)
    print(f"Saved: {out_path}  ({r['compute_s']:.2f}s + {r['save_s']:.2f}s = {r['total_s']:.2f}s)")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--benchmark', action='store_true', help='run all method configs and compare')
    args = parser.parse_args()

    if args.benchmark:
        gc.collect()
        df, meta = load_data()
        annotations = build_annotations(meta)
        cmap = make_cmap()

        configs = [
            ('pca_kmeans', True,  10),
            ('pca_kmeans', False, 10),
            ('kmeans',     False, 10),
            ('kmeans',     True,  10),
            ('pca_kmeans', False, 1),
        ]

        sep = "-" * 60
        print(f"\n{sep}")
        print(f"{'Method':<16s} {'zscore':>7s} {'Comp':>5s} {'Compute':>9s} {'Save':>7s} {'Total':>9s}")
        print(sep)
        for method, zs, comp in configs:
            gc.collect()
            t0 = time.perf_counter()
            r = run_one(df, meta, annotations, cmap,
                        cluster_method=method, z_score=zs, row_compression=comp, col_compression=1,
                        output_path=None)
            total = time.perf_counter() - t0
            print(f"{method:<16s} {str(zs):>7s} {comp:>5d} {r['compute_s']:>9.4f} {r['save_s']:>7.4f} {total:>9.4f}")
        print(sep)
    else:
        main(seed=args.seed)
