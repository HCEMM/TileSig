#!/usr/bin/env python3
"""Select a balanced CrossNN training set from a methylation HDF5 file."""

import argparse
from collections import Counter
from decimal import Decimal
import hashlib
from importlib.metadata import version
from itertools import zip_longest
import json
import math
from pathlib import Path
import tempfile
from time import perf_counter

import h5py
import matplotlib
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits


HERE = Path(__file__).resolve().parent
SEED = 42
UMAP = dict(n_components=3, n_neighbors=5, min_dist=0.1, random_state=SEED, n_jobs=1)
DTC = dict(minClusterSize=5, deepSplit=2)
H5_KEYS = {"Dx", "sampleIDs", "probeIDs", "betaValues"}
TRAIN_NAME = "pancan_devel_v5i_balanced_train.h5"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "pancan_devel_v5i.h5")
    parser.add_argument("--output", type=Path, default=HERE / "pancan_devel_v5i_umap_dtc")
    parser.add_argument("--min-class-size", type=int, default=50)
    parser.add_argument("--train-fraction", type=Decimal, default=Decimal("0.90"))
    parser.add_argument("--blas-threads", type=int, default=8)
    args = parser.parse_args()
    if args.min_class_size < 5:
        parser.error("--min-class-size must allow a 3D UMAP, which requires at least 5 samples.")
    if not args.train_fraction.is_finite() or not Decimal("0") < args.train_fraction <= Decimal("1"):
        parser.error("--train-fraction must be greater than 0 and at most 1.")
    if args.blas_threads < 1:
        parser.error("--blas-threads must be positive.")
    return args


def read_axes(h5):
    missing = H5_KEYS - set(h5)
    if missing:
        raise ValueError(f"Missing CrossNN HDF5 datasets {sorted(missing)}")
    for name in ("Dx", "probeIDs", "sampleIDs"):
        if h5[name].ndim != 1:
            raise ValueError(f"{name} must be a one-dimensional vector.")
    dx = h5["Dx"].asstr()[:]
    samples = h5["sampleIDs"].asstr()[:]
    if len(dx) != len(samples) or h5["betaValues"].shape != (len(h5["probeIDs"]), len(samples)):
        raise ValueError("betaValues must be probe × sample and aligned to the ID vectors.")
    if len(set(samples)) != len(samples) or any(not s.strip() for s in samples):
        raise ValueError("sampleIDs must be nonempty and unique.")
    if any(not label.strip() for label in dx):
        raise ValueError("Dx contains a missing or empty label.")
    if h5["betaValues"].dtype.kind != "f" or len(h5["probeIDs"]) == 0:
        raise ValueError("betaValues must contain floating-point methylation values.")
    return dx, samples


