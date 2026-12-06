# ESDM generator family blueprint

Version: **0.3.0, not released yet** (history in [CHANGELOG.md](CHANGELOG.md)). It is released when every rule's tests exist and pass in all five generators and on all ten targets (rule 8).

The five generators (esdm-2-nimbus, esdm-2-symfony, esdm-2-python, esdm-2-rust, esdm-2-opencqrs) emit apps that
behave the same. This document is the language-neutral contract between them: every generator implements each row
below with the same name (in its own casing), the same fields, the same inputs and outputs, the same error codes and
the same constants. It refines the generator proposals [1001](../proposals/1001-runtime-module-map.md) (module map)
and [1002](../proposals/1002-runtime-contract.md) (runtime contract); where a row and a proposal differ, the proposal
is amended to match.

nimbus is the reference: "Test" names the nimbus test that proves a row, and the other generators prove the same
behaviour. nimbus paths: RT = `src/adapter/nimbus/runtime/`, GEN = generated app.

## Change rules

These rules keep the five generators from drifting apart. They apply to every change, whoever makes it.

1. **The blueprint first.** A change to an interface, a runtime rule, a stored field, an error shape or a family
   constant is written here as a row (rule, gap it closes, where, proof) before or together with the code. This holds
   whether the change started in one generator (a bug fix there) or here.
2. **All five, then commit.** A row is propagated to every generator, on both of its targets. No generator commits a
   family change while another one still lacks it; the commits land as one wave.
3. **Same tests, same IDs.** The family tests are listed in [tests.md](tests.md) (machine form: tests.json). Every
   generator has a test for each ID of level unit, live and vector, with the same cases, inputs and expected results.
   A test carries its ID in a comment line of its own directly above it, `blueprint-test: <ID>`, in any comment syntax.
   Several IDs are several lines; one test may carry several IDs, and several tests may share one. Pure logic is tested
   from the shared vectors in [vectors/](vectors/README.md), which all five run.
   Each ID has a tier: the default test command of a generator runs `core`, one documented switch adds `full` (large
   products, random seeds, load). It also has a proposal, so a run can be limited to one.
   `conformance/blueprint_tests.py check <repo> --mode enforce` fails on a missing or unknown ID of either tier; the
   benchmark is checked with `--level blackbox`. A row is not done until its IDs exist and pass in all five.
4. **Proof against the old code.** Every new test fails on the code before the fix and passes after it.
5. **A generator that differs reports it.** A generator that needs a detail a row does not state (a stricter guard,
   an extra field) adds it here, and it is propagated; it is never left as a one-off.
6. **Totals are not the measure.** Language-specific tests and data-provider rows make suite totals differ; the
   family set is the per-ID check.
7. **Versions.** The blueprint has a semantic version. A generator implementing blueprint `X.Y` carries version
   `X.Y.z`: major and minor follow the blueprint, the patch is the generator's own (a fix that changes no family
   interface). Every generated `modules.json` names both (`generatorVersion`, `blueprint`). A new row raises the
   blueprint's minor version (major while below 1.0 for a breaking change of a stored shape or an HTTP contract).

   Why this scheme:
   - **One look tells you if two generators match.** Two generators with the same major.minor implement the same
     contract. A different minor means one of them lacks a row.
   - **The patch stays free.** A bug fix inside one generator that changes no family interface needs no release of the
     other four. Only a blueprint change moves all five at once.
   - **A generated app knows its contract.** `modules.json` names both versions, so a conformance run, the benchmark
     or an operator can tell which rules an app was built against without asking the generator.
   - **Drift becomes visible.** A generator still on 0.3 after the blueprint went to 0.4 has a missing row in plain
     sight, instead of a silent difference found later under load.

8. **Release gate.** A blueprint version is released only when `conformance/blueprint_tests.py` finds every
   unit, live and vector ID in all five generators, the esdm-bench black-box checks for its rows pass on all ten
   targets, and each generator's own suite is green in both tiers, `core` and `full`. Until then it is marked "not released" here and in the
   changelog, and no generator publishes that version.

## 0. Kinds

| Kind | Meaning | TS | Python | Rust | Java | PHP |
|---|---|---|---|---|---|---|
| Record | data only | readonly type | @dataclass(frozen=True) | struct | record | final readonly class |
| Contract | functions others implement | interface | Protocol | trait | interface | interface |
| Service | state or connections, start/stop | class | class | struct + impl | final class | final class |
| Choice | closed set (may carry data per case) | string-literal or tagged union | Enum (or tagged dataclasses) | enum | enum or sealed interface | enum |
| Error | family error code | class extends Error | exception | error enum | exception | exception |
| Maybe | value or nothing | T \| undefined (or null) | T \| None | Option<T> | Optional<T> / nullable | ?T |

No inheritance beyond one level, and only for Error. Composition otherwise. A plain function is kind "Fn".
A Choice may be split over several types (for example the failure Kind over a transient flag and a rejected
dispatch result) when no single site needs all of its cases; the behaviour per case must stay the same.

## 1. Types

| Type | Kind | Fields | nimbus |
|---|---|---|---|
| StoreEvent | Record | id, source, subject, type, data, time, position (int), causationId (Maybe), hash | RT esdbStore.ts, pgEvents.ts |
| Precondition | Choice | isSubjectPristine(subject) / isSubjectPopulated(subject) / isSubjectOnEventId(subject, id) (ESDB) or isSubjectOnPlayhead (PG) / isEventQlQueryTrue(query) | RT esdbStore.ts, pgStore.ts |
| FeedItem | Choice | connected / {position, event: Maybe<Event>} (event absent = not decodable, see D7) | RT esdbStore.ts, pgStore.ts |
| FailureKind (store) | Choice | unreachable, misconfigured, conflict, refused | RT esdbStore.ts |
| Kind (failure) | Choice | transient, refusal, fatal | RT failure.ts |
| Outcome<T> | Choice | done(value, troubled) / not done (halted) | RT failure.ts |
| EventRef | Record | id, type | RT registry.ts |
| SubscriptionState | Choice | running, retrying, halted | RT cursor.ts |
| SubscriptionDoc | Record | _id, position (Maybe int; absent or null before the first save, R3-3), state, event (Maybe EventRef), error, attempts, since, retryingSince, failures | RT cursor.ts |
| SubscriptionStatus | Record | id, state, event, error, attempts, since | RT registry.ts |
| HaltedProcess | Record | id ("pm_<m>_1"), instance, command, error, attempts, since | RT registry.ts |
| Repair | Choice | ok(event) / refused(code NOT_HALTED or WRONG_EVENT, message) | RT registry.ts |
| InstanceDoc | Record | stored shape in section 7 (field by field; the bench plants it) | RT processManager.ts |
| Timer | Record | armingId, due (ISO text); kept in a map by timer name | RT processManager.ts |
| Outgoing | Record | id (command id), command, type, data | RT processManager.ts |
| ProcessHalt | Record | error, command (Maybe EventRef {id, type}), event (Maybe EventRef), attempts, since (ISO) | RT registry.ts |
| Definition (PM) | Record | name, correlationField, initial state, steps, timers | RT processManager.ts |
| Step | Record | instance, state, commands, timers | RT processManager.ts |
| Ticket | Record | position, key | RT subscription.ts |
| Subscription | Contract | id, start, types, keyOf(event), handle(event), decode(item) | RT subscription.ts |
| Window | Service | admit(position) -> Ticket, done(ticket) -> Maybe savable position | RT subscription.ts |
| Lanes | Service | queue(key, task); FIFO per key, IN_FLIGHT keys at once | RT subscription.ts |
| RowReader / RowWriter | Contract | find, aggregate, distinct / replaceOne, updateOne, deleteOne, createIndexes | RT rows.ts |
| HealthReport | Record | status, stores, subscriptions, processes, haltedSubscriptions, haltedProcesses, degraded | RT health.ts |
| Role | Choice | api, worker, all | RT boot.ts |
| StoreFailure | Error | kind: FailureKind, cause | RT esdbStore.ts |
| ReadTimeout | Error | (transient) | RT pgStore.ts |
| Misconfigured | Error | store, cause | RT errors.ts |
| QueryRefusal | Error | 400 INVALID_INPUT; details: errorCode (INVALID_PARAMETER or UNKNOWN_PARAMETER), query, parameter (R3-7) | RT query.ts |
| CallFailed / NotWired | Error | outbound: status (Maybe), answered (bool) / missing base URL | RT external.ts |

## 2. Error codes (HTTP body `{error, message, details: {errorCode, ...}}`)

Every HTTP error answer is this JSON envelope, never a framework page or a bare body: an error that no route
answers is 503 STORE_UNAVAILABLE when `classify` says transient, else 500
`{"error": "INTERNAL_SERVER_ERROR", "message": "Internal server error", "details": {"errorCode": "INTERNAL_SERVER_ERROR"}}`
(logged at critical level with the cause; the cause never goes into the body).

