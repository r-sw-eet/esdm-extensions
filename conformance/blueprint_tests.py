#!/usr/bin/env python3
"""Check of the family test catalog: which blueprint test IDs a repository's tests carry.

Usage:
  blueprint_tests.py check <repo-dir> [filters] [--mode report|enforce] [--json]
  blueprint_tests.py matrix <repo-dir> <repo-dir>... [filters]
  blueprint_tests.py render [--check]

Filters, each may be repeated: --level <level> (default: unit, live and vector), --tier core|full (default: both),
--proposal <number> (default: all; C4 is the conformance runner). --blueprint X.Y keeps the tests of that blueprint line and
older ones (a test's `since`, default 0.3.0), for a generator that implements an older line.
A test carries its ID in a comment line `blueprint-test: <ID>` directly above it. `render` writes the test list of
blueprint/tests.md from blueprint/tests.json. Exit codes: 0 ok, 1 findings (enforce, render --check), 2 unusable input.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

BLUEPRINT = Path(__file__).resolve().parent.parent / "blueprint"
CATALOG_PATH = BLUEPRINT / "tests.json"
TEXT_PATH = BLUEPRINT / "tests.md"
FORMAT = "esdm-extensions.io/blueprint-tests/v1"
LEVELS = ("unit", "live", "vector", "blackbox")
GENERATOR_LEVELS = ("unit", "live", "vector")
TIERS = ("core", "full")
PROPOSAL = re.compile(r"\d{4}|C4")
FIELDS = {"id", "ref", "proposal", "level", "tier", "stores", "given", "when", "then", "oldFails"}
OPTIONAL_FIELDS = {"blackbox", "since"}
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
FIRST_VERSION = "0.3.0"
STORES = ("eventsourcingdb", "postgresql")
ID = re.compile(r"[A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9_]+)*\.[a-z0-9]+(?:-[a-z0-9]+)*")
MARKER = re.compile(r"^\s*(?://[/!]?|#|/\*\*?|\*|--|<!--)\s*blueprint-test:\s*(.*?)\s*(?:\*/|-->)?\s*$")
SKIPPED_DIRS = {"target", "vendor", "node_modules", "build", "__pycache__"}
SOURCES = {
    ".ts", ".tsx", ".js", ".mjs", ".php", ".py", ".rs", ".java", ".kt", ".kts", ".go", ".cs", ".sh", ".sql", ".tmpl",
    ".yaml", ".yml",
}
START = "<!-- tests:start (written by conformance/blueprint_tests.py render) -->"
END = "<!-- tests:end -->"
EXIT_UNUSABLE = 2


class Unusable(Exception):
    pass


def prefix_of(ref: str) -> str:
    """The ID prefix of a reference: R6-1, `§3 query.parse_params` (S3-query), `1002 §16` (P1002-16), `0008` (P0008), `C4 §6` (C4-6)."""
    if re.fullmatch(r"R\d+-\d+[a-z]?", ref):
        return ref
    if section := re.fullmatch(r"§(\d+)(?: ([a-z]+)(?:\.[a-z_.<>]+)?)?", ref):
        return f"S{section[1]}" + (f"-{section[2]}" if section[2] else "")
    if proposal := re.fullmatch(r"(\d{4})(?: §(\d+))?", ref):
        return f"P{proposal[1]}" + (f"-{proposal[2]}" if proposal[2] else "")
    if runner := re.fullmatch(r"C4(?: §(\d+))?", ref):
        return "C4" + (f"-{runner[1]}" if runner[1] else "")
    raise Unusable(f"unknown reference {ref!r}")


def load_catalog(path: Path = CATALOG_PATH) -> dict[str, Any]:
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Unusable(f"{path}: {error}") from error
    if catalog.get("format") != FORMAT:
        raise Unusable(f"{path}: format is not {FORMAT}")
    seen: set[str] = set()
    for test in catalog["tests"]:
        name = test.get("id", "?")
        if set(test) - OPTIONAL_FIELDS != FIELDS:
            raise Unusable(f"{name}: fields differ from the format: {sorted((set(test) - OPTIONAL_FIELDS) ^ FIELDS)}")
        if not ID.fullmatch(name) or name in seen:
            raise Unusable(f"{name}: malformed or repeated ID")
        seen.add(name)
        if test["level"] not in LEVELS or not test["stores"] or not set(test["stores"]) <= set(STORES):
            raise Unusable(f"{name}: unknown level or store")
        if test["tier"] not in TIERS or not PROPOSAL.fullmatch(test["proposal"]):
            raise Unusable(f"{name}: unknown tier or proposal")
        if "since" in test and not VERSION.fullmatch(str(test["since"])):
            raise Unusable(f"{name}: since must be a version X.Y.Z")
        expected = prefix_of(test["ref"])
        if (named := re.match(r"\d{4}|C4", test["ref"])) and named[0] != test["proposal"]:
            raise Unusable(f"{name}: the proposal of {test['ref']} is {named[0]}")
        if test["level"] == "vector":
            expected = "V"
        if name.split(".")[0] != expected:
            raise Unusable(f"{name}: the prefix of {test['ref']} is {expected}")
    return catalog


def source_files(root: Path) -> list[Path]:
    if not root.is_dir():
        raise Unusable(f"{root} is not a directory")
    found = []
    for folder, dirs, files in os.walk(root):
        parts = Path(folder).relative_to(root).parts
        in_example = len(parts) == 2 and parts[0] == "examples"
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIPPED_DIRS and not d.startswith(".") and not (in_example and d == "generated")
        )
        found += [Path(folder) / name for name in sorted(files) if Path(name).suffix in SOURCES]
    return found


def scan(root: Path) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {}
    for path in source_files(root):
        lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
        for number, line in enumerate(lines, 1):
            if marker := MARKER.match(line):
                hits.setdefault(marker[1], []).append(f"{path.relative_to(root).as_posix()}:{number}")
    return hits


def line_of(version: str) -> tuple[int, int]:
    match = VERSION.fullmatch(version) or re.fullmatch(r"(\d+)\.(\d+)", version)
    if not match:
        raise Unusable(f"{version!r} is no blueprint line X.Y")
    return int(match[1]), int(match[2])


def wanted_ids(
    catalog: dict[str, Any], levels: list[str] | None = None, tiers: list[str] | None = None, proposals: list[str] | None = None,
    blueprint: str | None = None,
) -> list[str]:
    chosen = levels or GENERATOR_LEVELS
    newest = line_of(blueprint) if blueprint else None
    wanted = [
        test["id"] for test in catalog["tests"]
        if (test["level"] in chosen or ("blackbox" in chosen and "blackbox" in test))
        and test["tier"] in (tiers or TIERS) and (not proposals or test["proposal"] in proposals)
        and (newest is None or line_of(test.get("since", FIRST_VERSION)) <= newest)
    ]
    if not wanted:
        raise Unusable("the catalog has no test for these filters")
    return wanted


def check(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    wanted = wanted_ids(catalog, args.level, args.tier, args.proposal, args.blueprint)
    hits = scan(args.repo)
    known = {test["id"] for test in catalog["tests"]}
    missing = [name for name in wanted if name not in hits]
    unknown = {name: places for name, places in sorted(hits.items()) if name not in known}
    found = {test["id"]: hits[test["id"]] for test in catalog["tests"] if test["id"] in hits}
    if args.json:
        print(json.dumps({
            "repo": args.repo.resolve().name, "blueprint": catalog["blueprint"], "expected": len(wanted),
            "missing": missing, "unknown": unknown, "hits": found,
        }, indent=2))
    else:
        for name, places in found.items():
            print(f"OK {name}: {', '.join(places)}")
        for name in missing:
            print(f"MISSING {name}")
        for name, places in unknown.items():
            print(f"UNKNOWN {name or '(no ID)'}: {', '.join(places)}")
        print(f"{len(wanted) - len(missing)} of {len(wanted)} IDs found, {len(missing)} missing, {len(unknown)} unknown")
    return 1 if args.mode == "enforce" and (missing or unknown) else 0


def matrix(args: argparse.Namespace) -> int:
    wanted = wanted_ids(load_catalog(), args.level, args.tier, args.proposal, args.blueprint)
    scans = [scan(repo) for repo in args.repos]
    names = [repo.resolve().name for repo in args.repos]
    rows = [[name, *(str(len(hits.get(name, []))) for hits in scans)] for name in wanted]
    total = ["found", *(f"{sum(name in hits for name in wanted)}/{len(wanted)}" for hits in scans)]
    table = [["ID", *names], *rows, total]
    widths = [max(len(row[i]) for row in table) for i in range(len(names) + 1)]
    for n, row in enumerate(table):
        print("| " + " | ".join(cell.ljust(width) for cell, width in zip(row, widths)) + " |")
        if n == 0:
            print("|" + "|".join("-" * (width + 2) for width in widths) + "|")
    return 0


def rendered(catalog: dict[str, Any]) -> str:
    out = ["## Fixtures", "", "Names in capitals inside the entries stand for these values.", ""]
    out += [f"- **{name}**: {text}" for name, text in catalog["fixtures"].items()]
    out += ["", "## Tests", ""]
    proposal = None
    for test in sorted(catalog["tests"], key=lambda t: t["proposal"]):
        if test["proposal"] != proposal:
            proposal = test["proposal"]
            count = sum(t["proposal"] == proposal for t in catalog["tests"])
            title = "C4: the conformance runner" if proposal == "C4" else f"Proposal {proposal}"
            out += [f"### {title} ({count} {'test' if count == 1 else 'tests'})", ""]
        about = [test["ref"], test["level"], test["tier"]]
        if len(test["stores"]) == 1:
            about.append(f"{test['stores'][0]} only")
        if "since" in test:
            about.append(f"since {test['since']}")
        out += [
            f"**`{test['id']}`** ({', '.join(about)})", "",
            f"- Given: {test['given']}",
            f"- When: {test['when']}",
            f"- Then: {test['then']}",
            f"- Old code: {test['oldFails']}",
            *([f"- Also black box: {test['blackbox']}"] if "blackbox" in test else []), "",
        ]
    return "\n".join(out)


def with_tests(text: str, catalog: dict[str, Any]) -> str:
    if text.count(START) != 1 or text.count(END) != 1:
        raise Unusable(f"{TEXT_PATH} lacks its tests:start and tests:end lines")
    before, rest = text.split(START)
    return f"{before}{START}\n\n{rendered(catalog)}\n{END}{rest.split(END)[1]}"


def render(args: argparse.Namespace) -> int:
    text = TEXT_PATH.read_text(encoding="utf-8")
    new = with_tests(text, load_catalog())
    if args.check:
        if new != text:
            print(f"{TEXT_PATH.name} differs from {CATALOG_PATH.name}: run blueprint_tests.py render")
        return int(new != text)
    TEXT_PATH.write_text(new, encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check of the family test catalog (blueprint/tests.json).")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("check", help="missing and unknown IDs of one repository")
    one.add_argument("repo", type=Path)
    one.add_argument("--mode", choices=("report", "enforce"), default="report")
    one.add_argument("--json", action="store_true")
    one.set_defaults(run=check)
    many = commands.add_parser("matrix", help="hits per ID and repository")
    many.add_argument("repos", type=Path, nargs="+")
    many.set_defaults(run=matrix)
    for command in (one, many):
        command.add_argument("--level", action="append", choices=LEVELS, help="default: unit, live and vector")
        command.add_argument("--tier", action="append", choices=TIERS, help="default: both")
        command.add_argument("--proposal", action="append", help="a proposal number or C4; default: all")
        command.add_argument("--blueprint", help="X.Y: only the tests of this blueprint line and older ones; default: all")
    text = commands.add_parser("render", help="write the test list of blueprint/tests.md")
    text.add_argument("--check", action="store_true")
    text.set_defaults(run=render)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except Unusable as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_UNUSABLE


if __name__ == "__main__":
    sys.exit(main())
