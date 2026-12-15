# ESDM Extension Proposal 0003: Data Classes

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over every event field: a required mark that says which of three
  stores the field's data belongs to, and a routing rule the generated backend follows. **No
  schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `event` documents (one annotation per data property, required), the generated
  backend (two new store seams beside the event store and the read store), the PostgreSQL event
  store format (blueprint section 9); amends 1001's module map
- **Related:** 1001 (the module map this adds seams to), 1002 (failure rules for the new writes),
  0007 (boundaries over personal fields), 0001/0002 (the guards, unchanged)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

The event store is forever: that is its job, and that is the problem. A name, an e-mail address
or a phone number written into an event cannot be erased. A secret written into one is a leak
that every replay copies again. The model has no field for the question "how sensitive is this
data", so the answer lives in each handler and each product, and nowhere stable.

This proposal makes the sensitivity a model fact, and the routing a generator fact:

1. **Every event data property carries one of three marks**: `x-data-class: none | personal |
   secret`. The mark is required. An unmarked property is a lint error, not a default.
2. **`none`** is ordinary domain data. It stays in the event, exactly as today.
3. **`personal`** is data a person has the right to have erased. It never enters the event
   store. It goes to a **personal event log** in PostgreSQL: the same event format and the same
   hash formula as the event store, but **one hash chain per person**, so one person's events can
   be deleted without breaking anyone else's chain.
4. **`secret`** is a credential. It goes to a **secrets table** with no history. A second mark,
   `x-secret: hash | encrypt`, says how it is kept.
5. **The main event carries references, not bytes**: the person's id in place of a personal
   field, the secret's key in place of a secret.
6. **The backend routes by the mark, never by hand.** The write order is fixed (section 6).
7. **Erasure is a command in the model.** `forget` deletes the person's chain and appends an
   event that carries the person's id, never the data.

## The idea in one example

```yaml
kind: event
name: customer-registered
scope: { domain: shop, boundedContext: crm, aggregate: customer }
data:
  type: object
  properties:
    customerId: { type: string, x-data-class: none }
    name: { type: string, x-data-class: personal }
    email: { type: string, x-data-class: personal }
    password: { type: string, x-data-class: secret, x-secret: hash }
```

The generated backend, on `register-customer`:

1. appends `customer-registered` with `name` and `email` to the personal log, on the chain of
   customer `42`,
2. writes the password's hash into the secrets table under the key `customer/42/password`,
3. appends `customer-registered` to the event store with `name` and `email` replaced by the
   person reference and `password` replaced by the key,
4. the `customers` read model joins the personal fields back at read time, so a query answers
   the real name until `forget-customer` runs, and "erased" after it.

A later `customer-email-changed` appends a new event to the same chain. Nothing is overwritten;
a read takes the newest value, from a row that the write keeps up to date (section 3), never by
walking the chain.

## Motivation

### Erasure is a legal duty with a technical shape

The right to erasure does not ask the store to forget its history. It asks the operator to stop
holding the person's data. Splitting the bytes from the history gives both: the audit trail
stays complete and replayable, and the person's data is physically gone. That split is routing,
and routing is the generator's job, not the handler author's.

### Secrets in an event store are the worst failure

An event store replays to every projector. A secret that enters it once is copied into every
read model, every backup and every replay. A plain table with no history is the smallest
possible blast radius: one row, replaced on rotation, deleted with the account.

### The model is where the knowledge already sits

Whether a field is personal is a domain fact. The generator, the lint and the console all read
the model, so the mark goes where the field is declared, next to its type.

## Why a convention

The mark changes no schema shape: it is an annotation on a property the core already allows, and
`esdm lint` accepts it today. The routing changes no model semantics: `decide` still sees the real
values, `evolve` still produces the same event, queries still answer the same rows. The new parts
are two store seams, and seams are 1001's own device: a port with fixed function names.

## Specification

### 1. The marks

On every `data` property of every event document:

```yaml
properties:
  name: { type: string, x-data-class: personal }
  apiKey: { type: string, x-data-class: secret, x-secret: encrypt }
```

- `x-data-class` is `none`, `personal` or `secret`. Any other value is an error (E1). A missing
  mark is an error (E2): the decision is made once, visibly.
