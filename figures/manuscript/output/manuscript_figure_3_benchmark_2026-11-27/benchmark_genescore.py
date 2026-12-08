"""Measure a shared split-preserving BlockMean workflow through completed PNG export."""

import argparse
import csv
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from time import perf_counter


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from benchmarks.real_split.run import check_png, file_hash, transformed
from benchmarks.real_split.worker import execute
from benchmarks.synthetic.run import environment, supervise
from validation.benchmark_suite.runner import atomic, fingerprint, runner_lease


ARCHIVE = ROOT / "validation/fetal_genescore_split_benchmark_2026-11-25"
SIZES = (2500, 5000, 10000, 100940)
ENGINES = ("tilesig", "pycomplexheatmap", "r_complexheatmap")
SCHEDULE_SEED = 9421
COMMON = {
    "width": 2048, "height": 2048, "dpi": 192, "gap_px": 2, "limits": [-1, 1],
    "threads": 2, "memory_limit_mib": 32768, "timeout_s": 240,
    "sample_interval_s": .02, "mode": "read_to_png",
}


def prepare_and_write_request(directory, source, engine, temp):
    prepared = transformed(source, "block_mean", COMMON, temp)
    request = dict(COMMON, **prepared, engine=engine, output_path=str(directory / "output.png"))
    atomic(directory / "request.json", request)
    return prepared, request


def ready_r_renderer(directory):
    """Load the R libraries before starting the timed input-read interval."""
    env = dict(os.environ, TILESIG_REAL_SPLIT_R_WORKER=str(ROOT / "benchmarks/real_split/worker.R"))
    return subprocess.Popen(
        ["Rscript", "--vanilla", str(HERE / "ready_real_split.R"), str(directory)],
        env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )


def run_child(directory):
    job = json.loads((directory / "job.json").read_text())
    source = job["source"]
    engine = job["engine"]
    (directory / "output.png").unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(dir=directory, prefix="handoff-") as tmp:
        if engine == "r_complexheatmap":
            with ready_r_renderer(directory) as process:
                if process.stdout.readline().strip() != "renderer_ready":
                    raise RuntimeError("R ComplexHeatmap did not initialize")
                start = perf_counter()
                atomic(directory / "phase.json", {"phase": "read"})
                prepared, _ = prepare_and_write_request(directory, source, engine, Path(tmp))
                prepared_at = perf_counter()
                process.stdin.write("render\n")
                process.stdin.flush()
                response = process.stdout.readline()
                finished = perf_counter()
                atomic(directory / "phase.json", {"phase": "validate"})
                if process.wait() != 0:
                    raise RuntimeError("R ComplexHeatmap exited before returning the PNG receipt")
                rendered = json.loads(response)
        else:
            if engine == "tilesig":
                import cv2
                import pandas
                import tilesig
            else:
                import matplotlib
                matplotlib.use("Agg")
                import matplotlib.pyplot
                import PyComplexHeatmap
            start = perf_counter()
            atomic(directory / "phase.json", {"phase": "read"})
            prepared, request = prepare_and_write_request(directory, source, engine, Path(tmp))
            prepared_at = perf_counter()
            rendered = execute(request, directory)
            finished = perf_counter()
            atomic(directory / "phase.json", {"phase": "validate"})
    if prepared["effective_sha256"] != job["expected_block_mean_sha256"]:
        raise ValueError("The calculated overview differs from the frozen split benchmark")
    if not rendered["row_order_ok"] or not rendered["col_order_ok"]:
        raise ValueError("The renderer changed the supplied split order")
    bbox = rendered.get("body_bbox_px", [0, 0, COMMON["width"], COMMON["height"]])
    png = directory / "output.png"
    read_to_png = rendered.pop("read_to_png_s")
    if not 0 < rendered["render_png_s"] <= read_to_png or not 0 < finished - start:
        raise ValueError("Invalid measured durations")
    atomic(directory / "worker.json", dict(
        rendered, rows=source["rows"], columns=source["columns"],
        render_rows=prepared["rows"], render_columns=prepared["columns"],
        prepared_input_to_png_s=read_to_png, source_to_png_s=finished - start,
        common_preparation_s=prepared_at - start, block_mean_s=prepared["shared_block_mean_s"],
        effective_sha256=prepared["effective_sha256"],
        canvas_px=check_png(png, bbox, COMMON, engine),
        output_path=str(png), output_sha256=file_hash(png), png_bytes=png.stat().st_size,
    ))


