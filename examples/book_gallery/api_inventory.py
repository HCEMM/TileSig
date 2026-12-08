"""Gather the public TileSig API and the contracts shared by the guide."""
from __future__ import annotations

import ast
from dataclasses import fields, is_dataclass
from functools import lru_cache
import inspect
from pathlib import Path
import re

import tilesig as ts

from chapter_03_reference import CONTRACTS as annotation_contracts
from chapter_04_reference import CALLS as composition
from chapter_05_reference import CALLS as legends
from chapter_06_reference import CALLS as decoration
from chapter_07_reference import CALLS as events
from chapter_08_reference import CALLS as sets
from chapter_12_reference import CALLS as projected
from api_contracts import (
    DESCRIPTIONS, PARAMETERS, STATE, FORWARDED, PROTOCOLS, COMMON_METHODS,
    RESULTS, BOUNDARIES,
)


ROOT = Path(__file__).resolve().parents[2]
CALLS = {**composition, **legends, **decoration, **events, **sets, **projected}
GROUPS = {
    "Heatmaps and composition": "api renderer config compatibility object_ops options comparison prepared preparation_cache block_summary block_heatmap",
    "Annotations and axes": "annotation annotations_extra annotation_ops barplot grouped_textboxes axes",
    "Colour and legends": "style legends palettes",
    "Drawing and text": "decorations slice_drawing text_boxes text_layout graphics",
    "Clustering and dendrograms": "dendrograms algorithm_types algorithms algorithm_binding",
    "Events, sets and UpSet": "specialized sets interval_sets upset_annotations",
    "Distributions and projected 3D": "distribution_heatmaps",
    "Genomic and signal profiles": "genomic signal_heatmap",
    "Matrix sources and single-cell data": "h5ad matrix_source source_render single_cell dot_heatmap",
    "Numerical and matrix utilities": "helpers",
    "Export and version": "reproducibility bundle_io",
}
GROUP_BY_MODULE = {part: group for group, parts in GROUPS.items() for part in parts.split()}
GROUP_OVERRIDES = {
    "Heatmap3D": "Distributions and projected 3D",
    "bar3D": "Distributions and projected 3D",
    "bin_genome": "Genomic and signal profiles",
    "normalize_genomic_signals_to_bins": "Genomic and signal profiles",
}
ANNOTATION_MODULES = set(GROUPS["Annotations and axes"].split()) | {"text_boxes"}
PROTOCOL_MEMBERS = {"__call__", "__getitem__", "__len__", "__add__", "__or__", "__enter__", "__exit__"}


def group_for(name, obj):
    if name == "__version__":
        return "Export and version"
    return GROUP_OVERRIDES.get(name) or GROUP_BY_MODULE[obj.__module__.rsplit(".", 1)[-1]]


def readable(value):
    if type(value) is object:
        return "NATIVE_DEFAULT"
    if isinstance(value, type):
        return value.__qualname__
    if inspect.isfunction(value):
        return value.__name__
    return repr(value)


def signature(obj):
    return inspect.signature(obj, follow_wrapped=True)


def signature_text(sig):
    text = re.sub(r"<object object at 0x[0-9a-fA-F]+>", "NATIVE_DEFAULT", str(sig))
    return re.sub(r"<function ([^ ]+) at 0x[0-9a-fA-F]+>", r"\1", text)


@lru_cache(maxsize=1)
def config_contracts():
    entries = {}
    for line in (ROOT / "docs/SINGLE_HEATMAP_REFERENCE.md").read_text(encoding="utf-8").splitlines():
        match = re.match(r"\| `(\w+)` \| `.*?` \| (.*?) \|$", line)
        if match:
            entries[match[1]] = match[2]
    return entries


def doc_parameters(text):
    """Read parameter paragraphs and option bullets in existing docstrings."""
    found = {}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        matched = re.match(r"^-?\s*`{0,2}(\w+)`{0,2}\s*:\s*(.*)$", line)
        if matched is None:
            continue
        key, first = matched.groups()
        details = [first] if line.startswith(("-", " ")) else []
        for following in lines[i+1:]:
            if not following.startswith(" ") or not following.strip():
                break
            details.append(following.strip())
        if details:
            found[key] = " ".join(details)
    return found