- `x-secret` is required on a `secret` field and allowed nowhere else (E5):
  - `hash`: the value is only ever checked, never read back (passwords, one-time tokens). The
    table keeps a slow password hash (Argon2id).
  - `encrypt`: the value must be used again (a partner's API key). The table keeps it encrypted
    with a key the app gets from its environment, never from the model or the event store.
- A command property that feeds a `personal` or `secret` event property takes the event's mark.
  A command may not weaken it (E3).
- Read models take no marks. A read model joins a personal field at read time; copying its value
  into the stored row is an error (E4). A secret never reaches a read model. Because the read
  store does not hold a personal value, a query may not hand it to the store as a sort key, a
  constraint, a search field or a row rule column (E8).

### 2. Whose data it is

Every personal field belongs to one person, the **data subject**. By default that is the subject
of the event's own aggregate. An event about someone else (an inquiry that names a contact
person) points at that person's id with `x-data-subject: <field>` on the personal property.

The data subject's id must itself be `none`-marked and must not be personal data (E6): it is
the opaque id that stays in the event store forever. A generated id qualifies; an e-mail address
does not.

### 3. The stores

| Store                                                               | Holds                            | Chain                          | Delete                                    |
|---------------------------------------------------------------------|----------------------------------|--------------------------------|-------------------------------------------|
| event store (EventSourcingDB, or the PostgreSQL table `eventstore`) | `none` fields and the references | one chain over the whole store | never                                     |
| `personal_events` (PostgreSQL)                                      | `personal` fields                | one chain per data subject     | a whole chain, by `forget`                |
| `secrets` (PostgreSQL)                                              | `secret` fields                  | none                           | replaced on rotation, deleted by `forget` |

On an EventSourcingDB target, PostgreSQL holds `personal_events`, `secrets` and an `outbox`
(section 6). On a PostgreSQL target, all three tables share one database and one transaction.

`personal_events` is its own table, not a column of `eventstore`, because:

- the database role of the app has no DELETE on `eventstore`, and DELETE on `personal_events` only
  (the schema belongs to a separate owner role, so the app role cannot grant itself DELETE),
- the chain rule differs,
- backups of `personal_events` can follow a shorter retention.

**The newest value row.** A read never walks a chain. Beside `personal_events` the app keeps one
row per data subject, record and field with the newest value (`personal_newest`: `subject`,
`record`, `field`, `value`, `position`, `event_id`). The record is the event store subject of the
event that wrote the value (the aggregate the field belongs to), so two records of one data subject
keep two values: every note of an owner shows its own text, not the newest text of the owner.

- The row is written in the same transaction as the `personal_events` row it mirrors (on the
  EventSourcingDB target with the outbox row, section 6), as an upsert that keeps the higher
  `position`. A row and its chain can never disagree after a commit.
- A read joins the personal fields of a page with one indexed lookup per page (subject, record and
  field), so the cost of a read is the size of the page, never the length of a chain. A subject
  with 80,000 events reads as fast as one with a single event.
- The chain stays the source of truth: the row can be rebuilt from it (`ops verify` compares
  them), and the hash chain covers the chain, not the row.
- `forget` deletes the rows with the chain, in the same transaction. An erased value joins as null.
- The row holds a personal value, so it is personal data under 0003: never in a read model, never in
  a log, deleted with the subject.

**A write limit per data subject.** A command that writes personal fields counts one write for each
data subject it writes. Above PERSONAL_WRITES_PER_MIN writes for one subject in a minute the door
answers `429 TOO_MANY_REQUESTS` with `details.errorCode` `PERSONAL_WRITE_LIMIT` and `Retry-After`,
and writes nothing. A reaction (a policy or a process manager) is counted like a door but never
answered: it waits and retries under the 1002 rules. The limit bounds how fast one caller can grow
a chain, which is what a read used to pay for.

### 4. One event format, one hash formula

`eventstore` and `personal_events` store the event the way EventSourcingDB stores it, and compute
the hash with the EventSourcingDB formula. One reader and one hash check then work for every
store of the app. The official client's hash check must accept every row.

A column is stored only when its value is known and means something:

