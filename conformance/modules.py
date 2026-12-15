#!/usr/bin/env python3
"""Structure check of proposal 1001: compares a generated app's modules.json with the module map.

Usage:
  modules.py check <app-dir | modules.json> [--mode report|enforce] [--model <dir>] [--json]
  modules.py skeleton --model <dir> --generator <g> --target <t> --language <l> --event-store <s>

`check` is the default command, so `modules.py <app-dir>` works too. See 1001 section 5.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
MAP_PATH = HERE / "module-map.json"
FORMAT = "esdm-extensions.io/modules/v1"
VERSION = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)")
STORE_SHORT = {"eventsourcingdb": "esdb", "postgresql": "postgres"}
BLUEPRINT_VERSION = "0.6.0"
FIXED_MODULE_PATTERN = re.compile(
    r"^(store|write|errors|failure|registry|cursor|subscription|reaction|process|rows|query|boundary|app"
    r"|auth|access|personal|secrets|files|customFields|openapi"
    r"|rateLimit|framing|challenge|keyRing|audit|factor|passkeys|tokenEnd|fileScan|sbom|prodSetup"
    r"|schedule|mailTemplate|notifications|webPush|chatTargets|webhooks|stream|telemetry|versions"
    r"|jobs|cells|exports|personalExport|imports|hostAuth|customStubs|mcp"
    r"|(aggregate|policy|projection)\.[a-z0-9][a-z0-9-]*)$"
)
MODEL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
NEUTRAL_NAME = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)?$")
PER_ITEM_PREFIX = {"aggregate": "aggregates", "policy": "policies", "projection": "readModels"}
MODEL_LISTS = ("policies", "processManagers", "eventHandlers", "boundaries", "externalSystems")
EXIT_UNREADABLE = 2


@dataclass
class Finding:
    level: str
    code: str
    message: str
    module: str | None = None
    function: str | None = None

    def as_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {"code": self.code}
        if self.module is not None:
            out["module"] = self.module
        if self.function is not None:
            out["function"] = self.function
        out["message"] = self.message
        return out

    def as_text(self) -> str:
        where = self.module or ""
        if self.function:
            where = f"{where}.{self.function}" if where else self.function
        where = f" {where}" if where else ""
        return f"{self.level.upper()} {self.code}{where}: {self.message}"


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)

    def error(self, code: str, message: str, module: str | None = None, function: str | None = None) -> None:
        self.findings.append(Finding("error", code, message, module, function))

    def warning(self, code: str, message: str, module: str | None = None, function: str | None = None) -> None:
        self.findings.append(Finding("warning", code, message, module, function))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "warning"]


def load_map(path: Path = MAP_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def snake(model_name: str) -> str:
    return model_name.replace("-", "_")


def cased(neutral: str, style: str) -> str:
    """The symbol a neutral 1001 name takes in a language with the given case style."""
    if "." in neutral:
        type_name, method = neutral.split(".", 1)
        return f"{cased(type_name, 'pascal')}.{cased(method, style)}"
    if style == "snake":
        return neutral
    parts = [p for p in neutral.split("_") if p]
    pascal = "".join(p[:1].upper() + p[1:] for p in parts)
    if style == "pascal":
        return pascal
    return pascal[:1].lower() + pascal[1:]


def concerns_of(model: dict[str, Any]) -> set[str]:
    held = {"always"}
    if model.get("processManagers"):
        held.add("process")
    if model.get("boundaries"):
        held.add("boundary")
    if model.get("externalSystems"):
        held.add("external")
    if any(rm.get("search") for rm in model.get("readModels", [])):
        held.add("search")
    return held


def expand_module(entry: dict[str, Any], model: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Module id -> {neutral function -> concern} for one map entry, per item where the id has a placeholder."""
    mod_id: str = entry["id"]
    functions: dict[str, str] = entry["functions"]
    if "." not in mod_id:
        return {mod_id: dict(functions)}
    prefix = mod_id.split(".", 1)[0]
    out: dict[str, dict[str, str]] = {}
    if prefix == "aggregate":
        for agg in model.get("aggregates", []):
            funcs: dict[str, str] = {}
            for name, concern in functions.items():
                if "<command>" in name:
                    for command in agg.get("commands", []):
                        funcs[name.replace("<command>", snake(command))] = concern
                else:
                    funcs[name] = concern
            out[f"aggregate.{agg['name']}"] = funcs
    elif prefix == "policy":
        for policy in model.get("policies", []):
            out[f"policy.{policy}"] = {n.replace("<policy>", snake(policy)): c for n, c in functions.items()}
    elif prefix == "projection":
        for rm in model.get("readModels", []):
            out[f"projection.{rm['name']}"] = {
                n.replace("<read_model>", snake(rm["name"])): c for n, c in functions.items()
            }
    return out


