# ESDM generator family blueprint

Version: **0.6.0**, released on 2026-12-15 (change rule 8; history in [CHANGELOG.md](CHANGELOG.md)). It is built by
esdm-2-nimbus only; the other six generators stay at 0.3.1 (change rules 2 and 8).

The seven generators (esdm-2-nimbus, esdm-2-symfony, esdm-2-python, esdm-2-rust, esdm-2-opencqrs, esdm-2-golang, esdm-2-csharp) emit apps that behave the
same. This document is the language-neutral contract between them: every generator implements each item below with the same
name (in its own casing), fields, inputs, outputs, error codes and constants. It refines the proposals
[1001](../proposals/1001-runtime-module-map.md) (module map) and [1002](../proposals/1002-runtime-contract.md) (runtime
contract); where an item and a proposal differ, the proposal is amended to match.

**How to read it.** Section 3 has one part per module: first its rules, then its functions. A rule starts with its ID
(`R7-6`; `R7-15a` is part (a) of `R7-15`). IDs never change and [tests.md](tests.md) refers to them; their order means
nothing. Exact shapes that several rules share are in the tables of sections 1, 2, 4 and 7 to 11. "Counts" means a failed attempt
that counts towards a halt (1002 §2).

**Rules of 0.4.** The rules with the prefix R15, the rows marked "0.4" in sections 2 and 4 and section 11 belong to
blueprint 0.4. A generator at 0.3 implements none of them; where an R15 rule replaces an older one, the older one still holds
for it.

**Rules of 0.5.** The rules with the prefix R16, the rows marked "0.5" in sections 2 and 4 and section 12 belong to
blueprint 0.5. A generator at 0.4 implements none of them; where an R16 rule replaces or widens an older one, the older one
still holds for it. A rule of 0.5 that says "an app with a runtime part of 0.5" means an app that uses one of the rule groups
of 0.5 other than the SBOM and the production setup, which every app gets as files only (R16-63): an app without such a
part keeps the runtime behaviour of 0.4.

