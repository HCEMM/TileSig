import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


CLI_SOURCE = Path(__file__).resolve().parents[1] / "ai/tilesig/scripts/tilesig_help.py"
RECIPE_CODE = "from pathlib import Path\nPath('recipe-executed').write_text('unexpected')\n"
MODULES = {
    "__init__.py": "__version__ = '1.2.3'\nprint('diagnostic from package import')\n",
    "core.py": "# Fixture source module\n",
    "nested/feature.py": "# Fixture nested source module\n",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def manifest_entry(path):
    content = path.read_bytes()
    return {"bytes": len(content), "sha256": sha256(content)}


@pytest.fixture
def helper_pack(tmp_path):
    root = tmp_path / "offline portable tilesig"
    script = root / "scripts/tilesig_help.py"
    script.parent.mkdir(parents=True)
    # The subprocess also provides the initial failure before the script exists.
    if CLI_SOURCE.is_file():
        shutil.copyfile(CLI_SOURCE, script)
    modules = {path: sha256(source.encode("utf-8")) for path, source in MODULES.items()}
    fingerprint = sha256(json.dumps(modules, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    package = {"name": "tilesig", "version": "1.2.3", "source_sha256": fingerprint, "module_count": 3}
    write_json(root / "api.json", {
        "schema_version": 1,
        "package": {**package, "modules": modules},
        "counts": {"exports": 5, "entries": 6, "aliases": 1},
        "groups": {"Heatmaps and composition": [
            {"name": "Heatmap", "alias": None, "signature": "(matrix)", "summary": "Draw a matrix heatmap.",
             "methods": {"save": {"signature": "(self, path)", "summary": "Save the image.",
                                  "doc": "Save the image.", "parameters": [["path", "Required", "", "Output path."]]}},
             "attributes": {"shape": ["Read-only property", "Matrix dimensions."]},
             "inherited_methods": {"draw": "Base"}, "inherited": {"Base": True, "ZPreferredMixin": True},
             "mro": ["ZPreferredMixin", "Base"]},
            {"name": "HeatmapAlias", "alias": "Heatmap", "signature": "", "summary": "Alias for Heatmap."},
            {"name": "Base", "alias": None, "signature": "()", "summary": "Base renderer.",
             "methods": {"draw": {"signature": "(self)", "summary": "Draw the heatmap.",
                                  "doc": "Draw the heatmap.", "parameters": []}},
             "attributes": {"shape": ["Read-only property", "Base matrix dimensions."],
                            "rasterized": ["Read-only property", "Generic raster status."],
                            "render_report": ["Runtime state", "Completed renderer state."]},
             "inherited_methods": {}, "inherited": {}},
            {"name": "ZPreferredMixin", "alias": None, "signature": "()", "summary": "Mixin renderer.",
             "attributes": {"rasterized": ["Property", "Current raster status."]}, "mro": []},
            {"name": "HeatmapConfig", "alias": None, "signature": "(row_cluster=True)",
             "summary": "Configure heatmaps.", "attributes": {"row_cluster": ["Configuration field", "Cluster the rows."]}},
            {"name": "compare_heatmap.2", "alias": None, "signature": "(plots)", "summary": "Compare heatmaps."},
        ]},
        "configuration": [
            {"name": "row_cluster", "type": "bool", "default_repr": "True", "description": "Cluster the rows."},
        ],
    })
    recipe = root / "recipes/sample.py"
    recipe.parent.mkdir()
    recipe.write_text(RECIPE_CODE, encoding="utf-8")
    write_json(root / "recipes.json", {
        "schema_version": 1,
        "package": package,
        "recipes": [{"id": "sample", "path": "recipes/sample.py", "summary": "Tiny recipe.",
                     "requires": [], "outputs": ["sample.png"], "checks": ["Confirm shape."]}],
    })
    paths = ["api.json", "recipes.json", "recipes/sample.py"]
    if script.is_file():
        paths.append("scripts/tilesig_help.py")
    write_json(root / "manifest.json", {
        "schema_version": 1,
        "package": package,
        "files": {path: manifest_entry(root / path) for path in paths},
    })
    return root


def run_cli(root, *args, pythonpath=None, json_response=True, exit_code=0):
    cwd = root.parent / "different current directory"
    cwd.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["PYTHONIOENCODING"] = "utf-8"
    if pythonpath is not None:
        env["PYTHONPATH"] = str(pythonpath)
    result = subprocess.run(
        [sys.executable, "-S", str(root / "scripts/tilesig_help.py"), *args],
        cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=15,
    )
    assert result.returncode == exit_code, result.stderr or result.stdout
    assert "Traceback" not in result.stderr
    return json.loads(result.stdout) if json_response else result.stdout


def test_lookup_resolves_alias_and_prefixed_dotted_root_names(helper_pack):
    result = run_cli(helper_pack, "--json", "lookup", "ts.HeatmapAlias")
    assert result["canonical_name"] == "Heatmap"
    assert result["record"]["signature"] == "(matrix)"
    assert result["package"]["version"] == "1.2.3"
    root_symbol = run_cli(helper_pack, "lookup", "tilesig.compare_heatmap.2", "--json")
    assert root_symbol["record"]["name"] == "compare_heatmap.2"


@pytest.mark.parametrize(("symbol", "canonical", "kind", "signature"), [
    ("HeatmapAlias.save", "Heatmap.save", "method", "(self, path)"),
    ("HeatmapAlias.draw", "Base.draw", "method", "(self)"),
    ("Heatmap.shape", "Heatmap.shape", "attribute", None),
    ("HeatmapConfig.row_cluster", "HeatmapConfig.row_cluster", "attribute", None),
])
def test_lookup_uses_documented_member_contracts(helper_pack, symbol, canonical, kind, signature):
    result = run_cli(helper_pack, "lookup", symbol, "--json")
    assert result["canonical_name"] == canonical
    assert result["kind"] == kind
    assert result["record"].get("signature") == signature
    if symbol == "HeatmapAlias.draw":
        assert result["inherited_from"] == "Base"
    if symbol == "Heatmap.shape":
        assert result["record"]["description"] == "Matrix dimensions."
    if symbol == "HeatmapConfig.row_cluster":
        assert result["configuration"]["default_repr"] == "True"


def test_lookup_and_search_find_inherited_attributes_in_mro_order(helper_pack):
    result = run_cli(helper_pack, "lookup", "HeatmapAlias.rasterized", "--json")
    assert result["canonical_name"] == "ZPreferredMixin.rasterized"
    assert result["inherited_from"] == "ZPreferredMixin"
    assert result["record"]["description"] == "Current raster status."
    assert result["kind"] == "attribute"
    assert "signature" not in result["record"]
    searched = run_cli(helper_pack, "search", "Heatmap.render_report", "--limit", "1", "--json")
    assert searched["results"][0]["canonical_name"] == "Base.render_report"
    alias_search = run_cli(helper_pack, "search", "HeatmapAlias.rasterized", "--json")
    assert alias_search["results"][0]["inherited_from"] == "ZPreferredMixin"


def test_inherited_attributes_support_legacy_inventory(helper_pack):
    path = helper_pack / "api.json"
    api = json.loads(path.read_text(encoding="utf-8"))
    api["groups"]["Heatmaps and composition"][0].pop("mro")
    write_json(path, api)
    result = run_cli(helper_pack, "lookup", "Heatmap.render_report", "--json")
    assert result["inherited_from"] == "Base"
    assert result["record"]["mode"] == "Runtime state"


def test_lookup_rejects_cyclic_ancestry(helper_pack):
    path = helper_pack / "api.json"
    api = json.loads(path.read_text(encoding="utf-8"))
    api["groups"]["Heatmaps and composition"][2]["mro"] = ["Heatmap"]
    write_json(path, api)
    result = run_cli(helper_pack, "lookup", "Heatmap.render_report", "--json", exit_code=1)
    assert "cyclic ancestry" in result["error"]


def test_lookup_reports_missing_symbol(helper_pack):
    result = run_cli(helper_pack, "lookup", "Heatmap.made_up", "--json", exit_code=1)
    assert result["ok"] is False
    assert "Heatmap.made_up" in result["error"]


def test_lookup_reports_cyclic_aliases(helper_pack):
    path = helper_pack / "api.json"
    api = json.loads(path.read_text(encoding="utf-8"))
    api["groups"]["Heatmaps and composition"][0]["alias"] = "HeatmapAlias"
    write_json(path, api)
    result = run_cli(helper_pack, "lookup", "HeatmapAlias", "--json", exit_code=1)
    assert "cyclic alias" in result["error"]


def test_lookup_rejects_malformed_method_parameters_in_human_mode(helper_pack):
    path = helper_pack / "api.json"
    api = json.loads(path.read_text(encoding="utf-8"))
    api["groups"]["Heatmaps and composition"][0]["methods"]["save"]["parameters"] = [["path"]]
    write_json(path, api)
    run_cli(helper_pack, "lookup", "Heatmap.save", json_response=False, exit_code=1)


def test_search_ranks_exact_name_and_honors_result_limit(helper_pack):
    result = run_cli(helper_pack, "search", "heatmap", "--limit", "1", "--json")
    assert result["total"] > 1
    assert [item["name"] for item in result["results"]] == ["Heatmap"]
    result = run_cli(helper_pack, "search", "save image", "--json")
    assert result["results"][0]["name"] == "Heatmap.save"
    assert run_cli(helper_pack, "search", "unfindable", "--json")["results"] == []


@pytest.mark.parametrize("args", [("lookup",), ("search", "x", "--limit", "500"), ("nonesuch",)])
def test_bad_usage_produces_json_and_exit_code_two(helper_pack, args):
    result = run_cli(helper_pack, "--json", *args, exit_code=2)
    assert result["ok"] is False
    assert result["error"]


def test_help_remains_json_in_machine_mode(helper_pack):
    assert "--limit" in run_cli(helper_pack, "search", "--help", "--json")["help"]


def test_recipe_lists_metadata_and_displays_source_without_running_it(helper_pack):
    listing = run_cli(helper_pack, "recipes", "--json")
    assert listing["recipes"][0]["requires"] == []
    result = run_cli(helper_pack, "recipe", "sample", "--json")
    assert result["recipe"]["outputs"] == ["sample.png"]
    assert result["code"] == RECIPE_CODE
    assert RECIPE_CODE in run_cli(helper_pack, "recipe", "sample", json_response=False)
    assert list(helper_pack.parent.rglob("recipe-executed")) == []


def test_recipe_rejects_a_path_outside_the_pack(helper_pack):
    outside = helper_pack.parent / "outside.py"
    outside.write_text("contents must stay outside\n", encoding="utf-8")
    path = helper_pack / "recipes.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    catalog["recipes"][0]["path"] = "../outside.py"
    write_json(path, catalog)
    result = run_cli(helper_pack, "recipe", "sample", "--json", exit_code=1)
    assert "unsafe" in result["error"].lower()
    assert "contents must stay outside" not in str(result)


def test_read_only_catalog_and_verify_work_without_loading_tilesig(helper_pack):
    package = helper_pack.parent / "tilesig.py"
    package.write_text("from pathlib import Path\nPath('unexpected-import').touch()\n", encoding="utf-8")
    assert run_cli(helper_pack, "lookup", "Base", "--json", pythonpath=package.parent)["ok"]
    verified = run_cli(helper_pack, "verify", "--json", pythonpath=package.parent)
    assert verified["verified"] is True
    assert verified["checked"] == 4
    assert list(helper_pack.parent.rglob("unexpected-import")) == []


@pytest.mark.parametrize("failure", ["same-size-tamper", "missing", "directory"])
def test_verify_reports_changed_missing_or_nonregular_files(helper_pack, failure):
    path = helper_pack / "recipes/sample.py"
    if failure == "same-size-tamper":
        path.write_text(RECIPE_CODE.replace("unexpected", "badcontent"), encoding="utf-8")
    else:
        path.unlink()
        if failure == "directory":
            path.mkdir()
    result = run_cli(helper_pack, "verify", "--json", exit_code=1)
    assert result["verified"] is False
    assert any(error["path"] == "recipes/sample.py" for error in result["errors"])
    if failure == "same-size-tamper":
        assert "sha256" in str(result["errors"]).lower()


def test_verify_rejects_path_escapes_and_malformed_file_entries(helper_pack):
    outside = helper_pack.parent / "outside.py"
    outside.write_text("outside\n", encoding="utf-8")
    path = helper_pack / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    escapes = ["../outside.py", "recipes/../../outside.py", "/outside.py", "recipes\\sample.py",
               "C:outside.py", "recipes/./sample.py", "recipes//sample.py", "manifest.json"]
    for name in escapes:
        manifest["files"][name] = manifest_entry(outside)
    invalid_entries = {
        "malformed.py": [],
        "negative.py": {"bytes": -1, "sha256": "a" * 64},
        "bad-digest.py": {"bytes": 0, "sha256": "invalid"},
    }
    manifest["files"].update(invalid_entries)
    write_json(path, manifest)
    result = run_cli(helper_pack, "verify", "--json", exit_code=1)
    assert set(escapes + list(invalid_entries)) == {error["path"] for error in result["errors"]}


def test_verify_rejects_an_in_pack_symlink_to_an_outside_file(helper_pack):
    outside = helper_pack.parent / "outside.py"
    outside.write_text(RECIPE_CODE, encoding="utf-8")
    recipe = helper_pack / "recipes/sample.py"
    recipe.unlink()
    try:
        recipe.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"File symlinks unavailable: {exc}")
    result = run_cli(helper_pack, "verify", "--json", exit_code=1)
    assert result["errors"][0]["path"] == "recipes/sample.py"
    assert "outside" in result["errors"][0]["error"].lower()


@pytest.mark.parametrize(("name", "content", "args"), [
    ("api.json", '[1, 2]', ("lookup", "Base")),
    ("recipes.json", '{"schema_version": 2}', ("recipes",)),
    ("recipes.json", '{"schema_version": 1, "recipes": [{"id": "sample", "path": "recipes/sample.py", '
                     '"summary": "Sample", "requires": [], "outputs": [], "checks": [], "value": 1e10000}]}',
     ("recipes",)),
    ("manifest.json", '{"schema_version": 1, "files": {}, "files": {}}', ("verify",)),
    ("manifest.json", '{broken', ("verify",)),
])
def test_malformed_catalogs_have_actionable_json_errors(helper_pack, name, content, args):
    (helper_pack / name).write_text(content, encoding="utf-8")
    result = run_cli(helper_pack, *args, "--json", exit_code=1)
    assert result["ok"] is False
    assert name in result["error"]


def test_doctor_matches_installed_version_and_fingerprint_without_caches(helper_pack):
    install_root = helper_pack.parent / "fixture site-packages"
    package = install_root / "tilesig"
    for name, source in MODULES.items():
        path = package / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.encode("utf-8"))
    cache_file = package / "__pycache__/ignored.py"
    cache_file.parent.mkdir()
    cache_file.write_text("# Ignore any Python file in __pycache__.\n", encoding="utf-8")
    match = run_cli(helper_pack, "doctor", "--json", pythonpath=install_root)
    assert match["status"] == "matched"
    assert match["installed"]["module_count"] == 3
    assert match["matches"] == {"version": True, "source_sha256": True}

    (package / "core.py").write_text("# A local repack of the same version.\n", encoding="utf-8")
    unmatched = run_cli(helper_pack, "doctor", "--json", pythonpath=install_root, exit_code=1)
    assert unmatched["status"] == "unmatched"
    assert unmatched["matches"] == {"version": True, "source_sha256": False}

    (package / "__init__.py").write_text("__version__ = '9.0'\n", encoding="utf-8")
    unmatched = run_cli(helper_pack, "doctor", "--json", pythonpath=install_root, exit_code=1)
    assert unmatched["installed"]["version"] == "9.0"
    assert unmatched["matches"]["version"] is False


def test_doctor_distinguishes_missing_package_and_failed_import(helper_pack):
    missing = run_cli(helper_pack, "doctor", "--json", exit_code=1)
    assert missing["status"] == "missing"
    package = helper_pack.parent / "tilesig.py"
    package.write_text("import missing_dependency_for_doctor_test\n", encoding="utf-8")
    failed = run_cli(helper_pack, "doctor", "--json", pythonpath=package.parent, exit_code=1)
    assert failed["status"] == "error"
    assert "missing_dependency_for_doctor_test" in failed["error"]
