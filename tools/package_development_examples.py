"""Bundle the measured development-environment examples without large input files."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.ide_workflows.report import summarize


README = """# TileSig development-environment examples

All three clients use the same visible synthetic matrix: sixteen signed blocks,
within-block linear gradients and reproducible Gaussian noise. The fixture ID
is ide-structured-v1, seed 1001. The default input is ide-structured-v1.bin.
The 400 MB input is generated locally and is not included in this small ZIP.
Existing data must match the sidecar metadata and content hash; older normal
noise inputs are rejected without being overwritten.

Keep each client next to ide_common.py. Use a Python 3.10+ environment with
TileSig installed. The recorded benchmark uses Python 3.12.3 and the exact
versions in evidence/environment.json. Install requirements-benchmark.txt in
that same environment for notebook execution and the comparison. R needs
reticulate and RETICULATE_PYTHON pointing to the same Python interpreter.

From examples/book_gallery/ide_workflows/:

    python ide_pycharm.py --data ide-structured-v1.bin --output output/python.png --size 10000

In PyCharm's Script parameters field enter only the --data ... arguments,
without the Python executable or script name. Add --show for the completed
PNG preview. In RStudio, set RETICULATE_PYTHON before Python initialization
and source ide_rstudio.R. For a notebook, select the same Python environment
and run ide_notebook.ipynb's cells in order. A small check can use --size 32
with a separate input file, ide-structured-v1-smoke.bin.

## Reproduce the comparison

From this extracted directory:

    python -m benchmarks.ide_workflows.run --output my-results
    python -m benchmarks.ide_workflows.report --input my-results/results.json --output my-report

The benchmark controller targets Linux and creates a directory-local kernel
specification; no global kernel registration is needed. It uses local kernel
sockets, two requested computation threads and serial execution.

The measured interval starts with the DataFrame already loaded, includes
colour mapping and Heatmap construction, and ends at completed native PNG
save. The additional RSS peak is measured above the post-load baseline.
Input loading, imports, startup, image validation and display are outside.
PyCharm/RStudio plot-pane and notebook inline display are NOT timed. The
automated routes are Python script, Rscript + reticulate and a real headless
Jupyter kernel; no total IDE/browser frontend resources are reported.

One warm-up plus six fresh runs per path covers the six route orders. All
raw rows, including warm-ups excluded from the summary, are in evidence/.
The shared input, decoded PNG, source order and measured code identities
are recorded. This is a single dataset with technical repeats.
"""


def build(measurements: Path, report_dir: Path) -> dict:
    results = json.loads((measurements / "results.json").read_text())
    summary = summarize(results)
    if summary != json.loads((report_dir / "summary.json").read_text()):
        raise ValueError("The public summary differs from the measured campaign")
    if results["data"].get("fixture_id") != "ide-structured-v1":
        raise ValueError("The visible example pack requires the structured fixture")
    clients = ROOT / "examples/book_gallery/ide_workflows"
    for name, expected in results["environment"]["client_sources"].items():
        if sha256((clients / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Measured client source changed: {name}")
    if sha256((ROOT / "benchmarks/ide_workflows/run.py").read_bytes()).hexdigest() != results["environment"]["controller_sha256"]:
        raise ValueError("The measured benchmark controller changed")
    first = next(row for row in results["runs"] if row["route"] == "python" and not row["warmup"])
    shutil.copyfile(first["output_png"], report_dir / "common_heatmap.png")
    payload = {"README.md": README.encode(), "LICENSE": (ROOT / "LICENSE").read_bytes(),
               "requirements-benchmark.txt": b"psutil==7.2.2\nipykernel==7.4.0\nnbclient==0.11.0\nnbformat==5.11.1\n"}
    paths = [ROOT / "benchmarks/__init__.py", *sorted((ROOT / "benchmarks/ide_workflows").glob("*.py")),
             *(clients / name for name in results["environment"]["client_sources"]), Path(__file__).resolve()]
    for path in paths:
        payload[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    for name in ("summary.json", "runs.csv", "environment.json", "protocol.json"):
        payload["evidence/" + name] = (report_dir / name).read_bytes()
    for name in ("input.json", "results.json"):
        payload["evidence/" + name] = (measurements / name).read_bytes()
    manifest = {name: {"bytes": len(data), "sha256": sha256(data).hexdigest()} for name, data in sorted(payload.items())}
    payload["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    archive = report_dir / "tilesig-development-workflows.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=6) as packed:
        for name, data in sorted(payload.items()):
            entry = ZipInfo("tilesig-development-workflows/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            packed.writestr(entry, data)
    return {"members": len(payload), "bytes": archive.stat().st_size, "sha256": sha256(archive.read_bytes()).hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measurements", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.measurements.resolve(), args.report_dir.resolve()), indent=2))
