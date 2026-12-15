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
  security/                       # the 1008 security test set: checks, probe models, waivers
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
  (`minutes`, `days`; from 0.5 also `seconds`), `verify-secret` (`key`, `candidate`),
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
  a value is that string repeated (from 0.5 also in every `body:`, see the additions of 0.5).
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

## Runner contract additions of 0.5

The scenarios of blueprint 0.5 are in [`scenarios/`](scenarios/) beside the others: `rate-limits`, `framing`,
`challenge`, `key-ring`, `forget-after-restore`, `audit-log`, `second-factor`, `factor-claims`, `passkeys`,
`account-lock`, `early-token-end`, `safe-downloads`, `upload-scan` and `production-setup`. Each step that
checks a rule names its test ID (`R16-n.<name>`) in the comment above it. A generator at 0.3 reads this
repository at the tag `v0.3.1`, which holds none of them. A runner of 0.5 adds the rules below to the
contract and the additions of 0.4; everything not named here works as there.

The security test set of 1008 is not a C4 scenario: its checks, probe models and waivers are in
[`security/`](security/) (`checks.yaml`, `probe-model/` in own sign-in mode, `probe-model-key/` in key
mode, `security-waivers.yaml`). Each check names the probe model it runs on.

### Checkpoints run once

A scenario that uses any key of this section runs its checkpoints once, in order, as steps: a GET is
read once (a read may take a rate limit token), and only `within` or `poll` reads again. A scenario
that waits for an asynchronous result says so with `within`.

### The runner's clock

The runner keeps a copy of the app's clock: the system clock plus every `dev: advance-clock` it sent
since the app last started. A `boot:`, a `restore:` and `service: { start: api }` set it back to the
system clock, since the app keeps its offset in its process. `$totp:` codes and the relative times of
`tokens:` are read against this copy, and every scenario signs its tokens on it: an app with any 0.5
part checks token times (`iat`, `exp`, `nbf`) on its own clock while `DEV_CONSOLE=true`, and an app
without one checks only `exp` and `nbf` against the system clock, which a token that is ahead still
passes.

### Request headers: `headers:`

- **`headers: { <Name>: <value>, ... }`** on any request step sends these headers, after `$NAME`
  resolution of the values. They are added to the headers the runner sets itself (`Authorization`
  from `as:` or `bearer:`, `Content-Type`); a name the runner also sets is replaced.
- Example: `headers: { X-Forwarded-For: "203.0.113.7" }` (a forged client address).

### `boot:`

- **`boot: { env: { <NAME>: <value or null> }, files: { <path>: <text> }, expect-exit: <n>, log-contains: <text or list>, log-absent: [<text>] }`**,
  every field optional; `boot: {}` is a plain restart.
- It stops every app role (`api`, `worker`), keeps the stores and their volumes, and starts the roles
  again with the environment of the compose files plus `env` on top. A `null` value removes the
  variable. `files` writes each text into the app folder (the folder that holds `auth.yaml` and
  `rate-limits.yaml`), relative to it, mounted read-only into both roles at `/app/<path>`. Both hold for
  this boot only: the next `boot:` starts again from the compose environment and the generated files.
- Without `expect-exit` the step waits until `GET /health/ready` is 200 (300 s) and fails otherwise.
  With `expect-exit: <n>` it runs the roles without a restart policy, waits until the `api` role exits
  and checks the exit code; the next step that needs the app is then a `boot:` that starts it.
- `log-contains` and `log-absent` read that boot's log of the `api` role (case-insensitive
  substrings). Memory state (rate buckets, used challenges, the clock offset) is gone after a boot.
- Example: `boot: { env: { RATE_LIMIT_STORE: postgres }, expect-exit: 78, log-contains: RATE_LIMIT_STORE }`.

### `ops:` and its files

- **`ops: <verb>`** or **`ops: [<verb>, <arg>, ...]`** runs `ops <verb> <args>` in the running `api`
  container (as `docker compose exec`), with the api's own environment; only `migrate` gets the owner
  credentials of the migrate service.
