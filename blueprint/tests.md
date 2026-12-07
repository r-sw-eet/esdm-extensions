# Family test catalog

Five generators turn the same model into an app, each in its own language. This is the list of tests all five have, with
the same cases, values and results. A test here says what must come out; each generator writes it in its own test suite
and marks it with the ID.

[tests.json](tests.json) is the machine form. The list below is written from it: edit tests.json, then run
`python3 conformance/blueprint_tests.py render`.

**Scope:** every test of any generator that is not about its own language, merged into one set: the blueprint rules and
sections, the proposals behind them, and the [shared vectors](vectors/README.md). Every behaviour here has a stated rule.
One without a rule gets its rule in [BLUEPRINT.md](BLUEPRINT.md) first and its ID after that.

## Start here

Work on one proposal at a time. All commands run in this repository.

1. **See what is missing.** `python3 conformance/blueprint_tests.py check <generator repo> --proposal 0009 --tier core`
   prints `OK <ID>: <file>:<line>` for every ID that has a test and `MISSING <ID>` for the others.
2. **Read the entry.** Search this page for the ID. `ref` leads to the rule: `R7-5` is a rule of BLUEPRINT.md, `§3 query` one
   of its sections, `0009 §4` a section of a proposal. `BASE`, `HALT`, `RENEWED(n)` and the like are under "Fixtures"
   at the top of the list.
3. **Look for a test you have.** Many behaviours are tested already, under another name. Compare given, when and then with
   it, value by value, change it where it differs, and mark it. Write a new one only when there is none.
4. **Prove it.** The test must fail on the mistake that `oldFails` names. Where the generator already does it right, break the
   code for a moment and see the test fail.
5. **Run it**, then step 1 again with `--mode enforce`.

Begin with the vector suites: one runner covers them all, and they show the differences in values first.

**To run one ID,** take its file and line from step 1 and start that test with the test tool of the language. One ID may
have several tests: run all of them. A vector suite is one test per suite, `V.<suite>`.

**To run one proposal or one tier,** take the files and lines that step 1 prints with `--proposal` and `--tier` (`--json` gives
them as `hits`). The commands for `core`, for both tiers and for a single test are in the README of the generator.

**The example apps** that the entries name are the folders of [examples/](../examples/README.md):

| Name | Folder |
|---|---|
| `library` | `library` |
| `trials` | `0006-process-manager` |
| `users` | `0007-dynamic-consistency-boundary` |
| `directory` | `0008-query-parameters` |
| `search` | `0009-search-index` |
| `external-systems` | `0010-external-systems` |

`todo` and `orders` are in the `examples/` of each generator. A "stack" is the app with its stores, started with its compose file.

## An entry

| Field | Meaning |
|---|---|
| `id` | the test ID, stable for ever: a changed rule gets a new ID, a removed one is never used again |
| `ref` | where the behaviour is stated |
| `proposal` | the proposal the test belongs to, so a run can be limited to one: `0009` is the search, `1002` the runtime contract. `C4` is the conformance runner ([conformance/README.md](../conformance/README.md)), which has no proposal |
| `level` | `unit`: inside the generator, fakes allowed. `live`: the generator's own suite on real stores. `vector`: a file of [vectors/](vectors/README.md). `blackbox`: a contract check of the benchmark, through HTTP, Docker and the stores only |
| `tier` | `core`: runs on every test run. `full`: runs on demand and before a release |
| `stores` | the event store targets the test runs on; both unless the entry says "only" |
| `given`, `when`, `then` | the case. Values are exact; a name in a generator's own casing is fine |
| `oldFails` | what the code before the fix did, or the mistake the test is for; the proof of change rule 4 |
| `blackbox` | optional: the same rule on a running stack. The ID is then asked of the benchmark too, beside the generators |

A generator may prove a `unit` entry on real stores, never a `live` entry on fakes.

A case has one fault. When a request or an instance has two, the order in which they are found is not pinned, and no test
may rely on it.

## Tiers

Most entries are `core`. `full` holds the large products, the random seeds, the load runs and the long waits. Such a test
has a small `core` sibling on the same rule, from the same data where it is a vector suite: `V.search` asks all 2752 requests,
`V.search-sample` asks 44 of them.

Every generator offers it the same way:

- its default test command runs `core` and nothing of `full`;
- one documented switch (named in its README) runs `full` as well;
- its README names the commands for `core`, for both tiers and for a single test;
- a seeded test prints the failing seed and takes a seed, so a failure can be run again;
- a `full` test that was not asked for counts as skipped, never as passed.

The release gate (change rule 8) needs both tiers green. The markers of both tiers are always in the repository.

## IDs

`<prefix>.<case in kebab case>`. The prefix follows from `ref`:

| `ref` | Prefix | Example |
|---|---|---|
| a blueprint rule, with the letter of its part | the rule | `R6-1.stale-step-keeps-queued-command`, `R6-2b.two-workers-fire-one-arming-once` |
| a blueprint section and module: `§3 query.parse_params` | `S<section>-<module>` | `S3-query.parse-params-rejects-unknown` |
| a proposal, with its section: `1002 §16`, `0008` | `P<number>-<section>`, `P<number>` | `P1002-16.<case>`, `P0008.<case>` |
| a step of the conformance runner: `C4 §6`, `C4` | `C4-<step>`, `C4` | `C4-5.checkpoint-waits-until-it-settles` |
| any, when the test is a vector suite | `V` | `V.safe-id` |

A behaviour that a rule with an ID states takes that ID. Only a behaviour without one takes a section or a proposal.

## The marker

A test carries its ID in a comment line of its own, directly above the test:

```
// blueprint-test: R6-1.stale-step-keeps-queued-command
```

Any comment syntax works (`//`, `///`, `#`, `/* */`, a line of a doc comment). Nothing else may stand on the line. Several IDs
are several lines. One test may carry several IDs, and several tests may carry one ID.

- A marker promises the whole entry, with its values and on all its `stores`. When several tests share an ID, together
  they cover it.
- A test that only looks at the text of the generated code does not cover an entry, unless the entry is about that text. The
  behaviour must run.
- An ID that is not covered yet has no marker. Do not mark a test that is skipped.

## The vector runner

A generator has one test per file of [vectors/](vectors/README.md), with the marker `V.<suite>`. Its README has the format, the
fields of every suite and the rules of the runner. In short, the runner

- reads the files of this repository or a byte-equal copy, and never edits them;
- gives the `input` of every case to the function the generated app runs, and compares the result with `expect` as JSON;
- fails on a file, a case field or an input field it does not know, and on a file without cases;
- names the suite and the case in a failure, and goes on to the next case, so one run shows all differences.

## The check

```
python3 conformance/blueprint_tests.py check <generator repo> --mode enforce
python3 conformance/blueprint_tests.py check <benchmark repo> --level blackbox --mode enforce
python3 conformance/blueprint_tests.py matrix <repo> <repo> ...
```

`--level`, `--tier` and `--proposal` narrow the IDs that are asked for, and may be repeated. Without them every ID of both
tiers and all proposals must be there, at the levels `unit`, `live` and `vector`.

`check` reports every missing ID, every marker whose ID is not in the catalog, and where each ID is. `enforce` exits 1 on a
missing or unknown ID. The check reads markers only: that the test is right, runs and passes is for the test run and the
review.

<!-- tests:start (written by conformance/blueprint_tests.py render) -->

## Fixtures

Names in capitals inside the entries stand for these values.

- **BASE**: the loan-watch instance (`pm_loan_watch`, model `examples/library`) `{_id: "l1", state: {id: "l1"}, position: 1, retired: false, retiredAt: null, timers: {}, nextDue: null, outbox: [], halted: null}`; "BASE with x" replaces or adds the named fields
- **HALT**: `{error: "x", command: null, event: {id: "1", type: "library.loan.loan-renewed"}, attempts: 3, since: "2026-01-01T00:00:00.000Z"}`
- **CHARGE**: the outbox entry `{id: "loan-watch:l1:1:0", command: "charge-fine", type: "library.fine.charge-fine", data: {id: "f1", loanId: "l1", readerId: "r1", amount: 200}}`
- **RENEWED(n)**: the feed event with id "n" and position n, type `library.loan.loan-renewed`, data `{id: "l1", remindAt: "2099-01-01T00:00:00.000Z", dueAt: "2099-02-01T00:00:00.000Z"}`; it arms `remind` and sends nothing
- **OVERDUE(n)**: the feed event with id "n" and position n, type `library.loan.loan-overdue`, data `{id: "l1"}`; it queues one `charge-fine` with the id `loan-watch:l1:<n>:0`
- **HELD(n)**: the feed event with id "n" and position n, type `library.loan.hold-placed`, data `{id: "l1", heldFor: "r2"}`; it changes no timer and sends nothing
- **OPENED(n)**: the feed event with id "n" and position n, type `library.loan.loan-opened`, data `{id: "l1", copyId: "c1", readerId: "r1", remindAt: "2099-01-01T00:00:00.000Z", dueAt: "2099-02-01T00:00:00.000Z"}`; it starts an instance and arms `remind`
- **DUE**: a timer arming `{armingId: "a1", due: "2020-01-01T00:00:00.000Z"}`, due at every run; a firing of `remind` queues one `remind-borrower` with the id `loan-watch:l1:a1:0`
- **FEED3**: a subscription `rows_1` (start beginning, one key per subject) over three stored events 1, 2, 3 of type `test.row.a` on the subjects `/row/1`, `/row/2`, `/row/3`; on PostgreSQL read 1, 2, 3 as their positions

## Tests

### Proposal 0001 (3 tests)

**`P0001.transition-events-set-the-state`** (0001, unit, core)

- Given: the `library` example app and the events of one loan: opened, renewed, overdue, returned
- When: the state is folded after each
- Then: `on-loan`, `on-loan`, `overdue`, `returned`
- Old code: a transition event left the state as it was

**`P0001.command-outside-its-states-is-refused`** (0001, blackbox, core)

- Given: the `orders` stack with one order that was placed and not paid
- When: POST /orders/ship-order with its id
- Then: 409, message `ship-order is not allowed while "placed"`, `details` `{errorCode: "ILLEGAL_TRANSITION", command: "ship-order"}`; no event is stored
- Old code: the guard of the state machine was not generated

**`V.state-machine`** (0001, vector, core)

- Given: `vectors/state-machine.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's fold, admit and decide of the aggregate get the `input` of every case: every command that is no create in every state of every state machine of `examples/`
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a command without an entry in `admits` was let through in a final state

### Proposal 0002 (5 tests)

**`V.feel`** (0002, vector, core)

- Given: `vectors/feel.json`, read from this folder or a byte-equal copy
- When: the generator's `feel.evaluate` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.feel-product`** (0002, vector, full)

- Given: `vectors/feel-product.json`, read from this folder or a byte-equal copy, with its `data`
- When: every expression gets every combination of its values: 7361 results, through every path that compiles FEEL in the generator
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a pair of operator and value that no test named

**`V.feel-product-sample`** (0002, vector, core)

- Given: `vectors/feel-product.json`, read from this folder or a byte-equal copy, with its `data`
- When: the 253 results of `data.sample` are asked: every expression at least once, through every path that compiles FEEL in the generator
- Then: as in V.feel-product
- Old code: a change in an operator, in null or in the precedence

**`R7-3.clock-texts`** (R7-3, unit, core)

- Given: the clock of the app stands at 2026-03-01T04:05:06.070Z; the time zone of the process is Pacific/Auckland
- When: `today()` and `now()` are evaluated
- Then: "2026-03-01" and "2026-03-01T04:05:06.070Z"
- Old code: the local day, or a time without milliseconds

**`R7-15.open-ends-hold-in-every-path`** (R7-15, unit, core)

- Given: the cases null-plus, count-of-null, null-not-equals-number, null-equals-null-field, text-not-equal-number, false-before-true, date-time-plus-days, date-stays-a-date, sum-of-three-tenths and capital-not of `vectors/feel.json`
- When: each runs through every place of the generator that compiles FEEL and allows the form: guard, mapping, invariant, reaction rule and end of a process manager
- Then: each place gives the `expect` of the case. Where it can only answer true or false, null is false
- Old code: a process manager gave a date-time where a guard gave a date

### Proposal 0004 (9 tests)

**`P0004.catalog-describes-the-app`** (0004, blackbox, core)

- Given: the `todo` stack and the `external-systems` stack
- When: GET /_dev/catalog
- Then: it names the domain, every command with its path, lifecycle and guard (`rename-task` from `open`), every read model with its list path and its columns in the order of the model, and every external system with its wired calls, stubs and inbound routes; a row of the list has exactly the columns of the catalog
- Old code: the console could not build a form or a table

**`P0004.guard-hints-are-in-the-catalog`** (0004, blackbox, core)

- Given: the `library` stack, whose `renew-loan` has the guard `heldFor = ""`
- When: GET /_dev/catalog
- Then: the command carries the guard and the hint for the field `heldFor`
- Old code: the console offered a command the guard refuses

**`P0004.dev-events-carry-a-playhead-or-null`** (0004, blackbox, core)

- Given: the `todo` stack with one task, added and renamed
- When: GET /_dev/events
- Then: newest first; on PostgreSQL `playhead` is 2 and 1, on EventSourcingDB it is null in both
- Old code: the field was missing or held the global position

**`P0004-2.catalog-has-the-state-machine`** (0004 §2, blackbox, core)

- Given: the `library` stack
- When: GET /_dev/catalog
- Then: the read model `fines` has the state machine with the status column `status`, initial `outstanding`, the states `outstanding`, `paid` (final) and `waived` (final), and the admits `pay-fine` from `outstanding` when `amount > 0` to `paid` and `waive-fine` from `outstanding`, when null, to `waived`
- Old code: the console offered a command in every state

**`P0004-3.app-without-a-diagram-answers-empty`** (0004 §3, blackbox, core)

- Given: the `library` stack, which was not authored from BPMN
- When: GET /_dev/bpmn
- Then: 200 and an empty body
- Old code: the console got a 404 or an error page for a diagram

**`P0004-3.app-serves-its-diagram`** (0004 §3, blackbox, core)

- Given: the `orders` stack, which was authored from BPMN
- When: GET /_dev/bpmn
- Then: 200, `application/xml`, and the body is the BPMN file the model was mapped from
- Old code: the console showed no diagram

**`P0004-4.event-rows-have-the-stated-fields`** (0004 §4, blackbox, core)

- Given: the `todo` stack with one task, added and renamed
- When: GET /_dev/events
- Then: two rows, the rename first; each has `id`, `aggregate` `task`, `aggregate_id` (the id the create answered), `playhead`, `event` (a text), `payload` (an object; the title of its own event) and `recorded_on` (a text)
- Old code: the console showed empty columns

**`P0004-5.every-route-answers-another-origin`** (0004 §5, blackbox, core)

- Given: the `todo` stack
- When: OPTIONS with `Origin: http://console.example`, `Access-Control-Request-Method: POST` and `Access-Control-Request-Headers: content-type` on a command route, a query route and `/_dev/catalog`; then GET of the last two with the `Origin`
- Then: every OPTIONS is 2xx, allows any origin (`*`), allows the methods GET, POST and OPTIONS (by name or with `*`) and the header Content-Type; every GET has `Access-Control-Allow-Origin: *`
- Old code: a console on its own dev server could not connect

**`R7-18.dev-events-answers-the-newest-fifty`** (R7-18, blackbox, core)

- Given: the `todo` stack with 60 added tasks, one after the other
- When: GET /_dev/events
- Then: 50 rows, the newest first: the tasks 60 down to 11
- Old code: another number, or all events

### Proposal 0005 (4 tests)

**`P0005.default-mapping-changes-nothing`** (0005, unit, core)

- Given: the `library` example model; `block-on-fee` without its mapping and with a mapping that copies every same-named field
- When: the policy handles one `fine-charged` event in both apps
- Then: both send the same command type and data
- Old code: a mapping took another path and lost a field

**`P0005.mapping-reaches-the-command`** (0005, blackbox, core)

- Given: the `library` stack (`block-on-fee` maps `{ id: readerId, reason: "unpaid fee" }`)
- When: a fine is charged for the reader r1
- Then: `reader-blocked` is stored on r1 with `reason` "unpaid fee"
- Old code: the event fields were copied by name and the mapping was ignored

**`P0005.mapped-identity-is-the-target`** (0005, live, core)

- Given: the `library` example app; two `fine-charged` events with the ids f1 and f2 and the reader r1
- When: the policy `block-on-fee` handles both
- Then: both commands go to the subject of the reader r1, never to f1 or f2; one `reader-blocked` is stored
- Old code: the id of the event was the target

**`V.mapping`** (0005, vector, core)

