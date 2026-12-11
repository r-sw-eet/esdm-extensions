# ESDM generator family blueprint

Version: **0.3.1**, released on 2026-12-11 (change rule 8; history in [CHANGELOG.md](CHANGELOG.md)).

The seven generators (esdm-2-nimbus, esdm-2-symfony, esdm-2-python, esdm-2-rust, esdm-2-opencqrs, esdm-2-golang, esdm-2-csharp) emit apps that behave the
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

These rules keep the seven generators from drifting apart. They apply to every change, whoever makes it.

1. **The blueprint first.** A change to an interface, a runtime rule, a stored field, an error shape or a family constant is
   written here before or together with the code, wherever the change started. A rule is one sentence with a new ID in the
   part of its topic. Its exact details go to the proposal or the table that owns them, its cases to tests.json, the gap it
   closes to the changelog.
2. **All seven, then commit.** A rule goes into every generator, on both of its targets. No generator commits a family change
   while another one still lacks it; the commits land as one wave.
3. **Same tests, same IDs.** [tests.md](tests.md) lists the family tests. Every generator has a test for each ID of level
   unit, live and vector, with the same cases, inputs and results, marked `blueprint-test: <ID>`. Pure logic is tested from the
   shared [vectors/](vectors/README.md). `conformance/blueprint_tests.py check <repo> --mode enforce` fails on a missing or
   unknown ID of either tier; the benchmark is checked with `--level blackbox`. A rule is not done until its IDs exist and pass
   in all seven.
4. **Proof against the old code.** Every new test fails on the code before the fix and passes after it.
5. **A generator that differs reports it.** A detail a generator needs and no rule states (a stricter guard, an extra field) is
   added here and goes into all seven. It is never left as a one-off.
6. **Totals are not the measure.** Suites differ in size by language. The family set is the per-ID check.
7. **Versions.** The blueprint has a semantic version. A generator that implements blueprint `X.Y` has version `X.Y.z`; the
   patch is its own, for a fix that changes no family interface. A new rule raises the minor version. Below 1.0 a breaking
   change of a stored shape or an HTTP contract also raises the minor version; from 1.0 on it raises the major version. Every
   `modules.json` names both versions.

   Why: two generators with the same major.minor implement the same contract, so a missing rule shows at one look and not
   later under load. A fix inside one generator needs no release of the other four. And a conformance run, the benchmark or an
   operator can read from an app which rules it was built against.
