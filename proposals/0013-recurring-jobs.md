# ESDM Extension Proposal 0013: Recurring Jobs

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *convention* over the core `actor` kind with `type: system`: a system actor may
  carry a schedule. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `actor` with `type: system` (what a generator compiles it to), **by
  interpretation only**; adds a scheduler to the generated app
- **Related:** 0006 (a timer inside one flow; this is the clock outside all flows), 0004 (the
  scheduled command runs as the system actor), the core's `system` actor note ("scheduler,
  recurring job, internal background process")

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

**MEASURED:** every product runs timed work outside the model. One product ends trials with a
hand-written nightly cron job; another charges unpaid invoices and warns about expiring tokens
with two hand-written jobs. 0006 gave a flow its own timer (`firesAt`, re-armed), but a plain
recurring job ("every night at 03:00, run `end-expired-trials`") has no model home: the core
names the `system` actor ("scheduler, recurring job") and says nothing about the schedule.

This proposal gives the system actor one annotation:

1. **`esdm-extensions.io/schedule`** on a `type: system` actor: a cron expression
   (`0 3 * * *`, zone `Europe/Berlin`), or `every 15m`.
2. **The actor's command**: the schedule names the one command the actor runs
   (`esdm-extensions.io/runs: end-trial`), optionally once per row of a query
   (`esdm-extensions.io/runs-over: due-trials`), with its body from a 0005 mapping.
