# Generator Proposal 1003: The Domain Console Contract

- **Status:** Draft / proposed (not part of upstream ESDM), see *Implementation status*
- **Target:** a *runtime HTTP contract* exposed by generated applications — **no schema change,
  no new kind**; nothing in the ESDM model itself changes
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** applications generated *from* an ESDM model (any target stack); the model files
  themselves are untouched
- **Related:** carries [0001](0001-aggregate-state-machine.md) lifecycles and
  [0002](0002-feel-rule-expressions.md) FEEL guards to the UI; the
  [2001](2001-bpmn-to-esdm-mapper.md) authoring diagram is served for round-tripping

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked.

## Summary

A generated event-sourced application is verified by *using* it: send a command, watch it become
an event, see the read models update. That calls for a small **domain console** UI — and the
console should not have to care which stack the generator targeted.

This proposal fixes the **wire contract between a generated application and a stack-agnostic
domain console**: the (already uniform) domain surface, plus three development-only endpoints —

| Endpoint            | Returns                                                                          |
|---------------------|----------------------------------------------------------------------------------|
| `GET /_dev/catalog` | the **catalog** — a JSON self-description of the app derived from the ESDM model |
| `GET /_dev/bpmn`    | the authoring BPMN diagram (2001), if the app was authored top-down              |
| `GET /_dev/events`  | the newest slice of the **raw event stream**, in a uniform row shape             |

and permissive CORS while the console is switched on, so it can run on another origin. Both are **off** unless the
environment says `DEV_CONSOLE=true` (section 6).

Any conforming app can be driven by any conforming console. The reference consumer is
**esdm-vue-reader** (a Vue 3 viewer); the producers are the targets of the ESDM toolchain's
generators.

## Motivation

Two forces meet here:

1. **The console must exist.** Domain experts and developers need to exercise the generated app
   — fire commands, inspect the append-only log, watch projections — *before* any end-user UI
   is built. The generator knows everything needed to render such a console from the model.
2. **The console must not be per-target.** A generator with N target stacks (possibly written in
   N languages) would otherwise embed N copies of the same UI as string templates — the worst
   kind of duplication. And the *stores* differ per target (PostgreSQL event-store table here,
   EventSourcingDB there), so a shared console cannot talk to storage directly.

The consequence: **stack independence has to live at the HTTP level.** Each generated app exposes
the same small, read-mostly surface; one console implementation consumes it. The generator emits
per-app *data* (the catalog, the diagram) instead of per-app *UI*.

This extends the pipeline picture by one layer at the far end:

```
BPMN / DMN ──2001──▶ ESDM (core + 0001 + 0002) ──generator──▶ app ──1003──▶ console / viewer
(authoring)          (intermediate representation)          (runtime)      (one UI, all targets)
```

## Specification

Conformance keywords **must** / **should** / **may** are used in the RFC-2119 sense.
A JSON value marked `T|null` is present but nullable; consumers **must** ignore unknown
extra fields anywhere in the contract, so producers can extend it additively.

### 1. Domain surface (normative recap)

The contract builds on the uniform route scheme generated apps already share:

- `POST /<context>/<command>` — JSON body per the command's fields. Success is 2xx; a
  creating command returns `{ "id": "<new aggregate id>" }`. A rejected domain rule
  (0001 transition, 0002 guard or invariant, 0007 boundary) is `409`. Every error has one shape:
  `{ "error": "<class>", "message": "<human-readable reason>", "details": { "errorCode": "<code>", … } }`,
  for example `"error": "CONFLICT"` with `"errorCode": "ILLEGAL_TRANSITION"`. A path the app does not have is `404` with `NOT_FOUND`.
  The exact bodies of a taken identity and of a lost race, and the `/health` routes, are fixed by
  [1002](1002-runtime-contract.md).
- `GET /<context>/<query>`: every query returns `{ "items": [ … ], "total": <n> }`
  ([0008](0008-query-parameters.md) §5). A list query has a page of rows in `items`, a one-row query one row or
  none. Parameters are query-string values (e.g. `?id=…`).

Row keys are **the app's own naming** — see the catalog rule below.

### 2. `GET /_dev/catalog` — the catalog

Returns `application/json`, describing everything a console needs to render itself:

