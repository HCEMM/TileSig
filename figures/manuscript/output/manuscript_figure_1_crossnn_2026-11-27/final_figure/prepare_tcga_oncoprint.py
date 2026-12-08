"""Build a balanced display of TCGA MC3 coding mutations for guide-matched cases."""

from collections import Counter
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
INPUT = HERE / "inputs"
GUIDE = REPO / "validation/gallery_tcga_2026-11-13/prepared/samples.tsv"
ORDER = REPO / "validation/real_data_ordered_2026-11-25/tcga/auto/orders.npz"
MAF = INPUT / "mc3.v0.2.8.PUBLIC.maf.gz"
MAF_MD5 = "639ad8f8386e98dacc22e439188aa8fa"
QA_MD5 = "05ddd2270fb1fb24fbdc2fe9bf7384e5"
DISPLAY_N = 10
SEED = 42
EFFECTS = {
    "Missense_Mutation": "Missense",
    "Nonsense_Mutation": "Protein-disrupting",
    "Frame_Shift_Del": "Protein-disrupting",
    "Frame_Shift_Ins": "Protein-disrupting",
    "Nonstop_Mutation": "Protein-disrupting",
    "Translation_Start_Site": "Protein-disrupting",
    "Splice_Site": "Splice site",
    "In_Frame_Del": "In-frame indel",
    "In_Frame_Ins": "In-frame indel",
}
VARIANT_FIELDS = [
    "Tumor_Sample_Barcode", "Hugo_Symbol", "Variant_Classification",
    "Chromosome", "Start_Position", "End_Position", "Reference_Allele",
    "Tumor_Seq_Allele2", "HGVSp_Short",
]


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "md5").hexdigest()


def load_reference():
    guide = pd.read_table(GUIDE, dtype=str)
    if not guide["sample_id"].is_unique or guide.isna().any().any():
        raise ValueError("Guide sample or tumour labels are inconsistent")
    with np.load(ORDER) as saved:
        column_order = saved["tcga_column"]
    np.testing.assert_array_equal(np.sort(column_order), np.arange(len(guide)))
    order = guide.iloc[column_order]["tumour_type"].drop_duplicates().tolist()
    table = pd.read_excel(INPUT / "bailey_2018_tables.xlsx", sheet_name="Table S1", header=3)
    drivers = table.loc[table["Decision"].isin(["official", "rescued"]), ["Cancer", "Gene"]].drop_duplicates()
    if drivers["Gene"].nunique() != 299:
        raise ValueError("Unexpected Bailey et al. Table S1 driver catalogue")
    tcga = guide.set_index("sample_id")["tumour_type"]
    return tcga, order, drivers


