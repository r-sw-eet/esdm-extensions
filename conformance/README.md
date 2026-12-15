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

## Runner contract additions of 0.4

The scenarios of blueprint 0.4 are in [`scenarios/`](scenarios/) beside the others, with their golden answers in
`golden/`. A generator at 0.3 reads this repository at the tag `v0.3.1`, which holds none of them. A runner of 0.4 adds
the rules below to the contract above; everything not named here works as above.

### Where the scenarios come from

- A runner takes an **extra conformance folder** from an optional flag or environment variable
  (nimbus: `--extra=<dir>` or `C4_EXTRA_DIR`), such as a folder of scenarios that are not public yet. It never
  hard-codes a path.
- A scenario name is looked up in `conformance/` first, then in the extra folder: an extra
  scenario never shadows one of `conformance/`.
- A workspace-relative path of an extra scenario (`model:`, `wiring:`) resolves in the workspace
  when it exists there. Otherwise it resolves against the folder above the extra folder, with
  the path's first segment (the repo name) dropped:
  `esdm-extensions/examples/x/model` -> `<extra>/../examples/x/model`.
- Golden answers and the registry are read from the folder the scenario came from (registry:
  the one of `conformance/` when the extra folder has none).
- **No golden file yet:** a scenario of the extra folder without `golden/<name>.observations.json`
  is judged by its own expectations alone (`expect`, `contains`, `count`, `absent`, cases). The
  run says so and passes when every expectation holds. A scenario of `conformance/scenarios/` without a
  golden file still fails the run.
- `wiring:` goes to the generator only when the folder holds 0010 wiring (`outbound/` or
  `inbound/`); an `auth.yaml` beside it is found from the model (`<model>/../wiring/auth.yaml`).
- **Two runs on one machine** must not meet: a runner takes a port offset that moves every host
  port and a work folder of its own (nimbus: `C4_PORT_OFFSET` and `C4_WORK`, beside the compose
  project prefix `C4_PREFIX`).

### Tokens: `tokens:`, `as:`, `tenant:`, `bearer:`

- The runner makes a fresh **Ed25519 key pair** per target run, signs its test tokens with it
  (EdDSA JWT, no `kid`) and passes the public key as PEM in `AUTH_PUBLIC_KEY` to both roles. No
  identity provider runs.
- **An app that issues its own tokens** (0004 section 10, `auth.issue` in `auth.yaml`) gets the
  private half of that key pair as PEM (PKCS#8) in the variable `issue.privateKey` names
  (`${AUTH_PRIVATE_KEY}`).
- **`tokens:`** (scenario level) maps a token name to its **claims as written** (`sub`, `tenant`,
  `roles`, `act`, `aud`, ...). The runner adds `iat`, `exp` (one hour) and `aud`, the `audience`
  of the app's `auth.yaml`, unless the token names its own `aud` (the `wrong-aud` probe).
- **`as: <name>`** on a step or checkpoint sends `Authorization: Bearer <token of that name>`.
- **`tenant: <t>`** sends a runner token for an admin of tenant `<t>`: the subject
  `c4-admin-<t>`, the tenant `<t>`, and the model's `role-admins` actors (0004 section 6) as the
  actor claim, all under the claim names of `auth.yaml` (default `sub`, `tenant`, `roles`).
- **The default tenant `t-1`:** a call to `custom-fields/*` without `as:`, `tenant:` or `bearer:`,
  and every call of the custom run of `cases:`, carries the token of `tenant: t-1`, since 0003
  section 8 needs a caller with a tenant.
- **`bearer: <value>`** sends that value as the token after `$NAME` resolution (`bearer: $access`
  sends a token the app issued, captured from its sign-in answer).
- Precedence on one call: `bearer`, then `as`, then `tenant`, then the default tenant, else none.

### Captures

- `capture: { NAME: field, ... }` (map form) stores each named string field of a POST answer
  (`capture: { access: accessToken }`). The plain form stays as in the contract above.
- `$NAME` resolves the longest capture name first, so `$refresh2` is never read as `$refresh`.

### Uploads: `multipart:`, `files:`, `field-is-id:`

- **`multipart: { part: value, ... }`** sends the POST as `multipart/form-data` instead of JSON.
  A value `{ file, kind, size }` is a **file part** named after its key, with the file name
  `file` and `size` bytes (decimal units: `2KB` is 2000 bytes, `6MB` 6 000 000) that begin with
  the signature of `kind` (`png`, `jpeg`, `gif`, `pdf`, `exe` (an `MZ` header), `text`). Any
  other value is a **text part** holding the field's JSON text (0012 section 3), so `id: com-1`
  sends `"com-1"` and `logo: "file_01JFAKE"` sends a text part where a file belongs.
- A plain `body:` sent to a command with an upload field (`x-field-type: file|image` or
  `esdm-extensions.io/upload`) goes as multipart too, one JSON text part per field, since that
  route serves only `multipart/form-data` (0012 section 3).
- The runner mounts a **fresh host folder as the local upload store** of both roles, so it can
  look at the files.
- **`files: pending`** with `expect: N` counts the files the store still holds as pending (0012,
  blueprint R15-49); a request refused at the door leaves none.
- **`field-is-id: <field>`** beside `contains: <event>` on a `_dev/events` read: the newest such
  event's payload field is an id (a string of at most 128 id characters), never the file's bytes.

### `dev:` steps

- **`dev: <action>`** is `POST /_dev/<action>` with the step's other keys (all but `name`, `dev`,
  `expect`, `capture`, `absent`, `as`, `bearer`, `tenant`) as the JSON body: `advance-clock`
  (`minutes`, `days`), `verify-secret` (`key`, `candidate`),
  `rebuild-read-models`, `replay`, `verify-hashes` (`tables`). The app serves these only with the
  console switched on, like the rest of 1003.
