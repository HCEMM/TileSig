"""Prepare a 15-subtype epithelial peak catalog and donor pseudobulks."""

from concurrent.futures import ProcessPoolExecutor, as_completed
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import h5py
import numpy as np
import pandas as pd
from scipy.sparse import csc_matrix


HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent
REPO = OUTPUT.parent
DATA = HERE / "data"
WORK = HERE / "work"
PRIOR = OUTPUT / "manuscript_figure_2_fetal_promoter_profiles_2026-11-26"
sys.path.insert(0, str(PRIOR))
from profile_data import (  # noqa: E402
    HALF_WINDOW, INVENTORY, REFERENCE, inventory_paths, sha256, write_json,
)

COUNTS_METADATA = REFERENCE / "GeneScore_cell_metadata.tsv.gz"
PRIOR_TRACKS = OUTPUT / "manuscript_figure_2_fetal_cell_families_2026-11-26/data/track_manifest.tsv"
PEAKS_BED = "Pseudobulk/cell_type/all_cells_group_counts_peaks.bed"
COORDS = ["chrom", "start", "end"]
EARLY = "Early tip/stalk/airway progenitor"


def pybigwig_module():
    module_dir = os.environ.get("FIG2_PYBIGWIG_MODULE_DIR")
    if module_dir:
        sys.path.append(module_dir)
    import pyBigWig
    return pyBigWig


def assign_cells(tracks):
    cells = pd.read_csv(
        COUNTS_METADATA, sep="\t",
        usecols=["GeneScore_cell_id", "Sample", "cell_type", "donor", "stage", "dissection"],
    )
    assert cells.GeneScore_cell_id.is_unique and len(cells) == 100940
    selected = cells.loc[cells.cell_type.isin(tracks.cell_type)].copy()
    assert len(selected) == int(tracks.cells.sum())
    observed = selected.groupby("cell_type").size().reindex(tracks.cell_type).to_numpy()
    np.testing.assert_array_equal(observed, tracks.cells.to_numpy())
    assert not selected.donor.isna().any()
    groups = (selected.groupby(["cell_type", "donor"], as_index=False)
              .agg(n_cells=("Sample", "size"), n_libraries=("Sample", "nunique"))
              .merge(tracks[["cell_type", "track_index"]], on="cell_type", validate="many_to_one")
              .sort_values(["track_index", "donor"], ignore_index=True))
    groups.insert(0, "pseudobulk", [f"PB{i:03d}" for i in range(len(groups))])
    groups.to_csv(DATA / "all_pseudobulk_metadata.tsv", sep="\t", index=False)
    selected = selected.merge(groups[["cell_type", "donor", "pseudobulk"]],
                              on=["cell_type", "donor"], validate="many_to_one")
    tissue = (selected.groupby(["donor", "stage", "dissection"], dropna=False, as_index=False)
              .agg(cells=("Sample", "size"), libraries=("Sample", "nunique")))
    tissue.to_csv(DATA / "epithelial_sample_composition.tsv", sep="\t", index=False)
    return cells, selected, groups


def merge_selected_beds(tracks, bed_dir):
    receipts = []
    with (WORK / "all_intervals.bed").open("w") as combined:
        for track in tracks.itertuples(index=False):
            path = bed_dir / f"{track.stem}.bed"
            peaks = pd.read_csv(path, sep="\t", comment="#", header=None, usecols=[0, 1, 2], names=COORDS)
            assert len(peaks) and peaks.start.ge(0).all() and peaks.start.lt(peaks.end).all(), str(path)
            peaks.to_csv(combined, sep="\t", index=False, header=False)
            receipts.append({"cell_type": track.cell_type, "bed": str(path),
                             "sha256": sha256(path), "intervals": len(peaks)})
    pd.DataFrame(receipts).to_csv(DATA / "bed_sources.tsv", sep="\t", index=False)
    with (WORK / "sorted_intervals.bed").open("w") as sorted_bed:
        subprocess.run(["sort", "-k1,1", "-k2,2n", "-k3,3n", str(WORK / "all_intervals.bed")],
                       check=True, stdout=sorted_bed, env={**os.environ, "LC_ALL": "C"})
    merged = DATA / "epithelial_merged_peaks.hg38.bed"
    with merged.open("w") as result:
        subprocess.run(["bedtools", "merge", "-d", "-1", "-i", str(WORK / "sorted_intervals.bed")],
                       check=True, stdout=result)
    return merged, sum(row["intervals"] for row in receipts)


