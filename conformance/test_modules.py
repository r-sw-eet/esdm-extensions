"""Tests of conformance/modules.py, the 1001 structure check. Run: python3 -m pytest conformance/test_modules.py"""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modules  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIBRARY_MODEL = ROOT / "examples" / "library" / "model"
PROPOSAL = ROOT / "proposals" / "1001-runtime-module-map.md"
SCHEMA = Path(__file__).resolve().parent / "modules.schema.json"
SCRIPT = Path(__file__).resolve().parent / "modules.py"

PLAIN_MODEL = {
    "aggregates": [{"name": "task", "commands": ["add-task", "complete-task"]}],
    "readModels": [{"name": "tasks", "search": False}],
    "policies": [],
    "processManagers": [],
    "eventHandlers": [],
    "boundaries": [],
    "externalSystems": [],
}


def write_app(tmp_path: Path, doc: dict, with_sources: bool = True) -> Path:
    """Writes modules.json and, per module, one source file that defines every listed symbol."""
    app = tmp_path / "app"
    app.mkdir(exist_ok=True)
    for mod_id, entry in doc["modules"].items():
        if not with_sources:
            continue
        rel = f"src/{mod_id.replace('.', '_')}.src"
        path = app / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(f"fn {s.split('.')[-1]}()" for s in entry["functions"].values()) + "\n")
        entry["files"] = [rel]
    (app / "modules.json").write_text(json.dumps(doc, indent=2))
    return app


def library_doc(language: str = "rust", event_store: str = "postgresql") -> dict:
    model = modules.read_model(LIBRARY_MODEL)
    return modules.skeleton(model, "esdm-2-test", f"test-{modules.STORE_SHORT[event_store]}", language, event_store)


def codes(report: modules.Report, level: str = "error") -> list[str]:
    return [f.code for f in report.findings if f.level == level]


# ---- case and expansion ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("neutral", "style", "want"),
    [
        ("handle_or_halt", "camel", "handleOrHalt"),
        ("handle_or_halt", "snake", "handle_or_halt"),
        ("handle_or_halt", "pascal", "HandleOrHalt"),
        ("distance_m", "camel", "distanceM"),
        ("window.admit", "snake", "Window.admit"),
        ("window.admit", "camel", "Window.admit"),
        ("window.admit", "pascal", "Window.Admit"),
        ("decide_charge_fine", "camel", "decideChargeFine"),
        ("run", "pascal", "Run"),
    ],
)
def test_cased(neutral: str, style: str, want: str) -> None:
    assert modules.cased(neutral, style) == want


def test_per_item_modules_and_functions_come_from_the_model() -> None:
    required = modules.required_structure(modules.load_map(), PLAIN_MODEL)
    assert required["aggregate.task"]["decide_add_task"] is True
    assert required["aggregate.task"]["run_complete_task"] is True
    assert required["projection.tasks"] == {"key_tasks": True, "project_tasks": True}
    assert not any(mod.startswith("policy.") for mod in required)


def test_concern_gated_functions_are_not_required_without_the_concern() -> None:
    required = modules.required_structure(modules.load_map(), PLAIN_MODEL)
    assert required["process"]["on_event"] is False
    assert required["boundary"]["guard"] is False
    assert required["app"]["send"] is False
    assert required["query"]["stem"] is False
    assert required["store"]["query"] is False
    assert required["app"]["ops_retry_instance"] is True
    library = modules.required_structure(modules.load_map(), modules.read_model(LIBRARY_MODEL))
    assert library["process"]["on_event"] and library["boundary"]["guard"]
    assert library["app"]["send"] and library["query"]["stem"]


def test_section_4_names_for_the_library_model() -> None:
    model = modules.read_model(LIBRARY_MODEL)
    subs = {(s["kind"], s["item"]): s for s in modules.expected_subscriptions(modules.load_map(), model)}
    assert subs[("policy", "block-on-fee")] == {
        "id": "policy_block_on_fee_1", "kind": "policy", "item": "block-on-fee", "start": "end"}
    assert subs[("projection", "fines")]["id"] == "fines_1"
    assert subs[("projection", "fines")]["start"] == "beginning"
    assert subs[("process", "loan-watch")]["id"] == "pm_loan_watch_1"
    assert subs[("handler", "send-loan-reminder")]["id"] == "handler_send_loan_reminder_1"
    coll = modules.expected_collections(modules.load_map(), model)
    assert coll["processInbox"] == {"loan-watch": "pm_loan_watch_inbox"}
    assert coll["rows"]["catalog"] == "rm_catalog"