@lru_cache(maxsize=None)
def assigned_fields(cls):
    """Find public state written by the defining class, including render results."""
    tree = ast.parse(inspect.getsource(cls))
    fields = {}
    for method in tree.body[0].body:
        if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(method):
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
                if isinstance(node.value, ast.Name) and node.value.id == "self" and not node.attr.startswith("_"):
                    fields.setdefault(node.attr, method.name)
    return fields


def source_doc(name, obj):
    doc = inspect.getdoc(obj) or ""
    if name == "HeatmapConfig":
        return doc.split("\n\n", 1)[0]
    # Dataclasses synthesize a signature as their docstring if no prose is present.
    if doc.startswith(obj.__name__ + "(") or doc.startswith(("Base class for all annotation", "Abstract method:")):
        return ""
    return doc


def describe(name, obj, doc):
    if name in DESCRIPTIONS:
        return DESCRIPTIONS[name]
    if name in CALLS:
        return CALLS[name][0]
    if name in PROTOCOLS:
        return PROTOCOLS[name]
    if "." in name and name.rsplit(".", 1)[1] in COMMON_METHODS:
        return COMMON_METHODS[name.rsplit(".", 1)[1]]
    if doc:
        return doc.split("\n\n", 1)[0].replace("\n", " ")
    return ""


def parameter_entries(name, obj, sig, doc):
    explicit = CALLS.get(name, ("", {}))[1]
    inline = doc_parameters(doc)
    module = getattr(obj, "__module__", "").rsplit(".", 1)[-1]
    owner = name.split(".", 1)[0]
    specific = PARAMETERS.get(owner, {}) | PARAMETERS.get(name, {})
    for p in sig.parameters.values():
        if p.name in {"self", "cls"}:
            continue
        contract = specific.get(p.name) or explicit.get(p.name) or inline.get(p.name)
        if contract is None and p.kind == p.VAR_KEYWORD:
            contract = FORWARDED.get(name)
            if not contract and inspect.isclass(obj):
                contract = next((FORWARDED[base.__name__] for base in obj.__mro__[1:]
                                 if base.__name__ in FORWARDED), None)
        if contract is None and owner == "HeatmapConfig":
            contract = config_contracts().get(p.name)
        if contract is None and module in ANNOTATION_MODULES and "." not in name:
            contract = annotation_contracts.get(p.name)
        if contract is None:
            contract = PARAMETERS["*"].get(p.name)
        default = "Required" if p.default is p.empty else readable(p.default)
        if p.kind in (p.VAR_KEYWORD, p.VAR_POSITIONAL):
            default = "Optional sequence" if p.kind == p.VAR_POSITIONAL else "Optional keywords"
        if p.annotation is not p.empty:
            annotation = p.annotation if isinstance(p.annotation, str) else inspect.formatannotation(p.annotation)
        else:
            annotation = ""
        yield p.name, default, annotation, contract or ""


def state_description(cls_name, field, value=None):
    if isinstance(value, property):
        doc = inspect.getdoc(value)
        if doc:
            return doc
    explicit = STATE.get(cls_name, {}).get(field) or STATE["*"].get(field)
    if explicit:
        return explicit
    cls = getattr(ts, cls_name)
    for owner in cls.__mro__:
        owner_name = owner.__name__
        override = PARAMETERS.get(owner_name, {}).get(field)
        if override:
            return override
        parameter = CALLS.get(owner_name, ("", {}))[1].get(field)
        if parameter:
            return parameter
    if cls.__module__.rsplit(".", 1)[-1] in ANNOTATION_MODULES:
        contract = annotation_contracts.get(field)
        if contract:
            return contract
    return config_contracts().get(field) or PARAMETERS["*"].get(field)


