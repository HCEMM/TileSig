"""Use the genome-wide BED union to anchor the fetal lung family signal panels."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd


BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
REFERENCE_RUN = BASE.with_name("manuscript_figure_2_fetal_promoter_profiles_2026-11-26")
REFERENCE_DATA = REFERENCE_RUN / "data"
sys.path.insert(0, str(REFERENCE_RUN))
import profile_data


def genome_merge(sources, work):
    combined = work / "all_peaks.bed"
    with combined.open("wb") as output:
        for row in sources.itertuples(index=False):
            digest = hashlib.sha256()
            count = 0
            with Path(row.path).open("rb") as source:
                for raw_line in source:
                    digest.update(raw_line)
                    line = raw_line.rstrip(b"\r\n")
                    if line.strip():
                        output.write(line + b"\n")
                        count += 1
            assert digest.hexdigest() == row.sha256 and count == row.input_records, row.path
    sorted_peaks = work / "sorted_peaks.bed"
    with sorted_peaks.open("wb") as output:
        subprocess.run(
            ["sort", "-S", "256M", "-T", str(work), "-k1,1", "-k2,2n", "-k3,3n", str(combined)],
            stdout=output, env=dict(os.environ, LC_ALL="C"), check=True,
        )
    merged = DATA / "genome_merged_peaks.bed"
    with merged.open("wb") as output:
        subprocess.run(
            ["bedtools", "merge", "-i", str(sorted_peaks), "-d", "-1"], stdout=output, check=True,
        )
    return merged


def prepare():
    DATA.mkdir(exist_ok=True)
    sources = pd.read_csv(REFERENCE_DATA / "bed_sources.tsv", sep="\t")
    assert len(sources) == 63
    with tempfile.TemporaryDirectory(prefix="figure2-family-merge-") as directory:
        work = Path(directory)
        merged = genome_merge(sources, work)
        # Intersect fixed ArchR promoters only after the genome-wide merge is complete.
        hits_path = work / "promoter_hits.bed"
        with hits_path.open("wb") as output:
            subprocess.run(
                ["bedtools", "intersect", "-a", str(REFERENCE_DATA / "promoters.bed"),
                 "-b", str(merged), "-wo"], stdout=output, check=True,
            )
        hits = pd.read_csv(hits_path, sep="\t", header=None, names=[
            "chrom", "promoter_start", "promoter_end", "gene", "peak_chrom", "peak_start",
            "peak_end", "overlap_bp",
        ])
    promoters = pd.read_csv(REFERENCE_DATA / "promoters.tsv", sep="\t")
    assert len(promoters) == 9820 and hits.chrom.eq(hits.peak_chrom).all()
    hits = hits.merge(promoters[["gene", "row_index", "tss_0based"]], validate="many_to_one")
    hits["peak_midpoint"] = (hits.peak_start + hits.peak_end) // 2
    hits["distance_to_tss"] = (hits.peak_midpoint - hits.tss_0based).abs()
    hits = hits.sort_values(
        ["row_index", "overlap_bp", "distance_to_tss", "peak_start", "peak_end"],
        ascending=[True, False, True, True, True], kind="stable",
    )
    peak_columns = ["gene", "peak_start", "peak_end", "overlap_bp", "peak_midpoint", "distance_to_tss"]
    anchors = promoters.merge(hits.drop_duplicates("gene")[peak_columns], on="gene", how="left", sort=False)
    comparison = pd.read_csv(REFERENCE_DATA / "merge_order_comparison.tsv", sep="\t")
    assert anchors.gene.tolist() == comparison.gene.tolist()
    for column in ("peak_start", "peak_end", "overlap_bp", "midpoint"):
        source = "peak_midpoint" if column == "midpoint" else column
        np.testing.assert_array_equal(anchors[source], comparison[f"merge_first_{column}"])
    anchors["window_start"] = anchors.peak_midpoint - profile_data.HALF_WINDOW
    anchors["window_end"] = anchors.peak_midpoint + profile_data.HALF_WINDOW
    anchors["anchor_in_promoter"] = (
        anchors.peak_midpoint.ge(anchors.promoter_start) & anchors.peak_midpoint.lt(anchors.promoter_end)
    )
    anchors["window_hits_promoter"] = (
        anchors.window_start.lt(anchors.promoter_end) & anchors.window_end.gt(anchors.promoter_start)
    )
    anchors["status"] = np.where(anchors.peak_midpoint.notna(), "selected", "no_promoter_peak")
    outside = anchors.window_start.lt(0) | anchors.window_end.gt(anchors.chromosome_length)
    anchors.loc[outside, "status"] = "window_outside_reference"
    number_fields = [*peak_columns[1:], "window_start", "window_end"]
    anchors[number_fields] = anchors[number_fields].astype("Int64")
    anchors.to_csv(DATA / "gene_anchors.tsv", sep="\t", index=False)
    selected = anchors.loc[anchors.status.eq("selected")].assign(score=0)
    selected[["chrom", "window_start", "window_end", "gene", "score", "strand"]].to_csv(
        DATA / "signal_windows.bed", sep="\t", index=False, header=False,
    )
    _, _, bed_dir, track_dir = profile_data.inventory_paths()
    genes, cells = profile_data.gallery_order()
    assert genes.gene.tolist() == anchors.gene.tolist()
    manifest = profile_data.track_manifest(sorted(bed_dir.glob("*.bed")), track_dir, cells)
    manifest.to_csv(DATA / "track_manifest.tsv", sep="\t", index=False)
    with merged.open("rb") as source:
        merged_count = sum(1 for _ in source)
    receipt = {
        "bed_files": len(sources), "peaks_before_merge": int(sources.input_records.sum()),
        "genome_merged_peaks": merged_count, "merged_peak_sha256": profile_data.sha256(merged),
        "merge_rule": "Genome-wide merge of any peaks overlapping by at least one base, then promoter intersection.",
        "promoter_reference": str(REFERENCE_DATA / "promoters.tsv"),
        "promoter_sha256": profile_data.sha256(REFERENCE_DATA / "promoters.tsv"),
        "genes": len(anchors), "genes_per_status": anchors.status.value_counts().to_dict(),
        "windows_without_promoter_overlap": int((~selected.window_hits_promoter).sum()),
        "same_coordinates_as_previous_merge_order_comparison": True,
        "family_order": pd.unique(manifest.display_family).tolist(),
    }
    profile_data.write_json(DATA / "coordinates_receipt.json", receipt)
    print(f"{merged_count:,} merged intervals, {len(selected):,} anchored genes", flush=True)


def normalization_denominator(record, pybigwig):
    # Raw ArchR tiles obey integer insertion counts times 10^4 / sum(ReadsInTSS).
    # Use two regions to find the one-count increment, then test independent loci.
    calibration_loci = [("chr1", 1_000_000, 9_000_000), ("chr19", 35_000_000, 41_000_000)]
    validation_loci = [("chr2", 30_000_000, 35_000_000), ("chr7", 25_000_000, 29_000_000)]
    with pybigwig.open(record.path) as bw:
        tiles = []
        for loci in (calibration_loci, validation_loci):
            tiles.append(np.fromiter(
                (value for region in loci for _, _, value in bw.intervals(*region) if value > 0),
                dtype=np.float64,
            ))
    assert all(len(raw) > 100 for raw in tiles), record.cell_type
    step = float(tiles[0].min())
    inferred = 10_000 / step
    full_match = bool(np.isclose(inferred, record.full_cell_reads_in_tss, rtol=2e-7, atol=0))
    denominator = float(record.full_cell_reads_in_tss if full_match else inferred)
    assert denominator <= record.full_cell_reads_in_tss * (1 + 2e-7), record.cell_type
    errors = []
    for raw in tiles:
        counts = raw * denominator / 10_000
        errors.append(float(np.max(np.abs(counts - np.rint(counts)) / np.maximum(1., counts))))
    assert max(errors) <= 2e-7, (record.cell_type, errors)
    return {
        "cell_type": record.cell_type, "one_count_signal": step, "track_reads_in_tss": denominator,
        "denominator_source": "full_metadata_verified_by_signal" if full_match else "inferred_from_signal",
        "calibration_tiles": len(tiles[0]), "validation_tiles": len(tiles[1]),
        "max_relative_integer_error": max(errors),
    }


def get_weights(workers):
    optional_module = os.environ.get("FIG2_PYBIGWIG_MODULE_DIR")
    if optional_module:
        sys.path.append(optional_module)
    import pyBigWig

    tracks = pd.read_csv(DATA / "track_manifest.tsv", sep="\t")
    meta = pd.read_csv(
        profile_data.REFERENCE / "GeneScore_cell_metadata.tsv.gz", sep="\t", usecols=["cell_type", "ReadsInTSS"],
    )
    grouped = meta.groupby("cell_type").ReadsInTSS.agg(["count", "sum"])
    assert tracks.cells.eq(tracks.cell_type.map(grouped["count"])).all()
    tracks["full_cell_reads_in_tss"] = tracks.cell_type.map(grouped["sum"])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(
            lambda record: normalization_denominator(record, pyBigWig), tracks.itertuples(index=False),
        ))
    weights = tracks[["track_index", "cell_type", "display_family", "cells", "full_cell_reads_in_tss"]].merge(
        pd.DataFrame(results), on="cell_type", validate="one_to_one", sort=False,
    )
    weights["weight_within_family"] = weights.track_reads_in_tss / (
        weights.groupby("display_family").track_reads_in_tss.transform("sum")
    )
    np.testing.assert_allclose(weights.groupby("display_family").weight_within_family.sum(), 1)
    weights.to_csv(DATA / "family_track_weights.tsv", sep="\t", index=False)
    print(weights.denominator_source.value_counts().to_string(), flush=True)


def pool_families():
    rows = pd.read_csv(DATA / "signal_rows.tsv", sep="\t")
    receipts = pd.read_csv(DATA / "signal_receipts.tsv", sep="\t").set_index("cell_type")
    weights = pd.read_csv(DATA / "family_track_weights.tsv", sep="\t")
    family_arrays = []
    index = []
    for family, members in weights.groupby("display_family", sort=False):
        arrays = []
        for cell_type in members.cell_type:
            with np.load(DATA / "tracks" / receipts.loc[cell_type, "matrix"], allow_pickle=False) as raw:
                assert raw["values"].shape == (len(rows), 50) and (raw["covered_bp"] == 100).all()
                arrays.append(raw["values"])
        pooled = np.average(np.stack(arrays), axis=0, weights=members.weight_within_family.to_numpy())
        family_arrays.append(pooled.astype(np.float32))
        index.append({
            "display_family": family, "fine_cell_types": len(members), "GeneScore_cells": int(members.cells.sum()),
            "tracks_with_inferred_denominator": int(members.denominator_source.eq("inferred_from_signal").sum()),
            "pdf_page": 2 + (len(family_arrays) - 1) // 3,
            "panel_on_page": 1 + (len(family_arrays) - 1) % 3,
        })
    assert len(family_arrays) == 12 and rows.in_all_signal_panels.all()
    pd.DataFrame(index).to_csv(DATA / "family_index.tsv", sep="\t", index=False)
    np.save(DATA / "family_profiles.npy", np.stack(family_arrays), allow_pickle=False)
    print(f"{len(family_arrays)} families in gallery order", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "extract", "weights", "pool"])
    parser.add_argument("--workers", type=int, default=6)
    arguments = parser.parse_args()
    if arguments.stage == "prepare":
        prepare()
    elif arguments.stage == "extract":
        profile_data.DATA = DATA
        profile_data.extract(arguments.workers)
    elif arguments.stage == "weights":
        get_weights(arguments.workers)
    else:
        pool_families()