- Given: `vectors/mapping.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's mapping.parse and feel.evaluate gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a comma inside a list split the mapping, or the order of the fields was lost

### Proposal 0006 (65 tests)

**`R3-2.failed-first-event-zero-is-applied-on-retry`** (R3-2, live, core)

- Given: no instance `l1`; the step of `loan-opened` throws once, then works
- When: OPENED(0) is handled
- Then: the instance has `position` 0 and `state.deadline` "2099-02-01T00:00:00.000Z"; `stepFailures` and `failingStep` are absent
- Old code: the failure created the record at position 0, so the retry passed event 0 over as a duplicate

**`R3-2.halted-first-event-zero-keeps-no-position`** (R3-2, live, core)

- Given: no instance `l1`; the step of `loan-opened` throws three times, then works
- When: OPENED(0) is handled; then `ops retry-instance` runs and the inbox drains
- Then: after the halt: `position` -1, `halted.attempts` 3. After the drain: `position` 0, `state.deadline` "2099-02-01T00:00:00.000Z", `halted` null, `parked` absent, inbox empty
- Old code: the halted record stood at position 0 and the drained event 0 was dropped

**`R3-2.missing-position-reads-as-minus-one`** (R3-2, unit, core)

- Given: BASE without the field `position`
- When: an event with position 0 that is in the feed: RENEWED(0)
- Then: it is applied: `position` 0, `timers.remind` armed
- Old code: a missing position read as 0, so event 0 was passed over

**`R3-10.halted-false-is-live`** (R3-10, live, core)

- Given: two instances stored with `halted: false`: BASE with `_id: "owes"`, `outbox: [CHARGE]`, and BASE with `_id: "idle"`
- When: the halted instances are listed; one tick runs; RENEWED(9) with `data.id` = "idle" is handled
- Then: the list is empty; `library.fine.charge-fine` is sent once; "idle" has `position` 9 and no `parked`
- Old code: the instance was listed with an unknown error, its command was never sent, its event was parked

**`R3-10.older-halt-shapes-are-halts`** (R3-10, live, core)

- Given: BASE with `outbox: [CHARGE]` stored once with `halted: true` and once with `halted: "boom"`
- When: the halted instances are listed and one tick runs
- Then: both are listed with the command `{id: "loan-watch:l1:1:0", type: "charge-fine"}` and attempts 3, the second with the error `boom`; nothing is sent
- Old code: a filter on the new shape alone dropped the older halts and sent their commands

**`R3-11.skip-of-a-timer-halt-drops-the-arming`** (R3-11, live, core)

- Given: BASE with `timers: {remind: DUE, overdue: {armingId: "a2", due: "2099-02-01T00:00:00.000Z"}}`, `nextDue: "2020-01-01T00:00:00.000Z"`, `halted` = HALT with `event: {id: "a1", type: "timer:remind"}`, `stepFailures: 3`, `failingStep: "timer:remind:a1"`
- When: `ops skip-instance pm_loan_watch_1 l1 a1`, then one tick
- Then: ok; `timers` is `{overdue: {armingId: "a2", due: "2099-02-01T00:00:00.000Z"}}`, `nextDue` is "2099-02-01T00:00:00.000Z", `halted` null, `stepFailures` and `failingStep` absent; the tick queues nothing
- Old code: `remind` stayed armed with `nextDue` in the past, so it fired and halted again

**`R3-11.skip-keeps-a-newer-arming`** (R3-11, unit, core)

- Given: the record of R3-11.skip-of-a-timer-halt-drops-the-arming, but `timers.remind.armingId` is "a9"
- When: `ops skip-instance pm_loan_watch_1 l1 a1`
- Then: ok; `halted` null, both step counts absent; `timers.remind.armingId` is still "a9"
- Old code: a skip that drops the timer by name lost the newer arming

**`R3-11.skip-of-an-event-halt-drops-the-parked-event`** (R3-11, live, core)

- Given: BASE with `halted` = HALT with `event: {id: "2", type: "library.loan.loan-overdue"}`, `stepFailures: 3`, `failingStep: "event:2"`, `parked: true`; the inbox holds `l1:2` with OVERDUE(2) and `l1:3` with HELD(3)
- When: `ops skip-instance pm_loan_watch_1 l1 2`, then ticks run
- Then: ok; after the skip `halted` is null, `stepFailures` and `failingStep` are absent, `parked` is true and the inbox holds only `l1:3`; after the ticks `position` is 3, the inbox is empty, `parked` is absent and no `charge-fine` was queued or sent
- Old code: the skipped event stayed in the inbox, so the drain applied it or halted on it again

**`R3-12.another-step-starts-at-one`** (R3-12, unit, core)

- Given: BASE with `stepFailures: 2`, `failingStep: "timer:remind:a1"`; the step of `loan-renewed` throws twice, then works
- When: RENEWED(7) is handled
- Then: the instance never halts; `position` 7; `stepFailures` and `failingStep` absent
- Old code: one shared count: the first failure of the event was the third and halted the instance

**`R3-12.step-count-belongs-to-one-step`** (R3-12, blackbox, core)

- Given: the `library` stack; in `app.pm_loan_watch` an instance of section 7 shape with `stepFailures: 2`, `failingStep: "timer:remind:a1"`, no timers, an empty outbox, `halted: null`
- When: a `loan-renewed` event of that instance fails twice and passes on the third try
- Then: `/health` never lists the instance in `haltedProcesses`; `ops status` exits 0; `position` is the position of the event; `stepFailures` and `failingStep` are absent
- Old code: the event halted on its first failure (2 + 1)

**`R3-12.third-failure-of-one-step-halts`** (R3-12, blackbox, core)

- Given: the same instance with `stepFailures: 2`, `failingStep: "event:<id>"`, where <id> is the event about to be handled
- When: that event fails once more
- Then: the instance halts: `/health` lists it with attempts 3
- Old code: a count kept in memory started again at one

**`R6-1.stale-step-keeps-queued-command`** (R6-1, unit, core)

- Given: BASE with `position: 10`, read by two lanes
- When: lane A commits the step of OVERDUE(11); lane B, which read before that, commits the step of RENEWED(12)
- Then: both commits apply; `position` 12; the outbox ids are `["loan-watch:l1:11:0"]`
- Old code: the old whole-record write of lane B replaced the outbox with its empty copy
- Also black box: the `library` stack with 2 workers; events of the same loans arrive in quick succession. Every owed command takes effect exactly once and no instance halts

**`R6-1.stale-step-resends-nothing`** (R6-1, unit, core)

- Given: BASE with `outbox: [CHARGE]`, read by the feed lane
- When: the dispatch lane pulls CHARGE; then the feed lane commits the step of RENEWED(13)
- Then: the commit applies; `position` 13; the outbox is empty
- Old code: the old whole-record write put the sent command back and it was sent again

**`R6-1.applied-step-is-refused`** (R6-1, unit, core)

- Given: BASE with `position: 13`
- When: the step of OVERDUE(12), computed earlier from position 10, is committed
- Then: the commit misses; the whole record is unchanged
- Old code: an older step set the instance back and queued its command again

**`R6-1.stale-timer-step-fires-nothing`** (R6-1, unit, core)

- Given: BASE with `position: 10`, `timers: {remind: DUE}`; the timer lane has computed the firing of `remind` from it
- When: HELD(11) commits first, then the timer step commits
- Then: the timer commit misses; `position` 11, `state.heldFor` "r2", `timers.remind.armingId` still "a1", outbox empty
- Old code: the old whole-record write of the timer lane undid the event

**`R6-2a.event-on-a-halted-instance-is-parked`** (R6-2a, unit, core)

- Given: BASE; `halted` is set to HALT after the feed lane read the instance and before its commit
- When: RENEWED(2) is handled
- Then: `position` 1, `halted` is HALT, `parked` true; the inbox holds the one entry `{_id: "l1:2", instance: "l1", position: 2, event}`
- Old code: the guard had no live check: the step moved a halted instance on

**`R6-2a.timer-on-a-halted-instance-fires-nothing`** (R6-2a, unit, core)

- Given: BASE with `timers: {remind: DUE}`; `halted` is set to HALT after the timer lane read the instance and before its commit
- When: the due timers fire
- Then: the outbox is empty, `timers.remind.armingId` still "a1", `halted` is HALT
- Old code: the guard had no live check: the firing queued its command

**`R6-2b.two-workers-fire-one-arming-once`** (R6-2b, unit, core)

- Given: BASE with `timers: {remind: DUE}`, read by two workers
- When: both commit the firing of arming "a1"
- Then: the first commit applies, the second misses; the outbox ids are `["loan-watch:l1:a1:0"]`
- Old code: the guard was the position alone, which a timer step keeps: the command was queued twice

**`R6-2c.lost-races-end-transient`** (R6-2c, unit, core)

- Given: BASE; every step commit misses its guard
- When: RENEWED(2) is handled once by the process manager
- Then: 16 commits in all (the first one and 15 after a reread), then a failure that classifies as transient; `stepFailures` absent, `halted` null, `position` 1
- Old code: the lane reread without end, or the race counted toward a halt

**`R6-2d.new-record-has-halted-and-outbox`** (R6-2d, unit, core)

- Given: no instance `l1`
- When: OPENED(1) is handled
- Then: the stored record holds `halted: null` and `outbox: []` as fields, `position` 1
- Old code: the fields were missing, so a filter on them never saw the record

**`R6-2e.legacy-halted-false-stays-as-stored`** (R6-2e, unit, core)

- Given: BASE with `halted: false`
- When: RENEWED(2) is handled
- Then: `position` 2 and `halted` is still false
- Old code: the step rewrote a field that another lane owns

**`R6-2e.revived-instance-keeps-unsent-commands`** (R6-2e, unit, core)

- Given: BASE with `retired: true`, `retiredAt: 1`, `outbox: [CHARGE]`, `failures: 2`
- When: the step of OPENED(2) is committed
- Then: `position` 2, `retired` false, `outbox` is `[CHARGE]`, `failures` is still 2
- Old code: the fresh record replaced the outbox and the owed command was lost

**`R6-2f.timer-fires-on-record-without-position`** (R6-2f, unit, core)

- Given: BASE without the field `position`, with `timers: {remind: DUE}`
- When: the due timers fire twice
- Then: the first firing queues `loan-watch:l1:a1:0`; the second queues nothing
- Old code: an exact match on -1 never matched a missing field: the timer was stranded for ever
- Also black box: the `library` stack; an instance of section 7 shape without `position` and with a due timer is planted in `app.pm_loan_watch` for a loan that exists. The command of the timer takes effect exactly once, the timer is gone from the record, `halted` is null

**`R6-3.failed-send-keeps-a-queued-command`** (R6-3, unit, core)

- Given: BASE with `outbox: [CHARGE]`; the send of CHARGE fails with a non-transient error, and during the send OVERDUE(13) commits
- When: the dispatch lane counts the failure
- Then: the outbox ids are `["loan-watch:l1:1:0", "loan-watch:l1:13:0"]`, `failures` 1, `position` 13
- Old code: the strike saved the record it had loaded and dropped the new command

**`R6-3.park-and-repair-keep-each-other`** (R6-3, unit, core)

- Given: BASE with `halted` = HALT, in two runs
- When: (1) RENEWED(12) is being parked while `ops retry-instance` lifts the halt between the read and the write of the park; (2) `ops retry-instance` runs while RENEWED(12) is parked between its read and its write
- Then: after both runs, before any drain: `halted` null, `parked` true, the inbox holds `l1:12`
- Old code: (1) the park wrote the halt back, (2) the repair removed `parked` and stranded the event

**`R6-3.drain-keeps-a-late-park`** (R6-3, unit, core)

- Given: BASE with `parked: true` and an empty inbox
- When: a drain finds the inbox empty; before it removes `parked`, RENEWED(2) is parked by another worker; then ticks run
- Then: the event is drained: `position` 2, inbox empty, `parked` absent
- Old code: the drain removed the mark of the new entry, which then waited for ever

**`R6-3.skip-keeps-a-late-park`** (R6-3, unit, core)

- Given: BASE with `halted` = HALT with `event: {id: "2", type: "library.loan.loan-renewed"}`, `stepFailures: 3`, `failingStep: "event:2"`, `parked: true`; the inbox holds only `l1:2` with RENEWED(2)
- When: `ops skip-instance pm_loan_watch_1 l1 2` deletes `l1:2` and finds the inbox empty; before it removes `parked`, HELD(3) is parked by the worker; then ticks run
- Then: after the skip and before any tick: `halted` null, `parked` true, the inbox holds only `l1:3`; after the ticks: `position` 3, inbox empty, `parked` absent, `timers` is `{}`
- Old code: the skip removed the mark of the new entry, which then waited for ever

**`R6-3.step-forgives-only-its-own-count`** (R6-3, unit, core)

- Given: two runs: BASE with `stepFailures: 2`, `failingStep: "timer:remind:a1"`, and BASE with `stepFailures: 1`, `failingStep: "event:2"`
- When: RENEWED(2) is handled and goes through
- Then: `position` 2 in both; the first keeps `stepFailures` 2 and `failingStep` "timer:remind:a1"; the second has neither field
- Old code: a success cleared whatever count was stored, so a failing timer got fresh attempts

**`R6-6.step-throw-counts-on-instance`** (R6-6, unit, core)

- Given: BASE; the step of `loan-renewed` always throws something outside the usual exception type with the text `boom`
- When: RENEWED(2) is handled
- Then: the handler returns normally, so the subscription stays `running`; `stepFailures` 3, `failingStep` "event:2", `halted.attempts` 3, `halted.error` contains `boom`, `halted.event.id` "2"; `position` 1; the inbox holds `l1:2`
- Old code: the throw reached the subscription, which halted for every instance

**`R6-6.send-throw-counts-on-instance`** (R6-6, unit, core)

- Given: BASE with `outbox: [CHARGE]`; every send throws something outside the usual exception type with the text `boom`
- When: the dispatch runs until nothing is sent any more, its pauses passed
- Then: 3 sends; `failures` 3, `halted.attempts` 3, `halted.command.id` "loan-watch:l1:1:0", `halted.error` contains `boom`; CHARGE stays in the outbox; no throw leaves the dispatch
- Old code: the throw escaped the dispatch: nothing was counted and the command went out for ever
- Also black box: the `library` stack; two live instances are planted, one whose first outbox command the write side refuses with a counted error, one with a valid command. The first halts with attempts 3 and its command named in `/health` and `ops status`; the subscription stays `running`; the command of the second is sent

**`R6-6.stop-in-a-step-is-not-counted`** (R6-6, unit, core)

- Given: BASE; the step of `loan-renewed` (and in a second run the send of CHARGE) raises a stop signal, interrupt or cancel
- When: RENEWED(2) is handled; the dispatch runs
- Then: the stop passes to the lane, which treats a stray one as transient; `stepFailures`, `failingStep` and `failures` absent, `halted` null
- Old code: the stop was counted on the instance

**`R6-6.unreadable-error-has-the-fixed-text`** (R6-6, unit, core)

- Given: a thrown value whose reading throws (message, text form or cause), thrown by (1) a subscription handler, (2) the step of `loan-renewed`, (3) the send of CHARGE
- When: each runs until it halts
- Then: each halts with attempts 3 and the error `unreadable error` (a prefix of the generator such as `<command> not sent: ` may stand before it, a type name may not)
- Old code: the count or the halt failed on reading the value, and the lane died

**`R6-6.cause-chain-is-read-32-links-deep`** (R6-6, unit, core)

- Given: two chains of 40 wrapped errors, the thrown error being link 1; every link is a plain non-transient error but one, a refused event store connection, at link 32 in the first chain and at link 33 in the second
- When: both are classified
- Then: the first is transient, the second fatal
- Old code: a shorter limit missed the cause, or the read had no limit

**`V.outbox-id`** (§3 process.outbox_id, vector, core)

- Given: `vectors/outbox-id.json`, read from this folder or a byte-equal copy
- When: the generator's `process.outbox_id` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.pm-commit-guard`** (R6-2, vector, core)

- Given: `vectors/pm-commit-guard.json`, read from this folder or a byte-equal copy
- When: the generator's `process.commit` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`R3-11.timer-step-halts-naming-its-arming`** (R3-11, live, core)

- Given: BASE with `timers: {remind: DUE}`, `nextDue: "2020-01-01T00:00:00.000Z"`; the step of the timer always throws a non-transient error
- When: the engine ticks until the instance halts
- Then: 3 runs; `halted.event` is `{id: "a1", type: "timer:remind"}`, `halted.command` null, `halted.attempts` 3; `failingStep` is `timer:remind:a1`, `stepFailures` 3
- Old code: the halt named no arming, so no `skip-instance` could match it

**`R6-1.step-keeps-the-send-count`** (R6-1, live, core)

- Given: BASE with `outbox: [CHARGE]`; every send of CHARGE fails with a non-transient error
- When: the command is sent once; RENEWED(2) is handled; the dispatch goes on until nothing is sent
- Then: 3 sends in all; `failures` 3; `halted.command` is `{id: "loan-watch:l1:1:0", type: "charge-fine"}`; `position` 2
- Old code: the step wrote the record without `failures`, so the count began again

**`R6-1.steps-are-guarded-on-the-real-store`** (R6-1, live, core)

- Given: in turn: (1) BASE, (2) BASE with `position: 5`, (3) BASE with `halted` = HALT, (4) BASE with `timers: {remind: {armingId: "a9", due: "2020-01-01T00:00:00.000Z"}}`
- When: the commit of a step that was computed from (1) BASE, (2) BASE, (3) BASE and (4) the same record with the arming "a1" runs against the stored record; before (1) another writer pushes CHARGE into the outbox
- Then: (1) is written and the outbox still holds CHARGE; (2), (3) and (4) miss and the stored record is unchanged in every field
- Old code: a step that replaced the whole record passed all four

**`R6-1.rival-first-step-is-kept`** (R6-1, live, core)

- Given: no instance `l1`; OPENED(1) was read by two workers
- When: the first commits its step; the second commits the same step
- Then: one record with `position` 1; its `timers.remind.armingId` is the one of the first worker
- Old code: an upsert without a guard replaced the record and its arming

**`R6-3.failed-step-keeps-a-queued-command`** (R6-3, live, core)

- Given: BASE; the step of `loan-renewed` throws once, and while it runs another writer pushes CHARGE into the outbox
- When: RENEWED(2) is handled
- Then: after the failure `stepFailures` is 1 and the outbox is `[CHARGE]`; in the end `position` is 2, both step fields are absent and the outbox is still `[CHARGE]`
- Old code: the count was written with the record read before the step, and the command was lost

**`R6-3.no-lane-writes-the-whole-record`** (R6-3, live, core)

- Given: BASE with `outbox: [CHARGE]` and an unknown extra field `probe: 1`
- When: in turn: an event step, a timer step, a sent command, a counted send, a counted step, a halt, a second halt with another error, `retry-instance`
- Then: `probe` is 1 after each; CHARGE leaves the outbox once; the second halt changes nothing
- Old code: a lane that replaced the record dropped `probe`

**`R6-3.skip-removes-only-the-named-command`** (R6-3, live, core)

- Given: BASE with the outbox `[CHARGE, X]`, where X is CHARGE with the id `loan-watch:l1:1:1`, and `halted` = HALT with `command: {id: "loan-watch:l1:1:0", type: "charge-fine"}`, `event: null`; another writer pushes Y with the id `loan-watch:l1:2:0` between the read and the write of the repair
- When: `ops skip-instance pm_loan_watch_1 l1 loan-watch:l1:1:0`
- Then: exit 0; the outbox is `[X, Y]`; `halted` null, `failures` absent
- Old code: the repair wrote the outbox it had read and lost Y

**`S7.stored-instance-has-exactly-the-fields`** (§7, blackbox, core)

- Given: the `library` stack
- When: one loan is opened with `remindAt` 2099-01-01 and one with `remindAt` in the past
- Then: the document of the first in `app.pm_loan_watch` has exactly the keys `_id, state, position, retired, retiredAt, timers, nextDue, outbox, halted` with the types of section 7, `timers.remind.due` = `nextDue`, `outbox` = [], `halted` null; the second has no other keys either; neither has `failures`, `stepFailures`, `failingStep` or `parked`
- Old code: a record with fields of its own could not be read by another generator

**`S7.older-record-reads-as-fresh`** (§7, blackbox, core)

