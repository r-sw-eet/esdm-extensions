# C4 — cross-generator behavioral conformance (data + procedure)

This directory contains **no runner code** (its one script, `modules.py`, checks structure, see
the end). It holds the language-agnostic conformance artifacts, and this README specifies the
procedure a runner must implement. Each generator repo carries a **native runner** (its own language) that finds this
directory in the sibling checkout, builds and boots **its own** targets, executes
the scenario, and compares its normalized observations against the recorded golden
answers. Cross-stack conformance holds transitively: every stack that matches the
golden file matches every other.

```
conformance/
  scenarios/<app>.yaml            # what to fire (steps + checkpoints + applicable targets)
  registry.yaml                   # accepted divergences: (endpoint, field, reason[, targets])
  golden/<app>.observations.json  # the normative answers (recorded by the oracle runner)
  module-map.json, modules.schema.json, modules.py, test_modules.py  # the 1001 structure check
```

**A scenario belongs here only if its `model:` resolves inside a public repo of the
family.** A scenario is a domain surface written out in full - endpoints, payloads and
recorded responses - so one pointing at a private model publishes that domain while
staying unrunnable for everyone else. Keep private models and their scenarios in their
own repo.

Runners: `esdm-2-nimbus/scripts/conformance.ts` · `esdm-2-symfony/scripts/conformance.php`
(the oracle — carries `--record`) · `esdm-2-python/scripts/conformance_c4.py` ·
`esdm-2-opencqrs/scripts/conformance.sh` · `esdm-2-rust/scripts/conformance.sh` · `esdm-2-golang/scripts/conformance.sh` · `esdm-2-csharp/scripts/conformance.sh`.

> Mind the name in esdm-2-python: **`conformance_c4.py`** is the C4 runner, while that repo's
> `scripts/conformance.sh` is its *examples smoke gate* and does something else entirely.
> Everywhere else `scripts/conformance.sh` is the C4 entry point.

## Runner contract

1. **Applicability** — run each of your repo's targets that appears in the
   scenario's `targets:` list; skip the rest silently.
