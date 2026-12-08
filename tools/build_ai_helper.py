"""Build the portable TileSig AI guide, live catalog and deterministic archive."""
from __future__ import annotations

import argparse
from dataclasses import fields
import html
from html.parser import HTMLParser
import hashlib
import importlib
import io
import inspect
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
import zipfile
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "ai/tilesig"
GALLERY = ROOT / "examples/book_gallery"
TEMPLATE = ROOT / "tools/ai_helper_templates/guide.md"
GUIDE = ROOT / "docs/book_gallery_en"
GUIDE_CHAPTERS = (
    "INTRODUCTION.md", "SINGLE_HEATMAP.md", "ANNOTATIONS.md", "COMPOSITION.md",
    "LEGENDS.md", "DECORATION.md", "EVENTS.md", "SETS.md", "INTEGRATIONS.md",
    "SUMMARY_PLOTS.md", "PROJECTED.md", "GENOME.md", "APPLICATIONS.md",
    "TECHNIQUES.md", "SIGNAL_HEATMAP.md", "DEV_ENVIRONMENTS.md",
)


class _GuideHeadings(HTMLParser):
    """Read the user's numbered headings and their actual page targets."""

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.chapter = None
        self.sections = []
        self.articles = []
        self.chapters = {}
        self.titles = {}
        self.ids = set()
        self.in_nav = False
        self.link = None
        self.heading = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        target = attrs.get("id")
        if target:
            self.ids.add(target)
        if tag == "nav":
            self.in_nav = True
        elif tag == "a" and self.in_nav:
            match = re.fullmatch(r"#chapter-(\d+)", attrs.get("href", ""))
            if match:
                self.link = [int(match[1]), []]
        if tag == "section":
            self.sections.append(self.chapter)
            match = re.fullmatch(r"chapter-(\d+)", target or "")
            if match:
                self.chapter = int(match[1])
                if self.chapter in self.chapters:
                    raise ValueError(f"The User Guide repeats Chapter {self.chapter}")
                self.chapters[self.chapter] = []
        elif tag == "article":
            self.articles.append(target)
        elif tag in ("h3", "h4", "h5", "h6") and self.chapter is not None:
            target = target or next((item for item in reversed(self.articles) if item), None)
            if target and not re.match(r"ch\d+-ref-", target):
                self.heading = [tag, self.chapter, target, []]

    def handle_data(self, data):
        if self.link:
            self.link[1].append(data)
        if self.heading:
            self.heading[3].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            number, parts = self.link
            title = " ".join("".join(parts).split())
            self.titles[number] = re.sub(r"^\d+\s+", "", title)
            self.link = None
        if tag == "nav":
            self.in_nav = False
        if self.heading and tag == self.heading[0]:
            kind, chapter, target, parts = self.heading
            label = " ".join("".join(parts).split())
            match = re.fullmatch(r"(\d+(?:\.\d+)+)\s+(.+)", label)
            if match and int(match[1].split(".")[0]) == chapter:
                self.chapters[chapter].append({"number": match[1], "title": match[2],
                                               "level": int(kind[1]), "html_target": "index.html#" + target})
            self.heading = None
        if tag == "article" and self.articles:
            self.articles.pop()
        if tag == "section":
            self.chapter = self.sections.pop() if self.sections else None


def _prose_lines(markdown):
    """Yield prose lines and fences separately, preserving runnable code verbatim."""
    fence = None
    for line in markdown.splitlines(keepends=True):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if fence is None:
                fence = marker[1][0]
            elif marker[1][0] == fence:
                fence = None
            yield line, False
        else:
            yield line, fence is None


def _portable_chapter(markdown, number, title, source):
    token = re.compile(r"(?P<literal>`[^`\n]*`)|(?P<image>!?)\[(?P<label>[^\]\n]*)\]"
                       r"\((?P<target><[^>\n]+>|[^)\n]+)\)")

    def replace(match):
        if match["literal"] is not None:
            return match[0]
        image, label, raw = (match[key] for key in ("image", "label", "target"))
        target = raw.strip().strip("<>")
        parsed = urlsplit(target)
        if not image and (parsed.scheme or parsed.netloc):
            return match[0]
        label = label or "Figure"
        kind = "Guide figure" if image else "Guide target"
        return f"{label} ({kind}: `{target}`)"

    lines = []
    for line, prose in _prose_lines(markdown):
        if prose:
            line = token.sub(replace, line)
        lines.append(line)
    return (f"> Bundled User Guide text: Chapter {number}, {title}. "
            f"Original: `{source}`; website target: `index.html#chapter-{number}`.\n> "
            "Guide-relative paths below refer to the complete User Guide download. "
            "Its figures, data, benchmark files and downloadable example scripts are not included here.\n\n"
            + "".join(lines).rstrip() + "\n")