- Given: the `library` stack, worker stopped; `app.pm_loan_watch` holds `{_id: <id of an open loan>, state: {id, copyId, readerId}}` and nothing else
- When: the worker starts and the loan is renewed
- Then: the record has every field of section 7, `position` of the renewal and an armed `remind`; nothing halts
- Old code: a missing field was an error, or a missing position passed the event over

**`S7.older-record-without-next-due-fires`** (§7, blackbox, core)

- Given: the `library` stack, worker stopped; the planted record of an open loan has `timers: {remind: {armingId: "a1", due: "2020-01-01T00:00:00.000Z"}}` and no `nextDue`
- When: the worker starts
- Then: within 5 s the loan has exactly one `borrower-reminded` event; `timers.remind` is gone
- Old code: the tick looks for `nextDue` alone and never found the record

**`S7.tick-loads-only-due-instances`** (§7, live, core)

- Given: 500 instances with `nextDue` 2099-01-01 and one whose `remind` is due
- When: one tick runs with a counter on the records the read store returns
- Then: 1 record is loaded and its timer fires
- Old code: the tick read every instance

**`P0006-6.sent-command-is-not-repeated-after-a-crash`** (0006 §6, live, core)

- Given: BASE with `outbox: [CHARGE]`; a `fine-charged` event with the causation id `loan-watch:l1:1:0` is already stored
- When: the dispatch runs
- Then: the outbox is empty; there is still one `fine-charged` event; `failures` absent
- Old code: the command was sent again and charged a second fine

**`P0006-7.timer-fires-once-and-the-instance-retires`** (0006 §7, blackbox, core)

- Given: the `trials` stack
- When: POST /billing/start-trial with `{plan: "pro", paid: true}`
- Then: no `moved-to-free-plan` event in the first 2 s; exactly one after 3 s counted from the time of the event; the instance is `retired: true` with `timers` {} and an empty outbox; no second one comes
- Old code: the delay was counted from the handling, or the timer fired again at the next tick

**`P0006-4.first-deployment-ignores-history`** (0006 §4, blackbox, core)

- Given: the `trials` stack with the worker stopped before its first start; a trial that ended long ago is in the event store
- When: the worker starts for the first time; then a new trial starts
- Then: the old trial gets no instance and no command; the new one gets both
- Old code: the process manager started at the beginning and moved every old account

**`P0006-4.replayed-feed-changes-nothing`** (0006 §4, live, core)

- Given: an instance that went through OPENED(1), OVERDUE(2) and a return at position 3 and is retired
- When: the three events are handled again
- Then: the record is the same in every field; no command is sent
- Old code: the retired instance was started again

**`P0006.absent-field-takes-its-schema-default`** (0006, blackbox, core)

- Given: the `trials` stack (`plan` of `move-to-free-plan` has the default `free`)
- When: a paid trial ends; its process manager sends `{id}` only
- Then: the event `moved-to-free-plan` has `plan` "free"
- Old code: the field was missing in the event

**`S3-process.ticks-do-not-overlap`** (§3 process, unit, core)

- Given: a tick that takes 3 tick intervals
- When: the engine runs for 10 intervals
- Then: never two ticks at once; each due timer fires once
- Old code: two ticks fired one timer

**`S3-process.instances-step-side-by-side`** (§3 process, live, core)

- Given: two instances; the send of the command of the first hangs
- When: an event and a due timer of the second come
- Then: both are done while the first hangs; the feed goes on
- Old code: one hanging send stopped every instance

**`S3-process.resend-waits-its-delay`** (§3 process, live, core)

- Given: BASE with `outbox: [CHARGE]`; every send loses a race; a fake clock or measured times
- When: the dispatch runs for 5 sends
- Then: the pauses are at least 500, 1000, 2000 and 4000 ms; `failures` absent
- Old code: the engine sent the command at every tick

**`S3-process.send-and-step-counts-are-apart`** (§3 process, live, core)

- Given: BASE with `outbox: [CHARGE]`, `failures: 2`; the step of `loan-renewed` fails twice and then works
- When: RENEWED(2) is handled; then CHARGE fails once more
- Then: no halt after the step, `failures` still 2; then the halt on CHARGE with attempts 3
- Old code: one shared count halted the instance on the step

**`S3-process.restart-fires-timers-and-sends-what-is-owed`** (§3 process, blackbox, core)

- Given: the `library` stack, worker stopped; a planted live instance with a due timer and one owed command
- When: the worker starts
- Then: the command takes effect once and the timer fires once, without a new event
- Old code: the engine waited for an event of the instance

**`V.pm-step`** (§3 process, vector, core)

- Given: `vectors/pm-step.json`, read from this folder or a byte-equal copy
- When: the generator's process.on_event and process.on_timer gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a replay was applied twice, a retired instance came back, or a command was lost

**`V.pm-sequence`** (0006 §5, vector, full)

- Given: `vectors/pm-sequence.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's process.on_event and process.on_timer run the 120 sequences, each step on the record of the step before
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a mix of redelivered events, stale firings and restarts that no test named

**`V.pm-sequence-sample`** (0006 §5, vector, core)

- Given: `vectors/pm-sequence.json`, read from this folder or a byte-equal copy, with its `data`
- When: the 24 sequences of `data.sample` run
- Then: as in V.pm-sequence
- Old code: a step lost a command of the step before, or took an old event again

**`V.pm-schedule`** (0006 §5, vector, core)

- Given: `vectors/pm-schedule.json`, read from this folder or a byte-equal copy, with its `data`
- When: the test's own random generator makes the steps of every seed, and process.on_event and process.on_timer run them without the faults
- Then: the steps, the records, the sent and the skipped commands equal `expect`; a file, case or field the test does not know fails it
- Old code: two generators ran different schedules under the same seed

**`P0006-5.faults-of-a-seed-change-nothing`** (0006 §5, live, core)

- Given: an empty read store, the process engine of the `library` example app with loan-watch, and a command receiver in the test that takes effect once per command id
- When: the schedules of the seeds 1 to 20 of `vectors/pm-schedule.json` run with their faults, as "The fault tests" in [vectors/README.md](vectors/README.md) says
- Then: after every step: the `position` of the instance is not lower than before, and it has no halt. At the end: the records equal `expect.records`; every command of `sent` took effect once, under one id and with the same data on every send; no command of `skipped` and no other command took effect. Arming ids are compared by their order of appearance
- Old code: a whole-record write, a position stored apart from the outbox, or a command dropped before its answer lost or repeated an effect

**`P0006-5.faults-of-many-seeds-change-nothing`** (0006 §5, live, full)

- Given: as in P0006-5.faults-of-a-seed-change-nothing
- When: the schedules of the seeds 1 to 200 run with their faults; what `expect` would hold comes from the generator's own pure steps, as in V.pm-schedule
- Then: as in P0006-5.faults-of-a-seed-change-nothing
- Old code: an order of faults that no test named

**`V.timer-due`** (R7-3, vector, core)

- Given: `vectors/timer-due.json`, read from this folder or a byte-equal copy
- When: the generator's function for the due time of an `after` timer gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: 31 January plus one month was 3 March

**`R7-9.waiting-instances-starve-nobody`** (R7-9, live, core)

- Given: a page of instances (as many as one read of the tick takes, at least 100) that each owe a command whose resend is not due yet; behind them one instance with an owed command and one with a timer due in 2020
- When: one tick
- Then: both instances behind the page are served: the command is sent and the timer has fired; nothing is sent for the waiting ones
- Old code: the tick read the same waiting page again and again

**`R7-16.null-date-cancels-the-arming`** (R7-16, live, core)

- Given: BASE with `timers: {remind: DUE}` and `nextDue: "2020-01-01T00:00:00.000Z"`
- When: RENEWED(2) with `remindAt: null` is handled, then one tick
- Then: `position` 2, `timers` is `{}`, `nextDue` null, one warning in the log that names `remind`; the tick queues nothing
- Old code: the old arming stayed and fired

### Proposal 0007 (15 tests)

**`P0007-5.key-value-cannot-leave-the-selector`** (0007 §5, live, core)

- Given: the `users` example app
- When: POST /identity/register-user with the e-mail `a" || true || "@x` twice, and once with `b@x`
- Then: 0007 section 5: a value that cannot be quoted safely is refused and no event is stored for it; no other instance is read or refused; `b@x` answers 200
- Old code: the value was spliced into the store query

**`S3-boundary.one-holder-per-key`** (§3 boundary, blackbox, core)

- Given: the `users` stack
- When: register `a@x`; register `a@x` again; register `b@x`; remove the first; register `a@x`
- Then: 200; 409 `register-user breaks at-most-one-user of one-user-per-email` with `details` `{errorCode: "INVARIANT_VIOLATION", command, boundary, invariant}`; 200; 200; 200
- Old code: two users shared one address, or a freed one stayed taken

**`S3-boundary.racing-writers-one-wins`** (§3 boundary, blackbox, core)

- Given: the `users` stack
- When: 16 registrations of `a@x` at once, 20 times with new addresses
- Then: one 200 each time; the others 409 with INVARIANT_VIOLATION or CONCURRENT_WRITE; one `registered` event per address
- Old code: check and write were two steps

**`S3-boundary.guard-reads-only-its-instance`** (§3 boundary, live, core)

- Given: a checked boundary instance `a@x`; before the append, one at a time: an event of `b@x`, an event of another type with the e-mail `a@x`, an event at or before the checked position, an event of `a@x`
- When: the append runs
- Then: the first three pass, the last one is refused as a lost race; positions are compared as numbers (9 before 10)
- Old code: a write of another user made the append fail, or 9 counted as later than 10

**`S3-boundary.changed-boundary-is-read-again`** (§3 boundary, live, core)

- Given: the `users` example app; a rival registers and removes `a@x` between check and write
- When: POST /identity/register-user with `a@x`
- Then: 200: the boundary is read again and still holds
- Old code: a harmless change was answered as a conflict

**`S3-boundary.three-lost-races-name-the-boundary`** (§3 boundary, live, core)

- Given: the `users` example app; a rival registers and removes `a@x` before each write
- When: POST /identity/register-user with `a@x`
- Then: 409 CONCURRENT_WRITE, message `register-user lost 3 concurrent writes on one-user-per-email`, `details` `{errorCode, command, boundary}`; 3 tries; nothing stored by the command
- Old code: tried without end, or answered as CONCURRENCY_CONFLICT

**`V.boundary-check`** (§3 boundary, vector, core)

- Given: `vectors/boundary-check.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's boundary.plan and boundary.check gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a changed event touched one instance instead of two

**`V.boundary-log`** (0007 §4, vector, full)

- Given: `vectors/boundary-log.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's boundary.plan and boundary.check decide every append of the 625 sequences
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a sequence of taken, moved and freed addresses that no test named

**`V.boundary-log-sample`** (0007 §4, vector, core)

- Given: `vectors/boundary-log.json`, read from this folder or a byte-equal copy, with its `data`
- When: the 48 sequences of `data.sample` run: every pair of neighbours at every place, with the second one stored and refused where both occur
- Then: as in V.boundary-log
- Old code: a refused event counted, or a moved address kept its old one

**`P0007-4.writers-on-different-keys-all-win`** (0007 §4, blackbox, core)

- Given: the `users` stack
- When: 32 registrations of 32 new addresses at once, 5 times
- Then: 32 times 200 each time and no 409
- Old code: a writer lost against a key that was not its own

**`P0007-4.each-of-eight-keys-has-one-winner`** (0007 §4, blackbox, core)

- Given: the `users` stack
- When: 64 registrations at once, 8 for each of 8 new addresses, 5 times
- Then: each time 8 times 200, one per address, and 56 times 409 INVARIANT_VIOLATION; no CONCURRENT_WRITE, because a writer that lost a race reads the winner; one `registered` event per address
- Old code: the loser of a race was not decided again, or two won

**`P0007-4.two-of-eight-renewals-win`** (0007 §4, blackbox, core)

- Given: the `library` stack and one open loan, `remindAt` and `dueAt` in 2099
- When: 8 times `renew-loan` of this loan at once, with dates in 2099; 5 loans one after the other
- Then: each time 2 times 200 and 6 times 409 INVARIANT_VIOLATION, message `renew-loan breaks two-renewals of at-most-two-renewals`; 2 `loan-renewed` events per loan
- Old code: a third renewal was stored, or a writer that could still win gave up

**`P0007-4.one-of-eight-removals-wins`** (0007 §4, blackbox, core)

- Given: the `users` stack and one registered user
- When: 8 times `remove-user` of this user at once; 5 users one after the other
- Then: each time 200 once and 7 times 409 ILLEGAL_TRANSITION, message `remove-user is not allowed while "removed"`; one `removed` event per user
- Old code: the aggregate was not decided again after the lost race

**`P0007-4.freed-address-is-taken-at-most-once`** (0007 §4, blackbox, core)

- Given: the `users` stack and one registered user with a new address
- When: `remove-user` of this user and 8 registrations of its address at once; 5 users one after the other
- Then: the removal is 200; at most one registration is 200, all others are 409 INVARIANT_VIOLATION; the stored `registered` events of the address are one more than the registrations that answered 200; a registration sent afterwards is 200 when none had won, else 409
- Old code: two took the freed address, or the removal lost against a registration that could not be stored

**`P0007-4.races-hold-over-a-hundred-rounds`** (0007 §4, blackbox, full)

- Given: the stacks of the five race tests of 0007 section 4
- When: each of the five races, 100 rounds
- Then: the counts and codes of each test in every round
- Old code: a race that shows once in many rounds

### Proposal 0008 (17 tests)

**`R3-7.query-refusals-name-code-query-and-parameter`** (R3-7, live, core)

- Given: the `directory` example app
- When: GET /listing/find-companies?page=two, then ?district=ML
- Then: both 400 with `error` INVALID_INPUT, a non-empty `message`, and `details` `{errorCode: "INVALID_PARAMETER", query: "find-companies", parameter: "page"}`, then `{errorCode: "UNKNOWN_PARAMETER", query: "find-companies", parameter: "district"}`
- Old code: the code was INVALID_QUERY_PARAMETER for both

**`V.sort-copy`** (§3 query.sort_copy, vector, core)

- Given: `vectors/sort-copy.json`, read from this folder or a byte-equal copy
- When: the generator's `query.sort_copy` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.parse-params`** (R3-7, vector, core)

- Given: `vectors/parse-params.json`, read from this folder or a byte-equal copy
- When: the generator's `query.parse_params` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`P0008-3.query-without-annotations-pages-by-50`** (0008 §3, blackbox, core)

- Given: the `todo` stack with 60 tasks
- When: GET /tasks/list-tasks, then with `?pageSize=200`, `?pageSize=201`, `?page=2`
- Then: 50 items and total 60; 60 items; 400 INVALID_PARAMETER for `pageSize`; 10 items
- Old code: the list had no page, or no upper limit

**`P0008-5.one-row-query-answers-the-envelope`** (0008 §5, blackbox, core)

- Given: the `todo` stack with one task t1
- When: GET /tasks/get-task?id=t1, then `?id=gone`
- Then: 200 `{items: [<the row>], total: 1}`; 200 `{items: [], total: 0}`
- Old code: a bare row or a 404

**`P0008-5.page-beyond-64-bits-is-empty`** (0008 §5, blackbox, core)

- Given: the `directory` stack with 3 companies
- When: GET /listing/find-companies?page=99999999999999999999
- Then: 200 `{items: [], total: 3}`
- Old code: the number overflowed: 400, 500 or a page 1

**`S3-rows.list-is-filtered-and-cut-in-the-store`** (§3 rows, live, core)

- Given: 200 companies in the `directory` example app, 5 with the branch code `X`, and a counter on rows read
- When: GET /listing/find-companies?branch=X; the same with an any-of and an absent parameter; page 2 of the whole list
- Then: the answers equal those of a scan; 5 rows are read for the first, at most one page for the last
- Old code: every request read the collection

**`S3-rows.list-answers-like-a-scan-for-every-combination`** (§3 rows, live, full)

- Given: the rows and queries of `vectors/list.json`
- When: every combination of filter, sort order, page and page size is answered by the app and by a scan
- Then: all are equal
- Old code: a combination nobody wrote by hand

**`S3-rows.page-and-total-are-one-read`** (§3 rows, live, core)

- Given: a list of 5 rows; a row is inserted after each read store call
- When: GET of the list, 20 times
- Then: `total` and `items` fit together every time: with a page size above the total, `total` is the number of items
- Old code: a separate count saw one row more

**`S3-rows.indexes-for-sorts-and-constraints`** (§3 rows, blackbox, core)

- Given: the `search` and the `directory` stack and the `library` stack
- When: the indexes in the read store are read after the boot
- Then: one for every field a constraint compares, one for every sort order (text by its stored sort copy), one for the search words, one for `nextDue` and one for owed commands of every process manager; none beyond the key for a lookup by key
- Old code: a query scanned the collection

**`S3-rows.answers-hold-declared-columns-only`** (§3 rows, blackbox, core)

- Given: the `search` stack with one company
- When: GET of the list, the search and the one-row query
- Then: each row has exactly the columns of the read model; no `_id`, `_position`, sort copy or word list
- Old code: bookkeeping fields went out

**`S3-rows.row-without-position-takes-the-next-event`** (§3 rows, live, core)

- Given: a stored row without `_position`
- When: the next event of the row is handled
- Then: the row is updated and has the `_position` of the event
- Old code: the guard matched no row and the event was lost

**`V.list`** (0008, vector, core)

- Given: `vectors/list.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's query.run gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: an edge of the list had no shared answer

**`V.list-product`** (0008, vector, full)

- Given: `vectors/list-product.json`, read from this folder or a byte-equal copy; `data.rows` are in the read store of the app of `data.models`
- When: every filter is asked with every sort order of `data.orders` and every page of `data.pages`: 3840 requests
- Then: every answer has the total and the ids of the page in order that follow from `expect` and `data`
- Old code: a combination of filter, sort order and page that no test named; an optional field that is absent or null in a row

**`V.list-product-sample`** (0008, vector, core)

- Given: `vectors/list-product.json`, read from this folder or a byte-equal copy; `data.rows` are in the read store of the app of `data.models`
- When: the 64 requests of `data.sample` are asked: every filter at least once, and every pair of sort order and page
- Then: as in V.list-product
- Old code: a change in a comparison, in `and`, `or` and `not`, in sorting or in paging

**`P0008-5.catalog-has-the-parameter-details`** (0008 §5, blackbox, core)

- Given: the `directory` stack
- When: GET /_dev/catalog
- Then: `find-companies` has `sort` with type `string`, not required, default `name` and the enum `name`, `-listedOn`, and `pageSize` with type `integer`, default 15 and maximum 50; `get-company-by-slug` has `slug`, required
- Old code: the console could not offer the sort orders or the largest page

**`R7-17.absent-parameter-skips-the-literal-comparison`** (R7-17, live, core)

- Given: `data.rows` and the model of `vectors/list-product.json`
- When: GET /listing/filter-companies?pageSize=24, then with `size=small`, then with `size=medium`
- Then: 24 items; the rows with `staff` below 50; 400 INVALID_PARAMETER for `size`
- Old code: the comparison with an absent parameter gave no rows

### Proposal 0009 (19 tests)

**`V.words`** (§3 query.words, vector, core)

- Given: `vectors/words.json`, read from this folder or a byte-equal copy
- When: the generator's `query.words` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.stem`** (§3 query.stem, vector, core)

