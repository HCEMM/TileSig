"""Read the selected marker beta values in the previously saved training-sample order."""

import argparse
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
TRAIN = HERE.parent / "pancan_devel_v5i_umap_dtc/pancan_devel_v5i_balanced_train.h5"


def main(*, training=TRAIN, markers_path=HERE / "crossnn_island_markers.tsv",
         samples_path=HERE / "methylation_preview_sample_order.tsv",
         output=HERE / "crossnn_island_marker_beta.npz"):
    markers = pd.read_table(markers_path)
    order = pd.read_table(samples_path)
    with h5py.File(training, "r") as handle:
        probe_pos = pd.Index(handle["probeIDs"].asstr()[:]).get_indexer(markers["probe_id"])
        sample_pos = pd.Index(handle["sampleIDs"].asstr()[:]).get_indexer(order["sample_id"])
        if probe_pos.min() < 0 or sample_pos.min() < 0:
            raise ValueError("The manifest contains a marker or sample missing from the training H5")
        np.testing.assert_array_equal(handle["Dx"].asstr()[:][sample_pos], order["training_Dx"])
        unique_probe_pos, inverse = np.unique(probe_pos, return_inverse=True)
        values = handle["betaValues"]
        unique_beta = np.empty((len(unique_probe_pos), len(sample_pos)), dtype=values.dtype)
        # Contiguous reads avoid a large HDF5 point selection and preserve raw values.
        slab_rows = values.chunks[0] if values.chunks is not None else 1024
        boundaries = np.r_[0, np.flatnonzero(np.diff(unique_probe_pos // slab_rows)) + 1, len(unique_probe_pos)]
        for first, end in zip(boundaries[:-1], boundaries[1:], strict=True):
            indices = unique_probe_pos[first:end]
            start = indices[0]
            slab = values[start:indices[-1] + 1, :]
            unique_beta[first:end, :] = slab[np.ix_(indices - start, sample_pos)]
        beta = unique_beta[inverse]
    if not np.isfinite(beta).all() or beta.min() < 0 or beta.max() > 1:
        raise ValueError("The source must provide finite continuous beta values in [0, 1]")
    np.savez_compressed(
        output, beta=beta, row_id=markers["row_id"].to_numpy(),
        probe_id=markers["probe_id"].to_numpy(dtype=str), marker_Dx=markers["Dx"].to_numpy(dtype=str),
        sample_Dx=order["training_Dx"].to_numpy(dtype=str), sample_id=order["sample_id"].to_numpy(dtype=str),
    )
    print(f"Saved {beta.shape[0]} rows × {beta.shape[1]} samples in the archived sample order")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--training", type=Path, default=TRAIN)
    parser.add_argument("--markers", type=Path, default=HERE / "crossnn_island_markers.tsv")
    parser.add_argument("--samples", type=Path, default=HERE / "methylation_preview_sample_order.tsv")
    parser.add_argument("--output", type=Path, default=HERE / "crossnn_island_marker_beta.npz")
    args = parser.parse_args()
    main(training=args.training, markers_path=args.markers, samples_path=args.samples, output=args.output)
