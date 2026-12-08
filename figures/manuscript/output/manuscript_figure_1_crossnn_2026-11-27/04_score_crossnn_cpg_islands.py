"""Summarize model weights for probes located inside annotated hg19 CpG islands."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix


WORK = Path(__file__).resolve().parent
INPUTS = WORK / "figure1_inputs"


def main():
    with np.load(WORK / "model_results/crossnn_weights.npz") as model:
        weights = model["weights"]
        classes = model["classes"]
        probes = model["probes"]
    annotations = pd.read_csv(
        INPUTS / "model_probe_annotation_hg19.tsv.gz", sep="\t",
        usecols=["probe_id", "cpg_island", "island_relation"],
    )
    np.testing.assert_array_equal(annotations["probe_id"].to_numpy(), probes)
    in_island = annotations["island_relation"].eq("Island").to_numpy()
    mapped = annotations.loc[in_island, "cpg_island"]
    if mapped.isna().any() or not mapped.str.fullmatch(r"chr[^:]+:\d+-\d+").all():
        raise ValueError("Some island probes lack one valid hg19 island interval")

    island_index, island_names = pd.factorize(mapped, sort=True)
    probe_count = np.bincount(island_index)
    member = csr_matrix(
        (1.0 / probe_count[island_index], (np.arange(len(island_index)), island_index)),
        shape=(len(island_index), len(island_names)),
    )
    island_weights = weights[:, in_island].astype(np.float64)
    signed_mean = (member.T @ island_weights.T).T
    abs_mean = (member.T @ np.abs(island_weights).T).T
    np.testing.assert_allclose(np.asarray(member.sum(axis=0)), 1, atol=1e-14, rtol=0)
    for island in np.linspace(0, len(island_names) - 1, 24, dtype=int):
        original = island_weights[:, island_index == island]
        np.testing.assert_allclose(signed_mean[:, island], original.mean(axis=1), atol=1e-14, rtol=0)
        np.testing.assert_allclose(abs_mean[:, island], np.abs(original).mean(axis=1), atol=1e-14, rtol=0)

    rows = pd.DataFrame({
        "Dx": np.repeat(classes, len(island_names)),
        "CpG_island_hg19": np.tile(island_names, len(classes)),
        "n_model_CpGs": np.tile(probe_count, len(classes)),
        "mean_weight": signed_mean.ravel(),
        "mean_abs_weight": abs_mean.ravel(),
    })
    rows.to_csv(INPUTS / "crossnn_cpg_island_scores_hg19.tsv.gz", sep="\t", index=False, float_format="%.10g")
    report = {
        "annotation": "IlluminaHumanMethylation450kanno.ilmn12.hg19 0.6.1",
        "n_classes": len(classes), "n_model_probes": len(probes),
        "n_in_island_probes": int(in_island.sum()), "n_islands_with_model_probes": len(island_names),
        "n_single_probe_islands": int((probe_count == 1).sum()),
        "mean_weight": "Arithmetic mean of signed model coefficients in the island.",
        "mean_abs_weight": "Arithmetic mean of absolute model coefficients in the island.",
    }
    (INPUTS / "crossnn_cpg_island_scores_hg19.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
