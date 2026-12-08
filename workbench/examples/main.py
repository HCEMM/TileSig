import time
import sys
import os
from matplotlib import cm
import pandas as pd
import numpy as np # For array operations
from pathlib import Path

# Search parent directories for src and add it to the import path.
current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break
else:
    raise RuntimeError("Cannot find the 'src' directory. Restore this script to its original location in the project.")

# Import annotation and renderer classes
from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation, BoxplotAnnotation
from tilesig.renderer import ClusterMapPlotter

def main():
    start_time = time.time()
    print("--- Complex Heatmap Generator (Fast Mode + OOP Annotations) ---")
    
    # Determine project root (parent of the src folder)
    project_root = current_dir.parent
    
    # Load data
    df_annot = pd.read_csv(project_root / 'data' / 'annotation.txt', sep='\t', index_col=0)
    df_heatmap = pd.read_csv(project_root / 'data' / 'sclc.txt', sep='\t', index_col=0)
    df_genes_raw = pd.read_csv(project_root / 'data' / 'genes.txt', sep='\t')
    df_genes_raw.columns = df_genes_raw.columns.str.strip()
    df_heatmap.index = df_heatmap.index.astype(str).str.strip()
    df_heatmap.columns = df_heatmap.columns.str.strip().str.replace('"', '', regex=False)
    # Also strip quotes from string data in all columns
    for col in df_heatmap.select_dtypes(include=['object']).columns:
        df_heatmap[col] = df_heatmap[col].astype(str).str.replace('"', '', regex=False).str.strip()

    # Gene map for filtering
    gene_map = set(df_genes_raw['Symbol'].dropna().unique())
    print(f" [OK] Gene map created: {len(gene_map)} unique genes.")

    # Data cleaning
    garbage_cols = [
        'UNIT_ID', 'GeneName', 'GeneAccession', 'EntrezID', 
        'Chromosome', 'Cytoband', 'Start', 'Stop', 'Strand', 
        'CrossHybridization', 'ProbesetType'
    ]
    print(f" [MAIN] Cleaning metadata...")
    df_heatmap = df_heatmap.drop(columns=garbage_cols, errors='ignore')

    # Create annotations
    
    colors = {'ASCL1': '#FF0000', 'NEUROD1': '#00FF00', 'POU2F3': '#0000FF', 'YAP1': '#FF00FF'}
    
    # Top bar (SimpleAnnotation)
    cols_to_show = ['NAPY', 'EMT'] 
    valid_cols = [c for c in cols_to_show if c in df_annot.columns]
    
    # Important: synchronize - only keep columns present in heatmap
    # intersection: Keep only common elements, avoids errors
    common_cols = df_annot.index.intersection(df_heatmap.columns)
    df_annot_filtered = df_annot.loc[common_cols, valid_cols]
    print('df_annot_filtered.head()')
    print(df_annot_filtered.head())

    # Unspecified height and font size scale with the heatmap.
    ha_simple = SimpleAnnotation(
        df=df_annot_filtered,
        label="Subtypes",
        colors=colors,
        side="top",
        # Per-element border styling adapts to the heatmap in autoscale mode.
        element_border=True,
    )

    # Bottom bar (ExpressionAnnotation)
    # Average expression across samples (numeric_only=True excludes text columns)
    mean_expr = df_heatmap.mean(axis=0, numeric_only=True)
    
    df_bars = pd.DataFrame(mean_expr, columns=["AvgExpression"])
    df_expr = pd.read_csv(project_root / 'data' / 'genes.txt', sep='\t', index_col=0)
    df_expr.index = df_expr.index.astype(str).str.strip().str.replace('"', '', regex=False)
    # Note: Do not override df_bars.index - it's already correct from mean_expr
    print(df_expr.head())

    ha_barplot = ExpressionAnnotation(
        agg="max",
        label="Expression",
        side="bottom",
        plot_color="#555555",
        ylim=None
    )

    # Boxplot annotation example: per-sample mean distribution summarized per column-block
    # Use numeric columns from df_heatmap (avoid referencing df_heatmap_numeric before it's defined)
    df_heatmap_numeric_local = df_heatmap.select_dtypes(include=[np.number])
    sample_means = df_heatmap_numeric_local.mean(axis=0)
    df_box = pd.DataFrame(sample_means, columns=["SampleMean"])
    # Clean and align index to heatmap columns so annotations match
    df_box.index = df_box.index.astype(str).str.strip()
    # Reindex to heatmap columns order (keep NaN if sample missing)
    df_box = df_box.reindex(df_heatmap.columns)

    ha_box = BoxplotAnnotation(
        #df=df_box,
        # Optional custom source for boxplot distributions:
        # box_data=df_heatmap_numeric_local,
        label="SampleMeanBox",
        side="bottom",
        box_color="#88c0d0",
        whisker_color="#444444",
        outlier_color="#ff5722",
        width_frac=0.6,
        show_outliers=True,
        border_padding=6,
    )

    # Right-side bar (ExpressionAnnotation)
    # Group rows by gene symbol, then average expression per gene
    
    if 'GeneSymbol' in df_heatmap.columns:
        # 1. Group rows by gene symbol (average)
        # Index becomes 'ASCL1', 'NEUROD1', etc.
        df_genes_grouped = df_heatmap.groupby('GeneSymbol').mean(numeric_only=True)
        
        # 2. Calculate row-wise average
        row_mean = df_genes_grouped.mean(axis=1)
    else:
        # If name is already in index, use simple calculation
        row_mean = df_heatmap.mean(axis=1, numeric_only=True)

    df_row_bars = pd.DataFrame(row_mean, columns=["GeneAvg"])
    
    # Clean index for safety
    df_row_bars.index = df_row_bars.index.astype(str).str.strip()
    
    ha_right = ExpressionAnnotation(
        df=df_row_bars,
        plot_color="orange",
        background_color="#eeeeee",
        side="right",
        show_border=True,
    )

    # Plotter initialization
    # Important: Use numeric-only data to avoid issues during rendering
    
    # Filter to only numeric columns
    df_heatmap_numeric = df_heatmap.select_dtypes(include=[np.number])
    # Troubleshooting: Why doesn't the right side work?
    print("\n--- Troubleshooting right-side bar ---")
    
    # 1. What are we trying to render?
    print(f"Annotation (ha_right) size: {df_row_bars.shape}")
    print(f"Annotation first 5 indices: {list(df_row_bars.index[:5])}")
    print(f"Annotation first 5 values:\n{df_row_bars.iloc[:5].values.flatten()}")

    # 2. What are we matching with? (Heatmap)
    # Important: Heatmap indices must be clean!
    print(f"Heatmap (df_heatmap) size: {df_heatmap.shape}")
    print(f"Heatmap first 5 indices:   {list(df_heatmap.index[:5])}")
    
    # 3. Is there a match?
    common = df_heatmap.index.intersection(df_row_bars.index)
    print(f"Number of common genes: {len(common)} (This MUST match!)")
    
    if len(common) == 0:
        print(" [!!!] CRITICAL ERROR: No common genes! Indices don't match!")
        print("       Hint: Maybe one has spaces? 'GENE' vs 'GENE '")
    else:
        print(" [OK] Match found, rendering should work.")
    
    print("-" * 50 + "\n")

    # Plotter initialization
    cm = ClusterMapPlotter(
        df=df_heatmap, 
        label='GeneSymbol',
        df_filter=gene_map, 
        
        # Order matters: Top strip, then heatmap, then bottom barplot
        annotations=[ha_simple, ha_barplot, ha_box, ha_right], 
        row_dendro=True,
        col_dendro=True,
        dendro_power=0.5,
        col_split=4, 
        row_split=4, 
        col_split_gap=0.5, 
        row_split_gap=0.5,
        # Enable column names (will appear below heatmap)
        show_colnames=True,  
        show_rownames=True,
        
        cmap='vlag',
        # vmin/vmax auto-scale to actual data range when z_score=True
        z_score=True,
        row_compression=1,
        col_compression=1,

        # Autoscaling grows the heatmap to output_width and scales text and bars to match.
        autoscale=True,
        output_width=4000,

        heatmap_element_border=True, 
        heatmap_element_border_color="#222222", 
        heatmap_element_border_width=0.6,
        cluster_method="pca_kmeans",
        cluster_order='cluster_between_groups',
        random_state=42,
        z_score_size=1,
    )

    # Save output
    output_file = 'output/main.svg'
    cm.save(output_file)

    elapsed = time.time() - start_time
    print(f"--- Done! Saved: {output_file}")
    print(f"--- Execution time: {elapsed:.4f} seconds ---")

if __name__ == "__main__":
    main()