def test_read_model_reads_the_library_example() -> None:
    model = modules.read_model(LIBRARY_MODEL)
    assert "fine" in [a["name"] for a in model["aggregates"]]
    assert {"name": "catalog", "search": True} in model["readModels"]
    assert model["processManagers"] == ["loan-watch"]
    assert model["boundaries"] and model["externalSystems"]


# ---- a complete app passes -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("language", "event_store"),
    [("rust", "postgresql"), ("typescript", "eventsourcingdb"), ("php", "postgresql"),
     ("python", "eventsourcingdb"), ("java", "postgresql"), ("csharp", "eventsourcingdb")],
)
def test_complete_app_passes_enforce(tmp_path: Path, language: str, event_store: str) -> None:
    app = write_app(tmp_path, library_doc(language, event_store))
    report, _ = modules.run_check(app, "enforce", LIBRARY_MODEL)
    assert report.errors == []
    assert modules.main(["check", str(app), "--mode", "enforce", "--model", str(LIBRARY_MODEL)]) == 0


def test_check_takes_the_file_path_too(tmp_path: Path) -> None:
    app = write_app(tmp_path, library_doc())
    report, _ = modules.run_check(app / "modules.json", "enforce")
    assert report.errors == []


# ---- each kind of finding --------------------------------------------------------------------


def test_missing_module_fails_enforce_and_passes_report(tmp_path: Path) -> None:
    doc = library_doc()
    del doc["modules"]["failure"]
    app = write_app(tmp_path, doc)
    report, _ = modules.run_check(app)
    assert ("missing-module", "failure") in [(f.code, f.module) for f in report.errors]
    assert modules.main([str(app), "--mode", "report"]) == 0
    assert modules.main([str(app), "--mode", "enforce"]) == 1


def test_missing_per_item_module(tmp_path: Path) -> None:
    doc = library_doc()
    del doc["modules"]["policy.block-on-fee"]
    report, _ = modules.run_check(write_app(tmp_path, doc))
    assert ("missing-module", "policy.block-on-fee") in [(f.code, f.module) for f in report.errors]


def test_missing_required_function(tmp_path: Path) -> None:
    doc = library_doc()
    del doc["modules"]["failure"]["functions"]["read_or_halt"]
    del doc["modules"]["aggregate.fine"]["functions"]["decide_pay_fine"]
    report, _ = modules.run_check(write_app(tmp_path, doc))
    found = {(f.code, f.module, f.function) for f in report.errors}
    assert ("missing-function", "failure", "read_or_halt") in found
    assert ("missing-function", "aggregate.fine", "decide_pay_fine") in found


def test_free_standing_events_and_bound_commands_are_a_unit_of_the_context() -> None:
    model = modules.read_model(ROOT / "examples" / "courses" / "model")
    assert [a["name"] for a in model["aggregates"]] == ["course", "enrolment", "invoice", "notice"]
    assert model["aggregates"][1]["commands"] == ["book-guest", "book-seat", "release-seat"]


def test_gated_function_may_be_left_out_when_the_model_lacks_the_concern(tmp_path: Path) -> None:
    doc = modules.skeleton(copy.deepcopy(PLAIN_MODEL), "g", "t-esdb", "typescript", "eventsourcingdb")
    assert "on_event" not in doc["modules"]["process"]["functions"]
    assert doc["modules"]["process"]["files"] == []
    app = write_app(tmp_path, doc)
    doc = json.loads((app / "modules.json").read_text())
    doc["modules"]["process"]["files"] = []
    (app / "modules.json").write_text(json.dumps(doc))
    report, _ = modules.run_check(app, "enforce")
    assert report.errors == []


def test_wrong_symbol_case(tmp_path: Path) -> None:
    doc = library_doc("typescript", "eventsourcingdb")
    doc["modules"]["failure"]["functions"]["handle_or_halt"] = "handle_or_halt"
    doc["modules"]["subscription"]["functions"]["window.admit"] = "window.admit"
    report, _ = modules.run_check(write_app(tmp_path, doc))
    found = {(f.code, f.function) for f in report.errors}
    assert ("wrong-symbol", "handle_or_halt") in found
    assert ("wrong-symbol", "window.admit") in found


