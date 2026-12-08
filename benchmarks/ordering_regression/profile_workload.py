from pathlib import Path
import argparse
import json
import os
import pstats
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
bench = repo / "benchmarks" / "ordering_regression"
sys.path.insert(0, str(bench))
from run import BASELINE, RESULTS, THREADS, THREAD_VARS, digest, load_cases, write_json

parser = argparse.ArgumentParser()
parser.add_argument("cases")
parser.add_argument("--output", type=Path, default=RESULTS / "diagnostics" / "profiles")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
env = os.environ.copy()
env.update({var: str(THREADS) for var in THREAD_VARS}, MPLBACKEND="Agg")
cases = load_cases()
reports = []
for name in args.cases.split(","):
    case = cases[name]
    source_paths = {"old": BASELINE, "new": RESULTS / "candidate_final"}
    if name == "manual-both":
        variants = [("old", "default-old"), ("new", "default-new"), ("new", "within-svd"),
                    ("new", "within-hierarchical"), ("new", "within-input")]
    else:
        variants = [("old", "default-old"), ("new", "default-new")]
    for version, variant in variants:
        source = source_paths[version]
        fixture = RESULTS / "fixtures" / f'matrix-{case["shape"][0]}x{case["shape"][1]}.npy'
        name_variant = f"{name}-{variant}"
        sample_path = args.output / f"{name_variant}.pstats"
        with tempfile.TemporaryDirectory(prefix="tilesig-order-profile-") as directory:
            request = Path(directory) / "job.json"
            write_json(request, {
                "case": case, "version": version, "variant": variant, "repeat": 0,
                "source": str(source), "fixture": str(fixture), "fixture_sha256": digest(fixture),
                "cpu_affinity": [8, 10],
            })
            cmd = [sys.executable, "-I", "-B", "-m", "cProfile", "-o", str(sample_path),
                   str(bench / "run.py"), "worker", str(request)]
            result = subprocess.run(cmd, env=env, cwd=directory, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, encoding="utf-8", check=False, timeout=180)
            if result.returncode != 0:
                raise RuntimeError(result.stderr)
            observation = json.loads(result.stdout.strip().splitlines()[-1])
            write_json(args.output / f"{name_variant}.json", observation)
        stats = pstats.Stats(str(sample_path)).stats
        selected = []
        important = ("_compute_clustering", "order_within_blocks", "_angular_order", "explicit_linkage",
                     "_run_clustering", "write_blocks", "build_source_item_tree", "signature", "_signature")
        for (filename, line, function), (_, calls, self_s, cumulative_s, _) in stats.items():
            if filename.startswith(str(source)) and function in important:
                selected.append({"module": Path(filename).name, "line": line, "function": function,
                                 "calls": calls, "self_s": self_s, "cumulative_s": cumulative_s})
        selected.sort(key=lambda x: x["cumulative_s"], reverse=True)
        reports.append({"case": name, "variant": variant, "selected_functions": selected})
        print(f"{name_variant} | " + " ".join(f"{x['function']}={x['cumulative_s']:.3f}s" for x in selected[:6]))
write_json(args.output / "selected_functions.json", reports)
