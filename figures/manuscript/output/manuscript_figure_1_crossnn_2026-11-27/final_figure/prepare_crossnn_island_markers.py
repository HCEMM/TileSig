"""Select existing-model markers inside CpG islands and align their island weights."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
PREVIEW = HERE.parent / "figure1_inputs"
OUT = HERE / "inputs"
PER_CLASS = 10


def main(*, per_class=PER_CLASS, output_dir=OUT):
    if per_class < 1:
        raise ValueError("The number of markers per class must be positive")
    crosswalk = pd.read_table(PREVIEW / "tcga_crosswalk.tsv")
    preview = json.loads((PREVIEW / "methylation_preview_render.json").read_text())
    order = preview["class_order"]
    if set(order) != set(crosswalk["Dx"]) or len(order) != len(set(order)):
        raise ValueError("The methylation order and validated TCGA crosswalk disagree")
    annotations = pd.read_table(
        PREVIEW / "model_probe_annotation_hg19.tsv.gz",
        usecols=["probe_id", "cpg_island", "island_relation", "hg19_position_1based"],
    )
    with np.load(HERE.parent / "model_results/crossnn_weights.npz") as model:
        classes, probes, weights = (model[k] for k in ("classes", "probes", "weights"))
    np.testing.assert_array_equal(probes, annotations["probe_id"])
    inside = annotations["island_relation"].eq("Island").to_numpy()
    islands = annotations.loc[inside, "cpg_island"].to_numpy()
    if pd.isna(islands).any():
        raise ValueError("One or more island CpGs lack an annotated interval")
    inside_probes = probes[inside]
    positions = annotations.loc[inside, "hg19_position_1based"].to_numpy(dtype=int)
    class_index = pd.Index(classes).get_indexer(order)
    if np.any(class_index < 0):
        raise ValueError("A displayed TCGA-matched class is missing from the model")

    island_probe_weights = weights[class_index][:, inside]
    records = []
    for label, score in zip(order, island_probe_weights, strict=True):
        ranked = np.lexsort((inside_probes, -score))
        positions_in_rank = pd.Index(islands[ranked]).duplicated(keep="first")
        chosen = ranked[~positions_in_rank & (score[ranked] > 0)][:per_class]
        if len(chosen) != per_class:
            raise ValueError(f"Insufficient positive island markers for {label}")
        for rank, k in enumerate(chosen, 1):
            records.append((len(records) + 1, label, rank, inside_probes[k], positions[k], islands[k], score[k]))
    markers = pd.DataFrame(records, columns=[
        "row_id", "Dx", "positive_rank", "probe_id", "hg19_position_1based", "CpG_island_hg19", "marker_weight",
    ])

    all_islands = pd.read_table(PREVIEW / "crossnn_cpg_island_scores_hg19.tsv.gz")
    selected = all_islands.loc[
        all_islands["Dx"].isin(order) & all_islands["CpG_island_hg19"].isin(markers["CpG_island_hg19"])
    ]
    columns = selected.pivot(index="CpG_island_hg19", columns="Dx", values="mean_weight")
    columns = columns.loc[:, order]
    heatmap = columns.loc[markers["CpG_island_hg19"]].set_axis(markers["row_id"])
    if not np.isfinite(heatmap.to_numpy()).all():
        raise ValueError("Some marker–island scores are missing")

    island_counts = selected.groupby("CpG_island_hg19")["n_model_CpGs"]
    if not island_counts.nunique().eq(1).all():
        raise ValueError("CpG membership varies with model class")
    markers["n_model_CpGs_in_island"] = markers["CpG_island_hg19"].map(island_counts.first())
    by_interval = annotations.loc[inside].groupby("cpg_island").indices
    for island, row in zip(columns.index, columns.to_numpy(), strict=True):
        original = island_probe_weights[:, by_interval[island]]
        np.testing.assert_allclose(row, original.mean(axis=1, dtype=np.float64), atol=8e-11, rtol=0)

    output_dir.mkdir(parents=True, exist_ok=True)
    markers.to_csv(output_dir / "crossnn_island_markers.tsv", sep="\t", index=False)
    heatmap.to_csv(output_dir / "crossnn_island_weight_matrix.tsv", sep="\t")
    report = {
        "classes": order, "rows": len(markers), "unique_marker_CpGs": markers["probe_id"].nunique(),
        "unique_CpG_islands": markers["CpG_island_hg19"].nunique(),
        "markers_per_class": per_class, "class_colors": preview["class_colors"],
        "selection": "Positive raw probe coefficient ranked within each class, restricted to the Island annotation; retain the first probe for each distinct island.",
        "island_weight": "Arithmetic mean of the signed weights of all modeled CpGs directly inside the corresponding hg19 CpG island.",
    }
    (output_dir / "crossnn_island_markers.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("rows", "unique_marker_CpGs", "unique_CpG_islands")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-class", type=int, default=PER_CLASS)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    main(per_class=args.per_class, output_dir=args.output_dir)