| Column                                            | Value                                                                                                                                 |
|---------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| `id`, `source`, `subject`, `type`, `time`, `data` | as today                                                                                                                              |
| `specversion`                                     | `1.0`, a constant that the hash formula covers                                                                                        |
| `datacontenttype`                                 | `application/json`, a constant that the hash formula covers                                                                           |
| `predecessorhash`                                 | `eventstore`: the previous event of the store. `personal_events`: the previous event of the same data subject. 64 zeros for the first |
| `hash`                                            | the EventSourcingDB formula version 2, over `time` and `data` exactly as stored                                                       |
| `position`                                        | PostgreSQL only: the read order, as today; in `personal_events` it orders each chain, and the newest value is the highest `position`  |
| `traceparent`, `tracestate`                       | the trace context of the write, when there is one (as the app already sends it to EventSourcingDB); empty otherwise                   |

**Formula version 2** (the official client 2.3.4): `esdb:hash:v2:` followed by the lower-case hex
SHA-256 of these values joined by a line feed: `esdb:hash:v2:`, `specversion`, `id`,
`predecessorhash`, `time`, `source`, `subject`, `type`, `datacontenttype`, `traceparent`,
`tracestate`, `data`. A missing field is written as `-`, so the trace fields can stay empty and
the hash still verifies. The client checks every event in the version its hash names.

This changes the PostgreSQL event store of blueprint section 9. Its rows get `hash_version` 2,
and the trigger and the append function get the next versioned name (R8-3), so rows written
with version 1 stay valid and keep verifying with the old formula.

**The same metadata on both targets.** The hash covers the caller (0004), the correlation and the
causation on both targets. On EventSourcingDB the app keeps them in an envelope inside `data`:
`{"payload": <event data>, "nimbusMeta": {"correlationid", "causationid", "caller"}}`. On PostgreSQL
they are the columns `caller`, `correlation_id` and `causation_id`, and the `data` the hash covers is
the same envelope built from them (`eventstore_data_v2(payload, correlation_id, causation_id,
caller)`, jsonb text). A part that is null is left out of the envelope on both targets. The
envelope holds these three and nothing else: an event's CloudEvents `dataschema` is kept by
neither target (blueprint R15-64).

### 5. The secrets table

| Column       | Rule                                                        |
|--------------|-------------------------------------------------------------|
| `key`        | the reference the event carries: `<aggregate>/<id>/<field>` |
| `kind`       | `hash` or `encrypt`                                         |
| `value`      | the hash, or the encrypted value                            |
| `rotated_at` | the write time                                              |

- Write is an upsert. A rotation may be an event; the event carries the key, never the value.
- Read through the seam only: `verifySecret(key, candidate) -> bool` for `hash`,
  `secret(key) -> value?` for `encrypt`. Read models never read it.
- The password of own sign-in (0004 section 10) is such a `hash` secret, and this row is its only
  hash: sign-in, a password change and a reset read and write it here (blueprint R15-62).

### 6. Write order

One command can write three stores. The order makes a crash safe:

**PostgreSQL target.** One transaction writes the `personal_events` rows, the `secrets` rows and
the `eventstore` row. All of them, or none.

**EventSourcingDB target.** PostgreSQL first, then EventSourcingDB:

1. One PostgreSQL transaction writes the `personal_events` rows, the `secrets` rows and an
   `outbox` row that holds the event for EventSourcingDB. It also locks the data subject's chain
   until the command ends.
2. The command then writes the event to EventSourcingDB itself, with the precondition the
   command was decided on, and deletes the outbox row.
3. If the precondition fails (another command came first), the command deletes its own
   `personal_events` and `secrets` rows and the outbox row, and answers 409. The deleted
   personal rows are always the head of their chain, because of the lock.
4. If the app crashes between step 1 and step 2, a **relay** (a loop in the app) finds the
   outbox row after the restart and writes the event. The event carries the outbox row's id, so
   after a failed precondition the relay can tell "my event is already stored" from "another
   command came first". In the second case it deletes the orphan rows as in step 3.
5. A new command on the same data subject first lets the relay finish that subject's open
   outbox rows.

The reverse order is wrong: an event stored in EventSourcingDB before its personal data is
stored can never be removed.

### 7. The forget command

The model declares it like any command on the person's aggregate and marks it with
`esdm-extensions.io/forget: "true"`; the generator writes its body, the seam call:

```
forget-customer(customerId):
    personalEvents.erase(subject of customerId)    // DELETE the whole chain
    secrets.erase(keys of customerId)
    forgotten.add(customerId)
    append(customer-forgotten { customerId })      // the id, never the data
```

`customer-forgotten` is a normal `none` event. Read models show "erased" from then on.

**Backups.** A restore brings deleted chains back. The `forgotten` table keeps only the ids of
forgotten data subjects; at every boot the app deletes the chains of the ids it lists before it
starts serving. That covers a restore of the event store and the personal tables to different
points. It does not cover a restore of `forgotten` itself to a time before a forget: that id is
not listed, so its chain comes back. A later amendment closes that gap (boot reads the forget
events of the event store, and every backup exports a forget list).

**What else goes.** The person's own sign-in account (0004 section 10) and personal files (0012
section 6) are deleted after the forget write, not in its transaction: retried until done, and
repeated at boot for every forgotten id.

### 8. Custom fields

Customers want fields of their own on a record (a machine's serial plate, a contact's birthday).
The model cannot name them, so it gives the record one free object for them, and every value in it
is erasable data, marked or not.

**In the model.** One property per document, on the command, the event and the read model:

```yaml
customFields:
  type: object
  x-custom-fields: { endEvents: [delisted] }
```

- An object without `properties`. Event properties carry no `x-data-class` here: the values are
  always stored like `personal` data (E7 refuses another mark).
- `endEvents` lists the record's events after which a customer may let values go (see retention).

**Field definitions.** The generator emits a context `custom-fields` with one aggregate per tenant
(0004 `caller.tenant`) and the commands `define-field`, `change-field` and `remove-field`. They are
open to the domain's `role-admins` actors (0004 section 6) and need a caller with a tenant. A model
aggregate may not be named `custom-fields` (E9). A definition holds:

| Field                      | Meaning                                                                            |
|----------------------------|------------------------------------------------------------------------------------|
| `record`                   | which model document it extends (`company`)                                        |
| `name`, `type`, `required` | `type` is a field type of 0017 (`text`, `select`, `rating`, `link`, `location`...) |
| the type's options         | as 0017 lists them for that type (`options`, `max`, `to`, `minimum`, `pattern`...) |
| `personal`                 | the value is about a person (section 2)                                            |
| `retention`                | `keep`, `days: N`, or `until: <one of endEvents>`                                  |
| `filter`, `sort`           | the field may be used as a filter or a sort key (default `true`)                   |
| `search`                   | the field's words count for `q` (0009), with a weight (default off)                |
| `facet`                    | the field counts as a facet (0009; `string` and `boolean` only)                    |

**Input checks.** The checks, their order and the error shape are those of 0017 sections 1 and 2,
unchanged: a custom field and a model field of the same type accept and refuse the same values.
On top, an unknown field is `400`, and the whole `customFields` object is limited to 16 KB. An app
without the `custom-fields` context (no callers, or no `role-admins`) defines no field, so every
value it is sent is unknown (blueprint R15-88). A
changed definition applies to new commands only; an old value that no longer fits stays readable
and is treated as missing by filters and sorts.

**Checked definitions.** `define-field` and `change-field` run the lint of 0017 (E1 to E6) on the
definition and refuse a failing one with `400`.

**Storage.** Each value is its own chain in `personal_events`, keyed by the record's id and the
field name; each event of the chain holds the value as `data.value`. The event store holds only the
reference, as for any personal field. An update appends to that chain; a read takes the newest
value.

**Erasure.** A value goes when its chain is deleted, in one of three ways:

1. **By hand:** the generated command `erase-custom-field` with `{record, id, name}` (the model
   document, the record's id, the field name). The tenant is that of the caller of the record's
   first event.
2. **By time:** a definition with `days: N`. A loop deletes chains older than N days once an hour;
   a chain is older than N days when its newest value is.
3. **By an event:** a definition with `until: <event>`. Storing that event of the record deletes the
   chain in the same write (section 6).

Each record follows the definitions of its own tenant (the caller of its first event). Two tenants
may define a field of the same name with other rules: each tenant's `days` and `until` apply only to
its own records (blueprint R15-67).

`forget` (section 7) deletes every value of a field marked `personal` whose record names the
forgotten data subject. Each erasure appends a `custom-field-erased` event (record, field, reason),
never the value.

**The erasable index.** To filter, sort and search, the read store keeps a copy of the custom
values in a side table beside the read model (record id, field, one typed value column per type),
and the search index (0009) keeps their words. This is the one exception to E4, and it is safe for
three reasons:

- The copy is fed from `personal_events`, never from the event store, so a rebuild cannot bring back
  an erased value.
- Every erasure deletes from the chain, the side table and the search index in the same step (one
  transaction on PostgreSQL; on a separate read store the erasure retries until all three are gone,
  and a query never answers a value whose chain is gone).
- The side table and the search index hold nothing that the chain does not hold.

`ops rebuild-index <read model>` rebuilds the side table from `personal_events`; a name that is no
read model with custom fields exits 2 with `UNKNOWN_READ_MODEL`.

**Queries (amends 0008 and 0009).** A query over a read model with custom fields takes:

| Parameter                            | Meaning                                              |
|--------------------------------------|------------------------------------------------------|
| `cf.<name>=<value>`                  | equals; a list repeats the key (one of)              |
| `cf.<name>.from`, `cf.<name>.to`     | a range, for the types 0017 section 5 names          |
| `cf.<name>.contains`                 | a word in a `string` value                           |
| `sort=cf.<name>` / `sort=-cf.<name>` | sort by the field; records without a value sort last |
| `q`                                  | also matches the words of `search` fields (0009)     |
| `facets`                             | also counts `facet` fields, under `cf.<name>`        |

A field whose definition has `filter`, `sort`, `search` or `facet` set to false is refused with
`400 INVALID_INPUT` (`details.errorCode` `INVALID_PARAMETER`, naming the query and the parameter),
as is an unknown field. Each case has a fixed message (blueprint R15-58). The row rule of 0004 applies first, so a caller never
filters across tenants. Total counts and facet counts follow 0008 and 0009 unchanged.

**Rules.** A model rule (0001 guards, 0002 conditions and invariants, 0004 access rules) may read
`data.customFields.<name>` and `state.customFields.<name>`; a field that is not defined for the
caller's tenant reads as null. The aggregate state holds the custom values, joined from their chains
like any personal field.

**Size.** At most 50 definitions per record and tenant (`409 LIMIT_REACHED` on the 51st), so the
side table and the index stay small.

### 9. What the console shows

The 1003 catalog lists, per event, its personal and secret fields, so a reader sees the
sensitive surface at a glance. `/_dev/events` shows the references, as stored.

### 10. Conformance

A C4 scenario checks, on both targets:

- a registered customer's name answers in the query (joined),
- the event in `/_dev/events` holds the reference, not the name,
- the secret answers nowhere in events or read models; a login with the right password passes,
  with a wrong one fails,
- a changed e-mail answers the new value, and the chain has two events,
- two records of one data subject each answer their own value; a subject with a long chain
  answers a page as fast as a short one (the read uses the newest value row); the write above
  PERSONAL_WRITES_PER_MIN for one subject answers `429 PERSONAL_WRITE_LIMIT` and stores nothing,
- `forget-customer` runs; the chain is gone, the event store still replays, the query answers
  "erased", and the hash check of the other chains still passes,
- the official client's hash check accepts every row of `eventstore` and `personal_events`,
- a crash between the PostgreSQL write and the EventSourcingDB write ends with the event stored
  once (the relay), and a lost precondition ends with no orphan rows.
- the console surface of 1003 gives the scenario what it reads (blueprint R15-84): the chain of a
  subject, a check of a secret, a test clock that runs the retention sweep, a rebuild of the custom
  field indexes, a replay and the hash check,
- custom fields: a value sent with a record answers in the query and is absent from
  `/_dev/events`; a wrong type and a false `check` are `400`; a filter, a range, a sort, `q` and a
  facet on custom fields answer the right rows; it is erased by hand,
  by time (with a test clock) and by an end event, and after each the events, the answers, the
  filters and the search no longer find it, also after a read model rebuild.

## Validation

Errors, raised by the generator's lint:

| Code | Rule                                                                                                                                                                |
|------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | `x-data-class` is not `none`, `personal` or `secret`.                                                                                                               |
| E2   | An event data property without `x-data-class`.                                                                                                                      |
| E3   | A command property feeds a `personal` or `secret` event property and is marked weaker.                                                                              |
| E4   | A read model stores a personal value (except the erasable index of custom fields, section 8), or reads a secret.                                                    |
| E5   | A `secret` field without `x-secret`, or `x-secret` on a field that is not `secret`.                                                                                 |
| E6   | The data subject's id is missing, not `none`, or itself personal data.                                                                                              |
| E7   | `x-custom-fields` on a property that is not an object, or that has `properties` or an `x-data-class` mark; an `endEvents` entry that is not an event of the record. |
| E8   | A query hands a personal column of its read model to the read store: as a sort key, a constraint, a search field or in a row rule (0004).                           |
| E9   | A model aggregate named `custom-fields` while the model has custom fields and callers (0004): the name of the app's own context.                                    |

Warnings:

| Code | Rule                                                                            |
|------|---------------------------------------------------------------------------------|
| W1   | A `personal` field that no read model reads: erasable data with no reader.      |
| W2   | A `secret` field that no command changes: it can never be rotated.              |
| W3   | A model with personal fields but no command marked `esdm-extensions.io/forget`. |

## How it composes

- **1001.** Two new seams beside the event store and read store ports: `personalEvents`
  (append, read a chain, erase a chain) and `secrets` (upsert, verify, read, erase).
- **0001/0002.** Guards and conditions see the real values; nothing in the rule languages
  changes.
- **0005.** A policy or a process manager reads its events from the feed, so it sees the
  references the event store holds, never the values. A reaction that needs a value reads it by
  its reference: a personal value from the subject's chain, a secret through the seam (blueprint
  R15-61).
