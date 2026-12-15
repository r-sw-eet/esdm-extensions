# Generator Proposal 1002: The Runtime Contract

- **Status:** Draft, written 2026-11-29, rules 10 to 17 added 2026-11-30 (not part of upstream
  ESDM). All seventeen rules are implemented in all seven generators; the rate limits and framing
  amendment (2026-12-15) is implemented in esdm-2-nimbus 0.5.0, see *Implementation status*
- **Target:** a *runtime contract* every generated app keeps: how writes, subscriptions and the
  health surface behave under races, failures and restarts. **No schema change, no new kind**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** applications generated *from* an ESDM model (any target stack); the model files are
  untouched
- **Related:** amends [1003](1003-domain-console-contract.md) §1 (the refusal bodies of a write)
  and adds two health routes beside it; fixes the failure handling that
  [0006](0006-process-manager-semantics.md) §8, [0007](0007-dynamic-consistency-boundary-semantics.md)
  §6 and [0010](0010-external-systems.md) leave to the generator

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED**.

## Summary

The proposals so far say what an app does when everything goes right. This one says what it does
when two writers race, a store is briefly gone, a subscription meets an event it cannot handle, or
the app restarts. Seventeen rules:

1. **Transient failures retry** with backoff, capped at 30 s, until they pass.
2. **Any other subscription failure halts that subscription** after 3 attempts. It never skips the
   event.
3. **`GET /health` and `GET /health/subscriptions`** report every subscription's state.
4. **A create on a subject that already has events** answers one exact `409` body.
5. **A mutate re-decides after a lost race**, up to 3 attempts, then answers one exact `409` body.
6. **Policies and process managers treat a lost race as transient**: they retry and never drop
   the command.
7. **Every subscription keeps a durable cursor**: a restart never replays history.
8. **A mutate on a subject without events** answers `409 ILLEGAL_TRANSITION` from `"undefined"`,
   never a `404`.
9. **A subscription may handle events in parallel across keys**, but keeps each key's order and
   never moves its cursor past an event still in flight.
10. **A feed never ends on its own**: a failed read follows rules 1 and 2 at the cursor, a closed
    stream reconnects.
11. **Configuration errors are never transient**, and every process probes its stores at boot.
12. **Attempt counts and halts are durable**: a restart never clears a halt; a halted process
    manager instance keeps its events in an inbox.
13. **One repair CLI**, `ops`, with the same commands, output and exit codes in every app.
14. **A refusal is told from a lost race by the parsed error**, never by the status alone.
15. **An event a handler cannot decode is a failure**; only an event of a type no handler takes
    is passed over.
16. **Outbound handlers follow the same failure rule** and send an idempotency key.
17. **Every rule is tested against the real store** in the generator's own suite.

## Motivation

The generators of the family made these choices one by one, and differently. Bugs the family has
had: a create on an identity that was already taken answered `500`, or `409 CONCURRENCY_CONFLICT`
as if it were a lost race; policies kept no cursor and sent their reactions again after a restart.
Each was a local choice that nothing written down could contradict, so nothing could check it.

C4 cannot see most of this: it replays one scenario serially, so it never races and never
restarts. The rules below are written so they can be checked from outside, by level 2.

## Why one runtime document, and not a section in each proposal

The rules hold for every app, including one that uses none of 0006, 0007 or 0010: a todo list
still has creates, races and projections. Spread over the proposals that happen to mention
subscriptions, the rule for a plain aggregate would live nowhere. 1003 is the nearest neighbour (it
fixes the HTTP surface), but 1003 is a development window that production must not expose
(1003 §6), while `/health` is meant for production. So the contract gets its own document, and the
proposals it touches point here.

## Specification

Conformance keywords **must** / **should** / **may** are used in the RFC-2119 sense. A
*subscription* is anything that reads the event stream and acts on it: a projection (read model),
a policy, the event feed of a process manager, an outbound handler (0010).

### 1. Transient failures retry

A failure is *transient* when a later attempt can get past it:

- a lost race: a write refused with `CONCURRENCY_CONFLICT` or `CONCURRENT_WRITE` (sections 5 and 6);
- an unreachable store: a network error, a refused or reset connection, a timeout, a stream the
  store closes (section 10), a host name that does not resolve after boot (section 11).

A transient failure **must** be retried with backoff, capped at 30 s between attempts, until it
passes. It never counts towards the halt of section 2. The backoff starts at 500 ms and doubles up
to the cap. A configuration error is never transient (section 11), and on EventSourcingDB only the
parsed error tells a lost race from a refusal (section 14).

### 2. Any other failure halts that subscription

Any other failure of a subscription is tried 3 times. Then **that subscription halts** on the
event:

- its cursor stays before the event, so nothing after it is skipped;
- the other subscriptions keep going;
- its other events that are still being tried are not tried again: they stay behind the cursor and come again after the repair;
- the halt is logged at critical level, naming the subscription and the event.

A subscription **must never** skip an event silently. A halt ends only by the repair CLI
(section 13): `ops retry` tries the event again, `ops skip` passes over it on purpose and logs
that. A restart does not end a halt (section 12), so a fix is deployed and then retried.

The per-instance halt of a process manager (0006 §8: an instance that fails 3 reactions applies
nothing more) stays as it is. It is a halt of one instance, not of the feed. But the feed itself
**must not** move past an event whose handling threw. Events for a halted instance wait in its
inbox (section 12) and are applied in order once the instance is repaired.

### 3. The health surface

`GET /health` answers `200` with at least:

```json
{
  "status": { "subscriptions": "OK", "processes": "OK", "worker": "OK" },
  "haltedSubscriptions": [],
  "haltedProcesses": [],
  "degraded": []
}
```

- `status.subscriptions` is `HALTED` when a subscription is halted, else `DEGRADED` when one has
  been `retrying` for more than 5 minutes (section 10), else `OK`.
- `status.processes` is `HALTED` when a process manager instance is halted, else `OK`.
- `status.worker` is `DEGRADED` when no worker has been heard of for 60 s, else `OK`. Every worker writes the time into the
  read store every 10 s; when none ever did, the start of the process that answers counts.
- `haltedSubscriptions` lists every halted subscription, each entry in the subscription shape
  below (`state` `halted`, with `id`, `event: { id, type }`, `error`, `attempts`, `since`).
- `haltedProcesses` lists the halted process manager instances, at most 100 per manager (`ops
  status` lists all):
  `{ "id": "pm_<manager>_1", "instance": "<key>", "command": { "id", "type" } | null, "error",
  "attempts", "since" }`. `command` is the outbox entry that failed: its id and the command's
  name. When the instance halted on an incoming event instead (it could not decode it, or its
  reaction failed), `command` is `null` and the entry carries `"event": { "id", "type" }`.
