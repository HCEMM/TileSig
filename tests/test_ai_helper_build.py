"""Live contract and portable-artifact checks for the AI support pack."""

from dataclasses import fields
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import zipfile

import pytest
import tilesig as ts


ROOT = Path(__file__).resolve().parents[1]


def builder():
    path = ROOT / "tools/build_ai_helper.py"
    assert path.is_file(), "The AI helper generator is missing"
    spec = importlib.util.spec_from_file_location("tilesig_ai_helper_builder", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_catalog_covers_actual_public_symbols_and_current_configuration():
    catalog = builder().create_catalog()
    records = [entry for group in catalog["groups"].values() for entry in group]
    assert {r["name"] for r in records} == {*ts.__all__, "compare_heatmap.2"}
    by_name = {r["name"]: r for r in records}
    for record in records:
        if record["alias"]:
            assert getattr(ts, record["name"]) is getattr(ts, record["alias"])
        elif callable(getattr(ts, record["name"])):
            assert record["signature"]
    config = {r["name"]: r for r in catalog["configuration"]}
    assert set(config) == {f.name for f in fields(ts.HeatmapConfig)}
    assert config["auto_dendrogram_max_items"]["default_repr"] == "100"
    assert config["row_dendrogram"]["default_repr"] == "'auto'"
    assert config["within_block_order"]["default_repr"] == "None"
    assert all(r["description"] for r in config.values())
    assert by_name["Heatmap"]["parameters"]


def test_catalog_build_identity_is_derived_from_actual_module_bytes():
    package = builder().create_catalog()["package"]
    path = Path(ts.__file__).parent
    actual = {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in path.rglob("*.py") if "__pycache__" not in p.parts}
    assert package["modules"] == actual
    expected = hashlib.sha256(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert package["source_sha256"] == expected
    assert package["version"] == ts.__version__ and package["name"] == "tilesig"
    assert package["module_count"] == len(actual)
    assert str(ROOT) not in json.dumps(builder().create_catalog())


def test_generated_packet_and_archive_are_deterministic_and_complete(tmp_path):
    module = builder()
    output, archive = tmp_path / "tilesig with spaces", tmp_path / "helper.zip"
    module.build_helper(output_dir=output, archive_path=archive)
    first = archive.read_bytes()
    module.build_helper(output_dir=output, archive_path=archive)
    assert archive.read_bytes() == first
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["schema_version"] == 1 and manifest["files"]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        expected = {"tilesig/" + name for name in manifest["files"]} | {"tilesig/manifest.json"}
        assert set(z.namelist()) == expected
        for name, record in manifest["files"].items():
            data = (output / name).read_bytes()
            assert record["bytes"] == len(data)
            assert record["sha256"] == hashlib.sha256(data).hexdigest()
            assert z.read("tilesig/" + name) == data
    assert {"SKILL.md", "api.json", "recipes.json", "TILESIG_AI_GUIDE.md", "scripts/tilesig_help.py", "LICENSE"} <= set(manifest["files"])
    assert (archive.with_name(archive.name + ".sha256")).is_file()


def test_check_detects_stale_generated_content_without_rewriting_it(tmp_path):
    module = builder()
    output, archive = tmp_path / "tilesig", tmp_path / "helper.zip"
    module.build_helper(output_dir=output, archive_path=archive)
    path = output / "api.json"
    path.write_text('{"schema_version": 0}\n')
    before = path.read_bytes()
    with pytest.raises(ValueError, match="stale|mismatch"):
        module.build_helper(output_dir=output, archive_path=archive, check=True)
    assert path.read_bytes() == before


def test_site_payload_has_local_ai_entry_points_and_separate_download(tmp_path):
    module = builder()
    output, archive, site = tmp_path / "pack", tmp_path / "helper.zip", tmp_path / "site"
    module.build_helper(output_dir=output, archive_path=archive, site_dir=site)
    assert (site / "ai/TILESIG_AI_GUIDE.md").read_bytes() == (output / "TILESIG_AI_GUIDE.md").read_bytes()
    assert (site / "tilesig-ai-helper.zip").read_bytes() == archive.read_bytes()
    assert "ai/TILESIG_AI_GUIDE.md" in (site / "llms.txt").read_text()
    assert "ai/api.json" in (site / "llms.txt").read_text()
    assert not (site / "ai/tilesig-ai-helper.zip").exists()


def test_archive_cannot_be_created_inside_its_own_packet(tmp_path):
    with pytest.raises(ValueError, match="archive.*outside|inside.*archive"):
        builder().build_helper(output_dir=tmp_path / "pack", archive_path=tmp_path / "pack/helper.zip")


def test_recipe_index_and_api_identify_the_same_build(tmp_path):
    output = tmp_path / "pack"
    builder().build_helper(output_dir=output, archive_path=tmp_path / "helper.zip")
    api = json.loads((output / "api.json").read_text())
    recipes = json.loads((output / "recipes.json").read_text())
    expected = {k: api["package"][k] for k in ("name", "version", "source_sha256", "module_count")}
    assert recipes["package"] == expected


@pytest.mark.skipif(os.name == "nt", reason="POSIX mode bits do not describe Windows ACLs")
def test_generated_public_documents_are_readable_by_a_static_web_server(tmp_path):
    output = tmp_path / "pack"
    archive = tmp_path / "helper.zip"
    builder().build_helper(output_dir=output, archive_path=archive)
    for path in [output / "TILESIG_AI_GUIDE.md", output / "api.json", archive]:
        assert path.stat().st_mode & stat.S_IROTH, f"Other users cannot read public output {path}"


def test_extra_retired_recipe_fails_freshness_check_and_is_preserved(tmp_path):
    module = builder()
    output, archive, site = tmp_path / "pack", tmp_path / "helper.zip", tmp_path / "site"
    module.build_helper(output_dir=output, archive_path=archive, site_dir=site)
    extra = site / "ai/recipes/retired_recipe.py"
    extra.write_text("# An old recipe that must not enter a public archive\n")
    with pytest.raises(ValueError, match="unexpected|unmanaged"):
        module.build_helper(output_dir=output, archive_path=archive, site_dir=site, check=True)
    assert extra.read_text().startswith("# An old recipe")


def test_published_tree_validator_rejects_a_changed_file(tmp_path):
    module = builder()
    output = tmp_path / "pack"
    module.build_helper(output_dir=output, archive_path=tmp_path / "helper.zip")
    module.verify_helper_tree(output)
    (output / "api.json").write_text('{}\n')
    with pytest.raises(ValueError, match="manifest mismatch"):
        module.verify_helper_tree(output)

