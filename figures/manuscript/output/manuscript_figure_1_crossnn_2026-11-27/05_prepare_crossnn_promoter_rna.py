"""Rank promoter-island targets using CrossNN and extract those genes from the TCGA matrix."""

import csv
import json
from collections import Counter
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix


WORK = Path(__file__).resolve().parent
INPUTS = WORK / "figure1_inputs"
EXPRESSION = Path(os.environ.get("CROSSNN_TCGA_EXPRESSION",
                             WORK / "tcga_inputs/tcga_mapped_fillna.csv")).expanduser()
CLINICAL = Path(os.environ.get("CROSSNN_TCGA_CLINICAL",
                           WORK / "tcga_inputs/TCGA-CDR_clinical_data.tsv")).expanduser()
N_GENES = 10
MIN_PROBES = 2


def promoter_memberships(probes):
    annotation = pd.read_csv(
        INPUTS / "model_probe_annotation_hg19.tsv.gz", sep="\t",
        usecols=["probe_id", "refseq_gene_names", "refseq_context", "cpg_island", "island_relation"],
    )
    np.testing.assert_array_equal(probes, annotation["probe_id"].to_numpy())
    annotated = annotation.loc[
        annotation["island_relation"].eq("Island") & annotation["refseq_gene_names"].notna(),
        ["refseq_gene_names", "refseq_context", "cpg_island"],
    ]
    links = []
    for position, names, contexts, island in annotated.itertuples():
        for gene, location in zip(names.split(";"), contexts.split(";"), strict=True):
            if gene and location in {"TSS200", "TSS1500"}:
                links.append((gene, island, position))
    pairs = pd.DataFrame(links, columns=["gene", "island", "position"]).drop_duplicates()
    pairs = pairs.sort_values(["gene", "island", "position"], ignore_index=True)
    loci = pairs.groupby(["gene", "island"], sort=True)["position"].agg(list)
    loci = loci[loci.str.len() >= MIN_PROBES]
    if not len(loci):
        raise ValueError("No promoter–island groups met the requested CpG coverage")
    counts = loci.str.len().to_numpy()
    member = csr_matrix(
        (1 / np.repeat(counts, counts), (np.concatenate(loci.to_numpy()), np.repeat(np.arange(len(loci)), counts))),
        shape=(len(probes), len(loci)),
    )
    return loci, member


def index_expression(stream):
    header = stream.readline()
    if header.split(b",", 1)[0] != b"Gene":
        raise ValueError("Expected the TCGA expression matrix with a Gene column")
    samples = pd.Index(next(csv.reader([header.decode()]))[1:])
    locations = {}
    offset = len(header)
    for line in stream:
        first_field = line.split(b",", 1)[0]
        gene = next(csv.reader([line.decode()]))[0] if first_field.startswith(b'"') else first_field.decode()
        if gene in locations:
            raise ValueError(f"Duplicated TCGA gene symbol {gene}")
        locations[gene] = offset
        offset += len(line)
    return samples, locations


def pick_genes(loci, member, model, order, stream, locations, n_samples):
    weights, probes, classes = model
    locator = {label: i for i, label in enumerate(classes)}
    genes = loci.index.get_level_values("gene").to_numpy()
    islands = loci.index.get_level_values("island").to_numpy()
    weights = weights[[locator[label] for label in order]].astype(np.float64)
    mean = (member.T @ weights.T).T
    mean_abs = (member.T @ np.abs(weights).T).T
    expression, chosen, selected_links = {}, [], []
    for row_index, label in enumerate(order):
        found = set()
        ranked = np.lexsort((islands, genes, -mean[row_index]))
        for i in ranked:
            gene, score = genes[i], mean[row_index, i]
            if score <= 0:
                break
            if gene not in locations or gene in found:
                continue
            if gene not in expression:
                stream.seek(locations[gene])
                record = next(csv.reader([stream.readline().decode()]))
                if record[0] != gene or len(record) != n_samples + 1:
                    raise ValueError(f"Invalid expression record for {gene}")
                values = np.asarray(record[1:], dtype=np.float64)
                if not np.isfinite(values).all() or np.any(values <= -1):
                    raise ValueError(f"Invalid untransformed expression values for {gene}")
                log_values = np.maximum(np.log2(1 + values), 0).astype(np.float32).astype(np.float64)
                sd = log_values.std(ddof=0)
                expression[gene] = (log_values - log_values.mean()) / sd if sd > 0 else None
            if expression[gene] is None:
                continue
            found.add(gene)
            positions = loci.iloc[i]
            np.testing.assert_allclose(score, weights[row_index, positions].mean(), atol=1e-14, rtol=0)
            np.testing.assert_allclose(mean_abs[row_index, i], np.abs(weights[row_index, positions]).mean(), atol=1e-14, rtol=0)
            row = len(chosen) + 1
            chosen.append((row, label, len(found), gene, islands[i], len(positions), score, mean_abs[row_index, i]))
            selected_links.extend((row, name) for name in probes[positions])
            if len(found) == N_GENES:
                break
        if len(found) != N_GENES:
            raise ValueError(f"{label} had only {len(found)} eligible genes")
    markers = pd.DataFrame(chosen, columns=[
        "row_id", "Dx", "rank", "gene", "CpG_island_hg19", "n_model_CpGs", "mean_weight", "mean_abs_weight",
    ])
    return markers, pd.DataFrame(selected_links, columns=["row_id", "probe_id"]), expression