def create_guide_reference(guide_dir=None):
    """Use the complete guide, or its verified portable reference in source releases."""
    guide = GUIDE if guide_dir is None else Path(guide_dir)
    if guide_dir is None and not guide.exists():
        return _bundled_guide_reference()
    index_path = guide / "index.html"
    if not index_path.is_file() or index_path.is_symlink():
        raise ValueError(f"The User Guide HTML is missing or not a regular file: {index_path}")
    parsed = _GuideHeadings(index_path.read_text(encoding="utf-8"))
    expected = set(range(1, len(GUIDE_CHAPTERS) + 1))
    if set(parsed.chapters) != expected or set(parsed.titles) != expected:
        raise ValueError("The User Guide needs all 16 chapter bodies and chapter navigation links")
    chapters = []
    payload = {}
    for number, source in enumerate(GUIDE_CHAPTERS, 1):
        path = guide / source
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"The User Guide text for Chapter {number} is missing: {source}")
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        sections = parsed.chapters[number]
        by_number = {item["number"]: item for item in sections}
        if not sections or len(by_number) != len(sections):
            raise ValueError(f"Chapter {number} needs unique numbered User Guide headings")
        for line, prose in _prose_lines(text):
            match = re.match(r"^#{2,6}\s+(\d+(?:\.\d+)+)\s+(.+?)\s*$", line) if prose else None
            if match:
                title = html.unescape(re.sub(r"[`*]", "", match[2]))
                title = " ".join(title.split())
                if match[1] not in by_number or by_number[match[1]]["title"] != title:
                    raise ValueError(f"User Guide HTML/text mismatch at {match[1]} in {source}; regenerate the guide first")
        chapter = {"number": number, "title": parsed.titles[number],
                   "html_target": f"index.html#chapter-{number}", "source_markdown": source,
                   "source_markdown_sha256": _sha(raw),
                   "bundled_markdown": f"references/chapters/chapter-{number:02}.md", "sections": sections}
        chapters.append(chapter)
        payload[chapter["bundled_markdown"]] = _portable_chapter(text, number, chapter["title"], source).encode("utf-8")
    reference = {"schema_version": 1, "guide_entrypoint": "index.html", "chapter_count": len(chapters),
                 "section_count": sum(len(chapter["sections"]) for chapter in chapters),
                 "guide_assets_included": False, "guide_example_scripts_included": False, "chapters": chapters}
    payload["references/user-guide.json"] = _json(reference)
    payload["references/user-guide.md"], standalone = _guide_maps(chapters)
    return payload, standalone


def _guide_maps(chapters):
    """Render both chapter maps identically for illustrated and portable inputs."""
    common = ["Name a chapter or exact section number, title, or `index.html#anchor` from the illustrated guide. "
              "With the full helper pack, read the matching bundled chapter text and verify calls against `api.json`. "
              "With this document alone, use the map to identify the section and request its text or example when needed. "
              "A section reference identifies a workflow; it does not give the assistant access to your browser or data.", "",
              "The complete User Guide contains the figures and downloadable scripts referenced by these texts. "
              "Supply the relevant figure or script when an exact visual example is required. "
              "Paths beginning `index.html`, `assets/` or `code/` are relative to that full guide, not this helper."]
    standalone = ["## User Guide chapter and section map", "", *common, "", "### Chapters", ""]
    linked = ["# TileSig User Guide chapter map", "", *common, "", "## Chapters", ""]
    for chapter in chapters:
        number, title = chapter["number"], chapter["title"]
        standalone.append(f"- [Chapter {number}: {title}](#user-guide-chapter-{number:02})")
        linked.append(f"- [{number}: {title}](chapters/chapter-{number:02}.md)")
    for chapter in chapters:
        number, title = chapter["number"], chapter["title"]
        standalone += ["", f'<a id="user-guide-chapter-{number:02}"></a>', "", f"### Chapter {number}: {title}", ""]
        linked += ["", f"## Chapter {number}: {title}", "", f"[Read the bundled chapter](chapters/chapter-{number:02}.md).", ""]
        for section in chapter["sections"]:
            item = f"- **{section['number']} {section['title']}** — `{section['html_target']}`"
            standalone.append(item)
            linked.append(item)
    return (("\n".join(linked).rstrip() + "\n").encode("utf-8"),
            "\n".join(standalone).rstrip() + "\n")


