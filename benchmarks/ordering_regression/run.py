"""Measure TileSig source snapshots in isolated, single-job subprocesses."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import csv
from datetime import datetime, timezone
from hashlib import sha256
from itertools import chain
import json
import os
from pathlib import Path
import platform
import resource
from struct import unpack
import subprocess
import sys
import tempfile
from time import perf_counter


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "within_order_benchmark_2026-11-30"
BASELINE = RESULTS / "baseline"
CANDIDATE = ROOT / "src"
CASE_FILE = Path(__file__).with_name("cases.json")
SEED = 20261130
THREADS = 2
TIMEOUT = 180
DPI = 120
BODY_MM = (100, 85)
THREAD_VARS = (
    "BLIS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
)


def digest(path):
    checksum = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            checksum.update(block)
    return checksum.hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def source_manifest(root):
    return {str(path.relative_to(root)): digest(path)
            for path in sorted((root / "tilesig").rglob("*.py"))}


def verify_baseline():
    expected = json.loads((RESULTS / "source_manifest.json").read_text())
    actual = {name: digest(BASELINE / name) for name in expected}
    if actual != expected:
        raise ValueError("Frozen baseline does not match source_manifest.json")
    unlisted = source_manifest(BASELINE).keys() - expected.keys()
    if unlisted:
        raise ValueError(f"Unlisted Python files in frozen baseline: {sorted(unlisted)}")


def load_cases():
    cases = json.loads(CASE_FILE.read_text())
    names = [case["id"] for case in cases]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate case ID")
    return {case["id"]: case for case in cases}


def select_cases(cases, names, comparisons):
    selected = [cases[name] for name in names.split(",")] if names else list(cases.values())
    if comparisons is None:
        return selected
    filter_by = set(comparisons.split(","))
    result = []
    for case in selected:
        matching = [comparison for comparison in case["comparisons"] if comparison in filter_by]
        if matching:
            result.append({**case, "comparisons": matching})
    if not result:
        raise ValueError("No cases support the requested comparisons")
    return result


def rng_for_shape(rows, columns):
    import numpy as np

    return np.random.default_rng(np.random.SeedSequence([SEED, rows, columns]))


def put_fixture(directory, shape):
    import numpy as np

    rows, columns = shape
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"matrix-{rows}x{columns}.npy"
    if path.exists():
        return str(path)
    rng = rng_for_shape(*shape)
    values = rng.standard_normal(shape, dtype=np.float32)
    row_factors = rng.uniform(-2.0, 2.0, size=rows).astype(np.float32)
    col_factors = rng.uniform(-2.0, 2.0, size=columns).astype(np.float32)
    profile = np.cos(col_factors) * np.float32(0.75)
    for start in range(0, rows, 256):
        stop = start + 256
        values[start:stop] += row_factors[start:stop, None] * col_factors[None, :]
        values[start:stop] += np.sin(row_factors[start:stop, None]) * profile[None, :]
    with path.open("xb") as stream:
        np.save(stream, values, allow_pickle=False)
    return str(path)


def split_labels(size, count, axis):
    import numpy as np

    # Unequal group sizes, fixed for a given axis, count and shape. Shuffle
    # positional membership so a manual split must actually rearrange items.
    weights = np.tile(np.arange(1, 5), (count + 3) // 4)[:count]
    edges = np.cumsum(weights) * (size - count) // weights.sum()
    lengths = 1 + np.diff(edges, prepend=0)
    labels = np.repeat(np.arange(count, dtype=np.int32), lengths)
    rng = np.random.default_rng(np.random.SeedSequence([SEED, size, count, axis]))
    rng.shuffle(labels)
    return labels


def heatmap_options(case, variant):
    rows, columns = case["shape"]
    options = {
        "z_score": False, "use_gpu": False, "use_sparse": False, "render_backend": "cpu",
        "random_state": SEED, "dpi": DPI, "width": BODY_MM[0], "height": BODY_MM[1],
        "vmin": -3, "vmax": 3, "font_family": "DejaVu Sans", "col": "garnet",
        "show_row_names": False, "show_column_names": False,
        "show_heatmap_legend": False, "show_cluster_labels": False,
        "use_raster": case.get("raster", max(rows, columns) >= 1000),
    }
    for axis, size in (("row", rows), ("column", columns)):
        split = case.get(f"{axis}_split")
        if split and split["kind"] == "manual":
            options[f"{axis}_split"] = split_labels(size, split["count"], int(axis == "column"))
        elif split:
            options[f"{axis}_split"] = split["count"]
            options[f"clustering_method_{axis}s"] = split.get("method", "kmeans")
    if variant.startswith("parity-"):
        options.update(show_row_dend=False, show_column_dend=False)
    if variant in {"parity-new", "within-input", "within-svd", "within-hierarchical"}:
        options["within_block_order"] = {
            "parity-new": "input", "within-input": "input", "within-svd": "svd",
            "within-hierarchical": "hierarchical",
        }[variant]
    if variant == "item-preserve":
        options.update(row_dendrogram="items", row_item_dendrogram_order="preserve")
    if variant == "item-tree":
        options.update(row_split=1, clustering_method_rows="complete",
                       row_dendrogram="items", row_item_dendrogram_order="tree")
    return options


def variants_for(case):
    return list(chain.from_iterable({
        "parity": (("old", "parity-old"), ("new", "parity-new")),
        "default": (("old", "default-old"), ("new", "default-new")),
        "within": (("new", "within-input"), ("new", "within-svd"), ("new", "within-hierarchical")),
        "item": (("new", "default-new"), ("new", "item-preserve"), ("new", "item-tree")),
    }[comparison] for comparison in case["comparisons"]))


def peak_mib():
    # ru_maxrss is KiB on this Linux host. It includes imports and loading the
    # input, which are part of both sides' absolute process peak.
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def worker(job, destination):
    if "cpu_affinity" in job:
        os.sched_setaffinity(0, job["cpu_affinity"])
    source = Path(job["source"])
    case = job["case"]
    import cv2
    import numpy as np
    import psutil
    from threadpoolctl import threadpool_info, threadpool_limits

    sys.path.insert(0, str(source))
    import tilesig as ts
    from tilesig import appearance, r_raster

    package = Path(ts.__file__).resolve()
    if package != source / "tilesig" / "__init__.py":
        raise RuntimeError(f"Unexpected TileSig import: {package}")
    for name, module in list(sys.modules.items()):
        if name.startswith("tilesig.") and not Path(module.__file__).resolve().is_relative_to(package.parent):
            raise RuntimeError(f"Unexpected TileSig submodule import: {module.__file__}")

    cv2.setNumThreads(THREADS)
    proc = psutil.Process()
    rss_before_input = proc.memory_info().rss / 1024**2
    values = np.load(job["fixture"], allow_pickle=False)
    if values.shape != tuple(case["shape"]) or values.dtype != np.dtype("float32"):
        raise ValueError("Fixture shape or dtype mismatch")
    options = heatmap_options(case, job["variant"])
    rss_after_input = proc.memory_info().rss / 1024**2

    prepare_time = layout_time = 0.0
    original_prepare = appearance.prepare
    original_layout = appearance.compute_layout

    def timed_prepare(plot):
        nonlocal prepare_time
        start = perf_counter()
        result = original_prepare(plot)
        prepare_time += perf_counter() - start
        return result

    def timed_layout(plot):
        nonlocal layout_time
        preceding_prepare = prepare_time
        start = perf_counter()
        result = original_layout(plot)
        layout_time += perf_counter() - start - (prepare_time - preceding_prepare)
        return result

    appearance.prepare = timed_prepare
    appearance.compute_layout = timed_layout
    path = destination / f"output.{case['format']}"
    with threadpool_limits(limits=THREADS):
        pools = [{key: entry[key] for key in ("internal_api", "num_threads", "version")}
                 for entry in threadpool_info()]
        start = perf_counter()
        if case.get("prepared"):
            prepared = ts.prepare_heatmap(values, **options)
            plot = prepared.heatmap()
        else:
            plot = ts.Heatmap(values, **options)
        constructed = perf_counter()
        plot.save(path)
        end = perf_counter()
        prepare_s = constructed - start + prepare_time
        layout_s = layout_time
        total_s = end - start
        peak_rss_mib = peak_mib()
        size = path.stat().st_size
        layout = plot._last_layout
        validate_header(path, case["format"])
        reuse_start = perf_counter()
        reused = prepared.heatmap() if case.get("prepared") else plot
        reused.save(destination / f"reuse.{case['format']}")
        reuse_s = perf_counter() - reuse_start
        peak_reuse_mib = peak_mib()

    def order_hash(names):
        return sha256("\0".join(map(str, names)).encode()).hexdigest()

    return {
        "status": "ok", "package_file": str(package), "package_version": ts.__version__,
        "shape": case["shape"], "format": case["format"], "fixture_sha256": job["fixture_sha256"],
        "prepare_s": prepare_s, "layout_s": layout_s,
        "export_s": total_s - prepare_s - layout_s, "total_s": total_s, "reuse_s": reuse_s,
        "rss_before_input_mib": rss_before_input, "rss_after_input_mib": rss_after_input,
        "peak_rss_mib": peak_rss_mib, "peak_after_reuse_mib": peak_reuse_mib,
        "output_bytes": size, "output_sha256": digest(path), "row_order_sha256": order_hash(plot.row_names),
        "column_order_sha256": order_hash(plot.col_names),
        "row_blocks": (len(plot.row_breaks) + 1), "column_blocks": (len(plot.col_breaks) + 1),
        "row_breaks": list(map(int, plot.row_breaks)), "column_breaks": list(map(int, plot.col_breaks)),
        "canvas_wh_px": [float(layout["full_w"]), float(layout["full_h"])],
        "body_wh_px": [float(layout["heatmap_w"]), float(layout["heatmap_h"])],
        "dendrogram_strips_px": [float(layout["row_dendro_w"]), float(layout["col_dendro_h"])],
        "rasterized": bool(plot.rasterized), "raster_resize_mat": str(plot._r_raster_reducer),
        "resolved_raster_reducer": str(r_raster.resolved_reducer(plot)),
        "threads_observed": pools, "opencv_threads": cv2.getNumThreads(),
        "cpu_affinity": sorted(os.sched_getaffinity(0)),
    }


def validate_header(path, output_format):
    with path.open("rb") as stream:
        header = stream.read(256)
        if output_format == "pdf":
            stream.seek(-24, os.SEEK_END)
            valid = header.startswith(b"%PDF-") and stream.read().rstrip().endswith(b"%%EOF")
        elif output_format == "png":
            valid = len(header) >= 24 and header.startswith(b"\x89PNG\r\n\x1a\n") and all(unpack(">II", header[16:24]))
        else:
            valid = b"<svg " in header
    if not valid:
        raise ValueError(f"Invalid {output_format.upper()} file signature")


def launch(job, output):
    with tempfile.TemporaryDirectory(prefix="tilesig-order-") as tmp:
        destination = Path(tmp)
        request = destination / "job.json"
        write_json(request, job)
        environment = os.environ.copy()
        environment.update({name: str(THREADS) for name in THREAD_VARS})
        environment["MPLBACKEND"] = "Agg"
        command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "worker", str(request)]
        result = {"status": "failed"}
        try:
            completed = subprocess.run(command, env=environment, cwd=tmp, capture_output=True,
                                       text=True, timeout=TIMEOUT, check=False)
            if completed.returncode == 0:
                result = json.loads(completed.stdout.strip().splitlines()[-1])
            else:
                result.update(returncode=completed.returncode, error=completed.stderr[-6000:])
        except subprocess.TimeoutExpired:
            result.update(status="timeout", error=f"Worker exceeded {TIMEOUT}s")
        if result["status"] != "ok":
            log = output / f'{job["case"]["id"]}-{job["variant"]}-{job["repeat"]}.json'
            write_json(log, result)
        return {"case": job["case"]["id"], "version": job["version"],
                "variant": job["variant"], "repeat": job["repeat"],
                "warmup": job["repeat"] == 0, **result}


def schedule(cases, mode, reps):
    repeat_ids = (0,) if mode in {"preflight", "candidate-preflight"} else range(reps + 1)
    for case in cases:
        variants = list(dict.fromkeys(variants_for(case)))
        if mode in {"baseline", "preflight"}:
            variants = [pair for pair in variants if pair[0] == "old"]
        elif mode == "candidate-preflight":
            variants = [pair for pair in variants if pair[0] == "new"]
        for repeat in repeat_ids:
            order = variants if repeat % 2 == 0 else reversed(variants)
            for version, variant in order:
                yield case, version, variant, repeat


def run_campaign(args):
    verify_baseline()
    cases = load_cases()
    selected = select_cases(cases, args.cases, args.comparisons)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    stem = {"preflight": "preflight", "baseline": "baseline_runs",
            "paired": "runs", "candidate-preflight": "candidate_preflight"}[args.mode]
    raw_path = output / f"{stem}.jsonl"
    csv_path = output / f"{stem}.csv"
    if raw_path.exists() or csv_path.exists():
        raise FileExistsError(f"Run files already exist under {output}; choose a fresh directory")
    fixture_directory = output / "fixtures" if args.fixtures is None else args.fixtures.resolve()
    available_cpus = os.sched_getaffinity(0)
    cpu_ids = [int(value) for value in args.cpu_ids.split(",")] if args.cpu_ids else sorted(available_cpus)[:THREADS]
    if len(cpu_ids) != THREADS or len(set(cpu_ids)) != THREADS or not set(cpu_ids) <= available_cpus:
        raise ValueError(f"Provide {THREADS} distinct available CPU IDs")
    fixtures = {}
    for case in selected:
        shape = tuple(case["shape"])
        if shape not in fixtures:
            path = Path(put_fixture(fixture_directory, shape))
            fixtures[shape] = {"path": str(path), "sha256": digest(path), "shape": list(shape)}
    metadata = {
        "case_file_sha256": digest(CASE_FILE), "runner_sha256": digest(Path(__file__)),
        "baseline_manifest_sha256": digest(RESULTS / "source_manifest.json"), "fixture_seed": SEED,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "threads": THREADS, "worker_timeout_s": TIMEOUT, "requested_dpi": DPI, "body_mm": BODY_MM,
        "python": sys.version, "executable": sys.executable, "platform": platform.platform(),
        "cpu_count": os.cpu_count(), "cpu_affinity": cpu_ids,
        "cpu_model": next((line.split(":", 1)[1].strip()
                           for line in Path("/proc/cpuinfo").read_text().splitlines()
                           if line.startswith("model name")), platform.processor()),
        "fixtures": list(fixtures.values()), "cases": selected,
    }
    candidate_source = args.candidate.resolve()
    if args.mode in {"paired", "candidate-preflight"}:
        metadata["candidate_source_sha256"] = source_manifest(candidate_source)
    write_json(output / f"{stem}_manifest.json", metadata)
    rows = []
    with raw_path.open("x", encoding="utf-8") as stream:
        for case, version, variant, repeat in schedule(selected, args.mode, args.reps):
            fixture = fixtures[tuple(case["shape"])]
            job = {
                "case": case, "version": version, "variant": variant, "repeat": repeat,
                "source": str(BASELINE if version == "old" else candidate_source),
                "fixture": fixture["path"], "fixture_sha256": fixture["sha256"],
                "cpu_affinity": cpu_ids,
            }
            row = launch(job, output)
            rows.append(row)
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            print(case["id"], variant, repeat, row["status"],
                  f'{row.get("total_s", 0):.3f} s', f'{row.get("peak_rss_mib", 0):.1f} MiB', flush=True)
    with csv_path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(chain.from_iterable(rows))))
        writer.writeheader()
        writer.writerows(rows)
    verify_baseline()
    if "candidate_source_sha256" in metadata and source_manifest(candidate_source) != metadata["candidate_source_sha256"]:
        raise RuntimeError("Candidate source changed during the campaign")
    for fixture in fixtures.values():
        if digest(Path(fixture["path"])) != fixture["sha256"]:
            raise RuntimeError("Fixture changed during the campaign")
    return int(not rows or any(row["status"] != "ok" for row in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("worker", "preflight", "baseline", "candidate-preflight", "paired"))
    parser.add_argument("request", nargs="?", type=Path)
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--candidate", type=Path, default=CANDIDATE)
    parser.add_argument("--fixtures", type=Path)
    parser.add_argument("--cases", help="Comma-separated case IDs from cases.json")
    parser.add_argument("--comparisons", help="Restrict case comparisons, e.g. default,within")
    parser.add_argument("--cpu-ids", help="Two comma-separated logical CPU IDs to pin worker threads")
    parser.add_argument("--reps", type=int, default=5)
    args = parser.parse_args()
    if args.mode == "worker":
        with redirect_stdout(sys.stderr):
            row = worker(json.loads(args.request.read_text()), args.request.parent)
        print(json.dumps(row))
        return 0
    if args.reps < 1:
        parser.error("--reps must be positive")
    return run_campaign(args)


if __name__ == "__main__":
    sys.exit(main())
