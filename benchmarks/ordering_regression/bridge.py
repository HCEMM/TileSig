"""Check whether source changes after the paired snapshot affect benchmarked workflows."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from shutil import copytree, ignore_patterns

from report import CHECK_FIELDS, METRICS, paired_rows, semantic_checks, summarize_pair, write_csv
from run import CANDIDATE, RESULTS, THREADS, digest, launch, load_cases, source_manifest, write_json


BRIDGE_CASES = ("bounds-99x101", "manual-tall", "numeric-wide")
SOURCES = ("candidate_frozen", "current_live")
BRIDGE_VARIANTS = ("default-new", "parity-new")


def order_bridge_runs(cases, reps, variants=BRIDGE_VARIANTS):
    for case in cases:
        for variant in variants:
            for repeat in range(reps + 1):
                sources = SOURCES if repeat % 2 == 0 else reversed(SOURCES)
                for source in sources:
                    yield case, variant, source, repeat


def copy_current_source(source, destination):
    before = source_manifest(source)
    copytree(source / "tilesig", destination / "tilesig", ignore=ignore_patterns("__pycache__", "*.pyc"))
    snapshot = source_manifest(destination)
    if not snapshot or snapshot != source_manifest(source) or snapshot != before:
        raise RuntimeError("Live source changed while creating the bridge snapshot")
    return snapshot


def source_changes(before, after):
    return {
        name: {"candidate_sha256": before.get(name), "current_sha256": after.get(name)}
        for name in sorted(before.keys() | after.keys()) if before.get(name) != after.get(name)
    }


def run_bridge(args):
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Bridge results already exist under {output}; choose a fresh directory")
    output.mkdir(parents=True, exist_ok=True)
    cpu_ids = [int(value) for value in args.cpu_ids.split(",")]
    if len(cpu_ids) != THREADS or len(set(cpu_ids)) != THREADS or not set(cpu_ids) <= os.sched_getaffinity(0):
        raise ValueError(f"Provide {THREADS} distinct available CPU IDs")

    cases = load_cases()
    selected = args.cases.split(",")
    variants = tuple(args.variants.split(","))
    if len(variants) != len(set(variants)) or not set(variants) <= set(BRIDGE_VARIANTS):
        raise ValueError(f"Choose distinct variants from {BRIDGE_VARIANTS}")
    frozen = RESULTS / "candidate_final"
    frozen_manifest = source_manifest(frozen)
    if frozen_manifest != json.loads((RESULTS / "candidate_source_manifest.json").read_text()):
        raise ValueError("Paired candidate does not match its archived source manifest")
    current_source = args.current_source.resolve()
    current_snapshot = output / "live_source"
    current_manifest = copy_current_source(current_source, current_snapshot)
    sources = dict(zip(SOURCES, (frozen, current_snapshot)))
    fixtures_dir = RESULTS / "fixtures"
    fixtures_manifest = json.loads((fixtures_dir / "manifest.json").read_text())
    fixtures = {tuple(entry["shape"]): entry for entry in fixtures_manifest["fixtures"]}
    for name in selected:
        fixture = fixtures[tuple(cases[name]["shape"])]
        if fixture["sha256"] != digest(fixtures_dir / fixture["path"]):
            raise ValueError(f"Frozen fixture hash mismatch for {name}")

    metadata = {
        "started_utc": datetime.now(tz=timezone.utc).isoformat(),
        "runner_sha256": digest(Path(__file__).with_name("run.py")),
        "bridge_runner_sha256": digest(Path(__file__)),
        "cpu_affinity": cpu_ids, "threads": THREADS, "measured_repeats": args.reps,
        "cases": selected, "variants": variants, "sources": {name: str(path) for name, path in sources.items()},
        "candidate_source_manifest": frozen_manifest, "current_source_manifest": current_manifest,
        "live_source_path": str(current_source), "fixtures_manifest_sha256": digest(fixtures_dir / "manifest.json"),
    }
    write_json(output / "manifest.json", metadata)
    write_json(output / "source_changes.json", source_changes(frozen_manifest, current_manifest))
    rows = []
    failures = {version: output / "diagnostics" / version for version in SOURCES}
    for directory in failures.values():
        directory.mkdir(parents=True, exist_ok=True)
    with (output / "runs.jsonl").open("x", encoding="utf-8") as stream:
        for name, variant, version, repeat in order_bridge_runs(selected, args.reps, variants):
            case = cases[name]
            fixture = fixtures[tuple(case["shape"])]
            job = {
                "case": case, "version": version, "variant": variant, "repeat": repeat,
                "source": str(sources[version]), "fixture": str(fixtures_dir / fixture["path"]),
                "fixture_sha256": fixture["sha256"], "cpu_affinity": cpu_ids,
            }
            row = launch(job, failures[version])
            rows.append(row)
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            print(name, variant, version, repeat, row["status"],
                  f'{row.get("total_s", 0):.3f} s', f'{row.get("peak_rss_mib", 0):.1f} MiB', flush=True)

    if source_manifest(frozen) != frozen_manifest or source_manifest(current_snapshot) != current_manifest:
        raise RuntimeError("A measured bridge snapshot changed during the campaign")
    if any(row["status"] != "ok" for row in rows):
        return 1
    write_csv(output / "runs.csv", rows)
    return summarize_bridge(selected, variants, rows, output)


def summarize_bridge(cases, variants, rows, output):
    groups = defaultdict(list)
    for row in rows:
        if not row["warmup"]:
            groups[(row["case"], row["variant"], row["version"])].append(row)
    checks, summaries = [], []
    for case in cases:
        for variant in variants:
            before, after = (groups[(case, variant, source)] for source in SOURCES)
            identity = {"case": case, "variant": variant}
            checks.append({**identity, **semantic_checks(paired_rows(before, after))})
            for metric in METRICS:
                summaries.append({**identity, "metric": metric, **summarize_pair(before, after, metric)})
    write_csv(output / "checks.csv", checks)
    write_csv(output / "summary.csv", summaries)
    bad = [row for row in checks if not all(row[name] for name in (*CHECK_FIELDS, "file_sha256_equal"))]
    flags = [row for row in summaries if row["investigate"]]
    print(f"{len(rows)} workers, {len(bad)} output or layout mismatches, {len(flags)} investigation flags")
    return int(bool(bad))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "bridge")
    parser.add_argument("--current-source", type=Path, default=CANDIDATE)
    parser.add_argument("--cases", default=",".join(BRIDGE_CASES))
    parser.add_argument("--variants", default=",".join(BRIDGE_VARIANTS))
    parser.add_argument("--cpu-ids", default="8,10")
    parser.add_argument("--reps", type=int, default=5)
    args = parser.parse_args()
    if args.reps < 5:
        parser.error("--reps must be at least 5")
    return run_bridge(args)


if __name__ == "__main__":
    raise SystemExit(main())