def load_inputs():
    inputs = {}
    for cells in SIZES:
        manifest_path = ARCHIVE / f"inputs/fetal_{cells}/manifest.json"
        source = json.loads(manifest_path.read_text())
        binary = Path(source["source_path"])
        if binary.stat().st_size != source["rows"] * source["columns"] * 4:
            raise ValueError(f"Invalid source float32 size for {cells} cells")
        reference = json.loads((ARCHIVE / f"shared/{cells}/block_mean/prepared.json").read_text())
        inputs[cells] = (
            source, reference["effective_sha256"], file_hash(binary), file_hash(manifest_path),
        )
    return inputs


def main(output, repeats, dry_run):
    schedule = []
    shuffler = random.Random(SCHEDULE_SEED)
    for cells in SIZES:
        for repeat in range(1, repeats + 1):
            engines = list(ENGINES)
            shuffler.shuffle(engines)
            schedule.extend((cells, repeat, engine) for engine in engines)
    if dry_run:
        print(json.dumps({"count": len(schedule), "schedule": schedule, "common": COMMON}, indent=2))
        return
    with runner_lease(Path("/tmp/tilesig-benchmark-lease")):
        output.mkdir(parents=True, exist_ok=True)
        inputs = load_inputs()
        machine = environment()
        sources = [
            Path(__file__), HERE / "ready_real_split.R",
            *(ROOT / "benchmarks/real_split" / name for name in (
                "run.py", "matrix.py", "worker.py", "worker.R", "pycomplex.py",
            )),
        ]
        config = {
            "schedule_seed": SCHEDULE_SEED, "schedule": schedule, "common": COMMON,
            "source_hashes": {str(path): file_hash(path) for path in sources},
            "input_hashes": {str(n): item[2:] for n, item in inputs.items()},
        }
        state_path = output / "checkpoint.json"
        identity = fingerprint({"config": config, "environment": machine})
        if state_path.exists():
            state = json.loads(state_path.read_text())
            if state["identity"] != identity:
                raise ValueError("A changed benchmark requires a new output directory")
        else:
            state = {"identity": identity, "runs": {}}
            atomic(output / "benchmark_config.json", config)
            atomic(output / "benchmark_environment.json", machine)

        for cells, repeat, engine in schedule:
            label = f"{cells}/{repeat}/{engine}"
            previous = state["runs"].get(label)
            if previous and previous["status"] == "success":
                if file_hash(previous["output_path"]) != previous["output_sha256"]:
                    raise ValueError("A previous PNG has changed")
                continue
            directory = (output / "runs" / label).resolve()
            directory.mkdir(parents=True, exist_ok=True)
            source, expected, _, _ = inputs[cells]
            atomic(directory / "job.json", {
                "source": source, "expected_block_mean_sha256": expected, "engine": engine,
            })
            for name in ("phase.json", "worker.json"):
                (directory / name).unlink(missing_ok=True)
            record = supervise(
                [sys.executable, str(Path(__file__).resolve()), "--child", str(directory)],
                directory / "worker.log", COMMON,
            )
            record.update(engine=engine, repeat_id=repeat, columns=cells, rows=source["rows"])
            if record["status"] == "success":
                record.update(json.loads((directory / "worker.json").read_text()))
            state["runs"][label] = record
            atomic(state_path, state)
            print(f"{label} {record['status']} {record.get('source_to_png_s', record['error'])}", flush=True)
            if record["status"] == "interrupted":
                break
        rows = list(state["runs"].values())
        fields = list(dict.fromkeys(key for row in rows for key in row))
        with (output / "benchmark_runs.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "genescore")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--child", type=Path)
    args = parser.parse_args()
    if args.child:
        run_child(args.child)
    else:
        if args.repeats < 1:
            parser.error("--repeats must be positive")
        main(args.output, args.repeats, args.dry_run)
