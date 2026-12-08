"""The portable helper can resolve a User Guide chapter without a web session."""

import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

import pytest


ROOT = Path(__file__).resolve().parents[1]


def builder():
    spec = importlib.util.spec_from_file_location("tilesig_chapter_builder", ROOT / "tools/build_ai_helper.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(module, guide=None):
    create = getattr(module, "create_guide_reference", None)
    assert callable(create), "The AI helper does not yet include User Guide chapter references"
    return create(guide)


def test_chapter_reference_resolves_current_numbers_and_preserves_guide_text():
    module = builder()
    files, standalone = reference(module)
    index = json.loads(files["references/user-guide.json"])
    assert index["schema_version"] == 1
    assert [chapter["number"] for chapter in index["chapters"]] == list(range(1, 17))
    assert index["section_count"] > 350
    page = ROOT / "docs/book_gallery_en/index.html"
    ids = set(re.findall(r'\bid="([^"]+)"', page.read_text())) if page.is_file() else None
    for chapter in index["chapters"]:
        if ids is not None:
            assert chapter["html_target"].split("#")[1] in ids
        assert chapter["bundled_markdown"] in files
        numbers = [item["number"] for item in chapter["sections"]]
        assert len(numbers) == len(set(numbers))
        assert numbers
        for section in chapter["sections"]:
            if ids is not None:
                assert section["html_target"].split("#")[1] in ids
            assert section["number"].startswith(str(chapter["number"]) + ".")
            assert section["number"] + " " + section["title"] in standalone
    chapters = {chapter["number"]: chapter for chapter in index["chapters"]}
    second = files[chapters[2]["bundled_markdown"]].decode()
    sixteenth = files[chapters[16]["bundled_markdown"]].decode()
    assert "Scale either axis and label the cells" in second
    assert "ts.Heatmap(" in second
    assert "PyCharm and RStudio plot panes and notebook inline display are outside this interval" in sixteenth
    assert "ide-structured-v1" in sixteenth
    for chapter in index["chapters"]:
        text = files[chapter["bundled_markdown"]].decode()
        for target in re.findall(r'!?\[[^\]\n]+\]\(([^)\n]+)\)', text):
            assert urlsplit(target).scheme or urlsplit(target).netloc, (chapter["number"], target)
    assert "index.html#development-16-4" in standalone
    assert "index.html#ch2-2-1-1-scale-either-axis-and-label-the-cells" in standalone


def write_minimal_guide(module, directory):
    """Keep HTML/text validation testable without distributing the website."""
    directory.mkdir()
    navigation, bodies = [], []
    for number, source in enumerate(module.GUIDE_CHAPTERS, 1):
        navigation.append(f'<a href="#chapter-{number}">{number} Guide chapter {number}</a>')
        bodies.append(f'<section id="chapter-{number}">'
                      f'<h3 id="section-{number}">{number}.1 Example section</h3></section>')
        (directory / source).write_text(f'# Guide chapter {number}\n\n## {number}.1 Example section\n')
    (directory / "index.html").write_text('<nav>' + ''.join(navigation) + '</nav>' + ''.join(bodies))
    return directory


def test_incomplete_or_stale_guide_cannot_silently_produce_a_partial_pack(tmp_path):
    module = builder()
    guide = write_minimal_guide(module, tmp_path / "guide")
    files, _ = reference(module, guide)
    index = json.loads(files["references/user-guide.json"])
    assert index["chapter_count"] == 16
    assert index["section_count"] == 16
    missing = guide / "SINGLE_HEATMAP.md"
    saved = missing.read_text()
    missing.unlink()
    with pytest.raises(ValueError, match="SINGLE_HEATMAP|chapter 2|Chapter 2"):
        reference(module, guide)
    missing.write_text(saved.replace("## 2.1 Example section", "## 2.999 Unknown section", 1))
    with pytest.raises(ValueError, match="2.999|stale|mismatch"):
        reference(module, guide)


def test_absent_default_guide_preserves_bundled_helper_and_archive_bytes(tmp_path, monkeypatch):
    module = builder()
    monkeypatch.setattr(module, "GUIDE", tmp_path / "absent-guide")
    files, standalone = reference(module)
    names = {"references/user-guide.json", "references/user-guide.md"}
    names.update(f"references/chapters/chapter-{number:02}.md" for number in range(1, 17))
    assert set(files) == names
    assert files == {name: (module.SOURCES / name).read_bytes() for name in names}
    current_guide = (module.SOURCES / "TILESIG_AI_GUIDE.md").read_text()
    heading = "## User Guide chapter and section map"
    assert standalone == heading + current_guide.split(heading, 1)[1]
    output, archive = tmp_path / "helper", tmp_path / "helper.zip"
    result = module.build_helper(output_dir=output, archive_path=archive)
    current_api = json.loads((module.SOURCES / "api.json").read_text())
    assert result["source_sha256"] == current_api["package"]["source_sha256"]
    for path in module.SOURCES.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo"):
            assert (output / path.relative_to(module.SOURCES)).read_bytes() == path.read_bytes()
    release = ROOT / f"releases/tilesig-ai-helper-{result['package']}.zip"
    assert archive.read_bytes() == release.read_bytes()


@pytest.mark.parametrize("name", ["SKILL.md", "recipes/basic_numeric.py"])
def test_absent_guide_allows_edited_helper_inputs_to_regenerate_manifest(tmp_path, monkeypatch, name):
    module = builder()
    sources = tmp_path / "helper-source"
    shutil.copytree(module.SOURCES, sources)
    monkeypatch.setattr(module, "SOURCES", sources)
    monkeypatch.setattr(module, "GUIDE", tmp_path / "absent-guide")
    changed = (sources / name).read_bytes() + b"\n# Updated helper source\n"
    (sources / name).write_bytes(changed)
    output = tmp_path / "helper-output"
    module.build_helper(output_dir=output, archive_path=tmp_path / "helper.zip")
    assert (output / name).read_bytes() == changed
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["files"][name] == {"bytes": len(changed), "sha256": hashlib.sha256(changed).hexdigest()}
    module.verify_helper_tree(output)


@pytest.mark.parametrize("name", ["references/user-guide.json", "references/user-guide.md",
                                  "references/chapters/chapter-16.md"])
def test_absent_guide_requires_manifest_verified_bundled_reference(tmp_path, monkeypatch, name):
    module = builder()
    sources = tmp_path / "helper-source"
    shutil.copytree(module.SOURCES, sources)
    monkeypatch.setattr(module, "SOURCES", sources)
    monkeypatch.setattr(module, "GUIDE", tmp_path / "absent-guide")
    (sources / name).write_bytes(b"corrupt bundled reference\n")
    with pytest.raises(ValueError, match="manifest mismatch"):
        reference(module)


def test_explicit_guide_never_falls_back_to_the_bundled_reference(tmp_path, monkeypatch):
    module = builder()
    monkeypatch.setattr(module, "GUIDE", tmp_path / "absent-default-guide")
    with pytest.raises(ValueError, match="User Guide HTML is missing"):
        reference(module, tmp_path / "absent-explicit-guide")
    guide = write_minimal_guide(module, tmp_path / "guide")
    (guide / "index.html").write_text('<nav></nav>')
    with pytest.raises(ValueError, match="all 16 chapter"):
        reference(module, guide)


def test_chapter_texts_are_manifested_and_detected_when_stale(tmp_path):
    module = builder()
    output, archive, site = tmp_path / "helper", tmp_path / "helper.zip", tmp_path / "site"
    module.build_helper(output_dir=output, archive_path=archive, site_dir=site)
    manifest = json.loads((output / "manifest.json").read_text())
    assert "references/user-guide.json" in manifest["files"], "The public pack still omits its chapter index"
    assert len(list((output / "references/chapters").glob("chapter-*.md"))) == 16
    assert "ai/references/user-guide.md" in (site / "llms.txt").read_text()
    module.build_helper(output_dir=output, archive_path=archive, site_dir=site, check=True)
    target = output / "references/chapters/chapter-03.md"
    target.write_text("outdated chapter\n")
    with pytest.raises(ValueError, match="stale|mismatch"):
        module.build_helper(output_dir=output, archive_path=archive, check=True)
    assert target.read_text() == "outdated chapter\n"


def test_portable_text_keeps_literal_code_and_converts_formatted_download_labels():
    module = builder()
    text = ('[Read `Heatmap` example](code/demo.py)\n'
            '`[literal syntax](keep.md)`\n\n'
            '```python\nexample = "[text](preserve.md)"\n```\n')
    portable = module._portable_chapter(text, 2, "Heatmaps", "SINGLE_HEATMAP.md")
    assert 'Read `Heatmap` example (Guide target: `code/demo.py`)' in portable
    assert '`[literal syntax](keep.md)`' in portable
    assert '```python\nexample = "[text](preserve.md)"\n```' in portable
