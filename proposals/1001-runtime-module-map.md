# Generator Proposal 1001: The Runtime Module Map

- **Status:** Draft, written 2026-11-30 (not part of upstream ESDM); the owner's decisions of
  2026-11-30 are in *Decided*. Implemented in all seven generators, see
  *Implementation status*
- **Target:** the *structure* of every generated app: one list of modules, each with the same
  function interfaces in every generator. **No schema change, no new kind, no change of behaviour
  beyond [1002](1002-runtime-contract.md)**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generators of the family (esdm-2-nimbus, esdm-2-symfony, esdm-2-python,
  esdm-2-opencqrs, esdm-2-rust) and the two that are coming (C#, Go on ArchitectureKit). Models and
  the HTTP surface are untouched
- **Related:** [1002](1002-runtime-contract.md) fixes *what* the runtime does; this proposal fixes
  *where* each rule lives. Builds on [1003](1003-domain-console-contract.md),
  [0005](0005-reaction-payload-mapping.md), [0006](0006-process-manager-semantics.md),
  [0007](0007-dynamic-consistency-boundary-semantics.md), [0008](0008-query-parameters.md),
  [0009](0009-search-index.md), [0010](0010-external-systems.md)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about the generators today, those are marked **MEASURED**
> (read from the working trees on 2026-11-30, uncommitted changes included).

## Summary

The five generators keep the same contract (1002, C4, level 2), but each grew its own structure to
keep it. A bug found in one cannot be mapped to the others, because the code that holds the rule
has a different name, a different cut and sometimes a different mechanism in each. This proposal
fixes one module map:

1. **Sixteen modules**, the same in every generated app, each with named functions, inputs,
   outputs and errors (section 2).
2. **Two adapter seams and nothing else differ per target**: the *event store* (EventSourcingDB
   or PostgreSQL) and the *read store* (section 3). Everything above them is one shared runtime
   per generator, copied byte for byte into both targets.
3. **One naming table**: function names are language-neutral here and take the language's case
   (section 4); ids an operator sees (subscription ids, collection and table names) are the same
   string in every generator.
4. **Every design is taken from a generator that already has it**, named per module.
5. **A migration per generator**, ordered so each step keeps unit tests, C4 and level 2 green
   (section 7).

## Motivation

### MEASURED: the same rule, five shapes

| Concern                             | nimbus                                   | symfony                                      | python                                        | opencqrs                         | rust                                                    |
|-------------------------------------|------------------------------------------|----------------------------------------------|-----------------------------------------------|----------------------------------|---------------------------------------------------------|
| Decide on PostgreSQL                | pure decide + own store                  | Patchlevel aggregate roots                   | `eventsourcing` library aggregates            | OpenCQRS `@CommandHandling`      | pure decide + own store                                 |
| Decide on EventSourcingDB           | pure decide                              | static decider + service                     | pure decide + `App` class                     | OpenCQRS `@CommandHandling`      | pure decide                                             |
| Re-decide loop lives in             | `decideAndWrite` (shared)                | service loop / `OptimisticWrite` (per store) | `_append_decided` / `_decided` (per store)    | `Decide.send` (shared)           | `store_domain::mutate` (shared)                         |
| Keyed lanes (1002 §9)               | yes, two engines (ESDB stream, PG batch) | **no**, one event at a time                  | yes, `keyed.py` (stream and batch)            | yes, `Subscriptions.handleKeyed` | yes, `Lanes` + `Window`                                 |
| Decode and lane key under halt rule | no                                       | no                                           | yes (`value_or_halt`)                         | yes (`FeedEvents`)               | yes                                                     |
| Registry                            | in memory, broadcast to isolates         | Mongo / DBAL status store                    | Mongo / ORM status store, heartbeat           | static in memory                 | in memory                                               |
| Reaction idempotency                | causation on the event                   | causation (ESDB), `policy_mark` table (PG)   | causation (ESDB), `subscription_handled` (PG) | causation on the event           | causation on the event **and** `handled_events` markers |
| Boundary check (0007)               | EventQL precondition / in-append guard   | EventQL precondition / lock + re-read        | EventQL precondition / advisory locks         | **in-JVM lock only**             | EventQL precondition / in-append guard                  |
| PM command dispatch                 | in process                               | HTTP sub-request (`KernelCommandBus`)        | in process                                    | in process                       | in process                                              |
| Read models on PostgreSQL           | MongoDB                                  | PostgreSQL tables                            | PostgreSQL tables                             | MongoDB                          | MongoDB                                                 |
| Process topology                    | one process, HTTP isolates               | api + process + one worker per subscription  | api + worker (parts)                          | one process                      | one process                                             |
| Policy subscription id              | `<policy>_1`                             | `<policy>` (no `_1`)                         | `<policy>_1`                                  | `<policy-name>`                  | `policy.<name>`                                         |

Each column passes the same checks. But a halted policy on symfony is found under a different id
than on rust, a fix to boundary races on rust does not apply to opencqrs (which has no store-side
check), and a fix to the python PostgreSQL decide does not apply to nimbus (which has no
aggregate library). Two more generators are about to start; without a map they will make a sixth
and seventh shape.

### The good news: most of it already agrees

Measured across all five: the error envelope and its codes, `ATTEMPTS = 3`, the write backoff
(`attempt * 5 ms` plus 0 to 9 ms jitter), the subscription pace (500 ms doubling, 30 s cap), the
halt after 3 non-transient failures, the transient set (lost race codes, SQLSTATE 08xxx, 40001,
40P01, 57P01 to 57P03, connection errors), `IN_FLIGHT = 16`, the PM instance document with an
embedded outbox, the external runtime (`send`, `run_effects` with 2 rounds, `signature_ok`,
`fingerprint`), the query runtime split (shared engine over a row source), the health body. The
map below mostly names what is already there and moves it to one place.

## Why a structure proposal, and not a code library

A shared library cannot span five languages. What can be shared is the cut: the list of modules,
the functions on their faces and the seam to the store. With the cut fixed, a bug report reads
"`subscription.handle_or_halt` does not count a decode failure" and every generator knows which
function to open. 1002 says what; 1001 says where.

## Specification

Keywords **must** / **should** / **may** in the RFC-2119 sense. "Module" means a named unit of the
generated app (a file, a class, a package: whatever the language calls it). A module **may** span
several files; it **must not** be merged into another module.

### 1. Conventions

- **Function names** below are written in `snake_case`. Each language applies its own case
  (`handleOrHalt` in TypeScript, Java and PHP; `handle_or_halt` in Python and Rust;
  `HandleOrHalt` in C# and exported Go). The words stay the same. Go keeps one package for
  several modules, so it may also use its package forms: `main` for the entry point, a method on a
  type (`Registry.Register` for `register`), the name followed by its module's or item's word
  (`LoadCursor` for `cursor.load`), and Go's capitals for initialisms (`SignatureOK`).
- **Per-model functions** carry the model item's name: `decide_<command>`, `project_<read_model>`,
  `key_<read_model>`. Model names keep their kebab form in ids and their language case in code.
- **Errors** are named by their 1003/1002 `errorCode`. A language **may** use exceptions, result
  types or error values; the name of the error kind is the code (`IllegalTransition`,
  `SubjectNotPristine`, `ConcurrencyConflict`, `ConcurrentWrite`, `InvariantViolation`,
  `GuardViolation`, `InvalidId`, `InvalidInput`).
- **Types** used below: `Event { id, type, subject, data, causation, correlation }`,
  `Position` (opaque, ordered; event id on EventSourcingDB, global sequence on PostgreSQL),
  `Version` (opaque; the subject's newest event id, or its playhead), `Failure { transient,
  message }`.
- **Shared** means: generated from one source in the generator and byte-identical in both
  targets. **Per store** means: one implementation per event store, behind the seam of section 3.

### 2. The module map

Sixteen modules, seven more from blueprint 0.4 (M17 to M23), eleven from blueprint 0.5 (M24 to M34) and
seventeen from blueprint 0.6 (M35 to M51). The column **1002** names the rule
a function serves; **from** names the generator whose design the entry is taken from.

#### M1 `store` (event store port; per store)

The only module that talks to the event store. Taken from **rust** (`store.rs`, one per target, with
an identical API) and **nimbus** PostgreSQL (`eventstore_append` names the failed precondition).

| Function   | Input                                                         | Output                                             | Errors                                                             | 1002                |
|------------|---------------------------------------------------------------|----------------------------------------------------|--------------------------------------------------------------------|---------------------|
| `load`     | subject                                                       | `Loaded { events, version: Version?, causations }` | `Unreachable`                                                      | 5, 8                |
| `append`   | subject, events, preconditions, `{ correlation, causation? }` | nothing                                            | `PreconditionFailed { which? }`, `MalformedSubject`, `Unreachable` | 4, 5                |
| `observe`  | after: Position?                                              | stream of `Event` with Position                    | `Unreachable`                                                      | 7                   |
| `head`     | none                                                          | Position?                                          | `Unreachable`                                                      | 7 (start at end)    |
| `query`    | boundary selector                                             | list of `(Position, Event)`                        | `Unreachable`                                                      | 0007                |
| `probe`    | none                                                          | nothing                                            | `Misconfigured`, `Unreachable`                                     | 3, 11               |
| `recent`   | count                                                         | list of Event                                      | `Unreachable`                                                      | 1003 `/_dev/events` |
| `classify` | a raw store error, `booted`                                   | `Transient`, `Refusal`, `Misconfigured` or `Fatal` | none                                                               | 1, 11, 14           |

`Precondition` has four forms: `pristine(subject)`, `on_version(subject, version)`,
`populated(subject)`, `boundary(instance, position)`. `PreconditionFailed.which` is filled where
the store can say it (PostgreSQL), empty where it cannot (EventSourcingDB names only its number; the
caller explains it by reading again, 1002 §5). `causation` is stored on every event:
`data.nimbusMeta.causationid` on EventSourcingDB, a `causation_id` column on PostgreSQL (both
**nimbus** and **rust** do this today).

- `probe` is a real authenticated call, not a bare ping (1002 §11): on EventSourcingDB
  `POST /api/v2/system/verify-token`; on PostgreSQL `SELECT 1 FROM eventstore LIMIT 1` as the app's
  user. It replaces the old `ping`; `/health` and the boot check both use it.
- `classify` parses the store's error (1002 §14). On EventSourcingDB the
  code of the `error` item decides: a failed precondition (`precondition-violated`) is `Transient`, a
  schema violation (`event-schema-violated`) is `Refusal`. It never decides by the status alone and never by a substring
  of the whole response. HTTP 401 and 403, SQLSTATE class `28`, `3D000`, `42P01`, `42501`, `42703`,
  `42P07` and `42710` are `Misconfigured`; an unresolvable host is `Misconfigured` while `booted` is false and
  `Transient` after boot (1002 §11). A stream the store closes (EventSourcingDB
  `server-shutting-down`, a clean end of the observe stream, a restart) is `Transient`
  (1002 §10).

#### M2 `write` (command handling; shared)

Taken from **nimbus** `write/decide.ts` (shared verbatim, store only in the header) and **rust**
`store_domain.rs`.

| Function         | Input                                                          | Output                                                         | Errors                                                 | 1002        |
|------------------|----------------------------------------------------------------|----------------------------------------------------------------|--------------------------------------------------------|-------------|
| `create`         | command name, subject, events, causation?                      | result                                                         | `SubjectNotPristine`                                   | 4           |
| `mutate`         | command name, subject, causation?, `decide: (state) -> events` | result                                                         | domain errors, `ConcurrencyConflict` after `ATTEMPTS`  | 5, 8        |
| `mutate_checked` | as `mutate`, plus boundaries                                   | result                                                         | domain errors, `InvariantViolation`, `ConcurrentWrite` | 5 (0007 §6) |
| `backoff`        | attempt                                                        | duration (`attempt * 5 ms` + 0..9 ms)                          | none                                                   | 5           |
| `assert_safe_id` | id                                                             | nothing                                                        | `InvalidId`                                            | 8           |
| `minted_id`      | causation?                                                     | id (UUIDv5 of the causation in the URL namespace, else UUIDv7) | none                                                   | 9 (replay)  |
| `replayed`       | `Loaded`, causation                                            | bool                                                           | none                                                   | 9 (replay)  |

`mutate` on a subject whose `version` is empty raises `IllegalTransition(command, "undefined")`
before deciding (1002 §8). A replayed create (same causation already on the subject) returns the
first result instead of `SubjectNotPristine`.

#### M3 `aggregate.<name>` (per aggregate; shared)

Pure functions, no store. Taken from **rust** and **nimbus** (`core/commands`, `core/domain`).

| Function           | Input                                 | Output                                | Errors                                                      | 1002    |
|--------------------|---------------------------------------|---------------------------------------|-------------------------------------------------------------|---------|
| `evolve`           | state, event                          | state                                 | none                                                        |         |
| `fold`             | id, events                            | state (status `undefined` when empty) | none                                                        | 8       |
| `admit`            | command, state, allowed `from` states | nothing                               | `IllegalTransition`                                         | 8       |
| `decide_<command>` | state, command                        | events                                | `IllegalTransition`, `GuardViolation`, `InvariantViolation` |         |
| `subject`          | id                                    | `/<aggregate>/<id>`                   | none                                                        |         |
| `run_<command>`    | command, correlation, causation?      | result                                | everything from M2                                          | 4, 5, 8 |

`run_<command>` is the only caller of M2; HTTP handlers and reactions both call it.

The invariants of an aggregate (0002) are part of `decide_<command>`: the new events are applied to the state, and the
state after them is judged. So they run inside M2's guarded write and again on every retry, and never when a stream is
only read.

The free-standing events of a context and the commands bound to its boundaries (0007 section 8) form one more unit of
this kind, named like the context: `aggregate.<context>`. Its commands all create.

#### M4 `errors` (shared)

The 1003 envelope `{ error, message, details: { errorCode, ... } }`. Taken from **rust**
`error.rs`, which already carries the two predicates every other module needs.

| Function                                                                                                                                                                                    | Input             | Output                                                                  | 1002    |
|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------|-------------------------------------------------------------------------|---------|
| one constructor per code: `subject_not_pristine`, `concurrency_conflict`, `concurrent_write`, `illegal_transition`, `guard_violation`, `invariant_violation`, `invalid_id`, `invalid_input` | the code's fields | error                                                                   | 4, 5, 8 |
| `is_transient`                                                                                                                                                                              | error             | bool (`CONCURRENCY_CONFLICT`, `CONCURRENT_WRITE`, unreachable)          | 1, 6    |
| `is_refusal`                                                                                                                                                                                | error             | bool (`ILLEGAL_TRANSITION`, `GUARD_VIOLATION` or `INVARIANT_VIOLATION`) | 6       |
| `is_misconfigured`                                                                                                                                                                          | error             | bool (the configuration errors of 1002 §11)                             | 11      |
| `to_http`                                                                                                                                                                                   | error             | status, body                                                            | 4, 5, 8 |

#### M5 `failure` (failure rule; shared)

Taken from **python** `subscriptions.py` (`handle_or_halt`, `value_or_halt`) with **rust**'s
`Pace`. `handle_or_halt` is already the name in nimbus, python and opencqrs.

| Function         | Input                                              | Output                                                                                                  | 1002            |
|------------------|----------------------------------------------------|---------------------------------------------------------------------------------------------------------|-----------------|
| `classify`       | any error                                          | `Transient`, `Refusal`, `Misconfigured` or `Fatal` (walks the cause chain, then M1 `classify`, then M4) | 1, 2, 6, 11, 14 |
| `delay`          | attempt                                            | `min(30 s, 500 ms * 2^(attempt-1))`                                                                     | 1               |
| `handle_or_halt` | subscription id, event ref, step                   | `Done` or `Halted`                                                                                      | 1, 2, 12        |
| `value_or_halt`  | subscription id, event ref, step returning a value | `(Done, value)` or `Halted`                                                                             | 1, 2, 15        |
| `read_or_halt`   | subscription id, cursor, read step                 | `(Done, events)` or `Halted`                                                                            | 10              |

Constants: `DETERMINISTIC_ATTEMPTS = 3`, `INITIAL_DELAY = 500 ms`, `MAX_DELAY = 30 s`,
`DEGRADED_AFTER = 5 min`. A transient failure neither counts nor resets the count, and writes no
count (1002 §12). Every counted failure goes through M6 `failed`, which stores the count before
the next attempt; the count is read back from there, never kept only in memory. Decoding an event
and computing its lane key run through `value_or_halt` (python, rust and opencqrs already do this;
nimbus and symfony do not): an event of a type none of the subscription's handlers takes is
passed over before decoding, a handled type that does not decode is a counted failure (1002 §15).
`read_or_halt` wraps every read of the feed (1002 §10): a transient read error is `retrying` with
`event { id: <cursor>, type: "read-after" }` and never ends the feed task; any other read error is
a counted failure at the cursor.

#### M6 `registry` (subscription states; shared, with a status store port)

Taken from **rust** `Registry` for the API and **python** for the pluggable store.

| Function           | Input                                                                         | Output                                                                        | 1002        |
|--------------------|-------------------------------------------------------------------------------|-------------------------------------------------------------------------------|-------------|
| `register`         | subscription id                                                               | nothing                                                                       | 3           |
| `retrying`         | id, event ref, error, attempts                                                | nothing                                                                       | 3           |
| `passed`           | id                                                                            | nothing                                                                       | 3           |
| `halt`             | id, event ref, error, attempts (the first halt stays; logs at critical level) | nothing                                                                       | 2, 3        |
| `failed`           | id, event ref, error                                                          | the stored attempt count after this failure                                   | 12          |
| `halt_process`     | process, instance, command or event ref, error, attempts                      | nothing                                                                       | 0006 §8, 12 |
| `retry`            | id                                                                            | the event ref it was halted on                                                | 13          |
| `skip`             | id, event id (must be the halted event)                                       | nothing; adds the id to `skipped`, the worker passes over that event only     | 13          |
| `statuses`         | none                                                                          | list of the 1002 §3 entry                                                     | 3           |
| `halted`           | none                                                                          | the halted entries                                                            | 3           |
| `halted_processes` | none                                                                          | the `haltedProcesses` entries of 1002 §3                                      | 3           |
| `degraded`         | now                                                                           | `[{ id, since, error }]`: entries `retrying` for longer than `DEGRADED_AFTER` | 3, 10       |

The **status store** is the `subscriptions` collection of section 4 in MongoDB on every target
(see *Decided*): one document per subscription, `{ _id: <id>, position, state, event_id,
event_type, error, attempts, since, failures, last, skipped }`, the cursor (M7) and the status in one document. It is
durable in every role, also in `all`: the api role reads it for `/health`, the worker writes it,
and `ops` reads and writes it (section 2, M16). Nothing about a subscription's state is kept only
in memory. `failed` increments `attempts` with one atomic update outside any transaction the
failed attempt rolls back, and keeps the count of each failing event in the map `failures`; `retrying` writes the state once when the subscription enters it, and
a transient failure writes nothing more. A restart reads `state` and `attempts` back: a halt
survives it (1002 §12). `halt_process` writes the `halted` field of the instance document (M11).

#### M7 `cursor` (durable cursor port; MongoDB on every target)

Taken from **python** (cursor and status in one `subscriptions` row) and **rust**. The cursor is
the `position` field of the subscription's document in the `subscriptions` collection (M6), in
MongoDB on every target (see *Decided*). PostgreSQL targets keep no cursor in PostgreSQL.

| Function     | Input                                                                             | Output                                                                  | 1002                   |
|--------------|-----------------------------------------------------------------------------------|-------------------------------------------------------------------------|------------------------|
| `load`       | subscription id                                                                   | Position?                                                               | 7                      |
| `resume`     | subscription id                                                                   | Position?, the id and hash of its event (`last`), the skipped event ids | 7, 11                  |
| `save`       | id, Position (monotonic: never moves back), `last`, the skipped ids it has passed | nothing                                                                 | 7                      |
| `ensure`     | all ids, with their start (`beginning` or `end`)                                  | nothing                                                                 | 7                      |
| `carry_over` | old id, new id                                                                    | nothing                                                                 | 7 (renames, section 7) |

A subscription that starts at the end stores `store.head()` before the app serves its first
request (**rust** `process::prepare`, **nimbus** `getReactionLowerBound`). With roles split, the
worker runs `ensure` at boot before it starts any feed; the api role never writes a cursor.

#### M8 `subscription` (runner and keyed lanes; shared)

Taken from **rust** `subscription.rs` (`Subscription`, `Keyed`, `Lanes`, `Window`) with
**python** `keyed.py` as the second witness.

A subscription is a value with: `id`, `types` (event types it reads), `start` (`beginning` or
`end`), `key(event) -> LaneKey?` and `handle(event) -> nothing`. One runner:

| Function       | Input                                            | Output                                                            | 1002    |
|----------------|--------------------------------------------------|-------------------------------------------------------------------|---------|
| `run`          | subscription, store, cursor, registry, pace      | runs until stopped                                                | 2, 7, 9 |
| `window.admit` | position, hash of the event, size of its payload | ticket                                                            | 9       |
| `window.done`  | ticket                                           | the new savable Position, if the gap-free prefix grew             | 9       |
| `lanes.queue`  | key, task                                        | nothing (same key: FIFO; up to `IN_FLIGHT = 16` keys in parallel) | 9       |

- A `null` key means "no lane": the event is done at once (it touches nothing).
- The cursor is saved over the gap-free prefix only, at most every 100 ms and once on stop.
- A runner **may** batch reads (PostgreSQL: pages of 100) and **may** share one physical
  feed between subscriptions (symfony's `Fanout`), as long as each subscription keeps its own
  cursor and halt state. These are inside `run`, not new modules.
- `IN_FLIGHT` is 16 in every generator.
- `run` never returns on its own (1002 §10): every read goes through M5 `read_or_halt`, a stream
  the store closes is transient and `run` reconnects from the saved cursor. Only a stop of the
  worker ends it.
- Before decoding, `run` passes over an event whose type none of the subscription's handlers takes
  (logged at debug, the cursor may move past it). Decoding a handled type and computing its key go
  through M5 `value_or_halt` (1002 §15).
- While halted, `run` waits on the status store and resumes within 10 s after `ops retry` or
  `ops skip` (M6 `retry`, `skip`) without a restart.

#### M9 `reaction` (causation; shared)

Taken from **nimbus** `runtime/reaction.ts`.

| Function       | Input                                                                          | Output                                  | 1002       |
|----------------|--------------------------------------------------------------------------------|-----------------------------------------|------------|
| `causation_id` | reactor (the subscription id), trigger id (event id or timer arming id), index | `<reactor>:<trigger>:<index>`           | 9 (replay) |
| `minted_id`    | causation                                                                      | UUIDv5 (URL namespace) of the causation | 9 (replay) |

Idempotency of a reaction comes from the causation stored on the event (M1) and checked by M2
`replayed`. That works on both stores, so marker tables (`policy_mark`, `subscription_handled`,
`handled_events`) are not part of the map. A generator **may** keep a marker as a cache, but not
as the only guard.

#### M10 `policy.<name>` (per policy; shared)

Taken from **rust** / **nimbus** / **opencqrs**, which agree.

| Function       | Input | Output                                                                                                            | Errors                                     | 1002 |
|----------------|-------|-------------------------------------------------------------------------------------------------------------------|--------------------------------------------|------|
| `key_<policy>` | event | the target subject; the source subject when the command mints its target; one constant when the command has no id | none                                       | 9    |
| `on_<policy>`  | event | nothing; calls M3 `run_<command>` with `causation_id(<policy id>, event.id, 0)`                                   | transient: rethrown; refusal: logged, done | 6    |

A policy is an M8 subscription with `start: end`.

#### M11 `process` (process managers and outbox; shared core and engine, instance store port)

Pure core taken from **nimbus** `runtime/processManager.ts`; engine and `Dispatch` result taken from
**rust** `process.rs`.

Core (pure, no I/O):

| Function    | Input                                      | Output                                                                 |
|-------------|--------------------------------------------|------------------------------------------------------------------------|
| `key`       | definition, event                          | instance key?                                                          |
| `on_event`  | definition, instance, event, new arming id | `Step?` (new state, timers to arm and cancel, outbox entries, retired) |
| `on_timer`  | definition, instance, timer, now           | `Step?`                                                                |
| `outbox_id` | process, key, trigger, index               | `<process>:<key>:<trigger>:<index>`                                    |

Engine:

| Function           | Input                                                                       | Output                                                                                 | 1002 / 0006 |
|--------------------|-----------------------------------------------------------------------------|----------------------------------------------------------------------------------------|-------------|
| `handle`           | event (the M8 `handle` of subscription `pm_<name>_1`, key `instance:<key>`) | nothing                                                                                | 9, 0006 §4  |
| `commit`           | instance, step (state, timers, position, outbox in one write)               | nothing                                                                                | 0006 §5     |
| `dispatch`         | instance                                                                    | sends the outbox in order through the command bus                                      | 6           |
| `tick`             | now, how far the feed is                                                    | fires due timers once every event stored by then is applied                            | 0006 §7     |
| `park`             | instance, event                                                             | stores the event in the instance's inbox                                               | 12          |
| `retry_instance`   | process, instance                                                           | clears the halt; the next `dispatch` sends the head entry again, then the inbox drains | 13          |
| `skip_instance`    | process, instance, command id or event id                                   | drops that outbox entry (or passes over that event), clears the halt, drains the inbox | 13          |
| `halted_instances` | none                                                                        | list                                                                                   | 3           |

Command bus: `send(command, payload, causation) -> Done | Rejected(reason) | Failed { transient }`
(rust `Dispatch`). It calls M3 `run_<command>` in process. A transient failure keeps the entry in
the outbox and does not count; 3 other failures halt the instance (0006 §8).

Instance store port (MongoDB on every target): `load(key)`, `commit(instance, step)` (one
guarded update of the fields the step owns; no call writes the whole document), `due(now, limit)`, `pending(limit)`, `lock(key)`, `inbox_add(key, event)`, `inbox_take(key)`. The
document shape is the same in all five:
`{ _id: key, state, position, retired, retiredAt, timers { name: { armingId, due } }, nextDue,
outbox [{ id, command, type, data }], halted, failures, stepFailures, failingStep, parked }`.

- `halted` is `null`, or `{ command: { id, type } | null, event: { id, type } | null, error,
  attempts, since }`: `command` names the outbox entry that failed 3 times, `event` the incoming
  event whose handling (decode, `on_event`) failed 3 times. Exactly one of the two is set.
  `failures` is the stored attempt count of the head outbox entry, `stepFailures` that of the event
  or timer step named in `failingStep` (1002 §12), each written by its own update outside the
  transaction of the failed attempt.
- A failure on an instance's first event creates the instance document with `halted` set (1002
  §12): a halt never depends on an instance that already exists.
- **Inbox.** While an instance is halted, `handle` calls `park`: the event goes to the collection
  `pm_<manager_snake>_inbox` (section 4) as `{ _id: "<key>:<event id>", instance: key, position,
  event: { id, type, subject, data, causation, correlation, time } }`, and the feed's cursor moves
  on, because the event is stored, not passed over. An instance whose inbox is not empty also
  parks every new event, so the order holds. After `retry_instance` or `skip_instance`, the engine
  sends the outbox, then takes the inbox in `position` order through `on_event`, then handles new
  events directly again. A process manager in a one-process app keeps the same inbox.
- Old instance documents without `halted` read as `halted: null`; a document whose `halted` is
  `true` (an older shape) reads as `{ command: <head entry>, event: null, error: "unknown",
  attempts: 3, since: <document time or now> }` until it is written again.

#### M12 `projection.<read_model>` (per read model; shared)

| Function               | Input | Output                                            | 1002 |
|------------------------|-------|---------------------------------------------------|------|
| `key_<read_model>`     | event | row key                                           | 9    |
| `project_<read_model>` | event | nothing (idempotent upsert or delete through M13) | 7, 9 |

Every read model is an M8 subscription with `start: beginning`. Taken from all five (they agree).
Exactly-once of a projection comes from the row write, not from a shared transaction with the
cursor (see *Decided*): every write passes the event's `Position`, and M13 applies it only when the
row's stored `_position` is older. An event handled again after a restart (1002 §9) changes
nothing. A projection that reads a row to compute the next one (a counter, a list) skips the event
when the row's `_position` is not older than the event.

#### M13 `rows` (read store port; MongoDB on every target)

Taken from **opencqrs** `QueryEngine.Store` and **symfony** `RowSource` / `PageSource`. One
implementation, over MongoDB, serves every target (see *Decided*).

| Function         | Input                                                                                  | Output                                                               |
|------------------|----------------------------------------------------------------------------------------|----------------------------------------------------------------------|
| `upsert`         | collection, key, row (sort copies and search words written by M14 `reindex`), position | nothing; applied only when the stored `_position` is absent or older |
| `delete`         | collection, key, position                                                              | nothing; applied only when the stored `_position` is absent or older |
| `find`           | collection, key                                                                        | row?                                                                 |
| `page`           | collection, filters, sort, limit, offset                                               | `{ items, total }`                                                   |
| `distinct`       | collection, field, filters                                                             | values (facets)                                                      |
| `candidates`     | collection, words, filters                                                             | rows (search pre-filter)                                             |
| `ensure_indexes` | collection, fields                                                                     | nothing                                                              |

Rows carry `_position` (a 64-bit integer: the event id on EventSourcingDB, the global sequence on
PostgreSQL) beside `_sort`, `_words` and `_second`. M14 strips every field that starts with `_`
from its answers, so the HTTP answers do not change.

#### M14 `query` (query and search engine; shared)

Taken from **rust** `listing.rs` + `search.rs` + `text.rs` (the split by concern) with the
function set every generator already has.

| Function                                                         | Input                            | Output                                | Errors                                                    |
|------------------------------------------------------------------|----------------------------------|---------------------------------------|-----------------------------------------------------------|
| `parse_params`                                                   | raw query string, parameter spec | params                                | `InvalidInput` (`INVALID_PARAMETER`, `UNKNOWN_PARAMETER`) |
| `run`                                                            | query spec, params, rows (M13)   | `{ items, total, facets?, hits? }`    | `InvalidInput`                                            |
| `reindex`                                                        | row, spec                        | row with `_sort`, `_words`, `_second` | none                                                      |
| text: `words`, `sort_copy`, `stem`, `osa_distance`, `distance_m` |                                  |                                       |                                                           |

Scoring runs in the app on both stores, so both targets answer the same page (rust, opencqrs,
nimbus).

#### M15 `boundary` (0007; shared planner, per-store guard)

Planner taken from **python** `boundaries.py` / **nimbus** `boundaries.ts`; guard split taken
from **rust** (`dcb.rs` per store).

| Function            | Input                                                                                    | Output                                                             | Errors        | 1002 |
|---------------------|------------------------------------------------------------------------------------------|--------------------------------------------------------------------|---------------|------|
| `plan`              | new events                                                                               | touched instances                                                  | none          |      |
| `check`             | instance, history, new events, the invariants the command may pass while they are broken | invariant?                                                         | none          |      |
| `guard` (per store) | all touched instances, judge                                                             | one `boundary` precondition over all of them for M1 `append`       | `Unreachable` | 5    |
| `refuse`            | command, boundary, invariant?, attempts                                                  | `InvariantViolation`, or `ConcurrentWrite` when invariant is empty |               | 5    |

On EventSourcingDB `guard` reads all instances with one EventQL query at one read position and returns an
EventQL precondition (`e.id AS INT > position`, 0007 §5). On PostgreSQL it returns a guard the
store judges inside the append transaction under the append lock. A process-local lock alone is
not a boundary: it does not hold across two app instances.

#### M16 `app` (bootstrap, roles, health, repair CLI, dev, external; shared, compose per store)

| Function / route                                                                               | Input                                         | Output                                               | 1002         |
|------------------------------------------------------------------------------------------------|-----------------------------------------------|------------------------------------------------------|--------------|
| `main`                                                                                         | role from `APP_ROLE` (`api`, `worker`, `all`) | runs                                                 | 7            |
| `probe_stores`                                                                                 | the role's stores                             | nothing; exits 78 on a configuration error           | 11           |
| `health` (`GET /health`)                                                                       | status store, M1 `probe`, read store probe    | the 1002 §3 body                                     | 3            |
| `health_subscriptions` (`GET /health/subscriptions`)                                           | status store                                  | `{ subscriptions }`                                  | 3            |
| `health_ready` (`GET /health/ready`)                                                           | the marks of the worker's boot                | `{ ready: true }` or `503 STARTING`                  | 3            |
| `dev_catalog`, `dev_bpmn`, `dev_events` (`/_dev/catalog`, `/_dev/bpmn`, `/_dev/events`)        |                                               | 1003                                                 |              |
| `ops_status`, `ops_retry`, `ops_skip`, `ops_retry_instance`, `ops_skip_instance`               | CLI arguments                                 | JSON on stdout, exit code                            | 12, 13       |
| external: `send`, `run_effects` (2 rounds), `signature_ok`, `fingerprint`, `seen` / `remember` |                                               | 0010                                                 | 16           |
| flags (from 0.4): `start_flags`, `is_on`, `flags_ready`, `flag_gate`                           | the flag source                               | whether a flag is on; 501 `FLAG_OFF` at a gated door | 0002, R15-51 |
| compose                                                                                        | target                                        | services                                             |              |

**Roles (see *Decided*).** One image, one entry point; `APP_ROLE` picks what the process runs:

| Role     | Runs                                                                                                                   | Serves HTTP |
|----------|------------------------------------------------------------------------------------------------------------------------|-------------|
| `api`    | commands, queries, `/health`, `/health/subscriptions`, `/health/ready`, `/_dev/*` when `DEV_CONSOLE` is `true`         | yes         |
| `worker` | every M8 subscription (projections, policies, process manager feeds, outbound handlers), the M11 engine and its timers | no          |
| `all`    | both, in one process                                                                                                   | yes         |

- Every generated compose runs one `api` service and one `worker` service from the same image,
  plus the stores; both `restart: unless-stopped`. `all` is for local debugging only; tests,
  C4 and esdm-bench use the split. An unset `APP_ROLE` **must** fail at boot (exit 64), so a
  missing variable is never a silent `all`.
- The roles share nothing in memory. The api answers `/health` from the status store (M6), the
  process instance store (M11) and its own store probes; it never asks the worker.
- `main` runs, in order: `probe_stores` (both roles probe every store they use, and the PostgreSQL
  schema is made before the probe), `ensure_indexes`, and then for `worker`: the upgrade of rows of
  an older release, `cursor.ensure`, the subscriptions, the process engine; for `api`: HTTP, which
  answers `503` with the code `STARTING` until the worker has done the first two. `all` does both.
- `probe_stores` calls M1 `probe` and an authenticated read-store call (MongoDB `listCollections`
  on the app's database, not `ping`, which MongoDB answers without credentials). A configuration
  error (1002 §11) logs one line `configuration error: <store>: <error>` and exits **78**. A
  transient error waits with the M5 pace and probes again; boot never ends on one.
- `/health` `status` keys: `httpApi`, `eventStore`, `readStore`, `subscriptions`, `processes`, `worker`. A
  target **may** keep its old keys (`eventSourcingDB`, `postgres`, `mongoDb`) beside them for one
  release; consumers ignore unknown keys (1003). The body is the one of 1002 §3.
- Compose services: `eventstore` (EventSourcingDB 1.3.0 or PostgreSQL), `readstore` (MongoDB 7),
  `api`, `worker`. The names `api` and `worker` are fixed; the store service names **should**
  follow and are listed in `modules.json` either way.
- The worker's compose healthcheck is `ops status --alive`. The api's healthcheck reads
  `GET /health` and needs only the answer `200`.
- External handlers (0010 outbound) are M8 subscriptions `handler_<name>_1`, keyed by source
  subject. They follow the failure rule like every subscription (1002 §16): a transient failure
  retries, any other failure counts, 3 halt, the halt shows in `/health` and `ops retry` /
  `ops skip` resume it. Each call sends the M9 `causation_id(handler_<name>_1, event id, index)`
  as its `Idempotency-Key` header.

**The repair CLI `ops`.** One command with the same subcommands, arguments, output and exit codes
in every generator. It runs in the worker image (`docker compose exec worker ops <subcommand>`),
reads its configuration from the same environment as the worker, and talks to the stores only:
never to a running process.

| Command                                         | Does                                                                                                                                                                 | Exit codes                                                                                                |
|-------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|
| `ops status`                                    | prints the status of every subscription and process manager                                                                                                          | 0 nothing halted or degraded; 1 something halted or degraded; 3 store error                               |
| `ops status --alive`                            | prints the worker heartbeat; touches no store                                                                                                                        | 0 the heartbeat is younger than 30 s; 1 otherwise                                                         |
| `ops retry <subscription>`                      | clears the halt: `state` back to `running`, `attempts` 0; the worker tries the halted event again                                                                    | 0 done; 1 not halted; 2 unknown id; 3 store error                                                         |
| `ops skip <subscription> <eventId>`             | clears the halt and names `<eventId>` (it must be the halted event) as the one event the worker passes over, logs at critical level                                  | 0 done; 1 not halted, or halted on another event; 2 unknown id; 3 store error                             |
| `ops retry-instance <pm> <instance>`            | clears the instance's halt; the head outbox entry (or the event) is tried again, then the inbox drains                                                               | 0 done; 1 not halted; 2 unknown process or instance; 3 store error                                        |
| `ops skip-instance <pm> <instance> <commandId>` | drops the outbox entry `<commandId>` (or passes over the halted event when `<commandId>` is its event id), clears the halt, the inbox drains; logs at critical level | 0 done; 1 not halted, or halted on another command or event; 2 unknown process or instance; 3 store error |
| `ops verify` (PostgreSQL only)                  | checks the hash chain of the event table                                                                                                                             | 0 intact; 1 broken; 3 store error; 64 on EventSourcingDB, which keeps its own chain                       |

- `<subscription>` and `<pm>` are the ids of section 4 (`policy_block_on_fee_1`,
  `pm_loan_watch_1`), exactly as `ops status` and `/health` show them. `<instance>` is the
  instance key, `<eventId>` and `<commandId>` the `event.id` and `command.id` of the halted entry.
- Wrong arguments or an unknown subcommand exit **64** with the usage on stderr.
- Every command prints exactly one JSON document on stdout:
  - `ops status`: `{ "status": { "subscriptions": "OK|DEGRADED|HALTED", "processes": "OK|HALTED" },
    "subscriptions": [...], "haltedSubscriptions": [...], "haltedProcesses": [...], "degraded": [...] }`,
    every entry in the 1002 §3 shape;
  - `ops status --alive`: `{ "alive": true|false, "beat": "<ISO 8601>"|null }`;
  - `ops retry`: `{ "retried": "<subscription>", "event": { "id", "type" } }`;
  - `ops skip`: `{ "skipped": "<subscription>", "event": { "id", "type" } }`;
  - `ops retry-instance`: `{ "retried": "<pm>", "instance": "<instance>", "inbox": <events waiting> }`;
  - `ops skip-instance`: `{ "skipped": "<pm>", "instance": "<instance>", "command": { "id", "type" } | null,
    "event": { "id", "type" } | null, "inbox": <events waiting> }`;
  - `ops verify`, exit 0 and 1: `{ "intact", "brokenAt", "checked", "unchecked" }`;
  - any other exit 1, 2 or 3: `{ "error": "<CODE>", "message": "<text>" }` with `NOT_HALTED`,
    `WRONG_EVENT` (exit 1, also for another command), `UNKNOWN_SUBSCRIPTION`, `UNKNOWN_PROCESS`,
    `UNKNOWN_INSTANCE` (exit 2), `STORE_UNAVAILABLE`, `MISCONFIGURED` (exit 3).
- The worker resumes a cleared halt within 10 s without a restart (M8, M11).
- **Heartbeat.** The worker writes the current time to the file `$OPS_HEARTBEAT` (default
  `/tmp/esdm-worker.alive`) at least every 10 s while every feed task of M8 and the M11 engine
  run, including while they retry or are halted. A feed task that ended stops the beat, so the
  healthcheck fails, and the process exits with 1, which makes compose restart the worker. A halt never does: the halted task keeps
  running and waiting.
- **A worker that is gone or stands still.** The worker also writes the time into the read store every 10 s, and `/health` shows the
  worker as `DEGRADED` when the newest one is older than 60 s (1002 §3). A worker whose loop does nothing for 30 s ends itself:
  compose marks an unhealthy container and restarts only one that ended.

#### From blueprint 0.4: M17 to M23

Seven modules of the 0.4 proposals. Every app of a generator at blueprint 0.4 lists all seven, also
one whose model uses none of them (then with no functions); an app at 0.3 lists none. The column
**concern** says when a function is in use (section 5.2).

#### M17 `auth` (0004, 0011; shared)

| Function                                      | Does                                                                     | Concern   | Rule             |
|-----------------------------------------------|--------------------------------------------------------------------------|-----------|------------------|
| `bearer`                                      | the token of a request, from `Authorization: Bearer` only                | `auth`    | R15-2            |
| `verify_jwt`, `map_claims`                    | the checked claims of a token; the subject, tenant and actors they name  | `auth`    | R15-5 to R15-8   |
| `gate`                                        | the order of refusals from the token up to the field checks              | `auth`    | R15-1            |
| `caller_of_token`, `caller_of`, `caller_meta` | the caller of a request, of a command, and the metadata its events carry | `auth`    | R15-9, R15-12    |
| `prepare_auth`, `auth_ready`                  | the keys at boot, and whether the first key set is loaded                | `auth`    | R15-10, R15-11   |
| `private_answer`                              | marks an answer for this caller only                                     | `auth`    | R15-4            |
| `sign_in_router`, `prepare_sign_in`           | the doors of 0004 section 10 and their store                             | `sign-in` | R15-21 to R15-28 |
| `argon_hash`, `argon_verify`                  | the password hash                                                        | `sign-in` | R15-21, R15-73   |

#### M18 `access` (0004; shared)

| Function                      | Does                                                              | Concern | Rule   |
|-------------------------------|-------------------------------------------------------------------|---------|--------|
| `permit`                      | whether a caller may run a command or a query                     | `auth`  | R15-14 |
| `stamped`                     | every event of a command carries its caller                       | `auth`  | R15-12 |
| `row_constraint`, `rows_when` | the row rule of a query as a constraint no parameter switches off | `auth`  | R15-15 |

#### M19 `personal` (0003; per store)

| Function                                   | Does                                                                          | Concern    | Rule           |
|--------------------------------------------|-------------------------------------------------------------------------------|------------|----------------|
| `split`                                    | takes the personal, secret and custom values out of an event                  | `personal` | R15-29         |
| `join_personal`, `read_chains`, `chain_of` | the newest personal values of the rows, the chains of the subjects, one chain | `personal` | R15-32, R15-84 |
| `prepare_personal`, `erase_forgotten`      | the tables at boot; forget again after a restore                              | `personal` | R15-33         |

#### M20 `secrets` (0003; per store)

| Function                  | Does                                                             | Concern   | Rule   |
|---------------------------|------------------------------------------------------------------|-----------|--------|
| `seal`, `open`, `matches` | stores a secret, reads an `encrypt` one back, checks a candidate | `secrets` | R15-34 |
| `check_secrets_key`       | an app with an `encrypt` secret does not start without its key   | `secrets` | R15-34 |

#### M21 `files` (0012; shared, store per target)

| Function                                                                             | Does                                                       | Concern   | Rule           |
|--------------------------------------------------------------------------------------|------------------------------------------------------------|-----------|----------------|
| `multipart_body`, `with_files`                                                       | the multipart body of a command with upload fields         | `uploads` | R15-47         |
| `sniff`, `sniffed`                                                                   | the type of a file from its first bytes                    | `uploads` | R15-48         |
| `store_pending`, `keep_pending`, `drop_pending`, `sweep_pending`, `start_file_sweep` | pending files, kept with their event, swept when left over | `uploads` | R15-49         |
| `file_answer`                                                                        | `GET /files/<id>` for a caller a query shows the file to   | `uploads` | R15-50         |
| `forget_files`                                                                       | the files of a forgotten data subject                      | `uploads` | 0012 section 6 |

#### M22 `customFields` (0003 section 8, 0017; shared)

| Function                                         | Does                                                          | Concern  | Rule                   |
|--------------------------------------------------|---------------------------------------------------------------|----------|------------------------|
| `use_custom_field_definitions`, `custom_request` | the definitions of a tenant, and the custom part of a request | `custom` | 0003 section 8, R15-39 |
| `feed_index`, `rebuild_index`                    | the erasable index of the custom values                       | `custom` | R15-42                 |

#### M23 `openapi` (1004; shared)

No function: the module is the file `openapi.json` the generator writes and the route that serves it
(R15-52).

#### From blueprint 0.5: M24 to M34

Eleven modules of the 0.5 parts (blueprint R16-63). Every app of a generator at blueprint 0.5 lists all
eleven; a module the app does not use is listed with no files and no functions, the shape of every other
module. A module lists only the functions one of its files holds. The production setup and the SBOM are
in every app, as files only.

#### M24 `rateLimit` (1002; shared)

| Function                                            | Does                                                                   | Concern  | Rule            |
|-----------------------------------------------------|------------------------------------------------------------------------|----------|-----------------|
| `install_limits`, `parse_rate_settings`, `limit_of` | the limits of the model and the settings file, and the limit of a door | `limits` | R16-5, R16-9    |
| `check_limits`, `rate_check`, `take_tokens`         | the rate check of a request, one token from every bucket of its key    | `limits` | R16-6 to R16-11 |

#### M25 `framing` (1002; shared)

| Function                           | Does                                                      | Concern   | Rule           |
|------------------------------------|-----------------------------------------------------------|-----------|----------------|
| `apply_framing`, `frame_ancestors` | the framing headers of every answer, from FRAME_ANCESTORS | `framing` | R16-13, R16-14 |
| `api_csp`, `file_csp`              | the content security policy of an answer and of a file    | `framing` | R16-13, R16-50 |

#### M26 `challenge` (1002; shared)

| Function                            | Does                                                         | Concern     | Rule           |
|-------------------------------------|--------------------------------------------------------------|-------------|----------------|
| `make_challenge`, `challenge_route` | `GET /challenge` and the challenge it answers                | `challenge` | R16-16         |
| `check_solution`, `challenge_check` | the `X-Challenge` header of a challenge door, used only once | `challenge` | R16-17, R16-18 |
| `check_challenge_settings`          | the secret and the cost at boot                              | `challenge` | R16-19         |

#### M27 `keyRing` (0003; per store)

| Function                               | Does                                                           | Concern    | Rule           |
|----------------------------------------|----------------------------------------------------------------|------------|----------------|
| `ring`, `key_id_of`, `current_key_id`  | the keys of SECRETS_KEY and SECRETS_KEYS_OLD and their key ids | `key-ring` | R16-20, R16-21 |
| `check_secrets_key`                    | the boot check of the stored key ids                           | `key-ring` | R16-24         |
| `rekey`                                | `ops rekey`                                                    | `key-ring` | R16-25         |
| `export_forgotten`, `import_forgotten` | `ops forgotten-export` and `ops forgotten-import`              | `key-ring` | R16-27         |

#### M28 `audit` (0003; shared)

| Function                                     | Does                                                   | Concern | Rule             |
|----------------------------------------------|--------------------------------------------------------|---------|------------------|
| `audit_routes`, `record_door`, `caller_door` | the record audit door and the caller audit door        | `audit` | R16-28 to R16-31 |
| `prepare_audit_index`, `rebuild_audit_index` | `audit_index` fed by its subscription, and its rebuild | `audit` | R16-32, R16-33   |

#### M29 `factor` (0004; shared)

| Function                                        | Does                                                       | Concern  | Rule           |
|-------------------------------------------------|------------------------------------------------------------|----------|----------------|
| `token_factor`, `factor_passes`, `factor_check` | whether a token shows a second factor; 401 FACTOR_REQUIRED | `factor` | R16-35, R16-36 |
| `totp_code`, `matching_steps`, `otpauth_uri`    | TOTP codes, the steps a code matches, the enrollment URI   | `factor` | R16-37, R16-38 |

#### M30 `passkeys` (0004; shared)

| Function                                  | Does                                         | Concern    | Rule   |
|-------------------------------------------|----------------------------------------------|------------|--------|
| `passkey_router`, `check_passkey_origins` | the passkey doors and the origins at boot    | `passkeys` | R16-43 |
| `verify_registration`, `verify_assertion` | the WebAuthn registration and sign-in checks | `passkeys` | R16-43 |

#### M31 `tokenEnd` (0011; per store)

| Function                                | Does                                                  | Concern     | Rule   |
|-----------------------------------------|-------------------------------------------------------|-------------|--------|
| `prepare_token_end`, `not_before_check` | `token_not_before` at boot, and its check in the gate | `token-end` | R16-47 |
| `end_tokens`, `ops_token_end`           | writes a not-before row; `ops token-end`              | `token-end` | R16-48 |
| `back_channel_logout`                   | `POST /auth/backchannel-logout`                       | `token-end` | R16-49 |

#### M32 `fileScan` (0012; shared)

| Function                          | Does                                                    | Concern | Rule           |
|-----------------------------------|---------------------------------------------------------|---------|----------------|
| `setup_uploads`, `uploads_health` | the scanner setting at boot, and `uploads` on `/health` | `scan`  | R16-51, R16-52 |
| `scan_parts`                      | scans each file part before its id is minted            | `scan`  | R16-51         |
| `file_headers`                    | the headers of `GET /files/<id>`                        | `scan`  | R16-50         |

#### M33 `sbom` (1008; shared)

No function: the SBOM `sbom.cdx.json` made in the image build, the audit task and
`security-waivers.yaml` (R16-53, R16-54).

#### M34 `prodSetup` (1009; shared)

No function: the production files `compose.prod.yaml`, `Caddyfile` and the `ops/` scripts and settings
(R16-56 to R16-62).

#### From blueprint 0.6: M35 to M51

Seventeen modules of the 0.6 parts (blueprint R17-2). Every app of a generator at blueprint 0.6 lists all
seventeen; a module the app does not use is listed with no files and no functions, as from 0.5. A module
lists only the functions one of its files holds. Two modules may share a file: M38 and M39 share the
delivery worker, M49 reads tokens through the files of M17.

#### M35 `schedule` (0013; shared)

| Function                               | Does                                                       | Concern    | Rule            |
|----------------------------------------|------------------------------------------------------------|------------|-----------------|
| `parse_schedule`, `next_due`, `is_due` | the cron and `every` forms, the next due time in a zone    | `schedule` | R17-5 to R17-7  |
| `start_scheduler`, `run_schedule`      | the scheduler of the worker role and one run of an actor   | `schedule` | R17-8 to R17-12 |
| `last_run`, `schedule_degraded`        | the newest run of an actor, and its entry under `degraded` | `schedule` | R17-12          |
| `dev_run_schedule`, `dev_schedules`    | the two dev doors of the scheduler                         | `schedule` | R17-13, R17-14  |

#### M36 `mailTemplate` (0014; shared)

| Function      | Does                                                                    | Concern         | Rule           |
|---------------|-------------------------------------------------------------------------|-----------------|----------------|
| `render_mail` | subject, text and HTML of a mail from its template, before each attempt | `mail-template` | R17-18, R17-20 |
| `pick_locale` | the locale of the mail                                                  | `mail-template` | R17-17         |
| `hole_text`   | the text of one hole                                                    | `mail-template` | R17-19         |

#### M37 `notifications` (0020; shared)

| Function                                  | Does                                                          | Concern         | Rule                   |
|-------------------------------------------|---------------------------------------------------------------|-----------------|------------------------|
| `prepare_notifications`                   | the tables and the directory at boot                          | `notifications` | R17-26, R17-46         |
| `resolve_recipients`, `notify`            | the recipients of an event, and their inbox and delivery rows | `notifications` | R17-25, R17-28, R17-29 |
| `render_notice`                           | title, text and link in the locale of the recipient           | `notifications` | R17-27, R17-32         |
| `inbox_routes`, `read_inbox`, `mark_read` | the inbox doors                                               | `notifications` | R17-34, R17-35, R17-37 |
| `read_preferences`, `write_preferences`   | the preferences of a recipient                                | `notifications` | R17-36                 |
| `forget_notifications`                    | what a forget deletes                                         | `notifications` | R17-45                 |

#### M38 `webPush` (0020; shared)

| Function                                                         | Does                                                          | Concern    | Rule   |
|------------------------------------------------------------------|---------------------------------------------------------------|------------|--------|
| `vapid_keys`, `check_vapid`                                      | the VAPID settings, checked at boot                           | `web-push` | R17-40 |
| `push_routes`, `add_push_subscription`                           | the push key and the subscription doors                       | `web-push` | R17-41 |
| `push_payload`, `encrypt_push`                                   | the payload of a push and its encryption                      | `web-push` | R17-40 |
| `start_notify_delivery`, `send_due_notifications`, `deliver_row` | the delivery worker of the outside channels (shared with M39) | `web-push` | R17-30 |

#### M39 `chatTargets` (0020; shared)

| Function                                                         | Does                                                          | Concern        | Rule   |
|------------------------------------------------------------------|---------------------------------------------------------------|----------------|--------|
| `chat_routes`, `check_chat_target`, `add_chat_target`            | the chat target doors                                         | `chat-targets` | R17-42 |
| `chat_targets_for`, `chat_body`                                  | the targets of a tenant and the body of a post                | `chat-targets` | R17-43 |
| `start_notify_delivery`, `send_due_notifications`, `deliver_row` | the delivery worker of the outside channels (shared with M38) | `chat-targets` | R17-30 |

#### M40 `webhooks` (0015; shared)

| Function                                                                 | Does                                              | Concern    | Rule             |
|--------------------------------------------------------------------------|---------------------------------------------------|------------|------------------|
| `webhook_routes`, `check_registration`                                   | the webhook doors and the check of a registration | `webhooks` | R17-51, R17-52   |
| `url_problem`, `checked_address`                                         | the URL check at the door and before each attempt | `webhooks` | R17-53, R17-60   |
| `prepare_webhooks`, `create_webhook`, `delete_webhook`, `resume_webhook` | the subscriptions and their sealed secrets        | `webhooks` | R17-54, R17-56   |
| `enqueue`, `feed_webhook_event`                                          | the delivery rows of an event                     | `webhooks` | R17-57, R17-58   |
| `start_webhook_sender`, `send_due`, `signature`, `webhook_delay`         | the signed delivery, its order and its retries    | `webhooks` | R17-60 to R17-62 |
| `webhook_ops`                                                            | the `webhook:` target of `ops`                    | `webhooks` | R17-63           |

#### M41 `stream` (0016; shared)

| Function                                       | Does                                                   | Concern  | Rule             |
|------------------------------------------------|--------------------------------------------------------|----------|------------------|
| `stream_routes`, `stream_request`              | the stream door and its parameters                     | `stream` | R17-67 to R17-70 |
| `start_of`                                     | where a stream begins after `Last-Event-ID` or `after` | `stream` | R17-72           |
| `configure_stream`, `publish_stream`, `listen` | the live items, from the store and from any isolate    | `stream` | R17-71           |
| `open_stream`, `close_stream`                  | the streams a process and a caller may hold            | `stream` | R17-76           |
| `end_streams`                                  | the end of every stream at shutdown                    | `stream` | R17-75           |

#### M42 `telemetry` (1006; shared)

| Function                                 | Does                                      | Concern     | Rule             |
|------------------------------------------|-------------------------------------------|-------------|------------------|
| `span`                                   | the spans of reactions and outbound calls | `telemetry` | R17-79 to R17-81 |
| `count`, `count_refused`, `start_gauges` | the runtime and the security metrics      | `telemetry` | R17-83, R17-84   |
| `log_fields`, `log_formatter`            | the fields of a log line                  | `telemetry` | R17-86           |

#### M43 `versions` (0018; shared)

| Function                                                       | Does                                                               | Concern    | Rule               |
|----------------------------------------------------------------|--------------------------------------------------------------------|------------|--------------------|
| `apply_steps`, `undo_steps`                                    | the steps from one version to the next, and back                   | `versions` | R17-91, R17-102    |
| `upcast`, `stored_types`                                       | a stored event in its current shape, and the types a read asks for | `versions` | R17-93, R17-96     |
| `api_version_step`, `requested_version`, `api_version_headers` | the `Api-Version` of a request and the headers of its answer       | `versions` | R17-99, R17-100    |
| `map_request`, `map_answer`, `openapi_of`                      | a request, an answer and the contract in an older version          | `versions` | R17-101 to R17-103 |
| `ops_versions`                                                 | `ops versions`                                                     | `versions` | R17-98             |

#### M44 `jobs` (0008, 0019; shared)

| Function                                             | Does                                        | Concern | Rule               |
|------------------------------------------------------|---------------------------------------------|---------|--------------------|
| `prepare_jobs`, `create_job`, `job_routes`           | the table, a new job and the doors of a job | `jobs`  | R17-108 to R17-111 |
| `start_jobs`, `claim_job`, `run_job`, `reclaim_jobs` | the worker that runs the jobs under a lease | `jobs`  | R17-112            |
| `sweep_jobs`, `forget_jobs`                          | what expiry and a forget delete             | `jobs`  | R17-112, R17-113   |

#### M45 `cells` (0008, 1004; shared)

| Function                 | Does                                 | Concern | Rule             |
|--------------------------|--------------------------------------|---------|------------------|
| `cell_of`, `csv_line`    | a value as a cell, a row as a line   | `cells` | R17-116, R17-131 |
| `read_cell`, `parse_csv` | a cell as a value, a text as records | `cells` | R17-131          |

#### M46 `exports` (0008; shared)

| Function                                           | Does                                | Concern   | Rule                      |
|----------------------------------------------------|-------------------------------------|-----------|---------------------------|
| `export_routes`, `export_request`, `export_answer` | the export door of a query          | `exports` | R17-114, R17-115, R17-117 |
| `register_export_jobs`                             | the same export as a background job | `exports` | R17-108                   |
| `render_pdf`, `plan_pdf`                           | the PDF of an export                | `exports` | R17-118                   |

#### M47 `personalExport` (0019; shared)

| Function                                         | Does                                | Concern           | Rule               |
|--------------------------------------------------|-------------------------------------|-------------------|--------------------|
| `personal_export_routes`, `personal_data_answer` | the two doors                       | `personal-export` | R17-122, R17-129   |
| `build_document`                                 | the document of a subject           | `personal-export` | R17-123 to R17-128 |
| `record_export`                                  | the event of an export              | `personal-export` | R17-127            |
| `register_personal_export`                       | the same export as a background job | `personal-export` | R17-108            |

#### M48 `imports` (1004; shared)

| Function                                              | Does                                                   | Concern   | Rule                      |
|-------------------------------------------------------|--------------------------------------------------------|-----------|---------------------------|
| `import_door`, `csv_records`                          | the import door of a command and the records of a file | `imports` | R17-130, R17-132, R17-133 |
| `prepare_import_rows`, `stored_rows`, `remember_rows` | the rows an earlier request stored                     | `imports` | R17-135                   |
| `decided_items`                                       | the events the rows before decided, in mode `all`      | `imports` | R17-134, R17-136          |

#### M49 `hostAuth` (0011; shared)

| Function                                   | Does                                         | Concern     | Rule               |
|--------------------------------------------|----------------------------------------------|-------------|--------------------|
| `use_hosts`, `start_hosts`, `hosts_health` | the hosts, their key caches and their health | `host-auth` | R17-140, R17-142   |
| `source_of`, `issuer_pattern`              | the source a token belongs to                | `host-auth` | R17-141, R17-143   |
| `host_factor_rule`                         | the second factor of a host token            | `host-auth` | R17-145            |
| `prepare_host_links`, `mount_host_links`   | the link codes and the link doors            | `host-auth` | R17-147 to R17-150 |
| `forget_host_accounts`                     | what a forget deletes                        | `host-auth` | R17-153            |

#### M50 `customStubs` (1005; shared)

| Function                              | Does                                                 | Concern        | Rule             |
|---------------------------------------|------------------------------------------------------|----------------|------------------|
| `call_command_stub`, `custom_refusal` | the body of a command stub and its declared refusals | `custom-stubs` | R17-166, R17-169 |
| `stub_empty`                          | the answer of a fresh body                           | `custom-stubs` | R17-167          |
| `call_policy_stub`                    | the body of a policy stub                            | `custom-stubs` | R17-168          |

#### M51 `mcp` (1007; shared)

| Function                  | Does                                          | Concern | Rule               |
|---------------------------|-----------------------------------------------|---------|--------------------|
| `mcp_routes`              | `POST /mcp` and the two metadata paths        | `mcp`   | R17-173 to R17-178 |
| `tools_of`                | the tools of the contexts                     | `mcp`   | R17-179, R17-180   |
| `mcp_call`, `tool_result` | the door a tool call runs, and its result     | `mcp`   | R17-181, R17-182   |
| `once_by_key`             | a tool call with `_idempotencyKey`, only once | `mcp`   | R17-183            |

### 3. The store adapter boundary

Two seams, nothing else per target:

| Seam            | Per store                                                                                                                                                                                                                                                                  | Shared above it                                               |
|-----------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------|
| **Event store** | M1 `store` (connect, `load`, `append`, `observe`, `head`, `query`, `probe`, `recent`, `classify`), the M15 `guard`, the store's schema (PostgreSQL: `eventstore` table with its `causation_id` column, append function, append lock 4711, notify channel), compose service | M2, M3, M4, M5, M8, M9, M10, M11 core and engine, M15 planner |
| **Read store**  | M7 `cursor`, M13 `rows`, the M6 status store, the M11 instance store and inbox, the inbound call log, the read store probe of M16: one MongoDB implementation per generator, the same for both targets                                                                     | M12, M14, M16                                                 |

- The event store seam owns the version token (event id or playhead) and the precondition
  forms; nothing above it compares versions.
- The read store is MongoDB on every target (see *Decided*). A PostgreSQL target keeps only the
  events (with their `causation_id`) in PostgreSQL; read model rows, cursors, statuses, attempt
  counts, process manager instances and their inboxes and the inbound call log live in MongoDB.
  So the read store seam has one implementation per generator, and only the event store seam
  differs between a generator's two targets.
- Nothing crosses the two seams in one transaction. Exactly-once of a projection comes from M13's
  position-guarded writes, of a reaction from the causation on the event (M9), of a process
  manager step from the one atomic instance write (M11 `commit`).
- A framework (OpenCQRS, Patchlevel, the `eventsourcing` library) **may** sit behind a seam. It
  **must not** own a module above the seam. OpenCQRS keeps its command router and event handling
  processors, but they are reached through M2 and M8 functions with the names above.

### 4. Names that operators see

These strings appear in logs, health answers and the stores, so they are the same in every
generator, not just the same words:

| Item                                                             | Name                                                                                                                                                                                         |
|------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Projection subscription id                                       | `<read_model_snake>_1`                                                                                                                                                                       |
| Policy subscription id                                           | `policy_<policy_snake>_1`                                                                                                                                                                    |
| Process manager subscription id                                  | `pm_<manager_snake>_1`                                                                                                                                                                       |
| External handler subscription id                                 | `handler_<handler_snake>_1`                                                                                                                                                                  |
| Subscription start                                               | projections `beginning`; policies, process managers and handlers `end`                                                                                                                       |
| Cursor and status (one document per subscription, MongoDB)       | collection `subscriptions` `{ _id: <id>, position, state, event_id, event_type, error, attempts, since, failures, last, skipped }`                                                           |
| PM instances (MongoDB)                                           | `pm_<manager_snake>`                                                                                                                                                                         |
| PM inbox of halted instances (MongoDB)                           | `pm_<manager_snake>_inbox`                                                                                                                                                                   |
| Inbound call log (0010, MongoDB)                                 | `inbound_calls`                                                                                                                                                                              |
| Read model rows (MongoDB)                                        | `rm_<read_model_snake>`, each row with `_position`                                                                                                                                           |
| Definition of the derived fields of the rows (MongoDB)           | collection `derived_fields` `{ _id: <collection of the rows>, definition, upgrading: { definition, after } }`; `upgrading` only while an upgrade runs, `after` is the last row it has passed |
| PostgreSQL event table, append lock, schema lock, notify channel | `eventstore`, `4711`, `4712`, `eventstore`                                                                                                                                                   |
| PostgreSQL columns of the hash chain                             | `predecessor_hash`, `hash`, `hash_version`; the names of the other columns are a generator's own                                                                                             |
| Roles (`APP_ROLE`)                                               | `api`, `worker`, `all`                                                                                                                                                                       |
| Compose services                                                 | `api`, `worker` (fixed); `eventstore`, `readstore` (should)                                                                                                                                  |
| Repair CLI                                                       | `ops` with `status [--alive]`, `retry`, `skip`, `retry-instance`, `skip-instance` (M16); on PostgreSQL also `verify`, which `modules.json` does not list                                     |
| Worker heartbeat file                                            | `$OPS_HEARTBEAT`, default `/tmp/esdm-worker.alive`                                                                                                                                           |
| Worker heartbeat in the read store (MongoDB)                     | collection `heartbeats` `{ _id: "worker", at }`                                                                                                                                              |
| `/health` `status` keys                                          | `httpApi`, `eventStore`, `readStore`, `subscriptions`, `processes`, `worker`                                                                                                                 |
| Exit codes                                                       | 0 ok, 1 halted, degraded or refused, 2 unknown id, 3 store error, 64 usage, 78 configuration error at boot                                                                                   |

Projection, handler and PM ids follow nimbus, python and symfony, which already agree. The policy
id gains a `policy_` prefix: four generators name policies in four ways today, and a projection
and a policy may share a name in one model. `<x_snake>` is the model name with `-` replaced by
`_`. `module-map.json` (section 5) holds this table as data.

### 5. Conformance of the structure

Each generator **must** emit `modules.json` at the root of every generated app (beside the compose
file), for both targets. The check `conformance/modules.py` compares it against the map. C4 and
level 2 keep checking behaviour; this checks the cut.

Three files hold the structure check:

| File                              | What it is                                                                                                                                                                                                                       |
|-----------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `conformance/module-map.json`     | section 2 and section 4 as data: modules, their functions with the concern that requires each, the operator-visible names, the case rule per language. Normative together with this section; a test keeps it equal to section 2. |
| `conformance/modules.schema.json` | the JSON Schema (2020-12) of `modules.json`.                                                                                                                                                                                     |
| `conformance/modules.py`          | the check, modes `report` and `enforce`.                                                                                                                                                                                         |

#### 5.1 The `modules.json` document

```json
{
  "format": "esdm-extensions.io/modules/v1",
  "generator": "esdm-2-rust",
  "generatorVersion": "0.3.1",
  "blueprint": "0.3.1",
  "target": "rust-postgres",
  "language": "rust",
  "eventStore": "postgresql",
  "readStore": "mongodb",
  "app": "library",
  "model": {
    "aggregates": [{ "name": "fine", "commands": ["charge-fine", "pay-fine"] }],
    "readModels": [{ "name": "fines", "search": false }, { "name": "catalog", "search": true }],
    "policies": ["block-on-fee"],
    "processManagers": ["loan-watch"],
    "eventHandlers": ["send-reminder"],
    "boundaries": ["one-card-per-email"],
    "externalSystems": ["mailer", "payments"]
  },
  "modules": {
    "store": { "files": ["src/store.rs"], "functions": { "load": "load", "append": "append" } },
    "aggregate.fine": { "files": ["src/fine.rs"], "functions": { "decide_charge_fine": "decide_charge_fine" } },
    "subscription": { "files": ["src/subscription.rs"], "functions": { "window.admit": "Window.admit" } }
  },
  "names": {
    "subscriptions": [
      { "id": "fines_1", "kind": "projection", "item": "fines", "start": "beginning" },
      { "id": "policy_block_on_fee_1", "kind": "policy", "item": "block-on-fee", "start": "end" }
    ],
    "collections": {
      "subscriptions": "subscriptions",
      "inboundCalls": "inbound_calls",
      "rows": { "fines": "rm_fines" },
      "processInstances": { "loan-watch": "pm_loan_watch" },
      "processInbox": { "loan-watch": "pm_loan_watch_inbox" }
    },
    "eventStore": { "table": "eventstore", "appendLock": 4711, "notifyChannel": "eventstore" },
    "roles": ["api", "worker", "all"],
    "services": ["eventstore", "readstore", "api", "worker"],
    "ops": ["status", "retry", "skip", "retry-instance", "skip-instance"],
    "healthStatus": ["httpApi", "eventStore", "readStore", "subscriptions", "processes", "worker"]
  }
}
```

(The example is cut short; a real file lists every module and function.)

`generatorVersion` is the generator's own version and `blueprint` the version of the family
[blueprint](../blueprint/BLUEPRINT.md) it implements. Both are required, both are `X.Y.Z`, and they share major and
minor: a generator implementing blueprint 0.3 is version 0.3.z.

- `format` is the constant `esdm-extensions.io/modules/v1`. `language` is one of `typescript`,
  `javascript`, `java`, `kotlin`, `php`, `python`, `rust`, `csharp`, `go`. `eventStore` is
  `eventsourcingdb` or `postgresql`; `readStore` is `mongodb` (see *Decided*). `target` is the target's slug,
  `<generator>-<store>` with the short store name of blueprint R7-19 (`esdb`, `postgres`), the name C4 and the bench use.
- `model` lists the model items the app was generated from, by their model (kebab) names: every
  aggregate with its commands (and, under the name of the context, the unit of its free-standing events and bound
  commands, M3), every read model with `search: true` for paradigm `search-index`,
  and the names of policies, process managers, event handlers (0010 outbound), dynamic consistency
  boundaries and external systems. Empty lists are written, not left out.
- `modules` has one key per module: the fixed ids `store`, `write`, `errors`, `failure`,
  `registry`, `cursor`, `subscription`, `reaction`, `process`, `rows`, `query`, `boundary`, `app`,
  and one `aggregate.<name>`, `policy.<name>`, `projection.<name>` per model item (model name).
  Each entry has `files` (paths relative to the app root; empty only for a module none of whose
  functions the model requires) and `functions`.
- `functions` maps the **neutral name** of section 2 (snake case; the per-model part in snake
  case, so `decide_<command>` for `charge-fine` is `decide_charge_fine`) to the **symbol** in the
  language's case (section 1): `camel` for TypeScript, JavaScript, Java, Kotlin and PHP, `snake`
  for Python and Rust, `pascal` for C# and Go. A dotted neutral name is a type and a method:
  `window.admit` is `Window.admit` in camel and snake languages, `Window.Admit` in pascal ones.
  Go also passes with the package forms of section 1.
- `names` holds the section 4 names as the app uses them: every subscription with its `kind`
  (`projection`, `policy`, `process`, `handler`), the model `item` and its `start`; the collection
  names; `eventStore` (PostgreSQL targets only); the `APP_ROLE` values; the compose services; the
  `ops` subcommands; the `/health` `status` keys.

#### 5.2 Which functions are required

Every module of section 2 is present in every app. Each function in `module-map.json` carries a
concern; it is required when the concern holds for the model:

| Concern           | Holds when the model has                                    | Functions                                                                                             |
|-------------------|-------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| `always`          | anything                                                    | all others                                                                                            |
| `process`         | a process manager                                           | every M11 function                                                                                    |
| `boundary`        | a dynamic consistency boundary                              | M1 `query`, M2 `mutate_checked`, M4 `concurrent_write` and `invariant_violation`, every M15 function  |
| `external`        | an external system                                          | the M16 external functions (`send`, `run_effects`, `signature_ok`, `fingerprint`, `seen`, `remember`) |
| `search`          | a read model with paradigm `search-index`                   | M13 `candidates`, M14 `stem`, `osa_distance`, `distance_m`                                            |
| `auth`            | an actors annotation or an `auth.yaml` (0004, 0011)         | M17 but sign-in, every M18 function                                                                   |
| `sign-in`         | an `auth.yaml` that issues tokens (0004 section 10)         | M17 `sign_in_router`, `prepare_sign_in`, `argon_hash`, `argon_verify`                                 |
| `personal`        | a personal field (0003)                                     | every M19 function                                                                                    |
| `secrets`         | a secret field, or own sign-in                              | every M20 function                                                                                    |
| `uploads`         | an upload field, model or custom (0012)                     | every M21 function                                                                                    |
| `custom`          | custom fields (0003 section 8)                              | every M22 function                                                                                    |
| `flags`           | a `when` over flags (0002)                                  | the M16 flag functions                                                                                |
| `limits`          | a rate annotation or a rate settings file (1002)            | every M24 function                                                                                    |
| `framing`         | any 0.5 part beside the production setup and SBOM           | every M25 function                                                                                    |
| `challenge`       | a door that takes a proof of work (1002)                    | every M26 function                                                                                    |
| `key-ring`        | the personal store (0003)                                   | every M27 function                                                                                    |
| `audit`           | an `audit` or `audit-callers` annotation (0003)             | every M28 function                                                                                    |
| `factor`          | own sign-in, or a `needs-factor` door (0004)                | every M29 function                                                                                    |
| `passkeys`        | `issue.passkeys` in `auth.yaml` (0004)                      | every M30 function                                                                                    |
| `token-end`       | key or issuer mode with PostgreSQL (0011)                   | every M31 function                                                                                    |
| `scan`            | an upload field (0012)                                      | every M32 function                                                                                    |
| `schedule`        | a `type: system` actor with a `schedule` (0013)             | every M35 function                                                                                    |
| `mail-template`   | an outbound call with `template` (0014)                     | every M36 function                                                                                    |
| `notifications`   | a `notification` document (0020)                            | every M37 function                                                                                    |
| `web-push`        | a notification with the `push` channel (0020)               | every M38 function                                                                                    |
| `chat-targets`    | a notification with a chat channel (0020)                   | every M39 function                                                                                    |
| `webhooks`        | a `webhook-actors` annotation (0015)                        | every M40 function                                                                                    |
| `stream`          | a `stream-actors` annotation, or notifications (0016, 0020) | every M41 function                                                                                    |
| `telemetry`       | the generator option `telemetry: signals` (1006)            | every M42 function                                                                                    |
| `versions`        | a `versions` document (0018)                                | every M43 function                                                                                    |
| `jobs`            | an export or a personal data export (0008, 0019)            | every M44 function                                                                                    |
| `cells`           | an export or an import (0008, 1004)                         | every M45 function                                                                                    |
| `exports`         | an `export` annotation (0008)                               | every M46 function                                                                                    |
| `personal-export` | a `personal-export` annotation (0019)                       | every M47 function                                                                                    |
| `imports`         | an `import` annotation (1004)                               | every M48 function                                                                                    |
| `host-auth`       | `hosts` in `auth.yaml` (0011)                               | every M49 function                                                                                    |
| `custom-stubs`    | a `custom` annotation (1005)                                | every M50 function                                                                                    |
| `mcp`             | the generator option `mcp: true` (1007)                     | every M51 function                                                                                    |

The concerns from `auth` on are not read from the `model` section of `modules.json`, so the check
never requires their functions; it knows their names. A module of M17 to M23 is required only in
a document whose `blueprint` is 0.4.0 or newer, one of M24 to M34 only from 0.5.0 and one of M35 to M51
only from 0.6.0.

A per-item module needs its per-item functions once per item (`decide_<command>` and
`run_<command>` for every command of the aggregate).

#### 5.3 What the check verifies

`python3 conformance/modules.py [check] <app-dir | modules.json> [--mode report|enforce] [--model
<model dir>] [--json]`:

1. **Shape**: the document has the fields of 5.1 with the right types (the rules of
   `modules.schema.json`).
2. **Modules**: every fixed module and one per-item module per model item are present. A per-item
   module for an item the `model` section does not list is an `unknown-module` error; any other
   module id outside the map is an `unknown-module` warning. A module with a required function
   lists at least one file.
3. **Functions**: every required function is listed; its symbol equals the neutral name in the
   language's case. A listed function the map does not know is a warning (helpers are allowed).
4. **Files**: every listed file exists relative to the directory that holds `modules.json`, and
   every symbol's last part occurs as a whole word in at least one file of its module.
5. **Names**: the subscriptions are exactly those the model implies (one projection per read
   model, one policy, process and handler subscription per item) with the ids and starts of
   section 4; collections, `eventStore` (on `postgresql`), roles, services (`api` and `worker`
   at least), `ops` subcommands and `/health` status keys are those of section 4.
6. **Model** (with `--model`): the `model` section equals the items read from the model's
   `*.yaml` files (kinds `aggregate`, `command`, `read-model`, `policy`, `process-manager`,
   `event-handler`, `dynamic-consistency-boundary`, `external-system`).

Every finding is an `error` or a `warning` with a stable code (`missing-module`,
`missing-function`, `wrong-symbol`, `missing-file`, `symbol-not-in-files`, `wrong-subscriptions`,
`wrong-name`, `model-mismatch`, `bad-shape`, `unknown-module`, `unknown-function`). In `report`
mode the check prints the findings and exits 0; in `enforce` mode it exits 1 when there is an
error. It exits 2 when the file cannot be read or is not JSON. `--json` prints
`{ "target", "mode", "errors": [...], "warnings": [...] }` with each finding as
`{ "code", "module"?, "function"?, "message" }`.

A generator runs it in `report` mode from step 0 of its migration and in `enforce` mode from its
last step on. `python3 conformance/modules.py skeleton --model <dir> --generator <g> --target <t>
--language <l> --event-store <s>` prints a `modules.json` with every module, function and name the
model requires and empty `files`, for a generator to start from. The check needs Python 3.10 or
newer; `--model` and `skeleton` also need PyYAML. Its tests: `python3 -m pytest
conformance/test_modules.py`.

## Naming today, per generator

**MEASURED.** What each generator calls the item that this proposal names. "none" means the
generator has no such unit today.

| 1001                      | nimbus                                                   | symfony                                                                                    | python                                       | opencqrs                                                      | rust                                                     |
|---------------------------|----------------------------------------------------------|--------------------------------------------------------------------------------------------|----------------------------------------------|---------------------------------------------------------------|----------------------------------------------------------|
| M1 `store.append`         | `writeEvents` (`write/decide.ts`, `eventstore/store.ts`) | `EventStore::append` (ESDB), Patchlevel `DoctrineDbalStore` (PG)                           | `esdb.append`, `Application.save` (PG)       | OpenCQRS `EsdbClient.write`, `PostgresEventStoreClient.write` | `Store::append`                                          |
| M1 `store.load`           | `subjectEvents`                                          | `EventStore::read` / `Repository::load`                                                    | `read_versioned` / aggregate load            | `CommandRouter` (framework)                                   | `Store::load`                                            |
| M1 `store.observe`        | ESDB observer / `startSubscriptionEngine`                | `EventStream` / Patchlevel engine                                                          | `observe_events` / `select_notifications`    | `observe` (framework)                                         | `Store::observe`                                         |
| M1 `store.head`           | `getReactionLowerBound` (inline)                         | `EventStore::position`                                                                     | `esdb.head`                                  | none                                                          | `Store::newest`                                          |
| M1 `store.classify`       | inside `isTransientFailure`                              | inside `Failure::isTransient`                                                              | inside `is_transient`                        | inside `Subscriptions.isTransient`                            | `feed_failure`, `unreachable`                            |
| M2 `write.mutate`         | `decideAndWrite`                                         | service `mutate` loop / `OptimisticWrite::run`                                             | `_append_decided` / `_decided`               | `Decide.send`                                                 | `store_domain::mutate`                                   |
| M2 `write.create`         | `writeCreate`                                            | service `create` / `OptimisticWrite::run`                                                  | `append(pristine=True)` / `save`             | `CommandRouter` + `SubjectCondition.PRISTINE`                 | `store_domain::create`                                   |
| M2 `write.mutate_checked` | `writeWithBoundaries`                                    | `boundaryConditions` / `BoundaryGuard::write`                                              | `_append_checked` / `_save_checked`          | `Decide.sendOn` + `Boundaries.locked`                         | `mutate_checked`                                         |
| M2 `minted_id`            | `mintId` / `mintedIdentity`                              | `Causation::mintedId`                                                                      | `reaction.new_id`                            | `Decide.mintedId`                                             | `minted`                                                 |
| M2 `replayed`             | `replayed`, `isReplayedCreate`                           | `replay()` `done`, `causedBy`                                                              | `esdb.done` / `AlreadyDone`                  | `Decide.caused`                                               | `Loaded::caused_by`, `replayed`                          |
| M3 `decide_<command>`     | `decide` in `core/commands/<cmd>.command.ts`             | `<Agg>::<cmd>` (ESDB), aggregate method (PG)                                               | `domain.<cmd>` (ESDB), aggregate method (PG) | `@CommandHandling` method                                     | `<cmd>`                                                  |
| M3 `evolve`               | `applyEventTo<Agg>State`                                 | `<Agg>State::apply` / `#[Apply]`                                                           | `apply_event` / `@event` evolvers            | `@StateRebuilding`                                            | `<Agg>State::apply`                                      |
| M3 `admit`                | inline check in `decide`                                 | inline `IllegalTransition`                                                                 | `_admit`                                     | `admit`                                                       | `admit`                                                  |
| M4 `is_transient`         | `isTransient`                                            | `Failure::isTransient`                                                                     | `is_transient`                               | `Subscriptions.isTransient`                                   | `ApiError::is_transient`                                 |
| M4 `is_refusal`           | `isRefusal` (PM only)                                    | none (inline)                                                                              | `REFUSALS`                                   | `isRefusal`                                                   | `is_rejection`                                           |
| M5 `handle_or_halt`       | `handleOrHalt`, `haltable`                               | `SubscriptionGuard::attempt` / `handle`                                                    | `Registry.handle_or_halt`                    | `Subscriptions.handleOrHalt`                                  | `try_or_halt`                                            |
| M5 `value_or_halt`        | none                                                     | none                                                                                       | `Registry.value_or_halt`                     | `FeedEvents.sequenceIdFor` (partly)                           | inside `follow_keyed`                                    |
| M5 `delay`                | inline                                                   | `Failure::delayMs`                                                                         | `delay`                                      | inline                                                        | `Pace::delay`                                            |
| M6 registry               | `shared/subscriptions.ts` `statuses`                     | `SubscriptionStatusStore`                                                                  | `Registry` + `MongoStatuses` / `OrmStatuses` | `Subscriptions.TRACKERS`                                      | `subscription::Registry`                                 |
| M7 cursor                 | `projection_cursors` (ESDB), `subscriptions` table (PG)  | `subscription_cursors`, projector `lowerBound`, Patchlevel `subscriptions`, `process_feed` | `subscriptions` (both)                       | `MongoProgressTracker`, `event_handling_progress`             | `load_cursor` / `save_cursor`, `event_handling_progress` |
| M8 runner                 | `keyedProjection` (ESDB), `applyKeyed` (PG)              | `Fanout` + `app:observe` (ESDB), `app:subscription:lane` (PG)                              | `keyed.Runner` (ESDB), `keyed.apply` (PG)    | `Subscriptions.handleKeyed`                                   | `run_keyed`, `Lanes`, `Window`                           |
| M8 lane key               | `<rm>RowKey`, `<p>PolicyKey`, `<pm>FeedKey`, `keyOf`     | none                                                                                       | `key_<rm>`, `<p>_key`                        | `handleKeyed(... key ...)`                                    | `key_<x>`, `Keyed::key`                                  |
| M9 `causation_id`         | `reactionId`                                             | `Causation::of`                                                                            | `caused_by` context, `policy:<n>:<id>:0`     | `GROUP + ":" + raw.id()`                                      | `policy.<n>:<id>:<i>`                                    |
| M10 policy                | `<p>Policy`, `<p>PolicyKey`                              | `<P>Policy::handle`                                                                        | `<p>_policy`, `<p>_key`                      | `<P>Policy.onX`, `react`                                      | `on_<p>`, `key_<p>`                                      |
| M11 core                  | `process/core.ts` `onEvent` / `onTimer`                  | `ProcessDefinition` + `ProcessRunner`                                                      | `pm_engine.feed` / `on_event`                | `<Pm>ProcessManager.react`                                    | `trait Process::react`                                   |
| M11 engine                | `process/engine.ts`                                      | `ProcessRunner`                                                                            | `pm_engine.dispatch`, `fire_due`             | `<Pm>ProcessManager.drain`, `commit`                          | `Engine`, `send`, `deliver`, `sweep`                     |
| M11 command bus           | direct handler call                                      | `KernelCommandBus` (HTTP sub-request)                                                      | `send(entry)`                                | `Decide.send`                                                 | `Process::dispatch` -> `Dispatch`                        |
| M12 projection            | `project<Rm>`, `<rm>RowKey`                              | `<Rm>Projector::handle` / `#[Subscribe]`                                                   | `project_<rm>` / `fold_<rm>`                 | `<Rm>Projector`                                               | `project_<rm>`, `key_<rm>`                               |
| M13 rows                  | inside `<rm>.repository.ts`                              | `<Rm>Finder` (`RowSource`, `PageSource`, `SlimSource`)                                     | `Rows` (`mongo.py`, `rows.py`)               | `MongoStore` (`QueryEngine.Store`)                            | inside `listing::page`                                   |
| M14 query                 | `shared/query.ts`                                        | `Shared/Query/QueryEngine`                                                                 | `shared/query.py`                            | `QueryEngine`                                                 | `listing.rs`, `search.rs`, `text.rs`                     |
| M15 boundary              | `boundaries.ts` + `boundaryStore.ts`                     | `<Name>Boundary` + `boundaryConditions` / `BoundaryGuard`                                  | `boundaries.py` + `locks.py`                 | `Boundaries` + `BoundaryLog`                                  | `boundaries.rs` + `dcb.rs`                               |
| M16 health                | `http.ts`                                                | `HealthController`                                                                         | `shared/health.py` + `rule.health`           | `HealthController`                                            | `subscription::router`                                   |
| M16 roles                 | main isolate + HTTP isolates                             | `api`, `process`, `worker`/`app` lanes                                                     | `api`, `worker --part`                       | one process                                                   | one process                                              |

## Implementation status

Implemented in all seven generators, on both event stores. Every generated app carries a `modules.json`, and
the structure check of section 5 (`conformance/modules.py` with `conformance/module-map.json` and
`conformance/modules.schema.json`) passes in `enforce` mode for all of them. The parts marked **MEASURED**
describe the generators before this work, as of 2026-11-30.

The modules of blueprint 0.4 (M17 to M23), 0.5 (M24 to M34) and 0.6 (M35 to M51) are built by esdm-2-nimbus
only, from its releases 0.4.0, 0.5.0 and 0.6.0; the other six generators stay at blueprint 0.3.1.

## Migration

Every generator has taken these steps. The section stays as the record of the way there.

Ground rules for every step:

- **One step, one concern**, and after each step: the generator's unit tests, C4 on all nine
  scenarios for both targets, and level 2 (`esdm-bench conform`) pass. A step that cannot keep
  them green is split further.
- **Renames before moves before behaviour.** A rename changes no output an observer can see; a
  move changes file layout only; a behaviour change is last and ships with the check that proves
  it.
- **Ids that operators see change once**, with `cursor.carry_over` (python's `LEGACY` carry-over
  is the model): on start, a cursor under the old id is copied to the new id and removed, so no
  subscription replays history (1002 §7). Level 2's restart check covers it.
- Step 0 for all: `conformance/modules.py` exists (section 5); each generator emits
  `modules.json` with what it has today; the check runs in report mode until the last step of that
  generator, then in enforce mode.
- **Moving rows to MongoDB** (python, symfony on PostgreSQL) needs no data migration for generated
  apps: a new deployment of the generated app rebuilds every read model from the beginning, since
  projections start at `beginning` and their cursors move with them. An existing deployment drops
  the old PostgreSQL row tables and cursors once the MongoDB read models have caught up.
- **The family steps** below (marked *F*) are the same in every generator, named once here:
  - *F-roles*: `APP_ROLE=api|worker|all`, the compose `api` and `worker` services from one image,
    `restart: unless-stopped`, the worker healthcheck `ops status --alive`, `/health` from the
    status store only (M16).
  - *F-probe*: `probe_stores` at boot with exit 78 on a configuration error, M1 `probe` and the
    `Misconfigured` class in M1 and M5 `classify` (1002 §11).
  - *F-feed*: M5 `read_or_halt` around every feed read; `run` never ends, a closed stream is
    transient; `degraded` and `DEGRADED` in `/health` (1002 §10).
  - *F-counts*: M6 `failed` with the count in the status store and in the instance document,
    `halted` survives a restart; M11 `park`, the inbox and its drain (1002 §12).
  - *F-ops*: the `ops` CLI with the exact commands, output and exit codes of M16, M6 `retry` and
    `skip`, M11 `retry_instance` and `skip_instance` (1002 §13).
  - *F-classify*: EventSourcingDB error split by its code into lost race and refusal
    (1002 §14).
  - *F-decode*: types no handler takes passed over before decoding; a handled type that does not
    decode is a counted failure (1002 §15).
  - *F-outbound*: outbound handlers under the failure rule, `Idempotency-Key` from the causation
    (1002 §16).
  - *F-health*: the `/health` body of 1002 §3 with `haltedProcesses` and `degraded`.
  - *F-tests*: every test of 1002 §10 to §16 and of §9's exactly-once runs at least once against
    the real store (1002 §17).

### rust (closest to the map; reference for M1, M4, M5 `Pace`, M6, M8, M15 split)

1. Rename: `try_or_halt` to `handle_or_halt`, `is_rejection` to `is_refusal`, `Store::newest` to
   `head`, `feed_failure` + `unreachable` to `classify`.
2. Ids: `policy.<name>` to `policy_<name>_1`, `<context>.<rm>` to `<rm>_1`, `process.<name>` to
   `pm_<name>_1`, `handler.<name>` to `handler_<name>_1`, with carry-over; collection
   `event_handling_progress` to `subscriptions`, `inbound_calls` stays, `pm_<name>` stays.
3. Split `process.rs` into the pure core (`key`, `on_event`, `on_timer`, `outbox_id`) and the
   engine.
4. Make `handled_events` markers a cache, not a guard (causation on the event already is): drop
   the marker check once level 2's exactly-once check passes without it.
5. Add `/health` keys `eventStore`, `readStore`. Read store: already MongoDB on both targets;
   give `upsert` and `delete` the position guard (M13).
6. *F-roles* (rust runs one process today: split the binary's `main` by `APP_ROLE`), then
   *F-probe*, *F-feed*, *F-counts*, *F-ops*, *F-classify*, *F-decode*, *F-outbound*, *F-health*,
   *F-tests*.

### nimbus (reference for M2, M9, M11 core)

1. Rename: `decideAndWrite` to `mutate`, `writeCreate` to `create`, `writeWithBoundaries` to
   `mutateChecked`, `reactionId` to `causationId`, `mintedIdentity` / `mintId` to `mintedId`,
   `haltable` folded into `handleOrHalt`, `isTransientFailure` to `isTransient` in M5.
2. Extract M1 on EventSourcingDB: move `writeEvents`, reads and the observer setup out of
   `write/decide.ts` and `eventsourcing.ts` into `eventstore/store.ts`, the same file name the
   PostgreSQL target already has. Add `classify` there.
3. Merge the two runners (`read/projectionRunner.ts` and `eventstore/engine.ts` `applyKeyed`) into
   one M8 `subscription.ts` with a `Window` and `Lanes`; the PostgreSQL batch read moves into
   `store.observe`. This is the step with the most risk: do it after 1 and 2 and run level 2's
   section 9 check twice.
4. Add `valueOrHalt` and route decode and lane key through it.
5. Cursor: `projection_cursors` to `subscriptions` with carry-over on EventSourcingDB; on
   PostgreSQL the `subscriptions` table moves to the MongoDB `subscriptions` collection (with
   carry-over of each cursor); policy id `<policy>_1` to `policy_<policy>_1`.
6. Health keys; the in-memory registry broadcast to isolates is replaced by the status store
   (M6), since roles share no memory.
7. *F-roles* (the HTTP isolates become the `api` role, the main isolate's subscriptions the
   `worker` role), *F-probe*, *F-feed* (the self-restart gap: after a PostgreSQL restart a feed
   must reconnect, never stay silent with `/health` OK), *F-counts*, *F-ops*, *F-classify*,
   *F-decode*, *F-outbound*, *F-health*, *F-tests*.

### python (reference for M5, M6 store port, M7)

1. Rename: `_append_decided` / `_decided` to `mutate`, `_append_checked` / `_save_checked` to
   `mutate_checked`, `new_id` to `minted_id`, `caused_by` stays as the context manager that sets
   M9's causation.
2. Ids: policy `<policy>_1` to `policy_<policy>_1` with carry-over.
3. PostgreSQL decide: replace the `eventsourcing` library aggregates with the pure M3 functions
   the EventSourcingDB target already has, over an M1 PostgreSQL store with the `eventstore`
   table, append function and `causation_id` column (port from nimbus or rust). Do it per
   aggregate kind: creates first, then mutates, then boundary writes. This is the largest step.
4. With causation on PostgreSQL events, `subscription_handled` (`mark: True`) becomes a cache;
   remove it as the guard once level 2's exactly-once check passes.
5. Read store on PostgreSQL to MongoDB: the `Rows` source of `mongo.py` serves both targets, the
   ORM row tables, the `subscriptions` table and `OrmStatuses` go; cursors, statuses, PM
   instances and the inbound call log move to MongoDB; `upsert` and `delete` get the position
   guard (M13). Exactly-once of projections no longer comes from the shared PostgreSQL
   transaction.
6. Health keys; the existing `api` and `worker --part` services become `APP_ROLE=api` and one
   `APP_ROLE=worker` (*F-roles*); then *F-probe*, *F-feed* (the feed read failure that is retried
   without a halt today), *F-counts* (a transient `terminating connection` must not count),
   *F-ops*, *F-classify* (python-esdb matched `409` anywhere in the response), *F-decode*,
   *F-outbound*, *F-health*, *F-tests*.

### opencqrs (framework target; reference for M13's port shape)

1. Rename and wrap: `Decide.send` becomes `Write.mutate` / `Write.create` (same body),
   `Decide.sendOn` becomes `mutateChecked`; `isRefusal` stays; `Subscriptions` splits into
   `Failure` (M5), `Registry` (M6) and `Subscription` (M8) classes with the same static methods.
2. Ids: `<readmodel-name>` to `<rm_snake>_1`, `<policy-name>` to `policy_<snake>_1`,
   `process-<name>` to `pm_<snake>_1`, `handler-<name>` to `handler_<snake>_1`, with carry-over
   in `MongoProgressTracker`; `process_<name>` to `pm_<name>`; `webhook_calls` to
   `inbound_calls`; `event_handling_progress` to `subscriptions`.
3. M1 facade: a `Store` class with the M1 functions over `EsdbClient` / `EventStoreClient`, used
   by M2, M15 and the dev routes instead of the clients directly.
4. Boundaries: replace the in-JVM `Boundaries.locked` with an M15 `guard` per store: an EventQL
   precondition on EventSourcingDB, and on PostgreSQL a guarded precondition judged inside
   `PostgresEventStoreClient.write` under lock 4711. Needs the `EventQlQueryIsTrue` path in the
   patched OpenCQRS client (it throws `InvalidUsageException` today). Level 2's boundary race
   check with two app instances proves it.
5. Refresh the stale `examples/todo/generated/opencqrs-postgres`. Health keys. Read store:
   already MongoDB on both targets; give `upsert` and `delete` the position guard (M13).
6. *F-roles* (opencqrs runs one process today: the Spring profile follows `APP_ROLE`, the event
   handling processors start only in `worker`), *F-probe*, *F-feed*, *F-counts*, *F-ops*,
   *F-classify* (a schema-refused command is not a `ConcurrencyConflictException`), *F-decode*,
   *F-outbound*, *F-health*, *F-tests*.

### symfony (furthest from the map)

1. Rename: `SubscriptionGuard::attempt` / `handle` to `Failure` + `handleOrHalt`,
   `OptimisticWrite::run` and the ESDB service loop to one `Write::mutate`, `Causation::of` to
   `causationId`; fix the README's `PagedLoader` to `BudgetedLoader` or the reverse.
2. Ids: policy `<policy>` to `policy_<policy>_1` with carry-over in `MongoCursors` and the
   Patchlevel `subscriptions` table.
3. Add M8 with `IN_FLIGHT = 1`: a `Subscription` runner class that `Fanout` (ESDB) and the lane
   command (PG) call per event, with `key_<x>` functions emitted for every projection and policy.
   Behaviour does not change yet.
4. Add `valueOrHalt` for decode and key.
5. Command bus: replace `KernelCommandBus`'s HTTP sub-request with an in-process call to the
   service (`run_<command>`), keeping its result mapping (transient, rejected, failed).
6. PostgreSQL decide: replace Patchlevel aggregate roots with the pure deciders the ESDB target
   already has, over an M1 PostgreSQL store with `causation_id`; `PolicyMarks` becomes a cache.
   Patchlevel's subscription engine **may** stay behind M8 for paging and locking.
7. Raise `IN_FLIGHT` to 16 (1002 §9). Only now does behaviour change; level 2 under load proves
   it.
8. Read store on PostgreSQL to MongoDB: the `<Rm>Finder` sources over MongoDB serve both targets,
   the DBAL row tables, `subscription_cursors`, the DBAL status store and `PolicyMarks` go;
   cursors, statuses, PM instances and the inbound call log move to MongoDB; `upsert` and
   `delete` get the position guard (M13). This also ends the two PostgreSQL-only halts seen in
   level 2 (`policy_mark` missing, a reader id longer than `varchar(255)`).
9. Health keys; `api`, `process` and per-lane services become `APP_ROLE=api` and one
   `APP_ROLE=worker` of one image (*F-roles*); then *F-probe*, *F-feed*, *F-counts* (attempts
   read back from the store, never summed across processes; the PostgreSQL off-by-one goes with
   the move), *F-ops*, *F-classify* (a schema-refused command is not a lost race), *F-decode*,
   *F-outbound*, *F-health* (`haltedProcesses` in the 1002 §3 shape; old documents without
   `halted` read as not halted), *F-tests*.

### The coming generators (C# and Go)

Start from this map and emit `modules.json` from the first commit. ArchitectureKit takes the place
OpenCQRS takes for Java: it **may** fill M1, M2 or M8 behind the seams, and the module faces keep
the names above.

### Order across generators

The generators took the steps at the same time. The order below holds inside each of them.

1. Step 0 (`modules.py`, report mode) for all.
2. Renames (step 1) in all five; they are independent and can run in parallel lanes.
3. Ids with carry-over in all five in one wave, so the operator-facing names flip together.
4. Moves and splits: rust 3, nimbus 2 and 3, opencqrs 1 and 3, python none, symfony 3 and 4.
5. Behaviour: opencqrs 4 (boundaries) first, because it is a correctness gap across two app
   instances; then nimbus 4, symfony 5 and 7.
6. Framework removal on PostgreSQL: python 3, symfony 6. Last, because they are the largest.
7. Marker tables to caches (rust 4, python 4, symfony 6).
8. Read store to MongoDB (python 5, symfony 8) and the position guard everywhere.
9. The *F* steps, in the order listed, then `modules.py` in enforce mode.

## Decided (owner, 2026-11-30)

- **Read models on PostgreSQL targets: PostgreSQL for events, MongoDB for read models**, the same
  as on the EventSourcingDB targets. One query runtime (M14) and one read store port (M13) serve
  every target. Python and symfony move their PostgreSQL rows to MongoDB in their migration.
  Exactly-once of projections comes from idempotent row writes (upsert by key with the event
  position, M13), not from a shared PostgreSQL transaction. Worked into M7, M11, M13, section 3
  and section 4.
- **Process topology: one image, roles split.** M16 `APP_ROLE` selects `api`, `worker` or `all`;
  every generated compose runs one `api` service and one `worker` service (subscriptions, process
  managers, outbound handlers), both `restart: unless-stopped`. `all` is for local debugging only.
  Nothing is shared in memory between roles: `/health` reads every status from the store. A crash
  in the worker never takes the api down, and every target is measured with the same process
  shape. Worked into M6, M16, section 4 and the *F-roles* step.
- **Failure handling, durable halts, repair CLI** (1002 §10 to §17, decided the same day): worked
  into M1 `probe` and `classify`, M5 `read_or_halt`, M6 `failed`, `retry`, `skip`, `degraded`,
  M11 `park`, `retry_instance`, `skip_instance` and the inbox, and the M16 `ops` CLI.

## Backwards compatibility

No model change, no HTTP change except new `/health` keys beside the old ones and the
`/health` body of 1002 §3. Subscription ids change once, with cursor carry-over, so nothing
replays. Operators who alert on an old id need the
new one; the release notes of each generator list the mapping.

## Out of scope

- The FEEL compiler, the model loader and the CLI of each generator (generator internals, not
  the generated app).
- Making the five generators share code. Only the cut is shared.
- The HTTP surface (1003) and the runtime behaviour (1002): this proposal moves code, it does
  not change what the code does, except the gaps named in the migration (symfony lanes, opencqrs
  boundaries, decode under the halt rule in nimbus and symfony) and the *F* steps, which carry
  1002 §10 to §17 into every generator.

## Prior art

- **Ports and adapters** (Alistair Cockburn): the two seams of section 3 are the event store and
  read store ports.
- **The decider pattern** (Jérémie Chassaing): M3 is `decide` / `evolve` / initial state, and M2
  is its command loop.
- **Language-neutral interfaces with per-language bindings** follow the way OpenTelemetry fixes
  one API specification and leaves the case and error style to each language's SDK.

## References

- [1002](1002-runtime-contract.md): the rules each function serves.
- [1003](1003-domain-console-contract.md): the error envelope and the dev routes.
- [0006](0006-process-manager-semantics.md): M11.
- [0007](0007-dynamic-consistency-boundary-semantics.md): M15.
- [0008](0008-query-parameters.md), [0009](0009-search-index.md): M14.
- [0010](0010-external-systems.md): the external part of M16.
