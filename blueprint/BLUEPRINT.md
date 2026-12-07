# ESDM generator family blueprint

Version: **0.3.0, not released yet** (change rule 8; history in [CHANGELOG.md](CHANGELOG.md)).

The five generators (esdm-2-nimbus, esdm-2-symfony, esdm-2-python, esdm-2-rust, esdm-2-opencqrs) emit apps that behave the
same. This document is the language-neutral contract between them: every generator implements each item below with the same
name (in its own casing), fields, inputs, outputs, error codes and constants. It refines the proposals
[1001](../proposals/1001-runtime-module-map.md) (module map) and [1002](../proposals/1002-runtime-contract.md) (runtime
contract); where an item and a proposal differ, the proposal is amended to match.

**How to read it.** Section 3 has one part per module: first its rules, then its functions. A rule starts with its ID
(`R7-6`; `R7-15a` is part (a) of `R7-15`). IDs never change and [tests.md](tests.md) refers to them; their order means
nothing. Exact shapes that several rules share are in the tables of sections 1, 2, 4 and 7 to 10. "Counts" means a failed attempt
that counts towards a halt (1002 §2).

| Section | Holds |
|---|---|
| [0](#0-kinds), [1](#1-types), [2](#2-errors) | kinds, types, error codes |
| [3](#3-modules) | [HTTP](#http), [write](#write), [store](#store), [failure](#failure), [registry](#registry), [cursor](#cursor), [subscription](#subscription), [reaction](#reaction), [process](#process), [rows](#rows), [query](#query), [boundary](#boundary), [external](#external), [app](#app), [telemetry](#telemetry), [compose](#compose), [FEEL](#feel), [generator](#generator) |
| [4](#4-constants), [5](#5-tricks), [6](#6-known-limit) | constants, speed, one known limit |
| [7](#7-process-manager-document), [8](#8-process-manager-writes), [9](#9-hash-chain), [10](#10-telemetry-names) | stored shapes, writes, hash formula, names |

## Change rules

These rules keep the five generators from drifting apart. They apply to every change, whoever makes it.

1. **The blueprint first.** A change to an interface, a runtime rule, a stored field, an error shape or a family constant is
   written here before or together with the code, wherever the change started. A rule is one sentence with a new ID in the
   part of its topic. Its exact details go to the proposal or the table that owns them, its cases to tests.json, the gap it
   closes to the changelog.
2. **All five, then commit.** A rule goes into every generator, on both of its targets. No generator commits a family change
   while another one still lacks it; the commits land as one wave.
3. **Same tests, same IDs.** [tests.md](tests.md) lists the family tests. Every generator has a test for each ID of level
   unit, live and vector, with the same cases, inputs and results, marked `blueprint-test: <ID>`. Pure logic is tested from the
   shared [vectors/](vectors/README.md). `conformance/blueprint_tests.py check <repo> --mode enforce` fails on a missing or
   unknown ID of either tier; the benchmark is checked with `--level blackbox`. A rule is not done until its IDs exist and pass
   in all five.
4. **Proof against the old code.** Every new test fails on the code before the fix and passes after it.
5. **A generator that differs reports it.** A detail a generator needs and no rule states (a stricter guard, an extra field) is
   added here and goes into all five. It is never left as a one-off.
6. **Totals are not the measure.** Suites differ in size by language. The family set is the per-ID check.
7. **Versions.** The blueprint has a semantic version. A generator that implements blueprint `X.Y` has version `X.Y.z`; the
   patch is its own, for a fix that changes no family interface. A new rule raises the minor version. Below 1.0 a breaking
   change of a stored shape or an HTTP contract also raises the minor version; from 1.0 on it raises the major version. Every
   `modules.json` names both versions.

   Why: two generators with the same major.minor implement the same contract, so a missing rule shows at one look and not
   later under load. A fix inside one generator needs no release of the other four. And a conformance run, the benchmark or an
   operator can read from an app which rules it was built against.
8. **Release gate.** A version is released only when `conformance/blueprint_tests.py` finds every unit, live and vector ID in
   all five generators, the black-box checks of esdm-bench pass on all ten targets, and each generator's own suite is green in
   both tiers, `core` and `full`. Until then it is marked "not released" here and in the changelog, and no generator
   publishes it.

## 0. Kinds

| Kind | Meaning | TS | Python | Rust | Java | PHP |
|---|---|---|---|---|---|---|
| Record | data only | readonly type | @dataclass(frozen=True) | struct | record | final readonly class |
| Contract | functions others implement | interface | Protocol | trait | interface | interface |
| Service | state or connections, start/stop | class | class | struct + impl | final class | final class |
| Choice | closed set (may carry data per case) | string-literal or tagged union | Enum (or tagged dataclasses) | enum | enum or sealed interface | enum |
| Error | family error code | class extends Error | exception | error enum | exception | exception |
| Maybe | value or nothing | T \| undefined (or null) | T \| None | Option<T> | Optional<T> / nullable | ?T |

Only Error has inheritance, and only one level of it. A plain function is kind "Fn". A Choice may be split over several types
(for example the failure Kind over a transient flag and a rejected dispatch result) when no single site needs all of its
cases; the behaviour per case stays the same.

## 1. Types

| Type | Kind | Fields |
|---|---|---|
| StoreEvent | Record | id, source, subject, type, data, time, position (int), causationId (Maybe), hash |
| Precondition | Choice | isSubjectPristine(subject) / isSubjectPopulated(subject) / isSubjectOnEventId(subject, id) (ESDB) or isSubjectOnPlayhead (PG) / isEventQlQueryTrue(query) |
| FeedItem | Choice | connected / {position, event: Maybe<Event>} (event absent = not decodable) |
| FailureKind (store) | Choice | unreachable, misconfigured, conflict, refused |
| Kind (failure) | Choice | transient, refusal, fatal |
| Outcome<T> | Choice | done(value, troubled) / not done (halted) |
| EventRef | Record | id, type |
| SubscriptionState | Choice | running, retrying, halted |
| SubscriptionDoc | Record | _id, position (Maybe int, R3-3), state, event_id and event_type (Maybe text), error, attempts, since, failures (map, [registry](#registry)) |
| SubscriptionStatus | Record | id, state, event, error, attempts, since |
| HaltedProcess | Record | id ("pm_<m>_1"), instance, command, error, attempts, since |
| Repair | Choice | ok(event) / refused(code NOT_HALTED or WRONG_EVENT, message) |
| InstanceDoc | Record | section 7 |
| Timer | Record | armingId, due (ISO text); kept in a map by timer name |
| Outgoing | Record | id (command id), command, type, data |
| ProcessHalt | Record | error, command (Maybe EventRef), event (Maybe EventRef), attempts, since (ISO) |
| Definition (PM) | Record | name, correlationField, initial state, steps, timers |
| Step | Record | instance, state, commands, timers |
| Ticket | Record | position, key |
| Subscription | Contract | id, start, types, keyOf(event), handle(event), decode(item) |
| Window | Service | admit(position) -> Ticket, done(ticket) -> Maybe savable position |
| Lanes | Service | queue(key, task); FIFO per key, IN_FLIGHT keys at once |
| RowReader / RowWriter | Contract | find, aggregate, distinct / replaceOne, updateOne, deleteOne, createIndexes |
| HealthReport | Record | status, stores, subscriptions, processes, haltedSubscriptions, haltedProcesses, degraded |
| Role | Choice | api, worker, all |
| StoreFailure | Error | kind: FailureKind, cause |
| ReadTimeout | Error | (transient) |
| Misconfigured | Error | store, cause |
| QueryRefusal | Error | the 400 of R3-7 |
| CallFailed / NotWired | Error | outbound: status (Maybe), answered (bool) / a capability without a call, or a missing base URL |

## 2. Errors

Every HTTP error answer is the JSON envelope `{error, message, details: {errorCode, ...}}`, never a framework page or a bare
body. An error that no route answers is 503 when `classify` says transient, else this 500, logged at critical level with
the cause, which never goes into the body:
`{"error": "INTERNAL_SERVER_ERROR", "message": "Internal server error", "details": {"errorCode": "INTERNAL_SERVER_ERROR"}}`.

- **R4-3:** The message of INVALID_ID is "The id may only hold ASCII letters, digits, underscore and hyphen".

| Function or case | Code | HTTP | In a reaction |
|---|---|---|---|
| subject_not_pristine | SUBJECT_NOT_PRISTINE | 409 | counts |
| concurrency_conflict | CONCURRENCY_CONFLICT | 409 | transient, never counted |
| concurrent_write | CONCURRENT_WRITE | 409 | transient, never counted |
| illegal_transition | ILLEGAL_TRANSITION | 409 | final after one send |
| guard_violation | GUARD_VIOLATION | 409 | final after one send |
| invariant_violation | INVARIANT_VIOLATION | 409 | final after one send |
| invalid_id | INVALID_ID | 400 | counts |
| invalid_input, a command field | INVALID_INPUT, details.errorCode INVALID_INPUT, details.issues (R4-5) | 400 | counts |
| invalid_input, an event payload that breaks its schema | INVALID_INPUT, details.errorCode SCHEMA_MISMATCH | 400 | counts |
| a query parameter (R3-7) | INVALID_INPUT, details.errorCode INVALID_PARAMETER or UNKNOWN_PARAMETER, details.query, details.parameter | 400 | |
| a body that is empty or not JSON (R4-5) | INVALID_INPUT, details.errorCode INVALID_BODY | 400 | |
| a webhook signature | UNAUTHORIZED | 401 | |
| the health deadline, or a transient error no route answers | SERVICE_UNAVAILABLE, details.errorCode STORE_UNAVAILABLE | 503 | |
| a command before the subscriptions have their start positions (R7-10) | SERVICE_UNAVAILABLE, details.errorCode STARTING | 503 | |
| any other error no route answers | INTERNAL_SERVER_ERROR | 500 | |
| an exception of the framework without a code | details.errorCode = the name of the error | its status | |

## 3. Modules

The functions are those of the module map (1001 §2). A function is kind Fn unless its row says Service.

### HTTP

- **R4-5:** A body that is empty or not JSON is refused with INVALID_BODY before the router; a body that parses is routed
  whatever it holds, and a missing or mistyped field is INVALID_INPUT with `details.issues`, except the identity field (R4-2).
  Nothing is created from defaults.
- **R3-6:** A 400 for input that reached the router is an error of the router: the schema check of a command and the refusal of
  a query parameter run inside `router.route`, never in the HTTP layer before it. Its span has status ERROR and
  `router_messages_routed_total{status="error"}` counts it; an INVALID_BODY shows in the HTTP span only.
- **R4-6:** The api takes the correlation id from the first present header of `x-correlation-id`, `x-request-id` and
  `request-id`, else it mints a ULID, and it answers it as `x-correlation-id`; what a command carries is in the table below.
- **R7-18:** `GET /_dev/events` answers the newest 50 events ([0004](../proposals/0004-domain-console-contract.md) §4).

`details.issues` are the issues of the validator in the order of the schema, each with its `path` from the root of the command:
`["data", <field>]`.

| Command | Its correlation id (`correlationid`), kept by every event it appends |
|---|---|
| sent over HTTP | the one of the request |
| emitted by a webhook | the one of the webhook request |
| sent by a policy, a process manager or an outbound reaction | its own causation id or outbox command id |

### write

- **R3-1:** A safe id matches `^[A-Za-z0-9_-]+$` on every target: a create with another id answers 400 INVALID_ID before any
  store call, and a mutate reads it as an unknown subject (409 ILLEGAL_TRANSITION, 1002 §8). A fake event store in a test
  refuses the same ids.
- **R4-2:** A caller's id is a JSON string: a present id of another kind, null included, is 400 INVALID_ID on a create, before
  any store call, and an unknown subject on a mutate (409 ILLEGAL_TRANSITION). Only an absent id is minted, and only when the
  model declares it optional; an absent required id is a missing field (400 INVALID_INPUT that names it).
- **R3-8:** A create that no reaction caused mints a UUIDv7 (RFC 9562: 48-bit Unix milliseconds, version 7, variant 10, the
  rest random; lower case with hyphens), so an id of an earlier millisecond never sorts after a later one; a create of a
  reaction keeps the UUIDv5 of its causation id.
- **R7-4:** Both targets treat values alike: a text with a NUL character in a command is 400 INVALID_INPUT, a whole number is
  stored and read back without a fraction (`250.0` as 250), and a store time with 0 to 9 fraction digits and an offset is read
  as the same instant in milliseconds, cut off and not rounded.

The input schema of a command checks only that the identity field is present (any JSON value), never its type. A create judges
the value with `assert_safe_id`. A mutate binds `subjectId(id)` once (the id when it is safe, else `""`, which has no events)
and reads, replays and folds by that; nothing after it sees the raw value.

| Function | Contract |
|---|---|
| create | cmd, subject, events, causation -> result; SUBJECT_NOT_PRISTINE; a replay with a known causation returns the first result |
| mutate | cmd, subject, causation, decide -> result; MUTATE_ATTEMPTS, `backoff(n)` between, then CONCURRENCY_CONFLICT |
| mutate_checked | as mutate plus boundaries; INVARIANT_VIOLATION, or CONCURRENT_WRITE after MUTATE_ATTEMPTS |
| backoff | attempt -> attempt x 5 ms + random 0..9 ms |
| assert_safe_id | id (the JSON value the caller sent) -> ok, or INVALID_ID |
| minted_id | causation -> UUIDv5 (URL namespace 6ba7b811-9dad-11d1-80b4-00c04fd430c8); no causation -> UUIDv7 |
| replayed | loaded causations, causation -> bool |
| check_payload | event payload, schema -> ok, or INVALID_INPUT with SCHEMA_MISMATCH (nested items and properties too) |

### store

One module per target with the same signatures. How its errors are classified is under [failure](#failure).

- **R3-9:** EventSourcingDB is known by its token answer, never by a header: `probe` sends the token to
  `POST /api/v1/verify-api-token` (never the deprecated `/api/v1/ping`), and a 2xx whose body is not JSON with `type` =
  `io.eventsourcingdb.api.api-token-verified` is misconfigured ("not an EventSourcingDB"). Every other answer is classified by
  its status and its parsed body only.
- **R7-14:** The PostgreSQL store links every event to the one before it with the hash of [section 9](#9-hash-chain), in the
  transaction of the append, and `ops verify` names the first event that breaks the chain.

| Function | Contract |
|---|---|
| load | subject -> stream of StoreEvent, oldest first; StoreFailure(unreachable) after STALL_MS of silence |
| append | events, preconditions, causation -> nothing; StoreFailure conflict (ESDB `state conflict`, PG precondition), refused or unreachable. ESDB: one POST, bounded by STALL_MS. PG: through AppendQueue |
| observe | after cursor (Maybe) -> endless stream of FeedItem; `connected` comes only after the first read went through. ESDB: STALL_MS of silence is a lost connection. PG: pages of FEED_PAGE, READ_DEADLINE_MS per page, woken by LISTEN/NOTIFY and every POLL_INTERVAL_MS |
| head | -> Maybe position |
| query | boundary selector (EventQL / SQL) -> list of (position, event) |
| probe | -> ok, Misconfigured or Unreachable; a real call with the login. ESDB: R3-9, the body read under STALL_MS (silence = unreachable). PG: a select on `eventstore` |
| recent | count -> the newest `count` events, a bounded read |
| classify | raw error -> transient / misconfigured / fatal / unknown |
| AppendQueue (PG) | Service: enqueue(events, preconditions) -> result per item; one queue per process, up to APPEND_BATCH appends per transaction, one batch in flight (section 5) |

### failure

- **R3-4:** The MongoDB codes 13, 18, 68, 85 and 86 are misconfigured; 68, 85 and 86 are index conflicts (MongoDB 7 answers
  86 for the same name with other keys, 85 for the same keys with another name, and never 68).
- **R4-1:** SQLSTATE 42501 (insufficient privilege) is misconfigured like a wrong login: at boot the app exits 78, on a feed it
  counts and halts the subscription at 3, by name.
- **R6-7:** A transport failure on any event store call (feed, load, append, query, head, probe), also in the middle of a
  streaming body, is transient; only a protocol violation and a TLS failure are fatal. The judgement goes by what failed, never
  by a list of exception class names.

| Source | Transient: retried for ever, shown `retrying`, never counted | Misconfigured: exit 78 at boot, counts later | Fatal: counts |
|---|---|---|---|
| PostgreSQL, by SQLSTATE | 08xxx but not 08P01, 57P01 to 57P03, 53300, 40001, 40P01 | 28xxx, 3D000, 42P01, 42501, 42P07, 42710 | any other |
| EventSourcingDB, by status and parsed body, never by status alone or a substring | 409 `state conflict`, 429, 500 and above, a proxy's 502 or 503 included | 401, 403, another 2xx answer to the probe | refused: 409 `schema conflict`, any other 4xx |
| MongoDB | the retry labels and retry codes of the driver | 13, 18, 68, 85, 86 | any other |
| Transport | refused, reset, closed by the peer, broken pipe, a body that ends early, silence; also when the peer closes or resets an established TLS connection (libpq `SSL SYSCALL error`) | a host name that does not resolve at boot | malformed HTTP, an answer the client cannot parse; TLS handshake, certificate or version |

The same outcome has several names:

| Outcome | Table above | `Kind` | `FailureKind` | 1001 `classify` | [vectors](vectors/README.md) |
|---|---|---|---|---|---|
| retried, never counted | transient | transient | unreachable, conflict | Transient | `transient` |
| exit 78 at boot, counts later | misconfigured | fatal | misconfigured | Misconfigured | `misconfigured` |
| counts: the store refuses the request | fatal | fatal | refused | Refusal | `counted` |
| counts: any other error | fatal | fatal | | Fatal | `counted` |
| final after one send: a domain refusal (section 2) | | refusal | | | `final` |

**Reading a thrown value** (its message, its text form, its cause chain) is guarded, because reading can throw too: a revoked
JS Proxy, a Python `__str__` that raises, a Java `toString` that throws. Such a value is fatal. Its text is UNREADABLE_ERROR in
place of the whole unreadable part, with no type name before it; a generator's own prefix such as `<command> not sent: ` stays.
One unreadable link makes the whole judgement fatal, also beside a transport failure. The count and the halt never escape.

| Function | Contract |
|---|---|
| classify | any error -> Kind; walks at most CAUSE_DEPTH links of the cause chain |
| delay | n -> min(MAX_DELAY_MS, INITIAL_DELAY_MS x 2^(n-1)) |
| handle_or_halt / value_or_halt | subscription, EventRef, step -> Outcome; transient is retried for ever with `delay(n)` and shown `retrying`; any other error counts durably, DETERMINISTIC_ATTEMPTS halt |
| read_or_halt | subscription, cursor, read -> Outcome; a transient one is `retrying` with the event {id: cursor, type: "read-after"} |

### registry

The status of every subscription is in the read store. Nothing is kept in memory across roles. In its document:

- `failures` is a map from event to count, absent when nothing is counted. The key is the event id, or `read:<id>` for a failed
  read (`read-after`), with the id `start` before the first event. An event that passes removes its key, `ops retry` and `ops skip` remove the map.
- `since` is when the state began, and DEGRADED follows from it. Any other field is a generator's own.

- **R5-3:** When a transient outage of the status store hits the write of a count (`failed` of a subscription, `stepFailures` or
  `failures` of an instance), the write is repeated until it lands. A real refusal of a command is durable on its own and is
  never classed as transient to get the count through.
- **R7-8:** A halted read (`read-after`) can be retried but not skipped (`ops skip` answers WRONG_EVENT, exit 1), the text of a
  halt names the root cause and not only the outer error (its format is free), and a subscription the app no longer declares is
  not listed and does not make the app unhealthy.

| Function | Contract |
|---|---|
| register | id -> status row (running) |
| retrying | id, EventRef, error, attempts -> written once per outage |
| passed | id, EventRef -> clears `retrying` and the stored count of the event |
| failed | id, EventRef, error, attempts -> stored count; atomic, outside any transaction that is rolled back |
| halt | id, EventRef, error, attempts; the first halt stays; a critical log line names subscription and event |
| halt_process | pm, instance, command or event, error, attempts |
| retry | id -> Repair; the feed resumes within RELEASE_POLL_MS |
| skip | id, event id -> Repair; the cursor moves past it; critical log line |
| statuses / halted / degraded | ids -> list of SubscriptionStatus; a halted entry names the oldest stuck event; degraded = `retrying` with a `since` older than DEGRADED_AFTER_MS |
| halted_processes | managers -> list of HaltedProcess (what is halted: R3-10); /health lists at most HALTED_LIST_CAP per manager, `ops status` all |

### cursor

- **R3-3:** The document of a subscription has no `position` (absent or null) until its first save, while an instance of a
  process manager always has an integer (R3-2).

| Function | Contract |
|---|---|
| load | id -> Maybe position |
| save | id, position; never moves back; every SAVE_EVERY_MS over the gap-free prefix, and once on stop |
| ensure | ids with their start, beginning or end |
| carry_over | old id, new id -> the new id starts at the old cursor |

### subscription

- **R6-4:** A lane never dies silently: whatever a handler throws (in Java any Throwable, in Rust a panic, in Python a
  BaseException except the stop signal, in TypeScript any rejection) is caught and, unless it is transient, counts as a
  failed attempt of that event (halt at 3), and the event is closed in the window as done or halted. An interrupt or stop that is not the app's own
  shutdown is a transient failure of that event, never a silent return.

| Function | Contract |
|---|---|
| run | Subscription -> never returns; IN_FLIGHT events at once over lanes per key, at most WINDOW handled events behind an open one; an event of an unhandled type is passed over (debug log), one of a handled type that does not decode counts |
| Window.admit / Window.done | Service: position -> Ticket / Ticket -> Maybe new savable position |
| Lanes.queue | Service: key, task; FIFO per key |

### reaction

| Function | Contract |
|---|---|
| causation_id | reactor, trigger event id, index -> "<reactor>:<event id>:<index>" |

### process

The behaviour is [0006](../proposals/0006-process-manager-semantics.md), the stored record
[section 7](#7-process-manager-document), and the exact filter and update of every write
[section 8](#8-process-manager-writes).

Position and halt:

- **R3-2:** The `position` of an instance is -1 (NO_POSITION, below every store position) until it has applied an event, also
  in a record that a failure on its first event created, so an event at position 0 is applied on the retry. An event is a
  duplicate when `event.position <= position`.
- **R3-10:** An instance is halted when its `halted` is neither null, `false` nor missing, and every reader uses the same
  filters: /health, `ops`, the sweeps of the tick over outbox and inbox, and the feed handler. No release writes `false`.
- **R3-11:** `ops skip-instance` on the halt of a timer drops that arming, so that it never fires again, and a newer arming of
  the same timer stays. The halt names `event: {id: <armingId>, type: "timer:<name>"}`, and the skip takes that id.

Writes:

- **R6-3:** No lane writes the whole record of an instance: every write is a targeted update of the fields its lane owns. Only
  the migration of older records at boot saves a whole record.
- **R6-1:** An event or timer step is committed as ONE guarded update of the fields it owns, and of the outbox it only adds its
  own new commands.
- **R6-2:** The details of a step commit:
  - **R6-2a:** The instance is live (R3-10): an event step on a halted instance misses and the event is parked, a timer step
    misses and fires nothing.
  - **R6-2b:** A timer step also needs the arming it fired to be the stored one, so two workers never both fire one arming.
  - **R6-2c:** An event step that misses rereads and reapplies, COMMIT_RACES commits in all with the first one included; when
    all miss, the step fails as transient and nothing counts.
  - **R6-2d:** A step that creates the record also writes `halted: null`, and `outbox: []` when it adds no command.
  - **R6-2e:** A stored `halted: false` is left as it is, and a retired instance that starts again keeps its unsent commands and
    their count `failures`.
  - **R6-2f:** A `position` that is missing or null reads as -1 in both guards, never as a value of its own.
- **R5-1:** Marking a command as sent is one atomic update that takes it out of the outbox by its id and clears `failures`, and
  writes nothing else.

Failures:

- **R6-6:** Whatever an event step, a timer step or a send throws counts, unless it is transient, on that instance (a step in
  `stepFailures`, a send in `failures`), and three of one step or one command halt the instance, never the
  subscription. Only a stop signal passes uncounted to the lane, which ends on the app's own shutdown and retries a stray one as
  transient (R6-4).
- **R3-12:** Each step has its own count: a failure of another step than `failingStep` starts again at 1, a step that goes
  through clears its own count, and DETERMINISTIC_ATTEMPTS failures of ONE step halt the instance. The count of the head
  command, `failures`, is separate, and no step changes it.

Timers:

- **R7-9:** A full page of instances that wait for a resend does not hide the due ones behind it.
- **R7-16:** A timer that is set again with a null date is not armed, its stored arming is cancelled, and the app logs the
  warning (0006 §7).

| Function | Contract |
|---|---|
| key | event -> instance key (correlation field) |
| on_event / on_timer | pure: state, event or timer -> state, commands, timers |
| outbox_id | manager, instance, trigger, index -> "<manager>:<instance>:<trigger>:<index>"; the trigger is the position of the event or the arming id of the timer |
| handle | feed event -> applied, or parked when halted; a failure on the first event creates the record |
| commit | instance, step -> written or missed |
| dispatch | owed command -> send; after the n-th unsuccessful send the next one waits `delay(n)`, lost races included (they never count); MAX_DISPATCHES instances at once per worker, each sends its commands in order; the answers as in section 2 |
| tick | every TICK_MS: due timers and owed outboxes |
| park | event of a halted instance -> the inbox of section 7, durable |
| retry_instance / skip_instance / halted_instances | as the repair of the registry, per instance; the inbox is drained in order; a repair clears the halt, `stepFailures` and `failingStep` |

### rows

- **R5-2:** Every generated app sets the MongoDB pool and time bounds of section 4 itself and never takes a driver default. A
  driver without one of them uses its nearest bound (for example an idle time for the life time); where it has none, the README
  of the generator says so and its test asserts the other bounds.
- **R7-6:** A deleted row stays deleted when an older event of it is handled again: the position of the delete is kept outside
  the row, with the id and no data.
- **R7-7:** At boot, rows of an older release get their missing search words, sort copies and indexes; a second boot changes
  nothing.

| Function | Contract |
|---|---|
| upsert / update / delete | key, row or fields, position -> written only over an absent or older `_position` |
| find | key -> Maybe row (fields that start with `_` are stripped) |
| page | filter, sort, limit, offset -> {items, total} from ONE read (a `$facet` aggregate of items and count) |
| distinct / candidates | field, filter -> values / words, filter -> rows |
| ensure_indexes | -> indexes; a conflicting index is Misconfigured at boot (exit 78) |

### query

- **R3-7:** A refused query parameter is 400 `{error: "INVALID_INPUT", message, details: {errorCode, query, parameter}}` with
  INVALID_PARAMETER or UNKNOWN_PARAMETER as `errorCode` ([0008](../proposals/0008-query-parameters.md)).
- **R7-5:** Synonyms also apply to a word whose verb prefix was cut, with half its points like the cut word
  ([0009](../proposals/0009-search-index.md) §1). A row that was removed or no longer matches when the page is read leaves
  the page with its hit, while total and facets stay as scored.
- **R7-17:** List queries (0008 §2 and §4):
  - **R7-17a:** A constraint may compare a parameter with a literal, with all six operators, and an absent parameter skips it as
    always.
  - **R7-17b:** Sorting by a boolean field puts false before true.
  - **R7-17c:** An optional field that is absent or null in a row is null by R7-15, in the MongoDB filter too: `!=` keeps the
    row, `=`, `<` and `not(row.x < p)` do not, and `row.x < p or <true>` does.

| Function | Contract |
|---|---|
| parse_params | raw -> typed params or QueryRefusal; the number grammar is in 0008 §5 |
| run | query, params -> the answer of 0009; independent reads of one request run in parallel |
| sort_copy | text -> the sort copy of 0008 §4 (case ignored, Oe for Ö, 2 before 10); memo FOLDED_LIMIT |
| words / stem / osa_distance / distance_m / reindex | 0009 §1 to §6; word factor memo FACTOR_LIMIT; vocabulary cached per collection behind a version document |
| write_words | rows, vocabulary, row key, before (stored words or nothing), write, stored -> the vocabulary gains and loses words by the row READ BACK after the write, never by the text of the event, so a write that the `_position` guard refused adds nothing |

### boundary

| Function | Contract |
|---|---|
| plan / check / guard / refuse | the check runs as a precondition of the store (ESDB: EventQL; PG: inside the append lock), never in process memory; INVARIANT_VIOLATION |
| key_types | boundary -> type per key, for the arithmetic check on invariants. The type comes from the field of the consulted event that a criteria compares the key with ([0007](../proposals/0007-dynamic-consistency-boundary-semantics.md) §3), and from the payload field of the commands that publish a consulted event or are bound to the boundary; never from `command.aggregate == boundary.name` alone, since a boundary is named for itself. The check 0007 E6 looks only at commands bound to the boundary |

### external

- **R4-4:** An outbound call is delivered only when a 2xx answer arrived whole. After the status line, an answer of any status
  that is cut off or reset fails the attempt with a text that names it ("HTTP <status> did not answer completely: ..."), and
  when the attempts run out the failure counts. A call without any answer (refused, timeout, a name that does not resolve, or a
  connection that breaks before the status line) is transient. Every retry has the SAME Idempotency-Key.
- **R7-11:** A handler whose call has no wiring fails with the stub's error, which counts, so the handler halts after
  DETERMINISTIC_ATTEMPTS and names system and capability. An inbound body that is not JSON has the inner code INVALID_BODY as
  for a command, an inbound route onto a mutate answers `{id}` like the command route, and the keys of the outbound log lines
  are free ([0010](../proposals/0010-external-systems.md)).

| Function | Contract |
|---|---|
| send | request -> answer; `retry.times` requests, backoffMs x attempt apart, OUTBOUND_TIMEOUT_MS each; what counts and what is transient: R4-4 |
| run_effects | HANDLER_ROUNDS rounds, HANDLER_ROUND_PAUSE_MS apart; Idempotency-Key = causation id |
| signature_ok / fingerprint / seen / remember | HMAC check of a webhook (401 UNAUTHORIZED); repeated calls are known by their fingerprint in the read store |

### app

- **R7-10:** On a first start the api accepts no command before the worker has stored the start positions of its subscriptions,
  and a starting worker removes the heartbeat of the one before it, before it probes its stores.

| Function | Contract |
|---|---|
| main | APP_ROLE api / worker / all; unset or other -> exit 64 |
| probe_stores | event store, then read store (listCollections on the app database), with the real login; a configuration error -> exit 78 |
| health | every read at once, each under HEALTH_READ_DEADLINE_MS; the read store probe is listCollections; the body is 1002 §3 |
| health_subscriptions | the same deadline, else 503 STORE_UNAVAILABLE |
| ops_status / ops_retry / ops_skip / ops_retry_instance / ops_skip_instance | one JSON document on stdout, exit codes of section 4; `--alive` exits 0 while the heartbeat is fresh |
| heartbeat | Service: a file touched every HEARTBEAT_EVERY_MS; a dead feed task stops it and exits 1 |

### telemetry

- **R3-5:** An app emits exactly the spans and metrics of [section 10](#10-telemetry-names), over OTLP and only when
  `OTEL_EXPORTER_OTLP_ENDPOINT` is set.

### compose

- **R7-12:** The app starts after its stores are healthy (`service_healthy`), PostgreSQL counts as healthy on TCP and not on the
  socket of its first start, store data is on named volumes, and one token of at least 32 characters is the same in store, app
  and healthcheck.

### FEEL

The values are in [0002](../proposals/0002-feel-rule-expressions.md#amendment-2026-12-06-null-types-and-dates), the cases in
the vector suites `feel` and `feel-product`.

- **R7-3:** `and` and `or` have three values, `date()` of a day that does not exist is null at run time and refused as a literal,
  `today()` and `now()` have one fixed form, and a month or year in the `after` of a timer that lands on a day the month lacks
  gives the last day of that month (0006 §7).
- **R7-15:** The open ends of FEEL:
  - **R7-15a:** Null goes through arithmetic, functions, dates with a duration, paths and quantifiers, while `x in [p, q]` is
    true or false and never null.
  - **R7-15b:** With a null operand `=` and `!=` are true or false; between two types all six comparisons are null, and so is the
    order of two booleans.
  - **R7-15c:** `sum` adds in list order as 64-bit floating point numbers without correcting the rounding, and the `sum` of an
    empty list is 0, on purpose not null as in DMN.
  - **R7-15d:** A date-time plus or minus a duration keeps its time of day and is UTC with milliseconds and `Z`, a date stays a
    date, and a text that is no existing day gives null.
  - **R7-15e:** A quantifier takes the rest of the expression as its condition; parentheses end it.
  - **R7-15f:** Keywords, literals and function names are in small letters only: `NOT(p)` does not parse, and `p = True` names an
    unknown field.

### generator

- **R7-1:** The annotation `esdm-extensions.io/lifecycle` on a command says whether it is a `create`, a `mutate` or a `delete`
  (another value is refused at generation); without it the first word of its name decides, by the table below.
- **R7-2:** The event source without configuration is `https://esdm-extensions.io/<domain>`.
- **R6-5:** Every generated app names its generator version and its blueprint version in `modules.json` (`generatorVersion`,
  `blueprint`; both required, `X.Y.z` with the same major.minor, 1001 §5.1).
- **R7-13:** `targets --json` lists every target with exactly name, description and slug.

| Lifecycle | First word of the command's name, split at `-` or `_` |
|---|---|
| create | add, create, register, open, start, new, init, submit, draft, place, raise, issue, request, list |
| delete | delete, remove, archive, close, cancel, discard, withdraw |
| mutate | any other |

An event has the lifecycle of the command that publishes it; the annotation on the event itself wins. A read model inserts on
its anchor event (the first one it lists), removes the row on the event of a delete, and updates on every other event. A delete
event that is the anchor inserts.

**Own checks.** `--skip-lint` skips ONLY the external `esdm lint`. The generator's own checks (0001 rules, FEEL, 0005 mappings,
queries, boundaries, process managers, wiring) always run.

**Arithmetic.** An operand is typed by its qualified path: `state.<p>` from the state schema of the process manager, `event.<p>`
from the data schema of the handled event, a bare name from the fields of its place (admits: aggregate state; boundary: keys;
0005 mapping: the fields of the event). Arithmetic on a string or boolean field or literal, and a literal zero divisor, abort
the generation in every place: admits, condition / set / emit of a process manager (also inside if/then/else), endsWhen, boundary
invariants and policy mappings.

## 4. Constants

One value each, in every generator. Times are in milliseconds unless a unit is named.

| Name | Value | Proposal |
|---|---|---|
| DETERMINISTIC_ATTEMPTS | 3 | 1002 §2 |
| INITIAL_DELAY_MS / MAX_DELAY_MS | 500 / 30 000, doubling | 1002 §1 |
| DEGRADED_AFTER_MS | 300 000 | 1002 §3 |
| MUTATE_ATTEMPTS | 3 | 1002 §5 |
| CAUSE_DEPTH | 32 links of a cause chain, the thrown error being the first | |
| UNREADABLE_ERROR | `unreadable error` | |
| IN_FLIGHT | 16 events per subscription | 1001 M8 |
| WINDOW | 1024 | |
| SAVE_EVERY_MS | 100 | 1001 M8 |
| RELEASE_POLL_MS | 1 000 | 1002 §13 |
| HEARTBEAT_EVERY_MS / HEARTBEAT_STALE_MS | 5 000 / 30 000 | 1001 M16 |
| HEALTH_READ_DEADLINE_MS | 2 000 | 1002 §3 |
| STALL_MS (ESDB) | 10 000 for every call (observe, load, query, head, recent, append, probe): a deadline on the answer, not only a connect timeout; an SDK client without one gets it added | 1002 §10 |
| READ_DEADLINE_MS (PG) | 10 000 for every read (feed page, load, head, boundary query), the wait for the pool included | 1002 §10 |
| WRITE_DEADLINE_MS (PG) | 20 000 for the whole append (lock wait, boundary reads, insert) and for schema statements; then ReadTimeout, transient, and a command answers 503 STORE_UNAVAILABLE | 1002 §10 |
| PG_CONNECT_TIMEOUT_MS | 5 000 (below READ_DEADLINE_MS, so that 28P01 surfaces) | 1002 §11 |
| FEED_PAGE (PG) | 100 | 1001 M8 |
| POLL_INTERVAL_MS (PG) | 2 000 | |
| APPEND_BATCH (PG) | 32 per transaction, 1 batch in flight | |
| APPEND_LOCK / SCHEMA_LOCK (PG) | advisory 4711 / 4712 | 1001 §4 |
| PG pools | "10 + 3": at most 10 store calls open at once in the api and 3 in the worker. A runtime whose threads block on I/O gets the same bound from its request threads (App container limit), with one connection each | |
| READ_DATABASE | `app`: the MongoDB database of every row, cursor, status and instance, on both roles (`MONGO_DB: app` in compose), never the name of the app | |
| Mongo pool (R5-2) | `maxPoolSize` 100, wait for a connection (`maxWaitTimeMS`) 5 000, life time of a connection (`maxConnectionLifeTimeMS`) 30 000, `connectTimeoutMS` 10 000, read (`readTimeoutMS`, `socketTimeoutMS`) 10 000 | |
| COMMIT_RACES (PM) | 16 | |
| TICK_MS (PM) | 250 | |
| MAX_DISPATCHES (PM) | 8 per worker | |
| HALTED_LIST_CAP | 100 per manager on /health | |
| HANDLER_ROUNDS / HANDLER_ROUND_PAUSE_MS | 2 / 1 000 | 1002 §16 |
| OUTBOUND_TIMEOUT_MS | 10 000 | 1002 §16 |
| FOLDED_LIMIT (memo of sort copies) | 50 000 entries, cleared whole when full | |
| FACTOR_LIMIT (memo of word factors) | 200 000 entries, cleared whole when full | |
| OTel export interval | 10 000 | |
| Compose healthcheck | every 1 s while starting (start period 120 s), every 30 s after, timeout 5 s, 3 retries | |
| App container limit | cpus 2, memory 1 GiB for every app container (api, worker); HTTP threads = APP_CPUS when handlers do not block, up to 10 request threads when they do; the CPU limit is the same for both | |

| Exit code | App | `ops` |
|---|---|---|
| 0 | ok | ok |
| 1 | failure (a dead feed task) | halted, degraded, a refused repair (NOT_HALTED, WRONG_EVENT), or a broken hash chain (`verify`) |
| 2 | | unknown id (UNKNOWN_SUBSCRIPTION, UNKNOWN_PROCESS, UNKNOWN_INSTANCE) |
| 3 | | store (STORE_UNAVAILABLE, MISCONFIGURED) |
| 64 | bad APP_ROLE | usage: nothing on stdout, the usage on stderr |
| 78 | configuration: what the table under [failure](#failure) calls misconfigured, at boot; never a crash loop | |

## 5. Tricks

All five have these, in plain code.

- **Group commit (PG).** A drain of the AppendQueue takes up to APPEND_BATCH waiting appends into one transaction and one store
  call, with a result per item (a subtransaction each); the next drain starts when the one before has committed. HTTP workers
  with their own memory hand their appends to the one queue of the process. An ESDB write is atomic and has no result per item,
  so one failed precondition would refuse the whole batch: there each command is one POST.
- **One-call append (PG).** The function `eventstore_append_batch(jsonb)` checks preconditions, writes the hash chain and
  inserts in one round trip.
- **LISTEN/NOTIFY wake (PG).** A trigger notifies on insert and the feeds wait for it; the poll is the fallback. ESDB pushes.
- **Memos** of sort copies and word factors, and the vocabulary per collection behind a version document.
- **Parallel reads.** Independent reads of one query run at once: facets beside the page, word lists.

## 6. Known limit

A retry that is sent just before a SIGKILL can be refused by the store after the worker died. The store then logs attempt k+1,
whose count was never written (1002 §12). Any target whose first pause after a restart is 500 ms has this window.

## 7. Process manager document

MongoDB collection `pm_<manager with _>` in READ_DATABASE. Every generator writes exactly these names and types, and reads a
document that lacks any of them as a fresh instance's. The benchmark plants this shape.

| Field | Type | Meaning |
|---|---|---|
| `_id` | text | the instance key (correlation value); the instance id on /health and in `ops` |
| `state` | object | the state (0006), defaults filled |
| `position` | integer | position of the last applied event, -1 when none (R3-2); missing or null reads as -1 |
| `retired` | bool | true once endsWhen held |
| `retiredAt` | integer or null | position at which the instance retired; events at or below it are passed over |
| `timers` | object: name -> `{armingId: text, due: ISO text}` | armed timers |
| `nextDue` | ISO text or null | earliest `due` of `timers`; the tick reads it |
| `outbox` | list of `{id, command, type, data}` | owed commands in order |
| `halted` | null or `{error, command: {id, type} or null, event: {id, type} or null, attempts, since}` | the halt. `false` and missing are live, like null. The older shapes `true` and a text read as a halt on the head outbox entry with attempts 3 and the error `unknown` or the text |
| `failures` | integer, absent when none | failures of the head outbox command |
| `stepFailures` | integer, absent when none | failures of the step in `failingStep` |
| `failingStep` | text, absent when none | `event:<event id>` or `timer:<name>:<armingId>` |
| `parked` | bool, absent when never parked | true while events wait in the inbox |

Inbox `pm_<manager>_inbox`: `{_id: "<instance>:<event id>", instance, position, event}`, drained in `position` order.

There are no other fields: no `key`, `manager`, `pending` or `strikes`, and no `halted: true` with a separate halt record.

## 8. Process manager writes

"Live" is the filter `{halted: {$in: [null, false]}}`, which also matches a missing field; "halted" is
`{halted: {$nin: [null, false]}}`.

| Write | Filter | Update |
|---|---|---|
| event step | `_id`, live, `position` below `event.position` or null or missing; upsert | `$set` state, position, retired, retiredAt, timers, nextDue; `$push` (`$each`) only the new commands of this step onto `outbox`; `$setOnInsert: {halted: null}`, plus `outbox: []` when it pushes nothing |
| timer step | `_id`, live, `position` = the one the step was computed from (when that is -1: -1, null or missing), `timers.<name>.armingId` = the arming it fired; no upsert | the same fields, without an insert |
| command sent | `_id` | in ONE update `$pull` of the `outbox` entry with its id and `$unset failures` |
| send failed | `_id` | `$set failures`, or `$set halted` |
| step failed | `_id`; creates the record of a first event | `$set stepFailures, failingStep`, and `halted` when it halts; `$setOnInsert` for the rest of a new record |
| step went through, after its commit | `_id`, `failingStep` = this step | `$unset stepFailures, failingStep` |
| park | `_id` | insert into the inbox, `$set parked: true` |
| drain | `_id` | delete the inbox entry; when the inbox is empty `$unset parked`; then count the inbox again and `$set parked: true` when an entry arrived meanwhile |
| `ops` retry, skip | `_id` | only `halted`, the counts, the skipped outbox entry or timer arming, and `parked`; a skip that drops an inbox entry and unsets `parked` counts the inbox again like a drain |

- Where the filter is only `_id`, this contract states no further guard.
- A step never writes `outbox` as a whole, `failures` (dispatch lane), `parked` (inbox lane), `halted` (halt and `ops` lanes) or
  the step counts (failure handler).
- A duplicate-key error on the upsert of an event step means that another worker was first: reread and reapply.
- A timer step that misses fires nothing more from its stale view.
- The skip of a timer halt removes `timers.<name>` only while its armingId still matches, sets `nextDue` to the earliest due
  left or null, and clears the halt and both step counts. The skip of an event halt drops the parked event.

## 9. Hash chain

For the PostgreSQL store. EventSourcingDB keeps its own chain, so there `ops verify` is a usage error (64).

**Columns.** Every event has `predecessor_hash`, `hash` and `hash_version` = 1, written by the store in the transaction of the
append, under the append lock.

- `hash` is the lower-case hex SHA-256 of the text of
  `jsonb_build_array(predecessor_hash, id, subject, type, source, correlation, causation, data, time)`.
- subject, type and source are as the feed delivers them.
- data is the payload alone, without an envelope or metadata, its whole numbers without a fraction (R7-4).
- correlation and causation are null when there is none, never an empty text.
- time is UTC, `YYYY-MM-DDTHH:MM:SS.ffffffZ`.
- `predecessor_hash` is the hash of the event with the next lower id, or 64 zeros when there is none or it has no hash.

**Older stores.** Boot adds the missing columns. Rows written before keep what they have, with `hash_version` null, and are never
sealed again.

**`ops verify`** reads the chain and prints one JSON document `{intact, brokenAt, checked, unchecked}`; exit 0 intact, 1 broken,
3 store.

- Broken is a wrong hash, a wrong link, or a row without version 1 after the first row that has it.
- `brokenAt` is the first bad id as a text, or null.
- `checked` counts the rows from the first one with version 1 on, `unchecked` the older rows before it; together they are all
  rows. An empty store is intact with 0 and 0.

**Limits.** The chain does not show that the newest events were cut off, nor a change by someone who computes all later hashes
again. Rows whose `hash_version` is reset from the first row on count as older rows, so `unchecked` above 0 in a store that never
had older rows is a sign of a change.

## 10. Telemetry names

`<store>` is `eventsourcingdb` or `postgresql`.

| Span | Kind | One per | Attributes | Status ERROR when |
|---|---|---|---|---|
| `HTTP <METHOD> <path>` | SERVER | HTTP request | `http.method`, `url.path`, `http.target` (full URL), `correlation_id`, `http.status_code` (set after the answer) | the status is >= 400 or the handler threw |
| `router.route` | INTERNAL | command or query routed: over HTTP, and every command a policy or a process manager sends | `messaging.system` = `nimbusRouter`, `messaging.router_name` = `commandRouter` or `queryRouter`, `messaging.operation` = `route`, `messaging.destination` = the message type, `correlation_id` | any error is thrown |
| `<store>.writeEvents` | CLIENT | append call | `db.system` = `<store>`, `db.operation` = `writeEvents` | the append fails, a lost race included |

There is no other span: none for a read, a feed, MongoDB, a subscription, a process manager step or an outbound call.

| Metric | Type, unit | Labels |
|---|---|---|
| `router_messages_routed_total` | counter | `router_name`, `message_type` (`unknown` for an input without type), `status` = success / error |
| `router_routing_duration_seconds` | histogram, `s` | `router_name`, `message_type` |
| `<store>_operation_total` | counter | `operation` = writeEvents, `status` |
| `<store>_operation_duration_seconds` | histogram, `s` | `operation` |
| `<store>_event_size_bytes` | histogram, `By`; one record per event: the UTF-8 size of the event as the app serializes it | none |

The resource has `service.name` = OTEL_SERVICE_NAME, else the app name. Export is OTLP over HTTP to
`$OTEL_EXPORTER_OTLP_ENDPOINT/v1/traces` and `/v1/metrics`, metrics at the interval of section 4. The name of the
instrumentation scope is not part of the contract.