3. **The generated app starts a scheduler** that dispatches that command at the schedule, as
   that actor (0004's claim), through the same command door: guards, boundaries and events all
   apply. One run, one batch of events, visible in the store like any other write. A run that
   happens twice (two workers, a restart) writes its events once.
4. **Missed runs are skipped, not caught up.** The scheduler computes the next run from the
   clock, not from the backlog. A job that was down overnight runs once at the next due time.
5. **The run is observable**: the scheduler logs each dispatch with the actor and the command
   ids; the 1003 console lists the schedule and the last run.

## The idea in one example

```yaml
kind: actor
name: trial-ender
scope: { domain: trials, boundedContext: billing }
type: system
responsibilities: [end trials that ran out]
metadata:
  annotations:
    esdm-extensions.io/schedule: "0 3 * * * Europe/Berlin"
    esdm-extensions.io/runs: end-trial
    esdm-extensions.io/runs-over: due-trials
    esdm-extensions.io/mapping: "{ id: id, onDate: today() }"
```

Every night at 03:00 Berlin time the generated app reads the query `due-trials` as
`trial-ender` and sends `end-trial` once for each row, with the row's `id` and the day of the
run. The command is an ordinary command: its guards decide, it publishes `ended`, and the read
models catch up. Nothing about the command is special.

## Motivation

### The clock is the last hand-written piece

The family moved guards, mappings, flows, boundaries, queries, search and even external systems
into the model. The nightly job still lives in a server crontab or a process manager's timer,
invisible in the model, untested by C4, and different per product. A product's trial end is
the exact job 0006's example models; a cron in the model makes the crontab unnecessary.

### 0006 already built the inside clock

0006's timers fire within one flow instance ("re-armed after each step"). What was missing is
the outside clock: start a command at a time, not after an event. The two compose: a recurring
job starts the flow; the flow's own timers carry it on.

## Why a convention

- **The core names the seat.** The `system` actor's comment says "scheduler, recurring job,
  internal background process"; the annotation fills the schedule in, as 0004 filled the
  actor list on a command.
- **A command is the right door.** The job runs through the same command path as every caller:
  checked, guarded, evented. No side channel into the store, no projection written directly.
- **Cron is known language.** A cron expression with a zone says what a sysadmin already says
  in a crontab, without a new grammar.

## Specification

### 1. The annotations

On an actor with `type: system`:

| Annotation                     | Form                                                                              | Rule                                                                                                                                                              |
|--------------------------------|-----------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `esdm-extensions.io/schedule`  | `"m h dom mon dow Zone"` (5-field cron, IANA zone) or `"every Nm"` / `"every Nh"` | the zone is required in the cron form; `every` counts from the Unix epoch in UTC                                                                                  |
| `esdm-extensions.io/runs`      | one command name                                                                  | a command of the same domain whose actor list names this actor; without it the actor wakes and does nothing (W2)                                                  |
| `esdm-extensions.io/runs-over` | optional, one query name                                                          | a query of the same domain whose actor list names this actor; the command is sent once per row                                                                    |
| `esdm-extensions.io/mapping`   | optional, a 0005 FEEL context                                                     | the command's body, over the row's fields (with `runs-over`) and `today()` / `now()`, which read the due time; without it, 0005's default (same-named row fields) |

On any other document, the four are errors (E2). One actor runs one command; a second job is a
second system actor.

**The cron form** has five fields: minute (0-59), hour (0-23), day of month (1-31), month (1-12)
and day of week (0-7, 0 and 7 are Sunday). A field is `*`, a number, a range `a-b`, a step `*/n`
or `a-b/n`, or a comma list of these; no names (`MON`, `JAN`). When both day fields are
restricted, a day matches either (classic cron). The times are wall times in the zone: a time
that does not exist on a day (the hour the clocks skip) runs at the first instant after the gap,
and a time that occurs twice (the hour the clocks repeat) runs at its first occurrence.

**The `every` form** takes N from 1 to 60 for `m` and 1 to 24 for `h`. Its due times are the
multiples of N minutes or hours since 1970-01-01T00:00Z, so a restart, a second worker and the
console all agree on them.

### 2. What the generated app runs

A scheduler starts with the worker role (no extra container): for each scheduled actor it
computes the next due time from the schedule and the app clock, sleeps, and runs. A run:

- reads every row of the `runs-over` query first, page by page, as the actor, before it sends
  anything (a command that changes a row must not move the rows of the next page),
- sends the command once per row (once without `runs-over`), one after the other, with the
  body of the mapping,
- carries the caller `caller.system: <actor>`, `caller.actors: [<actor>]`, no subject and no
  tenant, as an inbound route does (0004 section 9): the command's actor list must name the
  actor,
- goes through the ordinary handler: guards (0001/0002), a boundary (0007) if one applies,
- writes events like any command, with the causation `schedule:<actor>:<due time>:<row id>`;
  nothing else.

**A run happens once.** The causation is the same for the same due time and row, so a second
worker, a restart in the middle of a run, or the dev door running a past due time again writes
no second event (1002's replay rule).

**Skipped runs**: if the app was down at due time, the run is skipped; the next due time is
computed from the clock. No catch-up burst. A due time that comes while the actor's previous run
still sends is skipped too. One log line per run (`scheduled <actor> <command> due=<time>
rows=<n> sent=<n> repeated=<n> refused=<n> failed=<n>`) and one per refused or failed command record what happened.

**Nothing halts.** A refused command (a guard, an illegal transition) is counted and logged. A
transient failure is tried again with 1002's delay until the next due time. Any other failure is
counted and logged at error level, and `/health` lists the actor under `degraded` until a run
of it ends without one.

### 3. Conformance

C4 cannot wait for 03:00. In dev mode the app serves `POST /_dev/run-schedule` with
`{ actor, at }`: it runs the run of that due time at once, in the api role, and answers the
counts. The scenario runs one due time, checks the events and their caller, runs the same due
time again and finds no second event, and asks for a time that is not a due time (400). The
cron and zone arithmetic is a vector file of the family tests, not a scenario.

## Validation

Errors:

| Code | Rule                                                                                                                                                         |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | The cron form does not parse, has no zone or an unknown zone, or `every` is not `Nm` (N 1 to 60) or `Nh` (N 1 to 24).                                        |
| E2   | The annotations sit on a document that is no actor or on an actor that is not `type: system`; `runs` names no command of the domain or more than one; `runs` without `schedule`; `runs-over` or `mapping` without `runs`. |
| E3   | The command or the `runs-over` query does not name the actor in its actor list; `runs-over` names no list query of the domain.                                                                                            |
| E4   | The mapping is not a 0005 context, names a field the command does not declare, or leaves out a required one that the default cannot fill.                    |

This proposal amends three lints of built proposals: a scheduled actor calls its command and
its query, so 0004 E1 (a system actor on a door no system calls) does not fire for them; 0005 E6
allows a `mapping` on a scheduled actor; and 0002 W3 knows the four annotations.

Warnings:

| Code | Rule                                                                                                |
|------|-----------------------------------------------------------------------------------------------------|
| W1   | The `runs-over` query has no row rule: every run sends the command for every row of the read model. |
| W2   | A schedule with no `runs`: the actor wakes and does nothing.                                        |

## What the generator compiles it to

```
// generated (pseudocode), started with the worker role
for actor of model.systemActorsWithSchedule():
    loop:
        due = nextDue(actor.schedule, appClock.now())   // zone-aware, strictly after now
        sleep(due - appClock.now())
        rows = actor.runsOver ? readAll(actor.runsOver, as: actor) : [null]
        for row of rows:
            body = feelContext(actor.mapping, row, today: due)      // 0005
            send(actor.runs, body, caller: system(actor),
                 causation: "schedule:" + actor + ":" + due + ":" + (row?.id ?? "-"))
        log("scheduled", actor, actor.runs, due, counts)
```

## How it composes

- **0006.** A recurring job may start a process manager's flow; the flow's own timers carry it
  on. The trial example: `end-trial` publishes `ended`; a process manager could then chase
  payment.
- **0004.** The dispatch carries the actor claim; the command's actor list must include it.
- **0005.** The body is a 0005 mapping over the query's row.
- **0008.** `runs-over` reads an ordinary query, with its row rule, as the actor.
- **1003.** The console lists each scheduled actor with its schedule and last run;
  `/_dev/run-schedule` runs one due time.
- **1004.** The OpenAPI document is unaffected (no new HTTP route; the schedule is internal).

## Backwards compatibility

A model without the annotations generates no scheduler, exactly as today. A `type: system`
actor without them is what it always was: a role name, with no new lint finding.

## Out of scope

- **Catch-up and backfill** ("run 5 missed times"): a later extension if a product needs it;
  skipped is the safe default.
- **Distributed locking** (two app replicas): there is none. Each worker runs the schedule; the
  causation of a run makes the second one write nothing (as for every reaction, 1002), and the
  README recommends one worker.
- **One-off delayed jobs** ("in 30 days"): that is 0006's `after` timer on a flow, not a cron.
- **Cron UIs, job history pages**: console work, out of the model.

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-4 to R17-15 of the [blueprint](../blueprint/BLUEPRINT.md); the cron and zone arithmetic has its
own vector file there. The example is
[`examples/0013-recurring-jobs/`](../examples/0013-recurring-jobs/), and the C4 scenario
[`recurring-jobs.yaml`](../conformance/scenarios/recurring-jobs.yaml) runs it on both targets.

## Prior art

- **cron, the 50-year grammar:** five fields and a zone; nothing to improve for "every night
  at 3".
- **Sidekiq-cron / Quartz:** app-process schedulers that dispatch through the app's own doors;
  the same shape, here generated from the model.

## References

- ESDM core schema, `actor` kind, `type: system`:
  https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- [0006](0006-process-manager-semantics.md), [0004](0004-actors-and-access.md),
  [1003](1003-domain-console-contract.md)
