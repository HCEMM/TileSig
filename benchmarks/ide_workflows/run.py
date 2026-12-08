"""Run the three documented clients serially and sample only the render window.

Example: python -m benchmarks.ide_workflows.run --output validation/ide_patterned_example_2026-11-30/measurements
Requires the notebook execution dependencies in the invoking environment.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.metadata
import itertools
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[2]
CLIENTS = ROOT / "examples/book_gallery/ide_workflows"
ROUTES = ("python", "rstudio", "jupyter")
EXPECTED_INPUT = "2d9916708fb8c6e59f3d2b12324e45705a593de0e8e4155e9d3ae2f126079bc0"


def atomic_json(path: Path, value: dict) -> None:
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    pending.replace(path)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def file_digest(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def runtime_manifest() -> dict:
    import tilesig
    source = Path(tilesig.__file__).resolve().parent
    return {p.relative_to(source).as_posix(): file_digest(p) for p in source.rglob("*.py")}


def sample_tree(pid: int) -> int:
    """Sum worker and descendant RSS; shared pages can be counted repeatedly."""
    process = psutil.Process(pid)
    processes = [process, *process.children(recursive=True)]
    rss = 0
    for child in processes:
        try:
            rss += child.memory_info().rss
        except psutil.NoSuchProcess:
            pass
    return rss


def summarize_memory(baseline_samples: list[int], render_samples: list[int]) -> dict:
    if not baseline_samples or not render_samples:
        raise ValueError("both baseline and render RSS samples are required")
    baseline = int(statistics.median(baseline_samples))
    peak = max([baseline, *render_samples])
    return dict(baseline_rss_bytes=baseline, peak_rss_bytes=peak,
                incremental_peak_rss_bytes=peak - baseline,
                baseline_sample_count=len(baseline_samples), render_sample_count=len(render_samples))


def write_kernelspec(directory: Path, python: str) -> None:
    target = directory / "kernels/tilesig-ide"
    target.mkdir(parents=True, exist_ok=True)
    atomic_json(target / "kernel.json", {
        "argv": [python, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "TileSig benchmark", "language": "python",
    })


def execute_notebook(source: Path, output: Path) -> None:
    import nbformat
    from nbclient import NotebookClient
    notebook = nbformat.read(source, as_version=4)
    client = NotebookClient(notebook, timeout=300, kernel_name="tilesig-ide",
                            resources={"metadata": {"path": str(source.parent)}})
    client.execute()
    nbformat.write(notebook, output)


def command_for(route: str, data: Path, output: Path, size: int, run_dir: Path) -> list[str]:
    options = ["--data", str(data), "--output", str(output), "--size", str(size)]
    if route == "python":
        return [sys.executable, str(CLIENTS / "ide_pycharm.py"), *options]
    if route == "rstudio":
        return ["Rscript", "--vanilla", str(CLIENTS / "ide_rstudio.R"), *options]
    if route == "jupyter":
        return [sys.executable, str(Path(__file__).resolve()), "--notebook-worker",
                str(CLIENTS / "ide_notebook.ipynb"), str(run_dir / "executed.ipynb")]
    raise ValueError(f"unknown route: {route}")


def run_one(route: str, repeat: int, warmup: bool, data: Path, size: int,
            output: Path, kernel_root: Path, interval: float, timeout: float) -> dict:
    run_dir = output / "runs" / f"{repeat:02d}-{route}"
    run_dir.mkdir(parents=True, exist_ok=False)
    png = run_dir / "output.png"
    env = dict(os.environ)
    if env.get("PYTHONPATH"):
        env["PYTHONPATH"] = os.pathsep.join(str(Path(part).resolve()) for part in env["PYTHONPATH"].split(os.pathsep) if part)
    env.update({"MPLBACKEND": "Agg", "MPLCONFIGDIR": str(output / "matplotlib"),
                "RETICULATE_PYTHON": sys.executable, "RETICULATE_USE_MANAGED_VENV": "no",
                "TILESIG_MEASURE_DIR": str(run_dir), "TILESIG_DATA_PATH": str(data),
                "TILESIG_OUTPUT_PNG": str(png), "TILESIG_MATRIX_SIZE": str(size),
                "TILESIG_RESULT_PATH": str(run_dir / "result.json"),
                "JUPYTER_PATH": str(kernel_root), "JUPYTER_RUNTIME_DIR": str(run_dir / "jupyter-runtime"),
                "IPYTHONDIR": str(run_dir / "ipython")})
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENCV_FOR_THREADS_NUM"):
        env[name] = "2"
    command = command_for(route, data, png, size, run_dir)
    baseline_samples = []
    render_samples = []
    pid = None
    started = time.monotonic()
    phase = "initializing"
    result = {"route": route, "repeat": repeat, "warmup": warmup, "status": "error"}
    process = None
    with (run_dir / "stdout.log").open("w") as log:
        try:
            process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            while not (run_dir / "ready.json").exists():
                if process.poll() is not None:
                    raise RuntimeError(f"client exited {process.returncode} before loaded-DataFrame fence")
                if time.monotonic() - started > timeout:
                    raise TimeoutError("client initialization timed out")
                time.sleep(interval)
            ready = read_json(run_dir / "ready.json")
            pid = int(ready["pid"])
            # The client owns its DataFrame; the notebook controller is excluded.
            allowed = {process.pid, *(p.pid for p in psutil.Process(process.pid).children(recursive=True))}
            if pid not in allowed:
                raise RuntimeError("the ready PID is outside the fresh client process tree")
            phase = "baseline"
            for _ in range(20):
                baseline_samples.append(sample_tree(pid))
                time.sleep(interval)
            atomic_json(run_dir / "go.json", {"render": True})
            phase = "render"
            while True:
                # End fence is checked before each sample. The worker remains
                # blocked until release, so validation cannot pollute this peak.
                if (run_dir / "render_done.json").exists():
                    render_samples.append(sample_tree(pid))
                    break
                render_samples.append(sample_tree(pid))
                if process.poll() is not None:
                    raise RuntimeError(f"client exited {process.returncode} in render phase")
                if time.monotonic() - started > timeout:
                    raise TimeoutError("render timed out")
                time.sleep(interval)
            measured = read_json(run_dir / "render_done.json")
            phase = "validate"
            atomic_json(run_dir / "release.json", {"validate": True})
            process.wait(timeout=max(1, timeout - (time.monotonic() - started)))
            if process.returncode:
                raise RuntimeError(f"client validation exited {process.returncode}")
            actual = read_json(run_dir / "result.json")
            if int(actual["pid"]) != pid:
                raise RuntimeError("result PID differs from timed worker")
            if abs(float(actual["elapsed_s"]) - float(measured["elapsed_s"])) > 1e-9:
                raise RuntimeError("result and end fence disagree on elapsed time")
            result.update(actual)
            result.update(summarize_memory(baseline_samples, render_samples))
            result.update(status="success", worker_pid=pid, sample_interval_s=interval,
                          run_directory=str(run_dir.relative_to(output)),
                          hwm_reset=measured.get("hwm_reset", False),
                          worker_high_water_bytes=measured.get("vmhwm_bytes"))
        except Exception as exc:
            result.update(status="error", error=f"{type(exc).__name__}: {exc}", failed_phase=phase)
        finally:
            if process is not None and process.poll() is None:
                # Only this newly created client session is eligible for cleanup.
                import signal
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
    atomic_json(run_dir / "measurement.json", result)
    return result


def environment() -> dict:
    versions = {}
    for package in ("tilesig", "numpy", "pandas", "matplotlib", "opencv-python", "psutil", "ipykernel", "jupyter-client", "nbclient", "nbformat"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    manifests = runtime_manifest()
    source_sha = sha256(json.dumps(manifests, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.processor())
    r = subprocess.run(["Rscript", "--vanilla", "-e",
        '.libPaths(c(".r-library",.libPaths()));cat(R.version.string,"\\n");cat("reticulate ",as.character(packageVersion("reticulate")),"\\n")'],
        cwd=ROOT, capture_output=True, text=True, timeout=30)
    if r.returncode:
        raise RuntimeError("R + reticulate version preflight failed")
    return {"python": sys.version, "python_executable": sys.executable,
            "versions": versions, "platform": platform.platform(), "cpu": cpu,
            "cpu_affinity": sorted(os.sched_getaffinity(0)), "runtime_modules": manifests,
            "runtime_source_sha256": source_sha,
            "client_sources": {p.name: file_digest(p) for p in CLIENTS.iterdir()
                               if p.suffix in {".py", ".R", ".ipynb"}},
            "controller_sha256": file_digest(Path(__file__)),
            "r_versions": r.stdout.strip(),
            "execution_note": "Python script, Rscript+reticulate and headless Jupyter kernel; no IDE frontend measured"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--size", type=int, default=10000)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--interval", type=float, default=.01)
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--notebook-worker", nargs=2, type=Path)
    args = parser.parse_args(argv)
    if args.notebook_worker:
        execute_notebook(*args.notebook_worker)
        return 0
    if args.output is None or args.size < 2 or not 0 < args.interval <= .1:
        parser.error("--output, size >=2 and 0 < interval <=0.1 are required")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output / "results.json").exists() or (output / "runs").exists():
        parser.error("select a fresh output directory; existing measurements are preserved")
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:2])
    sys.path.insert(0, str(CLIENTS))
    from ide_common import generate_input
    data_path = output / "input.bin"
    data = generate_input(data_path, size=args.size, seed=1001)
    sha = file_digest(data_path)
    if args.size == 10000 and sha != EXPECTED_INPUT:
        raise ValueError("10k fixture differs from the frozen structured input")
    data.update(input_sha256=sha, bytes=data_path.stat().st_size, shape=[args.size, args.size])
    kernel_root = output / "jupyter"
    write_kernelspec(kernel_root, sys.executable)
    results = {"schema_version": 1, "data": data, "environment": environment(), "runs": [],
               "protocol": {"interval": "loaded DataFrame to completed native PNG",
                            "load_and_startup_excluded": True, "sample_interval_s": args.interval,
                            "baseline_samples": 20, "threads": 2, "repeats_per_route": 1 if args.smoke else 6,
                            "warmups_per_route": 1, "data_cache": "warm OS cache; no cache flush",
                            "memory": "sum of worker and descendant RSS; incremental peak = peak minus post-load baseline median; 10 ms samples may miss brief peaks; shared pages may be counted more than once",
                            "gui_overhead_included": False, "serial_execution": True}}
    schedules = [ROUTES] if args.smoke else list(itertools.permutations(ROUTES))
    for repeat, order in [(0, ROUTES), *enumerate(schedules, 1)]:
        for route in order:
            row = run_one(route, repeat, repeat == 0, data_path, args.size, output,
                          kernel_root, args.interval, args.timeout)
            row.update(input_sha256=sha, runtime_source_sha256=results["environment"]["runtime_source_sha256"])
            results["runs"].append(row)
            atomic_json(output / "results.json", results)
            print(json.dumps({key: row.get(key) for key in ("route", "repeat", "warmup", "status", "elapsed_s", "incremental_peak_rss_bytes", "error")}), flush=True)
            if row["status"] != "success":
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
