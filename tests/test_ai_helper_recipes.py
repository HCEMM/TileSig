"""Run copied, standalone recipes and check the resulting scientific state."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image
import pytest


PACK = Path(__file__).resolve().parents[1] / "ai" / "tilesig"
EXPECTED = {
    "basic_numeric", "split_groups", "item_dendrograms", "fixed_summary",
    "annotations_composition", "bounded_sparse", "external_algorithm",
    "prepared_bundle", "backed_h5ad",
}


def read_index():
    path = PACK / "recipes.json"
    assert path.is_file(), "the standalone recipes catalog is required"
    return json.loads(path.read_text(encoding="utf-8"))


def test_catalog_lists_complete_standalone_recipes():
    index = read_index()
    assert index["schema_version"] == 1
    records = {item["id"]: item for item in index["recipes"]}
    assert len(index["recipes"]) == len(records)
    assert set(records) == EXPECTED
    for recipe_id, item in records.items():
        assert item["path"] == f"recipes/{recipe_id}.py"
        assert item["requires"] == (["h5ad"] if recipe_id == "backed_h5ad" else [])
        assert item["summary"] and item["checks"]
        assert "report.json" in item["outputs"]


def run_recipe(recipe_id, tmp_path):
    assert (PACK / "recipes" / f"{recipe_id}.py").is_file(), f"missing {recipe_id} recipe"
    item = next(item for item in read_index()["recipes"] if item["id"] == recipe_id)
    script = tmp_path / "standalone.py"
    shutil.copyfile(PACK / item["path"], script)
    output = tmp_path / "fresh output"
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MPLBACKEND": "Agg"}
    proc = subprocess.run(
        [sys.executable, str(script), str(output)], cwd=tmp_path, env=env,
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert set(item["outputs"]) == {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
    for name in item["outputs"]:
        path = output / name
        if path.suffix == ".png":
            with Image.open(path) as image:
                assert image.format == "PNG" and image.width > 30 and image.height > 30
                assert image.convert("RGB").getextrema() != ((255, 255),) * 3
        elif path.suffix == ".svg":
            assert ET.parse(path).getroot().tag.endswith("}svg")
        elif path.suffix == ".pdf":
            assert path.read_bytes().startswith(b"%PDF-") and path.stat().st_size > 1000
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["tilesig_version"]
    return report, output


def test_basic_numeric_keeps_named_axes_and_raw_value_scale(tmp_path):
    report, _ = run_recipe("basic_numeric", tmp_path)
    assert report["row_ids"] == ["gene-a", "gene-b", "gene-c"]
    assert report["column_ids"] == ["sample-1", "sample-2", "sample-3", "sample-4"]
    assert report["display_range"] == [0.0, 8.0]
    assert report["z_score"] is False


def test_manual_split_groups_follow_source_ids_and_draw_centered_leaves(tmp_path):
    report, _ = run_recipe("split_groups", tmp_path)
    assert report["row_ids"] == ["r2", "r4", "r0", "r1", "r3", "r5"]
    assert report["column_ids"] == ["c1", "c3", "c4", "c0", "c2"]
    assert report["row_labels"] == ["A", "A", "B", "C", "C", "C"]
    assert report["column_labels"] == ["X", "X", "X", "Y", "Y"]
    assert report["row_leaf_count"] == 3 and report["column_leaf_count"] == 2
    assert report["max_center_error_px"] < 0.05


def test_auto_item_policy_is_axis_specific_and_override_keeps_order(tmp_path):
    report, _ = run_recipe("item_dendrograms", tmp_path)
    assert report["shape"] == [101, 99]
    assert report["auto_modes"] == {"row": "none", "column": "items"}
    assert report["override_modes"] == {"row": "items", "column": "items"}
    assert report["row_order_unchanged"] and report["column_order_unchanged"]
    assert report["scientific_linkages_absent"]


def test_fixed_summary_changes_bins_but_not_whole_block(tmp_path):
    report, _ = run_recipe("fixed_summary", tmp_path)
    assert report["before"] == [[5.0], [6.0]]
    assert report["after"] == [[0.5], [10.5]]
    assert report["whole_block_before"] == report["whole_block_after"] == 5.5
    assert report["row_bounds"] == [[0, 2], [2, 4]]
    assert report["measured"] == [[2], [2]]


def test_composition_aligns_different_input_orders_and_rendered_annotation(tmp_path):
    report, _ = run_recipe("annotations_composition", tmp_path)
    assert report["left_source_ids"] == ["r1", "r2", "r3"]
    assert report["right_source_ids"] == ["r2", "r3", "r1"]
    assert report["display_ids"] == ["r3", "r1", "r2"]
    assert report["right_positions"] == [1, 2, 0]
    assert report["rendered_annotation_colors"] == ["#cb181d", "#2171b5", "#238b45"]


def test_bounded_sparse_exports_without_full_read_and_keeps_caller_owner(tmp_path):
    report, _ = run_recipe("bounded_sparse", tmp_path)
    assert report["render_path"] == "bounded source"
    assert 0 < report["max_read_cells"] <= report["block_cell_limit"] == 64
    assert report["blocked_full_read"]
    assert report["caller_read_after_render"] == 9.0 and report["caller_closed_on_exit"]
    assert report["leading_ids"] == ["feature-39", "observation-0"]


def test_external_binding_aligns_shuffled_algorithm_to_heatmap_source_ids(tmp_path):
    report, _ = run_recipe("external_algorithm", tmp_path)
    assert report["external_source_ids"] == ["r3", "r1", "r4", "r2"]
    assert report["aligned_source_ids"] == ["r1", "r2", "r3", "r4"]
    assert report["ordered_ids"] == report["display_ids"] == ["r4", "r2", "r3", "r1"]
    assert report["source_positions"] == [3, 1, 2, 0]
    assert report["ordered_labels"] == ["high", "high", "low", "low"]


def test_prepared_bundle_preserves_numeric_state_across_visual_views(tmp_path):
    report, output = run_recipe("prepared_bundle", tmp_path)
    assert report["data_included"] is False and report["integrity_verified"]
    assert report["automatic_reconstruction"] is False
    assert report["display_ids"] == ["g3", "g1", "g2"]
    assert report["scientific_override_rejected"] and report["views_share_numeric_storage"]
    assert report["visual_views_differ"]
    with zipfile.ZipFile(output / "reproduction.zip") as archive:
        order = json.loads(archive.read("panels/0000/order.json"))
        assert order["row"]["display_source_positions"] == [2, 0, 1]
        assert set(archive.namelist()) >= {"images/heatmap.png", "images/heatmap.pdf", "images/heatmap.svg"}
        assert not any(member.endswith(".npy") for member in archive.namelist())


@pytest.mark.skipif(importlib.util.find_spec("anndata") is None, reason="requires TileSig's h5ad extra")
def test_backed_h5ad_selects_and_transposes_ids_before_closing_owner(tmp_path):
    report, _ = run_recipe("backed_h5ad", tmp_path)
    assert report["shape"] == [2, 3]
    assert report["gene_ids"] == ["g3", "g0"]
    assert report["cell_ids"] == ["c4", "c1", "c3"]
    assert report["selected_values"] == [[19, 7, 15], [16, 4, 12]]
    assert report["owner_closed"] and report["read_after_close_rejected"]