- **`dev: logs`** is read by the runner, not the app: the logs of both roles of its compose
  project, as text.
- **`dev: last-token`** (`account`, `purpose`) is read by the runner too, since no `/_dev` route
  hands out a token (blueprint R15-28): an app that issues its own tokens runs with
  `SIGN_IN_DELIVERY_URL` pointing at the runner, so its default `deliverSignInToken` posts
  `{ account, purpose, token }` there (R15-93), and the answer is `{ token }`, the newest one of
  that account and purpose (waited for up to 15 seconds, since the delivery runs after the answer).
- `capture: NAME` on a dev step stores the answer when it is a string, or its single string field
  (`{ token }` of `last-token`).
- `expect` on a dev step: `ok` is a 2xx answer that does not say `ok: false`; `true` / `false` is
  the answer's `value` (or `ok`, or the answer itself).

### Flags: `flags: url`, `flags:` on a step, `wait: flags-refreshed`

- **`flags: url`** (scenario level) generates the app with the generator option `flags: url` (the
  flags section of 0002). The runner serves the values at the app's `FLAGS_URL`, one path per
  role (api, worker), and answers `{}` until a step sets them, so every flag starts off.
- **`flags: { name: bool, ... }`** on a step: from this step on the runner serves these values. When
  they differ from the values served so far, the runner first waits until the app is at rest
  (`GET /_dev/events` reads the same twice, so the reactions of earlier steps ran on the old
  values), then changes them and waits until every role has read them (a read that began after
  the change, at most 60 seconds). Then the step's call runs.
- **`wait: flags-refreshed`** waits for that read even when the step sets no new values. A step with
  `flags:` or `wait:` and no `post`, `get` or `dev` makes no call.

### Expectations (all steps and checkpoints)

A step, a checkpoint and a case may carry an expectation; every missed one fails the run. Plain
GET checkpoints are re-read until two equal reads meet it (or the converge timeout); a scenario
whose checkpoints carry `post`, `dev`, `files`, `as` or `tenant` runs them once, in order.

`expect: <number>` is the status (for `files:` the count). `expect: { ... }` reads its keys so:

| key                               | meaning                                                                                                                                                                                                    |
|-----------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `status`                          | the HTTP status                                                                                                                                                                                            |
| `code`                            | `details.errorCode` of the 1003 error envelope                                                                                                                                                             |
| `header`                          | the answer has this header (`Retry-After`)                                                                                                                                                                 |
| `field`, `rule`                   | one field issue (`details.issues`) with this field and rule                                                                                                                                                |
| `fields`                          | each entry, a field path or `{ field, rule }`, is one of the issues                                                                                                                                        |
| `total`                           | the answer's `total`                                                                                                                                                                                       |
| `ids`                             | the rows' `id`s; in order for a query that declares a sort, else as a set                                                                                                                                  |
| `rows`                            | each listed row is a subset of the answered row with the same `id`                                                                                                                                         |
| `events` (a number)               | the length of the answer list (`_dev/personal/<id>`)                                                                                                                                                       |
| `first-<field>`                   | that field of the first row                                                                                                                                                                                |
| `<event-name>` (on `_dev/events`) | the events of that name, oldest first: as many as listed, each entry a subset of the event's payload merged with its metadata (`caller`, 0004 section 8); a number instead of a list is how many there are |
| any other key                     | that key of the answer body (the public form, `{ capability, attempts }`)                                                                                                                                  |

A field path is the issue's path without its leading `data`: `customFields.tier`.
`absent: [ ... ]` (after `$NAME` resolution): none of the strings occurs in the answer.
`normalise: true` on a GET checkpoint (1004 section 4): the answer is a JSON document, compared with
the golden as parsed, so key order is free; and the bytes the app serves equal the file the
generator wrote under the same path (`openapi.json`).

### Field types: `cases:`, `runs:`, `custom-types:`, `custom-definitions:`

- **`runs: [model, custom]`** runs every row of `cases:` once per run (default `[model]`), after
  the steps and before the checkpoints.
- A **case** reuses the command and body of the scenario's first POST step, with the id
  `c4-<run>-<n>` (n counts from 1) and the case's `field` set to `value`: as a model field in the
  `model` run, inside `customFields` in the `custom` run. A file value makes the call multipart,
  with the file part named `<field>` or `customFields.<field>`. `{ repeat, times }` anywhere in
  a value is that string repeated.
- Before its cases, the **custom run** defines the tenant's named types (`custom-types:`, each
  entry the body of `custom-fields/define-type`) and fields (`custom-definitions:`, each the body
  of `custom-fields/define-field`) as the default tenant; each must answer 2xx.
- **A case expects**: with `fail: <rule>`, the status `status` (default 400) and, for a 400, an
  issue of the case's field with that rule (and `message`, when given). Without `fail`, a 200, and
  the query then answers `stored` (or `value`) at the field of the record's row; a file value is
  answered as a file id. The query is `read:` of the scenario, else the first GET checkpoint's
  path without its query string.
- **Both runs agree:** for each case, the runs give the same status, issue rule and message, and
  stored value. A difference fails the run.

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