- `degraded` lists `{ "id", "since", "error" }` for every subscription that has been `retrying`
  for more than 5 minutes, `since` being when it started to retry. A worker that is not heard of is the first entry, with the id
  `worker`, the last time it was heard of and the error `no heartbeat for 60 s`.

The answer is read from the stores, never from one process's memory: the api serving `/health`
and the worker running the subscriptions are separate processes (1001 M16), and the status of
every subscription and process manager instance is stored (section 12). The answer is the same
whichever process serves it. A target **may** add further `status` fields (one per store, say);
consumers ignore unknown fields, as in 1003.

`GET /health/subscriptions` answers `200` with every subscription, each in the same shape:

```json
{
  "subscriptions": [
    { "id": "<subscription id>", "state": "running", "event": null, "error": null, "attempts": 0, "since": "2026-11-29T08:00:00.000Z" },
    { "id": "<subscription id>", "state": "halted", "event": { "id": "137", "type": "<event type>" },
      "error": "<error name>: <message>", "attempts": 3, "since": "2026-11-29T08:01:12.000Z" }
  ]
}
```

- `id`: the subscription's id. Ids are the same on both stores of a generator, so an operator's
  alert does not depend on the store.
- `state`: `running`, `retrying` (a failure is being retried, or an event has no answer for 30 s,
  section 10) or `halted`.
- `event`: the event the subscription is stuck on, `{ id, type }`, while `retrying` or `halted`;
  `null` while `running`.
- `error`: the last error as a string while `retrying` or `halted`; `null` while `running`.
- `attempts`: how often the stuck event was tried (0 while `running`).
- `since`: when the subscription entered its state, an ISO 8601 date-time; for an event without an
  answer, when it was started.

A `retrying` or `halted` entry carries all six keys, filled. A `running` entry needs only `id`
and `state`; where it carries the others, they are `null` or 0 as above. Both routes use this
shape.

`GET /health/ready` says whether the app takes requests yet. It answers `200` with `{ "ready": true }`, else `503` with
the code `STARTING` and `Retry-After: 1`, the answer every command and query gives in that time. It is ready when the
first events a subscription starts at are known and the rows of an older release are upgraded. Once ready, an app stays
ready: a store that is gone later shows in `/health`, not here.

Unlike `/_dev/*`, these routes are meant for production. They expose no event payloads and work with `DEV_CONSOLE`
unset (1003 §6). A `503` of them has a fixed text: the host, the port and the text of the driver are in the log. The
`error` of a stuck subscription is its root cause, so keep these routes to yourself when that is too much to show.

**Check.** Level 2's `subscription-health` and `halt-health` checks read both routes after a forced
halt and compare the entry shape; `pm-outbox` reads `haltedProcesses`. To be added to level 2:
the `degraded` list and the `DEGRADED` status (section 10).

### 4. A create on a subject that already has events

A create appends only to a subject without events. On a subject that already has events it
answers:

```json
{"error":"CONFLICT","message":"Subject /<root>/<id> already has events","details":{"errorCode":"SUBJECT_NOT_PRISTINE"}}
```

with status `409`. `<root>` is the aggregate's name, `<id>` the identity the create named. This can
only happen with a caller-assigned identity (a create whose `data` carries the aggregate's
identity field): a minted identity is new by construction.

Concurrent creates of the same identity: **exactly one** answers 2xx, every other one answers
exactly this body. Never `500`, never `CONCURRENCY_CONFLICT`: a create has no version to re-read,
so a lost create race is not a race, it is a taken identity.

For a policy or a process manager this answer is a refusal like those of section 6: final after one send, with one
warning. A repeat of its own create is recognised by its causation before that (section 16) and is no refusal.

### 5. A mutate re-decides after a lost race

A mutate reads its subject, decides, and binds its append to the version it read (the subject's
newest event, or its playhead). When the subject moved in between, the write lost a race: the
handler **must** read again and decide again, up to 3 attempts in all, with a short jittered pause
between them. The second decision sees the first one's event, so it may now refuse for a domain
reason (`ILLEGAL_TRANSITION`, `GUARD_VIOLATION`, `INVARIANT_VIOLATION`), and that refusal is the
answer.

After 3 lost races the answer is `409`:

```json
{"error":"CONFLICT","message":"<command> lost 3 concurrent writes","details":{"errorCode":"CONCURRENCY_CONFLICT","command":"<command>"}}
```

A client may send the command again.

Boundary writes (0007) use the same loop, with up to 16 attempts and longer pauses (0007 §4), because many
commands meet on one boundary. Their answer after the last lost race is the one 0007 §6
fixes: `CONCURRENT_WRITE`, message `"<command> lost 16 concurrent writes on <boundary>"`, with
`command` and `boundary` in `details`. The number is how often it was tried, so it is lower when the time was up first. On EventSourcingDB, where a refused append names only the
number of the precondition, the handler explains it by reading again: if the
subject moved, the race was lost; otherwise the boundary is evaluated again.

So under contention, every `409` a mutate answers is a domain refusal, `CONCURRENCY_CONFLICT` or
`CONCURRENT_WRITE` with exactly these messages. Never a `500`, never another code.

### 6. Policies and process managers never drop a command on a lost race

A command a policy or process manager sends that answers `CONCURRENCY_CONFLICT` or
`CONCURRENT_WRITE` is transient (section 1): it is retried, and a process manager keeps it in its
outbox until it passes. A domain refusal (`ILLEGAL_TRANSITION`, `GUARD_VIOLATION`,
`INVARIANT_VIOLATION`: the business rule says no; `SUBJECT_NOT_PRISTINE`: the identity is taken) is final after one send: the reaction is done, as
0006 already says for a refused emitted command, and it is logged with the command id. A refusal of
the command itself (the store or the write side refuses its shape: a schema conflict, an invalid id,
a malformed payload) is a failed attempt: 3 halt the policy subscription or the process manager
instance with the command named (section 14). The write side reads the store directly, so no
refusal comes from a state that is not yet visible.

### 7. Every subscription keeps a durable cursor

Every subscription, policies and outbound handlers included, keeps a durable cursor: the position
of the last event it handled, stored so it survives the process. A restart or a reconnect resumes
after that event. A subscription **must never** replay history it has handled: a policy without a
cursor sends every command of its past again after each restart, and an outbound handler sends
every mail again.

### 8. A mutate on a subject without events

A mutate (any command that is not a create) on an id whose subject has no events **must** answer
`409`, the same refusal as an illegal transition from the state `"undefined"`:

```json
{"error":"CONFLICT","message":"<command> is not allowed while \"undefined\"","details":{"errorCode":"ILLEGAL_TRANSITION","command":"<command>"}}
```

This holds for a command no state machine guards, for an id the store refuses as a subject (a
malformed one), and on every store. It is never a `404`, a `500` or `CONCURRENCY_CONFLICT`: the
id is not missing from a table, the command is simply not allowed before the subject exists. The
handler stores nothing.

### 9. Parallel handling keeps order per key