def prepare():
    DATA.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    (WORK / "per_arrow").mkdir(exist_ok=True)
    inventory = json.loads(INVENTORY.read_text())
    _, first_arrow, beds, tracks_path = inventory_paths()
    tracks = pd.read_csv(PRIOR_TRACKS, sep="\t")
    all_epithelial = tracks.loc[tracks.display_family.eq("Epithelium")]
    assert len(all_epithelial) == 16
    tracks = all_epithelial.loc[all_epithelial.cell_type.ne("Squamous")].copy()
    assert len(tracks) == 15 and tracks.bed_status.eq("exact_filename").all()
    tracks["track_index"] = np.arange(len(tracks))
    for track in tracks.itertuples(index=False):
        path = Path(track.path)
        assert path.parent == tracks_path and path.is_file()
        assert (path.stat().st_size, path.stat().st_mtime_ns) == (track.size_bytes, track.mtime_ns)
    tracks.to_csv(DATA / "track_manifest.tsv", sep="\t", index=False)

    merged, n_bed_input = merge_selected_beds(tracks, beds)
    with h5py.File(first_arrow, "r") as arrow:
        features = arrow["PeakMatrix/Info/FeatureDF"][:]
    features = features.astype([(name, features.dtype[name].str) for name in features.dtype.names])
    np.save(WORK / "feature_index.npy", features)
    peak_table = pd.DataFrame({
        "chrom": np.char.decode(features["seqnames"]),
        "start": features["start"] - 1,
        "end": features["end"],
    })
    assert len(peak_table) == 745716 and not peak_table.duplicated().any()
    aligned_bed = pd.read_csv(beds.parents[2] / PEAKS_BED, sep="\t", header=None, names=COORDS)
    pd.testing.assert_frame_equal(
        peak_table.sort_values(COORDS, ignore_index=True),
        aligned_bed.sort_values(COORDS, ignore_index=True),
        check_dtype=False,
    )
    fixed_bed = WORK / "peakmatrix_features.hg38.bed"
    peak_table.insert(3, "feature_id", np.arange(len(peak_table)) + 1)
    peak_table.to_csv(fixed_bed, sep="\t", index=False, header=False)

    overlap_path = WORK / "candidate_peaks.bed"
    with overlap_path.open("w") as result:
        subprocess.run(["bedtools", "intersect", "-a", str(fixed_bed),
                        "-b", str(merged), "-u"], check=True, stdout=result)
    candidates = pd.read_csv(overlap_path, sep="\t", header=None, names=COORDS + ["feature_id"])
    pybigwig = pybigwig_module()
    with pybigwig.open(tracks.iloc[0].path) as handle:
        chrom_sizes = handle.chroms()
    chrom_lengths = peak_table.chrom.map(chrom_sizes)
    midpoint = (peak_table.start + peak_table.end) // 2
    peak_table["candidate"] = peak_table.feature_id.isin(candidates.feature_id).astype(np.int8)
    peak_table["plot_eligible"] = (
        midpoint.ge(HALF_WINDOW) & (midpoint + HALF_WINDOW).le(chrom_lengths)
    ).astype(np.int8)
    peak_table.to_csv(DATA / "peak_catalog.tsv.gz", sep="\t", index=False, compression="gzip")
    write_json(DATA / "chromosome_lengths.json", chrom_sizes)

    all_cells, selected, groups = assign_cells(tracks)
    write_json(DATA / "preparation.json", {
        "archr_fixed_peaks": len(peak_table),
        "input_bed_intervals": n_bed_input,
        "merged_intervals": sum(1 for _ in merged.open()),
        "fixed_peaks_overlapping_merged_bed": len(candidates),
        "candidate_peaks_with_complete_windows": int((peak_table.candidate & peak_table.plot_eligible).sum()),
        "selected_types": tracks.cell_type.tolist(),
        "selected_nuclei": len(selected),
        "all_donors_before_model_filtering": int(selected.donor.nunique()),
        "n_arrows": len(inventory["arrow_files"]),
        "pseudobulk_profiles_before_model_filtering": len(groups),
        "coding": "0-based half-open, 1-based feature IDs in archived PeakMatrix order",
        "annotation_sha256": sha256(COUNTS_METADATA),
    })
    print(f"{n_bed_input:,} BED intervals; {len(candidates):,} candidate PeakMatrix intervals", flush=True)
    return inventory, all_cells, selected, groups


