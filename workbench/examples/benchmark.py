import time
import sys
import os
import argparse
import pandas as pd
import numpy as np
from pathlib import Path
from collections import OrderedDict
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    print(" [WARN] psutil not installed — RAM measurement disabled. Install with: pip install psutil")

current_dir = Path(__file__).resolve().parent
for parent in [current_dir] + list(current_dir.parents):
    candidate = parent / "src"
    if candidate.exists() and candidate.is_dir():
        sys.path.insert(0, str(candidate))
        break
else:
    raise RuntimeError("Cannot find the 'src' directory.")

from tilesig.annotation import SimpleAnnotation, ExpressionAnnotation, BoxplotAnnotation
from tilesig.renderer import ClusterMapPlotter
from matplotlib.colors import LinearSegmentedColormap, ListedColormap


# ─── Timer class ────────────────────────────────────────────────────────────

_DISPLAY_LABELS = {
    "alap": "baseline",
    "adatgen_utan": "after generation",
    "annotacio_utan": "after annotations",
    "plotter_utan": "after plotter setup",
    "mentes_utan": "after export",
    "01_adatgeneralas": "01 Generate data",
    "02_annotacio_keszites": "02 Build annotations",
    "03_expr_annot_szamitas": "03 Compute expression annotations",
    "04_plotter_inicializalas": "04 Initialize the plotter",
    "05_rendereles_mentes": "05 Render and save",
    "alap_matrix": "Base matrix",
    "gene_baseline": "Gene baseline",
    "sample_bias": "Sample bias",
    "klaszterek": "Clusters",
    "dataframe_epites": "Build data frame",
}


class Timer:
    """Stopwatch usage:  t = Timer(); t.tick('label'); ...; t.report()"""
    def __init__(self):
        self.times = OrderedDict()
        self._start = {}

    def tick(self, label):
        now = time.perf_counter()
        if label in self._start:
            elapsed = now - self._start.pop(label)
            self.times.setdefault(label, 0.0)
            self.times[label] += elapsed
        else:
            self._start[label] = now

    def start(self, label):
        self._start[label] = time.perf_counter()

    def stop(self, label):
        now = time.perf_counter()
        if label in self._start:
            elapsed = now - self._start.pop(label)
            self.times.setdefault(label, 0.0)
            self.times[label] += elapsed
            return elapsed
        return 0.0

    def report(self, title="Detailed timings"):
        total = sum(self.times.values())
        print(f"\n{'='*60}")
        print(f" {title}")
        print(f"{'='*60}")
        if total == 0:
            print(" (no measurements)")
            return
        labels = {key: _DISPLAY_LABELS.get(key.removeprefix("adatgen."), key) for key in self.times}
        max_label = max(map(len, labels.values()))
        cumulative = 0.0
        for k, v in self.times.items():
            cumulative += v
            pct = v / total * 100
            cum_pct = cumulative / total * 100
            print(f"  {labels[k]:<{max_label+2}} {v:>10.4f}s  ({pct:>5.1f}%)  [cum: {cum_pct:>5.1f}%]")
        print(f"  {'-'*(max_label+2)} {'-'*10}  -----------")
        print(f"  {'TOTAL':<{max_label+2}} {total:>10.4f}s  (100%)")
        print()

    def merge(self, other, prefix=''):
        for k, v in other.times.items():
            self.times[f"{prefix}{k}"] = v

    def reset(self):
        self.times.clear()
        self._start.clear()


# ─── RAM measurement ────────────────────────────────────────────────────────────────

def _ram_mb():
    if not HAS_PSUTIL:
        return (0.0, 0.0)
    mi = psutil.Process(os.getpid()).memory_info()
    rss = mi.rss / (1024 * 1024)
    committed = getattr(mi, 'pagefile', getattr(mi, 'vms', mi.rss)) / (1024 * 1024)
    return (rss, committed)


# ─── RENDERER MONKEY PATCH FOR DETAILED TIMING MARKERS ──────────────────────────

_renderer_patched = False