A subscription **may** handle several events at once, to keep up under load. When it does:

- Events with the same key (for a projection, the row they write; for a policy or a process
  manager, the instance or subject they act on) **must** be handled in stream order, one at a time.
- The durable cursor (section 7) **must** only move over the gap-free prefix of handled events: never
  past an event that is still in flight, failed or halted (section 2).
- A restart may handle again the events after the saved cursor that were already done; a handler
  that is not idempotent **must** guard against that. A projection writes each row with the
  position of the event it came from and skips an event not newer than the row (1001 M13); a
  policy or process manager command carries a causation id the store keeps with its events, so a
  second send has no second effect. A marker written in the same transaction as the effect is
  also a guard, but none of the family's targets shares a transaction between the event store and
  the read store.

Several workers on one store are correct for the same reasons: a row, a command and a timer take effect once. An outbound call may go
out once per worker, with the same idempotency key, so one worker is the recommendation.

A worker that is told to stop reads no further, lets the events in work finish for up to 8 s, saves its cursor and then closes
the stores. So a restart repeats no outbound call that was answered.

A subscription that handles one event at a time meets this rule trivially. Parallel handling is a
**should** for apps with a write rate their single subscriber cannot follow; the level 2 bench
reports a read side that falls behind.

### 10. A feed never ends on its own

The task that reads a subscription's events from the store **must** run until the process stops.
Reading is a step like handling, under sections 1 and 2:

- A read error goes through the same classification as a handler error. A transient one (an
  unreachable store, a timeout, a dropped connection) retries for ever, with the backoff of
  section 1 (500 ms doubling to 30 s), and the subscription shows `retrying` with
  `event: { "id": "<cursor>", "type": "read-after" }`: the event it is stuck after, since the next
  one is not known yet.
- Any other read error counts as an attempt at the cursor; after 3 the subscription halts there,
  like a handler failure.
- A read failure is over when the next event arrives, when a page was read whole, or when the stream has stayed open for
  10 s. A stream that opens and fails again goes on with the same count, pause and `since`.
- On PostgreSQL a connection that gives no answer in time is closed, so the next call does not get the silent one. Each connection has a
  `statement_timeout` on the server, not longer than the deadline of its calls, so the server also ends what nobody waits for.
  Its SQLSTATE, 57014, is transient.
- A role never has more connections than its bound (10 for commands and reads, in a worker also 3 for feeds and 1 that
  listens), those it gave up included. Waiting too long for a free one is transient too.
- On PostgreSQL the server ends a transaction that is idle for 5 s
  (`idle_in_transaction_session_timeout` on every connection that can append), so a process that
  stands still cannot keep the append lock from the others. Its SQLSTATE, 25P03, is transient.
- An event that was started 30 s ago and has no answer shows as `retrying` with the error
  `no progress for 30 s`, 0 attempts and the time of its start as `since`, until it passes or
  fails. It is not a failure: nothing is counted and the work is not started a second time.
- A store that closes the stream (EventSourcingDB answers `server-shutting-down`, an observe
  stream ends cleanly, the store restarts) is transient: the task reconnects from the cursor.
- A subscription `retrying` for more than 5 minutes is listed in `degraded` and makes
  `status.subscriptions` `DEGRADED` (section 3), so a long outage is visible while nothing is
  halted.

**A `503` of a command.** `STORE_UNAVAILABLE` as the answer to a command means that nobody knows whether it is stored. The store may
still complete it after the answer, on PostgreSQL for at most 20 s more, unless the connection was lost. It never means "not stored". A client

- sends a create again only with its own id, the same one: if the first was stored, the answer is `SUBJECT_NOT_PRISTINE`
  (section 4), and that is success. Without an id of its own it would create a second one;
- reads before it repeats a change, and sends it again only when the change is not there. The read model follows the events, so it
  looks again for some seconds.

`STARTING` is different: that command was not taken, and it can be sent again as it is.

**An event that is too large.** An event store can have a limit of its own for one event: EventSourcingDB takes 64 KiB, hash included,
PostgreSQL has none below the limit of a request body (1 MiB). A command whose event is larger answers `413` with the code
`BODY_TOO_LARGE`, and nothing is stored; sent again it would be refused again. The same answer is given when the store refuses the
query for the key of a consistency boundary (0007) as too large. In a policy or a process manager it is a failed attempt
(section 2).

**Rationale.** A feed task that ended on a read error left a subscription silent while `/health`
said `OK`: after the event store restarted, nothing projected again until the app was restarted
by hand. A read failure is no different from a handling failure, so it gets the same rule and the
same visibility.

**Check.** Level 2's `store-restart` check restarts the event store and then expects every
subscription to follow new events again, never a silent subscription while `/health` reads `OK`.
To be added to level 2: `/health` shows `retrying` with `read-after` while the store is gone, and
`DEGRADED` once it has been gone for more than 5 minutes.

### 11. Configuration errors are never transient

A failure that a later attempt cannot get past without an operator is a *configuration error*:

- HTTP `401` or `403` from a store;
- PostgreSQL SQLSTATE class `28` (invalid authorization), `3D000` (no such database), `42P01`
  (no such table), `42703` (no such column), `42501` (insufficient privilege), `42P07` and `42710` (the table or object exists
  already);
- a store host name that does not resolve, at boot;
- an event store that is not the one the cursors come from: a cursor beyond the newest event, or another event at the place of the
  last one it passed. This happens when the event store is restored from a backup that is older than the read store. Its new
  events would be at positions that every subscription has passed, and none of them would be handled. It is checked at boot
  and whenever a feed reconnects. Restore both stores of one moment, or a read store that is older than the event store.
  When only the newer read store is left, stop the app and empty it: the read models are built again from the first event,
  while policies, process managers and outbound handlers begin at the newest event, as on a first start. They send nothing twice, but
  what they had not handled is passed over, and running process manager instances are gone with their timers.

A configuration error **must never** be treated as transient. At boot, every process of the app
(each role of 1001 M16) **must** probe every store it uses with a real authenticated call (not a
bare ping, which a store may answer without credentials) and **must** exit with a non-zero status
(78) on a configuration error, logging which store and why. A transient error at boot is waited
out with the backoff of section 1. Any other error counts, and the third one of the same step ends the process with exit 1 and
the cause in the log. This holds for every step of the boot that talks to a store. After boot, a host name that does not resolve is transient (a
DNS blip) and shows as `DEGRADED` after 5 minutes (section 10); every other configuration error
counts as an attempt under section 2.

**Rationale.** A wrong password or a missing database retried for ever looks like a slow store:
the app starts, answers `/health`, and does nothing. Failing at boot puts the error where the
operator looks first, in the exit status and the log of the container.

**Check.** To be added to level 2: start each role with a wrong store password and with a wrong
database name and expect exit 78 from the boot probe. The generator's own tests cover the
classification of each code listed above.

### 12. Attempt counts and halts are durable

