"""Extract group-specific promoter-island mean beta from the balanced training H5."""

from collections import Counter
import os
from pathlib import Path

import h5py
import numpy as np
import pandas as pd


ROOT = Path(os.environ.get("CROSSNN_WORK_DIR", Path(__file__).resolve().parent)).expanduser()
RUN = ROOT / "pancan_crossnn_published_balanced"
TRAIN = Path(os.environ.get(
    "CROSSNN_TRAIN_H5", ROOT / "pancan_devel_v5i_umap_dtc/pancan_devel_v5i_balanced_train.h5",
)).expanduser()


def main():
    markers = pd.read_csv(RUN / "crossnn_promoter_top_genes.tsv", sep="\t")
    links = pd.read_csv(RUN / "crossnn_promoter_top_gene_cpgs.tsv", sep="\t")
    probe_groups = links.groupby("row_id", sort=True)["probe_id"].agg(list).reindex(markers["row_id"])
    np.testing.assert_equal(probe_groups.str.len().to_numpy(), markers["n_model_CpGs"].to_numpy())
    union = pd.Index(links["probe_id"].unique())
    with h5py.File(TRAIN, "r") as h5:
        positions = pd.Index(h5["probeIDs"].asstr()[:]).get_indexer(union)
        if positions.min() < 0:
            raise ValueError("A promoter CpG is missing from the training data")
        classes = h5["Dx"].asstr()[:]
        ids = h5["sampleIDs"].asstr()[:]
        samples = np.concatenate([
            np.flatnonzero(classes == label) for label in markers["Dx"].drop_duplicates()
        ])
        if Counter(classes[samples]) != dict.fromkeys(markers["Dx"].unique(), 45):
            raise ValueError("The crosswalk and balanced training classes disagree")
        take = np.argsort(positions)
        source = h5["betaValues"][positions[take], :][:, samples]
        union = union[take]
    if not np.isfinite(source).all() or source.min() < 0 or source.max() > 1:
        raise ValueError("Expected finite continuous beta values in [0, 1]")
    beta = np.stack([source[union.get_indexer(probes)].mean(axis=0) for probes in probe_groups])
    np.savez_compressed(
        RUN / "crossnn_promoter_beta.npz", beta=beta, row_id=markers["row_id"].to_numpy(),
        gene=markers["gene"].to_numpy(dtype=str), marker_Dx=markers["Dx"].to_numpy(dtype=str),
        sample_Dx=classes[samples].astype(str), sample_id=ids[samples].astype(str),
    )
    print(f"Extracted {len(union)} distinct CpGs and checked {len(markers)} row memberships; beta shape {beta.shape}")


if __name__ == "__main__":
    main()
