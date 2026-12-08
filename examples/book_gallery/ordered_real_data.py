"""Rerender prepared real-data matrices with native split ordering and block means."""

import argparse
import csv
from dataclasses import dataclass
import hashlib
import html
import importlib
import json
from pathlib import Path
import shutil
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation/real_data_ordered_2026-11-25"
LOADED_RESULTS = ROOT / "validation/real_data_loaded_to_png_2026-11-30"
DATASETS = ("rna_genescore", "tcga", "capper", "nsclc_multiome", "fetal_full_population")
FORMATS = ("png", "svg", "pdf")


@dataclass
class Panel:
    name: str
    matrix_path: Path
    row_groups: object
    column_groups: object
    block_shape: tuple
    base_order: tuple | None = None
    align_to: str | None = None
    align_axes: tuple = ("row", "column")
    align_column_groups: bool = False


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def native_orders(matrix, groups, base, config):
    """Use the same two-split solver as TileSig's default Heatmap ordering."""
    import numpy as np
    from tilesig.diagonal import diagonal_order

    axes = tuple(np.asarray(sequence)[order] for sequence, order in zip(groups, base))
    if all(np.array_equal(order, np.arange(n)) for order, n in zip(base, matrix.shape)):
        prepared = matrix
    else:
        prepared = matrix[np.ix_(*base)]
    row, col, _, _, report = diagonal_order(
        prepared, *axes, continuous=True, random_state=config.random_state,
        max_bytes=config.max_clustering_bytes,
    )
    return (base[0][row], base[1][col]), report


def order_column_groups(order, groups, leading_groups):
    """Place the requested groups first, keeping cell order within each group."""
    from itertools import chain
    import numpy as np

    labels = groups[order]
    ranks = {label: rank for rank, label in enumerate(dict.fromkeys(chain(leading_groups, labels)))}
    codes = np.fromiter((ranks[label] for label in labels), count=len(order), dtype=np.intp)
    return order[np.argsort(codes, kind="stable")]


