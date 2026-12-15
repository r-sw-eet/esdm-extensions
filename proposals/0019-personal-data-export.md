# ESDM Extension Proposal 0019: Personal Data Export

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *convention* over 0003: one generated door that collects everything the app holds
  about one data subject into one machine-readable document. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the `domain` document (two annotations), the generated HTTP surface (one door), a
  generated `privacy` context (the record of each export)
- **Related:** 0003 (the stores this reads, and `forget`, its counterpart), 0003 audit amendment
  (the index this finds events with), 0004 (who may call it), 0012 (personal files), 0020
  (notifications of the person), 0018 (events in their current shape), 1002 amendment (the rate
  limit), 1004 (the door in OpenAPI)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

0003 gave a person the right to be forgotten: one command erases their data. The law gives them a
second right that comes first in practice: to see what is held about them (GDPR Art. 15) and to
take it with them in a machine-readable form (Art. 20). Today every product answers that request
by hand, with a database query someone writes under time pressure, and nobody can tell whether it
was complete.

0003 already knows exactly where every personal value lives. This proposal turns that knowledge
into one door:

1. **`GET /personal-data/{subject}`** answers one JSON document (or a ZIP with the files) holding
   every value the app keeps about the data subject: the personal chains, the custom fields, the
   files, the sign-in account, the notifications, and the events that reference the person.
2. **The rule is simple: the export holds what `forget` deletes**, plus the facts in the event
   store that point at the person. The two can never drift apart, because the generator writes
   both from the same list.
3. **Secrets never leave.** A password appears as "exists, last changed", never as a hash.
4. **Who may call it** is declared in the model: by default the person themself; an admin role
   with a rule.
5. **Every export is recorded** as an event, so the person and the operator can see later who
   exported what and when.

## The idea in one example

```yaml
kind: domain
name: shop
metadata:
  annotations:
    esdm-extensions.io/personal-export: customer, privacy-officer
    esdm-extensions.io/personal-export-access: subject = caller.subject or "privacy-officer" in caller.actors
```

Customer `c-42` signs in and calls `GET /personal-data/me`. The answer:

```json
{
  "subject": "c-42",
  "exportedAt": "2027-02-01T10:00:00.000Z",
  "forgotten": false,
  "values": [
    { "field": "customer-registered.name", "value": "Ada Example", "time": "2026-12-20T09:12:03.000Z", "event": "ev-17", "source": "self" },
    { "field": "customer-registered.email", "value": "ada@example.org", "time": "2026-12-20T09:12:03.000Z", "event": "ev-17", "source": "self" },
    { "field": "customer-email-changed.email", "value": "ada@example.net", "time": "2027-01-05T14:40:00.000Z", "event": "ev-93", "source": "other" }
  ],
  "secrets": [ { "key": "customer/c-42/password", "exists": true, "changedAt": "2026-12-20T09:12:03.000Z" } ],
  "customFields": [],
  "files": [],
  "account": { "name": "ada@example.net", "confirmedAt": "2026-12-20T09:20:11.000Z" },
  "notifications": { "inbox": 4, "preferences": [ ... ], "pushSubscriptions": 1 },
  "events": [ { "id": "ev-17", "type": "customer-registered", "time": "...", "record": { ... }, "data": { ... }, "caller": { ... } } ]
}
```

The app appends `personal-data-exported` with the subject, the caller and the format. A privacy
officer can ask for any customer with the same door; a support agent acting as the customer
cannot.

## Motivation

### Access comes before erasure

Most people who write to a company about their data first want to know what it holds. The answer
is due within a month, must be complete, and must be in a common electronic form. A hand-written
query misses the new field added last quarter; a generated one cannot, because the field's mark
(0003) is what puts it in the export.

### The same list as forget

0003 section 7 lists what `forget` deletes: the chain, the secrets, the custom field values, the
files, the sign-in account. Export is the read of exactly that list. Generating both from one list
is the only way to keep "what we show" and "what we delete" the same.

### Machine-readable means one fixed shape

Art. 20 asks for "a structured, commonly used and machine-readable format". JSON with a fixed,
documented shape is that, and the 1004 OpenAPI document describes it like any other answer.

## Why a convention

The door adds no model concept: the data subject, the marks and the stores are 0003's, the caller
and the rules are 0004's. Two annotations on the domain say who may call it. The record of each
export is an ordinary event in a generated context, so it replays and shows in the console like
every other event.

## Specification

### 1. The annotations

On the `domain` document:

| Annotation                                  | Value                                                                                                                       |
|---------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|
| `esdm-extensions.io/personal-export`        | a comma list of actors who may call the door (0004 section 1)                                                               |
| `esdm-extensions.io/personal-export-access` | one boolean 0002 expression over `subject` (the requested data subject id) and `caller`; default `subject = caller.subject` |

