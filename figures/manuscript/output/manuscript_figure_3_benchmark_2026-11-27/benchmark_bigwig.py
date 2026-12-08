"""Time the frozen Figure 2C bigWig extraction and its PDF/PNG plotting workflow."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIGURE2 = HERE.parent / "manuscript_figure_2_epithelial_da_2026-11-26"
DATA = FIGURE2 / "data"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(FIGURE2))

from peak_data import pybigwig_module, sha256
import profile_data
import render_panel_c
from validation.benchmark_suite.runner import atomic, fingerprint, runner_lease


def main(output, repeats, workers):
    pybigwig = pybigwig_module()
    tracks = pd.read_table(DATA / "track_manifest.tsv")
    anchors = pd.read_table(DATA / "profile_rows.tsv")
    archived = pd.read_table(DATA / "signal_receipts.tsv").set_index("cell_type")
    window_hash = sha256(DATA / "profile_windows.hg38.bed")
    profile_hash = sha256(DATA / "profile_rows.tsv")
    if len(tracks) != 15 or len(anchors) != 10000 or not archived["anchor_sha256"].eq(window_hash).all():
        raise ValueError("The Figure 2C inputs changed")
    batches = list(profile_data.query_batches(anchors))
    records_to_extract = list(tracks.itertuples(index=False))
    for track in records_to_extract:
        stat = Path(track.path).stat()
        if (stat.st_size, stat.st_mtime_ns) != (track.size_bytes, track.mtime_ns):
            raise ValueError(f"Archived bigWig identity changed for {track.cell_type}")

    with runner_lease(Path("/tmp/tilesig-benchmark-lease")):
        output.mkdir(parents=True, exist_ok=True)
        config = {
            "tracks": len(tracks), "peaks": len(anchors), "bins_per_window": 50,
            "repeats": repeats, "workers": workers, "size_bytes": int(tracks["size_bytes"].sum()),
            "window_sha256": window_hash, "profile_rows_sha256": profile_hash,
            "pyBigWig": pybigwig.__version__,
            "source_sha256": archived["sha256"].to_dict(),
            "render_script_sha256": sha256(FIGURE2 / "render_panel_c.py"),
            "storage": "PongorNAS WebDAV to local scratch; automatic caching left in place",
            "target": "The published, absolute Figure 2C signal-grid style and 300 dpi PNG",
        }
        out = output / "runs.json"
        identity = fingerprint(config)
        if out.exists():
            state = json.loads(out.read_text())
            if state["identity"] != identity:
                raise ValueError("The bigWig experiment changed")
        else:
            state = {"identity": identity, "config": config, "runs": []}
        for repeat in range(len(state["runs"]) + 1, repeats + 1):
            with TemporaryDirectory(dir=output, prefix=f"repeat-{repeat}-") as scratch:
                temp = Path(scratch)
                (temp / "tracks").mkdir()
                (temp / "profile_rows.tsv").symlink_to(DATA / "profile_rows.tsv")
                profile_data.DATA = temp
                render_panel_c.DATA = temp
                render_panel_c.ABSOLUTE_PDF = temp / "same_figure_2c.pdf"
                start = perf_counter()
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = [
                        pool.submit(profile_data.extract_one, track, anchors, batches, window_hash, pybigwig)
                        for track in records_to_extract
                    ]
                    receipts = pd.DataFrame([future.result() for future in futures])
                receipts.to_csv(temp / "signal_receipts.tsv", sep="\t", index=False)
                extracted = perf_counter()
                render_panel_c.main(absolute=True)
                finished = perf_counter()
                timing = json.loads((temp / "panel_c_absolute_render.json").read_text())
                for row in receipts.itertuples(index=False):
                    assert row.sha256 == archived.loc[row.cell_type, "sha256"]
                    with np.load(temp / "tracks" / row.matrix) as actual, np.load(DATA / "tracks" / row.matrix) as reference:
                        for key in ("values", "covered_bp"):
                            np.testing.assert_array_equal(actual[key], reference[key])
                assert (temp / "same_figure_2c.pdf").is_file() and (temp / "same_figure_2c.png").is_file()
                state["runs"].append({
                    "repeat_id": repeat, "extract_stage_s": extracted - start,
                    "workflow_to_png_s": finished - start, **timing["timing_seconds"],
                    "input_and_signal_values_match": True,
                })
                atomic(out, state)
                print(f"bigWig repeat {repeat}/{repeats}: {finished - start:.2f} s", flush=True)
        pd.DataFrame(state["runs"]).to_csv(output / "benchmark_runs.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "bigwig")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.repeats < 1 or args.workers < 1:
        parser.error("--repeats and --workers must be positive")
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(name, "2")
    main(args.output, args.repeats, args.workers)