def worker(dataset, mode, target, *, loaded_to_png=False):
    import cv2
    import numpy as np
    import tilesig as ts
    from PIL import Image
    import xml.etree.ElementTree as ET

    cv2.setNumThreads(2)
    panels, compose = importlib.import_module("ordered_" + dataset).build()
    config = ts.HeatmapConfig()
    order_s = block_mean_s = 0.0
    planned, summaries, checks, save_orders = {}, {}, {}, {}
    by_name = {panel.name: panel for panel in panels}
    shared_columns = {}
    for panel in panels:
        if panel.align_column_groups:
            reference = by_name[panel.align_to]
            shared = shared_columns.setdefault(reference.name, set(reference.column_groups))
            shared.intersection_update(panel.column_groups)
    write_json(target / "phase.json", {"phase": "read"})
    matrices = {}
    load_seconds = None
    loaded_input_bytes = None
    if loaded_to_png:
        load_start = time.perf_counter()
        # Eager NPY reads allocate and fill ordinary NumPy arrays. Merely mapping
        # or prewarming these files would defer data access into the timer.
        matrices = {panel.name: np.load(panel.matrix_path, allow_pickle=False) for panel in panels}
        load_seconds = time.perf_counter() - load_start
        loaded_input_bytes = sum(matrix.nbytes for matrix in matrices.values())
        write_json(target / "phase.json", {"phase": "render"})
    io_start = time.perf_counter()
    for panel in panels:
        matrix = matrices[panel.name] if loaded_to_png else np.load(
            panel.matrix_path, mmap_mode="r", allow_pickle=False)
        groups = tuple(np.asarray(axis) for axis in (panel.row_groups, panel.column_groups))
        if matrix.shape != tuple(map(len, groups)):
            raise ValueError(f"{panel.name}: matrix and split labels disagree")
        base = tuple(np.asarray(order) for order in panel.base_order) if panel.base_order is not None else (
            np.arange(matrix.shape[0]), np.arange(matrix.shape[1])
        )
        for n, order in zip(matrix.shape, base):
            np.testing.assert_array_equal(np.sort(order), np.arange(n))

        start = time.perf_counter()
        axes = ("row", "column")
        aligned = set(panel.align_axes) if panel.align_to else set()
        if panel.align_column_groups:
            aligned.add("column")
        fit = mode == "auto" and aligned != set(axes)
        orders, report = native_orders(matrix, groups, base, config) if fit else (base, {})
        if panel.name in shared_columns:
            shared = shared_columns[panel.name]
            shared_in_order = (label for label in groups[1][orders[1]] if label in shared)
            orders = (orders[0], order_column_groups(orders[1], groups[1], shared_in_order))
        if panel.align_to is not None:
            reference_groups, reference_orders = planned[panel.align_to]
            orders = list(orders)
            for ix, axis in enumerate(axes):
                if axis in panel.align_axes:
                    np.testing.assert_array_equal(groups[ix], reference_groups[ix])
                    orders[ix] = reference_orders[ix]
            if panel.align_column_groups:
                labels = reference_groups[1][reference_orders[1]]
                orders[1] = order_column_groups(orders[1], groups[1], labels)
            orders = tuple(orders)
        order_s += time.perf_counter() - start
        planned[panel.name] = (groups, orders)
        save_orders.update({panel.name + "_" + axis: order for axis, order in zip(axes, orders)})
        display_groups = tuple(group[order] for group, order in zip(groups, orders))
        start = time.perf_counter()
        with ts.as_matrix_source(matrix) as source:
            prepared = source.subset(*orders)
            summary = ts.prepare_block_summary(
                prepared, block_shape=panel.block_shape,
                row_groups=display_groups[0], column_groups=display_groups[1],
            )
        block_mean_s += time.perf_counter() - start
        summaries[panel.name] = summary
        checks[panel.name] = {
            "source_shape": list(matrix.shape), "display_shape": list(summary.means.shape),
            "max_block_shape": list(panel.block_shape), "source": str(panel.matrix_path),
            "native_fit": report, "alignment_source": panel.align_to,
            "alignment_axes": list(panel.align_axes) if panel.align_to else [],
            "order_changed": any(not np.array_equal(a, b) for a, b in zip(base, orders)),
        }
        if panel.name in shared_columns or panel.align_column_groups:
            reference = panel.align_to if panel.align_column_groups else panel.name
            shared = shared_columns[reference]
            order = list(dict.fromkeys(display_groups[1]))
            checks[panel.name]["column_group_alignment"] = {
                "reference": reference,
                "shared_groups": [label for label in order if label in shared],
                "assay_specific_groups": [label for label in order if label not in shared],
            }
    if not loaded_to_png:
        write_json(target / "phase.json", {"phase": "render"})
    start = time.perf_counter()
    plot = compose(summaries)
    plot.save(target / "figure.png")
    png_end = time.perf_counter()
    png_s = png_end - start
    to_png_s = png_end - io_start
    if loaded_to_png:
        write_json(target / "phase.json", {"phase": "other_exports"})
    exports = {"png": png_s}
    for fmt in FORMATS[1:]:
        start = time.perf_counter()
        plot.save(target / ("figure." + fmt))
        exports[fmt] = time.perf_counter() - start
    write_json(target / "phase.json", {"phase": "validation"})
    for panel in panels:
        matrix = np.load(panel.matrix_path, mmap_mode="r", allow_pickle=False)
        group_axes, orders = planned[panel.name]
        summary = summaries[panel.name]
        means = summary.means.to_numpy()
        assert np.isfinite(means).all()
        assert int(summary.measured.to_numpy().sum()) == matrix.size
        bounds = (summary.row_bounds, summary.column_bounds)
        for extent, groups, order, spans in zip(matrix.shape, group_axes, orders, bounds):
            np.testing.assert_array_equal(np.sort(order), np.arange(extent))
            assert spans[0][0] == 0 and spans[-1][1] == extent
            assert all(a[1] == b[0] for a, b in zip(spans, spans[1:]))
            labels = groups[order]
            assert all(np.all(labels[i:j] == labels[i]) for i, j in spans)
        row_bounds, col_bounds = bounds
        for i in np.linspace(0, len(row_bounds) - 1, 7, dtype=int):
            a, b = row_bounds[i]
            for j in np.linspace(0, len(col_bounds) - 1, 7, dtype=int):
                c, d = col_bounds[j]
                expected = matrix[np.ix_(orders[0][a:b], orders[1][c:d])].mean(dtype=np.float64)
                np.testing.assert_allclose(means[i, j], expected, atol=5e-12, rtol=0)
        checks[panel.name].update(values=int(matrix.size), checked_block_means=49)
        if panel.align_column_groups:
            aligned = checks[panel.name]["column_group_alignment"]
            reference = checks[panel.align_to]["column_group_alignment"]
            assert aligned["shared_groups"] == reference["shared_groups"]
        if groups_checked := checks[panel.name].get("column_group_alignment"):
            column_order = list(dict.fromkeys(group_axes[1][orders[1]]))
            assert column_order == groups_checked["shared_groups"] + groups_checked["assay_specific_groups"]
    with Image.open(target / "figure.png") as image:
        canvas = image.size
        image.verify()
    ET.parse(target / "figure.svg")
    with (target / "figure.pdf").open("rb") as stream:
        assert stream.read(5) == b"%PDF-"
    if mode == "auto" and not any(panel["native_fit"] for panel in checks.values()):
        raise ValueError("no panel was fitted with the default automatic ordering")
    np.savez(target / "orders.npz", **save_orders)
    result = dict(dataset=dataset, mode=mode, order_s=order_s, block_mean_s=block_mean_s,
                  png_s=png_s, export_s=exports, panels=checks,
                  canvas_px=list(canvas), hashes={fmt: file_hash(target / f"figure.{fmt}") for fmt in FORMATS})
    if loaded_to_png:
        result.update(loaded_to_png_s=to_png_s, input_load_s=load_seconds, loaded_input_bytes=loaded_input_bytes)
    else:
        result["read_to_png_s"] = to_png_s
    write_json(target / "worker.json", result)


