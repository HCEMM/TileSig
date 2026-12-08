"""
convert.py — Convert all.h5ad to CSV format(s).

Usage:
    python convert.py                          # exports obs.csv, var.csv, expr_sample.csv
    python convert.py --full                   # exports the full expression matrix (WARNING: huge!)
    python convert.py --expr                   # exports only a sample (first 100 cells × first 1000 genes)
    python convert.py --obs                    # exports only obs.csv
    python convert.py --var                    # exports only var.csv
"""

import argparse
import sys
from pathlib import Path

# ── dependency check ─────────────────────────────────────────────────────────
try:
    import anndata as ad
    import pandas as pd
    from scipy import sparse as sp
except ImportError:
    print(" [!] Required packages are missing.")
    print("     Install them with: pip install anndata pandas scipy")
    sys.exit(1)

H5AD_PATH = Path(__file__).resolve().parent / "data" / "all.h5ad"
OUT_DIR = Path(__file__).resolve().parent / "data"


def read_adata():
    print(f"Reading: {H5AD_PATH}")
    adata = ad.read_h5ad(str(H5AD_PATH))
    print(f"  Shape: {adata.shape}")
    print(f"  X type: {type(adata.X).__name__}")
    return adata


def export_obs(adata):
    """Export observations (cell metadata) as CSV."""
    path = OUT_DIR / "obs.csv"
    print(f"Exporting obs ({adata.obs.shape}) -> {path}")
    adata.obs.to_csv(path)
    print("  Done.")


def export_var(adata):
    """Export variables (gene/feature metadata) as CSV."""
    path = OUT_DIR / "var.csv"
    print(f"Exporting var ({adata.var.shape}) -> {path}")
    adata.var.to_csv(path)
    print("  Done.")


def export_expr(adata, n_cells=None, n_genes=None):
    """
    Export the expression matrix as a CSV.

    If n_cells / n_genes are given, only the first N rows/columns are exported
    (useful for a quick preview). By default exports a small sample.
    """
    X = adata.X
    if sp.issparse(X):
        X = X.toarray()

    cells = adata.obs_names[:n_cells] if n_cells else adata.obs_names
    genes = adata.var_names[:n_genes] if n_genes else adata.var_names

    df = pd.DataFrame(
        X[: len(cells), : len(genes)],
        index=cells,
        columns=genes,
    )

    suffix = ""
    if n_cells or n_genes:
        suffix = f"_sample"
        if n_cells and n_cells < adata.n_obs:
            suffix += f"_{n_cells}cells"
        if n_genes and n_genes < adata.n_vars:
            suffix += f"_{n_genes}genes"

    path = OUT_DIR / f"expr{suffix}.csv"
    print(f"Exporting expression ({df.shape}) -> {path}")
    df.to_csv(path)
    print("  Done.")


def main():
    parser = argparse.ArgumentParser(description="Convert all.h5ad to CSV.")
    parser.add_argument("--full", action="store_true", help="Export full expression matrix (may be huge!)")
    parser.add_argument("--expr", action="store_true", help="Export expression sample (default: first 100 cells × 1000 genes)")
    parser.add_argument("--obs", action="store_true", help="Export obs.csv only")
    parser.add_argument("--var", action="store_true", help="Export var.csv only")
    parser.add_argument("--n-cells", type=int, default=100, help="Number of cells for expression sample")
    parser.add_argument("--n-genes", type=int, default=1000, help="Number of genes for expression sample")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Determine what to export
    do_obs = args.obs or args.full or not any([args.expr, args.var])
    do_var = args.var or args.full or not any([args.expr, args.obs])
    do_expr = args.expr or args.full

    adata = read_adata()

    if do_obs:
        export_obs(adata)

    if do_var:
        export_var(adata)

    if do_expr:
        if args.full:
            export_expr(adata)
        else:
            export_expr(adata, n_cells=args.n_cells, n_genes=args.n_genes)

    print("\nAll exports complete.")


if __name__ == "__main__":
    main()
