"""Load the benchmark observations published in the TileSig User Guide."""

from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GUIDE = ROOT / "docs" / "book_gallery_en"
SYNTHETIC = ROOT / "validation/synthetic_rerun_2026-11-25/benchmark_runs.csv"
EXPORT = ROOT / "output" / "vector_export_10000"
RASTER = ROOT / "validation/raster_exports_loaded_2026-11-30/benchmark_runs.csv"
RASTER_MANIFEST = RASTER.with_name("manifest.json")
FETAL = ROOT / "validation/fetal_rna_loaded_png_2026-11-30/official_rep1.csv"
FETAL_VERIFICATION = FETAL.with_name("verification_rep1.json")
FETAL_PROTOCOL = FETAL.parent / "results/manifest.json"
ORDERING = GUIDE / "benchmark" / "real_data_ordering.csv"
SIZES = (10, 100, 1000, 2500, 5000, 10000)
REAL_SIZES = (2400, 10000, 50000, 71752)
PACKAGES = ("TileSig", "PyComplexHeatmap", "R ComplexHeatmap")
FETAL_ENGINES = {
    "native_tiled": "TileSig",
    "pycomplex": "PyComplexHeatmap",
    "r": "R ComplexHeatmap",
    "native_cpu": "TileSig · original CPU",
    "native_cuda_cold": "TileSig · CUDA cold",
    "native_cuda_warm": "TileSig · CUDA warm",
}
DATASETS = {
    "rna_genescore": ("Fetal lung · reference means", "9,786 × 3,677 per assay"),
    "tcga": ("TCGA RNA-seq", "10,000 × 10,205"),
    "capper": ("Capper methylation", "100,000 × 2,801"),
    "fetal_full_population": ("Fetal lung · all cells", "9,820 × (71,752 + 100,940)"),
    "nsclc_multiome": ("Lung samples", "9,450 × 114,107 per assay"),
}
LABELS = {key: title for key, (title, _) in DATASETS.items()}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_synthetic():
    raw = pd.read_csv(SYNTHETIC)
    raw["side"] = raw["shape"].map(lambda value: json.loads(value)[0])
    raw["package"] = raw["engine"].map(dict(zip(
        ("signalmap", "pycomplexheatmap", "r_complexheatmap"), PACKAGES, strict=True,
    )))
    expected = {(side, name) for side in SIZES for name in PACKAGES}
    assert len(raw) == len(expected) and set(zip(raw.side, raw.package)) == expected
    assert raw["shape"].map(json.loads).tolist() == [[n, n] for n in raw.side]
    assert set(raw.status) == {"success"} and set(raw.dataset_seed) == {1001} and set(raw.repeat_id) == {1}
    assert raw["mode"].eq("render_png").all() and raw.sampled_tree_rss_measured_mib.gt(0).all()
    assert raw.groupby("side")["input_sha256"].nunique().eq(1).all()
    assert raw["body_px"].map(json.loads).tolist() == [[2048, 2048]] * len(raw)
    result = raw.assign(
        loaded_to_png_s=raw.render_png_s,
        shape_label=raw.side.map(lambda side: f"{side:,} × {side:,}"),
        rss_gib=raw.sampled_tree_rss_measured_mib / 1024,
        png_mib=raw.png_bytes / 1024**2,
        completed=1, planned=1,
    )
    order = {name: i for i, name in enumerate(PACKAGES)}
    return result.sort_values(["side", "package"], key=lambda col: col.map(order) if col.name == "package" else col)