- The attempt count of section 2 **must** be stored: beside the subscription's cursor, or in the
  process manager instance record. It is written outside any transaction that the failed attempt
  rolls back, so a rolled-back attempt still counts. A transient failure writes no count.
- A halt **must** be stored the same way, and a restart **must never** clear it. A restarted
  process reads the halt back and stays halted on the same event.
- The count is the stored one: a process **must not** add an in-memory count to it, and two
  processes never count the same failure twice.
- While a process manager instance is halted, the events its feed routes to that instance
  **must** go to a durable inbox, in order, and the feed moves on; they are not passed over.
  Once the instance is repaired (section 13), the inbox is applied in order before any newer
  event of that instance. An instance with a waiting inbox also sends newer events there.
- A failure on an instance's first event records the halt too: the instance record is created
  for it.

**Rationale.** A count kept in memory restarts at 0 with the process, so a deterministic failure
under a restart loop never halts; a count summed across processes halts too early. A halt that
a restart clears makes a restart an unlogged skip. And a halted instance that let its events go
by lost them for good.

**Check.** Level 2's `halt-counting` check makes a projection fail for real three times with the
store gone in between and expects the halt with the third failure, not earlier and not later (a
transient failure that counted, or a count lost with the process, fails it). Its `pm-outbox`
check expects an instance to halt after 3 strikes with no later command overtaking the failing
one. To be added to level 2: the halt survives a restart of the worker, and events for a halted
instance are applied once, in order, after its repair.

### 13. One repair CLI

Every app **must** ship one command-line tool, `ops`, in the image of its worker, with the same
commands, arguments, JSON output and exit codes in every generator (1001 M16 fixes them):

| Command                                         | Does                                                                                                              |
|-------------------------------------------------|-------------------------------------------------------------------------------------------------------------------|
| `ops status`                                    | prints every subscription and halted instance; exits 0 when nothing is halted or degraded, 1 otherwise            |
| `ops status --alive`                            | exits 0 while the worker process runs its feeds, even with halts                                                  |
| `ops retry <subscription>`                      | clears the halt; the event is tried again                                                                         |
| `ops skip <subscription> <eventId>`             | passes over the halted event on purpose, and over no other, logs at critical level                                |
| `ops retry-instance <pm> <instance>`            | clears the instance's halt; its failed command is sent again, then its inbox is applied                           |
| `ops skip-instance <pm> <instance> <commandId>` | drops the failed command (or, for an instance halted on an event, passes over that event), then applies the inbox |
| `ops verify`                                    | PostgreSQL only: checks the hash chain of the event table                                                         |

- `ops` works on the stores only. The running worker picks up a cleared halt by itself, without a restart: within
  10 s, or when the calls that the feed had running at the halt have ended, whichever is later.
- The worker's container healthcheck **must** be `ops status --alive`, so a halt never restarts
  the container, while a feed task that died does.
- There is no HTTP route that changes a halt (see *Out of scope*).

**Rationale.** A halt that only a restart or a hand-written database update ends is a halt
nobody can end safely. One tool with one output lets an operator, a runbook and the bench drive
every target the same way.

**Check.** To be added to level 2: run each `ops` command inside the worker container after a
forced halt and compare its JSON and exit code with 1001 M16, and end the halts of
`halt-counting` and `pm-outbox` with `ops retry` and `ops skip-instance`. Level 2's `self-restart`
check already kills a service's process and expects it to work again afterwards.

### 14. A refusal is told from a lost race by the parsed error

A store that answers one status for two different failures **must** be classified by the error
it names, parsed from its answer. On EventSourcingDB an answer `200` holds an `error` item: a failed
precondition (`precondition-violated`: a lost race, transient under section 1) or a schema violation
(`event-schema-violated`: a refusal of the command itself, a failed attempt under section 6). The classification **must not** use the status alone, and
**must not** look for a substring in the whole response (status line, headers and body): only the
parsed error field counts.

**Rationale.** A schema-refused command read as a lost race was retried for ever, and the process
manager behind it never moved on; matching `409` anywhere in a response also matched a header.

**Check.** Level 2's `pm-outbox` check makes the store refuse a process manager command and
expects the instance to count the failure and halt after 3, never to retry it for ever as a lost
race. The generator's tests feed both EventSourcingDB answers to its classifier.

### 15. An event a handler cannot decode is a failure

- A subscription may move past three kinds of events without handling them, and past no other: an event of a type that
  none of its handlers takes (logged at debug level); for a process manager, an event without its correlation field, which
  belongs to no instance (one warning, 0006); and the event that `ops skip` named (logged at critical level, section 13).
- An event of a handled type that cannot be decoded (missing field, wrong type, unknown version)
  is a failed attempt under section 2: 3 failures halt the subscription on it. Computing the
  event's lane key (section 9) counts the same way.
- Nothing is ever skipped silently: the cursor **must never** move past an event that was neither
  handled nor is one of these three.

**Rationale.** A decoder that returned "nothing" for a bad event turned a data error into a silent
skip, and the read model drifted without a trace.

**Check.** To be added to level 2: write an event of a handled type with a broken payload straight
to the store and expect the subscription to halt on it with 3 attempts. The generator's tests
cover the decode and lane key paths.

### 16. Outbound handlers follow the same failure rule

An outbound handler (0010) is a subscription like any other: transient failures retry (section
1), other failures count, 3 halt (section 2), the halt shows in `/health` (section 3) and `ops`
ends it (section 13).

- One attempt in the sense of section 2 is one run of the handler's effects as 0010 fixes it
  (the call's `retry.times` requests and the handler's second round). A run that ends without a
  `2xx` counts; the scenarios' `attempts: 2` (a first `500`, then `200`) stays one successful
  run. A call without any answer (refused connection, timeout, a name that does not resolve, or a
  connection that breaks before the status line) is transient under section 1, and so is an answer `429`, `502`, `503` or `504`: the
  provider is overloaded, or its load balancer has nobody to ask. An outage of the provider shows as `retrying` and
  `DEGRADED`, not as a halt. After another status line, an answer that is cut off or reset is a failed
  attempt, whatever its status.
- Every call **must** send the handler's causation id (`handler_<name>_1:<event id>:<index>`, the
  form of section 9's reactions) as its idempotency key (`Idempotency-Key` header).
- The handler's cursor moves per event, or the call is idempotent through that key. A crash
  **must never** repeat a call without its key.

**Rationale.** 0010 delivers at least once. Without a key a repeated delivery is a second mail or
a second charge; with the key the receiver can drop it. And a failed call that was only logged
was a silent skip.

**Check.** To be added to level 2: point a handler at the bench's mock, make the mock fail with a
`500` for three runs and expect a halt, make it unreachable and expect `retrying`, and read the
`Idempotency-Key` header of every call, expecting the same key for a repeated event.

### 17. Every rule is tested against the real store

