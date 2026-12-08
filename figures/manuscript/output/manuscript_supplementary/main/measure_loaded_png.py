"""Measure the Figure 1 and 2 heatmap panels from loaded inputs to closed PNGs."""

import argparse
import gc
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image
import tilesig as ts


HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[1]
ROOT = OUTPUT.parent
RECEIPT = HERE / "loaded_png_measurements.json"
PANELS = {"1A": 1, "1B": 1, "1C": 2, "2A": 2, "2B": 12, "2C": 15}
THREADS = 2
sys.path[:0] = [str(path) for path in (
    ROOT / "examples/book_gallery",
    OUTPUT / "manuscript_figure_1_crossnn_2026-11-27/final_figure",
    OUTPUT / "manuscript_figure_2_fetal_cell_families_2026-11-26/single_page",
    OUTPUT / "manuscript_figure_2_epithelial_da_2026-11-26",
)]


def ordered_inputs(panels, order_file):
    with np.load(order_file, allow_pickle=False) as orders:
        return [(panel, np.load(panel.matrix_path, allow_pickle=False),
                 orders[f"{panel.name}_row"], orders[f"{panel.name}_column"]) for panel in panels]


def block_summary(ready):
    panel, values, rows, columns = ready
    with ts.as_matrix_source(values) as source:
        return ts.prepare_block_summary(
            source.subset(rows, columns), block_shape=panel.block_shape,
            row_groups=panel.row_groups[rows], column_groups=panel.column_groups[columns],
        )


def ready_workload(panel):
    if panel == "1A":
        import ordered_tcga
        from render_figure1a_tcga import DISPLAY_ANCHORS, ORDERS, block_plot

        panels, compose = ordered_tcga.build()
        (ready,) = ordered_inputs(panels, ORDERS)

        def plots():
            summary = block_summary(ready)
            assert summary.means.shape == (632, 656)

            def update_scale(blocks, palette, **style):
                return block_plot(blocks, {**palette, "anchors": DISPLAY_ANCHORS}, **style)

            with patch.object(ordered_tcga, "block_plot", new=update_scale):
                return (compose({panels[0].name: summary}),)

    elif panel == "1B":
        from render_figure1 import aligned_oncoprint_box, load_oncoprint, make_oncoprint

        ready = load_oncoprint(True)
        target = aligned_oncoprint_box()

        def plots():
            result, _, _ = make_oncoprint(target, prevalence=True, inputs=ready)
            return (result,)

    elif panel == "1C":
        from render_figure1 import load_crossnn
        from render_crossnn_panel_c import BETA_ANCHORS, LEFT, RIGHT, SOURCE, WEIGHT_ANCHORS, make_crossnn

        ready = load_crossnn(SOURCE)

        def plots():
            palettes = ts.heatmap_palettes()
            result, _, _, _ = make_crossnn(
                LEFT, RIGHT, inputs=ready, beta_palette=ts.colorRamp2(BETA_ANCHORS, palettes["garnet"]),
                weight_palette=ts.colorRamp2(WEIGHT_ANCHORS, palettes["kingfisher"]),
                preserve_raster_rows=True, marker_limit=100,
            )
            return result

    elif panel == "2A":
        import render_figure2 as upper

        specs, _ = upper.build()
        ready = ordered_inputs(specs, upper.profile_data.GALLERY_PERMUTATIONS)
        gene_modules = upper.pd.read_csv(upper.DATA / "gene_anchors.tsv", sep="\t").module

        def plots():
            garnet = ts.heatmap_palettes()["garnet"]
            low, zero, high = upper.PAIR_DOMAINS[1]
            anchors = (np.linspace(-1.5, 1.5, len(garnet)), [low, low / 2, zero, high / 2, high])
            modules = upper.gene_colors(gene_modules)
            return [upper.make_layer_plot(block_summary(item), modules, ts.colorRamp2(scale, garnet), width,
                                          side=True, top=True)
                    for item, scale, (_, width) in zip(ready, anchors, upper.WIDER_A_LAYOUT.assays, strict=True)]

    elif panel == "2B":
        import render_figure2 as upper

        ready = upper.load_atac_inputs()

        def plots():
            summaries, families, profiles, modules = upper.prepare_atac(ready, contrast=True)
            limits, _, _ = upper.contrast_limits(summaries, profiles)
            return [upper.make_layer_plot(summary, modules, upper.signal_palette(family, limits),
                                          upper.WIDER_A_LAYOUT.atac_width, side=i == 0)
                    for i, (family, summary) in enumerate(zip(families, summaries, strict=True))]

    elif panel == "2C":
        import render_panel_c as lower

        ready = lower.load_profile_inputs()

        def plots():
            types, _, summaries, _ = lower.load_profiles(absolute=True, inputs=ready)
            values = np.concatenate([item.means.to_numpy().ravel() for item in summaries.values()])
            level = lower.round_limit(float(np.quantile(np.abs(values), .99)))
            palette = ts.colorRamp2(
                [0., .125 * level, .35 * level, level], (lower.ABSOLUTE_LOW_COLOR, *lower.PALETTE[1:]), space="RGB",
            )
            return [lower.make_block_plot(summaries[name], palette) for name in types]

    else:
        raise ValueError(f"Unknown panel {panel!r}")
    return plots