@pytest.mark.parametrize(
    ("symbol", "neutral", "fits"),
    [
        ("HandleOrHalt", "handle_or_halt", True),
        ("main", "main", True),
        ("Registry.Register", "register", True),
        ("LoadCursor", "load", True),
        ("SignatureOK", "signature_ok", True),
        ("handleOrHalt", "handle_or_halt", False),
        ("Main", "main", True),
        ("Loader", "load", False),
        ("TryOrHalt", "handle_or_halt", False),
    ],
)
def test_go_takes_its_package_forms(symbol: str, neutral: str, fits: bool) -> None:
    want = modules.cased(neutral, "pascal")
    assert modules.symbol_fits(symbol, want, neutral, "go") is fits
    assert modules.symbol_fits(symbol, want, neutral, "csharp") is (symbol == want)


def test_old_name_is_a_wrong_symbol(tmp_path: Path) -> None:
    doc = library_doc("rust")
    doc["modules"]["failure"]["functions"]["handle_or_halt"] = "try_or_halt"
    report, _ = modules.run_check(write_app(tmp_path, doc))
    assert ("wrong-symbol", "handle_or_halt") in {(f.code, f.function) for f in report.errors}


def test_listed_file_must_exist_and_hold_the_symbol(tmp_path: Path) -> None:
    doc = library_doc()
    app = write_app(tmp_path, doc)
    written = json.loads((app / "modules.json").read_text())
    written["modules"]["store"]["files"].append("src/gone.rs")
    (app / written["modules"]["cursor"]["files"][0]).write_text("fn load()\nfn save()\n")
    (app / "modules.json").write_text(json.dumps(written))
    report, _ = modules.run_check(app)
    found = {(f.code, f.module, f.function) for f in report.errors}
    assert ("missing-file", "store", None) in found
    assert ("symbol-not-in-files", "cursor", "carry_over") in found
    assert ("symbol-not-in-files", "cursor", "load") not in found


def test_symbol_match_is_a_whole_word(tmp_path: Path) -> None:
    doc = library_doc()
    app = write_app(tmp_path, doc)
    written = json.loads((app / "modules.json").read_text())
    (app / written["modules"]["reaction"]["files"][0]).write_text("fn causation_id_v2()\nfn minted_id()\n")
    report, _ = modules.run_check(app)
    assert ("symbol-not-in-files", "causation_id") in {(f.code, f.function) for f in report.errors}


def test_module_with_required_functions_needs_files(tmp_path: Path) -> None:
    report, _ = modules.run_check(write_app(tmp_path, library_doc(), with_sources=False))
    assert ("missing-file", "store") in {(f.code, f.module) for f in report.errors}


def test_unknown_function_and_module_are_warnings(tmp_path: Path) -> None:
    doc = library_doc()
    doc["modules"]["write"]["functions"]["helper_thing"] = "helper_thing"
    doc["modules"]["metrics"] = {"files": [], "functions": {}}
    report, _ = modules.run_check(write_app(tmp_path, doc), "enforce")
    assert ("unknown-function", "helper_thing") in {(f.code, f.function) for f in report.warnings}
    assert ("unknown-module", "metrics") in {(f.code, f.module) for f in report.warnings}
    assert report.errors == []


def test_per_item_module_without_a_model_item_is_an_error(tmp_path: Path) -> None:
    doc = library_doc()
    doc["modules"]["policy.ghost"] = {"files": [], "functions": {}}
    report, _ = modules.run_check(write_app(tmp_path, doc))
    assert ("unknown-module", "policy.ghost") in {(f.code, f.module) for f in report.errors}


def test_old_subscription_ids_fail(tmp_path: Path) -> None:
    doc = library_doc()
    for sub in doc["names"]["subscriptions"]:
        if sub["kind"] == "policy":
            sub["id"] = f"policy.{sub['item']}"
    report, _ = modules.run_check(write_app(tmp_path, doc))
    messages = [f.message for f in report.errors if f.code == "wrong-subscriptions"]
    assert any("policy.block-on-fee" in m and "policy_block_on_fee_1" in m for m in messages)


