#!/usr/bin/env python3
"""Match CrossNN classes to the TCGA expression cohort and rank positive CpGs."""

from collections import Counter
import csv
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "model_results"
OUT = HERE / "figure1_inputs"
TCGA_RNA = Path(os.environ.get("CROSSNN_TCGA_EXPRESSION",
                             HERE / "tcga_inputs/tcga_mapped_fillna.csv")).expanduser()
TCGA_CLINICAL = Path(os.environ.get("CROSSNN_TCGA_CLINICAL",
                           HERE / "tcga_inputs/TCGA-CDR_clinical_data.tsv")).expanduser()
CPGS_PER_CLASS = 10
PATIENT_ID = r"^(TCGA-[A-Z0-9]{2}-[A-Z0-9]{4})(?:[-_]|$)"


def tcga_crosswalk(manifest):
    clinical = pd.read_csv(TCGA_CLINICAL, sep="\t", usecols=["bcr_patient_barcode", "type"],
                           dtype=str)
    with TCGA_RNA.open(newline="", encoding="utf-8-sig") as stream:
        sample_names = next(csv.reader(stream))[1:]
    assert len(sample_names) == len(set(sample_names))
    rna_metadata = clinical.set_index("bcr_patient_barcode").loc[sample_names].reset_index()
    assert len(rna_metadata) == len(sample_names) and rna_metadata["type"].notna().all()
    retained = manifest.loc[manifest.selection.isin(["train", "remaining"])].copy()
    retained["patient"] = retained.sample_id.str.upper().str.extract(PATIENT_ID)
    matched = retained.merge(rna_metadata, left_on="patient", right_on="bcr_patient_barcode",
                             validate="many_to_one")
    if matched.groupby("patient").Dx.nunique().gt(1).any():
        raise ValueError("A matched TCGA case has multiple CrossNN classes.")
    matched["in_train"] = matched.selection.eq("train")
    crosswalk = (
        matched.groupby(["Dx", "type"], as_index=False, sort=True)
        .agg(n_H5_matches=("source_index", "size"), n_TCGA_patients=("patient", "nunique"),
             n_train_matches=("in_train", "sum"))
        .rename(columns={"type": "TCGA_project"})
    )
    crosswalk["n_remaining_matches"] = crosswalk.n_H5_matches - crosswalk.n_train_matches
    crosswalk["n_TCGA_RNA_profiles_in_project"] = crosswalk.TCGA_project.map(rna_metadata["type"].value_counts())
    crosswalk["n_balanced_train_in_Dx"] = crosswalk.Dx.map(Counter(retained.loc[retained.selection == "train", "Dx"]))
    # The observed pairs determine the sample cohorts. These two published
    # cross-project names have direct patient-ID support in the actual inputs.
    aliases = {"CO-READ": {"COAD", "READ"}, "MELAN": {"SKCM"}}
    for label, rows in crosswalk.groupby("Dx", sort=False):
        if set(rows.TCGA_project) != aliases.get(label, {label}):
            raise ValueError(f"Review the project-level crosswalk for {label}.")
    summary = {
        "TCGA_RNA_file": TCGA_RNA.name, "TCGA_clinical_file": TCGA_CLINICAL.name,
        "RNA_total_profiles": len(sample_names), "RNA_TCGA_projects": int(rna_metadata["type"].nunique()),
        "retained_H5_samples_with_TCGA_ID": int(retained.patient.notna().sum()),
        "matched_distinct_TCGA_patients": int(matched.patient.nunique()),
        "matched_H5_samples": len(matched), "common_CrossNN_classes": int(crosswalk.Dx.nunique()),
        "TCGA_projects_in_common_classes": int(crosswalk.TCGA_project.nunique()),
        "QC_unmatched_TCGA_ID_H5_rows": int(retained.patient.notna().sum()) - len(matched),
        "TCGA_RNA_profiles_in_matched_projects": int(rna_metadata["type"].isin(crosswalk.TCGA_project).sum()),
    }
    return crosswalk, summary


def top_positive_probes(weights, probes, classes, common):
    records = []
    for label in common:
        row = weights[np.flatnonzero(classes == label).item()]
        order = np.lexsort((probes, -row))[:CPGS_PER_CLASS]
        if not (row[order] > 0).all():
            raise ValueError(f"Fewer than {CPGS_PER_CLASS} positive CpGs for {label}.")
        records.extend({"Dx": label, "positive_rank": rank, "probe_id": probes[position],
                        "crossnn_weight": row[position]}
                       for rank, position in enumerate(order, start=1))
    return pd.DataFrame(records)


def main():
    OUT.mkdir(exist_ok=True)
    manifest = pd.read_csv(RESULTS / "sample_manifest.tsv", sep="\t", dtype={"sample_id": str, "Dx": str})
    crosswalk, summary = tcga_crosswalk(manifest)
    common = crosswalk.Dx.drop_duplicates().to_list()
    with np.load(RESULTS / "crossnn_weights.npz") as result:
        probes = result["probes"]
        assert set(common).issubset(result["classes"])
        ranked = top_positive_probes(result["weights"], probes, result["classes"], common)
    crosswalk.to_csv(OUT / "tcga_crosswalk.tsv", sep="\t", index=False)
    ranked.to_csv(OUT / "methylation_preview_top_positive_cpgs.tsv", sep="\t", index=False)
    (OUT / "model_probes.txt").write_text("\n".join(probes.tolist()) + "\n", encoding="ascii")
    summary.update({"preview_positive_CpGs_per_class": CPGS_PER_CLASS,
                    "preview_marker_rows": len(ranked), "preview_unique_CpGs": ranked.probe_id.nunique()})
    (OUT / "tcga_crosswalk_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