def public_api():
    names = dict.fromkeys([*ts.__all__, "compare_heatmap.2"])
    exported = {name: getattr(ts, name) for name in names}
    canonical = {}
    for name, obj in exported.items():
        canonical.setdefault(id(obj), name)
    groups = {group: [] for group in GROUPS}
    for name, obj in sorted(exported.items(), key=lambda item: item[0].casefold()):
        category = group_for(name, obj)
        target = canonical[id(obj)]
        record = {"name": name, "alias": target if target != name else None}
        if target != name:
            record.update(summary=f"Alias for {target}.", signature="")
        elif name == "__version__":
            record.update(summary=DESCRIPTIONS[name], signature="ts.__version__")
        elif callable(obj):
            doc = source_doc(name, obj)
            sig = signature(obj)
            summary = describe(name, obj, doc)
            record.update(summary=summary, doc=doc, signature=signature_text(sig),
                          boundary=BOUNDARIES.get(name),
                          parameters=list(parameter_entries(name, obj, sig, doc)))
            if inspect.isclass(obj):
                record.update(class_members(name, obj, canonical))
            if name in RESULTS:
                record["attributes"] = {
                    key: ("Result attribute", text) for key, text in RESULTS[name].items()
                }
        else:
            record.update(summary=DESCRIPTIONS[name], signature=f"ts.{name} = {readable(obj)}")
        groups[category].append(record)
    return {key: value for key, value in groups.items() if value}


def class_members(name, cls, canonical):
    methods, attributes, inherited = {}, {}, {}
    inherited_methods = {}
    covered = set()
    result = {"methods": methods, "attributes": attributes, "inherited": inherited,
              "inherited_methods": inherited_methods}
    for owner in cls.__mro__:
        if not owner.__module__.startswith("tilesig."):
            continue
        owner_name = canonical.get(id(owner))
        if owner is not cls and owner_name:
            inherited[owner_name] = True
            for key in vars(owner):
                label = f"{owner_name}.{key}"
                if key not in covered and (not key.startswith("_") or label in PROTOCOLS):
                    if callable(getattr(owner, key)):
                        inherited_methods[key] = owner_name
                    covered.add(key)
            continue
        for key, value in vars(owner).items():
            if key in covered or (key.startswith("_") and key not in PROTOCOL_MEMBERS):
                continue
            covered.add(key)
            if isinstance(value, property):
                attributes[key] = ("Read-only property" if value.fset is None else "Property",
                                   state_description(name, key, value) or "")
                continue
            method = getattr(owner, key)
            if not callable(method):
                continue
            full_name = f"{name}.{key}"
            if key in PROTOCOL_MEMBERS and full_name not in PROTOCOLS and full_name not in CALLS:
                continue
            doc = source_doc(full_name, method)
            sig = signature(method)
            methods[key] = {"signature": signature_text(sig), "summary": describe(full_name, method, doc),
                            "doc": doc, "parameters": list(parameter_entries(full_name, method, sig, doc))}
        for field, origin in assigned_fields(owner).items():
            if field in attributes:
                continue
            mode = "Instance attribute" if origin == "__init__" else "Runtime state"
            attributes[field] = (mode, state_description(name, field) or "")
    if is_dataclass(cls):
        mode = "Read-only field" if cls.__dataclass_params__.frozen else "Data field"
        for field in fields(cls):
            if not field.name.startswith("_"):
                attributes.setdefault(field.name, (mode, state_description(name, field.name) or ""))
    for field, desc in STATE.get(name, {}).items():
        attributes.setdefault(field, ("Instance attribute", desc))
    if name == "HeatmapConfig":
        for field, desc in config_contracts().items():
            attributes[field] = ("Configuration field", desc)
    return result


def inventory_gaps(groups):
    for records in groups.values():
        for record in records:
            name = record["name"]
            items = [(name, record), *((f"{name}.{key}", info) for key, info in record.get("methods", {}).items())]
            for label, info in items:
                if not info["summary"]:
                    yield label, "description"
                for param, _, _, text in info.get("parameters", []):
                    if not text:
                        yield label, param
            for key, (_, text) in record.get("attributes", {}).items():
                if not text:
                    yield name, "." + key