- Given: `vectors/stem.json`, read from this folder or a byte-equal copy
- When: the generator's `query.stem` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.osa-distance`** (§3 query.osa_distance, vector, core)

- Given: `vectors/osa-distance.json`, read from this folder or a byte-equal copy
- When: the generator's `query.osa_distance` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.distance-m`** (§3 query.distance_m, vector, core)

- Given: `vectors/distance-m.json`, read from this folder or a byte-equal copy
- When: the generator's `query.distance_m` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`S3-query.vocabulary-equals-the-words-of-the-rows`** (§3 query, live, core)

- Given: the `search` example app with 3 companies
- When: one is listed again unchanged, one is renamed twice, one is renamed while a planted wrong vocabulary is in the store and the worker restarts
- Then: after each step the vocabulary is exactly the set of words of the stored rows; a search finds the new name and not the old one
- Old code: words of old names stayed and typo matches hit nothing

**`S3-query.vocabulary-holds-under-parallel-renames`** (§3 query, live, full)

- Given: the `search` example app with 40 companies
- When: each is renamed 11 times, all side by side, while searches run
- Then: no search fails; in the end the vocabulary is exactly the set of words of the rows and every row is stored once
- Old code: two lanes wrote the shared vocabulary over each other

**`S3-query.vocabulary-holds-under-random-failures`** (§3 query, live, full)

- Given: a seeded random plan of parallel row writes, lost store answers and retries
- When: 400 seeds run; a failing seed is printed
- Then: after each the vocabulary equals the words of the rows, searches answer by it, and no row is stored twice
- Old code: an order of failures nobody wrote by hand

**`S3-query.vocabulary-is-read-once-per-version`** (§3 query, live, core)

- Given: the `search` example app with a counter on reads of the vocabulary
- When: 5 searches; a rename that changes no word of the set; 2 searches; a rename that adds a word; 2 searches
- Then: 1 read, then 0, then 1; no search asks the store for the distinct words
- Old code: every search read the whole vocabulary

**`S3-query.refused-row-write-changes-no-words`** (§3 query, live, core)

- Given: a row at position 5; an older event at position 3 with the name `Altwort`
- When: the older event is handled again
- Then: the row and the vocabulary are unchanged; `altwort` is not in it
- Old code: the words were written before the guard of the row

**`S3-query.failed-vocabulary-write-is-repeated`** (§3 query, live, core)

- Given: the write of the vocabulary fails once after the row was written
- When: a rename is handled
- Then: after the retry every new word is in the vocabulary and every dropped one is out
- Old code: the retry saw an unchanged row and wrote no words

**`S3-query.narrowed-search-answers-like-a-scan`** (§3 query, live, core)

- Given: the rows of `vectors/search.json`
- When: each request of `data.sample` is answered by the app and by a scan over all whole rows with the same matching and scoring functions, with a counter on rows read whole
- Then: ids, order, scores, matched fields, facets and totals are equal; only the rows of the page are read whole
- Old code: a narrowing in the store lost a match or a facet count

**`S3-query.distance-without-near-reads-nothing`** (§3 query, live, core)

- Given: the `search` example app with a counter on read store calls
- When: GET /listing/find-companies?sort=distance
- Then: 400 INVALID_PARAMETER for `sort`; 0 reads
- Old code: the request was refused after the read

**`S3-query.nearest-page-is-right-on-ties`** (§3 query, live, core)

- Given: 30 rows, of which 10 lie at the same distance in whole meters around the end of page 1 (page size 15)
- When: pages 1 and 2 with `sort=distance`
- Then: together 30 different rows in the order distance, then id
- Old code: the store cut the page by its own distance and a row was shown twice or never

**`V.search`** (0009, vector, full)

- Given: `vectors/search.json`, read from this folder or a byte-equal copy; `data.rows` are in the read store
- When: every case is asked with every sort order in `data.orders` and every page in `data.pages` of its query: 2752 requests
- Then: every answer has the total, the ids of the page in order, the facets, the matched fields and the distances that follow from `expect` and `data`
- Old code: a combination of words, filter, sort order and page that no test named

**`V.search-sample`** (0009, vector, core)

- Given: `vectors/search.json`, read from this folder or a byte-equal copy; `data.rows` are in the read store
- When: the 44 requests of `data.sample` are asked: every word, filter, sort order and page at least once, and every pair of filter and sort order
- Then: as in V.search
- Old code: a change in matching, scoring, sorting or paging

**`V.search-cases`** (0009, vector, core)

