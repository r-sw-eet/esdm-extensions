# ESDM Extension Proposal 0018: Model Versioning

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a new ESDM *extension kind* `versions` (in `*.versions.yaml` files): the model declares
  how an event, a command or a query changed from one version to the next. The app upcasts old
  events on read and maps old requests to the current door. **No change to the core schema**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** every reader of the event store (aggregate load, projections, reactions, the feed,
  the boundaries of 0007), the HTTP layer (the `Api-Version` header and the deprecation headers),
  the event metadata envelope (one optional field), the generator (a lock file of shapes)
- **Related:** 0003 (personal values are joined before an upcast), 0002 (the conversion
  expressions), 0007 (boundaries read old type names too), 0015 and 0016 (what leaves the app is
  the current shape), 1002 (an event that cannot be upcast is a failure), 1003 (the console shows
  both shapes), 1004 (one OpenAPI document per API version), 1002 amendment (rate limits count per
  door, whatever the version)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

An event store keeps every event forever, in the shape it had on the day it was written. A model
keeps changing: a field gets a better name, a new field becomes required, a zip code turns from a
number into a text. Today a generated app reads every stored event with the current schema, so a
breaking change to an event either fails the replay or, worse, reads a wrong value in silence. The
same holds for clients: a renamed command field breaks every app and script that sends the old one.

This proposal makes change a model fact:

1. **Every event, command and query has a version**, a whole number from 1. A model without this
   proposal is version 1 everywhere.
2. **A `versions` document lists the steps** from one version to the next: rename a field, add a
   field with a default, remove a field, convert a field with a 0002 expression, and the earlier
   name of an event type.
3. **Events are upcast on read, never rewritten.** The store keeps the old bytes and its hash
   chain; every reader sees the current shape. Read models rebuild by replay as today.
4. **Old request shapes keep working** for a declared time: a client sends `Api-Version: 2`, the
   app maps the request to the current command, and the answer carries `Deprecation` and `Sunset`
   headers. After the sunset the old version answers `410`.
5. **The generator guards the change.** It keeps a lock file with the shape of every version. A
   breaking change without a new version and its steps does not generate.

## The idea in one example

The event `customer-registered` was written with `fullName` and a numeric `zip`. The model now says
`name` and a text `zip`, and every customer needs a `locale`:

```yaml
apiVersion: schema.esdm.io/versions/v1      # extension group (illustrative; to be assigned)
kind: versions
name: customer-registered-versions
scope: { domain: shop, boundedContext: crm, aggregate: customer }
event: customer-registered
current: 3
steps:
  2:
    - rename: { from: fullName, to: name }
    - add: { field: locale, value: '"de"' }
  3:
    - convert: { field: zip, type: string, value: string(data.zip) }
```

The generated app reads an event stored at version 1, renames `fullName`, adds `locale: "de"`,
then turns `zip` into a text, and hands the result to the aggregate, the projections and the
reactions. The stored event does not change. A new event is written at version 3.

The command `register-customer` changed in the same release, and old clients get half a year:

```yaml
kind: versions
name: shop-api
scope: { domain: shop }
api:
  current: 3
  versions:
    2: { deprecated: 2027-01-01, sunset: 2027-07-01 }
  doors:
    register-customer:
      3:
        - rename: { from: fullName, to: name }
```

A client that sends `Api-Version: 2` and `fullName` still registers a customer until 2027-07-01;
every answer to it carries `Deprecation` and `Sunset`. After that day it answers `410`.

## Motivation

### The store is forever, the model is not

Event sourcing promises that the past can be read again. That promise holds only if the reader
knows every shape the past was written in. Without a declared way to read an old event, a team has
three bad choices: never change an event, rewrite the store (and break the hash chain and every
copy of it), or put `if` statements for old shapes into hand-written code that the next
regeneration throws away.

### Upcasting is the known answer

The event-sourcing community answered this long ago: keep the old event, and convert it on read
into the current shape, one small step per version. The steps are small and mechanical (rename,
add, remove, convert), so they fit in the model, and the generator can write the code.

### Clients change slower than the model

A browser app updates on the next page load; a partner's script or a mobile app does not. A door
that changes its shape must keep the old shape for a while, say so in every answer, and then stop
at a date both sides know. The HTTP world has standard headers for exactly this.

## Why an extension kind

The steps belong to the change, not to the current schema: the event document says what an event
is now; the history of how it got there is a separate fact with its own lifetime (steps can be
dropped once no stored event and no client needs them). A separate kind keeps `esdm lint` green and
the core documents clean, as 0001 did for the state machine. The steps are written with 0002
expressions, so there is no new language.

