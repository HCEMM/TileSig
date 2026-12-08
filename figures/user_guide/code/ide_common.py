"""Shared TileSig fixture, native PNG workflow and optional measurement fences."""

from __future__ import annotations

import gc
import hashlib
import json
import mmap
import os
from pathlib import Path
import sys
import tempfile
import time

import cv2
import numexpr
import numpy as np
import pandas as pd
from PIL import Image
from threadpoolctl import threadpool_limits
import tilesig as ts


DEFAULT_SIZE = 10000
DEFAULT_SEED = 1001
FIXTURE_ID = "ide-structured-v1"
DEFAULT_DATA = f"{FIXTURE_ID}.bin"
DEFAULT_OUTPUT = "output/example.png"
BLOCK_EFFECTS = (
    (2, -1.7, 0.8, -2),
    (-1.4, 2.2, -2.1, 0.6),
    (0.5, -2, 2, -1.2),
    (-2, 0.7, -1.3, 2.1),
)
NOISE_SD = 0.35
GRADIENT_SPAN = 0.3
BODY_PX = 2048
DPI = 160
THREADS = 2


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.name}.", delete=False)
    try:
        temporary = Path(stream.name)
        with stream:
            json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        Path(stream.name).unlink(missing_ok=True)


def _check_size(size: int) -> None:
    if not isinstance(size, (int, np.integer)) or isinstance(size, (bool, np.bool_)) or size < 1:
        raise ValueError("size must be a positive integer")


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fixture_identity(size: int, seed: int) -> dict:
    return {"fixture_id": FIXTURE_ID, "shape": [int(size), int(size)],
            "dtype": "<f4", "order": "F", "seed": int(seed)}


def generate_input(path, size=DEFAULT_SIZE, seed=DEFAULT_SEED) -> dict:
    """Write seeded noise plus a 4 × 4 block pattern and within-block gradients."""
    _check_size(size)
    path = Path(path).resolve()
    sidecar = path.with_suffix(".json")
    if sidecar == path:
        raise ValueError("use a raw input filename distinct from its .json sidecar")
    path.parent.mkdir(parents=True, exist_ok=True)

    effects = np.asarray(BLOCK_EFFECTS, dtype="<f4")
    position = np.arange(size, dtype=np.float64) * len(effects) / size
    block_ids = position.astype(np.intp)
    gradient = (GRADIENT_SPAN * (position - block_ids - 0.5)).astype("<f4")
    rng = np.random.default_rng(seed)
    rows_per_chunk = max(1, (1024 * 1024) // size)
    stream = tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False)
    pending = Path(stream.name)
    try:
        with stream:
            stream.truncate(4 * size * size)
            with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_WRITE) as source:
                target = np.ndarray((size, size), dtype="<f4", buffer=source, order="F")
                for start in range(0, size, rows_per_chunk):
                    stop = min(size, start + rows_per_chunk)
                    values = rng.normal(0, NOISE_SD, size=(stop - start, size)).astype("<f4")
                    values += effects[block_ids[start:stop, None], block_ids[None, :]]
                    values += gradient[start:stop, None]
                    values += gradient[None, :]
                    target[start:stop] = values
                del target
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)

    metadata = {
        **_fixture_identity(size, seed), "family": "block-patterned-normal",
        "blocks": [list(row) for row in BLOCK_EFFECTS], "noise_sd": NOISE_SD,
        "within_block_gradient_span": GRADIENT_SPAN, "path": str(path), "size": int(size),
        "bytes": path.stat().st_size, "sha256": _file_sha256(path),
    }
    _write_json(sidecar, metadata)
    return metadata


def ensure_fixture(path, size=DEFAULT_SIZE, seed=DEFAULT_SEED) -> dict:
    """Create a missing fixture or verify its sidecar and raw SHA256 before reuse."""
    _check_size(size)
    path = Path(path).resolve()
    if not path.exists():
        return generate_input(path, size=size, seed=seed)

    sidecar = path.with_suffix(".json")
    remedy = (f"Use a new input path such as {DEFAULT_DATA}, or move the existing data and its "
              ".json sidecar aside and rerun to regenerate the fixture.")
    try:
        metadata = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot verify existing input {path}: missing, unreadable or invalid sidecar. {remedy}") from exc
    identity = _fixture_identity(size, seed)
    if not isinstance(metadata, dict) or any(metadata.get(key) != value for key, value in identity.items()):
        raise ValueError(f"Cannot verify existing input {path}: its fixture identity does not match. {remedy}")
    if path.stat().st_size != 4 * size * size or _file_sha256(path) != metadata.get("sha256"):
        raise ValueError(f"Cannot verify existing input {path}: size or SHA256 mismatch. {remedy}")
    return metadata


def load_dataframe(path, size=DEFAULT_SIZE) -> pd.DataFrame:
    """Load the raw matrix into one C-contiguous, native float32 DataFrame."""
    _check_size(size)
    path = Path(path)
    expected = 4 * size * size
    with path.open("rb") as stream:
        actual = os.fstat(stream.fileno()).st_size
        if actual != expected:
            raise ValueError(f"{path} has {actual} bytes, expected {expected} bytes for {size} × {size} float32")
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as source:
            values = np.array(np.ndarray((size, size), dtype="<f4", buffer=source, order="F"),
                              dtype=np.float32, order="C", copy=True)
    frame = pd.DataFrame(values, copy=False)
    del values
    gc.collect()
    return frame