def _patch_renderer():
    global _renderer_patched
    if _renderer_patched:
        return
    _renderer_patched = True

    from scipy.cluster.hierarchy import leaves_list
    import fastcluster
    import gc
    import numpy as np

    # ── _reorder_within_clusters ──
    # Replace the method to measure each block separately.
    orig_reorder_within = ClusterMapPlotter._reorder_within_clusters

    def _timed_reorder_within_clusters(self, data, axis='row'):
        if axis == 'row':
            order = self._row_order
            breaks = getattr(self, 'row_breaks', None)
            label = 'row'
        else:
            order = self._col_order
            breaks = getattr(self, 'col_breaks', None)
            label = 'col'

        if breaks is None or len(breaks) == 0:
            return

        # Save the current boundaries so the report can list block sizes.
        bounds = self._get_bounds(len(order), breaks)
        block_sizes = [e - s for s, e in bounds]
        n_blocks = len(bounds)
        n_items = len(order)

        # Measure each block.
        per_block_times = []
        new_order = []
        new_breaks = []
        for ci, (s, e) in enumerate(bounds):
            idxs = order[s:e]
            block_len = e - s
            if block_len >= 2:
                t0 = time.perf_counter()
                if axis == 'row':
                    block_data = data[idxs]
                else:
                    block_data = data[:, idxs].T
                # Use the WSL GPU bridge for Ward linkage within a block.
                Z = None
                if self._gpu_enabled(*block_data.shape):
                    from tilesig.gpu_bridge import gpu_linkage
                    Z = gpu_linkage(block_data, method='ward')
                if Z is None:
                    Z = fastcluster.linkage(block_data, method='ward', metric='euclidean')
                leaf_order = leaves_list(Z)
                idxs_ordered = [idxs[i] for i in leaf_order]
                t1 = time.perf_counter()
                per_block_times.append((ci, block_len, t1 - t0))
            else:
                idxs_ordered = list(idxs)
            new_order.extend(idxs_ordered)
            if ci < len(bounds) - 1:
                new_breaks.append(len(new_order))

        if axis == 'row':
            self._row_order = np.array(new_order)
        else:
            self._col_order = np.array(new_order)

        total_t = sum(t[2] for t in per_block_times)
        print(f" [BENCH] _reorder_within_clusters({label}): {total_t:.4f}s  ({n_blocks} blokk, {n_items} item)")
        for ci, blk_sz, blk_t in per_block_times:
            pct = blk_t / total_t * 100 if total_t > 0 else 0
            print(f"          block[{ci:2d}] sz={blk_sz:6d}  {blk_t:.4f}s ({pct:.1f}%)")

    # ── _reorder_clusters_by_mean ──
    orig_cluster_mean = ClusterMapPlotter._reorder_clusters_by_mean

    def _timed_reorder_clusters_by_mean(self, data, axis='row'):
        t0 = time.perf_counter()
        # Keep a copy of the original boundaries for the block-size report.
        if axis == 'row':
            labels_arr = getattr(self, '_row_cluster_labels', None)
        else:
            labels_arr = getattr(self, '_col_cluster_labels', None)

        orig_cluster_mean(self, data, axis)

        t1 = time.perf_counter()
        if labels_arr is not None and len(labels_arr) > 0:
            n_groups = len(np.unique(labels_arr))
        else:
            n_groups = 0
        print(f" [BENCH] _reorder_clusters_by_mean({axis}): {t1-t0:.4f}s  ({n_groups} csoport)")

    # ── Detailed _compute_clustering timings ──
    orig_compute = ClusterMapPlotter._compute_clustering
    from scipy import sparse as _sp
    import bottleneck as bn
    import numexpr

    def _timed_compute_clustering(self):
        _t_start = time.perf_counter()

        # data filtering + cleaning
        _t = time.perf_counter()
        if self.df_filter is not None:
            if self.label in self.raw_matrix.columns:
                mask = self.raw_matrix[self.label].astype(str).str.strip().isin(self.df_filter)
                self.raw_matrix = self.raw_matrix[mask]
                self.raw_matrix = self.raw_matrix.set_index(self.label)
            else:
                mask = self.raw_matrix.index.astype(str).str.strip().isin(self.df_filter)
                self.raw_matrix = self.raw_matrix[mask]
            if self.raw_matrix.shape[0] == 0:
                print(" [!] CRITICAL ERROR: Matrix is empty after filtering!")
                return
        _t_filter = time.perf_counter() - _t

        # cleaning (to_numeric + dropna + fillna)
        _t = time.perf_counter()
        df_numeric = self.raw_matrix.apply(pd.to_numeric, errors='coerce')
        df_cleaned = df_numeric.dropna(how='all', axis=0).dropna(how='all', axis=1)
        if df_cleaned.empty:
            raise ValueError("ERROR: No valid numeric data!")
        df_cleaned = df_cleaned.fillna(0)
        _t_clean = time.perf_counter() - _t

        valid_cols = df_cleaned.columns.astype(str)
        valid_rows = df_cleaned.index.astype(str)

        # Measure annotation reindexing alongside the existing timer.
        _t = time.perf_counter()
        for ha in self.top_annotations + self.bottom_annotations:
            if ha.df is not None:
                if ha.df.index.dtype != 'object':
                    ha.df.index = ha.df.index.map(str)
                ha.df = ha.df.reindex(valid_cols)
        for ha in self.left_annotations + self.right_annotations:
            if ha.df is not None:
                if ha.df.index.dtype != 'object':
                    ha.df.index = ha.df.index.map(str)
                ha.df = ha.df.reindex(valid_rows)
        _t_annot_reindex = time.perf_counter() - _t

        self.row_names = df_cleaned.index.astype(str).values
        self.col_names = df_cleaned.columns.astype(str).values

        _t = time.perf_counter()
        vals_dense = np.ascontiguousarray(df_cleaned.values.astype(np.float32))
        del self.raw_matrix; gc.collect()
        _t_convert = time.perf_counter() - _t

        _t = time.perf_counter()
        n_items = vals_dense.size
        n_nonzero = np.count_nonzero(vals_dense)
        zero_frac = 1.0 - n_nonzero / n_items if n_items > 0 else 0.0
        use_sp = self.use_sparse if self.use_sparse is not None else (zero_frac > 0.50)
        _t_sparsity = time.perf_counter() - _t

        if use_sp:
            _t = time.perf_counter()
            vals_sparse = _sp.csr_matrix(vals_dense, dtype=np.float32)
            self._raw_numeric = vals_sparse.copy()
            sp_means = np.asarray(vals_sparse.mean(axis=1), dtype=np.float32)
            sq = vals_sparse.copy(); sq.data **= 2
            sp_means_sq = np.asarray(sq.mean(axis=1), dtype=np.float32)
            sp_stds = np.sqrt(np.maximum(sp_means_sq - sp_means**2, 1e-10))
            sp_stds[sp_stds == 0] = 1.0; del sq
            _t_sparse = time.perf_counter() - _t
            print(f" [BENCH] sparse conversion + stats: {_t_sparse:.4f}s  (zero_frac={zero_frac:.1%})")
        else:
            _t = time.perf_counter()
            self._raw_numeric = vals_dense.copy()
            sp_means = sp_stds = vals_sparse = None
            _t_dense_copy = time.perf_counter() - _t
            print(f" [BENCH] dense raw_numeric copy: {_t_dense_copy:.4f}s")
        _t_prep_done = time.perf_counter()

        # Normalization (z_score)
        t_cluster_prep_start = time.perf_counter()
        if self.z_score:
            if use_sp:
                z = vals_dense
                np.subtract(z, sp_means, out=z)
                np.divide(z, sp_stds, out=z)
                z[~np.isfinite(z)] = 0
                z_cluster_data = z
            else:
                means = bn.nanmean(vals_dense, axis=1)[:, np.newaxis].astype(np.float32)
                stds = bn.nanstd(vals_dense, axis=1, ddof=1)[:, np.newaxis].astype(np.float32)
                stds[stds == 0] = 1.0
                np.subtract(vals_dense, means, out=vals_dense)
                np.divide(vals_dense, stds, out=vals_dense)
                vals_dense[~np.isfinite(vals_dense)] = 0
                z = vals_dense
                z_cluster_data = z

            p = self.z_clip_percentile
            if p > 0:
                lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
            else:
                lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
            self.vmin = lc; self.vmax = uc
            self._limit = max(abs(lc), abs(uc))
            np.clip(z, -self._limit, self._limit, out=z)
            z_cluster = z
            print(f" [BENCH] z_cluster prep (z_score=True): {time.perf_counter() - t_cluster_prep_start:.4f}s")
        else:
            if use_sp:
                z = vals_dense
                if self.vmin is not None and self.vmax is not None:
                    self.vmin = float(self.vmin); self.vmax = float(self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                    np.clip(z, self.vmin, self.vmax, out=z)
                else:
                    p = self.z_clip_percentile
                    if p > 0:
                        lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
                    else:
                        lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
                    self.vmin = float(lc); self.vmax = float(uc)
                    np.clip(z, self.vmin, self.vmax, out=z)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                z_cluster_data = vals_sparse
            else:
                z = vals_dense
                if self.vmin is not None and self.vmax is not None:
                    self.vmin = float(self.vmin); self.vmax = float(self.vmax)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                    np.clip(z, self.vmin, self.vmax, out=z)
                else:
                    p = self.z_clip_percentile
                    if p > 0:
                        lc, uc = np.percentile(z, p), np.percentile(z, 100 - p)
                    else:
                        lc, uc = float(np.nanmin(z)), float(np.nanmax(z))
                    self.vmin = float(lc); self.vmax = float(uc)
                    np.clip(z, self.vmin, self.vmax, out=z)
                    self._limit = max(abs(self.vmin), abs(self.vmax))
                c_means = bn.nanmean(z, axis=1)[:, np.newaxis].astype(np.float32)
                c_stds = bn.nanstd(z, axis=1, ddof=1)[:, np.newaxis].astype(np.float32)
                c_stds[c_stds == 0] = 1.0
                z_cluster_data = numexpr.evaluate("(z - c_means) / c_stds")
                z_cluster_data[~np.isfinite(z_cluster_data)] = 0
            print(f" [BENCH] z_cluster prep (z_score=False): {time.perf_counter() - t_cluster_prep_start:.4f}s")

        nr, nc = z.shape

        def _run_clustering(data, n_clusters, data_label):
            if data_label == 'row':
                linkage_attr = 'row_linkage'
                order_attr = '_row_order'
                breaks_attr = 'row_breaks'
                labels_attr = '_row_cluster_labels'
            else:
                linkage_attr = 'col_linkage'
                order_attr = '_col_order'
                breaks_attr = 'col_breaks'
                labels_attr = '_col_cluster_labels'

            n_items = data.shape[0]
            method = self.cluster_method

            if method == 'auto':
                from tilesig.renderer import MAX_DENDRO_GENES
                if n_items <= MAX_DENDRO_GENES:
                    method = 'ward'
                else:
                    method = 'pca_kmeans'

            if method == 'kmeans':
                if self.kmeans_batch_size is not None:
                    batch = self.kmeans_batch_size
                else:
                    batch = 4096 if data_label == 'row' else 1024
                n_samp, n_feat = data.shape
                use_svd = n_feat > max(200, n_samp * 2)
                t_svd = 0.0
                if use_svd:
                    from sklearn.decomposition import TruncatedSVD
                    n_target = min(50, n_samp - 1, n_feat - 1)
                    if n_target < 1:
                        n_target = 1
                    t0 = time.perf_counter()
                    tsvd = TruncatedSVD(n_components=n_target, random_state=self.random_state, algorithm='randomized')
                    data_for_kmeans = tsvd.fit_transform(data)
                    t_svd = time.perf_counter() - t0
                    print(f" [BENCH] {data_label} SVD ({n_feat}->{n_target}): {t_svd:.4f}s  ({tsvd.explained_variance_ratio_.sum():.0%} var)")
                else:
                    data_for_kmeans = data
                t0 = time.perf_counter()
                from sklearn.cluster import MiniBatchKMeans
                mbk = MiniBatchKMeans(n_clusters=n_clusters, batch_size=batch, n_init=self.kmeans_n_init, random_state=self.random_state).fit(data_for_kmeans)
                t_kmeans = time.perf_counter() - t0
                print(f" [BENCH] {data_label} MiniBatchKMeans.fit: {t_kmeans:.4f}s")
                if hasattr(data, 'toarray'):
                    means_1d = np.asarray(data.mean(axis=1)).ravel()
                else:
                    means_1d = bn.nanmean(data, axis=1)
                order = np.lexsort((means_1d, mbk.labels_))
                labels = mbk.labels_[order]
                setattr(self, linkage_attr, None)
                setattr(self, order_attr, order)
                setattr(self, breaks_attr, np.where(np.diff(labels) != 0)[0] + 1)
                setattr(self, labels_attr, labels)
                return

            elif method == 'pca_kmeans':
                from sklearn.decomposition import PCA
                from sklearn.cluster import KMeans
                t0 = time.perf_counter()
                pca = PCA(n_components=50, random_state=self.random_state, svd_solver='randomized')
                data_pca = pca.fit_transform(data)
                t_pca = time.perf_counter() - t0
                t0 = time.perf_counter()
                km = KMeans(n_clusters=n_clusters, n_init=self.kmeans_n_init, random_state=self.random_state)
                km.fit(data_pca)
                t_kmeans = time.perf_counter() - t0
                print(f" [BENCH] {data_label} PCA(50)+KMeans.fit: {t_pca:.4f}s + {t_kmeans:.4f}s  (var={pca.explained_variance_ratio_.sum():.0%})")
                if hasattr(data, 'toarray'):
                    means_1d = np.asarray(data.mean(axis=1)).ravel()
                else:
                    means_1d = bn.nanmean(data, axis=1)
                order = np.lexsort((means_1d, km.labels_))
                labels = km.labels_[order]
                setattr(self, linkage_attr, None)
                setattr(self, order_attr, order)
                setattr(self, breaks_attr, np.where(np.diff(labels) != 0)[0] + 1)
                setattr(self, labels_attr, labels)
                return

            elif method in ('ward', 'single', 'complete', 'average', 'centroid', 'median'):
                fc_method = method if method != 'ward' else 'ward'
                if hasattr(data, 'toarray'):
                    data_dense = data.toarray(order='C')
                else:
                    data_dense = np.ascontiguousarray(data)

                # The WSL bridge computes exact distances on the GPU and merges on the CPU.
                # Explicit use_gpu=True overrides the size heuristic.
                gpu_Z = None
                force_gpu = self.use_gpu is True
                use_gpu = self.use_gpu if self.use_gpu is not None else True
                n_g, d_g = data_dense.shape
                gpu_worth = (n_g >= self.gpu_min_items
                             and (n_g * n_g * d_g) >= self.gpu_min_work)
                if use_gpu and (force_gpu or gpu_worth) and fc_method in ('ward', 'complete'):
                    from tilesig.gpu_bridge import gpu_linkage
                    t0 = time.perf_counter()
                    gpu_Z = gpu_linkage(data_dense, method=fc_method)
                    if gpu_Z is not None:
                        print(f" [BENCH] {data_label} linkage (GPU WSL distances + CPU {fc_method}): {time.perf_counter() - t0:.4f}s")

                t0 = time.perf_counter()
                if gpu_Z is not None:
                    Z = gpu_Z
                else:
                    Z = fastcluster.linkage(data_dense, method=fc_method, metric='euclidean')
                    t_linkage = time.perf_counter() - t0
                    print(f" [BENCH] {data_label} linkage (fastcluster, {fc_method}): {t_linkage:.4f}s  ({n_items}x{data.shape[1]})")
                order = leaves_list(Z)
                setattr(self, linkage_attr, Z)
                setattr(self, order_attr, order)
                setattr(self, breaks_attr, [])
                setattr(self, labels_attr, np.full(n_items, '', dtype=object))
                return

            else:
                raise ValueError(f"Ismeretlen cluster_method: {method}")

        n_clusters_row = self.row_split if self.row_split not in (0, None) else 1
        n_clusters_col = self.col_split if self.col_split not in (0, None) else 1

        z_T = np.ascontiguousarray(z_cluster_data.T) if not isinstance(z_cluster_data, _sp.spmatrix) else z_cluster_data.T

        from concurrent.futures import ThreadPoolExecutor, as_completed

        def _cluster_rows():
            if self.row_cluster and self.row_split not in (0, None):
                if self.row_cluster_map is not None:
                    s = (self.row_cluster_map if isinstance(self.row_cluster_map, pd.Series)
                         else pd.Series(self.row_cluster_map))
                    s = s.reindex(valid_rows).astype(object).fillna('__UNASSIGNED__')
                    order_list = []
                    for cat in pd.unique(s):
                        idxs = np.where(s.values == cat)[0].tolist()
                        if idxs:
                            order_list.extend(idxs)
                    if len(order_list) != nr:
                        remaining = [i for i in range(nr) if i not in order_list]
                        order_list.extend(remaining)
                    self._row_order = np.array(order_list, dtype=int)
                    rlabels = s.values[self._row_order]
                    self._row_cluster_labels = rlabels
                    self.row_breaks = np.where(np.diff(pd.factorize(rlabels)[0]) != 0)[0] + 1
                else:
                    _run_clustering(z_cluster_data, n_clusters_row, 'row')
            else:
                self._row_order = np.arange(nr)
                self._row_cluster_labels = np.full(nr, '', dtype=object)
            self.row_names = self.row_names[self._row_order]

        def _cluster_cols():
            if self.col_cluster and self.col_split not in (0, None):
                if self.col_cluster_map is not None:
                    s = (self.col_cluster_map if isinstance(self.col_cluster_map, pd.Series)
                         else pd.Series(self.col_cluster_map))
                    s = s.reindex(valid_cols).astype(object).fillna('__UNASSIGNED__')
                    order_list = []
                    for cat in pd.unique(s):
                        idxs = np.where(s.values == cat)[0].tolist()
                        if idxs:
                            order_list.extend(idxs)
                    if len(order_list) != nc:
                        remaining = [i for i in range(nc) if i not in order_list]
                        order_list.extend(remaining)
                    self._col_order = np.array(order_list, dtype=int)
                    clabels = s.values[self._col_order]
                    self._col_cluster_labels = clabels
                    self.col_breaks = np.where(np.diff(pd.factorize(clabels)[0]) != 0)[0] + 1
                else:
                    _run_clustering(z_T, n_clusters_col, 'col')
            else:
                self._col_order = np.arange(nc)
                self._col_cluster_labels = np.full(nc, '', dtype=object)

        t_before_parallel = time.perf_counter()
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_r = pool.submit(_cluster_rows)
            f_c = pool.submit(_cluster_cols)
            for f in as_completed([f_r, f_c]):
                exc = f.exception()
                if exc:
                    raise exc
        t_parallel = time.perf_counter()
        print(f" [BENCH] parallel row+col clustering: {t_parallel - t_before_parallel:.4f}s")

        del z_T; gc.collect()

        if self.cluster_dendrogram and self.cluster_order is not None and self.cluster_order != 'dendrogram':
            self._reorder_clusters_by_mean(z, 'row')
            self._reorder_clusters_by_mean(z, 'col')

        if self.cluster_dendrogram and self.row_breaks is not None and len(self.row_breaks) > 0:
            self._reorder_within_clusters(z, 'row')
        if self.cluster_dendrogram and self.col_breaks is not None and len(self.col_breaks) > 0:
            self._reorder_within_clusters(z, 'col')

        self.col_names = self.col_names[self._col_order]
        self._matrix_sorted = z[self._row_order, :][:, self._col_order]
        self._matrix_raw_sorted = self._raw_numeric[self._row_order, :][:, self._col_order]
        if hasattr(self._matrix_raw_sorted, 'toarray'):
            self._matrix_raw_sorted = self._matrix_raw_sorted.toarray(order='C')

        if isinstance(z_cluster_data, _sp.spmatrix):
            del z_cluster_data
        elif z_cluster_data is not z:
            del z_cluster_data
        del z; gc.collect()

        _t_end = time.perf_counter()
        total = _t_end - _t_start
        print(f" [BENCH] _compute_clustering (TOTAL): {total:.4f}s")
        print(f"          shared: filter={_t_filter:.4f}s  clean={_t_clean:.4f}s  "
              f"annot_reindex={_t_annot_reindex:.4f}s  convert={_t_convert:.4f}s  "
              f"sparsity={_t_sparsity:.4f}s")

    # Apply the patch.
    ClusterMapPlotter._compute_clustering = _timed_compute_clustering
    ClusterMapPlotter._reorder_clusters_by_mean = _timed_reorder_clusters_by_mean
    ClusterMapPlotter._reorder_within_clusters = _timed_reorder_within_clusters


# ─── DATA GENERATION ────────────────────────────────────────────────────────────

def generate_organic_data(rows, cols, timer=None):
    if timer is None:
        timer = Timer()

    print(f"--- DATA GENERATION ({rows}x{cols}) ---")

    timer.start("adatgen.alap_matrix")
    data = np.random.randn(rows, cols).astype(np.float32) * 0.5
    timer.stop("adatgen.alap_matrix")

    timer.start("adatgen.gene_baseline")
    gene_baseline = np.random.randn(rows, 1).astype(np.float32) * 1.5
    data += gene_baseline
    timer.stop("adatgen.gene_baseline")

    timer.start("adatgen.sample_bias")
    sample_bias = np.random.randn(1, cols).astype(np.float32) * 0.8
    data += sample_bias
    timer.stop("adatgen.sample_bias")

    timer.start("adatgen.klaszterek")
    n_clusters = 5
    margin_r = min(100, rows // 5)
    margin_c = min(100, cols // 5)
    cut_points_r = np.sort(np.random.choice(range(margin_r, max(rows - margin_r, margin_r + 1)), min(n_clusters - 1, max(1, rows // 2)), replace=False))
    row_bounds = np.concatenate(([0], cut_points_r, [rows]))
    cut_points_c = np.sort(np.random.choice(range(margin_c, max(cols - margin_c, margin_c + 1)), min(n_clusters - 1, max(1, cols // 2)), replace=False))
    col_bounds = np.concatenate(([0], cut_points_c, [cols]))

    annot_subtypes = []
    for i in range(n_clusters):
        r_start, r_end = row_bounds[i], row_bounds[i+1]
        c_start, c_end = col_bounds[i], col_bounds[i+1]
        cluster_strength = np.random.normal(loc=2.0, scale=0.5)
        if i % 2 != 0:
            cluster_strength *= -1
        data[r_start:r_end, c_start:c_end] += cluster_strength
        count = c_end - c_start
        annot_subtypes.extend([f"Cluster_{i+1}"] * count)
    timer.stop("adatgen.klaszterek")

    timer.start("adatgen.dataframe_epites")
    if len(annot_subtypes) < cols:
        annot_subtypes.extend([f"Cluster_{n_clusters}"] * (cols - len(annot_subtypes)))
    elif len(annot_subtypes) > cols:
        annot_subtypes = annot_subtypes[:cols]

    row_names = [f"Gene_{i}" for i in range(rows)]
    col_names = [f"Sample_{i}" for i in range(cols)]
    df = pd.DataFrame(data, index=row_names, columns=col_names)

    df_annot = pd.DataFrame(annot_subtypes, index=col_names, columns=['Subtype'])
    conds = ['Treated'] * (cols // 2) + ['Control'] * (cols - cols // 2)
    np.random.shuffle(conds)
    if len(conds) < cols:
        conds.append('Control')
    df_annot['Condition'] = conds

    n_rand_clusters = 5
    rand_col_clusters = np.random.choice([f"RandCol_{i+1}" for i in range(n_rand_clusters)], size=cols)
    df_rand_col = pd.DataFrame(rand_col_clusters, index=col_names, columns=['RandCluster'])
    rand_row_clusters = np.random.choice([f"RandRow_{i+1}" for i in range(n_rand_clusters)], size=rows)
    df_rand_row = pd.DataFrame(rand_row_clusters, index=row_names, columns=['RandCluster'])
    timer.stop("adatgen.dataframe_epites")

    PALETTE = ['#E41A1C', '#377EB8', '#4DAF4A', '#984EA3', '#FF7F00', '#A65628', '#F781BF', '#999999']
    unique_col = sorted(list(set(rand_col_clusters)))
    colors_rand_col = {cat: PALETTE[i % len(PALETTE)] for i, cat in enumerate(unique_col)}
    unique_row = sorted(list(set(rand_row_clusters)))
    colors_rand_row = {cat: PALETTE[i % len(PALETTE)] for i, cat in enumerate(unique_row)}

    return df, df_annot, df_rand_col, df_rand_row, colors_rand_col, colors_rand_row


# ─── MAIN BENCHMARK ─────────────────────────────────────────────────────────────

def run_benchmark(n_rows, n_cols, fmt='png'):
    timer = Timer()
    ram_log = []

    def log_ram(label):
        rss, commit = _ram_mb()
        ram_log.append((label, rss, commit))

    # ── 0. Initial RAM ──
    log_ram("alap")

    # ── 1. Data generation ──
    timer.start("01_adatgeneralas")
    df_heatmap, df_annot, df_rand_col, df_rand_row, colors_rand_col, colors_rand_row = generate_organic_data(rows=n_rows, cols=n_cols, timer=timer)
    timer.stop("01_adatgeneralas")
    log_ram("adatgen_utan")

    output_file = f'output/benchmark_organic_{n_rows}x{n_cols}.{fmt}'
    print(f"\nBENCHMARK: {n_rows} x {n_cols}  ->  {output_file}")

    # ── 2. Annotations ──
    timer.start("02_annotacio_keszites")
    colors_sub = {'Cluster_1': '#E41A1C', 'Cluster_2': '#377EB8', 'Cluster_3': '#4DAF4A', 'Cluster_4': '#984EA3', 'Cluster_5': '#FF7F00'}
    colors_cond = {'Treated': '#333333', 'Control': '#AAAAAA'}

    # If height is omitted, bar thickness scales with the heatmap.
    ha_type = SimpleAnnotation(df=df_annot[['Subtype']], label="Subtype", colors=colors_sub, side="top")
    ha_cond = SimpleAnnotation(df=df_annot[['Condition']], label="Condition", colors=colors_cond, side="top")
    ha_rand_col = SimpleAnnotation(df=df_rand_col[['RandCluster']], label="RandCluster", colors=colors_rand_col, side="top")
    ha_rand_row = SimpleAnnotation(df=df_rand_row[['RandCluster']], label="RandCluster", colors=colors_rand_row, side="left")

    # Extra categorical annotations add more groups to the legend.
    rng = np.random.default_rng(42)
    batch_vals = rng.choice(['Batch_A', 'Batch_B', 'Batch_C'], size=n_cols)
    df_batch = pd.DataFrame(batch_vals, index=df_heatmap.columns, columns=['Batch'])
    colors_batch = {'Batch_A': '#5B9BD5', 'Batch_B': '#FF6B6B', 'Batch_C': '#70AD47'}
    ha_batch = SimpleAnnotation(df=df_batch[['Batch']], label="Batch", colors=colors_batch, side="top")

    row_means = df_heatmap.mean(axis=1).values
    row_type_vals = np.where(row_means > np.median(row_means), 'HighMean', 'LowMean')
    df_row_type = pd.DataFrame(row_type_vals, index=df_heatmap.index, columns=['RowType'])
    colors_row_type = {'HighMean': '#D62728', 'LowMean': '#1F77B4'}
    ha_row_type = SimpleAnnotation(df=df_row_type[['RowType']], label="RowType", colors=colors_row_type, side="right")

    timer.stop("02_annotacio_keszites")

    # ── 3. Build expression and boxplot annotations ──
    timer.start("03_expr_annot_szamitas")
    col_mean = df_heatmap.mean(axis=0)
    df_col_bars = pd.DataFrame(col_mean, columns=["Avg"])
    ha_bottom = ExpressionAnnotation(df=df_col_bars, label="Mean(Col)", side="bottom", plot_color="#444444")

    synth_vals = col_mean + (np.random.randn(len(col_mean)) * 0.2)*100
    df_synth_expr = pd.DataFrame(synth_vals, index=df_heatmap.columns, columns=["SynthExpr"])
    ha_bottom_custom = ExpressionAnnotation(df=df_synth_expr, label="SynthExpr", side="bottom", plot_color="#555555")

    n_reps = 48
    col_std = df_heatmap.std(axis=0).replace(0, 1e-6)
    synth_cols = []
    for c in df_heatmap.columns:
        mu = float(col_mean[c])
        sigma = float(col_std[c]) * 0.6
        synth_cols.append(np.random.normal(mu, sigma, size=n_reps).astype(np.float32))
    box_data = pd.DataFrame(np.column_stack(synth_cols), columns=df_heatmap.columns)

    ha_box = BoxplotAnnotation(
        label="SynthBox",
        side="top",
        box_color="#7fb3c8",
        whisker_color="#2e2e2e",
        border=True,
        border_padding=4,
        inner_spacing=6,
    )

    row_mean = df_heatmap.mean(axis=1)
    df_row_bars = pd.DataFrame(row_mean, columns=["Avg"])
    ha_right = ExpressionAnnotation(df=df_row_bars, label="Mean(Row)", side="right", plot_color="orange")
    timer.stop("03_expr_annot_szamitas")
    log_ram("annotacio_utan")

    # Categorical SimpleAnnotations share a legend. Numeric and boxplot
    # annotations appear around the heatmap.
    annotations = [
        ha_type, ha_cond, ha_rand_col, ha_batch,   # top
        ha_rand_row,                               # left
        ha_row_type, ha_right,                     # right
        ha_bottom, ha_bottom_custom, ha_box,       # bottom
    ]

    # ── 4. Initialize the plotter ──
    timer.start("04_plotter_inicializalas")
    n_blue = 85
    n_white = 50
    n = 256
    n_red = n - n_blue - n_white
    blue = (0/255, 0/255, 139/255)
    white = (1.0, 1.0, 1.0)
    red = (220/255, 20/255, 60/255)
    lut_colors = [blue] * n_blue + [white] * n_white + [red] * n_red
    cmap_custom = ListedColormap(lut_colors, N=n)

    cm = ClusterMapPlotter(
        df=df_heatmap,
        df_filter=None,
        annotations=annotations,
        col_split=5,
        row_split=5,
        col_split_gap=0.5,
        row_split_gap=0.5,
        show_colnames=False,
        show_rownames=False,
        cmap='seismic',
        z_score=True,
        rasterized=False,
        row_compression=1,
        col_compression=1,
        output_width=4000,
        aspect_ratio=1.0,
        cluster_method='ward',
        cluster_order='cluster_between_groups',
        cluster_dendrogram=True,
        col_cluster_map=df_rand_col['RandCluster'],
        row_cluster_map=df_rand_row['RandCluster'],
        autoscale=True,
        z_score_size = 1,
        use_gpu=None,
    )
    timer.stop("04_plotter_inicializalas")
    log_ram("plotter_utan")

    # ── 5. CAPTURE RENDERER TIMING MARKERS ──
    # Patch the renderer immediately before saving.
    _patch_renderer()

    # ── 6. Render and save ──
    timer.start("05_rendereles_mentes")
    print(" [save] starting...")
    cm.save(output_file, fmt=fmt)
    timer.stop("05_rendereles_mentes")
    log_ram("mentes_utan")

    # ── 7. Results ──
    print(f"\n{'='*60}")
    print(f" RESULTS")
    print(f"{'='*60}")

    rss_base = ram_log[0][1]
    commit_base = ram_log[0][2]
    peak_rss = max(r[1] for r in ram_log)
    peak_commit = max(r[2] for r in ram_log)

    print(f" Matrix: {n_rows} x {n_cols}  ({n_rows * n_cols:,} cells)")
    for label, rss, commit in ram_log:
        dr = rss - rss_base
        dc = commit - commit_base
        display = _DISPLAY_LABELS.get(label, label)
        print(f" RAM ({display:18s}): RSS={rss:>8.1f} MB (+{dr:>8.1f})  |  Commit={commit:>8.1f} MB (+{dc:>8.1f})")
    print(f" Peak RAM:                     RSS={peak_rss:.1f} MB  |  Commit={peak_commit:.1f} MB")
    print(f" Peak commit increase:  {peak_commit - commit_base:.1f} MB")

    # Timing report
    timer.report("Timings by stage")

    # Show detailed data generation timings when available.
    if hasattr(timer, 'times') and any(k.startswith('adatgen.') for k in timer.times):
        dg_timer = Timer()
        for k, v in timer.times.items():
            if k.startswith('adatgen.'):
                dg_timer.times[k.replace('adatgen.', '')] = v
        dg_timer.report("Detailed data generation timings")


if __name__ == "__main__":
    sys.setrecursionlimit(100000)

    parser = argparse.ArgumentParser(description="Organic Heatmap Benchmark")
    parser.add_argument('size', type=int, nargs='?', default=2000)
    parser.add_argument('--rows', type=int)
    parser.add_argument('--cols', type=int)
    parser.add_argument('--fmt', type=str, default='png',
                        choices=['png', 'svg', 'jpg', 'jpeg', 'pdf', 'tiff', 'tif'],
                        help='Output format (default: png)')

    args = parser.parse_args()
    final_rows = args.rows if args.rows else args.size
    final_cols = args.cols if args.cols else args.size

    run_benchmark(final_rows, final_cols, fmt=args.fmt)