In each generator, every test of a rule of this document **must** run at least once against the
real store of each target (EventSourcingDB, PostgreSQL, MongoDB), not only against a fake. A fake
**may** stay for speed, but it **must** write and answer the same envelope as the real store
(the same error bodies, positions and causation fields), so a test passing on the fake means
something.

**Rationale.** Fakes in the family wrote an envelope the real store never writes, and tests that
passed on them hid three of the bugs above.

**Check.** Each generator's suite has a real-store run (a test profile or tag) that its CI and
the wave reports run; 1001's structure check does not see tests, so this is a review item of each
generator's report.

## Amendment (2026-12-15): rate limits and framing

Two runtime rules every generated app keeps, and two guards around them. No schema change. The
example is [`examples/1002-rate-limits/`](../examples/1002-rate-limits/).

A generated app serves every door as fast as callers ask. One script in a loop, or one tenant's
bulk job, can take the app from everyone else. And an app that may be framed by any site is the
setup of clickjacking. This amendment adds:

1. **Rate limits.** A door may declare a rate, in the model or in the settings: a token bucket per
   caller, per tenant or per client address. An empty bucket answers `429` with `Retry-After`. The
   sign-in slow-down of 0004 section 10 stays as it is: it counts failures, not requests.
2. **Framing.** Every answer forbids framing. Only when the settings name host origins may those
   hosts frame the app.
3. **The client address** behind a trusted proxy, IPv6 by /64, and **a cap on password hashing**,
   **API answer headers, client aborts and timeouts** (sections 1, 7 and 8; these hold since
   blueprint 0.4).
4. **A proof of work** (ALTCHA) on chosen open doors.

```yaml
kind: domain
name: directory
metadata:
  annotations:
    esdm-extensions.io/rate-limit: 120/1m
---
kind: command
name: send-inquiry
metadata:
  annotations:
    esdm-extensions.io/actors: anonymous
    esdm-extensions.io/rate-limit: 5/1h
    esdm-extensions.io/rate-burst: "2"
    esdm-extensions.io/rate-key: address
```

Every door takes 120 requests a minute per caller; `send-inquiry` takes 2 at once and then 5 an
hour per client address. The third inquiry in a row answers:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 720
RateLimit-Policy: "send-inquiry";q=5;w=3600
RateLimit: "send-inquiry";r=0;t=720

{"error":"TOO_MANY_REQUESTS","message":"send-inquiry: too many requests, retry in 720 s","details":{"errorCode":"RATE_LIMITED","door":"send-inquiry","retryAfter":720}}
```

With `FRAME_ANCESTORS=https://host.example.com`, the app runs inside that host's page and no other
site can frame it.

### 1. Declaring a rate limit

On a `command` or `query`, or on the `domain` document as the default of every door that has none:

| Annotation                      | Value                                                                                            |
|---------------------------------|--------------------------------------------------------------------------------------------------|
| `esdm-extensions.io/rate-limit` | `<count>/<window>`: a whole count of at least 1 and a window `1s`, `1m`, `1h` or `1d` (`120/1m`) |
| `esdm-extensions.io/rate-burst` | the bucket size, a whole number of at least 1; default the count                                 |
| `esdm-extensions.io/rate-key`   | a comma list of `caller`, `tenant`, `address`; default `caller`                                  |

**Door names.** A model door is named after its command or query. The doors the app makes itself
take the domain default under these names: `auth/<verb>` for each `/auth/*` route (`auth/sign-in`,
`auth/sign-in/factor`, `auth/backchannel-logout`, ...), `files`, `audit`, `audit-callers`,
`access/<command>` for the doors of roles and acting sessions, `custom-fields/<command>`,
`inbound/<route>` for an inbound route of 0010, and `challenge` (section 9). A model without any
rate annotation and without a settings file limits nothing.

**The bucket.** A token bucket per door and key holds at most `rate-burst` tokens and starts full.
It refills `count` tokens per `window`, evenly and continuously: the token count is fractional and
is refilled at each look from the time since the last one. A request takes one token. With fewer
than one token left the request is refused and takes none.

**The key.** A bucket's key is `<door>|<kind>|<value>`:

| Key       | Value                                                        |
|-----------|--------------------------------------------------------------|
| `caller`  | `caller.subject`; for an anonymous caller the client address |
| `tenant`  | `caller.tenant`; without a tenant the `caller` key           |
| `address` | the client address (below)                                   |

With several keys each has its own bucket. A request needs a token from every one of them and
takes one from each only when all have one (`caller, tenant`: one person cannot use up the tenant's
share alone, and a tenant cannot exceed its share with many people).

**The client address** is the address of the connection. `X-Forwarded-For` is read only when the
connection comes from an address in `TRUSTED_PROXIES` (a comma list of CIDR ranges), and then the
rightmost address that is not trusted is taken; when every entry is trusted, the leftmost one.
Without `TRUSTED_PROXIES` (the default) the header is ignored, so a caller cannot pick their own
key. An IPv6 address counts as its /64 prefix, and an IPv4-mapped IPv6 address as the IPv4
address. Only `X-Forwarded-For` is read, never `Forwarded` or `X-Real-IP`. A bad entry exits 78 at
boot. The sign-in slow-down and the mail limits of 0004 section 10 use the same address (blueprint
R15-71).

### 2. The settings

The file `RATE_LIMITS_FILE` (default `rate-limits.yaml` in the app folder) sets or changes limits
for a deployment. The generator copies it from `rate-limits.yaml` or `wiring/rate-limits.yaml`
beside the model folder, as it copies `auth.yaml`.

```yaml
rate-limits:
  default: 300/1m
  doors:
    send-inquiry: { limit: 10/1h, burst: 3 }
    report-usage: { limit: off }
  tenants:
    t-42: { factor: 5 }
  challenge:
    doors: [register]
```

- `default` replaces the domain's limit and its burst (the burst is then its count); the domain's
  `rate-key` stays.
- An entry of `doors` wins over the door's annotations field by field: `limit`, `burst` and `key`
  each win where given. A missing burst is the count of the limit that applies; a missing key is
  the door's own, then the domain's, then `caller`. `limit: off` switches the door's limit off in
  this deployment.
- `factor` (a whole number of at least 1) multiplies the count and the burst of every bucket keyed
  by that tenant, and of the `caller` buckets of callers of that tenant (a larger plan).
- `challenge.doors` lists doors that take a proof of work (section 9).
- With own sign-in the settings accept every `auth/*` door name, whether or not the part that
  serves it is in the app.
- An inbound route has no caller, so its only key is `address`; another key for it exits 78.
- A door name the app does not have, an unknown key or a bad value exits 78 at boot (1002 section
  11), naming the path of the bad entry.

### 3. Where the check runs