- Given: `vectors/search-cases.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's query.run gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: an edge of the search had no shared answer

**`R7-5.row-that-stops-matching-leaves-the-page`** (R7-5, live, core)

- Given: the `search` example app with three companies in ML that match the word of the query; a hook between the scoring and the read of the page
- When: in the hook the second company is renamed so that no field matches any more
- Then: two items and two hits, each hit beside its own item; total 3 and the facets as scored; no field with a leading `_` in the answer
- Old code: the page had a row that did not match, or the hits moved by one

**`R7-5.row-that-left-the-filter-leaves-the-page`** (R7-5, live, core)

- Given: the `search` example app with three companies in ML that match the word of the query; a hook between the scoring and the read of the page
- When: the request has `district=ML`; in the hook the second company moves to SP. Once with a word, once without
- Then: two items each time; total 3 and the facets as scored
- Old code: a row of another district was on the page

**`R7-5.removed-row-leaves-the-page`** (R7-5, live, core)

- Given: the `search` example app with three companies in ML that match the word of the query; a hook between the scoring and the read of the page
- When: in the hook the row of the second company is removed and the third one gets a new description that still matches
- Then: two items and two hits, the third company with its new description; total 3
- Old code: an empty item, or an error

### Proposal 0010 (14 tests)

**`R4-4.cut-off-2xx-retries-one-key-and-halts`** (R4-4, live, core)

- Given: the `external-systems` example app; the mail receiver answers status 201 with the body `{"trunca` and then resets the connection
- When: one company is listed; after the halt `ops skip` passes the event over, the receiver answers 201 `{}`, and a second company is listed
- Then: `handler_send_welcome_mail_1` halts with attempts 3 and an error that says `HTTP 201 did not answer completely`; every request of the first event carries the Idempotency-Key `handler_send_welcome_mail_1:<event id>:0`; afterwards the subscription is `running` and the second event was delivered under one other key
- Old code: the status line alone counted as delivered: no retry, state running

**`R4-4.cut-off-error-answer-counts`** (R4-4, live, core)

- Given: the same app; the receiver answers status 500 with a body that is cut off
- When: one company is listed
- Then: the subscription halts with attempts 3
- Old code: the cut-off body was read as an outage and retried for ever

**`R4-4.no-answer-is-transient`** (R4-4, live, core)

- Given: the same app; the receiver refuses the connection
- When: one company is listed; the receiver comes up (201 `{}`) once the subscription showed `retrying`
- Then: the subscription shows `retrying` with attempts 0, never `halted`; then the mail is delivered and the state is `running`
- Old code: an outage counted and halted the subscription

**`P0010.slow-answer-ends-after-10-seconds`** (0010, unit, core)

- Given: the `external-systems` example app; the receiver answers 201 and then one byte of the body every second, without end
- When: one company is listed
- Then: the attempt ends 10 to 12 s after it began and is a failed attempt (R4-4)
- Old code: a timeout that starts again with every byte never ended the call

**`P0010.answer-after-6-seconds-is-one-call`** (0010, unit, core)

- Given: the `external-systems` example app; the receiver answers 201 after 6 s
- When: one company is listed
- Then: 1 request; `handler_send_welcome_mail_1` is `running`
- Old code: a shorter client timeout sent the mail twice

**`P0010.outbound-call-is-sent-as-wired`** (0010, blackbox, core)

- Given: the `external-systems` stack with the outbound mock
- When: POST /listing/list-company with `{id: "c1", name: "Firma", email: "firma@example.org"}`
- Then: the command answers 200 before the mail goes out; the mock gets the method, path, headers and body of `external-systems/outbound/postbox.yaml` with the values of the event filled in, sent by the worker
- Old code: the command sent the mail itself, or the body left out a mapped field

**`P0010.secrets-are-environment-references`** (0010, blackbox, core)

- Given: the `external-systems` example
- When: the app is generated and its compose file is read
- Then: every variable the wiring names (`PSP_API_KEY`, `PSP_WEBHOOK_SECRET`, the postbox key, `<SYSTEM>_BASE_URL`) is passed as a reference to the environment with an empty default; no file of the app holds a value for a secret
- Old code: a secret was written into the compose file

**`P0010.first-inbound-answer-stays`** (0010, blackbox, core)

- Given: the `external-systems` stack; the inbound route is `idempotent: true`
- When: the same signed body is sent twice; then the stored answer in the call log is compared
- Then: both answers are the same status and body; the call log holds one document for the call; one `settled` event is stored
- Old code: the second call replaced the answer with a refusal of the repeated command

**`P0010.unwired-capability-fails-by-name`** (0010, unit, core)

- Given: an external system with a capability that has neither a call nor a route
- When: the generated code of the capability is called
- Then: it fails with an error that says it is not wired and names system and capability
- Old code: the stub did nothing and looked like a success

**`P0010.inbound-body-maps-to-the-command`** (0010, blackbox, core)

- Given: the `external-systems` stack
- When: the signed body `{"paymentId": "p1", "amount": 200, "colour": "red"}` is posted to the route of `receive-payment-settled`
- Then: 200; the stored `settled` event has `id` "p1" and `amount` 200 and no `colour`
- Old code: the body was passed on as it came

**`V.signature`** (0010, vector, core)

- Given: `vectors/signature.json`, read from this folder or a byte-equal copy
- When: the generator's external.signature_ok gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: the parsed body was signed, or an unset secret let every call in

**`R7-11.unwired-handler-halts`** (R7-11, live, core)

- Given: the `external-systems` example app generated without `external-systems/outbound/postbox.yaml`
- When: one company is listed
- Then: `handler_send_welcome_mail_1` is `halted` with attempts 3 and an error that names `postbox` and the capability; its cursor has not passed the event; `GET /health` answers 200 with `status.subscriptions` HALTED and the subscription in `haltedSubscriptions`
- Old code: the handler passed the event with a warning and the mail was never sent

**`R7-11.inbound-body-that-is-not-json`** (R7-11, blackbox, core)

- Given: the `external-systems` stack
- When: the correctly signed bodies `{"paymentId":` and an empty one are posted to the route of `receive-payment-settled`
- Then: each time 400 with `error` INVALID_INPUT and `details.errorCode` INVALID_BODY; no event is stored
- Old code: the inner code was INVALID_INPUT

**`R7-11.inbound-mutate-answers-the-id`** (R7-11, live, core)

- Given: an inbound route whose command is a mutate, and an existing aggregate `p1`
- When: a signed call that maps to `id` "p1"
- Then: 200 with the body `{"id": "p1"}`, as the command route answers
- Old code: the route answered an empty body

### Proposal 1001 (78 tests)

**`R3-3.fresh-cursor-has-no-position`** (R3-3, live, core)

- Given: an empty event store and a new subscription with start beginning
- When: the subscription is registered, then one event is stored and handled
- Then: before the first save the subscription document has no `position` (absent or null), and loading the cursor gives nothing (never 0 or -1). The first event is handled once, also when its position is 0
- Old code: a cursor of 0 stood for "none", so the first event of an EventSourcingDB (position 0) was passed over

**`R5-2.mongo-bounds-are-set`** (R5-2, unit, core)

- Given: a generated app
- When: its MongoDB client settings are read
- Then: set explicitly: pool size 100, wait for a connection 5 000 ms, connection life time 30 000 ms, connect timeout 10 000 ms, read (socket) timeout 10 000 ms. Where the driver lacks a setting, its nearest bound has the value (for example the idle time for the life time); where it has none, the README of the generator says so and the test asserts the others
- Old code: driver defaults: after a kill, calls waited 120 s on dead connections

**`R6-5.modules-json-names-versions`** (R6-5, unit, core)

- Given: an app generated for each target
- When: its `modules.json` is read
- Then: `generatorVersion` is the version of the generator (its package manifest), `blueprint` is the implemented blueprint version, both `X.Y.z` with the same major and minor
- Old code: both fields were absent

**`P1001-2.store-image-is-pinned`** (1001 §2, blackbox, core, eventsourcingdb only)

- Given: an app generated for the EventSourcingDB target
- When: its compose file is read
- Then: one EventSourcingDB image with an exact version `x.y.z` of at least 1.3.0
- Old code: `latest` changed the store under a running app

**`P1001-2.compose-runs-two-roles-of-one-image`** (1001 §2, blackbox, core)

- Given: a generated app of each target
- When: its compose file is read
- Then: `api` and `worker` run the same image and differ in `APP_ROLE`; both have `restart: unless-stopped`; the worker publishes no port and its healthcheck is `ops status --alive`; the outbound settings reach the worker
- Old code: one role ran both halves, or the worker was never checked

**`P1001-2.postgres-stack-has-no-other-store`** (1001 §2, blackbox, core, postgresql only)

- Given: an app generated for the PostgreSQL target
- When: its compose file is read
- Then: no EventSourcingDB service and no variable for one
- Old code: a left-over service had to be healthy before the app started

**`P1001-2.wrong-role-exits-64`** (1001 §2, blackbox, core)

- Given: a generated app
- When: it starts with `APP_ROLE` unset, empty, `both`
- Then: each exits 64, names the allowed roles `api`, `worker`, `all` and opens no port and no feed
- Old code: an unset role ran everything

**`P1001-2.array-field-is-a-native-list`** (1001 §2, blackbox, core)

- Given: the `directory` stack
- When: a company is listed with `branchCodes: ["A", "B"]`
- Then: the stored event and the row in `app.rm_companies` hold a native list of two texts
- Old code: the list was stored as JSON text

**`P1001-2.row-key-is-the-declared-field`** (1001 §2, unit, core)

- Given: a read model whose key is a field other than the aggregate id, and a projection of two events, one that carries the field and one that has no projection rule
- When: both are handled
- Then: the row has the value of the field as its key; the second event changes nothing and is passed
- Old code: the aggregate id was the key

**`P1001-2.update-takes-the-field-from-the-event`** (1001 §2, blackbox, core)

- Given: the `directory` stack with a company "Alt"
- When: it is renamed to "Neu"
- Then: the row has the name "Neu" and keeps every other column
- Old code: the update wrote the old row back

**`P1001-2.row-keeps-its-newest-position`** (1001 §2, live, core)

- Given: a row of the `directory` example app written by the event at position 5 (`name` "Neu")
- When: the event at position 3 (`name` "Alt") is handled again as an insert, as an update and as a delete
- Then: the row is unchanged, `_position` is 5
- Old code: an older event handled again set the row back

**`P1001-2.api-creates-the-indexes-before-it-serves`** (1001 §2, blackbox, core)

- Given: the `directory` stack with an empty read store and no worker
- When: the api starts
- Then: when `GET /health` first answers, every index of the queries exists in `app.rm_companies`
- Old code: the first requests scanned the collection

**`P1001-2.postgres-feed-waits-for-open-transactions`** (1001 §2, live, core, postgresql only)

- Given: the PostgreSQL target and a subscription that follows the store; 16 writers append 6 events each side by side, one of them holds its transaction open for 1 s after it drew its position
- When: the subscription runs until it is quiet
- Then: all 96 events are handled in position order, none is missing; the cursor is at the head
- Old code: a reader that follows "position greater than cursor" passed over a lower position that was committed later

**`P1001-4.subscriptions-have-the-family-ids`** (1001 §4, blackbox, core)

- Given: the `library` stack
- When: GET /health/subscriptions
- Then: exactly `titles_1`, `catalog_1`, `loans_1`, `fines_1`, `readers_1`, `policy_stock_first_copy_1`, `policy_open_loan_on_check_out_1`, `policy_block_on_fee_1`, `policy_unblock_on_payment_1`, `pm_loan_watch_1`, `handler_send_loan_reminder_1`
- Old code: a generator with names of its own lost every cursor when an operator switched

**`P1001-4.events-have-the-family-wire-format`** (1001 §4, blackbox, core)

- Given: the `todo` stack
- When: a task is added with the header `x-correlation-id: c1`; the event is read from the store
- Then: EventSourcingDB: subject `/task/<id>` under the family scheme, source `https://esdm-extensions.io/todo`, type `todo.task.task-added`, data `{payload, nimbusMeta}` with the correlation id in `nimbusMeta`. PostgreSQL: the same values in the columns of section 4
- Old code: another generator could not read the store

**`P1001-4.postgres-names-are-the-family-names`** (1001 §4, blackbox, core, postgresql only)

- Given: the `todo` stack on PostgreSQL
- When: its schema and its locks during an append are read
- Then: table `eventstore`, advisory locks 4711 (append) and 4712 (schema), notify channel `eventstore`
- Old code: two generators on one store did not see each other

**`P1001-5.generation-is-deterministic`** (1001 §5, unit, core)

- Given: every example model
- When: it is generated twice in two processes
- Then: the same files with the same bytes, `modules.json` included
- Old code: a map without order or a time stamp changed the files

**`P1001-5.model-scenarios-hold`** (1001 §5, unit, core)

- Given: every `feature` of the example models (`orders`, `todo`)
- When: for each scenario the given events are folded and the command is decided
- Then: exactly the expected events with the declared fields, or a refusal where the scenario says so
- Old code: the decide function and the model disagreed

**`P1001-5.golden-answers-match`** (1001 §5, blackbox, core)

- Given: each scenario of `conformance/scenarios` and its golden file
- When: the conformance run of the generator
- Then: exit 0: every step and checkpoint equals the golden file, apart from the entries of the registry
- Old code: a generator answered in a shape of its own

**`P1001-5.modules-json-passes-the-check`** (1001 §5, unit, core)

- Given: `modules.json` of every example app on both targets
- When: `conformance/modules.py` checks it in enforce mode
- Then: exit 0
- Old code: a module or function of the map was missing

**`S3-store.appends-share-transactions`** (§3 store, live, core, postgresql only)

- Given: the PostgreSQL target; 64 appends at once, 8 of them creates of one id and one with a payload the database refuses
- When: all are awaited, with a counter on commits
- Then: at most 32 commits; one of the 8 creates is stored and 7 are refused; the refused payload fails alone; all others are stored; the hash chain holds
- Old code: each append had a transaction of its own, or one refused append failed its batch

**`S3-store.appends-hold-under-load`** (§3 store, live, full, postgresql only)

- Given: the PostgreSQL target; 320 appends at once in the mix of S3-store.appends-share-transactions
- When: all are awaited
- Then: at most 80 commits; the same results per append; the hash chain holds
- Old code: a batch limit or a queue that fails only under load

**`S3-store.real-store-errors-are-classified`** (§3 store, live, core, postgresql only)

- Given: a real PostgreSQL
- When: in turn: a text for an integer column, a null for a required column, a wrong password, a missing database, a missing table, a session ended by the server during a query
- Then: counted, counted, misconfigured, misconfigured, misconfigured, transient
- Old code: a driver wraps the error and the code was not found

**`S3-cursor.renamed-subscription-keeps-its-cursor`** (§3 cursor, live, core)

- Given: the cursor of an older id of a subscription stands at 7
- When: the app boots with the new id; it handles events up to 9; it boots again; in a second run there is no old cursor
- Then: the new id starts at 7; after the second boot it is 9; without an old cursor the declared start counts
- Old code: a renamed policy started at the end and missed events

**`S3-cursor.saved-while-running-and-again-after-a-failure`** (§3 cursor, live, core)

- Given: a subscription on an open feed; the second save of its cursor fails with a lost connection
- When: two bursts of events are handled
- Then: the stored cursor is the last position after each burst, without a stop
- Old code: the cursor was saved on stop only, or a failed save was forgotten

**`S3-cursor.save-never-moves-back`** (§3 cursor, live, core)

- Given: a stored cursor 9
- When: a save of 7 arrives
- Then: the cursor is 9
- Old code: a late save made the subscription handle events again

**`S3-app.health-answers-while-stores-hang`** (§3 app, blackbox, core)

- Given: the `library` stack behind proxies; both stores take connections and never answer
- When: GET /health; GET /health/subscriptions
- Then: both within 3 s: 200 with `eventStore`, `readStore`, `subscriptions`, `processes` ERROR and empty lists; 503 STORE_UNAVAILABLE
- Old code: the reads ran one after the other, or had no deadline

**`S3-app.read-store-probe-needs-the-login`** (§3 app, live, core)

- Given: a MongoDB with access control
- When: the probe runs with the right login, without a login, with a wrong one, and with a login without rights on the database `app`
- Then: it passes; the other three are misconfigured
- Old code: a ping needs no login and passed all four

**`S3-app.health-shows-a-refused-credential`** (§3 app, blackbox, core)

- Given: the running `todo` stack; the api restarts its connections after the password or token of a store was changed, one store at a time
- When: GET /health
- Then: 200 with `eventStore` ERROR, then `readStore` ERROR
- Old code: the health check used a call that needs no credential

**`S3-app.dead-feed-ends-the-worker`** (§3 app, unit, core)

- Given: a worker with two feeds
- When: one feed task ends, (1) with an error, (2) by returning
- Then: the heartbeat file is removed at once, the other tasks stop and the process exits 1
- Old code: the worker stayed alive with one feed less

**`S3-generator.external-lint-refusal-writes-nothing`** (§3 generator, unit, core)

- Given: a model with a `kind` the external `esdm lint` refuses
- When: generate without `--skip-lint`
- Then: exit 1, the text of the lint, no file written
- Old code: an app was generated from a refused model

**`S4.constants-have-their-values`** (§4, unit, core)

- Given: the generated runtime of both targets
- When: its constants are read
- Then: every constant of section 4 that applies to the target has its value
- Old code: a default of a driver or a changed number

**`S4.containers-have-the-family-limits-and-healthchecks`** (§4, blackbox, core)

- Given: a generated app
- When: its compose file is read
- Then: api and worker: 2 cpus, 1 GiB; api healthcheck `GET /health`; every healthcheck: interval 30 s, timeout 5 s, 3 retries, start period 120 s at 1 s; every service `restart: unless-stopped`
- Old code: a container without a limit took the whole host

**`S4.api-healthcheck-needs-200`** (§4, unit, core)

- Given: the healthcheck command of the api container
- When: the api answers 200, 503, and is not there
- Then: 0, not 0, not 0
- Old code: any answer passed

**`S4.read-store-database-is-app`** (§4, blackbox, core)

- Given: a generated app with another name
- When: its compose file and the databases in the read store are read
- Then: `MONGO_DB: app` on both roles and one database `app`
- Old code: an operator looked for the documents in another place

**`S4.silent-eventsourcingdb-ends-the-call`** (§4, live, core, eventsourcingdb only)

- Given: a server that takes connections and never answers in place of EventSourcingDB; in a second run a real one with a quiet feed
- When: load, append, query, head, recent, probe and a feed are called; the quiet feed stays open for 25 s
- Then: each fails as transient after 10 to 12 s; the quiet feed stays open on its heartbeats
- Old code: a connect timeout alone left the call hanging

**`S4.silent-postgres-ends-the-call`** (§4, live, core, postgresql only)

- Given: a proxy that stops passing bytes on in front of PostgreSQL
- When: a feed page, load, head, a boundary read and an append; then the proxy passes bytes again
- Then: the reads fail as transient after 10 to 12 s, the append within 22 s; the next calls work
- Old code: the pool kept the dead connection

**`S4.append-waits-for-the-lock-up-to-20-seconds`** (§4, live, full, postgresql only)

- Given: another session holds the advisory lock 4711 for 13 s, in a second run for 30 s
- When: an append
- Then: it is stored; it fails as transient after 20 to 22 s
- Old code: a shorter limit failed appends behind one slow batch

**`S4.feeds-share-three-connections`** (§4, live, core, postgresql only)

- Given: 11 subscriptions on one worker of the PostgreSQL target
- When: they idle, then an event for each is stored
- Then: every event is handled within 2 s; the worker holds at most its pools and one listener connection
- Old code: a waiting feed held a connection, and the twelfth got none

**`S4.cursor-is-saved-in-bursts`** (§4, live, core)

- Given: 200 events with a handler that does nothing
- When: the subscription runs until it is quiet
- Then: fewer than 50 cursor writes; the last stored cursor is the last position
- Old code: one write per event

**`S4.in-flight-and-window-are-bounded`** (§4, unit, core)

- Given: 40 events on 40 keys whose handlers wait; in a second run event 1 waits and 1200 events of other keys follow
- When: the subscription runs
- Then: 16 handlers at once; in the second run the 1024 events behind the open one are taken in and no more until it ends; then all are handled
- Old code: the memory grew with the backlog

**`S4.eight-instances-send-at-once`** (§4, live, core)

- Given: 24 instances of two process managers with one owed command each; the sends wait
- When: one worker runs
- Then: 8 sends at once in all; in the end each command was sent once
- Old code: a limit per manager, or none

**`S4.timer-fires-when-it-is-due`** (§4, blackbox, core)

- Given: the `trials` stack
- When: a paid trial starts (3 s)
- Then: `moved-to-free-plan` is stored between 3 and 4 s after the time of `trial-started`
- Old code: the timer waited for a long poll

**`S4.memos-are-bounded-and-cleared-whole`** (§4, unit, core)

- Given: the memo of sort copies and the memo of word factors with their limits (50 000 and 200 000, or a smaller limit for the test)
- When: one entry more than the limit is asked for; an old entry is asked for again
- Then: the memo is empty but for the new entry; every answer is the same as without a memo; a pair is measured once while it is in the memo
- Old code: the memo grew for ever

**`S5.postgres-append-is-one-round-trip`** (§5, live, core, postgresql only)

- Given: the PostgreSQL target with a counter on messages to the server
- When: one plain append
- Then: one round trip: lock, insert and notify in the server; the notify comes after the insert
- Old code: five statements held the lock over the network

**`S5.append-wakes-an-idle-feed`** (§5, live, core, postgresql only)

- Given: an idle feed on PostgreSQL (poll 2 s)
- When: an event is stored, 5 times
- Then: it is handled within 1 s each time
- Old code: the feed waited for its poll

**`S5.each-command-is-one-write-request`** (§5, live, core, eventsourcingdb only)

- Given: EventSourcingDB behind a recording proxy; a burst of 5 events a policy reacts to
- When: the policy runs
- Then: 5 write requests with one command each; those of one target in the order of the log
- Old code: a shared request made one refusal fail the others

**`S5.independent-reads-run-together`** (§5, live, core)

- Given: a read store that answers each call after 200 ms
- When: a search with facets
- Then: the request takes less than the sum of its independent reads
- Old code: the reads waited for each other

**`V.model-gates`** (§3 generator, vector, core)

- Given: `vectors/model-gates.json`, read from this folder or a byte-equal copy
- When: the generator's generate gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a broken model was generated, or a right one refused

**`V.lifecycle`** (R7-1, vector, core)

- Given: `vectors/lifecycle.json`, read from this folder or a byte-equal copy
- When: the generator's function for the lifecycle of a command gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a generator did not know the create verb `list`

**`V.store-time`** (R7-4, vector, core)

- Given: `vectors/store-time.json`, read from this folder or a byte-equal copy
- When: the function that reads the time of a stored event gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a time with a short fraction or nine digits was refused, or rounded up

**`V.hash-chain`** (R7-14, vector, core, postgresql only)

- Given: `vectors/hash-chain.json`, read from this folder or a byte-equal copy
- When: the events of all cases are stored in the order of the file into an empty eventstore of a real PostgreSQL, with their ids and times, through the SQL of the store that computes the hash ("The hash chain" in [vectors/README.md](vectors/README.md)); then `ops verify` runs
- Then: `predecessor_hash` and `hash` of every row equal `expect`; `ops verify` prints `{intact: true, brokenAt: null, checked: 12, unchecked: 0}`; a file, case or field the test does not know fails it
- Old code: each generator hashed other fields, so none could verify the store of another

**`R7-1.event-has-the-lifecycle-of-its-command`** (R7-1, unit, core)

- Given: a model with `add-task` (publishes `task-added`), `rename-task` (`task-renamed`) and `delete-task` (`task-deleted`); in a copy, `task-renamed` has the annotation `esdm-extensions.io/lifecycle: delete`
- When: the model is loaded
- Then: create, mutate and delete; in the copy `task-renamed` is delete and `rename-task` is still mutate
- Old code: the annotation on an event was not read

**`R7-1.unknown-lifecycle-is-refused`** (R7-1, unit, core)

- Given: the `todo` example, where `add-task` has the annotation `esdm-extensions.io/lifecycle: explode`
- When: generate
- Then: exit 1 with a message that names `add-task` or the file, and `explode`; nothing is written
- Old code: the annotation was ignored

**`R7-1.rows-follow-anchor-and-delete`** (R7-1, unit, core)

- Given: the `users` example and a second read model `removals` that lists only `removed`
- When: `registered` and then `removed` of user `u1` are handled
- Then: after the first: `users` has the row `u1`, `removals` none. After the second: `users` has none, `removals` has the row `u1`
- Old code: the delete event removed a row from the read model it should have inserted into

**`R7-2.default-source-is-the-domain`** (R7-2, unit, core)

- Given: the `directory` example, without a setting for the source
- When: one company is listed
- Then: the stored event has `source` "https://esdm-extensions.io/directory"
- Old code: one generator used the name of the app

**`R7-6.deleted-row-stays-deleted`** (R7-6, live, core)

- Given: the `users` example app; `registered` (position 1) and `removed` (position 2) of `u1` are handled
- When: `registered` at position 1 is handled again; then `removed` again
- Then: no row `u1` after either; what is kept of the row is its id and the position 2, without its email
- Old code: the redelivered insert brought the row back

**`R7-6.newer-insert-writes-again`** (R7-6, live, core)

- Given: the state after R7-6.deleted-row-stays-deleted
- When: a `registered` event of `u1` at position 3 is handled, then the one at position 1 again
- Then: the row `u1` has the data of position 3 after both
- Old code: the memory of the delete blocked the id for ever

**`R7-7.older-rows-are-upgraded-at-boot`** (R7-7, live, core)

- Given: the read store of the `search` example app with 3 companies, put back to an older release: every field with a leading `_` but `_id` and `_position` is taken from the rows, and the indexes and the vocabulary are dropped
- When: the app boots; a search for a word of each company and a list with `sort=name` run; the app boots again, with a counter on writes
- Then: the rows, the indexes and the vocabulary are equal to those before the step back, and so are the answers; the second boot writes nothing to rows and vocabulary
- Old code: old rows were missing from search and sort

**`R7-10.first-accepted-command-has-its-reactions`** (R7-10, blackbox, core)

- Given: the `trials` stack with empty stores; the start of the worker is delayed by 10 s
- When: from the start on, POST /billing/start-trial with `{plan: "pro", paid: true}` every 200 ms until one answers 200
- Then: after the first 200, `trial-started` is followed by one `moved-to-free-plan` of the same account within 30 s. No command before it was stored
- Old code: the reactions started at the end of the log, behind the first event

**`R7-10.old-heartbeat-is-removed-before-the-probe`** (R7-10, live, core)

- Given: a heartbeat file that is 1 s old, left by an earlier worker; the event store does not answer
- When: a worker starts; while it waits for its stores, `ops status --alive` runs
- Then: the file is gone before the first probe ends; exit 1
- Old code: an old beat spoke for a worker that was not up

**`R7-12.app-starts-after-healthy-stores`** (R7-12, unit, core)

- Given: the compose file of a generated app of each target
- When: it is read as YAML
- Then: every store has a healthcheck; `api` and `worker` depend on every store with `condition: service_healthy`
- Old code: the app started against a store that was not up

**`R7-12.postgresql-is-healthy-on-tcp`** (R7-12, unit, core, postgresql only)

- Given: the compose file of a generated PostgreSQL app
- When: it is read as YAML
- Then: the healthcheck of the event store is `pg_isready` with `-h 127.0.0.1` (or another TCP host), not the socket
- Old code: the check passed on the server of the first start, which then went away

**`R7-12.store-data-is-on-named-volumes`** (R7-12, unit, core)

- Given: the compose file of a generated app of each target
- When: it is read as YAML
- Then: the data directory of every store is on a volume that the top level `volumes` names; EventSourcingDB runs with a data directory on it, not a temporary one
- Old code: a restart lost the events

**`R7-12.one-token-for-store-app-and-healthcheck`** (R7-12, unit, core, eventsourcingdb only)

- Given: the compose file of a generated EventSourcingDB app
- When: it is read as YAML
- Then: the API token of the store, of its healthcheck, of `api` and of `worker` is the same and has at least 32 characters
- Old code: the healthcheck passed with a token the app did not have

**`R7-13.targets-json-has-three-keys`** (R7-13, unit, core)

- Given: the generator
- When: `targets --json`
- Then: exit 0; a JSON list with one object per registered target, each with exactly `name`, `description` and `slug`, all texts that are not empty; every `name` is accepted by `generate --target`
- Old code: a target was missing, or the keys differed

**`R7-14.intact-chain-verifies`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: `ops verify`; then on an empty store
- Then: exit 0 and exactly `{"intact": true, "brokenAt": null, "checked": 8, "unchecked": 0}`; then exit 0 with `checked` 0. Row 1 has 64 zeros as `predecessor_hash`, every other row the hash of the row before, and all have `hash_version` 1
- Old code: there was no way to verify the store

**`R7-14.changed-field-names-its-event`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: in a fresh copy each time, row 4 gets another `subject`, `type`, `source`, correlation, causation, data, time (1 microsecond later), `hash` or `predecessor_hash` by SQL, then `ops verify`. Correlation and causation are set to null
- Then: each time exit 1 and `{"intact": false, "brokenAt": "4", "checked": 8, "unchecked": 0}`
- Old code: the formula left out the field

**`R7-14.removed-row-names-the-next`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: in a fresh copy each time, row 4, then row 1 is deleted by SQL, then `ops verify`
- Then: exit 1, `checked` 7; `brokenAt` "5", then "2"
- Old code: a gap in the ids passed for a refused append

**`R7-14.swapped-rows-name-the-lower-id`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: the ids 4 and 5 are swapped by SQL, then `ops verify`
- Then: exit 1, `brokenAt` "4"
- Old code: the order was not part of the chain

**`R7-14.reset-version-names-its-row`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: in a fresh copy each time, `hash_version` of row 4 is set to null, then to 2, then `ops verify`
- Then: exit 1, `brokenAt` "4", `checked` 8, `unchecked` 0
- Old code: a changed row passed as an older one

**`R7-14.limits-are-as-stated`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: in a fresh copy each time, row 8 is deleted; `hash_version` of the rows 1 to 3 is set to null; then `ops verify`
- Then: exit 0 both times: `checked` 7, `unchecked` 0; `checked` 5, `unchecked` 3
- Old code: the limits of the chain were not known

**`R7-14.refused-append-leaves-the-chain-intact`** (R7-14, live, core, postgresql only)

- Given: a PostgreSQL event store with 8 events, stored through the app, ids 1 to 8, each with a correlation and a causation
- When: an append that breaks its precondition, then one that is stored; `ops verify`
- Then: the refused one stored nothing; exit 0 with `checked` 9, also when the ids have a gap
- Old code: the next event linked to a row that was never stored

**`R7-14.parallel-appends-stay-intact`** (R7-14, live, core, postgresql only)

- Given: an empty PostgreSQL event store and two app processes
- When: 16 writers store 25 events each, every fifth one against a precondition that fails; `ops verify`
- Then: exit 0, `checked` 320, `unchecked` 0
- Old code: two events linked to the same predecessor

**`R7-14.older-store-boots-appends-and-verifies`** (R7-14, live, core, postgresql only)

- Given: an event table of the release before, with 3 events: once without the hash columns, once with the hashes of an older formula
- When: the app boots, stores 2 events and boots again; `ops verify`
- Then: exit 0, `checked` 2, `unchecked` 3; the first 3 rows have null as `hash_version` and are otherwise unchanged; the fourth row links to 64 zeros where row 3 has no hash, and to the hash of row 3 where it has one
- Old code: the boot failed, or sealed old rows as if they had been checked

**`R7-14.verify-without-a-store-exits-3`** (R7-14, live, core, postgresql only)

- Given: an app whose PostgreSQL does not answer
- When: `ops verify`
- Then: exit 3 with STORE_UNAVAILABLE
- Old code: an outage looked like a broken chain

**`R7-14.verify-is-a-usage-error-on-eventsourcingdb`** (R7-14, unit, core, eventsourcingdb only)

- Given: an EventSourcingDB app
- When: `ops verify`
- Then: exit 64, the usage on stderr, nothing on stdout
- Old code: the command answered for a chain it does not keep

**`R7-14.changed-event-is-found-on-a-running-stack`** (R7-14, blackbox, core, postgresql only)

- Given: the `library` stack after 20 commands
- When: `ops verify` in the worker container; the data of one event in the middle is changed by SQL; `ops verify` again
- Then: 0 and `intact` true with `checked` equal to the number of rows; then 1 and `brokenAt` is the id of the changed event as a text
- Old code: the check worked only inside the test of the generator

### Proposal 1002 (136 tests)

**`R3-1.unsafe-create-id-never-reaches-the-store`** (R3-1, unit, core)

- Given: the `external-systems` example app, a counter on event store calls
- When: POST /listing/list-company with `{id, name: "Firma", email: "firma@example.org"}` for the ids `a.1`, `a~1`, `..`, `a:1` and then `A-b_9`
- Then: the first four answer 400 with `details.errorCode` INVALID_ID and make 0 event store calls; `A-b_9` answers 200 with `id` = `A-b_9`
- Old code: a dot or tilde passed the check: EventSourcingDB refused the subject and the caller got 500, PostgreSQL stored it (200)

**`R3-1.unsafe-mutate-id-is-an-unknown-subject`** (R3-1, live, core)

- Given: the `orders` example app
- When: POST /orders/pay-order with `{id: "a.1", paidAmount: 5}`
- Then: 409 with `details.errorCode` ILLEGAL_TRANSITION, no event stored
- Old code: the id was sent to the store, whose "subject is malformed" became a 500

**`R3-4.live-index-conflict-is-misconfigured`** (R3-4, live, core)

- Given: a MongoDB 7 collection with the index `{a: 1}` named `by_a`
- When: create `{b: 1}` named `by_a`; create `{a: 1}` named `a_again`
- Then: the first fails with code 86, the second with code 85; both classify as misconfigured
- Old code: a classifier without 85 or 86 called it fatal and the boot looped instead of exit 78

**`R3-4.index-conflict-code-68-is-misconfigured`** (R3-4, unit, core)

- Given: a MongoDB server error with code 68
- When: it is classified
- Then: misconfigured
- Old code: a classifier without 68 called it fatal

**`R3-5.spans-are-the-contract`** (R3-5, live, core)

- Given: the `directory` example app with an in-memory span exporter
- When: POST /listing/list-company twice with a valid body (200, 200), once with `name: 7` (400), once with the body `not json` (400); GET /listing/find-companies?page=two and ?district=ML (400, 400)
- Then: span names are exactly `HTTP POST /listing/list-company`, `HTTP GET /listing/find-companies`, `router.route` and `<store>.writeEvents` (`eventsourcingdb` or `postgresql`). 4 POST spans, kind SERVER, status ERROR only for the two 400, with `http.method`, `url.path`, `http.target`, `correlation_id`, `http.status_code`. 5 `router.route` spans, kind INTERNAL (3 `commandRouter` with destination `directory.company.list-company`, 2 `queryRouter` with `directory.listing.find-companies`), with `messaging.system` = `nimbusRouter`, `messaging.operation` = `route`, `correlation_id`. 2 store spans, kind CLIENT, `db.system` = the store, `db.operation` = `writeEvents`
- Old code: there was no store span on PostgreSQL

**`R3-5.metrics-are-the-contract`** (R3-5, live, core)

- Given: the calls of R3-5.spans-are-the-contract with an in-memory metric exporter
- When: the metrics are flushed
- Then: exactly five names: `router_messages_routed_total` (commandRouter success 2, commandRouter error 1, queryRouter error 2, labels `router_name`, `message_type`, `status`), `router_routing_duration_seconds` (unit `s`, labels `router_name`, `message_type`), `<store>_operation_total` (`operation` = writeEvents, `status` = success: 2), `<store>_operation_duration_seconds` (`s`, label `operation`), `<store>_event_size_bytes` (`By`, no labels, 2 records)
- Old code: the store metrics were missing on PostgreSQL

**`R3-5.failed-append-is-an-error-span`** (R3-5, live, core)

- Given: two creates of the same id in the `external-systems` example app
- When: the second append fails its precondition (409 SUBJECT_NOT_PRISTINE)
- Then: the second `<store>.writeEvents` span has status ERROR and `<store>_operation_total` counts `status` = error 1
- Old code: a lost race left the store span without an error, or without a span

**`R3-6.refused-field-is-a-router-error`** (R3-6, live, core)

- Given: the `directory` example app with in-memory exporters
- When: POST /listing/list-company with a valid body except `name: 7`
- Then: 400 INVALID_INPUT; one `router.route` span with status ERROR; `router_messages_routed_total` with `router_name` = commandRouter, `status` = error is 1
- Old code: the HTTP layer refused the field before the router: no router span, no count

**`R3-6.not-json-never-reaches-the-router`** (R3-6, live, core)

- Given: the `directory` example app with in-memory exporters
- When: POST /listing/list-company with the body `not json`
- Then: 400 with `details.errorCode` INVALID_BODY; one HTTP span with status ERROR; no `router.route` span and no routed message counted
- Old code: a body that did not parse was counted as a routed command

**`R3-8.minted-ids-are-uuidv7`** (R3-8, live, core)

- Given: the `directory` example app (its create takes no id from the caller)
- When: two creates, at least 5 ms apart
- Then: both ids match `^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`, and the second sorts after the first as text
- Old code: a ULID or a UUIDv4 was minted

**`R3-8.reaction-create-keeps-uuidv5`** (R3-8, unit, core)

- Given: the `library` example app
- When: the policy `stock-first-copy` handles the event `title-cataloged` with id "41" twice
- Then: one copy exists; its id is the UUIDv5 of `policy_stock_first_copy_1:41:0` (suite `minted-id-v5`, case `policy`)
- Old code: a UUIDv7 for a reaction mints a second copy when the event is handled again

**`R3-9.probe-knows-the-store-by-its-token-answer`** (R3-9, unit, core, eventsourcingdb only)

- Given: a stand-in HTTP server for `POST /api/v1/verify-api-token`
- When: it answers in turn: (1) 200 `ok` without a `Server` header; (2) 200 `{"type":"something.else"}` with `Server: EventSourcingDB/1.3.0`; (3) 200 `{"specversion":"1.0","type":"io.eventsourcingdb.api.api-token-verified","data":{}}` without the header; (4) 401; (5) the headers of a 200 and then nothing
- Then: (1) misconfigured, (2) misconfigured, (3) passes, (4) misconfigured, (5) transient after STALL_MS; no call goes to `/api/v1/ping`
- Old code: the probe went by the `Server` header: (3) was refused and (2) passed

**`R3-9.answers-are-classified-by-status-and-body`** (R3-9, unit, core, eventsourcingdb only)

- Given: a stand-in HTTP server for the append call
- When: it answers in turn 409 `state conflict: precondition failed`, 409 `schema conflict: data does not match`, 401, 429, 503 with and 503 without the `Server` header, 400
- Then: conflict (a lost race, transient), refused (fatal), misconfigured, unreachable (transient), unreachable, unreachable, refused
- Old code: a 503 of a proxy without the header was a configuration error

**`R3-9.probe-passes-on-the-real-store`** (R3-9, live, core, eventsourcingdb only)

- Given: a running EventSourcingDB 1.3.0
- When: the probe runs with the right token, then with `not-the-token`
- Then: it passes, then it is misconfigured
- Old code: a probe on a deprecated or unauthenticated call passed with a wrong token

**`R4-1.insufficient-privilege-is-misconfigured`** (R4-1, live, core, postgresql only)

- Given: a PostgreSQL login role without any grant
- When: it reads from and inserts into `eventstore`
- Then: both fail with SQLSTATE 42501 and classify as misconfigured
- Old code: 42501 was fatal, without the configuration error

**`R4-1.insufficient-privilege-at-boot-exits-78`** (R4-1, live, core, postgresql only)

- Given: an existing event store schema and a login role without any grant on it
- When: the app boots with that role
- Then: the process exits 78 and the log names the event store
- Old code: the app crashed with another code and restarted for ever

**`R4-1.lost-privilege-halts-the-feed-at-three`** (R4-1, live, core, postgresql only)

- Given: FEED3, read by a PostgreSQL login role of its own that owns nothing and has SELECT on `eventstore`; the subscription is `running` with the cursor at 3
- When: SELECT on `eventstore` is revoked from the role and the feed reads again until it stops trying; then SELECT is granted again, a fourth event is stored and `ops retry rows_1` runs
- Then: `halted` with attempts 3 and the event `{id: "3", type: "read-after"}`, the error names the refused permission, the cursor is still at 3; after the retry `running`, the fourth event is handled once
- Old code: the refused read was taken for an outage and retried for ever

**`R4-2.wrong-typed-id-on-a-create-is-invalid-id`** (R4-2, live, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with `name: "Firma"`, `email: "f@example.org"` and the id `7`, `true`, `{"x":1}`, `null`
- Then: each answers 400 with `details.errorCode` INVALID_ID; no event is stored
- Old code: the input schema answered INVALID_INPUT, and a null id was minted

**`R4-2.absent-required-id-names-its-field`** (R4-2, live, core)

- Given: the `external-systems` example app (its create requires the id)
- When: POST /listing/list-company with `{name: "Firma", email: "f@example.org"}`
- Then: 400 with `details.errorCode` INVALID_INPUT and an issue with the path `["data", "id"]`; no event is stored
- Old code: an absent id was minted although the model requires it

**`R4-2.absent-optional-id-is-minted`** (R4-2, live, core)

- Given: the `external-systems` example model with `id` taken out of `required` of the command `list-company` (still a declared property)
- When: POST /listing/list-company with `{name: "Firma", email: "f@example.org"}`, then the same with `id: null`
- Then: 200 with a UUIDv7 `id`; then 400 INVALID_ID
- Old code: a present null went down the mint path

**`R4-2.wrong-typed-id-on-a-mutate-is-an-unknown-subject`** (R4-2, live, core)

- Given: the `orders` example app
- When: POST /orders/pay-order with `paidAmount: 5` and the id `7`, `null`, absent, and `gone-1` (no events)
- Then: 409 ILLEGAL_TRANSITION, 409 ILLEGAL_TRANSITION, 400 INVALID_INPUT, 409 ILLEGAL_TRANSITION (`details.errorCode`)
- Old code: a number or null answered INVALID_INPUT

**`R4-3.invalid-id-message-names-the-alphabet`** (R4-3, unit, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with the id `a.1`
- Then: 400 and `message` is exactly "The id may only hold ASCII letters, digits, underscore and hyphen"
- Old code: the text still named `.` and `~`

**`R4-5.empty-or-non-json-body-is-invalid-body`** (R4-5, live, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with an empty body, then with `firm(`
- Then: both 400 with `error` INVALID_INPUT and `details.errorCode` INVALID_BODY, without `details.issues`; no event is stored
- Old code: an empty body was read as `{}` or answered 500

**`R4-5.field-issues-name-their-path`** (R4-5, live, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with (1) `{id: "m-1", email: "f@example.org"}`, (2) `{}`, (3) `{id: "w-1", name: 7, email: "f@example.org"}`
- Then: each 400 with `error` and `details.errorCode` INVALID_INPUT; the paths of `details.issues` in order are (1) `[["data","name"]]`, (2) `[["data","id"],["data","name"],["data","email"]]`, (3) `[["data","name"]]`; no event is stored
- Old code: a missing field was filled with a default, or the answer named no path

**`R4-6.correlation-header-order`** (R4-6, unit, core)

- Given: any example app with one command route
- When: requests with (1) `x-correlation-id: a`, `x-request-id: b`, `request-id: c`, (2) the last two, (3) only `request-id: c`, (4) none
- Then: the answer header `x-correlation-id` is `a`, `b`, `c`, and for (4) a ULID (`^[0-9A-HJKMNP-TV-Z]{26}$`)
- Old code: a generator read one header only, or minted another kind of id

**`R4-6.http-command-events-keep-the-correlation`** (R4-6, live, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with a valid body and the header `x-correlation-id: corr-1`
- Then: the stored event has the correlation id `corr-1`
- Old code: the event got an id of its own

**`R4-6.reaction-command-carries-its-own-id`** (R4-6, unit, core)

- Given: the `library` example app and a recording command router
- When: the policy `stock-first-copy` handles `title-cataloged` with id "41"; the process manager sends CHARGE
- Then: the correlation ids of the two commands are `policy_stock_first_copy_1:41:0` and `loan-watch:l1:1:0`
- Old code: the command carried the correlation id of the event, or a new random one

**`R4-6.webhook-command-carries-the-request-correlation`** (R4-6, live, core)

- Given: the `external-systems` example app
- When: a correctly signed webhook call with the header `x-correlation-id: hook-1`
- Then: the event of the command it emits has the correlation id `hook-1`
- Old code: the emitted command got a new id

**`R5-1.sent-command-is-pulled-alone`** (R5-1, live, core)

- Given: BASE with `position: 10`, `outbox: [CHARGE]`; while CHARGE is being sent, another writer sets `position: 25` and `timers.overdue: {armingId: "a9", due: "2099-02-01T00:00:00.000Z"}` and pushes the command with the id `loan-watch:l1:25:0`
- When: the dispatch lane finishes CHARGE
- Then: CHARGE is gone from the outbox and `loan-watch:l1:25:0` is in it or was sent once; `position` 25; `timers.overdue.armingId` "a9"; CHARGE was sent once
- Old code: the old whole-record write of the dispatch lane dropped the timer and the new command

**`R5-1.sent-command-clears-only-its-count`** (R5-1, unit, core)

- Given: BASE with `outbox: [CHARGE, {id: "loan-watch:l1:1:1", ...}]`, `failures: 2`
- When: CHARGE is accepted
- Then: one update pulls CHARGE and removes `failures`; the outbox holds `loan-watch:l1:1:1` alone
- Old code: the pull and the count were two writes, or the count of the sent command stayed for the next one

**`R5-1.kills-under-load-lose-and-repeat-nothing`** (R5-1, blackbox, core)

- Given: the `library` stack under load (titles and check-outs that are overdue at once)
- When: all app containers are killed 8 times and started again
- Then: once idle: one first copy per title, one loan per check-out, one overdue mark and one fine per loan; no halt
- Old code: the clobbered instance lost an overdue timer or sent a command twice

**`R5-3.subscription-count-survives-a-status-outage`** (R5-3, live, core)

- Given: a subscription whose handler always throws a non-transient error; the first write of its failure count fails with a lost read store connection
- When: its event is handled
- Then: the subscription halts with attempts 3, and the handler ran exactly 3 times
- Old code: the failed count write was read as a transient failure of the event: 4 runs, 3 counted

**`R5-3.step-count-survives-a-store-outage`** (R5-3, unit, core)

- Given: BASE; the step of `loan-renewed` always throws a non-transient error; the first write of `stepFailures` fails with a lost read store connection
- When: RENEWED(2) is handled
- Then: the instance halts with `stepFailures` 3 and `halted.attempts` 3, and the step ran exactly 3 times
- Old code: the lost count write sent the event back to the lane: 4 runs, 3 counted

**`R6-4.any-throw-halts-at-three`** (R6-4, unit, core)

- Given: FEED3; the handler throws on event 2 something outside the usual exception type (Java an Error, Rust a panic, Python a BaseException that is no stop, TypeScript a rejection with a plain string, PHP an Error)
- When: the subscription runs
- Then: the handler ran 3 times on event 2; state `halted`, attempts 3, event id "2"; the saved cursor is 1
- Old code: the lane died with its event open: the cursor froze and the state stayed running

**`R6-4.stray-interrupt-is-transient`** (R6-4, unit, core)

- Given: FEED3; on event 2 the handler is interrupted or cancelled three times by something other than the shutdown of the app, then works
- When: the subscription runs
- Then: events 1, 2, 3 are handled; 4 runs of event 2; cursor 3; state `running`, attempts 0
- Old code: the interrupt counted, or the lane returned without closing its event

**`R6-7.feed-transport-failure-is-transient`** (R6-7, unit, core)

- Given: FEED3 against a stand-in store (EventSourcingDB) or a proxy (PostgreSQL)
- When: the feed request is dropped before its answer is complete; then the body breaks off twice after one whole event; then the store works
- Then: events 1, 2, 3 are handled; the state showed `retrying` and ends `running`; attempts was 0 the whole time; cursor 3
- Old code: the failures counted against the read cursor and halted the subscription, or the feed stayed retrying
- Also black box: the `todo` stack with a proxy before the event store that cuts the feed on the request and inside the answer, more than 3 times. No subscription is ever `halted`; afterwards all are `running` with attempts 0 and the read side holds every event

**`R6-7.tls-peer-close-is-transient`** (R6-7, unit, core)

- Given: the plan of R6-7.feed-transport-failure-is-transient over TLS with a trusted certificate
- When: the same
- Then: the same
- Old code: a close under TLS was read as a TLS failure and counted

**`R6-7.feed-protocol-violation-counts`** (R6-7, unit, core, eventsourcingdb only)

- Given: FEED3; in two runs (1) the store answers `NOT HTTP AT ALL`, (2) the store has a certificate the client does not trust
- When: the subscription runs
- Then: both halt with attempts 3 and no event handled
- Old code: a violation was retried for ever as an outage

**`R6-7.unreadable-cause-is-fatal`** (R6-7, unit, core)

- Given: an error whose cause is a refused connection and whose next cause throws when it is read
- When: it is classified
- Then: fatal, with the text `unreadable error`
- Old code: the readable transport link alone made it transient

**`V.safe-id`** (R3-1, vector, core)

- Given: `vectors/safe-id.json`, read from this folder or a byte-equal copy
- When: the generator's `write.assert_safe_id` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.minted-id-v5`** (§3 write.minted_id, vector, core)

- Given: `vectors/minted-id-v5.json`, read from this folder or a byte-equal copy
- When: the generator's `write.minted_id` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.causation-id`** (§3 reaction.causation_id, vector, core)

- Given: `vectors/causation-id.json`, read from this folder or a byte-equal copy
- When: the generator's `reaction.causation_id` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`V.delay`** (§3 failure.delay, vector, core)

- Given: `vectors/delay.json`, read from this folder or a byte-equal copy
- When: the generator's `failure.delay` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`R3-1.reaction-to-a-malformed-id-is-final`** (R3-1, live, core)

- Given: the `library` example app; a stored event `library.fine.fine-charged` with id "e1" whose `readerId` is `a.1`
- When: the policy `block-on-fee` handles it
- Then: one send; the policy passes the event, its subscription is `running` with attempts 0 and the cursor is past it; no event is stored
- Old code: the "subject is malformed" answer of the store counted and halted the policy

**`R3-1.other-store-errors-stay-errors`** (R3-1, unit, core, eventsourcingdb only)

- Given: a stand-in EventSourcingDB
- When: a mutate with the id `x1` while the store answers its read in turn with 400 `invalid event type`, 500, and a closed connection
- Then: 500 INTERNAL_SERVER_ERROR, 503 STORE_UNAVAILABLE, 503 STORE_UNAVAILABLE; never 409 ILLEGAL_TRANSITION
- Old code: every refused read was taken for an unknown id

**`R3-4.index-conflict-at-boot-exits-78`** (R3-4, blackbox, core)

- Given: the `directory` stack, stopped; in the read store the index the app creates for the `name` sort exists under the same name with the key `{zzz: 1}`
- When: the stack starts
- Then: api and worker exit 78; the log holds `configuration error` and names the read store; no command is taken
- Old code: the boot looped for ever on a conflict no retry fixes

**`R3-9.ping-is-never-called`** (R3-9, unit, core, eventsourcingdb only)

- Given: a stand-in EventSourcingDB that records every path
- When: the app boots and answers one `GET /health`
- Then: no request goes to `/api/v1/ping`
- Old code: the probe used the deprecated call

**`R6-4.own-stop-ends-the-lane`** (R6-4, unit, core)

- Given: FEED3; event 2 is being handled when the app stops, and its handler swallows the stop signal
- When: the app shuts down; then it starts again
- Then: the subscription ends without a retry or a count; after the start events 2 and 3 are handled
- Old code: the stop was read as a stray interrupt and retried, so the shutdown hung

**`R6-4.escaped-failure-closes-its-event`** (R6-4, unit, core)

- Given: FEED3; on event 2 the failure rule itself throws (the halt cannot be built)
- When: the subscription runs
- Then: event 2 is closed as halted; the runner stops at it and does not wait for ever; the cursor is 1
- Old code: the lane died, its event stayed open and the cursor froze while the state said `running`

**`R3-5.no-endpoint-no-telemetry`** (R3-5, unit, core)

- Given: a generated app without `OTEL_EXPORTER_OTLP_ENDPOINT`
- When: it boots and answers one request
- Then: no exporter is registered and no connection to an OTLP port is tried
- Old code: the app exported to a default address

**`P1002-1.transient-is-retried-for-ever`** (1002 §1, unit, core)

- Given: FEED3 and a fake clock; on event 2 the handler throws a transient failure 10 times, then works
- When: the subscription runs
- Then: 11 runs of event 2 with the pauses 500, 1000, 2000, 4000, 8000, 16000 and then 30000 ms; afterwards `running`, attempts 0, no stored count
- Old code: the outage counted, or the pause grew without end

**`P1002-2.third-failure-halts`** (1002 §2, blackbox, core)

- Given: the `todo` stack with a planted `task-added` event whose payload breaks its schema, followed by a good one of another task
- When: the worker handles the feed
- Then: `tasks_1` is `halted` with `attempts` 3, the id and type of the planted event and its error; the cursor is before it; the good task has no row; the log has one critical line that names `ops retry tasks_1` or `ops skip tasks_1`
- Old code: the event was passed over, or tried for ever

**`P1002-2.lane-key-runs-under-the-rule`** (1002 §2, unit, core)

- Given: a subscription whose key function throws for event 2 of FEED3
- When: the subscription runs
- Then: `halted` at event 2 with attempts 3; the cursor is 1; event 2 was never handled
- Old code: the throw ended the feed without a status

**`P1002-2.outages-between-neither-count-nor-clear`** (1002 §2, unit, core)

- Given: FEED3; on event 2 the handler fails in the order real, outage, real, outage, outage, real
- When: the subscription runs
- Then: `halted` with attempts 3 after 6 runs
- Old code: an outage counted (halt at the third run) or cleared the count (no halt)

**`P1002-2.halt-stops-one-subscription`** (1002 §2, blackbox, core)

- Given: the stack of P1002-2.third-failure-halts
- When: a third task is added
- Then: `deleted_tasks_1` is `running` and its cursor moves on
- Old code: one halt stopped the worker

**`P1002-2.third-failed-send-halts-the-instance`** (1002 §2, live, core)

- Given: BASE with `outbox: [CHARGE, X]` (X is CHARGE with the id `loan-watch:l1:1:1`) and a second instance `l2` with one command of its own; the sends of CHARGE fail in the order real, outage, real, real
- When: the dispatch runs until nothing is sent
- Then: 4 sends of CHARGE; `failures` 3; `halted` names CHARGE with attempts 3; the outbox is still `[CHARGE, X]`, X was never sent; the command of `l2` was sent; one critical log line
- Old code: the halt dropped the command or stopped the other instance

**`P1002-3.health-bodies-have-the-exact-shape`** (1002 §3, blackbox, core)

- Given: the `library` stack; first healthy, then with one planted halted instance and one halted subscription
- When: GET /health and GET /health/subscriptions
- Then: `status` has exactly `httpApi, eventStore, readStore, subscriptions, processes`, OK or HALTED; `haltedSubscriptions`, `haltedProcesses` and `degraded` are lists with the entry shapes of 1002 section 3; a healthy app lists none. The answer is 200 in both cases
- Old code: a monitor could not read two generators the same way

**`P1002-3.health-lists-100-halted-instances`** (1002 §3, blackbox, core)

- Given: the `library` stack; 101 halted instances `h000` to `h100` of section 7 shape in `app.pm_loan_watch`
- When: GET /health; `ops status`
- Then: /health lists `h000` to `h099`; `ops status` lists all 101 and exits 1
- Old code: the answer grew without limit, or the list had no fixed order

**`P1002-3.retrying-over-5-minutes-is-degraded`** (1002 §3, blackbox, core)

- Given: the `todo` stack with a status document of `tasks_1` in state `retrying` since 6 minutes; in a second run since 1 minute; the worker is stopped
- When: GET /health; `ops status`
- Then: first `subscriptions` DEGRADED, `degraded` lists `{id, since, error}`, exit 1; second OK, exit 0
- Old code: an outage of hours looked healthy

**`P1002-3.unreadable-status-is-error`** (1002 §3, unit, core)

- Given: a generated app whose read store refuses the read of the statuses
- When: GET /health
- Then: 200 with `subscriptions` and `processes` ERROR
- Old code: an unread status was shown as OK

**`P1002-3.halt-wins-over-a-retry`** (1002 §3, unit, core)

- Given: a subscription with event 2 halted
- When: a slower lane reports event 1 as retrying, then as passed; a late write of an older `retrying` status arrives
- Then: the stored state stays `halted` at event 2 with its error and attempts
- Old code: the later write hid the halt

**`P1002-4.second-create-is-not-pristine`** (1002 §4, blackbox, core)

- Given: the `external-systems` stack
- When: 8 creates at once with `{id: "c1", name: "Firma", email: "f@example.org"}`
- Then: one 200; seven 409 with the message `Subject <subject of c1> already has events` and `details` `{errorCode: "SUBJECT_NOT_PRISTINE"}`; one event stored
- Old code: a second create changed the subject or was retried

**`P1002-5.appends-carry-their-precondition`** (1002 §5, live, core)

- Given: a subject with two events, loaded by a mutate before the second one was stored; an empty subject
- When: the mutate appends; a create appends on the first subject; an append with two preconditions, the second one broken
- Then: all three fail as a lost race that names the broken precondition, and store nothing
- Old code: the append went through on an old version

**`P1002-5.lost-race-decides-again`** (1002 §5, live, core)

- Given: the `orders` example app with one paid order; between the read and the write of `ship-order` a rival ships it
- When: POST /orders/ship-order
- Then: 409 ILLEGAL_TRANSITION `ship-order is not allowed while "shipped"`; one `order-shipped` event
- Old code: the old decision was written, or the race was answered as a conflict

**`P1002-5.three-lost-races-answer-conflict`** (1002 §5, live, core)

- Given: the `library` example app; a rival writes to the copy before each write of the command
- When: POST /circulation/withdraw-copy
- Then: 409 CONCURRENCY_CONFLICT with the message `withdraw-copy lost 3 concurrent writes` and `details` `{errorCode, command}`; 3 tries with pauses of at least 5 and 10 ms; nothing stored
- Old code: the command was tried without end or failed at the first race

**`P1002-5.racing-check-outs-one-wins`** (1002 §5, blackbox, core)

- Given: the `library` stack with one available copy
- When: 16 `check-out-copy` for it at once
- Then: one 200 and one `copy-checked-out` event; the others answer 409 with ILLEGAL_TRANSITION or CONCURRENCY_CONFLICT
- Old code: two readers got one copy

**`P1002-6.domain-refusal-is-final`** (1002 §6, blackbox, core)

- Given: the `library` stack; a reader who is already blocked
- When: a second fine is charged, so `block-on-fee` sends a command the state machine refuses; in further unit runs the refusal is GUARD_VIOLATION and INVARIANT_VIOLATION
- Then: one send; the policy passes the event; `running` with attempts 0; no second `reader-blocked`
- Old code: the refusal counted and halted the policy

**`P1002-6.other-refusal-counts`** (1002 §6, live, core)

- Given: BASE with `outbox: [CHARGE]`; every send answers in turn with INVALID_ID, INVALID_INPUT, SUBJECT_NOT_PRISTINE (one run each)
- When: the dispatch runs until nothing is sent
- Then: 3 sends in each run; the instance is halted on CHARGE with attempts 3
- Old code: the command was dropped as if it were done

**`P1002-6.lost-race-of-a-reaction-is-retried`** (1002 §6, live, core)

- Given: BASE with `outbox: [CHARGE]`, and the policy `block-on-fee` with one event; the first 5 sends answer CONCURRENCY_CONFLICT, then CONCURRENT_WRITE once, then 200
- When: both run
- Then: 7 sends each, one effect; nothing is counted, nothing halts
- Old code: a lost race was taken for a refusal and the command was lost

**`P1002-6.infrastructure-failure-reaches-the-rule`** (1002 §6, unit, core)

- Given: the policy `block-on-fee`; its command fails first with an unreachable store, then works
- When: one `fine-charged` event is handled
- Then: the subscription shows `retrying` with attempts 0, then the command is sent once and it is `running`
- Old code: the policy swallowed the failure and the reader was never blocked

**`P1002-6.waiting-command-holds-back-the-next`** (1002 §6, live, core)

- Given: BASE with `outbox: [CHARGE, X]` (X is CHARGE with the id `loan-watch:l1:1:1`); the first two sends of CHARGE fail on an outage
- When: the dispatch runs until the outbox is empty
- Then: the order of the sends is CHARGE, CHARGE, CHARGE, X
- Old code: X was sent while CHARGE waited

**`P1002-6.outbox-waits-for-the-store`** (1002 §6, blackbox, core)

- Given: the `trials` stack; the event store is stopped just before a trial ends
- When: the event store starts again
- Then: the instance kept its command in the outbox, it is sent once, `moved-to-free-plan` is stored once and nothing halted
- Old code: the command was dropped or counted

**`P1002-7.policy-without-read-models-has-a-cursor`** (1002 §7, unit, core)

- Given: a model with a policy and no read model
- When: the app is generated and runs one event
- Then: the policy is listed as a subscription, has a stored cursor and starts at the end
- Old code: without a projection there was no read store and no cursor

**`P1002-7.unhandled-event-moves-the-cursor`** (1002 §7, live, core)

- Given: a subscription for the type `test.row.a`; the store holds test.row.a, test.row.b, test.row.b
- When: the subscription runs until it is quiet
- Then: one event is handled; the cursor is the position of the last test.row.b; attempts 0; test.row.b is not decoded, its payload may be broken
- Old code: the cursor stayed behind and every start read the rest again

**`P1002-7.restart-resumes-from-the-cursor`** (1002 §7, blackbox, core)

- Given: the `todo` stack with 5 tasks handled; the row of task 1 is deleted by hand
- When: the worker restarts and a sixth task is added
- Then: the sixth has a row, the first has none
- Old code: the projection started from the beginning or from its newest row

**`P1002-8.mutate-on-an-unknown-id-is-refused`** (1002 §8, blackbox, core)

- Given: the `todo` stack, and the `users` stack (`remove-user`, an aggregate behind a boundary)
- When: POST /tasks/rename-task with `{id: "gone", title: "x"}`, POST /identity/remove-user with `{id: "gone"}`
- Then: 409 ILLEGAL_TRANSITION, message `<command> is not allowed while "undefined"`; nothing stored
- Old code: a mutate created the subject, or answered 404 or 500

**`P1002-9.keys-run-side-by-side-one-key-in-order`** (1002 §9, unit, core)

- Given: 20 events on 4 subjects, 5 each; the first event of subject 1 takes 500 ms, all others 0
- When: the subscription runs
- Then: the 15 events of the other subjects end before the first of subject 1 ends; within each subject the order is the order of the log; the saved cursor stays before the slow event until it ends
- Old code: one slow event held back every key

**`P1002-9.policy-lane-is-the-target`** (1002 §9, unit, core)

- Given: the policy `block-on-fee` and the fines f1 (reader r1), f2 (r1), f3 (r2); the command for f1 waits until it is let go
- When: the three events are handled
- Then: the command for f3 is sent while f1 waits; the one for f2 only after f1
- Old code: two commands for one reader raced

**`P1002-9.minting-policy-lane-is-the-source`** (1002 §9, unit, core)

- Given: the policy `stock-first-copy`, whose command creates a new copy; events of the titles t1, t1, t2; the first waits until it is let go
- When: the three events are handled
- Then: the event of t2 is handled while the first waits; the second of t1 only after the first
- Old code: all creates shared one lane

**`P1002-9.halt-stops-its-key`** (1002 §9, unit, core)

- Given: the events 1 (subject a), 2 (a), 3 (a); event 2 always fails
- When: the subscription halts; the cause is fixed; `ops retry`
- Then: event 3 is not handled before the repair; afterwards 2 and 3 are handled in this order
- Old code: a later event of the same row was applied first

**`P1002-9.older-events-of-other-keys-finish`** (1002 §9, unit, core)

- Given: event 1 (subject a) takes 300 ms, event 2 (subject b) always fails
- When: the subscription halts at event 2
- Then: event 1 is handled; the saved cursor is 1
- Old code: the halt cut off the older event, or the cursor stayed at 0

**`P1002-9.repair-while-another-lane-writes`** (1002 §9, unit, core)

- Given: event 1 (subject a) is in its write when event 2 (subject b) halts
- When: `ops retry` comes before event 1 is done; then event 3 is stored
- Then: the subscription goes on, events 1, 2, 3 are handled, 1 exactly once
- Old code: the runner waited for a lane that had ended

**`P1002-10.feed-outage-shows-retrying`** (1002 §10, blackbox, core)

- Given: the `todo` stack; the event store is stopped
- When: GET /health/subscriptions; then the store starts and a task is added
- Then: every subscription is `retrying` with `attempts` 0 and the event `{id: <cursor or "start">, type: "read-after"}`; `/health` answers 200; afterwards all are `running` and the task has a row
- Old code: the outage counted and halted every feed

**`P1002-10.three-real-read-failures-halt`** (1002 §10, live, core)

- Given: a feed whose read is refused with an error that is no outage
- When: the subscription runs
- Then: `halted` with attempts 3 and the event `{id: <cursor or "start">, type: "read-after"}`
- Old code: the feed was read for ever and nobody saw it

**`P1002-10.quiet-feed-shows-running-again`** (1002 §10, blackbox, core)

- Given: the `todo` stack with empty stores; the worker starts while the event store is down
- When: the event store comes up; no event is stored
- Then: within 15 s every subscription is `running`
- Old code: without a new event the state stayed `retrying` for ever

**`P1002-10.broken-stream-hands-over-what-came-before`** (1002 §10, unit, core, eventsourcingdb only)

- Given: a stand-in EventSourcingDB that sends the events 1 and 2 and then (1) resets the connection, (2) in a second run ends the next request with 401
- When: the subscription runs
- Then: 1 and 2 are handled in both runs and the cursor is 2; then (1) `retrying` with attempts 0, (2) `halted` at the third 401
- Old code: the events before the break were thrown away

**`P1002-11.wrong-settings-exit-78`** (1002 §11, blackbox, core)

- Given: the `todo` stack
- When: api and worker start with, one at a time: a wrong store password or token, a host name that does not resolve, a database that does not exist (PostgreSQL), a wrong read store password
- Then: each exits 78 and logs `configuration error: eventStore: ...` or `configuration error: readStore: ...`; no secret is in the log; with the right settings the app runs
- Old code: the app waited for ever for a store it can never reach

**`P1002-11.clashing-schema-object-exits-78`** (1002 §11, blackbox, core, postgresql only)

- Given: the PostgreSQL database holds another table with an index of a name the event store schema creates; in a second run a table `eventstore` with other columns
- When: the app starts
- Then: exit 78 and the log names the event store
- Old code: the app ran on a log without its index

**`P1002-11.postgres-schema-is-made-twice`** (1002 §11, blackbox, core, postgresql only)

- Given: the `todo` stack on PostgreSQL with one task
- When: api and worker restart
- Then: both run, the task is still there, no log line of an error
- Old code: the second boot failed on the objects of the first

**`P1002-11.other-boot-failures-are-retried`** (1002 §11, blackbox, core)

- Given: the `todo` stack with both stores stopped
- When: the app starts; after 10 s the stores start
- Then: the app does not exit; it becomes healthy and takes commands
- Old code: an outage at boot ended the app

**`P1002-11.configuration-error-after-boot-halts`** (1002 §11, blackbox, core)

- Given: the running `todo` stack; the password or token of the event store is changed and open connections are closed
- When: GET /health/subscriptions after 30 s
- Then: every subscription is `halted` with attempts 3, the event type `read-after` and an error that names the refused login; the state does not go back to `running`
- Old code: a refused login looked like an outage

**`P1002-12.count-survives-a-restart`** (1002 §12, blackbox, core)

- Given: the `todo` stack; an event that always fails; its status document says 2 failures of this event
- When: the worker starts
- Then: one more run and the subscription is `halted` with attempts 3
- Old code: a count in memory gave the event three new tries with every restart

**`P1002-12.passed-earlier-step-keeps-the-count`** (1002 §12, unit, core)

- Given: the event 2 of FEED3 has one stored failure; its key step fails once and then passes; its handler always fails
- When: the subscription runs
- Then: `halted` with attempts 3 after one run of the handler
- Old code: the passed key step cleared the count

**`P1002-12.halt-survives-a-restart`** (1002 §12, blackbox, core)

- Given: the halted `tasks_1` of P1002-2.third-failure-halts
- When: the worker restarts; `ops skip tasks_1 <another id>`; `ops skip tasks_1 <the halted id>`
- Then: the same halt entry after the restart and no new run of the event; exit 1 WRONG_EVENT; exit 0, the next event gets its row, the skip is logged at critical level
- Old code: the restart lifted the halt

**`P1002-12.send-count-survives-a-restart`** (1002 §12, live, core)

- Given: BASE with `outbox: [CHARGE]`, `failures: 2`; every send fails for real
- When: the worker starts, runs until it is quiet, and starts again
- Then: 1 send in all; `halted` on CHARGE with attempts 3
- Old code: every restart gave the command three new sends

**`P1002-12.halted-instance-parks-in-order`** (1002 §12, blackbox, core)

- Given: the `library` stack; a planted halted instance of an open loan
- When: the loan is renewed twice; an event of another loan is stored; `ops retry-instance pm_loan_watch_1 <id>`
- Then: before the repair both events are in `app.pm_loan_watch_inbox` with their positions, `position` is unchanged, the other loan goes on; afterwards both are applied in order, the inbox is empty and `parked` is absent or false
- Old code: events of a halted instance were lost, or stopped the feed

**`P1002-13.ops-prints-json-and-exit-codes`** (1002 §13, blackbox, core)

- Given: the `library` stack
- When: `ops status`; `ops retry titles_1` (not halted); `ops retry nope_1`; `ops retry-instance nope l1`; `ops retry-instance pm_loan_watch_1 nope`; `ops` without arguments; `ops fly`
- Then: 0; 1 NOT_HALTED; 2 UNKNOWN_SUBSCRIPTION; 2 UNKNOWN_PROCESS; 2 UNKNOWN_INSTANCE; 64; 64. Each of the first five prints one JSON document on stdout; the usage errors print nothing on stdout and the usage on stderr
- Old code: a script could not tell a refusal from a typing error

**`P1002-13.ops-without-a-store-exits-3`** (1002 §13, blackbox, core)

- Given: the `todo` stack; the read store is stopped; in a second run its password is wrong
- When: `ops status`
- Then: exit 3 with STORE_UNAVAILABLE; exit 3 with MISCONFIGURED
- Old code: an unread status gave exit 0

**`P1002-13.alive-reads-the-heartbeat`** (1002 §13, unit, core)

- Given: a worker heartbeat that is 1 s old, 31 s old, absent
- When: `ops status --alive`
- Then: 0, 1, 1; a halted subscription does not change the first
- Old code: a halt made the container unhealthy and restarted it

**`P1002-13.repair-resumes-without-a-new-event`** (1002 §13, blackbox, core)

- Given: a halted subscription on a quiet feed whose cause is fixed
- When: `ops retry <id>`
- Then: within 10 s its event is handled and it is `running`, without a restart and without a new event
- Old code: the repair waited for the next event

**`P1002-13.repaired-burst-applies-each-once`** (1002 §13, blackbox, core)

- Given: the `todo` stack; the write of the fifth row of a burst of 40 fails until it is fixed
- When: the burst is stored; the subscription halts; the cause is fixed; `ops retry`
- Then: 40 rows, each as its one event made it
- Old code: events handled past the halt were applied twice or not at all

**`P1002-13.skip-instance-drops-only-the-named-one`** (1002 §13, blackbox, core)

- Given: the `library` stack; a planted instance with two owed commands, halted on the first
- When: `ops skip-instance pm_loan_watch_1 <id> wrong`; then with the id of the halted command; a second time
- Then: 1 WRONG_EVENT and nothing changed; 0, the first command is gone and the second is sent; 1 NOT_HALTED
- Old code: the skip emptied the outbox

**`P1002-13.retry-instance-applies-its-inbox`** (1002 §13, blackbox, core)

- Given: a planted halted instance with one owed command the write side now accepts and one parked event
- When: `ops retry-instance pm_loan_watch_1 <id>` twice
- Then: 0 and 1; the command takes effect once, the parked event is applied, the inbox is empty
- Old code: the parked events waited for the next event

**`P1002-14.schema-conflict-of-a-reaction-counts`** (1002 §14, live, core, eventsourcingdb only)

- Given: EventSourcingDB with a registered schema for `library.fine.fine-charged` that the command of the app breaks
- When: the process manager sends CHARGE; the policy `stock-first-copy` sends a command whose event has a schema it breaks
- Then: 3 sends each; the instance, and the subscription of the policy, are halted with attempts 3; the error names the schema
- Old code: the 409 was read as a lost race and sent for ever

**`P1002-14.schema-conflict-is-not-a-lost-race`** (1002 §14, live, core, eventsourcingdb only)

- Given: the store of P1002-14.schema-conflict-of-a-reaction-counts
- When: a caller sends the command over HTTP
- Then: one append; 500 INTERNAL_SERVER_ERROR; never 409
- Old code: the command was decided again three times and answered as a conflict

**`P1002-15.undecodable-event-halts-and-skip-passes-it`** (1002 §15, blackbox, core)

- Given: the stack of P1002-2.third-failure-halts
- When: `ops skip tasks_1 <id of the planted event>`
- Then: before: no row of the planted event and an error that names the field; afterwards: still no row of it, the good task has its row, `running`
- Old code: the event was coerced or passed over in silence

**`P1002-16.answered-error-halts-at-three`** (1002 §16, blackbox, core)

- Given: the `external-systems` stack; the receiver answers 500 (429 in a second run)
- When: one company is listed; after the halt the receiver answers 201 and `ops retry handler_send_welcome_mail_1` runs
- Then: `halted` with attempts 3 after 6 requests (2 rounds each), all with one Idempotency-Key; then one more request with the same key and `running`
- Old code: the answer was retried for ever, or each request had a key of its own

**`P1002-16.unanswered-call-is-retried-uncounted`** (1002 §16, blackbox, core)

- Given: the `external-systems` stack; the receiver takes the connection and never answers
- When: one company is listed; after 30 s the receiver answers 201
- Then: `retrying` with attempts 0 while it is silent; then delivered and `running`
- Old code: a silent system halted the handler

**`P1002-16.idempotency-key-is-handler-event-index`** (1002 §16, blackbox, core)

- Given: the `external-systems` stack
- When: one company is listed; the event has the id e
- Then: the request has the header `Idempotency-Key: handler_send_welcome_mail_1:<e>:0`; a repeated request has the same one
- Old code: a random key made the receiver send two mails

**`P1002-16.killed-call-repeats-its-key`** (1002 §16, blackbox, core)

- Given: the `external-systems` stack; the receiver holds its answer back
- When: the worker is killed during the call and starts again
- Then: the receiver sees the call again with the same Idempotency-Key; afterwards `running`, no third call
- Old code: the call was lost, or repeated under a new key

**`P1002-16.at-most-once-follows-the-rule`** (1002 §16, unit, core)

- Given: a handler declared `at-most-once` whose call is answered 500
- When: its event is handled
- Then: the same halt at attempts 3 as for every other handler
- Old code: the handler passed over the failure

**`S1-failure.kinds-and-states-are-the-family-names`** (§1 failure, unit, core)

- Given: the generated runtime
- When: its failure kinds and its stored subscription states are read
- Then: transient, refusal, fatal; running, retrying, halted
- Old code: a stored state of another generator could not be read

**`S2-errors.unexpected-error-is-the-fixed-500`** (§2 errors, live, core)

- Given: an example app with a route that throws an error with the text `secret-text`
- When: it is called
- Then: 500 and exactly `{"error":"INTERNAL_SERVER_ERROR","message":"Internal server error","details":{"errorCode":"INTERNAL_SERVER_ERROR"}}`; the log has one critical line with `secret-text`
- Old code: a page of the framework or the text of the error went out

**`S2-errors.store-outage-answers-503`** (§2 errors, blackbox, core)

- Given: the `todo` stack; the event store is stopped, in a second run the read store
- When: POST /tasks/add-task; GET /tasks/list-tasks
- Then: 503 with `error` SERVICE_UNAVAILABLE and `details.errorCode` STORE_UNAVAILABLE as JSON
- Old code: a 500, or no answer

**`S2-errors.webhook-refusals-have-their-codes`** (§2 errors, blackbox, core)

- Given: the `external-systems` stack
- When: the inbound route gets (1) a body without a signature that is not JSON, (2) a wrong signature, (3) a signed body `firm(`
- Then: (1) and (2) 401 UNAUTHORIZED, (3) 400 with `error` INVALID_INPUT in the envelope of section 2; nothing is stored
- Old code: the body was read before the signature was checked

**`S3-write.event-that-breaks-its-schema-is-not-stored`** (§3 write, live, core)

- Given: the `directory` example app
- When: from inside the app the event `listed` with `branchCodes: ["CT-1", 7]` is appended; over HTTP the same value is sent
- Then: INVALID_INPUT with `details.errorCode` SCHEMA_MISMATCH that names `branchCodes[1]`; over HTTP 400; nothing is stored
- Old code: the writer stored an event its own reader refuses

**`S3-registry.status-names-the-oldest-stuck-event`** (§3 registry, unit, core)

- Given: the events 1 and 2 on two keys both fail on an outage; 2 passes first, then 1
- When: the status is read after each change
- Then: event 1, event 1 (2 has passed), then `running`; when both halt, the halt names event 1
- Old code: the status named the last failure and said `running` while event 1 was stuck

**`S3-registry.halt-and-skip-log-critical`** (§3 registry, unit, core)

- Given: an event that halts its subscription
- When: the halt; `ops skip`
- Then: one critical log line each, with the id of the subscription and of the event
- Old code: the log said nothing an alarm can watch

**`S3-registry.one-outage-writes-one-status`** (§3 registry, unit, core)

- Given: an event that fails on an outage 10 times and then passes, with a counter on status writes
- When: the subscription runs; later a second outage comes
- Then: one write of `retrying` and one of `running` per outage
- Old code: a write per retry loaded the store that was just coming back

**`S3-registry.first-pass-clears-an-older-count`** (§3 registry, live, core)

- Given: event 2 of FEED3 has 2 stored failures; after the restart it passes at once
- When: the subscription runs; event 2 is handled again and fails once
- Then: no halt; the stored count is 1
- Old code: the old count stayed and the next failure halted

**`S3-registry.retry-clears-every-count`** (§3 registry, live, core)

- Given: a halted subscription; two other events have a stored count of 2
- When: `ops retry`; both events fail once more
- Then: no halt by them; their counts are 1
- Old code: only the halted event was cleared

**`S3-registry.retrying-left-by-a-stopped-worker-ends`** (§3 registry, live, core)

- Given: the status of a subscription is `retrying`, its worker is gone and its feed is quiet
- When: the worker starts
- Then: `running` without a new event
- Old code: the state stayed `retrying` until the next event

**`S3-registry.event-id-with-special-characters-counts`** (§3 registry, live, core)

- Given: an event with the id `a.b$c%d`, which fails twice and then passes
- When: it is handled
- Then: attempts 1, then 2, then no count is left in the status document
- Old code: the id was used as a field path of the read store

**`S3-reaction.repeated-reaction-has-one-effect`** (§3 reaction, live, core)

- Given: the `library` example app
- When: the policy `stock-first-copy` handles one event three times, two of them at once; the policy `block-on-fee` handles one event twice, the second time after an unblock
- Then: one `copy-added` with the UUIDv5 of `policy_stock_first_copy_1:<event id>:0`; one `reader-blocked` caused by the event, the reader stays unblocked; each repeated command answers as done
- Old code: an event handled again after a crash had a second effect

**`S3-reaction.events-store-their-causation`** (§3 reaction, live, core)

- Given: the `library` example app
- When: a policy and a process manager send one command each
- Then: the stored events carry the causation ids `policy_<name>_1:<event id>:0` and `loan-watch:<instance>:<position or arming>:<index>` in both stores
- Old code: without it a repeated reaction could not be found

**`S3-reaction.causation-cannot-come-from-http`** (§3 reaction, blackbox, core)

- Given: the `library` stack
- When: POST /members/register-reader with the header and body fields a reaction uses for its causation id, after a reaction ran in the same process
- Then: 200; the event has no causation id; the fields of the body are not taken as metadata
- Old code: a caller could make the app believe its command was done

**`R5-3.send-count-survives-a-store-outage`** (R5-3, unit, core)

- Given: BASE with `outbox: [CHARGE]`; every send fails with a non-transient error; the first write of `failures` fails with a lost read store connection
- When: the dispatch runs until nothing is sent
- Then: 3 sends; `failures` 3 and `halted.attempts` 3
- Old code: the lost count write sent the command a fourth time

**`V.classify`** (§3 failure.classify, vector, core)

- Given: `vectors/classify.json`, read from this folder or a byte-equal copy
- When: the generator's failure.classify gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a list of class names or a substring decided, so a new driver shape fell through

**`V.check-payload`** (§3 write.check_payload, vector, core)

- Given: `vectors/check-payload.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's write.check_payload gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a value was coerced, or the check stopped at the first level

**`V.window`** (§3 subscription, vector, core)

- Given: `vectors/window.json`, read from this folder or a byte-equal copy
- When: the generator's subscription window gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: the cursor passed an event that was still open

**`V.error-envelope`** (§2 errors, vector, core)

- Given: `vectors/error-envelope.json`, read from this folder or a byte-equal copy
- When: the generator's errors.to_http gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a message or a detail differed between generators

**`R7-4.nul-in-a-text-is-invalid-input`** (R7-4, blackbox, core)

- Given: the `directory` stack
- When: a `list-company` whose `name` has the character U+0000 in the middle; then one with it inside a text of `branchCodes`
- Then: each time 400 with `error` INVALID_INPUT and `details.errorCode` INVALID_INPUT, the same on both targets; no event is stored; the worker stays healthy
- Old code: PostgreSQL refused the text and the caller got a 500

**`R7-4.whole-number-has-no-fraction`** (R7-4, blackbox, core)

- Given: the `library` stack and one open loan
- When: POST /fines/charge-fine whose raw body has `"amount":250.0`
- Then: 200; the raw text of `/_dev/events` and of the list of fines has the amount as `250`, not `250.0`; the same on both targets
- Old code: PostgreSQL gave back 250.0

**`R7-8.halted-read-is-retried-never-skipped`** (R7-8, live, core)

- Given: a subscription with the cursor 5 that is halted on a read after its cursor: its event has the type `read-after`
- When: `ops skip <subscription> <id shown>`; then `ops retry <subscription>` once the store answers again
- Then: the skip: 1 WRONG_EVENT, and the halt and the cursor are unchanged. The retry: 0, then `running`, and every stored event is handled once
- Old code: a skip moved the cursor past events that were never read

**`R7-8.halt-text-names-the-root-cause`** (R7-8, live, core)

- Given: a handler that fails with an error "event store refused" whose cause is "schema conflict: amount is missing"
- When: its event is handled until the subscription halts
- Then: the stored `error` and the one on `/health` contain both texts
- Old code: the halt named only the outer error

**`R7-8.undeclared-subscription-is-not-listed`** (R7-8, live, core)

- Given: a stored status `old_rows_1` with the state `halted` that the app does not declare; every declared subscription runs, one of them without a stored status
- When: GET /health and `ops status`
- Then: neither names `old_rows_1`; every declared subscription is listed as `running`; `haltedSubscriptions` is empty; `ops status` exits 0
- Old code: a subscription that was removed from the model made the app unhealthy for ever

### C4: the conformance runner (7 tests)

**`C4-3.override-publishes-only-the-api`** (C4 §3, unit, core)

- Given: the conformance runner and the scenario of `external-systems`
- When: its compose override is built
- Then: only the api publishes a port; api and worker get `<SYSTEM>_BASE_URL` of the mock for every system of the wiring and the route secrets
- Old code: the worker called the real system

**`C4-5.checkpoint-waits-until-it-settles`** (C4 §5, unit, core)

- Given: a stand-in app whose list is empty for 2 s and then holds a row; the checkpoint has a step before it that creates the row
- When: the runner converges
- Then: the recorded answer holds the row
- Old code: the runner took the first empty answer

**`C4.mock-fails-the-first-call`** (C4, unit, core)

- Given: the outbound mock of the runner with one system and one capability
- When: two calls of the capability, one call of an unknown route, `GET /mock/<system>/calls`
- Then: 500, 200, 404; the count is `{capability, attempts: 2}`
- Old code: a mock that always answers 200 proves no retry

**`C4-7.missing-golden-file-fails`** (C4 §7, unit, core)

- Given: a scenario without a golden file
- When: the runner compares (without `--record`)
- Then: exit 1
- Old code: the run passed with nothing to compare

**`V.runner-normalize`** (C4 §6, vector, core)

- Given: `vectors/runner-normalize.json`, read from this folder or a byte-equal copy
- When: the generator's conformance runner, step 6 gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: two runners recorded different golden files

**`V.runner-compare`** (C4 §7, vector, core)

- Given: `vectors/runner-compare.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's conformance runner, step 7 gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: records were compared by place, or a mask hid too much

**`V.runner-capture`** (C4 §4, vector, core)

- Given: `vectors/runner-capture.json`, read from this folder or a byte-equal copy
- When: the generator's conformance runner, step 4 gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: an id of one target reached the golden file

<!-- tests:end -->

## Not covered in 0.3

- **A date shifted by a duration on a field declared `string`** (`validUntil + duration("P14D")`). 0002 lists it as
  supported, and the arithmetic check refuses `+` on a text field, which is how a date is declared.

## Needs a rule

Nothing at the moment. A behaviour that one generator has and no blueprint row or proposal states is written down here, with
where it is and a recommendation. It has no ID, and no other generator is asked for it, until it has a row or is dropped.
