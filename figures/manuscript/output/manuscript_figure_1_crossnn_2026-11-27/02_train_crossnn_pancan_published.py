#!/usr/bin/env python3
"""Train the published pan-cancer CrossNN recipe and evaluate the saved model."""

import argparse
from collections import Counter
import json
from pathlib import Path
import pickle
from time import perf_counter

import h5py
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.preprocessing import LabelEncoder
import torch
from torch import nn
from torch.nn import functional as F


ROOT = Path(__file__).resolve().parent
SPLIT_DIR = ROOT / "pancan_devel_v5i_umap_dtc"
OUTPUT = ROOT / "pancan_crossnn_published_balanced"
MODEL_NAME = "pancan_balanced_crossnn.pkl"
EPOCHS = 3000
BATCH_SIZE = 32
LEARNING_RATE = 0.0001
WEIGHT_DECAY = 0.0001
KEEP_FRACTION = 0.005
BETA_THRESHOLD = 0.6
SEED = 42


class DNN(nn.Module):
    def __init__(self, n_input, n_output):
        super().__init__()
        self.layer_out = nn.Linear(n_input, n_output, bias=False)

    def forward(self, samples):
        return self.layer_out(samples)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("train", "evaluate"), nargs="?", default="train")
    parser.add_argument("--train-h5", type=Path, default=SPLIT_DIR / "pancan_devel_v5i_balanced_train.h5")
    parser.add_argument("--source-h5", type=Path, default=ROOT / "pancan_devel_v5i.h5")
    parser.add_argument("--manifest", type=Path, default=SPLIT_DIR / "sample_manifest.tsv")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("--epochs must be positive")
    return args


def read_manifest(path):
    manifest = pd.read_csv(path, sep="\t", dtype={"sample_id": str, "Dx": str})
    np.testing.assert_array_equal(manifest.source_index.to_numpy(), np.arange(len(manifest)))
    if not manifest.sample_id.is_unique:
        raise ValueError("The split manifest must contain one row per sample.")
    return manifest


def axes(h5):
    probes = h5["probeIDs"].asstr()[:]
    samples = h5["sampleIDs"].asstr()[:]
    labels = h5["Dx"].asstr()[:]
    if h5["betaValues"].shape != (len(probes), len(samples)) or len(samples) != len(labels):
        raise ValueError("HDF5 must have aligned probe × sample betaValues, probeIDs, sampleIDs and Dx.")
    if len(set(probes)) != len(probes) or len(set(samples)) != len(samples):
        raise ValueError("The HDF5 probe and sample identifiers must be unique.")
    return probes, samples, labels


def encoded_beta(values):
    encoded = np.where(values > BETA_THRESHOLD, np.int8(1), np.int8(-1))
    encoded[~np.isfinite(values)] = 0
    return encoded


def read_encoded(beta, sample_indices, probe_indices):
    # The original compressed H5 stores full-width feature blocks.
    block_height = beta.chunks[0] if beta.chunks else 4096
    samples_by_probe = np.empty((len(sample_indices), len(probe_indices)), dtype=np.int8)
    for start in range(0, beta.shape[0], block_height):
        stop = min(start + block_height, beta.shape[0])
        left, right = np.searchsorted(probe_indices, (start, stop))
        if left == right:
            continue
        full_block = beta[start:stop, :]
        selected = full_block[np.ix_(probe_indices[left:right] - start, sample_indices)]
        samples_by_probe[:, left:right] = encoded_beta(selected).T
        del full_block, selected
    return samples_by_probe


def atomic_json(path, payload):
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def save_model(model, encoder, probes, outdir):
    state = {name: value.detach().cpu() for name, value in model.state_dict().items()}
    weights_temp = outdir / ".pancan_balanced_crossnn.pth.tmp"
    torch.save(state, weights_temp)
    weights_temp.replace(outdir / "pancan_balanced_crossnn.pth")
    pickle_temp = outdir / f".{MODEL_NAME}.tmp"
    with pickle_temp.open("wb") as stream:
        pickle.dump([state, encoder, pd.DataFrame({"probe_id": probes})], stream)
    pickle_temp.replace(outdir / MODEL_NAME)


def load_model(path, device):
    # Read the locally produced CrossNN prediction bundle.
    with path.open("rb") as stream:
        state, encoder, probe_table = pickle.load(stream)
    probes = probe_table["probe_id"].astype(str).to_numpy()
    model = DNN(len(probes), len(encoder.classes_)).to(device)
    model.load_state_dict(state)
    return model.eval(), encoder, probes


def masked_logits(model, encoded, rows, columns):
    # One uniform mask for the whole batch, as in the authors' training.py.
    # Gathering its complement computes the same layer with zeros elsewhere.
    values = encoded[rows[:, None], columns[None, :]].float()
    weights = model.layer_out.weight.index_select(1, columns)
    return F.linear(values, weights)


