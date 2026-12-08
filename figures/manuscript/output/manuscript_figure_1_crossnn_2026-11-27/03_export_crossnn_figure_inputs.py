#!/usr/bin/env python3
"""Verify the released predictor interface and export CrossNN weights for Figure 1."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy

import h5py
import numpy as np
import pandas as pd
import torch


ROOT = Path(__file__).resolve().parent
RUN = ROOT / "pancan_crossnn_published_balanced"
MODEL = RUN / "pancan_balanced_crossnn.pkl"
TRAINER = ROOT / "02_train_crossnn_pancan_published.py"


def verify_predictor(released, model, encoder, probes, trainer):
    device = released.device
    manifest = pd.read_csv(ROOT / "pancan_devel_v5i_umap_dtc/sample_manifest.tsv", sep="\t")
    remaining = manifest.loc[manifest.selection == "remaining"].drop_duplicates("Dx").head(3)
    assert len(remaining) == 3
    sample_indices = remaining.source_index.to_numpy(dtype=int)
    with h5py.File(ROOT / "pancan_devel_v5i.h5", "r") as source:
        source_probes = source["probeIDs"].asstr()[:4096]
        probe_positions = pd.Index(probes).get_indexer(source_probes)
        located = probe_positions >= 0
        values = source["betaValues"][:4096, sample_indices][located, :]
    selected_probes = source_probes[located]
    positions = probe_positions[located]
    encoded = trainer["encoded_beta"](values)
    max_difference = 0.0
    covered = []
    with torch.inference_mode():
        for observed in encoded.T:
            input_table = pd.DataFrame({"probe_id": selected_probes, "methylation_call": observed})
            scores, labels, overlap = released.predict(input_table)
            expected = pd.Series(scores, index=labels).reindex(encoder.classes_).to_numpy()
            dense = np.zeros((1, len(probes)), dtype=np.float32)
            dense[0, positions] = observed
            logits = model(torch.from_numpy(dense).to(device))
            actual = trainer["official_probabilities"](logits)[0].cpu().numpy()
            np.testing.assert_allclose(actual, expected, rtol=3e-5, atol=2e-7)
            assert encoder.classes_[actual.argmax()] == labels[0]
            assert overlap == np.count_nonzero(observed)
            max_difference = max(max_difference, float(np.abs(actual - expected).max()))
            covered.append(int(overlap))
    return {"remaining_samples_checked": len(covered), "covered_probes": covered,
            "max_absolute_score_difference": max_difference}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-predictor", type=Path, required=True)
    args = parser.parse_args()
    trainer = runpy.run_path(str(TRAINER))
    reference = runpy.run_path(str(args.reference_predictor))
    released = reference["NN_classifier"](str(MODEL))
    model, encoder, probes = trainer["load_model"](MODEL, released.device)
    check = verify_predictor(released, model, encoder, probes, trainer)
    classes = encoder.classes_.astype(str)
    probes = probes.astype(str)
    weights = model.layer_out.weight.detach().cpu().numpy()
    expected = json.loads((RUN / "train_summary.json").read_text())
    assert weights.shape == (expected["classes"], expected["variable_cpgs"])
    assert list(classes) == sorted(expected["counts"]) and len(probes) == len(set(probes))
    assert np.isfinite(weights).all()

    staging = RUN / ".crossnn_weights.npz"
    np.savez_compressed(staging, weights=weights, probes=probes, classes=classes)
    staging.replace(RUN / "crossnn_weights.npz")
    with MODEL.open("rb") as stream:
        model_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    check.update({"model_sha256": model_sha256, "weight_shape_class_by_probe": list(weights.shape),
                  "reference_blob": "d7e1554a784b3af50a1341920612d527ba8e1689"})
    trainer["atomic_json"](RUN / "published_predictor_check.json", check)
    print(json.dumps(check, indent=2), flush=True)


if __name__ == "__main__":
    main()