The refusal order of a door (blueprint R15-1) becomes: body size and JSON, flag gate (`501`, 0002),
token (`401`, the not-before check of the 0011 early token end amendment included), **rate limit**
(`429`), second factor (`401`, 0004 second factor amendment) or proof of work (`428`, `403`,
section 9), actor list and custom roles (`403`), acting-as mode (`403`), confirmed account (`403`),
field checks (`400`), on an upload door the scan of the 0012 amendment (`422`, `503`), access rule
(`403`), then guards, invariants and boundaries (`409`). A door has a factor mark or a challenge,
never both.

The rate check needs the caller for its key, and it runs before any work the caller could make the
app do. A refusal writes nothing, in no store. A request refused before the rate check takes no
token; one refused after it keeps its token taken.

- Never limited: `/health`, `/health/*`, `/openapi.json`, `/.well-known/*`, `/_dev/*`, and every
  command sent by a policy, a process manager or a timer: the model sent it.
- An inbound route (0010) may carry a limit in the settings; its key is `address`. The provider
  sees `429` and tries again later, by its own rule.

### 4. The answer

| Case            | error             | details.errorCode, other details                                      | HTTP |
|-----------------|-------------------|-----------------------------------------------------------------------|------|
| an empty bucket | TOO_MANY_REQUESTS | RATE_LIMITED, `details.door`, `details.retryAfter` (s); `Retry-After` | 429  |

- `Retry-After` and `details.retryAfter` hold the whole seconds until one token is back, rounded
  up, at least 1. The message is `<door>: too many requests, retry in <n> s`.
- Every answer of a limited door, refused or not, carries
  `RateLimit-Policy: "<door>";q=<count>;w=<window in s>` and
  `RateLimit: "<door>";r=<whole tokens left after this request>;t=<s until the next token>`, in
  the form of the IETF draft "RateLimit header fields for HTTP". `t` is 0 when the bucket is full,
  and at least 1 while it is not, so on a refusal `t` equals `Retry-After`. With several keys the
  headers name the bucket with the fewest tokens.
- A refusal logs one line at info level with the door and the key kinds, never a key value.
- The sign-in slow-down (0004 section 10) keeps its own code, `TOO_MANY_ATTEMPTS`: it counts
  failures per sign-in name, a rate limit on `auth/sign-in` counts requests. Both may apply; the
  slow-down runs inside the door, after the rate check.
- The client contract (1004) lists `429` with `Retry-After`, `RateLimit` and `RateLimit-Policy` on
  every limited operation, puts the two `RateLimit` headers on its success answer, and carries
  `x-rate-limit {door, count, windowS, burst, key}` as the model and the generator's settings
  file give it (a deployment's own settings file may differ).

### 5. Where buckets live

- The buckets of one API process live in its main isolate (or main thread); every HTTP isolate of
  the process asks it, so the process counts as one. This costs one message round trip per limited
  request.
- Processes do not share buckets: with several API processes behind one balancer the real limit is
  the count times the number of processes. `RATE_LIMIT_STORE` takes `memory` only; any other value
  exits 78.
- Buckets are memory only, never in a store and never events. A restart gives every caller a full
  bucket. A bucket that has been full for one window is dropped.
- The catalog of 1003 (`GET /_dev/catalog`) adds `limits`: one entry per door, sorted by door,
  `{door, limit: {count, window, burst, key, store: "per process"} | null, challenge: {replay:
  "per process"} | null}`, with the settings file applied.

### 6. Framing

**Default.** Without `FRAME_ANCESTORS`, every answer of the app (JSON, files, errors, `/health`)
carries `X-Frame-Options: DENY` and a `Content-Security-Policy` whose `frame-ancestors` directive
is `'none'` (the API policy of section 8). The app sets `DENY`, never the `SAMEORIGIN` of a
framework default.

**Allowed hosts.** `FRAME_ANCESTORS` is a space list of origins: `https://host` (an optional port),
a host with one leading wildcard label (`https://*.host.example`), or `'self'`. When it is set,
every answer except `/_dev/*` carries `frame-ancestors <the list>` in its policy (the API policy
becomes `default-src 'none'; frame-ancestors <list>`) and no `X-Frame-Options`, which cannot name a
list.

- An entry that is not `https` (except `http://localhost` with an optional port while
  `DEV_CONSOLE=true`), a bare `*`, a path, a query, or `'none'` beside other entries exits 78
  before any store opens. `'none'` alone, or an empty value, counts as unset.
- `/_dev/*` always answers `frame-ancestors 'none'` and `X-Frame-Options: DENY`.
- The setting is deployment, never model: which host runs the app is not a domain fact. It is
  named in the generated `.env.example` and compose file.
- A policy that a proxy in front adds is the deployment's; two policies both apply, so a proxy's
  `frame-ancestors 'none'` still denies the host.
- The app keeps no cookies of its own (0004 reads the token from the `Authorization` header only),
  so the cookie rules of browsers inside a frame do not affect sign-in.
- These rules hold in every app that uses a runtime part of this release: rate limits, the key
  ring (every app with personal data), the audit log, a second factor or own sign-in, passkeys,
  early token end, or uploads. An app with none of them answers as before.

### 7. Password hashing is capped

Argon2id (0004 section 10, 19 MiB per run) is the most expensive thing an anonymous caller can make
the app do: a register, a sign-in, a password reset.

- At most ARGON2_MAX_INFLIGHT runs at once per process (blueprint R15-73). A request above the cap
  waits for a slot up to ARGON2_QUEUE_MS, then answers `503 SERVICE_UNAVAILABLE` with
  `details.errorCode` `BUSY` and `Retry-After`.
- The cap counts every Argon2id run, the dummy hash of an unknown name included, so the answer
  time does not tell a known name.
- The cap protects memory; it does not stop a flood. The rate limits of section 1 (`address` on
  the register command and on `auth/*`) and the proof of work of section 9 do that.

### 8. API answer headers, aborted clients and timeouts

**A strict policy.** Every API answer carries `Content-Security-Policy: default-src 'none';
frame-ancestors 'none'` (blueprint R15-78), with the `FRAME_ANCESTORS` list in place of `'none'`
when it is set (section 6). The app answers JSON and never a page, so no source is needed. A file
answer (`/files/<id>`) carries its own policy (0012 safe downloads amendment).

**A client abort is not an error.** When a client closes the connection while its body is read or
its answer is written, the app logs one line at info level (route, the bytes read) and writes
nothing. No 500 line, no `CRITICAL`.

**Timeouts.** The server ends a connection whose body stalls longer than the limits of blueprint
R15-78, where the runtime offers the setting. The proxy of 1009 is the main guard against slow
clients.

### 9. Open doors may ask for a proof of work

A rate limit by address does not stop a bot network, and a public form cannot ask for a token. A
proof of work makes each request cost the caller CPU time, without a puzzle and without a call to a
third party. The check is ALTCHA: it runs inside the app, no data leaves it, no cookie is set. It
slows a bot farm; it does not stop one.

1. **Which doors.** A door takes a challenge when it carries `esdm-extensions.io/challenge: "true"`
   or is named in `rate-limits.challenge.doors`. Only doors without a token may: a model command or
   query without `actors` (open, or `actors: [anonymous]`), the register command, `auth/sign-in`,
   `auth/sign-in/factor`, `auth/reset-request`, `auth/passkey/sign-in`. The mark on a gated door is
   E5; such a name in the settings exits 78.
2. **The challenge.** `GET /challenge?door=<name>` answers `200` with `Cache-Control: no-store` and
   `{algorithm: "SHA-256", challenge, maxnumber, salt, signature}`: `salt` is 12 random bytes as
   hex followed by `?door=<name>&expires=<unix seconds>` (now plus CHALLENGE_MS); `maxnumber` is
   CHALLENGE_COST; a secret number in `[0, maxnumber]` is drawn; `challenge` is the hex SHA-256 of
   `salt` followed by the number as decimal text; `signature` is the hex HMAC-SHA256 of `challenge`
   under `CHALLENGE_HMAC_SECRET`. A door that takes no challenge is `400 INVALID_PARAMETER`. The
   route has its own limit CHALLENGE_RATE by `address`, which `rate-limits.doors.challenge` may
   change.
3. **The solution** travels in the header `X-Challenge`: base64 of the JSON `{algorithm, challenge,
   number, salt, signature}`. Never in the body, so the command's schema stays untouched and a
   multipart door works the same.
4. **The check.** It passes when the signature is the HMAC of `challenge` (compared in constant
   time), `challenge` is the SHA-256 of `salt` and `number`, `number` is at most CHALLENGE_COST,
   the salt's `door` is this door, its `expires` is after now, and its id (the SHA-256 of
   `challenge`) was not used before.