| Function | Code | HTTP | Retry class (reactions) | Test |
|---|---|---|---|---|
| subject_not_pristine | SUBJECT_NOT_PRISTINE | 409 | counts (not one of the 3 final) | wave3_test D12 |
| concurrency_conflict | CONCURRENCY_CONFLICT | 409 | transient, never counted | wave3_test |
| concurrent_write | CONCURRENT_WRITE | 409 | transient | conformL2_test |
| illegal_transition | ILLEGAL_TRANSITION | 409 | final after one send | wave3_test D12 |
| guard_violation | GUARD_VIOLATION | 409 | final after one send | wave3_test D12 |
| invariant_violation | INVARIANT_VIOLATION | 409 | final after one send | wave3_test D12 |
| invalid_id | INVALID_ID, message "The id may only hold ASCII letters, digits, underscore and hyphen" (R4-3) | 400 | counts | wave3_test |
| invalid_input | INVALID_INPUT; details.errorCode INVALID_INPUT with details.issues for a command field (R4-5), SCHEMA_MISMATCH for an event payload that breaks its schema | 400 | counts | writeSchema_test |
| query refusal | INVALID_INPUT, details.errorCode INVALID_PARAMETER or UNKNOWN_PARAMETER, details.query, details.parameter (R3-7) | 400 | n/a | queryRuntime_test |
| body that is empty or not JSON | INVALID_INPUT, details.errorCode INVALID_BODY (R4-5) | 400 | n/a | round4_test |
| webhook signature | UNAUTHORIZED | 401 | n/a | runtimeContract_test |
| health deadline | SERVICE_UNAVAILABLE, details.errorCode STORE_UNAVAILABLE | 503 | n/a | healthDeadline_test |
| any nimbus exception without code | details.errorCode = error name | its status | n/a | runtimeContract_test |
| an error no route answers, transient | SERVICE_UNAVAILABLE, details.errorCode STORE_UNAVAILABLE | 503 | n/a | runtimeContract_test "an error no route answers ..." |
| an error no route answers, any other | INTERNAL_SERVER_ERROR, message "Internal server error", details.errorCode INTERNAL_SERVER_ERROR | 500 | n/a | runtimeContract_test "an error no route answers ..." |

## 3. Modules and functions

Columns: kind; inputs -> outputs; errors; defaults/timing; concurrency; test.

### store (EventStore; one module per target, same signatures)
| Function | Kind | Contract | Test |
|---|---|---|---|
| load | Fn | subject -> stream of StoreEvent (oldest first); StoreFailure(unreachable) after STALL_MS of silence | blueprint_test |
| append | Fn | events, preconditions, causation -> nothing; StoreFailure conflict (ESDB `state conflict`, PG precondition) / refused (ESDB `schema conflict`, 4xx) / unreachable. ESDB: one POST, bounded by STALL_MS. PG: through AppendQueue (group commit) and one plpgsql call | wave3_test, pgEngineIntegration_test |
| observe | Fn | after cursor (Maybe) -> endless stream of FeedItem; first item `connected` only after the first read went through. ESDB: STALL_MS silence = lost connection; PG: pages of FEED_PAGE, READ_DEADLINE_MS per page, LISTEN/NOTIFY wake plus POLL_INTERVAL_MS poll | pgEngineIntegration_test |
| head | Fn | -> Maybe position | |
| query | Fn | boundary selector (EventQL / SQL) -> (position, event) list | conformL2_test |
| probe | Fn | -> ok; Misconfigured (401/403, 28xxx, 3D000, 42P01, 42501, unresolvable host at boot) / Unreachable. Real authenticated call (ESDB: `POST /api/v1/verify-api-token`, known by its answer, R3-9; PG: select on eventstore) | wave3_test probe |
| recent | Fn | count -> newest `count` events, bounded read (dev endpoint: 50, R7-18) | |
| classify | Fn | raw error -> transient / misconfigured / fatal / unknown. ESDB 409 by the parsed body, never status or substring (D6). PG SQLSTATE: transient 08xxx (not 08P01), 57P01-3, 53300, 40001, 40P01; misconfigured 28xxx, 3D000, 42P01, 42501 (R4-1), 42P07, 42710. ESDB by status and parsed body (R3-9). A transport failure is transient, a protocol violation or a TLS failure fatal (R6-7) | wave3_test |
| AppendQueue (PG) | Service | enqueue(events, preconditions) -> per-item result; up to APPEND_BATCH appends per transaction, one batch in flight; HTTP isolates delegate to the main isolate | pgEngineIntegration_test group commit |

### write (command side)
| Function | Kind | Contract | Test |
|---|---|---|---|
| create | Fn | cmd, subject, events, causation -> result; SUBJECT_NOT_PRISTINE; a replay with a known causation returns the first result | wave2_test |
| mutate | Fn | cmd, subject, causation, decide -> result; MUTATE_ATTEMPTS then CONCURRENCY_CONFLICT; backoff(n) between | conformL2_test |
| mutate_checked | Fn | as mutate plus boundaries; INVARIANT_VIOLATION, CONCURRENT_WRITE after MUTATE_ATTEMPTS | conformL2_test |
| backoff | Fn | attempt -> attempt x 5 ms + random 0..9 ms | |
| assert_safe_id | Fn | id (the JSON value the caller sent) -> ok; INVALID_ID unless it is a string of `^[A-Za-z0-9_-]+$` (R3-1, R4-2) | wave3_test |
| minted_id | Fn | causation -> UUIDv5 (URL namespace 6ba7b811-9dad-11d1-80b4-00c04fd430c8), no causation -> UUIDv7 (R3-8) | reactionMapping_test |
| replayed | Fn | loaded causations, causation -> bool | wave2_test |
| check_payload | Fn | event payload, schema -> ok; INVALID_INPUT SCHEMA_MISMATCH (nested items and properties) | writeSchema_test |

### failure (1001 M5)
| Function | Kind | Contract | Test |
|---|---|---|---|
| classify | Fn | any error -> Kind; walks the cause chain, at most CAUSE_DEPTH links, and reads it guarded (R6-6); Mongo retry labels and codes transient; Mongo 13, 18, 68, 85, 86 misconfigured | wave3_test |
| delay | Fn | n -> min(MAX_DELAY_MS, INITIAL_DELAY_MS x 2^(n-1)) | wave3_test |
| handle_or_halt / value_or_halt | Fn | subscription, EventRef, step -> Outcome; transient retried for ever with delay(n), shown `retrying`; other errors counted durably, DETERMINISTIC_ATTEMPTS -> halt | wave3_test, runtimeContract_test |
| read_or_halt | Fn | subscription, cursor, read -> Outcome; transient = `retrying` with event {id: cursor, type: "read-after"} | pgEngineIntegration_test |

### registry (subscription status in the read store; D1: nothing in memory across roles)
| Function | Kind | Contract | Test |
|---|---|---|---|
| register | Fn | id -> status row (running) | |
| retrying | Fn | id, EventRef, error, attempts -> written once per outage | |
| passed | Fn | id, EventRef -> clears retrying and the event's stored count | wave3_test |
| failed | Fn | id, EventRef, error, attempts -> stored count, atomic, outside any rolled-back transaction; the write itself is retried through a transient outage of the status store (R5-3) | wave3_test |
| halt | Fn | id, EventRef, error, attempts; first halt stays; critical log naming subscription and event | wave3_test |
| halt_process | Fn | pm, instance, command or event, error, attempts | wave3_test |
| retry | Fn | id -> Repair; the feed resumes within RELEASE_POLL_MS | wave3_test |
| skip | Fn | id, event id -> Repair; cursor past it; critical log | wave3_test |
| statuses / halted / degraded | Fn | ids -> SubscriptionStatus list; halted entries name the oldest stuck event; degraded = retrying longer than DEGRADED_AFTER_MS | runtimeContract_test |
| halted_processes | Fn | managers -> HaltedProcess list; `halted` null, false or missing is live (R3-10); reads older halt shapes (`true`, text) as {command: head outbox entry, error: unknown or text, attempts: 3}; /health lists at most HALTED_LIST_CAP per manager, `ops status` all | runtimeContract_test |

### cursor (M7)
| Function | Kind | Contract | Test |
|---|---|---|---|
| load | Fn | id -> Maybe position | |
| save | Fn | id, position; monotonic (never back); every SAVE_EVERY_MS over the gap-free prefix and once on stop | wave3_test |
| ensure | Fn | ids with start beginning/end | |
| carry_over | Fn | old id, new id -> the new id starts at the old cursor | |