8. **Release gate.** A version is released only when `conformance/blueprint_tests.py` finds every unit, live and vector ID in
   all seven generators, the black-box checks of esdm-bench pass on all fourteen targets, and each generator's own suite is green in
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
| FeedItem | Choice | connected / {position, hash: Maybe text, event: Maybe<Event>} (event absent = the position moved over events the feed does not take) |
| FailureKind (store) | Choice | unreachable, misconfigured, conflict, refused |
| Kind (failure) | Choice | transient, refusal, fatal |
| Outcome<T> | Choice | done(value, troubled) / not done (halted) |
| EventRef | Record | id, type |
| SubscriptionState | Choice | running, retrying, halted |
| SubscriptionDoc | Record | _id, position (Maybe int, R3-3), state, event_id and event_type (Maybe text), error, attempts, since, failures (map, [registry](#registry)), last (Maybe, R11-4), skipped (list of event ids, absent when there was none, R11-2) |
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
| Window | Service | admit(position, hash) -> Ticket, done(ticket) -> Maybe savable position; `last`: id and hash of the newest event of the done prefix |
| Lanes | Service | queue(key, task); FIFO per key, IN_FLIGHT keys at once (R11-15) |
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

- **R4-3:** The message of INVALID_ID is "The id may only hold ASCII letters, digits, underscore and hyphen", for an id that is
  only too long "The id may have at most 200 characters".
- **R11-33:** A 503 has a fixed text (`A store gave no answer in time`, or the one of STARTING), and no error answer names a host, a
  port or the text of a driver. Those are in the log.

| Function or case | Code | HTTP | In a reaction |
|---|---|---|---|
| subject_not_pristine | SUBJECT_NOT_PRISTINE | 409 | final after one send (R10-4) |
| concurrency_conflict | CONCURRENCY_CONFLICT | 409 | transient, never counted |
| concurrent_write | CONCURRENT_WRITE | 409 | transient, never counted |
| illegal_transition | ILLEGAL_TRANSITION | 409 | final after one send |
| guard_violation | GUARD_VIOLATION | 409 | final after one send |
| invariant_violation, of an aggregate (0002) | INVARIANT_VIOLATION, details.command, details.invariant; the message is `<command> breaks <invariant>` | 409 | final after one send |
| invariant_violation, of a boundary (0007) | the same with details.boundary; the message ends with ` of <boundary>` | 409 | final after one send |
| invalid_id | INVALID_ID | 400 | counts |
| invalid_input, a command field | INVALID_INPUT, details.errorCode INVALID_INPUT, details.issues (R4-5) | 400 | counts |
| invalid_input, an event payload that breaks its schema | INVALID_INPUT, details.errorCode SCHEMA_MISMATCH | 400 | counts |
| a query parameter (R3-7) | INVALID_INPUT, details.errorCode INVALID_PARAMETER or UNKNOWN_PARAMETER, details.query, details.parameter | 400 | |
| a body that is empty, encoded, not UTF-8 or not JSON (R4-5, R11-36) | INVALID_INPUT, details.errorCode INVALID_BODY | 400 | |
| a body above MAX_BODY_BYTES (R11-20) | BODY_TOO_LARGE, message `The request body has more than 1048576 bytes` | 413 | |
| an event that the event store refuses for its size (R11-20) | BODY_TOO_LARGE, message `An event of this command is larger than the event store accepts` | 413 | counts |
| a webhook signature | UNAUTHORIZED | 401 | |
| a path the app does not have (R10-16) | NOT_FOUND, message `There is nothing at this path` | 404 | |
| the health deadline, or a transient error no route answers | SERVICE_UNAVAILABLE, details.errorCode STORE_UNAVAILABLE | 503 | |
| a command before the subscriptions have their start positions (R7-10), or any request before the rows are upgraded (R8-2), and `/health/ready` in that time (R9-8), with `Retry-After: 1` | SERVICE_UNAVAILABLE, details.errorCode STARTING | 503 | |
| any other error no route answers | INTERNAL_SERVER_ERROR | 500 | |
| an exception of the framework without a code | details.errorCode = the name of the error | its status | |

## 3. Modules

The functions are those of the module map (1001 §2). A function is kind Fn unless its row says Service.

- **R8-16:** Nothing waits for a store or for other work while it holds something which that work needs to go on: a thread of a
  small pool, a connection, a lock. Work that waits under a lock of its own (the order of one instance) holds only that lock.

### HTTP

- **R4-5:** A body that is empty or not JSON is refused with INVALID_BODY before the router; a body that parses is routed
  whatever it holds, and a missing or mistyped field is INVALID_INPUT with `details.issues`, except the identity field (R4-2).
  Nothing is created from defaults.
- **R11-20:** The body of a command or a webhook has at most MAX_BODY_BYTES. They are counted while the body is read, so a missing or
  wrong `Content-Length` changes nothing, and the first byte above them ends the reading with 413 BODY_TOO_LARGE, before a
  signature is checked. EventSourcingDB takes events of at most 64 KiB, hash included, and refuses a larger one with
  `event-too-large`. A boundary whose key has such a length is refused when its query is sent, with a 413 of the store, or in the
  precondition of the write, with `query-too-long`. All three are 413 BODY_TOO_LARGE for a command, and nothing is stored. In a reaction it counts and halts after three, and `ops skip` or `ops skip-instance` is the way out.
  PostgreSQL has no such limit.
- **R11-36:** A body that is not valid UTF-8 is 400 INVALID_BODY: no byte of it is replaced and stored. So is a body that starts with a byte
  order mark (ef bb bf), and one with a `Content-Encoding` other than `identity`, which is never unpacked: a small body could
  become a large one. All three hold for commands and webhooks.
- **R8-8:** The checks of a request body work without recursion, and a body whose objects and lists are nested deeper than
  MAX_BODY_DEPTH (the body itself is level 1) is 400 INVALID_INPUT, on a webhook route too.
- **R3-6:** A 400 for input that reached the router is an error of the router: the schema check of a command and the refusal of
  a query parameter run inside `router.route`, never in the HTTP layer before it. Its span has status ERROR and
  `router_messages_routed_total{status="error"}` counts it; an INVALID_BODY shows in the HTTP span only.
- **R4-6:** The api takes the correlation id from the first header of `x-correlation-id`, `x-request-id` and `request-id` that
  counts (R11-37), else it mints a ULID, and it answers it as `x-correlation-id`; what a command carries is in the table below.
- **R11-37:** A correlation header counts when it has 1 to 200 visible ASCII characters (`!` to `~`). Any other is treated as absent.
- **R9-7:** `/_dev/*` and every CORS header are off, and the paths answer 404 like unknown ones, unless the environment has
  `DEV_CONSOLE` with exactly the value `true`; only `compose.override.yaml` sets it (R10-18), and no health check, readiness or
  runtime code reads it or calls `/_dev/*` (1003 §6).
- **R10-16:** A path or a method the app does not have, and a `/_dev` path that is switched off, answer the 404 envelope with the
  code NOT_FOUND, and the answer does not repeat the path.
- **R9-13:** A text or a key of a request body with half a character (a lone surrogate, `"\ud800"`) is 400 INVALID_INPUT, or
  INVALID_BODY where the JSON parser itself refuses it, at any depth and on a webhook route too.
- **R7-18:** `GET /_dev/events` answers the newest 50 events ([1003](../proposals/1003-domain-console-contract.md) §4).

`details.issues` are the issues of the validator in the order of the schema, each with its `path` from the root of the command:
`["data", <field>]`.

| Command | Its correlation id (`correlationid`), kept by every event it appends |
|---|---|
| sent over HTTP | the one of the request |
| emitted by a webhook | the one of the webhook request |
| sent by a policy, a process manager or an outbound reaction | its own causation id or outbox command id |

### write

- **R8-9:** An optional field that is absent means "not stated", and nothing makes it null on the way: an event keeps it absent,
  an update leaves the column and the state as they are, and an insert writes the default of the column or null. A present null
  clears, where the schema of the field admits null. A mapping (0005, the `emit` of 0006, the payload of 0010) whose value is
  null for an optional field with a type leaves the field out of the command.
- **R10-1:** A state field that no event has set is null, and only the `default` of its schema stands in for it, in every guard,
  invariant and process manager; no type has an empty value there (0002).
- **R10-3:** A command from outside (HTTP or a webhook) is refused with 400 INVALID_INPUT and an issue at the value when it breaks
  a value word of its schema, at every depth; the table below has the words. A command that a policy or a process manager sends
  is not asked, and a stored event never is.
- **R10-10:** A `format: date-time` value from outside is turned into UTC with three digits of a second and `Z`, further digits cut
  off (`2026-01-01T00:30:00.1239+02:00` becomes `2025-12-31T22:30:00.123Z`), at every depth of a command, in a filled default
  too, and in query parameters and their defaults.
- **R8-17:** An entry under `admits` for a create is not checked, neither `from` nor `when`: a create has no state before it, and
  its subject without events is the only precondition (0001). So 0001 E5 (a final state) does not apply to a create, E4 (an
  undeclared state) does.
- **R3-1:** A safe id matches `^[A-Za-z0-9_-]+$` on every target: a create with another id answers 400 INVALID_ID before any
  store call, and a mutate reads it as an unknown subject (409 ILLEGAL_TRANSITION, 1002 §8). A fake event store in a test
  refuses the same ids.
- **R11-34:** A create from outside (HTTP or a webhook) whose id has more than MAX_ID_LENGTH characters is 400 INVALID_ID. Nobody else
  is asked: a mutate, a load and the create of a reaction work with a longer id that is stored already.
- **R4-2:** A caller's id is a JSON string: a present id of another kind, null included, is 400 INVALID_ID on a create, before
  any store call, and an unknown subject on a mutate (409 ILLEGAL_TRANSITION). Only an absent id is minted, and only when the
  model declares it optional; an absent required id is a missing field (400 INVALID_INPUT that names it).
- **R3-8:** A create that no reaction caused mints a UUIDv7 (RFC 9562: 48-bit Unix milliseconds, version 7, variant 10, the
  rest random; lower case with hyphens), so an id of an earlier millisecond never sorts after a later one; a create of a
  reaction keeps the UUIDv5 of its causation id.
- **R7-4:** Both targets treat values alike: a text with a NUL character in a command is 400 INVALID_INPUT, a whole number is
  stored and read back without a fraction (`250.0` as 250), and a store time with 0 to 9 fraction digits and an offset is read
  as the same instant in milliseconds, cut off and not rounded.

- **R9-1:** A command that publishes several events appends all of them in the order of `publishes`, in one atomic write.
- **R9-2:** The FEEL invariants of an aggregate are judged inside the decide step, on the state after all new events of the
  command, for a create too: the first in model order that is not true refuses the command with INVARIANT_VIOLATION and nothing
  is stored; a retry after a lost race judges again, and reading or projecting stored events never does (0002).
- **R10-2:** When a rule does not stop a command although it is broken:
  - **R10-2a:** The invariants of an aggregate do not judge a command whose event deletes it; every boundary does.
  - **R10-2b:** A command with the annotation `esdm-extensions.io/allowed-while-broken: <invariant>, ...` passes such an invariant,
    of its aggregate or of a boundary, when it was not true before the write either. One that held before must hold after.
- **R9-15:** A field of an event takes the command's field of the same name; where that one is optional and absent, the `default`
  of the event's schema takes its place. Where the command has no such field, a change takes it from the state, then the default;
  an optional field nothing gives is left out, and a required one is an error at generation (`core`). Only a stream of an older
  model, whose state lacks a field that is required today, gives the empty value of its type, so that its commands still work.
- **R9-16:** A create that a reaction sends again is recognised by its causation before its invariants and boundaries are judged,
  so a repeat answers like the first time, also when the first one made the rule fail for a second.
- **R9-12:** A value the model does not describe (a field `type: object`, with or without `properties`, a field without a type, a
  list of either) travels unchanged from the command through the event and the read model to the answer, or the command is
  refused; the table below says what is what.

| Content of an open value, at any depth | What happens |
|---|---|
| objects, lists, texts, booleans, null, an empty object, an empty list, an empty text as a key | kept, also by the projection, which never halts at it; `{}` stays an object and `[]` a list |
| whole numbers up to 2^53 - 1 and decimals (64-bit floating point) | kept; `250.0` is 250 (R7-4), and 1 is not 1.0 in the answer |
| keys with a dot, with `_`, in any case (`a.b`, `_id`, `snake_case`) | kept as they are: no key is renamed, and fields that start with `_` are stripped at the top of a row only |
| a text that looks like an expression or a date (`$title`, `2020-01-01T00:00:00Z`) | kept, it stays a text |
| a key that starts with `$`, or is `__proto__` or `_bsontype` | 400 INVALID_INPUT with an issue at the field. MongoDB stores such keys, but drivers read `$ref`, `$oid` and `_bsontype` as types of their own |
| a number beyond 2^53 - 1 | 400 INVALID_INPUT with an issue at the field: not every language keeps it |
| NUL, half a character, more than MAX_BODY_DEPTH levels | 400 INVALID_INPUT (R7-4, R9-13, R8-8) |

- **R10-9:** The check of open values belongs to the door, like R10-3: a command from HTTP or a webhook has it. A policy or a process
  manager passes on what is stored already, so its commands do not, and a stored event is never refused for it.

An update replaces the whole open value.

| Word of a command schema | What R10-3 asks |
|---|---|
| `type`, inside a list or an object too | a whole number is an `integer` however it is written (`1.0`) |
| `enum`, `const` | the same JSON value: `1` and `1.0` are one number, the order of keys does not count, `"1"` is no number and `true` is not 1 |
| `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum` | of a number |
| `multipleOf` | of a number, computed on the decimals as they are written: 0.3 is a multiple of 0.1 |
| `minLength`, `maxLength` | of a text, counted in code points: an emoji is 1 |
| `format: date` | a day that exists, `YYYY-MM-DD`, years 0001 to 9999 |
| `format: date-time` | RFC 3339 with a capital `T`, seconds and a zone: `Z` or `+hh:mm`; no second 60; the result of R10-10 has a year from 0001 to 9999 |
| `minItems`, `maxItems`, `uniqueItems` | of a list; two items are equal as in `enum` |
| `items`, `properties`, `required` | the way into lists and objects |

A word about numbers says nothing about a text, and so on. A property that is absent is asked only by `required`. The suite
`door-value` has the cases.

The input schema of a command checks only that the identity field is present (any JSON value), never its type. A create judges
the value with `assert_safe_id`. A mutate binds `subjectId(id)` once (the id when it is safe, else `""`, which has no events)
and reads, replays and folds by that; nothing after it sees the raw value.

| Function | Contract |
|---|---|
| create | cmd, subject, events, causation -> result; SUBJECT_NOT_PRISTINE; a replay with a known causation returns the first result |
| mutate | cmd, subject, causation, decide -> result; MUTATE_ATTEMPTS, `backoff(n)` between, then CONCURRENCY_CONFLICT |
| mutate_checked | as mutate plus boundaries; INVARIANT_VIOLATION, or CONCURRENT_WRITE after BOUNDARY_ATTEMPTS or WRITE_DEADLINE_MS (R10-11) |
| backoff | attempt -> attempt x 5 ms + random 0..9 ms |
| assert_safe_id | id (the JSON value the caller sent) -> ok, or INVALID_ID |
| minted_id | causation -> UUIDv5 (URL namespace 6ba7b811-9dad-11d1-80b4-00c04fd430c8); no causation -> UUIDv7 |
| replayed | loaded causations, causation -> bool |
| check_payload | event payload, schema -> ok, or INVALID_INPUT with SCHEMA_MISMATCH (nested items and properties too) |

### store

One module per target with the same signatures. How its errors are classified is under [failure](#failure).

- **R3-9:** EventSourcingDB is known by its token answer, never by a header: `probe` sends the token to
  `POST /api/v2/system/verify-token` (never a `ping`), and a 2xx whose body is not JSON with `data.type` =
  `io.eventsourcingdb.api.token-verified` is misconfigured ("not an EventSourcingDB"). Every other answer is classified by
  its status and its parsed body only.
- **R14-1:** The app speaks only the v2 API of EventSourcingDB (`/api/v2/data/...`, 1.3.0 or newer). Reads, queries and the feed use
  the HTTP method `QUERY`, a write `POST`. Each answer 200 is a stream of items: an `error` item is judged by the last part of its
  `data.code`, also the answer to a write, and a finite answer without its `end` item was cut off and is transient.
  A write is sent once: no HTTP client may repeat it by itself. It ends within STALL_MS as a whole, heartbeats or not. An `error` item as the answer to the probe is judged by its code too.
- **R7-14:** The PostgreSQL store links every event to the one before it with the hash of [section 9](#9-hash-chain), in the
  transaction of the append, and `ops verify` names the first event that breaks the chain.
- **R8-3:** The database objects of the append and of the hash chain have a version in their name, and the new trigger fires last,
  so an older release on the same store changes nothing for the newer one ([section 9](#9-hash-chain)).
- **R10-22:** A read of the event table names its columns, never `*`: a column that a newer release adds would change the result
  of a prepared statement in an app that still runs, and that app would misread or fail.
- **R8-6:** The schema of the PostgreSQL store:
  - **R8-6a:** Boot reads the catalog first and runs schema statements only for what is missing, all in one transaction, with a
    `lock_timeout` of SCHEMA_LOCK_TIMEOUT_MS and within WRITE_DEADLINE_MS; a timeout (SQLSTATE 55P03) is transient, so boot waits
    and tries again.
  - **R8-6b:** Only boot does that: a probe, /health and `ops` never run a schema statement.
  - **R8-6c:** A conflict (an index of a name the schema needs on another table or with another definition, a table `eventstore`
    without a needed column or without its unique index) is found before anything is changed, and exits 78.
  - **R8-6d:** `ops verify` reads pages of VERIFY_PAGE rows, each its own short statement within READ_DEADLINE_MS, up to the head
    it saw at the start.
- **R8-14:** Every PostgreSQL connection that can take the append lock has `idle_in_transaction_session_timeout` at
  IDLE_TRANSACTION_MS, set when the connection opens: the server ends a transaction whose process stands still, so it cannot keep
  the lock from the other processes. The SQLSTATE of that, 25P03, is transient.
- **R11-21:** A page of the PostgreSQL feed ends with the event that brings it to FEED_PAGE events or to FEED_PAGE_BYTES of payload,
  and it has at least one event, so a stored event of any size gets past.
- **R8-11:** An event that is stored without a correlation id is read as one without, never as the text `null`.
- **R11-5:** A PostgreSQL server that is silent or blocked costs a bounded number of connections and a bounded time:
  - **R11-5a:** A connection that gives no answer within the time of its call is closed, and so is one whose server refuses a write with
    SQLSTATE 25006 (read only, a former primary). Later calls get a connection that was opened after it, and the other connections of
    that age are replaced too. Giving up the wait without closing keeps the connection taken, and a pool of silent ones never recovers.
  - **R11-5b:** Every connection sets `statement_timeout` on the server when it opens: WRITE_DEADLINE_MS where it appends, READ_DEADLINE_MS
    where it only reads, never 0 and never more than the deadline of its call. The server ends what the caller has given up; a closed
    socket alone does not, since a backend that waits for a lock does not look at it. Its SQLSTATE 57014 is transient.
  - **R11-5c:** The connections of a role on the server stay within "PG connections" of section 4, those it gave up included. One that was
    closed while its statement ran keeps its place until the server has ended it: until it answered, or until the `statement_timeout`
    since the statement was sent is over. One that the server or the network ended frees its place at once. Without a free place a call waits up to its deadline, then it fails as transient and is never sent.
  - **R11-5d:** The schema change at boot has `statement_timeout` 0 for its own transaction and gives way by SCHEMA_LOCK_TIMEOUT_MS. An index on
    a large table takes longer than any deadline; the server completes it after the process gave up the wait, and the next try
    finds it done. With a limit on the server such an app would never start.
- **R11-8:** Every PostgreSQL connection that can append sets `default_transaction_isolation` to `read committed` itself when it
  opens. With another default of the database the snapshot is older than the append lock, so two writers both pass their check.
- **R11-11:** WRITE_DEADLINE_MS starts when the caller hands over the append, so it includes the wait in the AppendQueue: an append that
  is still in the queue then is taken out and never sent. One that was sent may still be stored until its `statement_timeout` is over
  (R11-5b), so its 503 leaves the outcome open (1002 §10). The kind of a failure survives every way between threads, isolates and
  processes, so a deadline answers 503 STORE_UNAVAILABLE wherever the append ran.

| Function | Contract |
|---|---|
| load | subject -> stream of StoreEvent, oldest first; StoreFailure(unreachable) after STALL_MS of silence |
| append | events, preconditions, causation -> nothing; StoreFailure conflict (ESDB `state conflict`, PG precondition), refused or unreachable. ESDB: one POST, bounded by STALL_MS. PG: through AppendQueue |
| observe | after cursor (Maybe) -> endless stream of FeedItem; `connected` comes only when a read went through (R11-10). ESDB: STALL_MS of silence is a lost connection. PG: pages of FEED_PAGE and FEED_PAGE_BYTES (R11-21), READ_DEADLINE_MS per page, woken by LISTEN/NOTIFY and every POLL_INTERVAL_MS |
| head | -> Maybe position |
| newest | the filter of a feed -> Maybe position: the one this feed reaches with what is stored now. ESDB: the newest event under its subject. PG: the head, where the feed passes over what it does not take; else the newest event of its types |
| hash_at | position -> Maybe hash of the event there |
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
- **R11-35:** A full disk (SQLSTATE 53100), no memory (53200) and a server that takes no writes (25006) are transient.
  So is an EventSourcingDB that takes no writes now, whether it says so with a 503 or with an error code in an answer 200.
- **R8-1:** No free connection of a pool in time, of the read store or of the event store, is transient.
- **R6-7:** A transport failure on any event store call (feed, load, append, query, head, probe), also in the middle of a
  streaming body, is transient; only a protocol violation and a TLS failure are fatal. The judgement goes by what failed, never
  by a list of exception class names.

| Source | Transient: retried for ever, shown `retrying`, never counted | Misconfigured: exit 78 at boot, counts later | Fatal: counts |
|---|---|---|---|
| PostgreSQL, by SQLSTATE | 08xxx but not 08P01, 57014, 57P01 to 57P03, 53100, 53200, 53300, 25006, 40001, 40P01, 55P03, 25P03 | 28xxx, 3D000, 42P01, 42501, 42703, 42P07, 42710 | any other |
| EventSourcingDB, by status, and in an answer 200 by the code of the `error` item, never by its text | `precondition-violated`, `server-shutting-down`, `store-read-only`, `disk-full`, `restore-in-progress`, `store-failed`, `indexes-rebuilding`, 429, 500 and above, a proxy's 502 or 503 included | 401, 403, `license-invalid`, `capacity-exceeded`, another 2xx answer to the probe | refused: any other code, any other 4xx |
| MongoDB | the retry labels and retry codes of the driver | 13, 18, 68, 85, 86 | any other |
| Pool | no free connection in time | | |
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
- `since` is when the state began (for a standstill, R8-15: when the event was started), and DEGRADED follows from it.
  Any other field is a generator's own.
- `last` is `{id, hash}` of the newest event that the cursor has passed, handled or not (R11-4). `skipped` are the ids `ops skip` named
  that the cursor has not passed yet (R11-2).

- **R5-3:** When a transient outage of the status store hits the write of a count (`failed` of a subscription, `stepFailures` or
  `failures` of an instance), the write is repeated until it lands. A real refusal of a command is durable on its own and is
  never classed as transient to get the count through.
- **R7-8:** A halted read (`read-after`) can be retried but not skipped (`ops skip` answers WRONG_EVENT, exit 1), the text of a
  halt names the root cause and not only the outer error (its format is free), and a subscription the app no longer declares is
  not listed and does not make the app unhealthy.
- **R11-2:** A halt and its repair concern one event, and no other event is lost or passed:
  - **R11-2a:** `ops skip` clears the halt and adds the event id to `skipped`; it does not move the cursor. The worker passes over exactly
    that event, without decoding it, and removes the id with the save that moves the cursor past it. The feed goes on within 10 s, or when the
    attempts that ran at the halt have ended (R11-2b), whichever is later.
  - **R11-2b:** A halt ends the work of its feed: an attempt that runs is finished, nothing is tried again and nothing starts. The first
    halt stays. The events of other lanes that are still open stay behind the cursor and come again after the repair.
  - **R11-2c:** The write of a halt that matches no record is looked into and never dropped: the record is halted already (fine), or
    the stored cursor or `skipped` is past the event, by another worker (the event is done, with a warning), or the record is gone
    (the worker ends with exit 1, and its next start makes it again).

| Function | Contract |
|---|---|
| register | id -> status row (running) |
| retrying | id, EventRef, error, attempts -> written once per outage |
| passed | id, EventRef -> clears `retrying` and the stored count of the event |
| failed | id, EventRef, error, attempts -> stored count; atomic, outside any transaction that is rolled back |
| halt | id, EventRef, error, attempts -> halted, or past the event already (R11-2c); the first halt stays; a critical log line names subscription and event |
| halt_process | pm, instance, command or event, error, attempts |
| retry | id -> Repair; the feed resumes within RELEASE_POLL_MS |
| skip | id, event id -> Repair; the worker passes over that event only (R11-2a); critical log line |
| statuses / halted / degraded | ids -> list of SubscriptionStatus; a retrying entry names the oldest failing event, a halted one the event that halted first; degraded = `retrying` with a `since` older than DEGRADED_AFTER_MS |
| halted_processes | managers -> list of HaltedProcess (what is halted: R3-10); /health lists at most HALTED_LIST_CAP per manager, `ops status` all |

### cursor

- **R3-3:** The document of a subscription has no `position` (absent or null) until its first save, while an instance of a
  process manager always has an integer (R3-2).
- **R11-4:** A cursor knows its event store:
  - **R11-4a:** A save writes `position` and `last` in ONE update, guarded by a stored `position` that is lower, null or missing. An event
    without a hash leaves `last` as it is.
  - **R11-4b:** At boot, before any feed runs, and each time a feed opens its stream again, the worker compares: a cursor above the
    head, or an event with the id `last.id` that has another hash or is not there, is Misconfigured with the text `the event store is not
    the one this read store has read`. A PostgreSQL feed also compares its position with the head of every page, since a restore may
    be over between two of them. At boot that is exit 78, later it counts and halts as `read-after`.
  - **R11-4c:** The event of `last` is found by `last.id`, never by `position`: an older release moves `position` alone. A record
    without `last` is compared with the head only, and the next save adds it.
  - **R11-4d:** The README of an app says how to restore: both stores of one moment, or a read store that is older than the event
    store, never one that is newer. It also says how to get out of exit 78 when only the newer read store is left, for example after a
    failover that lost the last events: stop api and worker, empty the read store, start again. Projections are built again from the
    first event. Policies, process managers and outbound handlers begin at the newest event, as on a first start: nothing is sent
    twice, but events they had not handled are passed, and the instances of the managers with their timers are gone.
- **R12-3:** The check of R11-4b reads the cursors first and the head after them. The other way round, a worker that boots beside a busy
  one finds a cursor above its older head and ends with 78.
- **R12-4:** A page of the feed goes only to a subscription that asked for exactly its start position and filter. A cursor never moves over
  an event that was not read for it, also when several subscriptions share one reader.
  The place of an open stream moves only with events that came from that stream, never with a page that was read beside it.

| Function | Contract |
|---|---|
| load | id -> Maybe position |
| resume | id -> position, last, skipped |
| save | id, position, last, the skipped ids it passes; never moves back (R11-4a); every SAVE_EVERY_MS over the gap-free prefix, and once on stop |
| ensure | ids with their start, beginning or end |
| carry_over | old id, new id -> the new id starts at the old cursor |

### subscription

- **R6-4:** A lane never dies silently: whatever a handler throws (in Java any Throwable, in Rust a panic, in Python a
  BaseException except the stop signal, in TypeScript any rejection) is caught and, unless it is transient, counts as a
  failed attempt of that event (halt at 3), and the event is closed in the window as done or halted. An interrupt or stop that is not the app's own
  shutdown is a transient failure of that event, never a silent return.
- **R11-6:** The memory of a worker does not grow with the number of events it has read: nothing that lives as long as the feed (a
  promise, a future, a listener, a list) keeps an event or its result.
- **R11-10:** The failure of a read after N ends when an event after N arrives, when a PostgreSQL page was read and decoded whole, or when
  a stream has stayed open for STALL_MS. A stream that opens and then fails goes on counting, with the same `since` and a growing
  pause.
- **R11-12:** A worker that is told to stop reads no further, starts no event, timer or command and tries nothing again. What runs may finish
  up to STOP_DEADLINE_MS, then every cursor is saved over its gap-free prefix and the stores are closed. A real failure in that time
  still counts.
- **R11-14:** Several workers on one store are correct: a row, a command and a timer take effect once. Every outbound call may be made
  once per worker, with the same Idempotency-Key, so the README recommends one worker.
- **R11-15:** IN_FLIGHT bounds the keys that are in work at once. An event that waits for the one before it in its lane counts for
  the window only, so one blocked key does not stop the feed before the window is full.
- **R11-16:** The window of a feed starts with its oldest open event. The feed takes in no further event while WINDOW events lie behind
  that one, or while the payloads in the window add up to WINDOW_BYTES or more. It looks before it takes one in, so the last one may go
  over the limit, and an event of any size gets past. Handled events behind the open one count, and so does the open one; events of a
  type the subscription does not handle count no bytes. The size is the one of the text the store sent, and the envelope may count too.

| Function | Contract |
|---|---|
| run | Subscription -> never returns before a stop; IN_FLIGHT keys at once, a window of WINDOW events or WINDOW_BYTES (R11-16); an event of an unhandled type is passed over (debug log), one of a handled type that does not decode counts |
| reached | id -> Maybe position: this process has handled the feed up to here without a gap (R11-1) |
| stop | -> when all feeds have ended (R11-12) |
| Window.admit / Window.done | Service: position, hash -> Ticket / Ticket -> Maybe new savable position |
| Lanes.queue | Service: key, task; FIFO per key |

- **R8-15:** A feed that stands still is not `running`: an event that was started STANDSTILL_MS ago and has no answer yet shows as
  `retrying` with the error `no progress for 30 s`, `attempts` 0 and the time of its start as `since`, until it passes or fails.
  - Nothing is counted, halted or started a second time, and an event that already shows a failure keeps it.
  - The check runs apart from the work it watches: it needs no lane, thread or lock that the event may hold.
  - It covers an event in work. A worker that is dead or frozen is seen by its heartbeat, and nobody compares cursors with the
    head: a feed that takes only its own event types stays behind without a fault.
  - An outbound call may take longer by its own `retry`. It shows the same way, since it has no answer either.
- **R8-5:** Background work that nobody waits for (a timer that wakes a lane, a sweep, a refresh) has its own error handler: the
  failure is logged and the work is tried again, and it never ends the process.

### reaction

- **R9-3:** Every event in the `handles` of a policy sends every command in its `emits`, one after the other in that order, each with
  the causation id of its index; a domain refusal does not stop the next command, any other failure fails the event, and on the
  retry the commands that took effect do nothing (0005).
- **R10-7:** The index of R9-3 is part of the identity of a command, so commands are only added at the end of `emits`; a command that
  was refused left no trace, and it is judged again when its event is handled again.
- **R10-4:** SUBJECT_NOT_PRISTINE for a create of a policy or a process manager is a refusal like the others: one warning, and the next
  command goes on. A repeat of its own write is recognised first (R9-16) and is no refusal.
- **R9-17:** A policy handles the events of one target in store order: the lane key is the identity its commands act on, the source
  subject when every command mints its target, and one key for the whole policy when one event acts on several aggregates.
- **R9-18:** A field of the command that nothing gives is left out, so the default of its schema applies; no type has a filler
  value. With a mapping only the mapping gives fields, without one only the convention of names (0005): they are never mixed, so
  an identity that the mapping omits is minted, also when the event has a field of that name.
- **R9-4:** A constraint of a policy or an event handler that is not true for the event (null is not true) ends the reaction: no
  command, no call, the event is done and is never looked at again, and one info line names the event and the first such
  constraint (0002).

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
- **R11-9:** An event whose correlation field is absent, null or an empty text belongs to no instance: it is passed over with one
  warning, and nothing counts or halts. 0006 E1 demands the field in every handled event, so only an older event can be one. An
  instance with the key `""` that an older release made stays as it is.
- **R11-13:** An instance whose stored `position` is -1 has applied no event and takes only a `startsWhen` event, like a retired one. A record
  whose `position` is missing or null is one of an older release: it is live and takes every event of its manager. A timer step
  never writes `position`: with -1 in it, such a record would look as if it had never started.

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
  - **R6-2f:** In both guards a `position` that is missing or null compares as -1, so every event is newer and a timer step finds its record.
    This is about the comparison only: whether the record has started is R11-13.
- **R5-1:** Marking a command as sent is one atomic update that takes it out of the outbox by its id and clears `failures`, and
  writes nothing else.

Failures:

- **R6-6:** Whatever an event step, a timer step or a send throws counts, unless it is transient, on that instance (a step in
  `stepFailures`, a send in `failures`), and three of one step or one command halt the instance, never the subscription.
  Reading the record and the commit belong to the step, so a commit that the read store refuses counts on the instance too.
  Only when the read store also refuses the count itself does the failure go to the subscription. Only a stop signal passes
  uncounted to the lane, which ends on the app's own shutdown and retries a stray one as transient (R6-4).
- **R3-12:** Each step has its own count: a failure of another step than `failingStep` starts again at 1, a step that goes
  through clears its own count, and DETERMINISTIC_ATTEMPTS failures of ONE step halt the instance. The count of the head
  command, `failures`, is separate, and no step changes it.

Timers:

- **R11-1:** A timer fires only when its manager has applied every event that was stored when the timer came due:
  - **R11-1a:** A tick that finds a due timer reads the time and then the newest position of the manager's own feed (`newest`), once for all
    instances. This mark stays until the feed of this worker has passed it without a gap (`reached`); then every timer that was due at
    the time of the mark may fire. A mark that moves on with the newest event would never be reached under steady traffic.
  - **R11-1b:** An instance whose inbox is not empty (`parked`) fires nothing, and the commit of a timer step is guarded by it too.
  - **R11-1c:** A timer fires only from a feed whose state is `running`. While the feed is `retrying`, halted or behind, or the event store is
    away, no timer of the manager fires; commands and inboxes go on.
  - **R11-1d:** When `newest` is below what the feed has reached, the event store went back to an older state (R11-4): no mark is set and
    nothing fires. `reached` is read BEFORE `newest`, or an event that is stored and handled between the two reads looks like a restore.
- **R11-3:** The arming id of a timer is the UUIDv5 (namespace as in `minted_id`) of `<manager>:<instance>:<timer>:<trigger>`, where the
  trigger is the position of the event as text, or the arming id of the firing that armed it, and never a time. A replay of the read store
  arms with the same ids, so the event store recognises the commands of a firing it has seen. An arming id that an older release drew
  at random stays valid until it fires.
- **R8-4:** A wait for a due timer is at most MAX_WAKE_MS, then the due time is read again. Timers of a runtime with 32-bit
  milliseconds fire at once when the wait is longer than 24.8 days.
- **R7-9:** A full page of instances that wait for a resend does not hide the due ones behind it.
- **R7-16:** A timer that is set again with a null date is not armed, its stored arming is cancelled, and the app logs the
  warning (0006 §7).

- **R10-24:** A rule, an `endsWhen` condition or a timer's `at` that reads a state property which no reaction sets and which has no
  default is an error (0006 E10), as it would be null for ever.
- **R10-21:** The state value of a timer's `at` is read like R10-10, whatever form an old event stored it in, and a day is its midnight
  in UTC; a text that is neither is null, so R7-16 applies and nothing halts.

| Function | Contract |
|---|---|
| key | event -> Maybe instance key (correlation field, R11-9) |
| on_event / on_timer | pure: state, event or timer -> state, commands, timers |
| outbox_id | manager, instance, trigger, index -> "<manager>:<instance>:<trigger>:<index>"; the trigger is the position of the event or the arming id of the timer |
| arming_id | manager, instance, timer, trigger -> the UUIDv5 of R11-3 |
| handle | feed event -> applied, or parked when halted; a failure on the first event creates the record |
| commit | instance, step -> written or missed |
| dispatch | owed command -> send; after the n-th unsuccessful send the next one waits `delay(n)`, lost races included (they never count); MAX_DISPATCHES instances at once per worker, each sends its commands in order; the answers as in section 2 |
| tick | every TICK_MS: due timers (R11-1), owed outboxes and repaired inboxes |
| park | event of a halted instance -> the inbox of section 7, durable |
| retry_instance / skip_instance / halted_instances | as the repair of the registry, per instance; the inbox is drained in order; a repair clears the halt, `stepFailures` and `failingStep` |

### rows

- **R5-2:** Every generated app sets the MongoDB pool and time bounds of section 4 itself and never takes a driver default. A
  driver without one of them uses its nearest bound (for example an idle time for the life time); where it has none, the README
  of the generator says so and its test asserts the other bounds.
- **R11-31:** A call that finds no server of the read store within READ_STORE_DEADLINE_MS fails as transient, so a query answers 503
  STORE_UNAVAILABLE in that time. No driver default waits longer.
- **R7-6:** A deleted row stays deleted when an older event of it is handled again: the position of the delete is kept outside
  the row, with the id, the time of the delete and no data. An older insert that finds such a newer delete also removes a row
  that is still there.
- **R8-10:** The worker forgets a delete that is older than DELETED_KEEP_MS and below the stored cursor of its subscription; it
  looks once every DELETED_SWEEP_MS. Below the cursor no event is delivered again.
- **R7-7:** At boot, rows of an older release get their missing search words, sort copies and indexes; a second boot changes
  nothing.
- **R8-2:** How rows of an older release are upgraded:
  - **R8-2a:** A stored mark per collection names the definition of the derived fields (search words, sort copies). Where it
    matches, boot reads no row. The definition changes with the search settings, the sort orders and the code that derives them.
  - **R8-2b:** Where it does not, the worker upgrades in batches of UPGRADE_BATCH in `_id` order, before its projections start. It
    stores after each batch how far it is, goes on there after a restart or a lost connection, and logs the progress. The mark
    is written last.
  - **R8-2c:** Each write is guarded by the `_position` the row had when it was read, so two workers, or an older one that still
    runs, may write at the same time.
  - **R8-2d:** Until every mark is there, the api answers 503 STARTING on every route but `/health` and `/health/subscriptions`.
    Both roles make the indexes; only the worker changes rows.
    An older worker that still writes after the mark leaves rows of its own definition, so stop it before the new one starts.
- **R12-2:** A batch of the upgrade is written in requests that the read store takes (16 MB), however large its rows are.
  The worker derives and writes one request after the other and never holds the derived fields of a whole batch of large rows.

| Function | Contract |
|---|---|
| upsert / update / delete | key, row or fields, position -> written only over an absent or older `_position` |
| find | key -> Maybe row (fields that start with `_` are stripped) |
| page | filter, sort, limit, offset -> {items, total} of ONE moment (R11-25) |
| distinct / candidates | field, filter -> values (facets) / words, filter -> rows |
| ensure_indexes | -> indexes; a conflicting index is Misconfigured at boot (exit 78) |

### query

- **R3-7:** A refused query parameter is 400 `{error: "INVALID_INPUT", message, details: {errorCode, query, parameter}}` with
  INVALID_PARAMETER or UNKNOWN_PARAMETER as `errorCode` ([0008](../proposals/0008-query-parameters.md)).
- **R7-5:** Synonyms also apply to a word whose verb prefix was cut, with half its points like the cut word
  ([0009](../proposals/0009-search-index.md) §1). A row that was removed or no longer matches when the page is read leaves
  the page with its hit, while total and facets stay as scored.
- **R9-11:** The `enum`, `minimum`, `maximum`, `maxLength` and `format` of the `items` of a list parameter are checked for every value of the list (0008 §5).
- **R10-23:** Every name in a query string is compared as plain text with the parameters of the query, so `__proto__`, `branch[]`
  and `branch[$ne]` are unknown parameters; no framework turns a name into a list, an object or a property first.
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

- **R8-13:** Every page of a query answers, however deep it is: ranked rows are never collected into one document of the read
  store, which holds 16 MB.
- **R12-1:** A row without a point (one of its two geo fields is missing or null) is in the answer and in `total`. By `distance` it comes
  after all rows with a point, and its hit has no `distance` ([0009](../proposals/0009-search-index.md) §6).
- **R11-25:** Every page of a query answers, however large its rows are, and its items and total are of one moment. The rows come
  through a cursor, never as one document. How the read does that is free.
- **R11-26:** The words of all rows are read through a cursor and in steps that fit into the time of one read, never as one answer
  such as `distinct`: a search index with more than 16 MB of words starts and answers.

### boundary

- **R9-5:** A command bound to a boundary writes one new stream `/<context>/<minted id>` with event types
  `<domain>.<context>.<event>`, answers `{id}`, and always checks the instance of its own boundary, beside every boundary that
  consults its events (0007 §8).
- **R9-19:** In a check, a `static` key has its fixed text whoever writes, and a `generated` key is the minted id of the stream.
- **R10-11:** A write that lost a race on a boundary is decided again, BOUNDARY_ATTEMPTS times in all and not after WRITE_DEADLINE_MS,
  each time after a random part of a pause of BOUNDARY_PAUSE_MS that doubles up to BOUNDARY_MAX_PAUSE_MS; then CONCURRENT_WRITE with
  the number of the lost writes.
- **R10-12:** One try of a command reads the head once and all instances it touches with one query, and appends with one precondition
  over all of them, however many boundaries judge it (0007 §5).
- **R10-15:** A key is data in every store query, whatever characters it has: quotes, backslashes, line breaks and control characters
  find exactly the events with this text, on both targets.

| Function | Contract |
|---|---|
| guard | every touched instance at once (R10-12) -> one precondition for the append |
| plan / check / refuse | the check runs as a precondition of the store (ESDB: EventQL; PG: inside the append lock), never in process memory; INVARIANT_VIOLATION |
| key_types | boundary -> type per key, for the arithmetic check on invariants. The type comes from the field of the consulted event that a criteria compares the key with ([0007](../proposals/0007-dynamic-consistency-boundary-semantics.md) §3), and from the payload field of the commands that publish a consulted event or are bound to the boundary; never from `command.aggregate == boundary.name` alone, since a boundary is named for itself. The check 0007 E6 looks only at commands bound to the boundary |

### external

- **R4-4:** An outbound call is delivered only when a 2xx answer arrived whole. After the status line, an answer that is cut off or
  reset fails the attempt, and when the attempts run out the failure counts, except for the statuses of R11-7. A call without any answer
  (refused, timeout, a name that does not resolve, or a connection that breaks before the status line) is transient. Every retry
  has the SAME Idempotency-Key.
- **R11-7:** An answer 429, 502, 503 or 504 of an outbound call is transient like no answer, whole or cut off: the receiver is overloaded or
  being deployed. Every other answer without 2xx counts, 500 and 3xx too, and one counting answer makes the whole call
  count. Of the rounds of a handler the last one decides.
- **R10-5:** An outbound call never follows a redirect: a 3xx is an answer without 2xx, so it counts, and no other address gets
  the body, the credential or the key.
- **R10-6:** The error text of a failed call is `<system>.<capability> <METHOD> <path as in the wiring file>: <reason>`, in the status,
  the halt and every log line, after a prefix of the generator's own if it has one. The reason is `HTTP <status>` for a whole answer without 2xx, `broken-answer` for one that was cut
  off, else `refused`, `timeout`, `dns`, `tls` or `reset`, which also stands for every other break. Never in it: the text of the
  HTTP client, a filled path, a query.
- **R11-24:** An outbound call whose credential variable, or whose base URL variable without a literal address, is unset or empty is not
  sent. It fails with the reason `<VARIABLE> is not set` of R10-6, and that counts.
- **R10-8:** The command of an inbound route with `idempotent: true` has the causation id `inbound:<fingerprint>`, and a minted id
  comes from it, so the event store recognises a repeat that the read store does not know yet: two calls at the same time, or a
  crash between the event and the note. The repeat answers like the first call.
- **R7-11:** A handler whose call has no wiring fails with the stub's error, which counts, so the handler halts after
  DETERMINISTIC_ATTEMPTS and names system and capability. An inbound body that is not JSON has the inner code INVALID_BODY as
  for a command, an inbound route onto a mutate answers `{id}` like the command route, and the keys of the outbound log lines
  are free ([0010](../proposals/0010-external-systems.md)).

- **R9-9:** A hole in the path of an outbound call takes one percent-encoded value; null, an empty text, `.` and `..` fail the
  attempt before anything is sent, and that counts (0010 §2).
- **R9-20:** The log line of an outbound attempt has the status and never a request body, a credential or the body of the answer;
  with `response: { log: true }` it has the answer cut to LOGGED_ANSWER_CHARS.

| Function | Contract |
|---|---|
| send | request -> answer; `retry.times` requests, backoffMs x attempt apart, OUTBOUND_TIMEOUT_MS each; what counts and what is transient: R4-4 |
| run_effects | HANDLER_ROUNDS rounds, HANDLER_ROUND_PAUSE_MS apart; Idempotency-Key = causation id |
| signature_ok / fingerprint / seen / remember | HMAC check of a webhook (401 UNAUTHORIZED); repeated calls are known by their fingerprint in the read store |

### app

- **R7-10:** On a first start the api accepts no command before the worker has stored the start positions of its subscriptions,
  and a starting worker removes the heartbeat of the one before it, before it probes its stores.
- **R9-8:** `GET /health/ready` answers 200 `{"ready": true}` once the rows are upgraded and the start positions are stored, until
  then 503 STARTING with `Retry-After: 1`, with `DEV_CONSOLE` on or off.
- **R11-22:** On SIGTERM the api takes no new connection or request, finishes the requests it has for up to STOP_DEADLINE_MS, then closes
  its stores and exits 0. A command whose events are stored is answered. `compose.yaml` gives api and worker a `stop_grace_period` of 15 s:
  with the 10 s of Docker a process whose store is silent is killed while it closes.
- **R11-27:** A failure at boot that is neither transient nor misconfigured counts, and the third one of a step ends the process with
  exit 1 and its cause in the log. Every step of the boot that talks to a store runs under this rule and waits out an outage, the one that
  stores the start positions too.
- **R11-28:** The worker writes its heartbeat into the read store too, every WORKER_BEAT_EVERY_MS, by the clock of the read store.
  When the newest one is older than WORKER_BEAT_STALE_MS, /health and `ops status` show `status.worker` DEGRADED and the entry
  `{id: "worker", since: <the last heartbeat>, error: "no heartbeat for 60 s"}` first in `degraded`. Without any heartbeat the start of the asked
  process counts. The status of the answer stays 200. Both heartbeats, the file and the time, begin once the stores have answered the
  probe, before the upgrade of rows: a long upgrade does not look like a dead worker.
- **R11-29:** A worker whose loop stands still for HEARTBEAT_STALE_MS ends itself with the cause in the log and an exit code that is
  not 0: 1, or 137 where a runtime can end a blocked process only by a signal. Something beside the loop watches it. A process that the
  machine or a debugger paused is not ended for the pause. A healthcheck alone changes nothing: compose restarts only a
  process that ended.
- **R11-30:** Where a part of the process that serves requests or works (an HTTP thread, a feed, the process engine) ends or cannot
  start, the process logs the cause and exits 1. It never goes on with fewer parts.
- **R9-10:** The catalog has the shape of 1003 §2: the search part of a query, `identity` for the row key only, and as `listPath`
  the first list query that needs no parameter.

| Function | Contract |
|---|---|
| main | APP_ROLE api / worker / all; unset or other -> exit 64 |
| probe_stores | event store, then read store (listCollections on the app database), with the real login; a configuration error -> exit 78 |
| health | every read at once, each under HEALTH_READ_DEADLINE_MS; the read store probe is listCollections; the body is 1002 §3 |
| health_subscriptions | the same deadline, else 503 STORE_UNAVAILABLE |
| ops_status / ops_retry / ops_skip / ops_retry_instance / ops_skip_instance | one JSON document on stdout, exit codes of section 4; `--alive` exits 0 while the heartbeat is fresh |
| heartbeat | Service: a file touched every HEARTBEAT_EVERY_MS and a time in the read store (R11-28); a dead feed task stops both and exits 1; a loop that stands still ends the process (R11-29) |

### telemetry

- **R3-5:** An app emits exactly the spans and metrics of [section 10](#10-telemetry-names), over OTLP and only when
  `OTEL_EXPORTER_OTLP_ENDPOINT` is set.
- **R11-32:** The span of a request has the path and never the query string, in no attribute: a search holds what a person typed.

### compose

- **R7-12:** The app starts after its stores are healthy (`service_healthy`), PostgreSQL counts as healthy on TCP and not on the
  socket of its first start, store data is on named volumes, and one token is the same in store, app and healthcheck; the local one
  has at least 32 characters.
- **R10-18:** `compose.yaml` has no `DEV_CONSOLE`; `compose.override.yaml` sets it to `true` for the api. `docker compose` reads both
  files unless a file is named, so a runner that names files names both.
- **R11-23:** `compose.yaml` can be deployed as it is:
  - **R11-23a:** It publishes the port of the api and no other, and it has no password or token.
  - **R11-23b:** Without the variable of a secret compose refuses to start and names the variable. With an empty one the stack does not work
    by accident: EventSourcingDB does not start, and an app with PostgreSQL exits 78 on a login without a password, since PostgreSQL itself
    starts on a volume that has one already.
  - **R11-23c:** `compose.override.yaml` has the local secrets and publishes the stores and the api on 127.0.0.1 only, so `docker compose
    up` in a fresh checkout works with no variable.
  - **R11-23d:** MongoDB has no login and can be reached inside the compose network only. The README of the app says so.

  `${NAME:?text}` cannot do both: compose fills in the variables of each file before it merges them, so it also stops the local
  stack. A compose secret with `environment: NAME`, which the override file replaces, is asked for after the merge.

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
- **R10-20:** Two values of one kind compare the same on every target:
  - **R10-20a:** Values of the type date-time compare as instants, in all six comparisons and in `in`, so `10:00Z` equals
    `11:00+01:00`. A text that is no date-time is null there. The type comes from `format: date-time` or from an expression that
    gives one.
  - **R10-20b:** Texts are ordered by code points, not by UTF-16 units: U+FF5E comes before an emoji.
  - **R10-20c:** Two objects are equal when they have the same keys with equal values, in any order; a store may reorder keys.

### generator

- **R7-1:** The annotation `esdm-extensions.io/lifecycle` on a command says whether it is a `create`, a `mutate` or a `delete`
  (another value is refused at generation); without it the first word of its name decides, by the table below.
- **R7-2:** The event source without configuration is `https://esdm-extensions.io/<domain>`.
- **R6-5:** Every generated app names its generator version and its blueprint version in `modules.json` (`generatorVersion`,
  `blueprint`; both required, `X.Y.z` with the same major.minor, 1001 §5.1).
- **R9-6:** Every free-standing event with the lifecycle `create` inserts a row of its own in each read model that projects it, also
  when it is not the anchor (below).
- **R9-14:** Nothing in a model, a wiring file or the config is dropped in silence: it is compiled, refused with an error, or named in
  a warning; the code, the severity and the form of the line are the same in every generator (0002, *Codes*), all checks run
  before the first error stops the generation, and `--strict` makes every warning an error.
- **R10-13:** Names that end up in one place are there once: an aggregate name in the whole model, because event types and subjects
  carry no context, and likewise a read model, a boundary, the type of an event, and a context beside an aggregate (0007 E10).
- **R10-14:** Where a value goes from one schema to another without a conversion (command or state to event, event to state and
  to the column of a read model, command to boundary key to event), the types must fit, at every depth; a number may go to an
  integer, and the check is the one of 0005 E3.
- **R13-1:** The models are checked with ESDM 0.15.0. The rejection of a scenario names an invariant of its aggregate
  (`then.rejection.invariant`; the `reason` of an older model is still read), and a prose invariant that a rejection names is no
  warning ([0002](../proposals/0002-feel-rule-expressions.md) W1).
- **R10-17:** Two documents of one kind and name in one scope are an error of their own that names the document.
- **R10-19:** The generator keeps a list of the files it wrote, `.generated-files` in the output folder, and removes a file of the last
  list that it does not write any more; it never touches a file outside the list.
- **R7-13:** `targets --json` lists every target with exactly name, description and slug.
- **R7-19:** The slug of a target names its generator and its event store, `<generator>-<store>`, with the short store name of
  the table below; no slug leaves the store out, so one slug means one stack in the bench, C4 and every output folder.

| `eventStore` in modules.json | Short name in the slug |
|---|---|
| eventsourcingdb | esdb |
| postgresql | postgres |

A new store adds a row here first. The generator part is the generator's family name: nimbus, symfony, python, opencqrs, rust,
golang, csharp.

| Lifecycle | First word of the command's name, split at `-` or `_` |
|---|---|
| create | add, create, register, open, start, new, init, submit, draft, place, raise, issue, request, list |
| delete | delete, remove, archive, close, cancel, discard, withdraw |
| mutate | any other |

An event has the lifecycle of the command that publishes it; the annotation on the event itself wins. Of several events of one
command, the first has the lifecycle `create` and the last has `delete`, the others are `mutate`. Two commands of the aggregate that
give one event two lifecycles are an error. A free-standing event (0007 §8) is a `create`. A read model inserts on
its anchor event: the first create it lists, or, when it lists none, the first event. It removes the row on the event of a
delete, and updates on every other event. A delete event that is the anchor inserts.

The row key is the first property of the read model's schema. An event addresses its row by its field of that name, else by the
identity of its aggregate.

**Codes of the checks.** Each proposal has the table of its own. The code `core` is for what core ESDM owns:

| `core`, an error each |
|---|
| a query of a read model that does not exist |
| a projection of an event that does not exist, or that has no field of the row key while the rows are keyed by one |
| a command of an unknown aggregate, or that publishes nothing or an event its aggregate does not have |
| a required event field without a default that neither the command nor, for a change, the state gives |
| two commands of one name in a bounded context |
| a command that changes or deletes and has no identity field |
| an event that two commands publish with two lifecycles and that has no annotation of its own |
| a scenario with an unknown command, or with an expected event its command does not publish |
| the same aggregate, read model or boundary name in two contexts, or two events with one type (R10-13) |
| the same document twice (R10-17) |
| a field whose type does not fit the one it goes to: command or state to event, event to state or to a column (R10-14) |
| a value word of a command with a value it cannot have (`minLength: -1`, an empty `enum`, `multipleOf: 0`), or a `default` that breaks its own schema (R10-3) |

Also `core` errors: a YAML document of the model, the wiring or `esdmgen.yaml` that cannot be parsed or is no mapping (the line names
the file; an empty document is skipped), a model with no `domain` or with two, a lifecycle annotation with another value than
`create`, `mutate` and `delete`, a YAML merge key (`<<`), and a `wiring` folder that does not exist. A day without quotes
(`2026-01-01`) is a text (YAML core schema). Three `core` warnings: a feature that belongs to no aggregate, since it becomes no
test, a key of `esdmgen.yaml` that nothing reads, and a word of a command schema that narrows a value and is not in the table of
R10-3 (`pattern`, `oneOf`, another `format`, `additionalProperties: false`, any of them on the identity field): "not checked". The family knows `target`, `model`, `out`, `wiring`, `lint` (`strict`)
and `options` (`appName`, `source`, `namespace`, `basePackage`, `rules` with `lang`, `reactions`); an option that only
another generator uses is no warning.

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
| BOUNDARY_ATTEMPTS | 16 | 0007 §4 |
| BOUNDARY_PAUSE_MS / BOUNDARY_MAX_PAUSE_MS | 25 / 1 000, doubling, a random part of it | 0007 §4 |
| CAUSE_DEPTH | 32 links of a cause chain, the thrown error being the first | |
| UNREADABLE_ERROR | `unreadable error` | |
| IN_FLIGHT | 16 keys per subscription | 1001 M8 |
| WINDOW / WINDOW_BYTES | 1024 events behind the oldest open one / 67 108 864 (64 MiB) of payload as text | |
| STOP_DEADLINE_MS | 8 000 for what runs when the process is told to stop; compose kills after `stop_grace_period: 15s` | |
| SAVE_EVERY_MS | 100 | 1001 M8 |
| STANDSTILL_MS | 30 000 | 1002 §10 |
| RELEASE_POLL_MS | 1 000 | 1002 §13 |
| MAX_BODY_DEPTH | 100 | |
| MAX_BODY_BYTES | 1 048 576 (1 MiB) | |
| MAX_ID_LENGTH | 200 characters | |
| UPGRADE_BATCH | 500 rows | |
| DELETED_KEEP_MS / DELETED_SWEEP_MS | 86 400 000 (1 day) / 3 600 000 (1 hour) | |
| HEARTBEAT_EVERY_MS / HEARTBEAT_STALE_MS | 5 000 / 30 000 | 1001 M16 |
| WORKER_BEAT_EVERY_MS / WORKER_BEAT_STALE_MS | 10 000 / 60 000 | 1002 §3 |
| HEALTH_READ_DEADLINE_MS | 2 000 | 1002 §3 |
| STALL_MS (ESDB) | 10 000 for every call (observe, load, query, head, recent, append, probe): a deadline on the answer, not only a connect timeout; an SDK client without one gets it added | 1002 §10 |
| READ_DEADLINE_MS (PG) | 10 000 for every read (feed page, load, head, boundary query, recent, probe, a page of `ops verify`), the wait for the pool included | 1002 §10 |
| WRITE_DEADLINE_MS | 20 000 for the whole append (wait in the AppendQueue, lock wait, boundary reads, insert) and for schema statements on PostgreSQL; then ReadTimeout, transient, and a command answers 503 STORE_UNAVAILABLE. On both targets the time after which a lost race on a boundary is not tried again | 1002 §10, 0007 §4 |
| PG_CONNECT_TIMEOUT_MS | 5 000 (below READ_DEADLINE_MS, so that 28P01 surfaces) | 1002 §11 |
| FEED_PAGE / FEED_PAGE_BYTES (PG) | 100 / 8 388 608 (8 MiB) of payload as text | 1001 M8 |
| POLL_INTERVAL_MS (PG) | 2 000 | |
| APPEND_BATCH (PG) | 32 per transaction, 1 batch in flight | |
| APPEND_LOCK / SCHEMA_LOCK (PG) | advisory 4711 / 4712 | 1001 §4 |
| SCHEMA_LOCK_TIMEOUT_MS (PG) | 2 000 | |
| IDLE_TRANSACTION_MS (PG) | 5 000 | 1002 §10 |
| VERIFY_PAGE (PG) | 5 000 rows | |
| PG connections | 10 for commands and reads, the one that appends included; 3 for feeds; 1 that listens. An api has the first 10 only, a worker all 14, since its policies and process managers send commands. All threads, isolates and processes of a role share them, and given up ones count (R11-5c) | 1002 §10 |
| `statement_timeout` (PG) | 20 000 (WRITE_DEADLINE_MS) on a connection that appends, 10 000 (READ_DEADLINE_MS) on every other, 0 in the transaction of the schema change (R11-5) | 1002 §10 |
| READ_DATABASE | `app`: the MongoDB database of every row, cursor, status and instance, on both roles (`MONGO_DB: app` in compose), never the name of the app | |
| Mongo pool (R5-2) | `maxPoolSize` 100, wait for a connection (`maxWaitTimeMS`) 5 000, life time of a connection (`maxConnectionLifeTimeMS`) 30 000, `connectTimeoutMS` 10 000, read (`readTimeoutMS`, `socketTimeoutMS`) 10 000 | |
| READ_STORE_DEADLINE_MS | 5 000 to find a server of the read store (`serverSelectionTimeoutMS`) | 1002 §10 |
| COMMIT_RACES (PM) | 16 | |
| TICK_MS (PM) | 250 | |
| MAX_WAKE_MS (PM) | 3 600 000 (1 hour) | |
| MAX_DISPATCHES (PM) | 8 per worker | |
| HALTED_LIST_CAP | 100 per manager on /health | |
| LOGGED_ANSWER_CHARS | 2 000 | 0010 §2 |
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
| 1 | failure: a part that ended or cannot start (R11-30), the third failure of a boot step (R11-27), a loop that stood still (R11-29, also 137) | halted, degraded, a refused repair (NOT_HALTED, WRONG_EVENT), or a broken hash chain (`verify`) |
| 2 | | unknown id (UNKNOWN_SUBSCRIPTION, UNKNOWN_PROCESS, UNKNOWN_INSTANCE) |
| 3 | | store (STORE_UNAVAILABLE, MISCONFIGURED) |
| 64 | bad APP_ROLE | usage: nothing on stdout, the usage on stderr |
| 78 | configuration: what the table under [failure](#failure) calls misconfigured, at boot; never a crash loop | |

## 5. Tricks

All seven have these, in plain code.

- **Group commit (PG).** A drain of the AppendQueue takes up to APPEND_BATCH waiting appends into one transaction and one store
  call, with a result per item (a subtransaction each); the next drain starts when the one before has committed. HTTP workers
  with their own memory hand their appends to the one queue of the process. An ESDB write is atomic and has no result per item,
  so one failed precondition would refuse the whole batch: there each command is one POST.
- **One-call append (PG).** One database function with a version in its name (R8-3) checks preconditions, writes the hash chain and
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
| `position` | integer | position of the last applied event, -1 when none (R3-2); missing or null: a live record of an older release (R11-13, R6-2f) |
| `retired` | bool | true once endsWhen held |
| `retiredAt` | integer or null | position at which the instance retired; events at or below it are passed over |
| `timers` | object: name -> `{armingId: text, due: ISO text}` | armed timers (R11-3) |
| `nextDue` | ISO text or null | earliest `due` of `timers`; the tick reads it |
| `outbox` | list of `{id, command, type, data}` | owed commands in order |
| `halted` | null or `{error, command: {id, type} or null, event: {id, type} or null, attempts, since}` | the halt. `false` and missing are live, like null. The older shapes `true` and a text read as a halt on the head outbox entry with attempts 3 and the error `unknown` or the text |
| `failures` | integer, absent when none | failures of the head outbox command |
| `stepFailures` | integer, absent when none | failures of the step in `failingStep` |
| `failingStep` | text, absent when none | `event:<event id>` or `timer:<name>:<armingId>` |
| `parked` | bool, absent when never parked | true while events wait in the inbox |

Two indexes are required, because the tick reads every TICK_MS: one on `nextDue`, and one that finds the instances with a command in
`outbox`. Every other index, here and on read models, is allowed and never required (0008, 0009).

Inbox `pm_<manager>_inbox`: `{_id: "<instance>:<event id>", instance, position, event}`, drained in `position` order.

There are no other fields: no `key`, `manager`, `pending` or `strikes`, and no `halted: true` with a separate halt record.

## 8. Process manager writes

"Live" is the filter `{halted: {$in: [null, false]}}`, which also matches a missing field; "halted" is
`{halted: {$nin: [null, false]}}`.

| Write | Filter | Update |
|---|---|---|
| event step | `_id`, live, `position` below `event.position` or null or missing; upsert | `$set` state, position, retired, retiredAt, timers, nextDue; `$push` (`$each`) only the new commands of this step onto `outbox`; `$setOnInsert: {halted: null}`, plus `outbox: []` when it pushes nothing |
| timer step | `_id`, live, `position` = the one the step was computed from (when that is -1: -1, null or missing), `timers.<name>.armingId` = the arming it fired, `parked` not true; no upsert | the same fields, without an insert |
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

**Several releases on one store.** A trigger that writes the chain is called `eventstore_hash_chain_v1`, and so is its function.
PostgreSQL fires triggers in the order of their names, so this one fires after the `eventstore_hash_chain` of an older release and
its values win, also when an older release boots again and creates its own. Boot of the newer release drops the older trigger. A
change of the formula gets a new `hash_version` and the next name. Where the append function writes the hash itself, that
function has the versioned name, and boot still drops an older trigger.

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
| `HTTP <METHOD> <path>` | SERVER | HTTP request | `http.method`, `url.path`, `http.target` (the path, R11-32), `correlation_id`, `http.status_code` (set after the answer) | the status is >= 400 or the handler threw |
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