5. **Answers.**

   | Case                                                    | error                 | details.errorCode, other details  | HTTP |
   |---------------------------------------------------------|-----------------------|-----------------------------------|------|
   | no `X-Challenge`, or not decodable                      | PRECONDITION_REQUIRED | CHALLENGE_REQUIRED, `details.door` | 428  |
   | bad signature, other door, expired, wrong or used       | FORBIDDEN             | CHALLENGE_FAILED, `details.door`   | 403  |
   | the used-challenge map of the process is full           | SERVICE_UNAVAILABLE   | BUSY; `Retry-After: 1`            | 503  |

6. **Replay.** A used id is kept until its `expires`, in a map of the API process's main isolate
   (as the buckets, section 5), at most USED_CHALLENGES_MAX ids. The map never evicts an unexpired
   id: when it is full the request answers `503 BUSY` and the solution is not used up. The catalog
   says `"replay": "per process"`.
7. **The settings.** A door that takes a challenge needs `CHALLENGE_HMAC_SECRET`: at least 32
   bytes, hex when it is an even run of at least 64 hex digits, else base64 (standard or URL-safe).
   Without it boot exits 78. `CHALLENGE_COST` may be set from 1 to 1 000 000, below
   CHALLENGE_COST_MIN only with `DEV_CONSOLE=true`; it is checked at boot in every app with a limit
   or a challenge.
8. **Tests.** No bypass header and no test token. Tests set a low `CHALLENGE_COST` in dev mode and
   the conformance kit solves the challenge, so tests pass the real check.

### 10. Conformance

Four C4 scenarios on both targets, with the test clock of 1003:

- [`rate-limits.yaml`](../conformance/scenarios/rate-limits.yaml): with `2/1m` two requests pass and
  the third answers `429 RATE_LIMITED` with `Retry-After` and both `RateLimit` headers; after the
  test clock moves 30 s one passes; two callers of one tenant share the tenant bucket; a forged
  `X-Forwarded-For` without `TRUSTED_PROXIES` does not change the key; the settings raise a door
  and a tenant's factor; a policy's commands and `/health` are never limited; an unknown door in
  the settings exits 78.
- [`framing.yaml`](../conformance/scenarios/framing.yaml): the deny headers on an answer, an error
  and `/health`; with `FRAME_ANCESTORS` the list and no `X-Frame-Options`; `/_dev` still denies; a
  bad entry exits 78.
- [`challenge.yaml`](../conformance/scenarios/challenge.yaml): `428` without the header; a solved
  challenge passes; the same solution again `403`; a challenge for another door `403`; an expired
  one `403`.
- The client address, the hashing cap, the API policy and the timeouts of sections 1, 7 and 8 are
  covered by the C4 scenario [`sign-in.yaml`](../conformance/scenarios/sign-in.yaml) and by the
  security test set of [1008](1008-security-test-set.md).

### Validation of rate limits and challenges

Errors:

| Code | Rule                                                                                                                 |
|------|----------------------------------------------------------------------------------------------------------------------|
| E1   | `rate-limit` is not `<count>/<window>` with a whole count of at least 1 and a window of `1s`, `1m`, `1h`, `1d`.      |
| E2   | `rate-burst` is not a whole number of at least 1, or is set without `rate-limit` on the same document or the domain. |
| E3   | `rate-key` names something other than `caller`, `tenant`, `address`, or is empty.                                    |
| E4   | A rate annotation on a document that is no door and not the domain.                                                  |
| E5   | `challenge` on a door that needs a token, or a value other than `"true"` or `"false"`.                               |

Warnings:

| Code | Rule                                                                                           |
|------|------------------------------------------------------------------------------------------------|
| W1   | A public command without a rate limit while the model limits other doors.                      |
| W2   | `rate-key: tenant` on a door that anonymous callers can use: they share one bucket by address. |

The generator refuses a model with an error and prints the codes with the prefix `1002-`.

### Constants of rate limits and framing

| Name                                  | Value                                                                       |
|---------------------------------------|-----------------------------------------------------------------------------|
| RATE_WINDOWS                          | `1s` = 1, `1m` = 60, `1h` = 3 600, `1d` = 86 400 seconds                    |
| RATE_LIMITS_FILE                      | `rate-limits.yaml`                                                          |
| RATE_LIMIT_STORE                      | `memory` only, per API process                                              |
| API_CSP                               | `default-src 'none'; frame-ancestors 'none'`, or the `FRAME_ANCESTORS` list |
| X_FRAME_OPTIONS                       | `DENY` without `FRAME_ANCESTORS`, absent with it                            |
| ARGON2_MAX_INFLIGHT / ARGON2_QUEUE_MS | 4 / 2 000                                                                   |
| CHALLENGE_COST / CHALLENGE_COST_MIN   | 50 000 / 1 000 (below only in dev mode)                                     |
| CHALLENGE_MS                          | 300 000 (5 min)                                                             |
| CHALLENGE_RATE                        | `30/1m`, burst 30, key `address`                                            |
| USED_CHALLENGES_MAX                   | 100 000 ids per API process                                                 |

### How rate limits and framing compose

- **0004.** The key reads the caller; the sign-in slow-down stays its own rule. A public command
  may say `actors: [anonymous]` to be open on purpose.
