"""Prepare promoter-overlapping consensus peaks and extract aligned ATAC tracks."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import h5py
import numpy as np
import pandas as pd


BASE = Path(__file__).resolve().parent
REPO = BASE.parents[1]
DATA = BASE / "data"
REFERENCE = REPO / "validation/fetal_full_population_heatmaps_2026-11-16"
GENE_ORDER = REFERENCE / "gene_order.tsv"
GALLERY_PERMUTATIONS = REPO / "validation/real_data_ordered_2026-11-25/fetal_full_population/auto/orders.npz"
EXISTING_PAIR = REPO / "docs/book_gallery_en/fetal_full_population/block_means_auto.pdf"
INVENTORY = REPO / "validation/single_cell_inventory_2026-11-16/metadata_inspection.json"
CROSSWALK = REPO / "docs/book_gallery_en/fetal_full_population/cell_group_crosswalk.tsv"
HALF_WINDOW = 2500
BIN_WIDTH = 100
TRACK_SUFFIX = "-TileSize-100-normMethod-ReadsInTSS-ArchR.bw"


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path, payload):
    staging = path.with_suffix(".tmp")
    staging.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    staging.replace(path)


def inventory_paths():
    inventory = json.loads(INVENTORY.read_text())
    nas = Path(inventory["scope"])
    project = nas / "scATAC_analysis_with_published_cells/ArchR_analysis"
    return (
        project / "Checkpoints/00_annotated.rds",
        nas / inventory["arrow_files"][0]["file"]["relative_path"],
        project / "PeakCalling/Individual_BED/cell_type",
        nas / "fetal_lung_atac_tracks",
    )


def track_stem(cell_type):
    replacements = cell_type.replace("CD5+", "CD5_plus").replace("CD5-", "CD5_minus")
    return re.sub(r"[^\w.]", ".", replacements)


def gallery_order():
    genes = pd.read_csv(GENE_ORDER, sep="\t")
    cells = pd.read_csv(REFERENCE / "GeneScore_cell_order.tsv.gz", sep="\t", usecols=["cell_type", "display_family"])
    with np.load(GALLERY_PERMUTATIONS, allow_pickle=False) as source:
        rna_rows, atac_rows, atac_columns = source["RNA_row"], source["GeneScore_row"], source["GeneScore_column"]
    np.testing.assert_array_equal(rna_rows, atac_rows)
    np.testing.assert_array_equal(np.sort(rna_rows), np.arange(len(genes)))
    np.testing.assert_array_equal(np.sort(atac_columns), np.arange(len(cells)))
    return genes.iloc[rna_rows].reset_index(drop=True), cells.iloc[atac_columns].reset_index(drop=True)


def track_manifest(bed_files, track_dir, cells):
    crosswalk = pd.read_csv(CROSSWALK, sep="\t")
    tracks = crosswalk.loc[
        crosswalk.modality == "GeneScore",
        ["original_cell_type", "display_family", "group_order", "cells"],
    ].rename(columns={"original_cell_type": "cell_type"})
    assert len(tracks) == len(set(cells.cell_type))
    cell_type_order = pd.unique(cells.cell_type)
    tracks = tracks.set_index("cell_type").loc[cell_type_order].reset_index()
    np.testing.assert_array_equal(tracks.cells, cells.cell_type.value_counts().loc[cell_type_order])
    tracks.insert(0, "track_index", np.arange(len(tracks)))
    tracks["stem"] = tracks.cell_type.map(track_stem)
    files = {p.name.removesuffix(TRACK_SUFFIX): p for p in track_dir.glob(f"*{TRACK_SUFFIX}")}
    assert tracks.stem.is_unique and set(files) == set(tracks.stem)
    tracks["path"] = tracks.stem.map(lambda stem: str(files[stem]))
    tracks["size_bytes"] = tracks.stem.map(lambda stem: files[stem].stat().st_size)
    tracks["mtime_ns"] = tracks.stem.map(lambda stem: files[stem].stat().st_mtime_ns)
    names = {p.stem for p in bed_files}
    tracks["bed_status"] = np.where(tracks.stem.isin(names), "exact_filename", "no_matching_filename")
    for cell in ("CD5+ mature B", "CD5- mature B"):
        if "CD5..mature.B" in names:
            tracks.loc[tracks.cell_type == cell, "bed_status"] = "shared_filename_ambiguous"
    return tracks


def export_promoters(checkpoint, arrow, ordered_genes, scratch):
    with h5py.File(arrow, "r") as handle:
        features = handle["GeneScoreMatrix/Info/FeatureDF"][:]
    feature_table = pd.DataFrame({
        "gene": np.char.decode(features["name"]),
        "chrom": np.char.decode(features["seqnames"]),
        "start": features["start"],
        "end": features["end"],
        "strand_code": features["strand"],
    })
    feature_path = scratch / "arrow_genes.tsv"
    feature_table.to_csv(feature_path, sep="\t", index=False)
    promoter_path = DATA / "promoters.tsv"
    subprocess.run(
        ["Rscript", "--vanilla", str(BASE / "prepare_promoters.R"), str(checkpoint),
         str(ordered_genes), str(feature_path), str(promoter_path)],
        check=True,
    )
    return pd.read_csv(promoter_path, sep="\t")


def filter_and_merge_peaks(bed_files, promoter_bed, scratch):
    # Record file identity while streaming the input once.
    tagged = scratch / "peak_catalogs.bed"
    catalog = []
    with tagged.open("wb") as output:
        for index, path in enumerate(bed_files):
            digest = hashlib.sha256()
            suffix = f"\t{index}\n".encode("ascii")
            records = 0
            with path.open("rb") as source:
                for line in source:
                    digest.update(line)
                    if line.strip():
                        output.write(line.rstrip(b"\r\n") + suffix)
                        records += 1
            catalog.append({
                "source_index": index, "path": str(path), "input_records": records,
                "sha256": digest.hexdigest(),
            })
    selected = scratch / "overlapping_peaks.bed"
    with selected.open("wb") as output:
        subprocess.run(
            ["bedtools", "intersect", "-a", str(tagged), "-b", str(promoter_bed), "-u"],
            stdout=output, check=True,
        )
    selected_counts = np.zeros(len(catalog), dtype=int)
    with selected.open("rb") as records:
        for line in records:
            selected_counts[int(line.rsplit(b"\t", 1)[-1])] += 1
    catalog = pd.DataFrame(catalog).assign(promoter_overlapping_records=selected_counts)
    catalog.to_csv(DATA / "bed_sources.tsv", sep="\t", index=False)

    sorted_bed = scratch / "sorted_peaks.bed"
    with sorted_bed.open("wb") as output:
        subprocess.run(
            ["sort", "-k1,1", "-k2,2n", "-k3,3n", str(selected)], stdout=output,
            env=dict(os.environ, LC_ALL="C"), check=True,
        )
    merged_bed = DATA / "merged_promoter_peaks.bed"
    with merged_bed.open("wb") as output:
        subprocess.run(
            ["bedtools", "merge", "-i", str(sorted_bed), "-d", "-1", "-c", "4,4",
             "-o", "count,count_distinct"],
            stdout=output, check=True,
        )
    return merged_bed, catalog


def prepare():
    DATA.mkdir(exist_ok=True)
    checkpoint, arrow, bed_dir, track_dir = inventory_paths()
    bed_files = sorted(bed_dir.glob("*.bed"))
    genes, cells = gallery_order()
    display_order = DATA / "gallery_gene_order.tsv"
    genes.to_csv(display_order, sep="\t", index=False)
    tracks = track_manifest(bed_files, track_dir, cells)
    tracks.to_csv(DATA / "track_manifest.tsv", sep="\t", index=False)
    with tempfile.TemporaryDirectory(prefix="figure2-bed-", dir=DATA) as tmp:
        scratch = Path(tmp)
        promoters = export_promoters(checkpoint, arrow, display_order, scratch)
        promoter_bed = DATA / "promoters.bed"
        promoters[["chrom", "promoter_start", "promoter_end", "gene"]].to_csv(
            promoter_bed, sep="\t", header=False, index=False,
        )
        merged_bed, catalog = filter_and_merge_peaks(bed_files, promoter_bed, scratch)
        raw_hits = scratch / "hits.tsv"
        with raw_hits.open("wb") as output:
            subprocess.run(
                ["bedtools", "intersect", "-a", str(promoter_bed), "-b", str(merged_bed), "-wo"],
                stdout=output, check=True,
            )
        hits = pd.read_csv(raw_hits, sep="\t", header=None, names=[
            "chrom", "promoter_start", "promoter_end", "gene", "peak_chrom", "peak_start", "peak_end",
            "peak_records", "peak_bed_files", "overlap_bp",
        ])
    hits = hits.merge(promoters[["gene", "row_index", "tss_0based"]], validate="many_to_one")
    assert hits.chrom.eq(hits.peak_chrom).all() and (hits.overlap_bp > 0).all()
    hits["peak_midpoint"] = (hits.peak_start + hits.peak_end) // 2
    hits["distance_to_tss"] = (hits.peak_midpoint - hits.tss_0based).abs()
    hits = hits.sort_values(
        ["row_index", "overlap_bp", "distance_to_tss", "peak_start", "peak_end"],
        ascending=[True, False, True, True, True], kind="stable",
    )
    hits.to_csv(DATA / "promoter_peak_candidates.tsv.gz", sep="\t", index=False)
    chosen = hits.drop_duplicates("gene").drop(
        columns=["chrom", "promoter_start", "promoter_end", "peak_chrom", "row_index", "tss_0based"],
    )
    anchors = promoters.merge(chosen, on="gene", how="left", validate="one_to_one", sort=False)
    anchors["window_start"] = anchors.peak_midpoint - HALF_WINDOW
    anchors["window_end"] = anchors.peak_midpoint + HALF_WINDOW
    anchors["anchor_in_promoter"] = (
        anchors.peak_midpoint.ge(anchors.promoter_start) & anchors.peak_midpoint.lt(anchors.promoter_end)
    )
    anchors["status"] = "selected"
    anchors.loc[anchors.peak_midpoint.isna(), "status"] = "no_promoter_peak"
    outside = anchors.window_start.lt(0) | anchors.window_end.gt(anchors.chromosome_length)
    anchors.loc[outside, "status"] = "window_outside_reference"
    integer_columns = ["peak_start", "peak_end", "peak_records", "peak_bed_files", "overlap_bp",
                       "peak_midpoint", "distance_to_tss", "window_start", "window_end"]
    anchors[integer_columns] = anchors[integer_columns].astype("Int64")
    assert anchors.gene.tolist() == genes.gene.tolist()
    anchors.to_csv(DATA / "gene_anchors.tsv", sep="\t", index=False)
    supported = anchors.loc[anchors.status == "selected"].assign(score=0)
    supported[["chrom", "window_start", "window_end", "gene", "score", "strand"]].to_csv(
        DATA / "signal_windows.bed", sep="\t", header=False, index=False,
    )
    source_receipt = {
        "gene_order_sha256": sha256(GENE_ORDER), "gallery_permutations_sha256": sha256(GALLERY_PERMUTATIONS),
        "display_order_sha256": sha256(display_order), "existing_pair_sha256": sha256(EXISTING_PAIR),
        "archr_annotation": str(checkpoint), "archr_annotation_sha256": sha256(checkpoint),
        "gene_score_feature_source": str(arrow), "reference": "hg38",
        "bedtools": subprocess.check_output(["bedtools", "--version"], text=True).strip(),
        "promoter_upstream_bp": 2000, "promoter_downstream_bp": 200,
        "bed_use": "Full peaks touching one or more promoters; merge actual overlaps across catalogs.",
        "peak_ranking": "Promoter overlap bp descending; distance of midpoint to TSS ascending; start/end ascending.",
        "half_window_bp": HALF_WINDOW, "signal_bin_bp": BIN_WIDTH,
        "genes": len(anchors), "modules": genes.gene_Leiden.drop_duplicates().tolist(),
        "track_files": len(tracks), "bed_files": len(bed_files),
        "bed_records": int(catalog.input_records.sum()),
        "promoter_overlapping_bed_records": int(catalog.promoter_overlapping_records.sum()),
        "merged_peaks": sum(1 for _ in merged_bed.open()),
        "genes_by_status": anchors.status.value_counts().to_dict(),
        "selected_midpoints_outside_promoter": int((~supported.anchor_in_promoter).sum()),
    }
    write_json(DATA / "coordinates_receipt.json", source_receipt)
    print(json.dumps(source_receipt, indent=2, ensure_ascii=False), flush=True)


def query_batches(anchors):
    for chrom, rows in anchors.sort_values(["chrom", "window_start"]).groupby("chrom", sort=False):
        indices = []
        batch_start = batch_end = 0
        for index, row in rows.iterrows():
            left, right = int(row.window_start), int(row.window_end)
            if indices and (left > batch_end + 40000 or right - batch_start > 750000):
                yield chrom, batch_start, batch_end, np.array(indices)
                indices = []
            if not indices:
                batch_start, batch_end = left, right
            indices.append(index)
            batch_end = max(batch_end, right)
        if indices:
            yield chrom, batch_start, batch_end, np.array(indices)


def extract_one(track, anchors, batches, anchor_digest, pybigwig):
    path = Path(track.path)
    stem = f"{track.track_index + 1:02d}_{track.stem}"
    target = DATA / "tracks" / f"{stem}.npz"
    receipt_path = target.with_suffix(".json")
    identity = {"size_bytes": track.size_bytes, "mtime_ns": track.mtime_ns,
                "anchor_sha256": anchor_digest, "bin_width_bp": BIN_WIDTH}
    stat = path.stat()
    assert (stat.st_size, stat.st_mtime_ns) == (track.size_bytes, track.mtime_ns)
    if target.is_file() and receipt_path.is_file():
        saved = json.loads(receipt_path.read_text())
        if all(saved.get(k) == v for k, v in identity.items()):
            return saved

    bases = 2 * HALF_WINDOW
    bins = bases // BIN_WIDTH
    offsets = np.arange(bases)
    starts = anchors.window_start.to_numpy(dtype=np.int64)
    negative = anchors.strand.eq("-").to_numpy()
    values = np.full((len(anchors), bins), np.nan, dtype=np.float32)
    coverage = np.zeros(values.shape, dtype=np.uint16)
    with tempfile.TemporaryDirectory(prefix="figure2-bw-") as tmp:
        local = Path(tmp) / "track.bw"
        digest = hashlib.sha256()
        with path.open("rb") as source, local.open("wb") as dest:
            for block in iter(lambda: source.read(4 * 1024**2), b""):
                dest.write(block)
                digest.update(block)
        assert local.stat().st_size == stat.st_size and path.stat().st_mtime_ns == stat.st_mtime_ns
        with pybigwig.open(str(local)) as bw:
            assert bw.isBigWig()
            for chrom, start, stop, indices in batches:
                assert bw.chroms(chrom) == int(anchors.chromosome_length.iloc[indices[0]])
                window = bw.values(chrom, start, stop, numpy=True)
                assert len(window) == stop - start
                selection = window[starts[indices, None] - start + offsets].reshape(-1, bins, BIN_WIDTH)
                assert not np.isinf(selection).any() and not (selection < 0).any()
                count = np.count_nonzero(~np.isnan(selection), axis=2)
                total = np.nansum(selection, axis=2, dtype=np.float64)
                mean = np.divide(total, count, out=np.full_like(total, np.nan), where=count > 0)
                directions = negative[indices]
                mean[directions] = mean[directions, ::-1]
                count[directions] = count[directions, ::-1]
                values[indices], coverage[indices] = mean, count

            # Re-query complete windows independently of the batched extraction.
            checks = np.unique(np.linspace(0, len(anchors) - 1, 13, dtype=int))
            for index in checks:
                a = anchors.iloc[index]
                signal = bw.values(a.chrom, int(a.window_start), int(a.window_end), numpy=True)
                bins_of_bases = signal.reshape(-1, BIN_WIDTH)
                if a.strand == "-":
                    bins_of_bases = bins_of_bases[::-1, :]
                observed = ~np.isnan(bins_of_bases)
                counts = observed.sum(axis=1)
                expected = [
                    float(np.mean(row[mask], dtype=np.float64)) if mask.any() else np.nan
                    for row, mask in zip(bins_of_bases, observed, strict=True)
                ]
                np.testing.assert_array_equal(coverage[index], counts)
                np.testing.assert_allclose(values[index], expected, rtol=1e-7, atol=1e-12, equal_nan=True)

    staging = target.with_suffix(".tmp.npz")
    np.savez_compressed(staging, values=values, covered_bp=coverage)
    staging.replace(target)
    result = {
        **identity, "cell_type": track.cell_type, "matrix": target.name, "sha256": digest.hexdigest(),
        "queries": len(batches), "checked_windows": len(checks), "partial_bins": int(
            ((coverage > 0) & (coverage < BIN_WIDTH)).sum()),
        "uncovered_bins": int((coverage == 0).sum()),
        "nonzero_bins": int((values > 0).sum()),
        "max_signal": float(np.nanmax(values)), "pyBigWig": pybigwig.__version__,
    }
    write_json(receipt_path, result)
    return result


def extract(workers):
    optional_module = os.environ.get("FIG2_PYBIGWIG_MODULE_DIR")
    if optional_module:
        sys.path.append(optional_module)
    import pyBigWig

    (DATA / "tracks").mkdir(exist_ok=True)
    tracks = pd.read_csv(DATA / "track_manifest.tsv", sep="\t")
    all_genes = pd.read_csv(DATA / "gene_anchors.tsv", sep="\t")
    anchors = all_genes.loc[all_genes.status == "selected"].reset_index(drop=True)
    assert len(anchors) > 0
    anchor_digest = sha256(DATA / "signal_windows.bed")
    batches = list(query_batches(anchors))
    scheduled = tracks.copy()
    scheduled["priority"] = ~scheduled.cell_type.isin(["AT1/AT2", "Alveolar fibro", "SPP1+ Mac", "aDC"])
    scheduled = scheduled.sort_values(["priority", "track_index"])
    results = {}
    failures = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {
            pool.submit(extract_one, row, anchors, batches, anchor_digest, pyBigWig): row.cell_type
            for row in scheduled.itertuples(index=False)
        }
        for job in as_completed(pending):
            label = pending[job]
            try:
                results[label] = job.result()
            except Exception as error:
                failures[label] = f"{type(error).__name__}: {error}"
                print(f"Track failed: {label}: {failures[label]}", flush=True)
            else:
                print(f"{len(results):02d}/{len(pending)} tracks: {label}", flush=True)
    if failures:
        write_json(DATA / "track_failures.json", failures)
        raise RuntimeError(f"{len(failures)} track extractions need review")

    common = np.ones(len(anchors), dtype=bool)
    for row in tracks.itertuples(index=False):
        with np.load(DATA / "tracks" / results[row.cell_type]["matrix"]) as archive:
            common &= np.isfinite(archive["values"]).all(axis=1)
    anchors["in_all_signal_panels"] = common
    anchors.to_csv(DATA / "signal_rows.tsv", sep="\t", index=False)
    table = pd.DataFrame(results[label] for label in tracks.cell_type)
    table.to_csv(DATA / "signal_receipts.tsv", sep="\t", index=False)
    write_json(DATA / "signal_summary.json", {
        "tracks": len(tracks), "genes_with_anchors": len(anchors), "common_genes": int(common.sum()),
        "modules": anchors.loc[common].module.value_counts(sort=False).to_dict(),
        "window_bp": 2 * HALF_WINDOW, "bin_bp": BIN_WIDTH, "coordinate_system": "0-based half-open",
        "negative_strand": "Reversed to upstream-to-downstream order",
        "signal": "Untransformed ArchR ReadsInTSS-normalized bigWig values, averaged across covered bases per bin.",
        "uncovered_bins": int(table.uncovered_bins.sum()), "partial_bins": int(table.partial_bins.sum()),
        "checked_windows": int(table.checked_windows.sum()),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "extract"])
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare()
    else:
        extract(args.workers)