def feature_slices(beta):
    # Reading a complete HDF5 chunk prevents decompressing it for each class.
    step = beta.chunks[0] if beta.chunks else max(1, 64 * 1024**2 // (beta.shape[1] * beta.dtype.itemsize))
    return [slice(start, min(start + step, beta.shape[0])) for start in range(0, beta.shape[0], step)]


def standardized_probes(samples_by_probe):
    z = np.ascontiguousarray(samples_by_probe, dtype=np.float64)
    finite = np.isfinite(z)
    missing = int(z.size - np.count_nonzero(finite))
    if missing:
        z[~finite] = np.nan
        z[:, ~finite.any(axis=0)] = 0.0
    low = np.nanmin(z, axis=0)
    high = np.nanmax(z, axis=0)
    z -= low
    z /= np.maximum(high - low, 1e-12)
    z = StandardScaler(copy=False).fit_transform(z)
    if missing:
        # A zero in the standardized coordinates is the within-class probe mean.
        np.nan_to_num(z, copy=False, nan=0.0, posinf=0.0, neginf=0.0)
    return z, missing


def pearson_distance(gram, sums, n_probes):
    centered = gram - np.outer(sums, sums) / n_probes
    variances = centered.diagonal()
    if np.any(variances <= 0):
        raise ValueError("Correlation distance is undefined for a constant standardized sample.")
    norms = np.sqrt(variances)
    correlation = centered / np.outer(norms, norms)
    distances = 1 - np.clip((correlation + correlation.T) / 2, -1, 1)
    np.fill_diagonal(distances, 0.0)
    return distances


def correlation_inputs(beta, groups, blas_threads):
    grams = {label: np.zeros((len(ids), len(ids)), dtype=np.float64) for label, ids in groups.items()}
    sums = {label: np.zeros(len(ids), dtype=np.float64) for label, ids in groups.items()}
    missing_by_class = dict.fromkeys(groups, 0)
    blocks = feature_slices(beta)
    with threadpool_limits(limits=blas_threads, user_api="blas"):
        for number, part in enumerate(blocks, start=1):
            raw = beta[part, :]
            for label, ids in groups.items():
                z, missing = standardized_probes(raw[:, ids].T)
                grams[label] += z @ z.T
                sums[label] += z.sum(axis=1)
                missing_by_class[label] += missing
            del raw
            print(f"Read feature block {number}/{len(blocks)} ({part.stop:,}/{beta.shape[0]:,} CpGs)", flush=True)
    distances = {
        label: pearson_distance(grams[label], sums[label], beta.shape[0])
        for label in groups
    }
    return distances, missing_by_class


def dynamic_tree_cut(embedding):
    from dynamicTreeCut import cutreeHybrid

    condensed = pdist(embedding, metric="euclidean")
    tree = linkage(condensed, method="complete")
    namespace = cutreeHybrid.__globals__
    original_rankdata = namespace.get("rankdata")
    had_in1d = hasattr(np, "in1d")
    # Older dynamicTreeCut uses ordinal ranks as indices and calls np.in1d.
    if original_rankdata is not None:
        def integer_rankdata(*args, **kwargs):
            return np.asarray(original_rankdata(*args, **kwargs), dtype=np.int64)
        namespace["rankdata"] = integer_rankdata
    if not had_in1d:
        np.in1d = np.isin
    try:
        result = cutreeHybrid(tree, distM=squareform(condensed), **DTC)
    finally:
        if original_rankdata is not None:
            namespace["rankdata"] = original_rankdata
        if not had_in1d:
            delattr(np, "in1d")
    labels = np.asarray(result["labels"], dtype=np.int64)
    if labels.shape != (len(embedding),):
        raise RuntimeError("Dynamic Tree Cut returned an invalid label vector.")
    if np.unique(labels).size == 1:
        labels = np.ones_like(labels)
    return labels


def choose_representatives(embedding, cluster_ids, quota):
    centroid_distances = np.empty(len(embedding), dtype=float)
    queues = []
    for label in np.unique(cluster_ids):
        positions = np.flatnonzero(cluster_ids == label)
        points = embedding[positions].astype(np.float64)
        distances = np.linalg.norm(points - points.mean(axis=0), axis=1)
        centroid_distances[positions] = distances
        queues.append(positions[np.lexsort((positions, distances))])
    ordered = []
    for next_per_cluster in zip_longest(*queues):
        ordered.extend(i for i in next_per_cluster if i is not None)
        if len(ordered) >= quota:
            break
    selection = np.array(ordered[:quota], dtype=int)
    if len(selection) != quota or len(np.unique(selection)) != quota:
        raise RuntimeError("The DTC representative selection did not meet its quota.")
    within_class_rank = np.full(len(embedding), -1, dtype=int)
    within_class_rank[selection] = np.arange(1, quota + 1)
    return within_class_rank, centroid_distances


def record_plot(pdf, label, embedding, clusters, selected):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.9), layout="constrained", sharex=True, sharey=True)
    fig.suptitle(label, fontsize=16, fontweight="bold")
    axes[0].set_title(f"DTC on all eligible samples (n = {len(embedding)})", fontsize=11)
    axes[1].set_title(f"Selected for training (n = {selected.sum()})", fontsize=11)
    unused = embedding[~selected]
    axes[1].scatter(unused[:, 0], unused[:, 1], s=14, color="#C6CDD2", linewidths=0, label="Other development samples")
    unique = np.unique(clusters)
    palette = matplotlib.colormaps["tab20"] if len(unique) <= 20 else matplotlib.colormaps["hsv"].resampled(len(unique) + 1)
    for color_index, cluster in enumerate(unique):
        mask = clusters == cluster
        color = palette(color_index)
        points = embedding[mask]
        axes[0].scatter(points[:, 0], points[:, 1], s=22, color=color, alpha=.85, linewidths=0)
        chosen = embedding[mask & selected]
        axes[1].scatter(chosen[:, 0], chosen[:, 1], s=24, color=color, alpha=.94, linewidths=0)
    for ax in axes:
        ax.set_xlabel("UMAP 1")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.16, linewidth=.45)
        ax.set_axisbelow(True)
        ax.set_aspect("equal", adjustable="box")
    axes[0].set_ylabel("UMAP 2")
    axes[1].legend(loc="best", frameon=False, fontsize=8, markerscale=.86)
    pdf.savefig(fig)
    plt.close(fig)


