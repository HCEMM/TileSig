import time
import sys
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

def main():
    start_time = time.time()
    print("--- Annotation test ---")

    project_root = current_dir.parent

    # Load data
    df_heatmap = pd.read_csv(project_root / 'data' / 'sclc.txt', sep='\t', index_col=0)
    df_heatmap.index = df_heatmap.index.astype(str).str.strip()
    df_heatmap.columns = df_heatmap.columns.str.strip().str.replace('"', '', regex=False)
    for col in df_heatmap.select_dtypes(include=['object']).columns:
        df_heatmap[col] = df_heatmap[col].astype(str).str.replace('"', '', regex=False).str.strip()

    # Gene filter
    df_genes_raw = pd.read_csv(project_root / 'data' / 'genes.txt', sep='\t')
    df_genes_raw.columns = df_genes_raw.columns.str.strip()
    gene_map = set(df_genes_raw['Symbol'].dropna().unique())

    # Drop metadata columns
    garbage_cols = ['UNIT_ID', 'GeneName', 'GeneAccession', 'EntrezID',
                    'Chromosome', 'Cytoband', 'Start', 'Stop', 'Strand',
                    'CrossHybridization', 'ProbesetType']
    df_heatmap = df_heatmap.drop(columns=garbage_cols, errors='ignore')

    # --- Annotations ---

    # 2. Top: SimpleAnnotation with separate df (categorical)
    df_annot = pd.read_csv(project_root / 'data' / 'annotation.txt', sep='\t', index_col=0)
    common_cols = df_annot.index.intersection(df_heatmap.columns)
    df_annot_filt = df_annot.loc[common_cols, ['NAPY', 'EMT']]
    colors = {'ASCL1': '#FF0000', 'NEUROD1': '#00FF00', 'POU2F3': '#0000FF', 'YAP1': '#FF00FF'}

    ha_simple_df = SimpleAnnotation(
        df=df_annot_filt,
        label="Subtypes",
        colors=colors,
        side="top",
        height=30,
        fontsize=14,
    )

    # 3. Right: ExpressionAnnotation with separate df (mean expression per gene)
    if 'GeneSymbol' in df_heatmap.columns:
        row_mean = df_heatmap.groupby('GeneSymbol').mean(numeric_only=True).mean(axis=1)
    else:
        row_mean = df_heatmap.mean(axis=1, numeric_only=True)
    df_row_bars = pd.DataFrame(row_mean, columns=["GeneAvg"])

    ha_right = ExpressionAnnotation(
        df=df_row_bars,
        label="GeneAvg",
        side="right",
        height=100,
        fontsize=14,
        plot_color="orange",
        background_color="#eeeeee",
    )

    # 4. Bottom: ExpressionAnnotation from heatmap (no df -> agg)
    ha_bottom = ExpressionAnnotation(
        agg="max",
        label="MaxExpr",
        side="bottom",
        height=100,
        fontsize=0,
        plot_color="#555555",
    )

    # 5. Bottom boxplots

    df_numeric = df_heatmap.select_dtypes(include=[np.number])
    sample_names = df_numeric.columns

    # Boxplot from heatmap data (no external df -> uses renderer._matrix_sorted)
    ha_box_heatmap = BoxplotAnnotation(
        label="Boxplot(Data)",
        side="bottom",
        height=40,
        box_color="#88c0d0",
        whisker_color="#444444",
        outlier_color="#ff5722",
        width_frac=0.6,
        show_outliers=False,
        fontsize=10,
    )

    # Boxplot with external random DataFrame
    n_reps = 30
    np.random.seed(123)
    rand_data = np.random.randn(n_reps, len(sample_names)) * 2 + np.random.randn(len(sample_names)) * 0.5
    box_data_external = pd.DataFrame(rand_data, columns=sample_names)

    ha_box_external = BoxplotAnnotation(
        box_data=box_data_external,
        label="Boxplot(Random)",
        side="bottom",
        height=40,
        box_color="#7fb3c8",
        whisker_color="#2e2e2e",
        outlier_color="#cc0000",
        width_frac=0.4,
        show_outliers=True,
        fontsize=10,
    )

    # --- Render ---
    annotations = [ha_simple_df, ha_right, ha_bottom, ha_box_heatmap, ha_box_external]

    cm = ClusterMapPlotter(
        df=df_heatmap,
        label='GeneSymbol',
        df_filter=gene_map,
        annotations=annotations,
        row_dendro=True,
        col_dendro=True,
        dendro_power=0.5,
        col_split=5,
        row_split=5,
        cluster_order='median',
        col_split_gap=0.5,
        row_split_gap=1.0,
        show_colnames=True,
        show_rownames=True,
        cmap='inferno',
        z_score=True,
        row_compression=1,
        col_compression=1,
        row_fontsize=16,
        col_fontsize=16,
        legend_fontsize=16,
        scoring_fontsize=16,
        z_clip_percentile=1,
    )

    output_file = 'output/test_annotations.svg'
    cm.save(output_file)

    elapsed = time.time() - start_time
    print(f"--- Done! Saved: {output_file}")
    print(f"--- Execution time: {elapsed:.4f} seconds ---")

if __name__ == "__main__":
    main()