2. **Generate** from the canonical model (`model:` is workspace-relative; pass it
   explicitly — never use your repo's own example copy, they drift).
3. **Boot** the emitted compose, both files merged (`docker compose config`), since `compose.yaml` alone has no
   secrets and no console (blueprint R11-23), with only the `api` service published, on a
   host port that cannot collide with dev stacks or other runners
   (nimbus 1811x, symfony 1812x, python 1813x, opencqrs 1814x, rust 1815x, golang 1816x, csharp 1817x). Ready when
   `GET /health/ready` returns 200 (timeout 300 s). Run `down -v --remove-orphans` for your own
   compose project before `up` (a killed run leaves volumes whose rows leak into the next one) and
   tear down (`down -v`) after. A scenario with `wiring:` also starts the outbound mock (below)
   on a port of your range and passes `<SYSTEM>_BASE_URL`, a value for every credential of the wiring (without one nothing is
   sent, R11-24) and the route secrets to the app.
4. **Steps**, in order:
   - POST step: resolve `$NAME` placeholders from captures, send JSON, record
     `{step, endpoint: "POST <path>", status, body}`. If the step has
     `capture: NAME` and the response carries a string `id`, store it. A step
     without `capture:` stores it under the step's own name, so no raw id
     reaches the golden.
   - GET step: with `poll: true`, re-read every 1 s until the array has
     `min_rows` rows (default 1) and, with `row_has: { field: value }`, one of them
     has all these values, or until `poll_timeout` (default 45 s) elapses. With
     `capture:`, sort rows by canonical JSON and capture `capture_field`
     (default `id`) of the first row whose value is not already captured.
5. **Converge** — poll all checkpoints until two consecutive identical reads
   (1 s interval, 90 s timeout); while a list is empty, more than 2 s of
   identical reads, since its row may still be on the way. Then record them like steps
   (`checkpoint` instead of `step`). A scenario whose checkpoints include a
   POST runs its checkpoints once, in order: a POST checkpoint with
   `signed: true` sends the HMAC of 0010 (lowercase hex HMAC-SHA256 of the raw
   body, secret `c4-webhook-secret`, in the header the wiring names); `expect:`
   is the status it must answer; a GET checkpoint with `contains:` or `count:`
   is re-read until the event window holds that event or that many events.
   A missed `expect`, `contains` or `count` fails the run.
6. **Normalize** (exactly — golden files are byte-comparisons after this):
   - every captured value → `«NAME»` wherever it appears as a string;
   - object keys snake→camel (`_x` → `X`; keys without underscores unchanged);
   - list bodies sorted by their canonical JSON (lexicographically sorted keys),
     except the `items` of a query that declares a sort (0008): their order is
     part of the answer and is kept;
   - the checkpoint named `events`, and every other `GET _dev/events`: each row becomes
     `{aggregate: lowercased, aggregateId: masked, event: <last dot-segment,
     underscores→dashes, lowercased>, playhead: <as-is>, payload: <normalized>}`
     — the store event id and `recorded_on` are dropped; window order (newest
     first) is preserved.
7. **Compare** against `golden/<app>.observations.json`: flatten each record to
   `status` and `body...` field paths (`body.id`, `body[0].title`); the record
   key is `"<METHOD> <path>#<step-or-checkpoint-name>"`. Every differing field
   is a divergence `(endpoint, field, golden, got)`. Mask it iff a registry
   entry's `endpoint` and `field` globs match (fnmatch) and, when the entry has
   `targets:`, your target is listed. Unregistered divergences → exit 1.
   Values are compared exactly: `"10"` is not `10`, `true` is not `1`, and `10.0` is not
   `10` in every language that can tell them apart after reading the answer.
8. **`--record`** (oracle runner only): instead of comparing, write your
   normalized observations to `golden/<app>.observations.json`. Golden files
   only change deliberately, with the diff reviewed like a spec change.

## The outbound mock (0010)

A small HTTP server the runner starts next to the app. It serves `/<system>/...` for every
outbound system of the wiring, answers the first call of each capability with `500` and every
later one with `200`, and `GET /mock/<system>/calls` returns one object, `{capability, attempts}`,
for the capability called last (`{capability: null, attempts: 0}` before any call). That is
how the scenario sees a retry without a real provider. Ports: nimbus 18114/18115, python
18134/18135, opencqrs, rust, golang and csharp their api port + 9.

## Semantics notes

- Scenario steps never assert expected outcomes — rejection probes are ordinary
  steps; correctness is *agreement with golden*, not hardcoded expectations.
- Ids are server-minted and target-specific by design (ULID / UUIDv7 / UUID4);
  the capture placeholders are what make them comparable.
- Odd-id probes (todo, library): a mutate on an unknown id and on a malformed one (`bad$.~:@ü`,
  characters EventSourcingDB refuses in a subject) both answer 409 ILLEGAL_TRANSITION
  `"<command> is not allowed while \"undefined\""`. A `$` in a body is only replaced when a
  capture of that name follows it, so the probe keeps a dot after it. A command no state machine
  guards answers the same, never a 404 (directory, step `rename-unknown-company`).
- Taken identity (external-systems, step `list-company-again`): a create on a subject that already
  has events answers 409 `SUBJECT_NOT_PRISTINE` with the exact body of 1002 section 4. Only a
  create with a caller-assigned id can hit it, so todo and library (all ids minted) have no such
  step. The answer to a lost race depends on timing and is not recorded here; level 2 checks it.
- Since 1002 rules 10 to 17 and 1001 M16, every emitted compose runs an `api` and a `worker`
  service from one image (`APP_ROLE`). C4 still publishes only `api`; the worker runs the
  subscriptions the checkpoints wait for, so `up` starts both. Read model rows carry `_position`,
  which the query engine strips, so no golden answer changes.
- C4 is level 1. Level 2 (load conformance: concurrent writers, search narrowing, read-model
  indexes, odd inputs) is `esdm-bench conform`, see the esdm-bench README. Every generator must
  pass both, through its `scripts/conformance-full.sh`.
- Every order in a scenario is one the contract fixes. A step that makes a reaction or a timer write
  waits for that write (a polled GET) before the next step writes: events and timers of two
  instances have no order between them (1002 section 9).
- Keep scenarios under 50 events total: `/_dev/events` (proposal 1003) serves a
  50-row window and is the event-sequence tap.
- The registry is for *inherent* differences only (currently one: `playhead` is
  null on EventSourcingDB-backed stores, an integer on Postgres-backed ones).
  Behavioral differences get fixed in generators, not registered — the
  2026-07-12 harmonization removed every behavioral entry.

## The structure check (1001)

Besides the C4 data, this directory holds the one piece of code that is not a runner:
`modules.py`, the structure check of generator proposal
[1001](../proposals/1001-runtime-module-map.md) section 5. It reads the `modules.json` a generated
app emits at its root and compares it with `module-map.json` (1001 sections 2 and 4 as data);
`modules.schema.json` is the JSON Schema of `modules.json`.

```bash
python3 conformance/modules.py check <generated-app-dir> --mode report|enforce [--model <model dir>] [--json]
python3 conformance/modules.py skeleton --model <model dir> --generator <g> --target <t> --language <l> --event-store <s>
python3 -m pytest conformance/test_modules.py
```

`report` prints the findings and exits 0, `enforce` exits 1 on an error, an unreadable file exits
2. `--model` and `skeleton` need PyYAML.
