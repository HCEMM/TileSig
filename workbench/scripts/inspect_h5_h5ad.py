#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
inspect_h5_h5ad.py

Detailed console inspector for .h5 / .hdf5 / .h5ad files.

Main use cases:
  - CrossNN HDF5 files:
      Dx, exprValues, geneIDs, sampleIDs
  - AnnData H5AD files:
      X, obs, var, layers, obsm, varm, uns, raw
  - Generic HDF5 hierarchy inspection

Usage:
  PyCharm:
      edit CONFIG["input_files"] and run

  Command line:
      python inspect_h5_h5ad.py /path/to/file.h5ad
      python inspect_h5_h5ad.py /path/to/file.h5 /path/to/another.h5ad
"""

import os
import sys
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import h5py
import numpy as np
import pandas as pd


# =============================================================================
# CONFIG
# =============================================================================
CONFIG = {
    "input_files": [
        "data/all.h5ad"
    ],

    "prefer_anndata_for_h5ad": True,

    "max_hdf5_depth": 6,
    "max_items_per_group": 50,
    "max_preview_values": 12,
    "max_preview_rows": 8,
    "max_value_counts": 30,
    "max_columns_to_describe": 250,

    "matrix_sample_rows": 1000,
    "matrix_sample_cols": 1000,
    "random_seed": 42,

    "print_all_obs_columns": True,
    "print_all_var_columns": True,

    "candidate_column_keywords": [
        "cell", "type", "label", "annotation", "ann", "cluster", "leiden",
        "louvain", "tumor", "malig", "normal", "disease", "condition",
        "histology", "tissue", "organ", "sample", "donor", "patient",
        "study", "dataset", "batch", "source", "species", "sex", "age",
        "diagnosis", "subtype", "class", "group"
    ],

    "crossnn_keys": {
        "label": "Dx",
        "expr": "exprValues",
        "gene": "geneIDs",
        "sample": "sampleIDs",
    },

    "write_txt_report": True,
    "report_dir": "inspection_reports",
}


# =============================================================================
# Console helper
# =============================================================================
class Console:
    def __init__(self):
        self.lines: List[str] = []

    def write(self, text: str = ""):
        print(text)
        self.lines.append(str(text))

    def section(self, title: str):
        self.write("\n" + "=" * 90)
        self.write(f"🔷 {title}")
        self.write("=" * 90)

    def subsection(self, title: str):
        self.write("\n" + "-" * 90)
        self.write(f"🔹 {title}")
        self.write("-" * 90)

    def small(self, title: str):
        self.write(f"\n📌 {title}")

    def save(self, path: str):
        ensure_dir(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(self.lines))


def ensure_dir(path: str):
    if path:
        os.makedirs(path, exist_ok=True)


def human_bytes(n: Optional[float]) -> str:
    if n is None or not np.isfinite(n):
        return "NA"
    n = float(n)
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while n >= 1024 and i < len(units) - 1:
        n /= 1024.0
        i += 1
    return f"{n:.2f} {units[i]}"


def safe_decode(x: Any) -> str:
    if isinstance(x, bytes):
        try:
            return x.decode("utf-8")
        except Exception:
            return str(x)
    return str(x)


def safe_array_preview(arr: Any, max_values: int = 12) -> List[str]:
    try:
        a = np.asarray(arr)
        if a.ndim == 0:
            return [safe_decode(a.item())]
        flat = a.ravel()
        n = min(len(flat), max_values)
        return [safe_decode(x) for x in flat[:n]]
    except Exception as e:
        return [f"<preview failed: {e}>"]


def shape_to_str(shape: Any) -> str:
    try:
        return " × ".join(map(str, tuple(shape)))
    except Exception:
        return str(shape)


def is_numeric_dtype(dtype: Any) -> bool:
    try:
        return np.issubdtype(dtype, np.number)
    except Exception:
        return False


def summarize_numeric_vector(x: np.ndarray) -> Dict[str, Any]:
    x = np.asarray(x)
    if not np.issubdtype(x.dtype, np.number):
        return {}

    x = x.astype(float).ravel()
    finite = np.isfinite(x)
    x = x[finite]

    if x.size == 0:
        return {
            "n_finite": 0,
            "min": np.nan,
            "q01": np.nan,
            "q05": np.nan,
            "median": np.nan,
            "mean": np.nan,
            "q95": np.nan,
            "q99": np.nan,
            "max": np.nan,
            "std": np.nan,
        }

    return {
        "n_finite": int(x.size),
        "min": float(np.nanmin(x)),
        "q01": float(np.nanpercentile(x, 1)),
        "q05": float(np.nanpercentile(x, 5)),
        "median": float(np.nanmedian(x)),
        "mean": float(np.nanmean(x)),
        "q95": float(np.nanpercentile(x, 95)),
        "q99": float(np.nanpercentile(x, 99)),
        "max": float(np.nanmax(x)),
        "std": float(np.nanstd(x)),
    }


def print_numeric_summary(c: Console, stats: Dict[str, Any], prefix: str = "   "):
    order = ["n_finite", "min", "q01", "q05", "median", "mean", "q95", "q99", "max", "std"]
    for k in order:
        v = stats.get(k, np.nan)
        if isinstance(v, float):
            c.write(f"{prefix}{k:>8}: {v:.6g}")
        else:
            c.write(f"{prefix}{k:>8}: {v}")


def looks_like_label_column(name: str, cfg: dict) -> bool:
    n = str(name).lower()
    return any(k.lower() in n for k in cfg["candidate_column_keywords"])


def value_counts_text(s: pd.Series, max_rows: int = 30) -> str:
    try:
        vc = s.astype("object").where(s.notna(), "<NA>").astype(str).value_counts(dropna=False).head(max_rows)
        return vc.to_string()
    except Exception as e:
        return f"<value_counts failed: {e}>"


# =============================================================================
# Matrix sampling
# =============================================================================
def sample_2d_indices(n_rows: int, n_cols: int, max_rows: int, max_cols: int, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    rr_n = min(max_rows, n_rows)
    cc_n = min(max_cols, n_cols)

    rows = np.arange(n_rows) if rr_n == n_rows else np.sort(rng.choice(n_rows, size=rr_n, replace=False))
    cols = np.arange(n_cols) if cc_n == n_cols else np.sort(rng.choice(n_cols, size=cc_n, replace=False))
    return rows, cols


def dense_or_sparse_to_numpy(x: Any) -> np.ndarray:
    try:
        import scipy.sparse as sp
        if sp.issparse(x):
            return x.toarray()
    except Exception:
        pass

    if hasattr(x, "toarray"):
        try:
            return x.toarray()
        except Exception:
            pass

    return np.asarray(x)


def sample_matrix_from_h5_dataset(ds: h5py.Dataset, cfg: dict) -> Optional[np.ndarray]:
    try:
        if len(ds.shape) != 2:
            return None

        n_rows, n_cols = ds.shape
        rows, cols = sample_2d_indices(
            n_rows,
            n_cols,
            int(cfg["matrix_sample_rows"]),
            int(cfg["matrix_sample_cols"]),
            int(cfg["random_seed"]),
        )

        return np.asarray(ds[rows, :][:, cols])
    except Exception:
        try:
            r = min(int(cfg["matrix_sample_rows"]), ds.shape[0])
            cc = min(int(cfg["matrix_sample_cols"]), ds.shape[1])
            return np.asarray(ds[:r, :cc])
        except Exception:
            return None


def describe_matrix_sample(c: Console, name: str, sample: Optional[np.ndarray], total_shape: Optional[Tuple[int, int]] = None):
    if sample is None:
        c.write(f"   {name}: matrix sample unavailable")
        return

    arr = np.asarray(sample)
    if arr.size == 0:
        c.write(f"   {name}: empty sample")
        return

    c.write(f"   sample shape : {shape_to_str(arr.shape)}")
    c.write(f"   sample dtype  : {arr.dtype}")

    if not is_numeric_dtype(arr.dtype):
        c.write("   non-numeric matrix sample")
        c.write(f"   preview: {safe_array_preview(arr, max_values=CONFIG['max_preview_values'])}")
        return

    n_total = arr.size
    n_nan = int(np.isnan(arr).sum()) if np.issubdtype(arr.dtype, np.floating) else 0
    n_finite = int(np.isfinite(arr).sum())
    n_zero = int((arr == 0).sum())
    n_nonzero = int(n_total - n_zero)

    c.write(f"   finite values: {n_finite:,} / {n_total:,}")
    c.write(f"   NaN values   : {n_nan:,} / {n_total:,}")
    c.write(f"   zeros        : {n_zero:,} / {n_total:,} ({n_zero / n_total:.2%})")
    c.write(f"   non-zeros    : {n_nonzero:,} / {n_total:,} ({n_nonzero / n_total:.2%})")

    stats = summarize_numeric_vector(arr)
    print_numeric_summary(c, stats)

    if total_shape is not None:
        density = n_nonzero / n_total
        total_entries = int(total_shape[0]) * int(total_shape[1])
        approx_nnz = density * total_entries
        c.write(f"   approx density      : {density:.4%}")
        c.write(f"   approx total entries: {total_entries:,}")
        c.write(f"   approx non-zero     : {approx_nnz:,.0f}")


# =============================================================================
# Generic HDF5 inspection
# =============================================================================
def h5_dataset_size_bytes(ds: h5py.Dataset) -> Optional[int]:
    try:
        return int(np.prod(ds.shape) * ds.dtype.itemsize)
    except Exception:
        return None


def inspect_h5_dataset(c: Console, name: str, ds: h5py.Dataset, cfg: dict, indent: str = ""):
    shape = tuple(ds.shape)
    dtype = ds.dtype

    c.write(f"{indent}📄 DATASET: {name}")
    c.write(f"{indent}   shape       : {shape_to_str(shape)}")
    c.write(f"{indent}   dtype       : {dtype}")
    c.write(f"{indent}   est. size   : {human_bytes(h5_dataset_size_bytes(ds))}")

    try:
        c.write(f"{indent}   compression : {ds.compression}")
    except Exception:
        pass

    try:
        if len(ds.attrs) > 0:
            c.write(f"{indent}   attrs       : {list(ds.attrs.keys())[:20]}")
    except Exception:
        pass

    try:
        if len(shape) == 0:
            preview = safe_array_preview(ds[()], cfg["max_preview_values"])
            c.write(f"{indent}   preview     : {preview}")

        elif len(shape) == 1:
            n = min(shape[0], cfg["max_preview_values"])
            preview = safe_array_preview(ds[:n], cfg["max_preview_values"])
            c.write(f"{indent}   preview     : {preview}")

            if shape[0] <= 200000:
                raw = ds[:]
                if is_numeric_dtype(raw.dtype):
                    c.write(f"{indent}   numeric summary:")
                    print_numeric_summary(c, summarize_numeric_vector(raw), prefix=f"{indent}     ")
                else:
                    vals = pd.Series([safe_decode(x) for x in raw])
                    if vals.nunique(dropna=False) <= 200:
                        c.write(f"{indent}   value counts:")
                        c.write(value_counts_text(vals, cfg["max_value_counts"]))

        elif len(shape) == 2:
            r = min(shape[0], cfg["max_preview_rows"])
            cc = min(shape[1], 5)
            preview_df = pd.DataFrame(ds[:r, :cc])
            c.write(f"{indent}   preview:")
            for line in preview_df.to_string(index=False).splitlines():
                c.write(f"{indent}     {line}")

            if is_numeric_dtype(dtype):
                c.write(f"{indent}   sampled matrix summary:")
                sample = sample_matrix_from_h5_dataset(ds, cfg)
                describe_matrix_sample(c, name, sample, total_shape=shape)

        else:
            c.write(f"{indent}   preview     : <{len(shape)}D dataset preview skipped>")

    except Exception as e:
        c.write(f"{indent}   preview/summary failed: {e}")


def recurse_h5(c: Console, group: h5py.Group, cfg: dict, path: str = "/", depth: int = 0):
    if depth > int(cfg["max_hdf5_depth"]):
        c.write("  " * depth + f"... max depth reached at {path}")
        return

    keys = list(group.keys())
    indent = "  " * depth

    if path != "/":
        c.write(f"{indent}📁 GROUP: {path}")
        try:
            if len(group.attrs) > 0:
                c.write(f"{indent}   attrs: {list(group.attrs.keys())[:20]}")
        except Exception:
            pass

    if len(keys) == 0:
        c.write(f"{indent}   <empty group>")
        return

    if len(keys) > int(cfg["max_items_per_group"]):
        c.write(f"{indent}   showing first {cfg['max_items_per_group']} / {len(keys)} items")
        keys = keys[:int(cfg["max_items_per_group"])]

    for key in keys:
        obj = group[key]
        obj_path = f"{path.rstrip('/')}/{key}" if path != "/" else f"/{key}"
        if isinstance(obj, h5py.Dataset):
            inspect_h5_dataset(c, obj_path, obj, cfg, indent=indent)
        elif isinstance(obj, h5py.Group):
            recurse_h5(c, obj, cfg, path=obj_path, depth=depth + 1)
        else:
            c.write(f"{indent}❓ UNKNOWN HDF5 OBJECT: {obj_path} ({type(obj)})")


def inspect_crossnn_like_h5(c: Console, h5: h5py.File, cfg: dict):
    keys = cfg["crossnn_keys"]
    required = [keys["label"], keys["expr"], keys["gene"], keys["sample"]]

    if not all(k in h5 for k in required):
        return

    c.section("CrossNN-like HDF5 quick interpretation")

    label_key = keys["label"]
    expr_key = keys["expr"]
    gene_key = keys["gene"]
    sample_key = keys["sample"]

    labels = np.array([safe_decode(x) for x in h5[label_key][:]])
    genes = np.array([safe_decode(x) for x in h5[gene_key][:]])
    samples = np.array([safe_decode(x) for x in h5[sample_key][:]])
    expr = h5[expr_key]

    c.write(f"label key      : {label_key}")
    c.write(f"expression key : {expr_key}")
    c.write(f"gene key       : {gene_key}")
    c.write(f"sample key     : {sample_key}")
    c.write(f"labels         : {labels.shape}")
    c.write(f"genes          : {genes.shape}")
    c.write(f"samples        : {samples.shape}")
    c.write(f"exprValues     : {expr.shape} [expected genes × samples/cells]")
    c.write(f"expr dtype     : {expr.dtype}")

    c.small("Label frequencies")
    label_counts = pd.Series(labels, name="Dx").value_counts(dropna=False)
    c.write(label_counts.head(cfg["max_value_counts"]).to_string())
    c.write(f"number of unique labels: {label_counts.shape[0]}")

    c.small("Gene IDs")
    c.write(f"unique genes: {pd.Index(genes).nunique()} / {len(genes)}")
    c.write(f"first genes : {safe_array_preview(genes, cfg['max_preview_values'])}")

    c.small("Sample IDs")
    c.write(f"unique sample IDs: {pd.Index(samples).nunique()} / {len(samples)}")
    c.write(f"first samples     : {safe_array_preview(samples, cfg['max_preview_values'])}")

    c.small("Expression matrix sampled stats")
    sample = sample_matrix_from_h5_dataset(expr, cfg)
    describe_matrix_sample(c, expr_key, sample, total_shape=expr.shape)

    c.small("Consistency checks")
    c.write(f"expr rows == genes       : {expr.shape[0] == len(genes)}")
    c.write(f"expr columns == samples  : {expr.shape[1] == len(samples)}")
    c.write(f"samples == labels        : {len(samples) == len(labels)}")

    if expr.shape[0] == len(samples) and expr.shape[1] == len(genes):
        c.write("⚠️ Matrix may be transposed: expr rows match samples and columns match genes.")


def inspect_generic_h5(file_path: str, cfg: dict, c: Console):
    c.section("Generic HDF5 structure")
    with h5py.File(file_path, "r") as h5:
        c.write(f"top-level keys: {list(h5.keys())}")
        try:
            if len(h5.attrs) > 0:
                c.write(f"file attrs: {list(h5.attrs.keys())}")
        except Exception:
            pass

        inspect_crossnn_like_h5(c, h5, cfg)

        c.section("Full HDF5 hierarchy")
        recurse_h5(c, h5, cfg, path="/", depth=0)


# =============================================================================
# H5AD inspection
# =============================================================================
def try_import_anndata():
    try:
        import anndata as ad
        return ad
    except Exception:
        return None


def is_sparse_like(x: Any) -> bool:
    try:
        import scipy.sparse as sp
        if sp.issparse(x):
            return True
    except Exception:
        pass
    return "sparse" in str(type(x)).lower() or "CSR" in str(type(x))


def sample_matrix_from_anndata_X(adata: Any, cfg: dict) -> Optional[np.ndarray]:
    try:
        n_rows, n_cols = adata.shape
        rows, cols = sample_2d_indices(
            n_rows,
            n_cols,
            int(cfg["matrix_sample_rows"]),
            int(cfg["matrix_sample_cols"]),
            int(cfg["random_seed"]),
        )
        sample = adata.X[rows, :][:, cols]
        return dense_or_sparse_to_numpy(sample)
    except Exception:
        try:
            r = min(int(cfg["matrix_sample_rows"]), adata.shape[0])
            cc = min(int(cfg["matrix_sample_cols"]), adata.shape[1])
            sample = adata.X[:r, :cc]
            return dense_or_sparse_to_numpy(sample)
        except Exception:
            return None


def inspect_dataframe_columns(c: Console, df: pd.DataFrame, name: str, cfg: dict):
    c.subsection(f"{name} table")
    c.write(f"{name}.shape: {df.shape[0]} rows × {df.shape[1]} columns")

    if df.shape[1] == 0:
        c.write(f"{name}: no columns")
        return

    if (name == "obs" and cfg["print_all_obs_columns"]) or (name == "var" and cfg["print_all_var_columns"]):
        c.write(f"{name} columns:")
        c.write(", ".join(map(str, df.columns.tolist())))

    rows = []
    max_cols = min(df.shape[1], int(cfg["max_columns_to_describe"]))

    for col in df.columns[:max_cols]:
        s = df[col]
        rows.append({
            "column": str(col),
            "dtype": str(s.dtype),
            "n_unique": int(s.nunique(dropna=True)),
            "n_missing": int(s.isna().sum()),
            "candidate": looks_like_label_column(str(col), cfg),
            "examples": "; ".join(s.dropna().astype(str).head(3).tolist()),
        })

    overview = pd.DataFrame(rows)
    c.small(f"{name} column overview")
    with pd.option_context("display.max_rows", 300, "display.max_columns", 20, "display.width", 240):
        c.write(overview.to_string(index=False))

    candidate_cols = [col for col in df.columns if looks_like_label_column(str(col), cfg)]

    c.small(f"Candidate grouping/annotation columns in {name}")
    if not candidate_cols:
        c.write("No candidate columns detected.")
        return

    for col in candidate_cols[:int(cfg["max_columns_to_describe"])]:
        s = df[col]
        n_unique = s.nunique(dropna=True)
        n_missing = int(s.isna().sum())

        c.write(f"\n▶ {name}.{col}")
        c.write(f"   dtype    : {s.dtype}")
        c.write(f"   unique   : {n_unique}")
        c.write(f"   missing  : {n_missing}")
        c.write(value_counts_text(s, max_rows=int(cfg["max_value_counts"])))


def inspect_anndata_file(file_path: str, cfg: dict, c: Console) -> bool:
    ad = try_import_anndata()
    if ad is None:
        c.write("⚠️ anndata is not installed. Falling back to generic h5py inspection.")
        return False

    c.section("AnnData / H5AD interpretation")

    try:
        adata = ad.read_h5ad(file_path, backed="r")
    except Exception as e:
        c.write(f"⚠️ Failed to open with anndata backed='r': {e}")
        try:
            adata = ad.read_h5ad(file_path)
            c.write("Opened with anndata in memory instead.")
        except Exception as e2:
            c.write(f"❌ Failed to open with anndata: {e2}")
            return False

    try:
        c.write(f"adata shape       : {adata.n_obs:,} cells/obs × {adata.n_vars:,} genes/var")
        c.write(f"X type            : {type(adata.X)}")
        c.write(f"X dtype           : {getattr(adata.X, 'dtype', 'unknown')}")
        c.write(f"X sparse-like     : {is_sparse_like(adata.X)}")
        c.write(f"obs columns       : {len(adata.obs.columns)}")
        c.write(f"var columns       : {len(adata.var.columns)}")
        c.write(f"layers            : {list(adata.layers.keys())}")
        c.write(f"obsm              : {list(adata.obsm.keys())}")
        c.write(f"varm              : {list(adata.varm.keys())}")
        c.write(f"obsp              : {list(adata.obsp.keys())}")
        c.write(f"varp              : {list(adata.varp.keys())}")
        c.write(f"uns keys          : {list(adata.uns.keys())[:100]}")
        c.write(f"raw present       : {adata.raw is not None}")

        c.small("obs_names")
        c.write(f"unique obs_names  : {pd.Index(adata.obs_names).nunique()} / {adata.n_obs}")
        c.write(f"first obs_names   : {safe_array_preview(np.asarray(adata.obs_names[:cfg['max_preview_values']]), cfg['max_preview_values'])}")

        c.small("var_names")
        c.write(f"unique var_names  : {pd.Index(adata.var_names).nunique()} / {adata.n_vars}")
        c.write(f"first var_names   : {safe_array_preview(np.asarray(adata.var_names[:cfg['max_preview_values']]), cfg['max_preview_values'])}")

        c.subsection("X matrix sampled stats")
        sample = sample_matrix_from_anndata_X(adata, cfg)
        describe_matrix_sample(c, "adata.X", sample, total_shape=adata.shape)

        obs_df = adata.obs.copy()
        var_df = adata.var.copy()

        inspect_dataframe_columns(c, obs_df, "obs", cfg)
        inspect_dataframe_columns(c, var_df, "var", cfg)

        c.subsection("obsm embeddings / matrices")
        if len(adata.obsm.keys()) == 0:
            c.write("No obsm entries.")
        else:
            for key in adata.obsm.keys():
                try:
                    x = adata.obsm[key]
                    c.write(f"obsm['{key}']: type={type(x)}, shape={getattr(x, 'shape', 'NA')}, dtype={getattr(x, 'dtype', 'NA')}")
                    try:
                        preview = dense_or_sparse_to_numpy(x[:min(5, x.shape[0])])
                        c.write(str(pd.DataFrame(preview).head()))
                    except Exception:
                        pass
                except Exception as e:
                    c.write(f"obsm['{key}']: failed: {e}")

        c.subsection("layers")
        if len(adata.layers.keys()) == 0:
            c.write("No layers.")
        else:
            for key in adata.layers.keys():
                try:
                    layer = adata.layers[key]
                    c.write(f"layer['{key}']: type={type(layer)}, shape={getattr(layer, 'shape', 'NA')}, dtype={getattr(layer, 'dtype', 'NA')}")
                except Exception as e:
                    c.write(f"layer['{key}']: failed: {e}")

        c.subsection("raw")
        if adata.raw is None:
            c.write("No adata.raw.")
        else:
            try:
                c.write(f"raw shape      : {adata.raw.shape}")
                c.write(f"raw var columns: {list(adata.raw.var.columns)}")
                c.write(f"raw var names first: {safe_array_preview(np.asarray(adata.raw.var_names[:cfg['max_preview_values']]), cfg['max_preview_values'])}")
            except Exception as e:
                c.write(f"raw inspection failed: {e}")

        c.subsection("uns overview")
        if len(adata.uns.keys()) == 0:
            c.write("No uns keys.")
        else:
            for key in list(adata.uns.keys())[:100]:
                try:
                    val = adata.uns[key]
                    if isinstance(val, (str, int, float, bool)):
                        c.write(f"uns['{key}']: {repr(val)}")
                    elif isinstance(val, dict):
                        c.write(f"uns['{key}']: dict keys={list(val.keys())[:30]}")
                    elif isinstance(val, pd.DataFrame):
                        c.write(f"uns['{key}']: DataFrame shape={val.shape}")
                    else:
                        c.write(f"uns['{key}']: type={type(val)}, shape={getattr(val, 'shape', 'NA')}")
                except Exception as e:
                    c.write(f"uns['{key}']: failed: {e}")

        c.section("Suggested obs columns for future grouping")
        candidates = []
        for col in obs_df.columns:
            s = obs_df[col]
            n_unique = int(s.nunique(dropna=True))
            if looks_like_label_column(str(col), cfg) or (2 <= n_unique <= 100):
                top_values = s.astype("object").where(s.notna(), "<NA>").astype(str).value_counts().head(5).index.tolist()
                candidates.append({
                    "obs_column": str(col),
                    "dtype": str(s.dtype),
                    "n_unique": n_unique,
                    "n_missing": int(s.isna().sum()),
                    "top_values": "; ".join(top_values),
                })

        if candidates:
            cand_df = pd.DataFrame(candidates).sort_values(["n_unique", "obs_column"])
            with pd.option_context("display.max_rows", 400, "display.max_columns", 20, "display.width", 260):
                c.write(cand_df.to_string(index=False))
        else:
            c.write("No obvious grouping columns found.")

    finally:
        try:
            if getattr(adata, "isbacked", False):
                adata.file.close()
        except Exception:
            pass

    return True


# =============================================================================
# Orchestrator
# =============================================================================
def inspect_file(file_path: str, cfg: dict):
    c = Console()

    file_path = str(file_path)
    p = Path(file_path)

    c.section(f"Inspecting file: {file_path}")
    c.write(f"exists       : {p.exists()}")

    if not p.exists():
        c.write("❌ File not found.")
        return

    c.write(f"absolute path: {p.resolve()}")
    c.write(f"extension    : {p.suffix}")
    c.write(f"file size    : {human_bytes(p.stat().st_size)}")

    suffix = p.suffix.lower()
    used_anndata = False

    if suffix == ".h5ad" and cfg.get("prefer_anndata_for_h5ad", True):
        try:
            used_anndata = inspect_anndata_file(file_path, cfg, c)
        except Exception:
            c.write("❌ AnnData inspection crashed:")
            c.write(traceback.format_exc())
            used_anndata = False

    if not used_anndata:
        try:
            inspect_generic_h5(file_path, cfg, c)
        except Exception:
            c.write("❌ Generic HDF5 inspection crashed:")
            c.write(traceback.format_exc())

    if cfg.get("write_txt_report", True):
        outdir = cfg.get("report_dir", "inspection_reports")
        ensure_dir(outdir)
        safe_name = p.name.replace("/", "_").replace("\\", "_")
        out_path = os.path.join(outdir, f"{safe_name}.inspection.txt")
        c.save(out_path)
        c.write(f"\n💾 Saved text report: {out_path}")


def resolve_input_files(cfg: dict) -> List[str]:
    if len(sys.argv) > 1:
        return sys.argv[1:]
    return [str(x) for x in cfg.get("input_files", []) if str(x).strip()]


def main():
    cfg = CONFIG
    files = resolve_input_files(cfg)

    if not files:
        print("No input files provided.")
        print("Either:")
        print("  1) edit CONFIG['input_files']")
        print("  2) or run: python inspect_h5_h5ad.py path/to/file.h5ad path/to/file.h5")
        sys.exit(1)

    for i, file_path in enumerate(files, start=1):
        print("\n\n" + "#" * 100)
        print(f"# FILE {i}/{len(files)}")
        print("#" * 100)
        inspect_file(file_path, cfg)


if __name__ == "__main__":
    main()