- **0003, 0004, 0011, 0012 amendments.** Their doors (audit, factor, passkeys, back-channel
  logout, files) are doors like any other and take the domain default.
- **1003.** The catalog lists each door's limit, key and store mode.
- **1004.** Every limited operation and every challenge door lists its new answers.
- **1009.** The production proxy sets `TRUSTED_PROXIES` to its own address and holds the main
  timeouts.

### Backwards compatibility of rate limits and framing

A model without rate annotations and without a settings file is not limited. The framing headers
are new: a deployment that framed the app before sets `FRAME_ANCESTORS` first. This is the one
change that can break a running setup.

### Out of scope for rate limits and framing

- **A shared bucket store** and a shared replay store across API processes. Each process counts on
  its own.
- **Other challenge providers.** The built-in ALTCHA check is the only one.
- **Limits on bandwidth or on concurrent requests**, reputation lists and a WAF: the proxy's job,
  optional profiles of 1009.
- **HSTS.** The proxy of 1009 sets it with TLS.

### Prior art for rate limits and framing

- **The token bucket**, as in traffic shaping and most API gateways.
- **IETF draft "RateLimit header fields for HTTP"**, **RFC 6585** (`429`, `428`), **RFC 9110**
  (`Retry-After`).
- **CSP Level 3 `frame-ancestors`**, **RFC 7034** (`X-Frame-Options`), the OWASP clickjacking and
  REST security cheat sheets.
- **`X-Forwarded-For` handling** of reverse proxies: the rightmost untrusted address.
- **ALTCHA** (MIT): a proof of work checked by the server with HMAC-signed challenges; **Hashcash**
  as the idea behind it.

## How it is checked

- **C4 (level 1)** holds what a serial replay can see deterministically: the
  `SUBJECT_NOT_PRISTINE` body of section 4 (step `list-company-again` of the `external-systems`
  scenario), and the unknown-subject answer of section 8 (step `rename-unknown-company` of
  `directory`, plus the odd-id probes of `todo` and `library`). The answer to a lost race depends
  on timing, so C4 does not record it.
- **Level 2** (`esdm-bench conform`, see the esdm-bench README) checks the rest from outside:
  concurrent same-id creates (section 4), the answers of contended mutates (section 5), the health
  surface (section 3), a restart of the app's containers without a replay (section 7), and process
  manager and policy reactions that happen exactly once while their commands contend (section 6).
  The bench's verify step catches a section 9 slip as missing or doubled rows.
- **Sections 10 to 17** each name their check under **Check**: the level 2 checks that exist today
  (`store-restart`, `self-restart`, `halt-counting`, `halt-health`, `subscription-health`,
  `pm-outbox`, `reaction-refusal`, `exactly-once`) and the parts still to be added to level 2.
- **The structure** behind these rules (which module holds which rule, the `ops` CLI, the
  operator-visible names) is generator proposal [1001](1001-runtime-module-map.md); its check is
  `conformance/modules.py`.
- **The generators' own suites** run every test of these rules against the real stores at least
  once (section 17).

## Backwards compatibility

The model is untouched; `esdm lint` never sees any of this. For apps the contract is a tightening:
an app that answered `500` or `CONCURRENCY_CONFLICT` on a taken identity now answers
`SUBJECT_NOT_PRISTINE`, and a client that retried every `409` should now retry only
`CONCURRENCY_CONFLICT` and `CONCURRENT_WRITE`. `/health` gains fields; consumers that ignore
unknown fields, as 1003 requires, are unaffected. `status.subscriptions` gains the value
`DEGRADED`: an alert that fires on anything but `OK` now also fires on a long outage.

Sections 10 to 17 change what operators see: a halt now survives a restart (section 12) and ends
only with `ops` (section 13), and a wrong store password stops the app at boot instead of leaving
it retrying (section 11). A deployment that relied on a restart to end a halt runs `ops retry`
instead.

## Out of scope

- **Resuming a halt over HTTP.** A halt is resumed with the `ops` CLI only (section 13), run in
  the worker's image. There is no HTTP route that retries or skips: `/health` reads, it never
  changes a halt.
- **Alerting.** The health routes are what an alert reads; which alert fires is the operator's
  concern.
- **Exactly-once side effects.** Section 7 forbids replaying history; it does not make an outbound
  call that failed half-way exactly-once (0010 keeps its at-least-once delivery).

## Implementation status

All seventeen rules are implemented in all seven generators, on both event stores. The
[test catalog](../blueprint/tests.md) has the cases (`P1002-*` and the rules of the
[blueprint](../blueprint/BLUEPRINT.md)). Every generator has a test for each, and black-box checks run against the
generated apps with races, failures and restarts.

The [rate limits and framing amendment](#amendment-2026-12-15-rate-limits-and-framing) is
implemented in esdm-2-nimbus 0.5.0 (blueprint 0.5), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). Sections 1
(the client address), 7 and 8 hold since blueprint 0.4 (R15-71, R15-73, R15-78). The example
[`examples/1002-rate-limits/`](../examples/1002-rate-limits/) and the C4 scenarios
[`rate-limits.yaml`](../conformance/scenarios/rate-limits.yaml),
[`framing.yaml`](../conformance/scenarios/framing.yaml) and
[`challenge.yaml`](../conformance/scenarios/challenge.yaml) cover its section 10. The rules are
R16-1, R16-2 and R16-5 to R16-19 of the blueprint.

## Prior art

- **Optimistic concurrency with re-decision** is the decider pattern's command loop (Jérémie
  Chassaing): read, decide, append on the version read, and on a conflict start over.
- **Halting a subscription instead of skipping** is what a Kafka consumer does when it does not
  commit the offset of a record it failed on. A dead-letter queue that an operator drains by hand is
  the model for `ops retry` and `ops skip`.
- **An idempotency key per outbound call** follows the `Idempotency-Key` header of Stripe's API
  and the IETF draft of the same name.
- **Health routes** follow the health endpoint of Spring Boot Actuator: one overall status, with
  the parts it is made of.

## References

- [1003](1003-domain-console-contract.md): the HTTP surface and the error envelope.
- [0006](0006-process-manager-semantics.md) §8: per-instance halt.
- [0007](0007-dynamic-consistency-boundary-semantics.md) §6: what the caller of a boundary write
  gets.
- [0010](0010-external-systems.md): outbound handlers.
- [1001](1001-runtime-module-map.md): where each rule lives in a generated app, the `ops` CLI.
- Rate limits and framing: [RFC 6585](https://www.rfc-editor.org/rfc/rfc6585), the
  [IETF draft RateLimit header fields](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/),
  [CSP Level 3](https://www.w3.org/TR/CSP3/), [ALTCHA](https://altcha.org/);
  [0004](0004-actors-and-access.md), [1004](1004-client-contract.md),
  [1008](1008-security-test-set.md), [1009](1009-production-setup.md).