- Without `personal-export` the app serves no export door.
- The default rule fits own sign-in (0004 section 10), where the token's subject is the account's
  id. When the data subject id is another id, the model writes the rule that links them, for example
  `subject = caller.tenant` for a one-person tenant.
- A false rule is `403 FORBIDDEN` with `details.errorCode` `ACCESS_DENIED` and `details.door`
  `personal-data`. A rule that answers anything but a boolean is a `500`, as R15-14.

### 2. The door

| Door                           | Answer                                  |
|--------------------------------|-----------------------------------------|
| `GET /personal-data/{subject}` | the document of section 3               |
| `GET /personal-data/me`        | the same for `subject = caller.subject` |

- `Accept: application/json` (the default) answers the document. `Accept: application/zip` answers a
  ZIP with `personal-data.json` (the same document) and one file per entry of `files` under
  `files/<file id>`. Any other `Accept` is `406 NOT_ACCEPTABLE`, `details.errorCode` `NOT_ACCEPTABLE`.
- The checks run in the order of R15-1: token, actor list, acting-as, confirmed account (with own
  sign-in only; a token of an issuer or a key is not refused for a missing `email_verified`), access
  rule, then `Accept`; then the bucket of this subject and caller (section 6). The bucket comes last,
  so a refused request takes no token from it.
- A large document runs in the background and answers `202` with a download link (section 6).
- **Acting as another user is refused** (`403 ACTING_AS_REFUSED`): an export is the person's own
  act or an admin's, never a support session's.
- An unknown subject and a subject without data answer the same document with empty sections, so
  the door never tells whether an id exists. A caller who may not ask for that subject gets the
  `403` before any read.
- The answer carries `Cache-Control: private, no-store` and `Content-Disposition: attachment;
  filename="personal-data-<subject>-<UTC date>.json"` (or `.zip`).

### 3. The document

One JSON object. Every section is always present, empty when there is nothing.