def _version(text: Any) -> tuple[int, ...] | None:
    match = VERSION.fullmatch(text) if isinstance(text, str) else None
    return tuple(int(part) for part in match.groups()) if match else None


def required_structure(module_map: dict[str, Any], model: dict[str, Any],
                       blueprint: str | None = None) -> dict[str, dict[str, bool]]:
    """Module id -> {neutral function -> required?} for this model; a module newer than `blueprint` is left out."""
    held = concerns_of(model)
    at = _version(blueprint)
    out: dict[str, dict[str, bool]] = {}
    for entry in module_map["modules"]:
        since = _version(entry.get("since"))
        if since is not None and at is not None and since > at:
            continue
        for mod_id, funcs in expand_module(entry, model).items():
            out[mod_id] = {name: concern in held for name, concern in funcs.items()}
    return out


def expected_subscriptions(module_map: dict[str, Any], model: dict[str, Any]) -> list[dict[str, str]]:
    ids = module_map["names"]["subscriptionIds"]
    starts = module_map["names"]["subscriptionStart"]
    sources = {
        "projection": [rm["name"] for rm in model.get("readModels", [])],
        "policy": list(model.get("policies", [])),
        "process": list(model.get("processManagers", [])),
        "handler": list(model.get("eventHandlers", [])),
    }
    out = []
    for kind, items in sources.items():
        for item in items:
            sub_id = re.sub(r"<[a-z_]+_snake>", snake(item), ids[kind])
            out.append({"id": sub_id, "kind": kind, "item": item, "start": starts[kind]})
    return out