def train(args, manifest, device):
    outdir = args.output
    if any((outdir / f).exists() for f in (MODEL_NAME, "epochs.tsv", "train_summary.json")):
        raise FileExistsError(f"Training outputs already exist in {outdir}")
    started = perf_counter()
    with h5py.File(args.train_h5, "r") as h5:
        probes, samples, labels = axes(h5)
        expected = manifest.loc[manifest.selection == "train"]
        np.testing.assert_array_equal(samples, expected.sample_id.to_numpy())
        np.testing.assert_array_equal(labels, expected.Dx.to_numpy())
        print(f"Encoding {len(samples):,} TRAIN samples × {len(probes):,} CpGs at beta > {BETA_THRESHOLD:g}", flush=True)
        matrix = read_encoded(h5["betaValues"], np.arange(len(samples)), np.arange(len(probes)))

    # The released example hard-codes its brain reference size. Apply the
    # published zero-variance rule to the actual training samples here.
    keep = matrix.min(axis=0) != matrix.max(axis=0)
    used_probes = probes[keep]
    if len(used_probes) == 0:
        raise ValueError("No variable CpGs are available in the training samples.")
    full_batches = len(samples) // BATCH_SIZE
    if full_batches == 0:
        raise ValueError("TRAIN must have at least one full batch.")
    kept_count = len(used_probes) - int((1 - KEEP_FRACTION) * len(used_probes))
    encoder = LabelEncoder().fit(labels)
    torch.manual_seed(SEED)
    sample_rng = torch.Generator(device=device).manual_seed(SEED)
    mask_rng = np.random.default_rng(SEED)
    encoded = torch.from_numpy(np.ascontiguousarray(matrix[:, keep])).to(device)
    del matrix
    targets = torch.from_numpy(encoder.transform(labels)).to(device=device, dtype=torch.long)
    model = DNN(len(used_probes), len(encoder.classes_)).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    criterion = nn.CrossEntropyLoss()
    model.train()
    fit_start = perf_counter()
    settings = {
        "cohort": str(args.train_h5), "training_samples": len(samples), "classes": len(encoder.classes_),
        "counts": dict(sorted(Counter(labels).items())), "source_cpgs": len(probes), "variable_cpgs": len(used_probes),
        "epochs": args.epochs, "keep_fraction": KEEP_FRACTION, "kept_cpgs_per_batch": kept_count,
        "batch_size": BATCH_SIZE, "batches_per_epoch": full_batches, "drop_last": True,
        "beta_threshold": BETA_THRESHOLD, "adam_lr": LEARNING_RATE, "adam_weight_decay": WEIGHT_DECAY,
        "seed": SEED, "device": str(device), "torch": torch.__version__,
        "source_code": "https://gitlab.com/euskirchen-lab/crossNN/-/blob/master/training.py",
        "publication": "https://doi.org/10.1038/s43018-025-00976-5",
    }
    atomic_json(outdir / "train_config.json", settings)
    print(f"Training on {device}: {args.epochs:,} epochs, {len(used_probes):,} variable CpGs, {kept_count:,} CpGs kept per batch.", flush=True)
    with (outdir / "epochs.tsv").open("w", encoding="utf-8", buffering=1) as history:
        history.write("epoch\tmean_cross_entropy\tseconds_since_training_start\n")
        for epoch in range(1, args.epochs + 1):
            shuffled = torch.randperm(len(encoded), device=device, generator=sample_rng)
            loss_sum = torch.zeros((), device=device)
            for batch in range(full_batches):
                rows = shuffled[batch * BATCH_SIZE:(batch + 1) * BATCH_SIZE]
                columns = torch.from_numpy(mask_rng.choice(len(used_probes), kept_count, replace=False)).to(device)
                optimizer.zero_grad(set_to_none=True)
                loss = criterion(masked_logits(model, encoded, rows, columns), targets[rows])
                loss.backward()
                optimizer.step()
                loss_sum += loss.detach()
            mean_loss = loss_sum.item() / full_batches
            if not np.isfinite(mean_loss):
                raise RuntimeError(f"The training loss became nonfinite at epoch {epoch}.")
            elapsed = perf_counter() - fit_start
            history.write(f"{epoch}\t{mean_loss:.8g}\t{elapsed:.3f}\n")
            if epoch in (1, 2, 5) or epoch % 10 == 0 or epoch == args.epochs:
                eta = elapsed * (args.epochs - epoch) / epoch / 60
                print(f"Epoch {epoch:4d}/{args.epochs} | masked loss {mean_loss:.6f} | elapsed {elapsed / 60:.1f} min | ETA {eta:.1f} min", flush=True)

    save_model(model, encoder, used_probes, outdir)
    restored, restored_encoder, restored_probes = load_model(outdir / MODEL_NAME, device)
    np.testing.assert_array_equal(restored_probes, used_probes)
    np.testing.assert_array_equal(restored_encoder.classes_, encoder.classes_)
    with torch.inference_mode():
        torch.testing.assert_close(restored(encoded[:2].float()), model(encoded[:2].float()), rtol=0, atol=0)
    settings.update({"training_seconds": elapsed, "last_epoch_loss": mean_loss,
                     "end_to_end_seconds": perf_counter() - started, "model": MODEL_NAME})
    atomic_json(outdir / "train_summary.json", settings)
    print(f"Saved and verified {outdir / MODEL_NAME}", flush=True)