def warm_sources(dataset):
    """Read the prepared inputs before starting the timed worker."""
    panels, _ = importlib.import_module("ordered_" + dataset).build()
    buffer = bytearray(4 * 1024 * 1024)
    start = time.perf_counter()
    for path in dict.fromkeys(panel.matrix_path for panel in panels):
        with Path(path).open("rb") as stream:
            while stream.readinto(buffer):
                pass
    return time.perf_counter() - start


def suite(datasets, prewarm, *, loaded_to_png=False, results=None):
    sys.path.insert(0, str(ROOT))
    from benchmarks.synthetic.run import supervise
    from validation.benchmark_suite.runner import runner_lease

    if loaded_to_png and prewarm:
        raise ValueError("Eager input loading replaces filesystem prewarming in loaded-data mode")
    if results is None:
        results = LOADED_RESULTS if loaded_to_png else RESULTS
    results = Path(results).resolve()
    if loaded_to_png and results == RESULTS:
        raise ValueError("Use a different output directory to preserve the archived read-to-PNG series")
    metric = "loaded_to_png_s" if loaded_to_png else "read_to_png_s"
    config = dict(threads=2, timeout_s=900, memory_limit_mib=32768, sample_interval_s=.020,
                  mode=metric.removesuffix("_s"), prepared_input_prewarm=prewarm)
    keys = ("dataset", "mode", "order_s", "block_mean_s", "png_s", metric,
            "sampled_tree_rss_lifetime_mib", "sampled_tree_rss_measured_mib")
    if loaded_to_png:
        config.update(input_loading="eager NumPy NPY read in the benchmark process",
                      timing="from all prepared matrix arrays loaded through PNG close")
        keys += ("input_load_s", "loaded_input_bytes")
    with runner_lease(results):
        for dataset in datasets:
            target = results / dataset
            rows = []
            for mode in ("frozen", "auto"):
                task = target / mode
                task.mkdir(parents=True, exist_ok=True)
                saved = task / "measurement.json"
                if saved.is_file():
                    row = json.loads(saved.read_text())
                    warmed = row.get("prepared_input_prewarm_s") is not None
                    if metric in row and warmed == prewarm and valid(task, row):
                        rows.append(row)
                        print(dataset, mode, "verified existing measurement", flush=True)
                        continue
                (task / "phase.json").unlink(missing_ok=True)
                prewarm_s = warm_sources(dataset) if prewarm else None
                command = [sys.executable, str(Path(__file__).resolve()), "--worker", dataset, mode, str(task)]
                if loaded_to_png:
                    command.append("--loaded-to-png")
                state = supervise(command, task / "worker.log", config)
                if state["status"] != "success":
                    write_json(task / "failure.json", state)
                    raise RuntimeError(f"{dataset}/{mode}: {state['status']}; see {task / 'worker.log'}")
                row = json.loads((task / "worker.json").read_text())
                row.update(state)
                row["prepared_input_prewarm_s"] = prewarm_s
                write_json(saved, row)
                assert valid(task, row)
                rows.append(row)
                print(dataset, mode, f"{row[metric]:.3f}s to PNG", flush=True)
            with (target / "benchmark.csv").open("w", newline="", encoding="utf-8") as stream:
                table = csv.DictWriter(stream, fieldnames=keys, extrasaction="ignore")
                table.writeheader()
                table.writerows(rows)
            write_json(target / "comparison.json", {"dataset": dataset, "config": config, "runs": rows})