def expected_collections(module_map: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    templates = module_map["names"]["collections"]

    def per(items: list[str], template: str) -> dict[str, str]:
        return {item: re.sub(r"<[a-z_]+_snake>", snake(item), template) for item in items}

    return {
        "subscriptions": templates["subscriptions"],
        "inboundCalls": templates["inboundCalls"],
        "rows": per([rm["name"] for rm in model.get("readModels", [])], templates["rows"]),
        "processInstances": per(list(model.get("processManagers", [])), templates["processInstances"]),
        "processInbox": per(list(model.get("processManagers", [])), templates["processInbox"]),
    }


# ---- shape ---------------------------------------------------------------------------------


def _is_str_list(value: Any, pattern: re.Pattern[str] | None = None) -> bool:
    return isinstance(value, list) and all(
        isinstance(v, str) and (pattern is None or pattern.match(v)) for v in value
    )


def check_shape(doc: Any, module_map: dict[str, Any], report: Report) -> bool:
    """The rules of modules.schema.json; returns False when later checks cannot run."""
    if not isinstance(doc, dict):
        report.error("bad-shape", "modules.json is not a JSON object")
        return False
    required = ["format", "generator", "generatorVersion", "blueprint", "target", "language", "eventStore", "readStore",
                "app", "model", "modules", "names"]
    allowed = set(required)
    fatal = False
    for key in required:
        if key not in doc:
            report.error("bad-shape", f"missing field {key!r}")
            fatal = True
    for key in doc:
        if key not in allowed:
            report.error("bad-shape", f"unknown field {key!r}")
    if fatal:
        return False
    if doc["format"] != FORMAT:
        report.error("bad-shape", f"format is {doc['format']!r}, expected {FORMAT!r}")
    for key in ("generator", "target", "app"):
        if not isinstance(doc[key], str) or not doc[key]:
            report.error("bad-shape", f"{key} must be a non-empty string")
    versions = {key: VERSION.fullmatch(doc[key]) if isinstance(doc[key], str) else None
                for key in ("generatorVersion", "blueprint")}
    for key, match in versions.items():
        if match is None:
            report.error("bad-shape", f"{key} must be a version X.Y.Z")
    if all(versions.values()) and versions["generatorVersion"].group(1, 2) != versions["blueprint"].group(1, 2):
        report.error("bad-shape", "generatorVersion must share major.minor with blueprint")
    if doc["language"] not in module_map["languages"]:
        report.error("bad-shape", f"language {doc['language']!r} is not one of {sorted(module_map['languages'])}")
        fatal = True
    if doc["eventStore"] not in STORE_SHORT:
        report.error("bad-shape", f"eventStore {doc['eventStore']!r} is not one of {sorted(STORE_SHORT)}")
    elif isinstance(doc["target"], str) and not doc["target"].endswith("-" + STORE_SHORT[doc["eventStore"]]):
        report.error("bad-shape", f"target {doc['target']!r} must end with -{STORE_SHORT[doc['eventStore']]} (blueprint R7-19)")
    if doc["readStore"] != module_map["names"]["readStore"]:
        report.error("bad-shape", f"readStore is {doc['readStore']!r}, expected {module_map['names']['readStore']!r}")
    fatal = not _check_model_shape(doc["model"], report) or fatal
    fatal = not _check_modules_shape(doc["modules"], report) or fatal
    fatal = not _check_names_shape(doc["names"], report) or fatal
    return not fatal


def _check_model_shape(model: Any, report: Report) -> bool:
    if not isinstance(model, dict):
        report.error("bad-shape", "model must be an object")
        return False
    keys = ("aggregates", "readModels") + MODEL_LISTS
    ok = True
    for key in keys:
        if key not in model:
            report.error("bad-shape", f"model.{key} is missing (write an empty list)")
            ok = False
    for key in model:
        if key not in keys:
            report.error("bad-shape", f"unknown field model.{key}")
    if not ok:
        return False
    for agg in model["aggregates"]:
        if (
            not isinstance(agg, dict)
            or set(agg) != {"name", "commands"}
            or not isinstance(agg["name"], str)
            or not MODEL_NAME.match(agg["name"])
            or not _is_str_list(agg["commands"], MODEL_NAME)
        ):
            report.error("bad-shape", f"model.aggregates entry {agg!r} is not {{name, commands}} with kebab names")
            ok = False
    for rm in model["readModels"]:
        if (
            not isinstance(rm, dict)
            or set(rm) != {"name", "search"}
            or not isinstance(rm["name"], str)
            or not MODEL_NAME.match(rm["name"])
            or not isinstance(rm["search"], bool)
        ):
            report.error("bad-shape", f"model.readModels entry {rm!r} is not {{name, search}}")
            ok = False
    for key in MODEL_LISTS:
        if not _is_str_list(model[key], MODEL_NAME):
            report.error("bad-shape", f"model.{key} must be a list of kebab names")
            ok = False
    return ok


def _check_modules_shape(modules: Any, report: Report) -> bool:
    if not isinstance(modules, dict):
        report.error("bad-shape", "modules must be an object")
        return False
    ok = True
    for mod_id, entry in modules.items():
        if not isinstance(entry, dict) or set(entry) != {"files", "functions"}:
            report.error("bad-shape", "a module entry is exactly {files, functions}", module=mod_id)
            ok = False
            continue
        if not _is_str_list(entry["files"]) or any(f.startswith("/") for f in entry["files"]):
            report.error("bad-shape", "files must be a list of paths relative to the app root", module=mod_id)
            ok = False
        functions = entry["functions"]
        if not isinstance(functions, dict) or not all(
            isinstance(k, str) and NEUTRAL_NAME.match(k) and isinstance(v, str) and v for k, v in functions.items()
        ):
            report.error("bad-shape", "functions must map neutral snake names to non-empty symbols", module=mod_id)
            ok = False
    return ok


def _check_names_shape(names: Any, report: Report) -> bool:
    if not isinstance(names, dict):
        report.error("bad-shape", "names must be an object")
        return False
    required = ("subscriptions", "collections", "roles", "services", "ops", "healthStatus")
    ok = True
    for key in required:
        if key not in names:
            report.error("bad-shape", f"names.{key} is missing")
            ok = False
    for key in names:
        if key not in required + ("eventStore",):
            report.error("bad-shape", f"unknown field names.{key}")
    if not ok:
        return False
    subs = names["subscriptions"]
    if not isinstance(subs, list) or not all(
        isinstance(s, dict) and set(s) == {"id", "kind", "item", "start"} and all(isinstance(v, str) for v in s.values())
        for s in subs
    ):
        report.error("bad-shape", "names.subscriptions entries are {id, kind, item, start} strings")
        ok = False
    collections = names["collections"]
    coll_keys = {"subscriptions", "inboundCalls", "rows", "processInstances", "processInbox"}
    if not isinstance(collections, dict) or set(collections) != coll_keys:
        report.error("bad-shape", f"names.collections has exactly the keys {sorted(coll_keys)}")
        ok = False
    for key in ("roles", "services", "ops", "healthStatus"):
        if not _is_str_list(names[key]):
            report.error("bad-shape", f"names.{key} must be a list of strings")
            ok = False
    event_store = names.get("eventStore")
    if event_store is not None and (
        not isinstance(event_store, dict)
        or set(event_store) != {"table", "appendLock", "notifyChannel"}
        or not isinstance(event_store["appendLock"], int)
    ):
        report.error("bad-shape", "names.eventStore is {table, appendLock (integer), notifyChannel}")
        ok = False
    return ok


# ---- structure -----------------------------------------------------------------------------


def symbol_fits(symbol: str, want: str, neutral: str, language: str) -> bool:
    """Whether a listed symbol names the neutral function; Go also takes its package forms (1001 section 1)."""
    if symbol == want:
        return True
    if language != "go":
        return False
    if neutral == "main":
        return symbol == "main"
    last, word = symbol.split(".")[-1], want.split(".")[-1]
    if last.lower() == word.lower():
        return all(x == y or x.isupper() for x, y in zip(last, word))
    return last.startswith(word) and len(last) > len(word) and last[len(word)].isupper()


def check_modules(doc: dict[str, Any], module_map: dict[str, Any], report: Report, app_dir: Path | None) -> None:
    style = module_map["languages"][doc["language"]]
    required = required_structure(module_map, doc["model"], doc.get("blueprint"))
    present: dict[str, Any] = doc["modules"]
    for mod_id, funcs in required.items():
        if mod_id not in present:
            report.error("missing-module", "module of 1001 section 2 is not listed", module=mod_id)
            continue
        entry = present[mod_id]
        listed: dict[str, str] = entry["functions"]
        for neutral, needed in funcs.items():
            symbol = listed.get(neutral)
            if symbol is None:
                if needed:
                    report.error("missing-function", "required by the model, not listed", mod_id, neutral)
                continue
            want = cased(neutral, style)
            if not symbol_fits(symbol, want, neutral, doc["language"]):
                report.error("wrong-symbol", f"symbol {symbol!r}, expected {want!r} ({doc['language']})", mod_id, neutral)
        for neutral in listed:
            if neutral not in funcs:
                report.warning("unknown-function", "not in the 1001 map (a helper is fine)", mod_id, neutral)
        if any(funcs.values()) and not entry["files"]:
            report.error("missing-file", "module has required functions but lists no files", module=mod_id)
        if app_dir is not None:
            _check_files(app_dir, mod_id, entry, report)
    for mod_id in present:
        if mod_id not in required:
            if FIXED_MODULE_PATTERN.match(mod_id):
                report.error("unknown-module", "per-item module for an item the model section does not list", module=mod_id)
            else:
                report.warning("unknown-module", "not a module of 1001 section 2", module=mod_id)


def _check_files(app_dir: Path, mod_id: str, entry: dict[str, Any], report: Report) -> None:
    texts = []
    for rel in entry["files"]:
        path = app_dir / rel
        if not path.is_file():
            report.error("missing-file", f"{rel} does not exist under {app_dir}", module=mod_id)
            continue
        texts.append(path.read_text(encoding="utf-8", errors="replace"))
    if not texts:
        return
    for neutral, symbol in entry["functions"].items():
        last = re.split(r"\.|::|->|\\", symbol)[-1]
        pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(last)}(?![A-Za-z0-9_])")
        if not any(pattern.search(t) for t in texts):
            report.error("symbol-not-in-files", f"{last!r} occurs in none of {entry['files']}", mod_id, neutral)


