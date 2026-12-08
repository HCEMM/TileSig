"""Build the shared 48-gene OncoPrint and cohort-prevalence tables."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


DATA = Path(__file__).resolve().parent / "inputs"
SELECTION_SOURCE = "48-gene panel defined in ROLE_GENES"
ROLE_GENES = {
    "Oncogene": (
        "KRAS NRAS HRAS BRAF PTPN11 EGFR ERBB2 FGFR2 FGFR3 KIT FLT3 "
        "PIK3CA AKT1 MTOR IDH1 IDH2 CTNNB1 NFE2L2 GNAQ GNA11"
    ).split(),
    "Tumor suppressor": (
        "TP53 RB1 CDKN2A FBXW7 PTEN NF1 STK11 KEAP1 ARID1A ARID2 SMARCA4 PBRM1 "
        "KMT2C KMT2D SETD2 BAP1 ATRX ATM BRCA1 BRCA2 APC FAT1 SMAD4 TGFBR2 VHL CASP8 CIC NOTCH1"
    ).split(),
}
EVENTS = ("Missense", "Protein-disrupting", "Splice site", "In-frame indel")
GENE_FILE = "tcga_oncoprint48_genes.tsv"
MATRIX_FILE = "tcga_oncoprint48_matrix.tsv"
SAMPLE_FILE = "tcga_oncoprint48_samples.tsv"
COUNTS_FILE = "tcga_oncoprint48_counts_by_type.tsv"
RECEIPT_FILE = "tcga_oncoprint48_provenance.json"


def main():
    genes = pd.DataFrame(
        [(gene, role) for role, group in ROLE_GENES.items() for gene in group],
        columns=["gene", "role"],
    )
    if len(genes) != 48 or not genes["gene"].is_unique:
        raise ValueError("Expected a unique 48-gene panel")
    case_file = DATA / "tcga_mutation_guide_matched_cases.tsv"
    variant_file = DATA / "tcga_mutation_guide_matched_driver_variants.tsv.gz"
    guide_order_file = DATA / "tcga_oncoprint_provenance.json"
    cases = pd.read_table(case_file, dtype=str).set_index("patient_barcode")
    if not cases.index.is_unique:
        raise ValueError("Expected unique TCGA case identifiers")
    types = json.loads(guide_order_file.read_text())["groups"]
    if len(types) != len(set(types)) or set(types) != set(cases["tumour_type"]):
        raise ValueError("The User Guide order and cohort tumour groups disagree")
    laml_queried = json.loads((DATA / "laml_pan_can_atlas_gene_ids.json").read_text())
    if not set(genes["gene"]).issubset(laml_queried):
        raise ValueError("The saved LAML query does not cover all selected genes")

    calls = pd.read_table(
        variant_file, dtype=str, usecols=["Hugo_Symbol", "patient_barcode", "tumour_type", "event"],
    ).rename(columns={"Hugo_Symbol": "gene"})
    calls = calls.loc[calls["gene"].isin(genes["gene"])]
    if not calls["event"].isin(EVENTS).all() or set(calls["gene"]) != set(genes["gene"]):
        raise ValueError("The archived mutation rows do not cover the stated genes and coding classes")
    np.testing.assert_array_equal(calls["patient_barcode"].map(cases["tumour_type"]), calls["tumour_type"])

    # Count each mutated case once per gene, including cases with multiple variant categories.
    affected = calls.drop_duplicates(["gene", "patient_barcode"])
    counts = pd.crosstab(affected["gene"], affected["tumour_type"]).reindex(
        index=genes["gene"], columns=types, fill_value=0,
    )
    cohort_sizes = cases.groupby("tumour_type").size().reindex(types)
    if counts.gt(cohort_sizes).any().any():
        raise ValueError("An affected count exceeds the corresponding cohort size")
    counts.index.name = "gene"
    rates = 100 * counts.sum(axis=1) / len(cases)
    genes["role"] = pd.Categorical(genes["role"], categories=list(ROLE_GENES), ordered=True)
    genes["cohort_mutated_cases"] = genes["gene"].map(counts.sum(axis=1))
    genes["cohort_cases"] = len(cases)
    genes["prevalence_pct"] = genes["gene"].map(rates)
    genes = genes.sort_values(
        ["role", "cohort_mutated_cases", "gene"], ascending=[True, False, True], ignore_index=True,
    )
    counts = counts.loc[genes["gene"]]

    samples = cases.loc[cases.index.isin(affected["patient_barcode"])].sort_index()
    cell_events = calls.groupby(["gene", "patient_barcode"])["event"].agg(
        lambda values: ";".join(sorted(set(values), key=EVENTS.index))
    )
    matrix = cell_events.unstack(fill_value="").reindex(index=genes["gene"], columns=samples.index, fill_value="")
    presence = matrix.ne("")
    if not presence.any(axis=0).all():
        raise ValueError("Every displayed case must have a mutation in at least one panel gene")
    # Place cases with similar mutation patterns together within each tumour type.
    selected = []
    for tumour in types:
        group = samples.index[samples["tumour_type"].eq(tumour)]
        ranked_genes = counts[tumour].sort_values(ascending=False, kind="stable").index
        signatures = presence.loc[ranked_genes, group].to_numpy()
        selected.extend(group[np.lexsort(~signatures[::-1])])
    samples = samples.loc[selected].copy()
    samples["display_order"] = np.arange(1, len(samples) + 1)
    matrix = matrix.loc[:, samples.index]

    genes["display_mutated_cases"] = presence.sum(axis=1).to_numpy()
    np.testing.assert_array_equal(genes["display_mutated_cases"], genes["cohort_mutated_cases"])
    plotted = int(genes["display_mutated_cases"].sum())
    np.testing.assert_equal(plotted, len(affected))
    genes.to_csv(DATA / GENE_FILE, sep="\t", index=False, float_format="%.12g")
    matrix.to_csv(DATA / MATRIX_FILE, sep="\t")
    samples.to_csv(DATA / SAMPLE_FILE, sep="\t")
    counts.to_csv(DATA / COUNTS_FILE, sep="\t")
    report = {
        "selection_source": SELECTION_SOURCE, "gene_roles": genes["role"].value_counts(sort=False).to_dict(),
        "cohort_cases": len(cases), "cohort_cases_by_type": cohort_sizes.to_dict(),
        "cohort_cases_with_panel_mutations": len(samples),
        "cohort_cases_without_panel_mutations": len(cases) - len(samples),
        "display_cases": len(samples), "display_case_order": SAMPLE_FILE,
        "display_cases_by_type": samples["tumour_type"].value_counts().reindex(types, fill_value=0).to_dict(),
        "display_case_selection": "Every case with at least one mutation in the plotted genes and coding classes.",
        "within_type_case_order": (
            "Group by binary mutation patterns, prioritizing genes by decreasing prevalence within "
            "the tumour type. Break ties in gene prevalence by figure row order and cases by barcode."
        ),
        "actual_mutated_gene_case_cells": plotted,
        "count_unit": "One case per gene with at least one mutation in a displayed coding class.",
        "bar_denominator": f"{len(cases)} eligible TCGA cases for every segment.",
        "within_role_order": "Decreasing pooled prevalence, then gene symbol for ties.",
        "NOTCH1": "Displayed in the tumor suppressor slice as in the shared list; role can depend on tumour context.",
        "sources_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in (case_file, variant_file, guide_order_file)},
    }
    (DATA / RECEIPT_FILE).write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(genes)} genes × {len(samples)} shown cases, prevalence from {len(cases)} cases.")
    print(genes.groupby("role", observed=True).head(3)[["role", "gene", "cohort_mutated_cases", "prevalence_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