- `expect` reads `exit` (the exit code), `output-contains` (a substring of its standard output and
  standard error), and every other key against the JSON the verb printed (the last line that parses
  as JSON), as for an HTTP body. `capture: { NAME: field }` takes a string field of that JSON.
- The runner mounts a fresh host folder at `/c4-ops` in the `api` container, keeps it across `boot:`,
  `snapshot:` and `restore:`, and sets `OPS_FILES_DIR=/c4-ops`, the one folder the `ops` verbs may read
  and write. A verb that reads or writes a file uses a path in it.
- Example: `ops: [forgotten-export, /c4-ops/forgotten.json]` with `expect: { exit: 0, exported: 2 }`.

### Proof of work: `challenge:`, `capture-challenge:`, `x-challenge:`

- **`challenge: <door>`** fetches `GET /challenge?door=<door>`, solves it (tries the numbers from 0 up
  to `maxnumber` until the SHA-256 of `salt` and the number in decimal is `challenge`), and sends the
  request with `X-Challenge` set to base64 of the JSON `{algorithm, challenge, number, salt, signature}`.
  The door may be another than the one the step posts to (the other-door probe).
- **`capture-challenge: <NAME>`** keeps that header value; **`x-challenge: $NAME`** sends a kept value
  again unchanged. A step with `challenge:` and `capture-challenge:` but no `post` or `get` only
  fetches, solves and keeps.
- Example: `{ post: newsletter/register, challenge: register, capture-challenge: P1, body: { id: s-1 } }`,
  later `{ post: newsletter/register, x-challenge: $P1, body: { id: s-2 }, expect: 403 }`.

### Second factor: `$totp:NAME`

- **`$totp:<NAME>`** stands anywhere a `$NAME` may, where NAME is a capture holding an
  `otpauth://totp/...` URI. It is the current RFC 6238 code of that URI's secret, algorithm, digits
  and period on the runner's clock (above), computed when the step is sent.
- Example: `body: { challenge: $CH1, code: $totp:T }`.

### Passkeys: `passkey:`

- **`passkey: register | sign-in`**, or the map
  `passkey: { ceremony: register | sign-in, origin: <origin>, resend: <NAME>, options-only: true, answer: <NAME> }`,
  beside it `capture-passkey: <NAME>`.
- The runner keeps one software authenticator per target run (ES256, attestation `none`, UV and UP
  set, resident keys). `register` posts `/auth/passkey/register-options` and `/auth/passkey/register`
  with the step's token. `sign-in` posts `/auth/passkey/sign-in-options` and `/auth/passkey/sign-in`
  with no token, answering with the first credential it holds. `origin` is the origin written into
  `clientDataJSON` (default the first of `issue.passkeys.origins`).
- `capture-passkey` keeps the options and the signed answer; `resend: NAME` posts a kept answer again
  unchanged; `options-only: true` only fetches the options (kept by `capture-passkey`); `answer: NAME`
  signs and posts an answer to kept options. `expect` and `capture` read the answer of the last request.
- **Wire shape:** the options are the options answer itself, or its `publicKey` or `options` field.
  The options doors get the body `{}`; `/register` and `/sign-in` get the credential's WebAuthn Level 3
  JSON (`id`, `rawId`, `type`, `response`, `clientExtensionResults`) as the whole body. A registration
  the app refuses is not kept by the authenticator.
- Example: `{ passkey: sign-in, capture-passkey: S1, capture: { A2: accessToken } }`, later
  `{ passkey: { ceremony: sign-in, resend: S1 }, expect: 401 }`.

### Restores: `snapshot:`, `restore:`

- **`snapshot: <name>`** dumps every store of the target run (the event store, the PostgreSQL
  database, MongoDB, the upload folder) while the app runs, under the name.
- **`restore: { name: <name>, parts: [personal] | all }`** stops the app roles, restores the named
  parts, starts the roles and waits for readiness. `all` is every store. `personal` is the tables of
  0003 and 0004 that hold personal data, secrets and sign-in state (`personal_events`,
  `personal_newest`, `personal_lookup`, `secrets`, `forgotten`, `sign_in_*`, `sessions`); the event
  store, the read store and every other table stay as they are.