def check_names(doc: dict[str, Any], module_map: dict[str, Any], report: Report) -> None:
    names = doc["names"]
    model = doc["model"]
    want_map = module_map["names"]

    expected = {(s["kind"], s["item"]): s for s in expected_subscriptions(module_map, model)}
    got: dict[tuple[str, str], dict[str, str]] = {}
    for sub in names["subscriptions"]:
        key = (sub["kind"], sub["item"])
        if key in got:
            report.error("wrong-subscriptions", f"{sub['kind']} {sub['item']!r} listed twice")
        got[key] = sub
    for key, want in expected.items():
        have = got.get(key)
        if have is None:
            report.error("wrong-subscriptions", f"no {key[0]} subscription for {key[1]!r} (expected id {want['id']!r})")
            continue
        if have["id"] != want["id"]:
            report.error("wrong-subscriptions", f"{key[0]} {key[1]!r} has id {have['id']!r}, expected {want['id']!r}")
        if have["start"] != want["start"]:
            report.error("wrong-subscriptions", f"{key[0]} {key[1]!r} starts at {have['start']!r}, expected {want['start']!r}")
    for key, have in got.items():
        if key not in expected:
            report.error("wrong-subscriptions", f"subscription {have['id']!r} ({key[0]} {key[1]!r}) has no model item")
    ids = [s["id"] for s in names["subscriptions"]]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        report.error("wrong-subscriptions", f"subscription id {dup!r} is used twice")

    want_coll = expected_collections(module_map, model)
    for key, want in want_coll.items():
        have = names["collections"].get(key)
        if have != want:
            report.error("wrong-name", f"collections.{key} is {have!r}, expected {want!r}")

    pg = want_map["eventStorePostgresql"]
    if doc["eventStore"] == "postgresql":
        if names.get("eventStore") != pg:
            report.error("wrong-name", f"eventStore is {names.get('eventStore')!r}, expected {pg!r}")
    elif "eventStore" in names:
        report.warning("wrong-name", "eventStore names are for PostgreSQL targets only")

    if sorted(names["roles"]) != sorted(want_map["roles"]):
        report.error("wrong-name", f"roles are {names['roles']!r}, expected {want_map['roles']!r}")
    missing_services = [s for s in want_map["services"] if s not in names["services"]]
    if missing_services:
        report.error("wrong-name", f"compose services lack {missing_services!r}")
    if sorted(names["ops"]) != sorted(want_map["ops"]):
        report.error("wrong-name", f"ops subcommands are {names['ops']!r}, expected {want_map['ops']!r}")
    missing_health = [k for k in want_map["healthStatus"] if k not in names["healthStatus"]]
    if missing_health:
        report.error("wrong-name", f"/health status lacks {missing_health!r}")