```jsonc
{
  "domain": "todo",                    // the model's domain name
  "contexts": [
    {
      "name": "tasks",                 // bounded context (also the route prefix)
      "commands": [
        {
          "name": "accept-quote",
          "lifecycle": "create" | "mutate" | "delete",
          "path": "/tasks/accept-quote",     // POST here
          "fields": [
            {
              "name": "id",
              "type": "string" | "boolean" | "integer" | "number" | "array" | "object",
              "feel": null | {               // 0002-derived input hints for this field
                "temporal": null | "date" | "datetime",
                "values": ["sent", "42"],    // literals the guards compare against
                "rules":  ["validUntil >= today()"]
              }
            }
          ],
          "guard": null | {                  // 0001-derived admit guard, for display
            "from": ["sent"],
            "when": null | "validUntil >= today()"
          }
        }
      ],
      "queries": [
        {
          "name": "list-tasks",
          "path": "/tasks/list-tasks",
          "kind": "list" | "get",
          "params": [                        // page and pageSize are among them on a list query (0008)
            { "name": "id", "type": "string", "required": true,
              "default": null, "maximum": null, "enum": null }
          ],
          "readModel": "tasks",
          "search": {                        // 0009, absent when the read model is no search index
            "fields": [ { "name": "title", "weight": 3 } ],
            "settings": {                    // named like the annotations, with the defaults filled in
              "search-prefix": null | 3,                         // null: off
              "search-typos": null | [5, 9],                     // null: off
              "search-second-spelling": true | false,
              "search-synonyms": [ ["auto", ["kfz", "pkw"]] ],   // [] when there are none
              "search-stemming": "off" | "light",
              "search-prefixes": null | ["branchTitles"]         // the branch fields; null: off
            },
            "facets": ["district"],          // [] when the query has none
            "near": true | false             // whether the query takes near
          }
        }
      ],
      "readModels": [
        {
          "name": "tasks",
          "columns": [
            { "name": "title", "type": "string", "identity": false }
          ],
          "listPath": null | "/tasks/list-tasks",   // the list query feeding this table
          "stateMachine": null | {                  // 0001, when the rows carry a status
            "statusColumn": "status",
            "initial": "draft",
            "states": [ { "name": "draft", "final": false } ],
            "admits": [
              { "command": "accept-quote", "from": ["sent"],
                "when": null | "validUntil >= today()", "to": null | "accepted" }
            ]
          }
        }
      ]
    }
  ],
  "externalSystems": [                   // 0010, absent when the model has no external system
    {
      "name": "psp",
      "direction": "inbound" | "outbound" | "bidirectional",
      "category": null | "payment",
      "capabilities": [                  // every capability of the model, in its order
        { "name": "create-charge", "wired": "call", "method": "POST", "path": "/charges" },
        { "name": "receive-payment-settled", "wired": "route", "method": "POST",
          "path": "/hooks/psp/payment-settled" },
        { "name": "refund", "wired": "stub" }          // neither a call nor a route is declared
      ],
      "routes": [                        // the inbound routes of the system, [] when it has none
        { "capability": "receive-payment-settled", "path": "/hooks/psp/payment-settled",
          "command": "settle-payment" }
      ]
    }
  ]
}
```

- `identity` is true for the column that is the row's key: the first property of the read model's schema.
- `listPath` is the first list query of the read model, in the order of the model, that needs no parameter (none is
  required without a default). It is null when there is none.
- `fields` of a command are those of its `data`; a command bound to a boundary (0007) stands among the commands of
  its context with the lifecycle `create`.

`wired` is `call` when the capability has both a call and a route. `path` of a call is the one of the
wiring file, without the base URL.