def test_missing_extra_and_duplicate_subscriptions(tmp_path: Path) -> None:
    doc = library_doc()
    subs = doc["names"]["subscriptions"]
    subs[:] = [s for s in subs if s["item"] != "fines"]
    subs.append({"id": "ghost_1", "kind": "projection", "item": "ghost", "start": "beginning"})
    subs.append({"id": "catalog_1", "kind": "handler", "item": "send-loan-reminder", "start": "end"})
    report, _ = modules.run_check(write_app(tmp_path, doc))
    messages = " | ".join(f.message for f in report.errors if f.code == "wrong-subscriptions")
    assert "no projection subscription for 'fines'" in messages
    assert "'ghost_1'" in messages
    assert "listed twice" in messages
    assert "'catalog_1' is used twice" in messages


def test_projection_must_start_at_the_beginning(tmp_path: Path) -> None:
    doc = library_doc()
    doc["names"]["subscriptions"][0]["start"] = "end"
    report, _ = modules.run_check(write_app(tmp_path, doc))
    assert any("starts at 'end'" in f.message for f in report.errors)


def test_names_of_section_4(tmp_path: Path) -> None:
    doc = library_doc()
    names = doc["names"]
    names["collections"]["subscriptions"] = "event_handling_progress"
    names["collections"]["processInbox"] = {}
    del names["eventStore"]
    names["roles"] = ["all"]
    names["services"] = ["api", "postgres"]
    names["ops"] = ["status", "retry"]
    names["healthStatus"] = ["subscriptions"]
    report, _ = modules.run_check(write_app(tmp_path, doc))
    messages = " | ".join(f.message for f in report.errors if f.code == "wrong-name")
    for part in ("collections.subscriptions", "collections.processInbox", "eventStore is None",
                 "roles are", "services lack ['worker']", "ops subcommands", "/health status lacks"):
        assert part in messages


def test_old_health_keys_beside_the_new_ones_are_fine(tmp_path: Path) -> None:
    doc = library_doc()
    doc["names"]["healthStatus"].append("eventSourcingDB")
    report, _ = modules.run_check(write_app(tmp_path, doc), "enforce")
    assert report.errors == []


def test_eventsourcingdb_target_with_postgres_names_warns(tmp_path: Path) -> None:
    doc = library_doc("rust", "eventsourcingdb")
    doc["names"]["eventStore"] = {"table": "eventstore", "appendLock": 4711, "notifyChannel": "eventstore"}
    report, _ = modules.run_check(write_app(tmp_path, doc), "enforce")
    assert "wrong-name" in codes(report, "warning")
    assert report.errors == []


def test_model_section_is_compared_with_the_model(tmp_path: Path) -> None:
    doc = library_doc()
    doc["model"]["policies"].remove("stock-first-copy")
    del doc["modules"]["policy.stock-first-copy"]
    doc["names"]["subscriptions"] = [s for s in doc["names"]["subscriptions"] if s["item"] != "stock-first-copy"]
    app = write_app(tmp_path, doc)
    report, _ = modules.run_check(app)
    assert report.errors == []
    report, _ = modules.run_check(app, model_dir=LIBRARY_MODEL)
    assert [f.code for f in report.errors] == ["model-mismatch"]


# ---- shape and exit codes --------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.pop("names"),
        lambda d: d.update(format="modules/v0"),
        lambda d: d.update(language="cobol"),
        lambda d: d.update(readStore="postgresql"),
        lambda d: d["model"].pop("boundaries"),
        lambda d: d["model"]["aggregates"].append({"name": "X Y", "commands": []}),
        lambda d: d["modules"]["store"].update(extra=1),
        lambda d: d["modules"]["store"]["functions"].update({"Load": "load"}),
        lambda d: d["names"]["subscriptions"].append({"id": "x"}),
        lambda d: d["names"].update(eventStore={"table": "eventstore"}),
        lambda d: d.update(surprise=True),
        lambda d: d.pop("generatorVersion"),
        lambda d: d.pop("blueprint"),
        lambda d: d.update(blueprint="0.3"),
        lambda d: d.update(generatorVersion="0.2.4"),
        lambda d: d.update(target="test"),
        lambda d: d.update(target="test-esdb"),
    ],
)
def test_bad_shape(tmp_path: Path, mutate) -> None:
    doc = library_doc()
    mutate(doc)
    path = tmp_path / "modules.json"
    path.write_text(json.dumps(doc))
    report, _ = modules.run_check(path)
    assert "bad-shape" in codes(report)


def test_a_generator_patch_of_its_own_is_allowed(tmp_path: Path) -> None:
    doc = library_doc()
    doc["generatorVersion"] = "0.3.7"
    path = tmp_path / "modules.json"
    path.write_text(json.dumps(doc))
    report, _ = modules.run_check(path)
    assert "bad-shape" not in codes(report)