### subscription (M8)
| Function | Kind | Contract | Test |
|---|---|---|---|
| run | Fn | Subscription -> never returns; IN_FLIGHT events at once over per-key lanes; WINDOW handled events at most behind an open one; an unhandled type is passed over (debug log), an undecodable handled type counts (D7). Whatever a handler throws counts, a stray interrupt is transient, and no lane ends without closing its event (R6-4) | wave3_test |
| Window.admit / done | Service | position -> Ticket / Ticket -> Maybe new savable position | wave3_test |
| Lanes.queue | Service | key, task; FIFO per key | wave3_test |

### reaction, process (M10, M11)
| Function | Kind | Contract | Test |
|---|---|---|---|
| causation_id | Fn | reactor, trigger event id, index -> "<reactor>:<event id>:<index>" | reactionMapping_test |
| key | Fn | event -> instance key (correlation field) | processManager_test |
| on_event / on_timer | Fn | pure: state, event or timer -> state, commands, timers | processManager_test |
| outbox_id | Fn | manager, instance, trigger, index -> "<manager>:<instance>:<trigger>:<index>"; the trigger is the position of the event, or the arming id of the timer | processManager_test |
| handle | Fn | feed event -> apply, or park when halted; a failure on the first event creates the record with the halt; an older record lacking fields reads as fresh (`position` -1, R3-2); what a step throws counts on the instance (R6-6) | wave3_test |
| commit | Fn | instance, step -> written or missed; ONE guarded update of the fields the step owns (R6-1, R6-2); a lost event commit rereads and reapplies, at most COMMIT_RACES commits in all, then transient | processManager_test, laneWrites_test |
| dispatch | Fn | owed command -> send; next send waits delay(n) after the n-th unsuccessful one (lost races included, never counted); MAX_DISPATCHES instances at once per worker; D12 answers. A sent command is one `$pull` of that command plus `$unset failures` (R5-1); no lane writes the whole record (R6-3) | wave3_test |
| tick | Fn | every TICK_MS: due timers and owed outboxes | |
| park | Fn | event of a halted instance -> inbox collection `pm_<m>_inbox`, durable | wave3_test |
| retry_instance / skip_instance / halted_instances | Fn | as registry repair, per instance; inbox drained in order; a skip of a timer halt drops that arming (R3-11) | runtimeContract_test |

### rows (M13) and query (M14)
| Function | Kind | Contract | Test |
|---|---|---|---|
| upsert / update / delete | Fn | key, row or fields, position -> written only over an absent or older `_position` | wave3_test |
| find | Fn | key -> Maybe row (`_` fields stripped) | |
| page | Fn | filter, sort, limit, offset -> {items, total} from ONE read (`$facet` aggregate: items and count) | blueprint_test |
| distinct / candidates | Fn | field, filter -> values / words, filter -> rows | |
| ensure_indexes | Fn | -> indexes; a conflicting index is Misconfigured at boot (exit 78) | wave3_test |
| parse_params | Fn | raw -> typed params or QueryRefusal (R3-7). A number follows the JSON number grammar and is finite, an integer lies within 2^53: `5e1` is the number 50; `+1`, `.5`, `1.`, `007`, a space, `NaN` and `Infinity` are refused; `-0` reads as 0. Only `page` has no upper limit: a page beyond 2^53 is a page past the last one (0008 section 5: no items, the full total). The order of two faults in one request is not fixed | queryRuntime_test |
| run | Fn | query, params -> 0009 answer; independent reads of one request run in parallel (page with facets, word lists) | queryRuntime_test |
| sort_copy | Fn | text -> German-correct key (case ignored, Oe for Ö, 2 before 10); memo FOLDED_LIMIT | queryRuntime_test |
| words / stem / osa_distance / distance_m / reindex | Fn | as named. stem tries the suffixes of 0009 in the order ern, em, en, er, es, e, s, n: a suffix that would take the second letter of ae, oe or ue is passed over and the next one is tried; the first other suffix the word ends with decides, and the word stays whole when fewer than 5 characters would remain (`treuen` -> `treue`, `genauer` stays); word factor memo FACTOR_LIMIT; vocabulary cached per collection behind a version document | queryRuntime_test, vocabularyIntegration_test |
| write_words | Fn | rows, vocabulary, row key, before (stored words or nothing), write, stored -> the vocabulary gains and loses words by the row READ BACK after the write, never by the event's text: a re-handled older event whose write the `_position` guard refused adds nothing | overfitReview_test "a refused row write adds none of its words to the vocabulary" |

### boundary (M15)
| Function | Kind | Contract | Test |
|---|---|---|---|
| plan / check / guard / refuse | Fn | boundary check runs as a store precondition (ESDB EventQL precondition, PG inside the append lock 4711), never in process memory; INVARIANT_VIOLATION | conformL2_test |
| key_types | Fn | boundary -> type per key, for the 0002 arithmetic gate on invariants: the consulted event's field each key is compared with in a criteria (0007 §3), plus the payload field of the guarded commands (those publishing a consulted event) and of commands bound to the boundary. Never by `command.aggregate == boundary.name` alone: a boundary is named for itself (`at-most-two-renewals`). E6 checks only commands bound to the boundary | feelPipeline_test "generate aborts when a boundary invariant does arithmetic on a string key" (through the generate CLI) |

### app (M16)
| Function | Kind | Contract | Test |
|---|---|---|---|
| main | Fn | APP_ROLE api / worker / all; unset or other -> exit 64 | wave3_test |
| probe_stores | Fn | event store then read store (listCollections on the app database) with real login; config error -> exit 78 | wave3_test |
| health | Fn | every read at once, each under HEALTH_READ_DEADLINE_MS; read store probe = listCollections; 1002 §3 shape | healthDeadline_test |
| health_subscriptions | Fn | deadline, else 503 STORE_UNAVAILABLE | healthDeadline_test |
| ops_status / ops_retry / ops_skip / ops_retry_instance / ops_skip_instance | Fn | one JSON document on stdout; exit 0 ok, 1 halted or degraded or refused repair, 2 unknown id, 3 store, 64 usage (section 4); `--alive` exits 0 while the heartbeat is fresh | wave3_test, runtimeContract_test |
| heartbeat | Service | file touched every HEARTBEAT_EVERY_MS; a dead feed task stops it and exits 1 | wave3_test |
| send (outbound) | Fn | request -> answer; `retry.times` requests, backoffMs x attempt apart, OUTBOUND_TIMEOUT_MS each; delivered only when a 2xx answer arrived whole; any other answer, or one cut off, is a failed attempt and counts (R4-4); no answer at all is transient | runtimeContract_test |
| run_effects | Fn | HANDLER_ROUNDS rounds, HANDLER_ROUND_PAUSE_MS apart; Idempotency-Key = causation id | runtimeContract_test |
| signature_ok / fingerprint / seen / remember | Fn | webhook HMAC check (401 UNAUTHORIZED + errorCode); dedup by fingerprint in the read store | runtimeContract_test |

