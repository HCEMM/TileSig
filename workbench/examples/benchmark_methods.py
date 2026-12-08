import time
import sys
import os
import gc
import json
import psutil
import threading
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

PROC = psutil.Process(os.getpid())
OUT_DIR = current_dir / "output" / "benchmark_methods"


def generate_organic_data(rows, cols, seed=42):
    rng = np.random.RandomState(seed)
    data = rng.randn(rows, cols).astype(np.float32) * 0.5
    data += rng.randn(rows, 1).astype(np.float32) * 1.5
    data += rng.randn(1, cols).astype(np.float32) * 0.8
    n_clusters = 5
    nk = min(n_clusters - 1, max(1, rows // 50), max(1, cols // 10))
    if nk > 0:
        cut_r = np.sort(rng.choice(np.arange(1, rows), min(nk, rows - 1), replace=False))
        cut_c = np.sort(rng.choice(np.arange(1, cols), min(nk, cols - 1), replace=False))
    else:
        cut_r = cut_c = np.array([], dtype=int)
    row_bounds = np.concatenate(([0], np.sort(cut_r), [rows]))
    col_bounds = np.concatenate(([0], np.sort(cut_c), [cols]))
    for i in range(n_clusters):
        s = rng.normal(2.0, 0.5)
        if i % 2 != 0:
            s *= -1
        data[row_bounds[i]:row_bounds[i+1], col_bounds[i]:col_bounds[i+1]] += s
    col_names = [f"Sample_{i}" for i in range(cols)]
    row_names = [f"Gene_{i}" for i in range(rows)]
    return pd.DataFrame(data, index=row_names, columns=col_names)


def run_single(m, df, clusters, out_path, batch_size=None, n_init=1):
    """Run one method and return (result_dict)."""
    ha_top = SimpleAnnotation(df=pd.DataFrame({'g': ['A'] * df.shape[1]}, index=df.columns), label="Group", side="top", height=16, fontsize=10)
    ha_right = ExpressionAnnotation(agg="mean", label="Mean", side="right", height=24, fontsize=10, plot_color="steelblue")
    ha_bottom = ExpressionAnnotation(agg="max", label="Max", side="bottom", height=24, fontsize=10, plot_color="#555555")

    cm = ClusterMapPlotter(
        df=df,
        annotations=[ha_top, ha_right, ha_bottom],
        col_split=clusters,
        row_split=clusters,
        cluster_method=m,
        z_score=True,
        rasterized=True,
        row_dendro=False,
        col_dendro=False,
        show_colnames=False,
        show_rownames=False,
        kmeans_batch_size=batch_size,
        kmeans_n_init=n_init,
    )

    t0 = time.perf_counter()
    cm._compute_clustering()
    t_compute = time.perf_counter() - t0

    t0 = time.perf_counter()
    cm.save(str(out_path))
    t_save = time.perf_counter() - t0

    del cm
    gc.collect()

    return {
        'method': m,
        'compute_s': round(t_compute, 4),
        'save_s': round(t_save, 4),
        'total_s': round(t_compute + t_save, 4),
        'data_mb': round(df.values.nbytes / 1024 / 1024, 1),
        'n_breaks_r': 0,
        'n_breaks_c': 0,
        'has_dendro': False,
    }


def run():
    import argparse
    parser = argparse.ArgumentParser(description="Benchmark kmeans vs pca_kmeans")
    parser.add_argument('--rows', type=int, default=10000)
    parser.add_argument('--cols', type=int, default=500)
    parser.add_argument('--clusters', type=int, default=5)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--no-svg', action='store_true')
    parser.add_argument('--batch-size', type=int, default=None, help='KMeans batch size (smaller = less RAM)')
    parser.add_argument('--n-init', type=int, default=1, help='KMeans n_init (1 fastest)')
    args = parser.parse_args()

    methods = ['kmeans', 'pca_kmeans']
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate data once
    print(f"Generating {args.rows}x{args.cols} data...")
    df = generate_organic_data(args.rows, args.cols, seed=args.seed)
    print(f"Data: {df.shape} ({df.values.nbytes/1024/1024:.1f} MB)")

    sep = "-" * 70
    print(f"\n{sep}")
    print(f"{'Method':<16s} {'Compute':>9s} {'Save':>7s} {'Total':>9s} {'PeakRSS':>9s} {'BrkR/C':>8s} {'Dendro':>7s}")
    print(sep)

    for m in methods:
        out_path = OUT_DIR / f"{m}.svg" if not args.no_svg else None

        # Peak RSS monitoring thread
        peak_rss = [0]
        stop = [False]
        def monitor():
            while not stop[0]:
                rss = PROC.memory_info().rss
                if rss > peak_rss[0]:
                    peak_rss[0] = rss
                time.sleep(0.02)
        t = threading.Thread(target=monitor, daemon=True)
        t.start()

        result = run_single(m, df, args.clusters, out_path)

        stop[0] = True
        t.join()
        peak_mb = round(peak_rss[0] / 1024 / 1024, 1)

        print(f"{m:<16s} {result['compute_s']:>9.4f} {result['save_s']:>7.4f} {result['total_s']:>9.4f} "
              f"{peak_mb:>9.1f} {'--':>8s} {'--':>7s}")

    print(sep)
    print(f"SVGs in: {OUT_DIR}")


if __name__ == "__main__":
    sys.setrecursionlimit(100000)
    run()