def main():
    order = json.loads((INPUTS / "methylation_preview_render.json").read_text())["class_order"]
    crosswalk = pd.read_csv(INPUTS / "tcga_crosswalk.tsv", sep="\t")
    rna_class = crosswalk.set_index("TCGA_project")["Dx"]
    clinic = pd.read_csv(CLINICAL, sep="\t", usecols=["bcr_patient_barcode", "type"], dtype=str)
    if not clinic["bcr_patient_barcode"].is_unique or clinic.isna().any().any():
        raise ValueError("TCGA clinical identifiers or project labels are inconsistent")
    with np.load(WORK / "model_results/crossnn_weights.npz") as handle:
        model = tuple(handle[key] for key in ("weights", "probes", "classes"))
    loci, member = promoter_memberships(model[1])
    with EXPRESSION.open("rb") as stream:
        samples, locations = index_expression(stream)
        if not samples.is_unique or set(samples) != set(clinic["bcr_patient_barcode"]):
            raise ValueError("The TCGA matrix and clinical sample identifiers disagree")
        markers, links, expression = pick_genes(loci, member, model, order, stream, locations, len(samples))
    project = clinic.set_index("bcr_patient_barcode").loc[samples, "type"]
    classes = project.map(rna_class).to_numpy()
    source_columns = np.concatenate([np.flatnonzero(classes == label) for label in order])
    actual_counts = Counter(project.iloc[source_columns])
    np.testing.assert_equal(
        dict(actual_counts),
        crosswalk.set_index("TCGA_project")["n_TCGA_RNA_profiles_in_project"].to_dict(),
    )
    rna = np.stack([expression[gene][source_columns] for gene in markers["gene"]])
    markers.to_csv(INPUTS / "crossnn_promoter_top_genes.tsv", sep="\t", index=False, float_format="%.10g")
    links.to_csv(INPUTS / "crossnn_promoter_top_gene_cpgs.tsv", sep="\t", index=False)
    np.savez_compressed(
        INPUTS / "crossnn_promoter_tcga_rna.npz", zscore=rna, row_id=markers["row_id"].to_numpy(),
        gene=markers["gene"].to_numpy(dtype=str), marker_Dx=markers["Dx"].to_numpy(dtype=str),
        sample_Dx=classes[source_columns].astype(str), project=project.iloc[source_columns].to_numpy(dtype=str),
        sample_id=samples[source_columns].to_numpy(dtype=str),
    )
    report = {
        "ranked_gene_rows": len(markers), "distinct_genes": markers["gene"].nunique(),
        "selected_gene_cpg_links": len(links), "distinct_CpGs": links["probe_id"].nunique(),
        "eligible_gene_island_pairs": len(loci), "distinct_eligible_genes": loci.index.get_level_values("gene").nunique(),
        "per_class": N_GENES, "min_CpGs_per_gene_island": MIN_PROBES,
        "rna_zscore_reference_n": len(samples), "rna_display_n": rna.shape[1],
        "rna_display_class_counts": dict(Counter(classes[source_columns])),
        "rna_expression": EXPRESSION.name, "rna_clinical": CLINICAL.name,
    }
    (INPUTS / "crossnn_promoter_rna_preparation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
