"""Summarize paired TileSig measurements and report semantic checks."""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median, quantiles

from run import RESULTS, load_cases


METRICS = (
    "prepare_s", "layout_s", "export_s", "total_s", "reuse_s", "peak_rss_mib",
    "rss_after_input_mib", "rss_before_input_mib", "peak_after_reuse_mib", "output_bytes",
)
THRESHOLDS = {"total_s": (1.10, 0.050), "peak_rss_mib": (1.15, 32)}
COMPARISONS = {
    "parity": (("parity-old", "parity-new"),),
    "default": (("default-old", "default-new"),),
    "within": (("within-input", "within-svd"), ("within-input", "within-hierarchical")),
    "item": (("default-new", "item-preserve"), ("default-new", "item-tree")),
}
CHECK_FIELDS = (
    "fixture_sha256", "shape", "format", "row_order_sha256", "column_order_sha256",
    "row_breaks", "column_breaks", "body_wh_px", "canvas_wh_px", "dendrogram_strips_px",
    "rasterized", "raster_resize_mat", "resolved_raster_reducer", "cpu_affinity", "opencv_threads",
)


def index_repeats(rows):
    index = {row["repeat"]: row for row in rows}
    if len(index) != len(rows) or any(row["status"] != "ok" for row in rows):
        raise ValueError("Duplicate repeat IDs or unsuccessful workers")
    return index


def paired_rows(baseline, candidate):
    old, new = index_repeats(baseline), index_repeats(candidate)
    if old.keys() != new.keys():
        raise ValueError("Paired variants require the same repeat IDs")
    if len(old) < 5:
        raise ValueError("Paired variants require at least five measured repeats")
    pairs = [(old[key], new[key]) for key in sorted(old)]
    if any(left["fixture_sha256"] != right["fixture_sha256"] for left, right in pairs):
        raise ValueError("Paired variants require identical fixtures")
    return pairs


def summarize_pair(baseline, candidate, metric):
    pairs = paired_rows(baseline, candidate)
    before = [left[metric] for left, _ in pairs]
    after = [right[metric] for _, right in pairs]
    baseline_median, candidate_median = median(before), median(after)
    baseline_q1, _, baseline_q3 = quantiles(before, n=4, method="inclusive")
    candidate_q1, _, candidate_q3 = quantiles(after, n=4, method="inclusive")
    difference = candidate_median - baseline_median
    ratio = candidate_median / baseline_median
    relative_threshold, absolute_threshold = THRESHOLDS.get(metric, (float("inf"), float("inf")))
    return {
        "n_pairs": len(pairs),
        "baseline_median": baseline_median, "baseline_q1": baseline_q1, "baseline_q3": baseline_q3,
        "baseline_iqr": baseline_q3 - baseline_q1,
        "candidate_median": candidate_median, "candidate_q1": candidate_q1, "candidate_q3": candidate_q3,
        "candidate_iqr": candidate_q3 - candidate_q1, "difference": difference, "ratio": ratio,
        "median_paired_difference": median(right - left for left, right in zip(before, after)),
        "median_paired_ratio": median(right / left for left, right in zip(before, after)),
        "investigate": ratio > relative_threshold and difference > absolute_threshold,
    }


def semantic_checks(pairs):
    matches = {name: all(left[name] == right[name] for left, right in pairs)
               for name in CHECK_FIELDS}
    matches["file_sha256_equal"] = all(left["output_sha256"] == right["output_sha256"] for left, right in pairs)
    for prefix, side in (("baseline", 0), ("candidate", 1)):
        for field in ("canvas_wh_px", "body_wh_px", "dendrogram_strips_px"):
            values = [pair[side][field] for pair in pairs]
            if any(value != values[0] for value in values[1:]):
                raise ValueError(f"Inconsistent {prefix} {field} across repeats")
            matches[f"{prefix}_{field}"] = " × ".join(format(value, ".2f") for value in values[0])
    return matches


def collect(rows, cases):
    grouped = defaultdict(list)
    for row in rows:
        if row["status"] != "ok":
            raise ValueError(f"Unsuccessful worker in {row['case']} / {row['variant']}")
        if not row["warmup"]:
            grouped[(row["case"], row["variant"])].append(row)
    summaries, checks = [], []
    for case in cases:
        for comparison in case["comparisons"]:
            for before, after in COMPARISONS[comparison]:
                baseline, candidate = grouped[(case["id"], before)], grouped[(case["id"], after)]
                pairs = paired_rows(baseline, candidate)
                identity = {
                    "case": case["id"], "comparison": comparison, "baseline": before,
                    "candidate": after, "rows": case["shape"][0], "columns": case["shape"][1],
                    "format": case["format"],
                }
                checks.append({**identity, **semantic_checks(pairs)})
                for metric in METRICS:
                    observation = summarize_pair(baseline, candidate, metric)
                    summaries.append({**identity, "metric": metric, **observation})
    return summaries, checks


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=RESULTS / "runs.jsonl")
    parser.add_argument("--output", type=Path, default=RESULTS)
    args = parser.parse_args()
    rows = read_jsonl(args.runs)
    case_names = {row["case"] for row in rows}
    manifest = args.runs.with_name(f"{args.runs.stem}_manifest.json")
    configured = json.loads(manifest.read_text())["cases"] if manifest.exists() else load_cases().values()
    cases = [case for case in configured if case["id"] in case_names]
    summaries, checks = collect(rows, cases)
    write_csv(args.output / "summary.csv", summaries)
    write_csv(args.output / "comparison_checks.csv", checks)
    flagged = [row for row in summaries if row["investigate"]]
    parity_mismatches = [
        (row["case"], [key for key in CHECK_FIELDS if not row[key]])
        for row in checks if row["comparison"] == "parity" and not all(row[key] for key in CHECK_FIELDS)
    ]
    print(f"{len(rows)} workers, {len(checks)} comparisons, {len(flagged)} investigation flags")
    for row in flagged:
        print(f'{row["case"]} {row["candidate"]} {row["metric"]}: '
              f'{row["difference"]:+.3f}, {row["ratio"]:.3f}×')
    for case, fields in parity_mismatches:
        print(f'Parity mismatch in {case}: {", ".join(fields)}')


if __name__ == "__main__":
    main()
