"""WSL-side worker: exact Ward/complete linkage with GPU pairwise distances.

Run inside WSL (RAPIDS env) by ``gpu_bridge.wsl_linkage``.  The condensed
Euclidean distance matrix is computed on the GPU in row tiles (so peak VRAM
stays bounded), copied to host, and the hierarchical merge is done on the CPU
with ``fastcluster.linkage`` (exact, full dendrogram preserved).

Usage::

    python _gpu_linkage_worker.py --in X.npy --out Z.npy --method ward
    python _gpu_linkage_worker.py --in X.npy --out Z.npy --method ward --pca 50
"""
import argparse
import sys
import time


def _condensed_euclidean_gpu(X, tile=4096):
    """Condensed Euclidean distance vector, computed on GPU in row tiles."""
    import numpy as np

    n = X.shape[0]
    out = np.empty(n * (n - 1) // 2, dtype=np.float64)
    if n < 2:
        return out

    try:
        import cupy as cp
        Xg = cp.asarray(X, dtype=cp.float32)
        sq = cp.sum(Xg * Xg, axis=1)
        start = 0
        for i0 in range(0, n, tile):
            i1 = min(i0 + tile, n)
            G = Xg[i0:i1] @ Xg.T
            D2 = sq[i0:i1, None] + sq[None, :] - 2.0 * G
            cp.maximum(D2, 0.0, out=D2)
            Db = cp.asnumpy(cp.sqrt(D2))
            del G, D2
            for r in range(i1 - i0):
                i = i0 + r
                cnt = n - i - 1
                if cnt > 0:
                    out[start:start + cnt] = Db[r, i + 1:]
                    start += cnt
        del Xg, sq
        cp.get_default_memory_pool().free_all_blocks()
    except Exception as e:  # no GPU / cupy missing -> CPU fallback
        print(f" [gpu-worker] cupy unavailable ({e}); using scipy pdist", file=sys.stderr)
        from scipy.spatial.distance import pdist
        out = pdist(X, metric='euclidean').astype(np.float64)

    return out


def compute_linkage(X, method='ward', pca_n=0, tile=4096):
    """Return the full linkage matrix Z for ``X`` (exact, GPU distances)."""
    import numpy as np
    X = np.ascontiguousarray(X, dtype=np.float32)

    if pca_n and pca_n > 0:
        n_comp = min(pca_n, X.shape[0] - 1, X.shape[1] - 1)
        if n_comp >= 2:
            t0 = time.time()
            try:
                from cuml.decomposition import PCA
                X = PCA(n_components=n_comp, output_type='numpy').fit_transform(X)
            except Exception:
                from sklearn.decomposition import PCA
                X = PCA(n_components=n_comp).fit_transform(X)
            print(f" [gpu-worker] PCA({n_comp}) {time.time() - t0:.2f}s", file=sys.stderr)

    t0 = time.time()
    D = _condensed_euclidean_gpu(X, tile=tile)
    print(f" [gpu-worker] condensed distances n={X.shape[0]}: {time.time() - t0:.2f}s", file=sys.stderr)

    t0 = time.time()
    try:
        import fastcluster
        Z = fastcluster.linkage(D, method=method)
    except ImportError:
        from scipy.cluster.hierarchy import linkage
        Z = linkage(D, method=method)
    print(f" [gpu-worker] {method} linkage: {time.time() - t0:.2f}s", file=sys.stderr)
    return np.asarray(Z, dtype=np.float64)


def serve():
    """Persistent mode: read ``in\\tout\\tmethod\\tpca\\ttile`` lines on stdin.

    Keeps the (expensive) cupy/CUDA context alive between calls.  Prints
    ``READY`` once, then ``OK`` / ``ERR ...`` per request.
    """
    import numpy as np

    # Preload cupy so the CUDA context is created once, before READY.
    try:
        import cupy as cp
        probe = cp.zeros(1)
        cp.cuda.Stream.null.synchronize()
        del probe
    except Exception as exc:
        sys.stdout.write(f'ERR CUDA unavailable: {exc}\n')
        sys.stdout.flush()
        return

    sys.stdout.write('READY\n')
    sys.stdout.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        if line == 'QUIT':
            break
        try:
            inp, out, method, pca, tile = line.split('\t')
            X = np.load(inp)
            Z = compute_linkage(X, method=method, pca_n=int(pca), tile=int(tile))
            np.save(out, Z)
            sys.stdout.write('OK\n')
        except Exception as e:
            sys.stdout.write(f'ERR {e}\n')
        sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='inp')
    ap.add_argument('--out', dest='out')
    ap.add_argument('--method', default='ward')
    ap.add_argument('--pca', type=int, default=0)
    ap.add_argument('--tile', type=int, default=4096)
    ap.add_argument('--serve', action='store_true')
    args = ap.parse_args()

    if args.serve:
        serve()
        return

    import numpy as np
    X = np.load(args.inp)
    Z = compute_linkage(X, method=args.method, pca_n=args.pca, tile=args.tile)
    np.save(args.out, Z)


if __name__ == '__main__':
    main()
