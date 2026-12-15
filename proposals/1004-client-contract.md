# Runtime Proposal 1004: The Client Contract

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM); the bulk
  import amendment added 2026-12-15, see *Implementation status*
- **Target:** a *generator output*, not a model change: each generated app also serves its own
  API contract. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generator's emission (one new file per app), and the app's HTTP surface (one
  new route); the model is untouched
- **Related:** 1003 (the contract is the console's catalog, in OpenAPI form), 0008 (the query
  parameters become OpenAPI parameters), 0010 (inbound routes appear as webhooks), 0004 (actor
  lists become security schemes), 0012 (upload fields become multipart requestBody)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

**MEASURED:** every generated app serves its commands and queries as HTTP, and describes itself
only through the 1003 console catalog (`/_dev/catalog`), a JSON the console reads. No machine
can generate a client from it: it is a listing, not a contract. Every product hand-writes its
client types, and a new portal needs a client the day its backend exists.

This proposal makes the generator emit one OpenAPI 3.1 document per app, served at
`/openapi.json` beside the 1003 routes:

1. **Commands become POST operations**, one path per command (`/{context}/{command}`), the
  request body from the command's `data` schema.
2. **Queries become GET operations** with the parameters of 0008: every declared property a
  query parameter, lists repeat, `sort` and `page` included, the `{ items, total }` answer as
  the response schema.
3. **The extensions are included**: actors (0004) become a security scheme per actor list,
  uploads (0012) become `multipart/form-data` bodies, inbound routes (0010) appear with their
  token requirement, every refusal of section 3 is a response.
4. **One file, generated, never hand-edited**: `openapi.json` in the generated app, served as is.
  Regenerating the model regenerates the contract, so the contract can never drift from the routes.
5. **A typed client falls out for free**: any OpenAPI client generator turns the document
  into the product's client. The proposal ships none of them; it ships the document.

## The idea in one example

The model's `find-companies` query (0008's example) becomes:

```json
{
  "paths": {
    "/listing/find-companies": {
      "get": {
        "operationId": "find-companies",
        "parameters": [
          { "name": "districts", "in": "query", "schema": { "type": "array", "items": { "type": "string" } } },
          { "name": "sort", "in": "query", "schema": { "type": "string", "enum": ["name", "-listedOn"], "default": "name" } },
          { "name": "page", "in": "query", "schema": { "type": "integer", "minimum": 1, "default": 1 } }
        ],
        "responses": {
          "200": { "description": "items and total" },
          "400": { "description": "refused: unknown parameter, wrong type, above a limit" }
        }
      }
    }
  }
}
```

and any OpenAPI client generator turns it into a typed client for the portal.

## Motivation

### The BFF is hand-typed because nothing else exists

