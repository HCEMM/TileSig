"""Extract the original subtype bigWig signals at a common ranked peak set."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

import numpy as np
import pandas as pd

from peak_data import DATA, COORDS, EARLY, pybigwig_module, sha256, write_json
import profile_data


TOP = 10_000
TOP_TSV = DATA / "top_10000_epithelial_peaks.tsv"
TOP_BED = DATA / "top_10000_epithelial_peaks.hg38.bed"
WINDOWS = DATA / "profile_windows.hg38.bed"
HALF_WINDOW = profile_data.HALF_WINDOW
BIN_WIDTH = profile_data.BIN_WIDTH


def top_for(name):
    tested = pd.read_csv(DATA / f"{name}_ranked_peaks.tsv.gz", sep="\t")
    np.testing.assert_array_equal(tested["rank"], np.arange(1, len(tested) + 1))
    assert tested.feature_id.is_unique and not tested.duplicated(COORDS).any()
    assert tested.p_value.between(0, 1).all() and tested.fdr.between(0, 1).all()
    assert tested.p_value.is_monotonic_increasing and tested.fdr.is_monotonic_increasing
    top = tested.loc[tested.plot_eligible.eq(1)].head(TOP).copy()
    assert len(top) == TOP
    return tested, top


def select():
    tested, top = top_for("all15")
    tracks = pd.read_csv(DATA / "track_manifest.tsv", sep="\t")
    chrom_sizes = json.loads((DATA / "chromosome_lengths.json").read_text())
    top["peak_id"] = [f"{t.chrom}:{t.start}-{t.end}" for t in top.itertuples(index=False)]
    top["chromosome_length"] = top.chrom.map(chrom_sizes)
    top["midpoint"] = (top.start + top.end) // 2
    top["window_start"] = top.midpoint - HALF_WINDOW
    top["window_end"] = top.midpoint + HALF_WINDOW
    top["strand"] = "+"
    assert top.window_start.ge(0).all() and top.window_end.le(top.chromosome_length).all()
    assert (top.window_end - top.window_start).eq(2 * HALF_WINDOW).all()
    type_order = {label: i for i, label in enumerate(tracks.cell_type)}
    top["subtype_order"] = top.strongest_subtype.map(type_order)
    assert not top.subtype_order.isna().any()
    anchors = top.sort_values(["subtype_order", "rank"], ignore_index=True).copy()
    anchors["display_row"] = np.arange(1, TOP + 1)
    anchors.to_csv(DATA / "profile_rows.tsv", sep="\t", index=False)
    ordered = anchors.sort_values("rank")
    ordered.drop(columns="strand").to_csv(TOP_TSV, sep="\t", index=False)
    ordered[COORDS + ["peak_id"]].to_csv(TOP_BED, sep="\t", index=False, header=False)
    anchors[["chrom", "window_start", "window_end", "peak_id"]].to_csv(WINDOWS, sep="\t", index=False, header=False)
    write_json(DATA / "top_peaks_summary.json", {
        "number_selected": TOP, "test": "edgeR QL omnibus F test for 15 subtype levels, donor blocked",
        "tested_peaks": len(tested), "tested_with_incomplete_5_kb_window": int(tested.plot_eligible.eq(0).sum()),
        "boundary_rows_skipped_to_fill_top_list": int(ordered["rank"].iloc[-1] - TOP),
        "number_selected_with_fdr_under_0_05": int(ordered.fdr.lt(.05).sum()),
        "largest_selected_fdr": float(ordered.fdr.max()),
        "smallest_selected_F": float(ordered.F.min()),
        "largest_selected_F": float(ordered.F.max()),
        "median_fitted_within_peak_log2_range": float(ordered.fitted_log2_range.median()),
        "peaks_per_strongest_subtype": anchors.strongest_subtype.value_counts(sort=False).to_dict(),
        "sort": "Rank by ascending p value, descending F, ascending PeakMatrix feature index. Display by peak's highest fitted subtype effect then rank.",
    })
    return tracks, anchors


def extract(workers):
    tracks, anchors = select()
    profile_data.DATA = DATA
    pybigwig = pybigwig_module()
    (DATA / "tracks").mkdir(exist_ok=True)
    batches = list(profile_data.query_batches(anchors))
    digest = sha256(WINDOWS)
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {
            pool.submit(profile_data.extract_one, track, anchors, batches, digest, pybigwig): track.cell_type
            for track in tracks.itertuples(index=False)
        }
        for future in as_completed(pending):
            label = pending[future]
            results[label] = future.result()
            print(f"{len(results):02d}/{len(tracks)} {label}", flush=True)
    receipts = pd.DataFrame(results[label] for label in tracks.cell_type)
    receipts.to_csv(DATA / "signal_receipts.tsv", sep="\t", index=False)
    write_json(DATA / "signal_summary.json", {
        "tracks": len(receipts), "peak_rows": len(anchors), "window_bp": HALF_WINDOW * 2, "bin_bp": BIN_WIDTH,
        "genomic_orientation": "Increasing genomic coordinates in every panel",
        "profile_source": "Individual ArchR ReadsInTSS-normalized bigWig tracks",
        "bins_per_window": 2 * HALF_WINDOW // BIN_WIDTH,
        "partial_bins": int(receipts.partial_bins.sum()), "uncovered_bins": int(receipts.uncovered_bins.sum()),
        "independent_direct_window_checks": int(receipts.checked_windows.sum()),
    })


def compare():
    all_tested, all_top = top_for("all15")
    strict_tested, strict_top = top_for("sensitivity14")
    shared = all_top.feature_id.isin(strict_top.feature_id)
    all_support = pd.read_csv(DATA / "all15_design_samples.tsv", sep="\t")
    early_support = all_support.loc[all_support.cell_type.eq(EARLY), ["donor", "n_cells"]]
    both_tests = all_tested[["feature_id", "rank"]].merge(
        strict_tested[["feature_id", "rank"]], on="feature_id", validate="one_to_one", suffixes=("_15", "_14"),
    )
    write_json(DATA / "rank_sensitivity.json", {
        "top_peaks_each": TOP,
        "top_overlap": int(shared.sum()),
        "top_overlap_fraction": float(shared.mean()),
        "jaccard": float(shared.sum() / (2 * TOP - shared.sum())),
        "common_tested_peaks": len(both_tests),
        "spearman_ranks_common_tested_peaks": float(both_tests[["rank_15", "rank_14"]].corr(method="spearman").iat[0, 1]),
        "full_model_early_type_support": dict(early_support.itertuples(index=False, name=None)),
        "full_model_top_where_early_strongest": int(all_top.strongest_subtype.eq(EARLY).sum()),
    })
    strict_top.to_csv(DATA / "sensitivity14_top_10000.tsv", sep="\t", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["extract", "compare"])
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.stage == "extract":
        extract(args.workers)
    else:
        compare()