| Key             | Content                                                                                                                                                                                                                                |
|-----------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `subject`       | the data subject id                                                                                                                                                                                                                    |
| `exportedAt`    | the time of the export, UTC with milliseconds                                                                                                                                                                                          |
| `forgotten`     | `true` with `forgottenAt` when the subject is in `forgotten` (0003 section 7); every other section then holds only `events`                                                                                                            |
| `values`        | **every** event of the subject's chain in `personal_events`, oldest first: one entry per field, with `field` (`<event type>.<field>`: the current type name, the field name as stored), `value`, `time`, `event` (the store event id) and `source` (below) |
| `secrets`       | every `secrets` row of the subject: `key`, `kind`, `exists: true`, `changedAt`. **Never the value or the hash**                                                                                                                        |
| `customFields`  | every value of a custom field that `forget` would delete (0003 section 8): `record`, `field`, the value history with times                                                                                                             |
| `files`         | every personal file (0012 section 6): `id`, `field`, `kind` (detected type), `size`, `sha256`, `createdAt`; the bytes only in the ZIP                                                                                                  |
| `account`       | the own sign-in account (0004 section 10): `name`, `tenant`, `actors`, `createdAt`, `confirmedAt`; no hash, no session, no token. `null` when the app has no own sign-in                                                               |
| `notifications` | the inbox items addressed to the subject (rendered in the subject's locale), the preferences, and per push subscription its `createdAt` and the endpoint's origin (not the full URL, which works as a credential). `null` without 0020 |
| `events`        | every event the subject is named in (section 4), in store order, upcast (0018), with personal values of **this** subject joined and every other person's values `{"masked": true}`, for every reader                                   |
| `exports`       | the earlier exports of this subject (section 5): time, caller, format                                                                                                                                                                  |

**`source`** says where a value came from, for Art. 20 (which covers data the person provided):
`self` when the event's `caller.subject` is the data subject, `system` when it was a reaction or a
route (`caller.system`), `other` when another person wrote it.

**History, not only the newest value.** Art. 15 covers all data held. A chain holds every value a
field had; the export lists them all. The newest value of each field is the last entry with that
`field`.

**Custom fields** come from `personal_events` too, but are listed only under `customFields`, never
again under `values`, so no value is counted twice. The document ends with `"complete": true`.

### 4. Which events name the subject

An event names the subject when one of these holds:

- one of its personal fields belongs to the subject (its `personal_events` row has the subject),
- its record is the subject's own record (the aggregate whose id is the subject id),
- its `caller.subject` or `caller.realSubject` is the subject (what the person did).

The app finds them through the audit index of the [0003 audit amendment](0003-data-classes.md#amendment-2026-12-15-audit-log)
(the columns `data_subjects`, `store_subject` and `caller_subject`), then reads each event from the
store: on PostgreSQL by its id, on EventSourcingDB from its subject at its position. An event of
another tenant's record is listed only when the caller is the subject themself (section 7).

The index is written after the event, by a subscription, so an export right after a write could miss
the newest event. Before it counts or reads, the export therefore writes the missing index rows up to
the head of the event store itself. It needs no running worker for that.

### 5. The record of the export

The generator emits a context `privacy` with an aggregate `personal-export`, one record per data
subject, and one event:

| Command (internal only)  | Event                                                                                          |
|--------------------------|------------------------------------------------------------------------------------------------|
| `record-personal-export` | `personal-data-exported` (`subject`, `format`, `counts` per section, `sha256` of the document) |

- The event is written **before the first byte** of the answer. A stream that breaks afterwards is
  still recorded: the record errs on the side of "handed out". The `sha256` is that of the document
  as built, so it is computed before the write; for a ZIP it is the hash of `personal-data.json`.
- The caller metadata (0004 section 8) says who exported. The subject id is `none` data; the event
  holds no personal value.
- The next export of the subject lists it under `exports`.
- `forget` keeps these events: they hold only ids, and they prove that the duty to answer was met.
- A model context or aggregate may not be named `privacy`, nor an aggregate `personal-export` (E3).

### 6. Limits

- **Rate.** `PERSONAL_EXPORT_RATE` (three per hour) per subject **and caller**, in a bucket of the
  [1002 amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing): `429 TOO_MANY_REQUESTS` with
  `details.errorCode` `RATE_LIMITED` and `Retry-After`. Per subject alone, a person's own export
  would block the privacy officer. The door limits of the 1002 amendment apply on top.
- **Background.** Above `PERSONAL_EXPORT_SYNC_MAX_ROWS` (the subject's chain rows plus its audit
  index rows) or `PERSONAL_EXPORT_SYNC_MAX_BYTES` of files in a ZIP, or with `Prefer: respond-async`,
  the export runs as a job of the [0008 export amendment](0008-query-parameters.md#amendment-2026-12-15-export) section 6:
  `202`, a download link for the caller only, the file sealed at rest and kept 24 hours, deleted by
  `forget`. The `personal-data-exported` event is written when the job's file is ready.
- **Time.** The document is built whole before the first byte, since the `sha256` of section 5 is
  that of the document as built and the record is written first; the synchronous limits keep it
  small. A build that runs longer than `PERSONAL_EXPORT_MAX_MS` is cut: the JSON then lacks its final
  key `"complete": true`, which a complete document always ends with. The time to bring the index to
  the head (section 4) counts too; a job has no limit. The key is also missing when an event could not
  be indexed or the event of a value is not known.
- **Size.** No row limit: a person's data must be answered whole.

### 7. Tenants and access

- **The subject themself** (the access rule passes with `subject = caller.subject`) gets everything
  of every tenant: the data is theirs, wherever it is held.
- **Anyone else** gets only what belongs to records of `caller.tenant`: values, secrets, custom
  fields, files and events whose record's tenant (the caller of its first event, R15-67) is the
  caller's tenant, and the account when its tenant is. A caller without a tenant gets every list
  empty. This keeps an admin of one customer from reading what another customer holds about the same
  person.
- Row rules of queries (0004 section 5) do not apply: the door is not a query, and its own rule
  is section 1.

### 8. Both targets

The stores read are PostgreSQL on both targets (`personal_events`, `secrets`, `forgotten`,
`sign_in_accounts`, the audit index, the custom field values, the 0020 tables) plus the file store.
Only the `events` section reads the event store: PostgreSQL by id, EventSourcingDB by subject and
position (section 4). The `personal-data-exported` event is written like any event, with the 0003
write order on EventSourcingDB (it holds no personal field, so it needs no outbox).

### 9. Conformance

A C4 scenario on both targets:

- a customer registers, changes the e-mail, uploads a personal file and sets a custom field;
  `GET /personal-data/me` answers both e-mail values in order, the file entry, the custom field,
  `secrets` with `exists` and no hash, and the events;
- the ZIP holds `personal-data.json` and the file bytes, and the file's `sha256` matches;
- another customer's call for `c-42` is `403`; a privacy officer of the same tenant gets the
  document; a privacy officer of another tenant gets empty tenant sections;
- an inquiry that names a second person shows that person's value `{"masked": true}`;
- an acting token is `403 ACTING_AS_REFUSED`;
- the export wrote `personal-data-exported`; a fourth export of one caller within the hour is
  `429`, and the next one (test clock) lists the first under `exports`;
- `Prefer: respond-async` answers `202`; the job's file is the document; another caller's download
  is `403`; after 24 hours (test clock) it is `410`; `forget` deletes a job of the subject;
- after `forget` the document says `forgotten: true` and lists only events, which hold no value of
  the person;
- an unknown subject answers the same empty shape as a subject with no data.

## Validation

Errors:

| Code | Rule                                                                                     |
|------|------------------------------------------------------------------------------------------|
| E1   | `personal-export` names an actor that does not exist or of another domain, or is empty, `*` or `anonymous`. |
| E2   | `personal-export-access` is not one boolean 0002 expression over `subject` and `caller`. |
| E3   | A model context or aggregate named `privacy`, or an aggregate named `personal-export`, while the model has `personal-export`. |

A model with `personal-export` always gets the audit index of the 0003 audit amendment, also when
it declares no audit door: the export needs it.

Warnings:

| Code | Rule                                                                                                                     |
|------|--------------------------------------------------------------------------------------------------------------------------|
| W1   | Not used: a warning on every model with personal fields would break `--strict` for every 0.5 model.                     |
| W2   | `personal-export-access` that does not read `subject`: every caller who passes the actors exports anyone.                |

## What the generator compiles it to

```
GET /personal-data/{subject}:
    checks(R15-1 order); refuse acting-as
    if not feel(rule, { subject, caller }): return 403 ACCESS_DENIED
    if accept not in [json, zip]: return 406 NOT_ACCEPTABLE
    rateLimit("personal-data", subject, caller.subject)       // 429
    if large or prefer async: return 202 job(personal, subject)   // 0008 amendment section 6
    scope = (subject == caller.subject) ? ALL : caller.tenant
    doc = build(subject, scope)                               // the forget list, read only
    append(personal-data-exported { subject, format, counts, sha256(doc) })
    stream(doc, format)                                       // JSON or ZIP
```

## How it composes

- **0003.** The export reads exactly the stores `forget` erases; the generator emits both from one
  list, so a new store (a later proposal) joins both or neither.
- **0003 audit amendment.** The `events` section is found through its index.
- **0004.** Actors, the access rule, acting-as refused, the caller metadata of the export event.
- **0012.** Personal files, as entries and, in the ZIP, as bytes.
- **0018.** Events and field names in their current shape.
- **0020.** Inbox items, preferences and push subscriptions of the person.
- **1002 amendment.** The `429` answer and the door limits.
- **1003.** The catalog lists the door and the `privacy` context; `/_dev/events` shows the export
  events.
- **1004.** The door with its two content types; the document as the component
  `PersonalDataExport`.

## Backwards compatibility

A model without `personal-export` gets no door and no `privacy` context. Nothing stored changes.

## Out of scope

- **Data outside the app**: the identity provider's copy (0011), mails already sent, backups.
  The operator answers for those by other means; the document says what the app holds.
- **Deciding requests**: checking who is asking (identity proof by mail, a letter) is the product's
  process before an admin calls the door.
- **Corrections** (Art. 16): an ordinary command of the model.

## Open points

- **The subject id behind a host sign-in** (0011 host platforms amendment): with a linked host
  account the default rule works; with an unlinked one the host subject is not a data subject id.

## Constants

| Name                           | Value                          |
|--------------------------------|--------------------------------|
| PERSONAL_EXPORT_RATE           | `3/1h`, per subject and caller |
| PERSONAL_EXPORT_SYNC_MAX_ROWS  | 5 000                          |
| PERSONAL_EXPORT_SYNC_MAX_BYTES | 50 000 000                     |
| PERSONAL_EXPORT_MAX_MS         | 300 000 (five minutes)         |

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-121 to R17-129 of the [blueprint](../blueprint/BLUEPRINT.md), and the background job with its
download link is R17-108 to R17-113, shared with the
[0008 export amendment](0008-query-parameters.md#amendment-2026-12-15-export). The example is
[`examples/0019-personal-data-export/`](../examples/0019-personal-data-export/), and the C4 scenario
[`personal-data-export.yaml`](../conformance/scenarios/personal-data-export.yaml) runs it on both
targets. Not built yet: the `notifications` section, which nimbus 0.6.0 answers as `null` also in
an app with 0020.

## Prior art

- **GDPR Art. 15 (right of access)** and **Art. 20 (right to data portability)**, and the EDPB
  Guidelines 01/2022 on the right of access: complete, intelligible, all data held, including its
  history and its sources.
- **"Download your data" exports** of large platforms: one archive, a JSON per area, media files
  beside it; the ZIP of section 2 follows that layout.
- **The transactional record of a disclosure** (an access log of who got what): section 5.

## References

- GDPR: https://eur-lex.europa.eu/eli/reg/2016/679/oj
- EDPB Guidelines 01/2022 on data subject rights, right of access
- [0003](0003-data-classes.md), [0003 audit amendment](0003-data-classes.md#amendment-2026-12-15-audit-log),
  [0004](0004-actors-and-access.md), [0012](0012-uploads.md), [0018](0018-model-versioning.md),
  [0020](0020-notifications.md), [1002 amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing),
  [1004](1004-client-contract.md)
