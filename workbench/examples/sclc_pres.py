import sys, time, pandas as pd, numpy as np
from pathlib import Path

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break

from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation
from tilesig.renderer import ClusterMapPlotter
import matplotlib.colors as mcolors


def load_sclc(full_data=False):
    project_root = current_dir.parent
    t0 = time.perf_counter()

    df = pd.read_csv(project_root / 'data' / 'sclc.txt', sep='\t', index_col=0)
    df.index = df.index.astype(str).str.strip()
    df.columns = df.columns.str.strip().str.replace('"', '', regex=False)
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].astype(str).str.replace('"', '', regex=False).str.strip()

    garbage = ['UNIT_ID', 'GeneName', 'GeneAccession', 'EntrezID',
               'Chromosome', 'Cytoband', 'Start', 'Stop', 'Strand',
               'CrossHybridization', 'ProbesetType']
    df = df.drop(columns=garbage, errors='ignore')

    annot = pd.read_csv(project_root / 'data' / 'annotation.txt', sep='\t', index_col=0)
    common = annot.index.intersection(df.columns)
    annot = annot.loc[common]

    gene_map = None
    if not full_data:
        genes = pd.read_csv(project_root / 'data' / 'genes.txt', sep='\t')
        genes.columns = genes.columns.str.strip()
        gene_map = set(genes['Symbol'].dropna().unique())

    print(f"SCLC: {df.shape}  samples: {len(common)}  full_data={full_data}  load: {time.perf_counter()-t0:.2f}s")
    return df, annot, gene_map


def make_cmap():
    c = {
        'dark_blue':  (0/255, 0/255, 139/255),
        'blue':       (70/255, 130/255, 180/255),
        'light_blue': (180/255, 210/255, 240/255),
        'white':      (1.0, 1.0, 1.0),
        'light_red':  (250/255, 180/255, 180/255),
        'red':        (220/255, 50/255, 50/255),
        'dark_red':   (139/255, 0/255, 0/255),
    }
    return mcolors.LinearSegmentedColormap.from_list(
        "sclc",
        [(0.0, c['dark_blue']), (0.4, c['light_blue']), (0.5, c['white']),
         (0.6, c['light_red']), (1.0, c['dark_red'])],
        N=256
    )


def build_annotations(annot):
    napy_colors = {
        'ASCL1':   '#E41A1C',
        'NEUROD1': '#377EB8',
        'POU2F3':  '#4DAF4A',
        'YAP1':    '#984EA3',
    }
    emt_colors = {
        'Epithelial':              '#1a9850',
        'Epithelial-Mesenchymal':   '#fee08b',
        'Mesenchymal':             '#d73027',
    }
    ha_napy = SimpleAnnotation(df=annot[['NAPY']], label="SCLC Subtype", colors=napy_colors,
                                side="top", height=30, fontsize=14, element_border=True,
                                element_border_color="#444444", element_border_width=0.4)
    ha_emt = SimpleAnnotation(df=annot[['EMT']], label="EMT Status", colors=emt_colors,
                               side="top", height=24, fontsize=14, element_border=True,
                               element_border_color="#444444", element_border_width=0.4)
    ha_right = ExpressionAnnotation(agg="mean", label="MeanExpr", side="right",
                                     height=36, fontsize=12, plot_color="steelblue",
                                     background_color="#f5f5f5", show_border=True)
    ha_bottom = ExpressionAnnotation(agg="max", label="MaxExpr", side="bottom",
                                      height=30, fontsize=12, plot_color="#555555",
                                      background_color="#f5f5f5", show_border=True)
    return [ha_napy, ha_emt, ha_right, ha_bottom]


def run_pres(cluster_method='pca_kmeans', z_score=True, row_split=4, col_split=4,
             row_compression=None, col_compression=1, z_clip_percentile=1, full_data=False):
    df, annot, gene_map = load_sclc(full_data=full_data)
    cmap = make_cmap()
    annotations = build_annotations(annot)

    # Auto compression for full data
    if row_compression is None:
        n_genes = len(df.index) if gene_map is None else min(len(gene_map), df.shape[0])
        row_compression = max(1, n_genes // 500) if full_data else 1

    cm = ClusterMapPlotter(
        df=df,
        label='GeneSymbol' if not full_data else None,
        df_filter=gene_map,
        annotations=annotations,
        row_dendro=not full_data,
        col_dendro=True,
        dendro_power=0.6,
        col_split=0,
        row_split=0,
        col_split_gap=0.5,
        row_split_gap=0.8,
        show_colnames=True,
        show_rownames=not full_data,
        cmap=cmap,
        z_score=False,
        z_clip_percentile=z_clip_percentile,
        row_compression=row_compression,
        col_compression=col_compression,
        row_fontsize=11,
        col_fontsize=9,
        cluster_dendrogram=True,
        legend_fontsize=13,
        scoring_fontsize=13,
        rasterized=True,
        cluster_method="pca_ward",
        cluster_order="cluster_between_groups",
        dendrogram_mode="mean",
        random_state=42,
    )

    out_dir = current_dir / 'output'
    out_dir.mkdir(parents=True, exist_ok=True)
    fd = "full" if full_data else "markers"
    label = f"{fd}_{cluster_method}_z{int(z_score)}_r{row_split}c{col_split}"
    out_path = out_dir / f"sclc_pres_{label}.svg"
    cm.save(str(out_path))
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="SCLC presentation heatmap")
    parser.add_argument('--method', default='pca_kmeans', help='cluster_method')
    parser.add_argument('--z-score', type=int, default=1, help='z_score (0/1)')
    parser.add_argument('--row-split', type=int, default=4)
    parser.add_argument('--col-split', type=int, default=4)
    parser.add_argument('--clip', type=float, default=1, help='z_clip_percentile')
    parser.add_argument('--row-comp', type=int, default=None, help='row_compression (auto if None)')
    parser.add_argument('--col-comp', type=int, default=1, help='col_compression')
    parser.add_argument('--full-data', action='store_true', help='use all genes (instead of markers)')
    parser.add_argument('--benchmark', action='store_true', help='compare configs')
    args = parser.parse_args()

    if args.benchmark:
        configs = [
            ('pca_kmeans', 1, 4, 4),
            ('kmeans',     0, 4, 4),
        ]
        sep = "-" * 65
        print(sep)
        print(f"{'Method':<16s} {'Z':>3s} {'R/C':>5s} {'Full':>5s} {'Total':>9s}")
        print(sep)
        for m, z, rc, cc in configs:
            t0 = time.perf_counter()
            run_pres(cluster_method=m, z_score=bool(z), row_split=rc, col_split=cc,
                     row_compression=args.row_comp, col_compression=args.col_comp,
                     z_clip_percentile=args.clip, full_data=args.full_data)
            total = time.perf_counter() - t0
            print(f"{m:<16s} {str(z):>3s} {rc}/{cc}    {str(args.full_data):>5s} {total:>9.4f}")
        print(sep)
    else:
        run_pres(cluster_method=args.method, z_score=bool(args.z_score),
                 row_split=args.row_split, col_split=args.col_split,
                 row_compression=args.row_comp, col_compression=args.col_comp,
                 z_clip_percentile=args.clip, full_data=args.full_data)