def extract_mc3(tcga, genes):
    quality_path = INPUT / "merged_sample_quality_annotations.tsv"
    for path, expected in ((MAF, MAF_MD5), (quality_path, QA_MD5)):
        if digest(path) != expected:
            raise ValueError(f"{path.name} did not match the GDC manifest checksum")
    qc = pd.read_table(quality_path, usecols=["aliquot_barcode", "Do_not_use"], dtype=str)
    exclude = set(qc.loc[qc["Do_not_use"].eq("True"), "aliquot_barcode"])
    seen_aliquots, flagged, chunks = set(), set(), []
    pass_count = 0
    for chunk in pd.read_csv(
        MAF, sep="\t", comment="#", chunksize=125_000,
        usecols=[*VARIANT_FIELDS, "FILTER"], dtype=str, na_filter=False,
    ):
        aliquot = chunk["Tumor_Sample_Barcode"]
        patient = aliquot.str[:12]
        eligible = chunk["FILTER"].eq("PASS") & patient.isin(tcga.index)
        flagged.update(aliquot[eligible & aliquot.isin(exclude)])
        eligible &= ~aliquot.isin(exclude)
        tumour_sample = aliquot.str[13:15].isin([f"{i:02}" for i in range(1, 10)])
        if (eligible & ~tumour_sample).any():
            raise ValueError("A guide-matched PASS record has an unexpected TCGA tumour sample code")
        seen_aliquots.update(aliquot[eligible].unique())
        pass_count += int(eligible.sum())
        known = chunk["Hugo_Symbol"].isin(genes) & chunk["Variant_Classification"].isin(EFFECTS)
        chunks.append(chunk.loc[eligible & known, VARIANT_FIELDS])
    samples = pd.DataFrame({"aliquot_barcode": sorted(seen_aliquots)})
    samples["patient_barcode"] = samples["aliquot_barcode"].str[:12]
    samples["tumour_type"] = samples["patient_barcode"].map(tcga)
    samples["is_nonprimary"] = ~samples["aliquot_barcode"].str[13:15].isin(["01", "03"])
    # RNA profiles use case IDs. Prefer a primary tumour aliquot where a case is represented twice.
    samples = samples.sort_values(["patient_barcode", "is_nonprimary", "aliquot_barcode"])
    samples = samples.drop_duplicates("patient_barcode").drop(columns="is_nonprimary")
    variants = pd.concat(chunks, ignore_index=True).drop_duplicates()
    variants = variants[variants["Tumor_Sample_Barcode"].isin(samples["aliquot_barcode"])].copy()
    variants["event"] = variants["Variant_Classification"].map(EFFECTS)
    variants["patient_barcode"] = variants["Tumor_Sample_Barcode"].str[:12]
    variants["tumour_type"] = variants["patient_barcode"].map(tcga)
    samples = samples.rename(columns={"aliquot_barcode": "mutation_sample_id"})
    samples["mutation_source"] = "GDC MC3"
    variants["mutation_source"] = "GDC MC3"
    stats = {
        "guide_matched_eligible_PASS_records": pass_count,
        "profiled_aliquots_matching_guide": len(seen_aliquots),
        "guide_matched_aliquots_excluded_by_GDC_quality": len(flagged),
        "multiple_aliquots_removed": len(seen_aliquots) - len(samples),
    }
    return samples, variants, stats


def read_laml(tcga, genes):
    """Recover the LAML group from the cBioPortal TCGA PanCancer Atlas profile."""
    raw_cases = (INPUT / "laml_pan_can_atlas_sequenced.txt").read_text()
    sequenced = next(line.split(":", 1)[1].split() for line in raw_cases.splitlines() if line.startswith("case_list_ids:"))
    if len(set(sequenced)) != len(sequenced):
        raise ValueError("The cBioPortal sequenced sample list contains duplicates")
    samples = pd.DataFrame({"mutation_sample_id": sorted(sequenced)})
    samples["patient_barcode"] = samples["mutation_sample_id"].str[:12]
    samples["tumour_type"] = samples["patient_barcode"].map(tcga)
    samples = samples.loc[samples["tumour_type"].eq("LAML")].copy()
    if not samples["patient_barcode"].is_unique:
        raise ValueError("The LAML file contains multiple samples for the same guide case")
    samples["mutation_source"] = "cBioPortal LAML PanCancer Atlas"
    records = json.loads((INPUT / "laml_pan_can_atlas_mutations.json").read_text())
    map_fields = [
        "sampleId", "gene", "mutationType", "chr", "startPosition", "endPosition",
        "referenceAllele", "variantAllele", "proteinChange",
    ]
    event_rows = []
    for entry in records:
        if entry["sampleId"] not in sequenced or entry["patientId"] != entry["sampleId"][:12]:
            raise ValueError("A mutation record is outside the cBioPortal sequenced sample list")
        if entry["mutationStatus"] not in ("Somatic", "."):
            continue
        values = [entry[key] for key in map_fields]
        values[1] = values[1]["hugoGeneSymbol"]
        event_rows.append(values)
    variants = pd.DataFrame(event_rows, columns=VARIANT_FIELDS).drop_duplicates()
    variants = variants.loc[
        variants["Tumor_Sample_Barcode"].isin(samples["mutation_sample_id"])
        & variants["Hugo_Symbol"].isin(genes)
        & variants["Variant_Classification"].isin(EFFECTS)
    ].copy()
    variants["event"] = variants["Variant_Classification"].map(EFFECTS)
    variants["patient_barcode"] = variants["Tumor_Sample_Barcode"].str[:12]
    variants["tumour_type"] = "LAML"
    variants["mutation_source"] = "cBioPortal LAML PanCancer Atlas"
    return samples, variants


