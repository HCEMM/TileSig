#!/usr/bin/env python3
"""Read the offline TileSig support pack using Python's standard library."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from functools import partial
from graphlib import CycleError, TopologicalSorter
import hashlib
from importlib import import_module
import json
import math
from pathlib import Path
import re
import sys


PACK_ROOT = Path(__file__).resolve().parent.parent
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


class PackError(ValueError):
    """The requested information is missing or malformed."""


class UsageError(ValueError):
    """The command or its arguments are invalid."""


def path_parts(relative):
    parts = relative.split("/")
    if any(part in ("", ".", "..") for part in parts) or any(c in relative for c in "\\:\0"):
        raise PackError(f"Unsafe pack path {relative!r}")
    return parts


def pack_file(relative):
    parts = path_parts(relative)
    try:
        path = PACK_ROOT.joinpath(*parts).resolve()
        if not path.is_relative_to(PACK_ROOT):
            raise PackError(f"Pack path {relative!r} resolves outside the pack")
        if not path.exists():
            raise PackError(f"Missing pack file {relative!r}")
        if not path.is_file():
            raise PackError(f"Pack path {relative!r} is not a regular file")
    except (OSError, RuntimeError) as exc:
        raise PackError(f"Cannot access pack path {relative!r}: {exc}") from exc
    return path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PackError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def invalid_constant(constant):
    raise PackError(f"invalid JSON constant {constant!r}")


def finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise PackError(f"JSON number {value!r} is outside the supported range")
    return number


def read_catalog(filename):
    try:
        data = json.loads(pack_file(filename).read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object, parse_constant=invalid_constant,
                          parse_float=finite_float)
        if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise PackError("expected a JSON object with schema_version 1")
    except (ValueError, OSError, RecursionError) as exc:
        raise PackError(f"{filename}: {exc}") from exc
    return data


def is_sha256(value):
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def package_identity(data, filename):
    package = data.get("package")
    if (not isinstance(package, dict) or package.get("name") != "tilesig"
            or not isinstance(package.get("version"), str) or not package["version"]
            or not is_sha256(package.get("source_sha256"))
            or type(package.get("module_count")) is not int or package["module_count"] < 1):
        raise PackError(f"{filename}: invalid TileSig package identity")
    return {key: package[key] for key in ("name", "version", "source_sha256", "module_count")}


def source_digest(modules):
    canonical = json.dumps(modules, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def api_package(api):
    identity = package_identity(api, "api.json")
    modules = api["package"].get("modules")
    if (not isinstance(modules, dict) or len(modules) != identity["module_count"]
            or not all(name.endswith(".py") and is_sha256(digest) for name, digest in modules.items())
            or source_digest(modules) != identity["source_sha256"]):
        raise PackError("api.json: invalid package module inventory or source fingerprint")
    return identity


def strip_prefix(symbol):
    return symbol.removeprefix("tilesig.") if symbol.startswith("tilesig.") else symbol.removeprefix("ts.")


def validate_details(record, label):
    parameters = record.get("parameters", [])
    if not isinstance(parameters, list) or any(
        not isinstance(item, list) or len(item) != 4 or not all(isinstance(value, str) for value in item)
        for item in parameters
    ):
        raise PackError(f"api.json: invalid parameters for {label!r}")
    if record.get("boundary") is not None and not isinstance(record["boundary"], str):
        raise PackError(f"api.json: invalid behavior notes for {label!r}")


class ApiCatalog:
    def __init__(self):
        data = read_catalog("api.json")
        self.package = api_package(data)
        self.records = {}
        self.groups = {}
        self.configuration = {}
        groups = data.get("groups")
        configuration = data.get("configuration")
        if not isinstance(groups, dict) or not isinstance(configuration, list):
            raise PackError("api.json: expected API groups and configuration fields")
        for group, records in groups.items():
            if not isinstance(records, list):
                raise PackError(f"api.json: invalid group {group!r}")
            for record in records:
                self.add_record(group, record)
        self.ancestry = self.class_ancestry()
        for field in configuration:
            if not isinstance(field, dict) or not all(isinstance(field.get(key), str) for key in
                                                       ("name", "type", "default_repr", "description")):
                raise PackError("api.json: invalid configuration field")
            self.configuration[field["name"]] = field

    def add_record(self, group, record):
        if (not isinstance(record, dict) or not all(isinstance(record.get(key), str)
                                                    for key in ("name", "summary", "signature"))
                or record.get("alias") is not None and not isinstance(record["alias"], str)):
            raise PackError(f"api.json: invalid entry in group {group!r}")
        name = record["name"]
        if not name or name in self.records:
            raise PackError(f"api.json: empty or duplicate symbol {name!r}")
        validate_details(record, name)
        for key in ("methods", "attributes", "inherited_methods"):
            if not isinstance(record.get(key, {}), dict):
                raise PackError(f"api.json: invalid {key} for {name!r}")
        self.records[name] = record
        self.groups[name] = group

    def root_name(self, name):
        visited = set()
        while name in self.records and name not in visited:
            alias = self.records[name].get("alias")
            if alias is None:
                return name
            visited.add(name)
            name = alias
        raise PackError(f"api.json: missing or cyclic alias target {name!r}")

    def class_ancestry(self):
        ancestry = {}
        for name, record in self.records.items():
            if record.get("alias") is not None:
                continue
            if "mro" in record:
                bases = record["mro"]
            else:
                inherited = record.get("inherited", {})
                bases = list(inherited) if isinstance(inherited, dict) else None
            if not isinstance(bases, list) or not all(isinstance(base, str) for base in bases):
                raise PackError(f"api.json: invalid class ancestry for {name!r}")
            canonical = tuple(self.root_name(base) for base in bases)
            if len(canonical) != len(set(canonical)):
                raise PackError(f"api.json: duplicate class ancestry for {name!r}")
            ancestry[name] = canonical
        try:
            TopologicalSorter(ancestry).prepare()
        except CycleError as exc:
            raise PackError(f"api.json: cyclic ancestry involving {', '.join(exc.args[1])}") from exc
        return ancestry

    def method(self, owner, name):
        if name not in self.records[owner].get("methods", {}) and name not in self.records[owner].get("inherited_methods", {}):
            return None, None
        requested = f"{owner}.{name}"
        visited = set()
        while owner not in visited:
            visited.add(owner)
            parent = self.records[owner]
            if name in parent.get("methods", {}):
                method = parent["methods"][name]
                if not isinstance(method, dict) or not all(isinstance(method.get(key), str)
                                                           for key in ("signature", "summary")):
                    raise PackError(f"api.json: invalid method {owner}.{name}")
                validate_details(method, f"{owner}.{name}")
                return owner, method
            base = parent.get("inherited_methods", {}).get(name)
            if base is None:
                break
            if not isinstance(base, str):
                raise PackError(f"api.json: invalid inherited method owner for {owner}.{name}")
            owner = self.root_name(base)
        raise PackError(f"api.json: missing or cyclic inherited method for {requested}")

    def lookup(self, symbol):
        name = strip_prefix(symbol)
        if name in self.records:
            canonical = self.root_name(name)
            return {"symbol": symbol, "canonical_name": canonical, "kind": "symbol",
                    "group": self.groups[canonical], "record": self.records[canonical]}

        parent, _, member = name.rpartition(".")
        if parent not in self.records:
            raise PackError(f"Unknown API symbol {symbol!r}")
        owner = self.root_name(parent)
        symbol_data = {"symbol": symbol, "group": self.groups[owner], "owner": owner}
        record = self.records[owner]
        direct_attribute = member in record.get("attributes", {})
        defining, method = (None, None) if direct_attribute else self.method(owner, member)
        if defining is not None:
            symbol_data.update(canonical_name=f"{defining}.{member}", kind="method", record=method)
            if defining != owner:
                symbol_data["inherited_from"] = defining
            return symbol_data

        defining = next((base for base in (owner, *self.ancestry[owner])
                         if member in self.records[base].get("attributes", {})), None)
        if defining is None:
            raise PackError(f"Unknown API symbol {symbol!r}")
        info = self.records[defining]["attributes"][member]
        if not isinstance(info, list) or len(info) != 2 or not all(isinstance(item, str) for item in info):
            raise PackError(f"api.json: invalid attribute {defining}.{member}")
        symbol_data.update(canonical_name=f"{defining}.{member}", kind="attribute",
                           record={"name": member, "mode": info[0], "description": info[1]})
        if defining != owner:
            symbol_data["inherited_from"] = defining
        if defining == "HeatmapConfig" and member in self.configuration:
            symbol_data["configuration"] = self.configuration[member]
        return symbol_data

    def search_entries(self):
        for name, record in self.records.items():
            root = self.lookup(name)
            yield name, root, record["summary"]
            canonical = root["canonical_name"]
            definition = root["record"]
            methods = definition.get("methods", {}).keys() | definition.get("inherited_methods", {}).keys()
            attributes = {member for owner in (canonical, *self.ancestry[canonical])
                          for member in self.records[owner].get("attributes", {})}
            for member in methods | attributes:
                full_name = f"{name}.{member}"
                match = self.lookup(full_name)
                info = match["record"]
                yield full_name, match, info.get("summary", info.get("description", ""))


def lookup_command(args):
    catalog = ApiCatalog()
    return {"ok": True, "package": catalog.package, **catalog.lookup(args.symbol.strip())}


def search_command(args):
    tokens = strip_prefix(args.query.strip()).casefold().split()
    if not tokens:
        raise UsageError("search query must not be empty")
    catalog = ApiCatalog()
    query = " ".join(tokens)
    matches = []
    for name, match, summary in catalog.search_entries():
        folded = name.casefold()
        searchable = f"{name} {summary} {match['group']}".casefold()
        if not all(token in searchable for token in tokens):
            continue
        rank = (folded != query, not folded.startswith(query), query not in folded, folded)
        entry = {key: match[key] for key in ("canonical_name", "kind", "group")}
        if "inherited_from" in match:
            entry["inherited_from"] = match["inherited_from"]
        matches.append((rank, {"name": name, "summary": summary, **entry}))
    matches.sort(key=lambda match: match[0])
    return {"ok": True, "package": catalog.package, "query": args.query, "total": len(matches),
            "results": [match[1] for match in matches[:args.limit]]}


def recipe_index():
    catalog = read_catalog("recipes.json")
    records = catalog.get("recipes")
    if not isinstance(records, list):
        raise PackError("recipes.json: expected a recipe list")
    recipes = {}
    for record in records:
        if (not isinstance(record, dict) or not all(isinstance(record.get(key), str) and record[key]
                                                   for key in ("id", "path", "summary"))
                or not all(isinstance(values, list) and all(isinstance(item, str) for item in values)
                           for values in (record.get(key) for key in ("requires", "outputs", "checks")))):
            raise PackError("recipes.json: invalid recipe record")
        if record["id"] in recipes:
            raise PackError(f"recipes.json: duplicate recipe ID {record['id']!r}")
        path_parts(record["path"])
        recipes[record["id"]] = record
    identity = {"package": package_identity(catalog, "recipes.json")} if "package" in catalog else {}
    return recipes, identity


def recipes_command(_args):
    recipes, identity = recipe_index()
    return {"ok": True, **identity, "recipes": list(recipes.values())}


def recipe_command(args):
    recipes, identity = recipe_index()
    if args.recipe_id not in recipes:
        raise PackError(f"Unknown recipe ID {args.recipe_id!r}")
    recipe = recipes[args.recipe_id]
    path = pack_file(recipe["path"])
    try:
        with path.open(encoding="utf-8", newline="") as source:
            code = source.read()
    except (OSError, UnicodeError) as exc:
        raise PackError(f"Cannot read recipe {args.recipe_id!r}: {exc}") from exc
    return {"ok": True, **identity, "recipe": recipe, "code": code}


def file_digest(path):
    size = 0
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(partial(stream.read, 1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.hexdigest()


def verify_command(_args):
    manifest = read_catalog("manifest.json")
    identity = package_identity(manifest, "manifest.json")
    entries = manifest.get("files")
    if not isinstance(entries, dict) or not entries:
        raise PackError("manifest.json: expected a nonempty file inventory")
    errors = []
    checked = 0
    for relative, record in entries.items():
        try:
            if relative == "manifest.json":
                raise PackError("The manifest must exclude itself")
            if (not isinstance(record, dict) or type(record.get("bytes")) is not int
                    or record["bytes"] < 0 or not is_sha256(record.get("sha256"))):
                raise PackError("Expected nonnegative integer bytes and a SHA256 digest")
            size, digest = file_digest(pack_file(relative))
            checked += 1
            if size != record["bytes"] or digest != record["sha256"]:
                problems = []
                if size != record["bytes"]:
                    problems.append(f"expected {record['bytes']} bytes, found {size}")
                if digest != record["sha256"]:
                    problems.append("SHA256 mismatch")
                raise PackError(", ".join(problems))
        except (PackError, OSError) as exc:
            errors.append({"path": relative, "error": str(exc)})
    verified = not errors
    return {"ok": verified, "verified": verified, "checked": checked, "package": identity, "errors": errors}


def installed_identity():
    old_setting = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        # A package diagnostic printed during import should never pollute JSON stdout.
        with redirect_stdout(sys.stderr):
            tilesig = import_module("tilesig")
    finally:
        sys.dont_write_bytecode = old_setting
    filename = getattr(tilesig, "__file__", None)
    version = getattr(tilesig, "__version__", None)
    if not filename or not isinstance(version, str) or not version or not hasattr(tilesig, "__path__"):
        raise PackError("The imported tilesig package has no readable Python source or version")
    root = Path(filename).resolve().parent
    modules = {}
    for path in root.rglob("*.py"):
        relative = path.relative_to(root)
        if "__pycache__" not in relative.parts and path.is_file():
            modules[relative.as_posix()] = file_digest(path)[1]
    if not modules:
        raise PackError("The imported tilesig package has no readable Python source modules")
    return {"name": "tilesig", "version": version, "source_sha256": source_digest(modules),
            "module_count": len(modules)}


def doctor_command(_args):
    expected = api_package(read_catalog("api.json"))
    try:
        installed = installed_identity()
    except ModuleNotFoundError as exc:
        status = "missing" if exc.name == "tilesig" else "error"
        return {"ok": False, "status": status, "expected": expected, "error": str(exc)}
    except (Exception, SystemExit) as exc:
        return {"ok": False, "status": "error", "expected": expected,
                "error": f"Could not inspect tilesig: {exc}"}
    matches = {key: expected[key] == installed[key] for key in ("version", "source_sha256")}
    matched = all(matches.values())
    return {"ok": matched, "status": "matched" if matched else "unmatched", "expected": expected,
            "installed": installed, "matches": matches}


class HelpParser(argparse.ArgumentParser):
    def __init__(self, *args, json_output=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.json_output = json_output

    def error(self, message):
        raise UsageError(message)

    def print_help(self, file=None):
        if self.json_output:
            print(json.dumps({"ok": True, "help": self.format_help()}), file=file)
        else:
            super().print_help(file)


def result_limit(value):
    try:
        requested = int(value)
    except ValueError:
        requested = 0
    if not 1 <= requested <= 50:
        raise argparse.ArgumentTypeError("limit must be an integer from 1 to 50")
    return requested


def command_parser(json_output):
    parser_class = partial(HelpParser, json_output=json_output, allow_abbrev=False)
    parser = parser_class(description=__doc__)
    parser.add_argument("--json", action="store_true", help="write machine-readable JSON")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=parser_class)
    for name, handler, description in (
        ("lookup", lookup_command, "look up a documented API symbol or member"),
        ("search", search_command, "search the API inventory"),
        ("recipes", recipes_command, "list recipes and their metadata"),
        ("recipe", recipe_command, "display a recipe's source and metadata"),
        ("verify", verify_command, "check file integrity against the pack manifest"),
        ("doctor", doctor_command, "compare the installed TileSig build with the pack"),
    ):
        command = commands.add_parser(name, help=description, description=description)
        command.set_defaults(handler=handler)
        command.add_argument("--json", action="store_true", help="write machine-readable JSON")
        if name == "lookup":
            command.add_argument("symbol", metavar="SYMBOL")
        if name == "search":
            command.add_argument("query", metavar="QUERY")
            command.add_argument("--limit", type=result_limit, default=10, help="maximum results (1–50, default 10)")
        if name == "recipe":
            command.add_argument("recipe_id", metavar="ID")
    return parser


def human_lookup(result):
    record = result["record"]
    name = result["canonical_name"]
    if result["kind"] == "attribute":
        lines = [f"{name} ({record['mode']})", record["description"]]
        if "configuration" in result:
            field = result["configuration"]
            lines.append(f"Default {field['default_repr']} ({field['type']})")
        return "\n".join(lines)
    signature = record.get("signature", "")
    lines = [f"{name}{signature}" if signature.startswith("(") else signature or name]
    for value in (record.get("summary"), record.get("boundary")):
        if value:
            lines.append(value)
    for parameter, default, annotation, description in record.get("parameters", []):
        lines.append(f"  {parameter} ({', '.join(filter(None, (annotation, default)))})  {description}")
    methods = sorted(record.get("methods", {}).keys() | record.get("inherited_methods", {}).keys())
    attributes = sorted(record.get("attributes", {}))
    if methods:
        lines.append("Methods  " + ", ".join(methods))
    if attributes:
        lines.append("Attributes  " + ", ".join(attributes))
    return "\n".join(lines)


def human_recipe(recipe):
    lines = [f"{recipe['id']}  {recipe['summary']}", f"Source  {recipe['path']}"]
    for key in ("requires", "outputs", "checks"):
        if recipe[key]:
            lines.extend([key.capitalize(), *(f"  {item}" for item in recipe[key])])
    return "\n".join(lines)


def human_output(command, result):
    if "error" in result:
        return f"{result.get('status', 'Error').capitalize()}  {result['error']}"
    if command == "lookup":
        return human_lookup(result)
    if command == "search":
        lines = [f"{item['name']}  {item['summary']}" for item in result["results"]]
        return "\n".join([f"{result['total']} matching API entries", *lines])
    if command == "recipes":
        return "\n\n".join(map(human_recipe, result["recipes"])) or "No recipes found."
    if command == "recipe":
        return f"{human_recipe(result['recipe'])}\n\n{result['code']}"
    if command == "verify":
        status = "Verified" if result["verified"] else "Verification failed"
        issues = [f"  {item['path']}  {item['error']}" for item in result["errors"]]
        return "\n".join([f"{status} ({result['checked']} manifest files checked)", *issues])
    expected, installed = result["expected"], result["installed"]
    return "\n".join([f"TileSig build {result['status']}.",
                      f"  Pack       {expected['version']}  {expected['source_sha256']}",
                      f"  Installed  {installed['version']}  {installed['source_sha256']}"])


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    option_args = argv[:argv.index("--")] if "--" in argv else argv
    json_output = "--json" in option_args
    parser = command_parser(json_output)
    command = None
    try:
        args = parser.parse_args(argv)
        command = args.command
        result = args.handler(args)
        exit_code = 0 if result["ok"] else 1
    except UsageError as exc:
        result = {"ok": False, "error": str(exc)}
        exit_code = 2
    except PackError as exc:
        result = {"ok": False, "error": str(exc)}
        if command == "doctor":
            result["status"] = "error"
        if command == "verify":
            result.update(verified=False, checked=0, errors=[])
        exit_code = 1
    if json_output:
        print(json.dumps(result, allow_nan=False))
    elif exit_code == 2:
        parser.print_usage(sys.stderr)
        print(human_output(command, result), file=sys.stderr)
    else:
        output = human_output(command, result)
        print(output, end="" if output.endswith("\n") else "\n", file=sys.stderr if exit_code else sys.stdout)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