**The column-name rule:** `readModels[].columns[].name` **must** be spelled exactly as the app's
own query responses spell the row keys — the catalog describes *this app*, not the abstract
model. (The reference Postgres target returns snake_case columns, the Mongo target camelCase;
each app's catalog matches itself, and the console never needs to know.)

The `feel` hints exist so a console can offer *rule-conform* inputs: a field compared against
`today()`/`now()` in any 0002 guard is temporal; literals it is compared or `in`-tested against
become suggested values; `rules` carries the source expressions for display.

### 3. `GET /_dev/bpmn` — the authoring diagram

Returns the app's authoring BPMN 2.0 XML (`application/xml`) — the file the 2001 mapper consumed
— or an empty body when the app was not authored from BPMN. Consoles use it to show/edit the
diagram; writing changes back goes through the authoring workflow (export → `bpmn:map` →
regenerate), **not** through this endpoint.

### 4. `GET /_dev/events` — the raw event stream

Returns `application/json`: an array of the **newest events first**, the newest 50
at most. Each row:

```jsonc
{
  "id": "137",                  // store-assigned event id (string or integer)
  "aggregate": "task",          // the aggregate the event belongs to
  "aggregate_id": "0197…",      // the aggregate instance
  "playhead": 3 | null,         // per-aggregate sequence, when the store tracks one
  "event": "task-added",        // the stack's event-type identifier, display-only
  "payload": { … },             // the event's business data
  "recorded_on": "2026-07-07T09:15:00Z"   // store timestamp, display-only string
}
```

The shape is deliberately lowest-common-denominator: every event store has these facts, even if
it names them differently. `playhead` is `null` where the store has no per-subject sequence;
`event` formats differ per stack and consumers **must** treat them as opaque labels.

### 5. CORS

While the console is switched on (section 6) the app **must** answer cross-origin requests on the whole
contract surface (domain routes *and* `/_dev/*`): allow any origin, methods `GET, POST, OPTIONS`,
the `Content-Type` request header, and answer `OPTIONS` preflights with 2xx. Without this, a
console served from another origin (its own dev server) cannot connect. While it is switched off the app
sends no CORS header at all.

### 6. The switch: `DEV_CONSOLE`

`/_dev/*` exposes the raw event log and the model's inner structure, so it is off unless somebody asks for it.

- The environment variable `DEV_CONSOLE` switches it on, with the value `true` exactly. Absent or with any other
  value it is off.
- Off means: every `/_dev/*` path answers like a path that does not exist, and section 5 does not apply. That answer is
  `404` with the body `{"error": "NOT_FOUND", "message": "There is nothing at this path", "details": {"errorCode": "NOT_FOUND"}}`.
- The generated `compose.yaml` does not set it, so that file can be deployed as it is. `compose.override.yaml` beside it, the file for
  local work, sets `DEV_CONSOLE=true` for the `api` service. `docker compose up` reads both files when none is named, so a developer gets the
  console without doing anything, and a deployment names `compose.yaml` alone.
- **Nothing depends on it.** No health check, no readiness check and no part of the runtime reads `/_dev/*` or the
  variable. Whether an app is ready is the matter of `GET /health/ready` ([1002](1002-runtime-contract.md) §3).

### 7. The app clock and the dev actions of 0.5

Every rule that measures time (rate buckets, challenges, codes, not-before rows, token times) reads
the app's clock. In production that is the system clock. While the console is switched on
(section 6):

- `POST /_dev/advance-clock` moves the app clock ahead in every isolate of the process, through the
  main isolate. The body is `{seconds}`, a whole number from 1 to 86 400, or the older
  `{minutes?, days?}` (numbers of at least 0); both forms in one body, or any other value, is
  `400`. It answers `{ok, now}` (plus `erased` in an app with personal data, the retention sweep of
  0003 at the new time).
- Token checks (`iat`, `exp`, `nbf`) read the app clock, so a step moves them too.
- With rate limits or challenges, the catalog (section 2) adds `limits`: one entry per door, sorted
  by door, `{door, limit: {count, window, burst, key, store: "per process"} | null, challenge:
  {replay: "per process"} | null}`, with the settings file applied
  ([1002](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing) section 5).
- `/_dev/*` always answers `frame-ancestors 'none'` and `X-Frame-Options: DENY`, whatever
  `FRAME_ANCESTORS` says (1002 section 6 of that amendment).

## Backwards compatibility

Purely additive. The ESDM model is untouched — `esdm lint` never sees any of this. Apps that
predate the contract simply lack `/_dev/*`; a console should fail with a clear "not a 1003 app"
message when the catalog probe fails. Unknown-field tolerance (above) is the forward-compat
valve for evolving the catalog.

## Out of scope

- **Authentication / production hardening**: the contract is a dev tool, and §6 keeps it off in production.
- **Pagination or live streaming of events** — the console polls the bounded newest-slice; a
  richer history/subscription API is a different (production-grade) concern.
- **Writing BPMN back** — authoring round-trips through files and the 2001 mapper by design.
- **A UI specification** — this fixes the wire, not the console's look or features.

## Prior art

- **GraphQL introspection** — the catalog is introspection for a CQRS surface: the app
  self-describes, generic tooling renders.
- **EventSourcingDB's management UI** (`--with-ui`) and patchlevel's CLI tooling — per-store
  windows onto the log; 1003 is the store-agnostic equivalent one level up.
- **OpenAPI** — could describe the routes but not the ESDM semantics (lifecycles, guards,
  read-model/state-machine links); the catalog carries exactly those.

## Implementation status

- **Producer:** all seven generators (see the repository [README](../README.md)) emit the contract on both event
  stores, with the switch of section 6.
- **Blueprint 0.4:** esdm-2-nimbus 0.4.0 adds the `metadata` of a `/_dev/events` row and the dev actions of an app
  with personal data (0003), behind the same switch: rules R15-83 and R15-84 of the [blueprint](../blueprint/BLUEPRINT.md).
- **Blueprint 0.5:** esdm-2-nimbus 0.5.0 adds section 7: the app clock with the `{seconds}` step of
  `advance-clock`, and the `limits` of the catalog.
- **Consumer:** **esdm-vue-reader**, the reference console — Vue 3, one build, no per-target
  code; point it at any conforming app's base URL.