def official_probabilities(logits):
    # The released predictor standardizes logits per sample before softmax.
    scale = logits.std(dim=1, correction=0, keepdim=True)
    centered = logits - logits.mean(dim=1, keepdim=True)
    return torch.softmax(centered / torch.where(scale > 0, scale, 1.0), dim=1)


def evaluate(args, manifest, device):
    started = perf_counter()
    model, encoder, probes = load_model(args.output / MODEL_NAME, device)
    test = manifest.loc[manifest.selection == "remaining"].copy()
    train = manifest.loc[manifest.selection == "train"]
    if test.empty or set(train.sample_id) & set(test.sample_id):
        raise ValueError("The remaining development samples must be present and disjoint from TRAIN.")
    if set(encoder.classes_) != set(train.Dx) or set(test.Dx) - set(encoder.classes_):
        raise ValueError("The remaining samples and the model classes must follow the training manifest.")
    with h5py.File(args.source_h5, "r") as h5:
        source_probes, samples, labels = axes(h5)
        np.testing.assert_array_equal(samples, manifest.sample_id.to_numpy())
        np.testing.assert_array_equal(labels, manifest.Dx.to_numpy())
        mapped = pd.Index(source_probes).get_indexer(probes)
        if np.any(mapped < 0) or np.any(np.diff(mapped) <= 0):
            raise ValueError("The reference HDF5 must contain the saved probe panel in the same order.")
        print(f"Evaluating {len(test):,} remaining development samples", flush=True)
        encoded = read_encoded(h5["betaValues"], test.source_index.to_numpy(dtype=int), mapped)
    parts = []
    with torch.inference_mode():
        for start in range(0, len(encoded), 128):
            batch = torch.from_numpy(encoded[start:start + 128]).to(device, dtype=torch.float32)
            parts.append(official_probabilities(model(batch)).cpu().numpy())
    probs = np.concatenate(parts)
    if not np.isfinite(probs).all():
        raise RuntimeError("The model produced nonfinite scores.")
    classes = encoder.classes_
    predicted = classes[probs.argmax(axis=1)]
    truth = test.Dx.to_numpy()
    test["predicted_Dx"] = predicted
    test["max_crossnn_score"] = probs.max(axis=1)
    test["covered_probes"] = np.count_nonzero(encoded, axis=1)
    outdir = args.output
    test.to_csv(outdir / "remaining_predictions.tsv", sep="\t", index=False)
    scores = pd.DataFrame(probs, columns=classes)
    scores.insert(0, "sample_id", test.sample_id.to_numpy())
    scores.to_csv(outdir / "remaining_scores.tsv", sep="\t", index=False)
    cm = pd.DataFrame(confusion_matrix(truth, predicted, labels=classes), index=classes, columns=classes)
    cm.to_csv(outdir / "remaining_confusion.tsv", sep="\t", index_label="true_Dx")
    by_class = classification_report(truth, predicted, labels=classes, output_dict=True, zero_division=0)
    pd.DataFrame([{"Dx": label, **by_class[label]} for label in classes]).to_csv(
        outdir / "remaining_per_class.tsv", sep="\t", index=False
    )
    results = {
        "cohort": "Remaining samples in the same development HDF5 after UMAP-DTC selection",
        "samples": len(test), "classes": len(classes), "correct": int(np.count_nonzero(truth == predicted)),
        "accuracy": accuracy_score(truth, predicted), "balanced_accuracy": balanced_accuracy_score(truth, predicted),
        "macro_f1": f1_score(truth, predicted, average="macro"), "seconds": perf_counter() - started,
    }
    atomic_json(outdir / "remaining_metrics.json", results)
    print(f"Evaluation complete | n={len(test):,} | accuracy={results['accuracy']:.4f} | balanced accuracy={results['balanced_accuracy']:.4f} | macro F1={results['macro_f1']:.4f}", flush=True)


def main():
    args = arguments()
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    device = torch.device(args.device)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable in this Python environment.")
    manifest = read_manifest(args.manifest)
    if args.stage == "train":
        train(args, manifest, device)
    else:
        evaluate(args, manifest, device)


if __name__ == "__main__":
    main()