- PostgreSQL is dumped with `pg_dump -Fc`; `personal` empties those tables and puts back their rows and
  sequences (`pg_restore --data-only`). MongoDB goes through `mongodump` and `mongorestore`.
  EventSourcingDB has no dump: its container stops for a moment and its volume is copied.
- Example: `{ snapshot: before-forget-1 }`, then `{ restore: { name: before-forget-1, parts: [personal] } }`.

### An OIDC issuer: `issuer: runner`, `logout-token:`

- **`issuer: runner`** (scenario level): the runner serves discovery and a key set over HTTP from a
  small container `c4issuer` of the run's compose project, reached by the app at
  `http://c4issuer:9002` and published on a port of the runner's range. It sets `AUTH_ISSUER` to that
  URL, `AUTH_ISSUER_INSECURE=true` and `DEV_CONSOLE=true`, and signs every token of `tokens:` and every
  `logout-token:` with an ES256 key of that set, with `kid` and with `iss` the issuer. The runner keeps
  the private key; the container holds the public key only. Without `issuer: runner`, tokens are
  signed as in 0.4 (Ed25519, `AUTH_PUBLIC_KEY`).
- **`logout-token: { sub, sid, jti, nonce, aud, events, iat, exp }`**, every field optional, posts
  `POST /auth/backchannel-logout` with the form body `logout_token=<JWT>`, signed by that issuer.
  Defaults: `iss` the issuer, `aud` the `logout.clientId` of `auth.yaml`, `iat` now, `exp` now plus
  120 s, `events` `{ "http://schemas.openid.net/event/backchannel-logout": {} }`, `jti` a fresh random
  value. A given field replaces its default; `null` leaves the claim out; `nonce` and `sid` are sent
  only when given. Times take the relative form of `tokens:` below.
- Example: `logout-token: { sub: null, sid: s-1, jti: j-3 }` (a `sid` without `sub`).

### Token times: `tokens:` with `iat` and `exp`

- In the claims of `tokens:`, `iat` and `exp` may be a number (Unix seconds), a relative time `now`,
  `now+<n>s` or `now-<n>s` (also `m`, `h`), or `null`.
- The runner signs a token when a step sends it, not once per scenario. It keeps a given `iat` and
  `exp` and adds them only when absent (`iat` now, `exp` `iat` plus one hour). A relative value is read
  on the runner's clock. `null` leaves the claim out (a token without `iat`).
- Example: `ann-old: { sub: p-1, roles: [member], iat: now-60s }`.

### Services and the scanner: `service:`, `scanner: clamd`, the file kind `eicar`

- **`service: { stop: <service> }`** or **`service: { start: <service> }`** stops or starts one service of
  the run's compose project (`docker compose stop` or `start`). `start` returns once the container
  runs, not once it is healthy.
- **`scanner: clamd`** (scenario level) adds the service `clamd` (the image `clamav/clamav`, pinned by
  digest in the runner, `StreamMaxLength` the model's largest `upload-max` plus 1 MB) to the compose
  project, on the app's network, never published, and waits for its `PONG` before the first step (up
  to 120 s, asked inside the container), since the app starts while its scanner is down. The image
  carries its signatures and the updater is off (`CLAMAV_NO_FRESHCLAMD=true`), so the run needs no
  network.
- **`{ file: <name>, kind: eicar }`** in `multipart:` is a file part of exactly the 68 bytes of the
  EICAR test string (`size` is ignored). It passes the 0012 kind check of `document` and `any` (valid
  UTF-8 text) and fails `image`.
- Example: `{ name: stop-scanner, service: { stop: clamd } }`, `brochure: { file: readme.txt, kind: eicar }`.

### The production setup: `compose: prod`, `port-open:`, `store-open:`, `ops-service:`