def sum_arrow(source, metadata, selected, tag):
    path, expected_bytes, expected_mtime = source
    sample = path.stem
    stat = path.stat()
    assert (stat.st_size, stat.st_mtime_ns) == (expected_bytes, expected_mtime), path
    stored = WORK / "per_arrow" / f"{sample}.npz"
    receipt = stored.with_suffix(".json")
    identity = {"sample": sample, "bytes": expected_bytes, "mtime": expected_mtime, "input_digest": tag}
    if stored.is_file() and receipt.is_file():
        previous = json.loads(receipt.read_text())
        if all(previous.get(key) == value for key, value in identity.items()):
            return previous

    reference = np.load(WORK / "feature_index.npy", mmap_mode="r")
    with h5py.File(path, "r") as arrow:
        matrix = arrow["PeakMatrix"]
        if not np.array_equal(matrix["Info/FeatureDF"][:], reference):
            raise ValueError(f"PeakMatrix coordinates or order differ in {sample}")
        assert arrow["Metadata/Sample"].asstr()[0] == sample
        assert matrix["Info/Units"].asstr()[0] == "Counts"
        assert matrix["Info/Class"].asstr()[0] == "Sparse.Integer.Matrix"
        parameters = matrix["Info/Params"][0]
        assert parameters["ceiling"] == 4 and parameters["binarize"] == 0
        ids = pd.Index(np.char.add(f"{sample}#", matrix["Info/CellNames"].asstr()[:].astype(str)))
        assert ids.is_unique and len(ids) == len(metadata) and ids.isin(metadata).all()
        labels = selected.reindex(ids)
        cells = np.flatnonzero(labels.notna())
        group_keys, assignment = np.unique(labels.iloc[cells].to_numpy(dtype=str), return_inverse=True)
        group_counts = np.bincount(assignment, minlength=len(group_keys)).astype(np.int64)
        assert len(cells) == len(selected)
        pseudobulk = np.zeros((len(reference), len(group_keys)), dtype=np.int32)
        library_total = np.zeros(len(group_keys), dtype=np.int64)
        indicators = csc_matrix(
            (np.ones(len(cells), dtype=np.int32), (np.arange(len(cells)), assignment)),
            shape=(len(cells), len(group_keys)),
        )
        for chrom in sorted(set(matrix) - {"Info"}):
            features = np.flatnonzero(reference["seqnames"] == chrom.encode())
            np.testing.assert_array_equal(reference["idx"][features], np.arange(len(features)) + 1)
            block = matrix[chrom]
            shape = tuple(block["shape"][:])
            assert shape == (len(features), len(ids)), (sample, chrom, shape)
            if not len(cells):
                continue
            counts = block["data"].astype(np.int32)[:]
            sparse = csc_matrix((counts, block["indices"][:], block["indptr"][:]), shape=shape)
            summed = (sparse[:, cells] @ indicators).toarray()
            expected_total = np.bincount(assignment, weights=block["colSums"][0, cells],
                                         minlength=len(group_keys)).astype(np.int64)
            np.testing.assert_array_equal(summed.sum(axis=0, dtype=np.int64), expected_total,
                                          err_msg=f"Column sums {sample}/{chrom}")
            pseudobulk[features] = summed
            library_total += expected_total
    np.testing.assert_array_equal(pseudobulk.sum(axis=0, dtype=np.int64), library_total)
    stat = path.stat()
    assert (stat.st_size, stat.st_mtime_ns) == (expected_bytes, expected_mtime), path
    staging = stored.with_suffix(".tmp.npz")
    np.savez_compressed(staging, counts=pseudobulk, profiles=group_keys, cell_counts=group_counts,
                        lib_sizes=library_total)
    staging.replace(stored)
    result = {**identity, "cells": len(cells), "profiles": len(group_keys), "counts": int(library_total.sum())}
    write_json(receipt, result)
    return result


