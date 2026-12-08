"""Validation and export contracts for the loaded-DataFrame benchmark report."""

import csv
import json
from xml.etree import ElementTree

import pytest
from PIL import Image

from benchmarks.ide_workflows import report


MIB = 1024**2


@pytest.fixture
def campaign():
    runs = []
    for repeat in range(7):
        for i, route in enumerate(("python", "rstudio", "jupyter")):
            baseline = (64 + 3 * i + repeat) * MIB
            increment = (500 if repeat == 0 else 10 + repeat * 2) * MIB
            runs.append({
                "route": route, "repeat": repeat, "warmup": repeat == 0, "status": "success",
                "elapsed_s": 999.0 if repeat == 0 else 1 + i / 10 + repeat / 100,
                "baseline_rss_bytes": baseline, "peak_rss_bytes": baseline + increment,
                "incremental_peak_rss_bytes": increment, "png_pixel_sha256": "a" * 64,
                "sampling_notes": {"fixture": True},
            })
    return {"schema_version": 1, "runs": runs, "data": {"kind": "test fixture"},
            "protocol": {"interval": "loaded DataFrame to PNG"},
            "environment": {"python": "test environment"}}


def test_six_technical_repeats_are_summarized_in_stable_display_order(campaign):
    campaign["runs"].reverse()
    result = report.summarize(campaign)
    assert [r["id"] for r in result["routes"]] == ["python", "rstudio", "jupyter"]
    assert [r["label"] for r in result["routes"]] == ["Python script", "Rscript + reticulate", "Jupyter kernel"]
    python = result["routes"][0]
    assert python["runs"] == 6
    assert python["seconds"] == pytest.approx({"median": 1.035, "min": 1.01, "max": 1.06})
    assert python["baseline_mib"] == {"median": 67.5, "min": 65, "max": 70}
    assert python["peak_mib"] == {"median": 84.5, "min": 77, "max": 92}
    assert python["increment_mib"] == {"median": 17, "min": 12, "max": 22}


@pytest.mark.parametrize(("field", "bad"), [
    ("status", "failed"), ("route", "desktop"), ("repeat", 1), ("repeat", True),
    ("elapsed_s", float("nan")), ("elapsed_s", False), ("elapsed_s", 0),
    ("baseline_rss_bytes", -1), ("peak_rss_bytes", 1), ("incremental_peak_rss_bytes", 1),
    ("png_pixel_sha256", "b" * 64), ("png_pixel_sha256", "short"), ("warmup", "False"),
])
def test_inconsistent_measurements_are_rejected(campaign, field, bad):
    campaign["runs"][-1][field] = bad
    with pytest.raises(ValueError):
        report.summarize(campaign)


@pytest.mark.parametrize("missing", [0, 10])
def test_missing_warmup_or_repeat_is_rejected(campaign, missing):
    del campaign["runs"][missing]
    with pytest.raises(ValueError):
        report.summarize(campaign)


@pytest.mark.parametrize("key", ("input_sha256", "row_order_sha256", "column_order_sha256", "runtime_source_sha256"))
def test_source_order_and_runtime_identities_must_match_when_recorded(campaign, key):
    for row in campaign["runs"]:
        row[key] = "c" * 64
    assert report.summarize(campaign)[key] == "c" * 64
    campaign["runs"][5][key] = "d" * 64
    with pytest.raises(ValueError, match=key):
        report.summarize(campaign)
    del campaign["runs"][5][key]
    with pytest.raises(ValueError, match=key):
        report.summarize(campaign)


def test_row_source_hash_must_agree_with_dataset_metadata(campaign):
    campaign["data"]["input_sha256"] = "c" * 64
    for row in campaign["runs"]:
        row["input_sha256"] = "d" * 64
    with pytest.raises(ValueError, match="input_sha256"):
        report.summarize(campaign)


def test_runtime_module_inventory_agrees_with_the_published_fingerprint(campaign):
    import hashlib

    modules = {"__init__.py": "c" * 64}
    digest = hashlib.sha256(json.dumps(modules, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    campaign["environment"].update(runtime_modules=modules, runtime_source_sha256=digest)
    for row in campaign["runs"]:
        row["runtime_source_sha256"] = digest
    assert report.summarize(campaign)["runtime_source_sha256"] == digest
    modules["__init__.py"] = "d" * 64
    with pytest.raises(ValueError, match="runtime_source_sha256"):
        report.summarize(campaign)


def test_cli_exports_all_rows_and_machine_readable_metadata(campaign, tmp_path):
    source = tmp_path / "results.json"
    source.write_text(json.dumps(campaign))
    output = tmp_path / "public"
    assert report.main(["--input", str(source), "--output", str(output)]) == 0
    with (output / "runs.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 21
    assert float(rows[0]["elapsed_s"]) == 999.0
    assert json.loads(rows[0]["sampling_notes"]) == {"fixture": True}
    assert json.loads((output / "protocol.json").read_text()) == campaign["protocol"]
    assert json.loads((output / "environment.json").read_text()) == campaign["environment"]
    assert json.loads((output / "summary.json").read_text()) == report.summarize(campaign)
    with Image.open(output / "benchmark.png") as image:
        image.verify()
        assert image.width >= 2000
    svg = ElementTree.parse(output / "benchmark.svg").getroot()
    labels = " ".join(svg.itertext())
    for label in ("Python script", "Rscript + reticulate", "Jupyter kernel", "MiB"):
        assert label in labels
    assert (output / "benchmark.pdf").read_bytes().startswith(b"%PDF")


def test_failed_input_leaves_existing_output_untouched(campaign, tmp_path):
    source = tmp_path / "results.json"
    source.write_text(json.dumps(campaign))
    output = tmp_path / "public"
    output.mkdir()
    marker = output / "summary.json"
    marker.write_text("previous report")
    del campaign["runs"][0]["status"]
    source.write_text(json.dumps(campaign))
    assert report.main(["--input", str(source), "--output", str(output)]) != 0
    assert marker.read_text() == "previous report"
    assert list(output.iterdir()) == [marker]


def test_duplicate_measurement_key_is_rejected_before_export(campaign, tmp_path):
    source = tmp_path / "results.json"
    source.write_text(json.dumps(campaign).replace('"status": "success"', '"status": "failed", "status": "success"', 1))
    output = tmp_path / "public"
    assert report.main(["--input", str(source), "--output", str(output)]) != 0
    assert not output.exists()
