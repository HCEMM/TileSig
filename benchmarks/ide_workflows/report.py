"""Report matched, same-input TileSig runs from a loaded DataFrame to a saved PNG."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median
import sys
from tempfile import TemporaryDirectory


ROUTES = {"python": "Python script", "rstudio": "Rscript + reticulate", "jupyter": "Jupyter kernel"}
REPEATS = 6
MIB = 1024**2
HASH_FIELDS = ("png_pixel_sha256", "input_sha256", "row_order_sha256", "column_order_sha256",
               "runtime_source_sha256")
MEMORY_FIELDS = ("baseline_rss_bytes", "peak_rss_bytes", "incremental_peak_rss_bytes")


def distribution(values):
    return {"median": median(values), "min": min(values), "max": max(values)}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key in results.json: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def summarize(campaign):
    """Validate the full schedule and compute descriptive statistics for its measured rows."""
    if not isinstance(campaign, dict) or type(campaign.get("schema_version")) is not int or campaign["schema_version"] != 1:
        raise ValueError("Expected benchmark schema_version 1")
    for key in ("data", "environment", "protocol"):
        if not isinstance(campaign.get(key), dict) or not campaign[key]:
            raise ValueError(f"Missing or invalid benchmark {key}")
    rows = campaign.get("runs")
    if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Expected benchmark run records")

    hashes = {}
    for key in HASH_FIELDS:
        metadata = campaign["environment"] if key == "runtime_source_sha256" else campaign["data"]
        if key != "png_pixel_sha256" and not any(key in row for row in rows) and key not in metadata:
            continue
        expected = rows[0].get(key)
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError(f"Invalid or missing {key}")
        if any(row.get(key) != expected for row in rows):
            raise ValueError(f"Benchmark runs have missing or different {key}")
        if key in metadata and metadata[key] != expected:
            raise ValueError(f"Run {key} differs from the benchmark metadata")
        hashes[key] = expected
    runtime = campaign["environment"].get("runtime_modules")
    if runtime is not None:
        encoded = json.dumps(runtime, sort_keys=True, separators=(",", ":")).encode()
        if not isinstance(runtime, dict) or hashlib.sha256(encoded).hexdigest() != hashes.get("runtime_source_sha256"):
            raise ValueError("Module inventory differs from runtime_source_sha256")

    observed = {route: {} for route in ROUTES}
    for row in rows:
        route, repeat = row.get("route"), row.get("repeat")
        if not isinstance(route, str) or route not in ROUTES or type(repeat) is not int or not 0 <= repeat <= REPEATS:
            raise ValueError(f"Unexpected route or repeat: {route!r}, {repeat!r}")
        label = f"{route} repeat {repeat}"
        if row.get("warmup") is not (repeat == 0) or row.get("status") != "success":
            raise ValueError(f"{label}: expected successful run and correct warm-up flag")
        if repeat in observed[route]:
            raise ValueError(f"Duplicate {label}")
        seconds = row.get("elapsed_s")
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError(f"{label}: expected finite positive elapsed_s")
        if any(type(row.get(key)) is not int or row[key] < 0 for key in MEMORY_FIELDS):
            raise ValueError(f"{label}: expected nonnegative integer byte counts")
        baseline, peak, increment = (row[key] for key in MEMORY_FIELDS)
        if baseline <= 0 or peak - baseline != increment:
            raise ValueError(f"{label}: inconsistent baseline, peak or incremental RSS")
        observed[route][repeat] = row

    routes = []
    for route, records in observed.items():
        if set(records) != set(range(REPEATS + 1)):
            raise ValueError(f"{route} requires one warm-up and six measured repeats numbered 1–6")
        measured = [records[i] for i in range(1, REPEATS + 1)]
        summary = {"id": route, "label": ROUTES[route], "runs": len(measured),
                   "seconds": distribution([row["elapsed_s"] for row in measured])}
        for metric, key in zip(("baseline_mib", "peak_mib", "increment_mib"), MEMORY_FIELDS):
            summary[metric] = distribution([row[key] / MIB for row in measured])
        routes.append(summary)
    return {"schema_version": 1, "data": campaign["data"], **hashes, "routes": routes}


def draw_figure(directory, rows, summary):
    from matplotlib import rc_context
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator

    theme = {"font.family": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 8.5, "text.color": "#171717",
             "xtick.color": "#424946", "ytick.color": "#272c2a", "svg.fonttype": "none",
             "svg.hashsalt": "tilesig-loaded-frame", "pdf.fonttype": 42}
    with rc_context(theme):
        figure = Figure(figsize=(178 / 25.4, 83 / 25.4))
        FigureCanvasAgg(figure)
        axes = figure.subplots(1, 2, sharey=True)
        figure.subplots_adjust(left=0.225, right=0.97, bottom=0.20, top=0.72, wspace=0.25)
        figure.text(0.025, 0.94, "From loaded data to PNG", fontsize=12, weight="bold")
        figure.text(0.025, 0.85, "Six technical repeats per path. The timing includes automatic BlockMean.", color="#444b48")
        panels = (("Elapsed time (s)", "seconds", "elapsed_s", 1),
                  ("Peak RSS above baseline (MiB)", "increment_mib", "incremental_peak_rss_bytes", MIB))
        offsets = (-0.24, -0.16, -0.08, 0.08, 0.16, 0.24)
        for axis, (title, metric, key, divisor) in zip(axes, panels):
            axis.set_title(title, fontsize=9, weight="bold", loc="left", pad=7)
            axis.set_axisbelow(True)
            axis.grid(axis="x", color="#e5e8e6", linewidth=0.55)
            for name, spine in axis.spines.items():
                spine.set_visible(name == "bottom")
                spine.set_color("#abb3ae")
            axis.tick_params(axis="y", length=0, pad=7)
            axis.tick_params(axis="x", width=0.6, length=3)
            axis.xaxis.set_major_locator(MaxNLocator(nbins=4))
            axis.ticklabel_format(axis="x", style="plain", useOffset=False)
            for index, route in enumerate(summary["routes"]):
                position = len(ROUTES) - index - 1
                measured = sorted((r for r in rows if r["route"] == route["id"] and not r["warmup"]),
                                  key=lambda r: r["repeat"])
                bounds = route[metric]
                axis.hlines(position, bounds["min"], bounds["max"], color="#677570", linewidth=1.2)
                axis.scatter([r[key] / divisor for r in measured], [position + delta for delta in offsets],
                             s=9, facecolors="white", edgecolors="#475550", linewidths=0.85, zorder=3)
                axis.scatter(bounds["median"], position, s=27, marker="D", color="#1f6f5f", zorder=4)
            axis.margins(x=0.10)
        axes[0].set_yticks([2, 1, 0], list(ROUTES.values()))
        axes[0].set_ylim(-0.52, 2.52)
        figure.text(0.025, 0.045, "Circles show runs. Diamonds mark medians. Lines span the observed ranges.",
                    fontsize=8, color="#444b48")
        figure.savefig(directory / "benchmark.png", dpi=300)
        figure.savefig(directory / "benchmark.svg", metadata={"Date": None})
        figure.savefig(directory / "benchmark.pdf", metadata={"CreationDate": None, "ModDate": None})


def write_report(campaign, output):
    summary = summarize(campaign)
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        directory = Path(temporary)
        for name, value in (("summary", summary), ("protocol", campaign["protocol"]), ("environment", campaign["environment"])):
            (directory / f"{name}.json").write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                                                    encoding="utf-8")
        rows = campaign["runs"]
        fields = list(dict.fromkeys(key for row in rows for key in row))
        with (directory / "runs.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for row in rows:
                writer.writerow({key: json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)
                                 if isinstance(value, (dict, list)) else value for key, value in row.items()})
        draw_figure(directory, rows, summary)
        for item in directory.iterdir():
            item.replace(output / item.name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Completed results.json")
    parser.add_argument("--output", required=True, type=Path, help="Directory for public report artifacts")
    args = parser.parse_args(argv)
    try:
        campaign = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                              parse_constant=invalid_constant)
        write_report(campaign, args.output)
    except (OSError, ValueError, OverflowError) as exc:
        print(f"Benchmark report failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
