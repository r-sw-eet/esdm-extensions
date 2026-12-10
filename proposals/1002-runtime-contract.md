# Generator Proposal 1002: The Runtime Contract

- **Status:** Draft, written 2026-11-29, rules 10 to 17 added 2026-11-30 (not part of upstream
  ESDM). All seventeen rules are implemented in all seven generators, see *Implementation status*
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

| Command | Does |
|---|---|
| `ops status` | prints every subscription and halted instance; exits 0 when nothing is halted or degraded, 1 otherwise |
| `ops status --alive` | exits 0 while the worker process runs its feeds, even with halts |
| `ops retry <subscription>` | clears the halt; the event is tried again |
| `ops skip <subscription> <eventId>` | passes over the halted event on purpose, and over no other, logs at critical level |
| `ops retry-instance <pm> <instance>` | clears the instance's halt; its failed command is sent again, then its inbox is applied |
| `ops skip-instance <pm> <instance> <commandId>` | drops the failed command (or, for an instance halted on an event, passes over that event), then applies the inbox |
| `ops verify` | PostgreSQL only: checks the hash chain of the event table |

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