## Specification

### 1. The versions document

A `versions` document covers either one event (`event:`) or the API of a domain (`api:`).

**For an event:**

| Key       | Rule                                                                                       |
|-----------|--------------------------------------------------------------------------------------------|
| `event`   | the name of an event of the scope's aggregate                                              |
| `current` | the version the app writes; a whole number, at least 2 (a document for version 1 is empty) |
| `steps`   | a map of version to a list of steps; one entry for every version from 2 to `current`       |

The steps under version `n` turn an event of version `n - 1` into version `n`. They run in list
order. At most one `versions` document names an event (E1).

**For the API of a domain:**

| Key            | Rule                                                                                                                   |
|----------------|------------------------------------------------------------------------------------------------------------------------|
| `api.current`  | the API version of the app; a whole number                                                                             |
| `api.versions` | a map of older version to `{ deprecated, sunset }`, both dates (`YYYY-MM-DD`, UTC); a version not listed is not served |
| `api.doors`    | a map of command or query name to a map of version to steps, as for events                                             |

The API has one version number for the whole app, not one per door: a client pins one number and
knows what every door means. A door that did not change in a version has no steps for it.

### 2. The steps

| Step      | Shape                    | What it does to the older shape                                                                                                  |
|-----------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| `rename`  | `{ from, to }`           | moves the value of `from` to `to`                                                                                                |
| `add`     | `{ field, value }`       | sets `field` to `value`, a 0002 expression over `data` (the older shape); a literal is an expression too (`'"de"'`, `0`, `null`) |
| `remove`  | `{ field }`              | drops the field                                                                                                                  |
| `convert` | `{ field, type, value }` | sets `field` to `value`, a 0002 expression over `data`, whose answer must be of `type` (a JSON Schema type)                      |
| `was`     | `{ type }`               | events only: events stored under this earlier type name are this event (a renamed event type)                                    |

- A field path may use dots for a nested field (`address.zip`). A step on a list item is out of
  scope (section 12).
- `add` and `convert` see `data` as it is after the steps before them in the same version.
- A `convert` whose expression fails or answers another type is a failure of the reader (section
  4), never a silent null. An `add` or `convert` may answer null only when the field's input was null
  or absent: FEEL answers null for `number("n/a")`, and that null is a failure too.
- For a query, a step names fields of the answer row; how the answer goes back to the old shape is
  section 7. Query parameters are not mapped between versions.
- `add`, `convert` and `back` may use the FEEL functions `string()` and `number()`. They exist only
  in the steps of a `versions` document; anywhere else the checker refuses them.

### 3. Where the version is stored

The version of a stored event sits in the metadata envelope that 0003 section 4 defines, as one more
part beside `correlationid`, `causationid` and `caller`:

```json
{ "payload": { ... }, "nimbusMeta": { "correlationid": "...", "caller": { ... }, "version": 3 } }
```

- On EventSourcingDB it is `data.nimbusMeta.version`. On PostgreSQL it is the column `event_version`,
  and the hashed `data` is the envelope built with it (`eventstore_data_v3`, the next versioned name
  of R8-3).
- **Version 1 is left out**, as 0003 leaves out every null part. So every event written before this
  proposal is version 1, and its stored bytes and its hash are exactly what they were. The hash chain
  needs no migration.
- This adds one part to the envelope that blueprint R15-64 closes; blueprint 0.6 opens it for
  `version` only.
- The CloudEvents `dataschema` attribute stays unused (R15-64): the version is ours, not a schema URL.

### 4. Reading: the upcast

Every reader of the event store goes through one generated function per event type:

```
upcast(type, version, data) -> (current type, current data)
```

- It runs the steps of every version after the stored one, in order. A stored version above
  `current` is a failure (an event written by a newer release that was rolled back).
- **Every reader** means: loading an aggregate, a projection, a policy, a process manager, an event
  handler, the feed of 0015 and 0016, a 0007 boundary, the audit (0003 audit amendment) and the
  export (0019). There is no second path that sees the old shape.
- **Personal values first.** On a model with 0003, the reader joins the personal values from the
  subject's chain (R15-32) by the field names they were stored under, and upcasts after the join. So
  a `rename` of a personal field moves its joined value, and a `convert` of a personal field works on
  the real value, in memory only.
- **Failure.** An event the upcast cannot convert is an event the handler cannot decode: a failure
  under 1002 section 15 (counted, then a halt of that subscription; for a command, `500` and nothing
  written).