# ---- model ---------------------------------------------------------------------------------


def read_model(model_dir: Path) -> dict[str, Any]:
    """The model section of modules.json, read from the ESDM YAML files of a model directory."""
    import yaml  # only needed with --model

    docs: list[dict[str, Any]] = []
    for path in sorted(model_dir.rglob("*.yaml")) + sorted(model_dir.rglob("*.yml")):
        for item in yaml.safe_load_all(path.read_text(encoding="utf-8")):
            if isinstance(item, dict) and "kind" in item and "name" in item:
                docs.append(item)
    by_kind: dict[str, list[dict[str, Any]]] = {}
    for item in docs:
        by_kind.setdefault(item["kind"], []).append(item)
    # Free-standing events and the commands bound to a boundary form one unit, named like the context.
    commands: dict[str, list[str]] = {item["name"]: [] for item in by_kind.get("aggregate", [])}
    for item in by_kind.get("event", []) + by_kind.get("command", []):
        scope = item.get("scope") or {}
        unit = commands.setdefault(scope.get("aggregate") or scope.get("boundedContext"), [])
        if item["kind"] == "command":
            unit.append(item["name"])
    names = lambda kind: sorted(i["name"] for i in by_kind.get(kind, []))  # noqa: E731
    return {
        "aggregates": [{"name": name, "commands": sorted(commands[name])} for name in sorted(commands)],
        "readModels": [
            {"name": rm["name"], "search": rm.get("paradigm") == "search-index"}
            for rm in sorted(by_kind.get("read-model", []), key=lambda r: r["name"])
        ],
        "policies": names("policy"),
        "processManagers": names("process-manager"),
        "eventHandlers": names("event-handler"),
        "boundaries": names("dynamic-consistency-boundary"),
        "externalSystems": names("external-system"),
    }


def domain_name(model_dir: Path) -> str | None:
    import yaml

    for path in sorted(model_dir.rglob("*.yaml")):
        for item in yaml.safe_load_all(path.read_text(encoding="utf-8")):
            if isinstance(item, dict) and item.get("kind") == "domain":
                return str(item["name"])
    return None


def _normalized_model(model: dict[str, Any]) -> dict[str, Any]:
    return {
        "aggregates": sorted(
            ({"name": a["name"], "commands": sorted(a["commands"])} for a in model["aggregates"]),
            key=lambda a: a["name"],
        ),
        "readModels": sorted(model["readModels"], key=lambda r: r["name"]),
        **{key: sorted(model[key]) for key in MODEL_LISTS},
    }