A backend-for-frontend that reads whole lists and filters in memory (0008's motivation) writes
its client types by hand against a moving target, and a new portal needs a client the day the
backend exists. A generated contract removes the drift between the app and every client that talks to
it: both come from the same model.

### 1003 already built the catalog this grows from

The catalog lists every command and query with its parameters. The OpenAPI document is the same
listing in the industry's shape, so whatever OpenAPI consumer a product already uses works
on day one.

## Why a generator output, not a model field

- **The contract is derived, not decided.** Every line of it follows from the model plus the
  accepted extensions; a hand-written copy would be the third place the same truth lives.
- **OpenAPI is a tool's format, not a domain's.** The model stays YAML in the family's idiom;
  the machine format is an output, like the generated app itself.
- **Per target, one emitter, byte-free.** Unlike the C4 golden, the document is allowed to differ
  cosmetically between generators (key order), because OpenAPI consumers compare semantically;
  a shared test pins the semantic diff (below).

## Specification

### 1. The document

OpenAPI 3.1.0, `info.title` the app name, `info.version` the generator version plus the first 12
hex digits of the SHA-256 of the contract itself (the document without `info.version`), so a model
change that does not change a door leaves the version as it is. Paths as above; components named after the model's
documents (`PlaceOrderCommand`, `FindCompaniesResponse`). Every schema is the command's or
query's own JSON Schema, so formats, `minimum`, `enum` travel unchanged.

**Two places, one content.** The generator writes `openapi.json` into the generated app, so a client
can build its types without a running app; the app serves the same bytes at `GET /openapi.json`.
The route is not a `/_dev` route: it answers in production too, because a door's shape is not a
secret. Every generated app has the document, also one that uses none of the extensions below.
When the outputs of two generators are compared, `openapi.json` is an allowed difference, like
`modules.json`.

### 2. What each extension adds

| Extension        | In the document                                                                                                                              |
|------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| 0008             | parameters per declared property; lists repeat the key; sort, page, pageSize; the `{ items, total }` response                                |
| 0009             | the search query's `q`, `near`; facets and hits in the response schema                                                                       |
| 0010             | inbound webhook paths with their token security requirement                                                                                  |
| 0004             | the `bearerAuth` scheme on every gated operation (with `openIdConnectUrl` under 0011); `401` on every operation, `403` on gated ones         |
| 0004 own sign-in | the `/auth/*` doors with their bodies, and the token answer as the component `TokenPair`                                                     |
| 0012             | a `multipart/form-data` body with a binary part per upload field; `upload-max` in the part's description; `413` and `415`                    |
| 0002 flags       | `501` on a door with a `when`                                                                                                                |
| 0003             | a `secret` field is `writeOnly: true` and never appears in a response; a `personal` field in a query response is nullable (null once erased) |

### 3. Responses

Every operation lists the answers it can give, each with the 1003 error shape as the component
`Error`:

| Code  | When                                                                                                         |
|-------|--------------------------------------------------------------------------------------------------------------|
| `200` | the command is stored, or the query answers                                                                  |
| `400` | invalid input (1003)                                                                                         |
| `401` | the caller (0004); on every operation of an app with `auth.yaml`, because an invalid token fails on any door |
| `403` | the caller (0004); only on gated operations                                                                  |
| `409` | a guard, an invariant or a boundary (0001, 0002, 0007)                                                       |
| `413` | a body above its limit: on every command; for an upload above its limit (0012) too                           |
| `415` | an upload of the wrong kind (0012)                                                                           |
| `429` | too many failed sign-ins (0004 section 10); with `Retry-After`                                               |
| `501` | a door switched off by a flag (0002)                                                                         |
| `503` | the store is not available (1002), or the flags are not read yet (`STARTING`, 0002 flags)                    |

### 4. Conformance

- **The golden:** every target serves `/openapi.json`; the runners parse it and compare paths,
  methods, parameters, response codes and schemas against the recorded golden. Key order may
  differ; the comparison normalises it. The served bytes equal the generated file.
- **The compile check:** the generator's test suite turns the document of an example model into a
  typed client with a common OpenAPI client generator, and type-checks one command call and one
  query call against it. A renamed field breaks the check.

### 5. What the console does

1003's catalog stays as it is; the console may link each entry to the OpenAPI operation id. No
console change is required by this proposal.

## Amendment (2026-12-15): bulk import

One generated door per declared command that takes many rows (CSV or JSON) and runs each through
the same checks as the command's own door; the answer says, per row, stored or refused. Also the CSV
and JSON file shape that the [0008 export amendment](0008-query-parameters.md#amendment-2026-12-15-export)
writes. No schema change. The example is
[`examples/0008-export-import/`](../examples/0008-export-import/), shared with the export amendment.
A row cannot point to a record an earlier row of the same file creates.

Every business app gets the same request in its first month: "we have 3 000 companies in a
spreadsheet". Today that is a script that calls the command door 3 000 times, stops at row 1 214
with a timeout, and leaves nobody sure which rows made it.

This amendment adds one generated door per command that the model marks importable:

1. **`POST /{context}/{command}/import`** takes a CSV file or a JSON list of rows.
2. **Each row is one command**, with the same field checks, access rule, guards, invariants and
   boundaries as the command's own door. The token, the actors and the flags are checked once for
   the whole request.
3. **The answer is a report per row**: stored (with the record id) or refused (with the same error
   the single door would give).
4. **Two modes**: `each` stores every row that passes; `all` stores all rows or none.
5. **Idempotent per row**: a repeated import with the same `Idempotency-Key` stores no row twice.
6. **Columns are mapped in the model**: `esdm-extensions.io/column: Firma` on a command field names
   its CSV column. The export of the 0008 amendment uses the same names and the same cell format, so
   an exported file can be imported again.

### Example of bulk import

```yaml
kind: command
name: register-company
scope: { domain: directory, boundedContext: companies, aggregate: company }
metadata:
  annotations:
    esdm-extensions.io/actors: platform-admin
    esdm-extensions.io/import: each, all
    esdm-extensions.io/import-key: externalId
data:
  type: object
  properties:
    id: { type: string, x-data-class: none }
    externalId: { type: string, x-data-class: none, metadata: { annotations: { esdm-extensions.io/column: Nr } } }
    name: { type: string, x-data-class: none, metadata: { annotations: { esdm-extensions.io/column: Firma } } }
    city: { type: string, x-data-class: none, metadata: { annotations: { esdm-extensions.io/column: Ort } } }
  required: [externalId, name]
```

```
POST /companies/register-company/import?mode=each
Content-Type: text/csv
Idempotency-Key: 2027-01-import-1

Nr,Firma,Ort
A-1,Acme Fräsen,Südstadt
A-2,,Testdorf
```

```json
{
  "mode": "each", "rows": 2, "stored": 1, "refused": 1,
  "results": [
    { "row": 1, "line": 2, "key": "A-1", "status": "stored", "id": "c-01J9..." },
    { "row": 2, "line": 3, "key": "A-2", "status": "refused",
      "error": { "error": "INVALID_INPUT", "message": "...", "details": { "errorCode": "INVALID_INPUT", "issues": [ { "path": "name", "column": "Firma", "rule": "required" } ] } } }
  ]
}
```

Sent again with the same `Idempotency-Key` after fixing line 3, row 1 answers `stored` with
`"repeated": true` and no second event, and row 2 is stored.

### Specification of bulk import

#### 1. Declaring an import

On a `command`:

| Annotation                      | Value                                                                                                     |
|---------------------------------|-----------------------------------------------------------------------------------------------------------|
| `esdm-extensions.io/import`     | a comma list of the modes the door allows, `each` and/or `all`; the first is the default                  |
| `esdm-extensions.io/import-key` | optional: a command field whose value identifies a row across imports (an external number); see section 5 |

On a command data property (and on a read model property, for the export):

| Annotation                  | Value                                                         |
|-----------------------------|---------------------------------------------------------------|
| `esdm-extensions.io/column` | the CSV column name; default the field's name                 |

A command with an upload field (0012) cannot be importable (E4): an import carries no files. A
command with a `secret` field cannot be importable (E4): a CSV of passwords is the wrong place for
them. Both cases are 1005 stubs when a product truly needs them.

#### 2. The file shape (shared with the 0008 export amendment)

**CSV** (RFC 4180), UTF-8, with or without a byte order mark, lines ended by CRLF or LF. The first
line names the columns. The delimiter is `,`; `?delimiter=;` takes `;` (spreadsheets in many
locales write it). Columns:

- one per command field that is not the identity field minted by the app, named by
  `esdm-extensions.io/column`, or by the field name; a nested object field is one column that holds
  its JSON text (columns are not flattened with dots);
- custom fields (0003 section 8) as `cf.<name>`, for the definitions of the caller's tenant;
- an unknown column is refused for the whole request (`400 INVALID_INPUT`, `details.errorCode`
  `UNKNOWN_COLUMN`, `details.column`); a missing column is a missing value in every row.
- A record with another cell count than the header, and a header that names a column twice, are
  `INVALID_FILE` with the line (line 1 for the header). A blank line holds no row.

**Cells.**

| JSON type of the field                      | Cell                                        |
|---------------------------------------------|---------------------------------------------|
| absent or null                              | empty cell                                  |
| `string`                                    | the text; an empty cell is null, not `""`   |
| `number`, `integer`                         | the JSON number form (`12.5`, never `12,5`) |
| `boolean`                                   | `true` or `false`                           |
| `string` with `format: date` or `date-time` | ISO 8601 as the command takes it            |
| `array`, `object`                           | the JSON text of the value (`["a","b"]`)    |

**Formula guard.** A spreadsheet runs a cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage
return as a formula. The export writes such a text cell with a leading `'`; the import removes one
leading `'` when the next character is one of those. A number cell is never prefixed.

**JSON**: `application/json` with a list of row objects in the command's own request shape, or the
object `{ "items": [...] }` that the 0008 export amendment writes (other keys ignored). Field names
are the command's, not the column names; a key that is no field of the command (nor one of its
custom fields) is `UNKNOWN_COLUMN`. A JSON row has `line: null` in the report.

The cell rules are one table in the generator, used by the import and the export, so the two cannot
drift.

#### 3. The door

`POST /{context}/{command}/import`, with `Content-Type` `text/csv` or `application/json` (else `415
UNSUPPORTED_MEDIA_TYPE`, `details.errorCode` `UNSUPPORTED_MEDIA_TYPE`).

| Parameter   | Meaning                                                       |
|-------------|---------------------------------------------------------------|
| `mode`      | `each` or `all`, one of the declared modes; default the first |
| `delimiter` | `,` (default) or `;`, CSV only                                |

The header `Idempotency-Key` is required (`400 INVALID_INPUT`, `details.errorCode`
`IDEMPOTENCY_KEY_MISSING`): an import is the request most likely to be sent twice.

**Once per request**, in the refusal order of the 0.5 blueprint (R16-1): body size
(`IMPORT_MAX_BYTES`; above it `413 BODY_TOO_LARGE`, `details.errorCode` `BODY_TOO_LARGE`), API
version (0018), the flag gate of the command (a `when` that reads `data` is evaluated per row
instead), token, rate limit (one token per request from the door `<command>/import`, which the
[1002 amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing) limits like any generated door), the
second factor or challenge mark of the command, actor list, acting-as, confirmed account. A token per
row would not work: the rate check runs before the file is read, and a file of more rows than the
bucket's burst could never pass. Then `Content-Type`, `Idempotency-Key`, `mode` and `delimiter` are
checked, and the file is parsed: a file that is not valid CSV or JSON is `400
INVALID_INPUT`, `details.errorCode` `INVALID_FILE`, `details.line`; more than `IMPORT_MAX_ROWS` rows
(`IMPORT_ATOMIC_MAX_ROWS` in mode `all`) is `413 BODY_TOO_LARGE`, `details.errorCode`
`TOO_MANY_ROWS`, `details.limit`. A refusal here stores nothing and answers no report.

**Per row**, in file order: build the command body (section 2), then exactly the checks of the
command's own door: field checks (0017), access rule (0004), guards (0001), invariants (0002),
boundaries (0007). Rows on the same record apply in file order, each on the state after the rows
before.

**No back reference.** A row names records only by the values of its own cells. There is no syntax
for "the record row 1 created" (a text like `@row:1` is just text), and a minted id of an earlier row
is unknown to later rows. A row whose `import-key` value repeats an earlier row of the same file is
refused: `400 INVALID_INPUT`, `details.errorCode` `DUPLICATE_IMPORT_KEY`, an issue `{path, column,
rule: unique}`, since both rows would share one causation (section 5). The boundaries (0007) of a
row see the events of the rows before it, so a uniqueness rule refuses the second of two equal rows.

#### 4. Modes and the answer

**`each`.** Every row that passes is stored, one command after the other, as if sent alone. The
answer is `200` with the report:

| Key                                 | Content                                                                                                                     |
|-------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|
| `mode`, `rows`, `stored`, `refused` | the mode and the counts                                                                                                     |
| `results`                           | one entry per row: `row` (from 1), `line` (CSV line, the header is line 1), `key` (the import key, when declared), `status` |
| `status: "stored"`                  | with `id` (the record id), and `repeated: true` when an earlier import stored it (section 5)                                |
| `status: "refused"`                 | with `error`, the 1003 error body the single door would answer; an issue is `{path, column, rule}` (plus `limit` when the rule names one), its `path` without `data.`, and without the field check's message, which could echo the cell. A cell the cell table cannot read is a refused row with rule `type` |

A store failure in the middle (1002: the store is down after its retries) stops the run: the answer
is `503 SERVICE_UNAVAILABLE`, `details.errorCode` `STORE_UNAVAILABLE`, with the report so far in
`details.report`, the failing row `status: "failed"` and every later row `status: "not-run"`. The
same file sent again with the same key stores the rest and repeats nothing.

**`all`.** Every row is decided first, on the state that the rows before it lead to. If any row is
refused, nothing is stored and the answer is `400 INVALID_INPUT`, `details.errorCode`
`IMPORT_REFUSED`, with the report in `details.report` (refused rows with their errors, the others
`status: "passed"`). If all rows pass, all events are written in one step:

- **PostgreSQL target**: one transaction for every row's `eventstore`, `personal_events` and
  `secrets` rows.
- **EventSourcingDB target**: the order of 0003 section 6 for the whole file: one PostgreSQL
  transaction with every row's personal rows and one outbox row, then one EventSourcingDB write with
  all events and every precondition the rows were decided on. A lost precondition deletes the
  PostgreSQL rows, and the app decides the whole file again, at most `IMPORT_RETRIES` more times (a
  lost precondition or `SUBJECT_NOT_PRISTINE` starts the next decision); then `409 CONFLICT`,
  `details.errorCode` `CONCURRENCY_CONFLICT`, nothing stored.

The answer is `200` with the report, every row `stored`. A row an earlier request with the same key
already stored answers `stored` with `repeated: true` and is not written again.

#### 5. Idempotency

Each row gets a causation id `import:<SHA-256 of Idempotency-Key>:<row identity>`, where the row
identity is the value of `import-key` when declared, else the row number. As for an inbound route of
0010:

- Every stored row is remembered in the table `import_rows` (`causation`, `event_id`, `record_id`;
  for a create the minted id), written right after the store took the row's events. A row whose
  causation is in the table answers `stored` with `repeated: true` without running, so every repeat
  is told by one lookup.
- A crash between the store write and the `import_rows` row is caught by the causation itself: a
  create mints its id from it, so the store refuses a second create of the same row (1002 section 4
  tells it from a real conflict), and a mutate's replay check finds its event. No row is stored
  twice; such a row answers `stored` without `repeated`.
- A refused row is not remembered and is judged again next time.
- With `import-key`, a row keeps its identity when the file is sorted differently; without it,
  only the same file in the same order repeats safely. W1 says so.

The whole import shares one correlation id, so every event of one import is found together
(`/_dev/events`, the audit of the [0003 audit amendment](0003-data-classes.md#amendment-2026-12-15-audit-log)).

#### 6. Personal data, access and tenants

- **0003.** Each row's personal fields go to the chain of their data subject, as in the single door.
  The report never echoes a value, only the row, the column and the rule. A `personal` value in a
  refused row is gone with the request.
- **0004.** The caller is checked once; the access rule runs per row with that caller. A row for a
  record of another tenant is refused by the access rule like a single request, and the report
  answers the same `403` body for an unknown and a foreign record.
- **Custom fields.** `cf.<name>` columns are checked by the caller's tenant's definitions (0003
  section 8); an unknown one is `UNKNOWN_COLUMN` for the whole request.
- **Acting as.** Allowed unless the command refuses it; every event names both people.

#### 7. In the client contract

- The OpenAPI document (1004 section 1) gets one operation per importable command,
  `<command>-import`, with both request bodies (`text/csv` as a string; `application/json` as an
  array of the command's schema, or the `{ items }` object), the `mode` and `delimiter` parameters,
  the required `Idempotency-Key` header, and the report as the component `ImportReport`.
- Its answers: `200`, `400`, `401`, `403`, `409`, `413`, `415`, `429`, `503` (the table of 1004
  section 3, plus `415` for the format).
- The 1003 catalog lists, per command, whether it is importable, its modes and its columns.

#### 8. Conformance

A C4 scenario on both targets:

- a CSV of three companies in mode `each`, one with a missing required column value: two stored,
  one refused with the column named; the events exist, the third does not;
- the same file again with the same key: two `repeated`, no new event; the fixed row is stored;
- mode `all` with one bad row stores nothing and answers `400 IMPORT_REFUSED`; without the bad row,
  all three are stored;
- `;` as delimiter, a BOM, and `'=1+1` read back as `=1+1`;
- a JSON body in the export's `{ items }` shape imports the rows that the export of the 0008
  amendment wrote;
- an unknown column, a missing `Idempotency-Key`, a file above the row limit and a caller without
  the actor each refuse the whole request with no report;
- a repeated import key in one file is refused `DUPLICATE_IMPORT_KEY`;
- a row for another tenant's record is refused with `403` inside the report.

### What the generator compiles bulk import to

```
POST /{context}/{command}/import:
    checksOnce(size, apiVersion, flags, token, rate("<command>/import"), factorOrChallenge, actors, actingAs, confirmed)
    rows = parse(body, contentType, delimiter)              // the shared cell table
    if mode == each:
        for r in rows: report.add(r, runCommand(body(r), causation: rowCausation(key, r)))
        return 200 report
    decided = decideAll(rows)                               // state carried row to row
    if any refused: return 400 IMPORT_REFUSED report
    writeAll(decided)                                       // one transaction, or 0003 order
    return 200 report
```

### How bulk import composes

- **0001, 0002, 0007, 0017.** The per-row checks are the command's, unchanged.
- **0003.** Personal routing per row; the `all` mode uses 0003 section 6 for a whole file.
- **0004.** Once per request: token, actors, acting-as. Per row: the access rule.
- **0008 export amendment.** The same file shape; an export can be imported.
- **0010.** The causation and minted-id pattern of idempotent inbound routes.
- **0018.** An old `Api-Version` maps each row's body, as for the single door.
- **1002.** Store failures and lost races; `all` mode re-decides like a mutate (section 5).
- **1002 amendment.** One rate token per request, from the door `<command>/import`.

### Backwards compatibility of bulk import

A command without `import` gets no door. The `column` annotation changes nothing else.

### Out of scope for bulk import

- **Asynchronous imports** (a job, a status door, a report later). The limits keep an import within
  one request.
- **Spreadsheet files** (`.xlsx`, `.ods`). The client saves as CSV.
- **Upserts** ("create or change"). A row is one command; a product that needs both declares two
  commands, or a 1005 stub.
- **Column mapping at runtime** (a user drags columns onto fields). The mapping is the model's.

### Open points of bulk import

- **The size of mode `all`** on EventSourcingDB: one write with up to `IMPORT_ATOMIC_MAX_ROWS` events
  and their preconditions. The limit needs a measurement against the store before it is fixed.

### Constants of bulk import

| Name                   | Value      |
|------------------------|------------|
| IMPORT_MAX_BYTES       | 10 000 000 |
| IMPORT_MAX_ROWS        | 10 000     |
| IMPORT_ATOMIC_MAX_ROWS | 1 000      |
| IMPORT_RETRIES         | 3          |

### Prior art for bulk import

- **RFC 4180** (CSV) and the **OWASP CSV injection** guidance (the formula guard).
- **Bulk APIs with per-row results**: batch endpoints that answer one status per item instead of one
  for the request, as many SaaS APIs offer for imports.
- **Idempotency keys** (the IETF draft "The Idempotency-Key HTTP Header Field").

## Validation

Errors (in the generator's emission, not the model):

| Code | Rule                                                                                                                                       |
|------|--------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | A model document that maps to no path (an event handler, for instance, is not a route; its side effects appear only where 0010 puts them). |
| E2   | The document does not parse as OpenAPI 3.1 (a generator bug; the gate is a JSON Schema check on the emitted file).                         |

The [bulk import amendment](#amendment-2026-12-15-bulk-import) adds errors and warnings of the model's lint:

| Code | Rule                                                                                                                                       |
|------|--------------------------------------------------------------------------------------------------------------------------------------------|
| E3   | `import` names a mode other than `each` and `all`, is empty, or names one twice.                                                           |
| E4   | `import` on a command with an upload field (0012) or a `secret` field (0003).                                                              |
| E5   | `import-key` on a command without `import`; `import-key` names no field of the command, or a field that is not a required `string` or `integer` of class `none`. |
| E6   | Two fields of an importable command, or of a read model that names a column, have the same column name, or a column name starts with `cf.` or holds `,`. |
| E7   | `import` on a document that is not a command.                                                                                              |

| Code | Rule                                                                                              |
|------|---------------------------------------------------------------------------------------------------|
| W1   | An importable command without `import-key`: a repeated import is safe only in the same row order. |
| W2   | An importable command that is public (no actors): anyone can store thousands of rows at once.     |

The contract itself has no warnings: nothing there is optional.

## What the generator compiles it to

```
// emitted once per app, served beside the 1003 routes
route("GET /openapi.json", () => openapiDocument)   // a static object, generated with the app
```

## How it composes

- **1003.** The same listing, two shapes; the catalog for the console, OpenAPI for tools.
- **0008/0009/0010/0004/0012.** Each contributes its part of the document, as the table above.

## Backwards compatibility

Nothing existing changes: the routes, the catalog and the 1003 console stay as they are. The
new route is additive. A client that never asked for `/openapi.json` is unaffected.

## Consumers

The document is written once; what reads it is a product choice. The format is the industry's,
so every OpenAPI consumer works on day one, and the family ships none of them:

- **OpenAPI consumers in general:** any viewer, client generator or IDE REST client reads
  `/openapi.json` unchanged, because the format is not ours.
- **Our viewer:** the 1003 console stays the family's GUI; each catalog entry may link its
  OpenAPI operation id (already this proposal's rule). A generated app may also serve one
  tiny static page that loads an OpenAPI viewer against its own document; that would be an
  additive line to this proposal, not a new one.
- **Bruno collections:** the family's own API client is Bruno (open source, git-native). A
  collection is a folder of `.bru` files, plain text, reviewable, living in git beside the
  app it tests. One import of the document turns every operation into a request file; a later
  amendment may go further and emit the `.bru` files directly from the model (the generator
  knows every route, parameter and actor). `.bru` files carry asserts and pre-request scripts,
  so a collection doubles as a smoke test (`bru run` exits non-zero on failure; HMAC-signed
  webhook requests can be scripted this way too - the signature must cover the exact
  bytes sent, body mode `text`, never re-serialized JSON).

## Out of scope

- **GraphQL** (named, deliberately deferred): the model is command-shaped; a GraphQL schema is
  a mapping someone may write later *on top of this document* (mutations to commands, queries
  to read models), an add-on generator output, never a model change.
- **gRPC, async APIs (CloudEvents subscriptions, webhooks, server-sent events):** same door,
  later proposals.
- **Client SDK generation itself:** the product picks its tool; the family ships none.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4); the other generators stay at blueprint 0.3 for
now (see the repository [README](../README.md)). The rules are R15-52, R15-53, R15-81 (the
`facets` parameter) and R15-92 (the 200 answers of the sign-in doors) of the
[blueprint](../blueprint/BLUEPRINT.md). The C4 scenario
[`conformance/scenarios/client-contract.yaml`](../conformance/scenarios/client-contract.yaml)
reads the document of the 0008 example model and compares it, parsed, with the golden answers
recorded from esdm-2-nimbus.

The [bulk import amendment](#amendment-2026-12-15-bulk-import) is implemented in esdm-2-nimbus 0.6.0
(blueprint 0.6), on both event stores, with all codes. Its example is
[`examples/0008-export-import/`](../examples/0008-export-import/), shared with the
[export amendment of 0008](0008-query-parameters.md#amendment-2026-12-15-export), and the C4 scenario
[`bulk-import.yaml`](../conformance/scenarios/bulk-import.yaml) runs it on both targets. The rules
are R17-130 to R17-138 of the blueprint; the shared cell table is R17-131.

## Prior art

- **OpenAPI 3.1:** the JSON Schema 2020-12 alignment; a command's `data` is already JSON Schema,
  so the schemas travel unchanged.
- **Bruno:** a git-native, open-source API client; collections are
  folders of `.bru` files, CI-able through `bru run`'s exit code.

## References

- OpenAPI 3.1: https://spec.openapis.org/oas/v3.1.0
- [1003](1003-domain-console-contract.md), [0008](0008-query-parameters.md),
  [0009](0009-search-index.md), [0010](0010-external-systems.md),
  [0004](0004-actors-and-access.md), [0012](0012-uploads.md)
- RFC 4180: https://www.rfc-editor.org/rfc/rfc4180
- OWASP CSV Injection: https://owasp.org/www-community/attacks/CSV_Injection
- IETF draft Idempotency-Key header: https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/
- [0003](0003-data-classes.md), [0017](0017-field-types.md), [0018](0018-model-versioning.md),
  [1002](1002-runtime-contract.md)