def _wait_for_marker(path: Path) -> None:
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            path.read_bytes()
            return
        except FileNotFoundError:
            time.sleep(0.01)
    raise TimeoutError(f"No controller signal received at {path} within 120 seconds")


def _reset_linux_peak() -> bool:
    if not sys.platform.startswith("linux"):
        return False
    try:
        Path("/proc/self/clear_refs").write_text("5", encoding="ascii")
    except OSError:
        return False
    return True


def _linux_peak_rss() -> int | None:
    if not sys.platform.startswith("linux"):
        return None
    try:
        with Path("/proc/self/status").open(encoding="utf-8") as status:
            for line in status:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def _axis_digest(order, length) -> str:
    positions = np.asarray(order, dtype="<i8")
    if not np.array_equal(positions, np.arange(length, dtype="<i8")):
        raise ValueError("TileSig did not preserve the complete source axis order")
    return hashlib.sha256(positions.tobytes()).hexdigest()


def render_loaded_dataframe(frame: pd.DataFrame, output_png) -> dict:
    """Time palette/Heatmap construction through native PNG save; validate afterwards."""
    output_png = Path(output_png).resolve()
    if output_png.suffix.lower() != ".png":
        raise ValueError("output filename must end in .png")
    output_png.parent.mkdir(parents=True, exist_ok=True)
    measure_dir = os.environ.get("TILESIG_MEASURE_DIR")
    control = Path(measure_dir).resolve() if measure_dir else None
    pid = os.getpid()

    # Set native computation limits before the loaded-DataFrame benchmark baseline.
    previous_cv = cv2.getNumThreads()
    previous_expr = numexpr.get_num_threads()
    with threadpool_limits(limits=THREADS):
        cv2.setNumThreads(THREADS)
        numexpr.set_num_threads(THREADS)
        try:
            gc.collect()
            if control is not None:
                hwm_reset = _reset_linux_peak()
                _write_json(control / "ready.json", {"pid": pid, "stage": "loaded_dataframe"})
                _wait_for_marker(control / "go.json")

            start = time.perf_counter_ns()
            palette = ts.colorRamp2([-3, 0, 3], ["#0000FF", "#FFFFFF", "#FF0000"], space="RGB")
            heatmap = ts.Heatmap(
                frame, col=palette, name="Value", z_score=False, ordering=None,
                vmin=-3, vmax=3, symmetric=False,
                cluster_rows=False, cluster_columns=False, cluster_dendrogram=False,
                row_dendrogram="none", column_dendrogram="none", show_row_names=False, show_column_names=False,
                rasterized=True, raster_resize_mat=True, render_backend="cpu_tiled",
                output_width=BODY_PX, aspect_ratio=1, dpi=DPI, png_compression=6,
            )
            heatmap.save(output_png, fmt="png")
            end = time.perf_counter_ns()
            elapsed = (end - start) / 1_000_000_000

            if control is not None:
                _write_json(control / "render_done.json", {
                    "pid": pid, "elapsed_s": elapsed, "ended_perf_counter_ns": end,
                    "vmhwm_bytes": _linux_peak_rss(), "hwm_reset": hwm_reset,
                })
                _wait_for_marker(control / "release.json")
        finally:
            cv2.setNumThreads(previous_cv)
            numexpr.set_num_threads(previous_expr)

    row_digest = _axis_digest(ts.row_order(heatmap), len(frame.index))
    column_digest = _axis_digest(ts.column_order(heatmap), len(frame.columns))
    with Image.open(output_png) as image:
        if image.format != "PNG":
            raise ValueError(f"TileSig did not produce a native PNG at {output_png}")
        canvas = list(image.size)
        pixel_digest = hashlib.sha256(image.tobytes()).hexdigest()
    return {
        "elapsed_s": elapsed, "pid": pid, "python_executable": sys.executable,
        "tilesig_version": ts.__version__, "output_png": str(output_png),
        "row_order_sha256": row_digest, "column_order_sha256": column_digest,
        "png_pixel_sha256": pixel_digest, "canvas_px": canvas, "render_report": dict(heatmap.render_report),
    }


def write_result(result: dict) -> Path:
    result_override = os.environ.get("TILESIG_RESULT_PATH")
    path = Path(result_override) if result_override else Path(result["output_png"]).with_name("result.json")
    _write_json(path, result)
    return path


def run_example(data, output_png, size=DEFAULT_SIZE) -> dict:
    """Run the same standalone workflow for the Python and R entry points."""
    data = Path(data)
    ensure_fixture(data, size=size)
    result = render_loaded_dataframe(load_dataframe(data, size=size), output_png)
    write_result(result)
    return result


def preview_rgb(output_png) -> np.ndarray:
    """Read the completed PNG as display-ready RGB in the range 0 to 1."""
    with Image.open(output_png) as image:
        return np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