def valid(directory, row):
    return (row.get("status") == "success" and all((directory / f"figure.{fmt}").is_file()
            and file_hash(directory / f"figure.{fmt}") == row["hashes"][fmt] for fmt in FORMATS))


def read_loaded_comparison(directory):
    record = json.loads((directory / "comparison.json").read_text())
    rows = record["runs"]
    if (record["config"]["mode"] != "loaded_to_png" or len(rows) != 2
            or {row["mode"] for row in rows} != {"frozen", "auto"}
            or not all("loaded_to_png_s" in row and row["loaded_input_bytes"] > 0
                       and valid(directory / row["mode"], row) for row in rows)):
        raise ValueError(f"{directory.name}: invalid loaded-data ordering benchmark artifacts")
    return record


def publish(out, slug, *, automatic_figure_dir=None, image_alt=None):
    """Copy the verified loaded-data comparison for a gallery example."""
    import os

    target = LOADED_RESULTS / slug
    if not (target / "comparison.json").is_file():
        return ""
    record = read_loaded_comparison(target)
    rows = record["runs"]
    dest = Path(out) / slug
    dest.mkdir(parents=True, exist_ok=True)
    automatic = next(row for row in rows if row["mode"] == "auto")
    shared_families = any("column_group_alignment" in panel for panel in automatic["panels"].values())
    automatic_figure_dir = automatic_figure_dir or target / "auto"
    for fmt in FORMATS:
        shutil.copyfile(automatic_figure_dir / f"figure.{fmt}", dest / f"block_means_auto.{fmt}")
        if shared_families:
            shutil.copyfile(target / "frozen" / f"figure.{fmt}", dest / f"block_means_saved.{fmt}")
    shutil.copyfile(target / "benchmark.csv", dest / "benchmark.csv")
    for row in rows:
        for panel in row["panels"].values():
            panel["source"] = os.path.relpath(panel["source"], ROOT)
    write_json(dest / "ordering_benchmark.json", record)
    labels = {"frozen": "Saved order", "auto": "Default automatic order"}
    caption = "Default TileSig split ordering and within-split block means."
    ordering_note = "The default orders the existing split blocks and retains the supplied item order within each block."
    saved_figure = ""
    if shared_families:
        labels = {"frozen": "Saved order with shared families aligned", "auto": "Automatic RNA order with shared families aligned"}
        caption = ("The default RNA split ranking sets one order for the shared gene and cell-family groups. "
                   "Assay-specific cell families follow the shared families, and tiles show within-split block means.")
        ordering_note = ("Both runs use a common order for shared cell families. The saved-order run follows the archived "
                         "RNA sequence for shared families. The automatic run uses TileSig's default RNA split ranking. "
                         "Each assay retains its own cell count and cell order within the families.")
        saved_figure = f'''<details><summary>Saved order with shared families aligned</summary>
<figure><a href="{slug}/block_means_saved.png"><img loading="lazy" src="{slug}/block_means_saved.png"
alt="Saved-order block-mean heatmaps with shared cell families aligned"></a>
<figcaption>Saved RNA gene and shared family order. Assay-specific families are last.
<a href="{slug}/block_means_saved.svg">SVG</a> · <a href="{slug}/block_means_saved.pdf">PDF</a></figcaption></figure></details>
'''
    cells = "".join(
        f"<tr><th>{labels[r['mode']]}</th><td>{r['order_s']:.2f}</td>"
        f"<td>{r['block_mean_s']:.2f}</td><td>{r['png_s']:.2f}</td>"
        f"<td>{r['loaded_to_png_s']:.2f}</td><td>{r['sampled_tree_rss_measured_mib']/1024:.2f}</td></tr>"
        for r in rows
    )
    alt = html.escape(image_alt or f"{slug} ordered block-mean heatmap")
    return f"""<figure><a href="{slug}/block_means_auto.png"><img loading="lazy"
src="{slug}/block_means_auto.png" alt="{alt}"></a>
<figcaption>{caption}
<a href="{slug}/block_means_auto.svg">SVG</a> · <a href="{slug}/block_means_auto.pdf">PDF</a></figcaption></figure>
{saved_figure}<h3>Ordering benchmark</h3>
<p>{ordering_note}
TileSig CPU runs used the same prepared inputs and block grid, with one run per setting and two requested threads.
Each worker loaded all input matrices before timing. From loaded data to PNG includes ordering, block means,
plot setup, drawing and writing the PNG. Peak RSS is sampled over that interval. The run details record
input loading, SVG and PDF exports, and whole-worker peak RSS separately.</p>
<table><thead><tr><th>Ordering</th><th>Order (s)</th><th>Block means (s)</th><th>Render PNG (s)</th>
<th>From loaded data to PNG (s)</th><th>Peak RSS (GiB)</th></tr></thead><tbody>{cells}</tbody></table>
<p><a href="{slug}/benchmark.csv">Benchmark CSV</a> · <a href="{slug}/ordering_benchmark.json">Run details</a></p>"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets", nargs="+", choices=DATASETS, default=DATASETS)
    parser.add_argument("--prewarm", action="store_true", help="read inputs before each timed worker")
    parser.add_argument("--loaded-to-png", action="store_true", help="load all matrices before starting the PNG stopwatch")
    parser.add_argument("--results", type=Path, help="directory for separate benchmark results")
    parser.add_argument("--worker", nargs=3, metavar=("DATASET", "MODE", "OUTPUT"))
    args = parser.parse_args()
    if args.worker:
        dataset, mode, directory = args.worker
        worker(dataset, mode, Path(directory), loaded_to_png=args.loaded_to_png)
    else:
        suite(args.datasets, args.prewarm, loaded_to_png=args.loaded_to_png, results=args.results)
