"""Export the top-100 marker and sample axes for the CrossNN train/test trial."""

from dataclasses import replace
import json
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
DATA = HERE / "inputs"
SOURCE = DATA / "crossnn_1000"
TRIAL = DATA / "crossnn_100_train_test"
BLOCKS_PER_SPLIT = 3


def summarize_trial(trial_dir, markers, train_beta, train_ids, classes):
    """Use every source sample in fixed-width tumour and cohort groups."""
    import tilesig as ts

    samples = pd.read_table(trial_dir / "sample_order.tsv")
    np.testing.assert_array_equal(samples["column"], np.arange(1, len(samples) + 1))
    assert samples["sample_id"].is_unique
    with np.load(trial_dir / "crossnn_island_marker_beta.npz", allow_pickle=False) as source:
        np.testing.assert_array_equal(source["row_id"], markers["row_id"])
        np.testing.assert_array_equal(source["probe_id"], markers["probe_id"])
        np.testing.assert_array_equal(source["marker_Dx"], markers["Dx"])
        np.testing.assert_array_equal(source["sample_id"], samples["sample_id"])
        np.testing.assert_array_equal(source["sample_Dx"], samples["training_Dx"])
        beta = source["beta"]
    stored_train = samples["split"].eq("train").to_numpy()
    np.testing.assert_array_equal(samples.loc[stored_train, "sample_id"], train_ids)
    np.testing.assert_array_equal(beta[:, stored_train], train_beta)
    if beta.shape != (len(markers), len(samples)) or not np.isfinite(beta).all():
        raise ValueError("Invalid beta values or axes in the train/test archive")

    groups = list(samples.groupby(["training_Dx", "split"], sort=False))
    assert [key for key, _ in groups] == [(x, s) for x in classes for s in ("train", "remaining")]
    blocks = []
    for (label, split), group in groups:
        for indices in np.array_split(group.index.to_numpy(), BLOCKS_PER_SPLIT):
            if len(indices) == 0:
                raise ValueError(f"Too few {split} samples in {label}")
            blocks.append((label, split, indices))
    np.testing.assert_array_equal(np.concatenate([x for _, _, x in blocks]), np.arange(len(samples)))
    sizes = np.array([len(indices) for _, _, indices in blocks])
    block_ids = np.repeat(np.arange(len(blocks)), sizes)
    ordered = ts.prepare_block_summary(
        beta, block_shape=(1, int(sizes.max())), row_groups=markers["Dx"].to_numpy(),
        column_groups=block_ids, max_blocks=len(markers) * len(blocks),
    )
    expected = np.column_stack([beta[:, indices].mean(axis=1) for _, _, indices in blocks])
    np.testing.assert_allclose(ordered.means, expected, atol=2e-15)
    np.testing.assert_array_equal(ordered.measured, np.broadcast_to(sizes, ordered.measured.shape))
    ordered = replace(ordered, column_groups=pd.Series(
        [label for label, _, _ in blocks], index=ordered.means.columns,
    ))
    counts = samples.groupby("split", sort=False).size().to_dict()
    class_counts = samples.groupby(["training_Dx", "split"]).size().unstack().reindex(classes)
    return ordered, {
        "methylation_source_shape": list(beta.shape),
        "methylation_block_shape": None,
        "methylation_display_shape": list(ordered.means.shape),
        "blocks_per_type_and_split": BLOCKS_PER_SPLIT,
        "cohort_sample_counts": counts,
        "cohort_sample_counts_by_type": class_counts.to_dict(orient="index"),
        "methylation_blocks": [
            {"class": label, "split": split, "first_sample_column": int(ix[0]) + 1,
             "last_sample_column": int(ix[-1]) + 1}
            for label, split, ix in blocks
        ],
    }


def main():
    audit = json.loads((SOURCE / "crossnn_island_markers.json").read_text())
    classes = audit["classes"]
    markers = pd.read_table(SOURCE / "crossnn_island_markers.tsv")
    markers = markers.loc[markers["positive_rank"].le(100)]
    np.testing.assert_array_equal(markers["Dx"], np.repeat(classes, 100))
    cohort = pd.read_table(HERE.parent / "model_results/sample_manifest.tsv").set_index("sample_id")
    saved = pd.read_table(HERE.parent / "figure1_inputs/methylation_preview_sample_order.tsv")
    train = cohort.loc[saved["sample_id"]]
    np.testing.assert_array_equal(train["Dx"], saved["training_Dx"])
    assert train["selection"].eq("train").all()
    remaining = cohort.loc[cohort["Dx"].isin(classes) & cohort["selection"].eq("remaining")]
    assert remaining.index.is_unique and train.index.is_unique and not train.index.isin(remaining.index).any()
    parts = []
    for label in classes:
        parts.extend((train.loc[train["Dx"].eq(label)], remaining.loc[remaining["Dx"].eq(label)]))
    samples = pd.concat(parts)[["Dx", "selection", "source_index"]].rename(
        columns={"Dx": "training_Dx", "selection": "split"},
    ).reset_index()
    samples.insert(0, "column", np.arange(1, len(samples) + 1))
    np.testing.assert_array_equal(samples.loc[samples["split"].eq("train"), "sample_id"], saved["sample_id"])
    assert samples["sample_id"].is_unique

    TRIAL.mkdir(parents=True, exist_ok=True)
    markers.to_csv(TRIAL / "crossnn_island_markers.tsv", sep="\t", index=False)
    samples.to_csv(TRIAL / "sample_order.tsv", sep="\t", index=False)
    print(f"{len(markers):,} marker rows; {len(train):,} training and {len(remaining):,} held-out samples.")


if __name__ == "__main__":
    main()