def assign_genes(samples, variants, order, drivers):
    all_genes = sorted(drivers["Gene"].unique())
    count = samples["tumour_type"].value_counts().reindex(order, fill_value=0)
    if count.min() < 1:
        raise ValueError(f"No verified mutation cases for {count.index[count.eq(0)].tolist()}")
    affected = variants.drop_duplicates(["Hugo_Symbol", "patient_barcode"])
    matrix = pd.crosstab(affected["tumour_type"], affected["Hugo_Symbol"]).reindex(
        index=order, columns=all_genes, fill_value=0,
    )
    n = count.to_numpy()[:, None]
    cases = matrix.to_numpy()
    inside = cases / n
    outside = (cases.sum(axis=0) - cases) / (n.sum() - n)
    cohort_label = {"COAD": "COADREAD", "READ": "COADREAD"}
    official = set(drivers.itertuples(index=False, name=None))
    supported = np.array([
        [(cohort_label.get(label, label), gene) in official for gene in all_genes] for label in order
    ])
    # Prioritize published tissue matches, then maximize the total within-minus-outside frequency.
    preferred = len(order) + 1
    objective = np.where(cases >= 2, preferred * supported + inside - outside, -1000.0)
    row, column = linear_sum_assignment(objective, maximize=True)
    if len(row) != len(order) or np.any(cases[row, column] < 2):
        raise ValueError("A distinct recurrent candidate could not be found for every tumour type")
    return pd.DataFrame({
        "tumour_type": order,
        "gene": np.asarray(all_genes)[column],
        "n_profiled_cases": n[:, 0],
        "n_cases_with_mutation": cases[row, column],
        "frequency_in_type": inside[row, column],
        "frequency_outside_type": outside[row, column],
        "frequency_difference": inside[row, column] - outside[row, column],
        "bailey_type_assignment": supported[row, column],
    })


def select_display(genes, samples, variants):
    rng = np.random.default_rng(SEED)
    gene_order = genes["gene"].tolist()
    events = variants.loc[variants["Hugo_Symbol"].isin(gene_order)].copy()
    event_types = list(dict.fromkeys(EFFECTS.values()))
    by_case_gene = events.groupby(["patient_barcode", "Hugo_Symbol"])["event"].agg(
        lambda values: ";".join(x for x in event_types if x in set(values))
    )
    sample_burden = events.groupby("patient_barcode")["Hugo_Symbol"].nunique()
    chosen = []
    for row in genes.itertuples(index=False):
        group = samples.loc[samples["tumour_type"].eq(row.tumour_type)]
        cases = group["patient_barcode"].to_numpy()
        affected = group["patient_barcode"].isin(events.loc[events["Hugo_Symbol"].eq(row.gene), "patient_barcode"]).to_numpy()
        size = min(DISPLAY_N, len(cases))
        k = int(np.floor(size * affected.mean() + 0.5))
        selected = np.concatenate([
            rng.choice(cases[affected], k, replace=False),
            rng.choice(cases[~affected], size - k, replace=False),
        ])
        own = set(cases[affected])
        selected = sorted(selected, key=lambda case: (case not in own, -sample_burden.get(case, 0), case))
        chosen.extend(selected)
    sample_order = samples.set_index("patient_barcode").loc[chosen].reset_index()
    sample_order["display_order"] = np.arange(1, len(sample_order) + 1)
    events = events.loc[events["patient_barcode"].isin(chosen)]
    onco = by_case_gene.unstack(fill_value="").reindex(index=chosen, columns=gene_order, fill_value="").T
    onco.index.name = "gene"
    actual_nonempty = len(events[["patient_barcode", "Hugo_Symbol"]].drop_duplicates())
    np.testing.assert_equal(np.count_nonzero(onco.to_numpy() != ""), actual_nonempty)
    genes = genes.copy()
    genes["n_displayed_cases"] = genes["tumour_type"].map(sample_order["tumour_type"].value_counts())
    genes["n_displayed_with_mutation"] = [
        int(onco.loc[row.gene, sample_order.loc[sample_order["tumour_type"].eq(row.tumour_type), "patient_barcode"]].ne("").sum())
        for row in genes.itertuples(index=False)
    ]
    return genes, sample_order, events, onco