### generator gates (generate CLI)
| Rule | Contract | Test |
|---|---|---|
| `--skip-lint` | skips ONLY the external `esdm lint`; the generator's own gates (0001 rules, FEEL, 0005 mappings, queries, boundaries, process managers, wiring) always run, so a gate test through the CLI with `--skip-lint` is never vacuous | feelPipeline_test "generate with --skip-lint still runs the own gates" |
| FEEL arithmetic typing | an operand is typed by its qualified path: `state.<p>` from the PM state schema, `event.<p>` from the handled event's data schema, a bare name from the site's own fields (admits: aggregate state; boundary: keys; 0005 mapping: the event's fields). Arithmetic on a string or boolean field, or on a string/boolean literal, and a literal zero divisor abort generation, at every site: admits, PM condition / set / emit (also inside if/then/else), endsWhen, boundary invariants, policy mappings | feelPipeline_test "...string event field" (PM and policy mapping) |

### FEEL evaluation (0002)
| Rule | Contract | Test |
|---|---|---|
| null | `=` and `!=` always answer true or false when an operand is null (0002): null equals null and nothing else. This holds for the literal, a field and a computed value alike, so `total / count != 1` with a zero divisor is true. `<`, `<=`, `>`, `>=` and `between` with a null operand are null (`between` is false when its other half is false). Every comparison between two types is null. `not(null)` is null. Arithmetic, functions, paths and quantifiers with null are null (R7-15). Null as the result of a predicate (guard, invariant, condition, endsWhen) is false | feel_test |

### process step counts (M11)
| Rule | Contract | Test |
|---|---|---|
| step_failures | an event or timer step that fails with a non-transient error counts in `stepFailures`, beside `failingStep` (`event:<event id>` or `timer:<name>:<armingId>`). A failure of a different step starts the count again at 1; a step that goes through clears both; `ops retry-instance` / `skip-instance` clear both. DETERMINISTIC_ATTEMPTS failures of ONE step halt the instance. The outbox count (`failures`) is separate and only its own command's success clears it | wave3_test "a process step counts only its own failures; a different step starts again at one" |

## 4. Constants (one value each, every generator)

| Name | Value | Where (nimbus) | Basis |
|---|---|---|---|
| DETERMINISTIC_ATTEMPTS | 3 | RT failure.ts | 1002 §2 |
| INITIAL_DELAY_MS / MAX_DELAY_MS | 500 / 30 000, doubling | RT failure.ts | 1002 §1 |
| DEGRADED_AFTER_MS | 300 000 | RT registry.ts | 1002 §3 |
| MUTATE_ATTEMPTS | 3; backoff n x 5 ms + 0..9 ms | decideEmitter.ts | 1002 §5 |
| IN_FLIGHT | 16 events per subscription | RT subscription.ts | 1001 M8, family decision |
| WINDOW | 1024 | RT subscription.ts | nimbus |
| SAVE_EVERY_MS | 100 (and on stop) | RT subscription.ts | 1001 M8 |
| RELEASE_POLL_MS | 1 000 | RT subscription.ts | 1002 §13 |
| HEARTBEAT_EVERY_MS / HEARTBEAT_STALE_MS | 5 000 / 30 000 | RT heartbeat.ts | 1001 M16 |
| HEALTH_READ_DEADLINE_MS | 2 000, all reads at once | nimbusAdapter.ts httpTs | 1002 §3 |
| STALL_MS (ESDB) | 10 000 for every ESDB call (observe, load, query, head, recent, append, probe): a request deadline on the answer, not only a connect timeout; an SDK client without one gets it added | RT esdbStore.ts | 1002 §10 |
| READ_DEADLINE_MS (PG) | 10 000: every PG read (feed page, load, head, boundary query) including the pool wait | RT pgStore.ts | 1002 §10 |
| WRITE_DEADLINE_MS (PG) | 20 000: the whole append (lock wait, boundary reads, insert) and schema statements; ReadTimeout, transient, a command answers 503 STORE_UNAVAILABLE | RT pgStore.ts | 1002 §10 |
| READ_DATABASE | `app`: the MongoDB database of every read row, cursor, status and PM instance, on both roles (`MONGO_DB: app` in compose); never the app's name. The bench plants documents into `app` | GEN compose.yaml | bench halt-list-cap |
| PG_CONNECT_TIMEOUT_MS | 5 000 (below READ_DEADLINE_MS, so 28P01 surfaces) | RT pgDb.ts | 1002 §11 |
| FEED_PAGE (PG) | 100 | RT pgStore.ts | 1001 M8 |
| POLL_INTERVAL_MS (PG) | 2 000 beside LISTEN/NOTIFY | RT pgStore.ts | nimbus |
| APPEND_BATCH (PG) | 32 per transaction, 1 batch in flight | RT pgStore.ts | family decision |
| PG pools | "10 + 3": at most 10 store calls open at once in the api and 3 in the worker. nimbus: a command pool of 10 and a feed pool of 3 (postgres.js), prepared statements on, both PG_CONNECT_TIMEOUT_MS. A runtime whose threads block on I/O (PHP, a servlet stack) gets the same bound from up to 10 request threads with one connection each; the CPU limit stays unchanged | RT pgDb.ts | nimbus, family decision |
| Mongo pool | maxPoolSize 100, wait for a connection 5 000, connection life time 30 000, connect 10 000, read (socket) 10 000; all explicit (R5-2) | GEN mongodb.ts | family decision |
| APPEND_LOCK / SCHEMA_LOCK | advisory 4711 / 4712 | RT pgStore.ts, pgDb.ts | 1001 §4 |
| COMMIT_RACES (PM) | 16 commits of one event step in all, then transient (R6-2 c) | RT processManager.ts | family decision |
| CAUSE_DEPTH | 32 links of a cause chain, the thrown error being the first | RT failure.ts | R6-6 |
| UNREADABLE_ERROR | `unreadable error` | RT failure.ts | R6-6 |
| TICK_MS (PM) | 250 | RT processEngine.ts | nimbus |
| MAX_DISPATCHES (PM) | 8 per worker | RT processEngine.ts | family decision |
| HALTED_LIST_CAP | 100 per manager on /health; ops lists all | RT registry.ts | family decision |
| HANDLER_ROUNDS / pause | 2 / 1 000 ms | RT external.ts | 1002 §16 |
| OUTBOUND_TIMEOUT_MS | 10 000 | RT external.ts | 1002 §16 |
| FOLDED_LIMIT (sort-copy memo) | 50 000 entries, cleared when full | RT query.ts | family decision |
| FACTOR_LIMIT (word factor memo) | 200 000 entries, cleared when full | RT query.ts | family decision |
| OTel export interval | 10 000 (span and metric names: R3-5) | nimbusAdapter.ts | nimbus |
| Compose healthcheck | 1 s while starting (start 120 s), 30 s after, timeout 5 s, 3 retries | nimbusAdapter.ts | nimbus |
| App container limit | cpus 2, memory 1 GiB, every app container (api, worker); HTTP threads = APP_CPUS | compose | family decision |
| Exit codes (app) | 0 ok, 1 failure (a dead feed task), 64 bad APP_ROLE, 78 configuration (D4; also a Mongo index conflict 68/85/86 or a PG 42P07/42710/42501 at boot, never a crash loop) | RT boot.ts | 1001 M16 |
| Exit codes (ops) | 0 ok; 1 halted, degraded, a refused repair (NOT_HALTED, WRONG_EVENT) or a broken hash chain (`verify`, R7-14); 2 unknown id (UNKNOWN_SUBSCRIPTION, UNKNOWN_PROCESS, UNKNOWN_INSTANCE); 3 store (STORE_UNAVAILABLE, MISCONFIGURED); 64 usage (no JSON on stdout, usage on stderr) | RT ops.ts | 1001 M16; wave3_test ops, runtimeContract_test DEGRADED |

## 5. Tricks (all five, plain code)

| Trick | Shape to copy | ESDB target |
|---|---|---|
| Group commit | AppendQueue: one queue per process; a drain takes up to APPEND_BATCH waiting appends into one transaction and one store call, per-item result (subtransaction per item), next drain starts when the previous commits | Not possible: an ESDB write request is atomic over all its events and preconditions, so one failed precondition would refuse every request in the batch, and ESDB has no per-item result. One POST per command. |
| One-call append | PG function `eventstore_append_batch(jsonb)` checks preconditions, hash chain and inserts in one round trip | ESDB write is one call already |
| Memos | sort-copy memo FOLDED_LIMIT, word-factor memo FACTOR_LIMIT, vocabulary per collection behind a version doc; clear the whole memo when full | same (read side is Mongo) |
| Parallel reads in one request | independent reads of one query run at once (facets beside the page, word lists) | same |
| LISTEN/NOTIFY wake | trigger notifies on insert; feeds wait on it, poll every POLL_INTERVAL_MS as a fallback | ESDB observe is a push stream: equivalent |
| Cursor save | every SAVE_EVERY_MS over the gap-free prefix of the Window, once on stop | same |
| Events in flight | IN_FLIGHT per-key lanes, Window bound | same |
| PM dispatches | MAX_DISPATCHES slots per worker, one slot drains one instance in order | same |

## 6. Known timing note
- crash-count (1002 §12): a retry sent just before SIGKILL can be refused by the store after the worker died, so the
  store logs attempt k+1 whose count was never written. Any target whose first post-restart pause is 500 ms has the
  window. Recorded for the stress pass, no code change (row 7).

## 7. PM instance document (MongoDB `pm_<manager with _>`, database READ_DATABASE)

The stored shape, field by field. Every generator writes exactly these names and types, and reads a document that lacks
any of them as a fresh instance's. The bench plants this shape (halt-list-cap).

| Field | Type | Meaning |
|---|---|---|
| `_id` | text | the instance key (correlation value); the instance id shown on /health and in `ops` |
| `state` | object | the PM state (0006), defaults filled |
| `position` | integer | position of the last applied event, -1 when none; missing or null reads as -1 (R3-2, R6-2 f) |
| `retired` | bool | true once endsWhen held |
| `retiredAt` | integer or null | position the instance retired at; later events at or below it are passed over |
| `timers` | object: name -> `{armingId: text, due: ISO text}` | armed timers |
| `nextDue` | ISO text or null | earliest `due` of `timers`; the tick reads it |
| `outbox` | list of `{id, command, type, data}` | owed commands in order |
| `halted` | null or `{error, command: {id, type} or null, event: {id, type} or null, attempts, since}` | the halt (1001 M11); `false` and missing are live, like null (R3-10); older `true` / text read as a halt on the head outbox entry |
| `failures` | integer, absent when none | failures of the head outbox command; stays with the unsent commands of a revived instance |
| `stepFailures` | integer, absent when none | failures of the step named by `failingStep` |
| `failingStep` | text, absent when none | `event:<event id>` or `timer:<name>:<armingId>` |
| `parked` | bool, absent when never parked | true while events wait in `pm_<manager>_inbox` |

Inbox `pm_<manager>_inbox`: `{_id: "<instance>:<event id>", instance, position, event}`, drained in `position` order.
No other fields (no `key`, `manager`, `pending`, `strikes`, no `halted: true` plus a separate halt record).

## Round 3 changes (2026-12-02)

These rows amend the sections named; where a row and
the older text differ, the row holds. nimbus tests: tests/round3_test.ts (live, both targets) unless named otherwise.

| # | What changed | Old text it replaces | Amends | Test |
|---|---|---|---|---|
| R3-1 | **One safe id alphabet: `^[A-Za-z0-9_-]+$`** (one or more ASCII letters, digits, `_`, `-`), on every target. It is the subject segment alphabet EventSourcingDB 1.3.0 accepts (probed live: `.`, `~`, `:`, `@`, `+`, `=`, `'`, `%`, non-ASCII all answer 400 "subject is malformed"). A create with another caller-assigned id answers 400 INVALID_ID before any store call; a mutate reads it as an unknown subject (409 ILLEGAL_TRANSITION, 1002 §8). A fake event store in a test refuses the same set | nimbus code `^(?!\.{1,2}$)[A-Za-z0-9._~-]+$` ("both stores address alike"); §3 write.assert_safe_id named no pattern | §3 write `assert_safe_id` | "an id outside [A-Za-z0-9_-] is 400 INVALID_ID before the store is asked" (old: ESDB 500, PG 200); conformL2_test malformed ids |
| R3-2 | **PM instance `position` is -1 before its first applied event** (NO_POSITION, below every store position: EventSourcingDB numbers its first event 0, PostgreSQL ids start at 1). The duplicate check stays `event.position <= position`. A record created by a failure on the instance's first event keeps -1, so the retry (in-loop, or `ops retry-instance` draining the inbox) applies event 0; a stored document without `position` reads as -1 | §7 `position` "position of the last applied event (0 when none)" | §7, §3 process `handle` | "a process instance that applied no event has position -1; event 0 is applied on its retry" (old: event 0 dropped on retry, halted record at 0) |
| R3-3 | **Subscription position before the first event** (item 7 asked for it): the subscription cursor document has no `position` (null) until its first save; the PM instance uses -1 (R3-2). These are two fields: a cursor is Maybe position, an instance always carries an integer | SubscriptionDoc "position (Maybe int)" unchanged; §7 "0 when none" | §1 SubscriptionDoc, §7 | as R3-2 |
| R3-4 | **Mongo index conflict codes**: the classifier keeps 13, 18, 68, 85, 86 as misconfigured. MongoDB 7 answers a createIndex conflict with 86 (same name, other keys) or 85 (same keys, other name), never 68; so 68 is proven through classify only, 85 and 86 by a live createIndex | §3 failure.classify listed the codes without how to prove them | §3 failure `classify` | "MongoDB: a live index conflict (85, 86) is a configuration error, and so is 68 through the classifier" (held; mutants drop 85/86 or 68: fail) |
| R3-5 | **Telemetry names (the contract)**. Spans: (1) `HTTP <METHOD> <path>`, kind SERVER, one per HTTP request, attributes `http.method`, `url.path`, `http.target` (full URL), `correlation_id`, `http.status_code` (set after the answer); status ERROR when the status is >= 400 or the handler threw. (2) `router.route`, kind INTERNAL, one per command or query routed (HTTP commands and queries, and every command a policy or a process manager sends), attributes `messaging.system` = `nimbusRouter`, `messaging.router_name` = `commandRouter` or `queryRouter`, `messaging.operation` = `route`, `messaging.destination` = the message type, `correlation_id`; status ERROR on any thrown error. (3) the event store write, kind CLIENT, one per append call: `eventsourcingdb.writeEvents` on EventSourcingDB, `postgresql.writeEvents` on PostgreSQL, attributes `db.system` (`eventsourcingdb` / `postgresql`), `db.operation` = `writeEvents`; status ERROR when the append fails (a lost race included). No other span (no read, feed, Mongo, subscription, PM step or outbound span). Metrics: `router_messages_routed_total` (counter, labels `router_name`, `message_type`, `status` = success/error; `message_type` is `unknown` for an input without type), `router_routing_duration_seconds` (histogram, unit `s`, labels `router_name`, `message_type`), `<store>_operation_total` (counter, labels `operation` = writeEvents, `status`), `<store>_operation_duration_seconds` (histogram, `s`, label `operation`), `<store>_event_size_bytes` (histogram, `By`, no labels, one record per event: the UTF-8 size of the event as the app serializes it), `<store>` = `eventsourcingdb` or `postgresql`. The instrumentation scope name is NOT part of the contract (nimbus: `api` for the server span, `nimbus` for the rest; a generator names its own). Resource `service.name` = OTEL_SERVICE_NAME, else the app name; OTLP over HTTP to `$OTEL_EXPORTER_OTLP_ENDPOINT/v1/traces` and `/v1/metrics`, only when that is set; metric export every 10 000 ms | §4 "OTel export interval 10 000" was the only telemetry line; nimbus had no PostgreSQL store span (now added, same shape as the ESDB one) | §4, new | "span and metric names, a refused 400 inside router.route, query codes, UUIDv7 ids" (exact span set, attributes, metric names, units, labels and counts; old: no PG span; mutant renaming the PG span fails) |
| R3-6 | **A refused 400 is a router error when the input reached the router.** A command body that parses as JSON goes to `router.route`, whose schema check refuses it: the span has status ERROR and `router_messages_routed_total{status="error"}` counts it (400 INVALID_INPUT). The same for a query: parameter refusals (INVALID_PARAMETER, UNKNOWN_PARAMETER) are thrown inside the routed query. A body that is not JSON (400 INVALID_BODY) is refused before the router: only the HTTP span shows it. Do not validate command input in the HTTP layer before routing | none (python refused input before the span) | §3 write, R3-5 | same test (held; mutant refusing a numeric field before the router: the router error span and count vanish, fails) |
| R3-7 | **Query refusal codes**: 400 `{error: "INVALID_INPUT", message, details: {errorCode: "INVALID_PARAMETER" or "UNKNOWN_PARAMETER", query, parameter}}`, normative in 0008 | §1 "QueryRefusal ... 400 INVALID_QUERY_PARAMETER", §2 row "query refusal INVALID_QUERY_PARAMETER" | §1, §2 | same test, plus queryRuntime_test (held; mutant naming it INVALID_QUERY_PARAMETER fails) |
| R3-8 | **Minted ids: UUIDv7** (RFC 9562: 48-bit Unix milliseconds, version 7, variant 10, the rest random; lowercase hyphenated text) for a create no reaction caused; a reaction's create keeps UUIDv5 of the causation id. Both are UUIDs inside the R3-1 alphabet; ids minted later sort later (an earlier millisecond never sorts after a later one) | §3 write.minted_id "no causation -> UUIDv4"; nimbus code minted a ULID | §3 write `minted_id` | same test (ids match `^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`, second > first; old: ULID) |
| R3-9 | **EventSourcingDB is known by its token answer, never by a header.** probe = `POST /api/v1/verify-api-token` with the token (every ESDB SDK's verifyApiToken): 401/403 misconfigured; a 2xx whose body is not JSON with `type` = `io.eventsourcingdb.api.api-token-verified` is misconfigured ("not an EventSourcingDB"); the body is read under STALL_MS (silence = unreachable). Do not use `/api/v1/ping` (deprecated, Sunset 2027-01-31 on 1.3.0). Every other call is classified by status and parsed body only: 409 by body (D6), 401/403 misconfigured, 429 and >= 500 unreachable (transient), other 4xx refused. A proxy's 502/503 without the store's header is an outage, not a configuration error | nimbus code: any answer without `Server: EventSourcingDB` was misconfigured (the rust SDK cannot read answer headers) | §3 store `probe`, `classify` | wave3_test "EventSourcingDB: the answer of the store tells ..." (proxy 503 transient, stranger 200 misconfigured, real token answer without header passes; old: proxy misconfigured, bare store refused); round3 "the probe passes on the real EventSourcingDB and names a wrong token misconfigured" |
| R3-10 | **`halted: false` is a live instance**, like null or missing. Halted = `halted` not in {null, false}; MongoDB filters: live `{halted: {$in: [null, false]}}`, halted `{halted: {$nin: [null, false]}}`, used by /health, ops, the tick's outbox and inbox sweeps, and the feed handler. Older `true` / text still read as a halt on the head outbox entry. No release writes `false` | §3 halted_processes "reads older halt shapes (`true`, text)" said nothing of `false`; nimbus filtered `$ne: null` (lists false) and `halted: null` (skips false) | §3 registry `halted_processes`, §7 `halted` | "a process instance stored with halted false is live: not listed, dispatched, not parked" (old: listed with error unknown, never dispatched, its event parked) |
| R3-11 | **`ops skip-instance` on a timer halt drops that arming.** A timer step halt names `event: {id: <armingId>, type: "timer:<name>"}`; skip with that id removes `timers.<name>` when its armingId still matches, recomputes `nextDue` (earliest due left, or null), clears the halt and both step counts. Left armed, the same firing would fire and halt again, so the skip never skipped. An event halt skip is unchanged (the parked event is dropped) | §3 process retry_instance / skip_instance "as registry repair, per instance" | §3 process `skip_instance` | "ops skip-instance on a timer halt drops that arming, so it never fires again" (old: `remind` still armed, nextDue in the past) |
| R3-12 | **Bench check to add (for the bench lane): "step-count per step".** Plant in `app.pm_loan_watch` (library) an instance `{_id: <i>, state: {...}, position: <p>, retired: false, retiredAt: null, timers: {}, nextDue: null, outbox: [], halted: null, stepFailures: 2, failingStep: "timer:remind:a1"}`; then make a `loan-renewed` event of that instance fail twice and pass on the third try (for example a reader the reaction cannot resolve until it is registered after the second failure, or a command the write side refuses twice). Expected on every target: the instance never halts (`/health` `haltedProcesses` stays empty, `ops status` exits 0), the event is applied (`position` = its position), and afterwards `stepFailures` and `failingStep` are absent. A target that shares one count across steps halts on the event's first failure (2 + 1). Second half: plant `{stepFailures: 2, failingStep: "event:<id>"}` for the very event about to fail once more: it halts with `attempts: 3`. Only the documented shape (section 7) is planted; no target-specific field | none (fix E had unit tests per lane only) | §3 process step counts, §7 | nimbus: wave3_test "a process step counts only its own failures; a different step starts again at one" (fake Mongo) |

## Round 4 changes (2026-12-02)

Same rules as round 3: a row amends the sections named, the row wins. nimbus tests: tests/round4_test.ts (`r4`, live on both targets).

| # | What changed | Old text it replaces | Amends | Test |
|---|---|---|---|---|
| R4-1 | **SQLSTATE 42501 (insufficient privilege) is misconfigured.** The PostgreSQL classifier's misconfigured set gains 42501 beside class 28, 3D000, 42P01, 42P07, 42710: the app's database role lacks a right the app needs, a deployment error no retry fixes; on a feed it halts at 3 named, at boot it exits 78 | §3 store.classify named classes 28/3D000/42P01/42P07/42710 only | §3 store `classify` | r4 (a login role without rights, read and write; old: kind "fatal") |
| R4-2 | **A caller id is a JSON string.** On a create, a present identity of another JSON kind (number, boolean, object, null) answers 400 INVALID_ID before any store call; only an ABSENT identity mints (and only when the model declares it optional; a required identity that is absent is a missing field: 400 INVALID_INPUT naming it). A present null is a wrong value, not an omission. On a mutate, a wrong-typed id reads as an unknown subject: 409 ILLEGAL_TRANSITION. The identity field of a command's input schema keeps only presence (a JSON-value check), never a type: the value is judged by assert_safe_id (create) or the subject read (mutate), so the error names the id, not the field. Mechanism to copy (nimbus): decide.ts exports `subjectId(id) = is_safe_id(id) ? id : ""`; the mutate shell binds `const id = subjectId(command.data.<idField>);` once and reads, replays and folds by that binding (an unsafe id answers "", no events, unknown subject, 409); no site of the emitted code sees the raw JSON value after it | R3-1 covered malformed strings only; the schema typed the identity `z.string()` so a wrong-typed id answered INVALID_INPUT and a present null minted | §3 write `assert_safe_id` (R3-1), §2 row invalid_id | r4 "a caller id that is not a JSON string is 400 INVALID_ID, an omitted one is minted" (old: INVALID_INPUT for every wrong type, null included) |
| R4-3 | **INVALID_ID message text**: "The id may only hold ASCII letters, digits, underscore and hyphen" - it names exactly the alphabet R3-1 checks | the text still named `. _ ~ -` from the pre-R3-1 pattern | §2 | same r4 test (message asserted verbatim) |
| R4-4 | **A 2xx answer whose body is cut off is an unknown outcome, not a delivered one.** The outbound call counts as delivered only when the answer arrived whole (the body read completes); a cut-off or reset body fails the attempt, names it ("HTTP <status> did not answer completely: ..."), and the next attempt retries under the SAME Idempotency-Key, so the receiver never sees two logical calls. When the attempts run out the failure counts (halt at 3): the call DID reach the system, so it is never transient. Only a call that reached no system at all (connection refused, timeout, DNS) is transient (retry for ever). Same rule for any status: a non-2xx answer whose body is cut off is a failed attempt, not an outage | §3 external `send` counted any 2xx as delivered the moment the status line arrived; the body read failing mid-answer still returned success | §3 external `send`, D8 | r4 "a 2xx whose body is cut off is unknown: retried under one key, counts, halts at 3" (old: delivered, state running, no retry at all) |
| R4-5 | **A body that is not JSON, or an empty body, is the caller's error**: 400 INVALID_INPUT, `details.errorCode` INVALID_BODY, refused before the router (no router span or error count). A body that parses as JSON is routed whatever it holds; a missing or mistyped field is 400 INVALID_INPUT, `details.errorCode` INVALID_INPUT, `details.issues` = the validator's issues, each with `path` counted from the command root (`["data", <field>]`), in schema order; nothing is created from defaults. (nimbus: zod issues, `code` "invalid_type" or "invalid_union" for a required absent key.) This is the shape lanes copy for a wrong-typed field; the identity field is the exception (R4-2: INVALID_ID, never INVALID_INPUT) | §2 had no row for a non-JSON body or the issue shape | §2 | r4 "an empty or non-JSON body is 400 INVALID_BODY; a missing or mistyped field is 400 INVALID_INPUT" |
| R4-6 | **Where correlation_id comes from** (asked by python): the api's middleware reads `x-correlation-id`, then `x-request-id`, then `request-id` (first present wins), else mints a ULID; it echoes as the response header `x-correlation-id`. Every command sent over HTTP carries it as `correlationid`, and every event it appends keeps it. A webhook's emitted command carries the webhook request's correlation id. A command sent by a policy, a process manager or an outbound reaction carries its own causation / outbox command id as the correlation id (an operator can follow one causal chain end to end) | nothing in the blueprint named the headers or the reaction path | §3 app (http) | round3 telemetry test (correlation_id on every router span), w2 "every reaction names its command" |

## Round 5 changes (family fixes, 2026-12-04)

Rows from the exactly-once failures under process kills. Same rules as
round 3 and 4: a row amends the sections named, the row wins.

| # | What changed | Old text it replaces | Amends | Test |
|---|---|---|---|---|
| R5-1 | **A sent command leaves the outbox alone; no whole-record writes from a dispatch lane (kill-window lost-update class).** When a dispatch lane marks a command sent, it writes ONLY that fact atomically against the stored record: one `$pull` of `outbox.id` plus `$unset failures`, never a load-modify-save of the whole PM instance. A whole-record write from the dispatch lane races the feed lane applying the next event: the save clobbers the feed's newer state, so a sent command reappears in the outbox and is sent twice (1002 section 2 lost). Mechanism to copy (symfony): `ProcessStore` port gains `sent(manager, key, commandId)`, `MongoProcessStore::sent()` is one atomic update, `ProcessRunner::dispatch()` uses it; any whole-record settle() from a dispatch path is deleted | §3 process `dispatch` said only "send; next send waits delay(n)"; nothing named the store-write shape from the dispatch lane | §3 process `dispatch`, §3 registry | symfony `ProcessKillWindowTest` (Registry-style: kill window loses the update on old code 2/2, passes on fix 2/2); bench exactly-once w3 family checks PASS |
| R5-2 | **Mongo pool and connection bounds are part of the contract, not driver defaults.** Generated apps must set, not inherit: `maxWaitTimeMS` 5 000, `maxConnectionLifeTimeMS` 30 000, `connectTimeoutMS` and `readTimeoutMS` (socketTimeoutMS) 10 000. Driver defaults are unbounded waits (Mongo Java driver 5.8: maxWaitTime 120 s, no maxConnectionLifeTime): after an app kill the pool keeps dead sockets, calls wait 120 s, fail, back off and repeat, while subscription lanes freeze reporting `running` and ESDB feeds stay open, so policy reactions are silently skipped. A driver without one of these settings uses its nearest bound (for example an idle time for the life time); where it has none at all, the README of the generator says so and its test asserts the other bounds. The Mongo pool row (`maxPoolSize 100, explicit`) stays | §4 "Mongo pool maxPoolSize 100, explicit" named only the pool size, no time bounds | §4 constants (Mongo), §3 app `probe_stores` | opencqrs `ComposeHealthTest` asserts the bounds (old code fails on every stack, fixed 23x PASSED); bench exactly-once ~54 s vs 120-170 s broken |
| R5-3 | **A count write is retried through a transient status-store outage; a real refusal stays durable (counted()-during-outage).** When the failure handler counts an attempt (subscription `failed`, PM `stepFailures`, PM `failures` of the outbox command), a transient outage of the status store while writing that count must be retried until it lands; a lost count write lets a failing event exceed DETERMINISTIC_ATTEMPTS. But a real refusal of the command is durable on its own (1002 section 14: refusal final after one send) and must never be re-classed transient to force the count through | §3 registry `failed` "stored count, atomic, outside any rolled-back transaction" said nothing about the write failing itself | §3 registry `failed`, §3 failure `handle_or_halt` | opencqrs `HaltCountingTest` (flaky Registry drops one status write on old code: 4 refusals vs 3 counted; passes on fix) |

## Round 6 changes (process-manager step commit, 2026-12-06)

| # | Rule | Gap it closes | Where | Proof |
|---|---|---|---|---|
| R6-1 | **A step commit writes only its own fields, guarded by position; the outbox only grows (the converse of R5-1).** The feed and timer lanes commit a step as ONE guarded update, never a whole-record replace. Event step: filter `{_id, position < event.position, or position null or missing}`, upsert allowed (a duplicate-key error on that upsert means another worker already applied it: reread and reapply). Timer step: filter `{_id, position: <the position the step was computed from>}`, no upsert; a guard miss means another lane advanced the instance, so this stale view fires nothing more. The update `$set`s state, position, retired, retiredAt, timers and nextDue, and `$push`es (`$each`) only this step's NEW commands onto `outbox`. It never writes `outbox` as a whole, `failures` (owned by the dispatch lane), `parked` (inbox lane), `halted` (halt and ops lanes), or the step counts (`stepFailures`, `failingStep`; owned by the failure handler). A whole-record replace from the feed lane drops a command queued by a concurrent step, resends one the dispatch lane already pulled, or un-halts a halted instance | R5-1 fixed only the dispatch lane; the feed lane still replaced the whole record (nimbus `replaceOne`), so a stale step clobbered the outbox: library lost 2 fees at scale 0.25 (bench library-bisect-25, library-fee-fix-proof) | §3 process `commit`, §7 instance record | nimbus processManager_test "a stale step neither drops a queued command nor resends a flushed one" (fails on the old whole-record write, passes on the fix); FakeCollection upsert refuses a duplicate _id like MongoDB; bench library nimbus scale 0.25 |
| R6-2 | **R6-1 details every target copies (from the five lanes of 2026-12-06).** (a) Both step guards also require the instance live: `halted` in {null, false, missing}; a step on a halted instance misses (an event then parks, a timer fires nothing). (b) The timer guard also matches `timers.<name>.armingId == <the arming the step fired>`: a timer step does not move `position`, so without it two workers firing the same due timer both match and both queue its commands. (c) An event guard miss rereads and reapplies. COMMIT_RACES = 16 commits are tried in all, the first one included; when all miss, the step fails TRANSIENT (a race is never counted toward a halt). (d) On a new record the step writes `$setOnInsert: {halted: null}` plus `outbox: []` when it pushes nothing. (e) A legacy `halted: false` is left as stored (still live, R3-10); a revived retired instance keeps its unsent outbox commands and their count (`failures`). (f) A record without a stored `position`, or with `position: null`, reads as NO_POSITION (-1, R3-2), so a timer guard computed from -1 matches `position` in {-1, null, missing}, never -1 alone, and an event guard matches a null or missing position like an older one: an exact match strands that record's timers for ever | the five lanes each added a different subset; nimbus and opencqrs had no arming check, nimbus/python/opencqrs no live check, caps differed (3, 16, none) | §3 process `commit` | per-target tests named in the lane reports (nimbus processManager_test, symfony ProcessStepCommitTest, python test_pm_step_commit, rust process::tests a_stale_step..., opencqrs ProcessManagerTest a_stale...) |
| R6-3 | **No lane writes the whole instance record (R5-1 and R6-1 generalised).** Every write to a PM instance is a targeted update of the fields its lane owns: step lane (R6-1); dispatch lane `$pull outbox {id}` + `$unset failures` in ONE update, or `$set failures`, or `$set halted` (R5-1); failure handler (strike) `$set stepFailures, failingStep` and `halted` when it halts, with `$setOnInsert` for a first-event record so a failing first event still creates the instance; forgive `$unset stepFailures, failingStep` guarded by `failingStep == <the step that went through>`, run after a successful step; park `$set parked: true` plus the inbox insert; unpark/drain delete the inbox entry, then `$unset parked` when the inbox is empty, then count the inbox again and `$set parked: true` when an entry arrived meanwhile (a concurrent park would otherwise be stranded without its mark); ops retry/skip touch only halted, counts, the skipped outbox entry or timer arming, and parked; an ops skip that drops an inbox entry and unsets `parked` re-counts the inbox afterwards, like unpark. A whole-record save remains only in the boot migration of older records | python dispatch still load-modify-saved (R5-1 never landed there); opencqrs dispatch did until 2026-12-06; park/drain/repair are whole-record saves in several targets | §3 process, §3 registry repair | per-target test: a stale park/strike/repair write does not undo a concurrent step, pull or halt |
| R6-4 | **A subscription lane never dies silently.** Whatever a handler throws (in Java any Throwable, not only RuntimeException; in Rust a panic; in Python BaseException except the stop signal; in TS any rejection) is caught by the lane, counted as a failed attempt of that event (halt at 3, 1002 section 16), and the event is closed in the window (done or halted). An interrupt or stop that is NOT the app's own shutdown is a transient failure of that event, never a silent return. A lane that dies or returns without closing its event freezes the saved cursor while the subscription still reports running | opencqrs Subscription.java.tmpl:520 runs task.run() with no catch for Error, and :346 returns null on a stray interrupt without window.done; suspected cause of the r6 exactly-once loss (unproven, no worker log) | §3 subscription lanes | per-target test: a handler that throws an Error (or panics) halts the subscription after 3 and /health shows it; a stray interrupt retries |
| R6-5 | **Every generated app names its generator version and blueprint version.** `modules.json` carries `generatorVersion` (the generator's own `X.Y.z`) and `blueprint` (the blueprint version it implements, `X.Y.z`); both are required by `conformance/modules.schema.json`. A generator's major.minor equals the blueprint's (change rule 7) | `generatorVersion` was optional and unset, so nothing tied a generated app to the contract it was built against | 1001 section 5, `modules.json` | `conformance/modules.py check` refuses a `modules.json` without both fields |
| R6-6 | **A process-manager step or send that throws anything counts on the instance; only a stop goes to the lane.** Whatever a PM event step, timer step or outbox send throws (any Throwable, a panic, a BaseException, any rejection) is counted on that instance: a step in `stepFailures`/`failingStep`, a send in `failures`; three of one step or one command halt the instance, never the whole subscription. A stop signal (the app's own shutdown, or a stray interrupt or cancel) is not counted on the instance: it passes to the lane, which ends on the app's shutdown and retries a stray one as transient (R6-4). Reading the thrown value (its message, its text form, and its cause chain up to 32 links) is itself guarded: a value whose inspection throws (a JS revoked Proxy, a Python `__str__` that raises, a Java `toString` that throws) is counted as a fatal failure with the fixed text `unreadable error` (constant UNREADABLE_ERROR, standing in for the whole unreadable part with no type name before it; a generator's own prefix such as `<command> not sent: ` stays), never lets the count or the halt escape | python counted a non-Exception throw from a step on the subscription instead of the instance, so one bad instance could halt every instance of the manager; its dispatch lane let such a throw escape to the worker | §3 process `handle`, `dispatch`, step counts | per-target test: a step that throws an Error/panic/BaseException halts the instance after 3 and the subscription stays running; a stop raised inside a step is not counted |
| R6-7 | **Any transport failure of the event store is an outage.** A connection that is refused, reset, closed by the peer or broken (broken pipe), or a body that ends early, on any event store call (feed, load, append, query, head, probe), including mid-read of a streaming feed body, classifies TRANSIENT: retried for ever, shown `retrying`, never counted. Only a protocol violation (malformed HTTP, an answer the client cannot parse) and a TLS failure (handshake, certificate, an unsupported TLS version) count as fatal. A peer that closes or resets an established TLS connection (an EOF or close under TLS, libpq `SSL SYSCALL error`) is a transport close, so transient. Classification goes by what failed (the transport), never by an exception class name list that a new driver shape slips past. An unreadable link in the cause chain makes the whole judgement fatal (R6-6 wins over R6-7) | opencqrs classed a bare `IOException` (broken pipe, connection closed) on the feed as fatal and counted it against the read cursor, so a quiet feed stayed `retrying` after the store came back (1002 section 16 broken; flaky under load) | §3 store `classify`, §3 failure `classify` | per-target test: an injected transport failure on the feed send and mid-body twice, then success: the subscription retries, returns to `running`, nothing counted |

## Round 7 changes (behaviours that had no rule, 2026-12-06)

R7-1 to R7-14 were found when the test suites of the five generators were merged: each existed in some generators and was
written nowhere. R7-15 to R7-18 were found when the shared vectors were made. Their tests are in [tests.md](tests.md).

| # | Rule | Gap it closes | Where | Proof |
|---|---|---|---|---|
| R7-1 | **Lifecycle of a command.** The annotation `esdm-extensions.io/lifecycle` (`create`, `mutate`, `delete`; another value is refused at generation) decides; without it the first word of the name does, split at `-` or `_`. Create: add, create, register, open, start, new, init, submit, draft, place, raise, issue, request, list. Delete: delete, remove, archive, close, cancel, discard, withdraw. Anything else is a mutate. An event has the lifecycle of the command that publishes it; the annotation on the event itself wins. A read model inserts on its anchor event (the first one it lists), removes the row on the event of a delete, and updates on every other event; a delete event that is the anchor inserts. | Only in code; one generator lacked `list` | generator | vector |
| R7-2 | **Event source** without configuration is `https://esdm-extensions.io/<domain>`. | Only in code | generator | unit |
| R7-3 | **FEEL and dates.** `and` and `or` have three values: `false and null` is false, `true or null` is true, every other mix with null is null. `=` and `!=` with null are true or false, an order with null is null (section 3). `date()` of a day that does not exist is null at run time and refused as a literal. `today()` is `YYYY-MM-DD`; `now()` is UTC with milliseconds and `Z`. A month or year in the `after` of a timer (FEEL has no such duration), added to a day the target month lacks, gives the last day of that month (31 January plus one month is 28 or 29 February). | Two generators gave two dates | FEEL, M11 timers | vector |
| R7-4 | **Values at the door and in the store.** A text with a NUL character in a command is 400 INVALID_INPUT on both targets. A whole number has no fraction in the store: `250.0` is stored as 250 and reads back as 250 on both. A store time with 0 to 9 fraction digits and an offset is read as the same instant; in milliseconds, the rest is cut off, not rounded. | PostgreSQL cannot store NUL; the two targets answered differently | M1, M4 | blackbox, vector |
| R7-5 | **Search.** Synonyms also apply to a word whose verb prefix was cut (0009: `verfräsen` with a synonym for `fräsen`), with half its points like the cut word. A row that changed, left the filter or was removed between scoring and reading leaves the page with its hit; total and facets stay as scored. | Two generators skipped the synonyms | M14 | vector, live |
| R7-6 | **A deleted row stays deleted** when an older event of it is handled again. The position guard needs a row, so the position of the delete is kept outside the row (the id and position only, no data). | A redelivered insert brought the row back | M13 | live |
| R7-7 | **Rows of an older release** get their missing search words, sort copies and indexes at boot; a second boot changes nothing. | An upgrade left old rows out of search and sort | M13, M16 | live |
| R7-8 | **Halts and status.** A halted read (`read-after`) can be retried, not skipped: `ops skip` answers WRONG_EVENT, exit 1. The text of a halt names the root cause, not only the outer error; its format is free. A subscription the app no longer declares is not listed and does not make the app unhealthy. | Only in some generators | M5, M6 | live, blackbox |
| R7-9 | **Waiting instances starve nobody.** A full page of process instances that wait for a resend does not hide the due ones behind it. | Only in one generator | M11 | live |
| R7-10 | **Start of an app.** On a first start the api accepts no command before the worker has stored the start positions of its subscriptions. A starting worker removes the heartbeat of the one before it, before it probes its stores. | A policy that starts at the end missed the first events | M16 | blackbox, live |
| R7-11 | **External systems.** A handler whose call has no wiring logs a warning and passes the event. An inbound body that is not JSON has the inner code INVALID_BODY, as for a command. An inbound route onto a mutate answers `{id}` like the command route. The keys of the outbound log lines are free. | 0010 left them open | 0010 | live, blackbox |
| R7-12 | **Compose file.** The app starts after its stores are healthy (`service_healthy`). PostgreSQL counts as healthy on TCP, not on the socket of its first start. Store data is on named volumes. One token of at least 32 characters is the same in store, app and healthcheck. | Only in some generators | section 4 | unit |
| R7-13 | **Generator CLI.** `targets --json` lists every target with exactly name, description and slug. | Only tested in some generators | CLI | unit |
| R7-14 | **Hash chain of the PostgreSQL store.** Every event has `predecessor_hash`, `hash` and `hash_version` = 1, written by the store in the transaction of the append, under the append lock. `hash` is the lower-case hex SHA-256 of the text of `jsonb_build_array(predecessor_hash, id, subject, type, source, correlation, causation, data, time)`: subject, type and source as the feed delivers them; data is the payload alone, without an envelope or metadata, its whole numbers without a fraction (R7-4); correlation and causation null when there is none (never an empty text); time as UTC `YYYY-MM-DDTHH:MM:SS.ffffffZ`. `predecessor_hash` is the hash of the event with the next lower id, or 64 zeros when there is none or it has no hash. **Older stores:** boot adds the missing columns; rows written before keep what they have, `hash_version` null, and are never sealed again. **`ops verify`** reads the chain and prints one JSON document `{intact, brokenAt, checked, unchecked}`: exit 0 intact, 1 broken (`brokenAt` is the first bad id), 3 store. Broken is a wrong hash, a wrong link, or a row without version 1 after the first row that has it. `brokenAt` is the id as a text, or null. `checked` counts the rows from the first one with version 1 on, `unchecked` the older rows before it; together they are all rows. An empty store is intact with 0 and 0. **Limits:** the chain does not show that the newest events were cut off, nor a change by someone who computes all later hashes again. Rows whose `hash_version` is reset from the first row on count as older rows, so `unchecked` above 0 in a store that never had older rows is a sign of a change. EventSourcingDB keeps its own chain, so `ops verify` is a usage error (64) there. | Three generators had a chain over different fields, two had none | store (PG), ops | live: a changed field, a removed row in the middle, a swapped order and a reset `hash_version` each name the first bad id; parallel appends stay intact; an older store boots, appends and verifies. vector: the same event gives the same hash in all five |
| R7-15 | **FEEL, the open ends (0002).** (a) Null goes through: arithmetic with a null operand, the minus of null, a function with a null argument (`count`, `sum`, `contains`, `starts with`, `ends with`, `date`), a date plus or minus a duration, a path through null or to a field that is not there, and a quantifier over null are null. `sum` of a list with a null item is null; `count` counts it. `x in [p, q]` is true when an item equals `x`, else false, never null: an item of another type does not match, and a null `x` matches a null item only. (b) `=` and `!=` with one null operand are false and true, with two they are true and false. Between two types `=`, `!=`, `<`, `<=`, `>` and `>=` are all null, and so is the order of two booleans. (c) `sum` adds in list order, as 64-bit floating point numbers, without correcting the rounding; `sum` of an empty list is 0, on purpose not null as in DMN. (d) A date-time plus or minus a duration keeps its time of day and is UTC with milliseconds and `Z`; a date stays a date; a text that is no existing day gives null. (e) A quantifier takes the rest of the expression as its condition; parentheses end it. (f) Keywords, literals and function names are in small letters only: `NOT(p)` does not parse, `p = True` names an unknown field. | Each language gave its own answer: 1, an error, or a text with `null` in it | FEEL | vector |
| R7-16 | **A timer set again with a null date** (0006 section 7) is not armed, the arming that is there is cancelled, and the app logs the warning. | The old arming stayed and fired at the old date | M11 | vector |
| R7-17 | **List queries (0008).** (a) A constraint may compare a parameter with a literal (`size = "small"`), with all six operators; an absent parameter skips the constraint as always. (b) Sorting by a boolean field puts false before true. (c) An optional field that is absent or null in a row is null by R7-15, in the MongoDB filter too: `!=` keeps the row, `=`, `<` and `not(row.x < p)` do not, and `row.x < p or <true>` does. | An example of 0008 had the form, its list of forms did not; the order of booleans and the rows with null were not stated | query, generator | vector |
| R7-18 | **`GET /_dev/events`** answers the newest 50 events (0004 section 4). | The number held for some implementations only | dev endpoints | blackbox |