- **0007.** A boundary over a personal field (one account per e-mail) finds the value by a keyed
  hash in an erasable lookup beside the chains, never in the event (blueprint R15-59, R15-60).
  Forget deletes the hash with the chain, so the value can be used again.
- **1002.** A seam write failure is a transient failure like any store write; the same retry and
  halt rules apply. The relay is a loop under the same rules as the projection loops.

## Backwards compatibility

A model with no marks does not compile once a generator implements this proposal: E2 is the
rule. The migration is mechanical (add `x-data-class: none` to every ordinary field), and the
lint lists every missing mark in one run. A generator that does not implement it carries the
marks as it carries other annotations today.

The PostgreSQL event store keeps its version 1 rows; new rows use version 2 (section 4).

## Out of scope

- **Encryption at rest of the personal log.** The operator's PostgreSQL encryption is deployment.
- **Where the log lives (data residency).** A deployment fact, one setting of the seam.
- **Consent (why the data is held).** A domain question the model can carry in ordinary fields.
- **Anonymization instead of erasure.** `forget` erases. A model that wants statistics keeps its
  own `none`-marked derived data.
- **Key rotation for `encrypt`.** The first version reads one key from the environment. The key
  ring, subkeys per use, a key id per row and `ops rekey` are left to a later amendment.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The example
[`examples/0003-data-classes/model/`](../examples/0003-data-classes/model/) and the C4 scenario
[`conformance/scenarios/data-classes.yaml`](../conformance/scenarios/data-classes.yaml) cover
section 10, except the crash and the lost precondition, which are tests inside the generator
(blueprint R15-30, R15-31). The rules are R15-29 to R15-46, R15-59 to R15-61, R15-67, R15-74, R15-81, R15-84 and R15-88
of the [blueprint](../blueprint/BLUEPRINT.md).

## Prior art

- **GDPR Art. 17 (erasure)** and the event-sourcing community's answer, crypto-shredding: the
  split into a second store reaches the same end without one key per person. This draft chose the
  split because key management is a system of its own.
- **The transactional outbox**: write the message in the same transaction as the data, and let
  a relay deliver it. Section 6 is that pattern.
- **EventSourcingDB's hash chain**: the format and formula that section 4 adopts.

## References

- [1001](1001-runtime-module-map.md), [1002](1002-runtime-contract.md),
  [1003](1003-domain-console-contract.md), [0007](0007-dynamic-consistency-boundary-semantics.md)
- Blueprint section 9, hash chain