def main():
    start = perf_counter()
    tcga, order, drivers = load_reference()
    laml_genes = set(json.loads((INPUT / "laml_pan_can_atlas_gene_ids.json").read_text()))
    if not set(drivers.loc[drivers["Cancer"].eq("LAML"), "Gene"]).issubset(laml_genes):
        raise ValueError("A published LAML-specific driver was absent from the portal query")
    common_genes = set(drivers["Gene"]) & laml_genes
    drivers = drivers.loc[drivers["Gene"].isin(common_genes)]
    samples, variants, stats = extract_mc3(tcga, common_genes)
    laml_samples, laml_variants = read_laml(tcga, common_genes)
    if samples["tumour_type"].eq("LAML").any():
        raise ValueError("The TCGA-LAML supplement would overlap the MC3 result")
    samples = pd.concat([samples, laml_samples], ignore_index=True)
    variants = pd.concat([variants, laml_variants], ignore_index=True)
    genes = assign_genes(samples, variants, order, drivers)
    genes, sample_order, events, onco = select_display(genes, samples, variants)
    genes.to_csv(INPUT / "tcga_oncoprint_genes.tsv", sep="\t", index=False, float_format="%.8g")
    sample_order.to_csv(INPUT / "tcga_oncoprint_samples.tsv", sep="\t", index=False)
    events.to_csv(INPUT / "tcga_oncoprint_variants.tsv", sep="\t", index=False)
    onco.to_csv(INPUT / "tcga_oncoprint_matrix.tsv", sep="\t")
    samples.to_csv(INPUT / "tcga_mutation_guide_matched_cases.tsv", sep="\t", index=False)
    variants.to_csv(INPUT / "tcga_mutation_guide_matched_driver_variants.tsv.gz", sep="\t", index=False)
    report = {
        "tcga_guide_profiles": len(tcga), "groups": order, "n_eligible_matched_cases": len(samples),
        "n_matched_panel_driver_variant_rows": len(variants), "n_display_cases": len(sample_order),
        "n_display_genes": len(genes), "n_display_variant_rows": len(events), "seed": SEED,
        "n_LAML_cBioPortal_matched_cases": len(laml_samples),
        "n_ranked_driver_candidates": len(common_genes),
        "sample_order": "Tumour order of the guide. Stratified within each type: round(10 × cohort frequency) cases carrying the assigned driver, then random sampling without replacement inside both strata.",
        "ranking": "Unique global assignment. Maximize the number of Bailey Table S1 tissue matches, then the sum of inside-minus-outside frequency differences. Require two cases per gene in its assigned type.",
        "denominator": "TCGA guide cases with a match to a tumour aliquot with one or more MC3 PASS records, after excluding exact Do_not_use matches and using a single primary-preferred aliquot per case. LAML uses the cBioPortal TCGA PanCancer Atlas sequenced sample list.",
        "coverage": dict(Counter(samples["tumour_type"])), "maf_md5": MAF_MD5,
        "seconds": perf_counter() - start, **stats,
    }
    (INPUT / "tcga_oncoprint_provenance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(genes.to_string(index=False))
    print(f"Verified {len(samples)} eligible TCGA cases; plotted {onco.shape} in {report['seconds']:.1f} s")


if __name__ == "__main__":
    main()