def embed_and_select(distances, groups, quota, plot_path):
    import umap
    from matplotlib.backends.backend_pdf import PdfPages

    embedding_rows = []
    cluster_rows = []
    with PdfPages(plot_path, metadata={"Title": "Pan-cancer methylation | UMAP and DTC training selection"}) as pdf:
        for number, (label, indices) in enumerate(groups.items(), start=1):
            # UMAP receives the exact high-dimensional correlation distances.
            embedding = umap.UMAP(metric="precomputed", **UMAP).fit_transform(distances.pop(label))
            if embedding.shape != (len(indices), 3) or not np.isfinite(embedding).all():
                raise RuntimeError(f"{label}: invalid UMAP coordinates.")
            clusters = dynamic_tree_cut(embedding)
            selection_rank, center_distance = choose_representatives(embedding, clusters, quota)
            selected = selection_rank > 0
            embedding_rows.append(pd.DataFrame({
                "source_index": indices, "Dx": label, "dtc_cluster": clusters,
                "umap_1": embedding[:, 0], "umap_2": embedding[:, 1], "umap_3": embedding[:, 2],
                "centroid_distance": center_distance, "selection_rank": selection_rank,
                "selected_train": selected,
            }))
            for cluster in np.unique(clusters):
                mask = clusters == cluster
                cluster_rows.append({
                    "Dx": label, "dtc_cluster": int(cluster), "n_candidates": int(mask.sum()),
                    "n_train": int((mask & selected).sum()),
                })
            record_plot(pdf, label, embedding, clusters, selected)
            print(f"UMAP + DTC {number}/{len(groups)} {label}: {len(indices)} candidates, {quota} selected", flush=True)
    coordinates = pd.concat(embedding_rows, ignore_index=True).sort_values("source_index")
    return coordinates, pd.DataFrame(cluster_rows)


def copy_attributes(source, destination):
    for name, value in source.attrs.items():
        destination.attrs[name] = value


def write_training_h5(source, path, indices):
    beta = source["betaValues"]
    digest = hashlib.sha256()
    blocks = feature_slices(beta)
    with h5py.File(path, "w") as output:
        copy_attributes(source, output)
        source.copy("probeIDs", output)
        for name in ("Dx", "sampleIDs"):
            dataset = output.create_dataset(name, data=source[name][indices], dtype=source[name].dtype)
            copy_attributes(source[name], dataset)
        output_beta = output.create_dataset("betaValues", shape=(beta.shape[0], len(indices)), dtype=beta.dtype)
        copy_attributes(beta, output_beta)
        for number, part in enumerate(blocks, start=1):
            raw = beta[part, :]
            selected = np.ascontiguousarray(raw[:, indices], dtype=beta.dtype)
            output_beta[part, :] = selected
            digest.update(selected)
            del raw, selected
            print(f"Wrote training feature block {number}/{len(blocks)}", flush=True)
    with h5py.File(path, "r") as output:
        assert output["betaValues"].dtype == beta.dtype
        assert output["betaValues"].shape == (beta.shape[0], len(indices))
        np.testing.assert_array_equal(output["probeIDs"][:], source["probeIDs"][:])
        for name in ("Dx", "sampleIDs"):
            np.testing.assert_array_equal(output[name][:], source[name][indices])
        written_digest = hashlib.sha256()
        for part in blocks:
            written_digest.update(output["betaValues"][part, :])
        if digest.hexdigest() != written_digest.hexdigest():
            raise RuntimeError("Written betaValues differ from the selected original HDF5 values.")
    return digest.hexdigest()