- **`compose: prod`** (scenario level): the runner starts `compose.prod.yaml` alone instead of the dev
  files, with `APP_DOMAIN=localhost`, a fresh throwaway value for every `${NAME:?}` the file names,
  and a fresh local folder as `RESTIC_REPOSITORY`. Ports 80 and 443 of the host must be free.
  Requests go to `https://localhost` through the proxy; the runner trusts the proxy's own CA for that
  name. A `get:` or `post:` path that starts with `http://` or `https://` is sent as that URL. There is
  no dev console: `dev:` steps fail in such a scenario.
- **`port-open:`** `<port>`, `{ port, proto: tcp | udp }` or a store name `api`, `postgres`, `mongo`,
  `eventstore` (the container port that service listens on). `expect: true | false` is whether the
  host answers on that port at `127.0.0.1` and at the host's outward address (a TCP connect; for UDP a
  QUIC long-header packet of a reserved version, 1200 bytes, which a QUIC server answers with a version
  negotiation). When only one of the two answers, the value is `mixed`, and both `true` and `false` miss.
- **`store-open: mongo | postgres | eventstore`** connects from a throwaway container on the compose
  network to that store without credentials (MongoDB: a `ping`, then `listDatabases`; PostgreSQL: the
  user `postgres` without a password; EventSourcingDB: a read without the API token). `expect: false`
  means every try was refused.
- **`ops-service: <name>`** runs `docker compose --profile ops run --rm <name>` once. `expect` reads
  `exit` and the JSON of its last output line, as for `ops:`.
- Example: `{ port-open: 443, expect: true }`, `{ ops-service: restore-test, expect: { exit: 0, ok: true } }`.

### Repeats and waits: `repeat:`, `within:`

- **`repeat: <n>`** sends the step's request n times in sequence; `expect` must hold for each answer.
- **`within: <duration>`** (`30s`, `2m`) on a GET re-reads every second until `expect` and `absent`
  hold, and fails after the duration.

### Expectations

The keys of 0.4 stay; `field` and `rule` also read an issue with only a rule when no `field` is given.
New keys:

| key                       | meaning                                                                                                                                                                                |
|---------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `headers`                 | each named header is present with exactly this value (names case-insensitive, values byte for byte after `$NAME` resolution; a header sent several times is its values joined by `, `) |
| `no-headers`              | each named header is absent                                                                                                                                                            |
| `body`                    | a map that is a subset of the JSON body (nested maps compared as subsets, lists and scalars exactly)                                                                                   |
| `items`                   | each listed entry is a subset of the answer's `items` entry at the same position, and the answer has exactly as many entries                                                           |
| `claims`                  | `{ <field>: { <claim>: <value> } }`: decodes the JWT payload of that string field of the answer, without checking it, and compares each claim exactly                                  |
| `same-as`                 | the body is byte-equal to the body of the named earlier step of this run                                                                                                               |
| `empty-body`              | `true`: the body has zero bytes                                                                                                                                                        |
| `exit`, `output-contains` | for `ops:` and `ops-service:`, see above                                                                                                                                               |

Example: `expect: { status: 200, headers: { X-Frame-Options: DENY }, no-headers: [Content-Disposition] }`.

### Captures and values

- The map form of `capture:` takes a dotted path: `capture: { CH1: details.challenge, RC1: recoveryCodes.0 }`
  (a number is a list index). It also reads error answers (`details.challenge` of a 401).
- A GET step with `poll`, `row_has` and `capture` takes `capture_field` from the row that matches
  `row_has`, not from the first row.
- `$NAME` resolves in paths, bodies and header values (`files/$LOGO`, `'attachment; filename="$PDF.pdf"'`).
- `{ repeat, times }` is allowed anywhere in a `body:` or a `multipart:` text part of every scenario,
  to build a body above a size limit.

### `dev:` additions

- `dev: advance-clock` also takes `seconds` (an integer from 1 to 86 400) beside `minutes` and `days`,
  as the 1003 dev route does: a bucket refills one token per 30 s and a TOTP step is 30 s.
- `dev: logs` takes `log-contains: <text or list>`: each must occur in the logs of the run
  (case-insensitive). `absent:` works as before.

### Order of reactions

A policy handles the events of different keys side by side (1002 section 9), so a scenario counts the
events of such a policy (`acknowledged: 3`) instead of listing them in order.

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