def _bundled_guide_reference():
    """Reuse exact manifested reference bytes when the website is not shipped."""
    manifest = json.loads(_read_source("manifest.json"))
    if (not isinstance(manifest, dict) or manifest.get("schema_version") != 1
            or not isinstance(manifest.get("files"), dict)):
        raise ValueError("Invalid AI helper manifest")
    reference_name = "references/user-guide.json"
    names = {reference_name, "references/user-guide.md"}
    names.update(f"references/chapters/chapter-{number:02}.md"
                 for number in range(1, len(GUIDE_CHAPTERS) + 1))
    payload = {}
    for name in sorted(names):
        record = manifest["files"].get(name)
        if (not isinstance(record, dict) or type(record.get("bytes")) is not int
                or record["bytes"] < 0 or not isinstance(record.get("sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", record["sha256"])):
            raise ValueError(f"Invalid AI helper manifest entry: {name}")
        data = _read_source(name)
        if len(data) != record["bytes"] or _sha(data) != record["sha256"]:
            raise ValueError(f"AI helper manifest mismatch: {name}")
        payload[name] = data
    reference = json.loads(payload[reference_name])
    chapters = reference.get("chapters")
    if (reference.get("schema_version") != 1 or reference.get("chapter_count") != len(GUIDE_CHAPTERS)
            or not isinstance(chapters, list) or len(chapters) != len(GUIDE_CHAPTERS)):
        raise ValueError("The bundled User Guide reference needs all 16 chapters")
    for number, (chapter, source) in enumerate(zip(chapters, GUIDE_CHAPTERS), 1):
        name = f"references/chapters/chapter-{number:02}.md"
        if (not isinstance(chapter, dict) or chapter.get("number") != number
                or chapter.get("source_markdown") != source or chapter.get("bundled_markdown") != name
                or not isinstance(chapter.get("sections"), list) or not chapter["sections"]):
            raise ValueError(f"Invalid bundled User Guide Chapter {number}")
    linked, standalone = _guide_maps(chapters)
    if payload["references/user-guide.md"] != linked:
        raise ValueError("The bundled User Guide chapter maps mismatch")
    return payload, standalone


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(data) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _modules(path: Path) -> dict[str, str]:
    return {p.relative_to(path).as_posix(): _sha(p.read_bytes())
            for p in sorted(path.rglob("*.py")) if "__pycache__" not in p.parts}


def _inventory():
    sys.path.insert(0, str(GALLERY))
    try:
        module = importlib.import_module("api_inventory")
    finally:
        sys.path.pop(0)
    if Path(module.__file__).resolve() != (GALLERY / "api_inventory.py").resolve():
        raise ValueError("A different api_inventory module is already loaded")
    return module


def create_catalog() -> dict:
    """Read current public contracts from the canonical reference generator."""
    import tilesig as ts

    module_root = Path(ts.__file__).resolve().parent
    modules = _modules(module_root)
    checkout = ROOT / "src/tilesig"
    if checkout.is_dir() and modules != _modules(checkout):
        raise ValueError("Imported TileSig differs from this checkout; install the current source before generating its AI helper")
    inventory = _inventory()
    groups = inventory.public_api()
    gaps = list(inventory.inventory_gaps(groups))
    if gaps:
        raise ValueError(f"The canonical API inventory has undocumented entries: {gaps[:5]}")
    entries = [entry for records in groups.values() for entry in records]
    expected = {*ts.__all__, "compare_heatmap.2"}
    if {entry["name"] for entry in entries} != expected:
        raise ValueError("The generated catalog does not match the installed public namespace")
    canonical = {id(getattr(ts, entry['name'])): entry['name']
                 for entry in entries if entry['alias'] is None}
    for entry in entries:
        value = getattr(ts, entry['name'])
        if entry['alias'] is None and inspect.isclass(value):
            entry['mro'] = [canonical[id(base)] for base in value.__mro__[1:]
                            if id(base) in canonical]
    defaults = ts.HeatmapConfig()
    contracts = inventory.config_contracts()
    configuration = [{"name": field.name, "type": str(field.type),
                      "default_repr": inventory.readable(getattr(defaults, field.name)),
                      "description": contracts.get(field.name, "")}
                     for field in fields(ts.HeatmapConfig)]
    if any(not row["description"] for row in configuration):
        raise ValueError("Configuration descriptions are incomplete")
    fingerprint = _sha(json.dumps(modules, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    return {"schema_version": 1,
            "package": {"name": "tilesig", "version": ts.__version__, "source_sha256": fingerprint,
                        "module_count": len(modules), "modules": modules},
            "counts": {"exports": len(set(ts.__all__)), "entries": len(entries),
                       "aliases": sum(bool(entry["alias"]) for entry in entries)},
            "groups": groups, "configuration": configuration}


def _relative(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError(f"Invalid relative helper path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or str(path) != name:
        raise ValueError(f"Invalid relative helper path: {name!r}")
    return path


def _read_source(name: str) -> bytes:
    path = SOURCES.joinpath(*_relative(name).parts)
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(SOURCES.resolve()):
        raise ValueError(f"Missing or nonregular AI helper source: {name}")
    return path.read_bytes()


def _payload(catalog: dict) -> dict[str, bytes]:
    payload = {name: _read_source(name) for name in
               ("SKILL.md", "agents/openai.yaml", "recipes.json", "scripts/tilesig_help.py")}
    recipes = json.loads(payload["recipes.json"])
    if recipes.get("schema_version") != 1 or not isinstance(recipes.get("recipes"), list) or not recipes["recipes"]:
        raise ValueError("recipes.json needs schema_version 1 and a nonempty recipe list")
    ids = set()
    paths = set()
    for recipe in recipes["recipes"]:
        recipe_id = recipe.get("id", "")
        if not isinstance(recipe_id, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", recipe_id) or recipe_id in ids:
            raise ValueError(f"Invalid or duplicate recipe identifier: {recipe_id!r}")
        ids.add(recipe_id)
        path = _relative(recipe.get("path"))
        if len(path.parts) != 2 or path.parts[0] != "recipes" or path.suffix != ".py" or str(path) in paths:
            raise ValueError(f"Invalid or repeated recipe script: {path}")
        paths.add(str(path))
        for field in ("requires", "outputs", "checks"):
            values = recipe.get(field)
            if not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values):
                raise ValueError(f"Recipe {recipe_id}: {field} must be a string list")
        if not recipe["outputs"] or not recipe["checks"] or not recipe.get("summary"):
            raise ValueError(f"Recipe {recipe_id} lacks outputs, checks or summary")
        for output in recipe["outputs"]:
            _relative(output)
        payload[str(path)] = _read_source(str(path))
    for path in sorted((SOURCES / "references").glob("*")):
        if path.suffix in (".md", ".json"):
            name = path.relative_to(SOURCES).as_posix()
            payload[name] = _read_source(name)
    chapter_payload, chapter_map = create_guide_reference()
    payload.update(chapter_payload)
    package = catalog["package"]
    compact = {key: package[key] for key in ("name", "version", "source_sha256", "module_count")}
    recipes['package'] = compact
    payload['recipes.json'] = _json(recipes)
    header = (f"# TileSig AI guide\n\n"
              f"> Target: `tilesig {package['version']}`. Runtime source SHA-256: "
              f"`{package['source_sha256']}` ({package['module_count']} Python modules).\n\n"
              "This guide describes an exact build. The optional local helper can compare it with the installed package.\n\n")
    payload["TILESIG_AI_GUIDE.md"] = (header + TEMPLATE.read_text(encoding="utf-8").strip()
                                      + "\n\n" + chapter_map).encode("utf-8")
    payload["api.json"] = _json(catalog)
    payload["LICENSE"] = (ROOT / "LICENSE").read_bytes()
    manifest = {"schema_version": 1, "package": compact,
                "files": {name: {"bytes": len(data), "sha256": _sha(data)}
                          for name, data in sorted(payload.items())}}
    payload["manifest.json"] = _json(manifest)
    return payload


def _archive(payload: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(payload.items()):
            entry = zipfile.ZipInfo("tilesig/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compresslevel=9)
    return buffer.getvalue()


def _write(path: Path, data: bytes, check: bool):
    if check:
        if not path.is_file() or path.read_bytes() != data:
            raise ValueError(f"stale or mismatched generated file: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _assert_managed_tree(root: Path, expected):
    """Refuse stale public payloads without removing any user's extra files."""
    if root.is_symlink():
        raise ValueError(f"Unexpected symlink for helper directory: {root}")
    if not root.exists():
        return
    actual = set()
    for path in root.rglob('*'):
        if '__pycache__' in path.parts or path.suffix in ('.pyc', '.pyo'):
            continue
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in helper payload: {path}")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    extra = actual - set(expected)
    if extra:
        raise ValueError(f"Unexpected unmanaged helper files in {root}: {', '.join(sorted(extra))}; move them outside the helper before building")


def verify_helper_tree(root) -> dict:
    """Check a distributed helper's exact file set and declared bytes, without imports."""
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    files = manifest.get('files')
    if manifest.get('schema_version') != 1 or not isinstance(files, dict) or not files:
        raise ValueError('Invalid AI helper manifest')
    _assert_managed_tree(root, {'manifest.json', *files})
    for name, record in files.items():
        path = root.joinpath(*_relative(name).parts)
        if (not isinstance(record, dict) or type(record.get('bytes')) is not int
                or record['bytes'] < 0 or not isinstance(record.get('sha256'), str)
                or not re.fullmatch(r'[a-f0-9]{64}', record['sha256'])):
            raise ValueError(f'Invalid AI helper manifest entry: {name}')
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f'Missing or nonregular AI helper file: {name}')
        data = path.read_bytes()
        if len(data) != record['bytes'] or _sha(data) != record['sha256']:
            raise ValueError(f'AI helper manifest mismatch: {name}')
    return manifest


def build_helper(output_dir=None, archive_path=None, site_dir=None, check=False) -> dict:
    """Build/check portable helper files and optionally publish a local site copy."""
    output = SOURCES if output_dir is None else Path(output_dir).resolve()
    if output != SOURCES and SOURCES.is_relative_to(output):
        raise ValueError("The output directory cannot contain the canonical helper sources")
    catalog = create_catalog()
    archive = (ROOT / f"releases/tilesig-ai-helper-{catalog['package']['version']}.zip"
               if archive_path is None else Path(archive_path).resolve())
    if archive.is_relative_to(output):
        raise ValueError("The archive must stay outside its own packet directory")
    payload = _payload(catalog)
    zip_data = _archive(payload)
    _assert_managed_tree(output, payload)
    if site_dir is not None:
        _assert_managed_tree(Path(site_dir).resolve() / 'ai', payload)
    for name, data in payload.items():
        _write(output / name, data, check)
    _write(archive, zip_data, check)
    _write(archive.with_name(archive.name + ".sha256"), f"{_sha(zip_data)}  {archive.name}\n".encode(), check)
    if output == SOURCES:
        _write(ROOT / "TILESIG_AI_GUIDE.md", payload["TILESIG_AI_GUIDE.md"], check)
    if site_dir is not None:
        site = Path(site_dir).resolve()
        for name, data in payload.items():
            _write(site / "ai" / name, data, check)
        _write(site / "tilesig-ai-helper.zip", zip_data, check)
        _write(site / "tilesig-ai-helper.zip.sha256", f"{_sha(zip_data)}  tilesig-ai-helper.zip\n".encode(), check)
        links = ["# TileSig", "", "> Python heatmaps with native PNG, SVG and PDF output.", "",
                 "## AI coding assistance", "",
                 "- [Standalone guide](ai/TILESIG_AI_GUIDE.md): Current build, workflows and complete examples.",
                 "- [Public API catalog](ai/api.json): Live signatures, parameters, aliases and configuration defaults.",
                 "- [Task recipes](ai/recipes.json): Complete local public-API clients and their checks.",
                 "- [Agent skill](ai/SKILL.md): Task routing and local lookup commands.",
                 "- [User Guide chapters](ai/references/user-guide.md): Chapter numbers, exact sections and bundled chapter texts.",
                 "- [Machine-readable chapter index](ai/references/user-guide.json): Current section titles and HTML targets."]
        if (site / "API_REFERENCE.md").is_file():
            links += ["", "## Full reference", "", "- [API reference](API_REFERENCE.md): Detailed public contracts."]
        _write(site / "llms.txt", ("\n".join(links) + "\n").encode(), check)
    return {"status": "checked" if check else "built", "package": catalog["package"]["version"],
            "source_sha256": catalog["package"]["source_sha256"], "entries": catalog["counts"]["entries"],
            "files": len(payload), "archive": str(archive), "bytes": len(zip_data), "sha256": _sha(zip_data)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--site-dir", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = build_helper(args.output_dir, args.archive, args.site_dir, args.check)
    except (ValueError, OSError, ImportError) as exc:
        print(f"AI helper build failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