def run(args):
    matplotlib.use("Agg")
    source_path = args.input.resolve(strict=True)
    outdir = args.output.resolve()
    if outdir.exists():
        raise FileExistsError(f"Output already exists: {outdir}")
    input_stat = source_path.stat()
    started = perf_counter()
    with tempfile.TemporaryDirectory(dir=outdir.parent, prefix=f".{outdir.name}-") as temporary:
        staged = Path(temporary) / "output"
        staged.mkdir()
        with h5py.File(source_path, "r") as source:
            dx, samples = read_axes(source)
            counts = Counter(dx)
            groups = {label: np.flatnonzero(dx == label) for label in sorted(counts)
                      if counts[label] >= args.min_class_size}
            if not groups:
                raise ValueError("No Dx class meets the minimum sample count.")
            smallest = min(map(len, groups.values()))
            quota = math.ceil(args.train_fraction * smallest)
            print(f"{len(dx):,} samples, {len(counts)} classes; {len(groups)} retained, {quota} TRAIN per class", flush=True)

            distances, missing = correlation_inputs(source["betaValues"], groups, args.blas_threads)
            distances_at = perf_counter()
            coords, clusters = embed_and_select(distances, groups, quota, staged / "umap_dtc_selection.pdf")
            eligible_at = perf_counter()
            coords.insert(1, "sample_id", samples[coords.source_index.to_numpy()])
            train = coords.loc[coords.selected_train, "source_index"].to_numpy(dtype=int)
            assert len(train) == len(groups) * quota and np.all(np.diff(train) > 0)
            selected_counts = Counter(dx[train])
            assert selected_counts == dict.fromkeys(groups, quota)

            manifest = pd.DataFrame({"source_index": np.arange(len(samples)), "sample_id": samples, "Dx": dx})
            manifest["class_size"] = manifest.Dx.map(counts)
            manifest["selection"] = np.where(manifest.Dx.isin(groups), "remaining", "excluded_below_min")
            manifest.loc[train, "selection"] = "train"
            manifest.to_csv(staged / "sample_manifest.tsv", sep="\t", index=False)
            coords.to_csv(staged / "umap_coordinates.tsv", sep="\t", index=False)
            clusters.to_csv(staged / "dtc_cluster_counts.tsv", sep="\t", index=False)
            class_counts = pd.DataFrame([
                {"Dx": label, "n_input": counts[label], "retained": label in groups,
                 "n_train": selected_counts[label], "n_remaining": counts[label] - quota if label in groups else 0,
                 "n_excluded": 0 if label in groups else counts[label]}
                for label in sorted(counts)
            ])
            class_counts.to_csv(staged / "class_counts.tsv", sep="\t", index=False)
            beta_digest = write_training_h5(source, staged / TRAIN_NAME, train)
            n_probes = len(source["probeIDs"])

        current_stat = source_path.stat()
        if (current_stat.st_size, current_stat.st_mtime_ns) != (input_stat.st_size, input_stat.st_mtime_ns):
            raise RuntimeError("The input HDF5 changed during preprocessing.")
        done = perf_counter()
        summary = {
            "input": str(source_path), "input_bytes": input_stat.st_size, "input_mtime_ns": input_stat.st_mtime_ns,
            "input_samples": len(samples), "input_dx_classes": len(counts), "training_h5": TRAIN_NAME,
            "filter_min_class_size": args.min_class_size, "retained_dx_classes": len(groups),
            "retained_samples": len(coords), "smallest_retained_class": smallest,
            "train_fraction_of_smallest_class": str(args.train_fraction), "quota_rule": "ceil(fraction * smallest)",
            "train_per_class": quota, "train_samples": len(train), "remaining_samples": len(coords) - len(train),
            "excluded_samples": len(samples) - len(coords), "training_beta_shape": [n_probes, len(train)],
            "training_beta_sha256": beta_digest,
            "source_metadata": "Dx, sampleIDs, probeIDs and betaValues from the source HDF5",
            "umap": {**UMAP, "metric": "exact Pearson correlation distance (precomputed)"},
            "embedding_input": "Continuous beta values, within-Dx per-CpG min-max and standardization",
            "nonfinite_values_for_embedding": missing,
            "dtc": {**DTC, "linkage": "complete", "distance": "Euclidean in 3D UMAP"},
            "selection": "Round-robin across DTC groups; nearest to each centroid first; original HDF5 order on export",
            "blas_threads": args.blas_threads,
            "versions": {name: version(name) for name in ("h5py", "numpy", "scipy", "scikit-learn", "umap-learn", "dynamicTreeCut")},
            "seconds": {"correlation_inputs": distances_at - started, "embedding_selection_plots": eligible_at - distances_at,
                        "write_and_verify": done - eligible_at, "total": done - started},
        }
        (staged / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        if outdir.exists():
            raise FileExistsError(f"Output appeared during preprocessing: {outdir}")
        staged.rename(outdir)
    print(f"Verified {n_probes:,} CpGs × {len(train):,} TRAIN samples and {len(groups)} UMAP pages: {outdir}", flush=True)


if __name__ == "__main__":
    run(parse_args())
