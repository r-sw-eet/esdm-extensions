"""Tests of conformance/blueprint_tests.py. Run: python3 -m pytest conformance/test_blueprint_tests.py"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import blueprint_tests as bt  # noqa: E402

CATALOG = bt.load_catalog()
WANTED = bt.wanted_ids(CATALOG)
BLACKBOX = bt.wanted_ids(CATALOG, ["blackbox"])
SOME = WANTED[0]


def put(root: Path, path: str, text: str) -> Path:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    return file


def full(root: Path, ids: list[str]) -> None:
    put(root, "tests/all_test.py", "".join(f"# blueprint-test: {name}\ndef test_{n}(): ...\n" for n, name in enumerate(ids)))


def run(*args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(HERE / "blueprint_tests.py"), *map(str, args)], capture_output=True, text=True)


def report(root: Path, *args: str) -> dict:
    return json.loads(run("check", root, "--json", *args).stdout)


def test_a_repo_with_every_id_passes_enforce(tmp_path):
    full(tmp_path, WANTED)
    result = run("check", tmp_path, "--mode", "enforce")
    assert result.returncode == 0, result.stdout
    assert report(tmp_path)["missing"] == []


def test_a_missing_id_is_named_and_fails_only_enforce(tmp_path):
    full(tmp_path, WANTED[1:])
    assert report(tmp_path)["missing"] == [SOME]
    assert run("check", tmp_path).returncode == 0
    result = run("check", tmp_path, "--mode", "enforce")
    assert result.returncode == 1
    assert f"MISSING {SOME}" in result.stdout


@pytest.mark.parametrize("marker", ["R9-9.no-such-test", "", f"{SOME} and more", SOME.upper()])
def test_an_unknown_id_is_named_and_fails_enforce(tmp_path, marker):
    full(tmp_path, WANTED)
    put(tmp_path, "tests/extra_test.py", f"import os\n# blueprint-test: {marker}\n")
    assert report(tmp_path)["unknown"] == {marker: ["tests/extra_test.py:2"]}
    assert run("check", tmp_path, "--mode", "enforce").returncode == 1


@pytest.mark.parametrize("line", [
    "// blueprint-test: {}", "/// blueprint-test: {}", "# blueprint-test: {}", "/* blueprint-test: {} */",
    "/** blueprint-test: {} */", "     * blueprint-test: {}", "    //blueprint-test:{}", "    # blueprint-test: {}\r",
])
def test_a_marker_counts_in_every_comment_syntax(tmp_path, line):
    put(tmp_path, "src/some_test.rs", "\n" + line.format(SOME) + "\n")
    assert report(tmp_path)["hits"] == {SOME: ["src/some_test.rs:2"]}


@pytest.mark.parametrize("line", ['name = "blueprint-test: {}"', "call() // blueprint-test: {}", "blueprint-test: {}", "// see {}"])
def test_text_outside_a_comment_line_is_no_marker(tmp_path, line):
    put(tmp_path, "tests/some_test.ts", line.format(SOME) + "\n")
    assert report(tmp_path)["hits"] == {}


def test_one_test_may_carry_several_ids_and_one_id_several_tests(tmp_path):
    put(tmp_path, "tests/a_test.ts", f"// blueprint-test: {WANTED[0]}\n// blueprint-test: {WANTED[1]}\n")
    put(tmp_path, "tests/b_test.ts", f"// blueprint-test: {WANTED[0]}\n")
    assert report(tmp_path)["hits"] == {
        WANTED[0]: ["tests/a_test.ts:1", "tests/b_test.ts:1"], WANTED[1]: ["tests/a_test.ts:2"],
    }


@pytest.mark.parametrize("folder", [
    "examples/library/generated", "target", "crates/x/target", "vendor", "node_modules", "build", ".git", ".venv",
])
def test_skipped_directories_do_not_count(tmp_path, folder):
    put(tmp_path, f"{folder}/deep/some_test.rs", f"// blueprint-test: {SOME}\n")
    assert report(tmp_path)["hits"] == {}


@pytest.mark.parametrize("folder", ["generated", "tests/generated", "examples/library/tests", "src/test/java"])
def test_other_directories_count(tmp_path, folder):
    put(tmp_path, f"{folder}/SomeTest.java", f"// blueprint-test: {SOME}\n")
    assert list(report(tmp_path)["hits"]) == [SOME]


def test_documents_do_not_count(tmp_path):
    put(tmp_path, "README.md", f"# blueprint-test: {SOME}\n")
    assert report(tmp_path)["hits"] == {}


def test_blackbox_ids_are_asked_only_of_the_blackbox_level(tmp_path):
    only = [test["id"] for test in CATALOG["tests"] if test["level"] == "blackbox"]
    both = [test["id"] for test in CATALOG["tests"] if "blackbox" in test]
    assert only and both and set(BLACKBOX) == {*only, *both}
    full(tmp_path, BLACKBOX)
    assert run("check", tmp_path, "--level", "blackbox", "--mode", "enforce").returncode == 0
    generator = report(tmp_path)
    assert generator["missing"] == [name for name in WANTED if name not in both]
    assert generator["unknown"] == {}
    full(tmp_path, only)
    assert report(tmp_path, "--level", "blackbox")["missing"] == [name for name in BLACKBOX if name in both]


def test_a_missing_field_is_refused(tmp_path):
    for field in ("tier", "proposal"):
        broken = json.loads(bt.CATALOG_PATH.read_text(encoding="utf-8"))
        del broken["tests"][0][field]
        with pytest.raises(bt.Unusable):
            bt.load_catalog(put(tmp_path, "tests.json", json.dumps(broken)))


def test_the_proposal_must_fit_a_reference_that_names_one(tmp_path):
    broken = json.loads(bt.CATALOG_PATH.read_text(encoding="utf-8"))
    next(test for test in broken["tests"] if test["ref"].startswith("1002 §"))["proposal"] = "0008"
    with pytest.raises(bt.Unusable):
        bt.load_catalog(put(tmp_path, "tests.json", json.dumps(broken)))


def test_both_tiers_are_asked_by_default_and_one_on_request(tmp_path):
    core, rest = bt.wanted_ids(CATALOG, tiers=["core"]), bt.wanted_ids(CATALOG, tiers=["full"])
    assert core and rest and sorted(core + rest) == sorted(WANTED)
    full(tmp_path, core)
    assert run("check", tmp_path, "--tier", "core", "--mode", "enforce").returncode == 0
    assert run("check", tmp_path, "--mode", "enforce").returncode == 1
    assert report(tmp_path)["missing"] == rest
    assert report(tmp_path, "--tier", "full")["missing"] == rest


def test_a_run_can_be_limited_to_proposals(tmp_path):
    search = bt.wanted_ids(CATALOG, proposals=["0009"])
    assert {"V.search", "V.search-sample"} <= set(search) < set(WANTED)
    full(tmp_path, search)
    assert run("check", tmp_path, "--proposal", "0009", "--mode", "enforce").returncode == 0
    both = report(tmp_path, "--proposal", "0009", "--proposal", "0008")
    assert both["missing"] == bt.wanted_ids(CATALOG, proposals=["0008"])
    assert run("check", tmp_path, "--proposal", "0999").returncode == 2
    assert run("matrix", tmp_path, "--proposal", "0009", "--tier", "full").stdout.count("V.search") == 1


def test_the_matrix_counts_hits_per_repo(tmp_path):
    full(tmp_path / "one", [WANTED[0], WANTED[0], WANTED[1]])
    full(tmp_path / "two", [WANTED[1]])
    result = run("matrix", tmp_path / "one", tmp_path / "two")
    assert result.returncode == 0
    cells = [[cell.strip() for cell in line.strip("|").split("|")] for line in result.stdout.splitlines()]
    assert cells[0] == ["ID", "one", "two"]
    assert cells[2:4] == [[WANTED[0], "2", "0"], [WANTED[1], "1", "1"]]
    assert cells[-1] == ["found", f"2/{len(WANTED)}", f"1/{len(WANTED)}"]
    assert len(cells) == len(WANTED) + 3


def test_a_run_can_be_limited_to_an_older_blueprint_line(tmp_path):
    older = bt.wanted_ids(CATALOG, blueprint="0.3")
    newer = [name for name in WANTED if name not in older]
    assert older and newer and all(test.get("since", "0.3.0") in ("0.4.0", "0.5.0", "0.6.0") for test in CATALOG["tests"] if test["id"] in newer)
    full(tmp_path, older)
    assert run("check", tmp_path, "--blueprint", "0.3", "--mode", "enforce").returncode == 0
    assert run("check", tmp_path, "--blueprint", "0.4.0", "--mode", "enforce").returncode == 1
    assert report(tmp_path)["missing"] == newer
    assert run("check", tmp_path, "--blueprint", "new").returncode == 2


@pytest.mark.parametrize("command", ["check", "matrix"])
def test_a_missing_directory_exits_2(tmp_path, command):
    assert run(command, tmp_path / "gone").returncode == 2


@pytest.mark.parametrize(("ref", "prefix"), [
    ("R6-1", "R6-1"), ("R6-2a", "R6-2a"), ("§3 query.parse_params", "S3-query"), ("§7", "S7"), ("1002 §16", "P1002-16"), ("0008", "P0008"),
    ("C4 §6", "C4-6"), ("C4", "C4"),
])
def test_the_id_prefix_follows_the_reference(ref, prefix):
    assert bt.prefix_of(ref) == prefix


@pytest.mark.parametrize("change", [
    {"id": "R3-1.Bad_Case"}, {"id": "R3-2.other-row"}, {"id": CATALOG["tests"][1]["id"]}, {"level": "slow"},
    {"stores": []}, {"ref": "somewhere"}, {"note": "x"}, {"tier": "slow"}, {"proposal": "R3-1"}, {"since": "0.4"},
])
def test_a_broken_catalog_is_refused(tmp_path, change):
    broken = json.loads(bt.CATALOG_PATH.read_text(encoding="utf-8"))
    broken["tests"][0].update(change)
    path = put(tmp_path, "tests.json", json.dumps(broken))
    with pytest.raises(bt.Unusable):
        bt.load_catalog(path)


def test_the_readable_list_matches_the_catalog():
    result = run("render", "--check")
    assert result.returncode == 0, result.stdout


def test_every_vector_file_has_the_format_and_its_ids():
    suites = set()
    for path in sorted((bt.BLUEPRINT / "vectors").glob("*.json")):
        suite = json.loads(path.read_text(encoding="utf-8"))
        assert [key for key in suite if key != "data"] == ["suite", "function", "description", "cases"], path.name
        assert suite["suite"] == path.stem
        assert len({case["id"] for case in suite["cases"]}) == len(suite["cases"]) >= 10
        for case in suite["cases"]:
            assert list(case) == ["id", "input", "expect"], (path.name, case)
            assert ("value" in case["expect"]) != ("error" in case["expect"]), (path.name, case["id"])
        suites.add(f"V.{path.stem}")
        if "sample" in suite.get("data", {}):
            suites.add(f"V.{path.stem}-sample")
    assert suites == {test["id"] for test in CATALOG["tests"] if test["level"] == "vector"}


def test_the_search_sample_covers_every_value_and_every_pair_of_filter_and_order():
    suite = json.loads((bt.BLUEPRINT / "vectors" / "search.json").read_text(encoding="utf-8"))
    cases, data = {case["id"]: case["input"] for case in suite["cases"]}, suite["data"]
    requests = [
        (*cases[name].values(), order, page)
        for name in cases for order in data["orders"][cases[name]["query"]] for page in data["pages"][cases[name]["query"]]
    ]
    sample = [
        (*(asked := cases[one["case"]]).values(), data["orders"][asked["query"]][one["order"]], data["pages"][asked["query"]][one["page"]])
        for one in data["sample"]
    ]
    assert len(requests) == 2752 and len(sample) <= 50 and set(sample) <= set(requests)
    for place in range(5):
        assert {(one[0], one[place]) for one in sample} == {(one[0], one[place]) for one in requests}
    assert {(one[0], one[2], one[3]) for one in sample} == {(one[0], one[2], one[3]) for one in requests}


def vectors(name: str) -> tuple[dict, dict]:
    suite = json.loads((bt.BLUEPRINT / "vectors" / f"{name}.json").read_text(encoding="utf-8"))
    return {case["id"]: case for case in suite["cases"]}, suite["data"]


def test_the_list_sample_has_every_filter_and_every_pair_of_order_and_page():
    cases, data = vectors("list-product")
    assert {one["case"] for one in data["sample"]} == set(cases)
    pairs = {(order, page) for order in range(len(data["orders"])) for page in range(len(data["pages"]))}
    assert {(one["order"], one["page"]) for one in data["sample"]} == pairs
    ids = {row["id"] for row in data["rows"]}
    for case in cases.values():
        answer = case["expect"]["value"]
        assert len(answer["ids"]) == len(data["orders"])
        assert all(len(order) == len(set(order)) == answer["total"] and set(order) <= ids for order in answer["ids"])


def test_the_feel_product_has_one_result_per_combination():
    cases, data = vectors("feel-product")
    for case in cases.values():
        size = math.prod(len(data["values"][name]) for name in case["input"]["over"].values())
        assert len(case["expect"]["value"]) == size, case["id"]
    assert {one["case"] for one in data["sample"]} == set(cases)
    assert all(0 <= one["place"] < len(cases[one["case"]]["expect"]["value"]) for one in data["sample"])


@pytest.mark.parametrize("name", ["boundary-log", "pm-sequence"])
def test_a_sample_of_case_ids_names_cases(name):
    cases, data = vectors(name)
    assert len(set(data["sample"])) == len(data["sample"]) < len(cases)
    assert set(data["sample"]) <= set(cases)


def test_the_fault_schedule_follows_from_the_seed():
    events = "opened opened-due renewed renewed-due renewed-due held reminded overdue overdue returned".split()
    faults = "none again older rival kill lost-send lost-answer halt".split()
    for case in vectors("pm-schedule")[0].values():
        x = case["input"]["seed"]
        draws = []
        for _ in range(10 + 16 * 4):
            x = x * 48271 % 2147483647
            draws.append(x)
        for at, step in enumerate(case["expect"]["value"]["steps"], 1):
            instance, event, fault, k = draws[6 + at * 4:10 + at * 4]
            wanted = {"event": events[event % 10], "instance": ["i1", "i2"][instance % 2], "at": at, "fault": faults[fault % 8]}
            extra = {"kill": {"after": k % 10 % 5}, "halt": {"repair": ["retry", "skip"][k % 10 % 2]}}
            assert step == wanted | extra.get(wanted["fault"], {})


def jsonb_text(value) -> str:
    """The text PostgreSQL gives a jsonb value: keys by length, then bytes; numbers without an exponent."""
    if isinstance(value, dict):
        keys = sorted(value, key=lambda key: (len(key.encode()), key.encode()))
        return "{" + ", ".join(f"{jsonb_text(key)}: {jsonb_text(value[key])}" for key in keys) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(jsonb_text, value)) + "]"
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else format(Decimal(repr(value)), "f")
    return json.dumps(value, ensure_ascii=False)


def test_the_hash_chain_follows_from_its_formula():
    suite = json.loads((bt.BLUEPRINT / "vectors" / "hash-chain.json").read_text(encoding="utf-8"))
    before = "0" * 64
    for case in suite["cases"]:
        event = case["input"]
        fields = [event[name] for name in ("id", "subject", "type", "source", "correlation", "causation", "data", "time")]
        digest = hashlib.sha256(jsonb_text([before, *fields]).encode()).hexdigest()
        assert case["expect"]["value"] == {"predecessorHash": before, "hash": digest}, case["id"]
        before = digest