def rss(field):
    for line in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
        key, _, value = line.partition(":")
        if key == field:
            return int(value.split()[0]) / 1024
    raise RuntimeError(f"Missing RSS metric {field}")


def measure(panel, work, *, compact_figure1=False):
    cv2.setNumThreads(THREADS)
    if compact_figure1:
        from render_figure1_compact import prepare_panel

        prepare = prepare_panel(panel)

        def build():
            plots, _ = prepare()
            return plots
    else:
        build = ready_workload(panel)
    paths = [work / f"heatmap_{i}.png" for i in range(PANELS[panel])]
    gc.collect()
    Path("/proc/self/clear_refs").write_text("5\n", encoding="ascii")
    baseline = rss("VmRSS")
    start = perf_counter()
    for plot, path in zip(build(), paths, strict=True):
        plot.save(path)
    seconds = perf_counter() - start
    peak = rss("VmHWM")
    for path in paths:
        with Image.open(path) as image:
            assert image.format == "PNG"
            image.verify()
    (work / "result.json").write_text(json.dumps(dict(
        loaded_to_png_s=seconds, baseline_rss_mib=baseline, peak_rss_mib=peak,
        png_bytes=sum(path.stat().st_size for path in paths),
    )))


def main(repeats, panels, output=None, *, compact_figure1=False):
    env = dict(os.environ, OPENBLAS_NUM_THREADS=str(THREADS), OMP_NUM_THREADS=str(THREADS),
               MKL_NUM_THREADS=str(THREADS), MPLBACKEND="Agg")
    results = {}
    for panel in panels:
        runs = []
        for repeat in range(repeats):
            with tempfile.TemporaryDirectory(prefix="tilesig-manuscript-png-") as directory:
                command = [sys.executable, __file__, "--worker", panel, directory]
                if compact_figure1:
                    command.append("--compact-figure1")
                subprocess.run(command,
                               env=env, timeout=240, check=True)
                result = json.loads((Path(directory) / "result.json").read_text())
                runs.append(result)
                print(f"{panel} {repeat + 1}/{repeats}: {result['loaded_to_png_s']:.3f} s, "
                      f"{result['peak_rss_mib']:.0f} MiB", flush=True)
        results[panel] = dict(heatmaps=PANELS[panel], runs=runs,
                              loaded_to_png_s=median(run["loaded_to_png_s"] for run in runs),
                              peak_rss_mib=median(run["peak_rss_mib"] for run in runs))
    receipt = dict(
        timing="From loaded in-memory matrices and metadata to closing all PNG heatmaps in a panel. Includes "
               "application of supplied orders, any numerical transformation and BlockMean, configuring and drawing "
               "the plots, and PNG encoding. Separate page composition, signal profile curves and output checks "
               "are not timed as heatmap exports.",
        memory="Per-process VmHWM reset just before the timer, including resident inputs. Median across repeats.",
        requested_threads=THREADS, repeats=repeats, panels=results,
    )
    if compact_figure1:
        receipt["layout"] = "Figure 1 compact, 205 × 148 mm; 20 OncoPrint genes and paired CrossNN PNGs"
    path = output or (RECEIPT if tuple(panels) == tuple(PANELS) else
                      RECEIPT.with_name("loaded_png_measurements_partial.json"))
    staged = path.with_suffix(".tmp")
    staged.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    staged.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--panels", nargs="+", choices=PANELS, default=list(PANELS))
    parser.add_argument("--output", type=Path, help="Write the measurement receipt to this path")
    parser.add_argument("--compact-figure1", action="store_true", help="Use the compact Figure 1 layouts")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        panel, directory = args.worker
        measure(panel, Path(directory), compact_figure1=args.compact_figure1)
    elif args.repeats < 1:
        parser.error("--repeats must be positive")
    else:
        if args.compact_figure1 and (set(args.panels) - {"1A", "1B", "1C"} or args.output is None):
            parser.error("--compact-figure1 needs Figure 1 panels and a distinct --output receipt")
        main(args.repeats, args.panels, args.output, compact_figure1=args.compact_figure1)