def load_exports():
    archive = read(EXPORT / "results.json")
    raster = pd.read_csv(RASTER)
    assert len(raster) == 6 and (raster.status == "success").all()
    assert raster.input_sha256.nunique() == raster.overview_sha256.nunique() == 1
    raster_manifest = read(RASTER_MANIFEST)
    assert raster.input_sha256.iloc[0] == raster_manifest["input_sha256"]
    assert raster_manifest["source_numpy_file_sha256"] == archive["matrix_sha256"]
    assert raster.matrix_side.eq(10000).all() and raster.body_pixels.eq(2048).all() and raster.dpi.eq(72).all()
    cases = archive["cases_10000"]
    vector_paths = {"PDF": EXPORT / "native_streaming" / "results.json",
                    "SVG": EXPORT / "native_svg_streaming" / "results.json"}
    rows = []

    def add(format_, package, mode, n, time_s, rss_mib, file_bytes, *, stop_s=None, dpi, source_file):
        stopped = stop_s is not None
        assert (time_s is None) == stopped and (file_bytes is None) == stopped
        assert rss_mib > 0 and (stop_s if stopped else time_s) > 0
        rows.append(dict(
            format=format_, package=package, body=mode, completed=n,
            planned=3 if package == "TileSig" and mode == "Full vector" else 1,
            export_s=time_s, rss_gib=rss_mib / 1024, file_bytes=file_bytes,
            file_mib=file_bytes / 1024**2 if file_bytes is not None else None,
            status="55 GB guard stop" if stop_s is not None else "Completed",
            observed_stop_s=stop_s, dpi=dpi, storage="Local disk" if source_file == RASTER else "RAM-backed file",
            source=source_file.relative_to(ROOT).as_posix(),
        ))

    for fmt, vector_path in vector_paths.items():
        raster_engines = dict(zip(PACKAGES, ("tilesig", "pycomplexheatmap", "r_complexheatmap"), strict=True))
        for package, engine in raster_engines.items():
            (run,) = raster[raster.engine.eq(engine) & raster["format"].str.upper().eq(fmt)].itertuples()
            add(fmt, package, "Raster · BlockMean", 1, run.loaded_to_export_s, run.peak_rss_mib,
                run.file_bytes, dpi=run.dpi, source_file=RASTER)
        vector = read(vector_path)
        assert vector["repeats"] == 3 and vector["matrix_sha256"] == archive["matrix_sha256"]
        assert all(r["matrix_shape"] == [10000, 10000] and r["body_px"] == [2048, 2048]
                   for r in vector["runs"])
        for package in PACKAGES:
            mode = "Full vector"
            if package == "TileSig":
                add(fmt, package, mode, 3, vector["median_total_s"], vector["max_rss_mib"],
                    vector["median_file_bytes"], dpi=72, source_file=vector_path)
                continue
            engine = "py" if package == "PyComplexHeatmap" else "r"
            run = cases[f"{engine}_{fmt.lower()}_vector"]
            assert run["matrix_shape"] == [10000, 10000] and run["body_px"] == [2048, 2048]
            if run["status"] == "success":
                add(fmt, package, mode, 1, run["total_s"], run["peak_rss_mib"], run["file_bytes"],
                    dpi=run["dpi"], source_file=EXPORT / "results.json")
            else:
                assert run["status"] == "memory_limit" and run["memory_budget_bytes"] == 55_000_000_000
                add(fmt, package, mode, 0, None, run["observed_rss_peak_bytes"] / 1024**2, None,
                    stop_s=run["worker_wall_s"], dpi=run["dpi"], source_file=EXPORT / "results.json")
    result = pd.DataFrame(rows)
    assert len(result) == 12 and result.export_s.isna().sum() == 3
    return result


def load_fetal():
    verified = read(FETAL_VERIFICATION)
    assert verified["status"] == "verified" and verified["all_renders_completed"]
    assert sha256(FETAL.read_bytes()).hexdigest() == verified["official_csv_sha256"]
    runs = pd.read_csv(FETAL).assign(
        package=lambda d: d.engine.map(FETAL_ENGINES),
        rss_gib=lambda d: d.peak_rss_mib / 1024,
        png_mib=lambda d: d.png_bytes / 1024**2,
        vram_gib=lambda d: d.peak_process_vram_mib / 1024,
    )
    expected = [(size, engine) for size in REAL_SIZES for engine in FETAL_ENGINES]
    assert len(runs) == len(expected) and set(zip(runs["columns"], runs.engine)) == set(expected)
    assert runs.replicate.eq(1).all() and runs.status.eq("complete").all()
    assert runs.scope.eq("loaded_data_to_png").all()
    assert runs.block_mean_s.eq(0).all() and runs.order_pass.eq(True).all() and runs.numeric_pass.eq(True).all()
    assert runs.groupby("columns")[["matrix_sha256", "profiles_sha256", "order_sha256"]].nunique().eq(1).all().all()
    indexed = runs.set_index(["columns", "engine"]).loc[expected].reset_index()
    return indexed, indexed.assign(completed=1, planned=1)


def load_ordering():
    summary = pd.read_csv(ORDERING)
    assert len(summary) == 10 and not summary.duplicated(["dataset", "mode"]).any()
    rows = []
    for dataset, (label, shape) in DATASETS.items():
        target = GUIDE / dataset / "ordering_benchmark.json"
        item = read(target)
        for run in item["runs"]:
            row = summary[(summary.dataset == dataset) & (summary["mode"] == run["mode"])].iloc[0].to_dict()
            assert run["status"] == "success" and run["mode"] in ("frozen", "auto")
            for key in ("order_s", "block_mean_s", "png_s", "loaded_to_png_s", "sampled_tree_rss_measured_mib"):
                np.testing.assert_allclose(run[key], row[key], rtol=1e-12, atol=1e-12)
            rows.append(dict(row, label=label, dimensions=shape, completed=1, planned=1,
                             order="Saved" if run["mode"] == "frozen" else "Automatic",
                             rss_gib=row["sampled_tree_rss_measured_mib"] / 1024,
                             pdf_s=run["export_s"]["pdf"], svg_s=run["export_s"]["svg"],
                             source=target.relative_to(ROOT).as_posix()))
    return pd.DataFrame(rows)


def source_hashes():
    paths = [SYNTHETIC, FETAL, FETAL_VERIFICATION, FETAL_PROTOCOL, ORDERING, RASTER, RASTER_MANIFEST, EXPORT / "results.json",
             EXPORT / "native_streaming" / "results.json", EXPORT / "native_svg_streaming" / "results.json",
             *(GUIDE / dataset / "ordering_benchmark.json" for dataset in DATASETS)]
    return {path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()).hexdigest() for path in paths}