- **No rewrite.** The app never updates a stored event. A read model that wants the new shape gets it
  by a rebuild (replay), as today. A worker that boots with other versions than the ones its read
  models were built with empties every projection and its cursor before any feed runs, so they
  replay through the upcast.
- **Snapshots and caches** of aggregate state, where a target keeps them, carry the version of every
  event type they were built from; a cache built under another version is dropped and rebuilt.

### 5. Store reads by type

A read that filters by event type (a subscription's types, a 0007 boundary's selector, a query of the
event store by type) asks for the current type **and every `was` name**. The generator writes the
list; the model names only the current type. On EventSourcingDB the boundary's query lists each name;
on PostgreSQL the `type` filter is an `IN` list. A boundary's clause names the current fields: a
field that a `rename` moved is not found under its older name in events stored before the rename.

### 6. Writing

- A command always writes its events at the current version.
- A policy or a process manager sees the current shape (section 4) and sends the current command.
- The console (1003) `/_dev/events` shows the stored event as stored and the upcast shape beside it,
  each with its version (`version` and `current` in each row's `metadata`), so a reader sees what the
  upcast did.

### 7. API versions

**How a client picks one.** The request header `Api-Version: <n>`. The header is read on every door
of the app (commands, queries, the generated doors of other proposals).

| Request                                                   | Answer                                                                                                   |
|-----------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| no `Api-Version`                                          | the current version                                                                                      |
| `Api-Version` is `api.current`                            | the current version                                                                                      |
| a version listed under `api.versions`, before its sunset  | mapped (below), with the deprecation headers                                                             |
| a version listed under `api.versions`, on or after sunset | `410 GONE`, `details.errorCode` `API_VERSION_RETIRED`, `details.sunset`; nothing is read or written      |
| any other value (not a number, unknown, above current)    | `400 INVALID_INPUT`, `details.errorCode` `API_VERSION_UNKNOWN`, `details.supported` (the listed numbers) |

Every answer, also a refusal, carries `Api-Version: <the version answered>`. `details.supported` lists
the versions served now (not retired) and the current one, ascending. A model without an `api`
document reads no `Api-Version` header and sends none, so its app answers exactly as before.

**Deprecation headers.** An answer to an old version carries:

- `Deprecation: @<unix seconds of deprecated>` (RFC 9745). A version before its `deprecated` date
  still gets the header with the future date: the date tells when it is or was deprecated.
- `Sunset: <HTTP-date of sunset>` (RFC 8594).
- `Link: </openapi.json?version=<current>>; rel="successor-version"`.

**Mapping a command.** The app runs the steps of every version after the requested one on the
request body, then runs the current command: the same checks, the same order (R15-1), the same
events. Field checks (0017) run on the mapped body, and an issue `path` names the current field; the
`message` names the old field where a `rename` moved it. A mapped body that still lacks a required
field of the current door answers `400` with the issue `{path: <current field>, rule: required}`,
before the command's own checks. A `convert` that fails on a request value is
`400 INVALID_INPUT` with the issue `{path: <current field>, rule: type}`: a client error, never a
`500`.

**Mapping a query.** The parameters are passed as sent. The answer goes back to the old shape by the
reverse of each step, newest first:

| Step      | Back to the old shape                                                       |
|-----------|-----------------------------------------------------------------------------|
| `rename`  | renamed back                                                                |
| `add`     | dropped                                                                     |
| `remove`  | needs `back: <expression over row>`; without it, the step is E6             |
| `convert` | needs `back: <expression over row>`, answering the old type; without it, E6 |

Steps on a query name read model fields of the answer.

**Uploads (0012).** A renamed upload field is renamed in the multipart part names too.

### 8. The lock file

The generator writes `versions.lock.json` in the model folder, and the product keeps it in git:

```json
{ "events": { "customer-registered": { "1": { ...schema }, "2": { ... }, "3": { ... } } },
  "api":    { "1": { "register-customer": { ...request schema } }, "3": { ... } } }
```

On every run the generator compares the model with the lock:

- **A breaking change without a new version is an error (E3).** Breaking, for an event: a field
  removed, renamed or of another type, a new required field, a narrower `enum`, `minimum`, `maximum`
  or `maxLength`. For a door: the same on the request body or the parameters, and for a query also on
  the answer row. A new optional field and a wider limit are not breaking and need no version.
- **The steps must explain the change (E4).** Applying the steps from the newest locked version up
  to `current` to its locked shape must give the field names and types of the model. A release may
  skip a version (1 to 3); the skipped one is checked as a link of that chain. A change of data class
  is judged by E7 and W3, not by E4.
- After a successful run the generator adds the new version's shape to the lock. It never changes a
  locked shape.
- The lock is written only for a model that has a `versions` document; a model without one gets no
  lock. A model with `versions` documents and no lock gets a lock of its current shapes; nothing older
  can be checked then.
- The lock keys events by their short names. A new version's shape is added under the current name.

### 9. Removing old steps

An event's steps stay as long as a stored event may have the old version: the app cannot know that
none is left. `ops versions` lists, per event type, how many stored events have each version (a scan
of the store, run by hand). A team that wants to drop old steps writes a new event stream by its own
means; that is out of scope here, and the generator keeps refusing a model that drops steps of a
version the lock holds (E5).

An API version whose sunset has passed generates no mapping code; its steps may stay in the document
for the record, and the lint warns (W2) so they get removed.

### 10. Personal data, access and tenants

- **0003.** A field keeps its data class across versions or becomes stricter. A field that turns
  from `none` to `personal` in version `n` is allowed, but the old values stay in the event store,
  which can never forget them: W3 says so. The reverse (`personal` to `none`) is E7, because the
  reader would then expect in the event store a value that sits in a chain. A `secret` field may
  only be renamed (E7): its value is never read, so it cannot be converted.
- **Forget.** An erased personal value joins as null (R15-32) before the upcast. A `convert` over an
  erased value sees null; the expression must answer null for null (the 0002 rule for a null
  input), else it is a failure. The lint cannot see erasure, so the conformance scenario checks it.
- **0004.** Access and row rules read the current shape only; an old request is mapped before the
  access rule runs. The caller metadata of an old event is the same in every version.
- **Tenants.** Versions are per model, not per tenant: every tenant reads the same shapes.

### 11. Conformance

A C4 scenario runs on both targets:

- events are stored by a model at version 1; the model moves to version 3 (rename, add, convert,
  and an event type rename by `was`); the aggregate decides on the old events, a read model rebuilt
  by replay answers the current shape, and `ops verify` passes the hash chain unchanged;
- a stored version 1 event and a new version 3 event of the same type answer the same shape;
- a personal field renamed in version 2 joins and answers under its new name; after `forget` it
  answers null;
- a convert that fails on one stored event halts the projection on that event (1002);
- a command sent with `Api-Version: 2` lands, the event is version 3, and the answer has
  `Deprecation`, `Sunset` and `Api-Version: 2`; a query with `Api-Version: 2` answers the old field
  names; a version whose sunset has passed answers `410` (the example retires version 1 on a past
  date, since a clock moved by years is no test); `Api-Version: 9` answers
  `400 API_VERSION_UNKNOWN`;
- the lint vectors cover E1 to E8, including a breaking change without a version (E3).

## Validation

Errors:

| Code | Rule                                                                                                                                                                                                                    |
|------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | Two `versions` documents name one event, or one domain has two `api` documents; the named event or door does not exist.                                                                                                 |
| E2   | `steps` misses a version between 2 and `current`, or holds one above `current`; `current` or a version is not a whole number.                                                                                           |
| E3   | A breaking change against the lock (section 8) without a new version.                                                                                                                                                   |
| E4   | The steps of a version do not turn the locked shape of the version before into the new one (a field left over, missing, or of another type).                                                                            |
| E5   | A version of an event that the lock holds has no steps any more, or a locked shape changed. (A door lists steps only for the versions that changed it.)                                                               |
| E6   | A step names a field the older shape does not have; a `rename` onto a field that exists; an expression that is not one 0002 expression over `data` (or `row` for `back`); a query `remove` or `convert` without `back`. |
| E7   | A field goes from `personal` or `secret` to a weaker class, or a `secret` field has a step other than `rename`.                                                                                                         |
| E8   | `sunset` is not after `deprecated`; a `was` name that is the name of another current event.                                                                                                                             |

Warnings:

| Code | Rule                                                                                     |
|------|------------------------------------------------------------------------------------------|
| W1   | A version of the API has no `deprecated` date: it will be served forever.                |
| W2   | Steps of an API version whose sunset has passed: dead text, remove them.                 |
| W3   | A field becomes `personal` in a later version: its older values stay in the event store. |

## What the generator compiles it to

```
// one per event type, used by every reader
upcast(type, version, data):
    type = currentNameOf(type)                    // the was names
    if version > CURRENT[type]: fail("newer than this release")
    for v in version + 1 .. CURRENT[type]:
        for step in STEPS[type][v]: data = apply(step, data)   // feel() for add and convert
    return (type, data)

// in the HTTP layer, before the flag gate
v = header("Api-Version") ?? API_CURRENT
if v not in SUPPORTED: return 400 API_VERSION_UNKNOWN
if v != API_CURRENT and now >= SUNSET[v]: return 410 API_VERSION_RETIRED
body = mapUp(door, v, body)
answer = door(body)
if v != API_CURRENT: answer = mapBack(door, v, answer); addDeprecationHeaders(v)
```

## How it composes

- **0002.** `add`, `convert` and `back` are 0002 expressions; the binder gets `data` or `row`.
- **0003.** Join, then upcast. The envelope part `version` is hashed like the others.
- **0007.** A boundary reads every `was` name and sees the current shape.
- **0015 / 0016.** A delivered event is the upcast one. Its CloudEvents envelope carries the
  extension attribute `dataversion` with the current version, so a receiver can tell when the shape
  moved.
- **1002.** An upcast failure is a decode failure (section 15). The `Api-Version` check answers
  before the flag gate, so the refusal order of R15-1 grows one step at the front (after body size).
- **1002 amendment (rate limits).** A request counts against its door's bucket whatever its version.
- **1003.** The catalog lists, per event, its current version and its `was` names, and per door the
  served API versions with their dates.
- **1004.** `/openapi.json` is the current version; `/openapi.json?version=<n>` is the document of a
  served older version, its operations marked `deprecated: true`. Every operation lists `410`.

## Backwards compatibility

A model without `versions` documents is version 1 everywhere: the same events, the same bytes, the
same hashes, the same doors and no lock file. A request without `Api-Version` is served as today.

## Out of scope

- **Splitting one event into two, or merging two into one.** The upcast is one event in, one event
  out. A split needs a read that changes the count of events, which every cursor and hash would
  feel. Use a new event type and a process manager instead.
- **Steps inside list items** (rename a field of every item of a list). A later amendment, once a
  product needs it.
- **Rewriting the store** (copy and transform). It breaks the hash chain; when a team must, it is an
  operation outside the generated app.
- **Versions per tenant**, and a version picked by media type or URL path. One header, one number.
- **Commands sent by old reactions of another app.** Between apps, the API version applies.

## Open points

- **Counting old events** (`ops versions`) is a full scan. A cheaper count (a projection that keeps
  counts per type and version) may be worth it once stores are large.
- **Query answers back to an old shape** may need more than `back` for nested rows; a first product
  will show whether section 7 is enough.

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-90 to R17-107 of the [blueprint](../blueprint/BLUEPRINT.md). The example is
[`examples/0018-model-versioning/`](../examples/0018-model-versioning/) (`model-v1/` and `model/`
with its lock), and the C4 scenario
[`model-versioning.yaml`](../conformance/scenarios/model-versioning.yaml) runs it on both targets:
it generates version 1, stores events, regenerates at version 3 and reads them again.

## Prior art

- **"Versioning in an Event Sourced System"** (the book): weak schema, upcasting on read, never
  rewrite; the steps of section 2 are its small transformations.
- **Axon Framework upcasters**: a chain of single-version upcasters, keyed by type and revision.
- **Marten event upcasting**: transforms by event type and version at read time, the store left as it
  is.
- **Schema registries (Confluent)**: compatibility checks of a new schema against the stored ones;
  the lock file of section 8 is the same check at generate time.
- **RFC 9745 (Deprecation header)** and **RFC 8594 (Sunset header)**; **dated API versions in a
  header**, as several public payment and code hosting APIs do.

## References

- Versioning in an Event Sourced System: https://leanpub.com/esversioning
- RFC 9745: https://www.rfc-editor.org/rfc/rfc9745
- RFC 8594: https://www.rfc-editor.org/rfc/rfc8594
- [0001](0001-aggregate-state-machine.md), [0002](0002-feel-rule-expressions.md),
  [0003](0003-data-classes.md), [0007](0007-dynamic-consistency-boundary-semantics.md),
  [0015](0015-outbound-webhooks.md), [0016](0016-live-app-events.md),
  [0019](0019-personal-data-export.md), [1002](1002-runtime-contract.md),
  [1003](1003-domain-console-contract.md), [1004](1004-client-contract.md),
  [1002 amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing),
  [0003 amendment](0003-data-classes.md#amendment-2026-12-15-audit-log)
