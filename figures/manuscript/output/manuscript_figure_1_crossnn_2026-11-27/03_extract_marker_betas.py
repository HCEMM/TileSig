#!/usr/bin/env python3
"""Extract Figure 1 marker CpGs from the balanced, original-beta training H5."""

from collections import Counter
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
RUN = ROOT / "pancan_crossnn_published_balanced"
TRAIN = ROOT / "pancan_devel_v5i_umap_dtc/pancan_devel_v5i_balanced_train.h5"


def main():
    markers = pd.read_csv(RUN / "methylation_preview_top_positive_cpgs.tsv", sep="\t")
    with h5py.File(TRAIN, "r") as h5:
        source_rows = pd.Index(h5["probeIDs"].asstr()[:])
        source_samples = h5["sampleIDs"].asstr()[:]
        source_classes = h5["Dx"].asstr()[:]
        positions = source_rows.get_indexer(markers.probe_id)
        if (positions < 0).any():
            raise ValueError("A marker CpG is missing from the training H5.")
        classes = markers.Dx.drop_duplicates().tolist()
        sample_indices = np.flatnonzero(np.isin(source_classes, classes))
        assert Counter(source_classes[sample_indices]) == dict.fromkeys(classes, 45)
        unique_positions, inverse = np.unique(positions, return_inverse=True)
        # Read each CpG only once and retain its class-specific rank rows.
        original = h5["betaValues"][unique_positions, :][:, sample_indices]
        beta = original[inverse, :]
    assert np.isfinite(beta).all()
    np.savez_compressed(
        RUN / "methylation_preview_data.npz", beta=beta,
        probe_id=markers.probe_id.to_numpy(dtype=str), marker_Dx=markers.Dx.to_numpy(dtype=str),
        positive_rank=markers.positive_rank.to_numpy(), crossnn_weight=markers.crossnn_weight.to_numpy(),
        sample_id=source_samples[sample_indices].astype(str), sample_Dx=source_classes[sample_indices].astype(str),
    )
    print(f"Selected {beta.shape[0]} marker rows × {beta.shape[1]} TRAIN samples from {len(classes)} classes.")


if __name__ == "__main__":
    main()