def aggregate(inventory, all_cells, selected, groups, workers):
    nas = Path(inventory["scope"])
    tag = hashlib.sha256(
        (sha256(WORK / "feature_index.npy") + sha256(COUNTS_METADATA)
         + sha256(DATA / "all_pseudobulk_metadata.tsv") + sha256(Path(__file__))).encode()
    ).hexdigest()
    source_files = [entry["file"] for entry in inventory["arrow_files"]]
    source_files.sort(key=lambda src: src["size_bytes"], reverse=True)
    assert set(all_cells.Sample) == {Path(entry["relative_path"]).stem for entry in source_files}
    selected_by_sample = {name: chunk.set_index("GeneScore_cell_id").pseudobulk
                          for name, chunk in selected.groupby("Sample")}
    all_by_sample = {name: pd.Index(chunk.GeneScore_cell_id)
                     for name, chunk in all_cells.groupby("Sample")}
    receipts = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        running = []
        for entry in source_files:
            path = nas / entry["relative_path"]
            source = (path, entry["size_bytes"], entry["mtime_ns"])
            labels = selected_by_sample.get(path.stem, pd.Series(dtype=str))
            running.append(pool.submit(sum_arrow, source, all_by_sample[path.stem], labels, tag))
        for future in as_completed(running):
            result = future.result()
            receipts.append(result)
            print(f"{len(receipts):02d}/{len(running)} {result['sample']}: {result['cells']:,} cells", flush=True)
    pd.DataFrame(receipts).sort_values("sample").to_csv(DATA / "arrow_counts_receipts.tsv", sep="\t", index=False)

    n_features = len(np.load(WORK / "feature_index.npy", mmap_mode="r"))
    # R's readBin reads column-major matrices.
    total = np.zeros((len(groups), n_features), dtype="<i4")
    cell_totals = np.zeros(len(groups), dtype=np.int64)
    lib_sizes = np.zeros(len(groups), dtype=np.int64)
    index = pd.Index(groups.pseudobulk)
    for result in receipts:
        with np.load(WORK / "per_arrow" / f"{result['sample']}.npz") as archive:
            positions = index.get_indexer(archive["profiles"])
            assert (positions >= 0).all()
            total[positions] += archive["counts"].T
            cell_totals[positions] += archive["cell_counts"]
            lib_sizes[positions] += archive["lib_sizes"]
    np.testing.assert_array_equal(cell_totals, groups.n_cells.to_numpy())
    np.testing.assert_array_equal(total.sum(axis=1, dtype=np.int64), lib_sizes)
    assert (lib_sizes > 0).all() and sum(cell_totals) == len(selected)
    staging = WORK / "counts.int32.tmp"
    total.tofile(staging)
    staging.replace(WORK / "counts.int32.bin")
    groups.assign(peak_matrix_library_size=lib_sizes).to_csv(
        DATA / "pseudobulk_metadata.tsv", sep="\t", index=False
    )
    write_json(DATA / "count_matrix.json", {
        "peak_rows": n_features,
        "pseudobulk_columns": len(groups),
        "summed_counts": int(lib_sizes.sum()),
        "summed_cells": int(cell_totals.sum()),
        "counts_sha256": sha256(WORK / "counts.int32.bin"),
        "source": "ArchR PeakMatrix counts; ceiling=4, binarize=FALSE",
        "verification": "All source feature and sample-cell axes matched; per-chromosome sums checked against Arrow colSums.",
        "format": "int32 little-endian, column-major",
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    aggregate(*prepare(), workers=args.workers)