def test_unreadable_file_exits_2(tmp_path: Path) -> None:
    assert modules.main([str(tmp_path / "nothing.json")]) == 2
    bad = tmp_path / "modules.json"
    bad.write_text("{not json")
    assert modules.main([str(bad), "--mode", "enforce"]) == 2


def test_cli_json_output(tmp_path: Path) -> None:
    doc = library_doc()
    del doc["modules"]["cursor"]
    app = write_app(tmp_path, doc)
    run = subprocess.run([sys.executable, str(SCRIPT), "check", str(app), "--mode", "enforce", "--json"],
                         capture_output=True, text=True)
    assert run.returncode == 1
    out = json.loads(run.stdout)
    assert out["target"] == "test-postgres" and out["mode"] == "enforce"
    assert {"code": "missing-module", "module": "cursor",
            "message": "module of 1001 section 2 is not listed"} in out["errors"]
    assert out["warnings"] == []


def test_cli_skeleton_is_complete() -> None:
    run = subprocess.run([sys.executable, str(SCRIPT), "skeleton", "--model", str(LIBRARY_MODEL),
                          "--generator", "esdm-2-rust", "--target", "rust-postgres", "--language", "rust",
                          "--event-store", "postgresql"], capture_output=True, text=True, check=True)
    doc = json.loads(run.stdout)
    assert doc["app"] == "library"
    assert doc["names"]["eventStore"]["appendLock"] == 4711
    assert doc["modules"]["app"]["functions"]["ops_skip_instance"] == "ops_skip_instance"


# ---- the map, the schema and the proposal agree ----------------------------------------------


def _sections(text: str) -> dict[int, str]:
    parts = re.split(r"^#### M(\d+) ", text, flags=re.M)
    sections = {int(parts[i]): parts[i + 1] for i in range(1, len(parts) - 1, 2)}
    last = max(sections)
    sections[last] = sections[last].split("\n### ", 1)[0]
    return sections


def test_map_matches_section_2_of_1001() -> None:
    sections = _sections(PROPOSAL.read_text(encoding="utf-8"))
    module_map = modules.load_map()
    assert sorted(sections) == sorted(m["number"] for m in module_map["modules"]) == list(range(1, 17))
    for entry in module_map["modules"]:
        text = sections[entry["number"]]
        heading_id = re.match(r"`([^`]+)`", text).group(1)
        assert heading_id.split(".")[0] == entry["id"].split(".")[0], entry["id"]
        for neutral in entry["functions"]:
            plain = neutral.replace("<aggregate>", "<name>")
            assert f"`{plain}`" in text or f"`{plain} " in text, f"M{entry['number']} {neutral} not in 1001"


def test_map_names_match_section_4_of_1001() -> None:
    text = PROPOSAL.read_text(encoding="utf-8")
    section = text.split("### 4. Names that operators see", 1)[1].split("### 5.", 1)[0]
    names = modules.load_map()["names"]
    for template in list(names["subscriptionIds"].values()) + [
        names["collections"]["subscriptions"], names["collections"]["inboundCalls"],
        names["collections"]["rows"], names["collections"]["processInstances"],
        names["collections"]["processInbox"],
    ]:
        assert f"`{template}`" in section, template
    for word in names["roles"] + names["services"] + names["healthStatus"]:
        assert f"`{word}`" in section, word
    for command in names["ops"]:
        assert f"`{command}`" in section or f"{command}`" in section, command


def test_schema_agrees_with_the_map() -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    module_map = modules.load_map()
    assert set(schema["properties"]["language"]["enum"]) == set(module_map["languages"])
    assert schema["properties"]["format"]["const"] == modules.FORMAT
    assert schema["properties"]["readStore"]["const"] == module_map["names"]["readStore"]
    pattern = schema["properties"]["modules"]["propertyNames"]["pattern"]
    assert pattern == modules.FIXED_MODULE_PATTERN.pattern
    fixed = [m["id"] for m in module_map["modules"] if "." not in m["id"]]
    assert all(re.match(pattern, mod) for mod in fixed)


def test_skeleton_validates_against_the_schema() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    for language, store in (("rust", "postgresql"), ("typescript", "eventsourcingdb")):
        jsonschema.validate(library_doc(language, store), schema)