**Rules of 0.6.** The rules with the prefix R17, the rows marked "0.6" in sections 2 and 4 and section 13 belong to
blueprint 0.6. A generator at 0.5 implements none of them. An app whose model uses none of the features of 0.6, generated
without the options `telemetry: signals` and `mcp: true`, is the app of 0.5 (R17-3, R17-139). Every rule of 0.6 that measures
or waits (retry times, token ends, sunsets, job expiry, link codes) reads the app clock of 0.5, which the dev console moves
for every process of the app (see [dev console](#dev-console)). One background job and its download link (R17-108 to
R17-113) serve the export of 0008 and the personal data export of 0019.

| Section                                                                                                                                                                                                      | Holds                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [0](#0-kinds), [1](#1-types), [2](#2-errors)                                                                                                                                                                 | kinds, types, error codes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| [3](#3-modules)                                                                                                                                                                                              | [HTTP](#http), [write](#write), [store](#store), [failure](#failure), [registry](#registry), [cursor](#cursor), [subscription](#subscription), [reaction](#reaction), [process](#process), [rows](#rows), [query](#query), [boundary](#boundary), [external](#external), [app](#app), [telemetry](#telemetry), [compose](#compose), [FEEL](#feel), [generator](#generator); from 0.4 [auth](#auth), [caller](#caller), [access](#access), [sign-in](#sign-in), [data classes](#data-classes), [custom fields](#custom-fields-and-field-types), [files](#files), [flags](#flags), [dev console](#dev-console), [client contract](#client-contract); from 0.5 [rate limits](#rate-limits), [framing](#framing), [challenge](#challenge), [key ring](#key-ring), [audit](#audit), [second factor](#second-factor), [passkeys](#passkeys), [token end](#token-end), [file scan](#file-scan), [security set](#security-set), [production setup](#production-setup); from 0.6 [schedule](#schedule), [mail template](#mail-template), [notifications](#notifications), [mail channel](#mail-channel), [push](#push), [chat](#chat), [hand-offs](#hand-offs), [notification data](#notification-data), [webhooks](#webhooks), [webhook payloads](#webhook-payloads), [signed delivery](#signed-delivery), [webhook contract](#webhook-contract), [stream](#stream), [runtime telemetry](#runtime-telemetry), [model versioning](#model-versioning), [versioned store](#versioned-store), [API versions](#api-versions), [version lock](#version-lock), [background exports](#background-exports), [export](#export), [personal data export](#personal-data-export), [bulk import](#bulk-import), [host platforms](#host-platforms), [custom code stubs](#custom-code-stubs), [MCP server](#mcp-server) |
| [4](#4-constants), [5](#5-tricks), [6](#6-known-limit)                                                                                                                                                       | constants, speed, one known limit                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| [7](#7-process-manager-document), [8](#8-process-manager-writes), [9](#9-hash-chain), [10](#10-telemetry-names), [11](#11-stored-shapes-of-04), [12](#12-stored-shapes-of-05), [13](#13-stored-shapes-of-06) | stored shapes, writes, hash formula, names, the tables of 0.4, 0.5 and 0.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |

## Change rules

These rules keep the seven generators from drifting apart. They apply to every change, whoever makes it.

1. **The blueprint first.** A change to an interface, a runtime rule, a stored field, an error shape or a family constant is
   written here before or together with the code, wherever the change started. A rule is one sentence with a new ID in the
   part of its topic. Its exact details go to the proposal or the table that owns them, its cases to tests.json, the gap it
   closes to the changelog.
2. **All seven, then commit.** A rule goes into every generator, on both of its targets. No generator commits a family change
   while another one still lacks it; the commits land as one wave.

   **Exemption for 0.4 to 0.6.** On 2026-12-07 the owner froze esdm-2-symfony, esdm-2-python, esdm-2-rust, esdm-2-opencqrs,
   esdm-2-golang and esdm-2-csharp at 0.3.1. For 0.4, 0.5 and 0.6 "all seven" in rules 2, 3 and 8 reads "every generator that
   is not frozen", which is esdm-2-nimbus. The frozen generators keep blueprint 0.3.1 in their `modules.json` and get no R15,
   R16 or R17 rule until they are unfrozen; then each one takes up 0.4 to 0.6 as a whole. They read this repository at the tag
   `v0.3.1`.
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
   publishes it. For 0.4 (see the exemption under rule 2) the gate is: every unit, live and vector ID of 0.3.1 and 0.4 in
   esdm-2-nimbus, the black-box checks of esdm-bench on `nimbus-esdb` and `nimbus-postgres`, and the suite of esdm-2-nimbus
   green in `core` and `full`. For 0.5 the gate is the same with every ID of 0.5 added, plus the security test set of
   [1008](../proposals/1008-security-test-set.md) in `generate` mode on both nimbus targets (R16-55). For 0.6 it is the gate of
   0.5 with every ID of 0.6 added and the scenarios of 0.6 beside every earlier scenario, on both nimbus targets.

## 0. Kinds

| Kind     | Meaning                              | TS                             | Python                       | Rust          | Java                     | PHP                  |
|----------|--------------------------------------|--------------------------------|------------------------------|---------------|--------------------------|----------------------|
| Record   | data only                            | readonly type                  | @dataclass(frozen=True)      | struct        | record                   | final readonly class |
| Contract | functions others implement           | interface                      | Protocol                     | trait         | interface                | interface            |
| Service  | state or connections, start/stop     | class                          | class                        | struct + impl | final class              | final class          |
| Choice   | closed set (may carry data per case) | string-literal or tagged union | Enum (or tagged dataclasses) | enum          | enum or sealed interface | enum                 |
| Error    | family error code                    | class extends Error            | exception                    | error enum    | exception                | exception            |
| Maybe    | value or nothing                     | T \| undefined (or null)       | T \| None                    | Option<T>     | Optional<T> / nullable   | ?T                   |

Only Error has inheritance, and only one level of it. A plain function is kind "Fn". A Choice may be split over several types
(for example the failure Kind over a transient flag and a rejected dispatch result) when no single site needs all of its
cases; the behaviour per case stays the same.

## 1. Types

| Type                  | Kind     | Fields                                                                                                                                                                                                                           |
|-----------------------|----------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| StoreEvent            | Record   | id, source, subject, type, data, time, position (int), causationId (Maybe), hash                                                                                                                                                 |
| Precondition          | Choice   | isSubjectPristine(subject) / isSubjectPopulated(subject) / isSubjectOnEventId(subject, id) (ESDB) or isSubjectOnPlayhead (PG) / isEventQlQueryTrue(query)                                                                        |
| FeedItem              | Choice   | connected / {position, hash: Maybe text, event: Maybe<Event>} (event absent = the position moved over events the feed does not take)                                                                                             |
| FailureKind (store)   | Choice   | unreachable, misconfigured, conflict, refused                                                                                                                                                                                    |
| Kind (failure)        | Choice   | transient, refusal, fatal                                                                                                                                                                                                        |
| Outcome<T>            | Choice   | done(value, troubled) / not done (halted)                                                                                                                                                                                        |
| EventRef              | Record   | id, type                                                                                                                                                                                                                         |
| SubscriptionState     | Choice   | running, retrying, halted                                                                                                                                                                                                        |
| SubscriptionDoc       | Record   | _id, position (Maybe int, R3-3), state, event_id and event_type (Maybe text), error, attempts, since, failures (map, [registry](#registry)), last (Maybe, R11-4), skipped (list of event ids, absent when there was none, R11-2) |
| SubscriptionStatus    | Record   | id, state, event, error, attempts, since                                                                                                                                                                                         |
| HaltedProcess         | Record   | id ("pm_<m>_1"), instance, command, error, attempts, since                                                                                                                                                                       |
| Repair                | Choice   | ok(event) / refused(code NOT_HALTED or WRONG_EVENT, message)                                                                                                                                                                     |
| InstanceDoc           | Record   | section 7                                                                                                                                                                                                                        |
| Timer                 | Record   | armingId, due (ISO text); kept in a map by timer name                                                                                                                                                                            |
| Outgoing              | Record   | id (command id), command, type, data                                                                                                                                                                                             |
| ProcessHalt           | Record   | error, command (Maybe EventRef), event (Maybe EventRef), attempts, since (ISO)                                                                                                                                                   |
| Definition (PM)       | Record   | name, correlationField, initial state, steps, timers                                                                                                                                                                             |
| Step                  | Record   | instance, state, commands, timers                                                                                                                                                                                                |
| Ticket                | Record   | position, key                                                                                                                                                                                                                    |
| Subscription          | Contract | id, start, types, keyOf(event), handle(event), decode(item)                                                                                                                                                                      |
| Window                | Service  | admit(position, hash) -> Ticket, done(ticket) -> Maybe savable position; `last`: id and hash of the newest event of the done prefix                                                                                              |
| Lanes                 | Service  | queue(key, task); FIFO per key, IN_FLIGHT keys at once (R11-15)                                                                                                                                                                  |
| RowReader / RowWriter | Contract | find, aggregate, distinct / replaceOne, updateOne, deleteOne, createIndexes                                                                                                                                                      |
| HealthReport          | Record   | status, stores, subscriptions, processes, haltedSubscriptions, haltedProcesses, degraded                                                                                                                                         |
| Role                  | Choice   | api, worker, all                                                                                                                                                                                                                 |
| StoreFailure          | Error    | kind: FailureKind, cause                                                                                                                                                                                                         |
| ReadTimeout           | Error    | (transient)                                                                                                                                                                                                                      |
| Misconfigured         | Error    | store, cause                                                                                                                                                                                                                     |
| QueryRefusal          | Error    | the 400 of R3-7                                                                                                                                                                                                                  |
| CallFailed / NotWired | Error    | outbound: status (Maybe), answered (bool) / a capability without a call, or a missing base URL                                                                                                                                   |

## 2. Errors

Every HTTP error answer is the JSON envelope `{error, message, details: {errorCode, ...}}`, never a framework page or a bare
body. An error that no route answers is 503 when `classify` says transient, else this 500, logged at critical level with
the cause, which never goes into the body:
`{"error": "INTERNAL_SERVER_ERROR", "message": "Internal server error", "details": {"errorCode": "INTERNAL_SERVER_ERROR"}}`.

- **R4-3:** The message of INVALID_ID is "The id may only hold ASCII letters, digits, underscore and hyphen", for an id that is
  only too long "The id may have at most 200 characters".
- **R11-33:** A 503 has a fixed text (`A store gave no answer in time`, or the one of STARTING), and no error answer names a host, a
  port or the text of a driver. Those are in the log.

| Function or case                                                                                                                                                                          | Code                                                                                                      | HTTP       | In a reaction                |
|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|------------|------------------------------|
| subject_not_pristine                                                                                                                                                                      | SUBJECT_NOT_PRISTINE                                                                                      | 409        | final after one send (R10-4) |
| concurrency_conflict                                                                                                                                                                      | CONCURRENCY_CONFLICT                                                                                      | 409        | transient, never counted     |
| concurrent_write                                                                                                                                                                          | CONCURRENT_WRITE                                                                                          | 409        | transient, never counted     |
| illegal_transition                                                                                                                                                                        | ILLEGAL_TRANSITION                                                                                        | 409        | final after one send         |
| guard_violation                                                                                                                                                                           | GUARD_VIOLATION                                                                                           | 409        | final after one send         |
| invariant_violation, of an aggregate (0002)                                                                                                                                               | INVARIANT_VIOLATION, details.command, details.invariant; the message is `<command> breaks <invariant>`    | 409        | final after one send         |
| invariant_violation, of a boundary (0007)                                                                                                                                                 | the same with details.boundary; the message ends with ` of <boundary>`                                    | 409        | final after one send         |
| invalid_id                                                                                                                                                                                | INVALID_ID                                                                                                | 400        | counts                       |
| invalid_input, a command field                                                                                                                                                            | INVALID_INPUT, details.errorCode INVALID_INPUT, details.issues (R4-5)                                     | 400        | counts                       |
| invalid_input, an event payload that breaks its schema                                                                                                                                    | INVALID_INPUT, details.errorCode SCHEMA_MISMATCH                                                          | 400        | counts                       |
| a query parameter (R3-7)                                                                                                                                                                  | INVALID_INPUT, details.errorCode INVALID_PARAMETER or UNKNOWN_PARAMETER, details.query, details.parameter | 400        |                              |
| a body that is empty, encoded, not UTF-8 or not JSON (R4-5, R11-36)                                                                                                                       | INVALID_INPUT, details.errorCode INVALID_BODY                                                             | 400        |                              |
| a body above MAX_BODY_BYTES (R11-20)                                                                                                                                                      | BODY_TOO_LARGE, message `The request body has more than 1048576 bytes`                                    | 413        |                              |
| an event that the event store refuses for its size (R11-20)                                                                                                                               | BODY_TOO_LARGE, message `An event of this command is larger than the event store accepts`                 | 413        | counts                       |
| a webhook signature                                                                                                                                                                       | UNAUTHORIZED                                                                                              | 401        |                              |
| a path the app does not have (R10-16)                                                                                                                                                     | NOT_FOUND, message `There is nothing at this path`                                                        | 404        |                              |
| the health deadline, or a transient error no route answers                                                                                                                                | SERVICE_UNAVAILABLE, details.errorCode STORE_UNAVAILABLE                                                  | 503        |                              |
| a command before the subscriptions have their start positions (R7-10), or any request before the rows are upgraded (R8-2), and `/health/ready` in that time (R9-8), with `Retry-After: 1` | SERVICE_UNAVAILABLE, details.errorCode STARTING                                                           | 503        |                              |
| any other error no route answers                                                                                                                                                          | INTERNAL_SERVER_ERROR                                                                                     | 500        |                              |
| an exception of the framework without a code                                                                                                                                              | details.errorCode = the name of the error                                                                 | its status |                              |

**From 0.4.** The refusals of the R15 rules, in the same envelope. In a reaction (a command sent by a policy or a
process manager) 401 and 403 cannot happen (no token, R15-9), 501 is a skip that is final and never counts (0002 flags), and
400 counts as above.

| Case                                                                          | error                  | details.errorCode, other details                                     | HTTP |
|-------------------------------------------------------------------------------|------------------------|----------------------------------------------------------------------|------|
| no token on a gated door                                                      | UNAUTHORIZED           | TOKEN_MISSING                                                        | 401  |
| a token that fails a check (signature, `exp`, `nbf`, `iss`, `aud`, algorithm) | UNAUTHORIZED           | TOKEN_INVALID (no reason in the body, the reason in the log)         | 401  |
| an acting token without an open session                                       | UNAUTHORIZED           | ACTING_SESSION_CLOSED                                                | 401  |
| a wrong password or an unknown name                                           | UNAUTHORIZED           | SIGN_IN_FAILED                                                       | 401  |
| a used, expired or unknown refresh, reset or confirmation token               | UNAUTHORIZED           | TOKEN_INVALID                                                        | 401  |
| the caller passes neither the actor list nor a custom role                    | FORBIDDEN              | FORBIDDEN, details.door, details.actors                              | 403  |
| an access rule is false                                                       | FORBIDDEN              | ACCESS_DENIED, details.door                                          | 403  |
| a file read by a caller who may not see the file (R15-50)                     | FORBIDDEN              | ACCESS_DENIED, details.door `files`                                  | 403  |
| an acting token on a door that refuses it                                     | FORBIDDEN              | ACTING_AS_REFUSED, details.door                                      | 403  |
| an unconfirmed account on a door that needs it                                | FORBIDDEN              | NOT_CONFIRMED, details.door                                          | 403  |
| a role that opens more than its grantor may                                   | FORBIDDEN              | ROLE_ABOVE_GRANTOR, details.doors                                    | 403  |
| a typed or custom field that fails a check                                    | INVALID_INPUT          | INVALID_INPUT, details.issues with `path`, `rule`, `limit` (0017 §2) | 400  |
| a query parameter on an unknown or closed custom field                        | INVALID_INPUT          | INVALID_PARAMETER, details.query, details.parameter                  | 400  |
| a text part in an upload field                                                | INVALID_INPUT          | INVALID_INPUT, issue rule `upload`                                   | 400  |
| a taken sign-in name                                                          | CONFLICT               | NAME_TAKEN                                                           | 409  |
| a 51st custom field definition                                                | CONFLICT               | LIMIT_REACHED                                                        | 409  |
| removing a named type a field still uses                                      | CONFLICT               | TYPE_IN_USE                                                          | 409  |
| a tenant type named like a model type                                         | CONFLICT               | NAME_TAKEN                                                           | 409  |
| an upload above its limit                                                     | BODY_TOO_LARGE         | FILE_TOO_LARGE, details.field, details.limit                         | 413  |
| an upload of the wrong kind                                                   | UNSUPPORTED_MEDIA_TYPE | FILE_KIND, details.field, details.found                              | 415  |
| the sixth failed sign-in in the window                                        | TOO_MANY_REQUESTS      | TOO_MANY_ATTEMPTS, header `Retry-After`                              | 429  |
| personal writes above PERSONAL_WRITES_PER_MIN for one data subject (R15-74)   | TOO_MANY_REQUESTS      | PERSONAL_WRITE_LIMIT, header `Retry-After`                           | 429  |
| more Argon2id runs in flight than ARGON2_MAX_INFLIGHT after the wait (R15-73) | SERVICE_UNAVAILABLE    | BUSY, header `Retry-After`                                           | 503  |
| a door switched off by a flag                                                 | NOT_IMPLEMENTED        | FLAG_OFF, details.door, details.needs                                | 501  |
| a role change that the read model did not apply in time                       | SERVICE_UNAVAILABLE    | STORE_UNAVAILABLE                                                    | 503  |
| a flag-gated door before the first read of the `url` flag source              | SERVICE_UNAVAILABLE    | STARTING                                                             | 503  |
| a request body that does not arrive in time (R15-78)                          | REQUEST_TIMEOUT        | REQUEST_TIMEOUT                                                      | 408  |

**From 0.5.** The refusals of the R16 rules, in the same envelope. In a reaction (a command sent by a policy, a process
manager or a timer) 428, 429 and the factor 401 cannot happen: a reaction is never limited, challenged or checked for a
factor (R16-10, R16-17, R16-35). 422 FILE_INFECTED cannot happen either, since a reaction carries no files (R15-49).

| Case                                                                                                                               | error                 | details.errorCode, other details                                             | HTTP |
|------------------------------------------------------------------------------------------------------------------------------------|-----------------------|------------------------------------------------------------------------------|------|
| an empty rate bucket (R16-11)                                                                                                      | TOO_MANY_REQUESTS     | RATE_LIMITED, details.door, details.retryAfter (s); header `Retry-After`     | 429  |
| a challenge door without `X-Challenge`, or one that does not decode (R16-17)                                                       | PRECONDITION_REQUIRED | CHALLENGE_REQUIRED, details.door                                             | 428  |
| a challenge with a bad signature, another door, expired, wrong or used (R16-17)                                                    | FORBIDDEN             | CHALLENGE_FAILED, details.door                                               | 403  |
| the used-challenge map of the process is full (R16-18)                                                                             | SERVICE_UNAVAILABLE   | BUSY, header `Retry-After: 1`                                                | 503  |
| `GET /challenge` for a door that takes no challenge (R16-16)                                                                       | INVALID_INPUT         | INVALID_PARAMETER, details.parameter `door`                                  | 400  |
| a `needs-factor` door, or an enrollment of R16-42, with a token that shows no factor (R16-35)                                      | UNAUTHORIZED          | FACTOR_REQUIRED, details.door; header `WWW-Authenticate` (RFC 9470)          | 401  |
| a right password of an account with TOTP on (R16-39)                                                                               | UNAUTHORIZED          | FACTOR_REQUIRED, details.challenge, details.methods                          | 401  |
| a wrong code, an unknown or used factor challenge, a failed passkey sign-in                                                        | UNAUTHORIZED          | SIGN_IN_FAILED                                                               | 401  |
| a wrong code on TOTP confirm, remove or recovery renew (R16-37, R16-40)                                                            | INVALID_INPUT         | INVALID_INPUT, issue rule `code`                                             | 400  |
| a failed passkey registration (R16-43)                                                                                             | INVALID_INPUT         | INVALID_INPUT, issue rule `passkey`                                          | 400  |
| an empty `reason` of a lock door (R16-45)                                                                                          | INVALID_INPUT         | INVALID_INPUT, issue rule `minLength`                                        | 400  |
| TOTP start while TOTP is on                                                                                                        | CONFLICT              | FACTOR_ON                                                                    | 409  |
| TOTP confirm without a start, remove or renew while TOTP is off                                                                    | CONFLICT              | FACTOR_OFF                                                                   | 409  |
| `lock-account` or `unlock-account` for an unknown account or one of another tenant                                                 | FORBIDDEN             | ACCESS_DENIED, details.door `lock-account` or `unlock-account`               | 403  |
| an audit door whose actor list or access rule refuses, or a record without events (R16-29, R16-31)                                 | FORBIDDEN             | ACCESS_DENIED, details.door `audit` or `audit-callers`                       | 403  |
| the caller audit door with an acting token, open or closed (R16-31)                                                                | FORBIDDEN             | ACTING_AS_REFUSED, details.door `audit-callers`                              | 403  |
| a bad audit parameter (R16-29)                                                                                                     | INVALID_INPUT         | INVALID_PARAMETER, details.query `audit`, details.parameter                  | 400  |
| a token whose `iat` is before its subject's not-before row (R16-47)                                                                | UNAUTHORIZED          | TOKEN_INVALID (the one body of R15-3)                                        | 401  |
| a logout token that fails a check, is replayed, holds `nonce` or names `sid` only; a body that is no form or above 16 KiB (R16-49) | INVALID_INPUT         | LOGOUT_TOKEN_INVALID (the reason in the log only); `Cache-Control: no-store` | 400  |
| the back-channel door before the issuer keys are loaded (R16-49)                                                                   | SERVICE_UNAVAILABLE   | STARTING                                                                     | 503  |
| an infected upload (R16-51)                                                                                                        | UNPROCESSABLE         | FILE_INFECTED, details.field, details.signature                              | 422  |
| a scan that fails while UPLOAD_SCAN_FAIL is `closed` (R16-51)                                                                      | SERVICE_UNAVAILABLE   | SCAN_UNAVAILABLE, header `Retry-After`                                       | 503  |

**From 0.6.** The refusals of the R17 rules, in the same envelope. A command the scheduler sends answers in the run's
counts, never on the wire (R17-11). The webhook doors and the stream door are doors of R16-1: token, rate limit, actor
list and custom roles, acting-as, then the checks above. A reaction never reaches them.

| Case                                                                                                                                                               | error                  | details.errorCode, other details                                                                     | HTTP |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------|------------------------------------------------------------------------------------------------------|------|
| `PUT /notifications/preferences` turns a locked channel off (R17-36)                                                                                               | CONFLICT               | PREFERENCE_LOCKED, details.notification, details.channel                                             | 409  |
| `read`, `preferences` or a push door with an acting token (R17-37)                                                                                                 | FORBIDDEN              | ACTING_AS_REFUSED, details.door                                                                      | 403  |
| a chat target door without a tenant in the token (R17-42)                                                                                                          | FORBIDDEN              | ACCESS_DENIED, details.door `notifications/chat-targets`                                             | 403  |
| a bad body of a notification door: unknown notification or channel, bad locale, URL, platform or keys (R17-35, R17-36, R17-41, R17-42)                             | INVALID_INPUT          | INVALID_INPUT, details.issues (`path`, `rule`)                                                       | 400  |
| a bad parameter of `GET /notifications` (R17-34)                                                                                                                   | INVALID_INPUT          | INVALID_PARAMETER, details.query `notifications`, details.parameter                                  | 400  |
| an 11th push subscription of a subject, a 21st chat target of a tenant (R17-41, R17-42)                                                                            | CONFLICT               | LIMIT_REACHED, details.limit                                                                         | 409  |
| `DELETE` of a push subscription or chat target that is unknown, another subject's or another tenant's                                                              | NOT_FOUND              | NOT_FOUND, message `There is nothing at this path`                                                   | 404  |
| `POST /_dev/run-schedule` with an actor without a schedule or a time that is no due time (R17-13)                                                                  | INVALID_INPUT          | INVALID_INPUT, issue `actor` or `at`                                                                 | 400  |
| a registration body that breaks a rule of R17-52 or R17-53                                                                                                         | INVALID_INPUT          | INVALID_INPUT, issues with `path` and rule `url`, `types`, `secret`, `attempts` or `signatureHeader` | 400  |
| a registration above WEBHOOK_MAX_PER_TENANT (R17-52)                                                                                                               | CONFLICT               | LIMIT_REACHED, details.limit                                                                         | 409  |
| `DELETE /webhooks/{id}` or `POST /webhooks/{id}/resume` for an unknown or foreign id                                                                               | FORBIDDEN              | ACCESS_DENIED, details.door `webhooks`                                                               | 403  |
| a bad parameter of the stream door (R17-69)                                                                                                                        | INVALID_INPUT          | INVALID_PARAMETER, details.query `events-stream`, details.parameter                                  | 400  |
| a caller with STREAM_MAX_PER_CALLER open streams opens one more (R17-76)                                                                                           | TOO_MANY_REQUESTS      | TOO_MANY_STREAMS, details.limit; header `Retry-After`                                                | 429  |
| the API process holds STREAM_MAX_PER_PROCESS open streams (R17-76)                                                                                                 | SERVICE_UNAVAILABLE    | BUSY, header `Retry-After`                                                                           | 503  |
| `Api-Version` names a retired version (R17-99)                                                                                                                     | GONE                   | API_VERSION_RETIRED, details.sunset (`YYYY-MM-DD`)                                                   | 410  |
| `Api-Version` is not a whole number, unknown, or above the current one (R17-99)                                                                                    | INVALID_INPUT          | API_VERSION_UNKNOWN, details.supported (served numbers, ascending)                                   | 400  |
| a request value that a `convert` step of the API cannot turn (R17-101)                                                                                             | INVALID_INPUT          | INVALID_INPUT, issue `{path: <current field>, rule: type}`                                           | 400  |
| an export parameter that is refused or bad: `page`, `pageSize`, `format`, `columns`, ... (R17-114)                                                                 | INVALID_INPUT          | INVALID_PARAMETER, details.query, details.parameter                                                  | 400  |
| more rows under the filter than `export-max` (R17-119)                                                                                                             | INVALID_INPUT          | EXPORT_TOO_LARGE, details.total, details.limit                                                       | 400  |
| a job of another caller or an unknown job (R17-111)                                                                                                                | FORBIDDEN              | ACCESS_DENIED, details.door `exports`                                                                | 403  |
| the file of a job that is not `ready` (R17-110)                                                                                                                    | CONFLICT               | EXPORT_NOT_READY, details.status                                                                     | 409  |
| the file of an expired job (R17-110)                                                                                                                               | GONE                   | EXPORT_EXPIRED                                                                                       | 410  |
| more open jobs of one caller than EXPORT_JOBS_PER_CALLER (R17-112)                                                                                                 | TOO_MANY_REQUESTS      | EXPORT_JOBS_BUSY; header `Retry-After`                                                               | 429  |
| the personal export rule is false (R17-121)                                                                                                                        | FORBIDDEN              | ACCESS_DENIED, details.door `personal-data`                                                          | 403  |
| the personal export door with an acting token (R17-122)                                                                                                            | FORBIDDEN              | ACTING_AS_REFUSED, details.door `personal-data`                                                      | 403  |
| the personal export door with an `Accept` other than JSON or ZIP (R17-122)                                                                                         | NOT_ACCEPTABLE         | NOT_ACCEPTABLE                                                                                       | 406  |
| the bucket of one subject and caller is empty (R17-129)                                                                                                            | TOO_MANY_REQUESTS      | RATE_LIMITED, details.door `personal-data`, details.retryAfter; `Retry-After`                        | 429  |
| an import body that is not `text/csv` or `application/json` (R17-132)                                                                                              | UNSUPPORTED_MEDIA_TYPE | UNSUPPORTED_MEDIA_TYPE                                                                               | 415  |
| an import without `Idempotency-Key` (R17-132)                                                                                                                      | INVALID_INPUT          | IDEMPOTENCY_KEY_MISSING                                                                              | 400  |
| an import above IMPORT_MAX_BYTES (R17-132)                                                                                                                         | BODY_TOO_LARGE         | BODY_TOO_LARGE, details.limit                                                                        | 413  |
| an import file that does not parse (R17-132)                                                                                                                       | INVALID_INPUT          | INVALID_FILE, details.line                                                                           | 400  |
| more rows than IMPORT_MAX_ROWS, or IMPORT_ATOMIC_MAX_ROWS in mode `all` (R17-132)                                                                                  | BODY_TOO_LARGE         | TOO_MANY_ROWS, details.limit                                                                         | 413  |
| an import column that is no field of the command (R17-132)                                                                                                         | INVALID_INPUT          | UNKNOWN_COLUMN, details.column                                                                       | 400  |
| a refused row in mode `all` (R17-134)                                                                                                                              | INVALID_INPUT          | IMPORT_REFUSED, details.report                                                                       | 400  |
| a store failure in the middle of mode `each` (R17-133)                                                                                                             | SERVICE_UNAVAILABLE    | STORE_UNAVAILABLE, details.report                                                                    | 503  |
| mode `all` lost its precondition IMPORT_RETRIES times (R17-134)                                                                                                    | CONFLICT               | CONCURRENCY_CONFLICT                                                                                 | 409  |
| a row whose import key repeats an earlier row of the same file (R17-136), inside the report                                                                        | INVALID_INPUT          | DUPLICATE_IMPORT_KEY, issue `{path, column, rule: unique}`                                           | 400  |
| a host token that fails a host check: `iss` of no source, tenant mismatch, organisation not listed, `act` claim (R17-141, R17-143)                                 | UNAUTHORIZED           | TOKEN_INVALID (the one body of R15-3)                                                                | 401  |
| a wrong, used or expired link code (R17-147)                                                                                                                       | UNAUTHORIZED           | TOKEN_INVALID (the one body of R15-3)                                                                | 401  |
| a complete door whose host `admin` rule is false, a start door with a host token, an account link across tenants, an unlink of a foreign link (R17-148 to R17-151) | FORBIDDEN              | ACCESS_DENIED, details.door                                                                          | 403  |
| a host organisation that is already linked (R17-148)                                                                                                               | CONFLICT               | HOST_TENANT_LINKED, details.host, details.organisation                                               | 409  |
| a `host` that names no host of `auth.yaml` (R17-146)                                                                                                               | INVALID_INPUT          | INVALID_INPUT, issue field `host`, rule `enum`                                                       | 400  |
| a command stub's refusal (R17-166)                                                                                                                                 | CUSTOM_REFUSAL         | the declared code, details.stub; the stub's message                                                  | 409  |
| a command stub whose body is the fresh one (R17-167)                                                                                                               | NOT_IMPLEMENTED        | STUB_EMPTY, details.stub                                                                             | 501  |
| `/mcp` with a foreign `Origin` (R17-174)                                                                                                                           | FORBIDDEN              | ORIGIN_REFUSED                                                                                       | 403  |
| `/mcp` with an `MCP-Protocol-Version` the app does not speak (R17-175)                                                                                             | INVALID_INPUT          | PROTOCOL_VERSION                                                                                     | 400  |
| `/mcp?contexts=` naming an unknown bounded context (R17-180)                                                                                                       | INVALID_INPUT          | INVALID_PARAMETER, details.parameter `contexts`                                                      | 400  |
| `/mcp` without a token, or with a bad one (R17-176)                                                                                                                | UNAUTHORIZED           | TOKEN_MISSING or TOKEN_INVALID; header `WWW-Authenticate`                                            | 401  |
| `GET` or `DELETE /mcp` (R17-173)                                                                                                                                   | METHOD_NOT_ALLOWED     | METHOD_NOT_ALLOWED; header `Allow: POST`                                                             | 405  |

An upcast failure (R17-94) has no new answer: on a command it is the 500 INTERNAL_SERVER_ERROR of the first table, and
in a subscription it is a counted failure. In a reaction the version, export and import rows of this table cannot happen:
a reaction sends no `Api-Version` (it always uses the current shape), exports nothing and imports nothing.

JSON-RPC errors of `/mcp` are not envelopes: `-32700` (HTTP 400), `-32600`, `-32601`, `-32602`, `-32603` (HTTP 200),
R17-173 and R17-182. A stub refusal and STUB_EMPTY cannot happen in a reaction: a policy stub has no refusal and its
empty body is a failure of the reaction (R17-167, R17-168).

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

| Command                                                     | Its correlation id (`correlationid`), kept by every event it appends |
|-------------------------------------------------------------|----------------------------------------------------------------------|
| sent over HTTP                                              | the one of the request                                               |
| emitted by a webhook                                        | the one of the webhook request                                       |
| sent by a policy, a process manager or an outbound reaction | its own causation id or outbox command id                            |

- **R15-1:** A request runs its checks in this order, and the first refusal answers: body size and
  JSON (R11-20, R4-5), flag gate (501), token (401), actor list and custom roles (403), acting-as mode
  (403), confirmed account (403), field checks (400), access rule (403), then guards, invariants and
  boundaries (409). A refusal writes nothing, in no store. On an upload door (0012) the flag gate
  runs first, then the token, actor, acting-as and confirmed checks, and only then is the multipart
  body read (R15-47); the body is read before the flag gate only when the door's `when` reads `data`.
- **R15-2:** The token is read only from `Authorization: Bearer <token>`; a token in a query string
  or a cookie is ignored. An `Authorization` header with another scheme is a missing token.
- **R15-3:** A 401 answers the same body for every token failure; the reason is logged at info
  level with the token's `kid`, never with the token.
- **R15-4:** Every answer of a gated query and every `/auth/*` answer carries `Cache-Control:
  private, no-store`; a query with a row rule never carries `public`.
- **R15-78:** Every API answer carries `Content-Security-Policy: default-src 'none';
  frame-ancestors 'none'`; a file answer keeps its own sandbox policy. A client that aborts while
  its body is read or its answer is written is logged once at info level, never as an error or
  CRITICAL, and no 500 is written. The server ends a body read after BODY_READ_TIMEOUT_MS, or when
  the body stalls longer than BODY_IDLE_TIMEOUT_MS, with 408 REQUEST_TIMEOUT. A header timeout is set
  where the runtime offers it; the README of the app names what the runtime does not offer, which a
  reverse proxy in front of the app then covers.
- **R16-1:** From 0.5 the order of R15-1 is: body size and JSON (R11-20, R4-5), flag gate (501),
  token (401, the not-before check of R16-47 included), rate limit (429), second factor (401,
  R16-35) or challenge (428, 403, R16-17), actor list and custom roles (403), acting-as mode (403),
  confirmed account (403), field checks (400), on an upload door the scan of R16-51 (422, 503),
  access rule (403), then guards, invariants and boundaries (409). A door has a factor mark or a
  challenge, never both (1002-E5, 0004-E15). On an upload door the body is still read only after
  the confirmed check (R15-1, R15-47); the door checks the command's input schema (each file field
  holding a file id) with the router's own 400 body before it scans, and each file part is scanned
  after its size and kind check and before any file id is minted. A refusal writes nothing, in no
  store, and a request refused before the rate check takes no token from a bucket.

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

| Content of an open value, at any depth                                                        | What happens                                                                                                                                  |
|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| objects, lists, texts, booleans, null, an empty object, an empty list, an empty text as a key | kept, also by the projection, which never halts at it; `{}` stays an object and `[]` a list                                                   |
| whole numbers up to 2^53 - 1 and decimals (64-bit floating point)                             | kept; `250.0` is 250 (R7-4), and 1 is not 1.0 in the answer                                                                                   |
| keys with a dot, with `_`, in any case (`a.b`, `_id`, `snake_case`)                           | kept as they are: no key is renamed, and fields that start with `_` are stripped at the top of a row only                                     |
| a text that looks like an expression or a date (`$title`, `2020-01-01T00:00:00Z`)             | kept, it stays a text                                                                                                                         |
| a key that starts with `$`, or is `__proto__` or `_bsontype`                                  | 400 INVALID_INPUT with an issue at the field. MongoDB stores such keys, but drivers read `$ref`, `$oid` and `_bsontype` as types of their own |
| a number beyond 2^53 - 1                                                                      | 400 INVALID_INPUT with an issue at the field: not every language keeps it                                                                     |
| NUL, half a character, more than MAX_BODY_DEPTH levels                                        | 400 INVALID_INPUT (R7-4, R9-13, R8-8)                                                                                                         |

- **R10-9:** The check of open values belongs to the door, like R10-3: a command from HTTP or a webhook has it. A policy or a process
  manager passes on what is stored already, so its commands do not, and a stored event is never refused for it.

An update replaces the whole open value.

| Word of a command schema                                     | What R10-3 asks                                                                                                                   |
|--------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| `type`, inside a list or an object too                       | a whole number is an `integer` however it is written (`1.0`)                                                                      |
| `enum`, `const`                                              | the same JSON value: `1` and `1.0` are one number, the order of keys does not count, `"1"` is no number and `true` is not 1       |
| `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum` | of a number                                                                                                                       |
| `multipleOf`                                                 | of a number, computed on the decimals as they are written: 0.3 is a multiple of 0.1                                               |
| `minLength`, `maxLength`                                     | of a text, counted in code points: an emoji is 1                                                                                  |
| `format: date`                                               | a day that exists, `YYYY-MM-DD`, years 0001 to 9999                                                                               |
| `format: date-time`                                          | RFC 3339 with a capital `T`, seconds and a zone: `Z` or `+hh:mm`; no second 60; the result of R10-10 has a year from 0001 to 9999 |
| `minItems`, `maxItems`, `uniqueItems`                        | of a list; two items are equal as in `enum`                                                                                       |
| `items`, `properties`, `required`                            | the way into lists and objects                                                                                                    |

A word about numbers says nothing about a text, and so on. A property that is absent is asked only by `required`. The suite
`door-value` has the cases.

The input schema of a command checks only that the identity field is present (any JSON value), never its type. A create judges
the value with `assert_safe_id`. A mutate binds `subjectId(id)` once (the id when it is safe, else `""`, which has no events)
and reads, replays and folds by that; nothing after it sees the raw value.

| Function       | Contract                                                                                                                  |
|----------------|---------------------------------------------------------------------------------------------------------------------------|
| create         | cmd, subject, events, causation -> result; SUBJECT_NOT_PRISTINE; a replay with a known causation returns the first result |
| mutate         | cmd, subject, causation, decide -> result; MUTATE_ATTEMPTS, `backoff(n)` between, then CONCURRENCY_CONFLICT               |
| mutate_checked | as mutate plus boundaries; INVARIANT_VIOLATION, or CONCURRENT_WRITE after BOUNDARY_ATTEMPTS or WRITE_DEADLINE_MS (R10-11) |
| backoff        | attempt -> attempt x 5 ms + random 0..9 ms                                                                                |
| assert_safe_id | id (the JSON value the caller sent) -> ok, or INVALID_ID                                                                  |
| minted_id      | causation -> UUIDv5 (URL namespace 6ba7b811-9dad-11d1-80b4-00c04fd430c8); no causation -> UUIDv7                          |
| replayed       | loaded causations, causation -> bool                                                                                      |
| check_payload  | event payload, schema -> ok, or INVALID_INPUT with SCHEMA_MISMATCH (nested items and properties too)                      |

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

| Function         | Contract                                                                                                                                                                                                                                                                                        |
|------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| load             | subject -> stream of StoreEvent, oldest first; StoreFailure(unreachable) after STALL_MS of silence                                                                                                                                                                                              |
| append           | events, preconditions, causation -> nothing; StoreFailure conflict (ESDB `state conflict`, PG precondition), refused or unreachable. ESDB: one POST, bounded by STALL_MS. PG: through AppendQueue                                                                                               |
| observe          | after cursor (Maybe) -> endless stream of FeedItem; `connected` comes only when a read went through (R11-10). ESDB: STALL_MS of silence is a lost connection. PG: pages of FEED_PAGE and FEED_PAGE_BYTES (R11-21), READ_DEADLINE_MS per page, woken by LISTEN/NOTIFY and every POLL_INTERVAL_MS |
| head             | -> Maybe position                                                                                                                                                                                                                                                                               |
| newest           | the filter of a feed -> Maybe position: the one this feed reaches with what is stored now. ESDB: the newest event under its subject. PG: the head, where the feed passes over what it does not take; else the newest event of its types                                                         |
| hash_at          | position -> Maybe hash of the event there                                                                                                                                                                                                                                                       |
| query            | boundary selector (EventQL / SQL) -> list of (position, event)                                                                                                                                                                                                                                  |
| probe            | -> ok, Misconfigured or Unreachable; a real call with the login. ESDB: R3-9, the body read under STALL_MS (silence = unreachable). PG: a select on `eventstore`                                                                                                                                 |
| recent           | count -> the newest `count` events, a bounded read                                                                                                                                                                                                                                              |
| classify         | raw error -> transient / misconfigured / fatal / unknown                                                                                                                                                                                                                                        |
| AppendQueue (PG) | Service: enqueue(events, preconditions) -> result per item; one queue per process, up to APPEND_BATCH appends per transaction, one batch in flight (section 5)                                                                                                                                  |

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

| Source                                                                                              | Transient: retried for ever, shown `retrying`, never counted                                                                                                                                    | Misconfigured: exit 78 at boot, counts later                                      | Fatal: counts                                                                            |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| PostgreSQL, by SQLSTATE                                                                             | 08xxx but not 08P01, 57014, 57P01 to 57P03, 53100, 53200, 53300, 25006, 40001, 40P01, 55P03, 25P03                                                                                              | 28xxx, 3D000, 42P01, 42501, 42703, 42P07, 42710                                   | any other                                                                                |
| EventSourcingDB, by status, and in an answer 200 by the code of the `error` item, never by its text | `precondition-violated`, `server-shutting-down`, `store-read-only`, `disk-full`, `restore-in-progress`, `store-failed`, `indexes-rebuilding`, 429, 500 and above, a proxy's 502 or 503 included | 401, 403, `license-invalid`, `capacity-exceeded`, another 2xx answer to the probe | refused: any other code, any other 4xx                                                   |
| MongoDB                                                                                             | the retry labels and retry codes of the driver                                                                                                                                                  | 13, 18, 68, 85, 86                                                                | any other                                                                                |
| Pool                                                                                                | no free connection in time                                                                                                                                                                      |                                                                                   |                                                                                          |
| Transport                                                                                           | refused, reset, closed by the peer, broken pipe, a body that ends early, silence; also when the peer closes or resets an established TLS connection (libpq `SSL SYSCALL error`)                 | a host name that does not resolve at boot                                         | malformed HTTP, an answer the client cannot parse; TLS handshake, certificate or version |

The same outcome has several names:

| Outcome                                            | Table above   | `Kind`    | `FailureKind`         | 1001 `classify` | [vectors](vectors/README.md) |
|----------------------------------------------------|---------------|-----------|-----------------------|-----------------|------------------------------|
| retried, never counted                             | transient     | transient | unreachable, conflict | Transient       | `transient`                  |
| exit 78 at boot, counts later                      | misconfigured | fatal     | misconfigured         | Misconfigured   | `misconfigured`              |
| counts: the store refuses the request              | fatal         | fatal     | refused               | Refusal         | `counted`                    |
| counts: any other error                            | fatal         | fatal     |                       | Fatal           | `counted`                    |
| final after one send: a domain refusal (section 2) |               | refusal   |                       |                 | `final`                      |

**Reading a thrown value** (its message, its text form, its cause chain) is guarded, because reading can throw too: a revoked
JS Proxy, a Python `__str__` that raises, a Java `toString` that throws. Such a value is fatal. Its text is UNREADABLE_ERROR in
place of the whole unreadable part, with no type name before it; a generator's own prefix such as `<command> not sent: ` stays.
One unreadable link makes the whole judgement fatal, also beside a transport failure. The count and the halt never escape.

| Function                       | Contract                                                                                                                                                                 |
|--------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| classify                       | any error -> Kind; walks at most CAUSE_DEPTH links of the cause chain                                                                                                    |
| delay                          | n -> min(MAX_DELAY_MS, INITIAL_DELAY_MS x 2^(n-1))                                                                                                                       |
| handle_or_halt / value_or_halt | subscription, EventRef, step -> Outcome; transient is retried for ever with `delay(n)` and shown `retrying`; any other error counts durably, DETERMINISTIC_ATTEMPTS halt |
| read_or_halt                   | subscription, cursor, read -> Outcome; a transient one is `retrying` with the event {id: cursor, type: "read-after"}                                                     |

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

| Function                     | Contract                                                                                                                                                                                        |
|------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| register                     | id -> status row (running)                                                                                                                                                                      |
| retrying                     | id, EventRef, error, attempts -> written once per outage                                                                                                                                        |
| passed                       | id, EventRef -> clears `retrying` and the stored count of the event                                                                                                                             |
| failed                       | id, EventRef, error, attempts -> stored count; atomic, outside any transaction that is rolled back                                                                                              |
| halt                         | id, EventRef, error, attempts -> halted, or past the event already (R11-2c); the first halt stays; a critical log line names subscription and event                                             |
| halt_process                 | pm, instance, command or event, error, attempts                                                                                                                                                 |
| retry                        | id -> Repair; the feed resumes within RELEASE_POLL_MS                                                                                                                                           |
| skip                         | id, event id -> Repair; the worker passes over that event only (R11-2a); critical log line                                                                                                      |
| statuses / halted / degraded | ids -> list of SubscriptionStatus; a retrying entry names the oldest failing event, a halted one the event that halted first; degraded = `retrying` with a `since` older than DEGRADED_AFTER_MS |
| halted_processes             | managers -> list of HaltedProcess (what is halted: R3-10); /health lists at most HALTED_LIST_CAP per manager, `ops status` all                                                                  |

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

| Function   | Contract                                                                                                                                 |
|------------|------------------------------------------------------------------------------------------------------------------------------------------|
| load       | id -> Maybe position                                                                                                                     |
| resume     | id -> position, last, skipped                                                                                                            |
| save       | id, position, last, the skipped ids it passes; never moves back (R11-4a); every SAVE_EVERY_MS over the gap-free prefix, and once on stop |
| ensure     | ids with their start, beginning or end                                                                                                   |
| carry_over | old id, new id -> the new id starts at the old cursor                                                                                    |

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

| Function                   | Contract                                                                                                                                                                                                                             |
|----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| run                        | Subscription -> never returns before a stop; IN_FLIGHT keys at once, a window of WINDOW events or WINDOW_BYTES (R11-16); an event of an unhandled type is passed over (debug log), one of a handled type that does not decode counts |
| reached                    | id -> Maybe position: this process has handled the feed up to here without a gap (R11-1)                                                                                                                                             |
| stop                       | -> when all feeds have ended (R11-12)                                                                                                                                                                                                |
| Window.admit / Window.done | Service: position, hash -> Ticket / Ticket -> Maybe new savable position                                                                                                                                                             |
| Lanes.queue                | Service: key, task; FIFO per key                                                                                                                                                                                                     |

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

| Function     | Contract                                                           |
|--------------|--------------------------------------------------------------------|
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

| Function                                          | Contract                                                                                                                                                                                                                                 |
|---------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| key                                               | event -> Maybe instance key (correlation field, R11-9)                                                                                                                                                                                   |
| on_event / on_timer                               | pure: state, event or timer -> state, commands, timers                                                                                                                                                                                   |
| outbox_id                                         | manager, instance, trigger, index -> "<manager>:<instance>:<trigger>:<index>"; the trigger is the position of the event or the arming id of the timer                                                                                    |
| arming_id                                         | manager, instance, timer, trigger -> the UUIDv5 of R11-3                                                                                                                                                                                 |
| handle                                            | feed event -> applied, or parked when halted; a failure on the first event creates the record                                                                                                                                            |
| commit                                            | instance, step -> written or missed                                                                                                                                                                                                      |
| dispatch                                          | owed command -> send; after the n-th unsuccessful send the next one waits `delay(n)`, lost races included (they never count); MAX_DISPATCHES instances at once per worker, each sends its commands in order; the answers as in section 2 |
| tick                                              | every TICK_MS: due timers (R11-1), owed outboxes and repaired inboxes                                                                                                                                                                    |
| park                                              | event of a halted instance -> the inbox of section 7, durable                                                                                                                                                                            |
| retry_instance / skip_instance / halted_instances | as the repair of the registry, per instance; the inbox is drained in order; a repair clears the halt, `stepFailures` and `failingStep`                                                                                                   |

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

| Function                 | Contract                                                                         |
|--------------------------|----------------------------------------------------------------------------------|
| upsert / update / delete | key, row or fields, position -> written only over an absent or older `_position` |
| find                     | key -> Maybe row (fields that start with `_` are stripped)                       |
| page                     | filter, sort, limit, offset -> {items, total} of ONE moment (R11-25)             |
| distinct / candidates    | field, filter -> values (facets) / words, filter -> rows                         |
| ensure_indexes           | -> indexes; a conflicting index is Misconfigured at boot (exit 78)               |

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

| Function                                           | Contract                                                                                                                                                                                                                                            |
|----------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| parse_params                                       | raw -> typed params or QueryRefusal; the number grammar is in 0008 §5                                                                                                                                                                               |
| run                                                | query, params -> the answer of 0009; independent reads of one request run in parallel                                                                                                                                                               |
| sort_copy                                          | text -> the sort copy of 0008 §4 (case ignored, Oe for Ö, 2 before 10); memo FOLDED_LIMIT                                                                                                                                                           |
| words / stem / osa_distance / distance_m / reindex | 0009 §1 to §6; word factor memo FACTOR_LIMIT; vocabulary cached per collection behind a version document                                                                                                                                            |
| write_words                                        | rows, vocabulary, row key, before (stored words or nothing), write, stored -> the vocabulary gains and loses words by the row READ BACK after the write, never by the text of the event, so a write that the `_position` guard refused adds nothing |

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

| Function              | Contract                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
|-----------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| guard                 | every touched instance at once (R10-12) -> one precondition for the append                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| plan / check / refuse | the check runs as a precondition of the store (ESDB: EventQL; PG: inside the append lock), never in process memory; INVARIANT_VIOLATION                                                                                                                                                                                                                                                                                                                                                                    |
| key_types             | boundary -> type per key, for the arithmetic check on invariants. The type comes from the field of the consulted event that a criteria compares the key with ([0007](../proposals/0007-dynamic-consistency-boundary-semantics.md) §3), and from the payload field of the commands that publish a consulted event or are bound to the boundary; never from `command.aggregate == boundary.name` alone, since a boundary is named for itself. The check 0007 E6 looks only at commands bound to the boundary |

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

| Function                                     | Contract                                                                                                                                |
|----------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| send                                         | request -> answer; `retry.times` requests, backoffMs x attempt apart, OUTBOUND_TIMEOUT_MS each; what counts and what is transient: R4-4 |
| run_effects                                  | HANDLER_ROUNDS rounds, HANDLER_ROUND_PAUSE_MS apart; Idempotency-Key = causation id                                                     |
| signature_ok / fingerprint / seen / remember | HMAC check of a webhook (401 UNAUTHORIZED); repeated calls are known by their fingerprint in the read store                             |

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

| Function                                                                   | Contract                                                                                                                                                                            |
|----------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| main                                                                       | APP_ROLE api / worker / all; unset or other -> exit 64                                                                                                                              |
| probe_stores                                                               | event store, then read store (listCollections on the app database), with the real login; a configuration error -> exit 78                                                           |
| health                                                                     | every read at once, each under HEALTH_READ_DEADLINE_MS; the read store probe is listCollections; the body is 1002 §3                                                                |
| health_subscriptions                                                       | the same deadline, else 503 STORE_UNAVAILABLE                                                                                                                                       |
| ops_status / ops_retry / ops_skip / ops_retry_instance / ops_skip_instance | one JSON document on stdout, exit codes of section 4; `--alive` exits 0 while the heartbeat is fresh                                                                                |
| heartbeat                                                                  | Service: a file touched every HEARTBEAT_EVERY_MS and a time in the read store (R11-28); a dead feed task stops both and exits 1; a loop that stands still ends the process (R11-29) |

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
  - **R11-23d:** MongoDB has no login and can be reached inside the compose network only. The README of the app says so. From
    0.4 on, R15-77 replaces this: MongoDB has a login, and the api port is published on 127.0.0.1 only.

  `${NAME:?text}` cannot do both: compose fills in the variables of each file before it merges them, so it also stops the local
  stack. A compose secret with `environment: NAME`, which the override file replaces, is asked for after the merge.

- **R15-75:** The Dockerfile copies the lock file of the dependencies and installs from it frozen (`--frozen`); its base image is
  pinned by digest.
- **R15-76:** The container runs as a user without root (`USER deno` in nimbus). The app process gets only the
  network, the environment, reading of the app folder and writing of the file store path (on Deno
  `--allow-net`, `--allow-env`, `--allow-read=/app`); a further right (on Deno `--allow-sys` or
  `--allow-ffi`) only where a named dependency needs it, and the Dockerfile names that dependency in
  a comment.
- **R15-77:** The compose file starts MongoDB with a user and a password from the environment (as
  `POSTGRES_PASSWORD`), refuses to start without them, and the app connects with them. The base
  compose publishes the API port on 127.0.0.1 only.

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
|------------------------------|------------------------|
| eventsourcingdb              | esdb                   |
| postgresql                   | postgres               |

A new store adds a row here first. The generator part is the generator's family name: nimbus, symfony, python, opencqrs, rust,
golang, csharp.

| Lifecycle | First word of the command's name, split at `-` or `_`                                            |
|-----------|--------------------------------------------------------------------------------------------------|
| create    | add, create, register, open, start, new, init, submit, draft, place, raise, issue, request, list |
| delete    | delete, remove, archive, close, cancel, discard, withdraw                                        |
| mutate    | any other                                                                                        |

An event has the lifecycle of the command that publishes it; the annotation on the event itself wins. Of several events of one
command, the first has the lifecycle `create` and the last has `delete`, the others are `mutate`. Two commands of the aggregate that
give one event two lifecycles are an error. A free-standing event (0007 §8) is a `create`. A read model inserts on
its anchor event: the first create it lists, or, when it lists none, the first event. It removes the row on the event of a
delete, and updates on every other event. A delete event that is the anchor inserts.

The row key is the first property of the read model's schema. An event addresses its row by its field of that name, else by the
identity of its aggregate.

**Codes of the checks.** Each proposal has the table of its own. The code `core` is for what core ESDM owns:

| `core`, an error each                                                                                                                                        |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------|
| a query of a read model that does not exist                                                                                                                  |
| a projection of an event that does not exist, or that has no field of the row key while the rows are keyed by one                                            |
| a command of an unknown aggregate, or that publishes nothing or an event its aggregate does not have                                                         |
| a required event field without a default that neither the command nor, for a change, the state gives                                                         |
| two commands of one name in a bounded context                                                                                                                |
| a command that changes or deletes and has no identity field                                                                                                  |
| an event that two commands publish with two lifecycles and that has no annotation of its own                                                                 |
| a scenario with an unknown command, or with an expected event its command does not publish                                                                   |
| the same aggregate, read model or boundary name in two contexts, or two events with one type (R10-13)                                                        |
| the same document twice (R10-17)                                                                                                                             |
| a field whose type does not fit the one it goes to: command or state to event, event to state or to a column (R10-14)                                        |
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

- **R15-54:** The generator runs the lints of 0003, 0004, 0011, 0012 and 0017 and refuses a model
  with an error; the codes are those of the proposals, prefixed with the proposal (`0017-E2`).
  An `auth.yaml` that issues tokens (`issue`) in a model without a register command warns
  (0004-W3): no account can be made.
- **R15-55:** `modules.json` names blueprint 0.4.0 and lists the new modules `auth`, `access`,
  `personal`, `secrets`, `files`, `customFields`, `openapi`.
- **R16-4:** The generator runs the lints of 0.5 and refuses a model with an error, with the
  prefixed codes: 1002-E1 to E5 (rate annotations, challenge), 0003-E10 to E12 (audit), 0004-E5 (a
  bad `claims.factor` shape), 0004-E15 to E17 (factor, passkeys), 0011-E8 and E9 (back-channel). It
  warns 1002-W1 and W2, 0003-W4 and W5, 0004-W4 and W5.
- **R16-46:** Only in a model that uses 0004 (an actor, a gated door or `actors: [anonymous]`), the
  lint raises 0004-W4 for a command whose event ends a record (a forget command, an event named in
  `endEvents`, or an event a state machine (0001) leads into a final state) that is public, or whose
  actor list holds every actor of the domain while it has no access rule; and 0004-W5 for a command
  that writes events and has neither an actors annotation nor a caller of its own (no route, no
  reaction, no timer). A model without 0004 gets neither: all its doors are open, and `--strict`
  keeps generating it as before. A command that lists `actors: [anonymous]` is open
  on purpose (`anonymous` matches every caller, with or without a token) and gets no 0004-W5; the
  register command of own sign-in is open by design and gets none either.
- **R16-63:** `modules.json` names blueprint 0.5.0 and lists the new modules `rateLimit`,
  `framing`, `challenge`, `keyRing`, `audit`, `factor`, `passkeys`, `tokenEnd`, `fileScan`, `sbom`,
  `prodSetup`. A module of 0.5 the app does not use is listed as `{"files": [], "functions": {}}`,
  the shape of 0.4; a module lists only the functions one of its files exports. `sbom` and
  `prodSetup` are used in every app (R16-53, R16-56) but are files only: they do not turn the
  runtime parts of 0.5 on, so an app without another part of 0.5 keeps the runtime of 0.4.
- **R17-1:** The generator runs the lints of the 0.6 proposals and refuses a model with an error,
  with the prefixed codes 0013-E1 to E4, 0014-E1 to E6, 0020-E1 to E8, 0015-E1, E3 to E5, 0016-E2,
  E4, 0018-E1 to E8, 0019-E1 to E3, 0008-E9 to E12, 1004-E3 to E7, 0011-E3 to E7, 1005-E1, E2, E4,
  E5 and, with the option `mcp: true`, 1007-E1, E2 (1005-E3 is the drift refusal of R17-163). It
  warns 0013-W1, W2, 0020-W1 to W3, 0018-W1 to W3, 0019-W2, 0008-W4, W5, 1004-W1, W2, 0011-W1,
  1005-W1, W2 and 1007-W1, W2. Each code fires only for a model that uses its feature, so an 0.5
  model raises none (R17-3). It amends four lints of built proposals: 0004-E1 does not fire for a
  scheduled actor on its `runs` command and its `runs-over` query; 0005-E6 allows
  `esdm-extensions.io/mapping` on a scheduled actor; 0002-W3 knows the annotations of 0.6; 0002-W2
  does not read `*.notice.yaml` as a model document, and 0010-W6 does not read `*.mail.yaml` as a
  wiring file; 0010-W5 counts a notification's mail call and a host's feed call as made; the core
  finding `esdm/modeling/orphan-external-system` is dropped for a system a notification's mail
  channel or a host's `feed` names (core lint cannot see the extension kind or `auth.yaml`).
- **R17-2:** `modules.json` names blueprint 0.6.0 and lists in every app the seventeen
  modules of 0.6, M35 to M51 (1001): `schedule`, `mailTemplate`, `notifications`, `webPush`,
  `chatTargets`, `webhooks`, `stream`, `telemetry`, `versions`, `jobs`, `cells`, `exports`,
  `personalExport`, `imports`, `hostAuth`, `customStubs`, `mcp`. A module the app uses has its
  files and those of its functions that one of the files exports; one it does not use has empty
  `files` and `functions`, as in R16-63. So the `modules.json` of an app without a part of 0.6 is
  that of 0.5 with the new version and these seventeen empty entries.
- **R17-3:** A model without a scheduled actor, a call with `template` and a `notification` document
  generates the 0.5 app byte for byte, apart from the versions and the new module entries in
  `modules.json` (R17-2), the library lines of the import map and the `getEnv` import (see the
  changelog): no scheduler, no tables, no doors, no worker loop. It raises no new lint finding.
- **R17-139:** *(generator)* The annotations of the data rules (`export`, `export-pdf`,
  `export-max`, `column`, `import`, `import-key`, `personal-export`, `personal-export-access`) are
  known to the lint, so they raise no 0002-W3. A model that uses none of them and has no `versions`
  document generates the same files as 0.5 and gets no new warning. The tables of section 13 are
  created only by an app that uses their feature.
- **R15-68:** Every name in a model is checked at load, on every target and also with
  `--skip-lint`: a kind name, a reference to one and a state machine state name match
  `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`; a field name (a property key of `data`, `state`, a read model
  `schema`, a query's `parameters` and `result`, at any depth) matches
  `^[a-z][A-Za-z0-9]*(-[a-z0-9]+)*$`. Each is at most NAME_MAX characters, and a field name is never
  a member of `Object.prototype` (`__proto__`, `constructor`, `prototype`, `toString`, `valueOf`,
  `hasOwnProperty` and the rest). A refusal is a load error that names the path of the name. The
  writer of generated files refuses an absolute path and any path with `..`, `\` or NUL. The quote
  helper of generated string literals escapes every character a JS or TS string literal needs,
  newline, CR, U+2028 and U+2029 included. The same gate covers the wiring files of 0010 (system,
  capability and route names, an HTTP verb as method, a URL path with `{name}` holes, header names
  as RFC 9110 tokens, env names `^[A-Z][A-Z0-9_]*$`, body keys) and `auth.yaml` (`${NAME}`
  references, claim path segments `^[A-Za-z0-9_:/-]+$`). An emitted comment never holds `*/`. A refused wiring
  field that 0010 already gives a code is reported under that code (an env name as `0010 E3`; base-url,
  method, path and value type as `0010 E7`); the generator's own 0010 lint runs also with `--skip-lint`. The
  app checks claim paths again when it reads `auth.yaml`, and reads a claim only from the token's
  own keys, because a deployment may edit that file after generation.

### auth

From 0.4: the token check of [0004](../proposals/0004-actors-and-access.md) with the keys of `auth.yaml` or of an OIDC issuer ([0011](../proposals/0011-oidc-verification.md)).

- **R15-5:** `auth.yaml` holds exactly one of `key`, `issuer`, `issue`, and `audience`. A missing or
  doubled one exits 78 at boot. A key or issuer that cannot be loaded exits 78.
- **R15-6:** Accepted algorithms: `EdDSA`, `ES256`, `RS256`. `none` and `HS*` are refused with an
  issuer; `HS256` is allowed only with a `key` that is a shared secret. The token's `alg` must match
  the key's type.
- **R15-7:** Clock skew is CLOCK_SKEW_S for `exp` and `nbf`. A token without `exp` is invalid.
- **R15-8:** The claim mapping reads dotted paths; a roles claim may be a string or a list of
  strings; any other shape is an empty list. A role that names no actor of the domain is ignored.
- **R15-10:** With `issuer`, boot fetches the discovery document and the key set; the discovery
  `issuer` must equal the configured one. The key set is cached for its max-age, else KEYS_CACHE_MS;
  an unknown `kid` refreshes it at most once per KEYS_REFRESH_MIN_MS. A failed refresh keeps the old
  keys and sets `auth: degraded` on `/health`.
- **R15-11:** Until the first key set is loaded, `/health/ready` answers 503 STARTING.
- **R15-63:** `AUTH_ISSUER_INSECURE=true` lets an `issuer` use plain HTTP, for tests only. The app
  allows it only in its dev mode, the 1003 console (`DEV_CONSOLE=true`). Set outside dev mode, the
  app does not start: exit 78 with the message `AUTH_ISSUER_INSECURE is for tests only: it needs
  DEV_CONSOLE=true`.

### caller

From 0.4: who did it (0004 section 8).

- **R15-9:** A command sent by a policy or a process manager carries `caller.system = <document>`
  and the `caller` of the event that caused it, and skips the token, actor and access checks. A
  command that a process manager sends when a timer fires has no causing caller: it carries
  `caller.system` only, with `subject` and `tenant` null.
- **R15-12:** Every event a door writes carries the metadata `caller` = `{subject, tenant,
  realSubject?, system?}` beside correlation and causation; anonymous is `{subject: null, tenant:
  null}`. `system` is set in a reaction (R15-9) and on an inbound route (R15-57), absent otherwise.
  On EventSourcingDB it is a field of the event data envelope the app already uses for metadata; on
  PostgreSQL a column `caller` (jsonb), named in every read (R10-22). On both targets the hash
  covers it (R15-36).
- **R15-13:** `caller` is a value source of FEEL (`caller.subject`, `caller.tenant`,
  `caller.actors`) in access rules, row rules, guards, invariants and flag conditions. A state field
  may not be named `caller` (0004-E14).
- **R15-57:** The command of an inbound route (0010) carries the caller the wiring names:
  `caller.system = <route name>`, `caller.actors = [<the route's actor>]`, `subject` and `tenant`
  null. It passes the command's actor list with that actor and with no token.
- **R15-61:** A policy or a process manager gets its events from the feed, which holds what the event
  store holds. For a personal or secret field it sees the reference (`{"$personal": <subject>}`,
  `{"$secret": <key>}`), never the value. A reaction that needs the value reads it by the reference:
  a personal value from the subject's chain (R15-32), a secret through the secrets seam. Only the
  decision of a command joins personal values into the loaded state.

### access

From 0.4: actor lists, access rules, row rules, custom roles and acting as another user (0004 sections 1 to 7).

- **R15-14:** An access rule is evaluated after the state is loaded and before guards; null state
  on a create. A FEEL error in it is a 500, logged, never a pass; any answer that is not a boolean
  (null included) is a FEEL error. It runs before the check that the aggregate exists, so a refusal
  never tells a caller whether a foreign id exists.
- **R15-15:** A row rule is added to the store filter of the query as a fixed conjunct; totals,
  pages and facet counts are computed under it. A part of the rule that reads `caller.*` is false
  for an anonymous caller (`subject` null), so `row.owner = caller.tenant` never shows a row with a
  null owner to a public caller (fails closed).
- **R15-16:** A role grant opens a door only for a caller whose `caller.tenant` equals the role's
  tenant; a caller without a tenant never gets a custom role.
- **R15-17:** `define-role`, `change-role` and `grant-role` compute the grantor's doors at decide
  time (token actors plus their own grants) and refuse a role with any other door, or with a door
  marked `grantable: false`.
- **R15-18:** A role command answers only after `role-grants` applied its event, waiting at most
  ROLE_APPLY_WAIT_MS; then 503 STORE_UNAVAILABLE, and the event stays stored.
- **R15-19:** An acting token passes only while `acting-started` of the pair has no later
  `acting-ended` and is younger than ACTING_MAX_MS; the check reads the `acting-sessions` read model.
- **R15-20:** The commands of the `access` context and every door marked `acting-as: refuse` refuse
  an acting token.
- **R15-82:** A custom role names each door by its route, `<context>/<command or query>`
  (`companies/change-company-profile`), so two contexts with a door of the same name never share a
  grant; an unknown route is 400 rule `door`. `define-role` takes `{id, name, doors}`: the client
  names the role's id (1 to 128 of `[A-Za-z0-9_-]`, else 400 rule `pattern`), a taken id is 409
  SUBJECT_NOT_PRISTINE, and the answer is `{id}`. `change-role` takes `{id, doors}`, `remove-role`
  `{id}`, `grant-role` and `revoke-role` `{roleId, subject}`, the names of the event data.

### sign-in

From 0.4: the app's own sign-in (0004 section 10). The tables are in [section 11](#11-stored-shapes-of-04).

- **R15-21:** Passwords have PASSWORD_MIN to PASSWORD_MAX characters (Unicode code points, after
  NFC), and are hashed with Argon2id at ARGON2 parameters.
- **R15-22:** A sign-in with an unknown name verifies a fixed dummy hash, so the answer takes the
  same time; the body is the same as for a wrong password.
- **R15-23:** Failures are counted per sign-in name (folded to lower case) and per client address
  (R15-71) in SIGN_IN_WINDOW_MS; at SIGN_IN_MAX_FAILURES the next try answers 429 with `Retry-After`,
  the wait doubling from SIGN_IN_WAIT_MS up to SIGN_IN_MAX_WAIT_MS (the name key) or
  SIGN_IN_ADDRESS_MAX_WAIT_MS (the address key), counted atomically (R15-70). A success clears the
  name's counter.
- **R15-24:** An access token holds `sub`, `tenant`, the actors claim, `aud`, `iss` (the app's base
  URL from `APP_BASE_URL`), `iat`, `exp` (ACCESS_MS), `jti` and `kid`. The app checks its own tokens
  with the rules of `key` mode. Whether a caller's account is confirmed (`needs-confirmed`) comes
  from `sign_in_accounts.confirmed_at` for the app's own tokens, and from the token's
  `email_verified` claim (true only) in `key` and `issuer` mode.
- **R15-25:** A refresh token is 32 random bytes, base64url; only its SHA-256 is stored, in
  `sessions` with its family id. A use replaces it; a reused token ends the whole family.
- **R15-26:** Reset and confirmation tokens are 32 random bytes, stored as SHA-256, single use,
  valid RESET_MS or CONFIRM_MS, handed only to the stub `deliverSignInToken`.
- **R15-27:** `change-password` and `reset` end every session of the account (all families);
  `change-password` keeps the calling session. `change-password`, `reset` and `confirm` write no
  event; they change only `sign_in_accounts`, `sessions`, `sign_in_tokens` and the password's row in
  `secrets` (R15-62).
- **R15-28:** No password, token, refresh token or hash appears in an event, a log line, a read
  model, an error body or `/_dev/*`.
- **R15-62:** The `secrets` row of the password field owns the password hash: the key
  `<aggregate>/<account>/<field>` of the register event (R15-29). `sign_in_accounts` keeps no copy.
  Sign-in, `change-password` and `reset` read and write that row through the secrets seam (0003
  section 5). A missing row (not stored yet, or forgotten) verifies the dummy hash and fails like a
  wrong password (R15-22).
- **R15-91:** The bodies of the section 10 doors name their fields so: `sign-in` `{name, password}`,
  `refresh` and `sign-out` `{refreshToken}`, `change-password` `{currentPassword, newPassword}`,
  `reset-request` `{name}`, `reset` `{token, password}`, `confirm` `{token}`. A missing field is 400
  rule `required`, a field that is no text rule `type`; a new password that breaks R15-21 is an
  issue of its own field (`newPassword`, or `password` on `reset`, which takes one password only).
- **R15-92:** A section 10 door that hands nothing back (`sign-out`, `change-password`, `reset`,
  `confirm`) answers 200 `{ok: true}`, never 204, since 1004 section 3 names 200 for a success.
  `sign-in` and `refresh` answer 200 with the token pair, `reset-request` 202 `{accepted: true}`.
- **R15-93:** Without a product stub, `deliverSignInToken` posts `{account, purpose, token}` as JSON
  to `SIGN_IN_DELIVERY_URL` when it is set (a failed post is one log line without the token), and
  else writes one log line without the token. No `/_dev` route hands out a token (R15-28): a test
  reads the tokens at the address it gives in `SIGN_IN_DELIVERY_URL`.
- **R15-69:** The register command reserves the sign-in name and its account before it sends the
  command; a request that holds no reservation never sends it, and a lost race releases only its
  own reservation, in one step. No account is left that has an event and no sign-in row. Every
  process that serves a door prepares the sign-in store at boot, so the first register after a
  start answers as every later one.
- **R15-70:** The failure check and the count of R15-23 are one atomic step (one SQL statement or a
  row lock). A name key waits SIGN_IN_WAIT_MS, doubling up to SIGN_IN_MAX_WAIT_MS, and never longer,
  however many failures arrive. An address key may wait up to SIGN_IN_ADDRESS_MAX_WAIT_MS. So a
  stranger cannot keep a name's owner out for longer than SIGN_IN_MAX_WAIT_MS.
- **R15-71:** The client address is the TCP peer. When the peer is in `TRUSTED_PROXIES` (a comma
  list of CIDR ranges, empty by default; a bad entry exits 78), it is the rightmost
  `X-Forwarded-For` entry that is not in the list. An IPv6 address counts as its /64; an
  IPv4-mapped address as its IPv4 address. R15-23, R15-70 and R15-72 use this one function.
- **R15-72:** The doors that send a sign-in mail (register, `/auth/reset-request`, and a resend of
  the confirmation where it exists) send at most MAIL_PER_NAME mails per name and MAIL_PER_ADDRESS
  per client address in MAIL_WINDOW_MS. Above that the answer is byte-equal to a normal answer and
  no mail goes out. A successful `/auth/reset` also confirms the account: its token came by mail, so
  an account whose confirmation mail was held back can still be confirmed.
- **R15-73:** At most ARGON2_MAX_INFLIGHT Argon2id runs at once per process, the dummy hash of
  R15-22 included. A run above the cap waits up to ARGON2_QUEUE_MS for a slot, then the request
  answers 503 BUSY with `Retry-After`.
- **R15-79:** The app checks `iss` on its own tokens (`APP_BASE_URL`). `AUTH_ISSUE_KEY_OLD` holds
  the previous issuing key's public half: tokens signed with it still verify, it is served in the
  key set beside the current key, and nothing is signed with it. One access token lifetime
  (ACCESS_MS) after a key change it can be removed.
- **R15-80:** The per-request session check of an own token reads, in the same query, whether the
  family lives, whether the account is confirmed, `sign_in_accounts.locked_at`, and the account's
  current actors. A locked account is 401 on its next request and cannot sign in or refresh; the
  actors of that query, not the token's claim, decide the actor check. A family ends
  SESSION_MAX_MS after its first sign-in, however often it was refreshed. `ops lock-account <name>`
  sets the lock and ends every session of the account; `ops unlock-account <name>` clears it (exit 2
  for an unknown name, `NO_SIGN_IN` in an app without own sign-in).

### data classes

From 0.4: [0003](../proposals/0003-data-classes.md). The tables and the two database roles are in [section 11](#11-stored-shapes-of-04), the hash formula of version 2 in [section 9](#9-hash-chain).

- **R15-29:** A command splits its event data by the field marks: `none` to the event store,
  `personal` to `personal_events` (one chain per data subject), `secret` to `secrets`; the event
  store holds a reference in place of each personal or secret value.
- **R15-30:** PostgreSQL target: one transaction writes `personal_events`, `secrets` and
  `eventstore`. EventSourcingDB target: the order of 0003 §6 (PostgreSQL rows and an `outbox` row in
  one transaction under the data subject lock, then the EventSourcingDB write, then the outbox row
  deleted; on a lost precondition the command deletes its own rows).
- **R15-31:** A relay sends every outbox row older than OUTBOX_GRACE_MS; the event carries the
  outbox id, so after a lost precondition the relay tells "mine is stored" from "another came first"
  and deletes the orphans in the second case. A command on a data subject with an open outbox row
  waits for the relay first.
- **R15-32:** Reads join personal values from the newest event of each field in the subject's chain
  (the highest `position`); an erased chain joins as null.
- **R15-33:** `forget` deletes the chain and the secrets of the subject, adds the id to
  `forgotten`, and appends the model's forget event with the id only. Boot deletes the chains and
  secrets of every forgotten id before the app is ready (after a restore). The subject's sign-in
  account (`sign_in_accounts`, its sessions and tokens) and its personal files (0012 §6) are deleted
  after that write, not in its transaction: retried until done, and repeated at boot for every
  forgotten id. Whichever role completes the write (on EventSourcingDB the outbox relay may run in
  the worker) deletes them, so every app role mounts the same file store as the api, on both targets.
- **R15-34:** A `hash` secret is stored as Argon2id; an `encrypt` secret with AES-256-GCM under
  `SECRETS_KEY` from the environment, a fresh nonce per write. A missing `SECRETS_KEY` with an
  `encrypt` field exits 78.
- **R15-35:** Every PostgreSQL database of the app has two roles, neither a superuser (section D).
  The owner role owns the database and the schema and makes the event store in a migrate step
  (`ops migrate`, run with the owner's credentials). The app role gets only what it needs: SELECT
  and INSERT on `eventstore`, no UPDATE, DELETE or TRUNCATE there, and it cannot GRANT itself more;
  it keeps CREATE on the schema for its runtime tables, and has DELETE on `personal_events`,
  `secrets`, `outbox`, `sessions` and the custom field index. From 0.5 `ops migrate` only changes
  the schema: it skips the SECRETS_KEY check and the migrate service gets no key, while the api,
  the worker and every other verb still exit 78 (or 3 MISCONFIGURED) without one.
- **R15-59:** A 0007 boundary that compares a personal field finds the value by a keyed hash, never
  in the event payload (which holds only a reference). Each write of such a value also writes a row
  to `personal_lookup` (section D): the scope `<event type>/<field>`, the HMAC-SHA256 of the value,
  the data subject and the store event. The HMAC key is derived from `SECRETS_KEY`; a model with
  such a boundary does not start without it (exit 78). The hashed text is the value in Unicode NFC,
  in lower case for an e-mail field (0017 `email` or `format: email`); a value that is not a text is
  hashed as its JSON. The row is written with the personal value: on PostgreSQL in the append
  transaction, on EventSourcingDB with the outbox row (R15-30). The boundary reads the events whose
  rows hold the hash, with their personal values joined, and keeps the race guarantee of 0007 §5. On
  PostgreSQL the append checks under its lock that no event after the read position holds the hash.
  On EventSourcingDB the outbox write locks each hash and is a lost race when a row holds it that
  the boundary read did not see; a looked-up event that EventSourcingDB does not hold yet is a lost
  race too.
- **R15-60:** `personal_lookup` rows go with their chain: forget (R15-33), a custom field erasure
  (R15-41, R15-43) and an abandoned outbox row delete them in the same transaction. A forgotten
  value no longer counts in a boundary and can be used again.
- **R15-74:** The newest value per data subject, record and field is a row of `personal_newest`
  (section D), written in the same transaction as the `personal_events` row (on EventSourcingDB with
  the outbox row) as an upsert that keeps the higher `position`, and deleted with the chain by
  forget. Reads and the decide step join from that row, never from the whole chain (this changes
  how R15-32 reads, not what it answers). The record is the event store subject of the writing
  event, so two records of one data subject keep their own values. A write of personal fields counts
  per data subject; above PERSONAL_WRITES_PER_MIN in a minute the door answers 429
  PERSONAL_WRITE_LIMIT and writes nothing; a reaction waits instead.

- **R16-3:** From 0.5, on the EventSourcingDB target the app needs PostgreSQL also when the model has
  an `audit` or `audit-callers` annotation (R16-28), or `auth.yaml` sets `logout.backChannel`
  (R16-49). Boot exits 78 without `PG_URL` then, as in 0.4. An app with `audit` and no personal data
  opens its own PostgreSQL connection for the index in each process that needs it, and its boot
  step `audit index` exits 78 without `PG_URL`.

### custom fields and field types

From 0.4: 0003 section 8 and [0017](../proposals/0017-field-types.md).

- **R15-39:** Typed and custom fields are checked in the order of 0017 §2; each failing field is one
  issue, in schema order, custom fields after the model fields in the order of their definitions.
  When model fields and custom fields both fail, one answer holds all their issues.
- **R15-40:** Custom field values are stored as one `personal_events` chain per record and field,
  each event holding the value as `data.value`; the erasable index (a table per read model:
  record, field, `text_value`, `number_value`, `date_value`, `bool_value`, `list_value`) is fed
  only from those chains.
- **R15-41:** An erasure deletes chain, index row and search words in one PostgreSQL transaction;
  on a separate read store the erasure is retried until all are gone, and a query drops a value
  whose chain is gone.
- **R15-42:** A rebuild of a read model rebuilds its index from `personal_events`, never from the
  event store. `ops rebuild-index <read model>` does that by hand; a name that is no read model
  with custom fields exits 2 with UNKNOWN_READ_MODEL.
- **R15-58:** A refused custom field parameter (400 INVALID_PARAMETER) has a fixed message.
  Each message starts with the parameter:

  | case                              | message                                              |
  |-----------------------------------|------------------------------------------------------|
  | unknown field                     | `cf.<name> is not a custom field of <query>`         |
  | unknown field in `sort`           | `sort: cf.<name> is not a custom field of <query>`   |
  | field closed for filter           | `<parameter>: the custom field <name> does not filter` |
  | field closed for sort             | `sort: the custom field <name> does not sort`        |
  | operator does not fit the type    | `<parameter> does not fit a custom field of type <type>` |
  | parameter given twice             | `<parameter> is given more than once`                |
  | bad value                         | the message of a model parameter (0008): `<parameter> must be a number`, `... must be true or false`, `... must be a <type>` |
- **R15-81:** A list query over a read model with custom fields takes `facets`, repeatable and each a
  comma list of `cf.<name>`. The answer then holds, under `cf.<name>`, the counts of each named field
  by the rules of 0009 section 5: the row rule always applies (R15-15), a facet ignores only its own
  `cf.<name>` filter, and the counts cover all pages. A boolean counts as `"true"` and `"false"`, a
  list once per distinct value. A search index counts every facet field of the caller's tenant with
  or without the parameter; a plain list counts only the named ones. An item that is no custom field
  of the caller's tenant answers `facets: <item> is not a custom field of <query>`; a field whose
  definition does not say `facet: true` answers `facets: the custom field <name> is not a facet`.
  Both are 400 INVALID_PARAMETER with `details.parameter` `facets`.
- **R15-43:** The retention loop runs every RETENTION_SWEEP_MS and deletes chains older than their
  definition's `days`: a chain is older than N days when its newest value is. An end event deletes
  the fields marked `until` it in its own write. `erase-custom-field` takes `{record, id, name}`
  (the model document, the record's id, the field name); the tenant is that of the caller of the
  record's first event.
- **R15-67:** The store hooks of custom fields know the tenant of a record (the caller of its first
  event, as in R15-43). An end event erases only the fields that the record's own tenant marks
  `until` it. The retention loop sweeps each tenant's `days` definition on its own and erases only
  that tenant's records; there is no union over tenants and no shortest retention across them.
- **R15-44:** A select sorts by its option order; a record without a value sorts last in both
  directions.
- **R15-45:** A `pattern` is refused at definition (or generate) time when it is not linear; at
  run time it has PATTERN_LIMIT_MS.
- **R15-46:** `phone` is normalised to E.164 with the region of the field, `email` lowers the
  domain, `datetime` is stored in UTC with the precision of the field.
- **R15-85:** A value that the type's own check of 0017 section 1 refuses (a control character in a
  `text`, an e-mail without a domain, an unknown phone number, a date that is no calendar day, a
  location out of range ...) is an issue with rule `type`, like a value of the wrong JSON type; a
  `url` adds the allowed schemes as `limit`. A keyword or an option names itself (`maxLength`,
  `options`, `to`).
- **R15-86:** A `datetime` is stored and answered in UTC as `YYYY-MM-DDTHH:MM:SSZ`, without a
  fraction (the precision is `second` or `minute`; a `minute` value ends in `:00Z`).
- **R15-87:** Every id of a `link` field (model or custom) names a record of its `to` aggregate: one
  with at least one event. A missing one is an issue with rule `to` and `limit` the aggregate, in
  the same 400 as the other issues of the body (R15-39). An id that is no safe id never names one.
  That the caller also passes the row rule of the query showing the `to` records (the other half of
  0017 section 4) is not part of 0.4.
- **R15-88:** An app whose model has custom fields but no `custom-fields` context (no callers or no
  `role-admins`) defines no field: every name in the custom fields object of a command from outside
  is an issue with rule `unknown`, a value that is no object is rule `type`; an empty object passes.
- **R15-89:** A custom field definition and a tenant type take `check`, one boolean 0002 expression
  over `value` (0017 section 1). `define-field`, `change-field` and `define-type` refuse one that does
  not parse, reads another name than `value` (or a quantifier's variable), uses a filter or a
  function outside the 0002 list, or is not a text of 1 to 500 characters: 400 rule `check`. The app
  parses it while it runs and interprets it, never compiling it to code; a `date` or `datetime`
  value compares as an instant. A false or null answer is the issue rule `check`, after the
  keywords (R15-39); a tenant type's check holds for each field of it, before the field's own.
- **R15-90:** A custom field may be of type `file` or `image` (options `upload-max`, `file` also
  `kind`), as a model field may. A multipart door of its record takes it as the file part
  `<property>.<field>` (`customFields.logo`), checked like a model upload field (413 above its
  `upload-max`, 415 for a wrong kind) and stored as a file id in the custom value. A custom upload
  value given as text, in a JSON body or in the JSON of the `customFields` part, is 400 rule
  `upload`: only a file stored by the same request fills it.
- **R15-56:** A named type resolves to its base type with the stricter of each option from the type
  and the field; model types come from `*.fieldtypes.yaml`, tenant types from the `custom-fields`
  context, and a model field resolves only model types. A failing issue adds `type` and `message`.

### files

From 0.4: [0012](../proposals/0012-uploads.md).

- **R15-47:** File parts are counted while read; at `upload-max` the read stops and answers 413.
  The whole request is limited to the sum of the limits plus MAX_BODY_BYTES.
- **R15-48:** The kind is detected from the first FILE_SNIFF_BYTES only.
- **R15-49:** A file is stored pending, kept after the event is stored, deleted when the command is
  refused or failed; pending files older than PENDING_FILE_MS are swept at boot and every hour.
  Keeping or dropping a file has one owner, the HTTP door: a reaction carries no files and the
  write path neither keeps nor drops them.
- **R15-50:** `GET /files/<id>` answers a kept file only to a caller who passes the actor list
  (custom roles included) and the row rule of a query whose read model holds the id, or to anyone
  when the file is public; else 403 ACCESS_DENIED with `details.door` `files`. A public file carries
  `Cache-Control` FILE_PUBLIC_CACHE, every other file `private, no-store` (R15-4).
- **R15-65:** A read model column that holds file ids carries the property annotation
  `esdm-extensions.io/file: "true"`. The read check of R15-50 asks only the marked columns. The
  lint refuses a column fed from an upload field of a projected event (same name) without the mark
  (0012-E7), and a mark that is not `"true"` or `"false"` or sits on a column that is not a string
  (0012-E8).
- **R15-66:** A personal upload field without `x-data-subject` on a create belongs to the record the
  create makes. When the body names no id, the door mints it (as the write side would) before it
  stores the file, and the command uses that id. So the file lies under
  `<tenant>/persons/<record id>/` and `forget` of the record deletes it. The lint refuses such a
  create whose command has no identity field (0012-E9).

### flags

From 0.4: the flags amendment of [0002](../proposals/0002-feel-rule-expressions.md#amendment-2026-12-13-flags).

- **R15-51:** The `url` flag source is read at most every FLAG_POLL_MS; a failed read keeps the
  last values and marks `flags: degraded` on `/health`. A door gate is read once per request, a
  reaction gate once per event, and both decisions are final. Until the first read of the source
  succeeds, a gated door answers 503 STARTING. A process that serves HTTP from several isolates
  (workers) reads FLAGS_URL in one of them, which hands the values, `ready` and `degraded` to every
  HTTP worker after each read; no worker polls on its own, so after a read every door of the process
  answers for the same values.

### dev console

From 0.4: additions to [1003](../proposals/1003-domain-console-contract.md).

- **R15-83:** A `GET /_dev/events` row carries `metadata`, the set parts of the event's metadata
  (`correlationid`, `causationid`, `caller` of R15-12), and leaves the field out when none is set.
  The row shape of 1003 stays as it is otherwise.
- **R15-84:** An app with personal data (0003) serves, with `DEV_CONSOLE=true` only (else 404 like
  the rest of `/_dev/*`): `GET /_dev/personal/<subject>` (the subject's chain, oldest first, one
  entry per `personal_events` row: `id`, `subject`, `type`, `time`, `data`, `predecessorhash`,
  `hash`, `eventId`); `POST /_dev/verify-secret` `{key, candidate}` answering `{value: boolean}`;
  `POST /_dev/advance-clock` `{minutes?, days?}` (numbers of at least 0) that moves the process's
  test clock ahead and runs the retention sweep (R15-43) at the new time, answering `{ok, now,
  erased}`; `POST /_dev/rebuild-read-models` that rebuilds every custom field index from
  `personal_events` (R15-42), answering `{ok, rebuilt}`; `POST /_dev/replay` that loads every
  subject of the event store with its personal values joined, answering `{ok, events, stored}`
  (`ok` when every stored event loads); `POST /_dev/verify-hashes` with the report of `ops verify`
  (R15-37) and `ok` = `intact`. A body that breaks its shape is 400.
- **R15-94:** In an app with own sign-in, `POST /_dev/advance-clock` also moves every stored time of
  the sign-in tables (`sessions`, `sign_in_tokens`, `sign_in_failures`, `sign_in_mails`,
  `sign_in_accounts`) back by the same span, so waits, windows and token and session lifetimes run
  out as if that time had passed. An access token already issued keeps its `exp`.

From 0.5, an app with a runtime part of 0.5 has one app clock: every rule that measures time (buckets, challenges, codes,
not-before rows) reads it, and while `DEV_CONSOLE=true` so do the token checks of `iat`, `exp` and `nbf`. In production it is
the system clock. Such an app serves `POST /_dev/advance-clock` also without personal data; the body may also be
`{seconds}`, a whole number from 1 to 86 400 (never beside `minutes` or `days`), and the step moves the app clock of every
isolate of the process through its main isolate. The answer is `{ok, now}`, with `erased` where R15-84 sweeps. A restart
sets the app clock back to the system clock.

From 0.6, in an app with a part of 0.6, the step is shared by the processes of the app: `advance-clock` stores the lead in
the read store collection `dev_clock` (it never moves back), and every process takes it at boot and, in the roles `worker`
and `all`, every CLOCK_FOLLOW_MS, so the scheduler, the delivery retries, the job expiry and the timers of the process
managers of the worker read the time the api moved. The scheduler of 0013 has a dev door of its own (R17-13).

### client contract

From 0.4: [1004](../proposals/1004-client-contract.md).

- **R15-52:** The generator writes `openapi.json` for every app, also one that uses none of the 0.4
  proposals; the app serves the same bytes at `GET /openapi.json` in every mode, `Cache-Control:
  public, max-age=60`. Like `modules.json`, the file is an allowed difference when generated outputs
  are compared. `info.version` is the generator version plus the first 12 hex digits of the SHA-256
  of the contract itself (the document without `info.version`), not of the model files.
- **R15-53:** Every operation lists exactly the answers of section A that its door can give. In an
  app with `auth.yaml` every operation lists 401 (an invalid token fails on any door); every command
  lists 413 (R11-20).
- **R16-2:** From 0.5 every operation also lists the answers of 0.5 its door can give: a limited
  operation 429 with `Retry-After`, `RateLimit` and `RateLimit-Policy`, the two `RateLimit` headers
  on its success answer, and the extension `x-rate-limit` `{door, count, windowS, burst, key}` as the
  model and the generator's settings file give it (a deployment's own RATE_LIMITS_FILE may differ);
  a challenge door 428 CHALLENGE_REQUIRED, 403 CHALLENGE_FAILED and the header parameter
  `X-Challenge`; a `needs-factor` operation 401 FACTOR_REQUIRED; an upload operation 422
  FILE_INFECTED and 503 SCAN_UNAVAILABLE (the scan is a deployment switch, so always); the audit,
  factor, passkey, challenge, lock and back-channel doors with their answers of section 2 and the
  schema components `AuditEntry`, `AuditPage`, `TokenPair`, `FactorChallenge`. A code that shares
  its status with an older answer (FACTOR_REQUIRED, CHALLENGE_FAILED, BUSY, SCAN_UNAVAILABLE) widens
  that answer's description and headers; `/auth/sign-in` answers 401 as `anyOf [Error,
  FactorChallenge]`.

### rate limits

From 0.5: the rate limits of the [1002 rate limits and framing amendment](../proposals/1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing) (§1 to §5).

- **R16-5:** A `command` or `query` may carry `esdm-extensions.io/rate-limit` (`<count>/<window>`,
  a whole count of at least 1 and a window of RATE_WINDOWS), `esdm-extensions.io/rate-burst` (a
  whole number of at least 1, default the count) and `esdm-extensions.io/rate-key` (a comma list of
  `caller`, `tenant`, `address`, default `caller`). The same three on the `domain` document are the
  default of every door that has none. The generated doors take the domain default under these door
  names: `auth/<verb>` for each `/auth/*` route (`auth/sign-in`, `auth/sign-in/factor`, ...),
  `files`, `audit`, `audit-callers`, `access/<command>` (the doors of roles and acting sessions),
  `custom-fields/<command>`. A model without any rate annotation and without a settings file
  (R16-9) limits nothing.
- **R16-6:** A bucket holds at most `burst` tokens and starts full. It refills `count` tokens per
  window, evenly and continuously (a fractional token count, refilled at each look from the time
  since the last one, on the app clock). A request takes one token. With fewer than one token left
  the request is refused (R16-11) and takes none.
- **R16-7:** The key of a bucket is `<door>|<kind>|<value>`: `caller` is `caller.subject`, or the
  client address (R15-71) for an anonymous caller; `tenant` is `caller.tenant`, or the `caller` key
  without a tenant; `address` is the client address. With several kinds the request needs a token
  from each bucket and takes one from each only when all have one.
- **R16-8:** The buckets of one API process live in its main isolate; every HTTP isolate of the
  process asks the main one by message, so the process counts as one. Processes do not share
  buckets: the real limit is the count times the number of API processes. Buckets are memory only,
  lost on a restart, never in a store; `RATE_LIMIT_STORE` set to anything but `memory` exits 78.
  The main isolate drops a bucket that has been full for one window. With limits, `GET
  /_dev/catalog` (1003) adds `limits`: one entry per door, sorted by door, `{door, limit: {count,
  window, burst, key, store: "per process"} | null, challenge: {replay: "per process"} | null}`,
  with the settings file applied.
- **R16-9:** The settings file is `RATE_LIMITS_FILE`, default `rate-limits.yaml` in the app folder;
  the generator copies it from `<model>/../rate-limits.yaml` or `<model>/../wiring/rate-limits.yaml`
  as it copies `auth.yaml`. Its keys: `rate-limits.default` (`<count>/<window>`; it replaces the
  domain limit and its burst, which becomes its count, while the domain's `rate-key` stays),
  `rate-limits.doors.<door>` (`{limit, burst, key}`, or `limit: off`, which switches that door's
  limit off), `rate-limits.tenants.<tenant>.factor` (a whole number of at least 1 that multiplies
  count and burst of every bucket keyed by that tenant, and of `caller` buckets of callers of that
  tenant), and `rate-limits.challenge.doors` (a list, R16-15). A door entry wins field by field over
  the door's annotations: a missing burst is the count of the limit that applies, a missing key is
  the door's own, then the domain's, then `caller`. With own sign-in the file accepts every `auth/*`
  door name of 0.5, whether or not the app serves that door. A door name the app does not have, an
  unknown key or a bad value exits 78 with the path of the bad entry.
- **R16-10:** The rate check runs after the token check (R16-1). Never limited: `/health`,
  `/health/*`, `/openapi.json`, `/.well-known/*`, `/_dev/*`, and every command sent by a policy, a
  process manager or a timer. An inbound route (0010) is the door `inbound/<route>`; it has no rate
  annotations in the model and gets a limit from the settings file only, whose only key for it is
  `address`: any other key there exits 78.
- **R16-11:** An empty bucket answers 429 RATE_LIMITED (section 2) with `Retry-After` and
  `details.retryAfter`, both the whole seconds until one token is back, rounded up, at least 1, and
  the message `<door>: too many requests, retry in <n> s`. Every answer of a limited door, refused
  or not, carries `RateLimit-Policy: "<door>";q=<count>;w=<window in s>` and
  `RateLimit: "<door>";r=<whole tokens left after this request>;t=<s until the next token>`, for
  the bucket with the fewest tokens when there are several; `t` is 0 when the bucket is full and
  else the whole seconds until the next token, rounded up, at least 1.
- **R16-12:** A refusal logs one line at info level with the door and the key kinds, never a key
  value.

### framing

From 0.5: §6 of the [1002 rate limits and framing amendment](../proposals/1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing).

- **R16-13:** In an app with a runtime part of 0.5, without `FRAME_ANCESTORS`, every answer of the
  app (JSON, files, errors, `/health`) carries `X-Frame-Options: DENY` and a
  `Content-Security-Policy` whose `frame-ancestors` directive is `'none'` (API_CSP of R15-78,
  unchanged). The app sets `DENY`, never the `SAMEORIGIN` of a framework default. `FRAME_ANCESTORS`
  is in `.env.example` and in the compose file of every such app.
- **R16-14:** `FRAME_ANCESTORS` is a space list of origins: `https://host` (an optional port), a
  host with one leading wildcard label (`https://*.host.example`), or `'self'`. Set, every answer
  except `/_dev/*` carries `frame-ancestors <the list>` in its policy (API_CSP becomes
  `default-src 'none'; frame-ancestors <list>`) and no `X-Frame-Options`. An empty value or
  `'none'` alone counts as unset. An entry that is not `https` (except `http://localhost` with an
  optional port while `DEV_CONSOLE=true`), a bare `*`, a path, a query, or `'none'` beside other
  entries exits 78 when the HTTP module loads, before any store opens. `/_dev/*` always answers
  `frame-ancestors 'none'` and `X-Frame-Options: DENY`.

### challenge

From 0.5: the proof of work of §9 of the [1002 rate limits and framing amendment](../proposals/1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing).

- **R16-15:** A door takes a challenge when it carries `esdm-extensions.io/challenge: "true"` or is
  named in `rate-limits.challenge.doors` (R16-9). Only doors without a token: a model command or
  query without `actors` (open, or `actors: [anonymous]`), the register command, `auth/sign-in`,
  `auth/sign-in/factor`, `auth/reset-request`, `auth/passkey/sign-in`. The mark on a gated door is
  1002-E5; a gated door named in the settings exits 78.
- **R16-16:** `GET /challenge?door=<name>` answers 200 with `Cache-Control: no-store` and the ALTCHA
  challenge `{algorithm: "SHA-256", challenge, maxnumber, salt, signature}`: `salt` is 12 random
  bytes as hex followed by `?door=<name>&expires=<unix seconds>`, `expires` now plus CHALLENGE_MS;
  `maxnumber` is CHALLENGE_COST; a secret number in `[0, maxnumber]` is drawn; `challenge` is the hex
  SHA-256 of `salt` + the number as decimal text; `signature` the hex HMAC-SHA256 of `challenge`
  under CHALLENGE_HMAC_SECRET. A door that takes no challenge is 400 INVALID_PARAMETER. The route
  is the door `challenge`, limited by CHALLENGE_RATE unless `rate-limits.doors.challenge` says
  otherwise.
- **R16-17:** On a challenge door the header `X-Challenge` holds base64 of the JSON
  `{algorithm, challenge, number, salt, signature}`. Missing or not decodable: 428
  CHALLENGE_REQUIRED. It passes when the signature is the HMAC of `challenge`, `challenge` is the
  SHA-256 of `salt` + `number`, `number` is at most CHALLENGE_COST, the salt's `door` is this door
  and its `expires` is after now (app clock), and its id (the SHA-256 of `challenge`) was not used
  before; else 403 CHALLENGE_FAILED. The comparison of the signature is constant time. The solution
  never travels in the body, so a multipart door works the same. A reaction is never challenged.
- **R16-18:** A used id is kept until its `expires`, in a map of the API process's main isolate
  (as the buckets, R16-8), at most USED_CHALLENGES_MAX ids. When the map is full of unexpired ids,
  the request answers 503 BUSY with `Retry-After: 1` and the id is not used up.
- **R16-19:** CHALLENGE_COST may be set from 1 to 1 000 000; below CHALLENGE_COST_MIN only with
  `DEV_CONSOLE=true`. It is checked at boot in every app with a limit or a challenge, and a bad
  value exits 78. An app with a challenge door needs `CHALLENGE_HMAC_SECRET`, at least 32 bytes:
  hex when it is an even run of at least 64 hex digits, else base64 (standard or URL-safe); without
  it boot exits 78. There is no bypass header and no test token.

### key ring

From 0.5: the [0003 key ring and restore amendment](../proposals/0003-data-classes.md#amendment-2026-12-15-key-ring-and-restore). Every app with the personal store (0003: secrets, `forgotten`) gets the key ids, the boot check of R16-24, the forget replay of R16-26 and the `ops` verbs `rekey`, `forgotten-export` and `forgotten-import`.

- **R16-20:** `SECRETS_KEY` is the current key and `SECRETS_KEYS_OLD` an optional comma list of
  earlier keys; each is 32 bytes given as 64 hex digits or as strict base64 (padded and canonical:
  a character outside the alphabet, a wrong padding or unused bits that are not zero is an error).
  Spaces around a key and around a list entry are trimmed. A key that does not decode to 32 bytes,
  an empty list entry, or the same key twice in the ring exits 78, naming the setting, never a key.
- **R16-21:** Every root key gives three subkeys by HKDF-SHA256 (RFC 5869) with an empty salt:
  the AES-256-GCM key of `encrypt` secrets (info `esdm/aead/v1`, 32 bytes), the HMAC-SHA256 key of
  `personal_lookup` (info `esdm/lookup/v1`, 32 bytes), and the key id (info `esdm/key-id/v1`,
  KEY_ID_BYTES, written as lower case hex). The root key is used directly only to read rows of the
  0.4 format: there the AES key is the root key and the lookup key is HMAC-SHA256(root,
  `personal-lookup`).
- **R16-22:** `secrets` and `personal_lookup` get a nullable column `key_id`. Every new `encrypt`
  row and every new lookup row is written under the current key's subkeys with its key id; a
  `hash` row has none. Null means the 0.4 format. AES-GCM keeps a fresh 12-byte nonce per seal and
  the storage key as additional data (R15-34). The database functions that write lookups and
  secrets get a new version (R8-3), so a 0.4 process keeps calling the old ones during a rolling
  update.
- **R16-23:** A row with a key id opens under the ring key of that id. A 0.4 row is tried with the
  root key of each ring key, the current one first. A boundary over a personal field (R15-59)
  asks `personal_lookup` by scope and hash for every hash the ring gives (each ring key's lookup
  subkey and its 0.4 lookup key); it does not compare `key_id`, since hashes under different keys
  do not collide. So a known value is still found during a rotation.
- **R16-24:** Before ready, boot counts the rows per `key_id` in `secrets` (kind `encrypt`) and in
  `personal_lookup`; rows of the 0.4 format count under `legacy`. A key id that no ring key has
  exits 78 with the message `no key of the ring has the key id <id> (<n> rows)`, `<n>` the sum over
  both tables. When 0.4 rows exist, boot opens one 0.4 `encrypt` row, and recomputes one 0.4 lookup
  row from its personal value (the `personal_events` row of the same subject and `event_id`, the
  field of its `scope`, normalised as R15-59); when no ring key opens or matches it, boot exits 78
  with `no key of the ring opens the rows of the 0.4 format`.
- **R16-25:** `ops rekey` moves rows to the current key in batches of REKEY_BATCH: it opens and
  seals each `encrypt` secret again, and recomputes each lookup hash from its personal value. A
  row is updated only while its key id and its old value (secrets) or old hash (lookups) are
  unchanged (compare and set), so a row a live write changed in the meantime, also under an old key
  during a rolling update, is skipped and taken by a later batch. A secret no ring key opens, or a
  lookup row whose personal row is gone, stays where it is. It can stop at any point; a second run
  moves only what is left. Its answer is `{"verb":"rekey","moved":{"secrets":<n>,"lookups":<n>},
  "left":{"<key id or legacy>":<n>},"left_by_table":{"secrets":{"<id>":<n>},"personal_lookup":{"<id>":<n>}}}`,
  where `left` sums both tables and leaves out the current key; exit 0 when nothing of another key
  is left, else 1. `ops rekey --check` changes nothing and answers `{"verb":"rekey","check":true,
  "left":{...},"left_by_table":{...}}`, exit 0. Neither the event store nor the chain hashes of
  `personal_events` change.
- **R16-26:** Before ready, after R15-33, every role reads every event of the model's forget events
  (the events of commands marked `esdm-extensions.io/forget`) from the event store: on PostgreSQL
  one query on `eventstore` by `type`, on EventSourcingDB one EventQL query by type. The data
  subject is the last part of the event's subject (`aggregate_id` on PostgreSQL). For every subject
  not in `forgotten` it runs the erasure of R15-33 (chain, newest rows, secrets, lookups, files,
  sign-in account with its sessions, tokens and passkeys, and the not-before row of R16-48 where
  that table exists) and adds the id to `forgotten`. No event is written.
- **R16-27:** `ops forgotten-export <file>` writes `{"exportedAt": <ISO>, "forgotten":
  [{"subject", "at"}]}` with every row of `forgotten`, sorted by subject, and answers
  `{"exported": <n>}`. `ops forgotten-import <file>` adds each subject to `forgotten` (an existing
  row keeps its earlier `at`, a new row takes the list's `at`), runs the erasure of R16-26 for each,
  writes no event, and answers `{"imported": <n>, "new": <n>}`, `imported` counting the distinct
  subjects of the list. Both verbs read and write one folder only, `OPS_FILES_DIR` (default
  `/app/ops-files`, made in the image); the api and the worker never get that right. A path outside
  it, or an unreadable list, exits 1 with `BAD_FORGET_LIST` before any store opens, nothing
  imported.

### audit

From 0.5: the [0003 audit log amendment](../proposals/0003-data-classes.md#amendment-2026-12-15-audit-log). The index table is in [section 12](#12-stored-shapes-of-05).

- **R16-28:** An aggregate with `esdm-extensions.io/audit` (an actor list) gets the record audit door;
  `audit-access` (a boolean FEEL rule over `record` and `caller`, default `true`) and
  `audit-personal` (a boolean FEEL rule over `subject` and `caller`, default
  `subject = caller.subject`) refine it. The domain with `esdm-extensions.io/audit-callers` (an
  actor list) gets the caller audit door; `audit-callers-access` (over `subject` and `caller`,
  default `subject = caller.subject`) refines it. Without them there is no door and no
  `audit_index`. Each audited aggregate is listed in the door list of custom roles as
  `audit:<aggregate>` with its `audit` actors and `grantable: true`, so a role may open it.
- **R16-29:** `GET /audit/<context>/<aggregate>/<id>` takes `page` (default 1), `pageSize` (default
  AUDIT_PAGE_DEFAULT, maximum AUDIT_PAGE_MAX), `sort` (`-time` default, or `time`), `types` (one
  comma list of the aggregate's event names, as in the model), `from` and `to`
  (`YYYY-MM-DDThh:mm:ss[.fraction]Z` only; `from` inclusive, `to` exclusive). Any other parameter,
  a repeated one (`takes one value`), a value out of range or an unknown type is 400
  INVALID_PARAMETER with the message of a 0008 parameter. Checks in the order of R16-1: token, rate
  limit, actor list (`audit` actors or the custom role door), acting-as (allowed: the acted-for
  user's rights), the parameters, then `audit-access` with the record's state loaded as a command
  loads it (personal values joined). A refused actor list, a false rule, and a record without
  events (refused before the rule runs, whatever the rule says) are all the same 403 ACCESS_DENIED
  with `details.door` `audit`, so a wrong actor, an unknown id and a foreign id answer the same
  bytes; a FEEL error or a non-boolean answer is a 500 (R15-14). The answer is `{items, total}` read
  from the record's own stream in the event store, so a write is in it once its command answered.
  `Cache-Control: private, no-store`.
- **R16-30:** An entry is `{event, time, type, version, caller, changes}`: the store event id, its
  time, the event's name in the model (`profile-changed`, without the domain prefix of the stored
  type), `version` 1, the stored `caller` metadata (`subject`, `tenant`, and `realSubject` or
  `system` when set), and one `{field, value}` per data field of the event, in schema order. The
  value: a `none` field as stored; a `secret` field `{"secret": true}` always; a `personal` field
  whose `personal_events` row is gone `{"erased": true}`; a `personal` field the reader may see
  (`audit-personal` true for its data subject) the value this event wrote, never the newest value;
  else `{"masked": true}`. The row of the value is the one whose `event_id` belongs to the event:
  on PostgreSQL `personal_events.event_id` is `eventstore.id`; on EventSourcingDB it is the outbox
  id that every event of the write carries in its metadata. Per data subject an event takes the
  first row of its id, stored type and subject that no earlier event of the same write took, in
  stream order, so two events of one write never share a row. A custom field is listed as
  `customFields.<name>` and follows the personal rule with the record id as its subject. A file id
  is shown as the id.
- **R16-31:** `GET /audit/callers/<subject>` takes the same parameters (`types` over every event of
  the model) and answers the same entries plus `record` (`{context, aggregate, id}`), for the
  events whose `caller.subject` or `caller.realSubject` is `<subject>`, read from `audit_index`.
  Checks: token, rate limit, the `audit-callers` actors (a refusal is 403 ACCESS_DENIED with
  `details.door` `audit-callers`), an acting token refused with 403 ACTING_AS_REFUSED whether its
  acting session is open or closed, then the parameters and `audit-callers-access` (false: 403
  ACCESS_DENIED). Unless `<subject>` is the reader's own subject, only entries whose
  `caller_tenant` is the reader's tenant are listed; a reader without a tenant sees only their own
  entries. An entry of an aggregate without `audit` lists every field that is not `none` as
  `{"masked": true}`.
- **R16-32:** `audit_index` is fed on both targets by the subscription `audit-index`, which starts at
  the beginning, takes every event type of the model's aggregates, keys its lanes by store subject
  and has the durable cursor of every subscription (1002 §7). Each row is inserted with
  `ON CONFLICT (event_id) DO NOTHING`, so a replay writes nothing twice. Every column comes from the
  event store (`data_subjects` from the `$personal` references of the stored data), never from a
  chain: `type` is the stored type, `position` the store event id as a number, and `record_tenant`
  the caller tenant of the subject's first indexed event, else the row's own. It holds ids only and
  `forget` does not touch it. The caller door answers what the subscription has applied.
- **R16-33:** `ops rebuild-audit-index` deletes every row of `audit_index` and refills it in one pass
  over the event store with the same inserts as R16-32, while the subscription may write beside it;
  it answers `{"rebuilt": "audit-index", "rows": <n>}`, `rows` counting the model events the pass
  read. Before the table exists (the app never started) it exits 2 with `NO_AUDIT_INDEX`; an app
  without `audit` has no such verb (usage, exit 64).
- **R16-34:** After `forget` the entries of the subject stay with their time, type, caller and
  `none` values; its personal values answer `{"erased": true}` for every reader.

### second factor

From 0.5: the [0004 second factor amendment](../proposals/0004-actors-and-access.md#amendment-2026-12-15-second-factor). The new columns are in [section 12](#12-stored-shapes-of-05).

- **R16-35:** `esdm-extensions.io/needs-factor: "true"` on a gated command or query: after the rate
  check (R16-1), a token that does not pass `claims.factor` (R16-36) answers 401 FACTOR_REQUIRED
  with `WWW-Authenticate: ` FACTOR_HEADER, plus `, acr_values="<the acr values, space separated>"`
  when the rule names `acr`. An acting token passes only when the token itself shows the factor (it
  was issued to the real person). A reaction is not checked.
- **R16-36:** `auth.yaml` `claims.factor` is `{amr: [values]}` (passes when the token's `amr` list
  holds one of them) or `{acr: [values]}` (passes when the token's `acr` string is one of them).
  Both keys, an empty list or a value that is not a string is 0004-E5 and exits 78. In `issue`
  mode the default is `{amr: [mfa]}`; in `key` and `issuer` mode there is none, and a model with a
  `needs-factor` door and no `claims.factor` is 0004-E16.
- **R16-37:** In `issue` mode, with an own token: `POST /auth/factor/totp/start` (no body) stores a
  new 20-byte secret as the `encrypt` secret `<aggregate>/<account>/totp-pending` and answers
  `{"uri": "otpauth://totp/<audience>:<sign-in name>?secret=<base32, no padding>&issuer=<audience>&algorithm=SHA1&digits=6&period=30"}`
  (409 FACTOR_ON when TOTP is on). `POST /auth/factor/totp/confirm {code}` checks the code against
  the pending secret, moves it to `<aggregate>/<account>/totp`, sets `sign_in_accounts.totp_step`
  to the step of the code, answers `{"recoveryCodes": [...]}` (R16-40) and ends every other session
  family of the account (409 FACTOR_OFF without a pending secret). `POST /auth/factor/totp/remove
  {code}` with a current code deletes the secret, the recovery codes and `totp_step`, and ends every
  other session family. A wrong code on confirm, remove or recovery renew is 400 INVALID_INPUT rule
  `code` and counts one failure of the account's name key only (R15-23, R15-70). No event is
  written. These doors check the token, the rate limit, the `mfa` need of R16-42, an acting token
  (403), then the body fields, then the state (409), so a token without `mfa` on an account that
  has a factor answers 401 FACTOR_REQUIRED before FACTOR_ON. An app in `issue` mode boots only with
  a `SECRETS_KEY` that decodes (exit 78 otherwise), also when the model keeps no `encrypt` secret.
- **R16-38:** TOTP follows RFC 6238 with TOTP_PARAMS: HMAC-SHA1, 6 digits, a 30 s step from the
  Unix epoch, one step of drift either way, on the app clock. A code is accepted only for a step
  above `sign_in_accounts.totp_step`, which is then set to that step in the same statement (compare
  and set), so a code is never accepted twice, also not by two parallel requests.
- **R16-39:** `POST /auth/sign-in` with the right password for an account with TOTP on answers 401
  FACTOR_REQUIRED with `details.challenge` (32 random bytes as base64url, stored as SHA-256 in
  `sign_in_tokens` with purpose `factor`, valid FACTOR_CHALLENGE_MS, single use) and
  `details.methods` `["totp", "recovery"]`; that try gives its count back on the name and the
  address key but does not clear the name's counter. `POST /auth/sign-in/factor {challenge, code}`
  or `{challenge, recoveryCode}` uses the challenge up on any try and counts like a sign-in (check
  and count first). Right: the token pair of a sign-in, the name's counter is cleared and the
  address gets its try back. Wrong, used or expired: 401 SIGN_IN_FAILED, counted per name and per
  address (R15-23); an unknown challenge counts under the address only. The Argon2id cap (R15-73)
  is not touched by this step.
- **R16-40:** Confirm and `POST /auth/factor/recovery/renew {code}` (a current TOTP code) answer
  RECOVERY_CODES new codes, once: each 80 random bits as 16 lower case base32 characters (RFC 4648
  alphabet) in four groups of four joined by `-`. They are stored as the SHA-256 of the code
  without `-`, spaces and case, in `sign_in_tokens` with purpose `recovery` and `expires_at`
  `infinity`, single use. A new set deletes the old one. A recovery code is compared after the same
  folding.
- **R16-41:** An own access token carries `amr` (RFC 8176): `["pwd"]` after a password only,
  `["pwd", "otp", "mfa"]` after a TOTP code, `["pwd", "mfa"]` after a recovery code, `["swk",
  "mfa"]` after a passkey. `sessions.amr` is written on the first row of a family, and a refresh
  issues the family's `amr`; a family started before 0.5 has none and issues `["pwd"]`. The
  default factor rule (R16-36) passes every value list that holds `mfa`.
- **R16-42:** On an account that has a factor (TOTP on or a passkey), TOTP start, passkey
  registration and recovery renew need an own token whose `amr` holds `mfa`; otherwise 401
  FACTOR_REQUIRED with the header of R16-35. The doors of R16-37 to R16-43 refuse an acting token
  (403 ACTING_AS_REFUSED).
- **R16-45:** In `issue` mode with `role-admins`, the `access` context gets `lock-account` and
  `unlock-account` (`POST /access/lock-account {account, reason}`, `POST /access/unlock-account
  {account, reason}`; `reason` 1 to 500 characters, an empty one 400 rule `minLength`), open to the
  role-admin actors, refusing an acting token. The account must be in `sign_in_accounts` with the
  caller's tenant; else 403 ACCESS_DENIED with the same body for an unknown and a foreign account.
  `lock-account` writes `account-locked {account, reason}` on the tenant's stream of the `access`
  context (one subject per tenant, as roles), then sets `locked_at` and ends every session family
  of the account; the check of R15-80 refuses its tokens on their next request. `unlock-account`
  writes `account-unlocked {account, reason}` and clears `locked_at`. Both answer `{"account":
  <id>}`. In `key` and `issuer` mode there is no lock door: the provider locks accounts, and R16-48
  ends live tokens.

### passkeys

From 0.5: §4 of the [0004 second factor amendment](../proposals/0004-actors-and-access.md#amendment-2026-12-15-second-factor).

- **R16-43:** Passkeys exist only with `issue.passkeys: {rpId, origins}` in `auth.yaml`; a missing
  `rpId`, an empty `origins` list, or an origin that is not a bare origin with `https` (or
  `http://localhost` with any port) is 0004-E17, and at boot an `http://localhost` origin without
  `DEV_CONSOLE=true` exits 78. Doors: `POST /auth/passkey/register-options` and
  `/auth/passkey/register` (own token), `POST /auth/passkey/sign-in-options` and
  `/auth/passkey/sign-in` (open). They follow the WebAuthn Level 3 ceremonies with attestation
  `none`, `userVerification: "required"`, resident keys preferred, the algorithms ES256 and RS256.
  `register-options` answers the creation options JSON itself: `rp {id, name}` (the name is the
  audience), `user {id, name, displayName}` (`id` the base64url SHA-256 of the account id, the names
  the sign-in name), `challenge`, `pubKeyCredParams` ES256 then RS256, `timeout`
  FACTOR_CHALLENGE_MS, `excludeCredentials`, `authenticatorSelection {residentKey: preferred,
  requireResidentKey: false, userVerification: required}`, `attestation: none`;
  `sign-in-options` answers `{challenge, rpId, timeout, userVerification: required,
  allowCredentials: []}`; the options doors take the body `{}`. `register` and `sign-in` take the
  credential's Level 3 JSON (`id`, `rawId`, `type`, `response`, `clientExtensionResults`) as the
  whole body; `register` answers `{"credentialId": <base64url>}`. A challenge is 32 random bytes,
  stored as SHA-256 in `sign_in_tokens` with purpose `passkey`, single use (any try uses it up),
  valid FACTOR_CHALLENGE_MS; a registration challenge belongs to its account, a sign-in challenge
  is a row with the account `''`, and one kind never passes for the other. Registration takes only
  `fmt: none` with an empty `attStmt` and a COSE key of ES256 (P-256) or RS256 of at least 2048
  bits; anything else is 400 INVALID_INPUT rule `passkey` (issue path `response`). A sign-in checks
  the origin, the `rpId` hash, the UV flag, the signature, a sent `userHandle` against the
  credential's account, and that the signature counter rose (or both are 0); the new counter is
  written with compare and set on the old one, so of two parallel assertions with one counter
  value only one passes. It answers the token pair with `amr` `["swk", "mfa"]`. A passkey sign-in
  counts one try under the address key before its checks (R15-70) and a success gives it back; a
  failure is 401 SIGN_IN_FAILED. A new passkey ends no other session.
- **R16-44:** A passkey is a row of `sign_in_passkeys` (section 12), never an event; the table is
  made with the other sign-in tables in every 0.5 app with own sign-in. `forget` of the account,
  and so the forget replay of R16-26, deletes its passkeys, its `totp` and `totp-pending` secrets,
  `totp_step` and its `factor`, `recovery` and `passkey` tokens with the account (R15-33).

### token end

From 0.5: the [0011 early token end amendment](../proposals/0011-oidc-verification.md#amendment-2026-12-15-early-token-end).

- **R16-47:** In `key` and `issuer` mode, in an app that has PostgreSQL (R15-29, R16-3), the gate
  reads `token_not_before` for the token's `sub` after the signature and claims checks, and for an
  acting token also for `act.sub`. A token whose `iat` is before the row's `not_before` (whole
  seconds), or that has no `iat` while a row exists, is 401 TOKEN_INVALID with the body of R15-3.
  The read is one indexed lookup per request, with no cache; a table that does not exist reads as
  no row. An `issue` app has no such table: it ends tokens by their session family.
- **R16-48:** A row is written with `not_before` = the next whole second after the write
  (`floor(now) + 1`, on the app clock), so a token issued in the same second ends too, keeping the
  later time on a conflict, by: `forget` (after the forget write, retried until done, repeated at
  boot for every forgotten id), the back-channel door (R16-49), and `ops token-end <subject>`
  (answers `{"ended": <subject>, "notBefore": <ISO>}`; exit 2 with `NO_TOKEN_TABLE` in an app
  without the table). In dev mode `ops token-end` takes the app clock of the running api, and the
  system clock when no api answers. Rows are never swept.
- **R16-49:** With `logout.backChannel: true` (needs `issuer`, 0011-E8, and `logout.clientId`,
  0011-E9; the door exists only in `issuer` mode) the app serves `POST /auth/backchannel-logout`
  with an `application/x-www-form-urlencoded` body `logout_token=<JWT>` of at most 16 KiB. The
  logout token passes when its signature verifies with the issuer's key set (R15-10), `iss` is the
  issuer, `aud` holds `logout.clientId`, `iat` and `exp` are there and `exp` is not past
  (CLOCK_SKEW_S), `events` holds the key BACKCHANNEL_EVENT, `sub` is there, `nonce` is not, and its
  `jti` was not seen before (kept in `logout_jti` until its `exp`; spent rows are swept on each
  logout write). Then the row of R16-48 is written for `sub`, also for a subject the app does not
  know, so the answer tells nothing about which subjects exist, and the answer is 200 with an empty
  body and `Cache-Control: no-store`. Every failure, a body that is no form or too large and a
  `sid` without `sub` included, is 400 INVALID_INPUT LOGOUT_TOKEN_INVALID with `Cache-Control:
  no-store`; the reason is logged at info level. Before the issuer keys are loaded the door answers
  503 STARTING. The door takes the rate limit of `auth/backchannel-logout`.

### file scan

From 0.5: the [0012 safe downloads and scan amendment](../proposals/0012-uploads.md#amendment-2026-12-15-safe-downloads-and-scan).

- **R16-50:** Every answer of `GET /files/<id>` carries `Content-Security-Policy:` FILE_CSP,
  `X-Content-Type-Options: nosniff`, and, unless the stored type is one of INLINE_IMAGE_TYPES,
  `Content-Disposition: attachment; filename="<file id>.<ext>"` with the extension of
  FILE_EXTENSIONS for the stored type. It carries `Cross-Origin-Resource-Policy: same-origin`, and
  `cross-origin` only for a public file while `FILES_CORP=cross-origin`, also in dev mode; a value
  of `FILES_CORP` other than empty, `same-origin` or `cross-origin` exits 78.
- **R16-51:** With `UPLOAD_SCAN` set, each file part is scanned after its size and kind check and
  before its id is minted, within UPLOAD_SCAN_MS. Infected: 422 FILE_INFECTED naming the field and
  the signature; nothing is stored and the log line names the field, the signature and the caller,
  never the bytes. A scan error or timeout: with `UPLOAD_SCAN_FAIL=closed` (the default) 503
  SCAN_UNAVAILABLE with `Retry-After: <SCAN_RETRY_AFTER_S>` and nothing stored; with `open` the file
  is accepted and a warning logged. Unset, uploads behave as in 0.4. A value of `UPLOAD_SCAN` that is
  not `clamd://<host>:<port>` or `unix:///<path>`, or of `UPLOAD_SCAN_FAIL` other than `closed` or
  `open`, exits 78 before any store opens.
- **R16-52:** The built-in adapter speaks clamd `zINSTREAM`: chunks of at most SCAN_CHUNK_BYTES, each
  after a 4-byte big-endian length, then a zero length. `stream: OK` is clean, `stream: <name> FOUND`
  is infected with `<name>`, anything else (`INSTREAM size limit exceeded` included) is an error.
  The app starts while the scanner is down. `/health` keeps its shape and adds `uploads: "ok" |
  "degraded"` under `status`: `ok` when the scanner answered `PONG` to a `zPING` within SCAN_FRESH_MS
  or no scanner is set; the app pings every SCAN_PING_MS.

### security set

From 0.5: [1008](../proposals/1008-security-test-set.md).

- **R16-53:** Every app has a software bill of materials, `sbom.cdx.json` (CycloneDX 1.6 JSON). Since
  the generator writes no lock file, it is made in the image build: a build stage installs the
  dependencies and runs `deno task sbom`, which writes `/app/sbom.cdx.json` from the lock: one
  component per package of the lock (jsr and npm) and per module that `deno info` reaches from the
  entry points, each with its purl (jsr packages with the purl type `jsr`), its version and, where
  the registry gives one, its licence (npm packages from their `package.json`); plus the base image
  as one `container` component with its digest. It is checked with cyclonedx-cli.
- **R16-54:** The app has `deno task audit`: it runs osv-scanner, its version pinned by digest,
  over the SBOM (`scan source -L sbom.cdx.json`), offline with a local database folder
  (`OSV_OFFLINE_DB=<dir>`). A finding with a CVSS base score of at least AUDIT_FAIL_CVSS, or with no
  score, fails unless `security-waivers.yaml` in the app folder (or the file of `--waivers`) lists
  its id or an alias with a non-empty `reason` and an `until` date that is not past; an expired
  waiver fails again. Findings below the bar are listed in the report. A generator's own tests use a
  recorded scanner output, never the network. A waiver for a dependency the generator cannot raise
  ships with every app, with its reason and an `until` date.
- **R16-55:** The 1008 runner, which ships with the reference generator until a second generator
  needs it, passes every check in `generate` mode on the kit's two probe models (one in `issue`
  mode, one in `key` mode; each check names the one it runs on), on both targets. The set of 0.5 is
  the list of 1008 §3 plus these checks, each named after the test ID that proves it inside the
  generator: `R16-11.rate-limited`, `R16-13.frame-deny`, `R16-17.challenge-replay`,
  `R16-35.factor-required`, `R16-47.forget-ends-token`, `R16-50.download-headers`,
  `R16-29.foreign-record-403`. Limits of the runner: at most SECURITY_MAX_CONNECTIONS at once and
  SECURITY_CHECK_MS per check; a timing bound is checked on the 95th percentile.

### production setup

From 0.5: [1009](../proposals/1009-production-setup.md).

- **R16-56:** The generator writes for every app, beside the dev `compose.yaml`: `compose.prod.yaml`,
  `Caddyfile`, `ops/backup.sh`, `ops/restore-test.sh`, `ops/mongo-init.js`, `ops/clamd.conf`,
  `ops/caddy.Dockerfile`, and a section "Production" in the README with the restore runbook
  (R16-61) and the host timer lines of R16-59 and R16-60. Every password, token and key the file
  uses is named in its header and read as `${NAME:?}`; it needs `APP_DOMAIN` when it starts, not when
  it is generated (the app gets `APP_BASE_URL=https://${APP_DOMAIN}`).
- **R16-57:** The proxy is the official Caddy image pinned by digest, without plugins, on a network
  `edge` with the subnet PROXY_SUBNET and the fixed address PROXY_ADDRESS; the API container gets
  `TRUSTED_PROXIES=<PROXY_ADDRESS>/32`, never the whole subnet. Only the proxy publishes ports:
  80/tcp, 443/tcp, 443/udp. It redirects HTTP to HTTPS, gets certificates for `APP_DOMAIN` by ACME,
  sets `Strict-Transport-Security: max-age=<HSTS_MAX_AGE>`, takes no incoming `X-Forwarded-For` as
  trusted, sets `request_body max_size` per route (MAX_BODY_BYTES, or for an upload door the sum of
  its fields' limits plus MAX_BODY_BYTES), the server timeouts `read_header` PROXY_READ_HEADER_S,
  `read_body` PROXY_READ_BODY_S and `idle` PROXY_IDLE_S, and answers 404 itself for `/health`,
  `/health/subscriptions`, every other `/health/*` path except `/health/ready`, and `/_dev` with
  `/_dev/*`. Proxy and API get `ulimits.nofile` PROXY_NOFILE.
- **R16-58:** In `compose.prod.yaml` no store publishes a port. MongoDB starts with the root user
  `root` and `MONGO_INITDB_ROOT_PASSWORD`; `ops/mongo-init.js` makes the user `MONGO_USER` with
  `readWrite` on the app's database only, and the user `backup` with the built-in role `backup` and
  the password `MONGO_BACKUP_PASSWORD`. PostgreSQL has the owner and app roles of R15-35;
  EventSourcingDB its API token. Each store's data is on a named volume; the files of 0012 on
  `files-data`.
- **R16-59:** The service `backup` (profile `ops`, run by a host timer at BACKUP_SCHEDULE) runs in
  this order and stops at the first failure with a non-zero exit: (1) `mongodump --archive --gzip`
  of the app database as `backup`; (2) the event store: `pg_dump -Fc` of the event store database on
  the PostgreSQL target, or on EventSourcingDB its backup API (`create-backup`): a full backup on
  Sundays or when there is no chain yet, else an increment after the last backed up event, the
  chain kept in a `backup-state` volume, and an increment the store refuses starting a new chain
  with a full backup; (3) on EventSourcingDB, `pg_dump -Fc` of the PostgreSQL database; (4) `ops
  forgotten-export` (R16-27); (5) the `files-data` volume; (6) `restic backup` of all of it as one
  snapshot to `RESTIC_REPOSITORY` with `RESTIC_PASSWORD`, every snapshot holding the whole chain,
  then `restic forget --prune` with BACKUP_KEEP, and on Sundays `restic check`. It ends with one
  JSON line `{"ok", "snapshot", "parts": [{name, kind, bytes}]}`, `name` one of `eventstore`,
  `postgres`, `mongo`, `files` (the parts the target has), `kind` `full` or `incremental`. No key
  (`SECRETS_KEY`, `SECRETS_KEYS_OLD`, the signing key) is in a backup.
- **R16-60:** The service `restore-test` (profile `ops`, run by a host timer at
  RESTORE_TEST_SCHEDULE) restores the newest snapshot into a throwaway compose project
  `<project>-restore-test` made from `compose.prod.yaml` without ports, on a network of its own,
  runs `ops forgotten-import` of the snapshot's list and `ops verify`, boots the app against it until
  `/health/ready` is 200 (at most RESTORE_READY_S), prints one JSON line `{"ok", "snapshot",
  "verify": {"broken", "personalBroken"}}`, removes everything, and exits 0 only when `ok`. Both
  `backup` and `restore-test` are compose services with the Docker CLI and the Docker socket; restic
  runs in a helper container.
- **R16-61:** The runbook in the README orders a restore: stop the app; restore MongoDB, the event
  store, PostgreSQL and the files from one snapshot; `ops forgotten-import` of the newest forget
  list (which may be newer than the snapshot); end every session (`UPDATE sessions SET ended_at =
  now() WHERE ended_at IS NULL`, as the owner); boot. It names how long a retired key must stay in
  the secret store: as long as a kept snapshot holds rows of its key id.
- **R16-62:** The profiles `crowdsec`, `ratelimit`, `waf`, `scan` and `pitr` are off by default.
  `scan` (always present) adds `clamav/clamav` pinned by digest on the compose network, never
  published, with `ops/clamd.conf` setting `StreamMaxLength` to the largest upload limit of the model
  plus 1 MB, rounded up to whole MB, and sets `UPLOAD_SCAN=clamd://clamd:3310` on the API.
  `crowdsec`, `ratelimit` and `waf` build the Caddy image of `ops/caddy.Dockerfile` (one `xcaddy
  build` with the CrowdSec bouncer, a rate limit plugin and Coraza with the OWASP Core Rule Set, each
  plugin pinned to a tag that builds with the others); `PROXY_IMAGE` and the switches
  `PROXY_CROWDSEC`, `PROXY_RATELIMIT` and `PROXY_WAF` pick the snippets the Caddyfile imports.
  `pitr` adds pgBackRest with WAL archiving on the PostgreSQL target.

### schedule

From 0.6: [0013](../proposals/0013-recurring-jobs.md). Module `schedule`; the run document is in [section 13](#13-stored-shapes-of-06).

- **R17-4:** A `type: system` actor may carry `esdm-extensions.io/schedule`, `runs` (exactly one
  command of the domain), `runs-over` (optional, one query of the domain) and `mapping` (optional, a
  0005 context). The command's and the query's actor lists name the actor (0013-E3). Without `runs`
  nothing is scheduled (0013-W2).
- **R17-5:** The cron form is five fields and an IANA zone: minute 0-59, hour 0-23, day of month
  1-31, month 1-12, day of week 0-7 (0 and 7 Sunday). A field is `*`, a number, `a-b`, `*/n`,
  `a-b/n` or a comma list of these; no names. When both day fields are restricted a day matches
  either. A zone the runtime's time zone database does not know is 0013-E1.
- **R17-6:** Cron due times are wall times in the zone. A wall time that does not exist on a day
  (clocks skip) is due at the first instant after the gap; a wall time that occurs twice (clocks
  repeat) is due once, at its first occurrence.
- **R17-7:** `every Nm` (N 1 to 60) and `every Nh` (N 1 to 24) are due at every multiple of N
  minutes or hours since 1970-01-01T00:00Z.
- **R17-8:** The scheduler runs in the worker role (`APP_ROLE` `worker` or `all`), never in `api`.
  At start it computes for each scheduled actor the first due time strictly after the app clock's
  now; missed due times are not caught up. It sleeps until the due time, at most MAX_WAKE_MS at a
  time, then reads the clock again. A due time that comes while the actor's previous run still sends
  is skipped, with one warning line. Runs of different actors may overlap. A worker told to stop
  starts no run (R11-12).
- **R17-9:** A run with `runs-over` first reads every row of the query, page by page in the query's
  largest page size, as the caller `{system: <actor>, actors: [<actor>], subject: null, tenant:
  null}`, with the query's row rule applied as for any caller (R15-15), up to SCHEDULE_ROWS_MAX rows
  (more are left for the next run, with a warning line). Only then it sends the command, once per
  row, one after the other, through the ordinary command path (actor list, guards, boundaries; an
  access rule is skipped as for a reaction, R15-9). Without `runs-over` it sends once. The body is
  the 0005 mapping over the row's fields, or 0005's default (same-named row fields); `today()` and
  `now()` in it read the due time (UTC, as 0002). Each event carries the caller metadata `{system:
  <actor>, subject: null, tenant: null}`.
- **R17-10:** The causation of a scheduled command is `schedule:<actor>:<due time, ISO UTC with
  milliseconds>:<row id or ->`. A minted id comes from it (`minted_id`), and a second send with the
  same causation is a replay that writes nothing (1002 section 9). So two workers, a restart in a
  run, and the dev door on a past due time write each event once.
- **R17-11:** A run never halts. A refused command (400, 403, 409) counts as `refused` and logs one
  info line with the actor, the command, the row id and the error code. A transient failure is tried
  again with `delay(attempt)` of 1002 until the next due time, then counts as `failed`. Any other
  failure counts as `failed` and logs one error line. A send that is a replay counts as `repeated`.
- **R17-12:** Each run ends with one info line `scheduled <actor> <command> due=<time> rows=<n>
  sent=<n> repeated=<n> refused=<n> failed=<n>` and writes the actor's document in the read store
  collection `_schedules` (section 13). While the newest run of an actor has `failed` above 0,
  `/health` lists `{id: "schedule:<actor>", since: <its due time>, error: "<n> commands failed"}`
  under `degraded`; the status stays 200.
- **R17-13:** With `DEV_CONSOLE=true` the api serves `POST /_dev/run-schedule` `{actor, at}`: it
  runs the run of due time `at` at once, in the api process, by R17-9 to R17-12, and answers 200
  `{actor, command, due, rows, sent, repeated, refused, failed}`. An `actor` without a schedule or
  an `at` that is no due time of it is 400 (section 2).
- **R17-14:** With `DEV_CONSOLE=true`, `GET /_dev/schedules` answers `{items}`, one per scheduled
  actor in name order: `{actor, schedule, command, query, next, last}`, `query` null without
  `runs-over`, `next` the next due time on the app clock, `last` the `_schedules` document or null.
  The 1003 catalog lists the same without `next` and `last`. The client contract (1004) gains
  nothing.
- **R17-15:** In a run, a mapping that answers a field the command does not declare, or a body that
  fails the command's checks, is a refusal (400) of that row, never a halt.

### mail template

From 0.6: [0014](../proposals/0014-mail-content.md). Module `mailTemplate`.

- **R17-16:** A call of an outbound wiring file may carry `template: <file>`, a `*.mail.yaml` file
  in the same folder. Such files are templates, not wiring; one that no call names is 0014-E1.
- **R17-17:** The locale is picked from the value of `locale-from` (default `event.locale`):
  compared without case, a locale of the file with the same code, else one with the same primary
  language subtag (`de-AT` picks `de`), else `default-locale` (required, 0014-E4); a null or
  non-text value picks `default-locale`.
- **R17-18:** The body `from` expressions of a templated call read one more value, `mail`:
  `{subject, text, html, sender: {name, email}, locale}` (`html` null when the locale has none). The
  body must read `mail.subject` and `mail.text` (0014-E6); a call without `template` reading `mail`
  is 0014-E6 too.
- **R17-19:** A hole `{{ <expr> }}` is one 0002 expression over the call's context. Its text: null
  is empty, a text itself, a number or boolean its FEEL text, a date its ISO text, a list or context
  its JSON. In a subject, CR, LF and tab become a space. In `html` the hole's text is escaped (`&`
  `&amp;`, `<` `&lt;`, `>` `&gt;`, `"` `&quot;`, `'` `&#39;`); in `text` it is not. Rendering never
  fails at send time.
- **R17-20:** The mail is rendered before each attempt from the same event, so every attempt sends
  the same body with the same `Idempotency-Key` (R4-4). The rendered words, like every request body,
  are never logged (R9-20).
- **R17-21:** `sender.email` is a literal or `${NAME}`. With `${NAME}` unset or empty the call is
  not sent and fails with the reason `<NAME> is not set` (R11-24), which counts.
- **R17-22:** The personal values a hole reads are joined at render time (R15-61); an erased value
  is null and renders empty.

### notifications

From 0.6: [0020](../proposals/0020-notifications.md). Module `notifications`; the tables are in [section 13](#13-stored-shapes-of-06).

- **R17-23:** A `notification` document lives in a `*.notify.yaml` file beside the model, with the
  keys `on`, `when`, `tenant`, `recipients`, `notify-caller`, `template` and `channels` of 0020
  section 1, and lints by 0020-E1 to E8 and W1 to W3. Its template is a `*.notice.yaml` file beside
  it (0020 section 3).
- **R17-24:** The notification's tenant is the value of `tenant` (a 0002 expression over `event`,
  `caller`), else the tenant of the event's record (R15-67); null when neither gives one.
- **R17-25:** Recipients are the union of the rules, nulls and duplicates dropped: `subject` (the
  ids the expression answers), `actors` (every directory row of the notification's tenant that holds
  one of the actors; none when the tenant is null), `record-callers` (every distinct
  `caller.subject` of the record's earlier events). Then `caller.subject` and `caller.realSubject`
  are removed unless `notify-caller: true`.
- **R17-26:** The directory `notification_directory` has one row per (subject, tenant): its actors
  and `seen_at`. An authenticated request writes it at most once per NOTIFY_DIRECTORY_REFRESH_MS per
  row, after the answer, never for an acting token; a row grant (`role-grants`) and an own sign-in
  account (`sign_in_accounts`) write it when they are stored. A write that fails is logged and never
  fails the request.
- **R17-27:** The recipient's locale is the `notification_locales` row of the subject, else the
  template's `default-locale`. A `chat` and a `webhook` delivery use `default-locale`.
- **R17-28:** Each notification document has its own subscription on the event feed with a durable
  cursor (1002 section 7), id `notification:<name>`, in the worker role. On a first start it begins
  at the newest event, as a policy does. For each `on` event: `when` false is a skip (one counter,
  no log line); else it resolves the recipients and their channels (R17-29) and writes, in one
  PostgreSQL transaction, the inbox rows and one `notification_deliveries` row per outside delivery,
  with the unique key `<notification>:<event id>:<recipient or target id or ->:<channel>`; a key
  that exists is left as it is. Then the cursor moves. A failure before the commit follows 1002
  (transient retries, other failures count and halt this subscription only).
- **R17-29:** A recipient gets a personal channel (`inbox`, `mail`, `push`, `host-feed`) when it is
  `locked`, or when the subject's `notification_preferences` row says `on`, or, without a row, the
  channel's `default` is `on`. `chat` and `webhook` are per tenant and per subscription, never per
  person.
- **R17-30:** The delivery worker (worker role) sends pending rows whose `next_at` has come, at most
  NOTIFY_BATCH per pass, each rendered at send time (R17-32). Every call sends the row's key as
  `Idempotency-Key`. A transient answer (R11-7, or none) retries with `delay(attempt)` until
  NOTIFY_MAX_AGE_MS after `created_at`, then the row is `failed`; any other answer without 2xx
  counts, and the NOTIFY_ATTEMPTS-th makes it `failed`. A failed row logs one error line and halts
  nothing. `/health` shows `notifications: {pending, failed}` and a status 200.
- **R17-31:** `ops notifications retry <delivery key> | --failed` makes failed rows pending again
  with zero attempts; `ops notifications rewind <notification>` moves that subscription's cursor to
  the start, so the feed is read again and the unique keys write nothing twice. Both answer one JSON
  document. With `DEV_CONSOLE=true`, `GET /_dev/notifications` answers `{subscriptions:
  [{notification, behind}], pending, failed}`, `behind` the number of feed events the cursor has not
  passed.
- **R17-32:** The inbox stores references only: `notification_inbox` rows hold the notification, the
  event id, the recipient, the tenant, `created_at` and `read_at`. Title, text and link are rendered
  on each read (and each outside delivery at send time) from the event with its personal values
  joined, in the recipient's locale, with the holes of R17-19 (title as a subject). A personal value
  whose data subject is forgotten renders as the template's `erased` text of that locale (default
  `-`). A link path is prefixed with `APP_BASE_URL` when it is set. The item id is the UUIDv5
  (namespace as in `minted_id`) of `<notification>:<event id>:<recipient>`.
- **R17-33:** The inbox is not a read model: `ops rebuild`, a projection replay and the read model
  upgrade never touch the notification tables.
- **R17-34:** `GET /notifications` (a token is required, 401 without) answers `{items, total,
  unread}`, the caller's items newest first (`created_at`, then id): the rows of `caller.subject`
  whose tenant is null or `caller.tenant`. An item is `{id, notification, title, text, link,
  createdAt, readAt}`. Parameters `unread=true`, `page` (from 1), `pageSize` (1 to NOTIFY_PAGE_MAX,
  default NOTIFY_PAGE_DEFAULT); others are UNKNOWN_PARAMETER. The answer carries `Cache-Control:
  private, no-store`.
- **R17-35:** `POST /notifications/read` `{ids}` (1 to 100 ids) or `{all: true}` sets `read_at` of
  the caller's unread items among them, of the tenants R17-34 shows, and answers `{marked}`. Ids
  that are not the caller's are ignored, so the answer never tells whether an id exists.
- **R17-36:** `GET /notifications/preferences` answers `{locale, notifications: [{notification,
  channels: [{channel, on, locked}]}]}`: each notification whose recipient rules can reach the
  caller's actors (or that has a `subject` or `record-callers` rule), in name order, with its
  personal channels in the order `inbox`, `mail`, `push`, `host-feed`. `PUT` takes `{locale?,
  channels: [{notification, channel, on}]}`, stores the choices that differ from the default and
  deletes the others, and answers like `GET`. A locked channel set off is 409 PREFERENCE_LOCKED and
  stores nothing of the request; an unknown notification or channel, or a locale that is not a BCP
  47 tag, is 400.
- **R17-37:** An acting token (0004 section 7) may read `GET /notifications`; `read`, `preferences`
  (both methods) and the push doors refuse it with 403 ACTING_AS_REFUSED.
- **R17-38:** The 0016 stream takes the reserved type `notifications`: a stream opened with
  `types=notifications` sends each new inbox item of `caller.subject` (of the tenants R17-34 shows)
  as an SSE event named `notification` with the rendered item as JSON `data`, after its row is
  committed. A model event or aggregate named `notifications` is 0020-E8. This amends 0016 section
  1.

### mail channel

From 0.6: the mail channel of [0020](../proposals/0020-notifications.md), rendered with [0014](../proposals/0014-mail-content.md).

- **R17-39:** The `mail` channel's `call` (`<system>.<call>`) is an 0010 outbound call without
  `template`; its body reads the `mail` value of R17-18 with `subject` = title, `text` = the text,
  then an empty line and the link when there is one (`<text>\n\n<link>`), `html` the template's html
  or null, `locale`, `sender` null, and `to` = the recipient's address. The address is the `field`
  of the first row of the `address` query called as the recipient (subject, tenant and actors of the
  directory row) without parameters; else, with own sign-in, the sign-in name when it is an e-mail
  (0017 `email`). A recipient without an address is `skipped` with one info line. The call's retry,
  log and `Idempotency-Key` are 0010's, with the delivery key as the key.

### push

From 0.6: the push channel of [0020](../proposals/0020-notifications.md). Module `webPush`.

- **R17-40:** A model with a `push` channel needs `PUSH_VAPID_PRIVATE_KEY` (the base64url of the raw
  32-byte P-256 private key) and `PUSH_VAPID_SUBJECT` (a `mailto:` or `https:` URL); boot exits 78
  without them or with a bad value. A push delivery sends one Web Push message (RFC 8030) per
  subscription of the recipient: `POST` to the endpoint with the payload JSON `{id, title, body,
  url}` (`id` the item id of R17-32, `body` the text cut to NOTIFY_PUSH_TEXT_MAX code points, `url`
  the link or null), encrypted as one `aes128gcm` record (RFC 8291), the headers `TTL:
  NOTIFY_PUSH_TTL_S`, `Urgency: normal`, `Content-Encoding: aes128gcm` and `Authorization: vapid
  t=<JWT ES256 with aud = the endpoint's origin, exp now plus VAPID_TOKEN_S, sub>, k=<public key>`
  (RFC 8292). An answer 404 or 410 deletes that subscription and ends the row as `gone`, which is
  not a failure.
- **R17-41:** `GET /notifications/push-key` answers `{key}`, the VAPID public key (base64url,
  uncompressed point). `POST /notifications/push-subscriptions` takes `{endpoint, keys: {p256dh,
  auth}}`: the endpoint passes the URL check of a webhook URL (R17-44), `p256dh` is a P-256 point
  and `auth` 16 bytes, both base64url; at most PUSH_SUBSCRIPTIONS_MAX per subject (409
  LIMIT_REACHED). It answers `{id}`; the same endpoint again replaces the old row. `GET` answers
  `{items, total}` with `{id, origin, createdAt}`; `DELETE .../{id}` removes one of the caller's.
  The endpoint and keys are stored as one `encrypt` secret (R15-34), never logged and never
  answered.

### chat

From 0.6: the chat channel of [0020](../proposals/0020-notifications.md). Module `chatTargets`.

- **R17-42:** The chat target doors (`POST`, `GET`, `DELETE /notifications/chat-targets[/{id}]`) are
  open to the domain's `role-admins` actors and need a token with a tenant. `POST` takes `{platform,
  url, notifications}`: `platform` `slack`, `teams` or `mattermost`; `url` passes the URL check of a
  webhook URL (R17-44); `notifications` names notifications with a `chat` channel. At most
  CHAT_TARGETS_MAX per tenant. It answers `{id}`. `GET` answers `{items, total}` of the caller's
  tenant with `{id, platform, notifications, createdAt}`. The URL is an `encrypt` secret, never
  answered and never logged; a log line names the target as `chat:<id>`.
- **R17-43:** A chat delivery posts JSON to the target URL with the fixed bodies, in
  `default-locale`: `slack` and `mattermost` `{"text": "*<title>*\n<text>\n<link>"}` (the last line
  left out without a link); `teams` `{"type": "message", "attachments": [{"contentType":
  "application/vnd.microsoft.card.adaptive", "content": {"$schema":
  "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.4",
  "body": [{"type": "TextBlock", "text": "<title>", "weight": "Bolder", "wrap": true}, {"type":
  "TextBlock", "text": "<text>", "wrap": true}], "actions": [{"type": "Action.OpenUrl", "title":
  "Open", "url": "<link>"}]}}]}`, `actions` left out without a link. A post goes to each target of
  the notification's tenant that lists the notification.

### hand-offs

From 0.6: the webhook channel of [0020](../proposals/0020-notifications.md), delivered by [0015](../proposals/0015-outbound-webhooks.md).

- **R17-44:** The `webhook` channel writes one delivery row per notified event (target `-`). The
  worker renders it in `default-locale` and writes one row into the signed delivery queue of 0015
  (R17-60 to R17-64) for each subscription that lists `notification.<name>` and whose tenant scope
  (R17-57) holds the notification's tenant (R17-24): delivery id `<delivery key>:<subscription id>`,
  content type `application/cloudevents+json`, body a CloudEvent of type `notification.<name>` whose
  `data` is `{notification, title, text, link, locale, recipients}` (`recipients` the subject ids).
  Writing the queue rows makes the 0020 row `sent`; from then on signature, retry, order and halt
  per subscription are 0015's. A chat target URL and a push endpoint pass the URL check of a webhook
  URL (R17-52, R17-53: `https`, `http` only for a host in WEBHOOK_PRIVATE_HOSTS, no blocked range),
  and each send resolves and checks the address as R17-60 does. The `host-feed` channel is R17-156.

### notification data

From 0.6: personal data, stores and the client contract of [0020](../proposals/0020-notifications.md).

- **R17-45:** When a forget erases data subject X (R15-33), the app deletes, after that write,
  retried until done and repeated at boot for every forgotten id: the inbox rows, preferences,
  locale, push subscriptions (with their secrets), directory rows and pending or failed deliveries
  of recipient X. Items of other recipients that read X's values render X's values as `erased`
  (R17-32); an outside delivery rendered after the forget sends `erased` too.
- **R17-46:** The tables of section 13 live in PostgreSQL on both targets. On the EventSourcingDB
  target a model with a `notification` document needs `PG_URL` (boot exits 78 without), and a model
  with a `push` or `chat` channel needs `SECRETS_KEY` (R15-34).
- **R17-47:** The 1003 catalog lists each notification (`on`, `when`, `tenant`, the recipient rules,
  the channels). The client contract (1004) lists the doors of R17-34 to R17-37, R17-41 and R17-42
  with their answers of section 2 and the schemas `NotificationItem`, `NotificationPage`,
  `NotificationPreferences`, `PushSubscription`, `ChatTarget`. The rate limits of R16-5 apply to
  them under the door names `notifications`, `notifications/read`, `notifications/preferences`,
  `notifications/push-key`, `notifications/push-subscriptions`, `notifications/chat-targets`.
- **R17-48:** A template hole that reads a personal field on a channel that leaves the app to
  someone other than that field's data subject (`chat`, `webhook`, and `mail`, `push` or `host-feed`
  to `actors` or `record-callers` recipients) is 0020-W2. The webhook and chat channels send the
  finished text: what was sent cannot be called back by forget.

### webhooks

From 0.6: sections 1 and 2 of [0015](../proposals/0015-outbound-webhooks.md). Module `webhooks`; the tables are in [section 13](#13-stored-shapes-of-06).

- **R17-49:** An `event` with `esdm-extensions.io/delivers: "true"` is **deliverable**. The domain
  may list more as `esdm-extensions.io/delivers: <aggregate>.<event>, ...`. A name of the list that
  is no event of the model, and `delivers` on a document that is neither an event nor the domain, is
  an error (0015-E1, 0015-E3). A model without any `delivers` gets no webhook door, no stream door,
  no `webhook_*` table and no `webhooks` subscription. Module: generator.
- **R17-50:** The webhook doors exist only when the domain names `esdm-extensions.io/webhook-actors`
  (an actor list of 0004, never `anonymous`), and they are gated by it. A model with deliverable
  events and neither `webhook-actors` nor `stream-actors` (R17-67) has no door to deliver through
  and is refused at generation (0015-E4), as is `anonymous` in the list (0015-E5) and an app with
  `webhook-actors` but without `auth.yaml`. The door name is `webhooks` for rate limits (R16-5) and
  custom roles. Acting-as works as on any command (the acted-for user's tenant). Module: `webhooks`.
- **R17-51:** The webhook doors are `POST /webhooks`, `GET /webhooks`, `DELETE /webhooks/{id}` and
  `POST /webhooks/{id}/resume`. An EventSourcingDB app with them and no `PG_URL` exits 78 (as
  R16-3). Module: `webhooks`.
- **R17-52:** `POST /webhooks` takes `{url, types, secret?, secretEnv?, signatureHeader?,
  attempts?}`; any other key is an issue of its path. `url`: an absolute `https` URL of at most
  WEBHOOK_URL_MAX characters, without user info and fragment (`http` only for a host in
  WEBHOOK_PRIVATE_HOSTS). `types`: a list of 1 to WEBHOOK_TYPES_MAX distinct stored types
  (`<domain>.<aggregate>.<event>`) of deliverable events, or types a later proposal declares
  deliverable (0020 `notification.<name>`). `secret`: a text of 32 to 256 characters; `secretEnv`:
  the name of a variable that starts with WEBHOOK_SECRET_ENV_PREFIX and is set; both at once is an
  issue of `secret`. `signatureHeader`: a header name of at most 64 token characters, default
  WEBHOOK_SIGNATURE_HEADER, never one the app sets itself (R17-60). `attempts`: a whole number from
  1 to WEBHOOK_ATTEMPTS_MAX, default WEBHOOK_ATTEMPTS. A tenant (the caller's, or none) holds at
  most WEBHOOK_MAX_PER_TENANT subscriptions. Module: `webhooks`.
- **R17-53:** The URL check at the door: a host that is an IP literal in WEBHOOK_BLOCKED_RANGES, or
  the name `localhost`, is an issue of `url` with rule `url` unless the host is in
  WEBHOOK_PRIVATE_HOSTS (a comma list of host names from the environment, empty by default). The
  door does not resolve names; R17-60 checks the resolved addresses at each send. Module:
  `webhooks`.
- **R17-54:** A registration answers 200 `{id, url, types, signatureHeader, attempts, createdAt}`,
  and `secret` too when the body named neither `secret` nor `secretEnv`: then the app mints
  WEBHOOK_SECRET_BYTES random bytes, base64url without padding, and this answer is the only place
  they ever appear. A given or minted secret is stored as an `encrypt` secret (0003, the key ring of
  R16-21) under `webhooks/<id>`; a `secretEnv` registration stores the variable name only, and the
  value is read at each send. No secret appears in a log line, an event, a later answer or `/_dev`.
  The registration writes no event. Module: `webhooks`.
- **R17-55:** `GET /webhooks` answers `{items}`, the subscriptions of the caller's tenant (a caller
  without a tenant: those without a tenant), oldest first, each `{id, url, types, signatureHeader,
  attempts, state, position, lastError, since, createdAt}`; `state` is `running`, `retrying` or
  `halted`, `position` the store position of the last delivered event (null before the first),
  `lastError` the reason of R17-61 or null. No secret and no `secretEnv` name. `Cache-Control:
  private, no-store`. Module: `webhooks`.
- **R17-56:** `DELETE /webhooks/{id}` answers 200 `{id}` and removes the subscription, its secret
  and its pending deliveries in one transaction; an attempt in flight ends, its result is dropped.
  `POST /webhooks/{id}/resume` is the `ops retry` of R17-63 for the caller and answers 200 `{id,
  state}`; on a subscription that is not halted it changes nothing. An unknown id and an id of
  another tenant answer the same 403 ACCESS_DENIED. Module: `webhooks`.

### webhook payloads

From 0.6: what section 3 of [0015](../proposals/0015-outbound-webhooks.md) delivers.

- **R17-57:** A subscription receives an event only when its type is in the subscription's `types`
  and the event's record has the subscription's tenant: the record's tenant is the caller tenant of
  its first event (R15-67); a subscription without a tenant receives only events of records without
  a tenant. Module: `webhooks`.
- **R17-58:** The subscription `webhooks` (1002 §7: registry, durable cursor, halt at 3, `ops`)
  takes the deliverable event types, starts at the end on a first start, and for each event writes
  one delivery row per matching subscription that exists when it handles the event, keyed by
  (subscription, delivery id = the store event id) and inserted with `ON CONFLICT DO NOTHING`, so a
  replay writes nothing twice. A subscription registered after an event was handled never receives
  it. Module: `webhooks` (on M8 subscription).
- **R17-59:** The body of a delivery is the **event envelope**: CloudEvents 1.0 in JSON, the keys in
  this order, no white space: `specversion` `"1.0"`, `id` (the store event id as text), `source`
  (the event's stored source, R7-2), `type` (the stored type), `subject` (the record id), `time`
  (the stored time, RFC 3339 in UTC with milliseconds), `datacontenttype` `"application/json"`,
  `dataversion` (the event type's current version as a JSON number, only when it is 2 or more,
  R17-106), `data` (the stored payload without its `personal` and `secret` fields and without custom
  fields, 0003). It is built once, when the row is written, and every attempt sends the same bytes.
  0016 sends the same envelope. Module: `webhooks`.

### signed delivery

From 0.6: the delivery of section 3 of [0015](../proposals/0015-outbound-webhooks.md), also used by 0020.

R17-60 to R17-64 are the **signed delivery**: a queue of rows per subscription, each `{delivery id,
body, content type}`, sent in order with signature, retry and halt. The `webhooks` subscription of
R17-58 is one sender; any other sender (the webhook channel of 0020) writes its own rows with its
own delivery id, body and content type into the same queue and gets the same rules.

- **R17-60:** One attempt is one `POST` to the subscription's URL with the headers `Content-Type`
  (the row's; `application/cloudevents+json` for an event envelope), the signature header with the
  lowercase hex HMAC-SHA256 of the raw body under the secret (the scheme that `signature_ok` of
  0010's inbound check verifies), `Idempotency-Key` (the delivery id) and `Webhook-Attempt` (1 for
  the first). Before it connects, the app resolves the host and refuses every address in
  WEBHOOK_BLOCKED_RANGES unless the host is in WEBHOOK_PRIVATE_HOSTS, and connects only to an
  address it checked. It follows no redirect (R10-5), gives the whole call WEBHOOK_TIMEOUT_MS and
  reads at most WEBHOOK_ANSWER_BYTES of the answer. A 2xx status delivers; every other outcome fails
  the attempt, with the reason words of R10-6 (`HTTP <status>`, `refused`, `timeout`, `dns`, `tls`,
  `reset`) or `blocked`. A webhook has no transient class: a 429, a 503 and no answer fail like a
  500. Module: `webhooks`.
- **R17-61:** The rows of one subscription go out one at a time, in the order they were written
  (`seq`, one order for event rows and the rows of every other sender); a row is sent only after the
  one before it was delivered or skipped. Subscriptions do not wait for each other. After failed
  attempt n the next one starts no earlier than the n-th value of WEBHOOK_DELAYS after it, on the
  app's clock, and the subscription shows `retrying` with `lastError` `webhook <id>: <reason>` and
  `since`. After its `attempts` failed attempts it is `halted`: nothing is sent until a repair, and
  a critical log line names the subscription, the delivery id and the reason, with the URL's host
  only (a path or a query may hold a token). Module: `webhooks`.
- **R17-62:** A delivered row is removed and the subscription's `position` (for an event row) moves
  to its event. A row may be sent again after a crash between the answer and the removal: delivery
  is at least once, with the same delivery id, body and signature, and never two rows for one
  subscription and delivery id. Module: `webhooks`.
- **R17-63:** `ops retry webhook:<id>` clears a halt: the head row starts again at attempt 1 within
  RELEASE_POLL_MS. `ops skip webhook:<id> <delivery id>` removes that row only when it is the head
  of a halted subscription (else WRONG_EVENT, exit 1) and clears the halt. `ops status` lists every
  subscription with its state; an unknown id exits as for an unknown subscription. Module: M16 `app`
  (`ops`).
- **R17-64:** `/health` of an app with webhook doors adds `webhooks: {halted: [{id, delivery, error,
  since}]}` (at most HALTED_LIST_CAP), and a halted webhook never changes the status code or the
  `status` field: a customer's receiver is not the app's health. Module: M16 `app` (`health`).
- **R17-186:** A subscription that stays `halted` for WEBHOOK_HALT_RETAIN_MS on the app's clock is
  `disabled`: its rows are removed, a critical log line names the subscription and the count of
  removed rows, and nothing is written for it any more. `POST /webhooks/{id}/resume` (R17-56) of a
  disabled subscription starts it again at the store's newest position, with no old row. `ops
  status` and `/health` show it under `webhooks.disabled`. So a receiver that stays down cannot grow
  `webhook_deliveries` without end. Module: `webhooks`.

### webhook contract

From 0.6: section 4 of [0015](../proposals/0015-outbound-webhooks.md).

- **R17-65:** The 1003 catalog gains `deliverable`: the stored types of the deliverable events,
  sorted, with their `data` schema (the fields the envelope carries). `GET /_dev/webhooks` answers
  every subscription of every tenant as in R17-55 plus `tenant` and `pending` (the number of rows
  waiting). Module: M16 `app` (dev).
- **R17-66:** The client contract (R15-53) lists the four webhook doors with their bodies, answers
  and the errors of section 2, and the top-level OpenAPI 3.1 `webhooks` object one entry per
  deliverable type, named by the type, a `POST` whose body is the envelope schema of R17-59 and
  whose header parameters are the signature header, `Idempotency-Key` and `Webhook-Attempt`. Module:
  M23 `openapi`.

### stream

From 0.6: [0016](../proposals/0016-live-app-events.md). Module `stream`.

- **R17-67:** The stream door `GET /events/stream` serves only an app with deliverable events or a
  `notification` document (0020) whose domain names `esdm-extensions.io/stream-actors` (an actor
  list of 0004; `anonymous` makes it public). Without it the path is 404 as any unknown path
  (R10-16). Its door name is `events-stream`: a connection takes one rate limit token (R16-5) and
  the door answers 429 with the headers of R16-11 before it streams. A context named `events` with a
  query named `stream` is refused at generation (0016-E4). Module: `stream`.
- **R17-68:** The checks of R16-1 run before the first byte of the stream; then the parameters. A
  refused connection answers the error envelope as JSON, never a stream. Module: `stream`.
- **R17-69:** Parameters: `types` (a comma list of deliverable stored types and reserved types of
  later proposals, 0020 `notifications`; default every deliverable type), `subject` (a record id:
  only events whose envelope `subject` equals it) and `after` (a store event id, R17-72). Another
  parameter, an empty or unknown type, or an `after` beside a `Last-Event-ID` header with another
  value is 400 INVALID_PARAMETER with `details.parameter`. Module: `stream`.
- **R17-70:** A stream answers 200 with `Content-Type: text/event-stream; charset=utf-8`,
  `Cache-Control: no-store` and `X-Accel-Buffering: no`, and starts with `retry: STREAM_RETRY_MS`.
  Each event is one SSE message: `id: <store event id>` and one `data:` line holding the envelope of
  R17-59, byte for byte; no `event:` field, so a browser sees `message`. Every STREAM_KEEPALIVE_MS
  without a message the app writes the comment line `: keep-alive`. Module: `stream`.
- **R17-71:** A stream sends events after they are stored, in store order, each at most once per
  connection, and never an event its caller may not see (R17-73). Without `after` and without
  `Last-Event-ID` it begins with the first event stored after the connection opened. Module:
  `stream`.
- **R17-72:** With `Last-Event-ID` (or `after`) the stream first sends the matching events stored
  after that id, then goes on live. When the id is not a whole number, is above the store's head, or
  more than STREAM_REPLAY_MAX events of the store lie after it, the stream sends `event:
  resume-lost` with `data: {"after":"<id>"}` first and goes on from the head: the client reads the
  missed state through the queries. Module: `stream`.
- **R17-73:** A caller with a tenant sees the events of records of that tenant; a caller without one
  (anonymous too) sees the events of records without a tenant (R15-67). When the domain has
  `esdm-extensions.io/stream-access` (a boolean FEEL rule over `event`, the envelope without `data`
  plus `data`, and `caller`), an event is sent only when it answers `true`; `false`, a non boolean
  and a FEEL error skip that event, and an error logs one warning line per connection. Module:
  `stream`.
- **R17-74:** The connection ends when the caller's token reaches `exp`, or when its not-before row
  (R16-47) or a lock of its account (R16-45) ends it; the app checks at each keep-alive and before
  each message, writes `event: end` with `data: {"reason":"token"}` and closes. An anonymous stream
  never ends for a token. Module: `stream`.
- **R17-75:** A connection the client closes ends the stream; nothing is stored, counted or halted
  for it (1002: a drop is not a failure). On SIGTERM the api writes `event: end` with `data:
  {"reason":"shutdown"}` to every stream and closes them before the deadline of R11-22. Module:
  `stream`.
- **R17-76:** An API process serves at most STREAM_MAX_PER_PROCESS open streams (one more is 503
  BUSY with `Retry-After`) and at most STREAM_MAX_PER_CALLER per caller subject, or per client
  address for an anonymous caller (one more is 429 TOO_MANY_STREAMS). It reads the store with one
  live feed for all its streams, whatever their number. A connection with STREAM_BUFFER_EVENTS
  messages not yet written gets `event: end` with `data: {"reason":"slow"}` and is closed. Module:
  `stream`.
- **R17-77:** The 1003 catalog lists the stream door with its parameters and `stream-actors`; the
  client contract lists `GET /events/stream` with the response `text/event-stream`, the three
  parameters, the `Last-Event-ID` header and the answers 400, 401, 403, 429 and 503. Module: M23
  `openapi`, M16 `app` (dev).

### runtime telemetry

From 0.6: [1006](../proposals/1006-runtime-telemetry.md). Module `telemetry`, a generator option.

The rules of this section apply to an app generated with the generator option `telemetry: signals`
(off by default). Without it, R3-5 holds as in 0.5: exactly the spans and metrics of section 10.

- **R17-78:** The spans and metrics of section 10 stay as they are, names, kinds and labels
  included. The spans and metrics of R17-79 to R17-86 come beside them, and the sentence "There is
  no other span" of section 10 reads "no other span than these and those of 1006". Module:
  `telemetry`.
- **R17-79:** Span `subscription.handle`, kind CONSUMER, one per event that a subscription hands to
  its handler (read model, policy, process manager, event handler, the audit index, the `webhooks`
  subscription): attributes `messaging.system` = `esdm`, `esdm.subscription` (its id),
  `esdm.event.type` (stored type), `esdm.event.id`, `esdm.outcome` (`handled`, `skipped`, `failed`,
  `halted`). Its parent is the trace context stored with the event (`traceparent`), so the door, the
  append and every handler of one command are one trace; an event without one starts a new trace.
  Module: `telemetry`, M8 subscription.
- **R17-80:** A command a reaction sends opens its `router.route` span inside the
  `subscription.handle` span, so the events it appends carry that trace on, and the whole chain from
  door to the last read model is one trace. Module: `telemetry`, M9 reaction.
- **R17-81:** Span `outbound <system>.<capability>`, kind CLIENT, one per attempt of a 0010 call,
  and span `webhook.deliver`, kind CLIENT, one per attempt of R17-60: attributes
  `http.request.method`, `server.address` (the host only), `http.response.status_code` (absent
  without an answer), `esdm.attempt`, `esdm.outcome` (`sent` or `failed`), and for a webhook
  `esdm.delivery.id`. Never a path, a query, a body, a header value or a credential. Module:
  `telemetry`, M16 external, `webhooks`.
- **R17-82:** The HTTP span of a stream (R17-70) ends when the connection ends and carries
  `esdm.stream.sent` (the messages written) and `esdm.stream.end` (`client`, `token`, `shutdown`,
  `slow`). Module: `telemetry`, `stream`.
- **R17-83:** Runtime metrics: `esdm_subscription_lag` (gauge, label `subscription`: the store head
  position minus the subscription's saved position, read at export), `esdm_halted` (gauge, label
  `kind` = `subscription`, `process`, `webhook`: how many are halted now), `esdm_outbound_total`
  (counter, labels `system`, `capability`, `outcome` = `sent`, `failed`),
  `esdm_webhook_deliveries_total` (counter, label `outcome` = `delivered`, `failed`, `halted`),
  `esdm_webhook_pending` (gauge, the rows waiting, all subscriptions), `esdm_streams_open` (gauge)
  and `esdm_stream_events_total` (counter). Module: `telemetry`.
- **R17-84:** Security metrics, each counted once where the answer is decided, in the answer of the
  0.4 and 0.5 rules named: `esdm_sign_in_total` (label `outcome` = `ok`, `failed`, `slowed`,
  `factor_required`; each answer of `auth/sign-in`, 0004 section 10), `esdm_sign_in_wait_total`
  (label `key` = `name`, `address`; each wait that starts, R15-23), `esdm_refresh_reuse_total` (each
  reused refresh token that ends a family, R15-25), `esdm_token_refused_total` (label `reason` =
  `missing`, `invalid`, `locked`, `ended`; each 401 of the token check; `ended` is R16-47),
  `esdm_access_refused_total` (labels `door`, `code`; each 403), `esdm_rate_limited_total` (labels
  `door`, `code` = `RATE_LIMITED`, `TOO_MANY_ATTEMPTS`, `PERSONAL_WRITE_LIMIT`, `TOO_MANY_STREAMS`;
  each 429), `esdm_mail_suppressed_total` (label `purpose` = `confirm`, `reset`; R15-72),
  `esdm_hash_busy_total` (each 503 BUSY of R15-73), `esdm_challenge_total` (labels `door`, `outcome`
  = `passed`, `required`, `failed`; R16-17), `esdm_upload_infected_total` (label `field`; R16-51). A
  metric whose part the app does not have is not created. Module: `telemetry`, M17 auth, M24
  rateLimit, M26 challenge, M32 fileScan.
- **R17-85:** No label value of any metric holds a subject, a tenant, a sign-in name, an address, a
  token, a URL, a record id or a subscription id: label values come from closed sets and model names
  only. Module: `telemetry`.
- **R17-86:** Every log line is one JSON object on one line: `time` (RFC 3339 UTC), `level`,
  `message` (the words the rules fix, unchanged), the operator names the line already has
  (`subscription`, `event`, `door`, ...) and, inside a span, `trace_id` and `span_id`. Module:
  `telemetry`.
- **R17-87:** Export reads the standard variables: `OTEL_EXPORTER_OTLP_ENDPOINT` (unset: no export,
  as R3-5), `OTEL_SERVICE_NAME`, `OTEL_METRIC_EXPORT_INTERVAL` (default the export interval of
  section 4) and `OTEL_BSP_SCHEDULE_DELAY`. Logs stay on stdout; no log export. Module: `telemetry`.
- **R17-88:** The generator writes `alerts/security.yaml` beside the app, in the Prometheus rule
  format, with the alerts of 1006 section 6 (`SignInFailuresHigh`, `SignInLockouts`,
  `RefreshTokenReuse`, `RateLimitedHigh`, `ChallengeFailuresHigh`, `HashingBusy`, `UploadInfected`),
  one rule per alert whose metric the app has, each with its threshold from section 4 written as a
  number and the label `severity`. Module: generator.
- **R17-89:** The README of the app names the metrics it has, the alert file and how to point
  `OTEL_EXPORTER_OTLP_ENDPOINT` at a collector. Module: generator.

### model versioning

From 0.6: sections 1 and 2 of [0018](../proposals/0018-model-versioning.md). Module `versions`.

- **R17-90:** *(module `versions`)* A model may hold documents of the extension kind `versions`
  (`apiVersion: schema.esdm.io/versions/v1`, files `*.versions.yaml` in the model folder). An event
  document has `event`, `current` (a whole number of at least 2) and `steps` (a map from every
  version 2 to `current` to a list of steps); an API document has `api.current`, `api.versions` (an
  older version to `{deprecated, sunset}`, dates `YYYY-MM-DD`, UTC) and `api.doors` (a command or
  query name to a map of version to steps). An event or door without a document is version 1, and a
  model without any `versions` document generates exactly the app of 0.5 (byte identity) and reads
  no `Api-Version` header.
- **R17-91:** *(module `versions`)* The steps under version `n` turn a shape of version `n - 1` into
  version `n`, in list order, each on the result of the step before. `rename {from, to}` moves the
  value (an absent `from` stays absent); `add {field, value}` sets the field to a 0002 expression
  over `data`; `remove {field}` drops it; `convert {field, type, value}` sets it to a 0002
  expression over `data` whose answer must be of the JSON Schema `type`; `was {type}` (events only)
  names an earlier stored type name. A dotted path names a nested field. An `add` or `convert` that
  answers null is a pass only when the field's input was null or absent; any other null, a wrong
  type or a FEEL error is a step failure.

### versioned store

From 0.6: sections 3 to 6 of [0018](../proposals/0018-model-versioning.md).

- **R17-92:** *(module `store`)* A stored event of version 2 or more carries its version: on
  EventSourcingDB as `version` (a JSON number) in the `nimbusMeta` envelope beside `correlationid`,
  `causationid` and `caller`; on PostgreSQL in the new nullable column `eventstore.event_version`,
  and the hashed `data` is the envelope of `eventstore_data_v3(payload, correlation_id,
  causation_id, caller, version)`. Version 1 is left out on both targets (null column, no envelope
  part), so every row written before stays byte-equal and keeps its hash; `ops verify` passes
  unchanged after an upgrade. R15-64 is opened for `version` only.
- **R17-93:** *(module `versions`)* Every reader of the event store goes through one generated
  upcast per event type: aggregate load, projections, policies, process managers, event handlers,
  the feed, 0007 boundaries, the audit doors (R16-29, R16-31) and both export doors. It maps a `was`
  name to the current type, then runs the steps of every version after the stored one. There is no
  second path that sees the stored shape, except `/_dev/events` (R17-98).
- **R17-94:** *(module `failure`)* A stored version above `current`, or a step failure (R17-91), is
  a decode failure of 1002 section 15: in a subscription it counts and halts at
  DETERMINISTIC_ATTEMPTS, shown by `ops status`; in a command it answers 500 and writes nothing. The
  log line names the event id, the stored type and version and the step, never a value.
- **R17-95:** *(module `personal`)* On a model with 0003 the reader joins the personal values under
  the field names they were stored with (R15-32), then upcasts, in memory only; a `rename` of a
  personal field moves its joined value. An erased value joins as null before the upcast. A field
  keeps or raises its data class across versions (lint, R17-105); a `secret` field only renames.
- **R17-96:** *(module `store`)* A read by event type asks for the current type and every `was`
  name: subscription filters, 0007 boundary selectors, the `types` parameter of the audit doors and
  the `ops` verbs that filter by type. On EventSourcingDB each name is one query entry; on
  PostgreSQL the filter is an `IN` list. The audit entry (R16-30) shows the stored type and its
  stored `version` (no longer always 1).
- **R17-97:** *(module `write`)* A command writes its events at the current version. A policy, a
  process manager and a timer see the current shape and send the current command, without
  `Api-Version`. Nimbus keeps no aggregate snapshot; a target that does keeps the versions it was
  built from and drops a snapshot built under other versions.
- **R17-98:** *(module `app`)* `/_dev/events` shows each event as stored (type, payload) plus
  `version` (the stored one) and `current: {type, version, data}` (the upcast shape). The 1003
  catalog lists per event type its current version and `was` names, and the served API versions with
  their dates. `ops versions` scans the store and prints `{"versions": {"<stored type>":
  {"<version>": <count>}}}`, exit 0.

### API versions

From 0.6: section 7 of [0018](../proposals/0018-model-versioning.md).

- **R17-99:** *(module `versions`)* With an `api` document every door reads `Api-Version`: the
  command and query doors and the generated doors (`/auth/*`, `/files/*`, the audit, export, job,
  personal data and import doors). Not `/health*`, `/_dev/*`, `/.well-known/*` or `/openapi.json`
  (R17-103). No header or `api.current`: the current version. A listed version before its sunset:
  mapped (R17-101, R17-102). A listed version on or after its sunset (UTC date, app clock): 410
  API_VERSION_RETIRED. Anything else: 400 API_VERSION_UNKNOWN with `details.supported`, the served
  versions (not retired) and the current one, ascending. Every answer of such a door, refusals
  included, carries `Api-Version: <answered or requested number>`. The check runs right after body
  size and JSON and before the flag gate (R16-1 grows one step); a refusal here writes nothing and
  takes no rate token.
- **R17-100:** *(module `versions`)* Every answer to an older served version carries `Deprecation:
  @<Unix seconds of deprecated, 00:00 UTC>` (RFC 9745, also before that date), `Sunset: <IMF-fixdate
  of sunset, 00:00:00 GMT>` (RFC 8594) and `Link: </openapi.json?version=<current>>;
  rel="successor-version"`. An answer to the current version carries none of them.
- **R17-101:** *(module `versions`)* A command request of an older version runs the steps of every
  later version on its body (multipart part names too, 0012), then the current door with all its
  checks and events. A field issue names the current `path`; its `message` names the old field when
  a `rename` moved it. A `convert` that fails on a request value is 400 INVALID_INPUT with the issue
  `{path, rule: type}`, before any other field check. An import (R17-138) maps each row the same
  way.
- **R17-102:** *(module `versions`)* A query request of an older version maps its parameters
  forward. Each answered row (every item of a list, or the one row) goes back newest version first:
  `rename` back, `add` dropped, `remove` and `convert` by their `back` expression over `row`. A step
  names a parameter, a row field, or both when both have that name. `total` and paging stay.
- **R17-103:** *(module `openapi`)* With an `api` document the generator writes `openapi.json` (the
  current version) and `openapi.v<n>.json` for each served older version; `info` gets
  `x-api-version: <n>`. The app serves them at `/openapi.json` and `/openapi.json?version=<n>`; in
  an older document every operation is `deprecated: true`. A retired `n` answers 410
  API_VERSION_RETIRED, an unknown one 400 API_VERSION_UNKNOWN. Every operation lists 410 and the
  `Api-Version` header parameter. Without an `api` document the document is that of 0.5.

### version lock

From 0.6: sections 8 to 10 of [0018](../proposals/0018-model-versioning.md).

- **R17-104:** *(generator)* The lock file is `<model>/versions.lock.json`: `{"format": 1, "events":
  {"<type>": {"<version>": <data schema>}}, "api": {"<version>": {"<door>": {"body": <schema>} |
  {"parameters": <schema>, "row": <schema>}}}}`, keys sorted, two space indent. Without a lock the
  generator writes one with the shapes of the current versions and checks nothing. With a lock it
  compares: a breaking change against the newest locked shape without a newer version is 0018-E3;
  the steps from the newest locked version up to `current`, applied to the locked shape, must give
  the field names, types, `required` and data classes of the model (0018-E4, a skipped version is
  checked as part of the chain); a locked version without steps any more, or a changed locked shape,
  is 0018-E5. After a clean run it adds the new versions' shapes and never changes a locked one. A
  run with `--check` writes nothing.
- **R17-105:** *(lint)* 0018-E1 to E8 and W1 to W3 as the proposal's validation table. W2 (steps of
  a retired API version) depends on the date of the run, so `--strict` breaks the day a sunset
  passes: on purpose, the steps are dead. A model without `versions` documents gets no 0018 code.
- **R17-106:** *(module `app`)* What leaves the app is the current shape: an outbound delivery of
  0015 and a live event of 0016 carry the upcast event, and their CloudEvents envelope the extension
  attribute `dataversion` with the current version. The 1002 rate limits count a request against its
  door whatever its `Api-Version`.
- **R17-107:** *(module `versions`)* After `forget` an upcast over an erased personal value sees
  null; a `convert` that answers a non-null value for it, or fails, is a step failure (R17-91). A
  field that turns `personal` in a later version keeps its older values in the event store
  (0018-W3); the upcast never moves a value between stores.

### background exports

From 0.6: section 6 of the [0008 export amendment](../proposals/0008-query-parameters.md#amendment-2026-12-15-export), used by 0019 too. Module `jobs`; the job table is in [section 13](#13-stored-shapes-of-06).

- **R17-108:** *(module `jobs`)* An export door answers in the background when the request carries
  `Prefer: respond-async` (RFC 7240) or the size known before the first byte is above the door's
  synchronous limit (R17-119, R17-129). An anonymous caller never gets a job: above the limit it
  gets 400 EXPORT_TOO_LARGE with the synchronous limit. A job answers `202` with `Location:
  /exports/<job id>`, `Preference-Applied: respond-async` when asked, `Cache-Control: private,
  no-store` and the body `{job, door, format, status: "queued", total, createdAt}`. The job id is
  `job_` and a ULID. All checks of the door (R17-115, R17-122) run before the job is made; a refusal
  makes none.
- **R17-109:** *(module `jobs`)* `GET /exports/<job id>` answers `{job, door, format, status, total,
  createdAt, startedAt, finishedAt, expiresAt, size, sha256, file}` (null where not yet known;
  `file` is `/exports/<job id>/file`), with `Retry-After: 5` while `queued` or `running`. Statuses:
  `queued`, `running`, `ready`, `failed`, `expired`. `Cache-Control: private, no-store`.
- **R17-110:** *(module `jobs`)* `GET /exports/<job id>/file` answers the file with the headers of
  the synchronous answer of its door (`Content-Type`, `Content-Disposition`, `X-Export-Total`,
  `Cache-Control: private, no-store`) and the same bytes the door would stream for the same rows. A
  job that is not `ready` is 409 EXPORT_NOT_READY with `details.status`; an `expired` one 410
  EXPORT_EXPIRED.
- **R17-111:** *(module `jobs`)* A job belongs to the caller who made it: `caller.subject`,
  `caller.realSubject` and `caller.tenant` all equal. Both job routes check the token, the rate
  limit of the door `exports`, and that the caller still passes the actor list of the job's door.
  Another caller and an unknown id get the same bytes: 403 ACCESS_DENIED, `details.door` `exports`.
- **R17-112:** *(module `jobs`)* Jobs run in the `worker` role (or `all`): a worker claims the
  oldest `queued` row with `FOR UPDATE SKIP LOCKED`, at most EXPORT_JOBS_PER_WORKER at once, sets
  `running` with a lease of EXPORT_JOB_LEASE_MS and renews it after every chunk. A lost lease puts
  the job back to `queued`; after EXPORT_JOB_ATTEMPTS starts, or after EXPORT_JOB_MAX_MS of running,
  it is `failed` and its file is deleted. A caller with EXPORT_JOBS_PER_CALLER jobs `queued` or
  `running` gets 429 EXPORT_JOBS_BUSY. A `ready` job expires EXPORT_KEEP_MS after `finishedAt` (app
  clock): a sweep in the worker (every EXPORT_SWEEP_MS and at boot) deletes the file and sets
  `expired`, and deletes the row EXPORT_KEEP_MS later. Every state change logs one line with job,
  door, caller subject and status, never a value.
- **R17-113:** *(module `jobs`)* The rows live in the PostgreSQL table `export_jobs` (section 13),
  so an EventSourcingDB app with an exportable query or a personal export door needs `PG_URL` (boot
  exits 78 without it, as R16-3). The file lives in the 0012 file store of the app (`upload-store`
  of the domain, default `local`, the `UPLOAD_*` settings) under `exports/<job id>`. In an app with
  the key ring (R16-20) it is sealed: chunks of EXPORT_SEAL_CHUNK_BYTES, each `nonce(12) |
  ciphertext | tag(16)` under the `esdm/aead/v1` subkey of the current ring key, additional data
  `exports/<job id>|<chunk index>|<1 for the last chunk, else 0>`; the row keeps `key_id`. A file
  whose key id is not in the ring is treated as expired. The boot check (R16-24) and `ops rekey`
  skip `export_jobs`. `forget` deletes every job whose `subject` is the forgotten id, row and file,
  with the other deletions after the forget write (0003 section 7, "What else goes").

### export

From 0.6: sections 1 to 5 of the [0008 export amendment](../proposals/0008-query-parameters.md#amendment-2026-12-15-export). Modules `exports` and `cells`.

- **R17-114:** *(module `exports`)* A list query with `esdm-extensions.io/export` (a comma list of
  `csv`, `json`, `pdf`) gets `GET /<context>/<query>/export`; `export-pdf` names its template;
  `export-max` caps its rows. Parameters: `format` (required, a declared one), every query parameter
  with the checks of 0008, `sort`, `columns` (a comma list of column names, R17-116; csv and json),
  `delimiter` (`,` or `;`, csv), `bom` (`true` or `false`, csv), `locale` (pdf). `page`, `pageSize`,
  a missing or undeclared `format`, an unknown column and a parameter of another format are 400
  INVALID_PARAMETER with `details.parameter`. A query without `export` has no such path (404).
- **R17-115:** *(module `exports`)* Checks in the order of R16-1 with R17-99: API version, flag
  gate, token, rate limit of the door `<query>/export`, actor list, acting-as (allowed: a read), the
  parameters. The row rule (0004) is the same fixed conjunct of the store filter. Before the first
  byte the app counts the rows under the filter: above the cap (R17-119) 400 EXPORT_TOO_LARGE, above
  the synchronous limit a job (R17-108), else `200` streamed with `Content-Disposition: attachment;
  filename="<query>-<UTC date>.<csv|json|pdf>"`, `X-Export-Total: <count>` and `Cache-Control:
  private, no-store`.
- **R17-116:** *(module `cells`)* CSV: `Content-Type: text/csv; charset=utf-8`, an optional byte
  order mark, a header line, then one line per row, CRLF, quoted by RFC 4180 when a cell holds the
  delimiter, a quote or a line break. Columns: the read model properties in schema order, named by
  `esdm-extensions.io/column` or the field path, then `cf.<name>` for the custom fields of the
  caller's tenant in definition order; `columns` picks and orders them. Cells by the shared table of
  R17-131. JSON: `{"total": <n>, "items": [...], "snapshot": <bool>, "complete": true}` in this key
  order, items in the 0008 row shape (with `columns`: only those fields, under their field names).
- **R17-117:** *(module `exports`)* Rows are read in the query's order (0008 section 4, the key
  last) in chunks of EXPORT_CHUNK_ROWS by keyset, never by offset. On a read store with snapshot
  reads the export reads one snapshot taken at the start and says `"snapshot": true`; else `false`
  (MongoDB without a replica set, as nimbus runs it). After EXPORT_MAX_MS of a synchronous stream
  the answer ends without `"complete": true`. Personal values join per row as for the query
  (R15-32); an erased one is null, an empty CSV cell.
- **R17-118:** *(module `exports`)* `export-pdf` names a template path relative to the folder above
  the model (`templates/<name>.pdf.yaml` by convention), so `esdm lint` never reads it. Keys: `page`
  (`size` A4, A3 or letter, `orientation`), `locales` (`title`, `header`, `footer`, `empty`),
  `table` or `fields`, `default-locale`. Holes are one 0002 expression each over `params`, `caller`,
  `now`, `total`, and `page`, `pages` in the footer; a cell reads `row`. The locale is `locale`,
  else the first `Accept-Language` entry the template has, else `default-locale`. Values print in
  the locale's short date, decimal mark and yes or no; null and erased as empty. One embedded open
  font fixed by the generator; text is drawn as text (extractable); a row never splits; the table
  header repeats on each page; `empty` is the text of an export without rows.
- **R17-119:** *(module `exports`)* The cap is `export-max` (default EXPORT_MAX_ROWS, at most
  EXPORT_MAX_ROWS_LIMIT), and with `pdf` at most EXPORT_PDF_MAX_ROWS. The synchronous limit is
  EXPORT_SYNC_MAX_ROWS (csv, json) or EXPORT_PDF_SYNC_MAX_ROWS (pdf). A model without `export`
  changes nothing.
- **R17-120:** *(module `openapi`, `app`)* Each export, synchronous or a job, logs one line at info
  level: door, caller subject, row count, format, never a value. The 1003 catalog lists per query
  its formats, its cap and the snapshot mode. The client contract gets the operation
  `<query>-export` with `text/csv`, `application/json` and `application/pdf` answers, `200`, `202`
  (component `ExportJob`), `400`, `401`, `403`, `410`, `429`, and the two job paths.

### personal data export

From 0.6: [0019](../proposals/0019-personal-data-export.md). Module `personalExport`.

- **R17-121:** *(module `personalExport`)* `esdm-extensions.io/personal-export` on the domain (an
  actor list) opens the door; `personal-export-access` (a boolean 0002 rule over `subject` and
  `caller`, default `subject = caller.subject`) refines it. Without it there is no door, no
  `privacy` context and no new table. A false rule is 403 ACCESS_DENIED with `details.door`
  `personal-data`; a FEEL error or a non-boolean answer is 500 (R15-14). A model with the door
  always gets the audit index of R16-32.
- **R17-122:** *(module `personalExport`)* `GET /personal-data/{subject}` and `GET
  /personal-data/me` (`subject = caller.subject`). Checks: API version, token (anonymous 401), rate
  limit of the door `personal-data`, actor list, acting token refused (403 ACTING_AS_REFUSED),
  confirmed account, the rule, then `Accept` (`application/json` or absent: the document;
  `application/zip`: the ZIP; any other 406 NOT_ACCEPTABLE), then the subject bucket (R17-129).
  Answers carry `Cache-Control: private, no-store` and `Content-Disposition: attachment;
  filename="personal-data-<subject>-<UTC date>.<json|zip>"`.
- **R17-123:** *(module `personalExport`)* The document is one JSON object with the keys `subject`,
  `exportedAt`, `forgotten` (and `forgottenAt` when true), `values`, `secrets`, `customFields`,
  `files`, `account`, `notifications`, `events`, `exports`, `complete`, in this order, every list
  present and empty when there is nothing. `secrets`: per row of the subject `{key, kind, exists:
  true, changedAt}`, never a value or a hash. `account`: the own sign-in account (`name`, `tenant`,
  `actors`, `createdAt`, `confirmedAt`) or null without own sign-in; `notifications`: null without
  0020. A forgotten subject has only `events` and `exports`. An unknown subject and one without data
  answer the same shape with its id.
- **R17-124:** *(module `personalExport`)* `values` lists every row of the subject's chain in
  `personal_events`, oldest first, one entry per model field: `{field: "<event type>.<field>",
  value, time, event, source}`, with current type and field names (R17-95). `source` is `self` when
  the event's `caller.subject` is the subject, `system` for `caller.system`, else `other`.
  `customFields` lists per record and custom field `{record, field, values: [{value, time, event}]}`
  from the same chains; custom field values are not repeated in `values`.
- **R17-125:** *(module `personalExport`)* `files`: every personal file of the subject (0012 section
  6) as `{id, field, record, kind, size, sha256, createdAt}`. The ZIP (`Content-Type:
  application/zip`) holds `personal-data.json` (the document) and one entry `files/<file id>` per
  file with its bytes; the SHA-256 hex of each entry equals its `sha256`.
- **R17-126:** *(module `personalExport`)* `events` lists, in store order, every event that names
  the subject: a personal field of the subject (`data_subjects`), the subject's own record
  (`store_subject`), or the subject as `caller.subject` or `caller.realSubject`, found through
  `audit_index` and read from the store (PostgreSQL by id, EventSourcingDB by subject and position),
  upcast (R17-93). An entry is `{id, type, version, time, record: {context, aggregate, id}, caller,
  data}`: `none` values as stored, the subject's own personal values joined, every other person's
  personal value and every custom field value of another subject `{"masked": true}`, a secret
  `{"secret": true}`, an erased value `{"erased": true}`. The masking is the same for every reader,
  the subject included. Before it counts rows or builds the document, the door or the job itself
  writes the rows that `audit_index` lacks, from the cursor of the subscription `audit-index` to the
  head of the event store; this needs no running worker and leaves the cursor as it is.
- **R17-127:** *(module `personalExport`)* Each export appends `personal-data-exported` (`subject`,
  `format` `json` or `zip`, `counts` per list section, `sha256` of the document as built) to the
  record `<subject>` of the generated aggregate `personal-export` in the context `privacy`, with the
  caller metadata. A synchronous export writes it before the first byte of the answer; a job writes
  it before it turns `ready`. The event holds ids only, `forget` keeps it, and `exports` of a later
  document lists it as `{time, format, caller}`. A model context or aggregate named `privacy` with
  the door is 0019-E3.
- **R17-128:** *(module `personalExport`)* When `subject` is the caller's own subject the document
  holds every tenant. Otherwise each value, custom field, file, secret and event is listed only when
  the tenant of its record (the caller of the record's first event, R15-67) is `caller.tenant`, and
  `account` only when its tenant is; a caller without a tenant gets every such list empty.
- **R17-129:** *(module `personalExport`, `rateLimit`)* After the `Accept` check the door takes one
  token from the bucket `personal-data|subject|<subject>|<caller subject>`, PERSONAL_EXPORT_RATE
  with the bucket rules of R16-6 to R16-8; empty: 429 RATE_LIMITED, `details.door` `personal-data`.
  The synchronous limit is PERSONAL_EXPORT_SYNC_MAX_ROWS (the subject's chain rows plus index rows)
  and PERSONAL_EXPORT_SYNC_MAX_BYTES of files in a ZIP; above either, or with `Prefer:
  respond-async`, a job of kind `personal` with `subject` set (R17-108). A synchronous document
  streams section by section and ends without `"complete": true` after PERSONAL_EXPORT_MAX_MS, the
  indexing of R17-126 included; a job has no such limit. Any document also ends without it when an
  event up to the head could not be indexed, or the index lacks the event of a value. The
  client contract gets the two paths with `application/json` and `application/zip`, `202`, `406`,
  `429` and the component `PersonalDataExport`.

### bulk import

From 0.6: the [1004 bulk import amendment](../proposals/1004-client-contract.md#amendment-2026-12-15-bulk-import). Modules `imports` and `cells`.

- **R17-130:** *(module `imports`)* A command with `esdm-extensions.io/import` (`each` and/or `all`,
  the first is the default) gets `POST /<context>/<command>/import`; `import-key` names a required
  `string` or `integer` field of class `none`. `esdm-extensions.io/column` on a command or read
  model property names its column. A command without `import` has no such path. Lint: 1004-E3 to E7,
  W1, W2 of the amendment, and E6 also refuses a column name holding `,`.
- **R17-131:** *(module `cells`)* One cell table serves the import and the export: an empty cell is
  null (absent); a `string` is the text; a number in its JSON form (`12.5`); a boolean `true` or
  `false`; `date` and `date-time` in ISO 8601; an array or object as its JSON text. The export
  writes a text cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage return with a leading
  `'`; the import removes one leading `'` when one of those follows. A number cell is never
  prefixed. The import takes UTF-8 with or without a byte order mark, CRLF or LF, RFC 4180 quoting,
  `,` or `;`. A JSON body is a list of rows in the command's request shape, or an object with
  `items` (other keys ignored).
- **R17-132:** *(module `imports`)* Once per request, in the order of R16-1 with R17-99: body size
  (IMPORT_MAX_BYTES, 413), API version, flag gate (a `when` that reads `data` runs per row), token,
  rate limit of the door `<command>/import` (one token per request), the factor or challenge mark of
  the command, actor list, acting-as, confirmed account; then `Content-Type` (415
  UNSUPPORTED_MEDIA_TYPE), `Idempotency-Key` (400), `mode` and `delimiter` (400 INVALID_PARAMETER),
  parsing (400 INVALID_FILE with the 1-based `line`), row count (413 TOO_MANY_ROWS), columns (400
  UNKNOWN_COLUMN). Any of these refusals stores nothing and answers no report.
- **R17-133:** *(module `imports`)* Mode `each` runs every row, in file order, through exactly the
  checks of the single door (0017, 0004 access rule, 0001, 0002, 0007) and stores each that passes
  before the next. The answer is `200` `{mode, rows, stored, refused, results}`; a result is `{row,
  line, key, status}` plus `id` and `repeated` (stored) or `error` (the full error body the single
  door gives; an issue carries `column` beside `path`). A store failure after the retries of 1002
  stops the run: 503 STORE_UNAVAILABLE with the report so far in `details.report`, the failing row
  `failed`, later rows `not-run`.
- **R17-134:** *(module `imports`)* Mode `all` decides every row first, each on the state the rows
  before it lead to; one refused row answers 400 IMPORT_REFUSED with the report (other rows
  `passed`) and stores nothing. Else it writes every row at once: on PostgreSQL in one transaction
  (events, personal rows, secrets, `import_rows`); on EventSourcingDB in the 0003 write order for
  the whole file (one PostgreSQL transaction with one outbox row, then one write with every
  precondition), deciding the whole file again on a lost precondition at most IMPORT_RETRIES times,
  then 409 CONCURRENCY_CONFLICT. Rows already stored by an earlier request answer `stored` with
  `repeated: true` and are not written again.
- **R17-135:** *(module `imports`)* Each row's causation id is `import:<SHA-256 hex of
  Idempotency-Key>:<row identity>` (the `import-key` value, else the row number). A create mints its
  id from that causation, as a reaction does (`minted_id`), so a repeat finds the stored record and
  answers `stored`, `repeated: true` and its id. A mutate is remembered in `import_rows` with its
  event; a row whose causation is there answers `repeated` without running. A refused row is not
  remembered. All events of one request share one correlation id.
- **R17-136:** *(module `imports`)* A row names records only by the values of its own cells: there
  is no back reference to a record an earlier row creates, and a text like `@row:1` is just text. A
  row whose import key repeats an earlier row of the same file is refused with DUPLICATE_IMPORT_KEY
  (issue `{path: <key field>, column, rule: unique}`). Boundaries (0007) of a row see the events of
  the rows before it (stored in `each`, decided in `all`), so a uniqueness boundary refuses the
  second of two equal rows.
- **R17-137:** *(module `imports`)* The report never echoes a cell value, only row, line, key,
  column and rule. The access rule runs per row with the request's caller; a row on a foreign or an
  unknown record answers the same 403 body inside the report. `cf.<name>` columns follow the
  definitions of the caller's tenant (an unknown one is UNKNOWN_COLUMN). Acting-as is allowed unless
  the command refuses it, and every event names both people.
- **R17-138:** *(module `openapi`, `app`)* The client contract gets the operation `<command>-import`
  with a `text/csv` body (a string) and an `application/json` body (an array of the command's schema
  or the `{items}` object), the `mode` and `delimiter` parameters, the required `Idempotency-Key`
  header, the component `ImportReport`, and `200`, `400`, `401`, `403`, `409`, `413`, `415`, `429`,
  `503`. The 1003 catalog lists per command whether it imports, its modes and its columns. Under an
  older `Api-Version` each row is mapped as R17-101.

### host platforms

From 0.6: the [0011 host platforms amendment](../proposals/0011-oidc-verification.md#amendment-2026-12-15-host-platforms). Module `hostAuth`.

- **R17-140:** `auth.yaml` may hold `hosts`, a list beside the one own source (`key`, `issuer` or
  `issue`), each `{name, issuer, discovery?, audience, tenant-claim?, claims: {subject, actors?,
  factor?}, admin, actors?, organisations?, feed?}` as the amendment's section 1 says. At boot a
  host whose `issuer` or `discovery` variable is empty, not an absolute HTTPS URL (plain HTTP only
  with `AUTH_ISSUER_INSECURE` under R15-63), or whose issuer holds `{tenant}` more than once, exits
  78 naming the host. `organisations` may be a `${NAME}` whose empty or unset value means no list.
- **R17-141:** Before the token check the gate reads the token's `iss` unverified. It names the own
  source when it equals the own issuer (or `APP_BASE_URL` with `issue`), a host when it matches the
  host's issuer with `{tenant}` standing for one path segment of 1 to 128 of `[A-Za-z0-9._-]`, else
  no source: 401 TOKEN_INVALID. In `key` mode, which has no issuer, every token whose `iss` matches
  no host is an own token. Own tokens are checked exactly as in 0.5.
- **R17-142:** Each host has its own key cache under R15-6, R15-7 and R15-10 (signature, algorithm,
  `exp`, `nbf` on the app clock, `aud` equal to the host's `audience`). With `{tenant}` the
  discovery document's `issuer` is not compared and only its `jwks_uri` is read. Until every host's
  first key set is loaded, `/health/ready` answers 503 STARTING (R15-11). `/health` gains
  `status.hosts.<name>`: `ok`, or `degraded` while a refresh fails.
- **R17-143:** A host token is also refused with the one 401 body when its `iss` is not the pattern
  filled with its `tenant-claim` value, when that claim is missing, when `organisations` is set and
  does not list it, or when it has an `act` claim. The reason is logged as R15-3 says.
- **R17-144:** A host token's caller: `subject` is the app subject of a `host-accounts` row for
  (host, user), else `<host>:<subject claim>`; `tenant` is the app tenant of a `host-tenants` row
  for (host, organisation), else null; `actors` are the mapped actors claim (R15-8) plus the host's
  `actors`; `host` is `{name, organisation, user}`. `caller.host` is stored in the event metadata
  beside `subject` and `tenant` (R15-12, covered by the hash) only for events written through a host
  token, and is a FEEL value source (null for every other caller). Custom roles, row rules, access
  rules, rate keys (R16-7) and the not-before check (R16-47) read the resolved `subject` and
  `tenant`.
- **R17-145:** A host's `claims.factor` has the form of 0004 section 2 of the second factor
  amendment; without it a host token never shows a second factor, so a `needs-factor` door answers
  401 FACTOR_REQUIRED (R16-35) to every host caller.
- **R17-146:** A model with `hosts` has the generated `access` context also without custom roles,
  with six commands at `access/<command>`: `start-host-link` `{host}` and `start-account-link`
  `{host}` answer `{id, code, expiresAt}` (`id` a minted link id, `expiresAt` RFC 3339) with
  `Cache-Control: private, no-store`; `complete-host-link` `{code}` answers `{id, tenant}`;
  `complete-account-link` `{code}` answers `{id, subject}`; `unlink-host-tenant` `{host,
  organisation}` and `unlink-host-account` `{host, user}` answer `{id}`. A tenant link's id is
  `<host>:<organisation>`, an account link's `<host>:<user>`. Events: `host-link-started` (link id,
  kind `tenant` or `account`, host, tenant, subject or null, expires), `host-tenant-linked` (host,
  organisation, tenant), `host-tenant-unlinked` (host, organisation), `host-account-linked` (host,
  user, subject), `host-account-unlinked` (host, user). No event holds a code or a hash of one.
- **R17-147:** A link code is 8 characters drawn uniformly from HOST_LINK_ALPHABET, answered as
  `XXXX-XXXX`, and read without case, hyphens and spaces. Only the SHA-256 of its 8 upper-case
  characters is stored, in `host_link_codes` (section 13), with its expiry of HOST_LINK_CODE_MS on
  the app clock. A completion that passes takes the row in the same statement that deletes it, so of
  two completions at once exactly one passes. A code that is unknown, expired, of the other kind or
  already used is 401 TOKEN_INVALID; expired rows are deleted at boot and on each start. The code
  never appears in a log line or an event.
- **R17-148:** `start-host-link` needs an own-source token with a tenant and an actor of
  `role-admins`. `complete-host-link` needs a host token of that host for which the host's `admin`
  expression (FEEL over the verified claims) is true; false or a FEEL error is 403 ACCESS_DENIED,
  checked before the code is read, so the code stays good. A host organisation already linked is 409
  HOST_TENANT_LINKED and keeps the code good. An app tenant may link several organisations. Both
  complete doors take the default rate limit HOST_LINK_RATE under their door names (R16-5), which
  `rate-limits.yaml` may change.
- **R17-149:** `start-account-link` needs any own-source token and records the caller's subject and
  tenant. `complete-account-link` needs a host token of that host; it is 403 ACCESS_DENIED unless
  the host organisation's linked tenant equals the recorded tenant (both null passes). A host user
  already linked is linked anew to the new subject (the event says so).
- **R17-150:** `unlink-host-tenant` needs an own-source role-admin of the linked tenant;
  `unlink-host-account` the linked person with an own-source token, or an own-source role-admin of
  that person's tenant. A link that does not exist or belongs to another tenant is 403
  ACCESS_DENIED. An unlinked organisation or user may link again.
- **R17-151:** The read models `host-tenants` (host, organisation, tenant, linkedAt) and
  `host-accounts` (host, user, subject, linkedAt) answer the gate; every link and unlink command
  answers only after its read model applied the event (R15-18, ROLE_APPLY_WAIT_MS, then 503). Every
  command of R17-146 refuses an acting token (R15-20). A start door with a host token is 403
  ACCESS_DENIED.
- **R17-152:** An app with `hosts` and without `FRAME_ANCESTORS` starts, and `/health` carries
  `status.framing: denied`; with `FRAME_ANCESTORS` it is `allowed`. An app without `hosts` has no
  such line.
- **R17-153:** A forget of a subject (0003) deletes its `host-accounts` rows after the forget write,
  retried, and repeated at boot for forgotten subjects that still have rows. Tenant links stay.
- **R17-154:** On the EventSourcingDB target an app with `hosts` needs PostgreSQL for
  `host_link_codes`; boot exits 78 without `PG_URL` (as R16-3).
- **R17-155:** The client contract (R15-53) lists one security scheme per host, `hostAuth_<name>` of
  type `openIdConnect` with the host's discovery URL, beside the own scheme; every gated operation
  accepts either; the link doors with their bodies and answers of R17-146. The 1003 catalog lists
  each host's name, audience and health; `/_dev` shows the two read models.
- **R17-156:** A host with `feed` (`{system, call}`, an 0010 outbound call) serves the 0020 channel
  `host-feed: {host}`. The channel goes to each recipient that is an unlinked `<host>:<user>`
  subject or has a `host-accounts` row for that host, under R17-29: one delivery row per such
  recipient (R17-28), sent by the delivery worker under R17-30, with the delivery key as
  `Idempotency-Key`. The call's `params` and `body` `from` expressions read one value, `feed`:
  `{user, organisation, title, text, link, locale}` (the host user id, the host organisation id, the
  rendered title, text and link of R17-32 in the recipient's locale, R17-27), as the mail call reads
  `mail` (R17-39); the path holes are `{user}` and `{organisation}`. A recipient with a
  `host-accounts` row takes `user` from that row and `organisation` from the `host-tenants` row of
  the notification's tenant (none: `skipped` with one info line). Modules `hostAuth` and
  `notifications`.
- **R17-157:** The generator refuses `auth.yaml` with 0011-E3 to E7 of the amendment (E6 also for a
  model with `hosts` and no `role-admins`) and warns 0011-W1 (a `{tenant}` issuer without
  `organisations`). 0004-E5 no longer names `hosts` as unknown.

### custom code stubs

From 0.6: [1005](../proposals/1005-custom-code-stubs.md). Module `customStubs`.

- **R17-158:** `esdm-extensions.io/custom` is allowed on a `command` and a `policy`;
  `esdm-extensions.io/custom-errors` on a command with `custom`. The generator refuses 1005-E1, E2,
  E4 and E5. A policy with `custom` and no `mapping` is not 0005-E2 (nothing to fill: the stub fills
  the data), and neither annotation is 0002-W3 any more.
- **R17-159:** Each stub is a pair. The interface file is part of the generated tree (nimbus:
  `src/custom/<camelName>.interface.ts`, exporting the type `<PascalName>`), listed in
  `.generated-files` and rewritten on every generation. The body file is `custom/<camelName>.ts`,
  exporting the const `<camelName>` of that type; it is never listed in `.generated-files`, so the
  stale-file sweep never removes it. The ledger `.custom-stubs.json` at the output root holds
  `{version: 1, stubs: {<name>: {seat, body, sha256, signature}}}`, sorted keys, written last. The
  app image copies `custom/` beside `src/`.
- **R17-160:** The signature id is the first 16 lower-case hex digits of the SHA-256 of the
  canonical JSON (keys sorted, no white space) of `{seat, name, inputs, output, errors}`: for a
  command seat `inputs` `{data: <command data schema>, state: <aggregate state schema>}`, `output`
  null, `errors` the sorted `custom-errors`; for a policy seat `inputs` `{event: <handled event data
  schema>}`, `output` the emitted command's data schema, `errors` empty. A schema is taken as the
  model writes it, annotations included.
- **R17-161:** A fresh body holds, in a comment on its first line, the marker `esdm-stub: <name>
  <signature id>`, and calls the runtime's `notImplemented(<name>)`. The marker is found anywhere in
  the file as the first line that holds `esdm-stub: <name> ` followed by 16 hex digits.
- **R17-162:** At each generation, per stub: a missing body is written fresh and its hash recorded;
  a body whose SHA-256 equals the ledger's is rewritten (fresh); a body that differs, or that the
  ledger does not name, is owned and never written. A missing or unreadable ledger owns every
  existing body file.
- **R17-163:** Before it writes any file, the generator checks the marker of every owned body
  against the current signature id. A missing marker or another id refuses the generation: exit 1,
  nothing written (no file, no ledger, no `.generated-files`), and stderr holds `1005-E3`, the stub
  name, the id the marker names (or `none`), the current id, the two fixes (`custom adopt <name>`,
  or edit the body and set its marker line to the printed one).
- **R17-164:** A stub no longer in the model: its interface goes with the stale sweep; a fresh body
  is deleted with its ledger entry; an owned body stays, keeps its ledger entry marked `removed`, is
  no longer imported, and warns 1005-W2. A model with no stub and no owned body writes no ledger and
  deletes an old one. A fresh body warns 1005-W1 at every generation.
- **R17-165:** The generator CLI gains `custom status <app-dir> [<name>]` and `custom adopt
  <app-dir> <name>` (nimbus: `deno task custom ...`), reading the app's options file like `gen`,
  `--model` and `--out` included. `status` prints one JSON line: `{stubs: [{name, seat, state,
  signature, written, body}]}`, or with a name that entry alone; `state` is `fresh`, `owned`,
  `drifted` (owned, marker id not the current id) or `missing`; `written` is the marker's id or
  null. `adopt` writes the fresh body for the current model, records its hash, prints `{adopted:
  <name>}`. An unknown name exits 1.
- **R17-166:** A command stub runs in the decide step after the access rule (R15-14) and before
  guards, invariants and boundaries, with `{data, state, caller, now}` (`now` the app clock). `'ok'`
  goes on; `{code, message}` with a declared code is 409 CUSTOM_REFUSAL, `details.errorCode` the
  code, `details.stub` the name, and the message (at most 500 characters, longer is cut); a thrown
  error, an undeclared code, any other answer or no answer within CUSTOM_STUB_MS is 500 with the
  stub name in the log only. Nothing is written in any of these cases. In R16-1's order the stub is
  part of "guards, invariants and boundaries", as their first step. A command a reaction sends runs
  its stub too.
- **R17-167:** A fresh command body answers 501 NOT_IMPLEMENTED, STUB_EMPTY, `details.stub`, and
  writes nothing; in a reaction the same is a deterministic failure that counts (R7-11's form). A
  fresh policy body is a deterministic failure of the reaction that counts.
- **R17-168:** A policy stub runs in place of the 0005 mapping after the policy's `when`, with
  `{event, caller, now}`; `event` is the payload as the feed holds it (references for personal and
  secret fields, R15-61). `'skip'` sends no command and counts as handled. Data is checked against
  the emitted command's schema; a failure, a thrown error or no answer within CUSTOM_STUB_MS is a
  deterministic failure that counts. The command carries the reaction's caller (R15-9).
- **R17-169:** A stub gets frozen plain values (no store, client, request or response object), so it
  cannot write an event; the generated caller stays the only writer.
- **R17-170:** A model without `custom` emits no `src/custom/`, no `custom/`, no ledger and no stub
  runtime module: byte identity with 0.5.
- **R17-171:** The client contract lists 409 CUSTOM_REFUSAL (with the declared codes in the
  description) and 501 STUB_EMPTY on every operation of a command with a stub. The 1003 catalog
  names `custom: {name, seat}` on the command or policy entry.

### MCP server

From 0.6: [1007](../proposals/1007-agent-mcp-server.md). Module `mcp`, a generator option.

- **R17-172:** The generator option `mcp: true` (in the options of `esdmgen.yaml`, beside `flags`)
  emits the module. Without it the app answers 404 at `/mcp` and both metadata paths, and the
  emission is the one of 0.5.
- **R17-173:** `POST /mcp` takes one JSON-RPC 2.0 message and answers `application/json`. A message
  without `id` (a notification) or without `method` (a response) answers 202 with no body. A JSON
  array is `-32600`; a body that is not JSON is `-32700` with HTTP 400; every other JSON-RPC answer
  has HTTP 200. `GET` and `DELETE /mcp` answer 405 with `Allow: POST`. The app issues no
  `Mcp-Session-Id` and ignores one it gets.
- **R17-174:** The order on `/mcp`: body size (MAX_BODY_BYTES, 413), `Origin`, token (R17-176), JSON
  parse, method. An `Origin` header whose origin is not the origin of `APP_BASE_URL` (default
  `http://localhost:<HTTP_PORT>`, as the token check reads it) and not in the space list
  `MCP_ALLOWED_ORIGINS` is 403 ORIGIN_REFUSED; a request without `Origin` passes. `/mcp` answers
  carry the headers of R15-78 and R16-13.
- **R17-175:** `initialize` answers `protocolVersion` (the requested one when it is in
  MCP_PROTOCOL_VERSIONS, else the newest), `capabilities: {tools: {listChanged: false}, resources:
  {listChanged: false}}`, `serverInfo: {name: <domain name>, version: <app version>}`. A request
  whose `MCP-Protocol-Version` header is not in the list is 400 PROTOCOL_VERSION; without the header
  the newest is read. Methods: `initialize`, `ping` (answers `{}`), `tools/list`, `tools/call`,
  `resources/list`, `resources/read`; any other is `-32601`.
- **R17-176:** In an app with `auth.yaml` every `POST /mcp` needs a token, read by R15-2 and checked
  by the gate of 0.5 (R16-47 included) with the audience of R17-177. Without one: 401 TOKEN_MISSING;
  a failing one: 401 TOKEN_INVALID with the body of R15-3. Both carry `WWW-Authenticate: Bearer
  resource_metadata="<APP_BASE_URL>/.well-known/oauth-protected-resource/mcp"`, the failing one with
  `, error="invalid_token"` after it. An app without `auth.yaml` takes every caller as anonymous.
- **R17-177:** On `/mcp` a token passes the audience check when its `aud` (a string or a list) holds
  the `audience` of `auth.yaml` or the canonical resource URI `<APP_BASE_URL>/mcp` (no trailing
  slash). Every other door keeps R15 and R16 unchanged.
- **R17-178:** With `auth.yaml`, `GET /.well-known/oauth-protected-resource/mcp` and `GET
  /.well-known/oauth-protected-resource` answer the same bytes: `{resource, authorization_servers:
  [<the issuer of auth.yaml, or APP_BASE_URL with issue>], bearer_methods_supported: ["header"],
  resource_name: <domain name>}`, keys in that order, with `Cache-Control: public, max-age=300`,
  never rate limited (R16-10). With `key` mode the issuer is APP_BASE_URL too.
- **R17-179:** The tools are the command and query routes of the model's bounded contexts and of the
  generated `access` and `custom-fields` contexts, except upload commands (R15-47) and doors in
  `challenge` (R16-15). A tool's `name` is the route's 1004 `operationId`; `description` the model's
  `description`, else the route `<context>/<name>`; `inputSchema` the command's data schema with the
  optional string property `_idempotencyKey` added, or for a query an object of its parameters as
  1004 lists them (`page`, `pageSize`, `sort` included), without `required` beyond the query's own.
  `tools/list` answers all tools of the slice sorted by name, without `nextCursor`. A query call
  turns the arguments into the query string as 0008 reads it (a list repeats the key).
- **R17-180:** `?contexts=<a>,<b>` on `/mcp` restricts `tools/list` and `tools/call` to the tools of
  those contexts; a tool outside the slice is `-32602` as an unknown tool. A name that is no bounded
  context of the app is 400 INVALID_PARAMETER.
- **R17-181:** A tool call runs its door in process with the `/mcp` request's token, client address
  and headers: the order of R16-1 from the flag gate on (rate buckets under the door's own name,
  second factor, actor list and custom roles, acting-as, confirmed account, field checks, access
  rule, guards), the same events with the same metadata (R15-12), and the same answer the HTTP route
  gives. The body size of R11-20 applies to the `/mcp` body, not again to the arguments.
- **R17-182:** A 2xx answer is the result `{content: [{type: "text", text: <answer JSON>}],
  structuredContent: <answer when it is an object>, isError: false}`. Any other answer except 500 is
  `{content: [{type: "text", text: <envelope JSON>}], structuredContent: {status, ...envelope},
  isError: true}`. A 500, and a crash of the adapter, are `-32603` with the message `Internal
  error`; an unknown tool `-32602` with `Unknown tool: <name>`; arguments that are not an object
  `-32602`.
- **R17-183:** A command tool call that carries the string argument `_idempotencyKey` (removed from
  the arguments before the door) is remembered: within MCP_IDEMPOTENCY_MS of a 2xx answer, a call
  with the same key and the same subject answers that answer again and runs nothing. The command's
  causation id is `mcp:<SHA-256 hex of the subject (or "") and the key on two lines>`, from which a
  minted id is derived (R10-8), so two calls at once with one key write one event. A call without
  the key runs as the HTTP door runs, with no memory and no fingerprint: two identical calls are two
  calls. A refused call is not remembered. Remembered answers live in `mcp_calls` (section 13);
  expired rows are deleted on write. Query tools have no key.
- **R17-184:** `resources/list` answers `esdm://openapi` (`application/json`, the bytes of
  `/openapi.json`) and, only with `DEV_CONSOLE=true`, `esdm://catalog` (the bytes of
  `/_dev/catalog`). `resources/read` of another URI, or of the catalog outside dev mode, is
  `-32602`.
- **R17-185:** With `mcp: true` the generator refuses 1007-E1 and E2 and warns 1007-W1 (each door
  left out, by route) and W2 (more than MCP_TOOLS_WARN tools). The generated README names the `/mcp`
  endpoint, the metadata URL, `MCP_ALLOWED_ORIGINS`, and, in `issue` mode, that agents need a
  configured token.

## 4. Constants

One value each, in every generator. Times are in milliseconds unless a unit is named.

| Name                                      | Value                                                                                              | Proposal |
|-------------------------------------------|----------------------------------------------------------------------------------------------------|----------|
| DETERMINISTIC_ATTEMPTS                    | 3                                                                                                  | 1002 §2  |
| INITIAL_DELAY_MS / MAX_DELAY_MS           | 500 / 30 000, doubling                                                                             | 1002 §1  |
| DEGRADED_AFTER_MS                         | 300 000                                                                                            | 1002 §3  |
| MUTATE_ATTEMPTS                           | 3                                                                                                  | 1002 §5  |
| BOUNDARY_ATTEMPTS                         | 16                                                                                                 | 0007 §4  |
| BOUNDARY_PAUSE_MS / BOUNDARY_MAX_PAUSE_MS | 25 / 1 000, doubling, a random part of it                                                          | 0007 §4  |
| CAUSE_DEPTH                               | 32 links of a cause chain, the thrown error being the first                                        |          |
| UNREADABLE_ERROR                          | `unreadable error`                                                                                 |          |
| IN_FLIGHT                                 | 16 keys per subscription                                                                           | 1001 M8  |
| WINDOW / WINDOW_BYTES                     | 1024 events behind the oldest open one / 67 108 864 (64 MiB) of payload as text                    |          |
| STOP_DEADLINE_MS                          | 8 000 for what runs when the process is told to stop; compose kills after `stop_grace_period: 15s` |          |
| SAVE_EVERY_MS                             | 100                                                                                                | 1001 M8  |
| STANDSTILL_MS                             | 30 000                                                                                             | 1002 §10 |

**From 0.4.**

| Name                                                         | Value                                                                                                                                                                                                                                                                                         | Proposal             |
|--------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------|
| CLOCK_SKEW_S                                                 | 60                                                                                                                                                                                                                                                                                            | 0004 §2              |
| KEYS_CACHE_MS / KEYS_REFRESH_MIN_MS                          | 3 600 000 / 30 000                                                                                                                                                                                                                                                                            | 0011 §2              |
| ROLE_APPLY_WAIT_MS                                           | 5 000                                                                                                                                                                                                                                                                                         | 0004 §6              |
| ACTING_MAX_MS                                                | 28 800 000 (8 hours)                                                                                                                                                                                                                                                                          | 0004 §7              |
| ACCESS_MS / REFRESH_MS                                       | 900 000 (15 min) / 2 592 000 000 (30 days), the defaults of `auth.yaml`                                                                                                                                                                                                                       | 0004 §10             |
| RESET_MS / CONFIRM_MS                                        | 1 800 000 (30 min) / 604 800 000 (7 days)                                                                                                                                                                                                                                                     | 0004 §10             |
| PASSWORD_MIN / PASSWORD_MAX                                  | 10 / 128                                                                                                                                                                                                                                                                                      | 0004 §10             |
| ARGON2                                                       | m = 19 456 KiB, t = 2, p = 1 (OWASP minimum)                                                                                                                                                                                                                                                  | 0004 §10, 0003 §5    |
| SIGN_IN_WINDOW_MS / SIGN_IN_MAX_FAILURES                     | 900 000 / 5                                                                                                                                                                                                                                                                                   | 0004 §10             |
| SIGN_IN_WAIT_MS / SIGN_IN_MAX_WAIT_MS                        | 1 000 / 60 000, doubling; the name key only (R15-70)                                                                                                                                                                                                                                          | 0004 §10             |
| SIGN_IN_ADDRESS_MAX_WAIT_MS                                  | 3 600 000 (the address key's cap, R15-70)                                                                                                                                                                                                                                                     | 0004 §10             |
| NAME_MAX                                                     | 64 characters (R15-68)                                                                                                                                                                                                                                                                        | generator            |
| TRUSTED_PROXIES                                              | empty (R15-71)                                                                                                                                                                                                                                                                                | 1002, R15-71         |
| MAIL_PER_NAME / MAIL_PER_ADDRESS / MAIL_WINDOW_MS            | 3 / 10 / 3 600 000 (R15-72)                                                                                                                                                                                                                                                                   | 0004 §10             |
| ARGON2_MAX_INFLIGHT / ARGON2_QUEUE_MS / ARGON2_RETRY_AFTER_S | 4 (about 19 MiB each) / 2 000 / 1 (R15-73)                                                                                                                                                                                                                                                    | 1002, R15-73         |
| PERSONAL_WRITES_PER_MIN                                      | 300 per data subject; 0 turns it off (R15-74)                                                                                                                                                                                                                                                 | 0003 §3              |
| API_CSP                                                      | `default-src 'none'; frame-ancestors 'none'` (R15-78)                                                                                                                                                                                                                                         | 1002, R15-78         |
| BODY_READ_TIMEOUT_MS / BODY_IDLE_TIMEOUT_MS                  | 60 000 / 10 000, then 408 REQUEST_TIMEOUT; header and idle timeouts at the proxy (R15-78)                                                                                                                                                                                                     | 1002, R15-78         |
| SESSION_MAX_MS                                               | 2 592 000 000 (30 days), the absolute family limit (R15-80)                                                                                                                                                                                                                                   | 0004 §10             |
| OUTBOX_GRACE_MS                                              | 5 000                                                                                                                                                                                                                                                                                         | 0003 §6              |
| RETENTION_SWEEP_MS                                           | 3 600 000                                                                                                                                                                                                                                                                                     | 0003 §8              |
| CUSTOM_FIELDS_MAX / CUSTOM_FIELDS_BYTES                      | 50 per record and tenant / 16 384                                                                                                                                                                                                                                                             | 0003 §8              |
| NAMED_TYPES_MAX                                              | 50 per tenant                                                                                                                                                                                                                                                                                 | 0017 §3              |
| PATTERN_LIMIT_MS                                             | 50                                                                                                                                                                                                                                                                                            | 0017 §2              |
| TEXT_MAX / LONG_TEXT_MAX / LIST_MAX                          | 1 000 / 10 000 / 50                                                                                                                                                                                                                                                                           | 0017 §1              |
| FILE_SNIFF_BYTES                                             | 8 192                                                                                                                                                                                                                                                                                         | 0012 §2              |
| PENDING_FILE_MS                                              | 3 600 000                                                                                                                                                                                                                                                                                     | 0012 §3              |
| UPLOAD_MAX_DEFAULT / UPLOAD_MAX_LIMIT                        | 10 MB / 100 MB (MB = 1 000 000 bytes)                                                                                                                                                                                                                                                         | 0012 §1              |
| FLAG_POLL_MS                                                 | 10 000                                                                                                                                                                                                                                                                                        | 0002 flags amendment |
| FILE_PUBLIC_CACHE                                            | `public, max-age=300`, the `Cache-Control` of a public file                                                                                                                                                                                                                                   | 0012 §5              |
| UNKNOWN_READ_MODEL                                           | exit code 2 of `ops rebuild-index` for a name with no custom field index                                                                                                                                                                                                                      | 0003 §8              |
| RELEASE_POLL_MS                                              | 1 000                                                                                                                                                                                                                                                                                         | 1002 §13             |
| MAX_BODY_DEPTH                                               | 100                                                                                                                                                                                                                                                                                           |                      |
| MAX_BODY_BYTES                                               | 1 048 576 (1 MiB)                                                                                                                                                                                                                                                                             |                      |
| MAX_ID_LENGTH                                                | 200 characters                                                                                                                                                                                                                                                                                |                      |
| UPGRADE_BATCH                                                | 500 rows                                                                                                                                                                                                                                                                                      |                      |
| DELETED_KEEP_MS / DELETED_SWEEP_MS                           | 86 400 000 (1 day) / 3 600 000 (1 hour)                                                                                                                                                                                                                                                       |                      |
| HEARTBEAT_EVERY_MS / HEARTBEAT_STALE_MS                      | 5 000 / 30 000                                                                                                                                                                                                                                                                                | 1001 M16             |
| WORKER_BEAT_EVERY_MS / WORKER_BEAT_STALE_MS                  | 10 000 / 60 000                                                                                                                                                                                                                                                                               | 1002 §3              |
| HEALTH_READ_DEADLINE_MS                                      | 2 000                                                                                                                                                                                                                                                                                         | 1002 §3              |
| STALL_MS (ESDB)                                              | 10 000 for every call (observe, load, query, head, recent, append, probe): a deadline on the answer, not only a connect timeout; an SDK client without one gets it added                                                                                                                      | 1002 §10             |
| READ_DEADLINE_MS (PG)                                        | 10 000 for every read (feed page, load, head, boundary query, recent, probe, a page of `ops verify`), the wait for the pool included                                                                                                                                                          | 1002 §10             |
| WRITE_DEADLINE_MS                                            | 20 000 for the whole append (wait in the AppendQueue, lock wait, boundary reads, insert) and for schema statements on PostgreSQL; then ReadTimeout, transient, and a command answers 503 STORE_UNAVAILABLE. On both targets the time after which a lost race on a boundary is not tried again | 1002 §10, 0007 §4    |
| PG_CONNECT_TIMEOUT_MS                                        | 5 000 (below READ_DEADLINE_MS, so that 28P01 surfaces)                                                                                                                                                                                                                                        | 1002 §11             |
| FEED_PAGE / FEED_PAGE_BYTES (PG)                             | 100 / 8 388 608 (8 MiB) of payload as text                                                                                                                                                                                                                                                    | 1001 M8              |
| POLL_INTERVAL_MS (PG)                                        | 2 000                                                                                                                                                                                                                                                                                         |                      |
| APPEND_BATCH (PG)                                            | 32 per transaction, 1 batch in flight                                                                                                                                                                                                                                                         |                      |
| APPEND_LOCK / SCHEMA_LOCK (PG)                               | advisory 4711 / 4712                                                                                                                                                                                                                                                                          | 1001 §4              |
| SCHEMA_LOCK_TIMEOUT_MS (PG)                                  | 2 000                                                                                                                                                                                                                                                                                         |                      |
| IDLE_TRANSACTION_MS (PG)                                     | 5 000                                                                                                                                                                                                                                                                                         | 1002 §10             |
| VERIFY_PAGE (PG)                                             | 5 000 rows                                                                                                                                                                                                                                                                                    |                      |
| PG connections                                               | 10 for commands and reads, the one that appends included; 3 for feeds; 1 that listens. An api has the first 10 only, a worker all 14, since its policies and process managers send commands. All threads, isolates and processes of a role share them, and given up ones count (R11-5c)       | 1002 §10             |
| `statement_timeout` (PG)                                     | 20 000 (WRITE_DEADLINE_MS) on a connection that appends, 10 000 (READ_DEADLINE_MS) on every other, 0 in the transaction of the schema change (R11-5)                                                                                                                                          | 1002 §10             |
| READ_DATABASE                                                | `app`: the MongoDB database of every row, cursor, status and instance, on both roles (`MONGO_DB: app` in compose), never the name of the app                                                                                                                                                  |                      |
| Mongo pool (R5-2)                                            | `maxPoolSize` 100, wait for a connection (`maxWaitTimeMS`) 5 000, life time of a connection (`maxConnectionLifeTimeMS`) 30 000, `connectTimeoutMS` 10 000, read (`readTimeoutMS`, `socketTimeoutMS`) 10 000                                                                                   |                      |
| READ_STORE_DEADLINE_MS                                       | 5 000 to find a server of the read store (`serverSelectionTimeoutMS`)                                                                                                                                                                                                                         | 1002 §10             |
| COMMIT_RACES (PM)                                            | 16                                                                                                                                                                                                                                                                                            |                      |
| TICK_MS (PM)                                                 | 250                                                                                                                                                                                                                                                                                           |                      |
| MAX_WAKE_MS (PM)                                             | 3 600 000 (1 hour)                                                                                                                                                                                                                                                                            |                      |
| MAX_DISPATCHES (PM)                                          | 8 per worker                                                                                                                                                                                                                                                                                  |                      |
| HALTED_LIST_CAP                                              | 100 per manager on /health                                                                                                                                                                                                                                                                    |                      |
| LOGGED_ANSWER_CHARS                                          | 2 000                                                                                                                                                                                                                                                                                         | 0010 §2              |
| HANDLER_ROUNDS / HANDLER_ROUND_PAUSE_MS                      | 2 / 1 000                                                                                                                                                                                                                                                                                     | 1002 §16             |
| OUTBOUND_TIMEOUT_MS                                          | 10 000                                                                                                                                                                                                                                                                                        | 1002 §16             |
| FOLDED_LIMIT (memo of sort copies)                           | 50 000 entries, cleared whole when full                                                                                                                                                                                                                                                       |                      |
| FACTOR_LIMIT (memo of word factors)                          | 200 000 entries, cleared whole when full                                                                                                                                                                                                                                                      |                      |
| OTel export interval                                         | 10 000                                                                                                                                                                                                                                                                                        |                      |
| Compose healthcheck                                          | every 1 s while starting (start period 120 s), every 30 s after, timeout 5 s, 3 retries                                                                                                                                                                                                       |                      |
| App container limit                                          | cpus 2, memory 1 GiB for every app container (api, worker); HTTP threads = APP_CPUS when handlers do not block, up to 10 request threads when they do; the CPU limit is the same for both                                                                                                     |                      |

**From 0.5.**

| Name                                                   | Value                                                                                              | Proposal                  |
|--------------------------------------------------------|----------------------------------------------------------------------------------------------------|---------------------------|
| RATE_WINDOWS                                           | `1s` = 1, `1m` = 60, `1h` = 3 600, `1d` = 86 400 seconds                                           | 1002 rate limits §1       |
| RATE_LIMITS_FILE                                       | `rate-limits.yaml` (R16-9)                                                                         | 1002 rate limits §2       |
| RATE_LIMIT_STORE                                       | `memory` only, per API process (R16-8)                                                             | 1002 rate limits §5       |
| X_FRAME_OPTIONS                                        | `DENY` without FRAME_ANCESTORS, absent with it (R16-13)                                            | 1002 rate limits §6       |
| CHALLENGE_COST / CHALLENGE_COST_MIN                    | 50 000 / 1 000 (below only in dev mode) (R16-19)                                                   | 1002 rate limits §9       |
| CHALLENGE_MS                                           | 300 000 (5 min)                                                                                    | 1002 rate limits §9       |
| CHALLENGE_RATE                                         | 30/1m, burst 30, key `address` (R16-16)                                                            | 1002 rate limits §9       |
| USED_CHALLENGES_MAX                                    | 100 000 ids per API process (R16-18)                                                               | 1002 rate limits §9       |
| HKDF labels                                            | `esdm/aead/v1`, `esdm/lookup/v1`, `esdm/key-id/v1`; 0.4 lookup label `personal-lookup`             | 0003 key ring §2          |
| KEY_ID_BYTES                                           | 8 (16 hex digits)                                                                                  | 0003 key ring §3          |
| REKEY_BATCH                                            | 500 rows                                                                                           | 0003 key ring §6          |
| AUDIT_PAGE_DEFAULT / AUDIT_PAGE_MAX                    | 50 / 200                                                                                           | 0003 audit log §2         |
| TOTP_PARAMS                                            | HMAC-SHA1, 6 digits, 30 s step, drift 1 step, secret 20 bytes                                      | 0004 second factor §3     |
| FACTOR_CHALLENGE_MS                                    | 300 000 (5 min), also the passkey ceremony                                                         | 0004 second factor §3, §4 |
| RECOVERY_CODES                                         | 10 codes of 80 bits, 16 base32 characters each                                                     | 0004 second factor §3     |
| FACTOR_HEADER                                          | `Bearer error="insufficient_user_authentication", error_description="A second factor is required"` | 0004 second factor §1     |
| BACKCHANNEL_EVENT                                      | `http://schemas.openid.net/event/backchannel-logout`                                               | 0011 early token end §3   |
| LOGOUT_BODY_MAX_BYTES                                  | 16 384 (R16-49)                                                                                    | 0011 early token end §3   |
| FILE_CSP                                               | `default-src 'none'; frame-ancestors <'none' or FRAME_ANCESTORS>; sandbox`                         | 0012 safe downloads §1    |
| INLINE_IMAGE_TYPES                                     | `image/png`, `image/jpeg`, `image/gif`, `image/webp`                                               | 0012 safe downloads §1    |
| FILE_EXTENSIONS                                        | png, jpg, gif, webp, pdf, odt, ods, odp, docx, xlsx, pptx, txt; any other type `bin`               | 0012 safe downloads §1    |
| UPLOAD_SCAN_MS / SCAN_RETRY_AFTER_S                    | 30 000 / 5                                                                                         | 0012 safe downloads §2    |
| SCAN_CHUNK_BYTES / SCAN_PING_MS                        | 65 536 / 10 000                                                                                    | 0012 safe downloads §2    |
| SCAN_FRESH_MS                                          | 30 000: `uploads` is `ok` while the last `PONG` is this recent (R16-52)                            | 0012 safe downloads §2    |
| AUDIT_FAIL_CVSS                                        | 7.0 (high); a finding without a score counts as high                                               | 1008 §4                   |
| SECURITY_MAX_CONNECTIONS / SECURITY_CHECK_MS           | 200 / 60 000                                                                                       | 1008 §1                   |
| PROXY_READ_HEADER_S / PROXY_READ_BODY_S / PROXY_IDLE_S | 10 / 60 / 120                                                                                      | 1009 §1                   |
| PROXY_NOFILE                                           | 65 536                                                                                             | 1009 §1                   |
| HSTS_MAX_AGE                                           | 31 536 000                                                                                         | 1009 §1                   |
| PROXY_SUBNET / PROXY_ADDRESS                           | `172.31.250.0/24` / `172.31.250.2`                                                                 | 1009 §1                   |
| BACKUP_SCHEDULE / RESTORE_TEST_SCHEDULE                | daily 02:30 / Sundays 04:00, host local time                                                       | 1009 §3, §4               |
| BACKUP_KEEP                                            | `--keep-daily 7 --keep-weekly 4 --keep-monthly 6`                                                  | 1009 §3                   |
| RESTORE_READY_S                                        | 300                                                                                                | 1009 §4                   |
| CLOCK_STEP_MAX_S                                       | 86 400, the largest `seconds` of one `advance-clock` call                                          | 1003                      |

**From 0.6.**

| Name                                                           | Value                                                                                                                                                                                                    | Proposal               |
|----------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------|
| SCHEDULE_ROWS_MAX                                              | 10 000 rows per run (R17-9)                                                                                                                                                                              | 0013 §2                |
| SCHEDULE_CAUSATION                                             | `schedule:<actor>:<due ISO UTC ms>:<row id or ->` (R17-10)                                                                                                                                               | 0013 §2                |
| EVERY_RANGE                                                    | `m` 1 to 60, `h` 1 to 24, from the Unix epoch (R17-7)                                                                                                                                                    | 0013 §1                |
| DEV_RETRY_MS                                                   | 30 000: the longest `POST /_dev/run-schedule` tries a transient failure again (R17-13)                                                                                                                   | 0013                   |
| HTML_ESCAPES                                                   | `&amp;` `&lt;` `&gt;` `&quot;` `&#39;` (R17-19)                                                                                                                                                          | 0014 §1                |
| NOTIFY_DIRECTORY_REFRESH_MS                                    | 3 600 000 (one hour)                                                                                                                                                                                     | 0020 §2                |
| NOTIFY_ATTEMPTS                                                | 5                                                                                                                                                                                                        | 0020 §5                |
| NOTIFY_MAX_AGE_MS                                              | 86 400 000 (one day)                                                                                                                                                                                     | 0020 §5                |
| NOTIFY_BATCH                                                   | 100 rows per worker pass (R17-30)                                                                                                                                                                        | 0020 §5                |
| NOTIFY_PAGE_DEFAULT / NOTIFY_PAGE_MAX                          | 20 / 100 (R17-34)                                                                                                                                                                                        | 0020 §6                |
| NOTIFY_ERASED_DEFAULT                                          | `-` (R17-32)                                                                                                                                                                                             | 0020 §3                |
| NOTIFY_PUSH_TTL_S                                              | 86 400                                                                                                                                                                                                   | 0020 §4                |
| NOTIFY_PUSH_TEXT_MAX                                           | 200 code points                                                                                                                                                                                          | 0020 §3                |
| VAPID_TOKEN_S                                                  | 43 200 (12 h; RFC 8292 allows at most 24 h)                                                                                                                                                              | 0020 §4                |
| PUSH_SUBSCRIPTIONS_MAX / CHAT_TARGETS_MAX                      | 10 per subject / 20 per tenant                                                                                                                                                                           | 0020 §4, §6            |
| TEAMS_CARD                                                     | Adaptive Card version `1.4`, action title `Open` (R17-43)                                                                                                                                                | 0020 §4                |
| Delivery states                                                | `pending`, `sent`, `failed`, `gone`, `skipped`                                                                                                                                                           | 0020 §5                |
| WEBHOOK_ATTEMPTS / WEBHOOK_ATTEMPTS_MAX                        | 6 / 10                                                                                                                                                                                                   | 0015 §3                |
| WEBHOOK_DELAYS                                                 | 10 s, 60 s, 300 s, 1 800 s, 7 200 s; every later attempt 7 200 s                                                                                                                                         | 0015 §3                |
| WEBHOOK_TIMEOUT_MS                                             | 10 000 (the whole call, as OUTBOUND_TIMEOUT_MS)                                                                                                                                                          | 0015 §3                |
| WEBHOOK_ANSWER_BYTES                                           | 65 536                                                                                                                                                                                                   | 0015 §3                |
| WEBHOOK_TYPES_MAX / WEBHOOK_URL_MAX                            | 50 / 2 048 characters                                                                                                                                                                                    | 0015 §2                |
| WEBHOOK_MAX_PER_TENANT                                         | 20                                                                                                                                                                                                       | 0015 §2                |
| WEBHOOK_SECRET_BYTES                                           | 32 (a minted secret, base64url without padding, 43 characters)                                                                                                                                           | 0015 §2                |
| WEBHOOK_HALT_RETAIN_MS                                         | 2 592 000 000 (30 days, R17-186)                                                                                                                                                                         | 0015 §3                |
| WEBHOOK_SECRET_ENV_PREFIX                                      | `WEBHOOK_SECRET_`                                                                                                                                                                                        | 0015 §2                |
| WEBHOOK_SIGNATURE_HEADER                                       | `X-Signature`                                                                                                                                                                                            | 0015 §2                |
| WEBHOOK_BLOCKED_RANGES                                         | 0.0.0.0/8, 10.0.0.0/8, 100.64.0.0/10, 127.0.0.0/8, 169.254.0.0/16, 172.16.0.0/12, 192.168.0.0/16, 224.0.0.0/4, 240.0.0.0/4, ::/128, ::1/128, fc00::/7, fe80::/10, ff00::/8, and IPv4-mapped IPv6 of each | 0015 §2                |
| STREAM_KEEPALIVE_MS / STREAM_RETRY_MS                          | 15 000 / 3 000                                                                                                                                                                                           | 0016 §1                |
| STREAM_REPLAY_MAX                                              | 1 000 store events after the resume id                                                                                                                                                                   | 0016 §3                |
| STREAM_MAX_PER_PROCESS / STREAM_MAX_PER_CALLER                 | 1 000 / 5                                                                                                                                                                                                | 0016 §6                |
| STREAM_BUFFER_EVENTS                                           | 1 000 messages not yet written                                                                                                                                                                           | 0016 §6                |
| ALERT_SIGN_IN_FAILED_PER_5M                                    | 50                                                                                                                                                                                                       | 1006 §6                |
| ALERT_429_PER_5M                                               | 200 per door                                                                                                                                                                                             | 1006 §6                |
| ALERT_CHALLENGE_FAILED_PER_5M                                  | 100                                                                                                                                                                                                      | 1006 §6                |
| VERSIONS_LOCK                                                  | `<model>/versions.lock.json`, `format` 1                                                                                                                                                                 | 0018 §8                |
| EXPORT_MAX_ROWS / EXPORT_MAX_ROWS_LIMIT                        | 100 000 / 1 000 000                                                                                                                                                                                      | 0008 export §1         |
| EXPORT_PDF_MAX_ROWS                                            | 5 000                                                                                                                                                                                                    | 0008 export §5         |
| EXPORT_SYNC_MAX_ROWS / EXPORT_PDF_SYNC_MAX_ROWS                | 10 000 / 500                                                                                                                                                                                             | 0008 export §6         |
| EXPORT_CHUNK_ROWS                                              | 1 000                                                                                                                                                                                                    | 0008 export §3         |
| EXPORT_MAX_MS                                                  | 300 000 (5 min), synchronous stream                                                                                                                                                                      | 0008 export §3         |
| EXPORT_JOB_MAX_MS / EXPORT_JOB_LEASE_MS                        | 3 600 000 (1 h) / 60 000                                                                                                                                                                                 | 0008 export §6         |
| EXPORT_JOB_ATTEMPTS                                            | 3                                                                                                                                                                                                        | 0008 export §6         |
| EXPORT_JOBS_PER_WORKER / EXPORT_JOBS_PER_CALLER                | 1 / 3                                                                                                                                                                                                    | 0008 export §6         |
| EXPORT_RETRY_S                                                 | 5, the `Retry-After` of EXPORT_JOBS_BUSY and of an open job (R17-112)                                                                                                                                    | 0008 export §6         |
| EXPORT_KEEP_MS / EXPORT_SWEEP_MS                               | 86 400 000 (24 h) / 600 000 (10 min)                                                                                                                                                                     | 0008 export §6         |
| EXPORT_SEAL_CHUNK_BYTES                                        | 65 536                                                                                                                                                                                                   | 0008 export §6         |
| PERSONAL_EXPORT_RATE                                           | `3/1h`, burst 3, per subject and caller                                                                                                                                                                  | 0019 §6                |
| PERSONAL_EXPORT_SYNC_MAX_ROWS / PERSONAL_EXPORT_SYNC_MAX_BYTES | 5 000 / 50 000 000                                                                                                                                                                                       | 0019 §6                |
| PERSONAL_EXPORT_MAX_MS                                         | 300 000 (5 min), synchronous stream                                                                                                                                                                      | 0019 §6                |
| IMPORT_MAX_BYTES / IMPORT_MAX_ROWS / IMPORT_ATOMIC_MAX_ROWS    | 10 000 000 / 10 000 / 1 000                                                                                                                                                                              | 1004 bulk import       |
| IMPORT_RETRIES                                                 | 3                                                                                                                                                                                                        | 1004 bulk import §4    |
| FORMULA_PREFIXES                                               | `=`, `+`, `-`, `@`, tab, carriage return                                                                                                                                                                 | 1004 bulk import §2    |
| HOST_LINK_CODE_MS                                              | 600 000 (ten minutes)                                                                                                                                                                                    | 0011 host platforms §4 |
| HOST_LINK_ALPHABET                                             | `BCDFGHJKLMNPQRSTVWXZ`, 8 characters, shown `XXXX-XXXX`                                                                                                                                                  | 0011 host platforms §4 |
| HOST_LINK_RATE                                                 | `10/1h`, burst 10, key `caller`, both complete doors                                                                                                                                                     | 0011 host platforms §4 |
| HOST_TENANT_SEGMENT                                            | 1 to 128 of `[A-Za-z0-9._-]`                                                                                                                                                                             | 0011 host platforms §2 |
| CUSTOM_DIR                                                     | `custom/`                                                                                                                                                                                                | 1005 §3                |
| CUSTOM_LEDGER                                                  | `.custom-stubs.json`                                                                                                                                                                                     | 1005 §3                |
| CUSTOM_MARKER                                                  | `esdm-stub: <name> <16 hex digits>`                                                                                                                                                                      | 1005 §3                |
| CUSTOM_STUB_MS                                                 | 5 000                                                                                                                                                                                                    | 1005 §2                |
| CUSTOM_MESSAGE_MAX                                             | 500 characters                                                                                                                                                                                           | 1005 §2                |
| MCP_PROTOCOL_VERSIONS                                          | `2025-06-18`, `2025-11-25`, `2026-07-28` (newest last)                                                                                                                                                   | 1007 §1                |
| MCP_IDEMPOTENCY_MS                                             | 600 000 (ten minutes)                                                                                                                                                                                    | 1007 §2b               |
| MCP_METADATA_MAX_AGE_S                                         | 300                                                                                                                                                                                                      | 1007 §1b               |
| MCP_TOOLS_WARN                                                 | 64                                                                                                                                                                                                       | 1007 W2                |
| CLOCK_FOLLOW_MS                                                | 1 000: how often a worker takes the shared dev clock (1003)                                                                                                                                              | 1003                   |

| Exit code | App                                                                                                                                        | `ops`                                                                                                                                                                                                                                                                              |
|-----------|--------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 0         | ok                                                                                                                                         | ok                                                                                                                                                                                                                                                                                 |
| 1         | failure: a part that ended or cannot start (R11-30), the third failure of a boot step (R11-27), a loop that stood still (R11-29, also 137) | halted, degraded, a refused repair (NOT_HALTED, WRONG_EVENT), or a broken hash chain (`verify`); from 0.5 also rows of another key left (`rekey`) and BAD_FORGET_LIST (`forgotten-export`, `forgotten-import`)                                                                     |
| 2         |                                                                                                                                            | unknown id (UNKNOWN_SUBSCRIPTION, UNKNOWN_PROCESS, UNKNOWN_INSTANCE); from 0.4 also UNKNOWN_READ_MODEL (`rebuild-index`), an unknown name and NO_SIGN_IN (`lock-account`, `unlock-account`); from 0.5 also NO_TOKEN_TABLE (`token-end`) and NO_AUDIT_INDEX (`rebuild-audit-index`) |
| 3         |                                                                                                                                            | store (STORE_UNAVAILABLE, MISCONFIGURED)                                                                                                                                                                                                                                           |
| 64        | bad APP_ROLE                                                                                                                               | usage: nothing on stdout, the usage on stderr                                                                                                                                                                                                                                      |
| 78        | configuration: what the table under [failure](#failure) calls misconfigured, at boot; never a crash loop                                   |                                                                                                                                                                                                                                                                                    |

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

| Field          | Type                                                                                       | Meaning                                                                                                                                                                           |
|----------------|--------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `_id`          | text                                                                                       | the instance key (correlation value); the instance id on /health and in `ops`                                                                                                     |
| `state`        | object                                                                                     | the state (0006), defaults filled                                                                                                                                                 |
| `position`     | integer                                                                                    | position of the last applied event, -1 when none (R3-2); missing or null: a live record of an older release (R11-13, R6-2f)                                                       |
| `retired`      | bool                                                                                       | true once endsWhen held                                                                                                                                                           |
| `retiredAt`    | integer or null                                                                            | position at which the instance retired; events at or below it are passed over                                                                                                     |
| `timers`       | object: name -> `{armingId: text, due: ISO text}`                                          | armed timers (R11-3)                                                                                                                                                              |
| `nextDue`      | ISO text or null                                                                           | earliest `due` of `timers`; the tick reads it                                                                                                                                     |
| `outbox`       | list of `{id, command, type, data}`                                                        | owed commands in order                                                                                                                                                            |
| `halted`       | null or `{error, command: {id, type} or null, event: {id, type} or null, attempts, since}` | the halt. `false` and missing are live, like null. The older shapes `true` and a text read as a halt on the head outbox entry with attempts 3 and the error `unknown` or the text |
| `failures`     | integer, absent when none                                                                  | failures of the head outbox command                                                                                                                                               |
| `stepFailures` | integer, absent when none                                                                  | failures of the step in `failingStep`                                                                                                                                             |
| `failingStep`  | text, absent when none                                                                     | `event:<event id>` or `timer:<name>:<armingId>`                                                                                                                                   |
| `parked`       | bool, absent when never parked                                                             | true while events wait in the inbox                                                                                                                                               |

Two indexes are required, because the tick reads every TICK_MS: one on `nextDue`, and one that finds the instances with a command in
`outbox`. Every other index, here and on read models, is allowed and never required (0008, 0009).

Inbox `pm_<manager>_inbox`: `{_id: "<instance>:<event id>", instance, position, event}`, drained in `position` order.

There are no other fields: no `key`, `manager`, `pending` or `strikes`, and no `halted: true` with a separate halt record.

## 8. Process manager writes

"Live" is the filter `{halted: {$in: [null, false]}}`, which also matches a missing field; "halted" is
`{halted: {$nin: [null, false]}}`.

| Write                               | Filter                                                                                                                                                                            | Update                                                                                                                                                                                                    |
|-------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| event step                          | `_id`, live, `position` below `event.position` or null or missing; upsert                                                                                                         | `$set` state, position, retired, retiredAt, timers, nextDue; `$push` (`$each`) only the new commands of this step onto `outbox`; `$setOnInsert: {halted: null}`, plus `outbox: []` when it pushes nothing |
| timer step                          | `_id`, live, `position` = the one the step was computed from (when that is -1: -1, null or missing), `timers.<name>.armingId` = the arming it fired, `parked` not true; no upsert | the same fields, without an insert                                                                                                                                                                        |
| command sent                        | `_id`                                                                                                                                                                             | in ONE update `$pull` of the `outbox` entry with its id and `$unset failures`                                                                                                                             |
| send failed                         | `_id`                                                                                                                                                                             | `$set failures`, or `$set halted`                                                                                                                                                                         |
| step failed                         | `_id`; creates the record of a first event                                                                                                                                        | `$set stepFailures, failingStep`, and `halted` when it halts; `$setOnInsert` for the rest of a new record                                                                                                 |
| step went through, after its commit | `_id`, `failingStep` = this step                                                                                                                                                  | `$unset stepFailures, failingStep`                                                                                                                                                                        |
| park                                | `_id`                                                                                                                                                                             | insert into the inbox, `$set parked: true`                                                                                                                                                                |
| drain                               | `_id`                                                                                                                                                                             | delete the inbox entry; when the inbox is empty `$unset parked`; then count the inbox again and `$set parked: true` when an entry arrived meanwhile                                                       |
| `ops` retry, skip                   | `_id`                                                                                                                                                                             | only `halted`, the counts, the skipped outbox entry or timer arming, and `parked`; a skip that drops an inbox entry and unsets `parked` counts the inbox again like a drain                               |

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

**Version 2 (from 0.4).** The rules below take over for new rows; version 1 rows keep verifying with the formula above.

- **R15-36:** `eventstore` and `personal_events` rows are written in the EventSourcingDB shape of
  0003 §4 with `hash_version` 2 and the v2 formula; v1 rows stay as they are and verify with v1.
  The trigger and function are `eventstore_hash_chain_v2` (R8-3). Both targets hash the same
  metadata: on EventSourcingDB, `caller`, correlation and causation sit in `data.nimbusMeta`; on
  PostgreSQL they are the columns `caller`, `correlation_id` and `causation_id`, and the hashed
  `data` is `eventstore_data_v2(payload, correlation_id, causation_id, caller)`, the same envelope
  as text: `{"payload": ..., "nimbusMeta": {"correlationid", "causationid", "caller"}}` as jsonb
  text, a null part left out. A null correlation is left out on both targets, never written as
  null. A trigger of an older release that boots beside this one sorts before
  `eventstore_hash_chain_v2`, so the v2 trigger writes last and the chain stays whole.
- **R15-37:** `ops verify` checks both tables; in `personal_events` each subject is its own chain.
  A row after a v2 row with another version is broken. The output adds `personalChains` and
  `personalBroken`.
- **R15-38:** The official EventSourcingDB client's hash check accepts every v2 row (vector test).
- **R15-64:** Both targets write the same envelope: `nimbusMeta` holds `correlationid`,
  `causationid` and `caller` (0003 section 4), and nothing else that the event names. An event's
  CloudEvents `dataschema` is kept by neither target; the generated commands set none. An event of
  an older release on EventSourcingDB that holds one is read as it is.

## 10. Telemetry names

`<store>` is `eventsourcingdb` or `postgresql`.

| Span                   | Kind     | One per                                                                                   | Attributes                                                                                                                                                                                     | Status ERROR when                         |
|------------------------|----------|-------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------|
| `HTTP <METHOD> <path>` | SERVER   | HTTP request                                                                              | `http.method`, `url.path`, `http.target` (the path, R11-32), `correlation_id`, `http.status_code` (set after the answer)                                                                       | the status is >= 400 or the handler threw |
| `router.route`         | INTERNAL | command or query routed: over HTTP, and every command a policy or a process manager sends | `messaging.system` = `nimbusRouter`, `messaging.router_name` = `commandRouter` or `queryRouter`, `messaging.operation` = `route`, `messaging.destination` = the message type, `correlation_id` | any error is thrown                       |
| `<store>.writeEvents`  | CLIENT   | append call                                                                               | `db.system` = `<store>`, `db.operation` = `writeEvents`                                                                                                                                        | the append fails, a lost race included    |

There is no other span: none for a read, a feed, MongoDB, a subscription, a process manager step or an outbound call.

| Metric                               | Type, unit                                                                                  | Labels                                                                                          |
|--------------------------------------|---------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| `router_messages_routed_total`       | counter                                                                                     | `router_name`, `message_type` (`unknown` for an input without type), `status` = success / error |
| `router_routing_duration_seconds`    | histogram, `s`                                                                              | `router_name`, `message_type`                                                                   |
| `<store>_operation_total`            | counter                                                                                     | `operation` = writeEvents, `status`                                                             |
| `<store>_operation_duration_seconds` | histogram, `s`                                                                              | `operation`                                                                                     |
| `<store>_event_size_bytes`           | histogram, `By`; one record per event: the UTF-8 size of the event as the app serializes it | none                                                                                            |

The resource has `service.name` = OTEL_SERVICE_NAME, else the app name. Export is OTLP over HTTP to
`$OTEL_EXPORTER_OTLP_ENDPOINT/v1/traces` and `/v1/metrics`, metrics at the interval of section 4. The name of the
instrumentation scope is not part of the contract.

## 11. Stored shapes of 0.4

PostgreSQL tables of the R15 rules, on every target.

| Table                  | Columns                                                                                                                                                                                                                                                                                                                                                                               | Written by                             |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------|
| `eventstore` (v2 rows) | as 0.3 plus `specversion`, `datacontenttype`, `traceparent`, `tracestate`, `caller`; `hash_version` 2; the hash covers `eventstore_data_v2(payload, correlation_id, causation_id, caller)` (R15-36)                                                                                                                                                                                   | append                                 |
| `personal_events`      | `id`, `position` (the read order, drawn under the subject's lock so it follows commit order), `subject` (the data subject or `record/field`), `source`, `type`, `time`, `data` (a custom field value as `data.value`), `specversion`, `datacontenttype`, `predecessorhash`, `hash`, `hash_version`, `traceparent`, `tracestate`, `event_id` (the store event it belongs to)           | R15-29                                 |
| `secrets`              | `key` (`<aggregate>/<id>/<field>`), `kind` (`hash`, `encrypt`), `value`, `nonce`, `changed_at`; the sign-in password's hash lives here only                                                                                                                                                                                                                                           | R15-34, R15-62                         |
| `outbox`               | `id`, `event` (jsonb), `subject_lock`, `created_at`                                                                                                                                                                                                                                                                                                                                   | R15-30 (EventSourcingDB target only)   |
| `personal_lookup`      | `id`, `scope` (`<event type>/<field>`), `hash` (HMAC-SHA256 of the normalised value, hex), `subject` (the data subject), `event_id` (the store event, the outbox id on EventSourcingDB)                                                                                                                                                                                               | R15-59, R15-60                         |
| `forgotten`            | `subject`, `at`                                                                                                                                                                                                                                                                                                                                                                       | R15-33                                 |
| `sessions`             | `hash`, `family`, `account`, `created_at`, `expires_at`, `ended_at`; `family_started_at` bounds it (SESSION_MAX_MS, R15-80)                                                                                                                                                                                                                                                           | R15-25, R15-80                         |
| `sign_in_tokens`       | `hash`, `account`, `purpose`, `expires_at`, `used_at`                                                                                                                                                                                                                                                                                                                                 | R15-26                                 |
| `sign_in_accounts`     | `name` (the sign-in name, folded to lower case; key), `account` (unique), `tenant`, `actors` (jsonb), `confirmed_at`, `created_at`, `locked_at` (R15-80); no password hash (the `secrets` row owns it, R15-62)                                                                                                                                                                        | R15-21, R15-24, R15-33, R15-62, R15-80 |
| `personal_newest`      | `subject` (the data subject), `field`, `record` (the event store subject of the writing event; empty for the subject's own newest value), `value` (jsonb), `position`, `event_id`, `previous` (jsonb, the value a pending write replaced, EventSourcingDB target); key (`subject`, `field`, `record`). With it `personal_rate` (`subject` key, `minute`, `count`) for the write limit | R15-74                                 |
| `sign_in_failures`     | `key` (name or address), `count`, `window_start`, `wait_until`                                                                                                                                                                                                                                                                                                                        | R15-23                                 |
| `sign_in_mails`        | `key` (name or address), `count`, `window_start`                                                                                                                                                                                                                                                                                                                                      | R15-72                                 |
| `cf_<read model>`      | `record`, `field`, `text_value`, `number_value`, `date_value`, `bool_value`, `list_value`                                                                                                                                                                                                                                                                                             | R15-40                                 |

On the EventSourcingDB target the app needs PostgreSQL as soon as the model has a personal or secret
field, custom fields or own sign-in; boot exits 78 without `PG_URL` then. Its password is a secret
of its own, `PG_PASSWORD`, never another token reused: the compose file names it in its header and
refuses to start without it.

**Roles (R15-35).** Every PostgreSQL database of the app has two login roles, neither a superuser:

| Role  | Holds                                                                                                                                                             |
|-------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| owner | owns the database and the schema; makes and migrates the event store (`ops migrate`); its password is a secret of its own                                         |
| app   | CONNECT; USAGE and CREATE on the schema (its runtime tables); SELECT and INSERT on `eventstore` only; DELETE on the tables R15-35 names; cannot GRANT itself more |

The init script of a new volume makes both roles and removes the password of the image's
superuser. An existing volume from 0.3 is moved by a dump and a restore as the owner.

## 12. Stored shapes of 0.5

PostgreSQL tables of the R16 rules, on every target that has PostgreSQL (R15-29, R16-3).

| Table              | Columns                                                                                                                                                                                                                                                                        | Written by             |
|--------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------|
| `secrets`          | as 0.4 plus `key_id` (text, null for `hash` rows and the 0.4 format)                                                                                                                                                                                                           | R16-22, R16-25         |
| `personal_lookup`  | as 0.4 plus `key_id` (text, null for the 0.4 format); index (`scope`, `key_id`, `hash`)                                                                                                                                                                                        | R16-22, R16-25         |
| `audit_index`      | `event_id` (key), `position`, `store_subject`, `context`, `aggregate`, `record_id`, `type` (the stored type), `time`, `caller_subject`, `caller_real`, `caller_tenant`, `data_subjects` (text[]), `record_tenant`; indexes (`caller_subject`, `time`), (`caller_real`, `time`) | R16-32, R16-33         |
| `sign_in_accounts` | as 0.4 plus `totp_step` (bigint, null while TOTP is off)                                                                                                                                                                                                                       | R16-37, R16-38         |
| `sessions`         | as 0.4 plus `amr` (jsonb, on the first row of a family: the list of the sign-in that started it)                                                                                                                                                                               | R16-41                 |
| `sign_in_tokens`   | as 0.4; new purposes `factor`, `recovery`, `passkey` (a sign-in challenge has the account `''`)                                                                                                                                                                                | R16-39, R16-40, R16-43 |
| `sign_in_passkeys` | `credential_id` (key, base64url), `account`, `public_key` (COSE, base64url), `counter` (bigint), `transports` (jsonb), `created_at`                                                                                                                                            | R16-43, R16-44         |
| `token_not_before` | `subject` (key), `not_before` (timestamptz, whole seconds); only in `key` and `issuer` apps                                                                                                                                                                                    | R16-48                 |
| `logout_jti`       | `jti_hash` (key, SHA-256 hex), `expires_at`                                                                                                                                                                                                                                    | R16-49                 |

Secrets keys new in 0.5: `<aggregate>/<account>/totp` and `<aggregate>/<account>/totp-pending` (`encrypt`). The app role of
R15-35 gets DELETE on `sign_in_passkeys` and `logout_jti`, and on `audit_index` (for R16-33, which the owner runs); it never
gets DELETE on `token_not_before`.

The forget list of `forgotten-export` (R16-27) and the restic snapshot of R16-59 are not tables but fixed shapes of their own
rule. Rate buckets (R16-8) and used challenges (R16-18) live in the memory of the API process and are never stored.

## 13. Stored shapes of 0.6

PostgreSQL tables of the R17 rules, on both targets (an EventSourcingDB app needs `PG_URL` for them: R17-46, R17-51,
R17-113, R17-154).

| Table                      | Columns                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Written by         |
|----------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------|
| `notification_directory`   | `subject`, `tenant` (text, `''` for none), `actors` (jsonb), `seen_at`; key (`subject`, `tenant`); index (`tenant`)                                                                                                                                                                                                                                                                                                                                                       | R17-26             |
| `notification_inbox`       | `id` (uuid, key), `notification`, `event_id`, `subject` (the event's store subject), `recipient`, `tenant` (null for none), `created_at`, `read_at`; index (`recipient`, `created_at` desc)                                                                                                                                                                                                                                                                               | R17-28, R17-35     |
| `notification_deliveries`  | `key` (text, key), `notification`, `event_id`, `subject` (the event's store subject), `tenant`, `channel`, `recipient`, `target`, `state`, `attempts`, `next_at`, `last_error`, `created_at`, `sent_at`; index (`state`, `next_at`)                                                                                                                                                                                                                                       | R17-28, R17-30     |
| `notification_preferences` | `subject`, `notification`, `channel`, `on` (bool); key (`subject`, `notification`, `channel`)                                                                                                                                                                                                                                                                                                                                                                             | R17-36             |
| `notification_locales`     | `subject` (key), `locale`                                                                                                                                                                                                                                                                                                                                                                                                                                                 | R17-36             |
| `push_subscriptions`       | `id` (uuid, key), `subject`, `origin`, `secret_key` (the `secrets` row of endpoint and keys), `created_at`; index (`subject`)                                                                                                                                                                                                                                                                                                                                             | R17-41             |
| `chat_targets`             | `id` (uuid, key), `tenant`, `platform`, `secret_key` (the `secrets` row of the URL), `notifications` (jsonb), `created_at`; index (`tenant`)                                                                                                                                                                                                                                                                                                                              | R17-42             |
| `webhook_subscriptions`    | `id` (key, minted), `tenant` (text, null), `url`, `types` (jsonb), `signature_header`, `secret_env` (text, null when the secret is in `secrets`), `attempts` (int), `state`, `failures` (int, the failed attempts of the head row), `last_error`, `since`, `next_at` (timestamptz, null), `position` (bigint, null), `floor_position` (bigint, never answered: replay, `ops skip` and a resume of a disabled subscription raise it), `created_at`, `created_by` (subject) | R17-54, R17-61     |
| `webhook_deliveries`       | `subscription_id`, `delivery_id` (text; the store event id for an event), `seq` (bigint, the order of writing), `position` (bigint, null for a row of another sender), `body` (bytea), `content_type`; key (`subscription_id`, `delivery_id`); index (`subscription_id`, `seq`)                                                                                                                                                                                           | R17-58, R17-62     |
| `eventstore`               | as 0.5 plus `event_version` (integer, null for version 1); the append and hash functions get the next versioned names (`eventstore_data_v3`, R8-3)                                                                                                                                                                                                                                                                                                                        | R17-92             |
| `export_jobs`              | `id` (key, `job_` + ULID), `kind` (`query` or `personal`), `door`, `format`, `locale`, `request` (the parameters, sealed like the file when the app has a ring), `owner_subject`, `owner_real`, `owner_tenant`, `subject` (null for `query`), `status`, `attempts`, `total`, `size`, `sha256`, `key_id`, `created_at`, `started_at`, `finished_at`, `expires_at`, `lease_until`; indexes (`status`, `created_at`), (`owner_subject`, `status`), (`subject`)               | R17-108 to R17-113 |
| `import_rows`              | `causation` (key), `event_id`, `record_id`, `created_at`                                                                                                                                                                                                                                                                                                                                                                                                                  | R17-135            |
| `host_link_codes`          | `code_hash` (key, SHA-256 hex), `link_id`, `kind` (`tenant` or `account`), `host`, `tenant`, `subject`, `expires_at`                                                                                                                                                                                                                                                                                                                                                      | R17-147            |

Other stored shapes:

| Store or file                                 | Shape                                                                                                                                  | Written by       |
|-----------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|------------------|
| `_schedules` (read store collection)          | one document per scheduled actor: `_id` the actor, `due`, `startedAt`, `endedAt`, `rows`, `sent`, `repeated`, `refused`, `failed`      | R17-12           |
| read model `host-tenants`                     | `id` (`<host>:<organisation>`), `host`, `organisation`, `tenant`, `linkedAt`                                                           | R17-151          |
| read model `host-accounts`                    | `id` (`<host>:<user>`), `host`, `user`, `subject`, `linkedAt`                                                                          | R17-151, R17-153 |
| event metadata `caller.host`                  | `{name, organisation, user}`, ids only, only on events written through a host token                                                    | R17-144          |
| `dev_clock` (read store collection)           | the lead of the shared dev clock, never moved back (dev mode only)                                                                     | 1003, 0.6        |
| `mcp_calls` (read store collection)           | `key_hash` (key), `subject`, `status`, `body` (the answer JSON), `expires_at`                                                          | R17-183          |
| `.custom-stubs.json` (generator file)         | `{version: 1, stubs: {<name>: {seat, body, sha256, signature, removed?}}}`, sorted keys                                                | R17-159, R17-164 |
| event metadata `version`                      | the stored version of an event of version 2 or more: `nimbusMeta.version` on EventSourcingDB, `eventstore.event_version` on PostgreSQL | R17-92           |
| `<model>/versions.lock.json` (generator file) | VERSIONS_LOCK, kept in the product's git                                                                                               | R17-104          |
| `exports/<job id>` (0012 file store)          | the export file, sealed in chunks with an app key ring                                                                                 | R17-113          |

Secrets keys new in 0.6 (`encrypt`): `notifications/push/<id>`, `notifications/chat/<id>` and
`webhooks/<id>`. The app role of R15-35 gets DELETE on every 0020 table, on `webhook_subscriptions`,
`webhook_deliveries`, `export_jobs` (the sweep, forget) and `host_link_codes`, and none on
`import_rows`. `notification_deliveries.last_error` holds the R10-6 text, never a URL. The
subscription cursors of R17-28 and the `webhooks` subscription keep their cursor and status where
1002 section 7 keeps them. The ZIP layout of R17-125 is a fixed shape of its rule. Events of the
`access` context added by R17-146 hold ids only (0003 `none`).