def check_model(doc: dict[str, Any], model_dir: Path, report: Report) -> None:
    want = _normalized_model(read_model(model_dir))
    have = _normalized_model(doc["model"])
    for key in want:
        if want[key] != have[key]:
            report.error("model-mismatch", f"model.{key} is {have[key]!r}, the model has {want[key]!r}")


# ---- entry points --------------------------------------------------------------------------


def run_check(target: Path, mode: str = "report", model_dir: Path | None = None,
              module_map: dict[str, Any] | None = None) -> tuple[Report, dict[str, Any] | None]:
    module_map = module_map or load_map()
    report = Report()
    path = target / "modules.json" if target.is_dir() else target
    app_dir = path.parent
    doc = json.loads(path.read_text(encoding="utf-8"))
    if check_shape(doc, module_map, report):
        check_modules(doc, module_map, report, app_dir)
        check_names(doc, module_map, report)
        if model_dir is not None:
            check_model(doc, model_dir, report)
    return report, doc if isinstance(doc, dict) else None


def skeleton(model: dict[str, Any], generator: str, target: str, language: str, event_store: str,
             module_map: dict[str, Any] | None = None) -> dict[str, Any]:
    """A modules.json with every required module, function and name; files are left for the generator."""
    module_map = module_map or load_map()
    style = module_map["languages"][language]
    modules = {
        mod_id: {"files": [], "functions": {n: cased(n, style) for n, needed in funcs.items() if needed}}
        for mod_id, funcs in required_structure(module_map, model, BLUEPRINT_VERSION).items()
    }
    want = module_map["names"]
    names: dict[str, Any] = {
        "subscriptions": expected_subscriptions(module_map, model),
        "collections": expected_collections(module_map, model),
        "roles": list(want["roles"]),
        "services": ["eventstore", "readstore", *want["services"]],
        "ops": list(want["ops"]),
        "healthStatus": list(want["healthStatus"]),
    }
    if event_store == "postgresql":
        names["eventStore"] = dict(want["eventStorePostgresql"])
    return {
        "format": FORMAT,
        "generator": generator,
        "generatorVersion": BLUEPRINT_VERSION,
        "blueprint": BLUEPRINT_VERSION,
        "target": target,
        "language": language,
        "eventStore": event_store,
        "readStore": want["readStore"],
        "app": target,
        "model": model,
        "modules": modules,
        "names": names,
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("check", "skeleton", "-h", "--help"):
        argv.insert(0, "check")
    parser = argparse.ArgumentParser(description="1001 structure check of a generated app's modules.json")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check modules.json against the module map")
    check.add_argument("target", type=Path, help="the generated app directory or its modules.json")
    check.add_argument("--mode", choices=("report", "enforce"), default="report")
    check.add_argument("--model", type=Path, help="ESDM model directory to compare the model section with")
    check.add_argument("--json", action="store_true", help="print the findings as JSON")
    skel = sub.add_parser("skeleton", help="print a modules.json with every required entry")
    skel.add_argument("--model", type=Path, required=True)
    skel.add_argument("--generator", required=True)
    skel.add_argument("--target", required=True)
    skel.add_argument("--app")
    skel.add_argument("--language", required=True, choices=sorted(load_map()["languages"]))
    skel.add_argument("--event-store", required=True, choices=("eventsourcingdb", "postgresql"))
    args = parser.parse_args(argv)

    if args.command == "skeleton":
        doc = skeleton(read_model(args.model), args.generator, args.target, args.language, args.event_store)
        doc["app"] = args.app or domain_name(args.model) or args.model.resolve().name
        print(json.dumps(doc, indent=2))
        return 0

    try:
        report, doc = run_check(args.target, args.mode, args.model)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read modules.json: {exc}", file=sys.stderr)
        return EXIT_UNREADABLE
    target = (doc or {}).get("target")
    if args.json:
        print(json.dumps({
            "target": target,
            "mode": args.mode,
            "errors": [f.as_json() for f in report.errors],
            "warnings": [f.as_json() for f in report.warnings],
        }, indent=2))
    else:
        for finding in report.findings:
            print(finding.as_text())
        verdict = "PASS" if not report.errors else ("FAIL" if args.mode == "enforce" else "REPORT")
        print(f"{verdict} {target}: {len(report.errors)} errors, {len(report.warnings)} warnings ({args.mode})")
    return 1 if args.mode == "enforce" and report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
