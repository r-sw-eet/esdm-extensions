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
5. **Run it**, then step 1 again with `--mode enforce`. A generator that stays at blueprint 0.3 adds `--blueprint 0.3`.

Begin with the vector suites: one runner covers them all, and they show the differences in values first.

**To run one ID,** take its file and line from step 1 and start that test with the test tool of the language. One ID may
have several tests: run all of them. A vector suite is one test per suite, `V.<suite>`.

**To run one proposal or one tier,** take the files and lines that step 1 prints with `--proposal` and `--tier` (`--json` gives
them as `hits`). The commands for `core`, for both tiers and for a single test are in the README of the generator.

**The example apps** that the entries name are the folders of [examples/](../examples/README.md):

| Name               | Folder                              |
|--------------------|-------------------------------------|
| `library`          | `library`                           |
| `trials`           | `0006-process-manager`              |
| `users`            | `0007-dynamic-consistency-boundary` |
| `directory`        | `0008-query-parameters`             |
| `search`           | `0009-search-index`                 |
| `external-systems` | `0010-external-systems`             |

The tests of 0.4 name the apps of [examples/](../examples/README.md) by their folder (`0003-data-classes`,
`0004-actors`, `0004-sign-in`, `0012-uploads`, `0017-field-types`, `0002-flags`). The tests of 0.5 name the examples of 0.5 the same way
(`1002-rate-limits`, `0003-key-ring`, `0003-audit-log`, `0004-second-factor`, `0004-factor-claims`, `0011-early-token-end`,
`0012-safe-downloads`); their vector files are in [vectors/0.5/](vectors/README.md#the-files-of-05), and the security set
of 1008 has its own probe models in [conformance/security/](../conformance/README.md). The tests of 0.6 name the examples
of 0.6 the same way (`0013-recurring-jobs`, `0014-mail-content`, `0015-outbound-webhooks`, `0016-live-app-events`,
`0018-model-versioning`, `0019-personal-data-export`, `0020-notifications`, `0008-export-import`, `0011-host-platforms`,
`1005-custom-code`, `1006-runtime-telemetry`, `1007-agent-mcp-server`); their vector files are in
[vectors/0.6/](vectors/README.md#the-files-of-06). A test of 0.6 that needs a model no example has describes its fixture in
its Given.

`todo` and `orders` are in the `examples/` of each generator. A "stack" is the app with its stores, started with its compose file.

## An entry

| Field                   | Meaning                                                                                                                                                                                                                                   |
|-------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `id`                    | the test ID, stable for ever: a changed rule gets a new ID, a removed one is never used again                                                                                                                                             |
| `ref`                   | where the behaviour is stated                                                                                                                                                                                                             |
| `proposal`              | the proposal the test belongs to, so a run can be limited to one: `0009` is the search, `1002` the runtime contract. `C4` is the conformance runner ([conformance/README.md](../conformance/README.md)), which has no proposal            |
| `level`                 | `unit`: inside the generator, fakes allowed. `live`: the generator's own suite on real stores. `vector`: a file of [vectors/](vectors/README.md). `blackbox`: a contract check of the benchmark, through HTTP, Docker and the stores only |
| `tier`                  | `core`: runs on every test run. `full`: runs on demand and before a release                                                                                                                                                               |
| `stores`                | the event store targets the test runs on; both unless the entry says "only"                                                                                                                                                               |
| `given`, `when`, `then` | the case. Values are exact; a name in a generator's own casing is fine                                                                                                                                                                    |
| `oldFails`              | what the code before the fix did, or the mistake the test is for; the proof of change rule 4                                                                                                                                              |
| `blackbox`              | optional: the same rule on a running stack. The ID is then asked of the benchmark too, beside the generators                                                                                                                              |
| `since`                 | optional: the blueprint version that added the test, when it is newer than 0.3.0. A generator of an older line is checked with `--blueprint X.Y`, which leaves the newer tests out                                                        |

A generator may prove a `unit` entry on real stores, never a `live` entry on fakes.

A case has one fault. When a request or an instance has two, the order in which they are found is not pinned, and no test
may rely on it.

**Times.** A test must hold on a busy machine.

- A lower limit is exact: the app may not give up earlier. An upper limit only tells the rule from its mistake, so it lies well
  above the normal time and below the time the mistake needs.
- Wait for the state a test needs, with a limit of 60 s, never for a fixed time. A fixed pause is right only before a check that
  nothing more happens.
- What must stay blocked stays so until the test releases it. Where a poll would hide a missing wake, set the poll to 10 minutes.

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

| `ref`                                                   | Prefix                             | Example                                                                          |
|---------------------------------------------------------|------------------------------------|----------------------------------------------------------------------------------|
| a blueprint rule, with the letter of its part           | the rule                           | `R6-1.stale-step-keeps-queued-command`, `R6-2b.two-workers-fire-one-arming-once` |
| a blueprint section and module: `§3 query.parse_params` | `S<section>-<module>`              | `S3-query.parse-params-rejects-unknown`                                          |
| a proposal, with its section: `1002 §16`, `0008`        | `P<number>-<section>`, `P<number>` | `P1002-16.<case>`, `P0008.<case>`                                                |
| a step of the conformance runner: `C4 §6`, `C4`         | `C4-<step>`, `C4`                  | `C4-5.checkpoint-waits-until-it-settles`                                         |
| any, when the test is a vector suite                    | `V`                                | `V.safe-id`                                                                      |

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

### Proposal 0001 (7 tests)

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

**`R8-17.create-under-admits-is-accepted`** (R8-17, live, core)

- Given: the `library` example whose state machine of the fine also has `- { command: charge-fine, from: [paid], when: "amount > 1000000" }` under `admits`
- When: the app is generated and built; POST /fines/charge-fine with amount 200
- Then: 2xx, and the first event of a fine is stored
- Old code: the app did not compile, or the create was refused for its state

**`R9-1.several-events-are-one-write`** (R9-1, live, core)

- Given: the `courses` example with an open course of 5 seats
- When: POST /enrolment/close-course with minimum 99, then with minimum 3
- Then: 409 and no new event; then 2xx, and `minimum-changed` and `course-closed` are stored in this order by one append
- Old code: only the first event was stored, or each with an append of its own

**`R9-1.only-the-last-event-deletes`** (R9-1, live, core)

- Given: the `courses` example where `close-course` has the lifecycle `delete`
- When: a course is opened, its minimum changed to 2, then it is closed with minimum 3
- Then: after the change the row is there with minimum 2; after closing there is no row
- Old code: both events of the command deleted, so a changed minimum removed the row

**`R9-15.event-takes-a-field-of-the-state`** (R9-15, live, core)

- Given: the `courses` example where `course-closed` also has the required `title` and the optional `details`
- When: a course without details is opened and closed
- Then: `course-closed` has the title of the course and no `details`
- Old code: the field was an empty text

### Proposal 0002 (18 tests)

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

**`R9-2.broken-invariant-stores-nothing`** (R9-2, live, core)

- Given: the `courses` example
- When: open-course with 0 seats and minimum 0, then with 0 seats and minimum 5; on a course with 5 seats, change-minimum to 6 and then to 5
- Then: 409 INVARIANT_VIOLATION with `command` and `invariant` and without `boundary`: twice `open-course breaks a-course-has-seats`, the first one in model order, then `change-minimum breaks the-minimum-fits-the-seats`; the last one is 2xx; two events are stored
- Old code: invariants of an aggregate were only text

**`R9-2.null-does-not-hold`** (R9-2, live, core)

- Given: the `courses` example with `rule: details.rooms >= 1` in place of `seats >= 1`
- When: open-course without details, with empty details, and with `{"rooms": 1}`
- Then: 409 INVARIANT_VIOLATION, 409, 2xx
- Old code: null counted as true

**`R9-2.lost-race-judges-again`** (R9-2, live, core)

- Given: the `courses` example with a course of 5 seats; before the first append of the command, another writer appends `course-opened` with 2 seats to the same stream
- When: change-minimum to 4
- Then: 409 INVARIANT_VIOLATION `change-minimum breaks the-minimum-fits-the-seats`; only the event of the other writer is new
- Old code: the retry appended what it had decided before

**`R9-2.stored-events-are-not-judged`** (R9-2, live, core)

- Given: the `courses` example with a stored `course-opened` with 1 seat and minimum 9
- When: the projection runs; then change-details and change-minimum to 1 on that course
- Then: the row is there, the projection is `running` with attempts 0; change-details is refused with INVARIANT_VIOLATION, change-minimum is 2xx
- Old code: an old event stopped the projection, or the stream could not be used any more

**`R9-4.false-constraint-ends-the-reaction`** (R9-4, live, core)

- Given: the `courses` example
- When: book-seat with price 0 and then with price 1, and the policy runs
- Then: only the second booking has an invoice and a notice; the policy is `running` with attempts 0 and its cursor is at the end; one info line has the id of the first event and `only-paid-seats`
- Old code: constraints of a policy were not looked at

**`R9-4.null-does-not-hold`** (R9-4, live, core)

- Given: the `courses` example where `price` of `guest-booked` is optional and has no default
- When: book-guest without a price, then the policy runs
- Then: no command is sent, one info line names `only-paid-seats`, attempts are 0
- Old code: null counted as true, or as a failure

**`R9-14.every-finding-is-printed`** (R9-14, unit, core)

- Given: the `courses` example with a query of an unknown read model, an invariant with an unknown name, a policy constraint that gives a number and an event without a transition
- When: `generate --skip-lint`
- Then: exit 1, nothing is written, and the lines of `core`, `0002 E2`, `0002 E4` and `0001 W1` are all there
- Old code: the first error hid the others

**`R10-1.unset-state-field-is-null`** (R10-1, live, core)

- Given: the `courses` example whose course state has a field `note` (text) that only minimum-changed can set, and `rooms` (integer, default 3) that no event sets; invariants `note = null or note != ""` and `rooms = 3`, and change-minimum is admitted `when: note = null`
- When: open-course; change-minimum without a note, with the note `x`, and once more
- Then: 200, 200, 200, then 409 GUARD_VIOLATION
- Old code: an unset text was an empty one, so the first command broke the invariant

**`R10-2.delete-is-not-judged-by-its-aggregate`** (R10-2, live, core)

- Given: the `courses` example where close-course is a `delete`; a stored course with 0 seats and the minimum 5, which breaks both invariants
- When: change-minimum to 0, then close-course with the minimum 7
- Then: 409 INVARIANT_VIOLATION of `a-course-has-seats`; then 200 with both events stored
- Old code: what broke a rule could not be ended

**`R10-2.allowed-command-repairs-an-aggregate`** (R10-2, live, core)

- Given: the `courses` example where change-minimum names `the-minimum-fits-the-seats` in `allowed-while-broken`; a stored course with 5 seats and the minimum 9
- When: change-minimum to 8, 3, 6 and 5
- Then: 200, 200, 409 INVARIANT_VIOLATION (the rule held before), 200
- Old code: the first change was refused, or a rule that held could be broken

**`R10-3.values-are-checked-at-the-door`** (R10-3, live, core)

- Given: the `courses` example where raise-invoice has `student` with maxLength 3, `price` with maximum 5 and a list `lines` of objects whose `text` has an enum; the policy runs
- When: raise-invoice over HTTP with the price 5 and 6, with three and with four emoji as student, with a wrong text in the second line; open-course with an empty title (minLength 1); then a booking for 10 by `student`, which the policy bills
- Then: 200, 400, 200, 400, 400, each INVALID_INPUT with one issue at `data.price`, `data.student`, `data.lines.1.text`; 400; the invoice of the policy over 10 is stored, the policy is `running` with 0 attempts
- Old code: every value of the right type was taken, or the policy halted on an event stored before the limit

**`R10-10.date-time-is-stored-in-utc`** (R10-10, live, core)

- Given: the `courses` example where open-course and course-opened have `starts` (date-time) and `breaks`, a list of them
- When: open-course with `2026-01-01T00:30:00+02:00` and the break `2026-06-01T12:00:00.1239Z`; with a time without a zone; with the 30th of February
- Then: 200 and the stored values `2025-12-31T22:30:00.000Z` and `2026-06-01T12:00:00.123Z`; then twice 400 INVALID_INPUT
- Old code: the text was stored as it came, and sorted and compared wrong

**`R15-51.flag-poll`** (R15-51, live, core, since 0.4.0)

- Given: the `0002-flags` example app with `flags: url`
- When: the flag flips at the source, then the source fails
- Then: a flipped flag takes effect within one poll; a failed poll keeps values and marks degraded
- Old code: a flag needed a restart, or a failed fetch turned every flag off

### Proposal 0003 (52 tests)

**`V.hash-chain-v2`** (R15-36, vector, core, postgresql only, since 0.4.0)

- Given: `vectors/hash-chain-v2.json`, read from this folder or a byte-equal copy
- When: the events of all cases are stored in the order of the file into an empty eventstore of a real PostgreSQL that writes formula version 2, with their ids and times, through the SQL of the store that computes the hash; then `ops verify` runs
- Then: `predecessor_hash`, the hashed envelope and `hash` of every row equal `expect`; `ops verify` prints `{intact: true, brokenAt: null, checked: 12, unchecked: 0}`; a file, case or field the test does not know fails it
- Old code: the hash of version 1 left out the caller and the metadata, and the two targets stored different envelopes

**`R15-29.split-by-class`** (R15-29, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app
- When: a command with a personal and a secret field runs
- Then: the event store holds references; the chain and the secrets hold the values
- Old code: personal data sat in the event store, which cannot erase it

**`R15-30.write-order`** (R15-30, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app
- When: on PostgreSQL a failure is forced in the insert of one table; on EventSourcingDB the precondition is lost
- Then: PG: a failure in any table stores nothing; ESDB: a lost precondition leaves no rows
- Old code: a failed write left personal rows without an event

**`R15-31.relay-after-crash`** (R15-31, live, core, eventsourcingdb only, since 0.4.0)

- Given: the `0003-data-classes` example app on EventSourcingDB
- When: the process is killed between the PostgreSQL write and the EventSourcingDB write, and starts again
- Then: a crash between the PG write and the ESDB write ends with the event stored once
- Old code: the event was lost or written twice

**`R15-32.join-newest`** (R15-32, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app
- When: a customer's e-mail is changed, and another customer is forgotten
- Then: a changed e-mail answers the new value; an erased chain answers null
- Old code: the first value of the chain was joined, or an erased value came back

**`R15-33.forget-and-restore`** (R15-33, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app
- When: `forget` runs, then a backup from before the forget is restored and the app starts
- Then: forget erases; a restored backup is erased again at boot before ready
- Old code: a restored backup brought erased data back

**`R15-34.secret-kinds`** (R15-34, unit, core, since 0.4.0)

- Given: the secrets seam
- When: a `hash` secret is stored and verified; an `encrypt` secret is stored twice and read back; the app starts without `SECRETS_KEY`
- Then: hash verifies, encrypt round-trips with a fresh nonce; no `SECRETS_KEY` exits 78
- Old code: an encrypted secret reused a nonce, or a missing key was found only at the first write

**`R15-35.no-delete-on-eventstore`** (R15-35, live, core, postgresql only, since 0.4.0)

- Given: the PostgreSQL store with its owner and app roles
- When: the app role runs DELETE, UPDATE and TRUNCATE on `eventstore` and GRANT to itself
- Then: the app role cannot DELETE from `eventstore`
- Old code: the app ran as a superuser and could rewrite history

**`R15-36.v2-rows`** (R15-36, unit, core, since 0.4.0)

- Given: the rows of the shared vector `hash-chain-v2.json` (formula version 2)
- When: each row is hashed with the v2 formula, the v1 rows with v1, and one row with a changed caller, correlation and causation
- Then: rows of the vector file `hash-chain-v2.json` hash to the v2 values; v1 rows still verify; a changed caller, correlation or causation breaks the hash
- Old code: the caller and the metadata were not covered by the hash

**`R15-37.verify-both-tables`** (R15-37, live, core, postgresql only, since 0.4.0)

- Given: the `0003-data-classes` example app with two data subjects
- When: one row of one subject's chain in `personal_events` is changed and `ops verify` runs
- Then: `ops verify` names a broken personal chain without failing the others
- Old code: `ops verify` did not look at personal chains

**`R15-38.official-client-accepts`** (R15-38, unit, core, since 0.4.0)

- Given: the v2 vector rows
- When: the hash check of the official EventSourcingDB client reads each row
- Then: the official client's check accepts every v2 vector row
- Old code: the v2 rows were not in the shape the store's own client checks

**`R15-40.index-fed-from-chains`** (R15-40, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom fields
- When: custom field values are set and changed
- Then: the index rows equal the newest chain values
- Old code: the index was fed from the event store and kept old values

**`R15-41.erase-everywhere`** (R15-41, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom fields
- When: a custom field value is erased
- Then: after an erasure no filter, sort, search or answer finds the value
- Old code: the search words or the index row kept the erased value

**`R15-42.rebuild-keeps-erasure`** (R15-42, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom fields
- When: a value is erased, then `ops rebuild-index` runs; then it runs with a name that is no read model
- Then: a rebuild after an erasure does not bring the value back
- Old code: a rebuild from the event store brought the erased value back

**`R15-43.retention`** (R15-43, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom field definitions with `days` and `until`, a test clock
- When: a value is erased by hand, one ages past its days, and an end event arrives
- Then: by hand, by time (test clock) and by end event each erase and record the reason
- Old code: retention was not enforced

**`R15-56.custom-field-definitions`** (R15-56, live, core, since 0.4.0)

- Given: the `0017-field-types` example app
- When: a tenant defines 51 custom fields, a name twice, and sets values
- Then: the 51st is 409 LIMIT_REACHED, the second name is refused, and values are checked like a model field
- Old code: custom fields had no limit and no check

**`R15-58.custom-param-messages`** (R15-58, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom fields
- When: a query is called with each refused `cf.*` parameter of the table of R15-58
- Then: each refused custom field parameter answers its fixed message
- Old code: the messages differed by target

**`R15-59.boundary-over-personal-field`** (R15-59, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with a boundary of one customer per e-mail over a personal field
- When: a second register with the same e-mail
- Then: a second register with the same e-mail is refused (INVARIANT_VIOLATION); `personal_lookup` holds hashes, never the value
- Old code: the boundary read the reference and never matched, so the e-mail was taken twice

**`R15-59.boundary-over-personal-field-race`** (R15-59, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with the same boundary
- When: six registers with the same e-mail at once
- Then: six registers with the same e-mail at once store one customer
- Old code: two parallel registers both won

**`R15-59.lookup-needs-key`** (R15-59, live, core, since 0.4.0)

- Given: an app whose model has a boundary over a personal field
- When: it starts without `SECRETS_KEY`
- Then: a model with a boundary over a personal field exits 78 without `SECRETS_KEY`
- Old code: the lookup hash had no key and could be reversed by a dictionary

**`R15-60.forget-frees-the-value`** (R15-60, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with the boundary over the e-mail
- When: the customer is forgotten, then the same e-mail registers again
- Then: after forget no lookup row is left and the same e-mail registers again
- Old code: a forgotten e-mail stayed taken

**`R15-61.policy-gets-references`** (R15-61, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with a policy that maps a personal field
- When: the triggering command runs
- Then: a policy's command carries `{"$personal": id}` for a personal field; the value is read by the reference, a secret through the seam
- Old code: a policy copied the personal value into another event

**`R15-64.dataschema-parity`** (R15-64, live, core, since 0.4.0)

- Given: both targets
- When: an event with a CloudEvents `dataschema` is stored and read back
- Then: an event with a `dataschema` is stored and read back without it on both targets
- Old code: the targets stored different envelopes, so the hashes differed

**`R15-67.retention-per-tenant`** (R15-67, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with a test clock; tenant A keeps a field 7 days, tenant B 365
- When: 8 days pass and the sweep runs
- Then: tenant A with 7 days and tenant B with 365 days on the same field: the sweep after 8 days erases A's value only
- Old code: the shortest retention of any tenant applied to all

**`R15-74.newest-row`** (R15-74, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app, an owner with several notes
- When: each note is read
- Then: every note of an owner shows its own text, read from the newest row, not the chain
- Old code: a read walked the whole chain, and two records of one person showed the same value

**`R15-74.write-limit`** (R15-74, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app
- When: personal writes above PERSONAL_WRITES_PER_MIN for one data subject
- Then: personal writes above PERSONAL_WRITES_PER_MIN per data subject answer 429 with `Retry-After`
- Old code: one person's chain could grow without a limit

**`R15-74.forget-newest`** (R15-74, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app
- When: `forget` runs
- Then: forget deletes the newest rows of the subject with its chain
- Old code: the newest rows kept the forgotten values

**`R15-74.abandon-restores`** (R15-74, live, core, eventsourcingdb only, since 0.4.0)

- Given: the `0003-data-classes` example app on EventSourcingDB
- When: a write the event store refuses
- Then: a write the event store refuses leaves the newest rows as they were (EventSourcingDB target)
- Old code: a refused write left its value as the newest

**`R15-81.list-counts`** (R15-81, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom fields, rows of two tenants
- When: a plain list with `facets=cf.level,cf.vip&facets=cf.tags`, with and without a `cf.level` filter, as each tenant, and without `facets`
- Then: `facets=cf.level,cf.vip&facets=cf.tags` on a plain list counts all pages under the row rule; a facet ignores its own filter; another tenant counts only its own rows; without `facets` there is no facets field
- Old code: custom fields had no facet counts

**`R15-81.search-counts`** (R15-81, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with a search index over custom fields
- When: a search with `q` and facets
- Then: on a search index the `cf.*` counts sit beside the model facets and follow `q`
- Old code: the counts ignored the search words

**`R15-81.refused`** (R15-81, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with custom fields
- When: `facets` with an unknown field, a field with `facet: false`, a model field and another tenant's field
- Then: an unknown field, `facet: false`, an unset flag, a model field and another tenant's field each answer their fixed message
- Old code: an unknown facet was ignored silently

**`R16-3.pg-needed`** (R16-3, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`) on the EventSourcingDB target
- When: the app boots without `PG_URL`
- Then: boot exits 78 and names the missing setting
- Old code: an app with an audit door started and failed at the first read of the index

**`R16-20.ring-decode`** (R16-20, unit, core, since 0.5.0)

- Given: the decoder of SECRETS_KEY and SECRETS_KEYS_OLD
- When: a short key, a bad base64 character, a wrong padding, an empty entry and a doubled key
- Then: each exits 78 without the key in the message
- Old code: a bad key was used as it decoded and sealed data that no later key could open

**`R16-21.subkeys`** (R16-21, unit, core, since 0.5.0)

- Given: the vector file `vectors/0.5/key-ring.json`
- When: the subkeys, key ids and 0.4 lookup key of its fixed root keys are derived
- Then: the three subkeys, the key id and the 0.4 lookup key equal the vector
- Old code: the root key was used for every purpose, so a key had no id to find its rows

**`R16-22.rows-carry-key-id`** (R16-22, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`)
- When: a customer registers with a bank account and an e-mail
- Then: the new `encrypt` row and the new lookup row carry the current key id; the password's `hash` row has none
- Old code: a row did not say which key sealed it

**`R16-23.rotation-keeps-uniqueness`** (R16-23, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`)
- When: after a register, the app restarts with a new SECRETS_KEY and the old key in SECRETS_KEYS_OLD, and a second customer registers with the first e-mail in another case
- Then: old secrets open and the second register is refused
- Old code: after a key change the old secrets could not be read and a known e-mail registered again

**`R16-24.unknown-key-exits-78`** (R16-24, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`) with rows under one key
- When: the app restarts with another key and without the old one
- Then: boot exits 78 naming the key id and the row count
- Old code: the app started with a wrong key and failed on each read

**`R16-24.legacy-rows-checked`** (R16-24, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`) with rows of the 0.4 format
- When: the app restarts with a ring that does not open them
- Then: boot exits 78 with the message of the 0.4 format
- Old code: a wrong key went unseen when only lookup rows existed, and duplicates registered

**`R16-25.rekey-resumes`** (R16-25, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`) after a key change with rows under the old key
- When: `ops rekey` is stopped after one batch, then run again; then `ops rekey --check`
- Then: zero rows of the old key id are left; `--check` changes nothing and answers `left` and `left_by_table`
- Old code: a rekey had to run in one go and could not be resumed

**`R16-25.rekey-beside-writes`** (R16-25, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`) after a key change
- When: a row is changed by a live write while `ops rekey` runs
- Then: the row is not overwritten with an old value
- Old code: the rekey wrote back a value it had read before the live write

**`R16-26.forget-events-at-boot`** (R16-26, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`)
- When: the personal tables are restored to before a forget while the event store is newer, and the app boots
- Then: the subject is erased before ready
- Old code: a restore brought back the personal data of a forgotten person

**`R16-27.forget-list-roundtrip`** (R16-27, live, core, since 0.5.0)

- Given: the key ring example app (`0003-key-ring`)
- When: both stores are restored to before a forget, then `ops forgotten-import` of the newest list runs
- Then: the subject is erased before ready and no event is written
- Old code: a restore of both stores brought back a forgotten person with no record of the forget

**`R16-27.bad-list`** (R16-27, unit, core, since 0.5.0)

- Given: `ops forgotten-import`
- When: an unreadable list and a path outside OPS_FILES_DIR
- Then: each exits 1 BAD_FORGET_LIST and imports nothing
- Old code: a half read list imported some subjects and the rest silently not

**`R16-28.no-annotation-no-door`** (R16-28, live, core, since 0.5.0)

- Given: the data classes example app (`0003-data-classes`), whose aggregates have no `audit`
- When: the audit path of a record is read
- Then: it is 404 and the app has no `audit_index`
- Old code: an audit door existed for every aggregate

**`R16-29.record-entries`** (R16-29, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`)
- When: three changes to one record, one by an acting person, then the record's audit door is read
- Then: three entries answer newest first with the right callers and `realSubject`
- Old code: nobody could see who changed a record

**`R16-29.foreign-record-403`** (R16-29, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`) with two tenants
- When: an auditor reads another tenant's record and an unknown id
- Then: both answer byte-equal 403 ACCESS_DENIED
- Old code: the answer told whether a foreign id existed

**`R16-29.parameters`** (R16-29, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`)
- When: the audit door is read with `types`, `from`, `to` and `sort=time`, then with `pageSize=201`, an unknown type and a repeated parameter
- Then: the filters and the order apply; the bad ones are 400 INVALID_PARAMETER
- Old code: the door had no paging or filter, and a bad parameter was ignored

**`R16-30.values-by-rights`** (R16-30, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`)
- When: an admin and an auditor read the same record's entries
- Then: the admin sees `none` values and masked personal values, the auditor each event's own value, both `{"secret": true}` for the secret
- Old code: the audit log showed every reader the newest personal values and the secrets

**`R16-31.caller-door`** (R16-31, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`) with two tenants
- When: one user acts on two records, then the caller door is read by a reader of the same tenant, one of another tenant and with an acting token
- Then: the reader of the tenant sees both actions, the other tenant nothing, and the acting token is 403
- Old code: nobody could see what one user did across records

**`R16-32.index-replay-safe`** (R16-32, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`)
- When: the feed of `audit-index` is replayed from the start
- Then: one row per event remains and the rows hold ids only
- Old code: a replay doubled the rows, and personal values sat in an index that forget does not touch

**`R16-33.rebuild-same-answer`** (R16-33, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`) with some entries
- When: `ops rebuild-audit-index` runs
- Then: the caller door answers the same before and after
- Old code: a lost index could not be rebuilt

**`R16-34.forget-keeps-entries`** (R16-34, live, core, since 0.5.0)

- Given: the audit log example app (`0003-audit-log`)
- When: the data subject of a record is forgotten, then the entries are read
- Then: the entries stay and the subject's values read `{"erased": true}` for every reader
- Old code: forget deleted the history, or the history kept the erased values

### Proposal 0004 (61 tests)

**`R15-1.order-of-refusals`** (R15-1, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml` with a flag-gated, actor-gated command that has an access rule
- When: one request that is too large in a second run, then one that breaks the flag, the token, the actor list, the field check and the access rule at once, then the same without each failing check in turn
- Then: a request that breaks every check answers only the first one of R15-1, and nothing is stored
- Old code: the checks ran in the order of the framework, and a field check answered before the token check, so a caller without a token learned the field rules

**`R15-2.token-only-from-header`** (R15-2, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`
- When: a gated command with a valid token in `?access_token=`, in a cookie, and in `Authorization: Basic`
- Then: a token in `?access_token=` or a cookie is a missing token
- Old code: a token was read from the query string, which ends up in logs and proxies

**`R15-3.same-401-body`** (R15-3, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`
- When: a gated command with an expired token, a token with a wrong signature, one with a wrong `aud` and one with a wrong `alg`
- Then: expired, wrong signature, wrong `aud` and wrong `alg` give byte-equal bodies
- Old code: the body named the reason, which helps an attacker tune a forged token

**`R15-4.private-cache`** (R15-4, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with a gated query
- When: the gated query and `POST /auth/sign-in` are called
- Then: a gated query and `/auth/sign-in` carry `Cache-Control: private, no-store`
- Old code: a shared cache could keep one caller's rows or tokens for the next caller

**`R15-5.auth-config-exits-78`** (R15-5, live, core, since 0.4.0)

- Given: an app generated with `auth.yaml`
- When: the app starts with `key` and `issuer` both set, with no `audience`, and with a key file that cannot be read
- Then: two of `key`/`issuer`/`issue`, or no `audience`, exit 78
- Old code: a half-configured check started and let callers through

**`R15-6.algorithm-rules`** (R15-6, unit, core, since 0.4.0)

- Given: the token check of `key` and `issuer` mode
- When: tokens with `alg` `none`, `HS256` against an issuer, and `RS256` against an Ed25519 key
- Then: `none`, `HS256` with an issuer, `RS256` with an Ed25519 key are refused
- Old code: `alg: none` or a key confusion let a forged token pass

**`R15-7.clock-skew`** (R15-7, unit, core, since 0.4.0)

- Given: the token check with a fixed clock
- When: tokens whose `exp` lies 59 s and 61 s in the past, and one without `exp`
- Then: `exp` 59 s ago passes, 61 s ago fails; no `exp` fails
- Old code: a token without `exp` was valid for ever

**`R15-8.claim-mapping`** (R15-8, unit, core, since 0.4.0)

- Given: the claim mapping of `auth.yaml` with dotted paths (`realm_access.roles`); the cases of the input table
- When: the mapping reads a roles claim that is a string, a list, a number and an object, with one role that names no actor
- Then: dotted paths, string vs list roles, unknown roles ignored
- Old code: a nested claim was not found and every caller had no actor

**`R15-9.reaction-carries-caller`** (R15-9, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml` with a policy
- When: a caller with a token runs the command whose event triggers the policy
- Then: a policy's event carries `caller.system` and the trigger's subject
- Old code: the reaction's events did not say who caused them

**`R15-12.caller-metadata`** (R15-12, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`
- When: a gated command runs with a normal token, then with an acting token
- Then: the event of a gated door holds subject and tenant; acting adds realSubject
- Old code: nobody could tell from an event who wrote it

**`R15-13.caller-in-feel`** (R15-13, unit, core, since 0.4.0)

- Given: the FEEL compiler; the cases of the input table
- When: rules read `caller.tenant`, `caller.subject` and `"x" in caller.actors`
- Then: `caller.tenant` and `"x" in caller.actors` evaluate in rules
- Old code: `caller` was an unknown name

**`R15-14.access-rule`** (R15-14, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml` with an access rule `state.companyId = caller.tenant`
- When: a command on an own record, on a record of another tenant, and with a rule that raises a FEEL error
- Then: own tenant 200, other tenant 403 ACCESS_DENIED, a FEEL error 500
- Old code: any caller with the actor could change any tenant's record

**`R15-15.row-rule-counts`** (R15-15, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`, rows of two tenants
- When: a row-ruled list with paging and facets as tenant A
- Then: total and facet counts of a row-ruled query count only the caller's rows
- Old code: totals and facets counted all rows and leaked the size of other tenants

**`R15-15.anonymous-caller-fails-closed`** (R15-15, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`, a public row-ruled query, rows with and without an owner
- When: the query is called without a token
- Then: an anonymous caller of a row-ruled public query gets no row, also none with a null owner
- Old code: `row.owner = caller.tenant` was true for null = null and showed ownerless rows

**`R15-16.role-needs-tenant`** (R15-16, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`, a custom role granted in tenant A
- When: callers of tenant B and without a tenant hold the role's name
- Then: a grant of tenant A does not open the door for tenant B or for no tenant
- Old code: a role name opened the door in every tenant

**`R15-17.role-above-grantor`** (R15-17, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`
- When: an admin defines a role with a door the admin cannot pass, and one with a door marked `grantable: false`
- Then: a role with a door the grantor cannot pass, or a `grantable: false` door, is 403
- Old code: a grantor could hand out more than they hold

**`R15-18.role-change-visible`** (R15-18, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`, a caller with a custom role
- When: `revoke-role` answers and the caller calls the door at once
- Then: after `revoke-role` answers, the next request is 403
- Old code: the revoke was visible only after the read model caught up

**`R15-19.acting-session`** (R15-19, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml` with a test clock
- When: an acting token without a session, with an open one, after `end-acting`, and 8 hours after the start
- Then: without a session 401, with one 200, after `end-acting` 401, after 8 h 401
- Old code: an acting token passed without an open session

**`R15-20.acting-refused`** (R15-20, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`
- When: an acting token on a door marked `acting-as: refuse` and on a command of the `access` context
- Then: `acting-as: refuse` and the access commands answer 403 ACTING_AS_REFUSED
- Old code: a person acting for another could change roles in that user's name

**`R15-21.password-length`** (R15-21, unit, core, since 0.4.0)

- Given: the password check of own sign-in
- When: passwords of 9, 10, 128 and 129 code points, and one that is longer than 128 only before NFC
- Then: 9 and 129 code points refused, 10 and 128 accepted, NFC applied first
- Old code: length was counted in UTF-16 units or bytes

**`R15-22.unknown-name-same`** (R15-22, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: a sign-in with an unknown name and one with a wrong password
- Then: unknown name and wrong password: same body, both verify a hash
- Old code: an unknown name answered faster, so names could be found by timing

**`R15-23.slow-down`** (R15-23, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: six wrong passwords for one name in the window, then the right one after the wait
- Then: the 6th failure is 429 with `Retry-After`; a success clears the name
- Old code: passwords could be guessed without a limit

**`R15-24.access-token-claims`** (R15-24, unit, core, since 0.4.0)

- Given: the issuer of own tokens with a fixed clock
- When: a token is issued for an account
- Then: the issued token holds exactly the claims of R15-24 and verifies with the served key
- Old code: a token missed `iss` or `jti`, so another app's token could pass

**`R15-25.refresh-reuse`** (R15-25, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: a refresh token is used, then the old one is used again
- Then: a reused refresh token ends its family
- Old code: a stolen refresh token stayed usable beside the owner's

**`R15-26.single-use-tokens`** (R15-26, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with a test clock
- When: a reset token is used twice, and another one 31 minutes after it was made
- Then: a reset token works once and not after 30 min
- Old code: a reset link worked again and again

**`R15-27.password-change-ends-sessions`** (R15-27, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in), one account signed in on two sessions
- When: `change-password` runs on one of them
- Then: other sessions end, the calling one stays
- Old code: a changed password left a thief's session alive

**`R15-28.no-secrets-anywhere`** (R15-28, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: a register, sign-in, refresh, reset and password change run; then events, logs, read models, error bodies and `/_dev/*` are searched
- Then: no password, token or hash in events, logs, rows, errors or `/_dev`
- Old code: a password sat in an event payload or a debug log

**`R15-57.inbound-route-caller`** (R15-57, live, core, since 0.4.0)

- Given: the `0010-external-systems` stack with an actor on the inbound route
- When: a signed webhook is posted
- Then: an inbound route's command passes its actor list as the wiring's actor, and its event carries `caller.system` with the route name
- Old code: an inbound route could not reach a gated command

**`R15-62.password-in-secrets-only`** (R15-62, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: `sign_in_accounts` is read; sign-in, a password change, and a sign-in after the `secrets` row is removed
- Then: `sign_in_accounts` has no hash column; sign-in, a password change and a removed row follow the `secrets` row only
- Old code: a second copy of the hash survived a forget

**`R15-69.register-race`** (R15-69, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: parallel registers of one name
- Then: parallel registers of one id leave one account, and the winner can sign in
- Old code: a lost race left an event without a sign-in row

**`R15-69.prepared-at-boot`** (R15-69, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) served by several HTTP isolates
- When: the first register after a start
- Then: the first register after a start with HTTP isolates answers 200, not 500
- Old code: the sign-in tables were made on first use, and a parallel first use failed

**`R15-70.atomic-count`** (R15-70, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: a burst of wrong passwords for one name at once
- Then: a burst of wrong passwords runs at most SIGN_IN_MAX_FAILURES hashes, then 429
- Old code: a burst passed the check before the count rose

**`R15-70.address-locks-name-does-not`** (R15-70, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with a test clock
- When: a stranger sends many wrong passwords for a name from one address
- Then: the name wait ends for the real user within SIGN_IN_MAX_WAIT_MS; another address counts on its own
- Old code: a stranger could lock a user out for an hour

**`R15-71.client-address`** (R15-71, unit, core, since 0.4.0)

- Given: the client address function; the cases of the input table
- When: peers inside and outside `TRUSTED_PROXIES`, `X-Forwarded-For` chains, IPv6 and IPv4-mapped addresses
- Then: the client address is the peer, or the rightmost untrusted `X-Forwarded-For` hop; IPv6 by /64
- Old code: a forged `X-Forwarded-For` header chose the counted address

**`R15-71.proxy-keys`** (R15-71, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) behind a trusted proxy
- When: two clients fail sign-ins, then one sends a forged header without the proxy
- Then: behind a trusted proxy two clients count apart; a forged header without one changes nothing
- Old code: every client behind a proxy shared one counter

**`R15-72.reset-mail-limit`** (R15-72, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: six reset requests after a register
- Then: six reset requests after a register send two mails, each answered the same
- Old code: a stranger could flood a person's inbox

**`R15-72.register-mail-limit`** (R15-72, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: twelve registers from one address
- Then: twelve registers from one address send ten confirmation mails; every register answers 200
- Old code: one address could send any number of mails

**`R15-72.reset-confirms`** (R15-72, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in), an account never confirmed
- When: a successful reset
- Then: an account never confirmed is confirmed by a successful reset
- Old code: an account whose confirmation mail was held back could never be confirmed

**`R15-73.argon-cap`** (R15-73, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: a flood of requests that each hash on an open door
- Then: a flood of open-door hashes answers 503 BUSY with `Retry-After` above the cap, never 500
- Old code: the hashes used all memory and the process died

**`R15-79.issuer-and-old-key`** (R15-79, unit, core, since 0.4.0)

- Given: the token check of own tokens with a test clock
- When: a token with a wrong `iss`, and a token signed with the key in `AUTH_ISSUE_KEY_OLD`, read now and one access lifetime later
- Then: a wrong `iss` is refused; the previous key verifies one access lifetime only
- Old code: a key change ended every session, or another app's token passed

**`R15-80.lock-actors-session-max`** (R15-80, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with a test clock
- When: an account is locked, an account's actors change, and a family reaches SESSION_MAX_MS
- Then: a lock, a changed actor list and SESSION_MAX_MS end a live token at its next request
- Old code: a live token kept its old rights until it expired

**`R15-80.ops-lock-account`** (R15-80, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: `ops lock-account <name>`, then `ops unlock-account <name>` and a new sign-in; also an unknown name and an app without own sign-in
- Then: `ops lock-account` ends the tokens of an account at once; `unlock-account` lets a new sign-in pass
- Old code: an operator could not stop a stolen account

**`R15-82.role-door-paths`** (R15-82, live, core, since 0.4.0)

- Given: the `0004-actors` example app with a test key in `auth.yaml`
- When: an admin defines a role with its own id and route doors, then with a bare door name and with a taken id, and grants and revokes it
- Then: `define-role` takes the id and route doors, a bare door name is 400 `door`, a taken id 409; `grant-role` and `revoke-role` take `roleId`
- Old code: a grant of one door also opened a door of the same name in another context

**`R15-91.auth-bodies`** (R15-91, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with a reset token
- When: `reset` is called with `{token, newPassword}`, and with `{token, password}` where the password is too short
- Then: `reset` takes `{token, password}`: a body with `newPassword` instead is 400 `required` at `password`, a short password `minLength` at `password`
- Old code: each door named its fields its own way, so a client could not tell which body a door takes

**`R15-92.auth-ok`** (R15-92, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in)
- When: confirm, reset, change-password and sign-out succeed, and `/openapi.json` is read
- Then: confirm, reset, change-password and sign-out answer 200 `{ok: true}`; the client contract lists 200 for them
- Old code: the doors answered 204 while the client contract named 200

**`R15-93.delivery-url`** (R15-93, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with `SIGN_IN_DELIVERY_URL` set to a test address
- When: an account registers and asks for a reset
- Then: the default stub posts the confirmation and reset tokens to `SIGN_IN_DELIVERY_URL`; no `/_dev` answer and no log line holds them
- Old code: a test could read the tokens only from a `/_dev` route, which handed out a secret

**`R16-35.factor-required`** (R16-35, live, core, since 0.5.0)

- Given: the factor claims example app (`0004-factor-claims`) with a test key in `auth.yaml`
- When: the `needs-factor` door is called with a token with `amr: ["pwd"]` and with `amr: ["pwd", "mfa"]`
- Then: the first is 401 FACTOR_REQUIRED with the RFC 9470 header; the second passes
- Old code: a stolen password was enough for every door

**`R16-35.acr-values`** (R16-35, live, core, since 0.5.0)

- Given: the factor claims example app (`0004-factor-claims`) with a test key in `auth.yaml` with an `acr` factor rule
- When: the door is called with a token without the `acr` and with it
- Then: the header names `acr_values`; a matching `acr` passes
- Old code: a provider could not tell which level to ask for

**`R16-36.factor-config`** (R16-36, unit, core, since 0.5.0)

- Given: the checks of `claims.factor`
- When: both keys, an empty list and a value that is no text; and `needs-factor` in issuer mode without a rule
- Then: each bad rule is 0004-E5 and exits 78; the model without a rule is 0004-E16; issue mode defaults to `{amr: [mfa]}`
- Old code: a bad rule passed every token or none

**`R16-37.totp-enroll`** (R16-37, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`)
- When: TOTP start, confirm with a right code, then a sign-in; and a confirm with a wrong code
- Then: the sign-in needs the code; a wrong confirm code is 400 rule `code` and counts on the name key
- Old code: a factor could be turned on without proof of the code, or guessed without limit

**`R16-37.confirm-ends-other-sessions`** (R16-37, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with two sessions of one account
- When: TOTP confirm and later remove run in one session
- Then: both end every other session family of the account
- Old code: an old session without the factor stayed valid after TOTP was turned on

**`R16-38.totp-vectors`** (R16-38, unit, core, since 0.5.0)

- Given: the vector file `vectors/0.5/totp.json`
- When: the codes of its RFC 6238 times and the drift window are computed
- Then: every code and every accepted or refused step equals the vector
- Old code: codes of another step or another algorithm passed

**`R16-38.code-once`** (R16-38, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with TOTP on
- When: the same code is sent twice, also in parallel
- Then: it passes once
- Old code: a seen code could be replayed in the same 30 s

**`R16-39.two-step-sign-in`** (R16-39, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with TOTP on
- When: the right password, then a wrong code, then the same challenge again
- Then: the password answers FACTOR_REQUIRED with a challenge; a wrong code ends the challenge and counts per name and address
- Old code: a password alone signed in, or codes could be guessed on one challenge

**`R16-40.recovery-codes`** (R16-40, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with TOTP on
- When: a sign-in with a recovery code, the same code again, then a renew and an old code
- Then: a recovery code signs in once with `amr` `["pwd","mfa"]`; a renewed set voids the old one
- Old code: a recovery code could be used twice

**`R16-41.amr-kept-on-refresh`** (R16-41, unit, core, since 0.5.0)

- Given: the token issuer of own sign-in
- When: a sign-in of each kind, then a refresh
- Then: each sign-in kind issues its `amr`; a refresh issues the family's `amr`
- Old code: a refresh issued a token without the factor, or with one it never had

**`R16-42.enrollment-needs-mfa`** (R16-42, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with TOTP on
- When: a token without `mfa` starts TOTP, registers a passkey and renews the codes
- Then: each is 401 FACTOR_REQUIRED
- Old code: an old password-only session could add a factor of its own and gain `mfa`

**`R16-43.passkey-ceremony`** (R16-43, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with `issue.passkeys` for `localhost`
- When: the runner's software authenticator registers and signs in; then a replayed challenge and a wrong origin
- Then: register and sign-in pass with `amr` `["swk","mfa"]`; the replay and the wrong origin are refused
- Old code: a passkey could not be used, or one assertion could be replayed

**`R16-44.forget-factor-data`** (R16-44, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with TOTP on and a passkey
- When: the account is forgotten
- Then: the TOTP secrets, the step, the passkeys and the factor tokens are deleted
- Old code: forget left factor data of the person behind

**`R16-45.lock-door`** (R16-45, live, core, since 0.5.0)

- Given: the second factor example app (`0004-second-factor`) with a writer of each of two teams
- When: `lock-account` of an account with a live token, a sign-in, `unlock-account`, and a lock of another team's account
- Then: the live token ends at the next request and sign-in is refused; unlock restores it; the other team's account is 403
- Old code: an admin had no door to lock an account, only the server's `ops`

**`R16-46.lint-warnings`** (R16-46, unit, core, since 0.5.0)

- Given: the lint
- When: a public forget command; a write door without actors in a model using 0004; one with `actors: [anonymous]`
- Then: the first is 0004-W4, the second 0004-W5, the third no warning
- Old code: a door that ends records could be public without a word

### Proposal 0005 (14 tests)

**`P0005.default-mapping-changes-nothing`** (0005, unit, core)

- Given: the `library` example model with a default for the field `reason` of `block-reader`; `block-on-fee` without its mapping and with a mapping that copies every same-named field
- When: the policy handles one `fine-charged` event in both apps
- Then: the command handler gets the same type and data from both: the id of the event and the default of `reason` (R9-18)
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

**`P0005.omitted-field-is-not-filled-by-name`** (0005, live, core)

- Given: the `library` example; `add-copy` also has the optional fields `id` and `isbn` (text), and `copy-added` the optional `isbn`. The mapping of `stock-first-copy` stays as it is and names neither
- When: `title-cataloged` with the id t1 and an isbn, then the policy runs
- Then: one `copy-added` with `titleId` t1; its `id` is a minted one, not t1, and is the one of its subject; it has no `isbn`
- Old code: a field that the mapping omits was filled from the event field of the same name: the copy had the id of the title

**`V.mapping`** (0005, vector, core)

- Given: `vectors/mapping.json`, read from this folder or a byte-equal copy, with its `data`
- When: the generator's mapping.parse and feel.evaluate gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the test does not know fails it
- Old code: a comma inside a list split the mapping, or the order of the fields was lost

**`R8-9.mapped-null-leaves-an-optional-field-out`** (R8-9, live, core)

- Given: that model with a policy whose mapping is `{ id: id, note: note, extra: extra }` and a process manager whose `emit` gives the command `note` and `extra` from a state property that is null
- When: an event without `note` and with `extra: null` is handled
- Then: both commands have the data `{id: "i1", extra: null}`
- Old code: the null was sent for `note`, and the input check refused the command with every try

**`R9-3.every-event-sends-every-command`** (R9-3, live, core)

- Given: the `courses` example
- When: one book-seat with price 10 and one book-guest with price 20, then the policy `bill-and-tell` runs
- Then: one `invoice-raised` and one `notice-written` for each of the two, with the causation ids of index 0 and 1
- Old code: only the first event and the first command of a policy had code

**`R9-3.refused-command-does-not-stop-the-next`** (R9-3, live, core)

- Given: the `courses` example where the aggregate `invoice` has the FEEL invariant `price < 100`
- When: book-seat with price 500, then the policy runs
- Then: no invoice and one notice; the policy is `running` with attempts 0, and one warning names the refused command
- Old code: the first refusal ended the reaction

**`R9-3.retry-sends-only-what-is-missing`** (R9-3, live, core)

- Given: the `courses` example where the command `add-notice` of the policy fails twice with an error that counts
- When: book-seat, then the policy runs
- Then: one invoice and one notice; the policy is `running`. How often a command is sent again is not asked
- Old code: the retry made a second invoice

**`R9-17.several-targets-have-one-lane`** (R9-17, live, core)

- Given: a model with two aggregates `left` and `right` and a policy that handles `left-opened` and sends `mark-left` and `mark-right`, which both change an aggregate by its `id`; the first command is held back
- When: two events of two subjects are there and the policy runs
- Then: while the first command waits nothing else is sent; then both commands of the first event go out before those of the second
- Old code: two events could reach the second aggregate in another order

**`R9-18.field-nothing-gives-has-its-default`** (R9-18, live, core)

- Given: the `courses` example
- When: book-seat with a price, then the policy runs
- Then: `notice-written` has the text `Your seat is paid for.`, the default of the command
- Old code: the field was an empty text

**`R9-15.event-default-stands-in`** (R9-15, live, core)

- Given: the `courses` example
- When: book-guest without a price and with price 7
- Then: both are 2xx, and the events have the prices 0 and 7
- Old code: the event missed a required field

**`R10-7.refused-command-before-a-failing-one`** (R10-7, live, core)

- Given: the `courses` example where an invoice of 100 or more breaks an invariant and add-notice fails twice with an error that counts
- When: a booking for 500, then the policy runs
- Then: no invoice, one notice, the policy is `running` with 0 attempts
- Old code: a retry that stopped at the refused first command, or halted on it

**`R10-9.stored-open-value-passes-a-policy`** (R10-9, live, core)

- Given: the `courses` example where seat-booked, raise-invoice and invoice-raised have an open field `details`; a stored booking with `details` `{"$kind": "x", "n": 2}`
- When: the policy runs
- Then: the invoice has the same `details`; the policy is `running` with 0 attempts
- Old code: the policy halted on an event that was stored before the check existed

### Proposal 0006 (84 tests)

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
- Then: both are listed with the command `{id: "loan-watch:l1:1:0", type: "charge-fine"}` and attempts 3, the first with the error `unknown`, the second with `boom`; nothing is sent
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
- When: the read store refuses the step of a `loan-renewed` event of that instance twice (a validator on `pm_loan_watch` that refuses the new `position` and lets the counts through) and takes it on the third try, after the validator is gone
- Then: `/health` never lists the instance in `haltedProcesses`; `ops status` exits 0; `position` is the position of the event; `stepFailures` and `failingStep` are absent
- Old code: the event halted on its first failure (2 + 1)

**`R3-12.third-failure-of-one-step-halts`** (R3-12, blackbox, core)

- Given: the same instance with `stepFailures: 2`, `failingStep: "event:<id>"`, where <id> is the event about to be handled
- When: the read store refuses the step of that event (a validator on `pm_loan_watch` that refuses the new `position`)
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

**`R6-6.refused-commit-counts-on-instance`** (R6-6, live, core)

- Given: a validator on `pm_loan_watch` that refuses `position` 2; then one that refuses the instance `t1` without its timer `remind`, beside the instances t1 and t2, both due
- When: RENEWED(2) is handled on BASE; four ticks run
- Then: the handling ends normally; the instance has `position` 1, `stepFailures` 3, `failingStep` `event:2` and a halt with attempts 3 on the event 2, which is parked. `t1` is halted with attempts 3 on `timer:remind` and keeps its arming; the command of t2 is sent
- Old code: a refused commit counted on the subscription and halted every instance

**`R6-6.refused-count-goes-to-the-subscription`** (R6-6, live, core)

- Given: a validator on `pm_loan_watch` that refuses every write of `l1`
- When: the first event of `l1` is handled
- Then: the handling fails with an error that counts (not a transient one), so the subscription counts and halts; nothing is stored for `l1`
- Old code: the write of the count was repeated for ever

**`R6-6.unreadable-record-holds-up-nobody`** (R6-6, live, core)

- Given: three instances: one no step can read (`timers: {remind: null}`, no `nextDue`), one with `outbox: [CHARGE]`, one whose `remind` is due
- When: the engine starts
- Then: both commands are sent; the unreadable instance is listed as halted with attempts 3
- Old code: one bad record ended the tick, so no timer fired and nothing was sent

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
- Then: the record has what an event step writes (section 8: `state`, `position` of the renewal, `retired`, `retiredAt`, `timers` with an armed `remind`, `nextDue`); `outbox` and `halted` may still be missing; nothing halts
- Old code: a missing field was an error, or a missing position passed the event over

**`S7.older-record-without-next-due-fires`** (§7, blackbox, core)

- Given: the `library` stack, worker stopped; the planted record of an open loan has `timers: {remind: {armingId: "a1", due: "2020-01-01T00:00:00.000Z"}}` and no `nextDue`
- When: the worker starts
- Then: within 60 s the loan has a `borrower-reminded` event, and 5 s later it is still the only one; `timers.remind` is gone
- Old code: the tick looks for `nextDue` alone and never found the record

**`S7.tick-loads-only-due-instances`** (§7, live, core)

- Given: 500 instances with `nextDue` 2099-01-01 and one whose `remind` is due
- When: one tick runs with a counter on the records the read store returns
- Then: 1 record is loaded and its timer fires
- Old code: the tick read every instance

**`S7.tick-has-its-indexes`** (§7, blackbox, core)

- Given: the `library` stack
- When: the indexes of `app.pm_loan_watch` are read after the boot
- Then: one starts with `nextDue`; one finds the instances that owe a command: its first key is `outbox`, a path below it, or a field the generator keeps for that, or it is a partial index with any key that holds only the instances with a command in `outbox`. No other index is required
- Old code: every tick scanned the collection

**`P0006-6.sent-command-is-not-repeated-after-a-crash`** (0006 §6, live, core)

- Given: BASE with `outbox: [CHARGE]`; a `fine-charged` event with the causation id `loan-watch:l1:1:0` is already stored; the same again with a command that its own event does not forbid (`renew-loan`)
- When: the dispatch runs
- Then: the outbox is empty; there is still one `fine-charged` event, and one `loan-renewed` in the second case; `failures` absent
- Old code: the command was sent again and charged a second fine

**`P0006-7.timer-fires-once-and-the-instance-retires`** (0006 §7, blackbox, core)

- Given: the `trials` stack
- When: POST /billing/start-trial with `{plan: "pro", paid: true}`
- Then: no `moved-to-free-plan` event in the first 2 s; exactly one after 3 s counted from the time of the event; the instance is `retired: true` with `timers` {} and an empty outbox; no second one comes
- Old code: the delay was counted from the handling, or the timer fired again at the next tick

**`P0006-4.first-deployment-ignores-history`** (0006 §4, blackbox, core)

- Given: the `trials` stack; a trial that ended long ago is in the event store before any role of the app starts for the first time
- When: api and worker start; then a new trial starts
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
- When: the engine runs until it has begun 4 ticks and the due timers have fired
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
- Old code: a position stored apart from the outbox, or a command dropped before its answer, lost or repeated an effect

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

**`R8-4.far-timer-does-not-spin`** (R8-4, live, core)

- Given: an instance whose `remind` is due in 30 days; in a second run none
- When: the engine runs for 3 s with a counter on the reads of the read store
- Then: the run with the timer makes less than five times the reads of the run without it
- Old code: the wait went over the limit of 32-bit timers, so it ended at once, again and again

**`R8-5.failed-background-read-is-survived`** (R8-5, live, core)

- Given: the running engine; the read of the next due time fails, in turns with a lost connection and with another error
- When: an event arms `remind` for 1.2 s later; after two failures the reads work again
- Then: the process goes on, the failure is logged, and the timer fires within 8 s
- Old code: the failure had no handler and ended the process

**`V.arming-id`** (§3 process.arming_id, vector, core)

- Given: `vectors/arming-id.json`, read from this folder or a byte-equal copy
- When: the generator's `process.arming_id` gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: the id was random, so a replay armed with another one

**`R11-1.stored-event-comes-before-a-due-timer`** (R11-1, live, core)

- Given: the `library` example; `loan-opened` with `remindAt` in 2020 and `dueAt` in 2099 is stored for l1 and l2, and `loan-returned` for l1, all before the worker starts; handling `loan-returned` takes 2.5 s
- When: the feed and the engine of loan-watch run
- Then: one `remind-borrower`, for l2; none for l1, and one `shelve-copy` for the copy of l1
- Old code: the timer of l1 fired while its return was stored but not applied

**`R11-1.repaired-instance-applies-its-inbox-first`** (R11-1, live, core)

- Given: BASE with `state: {id: "l1", copyId: "c1"}`, `timers: {remind: DUE}`, `nextDue` = the due time of DUE, `parked: true`; the inbox holds `l1:2` with a `loan-returned` of l1
- When: four ticks
- Then: one command, `shelve-copy`; the instance is retired and has no timer
- Old code: the tick fired the timer first, and a reminder for a returned loan went out

**`R11-1.replay-fires-nothing-early`** (R11-1, live, core)

- Given: the `library` example; `loan-opened` with `remindAt` in 2020 and `dueAt` in 2099 for 300 loans, then `loan-returned` for each of them; nothing is applied yet
- When: the feed and the engine of loan-watch run until 300 `shelve-copy` were sent
- Then: no `remind-borrower`; 300 different copies
- Old code: hundreds of timers fired before the feed had read the events that take them back

**`R11-1.timer-fires-under-steady-traffic`** (R11-1, unit, core)

- Given: BASE with `timers: {remind: DUE}`; the newest position is 100 and grows by 10 between two ticks, and the feed is always 15 behind it
- When: six ticks
- Then: the timer fires in the third tick, once; the newest position was asked for once
- Old code: a comparison with the newest event of the moment never lets a timer fire

**`R11-1.halted-feed-fires-no-timer`** (R11-1, unit, core)

- Given: BASE with `timers: {remind: DUE}`; a second instance l2 with `outbox: [CHARGE]`; the newest position is 9 and the feed is `running` and stands at 8
- When: four ticks; then the feed stands at 9, one tick; then the timer again, and the read of the newest position fails as an outage, one tick
- Then: `charge-fine` only; then `remind-borrower` too; the last tick fires nothing and throws nothing
- Old code: timers fired against a state that was days old

**`R11-1.restored-event-store-fires-no-timer`** (R11-1, unit, core)

- Given: BASE with `timers: {remind: DUE}`; the feed is `running` and has reached 7; the newest position is 1, then none, as after a restore
- When: four ticks with 1, four with none; then the newest position is 7 and the feed is `retrying`, four ticks; `halted`, four ticks; `running`, four ticks
- Then: nothing is sent until the feed is `running` with the newest position 7, then one `remind-borrower`; nothing throws
- Old code: only `reached < newest` was looked at: after a restore the timer fired into the restored store, from a feed that had halted
- Also black box: the `trials` stack; a trial with a timer due in 60 s is started, the worker has handled everything. Under the running worker the event store is set back to its first event (PostgreSQL: the later rows are deleted; EventSourcingDB: its container gets a copy of the data directory from then). 60 s after the due time the event store has no event the worker wrote, the record of the trial still has its timer and owes nothing (the trial is gone, so a command of the timer would be refused and leave no event), and the subscription of the manager is `retrying` or `halted`

**`R11-1.event-between-the-two-reads-is-no-restore`** (R11-1, unit, core)

- Given: BASE with `timers: {remind: DUE}`; the feed is `running` and has reached 7; while the newest position is read, which answers 7, event 8 is stored and handled, so the feed stands at 8 when the answer comes
- When: two ticks
- Then: the timer fires, once
- Old code: `reached` was read after `newest`, so steady traffic looked like a restore and held the timers up

**`R11-3.random-arming-id-stays-valid`** (R11-3, unit, core)

- Given: BASE with `timers: {remind: {armingId: "6f9619ff-8b86-4d01-b42d-00cf4fc964ff", due: "2020-01-01T00:00:00.000Z"}}`
- When: three ticks
- Then: one `remind-borrower`, no timer left
- Old code: never failed: a check that stored armings of an older release go on

**`R11-9.event-without-the-correlation-field-is-passed-over`** (R11-9, live, core)

- Given: the `library` example; three stored `loan-renewed` whose `id` is absent, null and an empty text, then a `loan-opened` of l1; an instance with the key "" is there already
- When: the feed of loan-watch runs
- Then: `running` with attempts 0 and three warnings; there is an instance l1, and the one with the key "" is unchanged
- Old code: the events of all customers landed in one instance, or the feed halted on the schema

**`R11-13.skipped-start-is-no-start`** (R11-13, live, core)

- Given: the `library` example; the reaction to the `loan-opened` of l1 fails for good, so the instance is halted
- When: `ops skip-instance` with the event; `loan-renewed` of l1 with a due `remindAt`; then `loan-opened` of l1 again
- Then: after the renewal there is no timer and no command; after the second start `remind` is armed
- Old code: the instance took the renewal as if it had started, with an empty state

**`R11-13.null-position-is-an-older-record`** (R11-13, live, core)

- Given: the `library` example; three instances of loan-watch, `{_id, state: {id}}` without `position`, the same with `position: null`, and one with `position: -1`
- When: `loan-renewed` with `remindAt` in 2099 for each
- Then: the first two have `remind` armed and the position of their event; the third is as before
- Old code: missing and null were read as -1, so a running instance of an older release took no event any more

**`R11-13.timer-keeps-a-missing-position`** (R11-13, live, core)

- Given: the `library` example; two instances of loan-watch with a due `remind`, one without `position`, one with `position: null`
- When: the due timers fire, then `loan-renewed` with `remindAt` in 2099 for each
- Then: each timer sends `remind-borrower` once and `position` is still missing or null; after the renewal each has `remind` armed for 2099 and the position of its event
- Old code: the firing timer wrote -1, so the live instance looked as if it had never started and ignored its next event

### Proposal 0007 (23 tests)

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

**`R10-11.sixteen-lost-races-name-the-boundary`** (R10-11, live, core)

- Given: the `users` example app; a rival registers and removes `a@x` before each write
- When: POST /identity/register-user with `a@x`
- Then: 409 CONCURRENT_WRITE, message `register-user lost 16 concurrent writes on one-user-per-email`, `details` `{errorCode, command, boundary}`; 16 tries; nothing stored by the command
- Old code: gave up after 3 tries, although seats were free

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

**`R9-5.bound-command-writes-its-own-stream`** (R9-5, live, core)

- Given: the `courses` example with an open course
- When: book-seat for it; book-seat for a course that does not exist; book-seat for the first course and student again
- Then: 2xx with exactly `{id}`; `courses.enrolment.seat-booked` on `/enrolment/<id>` with `booking` equal to that id and `channel` `web`; 409 `book-seat breaks the-course-exists of booking`; 409 `one-seat-at-a-time` of `one-seat-per-student`
- Old code: a command without an aggregate had no code

**`R9-5.last-seat-goes-to-one-of-eight`** (R9-5, live, core)

- Given: the `courses` example with a course of one seat
- When: four book-seat and four book-guest for eight students at once; the first append of each is held back until all eight have read the boundary
- Then: one 2xx, seven 409 with INVARIANT_VIOLATION or CONCURRENT_WRITE, and one booking is stored
- Old code: each new stream was free, so every booking won

**`R9-6.each-free-standing-event-inserts-its-row`** (R9-6, live, core)

- Given: the `courses` example
- When: book-guest and then book-seat, and the projection `bookings` runs
- Then: two rows, each with the id its command answered
- Old code: only the anchor event inserted, the other one updated a row that was not there

**`R9-16.repeated-create-is-recognised-first`** (R9-16, live, core)

- Given: the `courses` example with a boundary that allows one `invoice-raised` for each student
- When: the policy handles the same booking twice; then the student gives the seat back and books again
- Then: the repeat sends no warning and stores nothing; the second booking is refused by the boundary with one warning and has a notice; one invoice and two notices in all
- Old code: the repeat met its own first write in the boundary and was refused

**`R10-2.boundary-judges-a-delete`** (R10-2, live, core)

- Given: the `courses` example where close-course is a `delete` and a boundary asks that nobody has a seat in a closed course
- When: close-course with one booked seat, then release-seat and close-course again
- Then: 409 INVARIANT_VIOLATION of that invariant, then 200
- Old code: an exemption for the invariants of the aggregate that also switched off the boundaries

**`R10-2.allowed-command-repairs-a-boundary`** (R10-2, live, core)

- Given: the `courses` example, whose release-seat names `no-more-students-than-seats` in `allowed-while-broken`; a course of one seat with three stored bookings
- When: release of student 1, a booking by a fourth, release by somebody without a seat, release of 2 and of 3
- Then: 200, 409 of `no-more-students-than-seats`, 409 of `only-a-booked-seat-is-released`, 200, 200
- Old code: nobody could leave an overbooked course

**`R10-11.twenty-bookings-on-twenty-seats`** (R10-11, live, core)

- Given: the `courses` example with a course of 20 seats
- When: 20 bookings of 20 students at once, then one more
- Then: twenty times 200 and 20 stored bookings; the last one is 409 INVARIANT_VIOLATION
- Old code: most of them got CONCURRENT_WRITE while seats were free
- Also black box: the `courses` stack; the case as it is. The last booking is 409 `book-seat breaks no-more-students-than-seats of seats-of-a-course`, and 20 `seat-booked` events of the course are stored

**`R10-12.one-read-for-all-boundaries`** (R10-12, live, core)

- Given: the `courses` example, where book-seat touches three boundaries
- When: one book-seat without a rival, with the reads of the boundary module counted
- Then: 200; the head is read once and the store is asked once
- Old code: one read of the head and one query per boundary

**`R10-15.every-character-of-a-key-is-data`** (R10-15, live, core)

- Given: the `users` example app
- When: register-user twice each with an e-mail that has a quote and ` || true || `, a backslash, a backslash before a quote, two backslashes, an apostrophe, a line feed, a carriage return, a tab, U+0001, a backspace and a form feed, the texts `\n`, `\u0041` and `${x}%_`, ü as one and as two code points, an emoji, U+2028
- Then: 200 and then 409 INVARIANT_VIOLATION each time, on both targets
- Old code: 400 on one target, or the second one was taken because the query found nothing
- Also black box: the `users` stack with one user of another address; the case as it is, and the event store holds one `registered` event with exactly each address

### Proposal 0008 (23 tests)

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

**`S3-rows.answers-hold-declared-columns-only`** (§3 rows, blackbox, core)

- Given: the `search` stack with one company
- When: GET /listing/find-companies without and with `q`, and GET /listing/find-companies-tuned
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

**`R10-23.parameter-name-is-plain-text`** (R10-23, live, core)

- Given: the `directory` example
- When: find-companies with a parameter named `__proto__`, `constructor`, `branch[]`, `branch[$ne]`, `branch.x`, `$where` and the empty name
- Then: 400 UNKNOWN_PARAMETER each time, `details.parameter` is the name as it was sent
- Old code: `__proto__` and the empty name were taken in silence, so the whole list came back
- Also black box: the `directory` stack; the case as it is, with the names percent-encoded

**`R17-112.lease-and-limits`** (R17-112, live, core, since 0.6.0)

- Given: a shelf model with `export: csv, json` and its auth file
- When: a worker is killed in the middle of an export job, then another starts; one caller opens a fourth job
- Then: the job loses its lease, runs again and ends; the fourth open job is 429 EXPORT_JOBS_BUSY
- Old code: the app had no background exports

**`R17-113.pg-needed`** (R17-113, live, core, since 0.6.0)

- Given: a shelf model with `export: csv, json` and its auth file on the EventSourcingDB target
- When: the app boots without `PG_URL`
- Then: boot exits 78
- Old code: the app had no background exports

**`R17-113.sealed-at-rest`** (R17-113, live, core, since 0.6.0)

- Given: a shelf model with `export: csv, json` and its auth file with a personal field
- When: an export is stored, then its key leaves the ring
- Then: the stored file holds no joined personal value; the file answers 410 after the key is gone
- Old code: the app had no background exports

**`R17-116.cells-vector`** (R17-116, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/cells.json`
- When: each value is written to its cell and read back
- Then: each JSON value and its cell match both ways
- Old code: the app had no export

**`R17-117.keyset-and-snapshot`** (R17-117, live, core, since 0.6.0)

- Given: a shelf model with `export: csv, json` and its auth file with 2500 rows
- When: an export runs while rows arrive
- Then: it reads every row once in key order; without a snapshot `snapshot` is false
- Old code: the app had no export

**`R17-118.pdf`** (R17-118, live, core, since 0.6.0)

- Given: the vector file `vectors/0.6/pdf-values.json` and the export and import example app (`0008-export-import`)
- When: values, a long table, a record template and the example's PDF are printed in a locale
- Then: values print in the form of their locale; column titles repeat on each page, no row is split, pages are numbered; the text holds title, header, column titles and rows in the asked locale, `empty` without rows
- Old code: the app had no PDF export

### Proposal 0009 (22 tests)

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
- Then: 400 INVALID_PARAMETER for `near`; 0 reads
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
- When: the request has `districts=ML`; in the hook the second company moves to SP. Once with a word, once with `sort=distance&near=<a point>` and no word
- Then: two items each time; total 3 and the facets as scored
- Old code: a row of another district was on the page

**`R7-5.removed-row-leaves-the-page`** (R7-5, live, core)

- Given: the `search` example app with three companies in ML that match the word of the query; a hook between the scoring and the read of the page
- When: in the hook the row of the second company is removed and the third one gets a new description that still matches
- Then: two items and two hits, the third company with its new description; total 3
- Old code: an empty item, or an error

**`R8-13.deep-near-page-answers`** (R8-13, live, core)

- Given: the `0009-search-index` app with 210 000 rows; row n has an id of 47 characters that ends in n with 6 digits and lies n x 0.000001 degrees north of the point
- When: GET /listing/find-companies with `near`, `sort=distance`, `pageSize` 50 and `page` 1, then 4 000
- Then: 200 with `total` 210 000 and the rows 0 to 49, then 199 950 to 199 999, in order
- Old code: the read store refused to build a document above 16 MB, and the answer was 500

**`R11-26.vocabulary-above-16-mb-starts`** (R11-26, live, core)

- Given: the `search-index` example app; 200 rows with 100 different words of 1 000 letters each, 20 MB; no mark of the derived fields, and then the mark of this release with an emptied vocabulary
- When: the worker upgrades and reconciles its rows, as at boot
- Then: it ends both times, and the vocabulary has all 20 000 words
- Old code: `distinct` answered one document, so the worker waited at boot for ever

**`R12-1.row-without-a-point-comes-last`** (R12-1, live, core)

- Given: the `0009-search-index` app with five rows in `rm_companies` that all have the word `stahl` in their name: c3 and c1 with a point (c3 nearer to the point of the request), c2 without both geo fields, c4 with the latitude null, c5 with the longitude missing. The point of the request is `0.5,7`, so that a null read as 0 would be the nearest
- When: `find-companies` with `near` and `sort=distance`, once without `q` and once with `q=stahl`, with `pageSize=50` and then with `pageSize=2` and the pages 1 to 3; `find-companies` with `near` and `sort=name`
- Then: 200 each and `total` 5. By distance the ids are c3, c1, then c2, c4 and c5 by the next sort field and the key, and the pages together are the same list. The hits of c3 and c1 have `distance`, the other three have none
- Old code: the missing number was read, and the answer was 500, or the row came first as if it lay at 0,0

### Proposal 0010 (26 tests)

**`R4-4.cut-off-answer-retries-one-key-and-halts`** (R4-4, live, core)

- Given: the `external-systems` example app; the mail receiver answers status 201 with the body `{"trunca` and then resets the connection
- When: one company is listed; after the halt `ops skip` passes the event over, the receiver answers 201 `{}`, and a second company is listed
- Then: `handler_send_welcome_mail_1` halts with attempts 3 and an error that ends with `POST /smtp/email: broken-answer`; every request of the first event carries the Idempotency-Key `handler_send_welcome_mail_1:<event id>:0`; afterwards the subscription is `running` and the second event was delivered under one other key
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
- Then: the attempt ends 10 s after it began at the earliest and before 19 s, and is a failed attempt (R4-4)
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

**`R9-4.handler-constraint-stops-the-call`** (R9-4, live, core)

- Given: the `0010-external-systems` example where the event handler has the FEEL constraint `email != ""` with the name `reachable`
- When: a company without and one with an address are listed, then the handler runs
- Then: one call, for the second one; one info line names `reachable`; the handler is `running`
- Old code: constraints of an event handler were not looked at

**`R9-9.path-value-is-one-segment`** (R9-9, live, core)

- Given: the `0010-external-systems` example with the path `/smtp/{list}/mails` and `list` from `event.name`
- When: a company with the name `a/b?c=1#d ü%` is listed
- Then: the path of the call is `/smtp/a%2Fb%3Fc%3D1%23d%20%C3%BC%25/mails`
- Old code: the value changed the path or the query

**`R9-9.path-value-that-leaves-the-path-counts`** (R9-9, live, core)

- Given: the `0010-external-systems` example with the path `/smtp/{list}/mails` and `list` from `event.name`
- When: a company with an empty name is listed, then one with `.`, then one with `..`
- Then: each time no call is made and the handler is `halted` with attempts 3
- Old code: the call went to another path

**`R9-20.answer-is-not-logged`** (R9-20, live, core)

- Given: the `0010-external-systems` example; the receiver answers 201 with a JSON text of more than 5000 characters
- When: a company is listed and the handler runs
- Then: the log has the status and neither the credential, the address of the mail nor any text of the answer
- Old code: the whole answer was logged

**`R9-20.logged-answer-is-cut`** (R9-20, live, core)

- Given: the `0010-external-systems` example with `response: { log: true }` on the call; the receiver answers 201 with a JSON text of more than 5000 characters
- When: a company is listed and the handler runs
- Then: the log has the first 2000 characters of the answer and no more, and not the credential
- Old code: the answer had no limit

**`R10-3.webhook-values-are-checked`** (R10-3, live, core)

- Given: the `external-systems` example where `amount` of settle-payment has the minimum 1
- When: a signed webhook with the amount 0, then with 1
- Then: 400 INVALID_INPUT, then 200; one event is stored
- Old code: a webhook took what the command route refuses

**`R10-5.redirect-is-not-followed`** (R10-5, live, core)

- Given: the `external-systems` example; the receiver answers 301, 302, 303, 307 and 308 with the address of a second receiver
- When: one call each, then one company is listed while it answers 308
- Then: each call fails with `HTTP <status>` and is not transient; the handler halts after 3 attempts; the second receiver gets no request
- Old code: body and credential went to the address in the answer
- Also black box: the `external-systems` stack; the mail receiver answers 301, 302, 303, 307 and then always 308, each with the address of a second receiver. One company is listed: `handler_send_welcome_mail_1` halts at its event with attempts 3 and an error that ends with `POST /smtp/email: HTTP 308`; the second receiver gets no request

**`R10-6.failed-call-names-one-word`** (R10-6, live, core)

- Given: a call with a path hole; a closed port, a host name that does not exist, a TLS call to a plain port, a connection reset before the status line, a 201 cut off in its body, a whole 500
- When: one call each; then one company is listed while the mail receiver answers 500
- Then: the texts end with `refused`, `dns`, `tls`, `reset`, `broken-answer` and `HTTP 500` after `<system>.<capability> POST <path with its hole>: `; the first four are transient; the halt has the same form, and neither it nor a log line has the filled path, the credential or the address of the mail
- Old code: the halt showed the text of the HTTP client with the filled URL

**`R10-8.webhook-repeat-is-known-to-the-event-store`** (R10-8, live, core)

- Given: the `external-systems` example, with settle-payment as a `create`, and in a second run as a `mutate` of a stored payment
- When: the same signed webhook eight times at once; then every note of the read store about inbound calls is removed and it comes once more
- Then: 200 each time and one event in all
- Old code: two calls at once, or a crash before the note, wrote the event twice or answered 409
- Also black box: the `external-systems` stack, whose webhook creates a payment, and the `library` stack, whose webhook changes a stored fine; 3 rounds each. The same signed webhook eight times at once, then every document of the `inbound` collections in `app` is removed and it comes once more: 200 with the same body each time and one event in all

**`R11-7.overloaded-receiver-is-transient`** (R11-7, live, core)

- Given: the `external-systems` example app; the mail receiver answers 429, 502, 503 and 504 in turn, one of them cut off
- When: one company is listed; after 12 answers the receiver answers 201
- Then: the subscription shows `retrying` with attempts 0, never `halted`; then the mail is delivered, with one Idempotency-Key for all calls
- Old code: three answers of a proxy during a deploy halted the handler
- Also black box: the `external-systems` stack; the mail receiver answers 429, 502 (cut off inside the body), 503 and 504 in turn, twelve times, then 201. One company is listed: the handler is never `halted` and shows `retrying` with attempts 0; the 13 calls have one Idempotency-Key; afterwards it is `running`

**`R11-7.counting-answer-makes-the-call-count`** (R11-7, unit, core)

- Given: a call with `retry.times` 3; the receiver answers 500, 503, 503; in a second run 503, 503, 301
- When: one call each
- Then: neither failure is transient
- Old code: the last answer alone decided

**`R11-24.call-without-its-key-is-not-sent`** (R11-24, live, core)

- Given: the `external-systems` example app and a recording server for both systems
- When: `POSTBOX_API_KEY` is unset, then empty; `PSP_BASE_URL` is unset; then a company is listed while the key is empty; then the key is set and `ops retry`
- Then: the errors `postbox.send-transactional-template POST /smtp/email: POSTBOX_API_KEY is not set` (twice) and `psp.create-charge POST /charges: PSP_BASE_URL is not set`; the handler halts after 3 with that error, and the server saw no request; after the retry it saw exactly one
- Old code: the call was sent to the real system with an empty key

### Proposal 0011 (19 tests)

**`R15-10.key-rotation`** (R15-10, live, core, since 0.4.0)

- Given: the app in `issuer` mode against an issuer container
- When: the issuer starts signing with a new `kid` and a token with it is sent
- Then: a new `kid` from the issuer container passes without a restart
- Old code: a new key needed a restart, and every token failed until then

**`R15-11.not-ready-without-keys`** (R15-11, live, core, since 0.4.0)

- Given: the app in `issuer` mode, the issuer down
- When: the app starts
- Then: issuer down at boot: `/health/ready` 503 STARTING
- Old code: the app reported ready and refused every token

**`R15-63.insecure-issuer-tests-only`** (R15-63, live, core, since 0.4.0)

- Given: an app in `issuer` mode with a plain HTTP issuer
- When: it starts with `AUTH_ISSUER_INSECURE=true` without and with `DEV_CONSOLE=true`
- Then: `AUTH_ISSUER_INSECURE=true` without `DEV_CONSOLE=true` exits 78; with it the app is ready
- Old code: a test switch could turn off TLS in production

**`R16-47.forget-ends-token`** (R16-47, live, core, since 0.5.0)

- Given: the early token end example app (`0011-early-token-end`) in `issuer` mode with the test issuer
- When: the subject of a live token is forgotten, then the token and a token with `iat` one second after `not_before` are used
- Then: the live token is 401; the later one passes
- Old code: a provider token of a forgotten person stayed valid until its `exp`

**`R16-47.acting-both-subjects`** (R16-47, live, core, since 0.5.0)

- Given: the early token end example app (`0011-early-token-end`) in `issuer` mode with the test issuer
- When: a row is written for the real person behind an acting token
- Then: the acting token is 401
- Old code: an acting token outlived the end of its real person

**`R16-48.ops-token-end`** (R16-48, live, core, since 0.5.0)

- Given: the early token end example app (`0011-early-token-end`) in `issuer` mode with the test issuer
- When: `ops token-end` runs twice for one subject
- Then: the first writes the row; the second keeps the later time
- Old code: an operator could not end a subject's tokens at once

**`R16-49.backchannel`** (R16-49, live, core, since 0.5.0)

- Given: the early token end example app (`0011-early-token-end`) in `issuer` mode with the test issuer and `logout.backChannel: true`
- When: a valid logout token, then its replay, one with `nonce`, one with `sid` only and one with a wrong `aud`
- Then: the valid one ends the subject's tokens; the others are 400 LOGOUT_TOKEN_INVALID
- Old code: a logout at the provider left the app's tokens valid

**`R17-140.host-config`** (R17-140, unit, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: the hosts are read with an empty host variable, an HTTP issuer outside dev mode and a doubled `{tenant}`
- Then: each stops the boot with `Misconfigured` naming the host; HTTPS, and HTTP with AUTH_ISSUER_INSECURE, pass
- Old code: the app had no host platforms

**`R17-141.source-by-iss`** (R17-141, live, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: an own token, a host token and a token whose `iss` is of no source
- Then: the own and the host token pass; the unknown `iss` gets the one 401 body
- Old code: the app had no host platforms

**`R17-142.host-key-rotation`** (R17-142, live, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: the host signs with a new key under a new `kid`, then its key refresh fails
- Then: the new key is picked up without a restart; the failed refresh shows `degraded`
- Old code: the app had no host platforms

**`R17-143.host-token-checks`** (R17-143, live, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: host tokens with the `iss` of another organisation, of an unlisted organisation, with `act`, and with a wrong `aud`
- Then: each gets the one 401 body
- Old code: the app had no host platforms

**`R17-145.host-factor`** (R17-145, live, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: a host token calls a `needs-factor` door, with and without `claims.factor`, and with `amr` mfa
- Then: without the factor rule it is 401 FACTOR_REQUIRED; with it and `amr` mfa it passes
- Old code: the app had no host platforms

**`R17-146.link-doors`** (R17-146, unit, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: the app is generated
- Then: the six link commands, their bodies, answers and events are there; no event field holds a code or a hash
- Old code: the app had no host platforms

**`R17-147.code-shape`** (R17-147, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/link-code.json`
- When: a code is made from each case's random bytes, shown, hashed and read back as typed
- Then: each gives the listed code, its shown form and its hash; lower case and hyphens read alike; the listed bad codes read as none
- Old code: the app had no host platforms

**`R17-148.link-rate`** (R17-148, unit, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: the app is generated with rate limits
- Then: both complete doors take HOST_LINK_RATE, 10 per hour per caller, under their door names; the other link doors have no limit; the contract names it
- Old code: the app had no host platforms

**`R17-152.health-lines`** (R17-152, live, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer without FRAME_ANCESTORS
- When: `/health` is read
- Then: it lists the hosts with the health of their keys and says `framing: denied`
- Old code: the app had no host platforms

**`R17-155.catalog-hosts`** (R17-155, unit, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: the 1003 catalog is read
- Then: it lists each host with its name, audience and the health of its keys
- Old code: the app had no host platforms

**`R17-155.openapi-hosts`** (R17-155, unit, core, since 0.6.0)

- Given: the host platforms example app (`0011-host-platforms`) with a test host issuer
- When: `openapi.json` is read on both targets
- Then: it has one `openIdConnect` scheme per host beside the own; every gated operation accepts either
- Old code: a client could not know the host sign-in

**`R17-157.lint-codes-hosts`** (R17-157, unit, core, since 0.6.0)

- Given: one fixture model per host lint code, and the todo example
- When: each is linted
- Then: each of 0011-E3 to E7 and W1 is raised by its fixture; a model without `hosts` raises none
- Old code: the app had no host platforms

### Proposal 0012 (12 tests)

**`R15-47.upload-size`** (R15-47, live, core, since 0.4.0)

- Given: the `0012-uploads` example app with a local file store
- When: an upload one byte above its limit
- Then: 413 at the limit with no file stored
- Old code: the whole file was read into memory before the limit was checked

**`R15-48.upload-kind`** (R15-48, unit, core, since 0.4.0)

- Given: the kind detection; the signatures of 0012 section 2
- When: each signature, and an `.exe` renamed to `.png`
- Then: the signatures of 0012 §2 detect each kind; a renamed `.exe` is 415
- Old code: the file name decided the kind

**`R15-49.pending-files`** (R15-49, live, core, since 0.4.0)

- Given: the `0012-uploads` example app with a local file store
- When: a command with a file is refused, and a pending file is left by a crash; the app starts
- Then: a refused command leaves no file; a pending file from a crash is swept at boot
- Old code: refused uploads filled the disk

**`R15-50.file-read-access`** (R15-50, live, core, since 0.4.0)

- Given: the `0012-uploads` example app with a local file store, files of two tenants and one public file
- When: tenant B reads A's file, and anyone reads the public file without a token
- Then: another tenant's file is 403; a public file answers without a token
- Old code: a file id was enough to read any file

**`R15-65.file-column-mark`** (R15-65, unit, core, since 0.4.0)

- Given: the file read check and the lint
- When: a marked column that was renamed is asked; an unmarked column fed from an upload field is linted
- Then: the file check reads the marked columns, a renamed marked column included; an unmarked column fed from an upload field is 0012-E7
- Old code: the check guessed file columns by name

**`R15-66.create-file-subject`** (R15-66, live, core, since 0.4.0)

- Given: the `0012-uploads` example app with a local file store with a personal upload on a create
- When: the create is sent without an id, then the record is forgotten
- Then: a personal file of a create without an id lies under the minted record id, and forget of the record deletes it
- Old code: the file lay under no record and survived the forget

**`R16-1.scan-before-id`** (R16-1, live, core, since 0.5.0)

- Given: the safe downloads example app (`0012-safe-downloads`) with `UPLOAD_SCAN` set to a running scanner
- When: an upload of the EICAR test file on a door whose normal field is bad
- Then: the answer is 400 from the field check before the scan, and no file is pending
- Old code: the file was scanned and stored pending before the field check refused the command

**`R16-50.download-headers`** (R16-50, live, core, since 0.5.0)

- Given: the safe downloads example app (`0012-safe-downloads`)
- When: a PDF and a PNG are read
- Then: the PDF carries `attachment` with `<id>.pdf`, the PNG none; both carry FILE_CSP, `nosniff` and `Cross-Origin-Resource-Policy: same-origin`
- Old code: an uploaded HTML or PDF opened in the app's origin

**`R16-51.scan-verdicts`** (R16-51, live, core, since 0.5.0)

- Given: the safe downloads example app (`0012-safe-downloads`) with a scanner
- When: the EICAR file, a clean file, then the scanner stopped with `UPLOAD_SCAN_FAIL` `closed` and `open`
- Then: EICAR is 422 FILE_INFECTED with no file; the clean file is stored; a stopped scanner is 503 (closed) or stored with a warning (open)
- Old code: an infected file was stored and served to other users

**`R16-51.scan-settings`** (R16-51, unit, core, since 0.5.0)

- Given: the check of the scan settings
- When: a bad UPLOAD_SCAN and a bad UPLOAD_SCAN_FAIL
- Then: each exits 78 before any store opens
- Old code: a typo in the scanner address turned the scan off

**`R16-52.clamd-protocol`** (R16-52, unit, core, since 0.5.0)

- Given: the vector file `vectors/0.5/clamd.json`
- When: each input is framed and each answer read
- Then: the byte frames and the three answer kinds equal the vector
- Old code: an answer the adapter did not know was read as clean

**`R16-52.degraded-until-ping`** (R16-52, live, core, since 0.5.0)

- Given: the safe downloads example app (`0012-safe-downloads`) with the scanner down at boot
- When: the app boots, then the scanner starts
- Then: the app is ready with `uploads: degraded` and healthy after the first PONG
- Old code: a scanner that started late kept the app from starting

### Proposal 0013 (11 tests)

**`R17-4.annotations`** (R17-4, unit, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping)
- When: the model is linted with `runs` naming two commands, with `runs-over` without `runs`, and with the actor missing from the command's list
- Then: each is refused with its 0013 code; the plain model passes
- Old code: the app had no scheduled actor, and a wrong one was not caught

**`R17-5.cron-next`** (R17-5, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/cron.json`
- When: the next due time after each case's instant is computed
- Then: fields, ranges, steps, lists, either day field and Sunday as 0 and 7 give the listed time
- Old code: the app had no schedule to compute

**`R17-6.zone-gaps`** (R17-6, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/cron.json`
- When: the next due time is computed around the clock changes of Europe/Berlin and America/New_York
- Then: a skipped wall time runs after the gap, a repeated one once
- Old code: a job on local time ran twice in autumn or not at all in spring

**`R17-7.every-epoch`** (R17-7, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/cron.json`
- When: `every 15m` and `every 7h` are computed after several instants
- Then: each due time is a multiple of N minutes or hours since the epoch, the same after a restart
- Old code: an interval counted from the start of the worker moved with each restart

**`R17-8.no-catch-up`** (R17-8, live, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping) with `every 1m`
- When: a worker starts after a due time has passed, beside an api role
- Then: the worker runs nothing for the past due time; the api role never runs the scheduler
- Old code: the app had no scheduler

**`R17-8.no-overlap`** (R17-8, unit, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping)
- When: a due time comes while a run of the same actor is still going
- Then: that due time is skipped with one warning; other actors and later runs go on
- Old code: the app had no scheduler

**`R17-9.rows-before-sends`** (R17-9, unit, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping) with more rows than SCHEDULE_ROWS_MAX
- When: a run starts
- Then: every page of the query is read before the first send; the rows above SCHEDULE_ROWS_MAX wait for the next run
- Old code: the app had no scheduler

**`R17-10.two-workers`** (R17-10, live, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping) with `every 1m`
- When: two workers run on one store for several due times
- Then: each scheduled event is written once
- Old code: the app had no scheduler

**`R17-11.never-halts`** (R17-11, unit, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping)
- When: a run meets a refused row, a failed row and a transient row
- Then: the three are counted and the next row is still sent
- Old code: the app had no scheduler

**`R17-12.run-line-and-health`** (R17-12, live, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping) with a row that fails
- When: a clean run, a failed run and another clean run
- Then: each run ends in its log line with the counts; after the failed run `/health` lists `schedule:<actor>` under `degraded` until the next clean run
- Old code: the app had no scheduler

**`R17-15.mapping-refusal`** (R17-15, unit, core, since 0.6.0)

- Given: a help desk model whose system actor closes each open ticket once a night (`runs: close-ticket`, `runs-over: open-tickets`, a mapping)
- When: the mapping gives a body that fails the command's checks, or names a field the command does not declare
- Then: the row is refused and counted; nothing is written for it
- Old code: the app had no scheduler

### Proposal 0014 (4 tests)

**`R17-16.template-file`** (R17-16, unit, core, since 0.6.0)

- Given: the mail content example app (`0014-mail-content`)
- When: a `*.mail.yaml` file that no call names is added
- Then: the model is refused with 0014-E1; a file a call names is not read as wiring
- Old code: the app had no mail template, and the wiring lint read every YAML file

**`R17-19.hole-text`** (R17-19, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/mail-holes.json`
- When: each case's event fills the template's holes
- Then: null, numbers, dates, lists, a line break in a subject and the HTML escapes give the listed subject, text and html
- Old code: the app had no mail template

**`R17-21.sender-env`** (R17-21, live, core, since 0.6.0)

- Given: the mail content example app (`0014-mail-content`) with its sender set to an unset `${NAME}`
- When: a mail is due
- Then: it is not sent and counts as failed with `<NAME> is not set`
- Old code: the app had no mail template

**`R17-22.erased-hole`** (R17-22, unit, core, since 0.6.0)

- Given: the mail content example app (`0014-mail-content`)
- When: a mail is rendered from events of an erased and of a kept data subject
- Then: the erased personal value renders empty, the kept one renders its value
- Old code: the app had no mail template

### Proposal 0015 (26 tests)

**`R17-49.deliverable-set`** (R17-49, unit, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`)
- When: `delivers` is put on events, in the domain list, on a command, and with an unknown name
- Then: exactly the named types are deliverable; on a command it is 0015-E3; an unknown name is 0015-E1
- Old code: the app had no outbound webhooks

**`R17-49.no-delivers-same-app`** (R17-49, unit, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with every `delivers` removed
- When: the app is generated
- Then: it is the app the generator makes without the webhooks part, byte for byte
- Old code: the app had no outbound webhooks

**`R17-50.webhook-actors`** (R17-50, unit, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`), and a notification-only `delivers` list
- When: the model is generated with and without `webhook-actors`, with `anonymous`, and without `auth.yaml`
- Then: `webhook-actors` makes and gates the doors; `delivers` without it is 0015-E4; `anonymous` and a missing `auth.yaml` refuse the generation
- Old code: the app had no outbound webhooks

**`R17-51.pg-needed`** (R17-51, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) on the EventSourcingDB target
- When: the app boots without `PG_URL`
- Then: boot exits 78 and names the queue
- Old code: the app had no outbound webhooks

**`R17-52.registration-checks`** (R17-52, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: registrations with a bad url, an unknown or not deliverable type, a short secret, both secret kinds and a wrong `secretEnv` prefix
- Then: each is 400 with its rule
- Old code: the app had no outbound webhooks

**`R17-52.limit-per-tenant`** (R17-52, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: a tenant registers 21 subscriptions
- Then: the 21st is 409 LIMIT_REACHED
- Old code: the app had no outbound webhooks

**`R17-53.blocked-literal`** (R17-53, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: registrations for `https://127.0.0.1/`, `https://[::1]/`, `https://localhost/`, a plain `http` url and a host in WEBHOOK_PRIVATE_HOSTS
- Then: the first four are 400 `url`; the private host passes
- Old code: the app had no outbound webhooks

**`R17-54.secret-once`** (R17-54, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: a subscription with a minted secret is registered, then listed, read in `/_dev`, delivered to and logged
- Then: the secret is in the registration answer only, never in `GET /webhooks`, `/_dev`, an event or a log line
- Old code: the app had no outbound webhooks

**`R17-55.list-own-tenant`** (R17-55, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver and subscriptions of two tenants
- When: `GET /webhooks` is called
- Then: it lists the caller's tenant only, without secrets
- Old code: the app had no outbound webhooks

**`R17-56.delete-and-foreign`** (R17-56, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver and subscriptions of two tenants
- When: a subscription with pending rows is deleted; then delete and resume of a foreign id and of an unknown id
- Then: the pending rows are gone; the foreign id answers the same 403 as the unknown id
- Old code: the app had no outbound webhooks

**`R17-57.tenant-scope`** (R17-57, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver and subscriptions of tenants A and B
- When: a command on a record of tenant B
- Then: its event never reaches the subscription of tenant A
- Old code: the app had no outbound webhooks

**`R17-58.no-backfill`** (R17-58, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: an event is handled, then a subscription is registered
- Then: the subscription does not receive that event
- Old code: the app had no outbound webhooks

**`R17-58.replay-once`** (R17-58, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: `dev: replay` runs after an event was delivered
- Then: no second row is written for it
- Old code: the app had no outbound webhooks

**`R17-59.envelope`** (R17-59, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/webhook-envelope.json`
- When: the envelope of each case's event is built
- Then: it is byte equal to the listed envelope, with personal, secret and custom fields left out
- Old code: the app had no outbound webhooks

**`R17-60.blocked-address`** (R17-60, live, core, since 0.6.0)

- Given: the webhook sender with a name that resolves into WEBHOOK_BLOCKED_RANGES
- When: an attempt is sent
- Then: the attempt fails with `blocked` and nothing connects
- Old code: the app had no outbound webhooks

**`R17-60.no-redirect`** (R17-60, live, core, since 0.6.0)

- Given: the webhook sender with a target that answers 302 to a second target
- When: an attempt is sent
- Then: the redirect status is the result of the attempt, which fails; the second target gets nothing
- Old code: the app had no outbound webhooks

**`R17-60.signature`** (R17-60, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: an event is delivered
- Then: the signature header is the lowercase hex HMAC-SHA256 of the raw body; `Idempotency-Key` is the event id
- Old code: the app had no outbound webhooks

**`R17-61.delays`** (R17-61, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/webhook-delays.json`
- When: the wait before each attempt is computed
- Then: it is the listed wait
- Old code: the app had no outbound webhooks

**`R17-61.order-and-retry`** (R17-61, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver that answers 500 once, and the test clock
- When: two events are delivered
- Then: after the 500 the second event waits; the retry comes after 10 s; then both arrive in order
- Old code: the app had no outbound webhooks

**`R17-61.halt`** (R17-61, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver that always fails
- When: an event is delivered until `attempts` is used up
- Then: the subscription is `halted` and nothing more is sent
- Old code: the app had no outbound webhooks

**`R17-62.at-least-once`** (R17-62, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver
- When: the worker is killed after the receiver's answer and before the row's removal, then started again
- Then: it sends the same body, signature and key again
- Old code: the app had no outbound webhooks

**`R17-63.ops-retry-skip`** (R17-63, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver and a halted subscription
- When: `ops retry webhook:<id>`, then `ops skip` of a row that is not the head
- Then: the retry resumes the head row; the skip exits 1 WRONG_EVENT
- Old code: the app had no outbound webhooks

**`R17-64.health`** (R17-64, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver and a halted subscription
- When: `/health` is read
- Then: the webhook is listed under `webhooks.halted` and the status stays 200 `ok`
- Old code: the app had no outbound webhooks

**`R17-65.catalog`** (R17-65, unit, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`)
- When: the 1003 catalog is read
- Then: it lists the deliverable types with the data schema their envelope carries
- Old code: the app had no outbound webhooks

**`R17-66.openapi-webhooks`** (R17-66, unit, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`)
- When: `openapi.json` is read
- Then: its `webhooks` object has one POST per deliverable type with the envelope and the three headers
- Old code: a client could not know what the app delivers

**`R17-186.disable-after-halt`** (R17-186, live, core, since 0.6.0)

- Given: the outbound webhooks example app (`0015-outbound-webhooks`) with a test receiver and the test clock
- When: a subscription stays `halted` past WEBHOOK_HALT_RETAIN_MS, then is resumed
- Then: it is `disabled` and its rows are gone; the resume starts at the newest event
- Old code: the app had no outbound webhooks

### Proposal 0016 (10 tests)

**`R17-67.stream-door`** (R17-67, unit, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: the model is generated with and without `stream-actors`, and with a query `stream` in a context `events`
- Then: the stream route exists only with `stream-actors`; the query is 0016-E4
- Old code: the app had no event stream

**`R17-68.refusals-before-stream`** (R17-68, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: the stream door is called without a token, by a wrong actor, and with an empty rate bucket
- Then: each answers a JSON error, never an event stream
- Old code: the app had no event stream

**`R17-69.parameters`** (R17-69, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: the stream door is called with an unknown parameter, an unknown type and an `after` that differs from `Last-Event-ID`
- Then: each is 400 INVALID_PARAMETER
- Old code: the app had no event stream

**`R17-70.sse-shape`** (R17-70, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: a stream is opened and held past 15 s
- Then: the answer has its headers, `retry:`, one `id:` and `data:` per event, and the keep-alive comment after 15 s
- Old code: the app had no event stream

**`R17-71.live-order`** (R17-71, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`) with an open stream
- When: two commands
- Then: two messages arrive in store order, each once
- Old code: the app had no event stream

**`R17-72.resume`** (R17-72, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: a stream reconnects with `Last-Event-ID`, then with an id above the head
- Then: the first gets exactly the missed events; the second gets `resume-lost`
- Old code: the app had no event stream

**`R17-73.tenant-and-rule`** (R17-73, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`) with callers of tenants A and B
- When: events of both tenants, and one for which `stream-access` is false
- Then: the caller of tenant A sees no event of tenant B; the event with `stream-access` false is skipped
- Old code: the app had no event stream

**`R17-74.token-end`** (R17-74, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`) and the test clock
- When: a stream stays open until the token's `exp`
- Then: the stream writes `end` with reason `token` and closes
- Old code: the app had no event stream

**`R17-76.limits`** (R17-76, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: one caller opens six streams
- Then: the sixth is 429 TOO_MANY_STREAMS
- Old code: the app had no event stream

**`R17-77.openapi-stream`** (R17-77, unit, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`)
- When: `openapi.json` and the catalog are read
- Then: the stream operation lists `text/event-stream`, its parameters and answers; the catalog lists the door and its types
- Old code: a client could not know the stream door

### Proposal 0017 (12 tests)

**`R15-39.issue-order`** (R15-39, unit, core, since 0.4.0)

- Given: the input check; the cases of the input table
- When: a command whose model fields and custom fields both fail
- Then: the issues of 0017 §2 come in schema order with rule and limit
- Old code: only the first issue was answered, so a form needed one round trip per field

**`R15-44.select-order`** (R15-44, live, core, since 0.4.0)

- Given: the `0017-field-types` example app
- When: rows sort by a select field ascending and descending, some without a value
- Then: sort by a select follows option order; missing values last both ways
- Old code: a select sorted by its text

**`R15-45.pattern-guard`** (R15-45, unit, core, since 0.4.0)

- Given: the pattern check
- When: the pattern `(a+)+$` and a linear pattern are defined
- Then: `(a+)+$` is refused; a linear pattern runs under the limit
- Old code: a pattern with catastrophic backtracking hung the process

**`R15-46.normalised-values`** (R15-46, unit, core, since 0.4.0)

- Given: the field types `phone`, `email` and `datetime`; the cases of the input table
- When: each value is checked and stored
- Then: phone, e-mail and datetime normalisation of 0017
- Old code: the same value was stored in several spellings and did not match itself

**`R15-56.named-types`** (R15-56, live, core, since 0.4.0)

- Given: the `0017-field-types` example app
- When: a model type and a tenant type of the same name refuse the same values; the tenant type is used by another tenant and by a model field
- Then: a model type and the same tenant type refuse the same values with the same issue, `type` and `message`; a tenant type is unusable for another tenant and for model fields
- Old code: a tenant type leaked into other tenants

**`R15-56.tenant-named-types`** (R15-56, live, core, since 0.4.0)

- Given: the `0017-field-types` example app
- When: a tenant defines a type with a model type's name, 51 types, removes a type in use, and uses a field of one
- Then: the name is 409 NAME_TAKEN, the 51st type is refused, removal is 409 TYPE_IN_USE, the field checks the type's rules
- Old code: tenant types had no limit and could shadow model types

**`R15-85.type-rule`** (R15-85, unit, core, since 0.4.0)

- Given: the input check; a value of each type that its own check refuses
- When: each value is checked
- Then: each type's own check refuses with rule `type`
- Old code: a refused value carried a rule a client could not map to the field

**`R15-86.datetime-form`** (R15-86, unit, core, since 0.4.0)

- Given: a `datetime` field with `second` and one with `minute` precision
- When: a value with an offset and one with a fraction are stored and read back
- Then: a datetime with an offset or a fraction is stored as `...:SSZ` in UTC; `minute` precision ends in `:00Z`
- Old code: the same instant was stored in several spellings

**`R15-87.link-names-a-record`** (R15-87, live, core, since 0.4.0)

- Given: the `0017-field-types` example app with a model `link` field and a custom `link` field
- When: a command names an id without a record in each link, beside another failing field
- Then: a link to an id without a record is 400 rule `to` for a model and a custom field, beside the other issues of the body
- Old code: a link could point at a record that does not exist

**`R15-88.no-definitions-no-values`** (R15-88, live, core, since 0.4.0)

- Given: an example app with custom fields in the model but no `custom-fields` context
- When: a command carries a custom value, a custom fields value that is no object, and an empty object
- Then: an app without a `custom-fields` context refuses a custom value as `unknown`, a non-object as `type`, and takes `{}`
- Old code: an undefined custom value was stored unchecked

**`R15-89.custom-check`** (R15-89, unit, core, since 0.4.0)

- Given: a custom field definition and a tenant type, each with a `check`
- When: a value breaks a keyword and the check; a definition has a check that reads another name, and one that does not parse
- Then: a custom field's and a tenant type's check refuse with rule `check` after the keywords; a check that reads another name or does not parse is refused at definition
- Old code: a check was not applied, or a broken check was stored

**`R15-90.custom-upload`** (R15-90, live, core, since 0.4.0)

- Given: the `0017-field-types` example app with a custom `image` field
- When: a multipart command with the file part `customFields.<name>`, one above its `upload-max`, and a JSON body with a text value for the field
- Then: a custom image field takes a file part `customFields.<name>` (200, a file id stored), 413 above its upload-max, 400 rule `upload` for a text value
- Old code: a custom upload field took any text as a file id

### Proposal 0018 (11 tests)

**`R17-90.no-versions-no-change`** (R17-90, unit, core, since 0.6.0)

- Given: the host platforms example (`0011-host-platforms`), which has no `versions` document
- When: the app is generated
- Then: no lock file, no version doors and no older contract are written; the version table is empty
- Old code: the app had no model versions

**`R17-91.steps`** (R17-91, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/upcast-steps.json` and the model versioning example app (`0018-model-versioning`)
- When: each case's input stored at its version is upcast to the current one
- Then: rename, add, remove, convert, nested paths and null rules give the listed shapes or failures
- Old code: the app had no model versions, so an old event did not fit the current code

**`R17-92.envelope-vector`** (R17-92, unit, core, postgresql only, since 0.6.0)

- Given: the vector file `vectors/0.6/envelope-v3.json`
- When: the hashed `data` of the fixed parts and its hash are computed
- Then: they equal the listed data with and without `version`, and the listed hash
- Old code: the app had no model versions

**`R17-92.hash-chain-unchanged`** (R17-92, live, core, postgresql only, since 0.6.0)

- Given: the dynamic consistency boundary example app (`0007-dynamic-consistency-boundary`) with events of version 1
- When: the model gets a `versions` document and the app is upgraded
- Then: the events of version 1 keep bytes and hashes; `ops verify` passes; a version 3 row hashes with `version`
- Old code: the app had no model versions

**`R17-94.upcast-failure`** (R17-94, live, core, since 0.6.0)

- Given: the vector file `vectors/0.6/upcast-steps.json` and the model versioning example app (`0018-model-versioning`)
- When: a convert step fails on a stored event
- Then: the failure names the event; it halts the subscription on that event, and a command on its record is 500 and writes nothing
- Old code: the app had no model versions

**`R17-96.was-names`** (R17-96, live, core, since 0.6.0)

- Given: the dynamic consistency boundary example app (`0007-dynamic-consistency-boundary`) with an event stored under a `was` name, and an audit log app
- When: a subscription, a boundary (also over a personal field), the audit doors and `ops rebuild-audit-index` read it
- Then: each finds the event under the stored name; the audit `types` filter takes every stored name and shows the stored version
- Old code: the app had no model versions, so a renamed event type was lost

**`R17-103.openapi-per-version`** (R17-103, unit, core, since 0.6.0)

- Given: the model versioning example app (`0018-model-versioning`)
- When: `openapi.json` and `openapi.v2.json` are read
- Then: `openapi.v2.json` holds the old shapes, every operation `deprecated`; every current operation lists 410 and the `Api-Version` header; a retired version has no document
- Old code: the app had no API versions

**`R17-103.openapi-versions`** (R17-103, unit, core, since 0.6.0)

- Given: the model versioning example app (`0018-model-versioning`)
- When: each served contract is read
- Then: every door takes `Api-Version` once and lists 410, in each served document
- Old code: the app had no API versions

**`R17-104.lock-file`** (R17-104, unit, core, since 0.6.0)

- Given: the model versioning example app (`0018-model-versioning`) with its lock file
- When: the app is generated twice
- Then: the lock keeps every locked shape and adds the current ones, keys sorted; the second run changes nothing
- Old code: the app had no model versions

**`R17-105.lint-codes`** (R17-105, unit, core, since 0.6.0)

- Given: the fixture folders `vectors/0.6/lint/0018-<code>/`
- When: each fixture is linted
- Then: each gives exactly its code; an error refuses the model
- Old code: the app had no model versions

**`R17-107.erased-into-convert`** (R17-107, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/upcast-steps.json` and the model versioning example app (`0018-model-versioning`)
- When: a convert runs over an erased value and answers non-null
- Then: it is a step failure
- Old code: the app had no model versions

### Proposal 0019 (10 tests)

**`R17-121.access-rule`** (R17-121, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`)
- When: a privacy officer of the same tenant, one of another tenant, and another customer ask for one subject
- Then: the first gets the values; the second every list empty; the customer is 403 `personal-data`
- Old code: the app had no personal data export

**`R17-122.acting-refused`** (R17-122, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`)
- When: an acting token asks; then `Accept` absent, any, ZIP and `text/html`
- Then: the acting token is 403 ACTING_AS_REFUSED; JSON or ZIP as asked, `text/html` is 406 NOT_ACCEPTABLE and takes no token
- Old code: the app had no personal data export

**`R17-123.document-sections`** (R17-123, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`)
- When: a subject asks for its own document, and one for an unknown subject
- Then: every key comes in order, secrets as `exists`, `account` and `notifications` null; the unknown subject gets the same empty shape
- Old code: the app had no personal data export

**`R17-124.history-and-source`** (R17-124, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`) with a changed e-mail and a custom field
- When: the subject's document is read
- Then: both e-mail values come oldest first with `source` (self, system or other by the caller of the event); the custom field once, under `customFields`
- Old code: the app had no personal data export

**`R17-125.zip`** (R17-125, live, core, since 0.6.0)

- Given: the vector file `vectors/0.6/zip-crc.json` and the personal data export example app (`0019-personal-data-export`)
- When: a ZIP export is built and opened with an independent reader
- Then: CRC-32 and the stored archive match the vector; it holds the document and each file, and every hash matches
- Old code: the app had no personal data export

**`R17-126.other-person-masked`** (R17-126, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`) with an event that names two people
- When: the subject and an officer read the export
- Then: the subject's own value shows; the other person's value is masked, the same for every reader
- Old code: the app had no personal data export

**`R17-126.index-behind`** (R17-126, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`) with the worker stopped and events the index does not hold yet, two of them of one new record
- When: the subject and an officer of the same tenant export right after the write; one export runs out of time before the index reaches the head
- Then: each value names its event and its source, both events of the new record belong to the tenant of the first, and the document is complete; the export that ran out of time lacks `complete`
- Old code: the last write had `event: null` and `source: other`, an officer did not get it, and the document still said `complete: true`

**`R17-127.export-recorded`** (R17-127, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`)
- When: a subject exports twice
- Then: each export appends `personal-data-exported` with ids only; the next document lists it under `exports`
- Old code: the app had no personal data export

**`R17-128.tenant-scope`** (R17-128, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`)
- When: an officer of another tenant asks
- Then: every tenant list is empty
- Old code: the app had no personal data export

**`R17-129.rate-per-subject-and-caller`** (R17-129, live, core, since 0.6.0)

- Given: the personal data export example app (`0019-personal-data-export`)
- When: one caller exports one subject four times in an hour, then another caller
- Then: the fourth is 429; the other caller has its own bucket
- Old code: the app had no personal data export

### Proposal 0020 (16 tests)

**`R17-23.notify-lint`** (R17-23, unit, core, since 0.6.0)

- Given: one fixture model per 0020 code, and the notifications example app (`0020-notifications`)
- When: each is linted
- Then: each 0020 code is raised by its fixture, and only codes of its own kind; the example passes with the warnings its outside channels earn
- Old code: the app had no notifications

**`R17-24.tenant`** (R17-24, unit, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`)
- When: a notification with `tenant`, one with only the record tenant, and one with neither
- Then: `tenant` wins over the record tenant; without both, `actors` reaches nobody
- Old code: the app had no notifications

**`R17-26.directory-from-requests`** (R17-26, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`)
- When: a caller sends several requests within one refresh window, then with an acting token
- Then: the directory row is written once per refresh window; the acting token writes none
- Old code: the app had no notifications

**`R17-28.unique-keys`** (R17-28, unit, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`)
- When: one event is handled twice
- Then: there is one inbox row per key
- Old code: the app had no notifications

**`R17-30.failed-halts-nothing`** (R17-30, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`) with a chat target that always answers 500
- When: a notification is due for the chat channel and for other channels
- Then: the chat delivery ends `failed` after NOTIFY_ATTEMPTS; the other deliveries go on; `/health` counts it
- Old code: the app had no notifications

**`R17-31.retry-failed`** (R17-31, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`) with a failed chat delivery
- When: `ops notifications retry --failed` runs after the target is repaired
- Then: the failed row is sent again
- Old code: the app had no notifications

**`R17-33.not-a-read-model`** (R17-33, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`) with inbox rows
- When: `ops rebuild` runs
- Then: the inbox is as it was
- Old code: the app had no notifications

**`R17-37.acting`** (R17-37, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`)
- When: an acting token calls the inbox, the read, the preferences and the push doors
- Then: it reads the inbox and is refused on the read, preferences and push doors
- Old code: the app had no notifications

**`R17-39.mail-channel`** (R17-39, live, core, since 0.6.0)

- Given: a model whose mail channel has no address query (fixture `notify-webhook`)
- When: a notification is due for a recipient whose sign-in name is an e-mail address
- Then: the mail goes to the sign-in name
- Old code: the app had no notifications

**`R17-39.no-address`** (R17-39, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`)
- When: a notification is due for a recipient without a contact row
- Then: that delivery is `skipped` with an info line
- Old code: the app had no notifications

**`R17-40.aes128gcm`** (R17-40, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/web-push.json`
- When: each case's message is encrypted with its keys and salt
- Then: the RFC 8291 example and one more message give the listed bytes
- Old code: the app had no push channel

**`R17-40.vapid-env`** (R17-40, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`) with a push channel
- When: the app boots without `PUSH_VAPID_PRIVATE_KEY`
- Then: boot exits 78
- Old code: the app had no push channel

**`R17-44.webhook-handoff`** (R17-44, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`), and a model whose `delivers` names only a notification (fixture `notify-webhook`), each with a webhook subscription
- When: a notification is due for a `webhook` channel
- Then: one `notification.<name>` CloudEvent with the finished text goes to the subscription; a notification-only `delivers` list turns on the webhook doors, the queue, the catalog and the contract
- Old code: the app had no notifications

**`R17-46.pg-needed`** (R17-46, live, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`) on the EventSourcingDB target
- When: the app boots without `PG_URL`
- Then: boot exits 78
- Old code: the app had no notifications

**`R17-47.openapi-doors`** (R17-47, unit, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`), and the outbound webhooks example app (`0015-outbound-webhooks`) with rate limits
- When: `openapi.json` and the catalog are read
- Then: the client contract lists the doors, their answers and the five schemas, every 0.6 door with its limit and RateLimit headers; the catalog lists the notification
- Old code: a client could not know the notification doors

**`R17-48.lint-personal-outside`** (R17-48, unit, core, since 0.6.0)

- Given: the notifications example app (`0020-notifications`)
- When: a personal hole is put on a `chat` channel, then on the mail of its own data subject
- Then: the chat one is 0020-W2; the own mail is not
- Old code: the app had no notifications

### Proposal 1001 (126 tests)

**`R3-3.fresh-cursor-has-no-position`** (R3-3, live, core)

- Given: an empty event store and a new subscription with start beginning
- When: the subscription is registered, then one event is stored and handled
- Then: before the first save the subscription document has no `position` (absent or null), and loading the cursor gives nothing (never 0 or -1). The first event is handled once, also when its position is 0
- Old code: a cursor of 0 stood for "none", so the first event of an EventSourcingDB (position 0) was passed over

**`R5-2.mongo-bounds-are-set`** (R5-2, unit, core)

- Given: a generated app
- When: its MongoDB client settings are read
- Then: set explicitly: pool size 100, wait for a connection 5 000 ms, connection life time 30 000 ms, connect timeout 10 000 ms, read (socket) timeout 10 000 ms, search for a server 5 000 ms (R11-31). Where the driver lacks a setting, its nearest bound has the value (for example the idle time for the life time); where it has none, the README of the generator says so and the test asserts the others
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
- Then: EventSourcingDB: subject `/task/<id>` under the family scheme, source `https://esdm-extensions.io/todo`, type `todo.task.task-added`, data `{payload, nimbusMeta}` with the correlation id in `nimbusMeta`. PostgreSQL: the row holds the same values: the aggregate and its id, the source, the type, the payload and the correlation id. The fixed names are those of P1001-4.postgres-names-are-the-family-names; other column names are a generator's own
- Old code: another generator could not read the store

**`P1001-4.postgres-names-are-the-family-names`** (1001 §4, blackbox, core, postgresql only)

- Given: the `todo` stack on PostgreSQL
- When: an app starts on an empty database while advisory lock 4712 is held, and the locks of an append are read
- Then: table `eventstore`, advisory locks 4711 (append) and 4712 (schema), notify channel `eventstore`
- Old code: two generators on one store did not see each other

**`P1001-5.generation-is-deterministic`** (1001 §5, unit, core)

- Given: every example model
- When: it is generated twice in two processes
- Then: the same files with the same bytes, `modules.json` included
- Old code: a map without order or a time stamp changed the files

**`P1001-5.model-scenarios-hold`** (1001 §5, unit, core)

- Given: every `feature` of the example models of the generator, one of them with a list as a value; in a language with types the emitted test is compiled too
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

**`S3-store.lost-answer-is-not-sent-again`** (§3 store, live, core, postgresql only)

- Given: a proxy in front of PostgreSQL that breaks the connection on the answer to a batch of two appends, after the commit
- When: three appends to three subjects at once (the first goes alone, so the other two share a batch); then one more
- Then: the first passes; the other two fail as transient; every subject has exactly one event
- Old code: the batch was sent again: two events, or a refusal for an event that was stored

**`S3-store.answer-after-a-broken-one-is-whole`** (§3 store, live, core, postgresql only)

- Given: a proxy in front of PostgreSQL; a subject with 3 events; the connection closes in the middle of an answer, after its second row
- When: after each such break one of these calls runs: load, a feed, a boundary read, recent, head, an append
- Then: the broken call fails as transient, and the next one answers as without the break: 1, 2, 3 in order for the reads, 3 events, head 3, and the append is stored
- Old code: the driver put the rows of the next answer behind the rows of the broken one, so the first place was empty

**`S3-cursor.renamed-subscription-keeps-its-cursor`** (§3 cursor, live, core)

- Given: the cursor of an older id of a subscription stands at 7
- When: the app boots with the new id; it handles events up to 9; it boots again; in a second run on empty stores there is no old cursor
- Then: the new id starts at 7 and handles 8 and 9; after the second boot it is 9; without an old cursor the declared start counts (`titles_1` has no position, `policy_block_on_fee_1` stands at the head)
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
- Then: both within 3 s: 200 with `eventStore`, `readStore`, `subscriptions`, `processes`, `worker` ERROR and empty lists; 503 STORE_UNAVAILABLE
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
- Then: api and worker: 2 cpus, 1 GiB; the healthcheck of the api asks /health, by any command (a call that names no path must succeed in the api and fail in the worker); every healthcheck: interval 30 s, timeout 5 s, 3 retries, start period 120 s at 1 s; every service `restart: unless-stopped`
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
- Then: each fails as transient after 10 s at the earliest and before 19 s; the quiet feed stays open on its heartbeats
- Old code: a connect timeout alone left the call hanging

**`S4.silent-postgres-ends-the-call`** (§4, live, core, postgresql only)

- Given: a proxy that stops passing bytes on in front of PostgreSQL
- When: a feed page, load, head, a boundary read, an append, recent, a probe and `verify`; then the proxy passes bytes again
- Then: the reads fail as transient after 10 s at the earliest and before 19 s, the append before 35 s; the next calls work
- Old code: the pool kept the dead connection

**`S4.append-waits-for-the-lock-up-to-20-seconds`** (§4, live, full, postgresql only)

- Given: another session holds the advisory lock 4711 for 13 s, in a second run for 60 s
- When: an append
- Then: it is stored; it fails as transient after 20 s at the earliest and before 35 s
- Old code: a shorter limit failed appends behind one slow batch

**`S4.feeds-share-three-connections`** (§4, live, core, postgresql only)

- Given: 11 subscriptions on one worker of the PostgreSQL target
- When: they idle, then an event for each is stored
- Then: every event is handled; the worker holds at most its pools and one listener connection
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

**`S4.silent-postgres-ends-the-schema-change`** (§4, live, core, postgresql only)

- Given: an empty database behind a proxy that passes no byte on from the schema statements on
- When: the schema is made; then the proxy passes bytes again and the app boots
- Then: the call fails as transient after 20 s at the earliest and before 35 s (WRITE_DEADLINE_MS); the app boots and stores an event
- Old code: the boot waited for ever

**`S5.postgres-append-is-one-round-trip`** (§5, live, core, postgresql only)

- Given: the PostgreSQL target with a counter on messages to the server
- When: one plain append
- Then: one round trip: lock, insert and notify in the server; the notify comes after the insert
- Old code: five statements held the lock over the network

**`S5.append-wakes-an-idle-feed`** (§5, live, core, postgresql only)

- Given: an idle feed on PostgreSQL whose POLL_INTERVAL_MS is set to 10 minutes for this test; its LISTEN is open (`pg_stat_activity`)
- When: an event is stored, 5 times
- Then: it is handled each time within 30 s, so the notification woke the feed and not the poll
- Old code: the feed waited for its poll

**`S5.each-command-is-one-write-request`** (§5, live, core, eventsourcingdb only)

- Given: EventSourcingDB behind a recording proxy; a burst of 5 events a policy reacts to
- When: the policy runs
- Then: 5 write requests with one command each; those of one target in the order of the log
- Old code: a shared request made one refusal fail the others

**`S5.independent-reads-run-together`** (§5, live, core)

- Given: a read store that answers each call after 200 ms
- When: a search with facets
- Then: reads that do not need each other run at the same time: counted in steps (a read is one step after the last one that ended before it began), a search with words has at most 3, one by distance 2 and one with filters only 1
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

- Given: the `users` example with a command `rename-user` that publishes `renamed` (`id`, `name`), and two more read models: `removals` lists only `removed`; `names` (`id`, `name`) lists `renamed` and then `registered`, both with the rule text `Keep the row.`
- When: these are handled in turn: `registered` of `u1` with the name A, `renamed` of `u1` to B, `renamed` of `u2`, which was never registered, `removed` of `u1`
- Then: after the first: `users` has the row `u1`, `removals` none, `names` the row `u1` with A. After the second and the third: `names` has only `u1`, with B. After the last: `users` has none, `removals` has the row `u1`, `names` is unchanged
- Old code: the delete event removed a row from the read model it should have inserted into, or the first event a read model lists inserted instead of the create

**`R7-2.default-source-is-the-domain`** (R7-2, unit, core)

- Given: the `directory` example, without a setting for the source
- When: one company is listed
- Then: the stored event has `source` "https://esdm-extensions.io/directory"
- Old code: one generator used the name of the app

**`R7-4.nul-in-a-text-is-refused-before-the-store`** (R7-4, live, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with U+0000 in the middle of `name`; then inside a text of `branchCodes`
- Then: each time 400 with `error` INVALID_INPUT and `details.errorCode` INVALID_INPUT; no event is stored
- Old code: PostgreSQL refused the event and the answer was 500

**`R7-6.deleted-row-stays-deleted`** (R7-6, live, core)

- Given: the `users` example app; `registered` (position 1) and `removed` (position 2) of `u1` are handled
- When: `registered` at position 1 is handled again; then `removed` again
- Then: no row `u1` after either; what is kept of the row is its id, the position 2 and the time of the delete, without its email
- Old code: the redelivered insert brought the row back

**`R7-6.newer-insert-writes-again`** (R7-6, live, core)

- Given: the state after R7-6.deleted-row-stays-deleted
- When: a `registered` event of `u1` at position 3 is handled, then the one at position 1 again
- Then: the row `u1` has the data of position 3 after both
- Old code: the memory of the delete blocked the id for ever

**`R7-6.racing-delete-wins`** (R7-6, live, core)

- Given: the `users` example app
- When: while `registered` (position 1) of `u1` writes its row, `removed` (position 2) is handled whole, between the look at the memory of deletes and the write of the row; every write call of the insert is tried as that place
- Then: no row `u1`
- Old code: the insert was written over the delete

**`R7-7.older-rows-are-upgraded-at-boot`** (R7-7, live, core)

- Given: the read store of the `search` example app with 3 companies, put back to an older release: every field with a leading `_` but `_id` and `_position` is taken from the rows, and the indexes and the vocabulary are dropped, and so are the marks of R8-2
- When: the app boots; a search for a word of each company and a list with `sort=name` run; the app boots again, with a counter on writes
- Then: the rows, the indexes and the vocabulary are equal to those before the step back, and so are the answers; the second boot writes nothing to rows and vocabulary
- Old code: old rows were missing from search and sort

**`R7-10.first-accepted-command-has-its-reactions`** (R7-10, blackbox, core)

- Given: the `trials` stack with empty stores; the api starts 10 s before the worker, or, where the compose file makes the api wait for the worker, as the compose file says
- When: from the start on, POST /billing/start-trial with `{plan: "pro", paid: true}` every 200 ms until one answers 200
- Then: after the first 200, `trial-started` is followed by one `moved-to-free-plan` of the same account within 30 s. No command before it was stored
- Old code: the reactions started at the end of the log, behind the first event

**`R7-10.old-heartbeat-is-removed-before-the-probe`** (R7-10, live, core)

- Given: a heartbeat file that is 1 s old, left by an earlier worker; the event store does not answer
- When: a worker starts; while it waits for its stores, `ops status --alive` runs
- Then: the file is gone before the first probe ends; exit 1
- Old code: an old beat spoke for a worker that was not up

**`R7-10.command-before-start-positions-is-refused`** (R7-10, live, core)

- Given: the `library` example app with empty stores whose subscriptions have no document yet, and whose rows need no upgrade
- When: a valid `charge-fine` is sent; then the start positions are stored and it is sent again
- Then: 503 with `details.errorCode` STARTING and `Retry-After: 1`, and no event is stored; then 2xx and one event
- Old code: the command was stored and its reactions started behind it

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

- Given: both compose files of a generated EventSourcingDB app, merged
- When: `docker compose config` is read
- Then: the API token of the store, of its healthcheck, of `api` and of `worker` is the same and has at least 32 characters
- Old code: the healthcheck passed with a token the app did not have

**`R7-13.targets-json-has-three-keys`** (R7-13, unit, core)

- Given: the generator
- When: `targets --json`
- Then: exit 0; a JSON list with one object per registered target, each with exactly `name`, `description` and `slug`, all texts that are not empty; every `name` is accepted by `generate --target`
- Old code: a target was missing, or the keys differed

**`R7-19.slug-names-the-store`** (R7-19, unit, core)

- Given: the generator
- When: `targets --json`
- Then: every `slug` is `<generator>-<store>`: the generator's family name, a hyphen and the short name of the target's event store from the R7-19 table (`esdb` for eventsourcingdb, `postgres` for postgresql); no two targets share a slug, and `generate --target <slug>` writes into `generated/<slug>/`
- Old code: a slug without its store, such as `rust` for the EventSourcingDB target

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

- Given: an app whose PostgreSQL refuses the connection; in a second run one that takes it and never answers
- When: `ops verify`
- Then: each time exit 3 with STORE_UNAVAILABLE, within 45 s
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

**`R8-1.exhausted-pool-is-transient`** (R8-1, live, core)

- Given: the `0009-search-index` app; every connection of the read store's pool is taken, and stays taken until the test gives it back: the test takes them out of the pool itself, or holds them with queries that it ends itself, never with queries that end after a fixed time
- When: a read through the pool, and GET /listing/find-companies; when both have their answer the connections are given back, and the request is sent again
- Then: the failure is classified as transient; the request answers 503 with STORE_UNAVAILABLE; afterwards it answers 200
- Old code: a pool with no free connection was an error that counts, and a 500

**`R8-2.matching-mark-reads-no-rows`** (R8-2, live, core)

- Given: the `0009-search-index` app; `rm_companies` holds 1 250 rows as an older release left them (columns and `_position`, no derived field), and no mark
- When: the rows are upgraded, and then again, with a counter on the rows the read store returns
- Then: the first run reads 1 250 rows and leaves none without its sort copy, the second one reads 0 rows; the mark names the definition of the app
- Old code: every start read every row

**`R8-2.interrupted-upgrade-goes-on`** (R8-2, live, core)

- Given: the `0009-search-index` app; `rm_companies` holds 1 250 rows as an older release left them (columns and `_position`, no derived field), and no mark
- When: the connection to the read store breaks at the third batch; the upgrade runs again
- Then: after the break 250 rows are left and there is no finished mark; the second run reads only those 250 and ends; the progress is logged
- Old code: a timeout started the upgrade from zero

**`R8-2.other-definition-is-upgraded`** (R8-2, live, core)

- Given: 3 rows with sort copies and search words of another definition, and a mark that names an older definition and an unfinished upgrade to a third one that stands at the last row
- When: the rows are upgraded
- Then: all 3 rows have the values of this definition (the unfinished upgrade to another definition is not continued), the search finds all 3, and the mark names the definition of the app
- Old code: only missing fields were filled in, so changed search settings never reached old rows

**`R8-2.row-written-meanwhile-is-kept`** (R8-2, live, core)

- Given: 3 older rows
- When: between the read and the write of a batch a projection writes one of them anew (position 9, name `Hammerwerk`)
- Then: that row has the name, position, search words and sort copy of the projection; no row is left without its derived fields
- Old code: the upgrade wrote words of the old text over the new row

**`R8-2.two-workers-upgrade-at-once`** (R8-2, live, core)

- Given: the `0009-search-index` app; `rm_companies` holds 1 250 rows as an older release left them (columns and `_position`, no derived field), and no mark
- When: two processes of the app boot as a worker at once
- Then: both boot; no row is left without its derived fields; the mark is finished and names the definition
- Old code: two workers undid each other's progress

**`R8-2.api-waits-for-the-mark`** (R8-2, live, core)

- Given: the `0009-search-index` app with empty stores; only the api runs
- When: GET /health, GET of a query, GET of an unknown path, a POST and GET /_dev/catalog; then a worker boots and they are sent again
- Then: 200 for /health and 503 with `details.errorCode` STARTING for all others; afterwards no 503, and the query answers 200
- Old code: search and sort left out every row that was not upgraded yet

**`R8-3.older-release-keeps-the-chain`** (R8-3, live, core, postgresql only)

- Given: a store of this release with one event
- When: an older release boots (its own trigger and function `eventstore_hash_chain`, which write another hash) and inserts a row; this release stores an event; `ops verify`; this release boots again and stores an event; `ops verify`
- Then: both times exit 0: `checked` 3, then 4, `unchecked` 0; after the second boot the trigger of the older release is gone
- Old code: the trigger of the older release ran last, and the chain was broken from there on

**`R8-6.complete-schema-is-left-alone`** (R8-6, live, core, postgresql only)

- Given: a store with the complete schema; another session holds a read lock on `eventstore`
- When: the app makes its schema again; 300 ms later an event is stored
- Then: both end while the lock is held, the append within 15 s
- Old code: the schema statement waited for the reader, and every append behind it

**`R8-6.schema-change-gives-way`** (R8-6, live, core, postgresql only)

- Given: a store that lacks one change (`correlation_id` is NOT NULL, or any other change of this release); another session holds a read lock on `eventstore`
- When: the app makes its schema; 300 ms later an event is stored; the lock is released and the app tries again
- Then: the first try fails as transient; the append ends within 15 s, while the lock is held; the second try makes the change
- Old code: the appends waited as long as the reader

**`R8-6.probe-changes-nothing`** (R8-6, live, core, postgresql only)

- Given: an empty database; then a store with the complete schema, on which another session holds a read lock
- When: a probe each time
- Then: misconfigured, and the database is still empty; ok while the lock is held
- Old code: /health made tables and waited for locks

**`R8-6.conflict-is-found-before-any-change`** (R8-6, live, core, postgresql only)

- Given: a store that lacks a column, the trigger and an index of this release, while another table has an index of the missing one's name
- When: the app makes its schema
- Then: misconfigured; the columns and triggers of `eventstore` are as before
- Old code: the first half of the schema was changed before the conflict was found

**`R8-6.verify-reads-in-pages`** (R8-6, live, core, postgresql only)

- Given: 2 x VERIFY_PAGE + 10 events
- When: `ops verify`, while 100 more are stored after its first page; then the first row of the second page is changed and it runs again
- Then: intact with `checked` = 2 x VERIFY_PAGE + 10, in at least 3 statements; then `brokenAt` is the changed row
- Old code: one statement over the whole table held a snapshot for minutes, or a page did not know the hash before it

**`R8-8.deep-body-is-invalid-input`** (R8-8, live, core)

- Given: the `external-systems` example app
- When: POST /listing/list-company with an undeclared field `extra` whose nested lists make the body 100 levels deep, then 101, then 50 000; with 50 000 levels in `id`; with 50 000 nested lists as the whole body
- Then: 2xx for the first, 400 with `details.errorCode` INVALID_INPUT for the others; one event is stored
- Old code: the check called itself per level and the answer was 500

**`R8-9.absent-optional-field-is-not-stated`** (R8-9, live, core)

- Given: a model with an aggregate and a read model `items` that have the optional fields `note` (text), `size` (integer, default 7) and `extra` (no type)
- When: the events `item-added` without them; `item-changed` with note `a`, size 3, extra `x`; `item-changed` without them; `item-changed` with `extra: null`
- Then: after each, the row and the state of the aggregate hold (null, 7, null); (a, 3, x); (a, 3, x); (a, 3, null)
- Old code: the third event set the row to null

**`R8-10.redelivered-insert-removes-a-leftover-row`** (R8-10, live, core)

- Given: the `users` example app; `removed` (position 2) of `u1` is handled, and a row `u1` with `_position` 1 is there, as a crash between two writes leaves it
- When: `registered` at position 1 is handled again
- Then: no row `u1`
- Old code: the row stayed for ever

**`R8-10.old-deletes-are-forgotten`** (R8-10, live, core)

- Given: the `users` example app; the stored cursor of `users_1` is at c; deletes are kept for three rows: at c - 1, older than a day; at c - 1, 10 minutes younger than a day; above the cursor, older than a day
- When: the worker starts
- Then: the first is removed, the other two stay
- Old code: the memory of deletes only grew

**`R8-11.null-correlation-is-none`** (R8-11, live, core, postgresql only)

- Given: an event in PostgreSQL without a correlation id
- When: it is loaded, and GET /_dev/events
- Then: it has no correlation id, and the answer holds no text `null`
- Old code: the missing value became the text `null`

**`R10-19.files-of-the-last-generation-go`** (R10-19, unit, core)

- Given: the `courses` example generated into a folder, a file of the user in that folder, and an entry `../keep` in `.generated-files`
- When: the policy is taken out of the model and it is generated again
- Then: the files of the policy are gone, the file of the user and the one outside are still there, the list names exactly the written files
- Old code: the app or its tests still loaded the old file

**`R12-2.upgrade-of-large-rows-ends`** (R12-2, live, core)

- Given: the `0009-search-index` app; `rm_companies` holds 60 rows as an older release left them (columns and `_position`, no derived field), each with a `description` of 400 000 characters in different words, so that their derived fields are above 16 MB together; no mark
- When: the worker upgrades its rows, as at boot
- Then: it ends without an error, every row has its derived fields, the mark is finished, and a search for a word of the last row finds it; the first write goes out before all 60 rows are derived
- Old code: one request was above 16 MB, the read store refused it, and the worker ended at every boot

**`R15-54.lint-codes`** (R15-54, unit, core, since 0.4.0)

- Given: the generator's lints
- When: a model breaks each lint error of 0003, 0004, 0011, 0012 and 0017
- Then: each lint error of the five proposals is raised with its prefixed code
- Old code: a broken model was generated

**`R15-55.modules-json`** (R15-55, unit, core, since 0.4.0)

- Given: an app generated by a 0.4 generator
- When: `modules.json` is read
- Then: `modules.json` names 0.4.0 and the new modules
- Old code: the new modules were not listed

**`R15-68.crafted-field-name-refused-at-load`** (R15-68, unit, core, since 0.4.0)

- Given: a model with the field name of a proven code injection
- When: generate runs
- Then: the field name of the proven injection is refused at load, with file and path
- Old code: the name was written into generated code

**`R15-68.crafted-names-refused`** (R15-68, unit, core, since 0.4.0)

- Given: models with crafted kind, state, field and named type names, `__proto__` and a 65-character name
- When: generate runs
- Then: crafted kind, state, field and named type names are refused in every position, `__proto__` and 65 characters included
- Old code: a crafted name reached generated code or `Object.prototype`

**`R15-68.gate-runs-with-skip-lint`** (R15-68, unit, core, since 0.4.0)

- Given: a model with a crafted name
- When: generate runs with `--skip-lint`
- Then: with `--skip-lint` the generator still refuses a crafted name and writes nothing
- Old code: `--skip-lint` skipped the name gate

**`R15-68.write-stays-in-the-output-folder`** (R15-68, unit, core, since 0.4.0)

- Given: the file writer of the generator
- When: it is asked to write an absolute path, a path with `..`, one with `\\` and one with NUL
- Then: the file writer refuses an absolute path, `..`, `\` and NUL, and writes nothing
- Old code: a generated path could leave the output folder

**`R15-68.quote-escapes-line-ends`** (R15-68, unit, core, since 0.4.0)

- Given: the quote helper of generated string literals
- When: strings with newline, CR, control characters, U+2028 and U+2029 are quoted
- Then: the string quote escapes line ends, control characters, U+2028 and U+2029
- Old code: a line end in a name broke out of the literal

**`R15-68.examples-pass-the-gate`** (R15-68, unit, core, since 0.4.0)

- Given: every example model of the generator and of this repository
- When: each is loaded
- Then: every example model passes the name gate
- Old code: the gate refused a real model

**`R15-68.wiring-names-refused`** (R15-68, unit, core, since 0.4.0)

- Given: 0010 wiring files with crafted names, methods, paths, headers and env names
- When: generate runs
- Then: crafted names, methods, paths, headers and env names of a wiring file are refused at load
- Old code: a crafted wiring value reached generated code

**`R15-68.capability-names-refused`** (R15-68, unit, core, since 0.4.0)

- Given: a model with a crafted capability of an external system
- When: generate runs
- Then: a crafted capability of an external system in the model is refused at load
- Old code: the capability name reached generated code

**`R15-68.auth-names-refused`** (R15-68, unit, core, since 0.4.0)

- Given: an `auth.yaml` with crafted `${NAME}` references and claim paths
- When: generate runs
- Then: crafted env references and claim paths of `auth.yaml` are refused at load
- Old code: a crafted claim path reached generated code

**`R15-68.wiring-comment-break-out`** (R15-68, unit, core, since 0.4.0)

- Given: a wiring call path that holds `*/`
- When: generate runs
- Then: a call path holding `*/` no longer breaks out of the emitted doc comment
- Old code: the path ended the comment and the rest became code

**`R15-68.wiring-refused-with-skip-lint`** (R15-68, unit, core, since 0.4.0)

- Given: a crafted wiring
- When: generate runs with `--skip-lint`
- Then: a crafted wiring stops generate also with `--skip-lint`, and nothing is written
- Old code: `--skip-lint` skipped the wiring gate

**`R15-68.example-wiring-loads`** (R15-68, unit, core, since 0.4.0)

- Given: every wiring folder and `auth.yaml` of the examples
- When: each is loaded
- Then: every wiring folder and `auth.yaml` of the examples still loads
- Old code: the gate refused a real wiring

**`R15-68.runtime-claim-paths`** (R15-68, unit, core, since 0.4.0)

- Given: an app whose `auth.yaml` is edited after generation to a claim path `__proto__.x`
- When: a token is checked
- Then: a claim path edited into `auth.yaml` after generation cannot reach `Object.prototype`
- Old code: an edited path read inherited properties

**`R16-4.lint-codes`** (R16-4, unit, core, since 0.5.0)

- Given: the generator's lints
- When: a model breaks each lint error and warning of 0.5
- Then: each new lint error and warning is raised with its prefixed code
- Old code: a broken model was generated

**`R16-63.modules-json`** (R16-63, unit, core, since 0.5.0)

- Given: an app generated by a 0.5 generator
- When: `modules.json` is read
- Then: `modules.json` names 0.5.0 and the new modules, an unused one with empty files and functions
- Old code: the new modules were not listed

**`R17-1.lint-codes`** (R17-1, unit, core, since 0.6.0)

- Given: one fixture model per new code, and every 0.5 example
- When: each fixture and each 0.5 model is linted on both targets
- Then: each new error and warning is raised by its fixture with its prefixed code and its severity; no 0.5 model raises a code of 0.6
- Old code: the lint knew none of the 0.6 constructs, so a broken schedule, template or host reached the generated code

**`R17-2.modules-json`** (R17-2, unit, core, since 0.6.0)

- Given: apps generated from the 0.6 examples
- When: `modules.json` is read
- Then: it names 0.6.0 and the seventeen modules of 0.6, each with the files it ships and their functions, an unused one with empty files and functions
- Old code: a reader of `modules.json` could not see the modules of 0.6

**`R17-3.byte-identical`** (R17-3, unit, core, since 0.6.0)

- Given: every 0.5 example and the 0.5.0 generator
- When: each is generated with both releases on both targets
- Then: the files are byte for byte the same, with the same lint findings
- Old code: an app that uses none of 0.6 would have changed with the update

**`R17-139.byte-identity`** (R17-139, unit, core, since 0.6.0)

- Given: every 0.5 example and the 0.5.0 generator
- When: each is generated with both releases on both targets
- Then: the files are byte for byte the same, with no new lint finding for the data annotations
- Old code: 0.5 warned 0002-W3 on each of the new data annotations

### Proposal 1002 (228 tests)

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

- Given: a stand-in HTTP server for `POST /api/v2/system/verify-token`
- When: it answers in turn: (1) 200 `ok` without a `Server` header; (2) 200 `{"type":"something.else"}` with `Server: EventSourcingDB/1.3.0`; (3) 200 `{"type":"event","data":{"type":"io.eventsourcingdb.api.token-verified","data":{}}}` without the header; (4) 401; (5) the headers of a 200 and then nothing
- Then: (1) misconfigured, (2) misconfigured, (3) passes, (4) misconfigured, (5) transient after STALL_MS; no call goes to a `ping`
- Old code: the probe went by the `Server` header: (3) was refused and (2) passed

**`R3-9.answers-are-classified-by-status-and-body`** (R3-9, unit, core, eventsourcingdb only)

- Given: a stand-in HTTP server for the append call
- When: it answers in turn 200 with an `error` item `precondition-violated`, 200 with `event-schema-violated`, 200 with `capacity-exceeded`, 200 with an `event` item but no `end`, 401, 429, 503 with and 503 without the `Server` header, 400
- Then: conflict (a lost race, transient), refused (fatal), misconfigured, unreachable (transient), misconfigured, unreachable, unreachable, unreachable, refused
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
- Then: no request goes to a path that ends with `/ping`, and none to `/api/v1`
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

- Given: the `todo` stack with a planted `task-added` event whose payload breaks its schema, followed by a second, good event of the SAME task
- When: the worker handles the feed
- Then: `tasks_1` is `halted` with `attempts` 3, the id and type of the planted event and its error; the cursor is before it; the second event has no effect, so the task has no row (an event of another task may have its row, since lanes go by key); the log has a line that names `ops retry tasks_1` or `ops skip tasks_1`. How the line writes its level is free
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
- When: a third task is added and deleted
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
- Then: `status` has `httpApi, eventStore, readStore, subscriptions, processes, worker`, OK or HALTED, and may have further keys (1002 section 3); `haltedSubscriptions`, `haltedProcesses` and `degraded` are lists with the entry shapes of 1002 section 3; a healthy app lists none. The answer is 200 in both cases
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
- Then: the policy passes the event: its cursor moves past it, its state is never `retrying`, `attempts` stays 0, and there is no second `reader-blocked`
- Old code: the refusal counted and halted the policy

**`P1002-6.wrong-command-counts`** (1002 §6, live, core)

- Given: BASE with `outbox: [CHARGE]`; every send answers in turn with INVALID_ID and INVALID_INPUT (one run each)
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

- Given: the `trials` stack; `start-trial` with `paid: true` for the account a1; the event store is stopped before the trial ends, so no timer fires (R11-1c)
- When: while the event store is away, the test gives the instance a1 in `pm_trial_expiry` what a fired timer leaves: `state.outcome` "expired", `timers: {}`, `nextDue: null`, `retired: true`, `retiredAt` the stored `position`, and `outbox: [{id: "trial-expiry:a1:t1:0", command: "move-to-free-plan", type: "trials.account.move-to-free-plan", data: {id: "a1"}}]`; 10 s later the event store starts again
- Then: the command is still in the outbox when the event store starts; within 60 s `moved-to-free-plan` is stored once, the outbox is empty and `halted` is null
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

- Given: 20 events on 4 subjects, 5 each; the first event of subject 1 ends when the 15 events of the other subjects have, all others at once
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

- Given: the `todo` stack with empty stores; the worker starts while the event store is away: the host name resolves and refuses the connection (a container with the name of the store that listens on nothing, since the name of a stopped container does not resolve and that is a configuration error)
- When: the event store comes up; no event is stored
- Then: within 60 s every subscription is `running`: at most MAX_DELAY_MS (30 s) until the next read, then up to STALL_MS (10 s) until an open stream without events counts as read (R11-10)
- Old code: without a new event the state stayed `retrying` for ever

**`P1002-10.broken-stream-hands-over-what-came-before`** (1002 §10, unit, core, eventsourcingdb only)

- Given: a stand-in EventSourcingDB that sends the events 1 and 2 and then (1) resets the connection, (2) in a second run ends the next request with 401
- When: the subscription runs
- Then: 1 and 2 are handled in both runs and the cursor is 2; then (1) `retrying` with attempts 0, (2) `halted` at the third 401
- Old code: the events before the break were thrown away

**`P1002-11.wrong-settings-exit-78`** (1002 §11, blackbox, core)

- Given: the `todo` stack
- When: api and worker start with, one at a time: a wrong store password or token, a host name that does not resolve, a database that does not exist (PostgreSQL), a wrong read store password (a user and a password in MONGO_URL, since the compose file has no login)
- Then: each exits 78 and logs `configuration error: eventStore: ...` or `configuration error: readStore: ...`; no secret is in the log; with the right settings the app runs
- Old code: the app waited for ever for a store it can never reach

**`P1002-11.clashing-schema-object-exits-78`** (1002 §11, blackbox, core, postgresql only)

- Given: the PostgreSQL database holds another table with an index of a name the event store schema creates; in a second run a table `eventstore` with other columns
- When: the app starts
- Then: each time exit 78, the log names the event store, and the database is as it was (the second run is SQLSTATE 42703, or the check of R8-6 before it)
- Old code: the app ran on a log without its index

**`P1002-11.postgres-schema-is-made-twice`** (1002 §11, blackbox, core, postgresql only)

- Given: the `todo` stack on PostgreSQL with one task
- When: api and worker restart
- Then: both run, the task is still there, no log line of an error
- Old code: the second boot failed on the objects of the first

**`P1002-11.other-boot-failures-are-retried`** (1002 §11, blackbox, core)

- Given: the `todo` stack; for both stores the host name resolves and refuses the connection (a container with the name of the store that listens on nothing, since the name of a stopped container does not resolve and that is a configuration error)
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
- Then: the same halt entry after the restart and no new run of the event; exit 1 WRONG_EVENT; exit 0, the next event gets its row, a log line names the subscription and the skipped event (how it writes its level is free)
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

- Given: the `todo` stack; the read store is away: the host name resolves and refuses the connection (a container with the name of the store that listens on nothing, since the name of a stopped container does not resolve and that is a configuration error); in a second run its password is wrong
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

**`P1002-13.skip-instance-refuses-another-id`** (1002 §13, live, core)

- Given: BASE with `outbox: [CHARGE]`, halted once on that command and once on the event 7
- When: `ops skip-instance pm_loan_watch_1 l1 wrong`
- Then: each time exit 1 with WRONG_EVENT, and the record is unchanged
- Old code: the code had another name than the contract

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

- Given: the `external-systems` stack; the receiver answers 500, an answer that counts (429, 502, 503 and 504 do not, R11-7)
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
- Then: the request that needs the stopped store (the command needs the event store, the list the read store) answers 503 with `error` SERVICE_UNAVAILABLE and `details.errorCode` STORE_UNAVAILABLE as JSON; the other one answers 2xx or the same 503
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
- Then: event 1, event 1 (2 has passed), then `running`; when 2 halts while 1 is in work and 1 then fails for good too, the halt still names event 2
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

**`R8-14.idle-transaction-loses-the-append-lock`** (R8-14, live, core, postgresql only)

- Given: a connection that the app opened itself holds the append lock in an open transaction and does nothing more
- When: another process, which has booted and said so before the lock was taken, appends an event
- Then: the append is stored, after 1 s at the earliest (it did wait for the lock) and within WRITE_DEADLINE_MS; the next append of the first process is stored too
- Old code: the lock stayed taken until the first process ended, and every append ran into its deadline

**`R8-15.event-without-an-answer-shows-as-retrying`** (R8-15, live, core)

- Given: FEED3, each event with its own key; the handler of event 2 gives no answer until the test lets it go on
- When: the subscription runs; the clock of the app passes STANDSTILL_MS after the start of event 2; later the handler answers
- Then: before that the state is `running`; then `retrying` with event 2, error `no progress for 30 s`, attempts 0 and `since` at the start of the event (within 2 s), and the document has no `failures`; when 5 minutes have passed since the start, `degraded` lists the subscription; after the answer the state is `running`, the cursor is 3 and the handler ran once for each event
- Old code: a feed that stood still showed `running`

**`R8-15.standstill-ends-in-the-real-failure`** (R8-15, live, core)

- Given: as in R8-15.event-without-an-answer-shows-as-retrying, but the handler of event 2 ends after STANDSTILL_MS with an error: first a fatal one, every time; in a second run a transient one, every time
- When: the subscription runs
- Then: fatal: the handler ran 3 times on event 2, state `halted`, attempts 3; transient: state `retrying`, attempts 0; in both the error is that of the handler
- Old code: the standstill counted as an attempt, or its text stayed

**`R8-16.more-work-than-connections-ends`** (R8-16, live, core)

- Given: the `library` app with one connection in each pool of both stores, beside those that a feed keeps open to wait for news; a runtime that shares few threads has two
- When: 32 loans are opened by 32 commands at once and then renewed by 32 commands at once, while the process managers, projections and policies run
- Then: within 60 s every command is accepted and the instance of each loan exists; no subscription and no instance has a count
- Old code: the waiting steps held what the awaited append needed

**`R9-8.ready-once-the-worker-has-started`** (R9-8, live, core)

- Given: the `courses` example where only the api role runs, on empty stores
- When: GET /health/ready; again after the rows are upgraded; again after the start positions are stored
- Then: 503 STARTING with `Retry-After: 1`, the same again, then 200 `{"ready": true}`
- Old code: readiness was asked at a route of the console

**`R9-12.open-value-travels-unchanged`** (R9-12, live, core)

- Given: the `courses` example, whose field `details` is `type: object` without `properties`
- When: seven values are sent with open-course and with change-details: an empty object; nested objects, lists, null; whole numbers up to 2^53 - 1 and decimals; keys with a dot, an empty key, a `$` inside a key; keys like `_id`, `snake_case`; texts like `$title` and a date; keys like `10`, `constructor`
- Then: the event, the row after an insert and the row after an update have the same JSON value, and the update leaves nothing of the old value
- Old code: never tested: a driver or a mapper renamed, dropped or converted parts

**`R9-12.open-value-that-cannot-be-kept-is-refused`** (R9-12, live, core)

- Given: the `courses` example
- When: open-course and change-details with details that have the key `$set`, a nested `$ref`, `__proto__` or `_bsontype`, the number 9007199254740993 or 1e300
- Then: 400 INVALID_INPUT with one issue at the path `data`, `details` each time; nothing is stored
- Old code: a projection halted, a key was lost, or the number came back as another one

**`R9-12.stored-open-value-is-not-refused`** (R9-12, live, core)

- Given: the `courses` example with a stored `course-opened` whose details have the key `$kind`
- When: the projection runs, then change-minimum on that course
- Then: the row has the details as stored, the projection is `running` with attempts 0, the command is 2xx
- Old code: the check of the command was also that of the event

**`R9-13.half-a-character-is-refused`** (R9-13, live, core)

- Given: the `courses` example
- When: open-course with a lone surrogate in the title, in a text inside `details` and in a key of `details`; then with a whole pair
- Then: 400 with INVALID_INPUT, or INVALID_BODY where the parser refuses it, three times; then 2xx, and the title is stored as sent
- Old code: 500 on one store, another text on the other

**`V.open-value`** (R9-12, vector, core)

- Given: `vectors/open-value.json`, read from this folder or a byte-equal copy
- When: the check of an open field in the generator's command input gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each generator had its own cases, so a difference between two of them went unseen

**`R10-4.taken-subject-is-final-for-a-policy`** (R10-4, live, core)

- Given: a policy that opens a `right` with the id its event names; three stored events, the second names the same `right` as the first
- When: the policy runs, and the first event is handled a second time
- Then: two `right` are opened; no warning for the repeat of its own write and one for the taken subject; the policy is `running` with 0 attempts
- Old code: the policy halted on an id that somebody else had taken

**`R10-4.taken-subject-is-final-for-a-process-manager`** (R10-4, live, core)

- Given: BASE with `outbox: [CHARGE]`; the send answers SUBJECT_NOT_PRISTINE
- When: the dispatch runs three times
- Then: one send and one warning; `outbox` is empty, nothing is halted or counted
- Old code: three sends and a halted instance

**`V.door-value`** (R10-3, vector, core)

- Given: `vectors/door-value.json`, read from this folder or a byte-equal copy
- When: the check of a command value from outside gets the `input` of every case
- Then: every result equals `expect`; a file, case or field the runner does not know fails the test
- Old code: each language counted characters, read dates and compared numbers in its own way

**`R10-22.added-column-disturbs-no-running-app`** (R10-22, live, core, postgresql only)

- Given: a running app that has read its event table often; another connection adds a column to the table
- When: 60 reads of one subject at once on the connections that know the table from before; an event is appended
- Then: every read has the event of its subject, the subscription gets the new event, and nothing is logged as retried
- Old code: `SELECT *` in a prepared statement: an app beside a newer release misread rows, answered a wrong 409, and a worker counted failures
- Also black box: the `todo` stack on PostgreSQL with 60 tasks, each renamed 5 times, 60 commands at once. A column is added to `eventstore`, then all 60 are renamed at once: 60 times 200, every row has its new title within 20 s, every subscription stays `running` with attempts 0, no log line of api or worker tells of a retry

**`R11-2.skip-loses-no-older-event`** (R11-2, live, core)

- Given: FEED3; event 1 fails with an outage of the event store, event 2 fails for good
- When: the subscription halts on 2; 3.7 s pass; `ops skip rows_1 2`; the outage ends
- Then: after the halt event 1 is not tried again; the skip leaves `position` as it was and `skipped` is `["2"]`; then 1 and 3 are handled, 2 is not tried again, the cursor is 3, `skipped` is empty and the state `running`
- Old code: the skip moved the cursor to 2, so event 1 was never handled

**`R11-2.skipped-event-survives-a-restart`** (R11-2, live, core)

- Given: FEED3; the subscription document has `skipped: ["2"]` and no position; event 2 cannot be decoded
- When: the subscription runs
- Then: 1 and 3 are handled, the cursor is 3, `skipped` is empty, `running`
- Old code: the skip was known to one process only, or the event was decoded first and halted again

**`R11-2.halt-behind-the-cursor-of-another-worker`** (R11-2, live, core)

- Given: FEED3; while event 1 fails for good, another worker saves the cursor 1
- When: the third attempt fails
- Then: no halt and one warning; 2 and 3 are handled, the cursor is 3, `running`
- Old code: the write of the halt matched nothing, and the feed waited for a repair that nobody could make

**`R11-2.halt-without-a-record-is-not-lost`** (R11-2, live, core)

- Given: FEED3; the document of the subscription is deleted while event 2 fails for good
- When: the third attempt fails
- Then: the feed ends with an error, which ends the worker with exit 1 (S3-app.dead-feed-ends-the-worker)
- Old code: the halt was dropped, and the feed stood still with the state `running`

**`R11-3.older-read-store-repeats-no-firing`** (R11-3, live, core)

- Given: the `library` example; `loan-opened` with `remindAt` in 2020 and `dueAt` in 2099 for l1; its timer has fired and `borrower-reminded` is stored; then the record of the instance is deleted, as in an older read store, and the loan is renewed
- When: `loan-opened` is handled again and the timer fires again
- Then: one `borrower-reminded` in the event store
- Old code: the new arming had another id, so the command was a new one and had its effect twice

**`R11-4.event-store-of-another-moment-ends-the-boot`** (R11-4, live, core)

- Given: the `library` app with three stored events; the cursor of `readers_1` is 99; in a second run it is 2 with `last: {id: "2", hash: 64 times f}`
- When: the worker starts
- Then: exit 78 each time, and the log has `the event store is not the one this read store has read`
- Old code: the worker said `running`, and every new event below the cursor was lost
- Also black box: the `library` stack; the worker is stopped and the stored cursor of `readers_1` is changed, once to 90 above the newest event, once to the newest event with another hash in `last`. A worker started on it exits 78 and logs `the event store is not the one this read store has read`; with the right cursor again every subscription runs

**`R11-4.cursor-of-an-older-release-goes-on`** (R11-4, live, core)

- Given: three stored events; one subscription with `position: 2` and no `last`, one with `position: 2` and the right `last` of event 1
- When: the check at boot, then both run
- Then: no error; both handle event 3 only, and `last` is `{id: "3", hash: <its hash>}`
- Old code: a check of `last` at `position` refuses every cursor an older release has moved

**`R11-4.restore-under-a-running-worker-halts`** (R11-4, live, core)

- Given: FEED3, all handled; the event store is replaced by an older one: another empty store (EventSourcingDB), or the events 2 and 3 are deleted (PostgreSQL)
- When: every connection is cut
- Then: `halted` with attempts 3 on `{id: "3", type: "read-after"}` and the text of R11-4b; the cursor is still 3
- Old code: the feed connected again and waited for an event 4 for ever

**`R11-5.silent-connections-are-replaced`** (R11-5, live, core, postgresql only)

- Given: a proxy before PostgreSQL; one event is handled and the pools have opened all their connections; then every one of them stays open and passes no byte, while new ones work
- When: another process stores event 2
- Then: the subscription handles it within 20 s (READ_DEADLINE_MS, one pause, one poll) and never halts
- Old code: the deadline gave up the wait and kept the connection, so the pool had none left
- Also black box: the `todo` stack with a proxy between the worker and PostgreSQL; four times, after a handled task, every open connection stays open and passes no byte, while new ones work. Each time the row of the next task is there within 90 s, and no subscription is ever `halted`

**`R11-5.read-only-server-is-left`** (R11-5, live, core, postgresql only)

- Given: the default of the database is set to read only and every connection is closed; four appends; then the default is reset, the open connections stay as they are
- When: more appends, one after another
- Then: the four fail as transient; one of the later appends is stored within 60 s, without a restart, and so is the next one
- Old code: the pool kept its read-only connections until the restart of the app

**`R11-5.blocked-table-stays-within-the-bound`** (R11-5, live, core, postgresql only)

- Given: the api of the `todo` app as a process of its own, with two HTTP threads, isolates or processes; another session holds `LOCK TABLE eventstore IN ACCESS EXCLUSIVE MODE` for 45 s
- When: from the start of the lock until 5 s after its end 40 callers send `add-task`, each the next one with a new id as soon as it has an answer, and 20 callers send `rename-task` for tasks that do not exist; every 500 ms the test counts the sessions of the app in `pg_stat_activity`: those of its database, without the ones the test opened itself
- Then: never more than 11 sessions (10, and one while one is replaced); every answer is 200, 409 ILLEGAL_TRANSITION or 503 STORE_UNAVAILABLE; `add-task` is 200 again within 60 s after the lock, without a restart; 30 s after the last answer there are at most 10 sessions, and none of them waits for a lock
- Old code: each deadline closed the socket only and opened a new connection, while the backend went on waiting: 74 connections after 90 s, then `too many clients already` for every app of the server
- Also black box: the `todo` stack; the lock is held for 100 s, with 100 and 20 callers. Api and worker are counted by their address: never more than 11 and 15. Within 60 s after the lock commands are 200 and every subscription is `running`

**`R11-5.server-ends-what-was-given-up`** (R11-5, live, core, postgresql only)

- Given: another session holds `LOCK TABLE eventstore IN ACCESS EXCLUSIVE MODE` until the test ends it
- When: one load and one append at once; when both have failed, the test looks every 500 ms at the sessions of the app in `pg_stat_activity`: those of its database, without the ones the test opened itself; once none of them waits for a lock, the lock is released; 5 s later the events are counted
- Then: both fail as transient, the load after 9.9 s at the earliest and before 19 s, the append after 19.9 s at the earliest and before 35 s; within 10 s after the append failed no session waits; nothing is stored; the next append is
- Old code: the server kept the statement after the caller was told, and stored the event when the lock was gone

**`R11-5.replaced-connections-do-not-pile-up`** (R11-5, live, core, postgresql only)

- Given: a view in place of the event table, whose every read takes 30 ms on the server (`pg_sleep`), so that calls wait for a connection all the time; 60 callers load one subject after another
- When: ten times, every 500 ms, the test calls the step with which the app replaces its connections (after a silent or a read-only server), without a fault on the server; then the callers stop
- Then: no load fails, and loads go on after the last replacement; 30 s after the callers stopped there are at most 10 sessions of the app on the server
- Old code: a driver reconnected for calls that were still queued in the pool it had ended, so connections stayed open that nobody used

**`R11-5.long-schema-change-is-completed`** (R11-5, live, full, postgresql only)

- Given: an event table with three events that lacks one index of this release; an event trigger of the database (`ddl_command_end`) sleeps for 25 s, so that the schema change takes longer than WRITE_DEADLINE_MS
- When: the app boots
- Then: it is up within 120 s, the index is there, and no process ended
- Old code: the `statement_timeout` of the connections ended the schema change on every try, so an app with a large event table never started

**`R11-6.memory-does-not-grow-with-the-events`** (R11-6, live, full)

- Given: a subscription that does nothing; 1000 events of 8 KB are handled, then 4000 more
- When: the live memory is measured after each part, after a collection where the language has one
- Then: it grew by less than 8 MB, while the 4000 events have 32 MB
- Old code: every wait for the next event raced a promise of the feed, which kept all of them

**`R11-8.other-isolation-default-of-the-database`** (R11-8, live, core, postgresql only)

- Given: the default isolation level of the database is `repeatable read`; two processes
- When: 150 times each: an append to a subject of its own, then one to a subject both use, with the precondition that it is new
- Then: 150 of the appends to shared subjects pass in all, 150 events are stored there, `ops verify` is exit 0
- Old code: the snapshot was older than the lock: both passed the check, and two events had the same predecessor
- Also black box: the `external-systems` stack with a second api; the default of the database is `repeatable read`. 150 rounds, in each both send a create with an id of their own and at once one with an id they share: every own create is 200, exactly one of two shared ones is 200 and the other 409 SUBJECT_NOT_PRISTINE, 150 events on the shared subjects, `ops verify` exits 0

**`R11-10.stream-that-opens-and-fails-goes-on-counting`** (R11-10, live, core, eventsourcingdb only)

- Given: a server in place of EventSourcingDB that opens the stream with status 200 and closes it after 20 ms, each time
- When: the subscription runs through 8 pauses
- Then: the pauses are 500, 1000, 2000, 4000, 8000, 16000, 30000 and 30000 ms; the state is `retrying` with 0 attempts and one `since` all the time
- Old code: each opened stream cleared the failure, so the pause stayed at 500 ms and DEGRADED never came

**`R11-12.stopped-worker-sends-nothing-twice`** (R11-12, live, core)

- Given: the `external-systems` example app with three listed companies; the mail receiver takes 1.5 s for an answer
- When: SIGTERM while the three calls run; then the worker starts again and runs for 6 s
- Then: the first worker ends with exit 0 within 8 s; the receiver got three calls in all
- Old code: the worker ended without saving its cursor, and the three mails were sent again
- Also black box: the `external-systems` stack; the mail receiver takes 3 s for an answer. SIGTERM to the worker while the calls of three companies run: exit 0 within 8 s and the time to close its stores. It starts again and handles a fourth company: each of the three has exactly one call

**`R11-14.two-workers-take-effect-once`** (R11-14, live, full)

- Given: the `library` app with two workers on the same stores; 40 loans whose reminder and due date have passed
- When: both run until 40 fines are charged; a sent command stays in the outbox for two ticks, so that both workers send it
- Then: 40 `borrower-reminded`, 40 `loan-overdue`, 40 `fine-charged`, nothing halted; the mail receiver got 40 different Idempotency-Keys and at most 80 calls; both workers have sent at least 10 of the same commands, else the test proves nothing
- Old code: never tested: what two workers may do twice
- Also black box: the case as it is, with the container of the worker scaled to 2

**`R11-15.one-blocked-key-does-not-stop-the-feed`** (R11-15, live, core)

- Given: 40 events on one subject, then one event on each of 30 subjects; the handler waits on the first subject until it is released, and 50 ms on the others
- When: the subscription runs; after the 30 others are done the first subject is released
- Then: the 30 are handled while the 40 wait; then the 40; 16 handlers at most run at once
- Old code: the waiting events of one key filled the 16 places

**`R11-16.window-ends-at-its-size`** (R11-16, live, core)

- Given: 80 events of one type on 80 subjects, each with a text of 1 048 576 characters `x`, and a subscription with its own cursor whose handler waits on the first one until it is released and does nothing on the others; then four events of another type on four subjects, the first with a text of 68 157 440 characters (65 MiB), the others with an empty one, and a second subscription with the same handler. EventSourcingDB stores no event above 64 KiB: there a server in its place sends them, with a heartbeat each second behind them
- When: the subscription runs; the test waits until 63 events behind the first are handled (in the second case until the first is being handled), then 2 s more; then the first event is released
- Then: 63 events behind the open one were handled and no more (in the second case none); after the release all 79 (in the second case all 3) are handled
- Old code: the window counted events only, so all 79 were taken in, and 1024 of this size are more than the memory of a worker

**`R11-11.wait-in-the-queue-counts`** (R11-11, live, full, postgresql only)

- Given: the api of the `todo` app with a free HTTP thread or process for each request; another session holds the append lock (4711)
- When: one `add-task`, and one second later eight more; after the answers the lock is released
- Then: all nine have answered 503 STORE_UNAVAILABLE 35 s after the first was sent; the next `add-task` is stored
- Old code: the eight got a new 20 s when they left the queue, or the deadline came back as 500 from another thread

**`R11-20.body-above-the-limit-is-413`** (R11-20, live, core)

- Given: the api of the `external-systems` example app; bodies that are valid JSON of `/listing/list-company`, filled up with blanks behind it
- When: POST with 1 048 576 bytes, once with a `Content-Length` and once chunked without one; with 1 048 577 bytes, both ways; with 17 MiB; 1 048 577 bytes to `/hooks/psp/payment-settled` without a signature
- Then: 200 and 200; the other four 413 with the envelope `BODY_TOO_LARGE` of section 2; /health answers; exactly the two events are stored
- Old code: 17 MB ended in a 500 after the whole body was in memory, or in an event that no projection could store
- Also black box: the case as it is, over a plain TCP connection to the published port

**`R11-20.event-above-the-limit-of-the-store-is-413`** (R11-20, live, core, eventsourcingdb only)

- Given: the `external-systems` example app; the `courses` example app with one open course
- When: `list-company` with a `name` of 100 000 letters `x`; `book-seat` for the course with a `student` of 100 000 letters `x`, which is also the key of a boundary; then both commands with short texts
- Then: the first two are 413 with the envelope `BODY_TOO_LARGE` and the message of section 2; nothing is stored by them; the last two are 200
- Old code: the refusal of the store was a 500
- Also black box: the `external-systems` stack; `list-company` with a name of 100 000 letters is 413 BODY_TOO_LARGE and stores nothing, the next one with a short name is 200

**`R11-20.too-large-event-of-a-reaction-counts`** (R11-20, live, core, eventsourcingdb only)

- Given: FEED3; handling event 2 sends a command whose event has a text of 100 000 letters
- When: the subscription runs; after the halt `ops skip rows_1 2`
- Then: `halted` on event 2 with attempts 3 and an error with `event is too large`; after the skip event 3 is handled and the state is `running`
- Old code: a 413 taken for a domain refusal would be dropped after one send, without a trace

**`R11-21.feed-page-ends-at-its-size`** (R11-21, live, core, postgresql only)

- Given: an empty event store; events with a payload text of 9, 5, 5, 5 and 0 MiB; each time the feed hands over an event, the test marks all later ones in the table
- When: the feed is read from the start
- Then: all five arrive in order, and the marks show the pages: the first event alone, the second and the third together, the fourth with the fifth
- Old code: a page took 100 events of any size: it ran out of memory or into its deadline, for ever

**`R11-22.stored-commands-are-answered-on-a-stop`** (R11-22, live, core)

- Given: the api of the `external-systems` example app as a process of its own with two HTTP threads or processes; every answer of its store is delayed by 500 ms, for example by a proxy that holds back what the store sends; 40 clients that send one create after another, each with its own id
- When: SIGTERM after 60 answers; the clients go on until the process has ended
- Then: the process exits 0, and every id that is stored was answered with 200
- Old code: the stop broke the requests off: the client repeated a command that was stored

**`R11-22.stop-ends-at-its-deadline`** (R11-22, live, core)

- Given: the same app without the change; one connection has sent the head of a POST and one byte of its body
- When: SIGTERM
- Then: exit 0 after 7.5 s at the earliest and before 15 s
- Old code: the process waited for the client until it was killed, or left at once
- Also black box: the case as it is, with the container of the api: the time between the signal and the end is the one Docker reports

**`R11-22.compose-waits-for-the-stop`** (R11-22, unit, core)

- Given: a generated app of each target
- When: its `compose.yaml` is read
- Then: api and worker have `stop_grace_period: 15s`
- Old code: Docker killed a worker after 10 s while it closed its stores

**`R11-25.page-of-large-rows-answers`** (R11-25, live, core)

- Given: the `search-index` example app; 5 rows of 4 MiB in `rm_companies`; in the full tier 28 rows, more than 100 MB
- When: `find-companies?pageSize=50`, the same with `near=51,7&sort=distance`, and `pageSize=2&page=2`
- Then: 200 each with the right total; the first has all rows in order and whole; the last has the third and the fourth
- Old code: the page was one document: 16 MB ended in a 500
- Also black box: the `search` stack; the `description` of the stored rows is set to 4 MiB, for 5 companies and then for 28. `find-companies` with `pageSize=50`, with `near` and `sort=distance`, and the second page of two rows: 200, the right total and whole rows

**`R11-27.third-failure-at-boot-ends-the-process`** (R11-27, live, core)

- Given: the read store refuses every write into `derived_fields` with a validator (`Document failed validation`, code 121)
- When: the worker starts
- Then: it exits 1 after the third try, and its output has the boot step and `Document failed validation`
- Old code: it was tried again for ever, and the container looked like one that starts
- Also black box: the `search` stack with empty stores and the same validator on `derived_fields`: the container of the worker exits 1 and its log has `Document failed validation`

**`R11-27.outage-at-any-step-is-waited-out`** (R11-27, live, core)

- Given: the `library` example app with empty stores; the first three writes into the collection `subscriptions` fail as an outage of the read store (a fault planted in the driver, or a proxy that closes the connection on them)
- When: the worker starts
- Then: it does not end, logs that it waits, and every subscription has its document and is `running` within 60 s
- Old code: the step that stores the start positions had no retry, so an outage in that moment ended the process

**`R11-28.silent-worker-is-degraded`** (R11-28, live, core)

- Given: the `search-index` example app without a worker; the document `{_id: "worker", at}` in `heartbeats`
- When: GET /health without the document, with one of 50 s ago and with one of 70 s ago; then `ops status`
- Then: 200 each; `status.worker` is OK, OK, DEGRADED and `status.subscriptions` stays OK; only the last one has a `degraded` entry: `{id: "worker", since: <at>, error: "no heartbeat for 60 s"}`; `ops status` has the same and exits 1
- Old code: /health said OK while no worker ran
- Also black box: the `search` stack, worker stopped, api started anew; no document in `heartbeats`, then one of 40 s and one of 70 s ago. /health: `status.worker` OK, OK and DEGRADED, the last with `{id: "worker", since: <at>, error: "no heartbeat for 60 s"}` first in `degraded`; `ops status` exits 1; with a worker it is OK again

**`R11-28.worker-beats-in-the-read-store`** (R11-28, live, core)

- Given: a running worker
- When: the document `worker` in `heartbeats` is read until `at` changes
- Then: `at` is there, and the next one is 8 s later at the earliest and before 30 s
- Old code: there was only a file inside the container of the worker

**`R11-28.worker-beats-during-the-upgrade`** (R11-28, live, core)

- Given: the `search-index` example app; the upgrade of rows at boot is held until the test releases it (a stand-in for the step, or a planted wait in its first read)
- When: the worker starts; the document `worker` in `heartbeats` is read until `at` has changed twice; `ops status --alive`; then the upgrade is released
- Then: `at` changes while the upgrade is held, the command exits 0, no subscription has handled anything before the release, and all are `running` after it
- Old code: the heartbeat began after the upgrade, so after 60 s a worker that upgraded a large read model was shown as dead

**`R11-29.worker-that-stands-still-ends-itself`** (R11-29, live, full)

- Given: a worker with an endless loop planted on its main thread 3 s after its start, or for a runtime with several threads on every thread that carries feeds
- When: the process is watched
- Then: it ends by itself 25 s at the earliest and before 90 s after the loop began, not with 0, and its output says that it stood still
- Old code: the container was unhealthy for ever, and nothing restarted it

**`R11-30.part-that-cannot-serve-ends-the-process`** (R11-30, live, core)

- Given: another process listens on the port of the api
- When: the api starts, with one HTTP thread or process and with two
- Then: it exits 1
- Old code: the process ran on and served nobody

**`R11-31.lost-read-store-answers-503-in-5-s`** (R11-31, live, core)

- Given: the api of the `search-index` example app behind a proxy to its read store; the proxy goes away, and one query has failed already
- When: `find-companies`
- Then: 503 STORE_UNAVAILABLE after 4 s at the earliest and before 20 s
- Old code: the driver looked for a server for 30 s
- Also black box: the `search` stack; a container that refuses connections takes the name of the read store. The second `find-companies` answers 503 STORE_UNAVAILABLE within 10 s

**`R11-32.span-has-no-query`** (R11-32, live, core)

- Given: the api of the `search-index` example app with spans in memory
- When: `GET /listing/find-companies?q=geheim&city=Probehausen` and `GET /nothing?card=4711`
- Then: `http.target` and `url.path` of both spans are the path, and no attribute holds `geheim`, `Probehausen` or `4711`
- Old code: `http.target` had the whole URL, so the traces held what people searched for

**`R11-33.answers-name-no-host`** (R11-33, live, core)

- Given: the app of R11-31.lost-read-store-answers-503-in-5-s
- When: `find-companies` and `GET /health/subscriptions`
- Then: both bodies are exactly `{error: "SERVICE_UNAVAILABLE", message: "A store gave no answer in time", details: {errorCode: "STORE_UNAVAILABLE"}}`; the log has the host and the port
- Old code: the message was the text of the driver with the address of the store
- Also black box: the `search` stack without its read store: `find-companies` and `/health/subscriptions` answer exactly the envelope of section 2, and the log of the api has host and port of the store

**`R11-34.id-has-a-maximum`** (R11-34, live, core)

- Given: the `external-systems` example app
- When: `list-company` with an id of 200 letters, of 201 letters and of 201 slashes; then the command sent as a reaction sends it, with an id of 300 letters
- Then: 200; 400 INVALID_ID with `The id may have at most 200 characters`; 400 INVALID_ID with the text of R4-3 about the characters; the last one is stored
- Old code: a long id was stored, and an index refused it later

**`R11-34.longer-id-of-before-still-works`** (R11-34, live, core)

- Given: the `library` example app; a stored `fine-charged` of an aggregate whose id has 300 letters
- When: `pay-fine` of that id
- Then: 200, and the event is on the same subject
- Old code: a limit on every id would lock out what is stored
- Also black box: the `library` stack; a `fine-charged` event whose id has 300 letters is planted. `pay-fine` of it is 200, and both events are on one subject

**`R11-36.body-that-is-no-utf-8-is-400`** (R11-36, live, core)

- Given: the `external-systems` example app
- When: `list-company` with a name of the bytes ff; c3; c0 af; ed a0 80; f4 90 80 80; and c3 a4
- Then: the first five are 400 INVALID_BODY; the last is 200, and the stored name is `ä`; nothing else is stored
- Old code: each wrong byte was stored as U+FFFD
- Also black box: the case as it is, over a plain TCP connection to the published port

**`R11-36.marked-or-encoded-body-is-400`** (R11-36, live, core)

- Given: the `external-systems` example app
- When: a valid body of `list-company` with the bytes ef bb bf before it; packed with gzip and `Content-Encoding: gzip`; plain with `Content-Encoding: gzip`; packed with gzip, 50 MiB of blanks when unpacked; the first two to `/hooks/psp/payment-settled`, each with the right signature of the bytes that are sent; a valid body with `Content-Encoding: identity`
- Then: the first six are 400 INVALID_BODY, the last is 200; exactly one event is stored
- Old code: some parsers drop the mark and some refuse it, and some frameworks unpack a body behind the limit of its size
- Also black box: the case as it is, over a plain TCP connection to the published port

**`R11-37.correlation-header-counts-when-it-is-plain`** (R11-37, live, core)

- Given: the `external-systems` example app
- When: `list-company` with `x-correlation-id` of 200 letters; of 201 letters; empty with `x-request-id: second`; `two words` with `request-id: third`; `café`; and no header
- Then: the answer header and the stored event have the 200 letters; a ULID; `second`; `third`; a ULID; a ULID
- Old code: any text of any length was stored with every event
- Also black box: the case as it is, over a plain TCP connection to the published port; the id of the answer is the one of the stored event

**`R12-3.worker-beside-a-busy-one-boots`** (R12-3, live, core)

- Given: three stored events; the cursor of one subscription stands at the third; another process appends events and saves each at once in that cursor, without a pause
- When: the check at boot (R11-4b) runs 300 times meanwhile; each read of the cursors is held back for 10 ms
- Then: none of them fails, and the other process was still writing at the end
- Old code: the head was read before the cursors, so the cursor of a busy worker was above it: exit 78

**`R12-4.restarted-subscription-takes-no-page-of-another`** (R12-4, live, core)

- Given: two subscriptions of one worker with different event types on one store, 50 stored events of each kind in turn; the answer to a page that was asked for one of them is held back
- When: the other one fails on an event, stands still and is started again from its stored cursor while that page is under way; then the page is released
- Then: both handle each of their 50 events, in order, and both cursors end at the head; where no reader is shared, the same holds
- Old code: the subscription took the page that was under way, moved its cursor over its own events, and they were lost

**`R12-4.subscription-far-behind-loses-nothing`** (R12-4, live, core)

- Given: two subscriptions of one worker on one store with 350 stored events, more than three pages of the feed; one stands at the head and follows new events, the other has its cursor at 0
- When: both run; while the second one catches up, 50 more events are appended
- Then: the second one handles all 400 events once each and in order, the first one the 50 new ones, and both cursors end at the head
- Old code: the reader kept the end of a page as the place of its open stream, so the next request was answered from far ahead, and the cursor jumped over the events between

**`R14-1.dropped-write-is-sent-once`** (R14-1, live, core, eventsourcingdb only)

- Given: a proxy in front of a real EventSourcingDB that passes a write on and drops the connection before the answer begins, once on a new connection and once on one that was used before
- When: one event without a precondition is appended each time
- Then: the store got one request for each append and holds one event of each; each append ends as transient, because its outcome is unknown
- Old code: the HTTP client sent the request a second time by itself, and the event was stored twice

**`R14-1.answer-without-its-end-is-cut-off`** (R14-1, live, core, eventsourcingdb only)

- Given: a stand-in EventSourcingDB whose answers 200 hold their items but no `end`
- When: the app appends an event, loads a subject and runs a query
- Then: all three are transient; the load and the query return nothing
- Old code: the part that had arrived was taken for the whole: a command was decided on an older state

**`R14-1.write-ends-in-time-with-heartbeats`** (R14-1, live, core, eventsourcingdb only)

- Given: a stand-in EventSourcingDB that answers a write with the headers and then one `heartbeat` item per second, without end
- When: an event is appended
- Then: it ends as transient after STALL_MS, at most 3 seconds later
- Old code: each heartbeat began the time anew, and the request stayed open for ever

**`R15-75.image-from-lock-and-digest`** (R15-75, unit, core, since 0.4.0)

- Given: the generated Dockerfile
- When: it is read
- Then: the image is built from `deno.lock` with `--frozen` on a base pinned by digest
- Old code: a rebuild could pull other dependencies than were tested

**`R15-76.container-rights`** (R15-76, unit, core, since 0.4.0)

- Given: the generated Dockerfile and compose file
- When: they are read
- Then: the container runs as `deno` with net, env, `--allow-sys=osRelease`, read of `/app` and named writes only
- Old code: the app ran as root with every right

**`R15-76.app-runs-with-the-image-rights`** (R15-76, live, core, since 0.4.0)

- Given: the app built from the generated image
- When: it boots, takes a command and answers a query
- Then: the app boots, takes a command and answers a query with exactly the rights of the image
- Old code: the rights were only checked on paper

**`R15-77.read-store-login-and-local-port`** (R15-77, unit, core, since 0.4.0)

- Given: the generated compose file
- When: it is read
- Then: the read store has a login from the environment and the api a port on 127.0.0.1
- Old code: the read store was open to anyone on the network

**`R15-77.app-signs-in-to-the-read-store`** (R15-77, live, core, since 0.4.0)

- Given: the app with a read store that needs a login
- When: it starts with MONGO_USER and MONGO_PASSWORD
- Then: the app signs in to a read store with a login by MONGO_USER and MONGO_PASSWORD
- Old code: the app could only talk to a store without a login

**`R15-78.csp-slow-body-and-client-abort`** (R15-78, live, core, since 0.4.0)

- Given: the api of an app
- When: an answer is read, a body is sent slower than BODY_IDLE_TIMEOUT_MS allows, and a client leaves while its answer is written
- Then: answers carry API_CSP, a slow body ends with 408, a client that left is logged at info
- Old code: a slow client held a worker for ever, and a left client was logged as a critical error

**`R15-78.file-answer-sandbox`** (R15-78, live, core, since 0.4.0)

- Given: the `0012-uploads` example app with a local file store
- When: a stored file is read
- Then: a file answer carries API_CSP plus `sandbox`
- Old code: an uploaded HTML file ran script in the app's origin

**`R16-1.order-of-refusals`** (R16-1, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) and the second factor example app (`0004-second-factor`)
- When: one request that breaks the token, the rate limit, the factor or challenge, the actor list, the field check and the access rule at once, then the same without each failing check in turn; then requests refused before the rate check on a door with `2/1m`
- Then: a request that breaks every check of the new order answers only the first; a request refused before the rate check takes no token
- Old code: the rate and factor checks were not in the order, so a refused request used up a token or a caller without a factor learned the field rules

**`R16-5.rate-annotations`** (R16-5, unit, core, since 0.5.0)

- Given: a model with a domain `rate-limit`, door annotations and own sign-in
- When: the generator computes each door's limit
- Then: door annotations win over the domain default; generated doors take the default under their names (`auth/<verb>`, `files`, `audit`, `access/<command>`, `custom-fields/<command>`)
- Old code: a generated door had no name, so it could be neither limited nor named in the settings

**`R16-6.bucket-refill`** (R16-6, unit, core, since 0.5.0)

- Given: the vector file `vectors/0.5/rate-bucket.json`
- When: each case's steps are run against a bucket of its count, window and burst at the given times
- Then: burst, even refill and fractional tokens give the listed pass and refuse sequence, with `remaining`, `reset` and `retryAfter`
- Old code: a bucket refilled in whole windows, so a burst at a window edge let twice the limit through

**`R16-7.several-keys`** (R16-7, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with a gated door keyed `caller, tenant`
- When: two callers of one tenant and two callers of different tenants send requests
- Then: two callers of one tenant share the tenant bucket; one caller cannot use another's caller bucket; a request takes a token from each bucket only when all have one
- Old code: one key kind was counted, so a tenant could spread its load over many callers

**`R16-7.anonymous-by-address`** (R16-7, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with the public door `send-inquiry` (`2/1m`, key `address`)
- When: anonymous requests from one address, some with a forged `X-Forwarded-For` and no TRUSTED_PROXIES
- Then: an anonymous caller is keyed by its address; a forged `X-Forwarded-For` changes nothing
- Old code: an anonymous caller had no key, or a forged header gave it a fresh bucket per request

**`R16-8.one-process-one-count`** (R16-8, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with HTTP_WORKERS 4
- When: requests to a `2/1m` door spread over all isolates
- Then: exactly two requests pass across all isolates of the process
- Old code: each isolate had its own buckets, so the limit was multiplied by HTTP_WORKERS

**`R16-8.store-setting`** (R16-8, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`)
- When: the app boots with `RATE_LIMIT_STORE=postgres`
- Then: boot exits 78
- Old code: an unknown store setting was ignored and the operator believed the buckets were shared

**`R16-9.settings-file`** (R16-9, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with `wiring/rate-limits.yaml`
- When: the settings raise a door, give a tenant a factor and switch a door `off`; then a settings file with an unknown door, an unknown key and a bad value
- Then: the raised door and the tenant's factor apply, `off` lifts the limit, and each bad file exits 78 with the path of the bad entry
- Old code: an operator could not change a limit without a new build, and a typo in the file was ignored

**`R16-10.never-limited`** (R16-10, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with a domain limit of `1/1m` and a policy that sends a command
- When: `/health`, `/openapi.json` and a policy's command run more often than the limit; an inbound route is limited in the settings
- Then: they are never limited; the inbound route is keyed by address only
- Old code: the health check and the reactions of the app took tokens and were refused

**`R16-11.rate-limited`** (R16-11, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with the public door `send-inquiry` (`2/1m`)
- When: three requests, then 30 s on the test clock, then one more
- Then: the third request is 429 RATE_LIMITED with `Retry-After`, `RateLimit` and `RateLimit-Policy`; after 30 s on the test clock one passes
- Old code: a client could not tell when to retry, and a flood reached the write side

**`R16-12.no-key-in-log`** (R16-12, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`)
- When: a request is refused by its bucket
- Then: the refusal's log line names door and key kinds and no address or subject
- Old code: the log held client addresses and subjects of every refused request

**`R16-13.frame-deny`** (R16-13, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) without FRAME_ANCESTORS
- When: an answer, an error, a file and `/health` are read
- Then: each carries `X-Frame-Options: DENY` and `frame-ancestors 'none'`
- Old code: the app could be framed by any site for clickjacking

**`R16-14.frame-ancestors-list`** (R16-14, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with `FRAME_ANCESTORS` set to two origins
- When: an answer and a `/_dev` path are read with the console on
- Then: the policy names the list and no `X-Frame-Options` is sent; `/_dev` still denies
- Old code: a deployment that framed the app had no way to allow its own origin

**`R16-14.bad-entry-exits-78`** (R16-14, unit, core, since 0.5.0)

- Given: the check of FRAME_ANCESTORS
- When: the values `*`, `http://host`, an origin with a path and `'none'` beside another entry
- Then: each exits 78
- Old code: a bad list was sent as it was and allowed any site to frame the app

**`R16-15.challenge-only-open-doors`** (R16-15, unit, core, since 0.5.0)

- Given: the lint and the settings check
- When: `challenge` is set on a gated door, and a gated door is named in `rate-limits.challenge.doors`
- Then: the mark is 1002-E5; the settings entry exits 78; an open door and the register command take a challenge
- Old code: a challenge on a gated door was useless work for callers who already had a token

**`R16-16.challenge-shape`** (R16-16, unit, core, since 0.5.0)

- Given: the vector file `vectors/0.5/challenge.json`
- When: each case's challenge is made from its fixed salt, number, expiry and secret
- Then: the challenge matches the ALTCHA fields of the vector and its solution passes
- Old code: a challenge had no fixed shape, so a standard widget could not solve it

**`R16-17.challenge-required`** (R16-17, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with the public door `register` marked `challenge`
- When: a request without `X-Challenge`, one with a solved challenge, one with another door's challenge, and one after 6 min on the test clock
- Then: no header is 428; a solved challenge passes; another door's challenge and an expired one are 403
- Old code: a bot could register without any work

**`R16-17.challenge-replay`** (R16-17, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`) with a challenge door
- When: the same solution is sent twice
- Then: the second is 403 CHALLENGE_FAILED
- Old code: one solution could be reused for any number of requests

**`R16-18.replay-map-full`** (R16-18, unit, core, since 0.5.0)

- Given: a used-challenge map with room for two ids
- When: three unexpired solutions are sent, then one after the first has expired
- Then: the third answers 503 BUSY and stays unused; an expired id makes room
- Old code: a full map evicted old ids, so a solution could be replayed

**`R16-19.challenge-settings`** (R16-19, live, core, since 0.5.0)

- Given: the rate limits example app (`1002-rate-limits`)
- When: the app boots with a challenge door and no CHALLENGE_HMAC_SECRET, and with CHALLENGE_COST 1 without dev mode
- Then: each boot exits 78
- Old code: a missing secret signed with an empty key, and a test cost reached production

### Proposal 1003 (19 tests)

**`P1003.catalog-describes-the-app`** (1003, blackbox, core)

- Given: the `todo` stack and the `external-systems` stack
- When: GET /_dev/catalog
- Then: it names the domain, every command with its path, lifecycle and guard (`rename-task` from `open`), every read model with its list path and its columns in the order of the model, and every external system with `capabilities` and `routes` in the shape of 1003 §2; a row of the list has exactly the columns of the catalog
- Old code: the console could not build a form or a table

**`P1003.guard-hints-are-in-the-catalog`** (1003, blackbox, core)

- Given: the `library` stack, whose `renew-loan` and `place-hold` have the guard `heldFor = ""`
- When: GET /_dev/catalog
- Then: `renew-loan` carries the guard; `place-hold`, which has the field `heldFor`, carries its hint
- Old code: the console offered a command the guard refuses

**`P1003.dev-events-carry-a-playhead-or-null`** (1003, blackbox, core)

- Given: the `todo` stack with one task, added and renamed
- When: GET /_dev/events
- Then: newest first; on PostgreSQL `playhead` is 2 and 1, on EventSourcingDB it is null in both
- Old code: the field was missing or held the global position

**`P1003.external-systems-have-one-shape`** (1003, live, core)

- Given: the `external-systems` example app
- When: GET /_dev/catalog
- Then: `externalSystems` is `[{name: "psp", direction: "bidirectional", category: "payment", capabilities: [{name: "create-charge", wired: "call", method: "POST", path: "/charges"}, {name: "receive-payment-settled", wired: "route", method: "POST", path: "/hooks/psp/payment-settled"}], routes: [{capability: "receive-payment-settled", path: "/hooks/psp/payment-settled", command: "settle-payment"}]}, {name: "postbox", direction: "outbound", category: "mail", capabilities: [{name: "send-transactional-template", wired: "call", method: "POST", path: "/smtp/email"}], routes: []}]`, with no other field
- Old code: four generators had three shapes, one had none

**`P1003-2.catalog-has-the-state-machine`** (1003 §2, blackbox, core)

- Given: the `library` stack
- When: GET /_dev/catalog
- Then: the read model `fines` has the state machine with the status column `status`, initial `outstanding`, the states `outstanding`, `paid` (final) and `waived` (final), and the admits `pay-fine` from `outstanding` when `amount > 0` to `paid` and `waive-fine` from `outstanding`, when null, to `waived`
- Old code: the console offered a command in every state

**`P1003-3.app-without-a-diagram-answers-empty`** (1003 §3, blackbox, core)

- Given: the `library` stack, which was not authored from BPMN
- When: GET /_dev/bpmn
- Then: 200 and an empty body
- Old code: the console got a 404 or an error page for a diagram

**`P1003-3.app-serves-its-diagram`** (1003 §3, blackbox, core)

- Given: the `orders` stack, which was authored from BPMN
- When: GET /_dev/bpmn
- Then: 200, `application/xml`, and the body is the BPMN file the model was mapped from
- Old code: the console showed no diagram

**`P1003-4.event-rows-have-the-stated-fields`** (1003 §4, blackbox, core)

- Given: the `todo` stack with one task, added and renamed
- When: GET /_dev/events
- Then: two rows, the rename first; each has `id`, `aggregate` `task`, `aggregate_id` (the id the create answered), `playhead`, `event` (a text), `payload` (an object; the title of its own event) and `recorded_on` (a text)
- Old code: the console showed empty columns

**`P1003-5.every-route-answers-another-origin`** (1003 §5, blackbox, core)

- Given: the `todo` stack
- When: OPTIONS with `Origin: http://console.example`, `Access-Control-Request-Method: POST` and `Access-Control-Request-Headers: content-type` on a command route, a query route and `/_dev/catalog`; then GET of the last two with the `Origin`
- Then: every OPTIONS is 2xx, allows any origin (`*`), allows the methods GET, POST and OPTIONS (by name or with `*`) and the header Content-Type; every GET has `Access-Control-Allow-Origin: *`
- Old code: a console on its own dev server could not connect

**`R7-18.dev-events-answers-the-newest-fifty`** (R7-18, blackbox, core)

- Given: the `todo` stack with 60 added tasks, one after the other
- When: GET /_dev/events
- Then: 50 rows, the newest first: the tasks 60 down to 11
- Old code: another number, or all events

**`R9-7.console-routes-need-the-switch`** (R9-7, live, core)

- Given: the `courses` example, without DEV_CONSOLE, and with the values empty, `1`, `TRUE`, `true ` and `true`
- When: GET of the three `/_dev/` routes and of a list, with an Origin header
- Then: only with exactly `true` the three are 200 and the list has `access-control-allow-origin: *`; else they are 404 and the header is missing
- Old code: the event log was open in every deployment

**`R9-10.catalog-has-the-shape-of-the-proposal`** (R9-10, live, core)

- Given: the `0009-search-index` example
- When: GET /_dev/catalog
- Then: the query `find-companies` has the search part of 1003 section 2 with fields, weights, facets and settings; `listPath` is the first list query that needs no parameter; `identity` is the row key
- Old code: each generator had its own names

**`R10-16.unknown-path-has-the-envelope`** (R10-16, live, core)

- Given: the `courses` example without DEV_CONSOLE
- When: GET of `/`, of an unknown path, of `/_dev/catalog`, of `/_dev/events` and of a command path; POST to an unknown command
- Then: 404 `{"error": "NOT_FOUND", "message": "There is nothing at this path", "details": {"errorCode": "NOT_FOUND"}}` as application/json each time
- Old code: a text of the framework
- Also black box: the `courses` stack and beside it a second container of the role `api` without DEV_CONSOLE, asked at its own address; the case as it is

**`R10-18.compose-is-safe-to-deploy`** (R10-18, unit, core)

- Given: the `courses` example
- When: it is generated
- Then: `compose.yaml` has no `DEV_CONSOLE`; `compose.override.yaml` sets it to the text `true` for the api and for no other service
- Old code: the file that was deployed opened the event log

**`R11-23.compose-needs-its-secret`** (R11-23, live, core)

- Given: a generated app of each target; no variable of its secrets is set (EventSourcingDB: `ESDB_API_TOKEN`, PostgreSQL: the password of the event store)
- When: `docker compose -f compose.yaml up -d --wait eventstore` without the variable, with an empty one and with it; `docker compose config` of `compose.yaml` with the variable, and of both files without it
- Then: the first one fails and names the variable; the second one fails (PostgreSQL: on a new volume); the third one is healthy. `compose.yaml` publishes only the port of the api; both files publish the stores and the api on 127.0.0.1 only; api and worker have the secret that was given, or the local one
- Old code: the file people deploy published both stores on every address with a password everybody knows
- Also black box: the `library` app; its event store alone is started from `compose.yaml` in a project of its own: without the variable compose names it and starts nothing, with an empty one the store does not become healthy (PostgreSQL: on a new volume), with a value it does. `docker compose config`: `compose.yaml` publishes the api only; with `compose.override.yaml` the stores and the api have a port on 127.0.0.1 each; api and worker carry the secret of their store in both

**`R11-23.empty-password-ends-the-app`** (R11-23, live, core, postgresql only)

- Given: a PostgreSQL that lets every login in without a password, with the schema of the app; the connection settings of the app have an empty password, as `compose.yaml` makes them from an empty variable
- When: api and worker start
- Then: each exits 78, and its log names the event store and the password; no session of the app was opened
- Old code: the app ran against a store without a password, because the volume was older than the variable

**`R15-83.dev-event-metadata`** (R15-83, live, core, since 0.4.0)

- Given: the `0004-actors` example app with `DEV_CONSOLE=true` and a test key in `auth.yaml`
- When: a signed-in caller sends a command, then GET /_dev/events
- Then: a `_dev/events` row of a door's event holds `metadata.caller` and `metadata.correlationid`
- Old code: the console could not show who caused an event

**`R15-84.dev-actions`** (R15-84, live, core, since 0.4.0)

- Given: the `0003-data-classes` example app with personal data, once with `DEV_CONSOLE=true` and once without
- When: each dev action of R15-84 is called with a good and a bad body
- Then: personal chain, verify-secret, verify-hashes, replay, rebuild and advance-clock answer with the console on, 404 without it, 400 on a bad body
- Old code: the personal data could be checked only with database access

**`R15-94.clock-ages-sign-in`** (R15-94, live, core, since 0.4.0)

- Given: the `0004-sign-in` example app (own sign-in) with `DEV_CONSOLE=true`
- When: the mail limit holds a reset mail back, the clock moves 61 minutes, and a reset token is used after 31 more minutes
- Then: after the mail limit holds a reset mail back, advance-clock by 61 minutes lets the next one go; a reset token is refused after 31 more minutes
- Old code: the test clock moved the retention sweep only, so sign-in waits and token lifetimes could not be tested without waiting

### Proposal 1004 (8 tests)

**`R15-52.openapi-same-bytes`** (R15-52, live, core, since 0.4.0)

- Given: an app generated from the `0008-query-parameters` example
- When: `GET /openapi.json` is read
- Then: the served document equals the generated file
- Old code: no client could be generated from the app

**`R15-53.openapi-answers`** (R15-53, unit, core, since 0.4.0)

- Given: the client contract of an app with `auth.yaml`, uploads and flags
- When: the answers of each operation are listed
- Then: each operation lists exactly its answers of section A
- Old code: the contract listed answers that never come and missed ones that do

**`R15-81.openapi-facets`** (R15-81, unit, core, since 0.4.0)

- Given: the client contract of an app with custom fields
- When: the list operation of a plain list over custom fields is read
- Then: the client contract lists `facets` on a plain list over custom fields
- Old code: the contract missed the parameter

**`R16-2.openapi-new-answers`** (R16-2, unit, core, since 0.5.0)

- Given: apps generated from the 0.5 examples
- When: `openapi.json` is read
- Then: limited, challenge, factor and upload operations list exactly their new answers and headers, with `x-rate-limit` and the new schema components
- Old code: a client could not know the 429, 428, 401 FACTOR_REQUIRED and 422 answers of 0.5

**`R17-130.import-annotations`** (R17-130, unit, core, since 0.6.0)

- Given: a stock model with `import` doors in modes `each` and `all`
- When: the model is linted with each broken `import` annotation and a `,` in a column name, then without `import`
- Then: 1004-E3 to E7, W1 and W2 are raised; without `import` there is no import door and no import module
- Old code: the app had no bulk import

**`R17-133.store-down`** (R17-133, live, core, since 0.6.0)

- Given: a stock model with `import` doors in modes `each` and `all`
- When: the event store stops in the middle of a file, then the same request is sent again
- Then: the first is 503 with `failed` and `not-run`; the second stores the rest and repeats nothing
- Old code: the app had no bulk import

**`R17-134.all-lost-race`** (R17-134, live, core, since 0.6.0)

- Given: a stock model with `import` doors in modes `each` and `all`
- When: a file in mode `all` loses its precondition on every try, then is sent alone
- Then: it is decided again, and after IMPORT_RETRIES it is 409 with nothing stored; alone it stores
- Old code: the app had no bulk import

**`R17-136.all-sees-earlier-rows`** (R17-136, live, core, since 0.6.0)

- Given: a stock model with `import` doors in modes `each` and `all` with a uniqueness boundary
- When: a file in mode `all` whose rows clash on the boundary among themselves, over a plain and over a personal field
- Then: the file is refused and nothing is stored
- Old code: the app had no bulk import

### Proposal 1005 (13 tests)

**`R17-158.annotations`** (R17-158, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: `custom` is put on a query, a name is doubled, `custom-errors` is put on a policy, `custom` is put beside `mapping`
- Then: they are 1005-E1, E2, E4 and E5
- Old code: the app had no custom code stubs

**`R17-159.pair-paths`** (R17-159, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: the app is generated
- Then: the interface is in `.generated-files`, the body and the ledger are not; the Dockerfile copies `custom/`
- Old code: the app had no custom code stubs

**`R17-160.signature-id`** (R17-160, unit, core, since 0.6.0)

- Given: the vector file `vectors/0.6/stub-signature.json`
- When: the canonical JSON and the signature id of a fixed command seat and a fixed policy seat are computed
- Then: both equal the vector
- Old code: the app had no custom code stubs

**`R17-162.no-ledger-owns`** (R17-162, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub with edited bodies
- When: the ledger is deleted and the app is generated again
- Then: every existing body is kept, and none of them is fresh any more
- Old code: the app had no custom code stubs

**`R17-163.nothing-written`** (R17-163, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub with an owned body whose seat changed
- When: the app is generated
- Then: the generation is refused with 1005-E3, and every file of the output folder keeps its bytes and its time
- Old code: the app had no custom code stubs

**`R17-164.removed-stub`** (R17-164, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub with one fresh and one owned body
- When: both stubs are removed from the model
- Then: the fresh body goes; the owned one stays marked `removed`, warns 1005-W2, and is not imported
- Old code: the app had no custom code stubs

**`R17-166.command-seat`** (R17-166, live, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: commands for which the stub passes and refuses
- Then: the command is stored, or 409 CUSTOM_REFUSAL with its code
- Old code: the app had no custom code stubs

**`R17-166.stub-faults`** (R17-166, live, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: commands for which the stub throws, answers an undeclared code and times out
- Then: each is 500 and writes nothing
- Old code: the app had no custom code stubs

**`R17-167.fresh-body-501`** (R17-167, live, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub with a fresh command body
- When: the command is sent
- Then: it is 501 STUB_EMPTY
- Old code: the app had no custom code stubs

**`R17-168.policy-seat`** (R17-168, live, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: the policy reacts with data, with `skip`, with a fresh body, with a throw and with data its command refuses
- Then: data is sent as its command; `skip` sends nothing; the other three fail the reaction
- Old code: the app had no custom code stubs

**`R17-169.plain-inputs`** (R17-169, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: the stub interface is read
- Then: its inputs are plain data types only: no import, no class, no function
- Old code: the app had no custom code stubs

**`R17-170.byte-identity`** (R17-170, unit, core, since 0.6.0)

- Given: every 0.5 example and the 0.5.0 generator, and a model without `custom`
- When: each is generated
- Then: the 0.5 files come byte for byte; there is no `src/custom/`, no `custom/`, no ledger and no stub runtime
- Old code: the app had no custom code stubs

**`R17-171.openapi-stubs`** (R17-171, unit, core, since 0.6.0)

- Given: a library model with a command stub `loan-check` and a policy stub
- When: `openapi.json` and the catalog are read
- Then: a stub command lists 409 CUSTOM_REFUSAL with its codes and 501 STUB_EMPTY; the catalog names the seats
- Old code: a client could not know the answers of a stub

### Proposal 1006 (8 tests)

**`R17-78.section-10-unchanged`** (R17-78, unit, core, since 0.6.0)

- Given: the runtime telemetry example app (`1006-runtime-telemetry`), and models without `telemetry: signals`
- When: the apps are generated
- Then: without it the app is byte for byte the one of `off`; with it the signals are generated
- Old code: the app had no telemetry signals

**`R17-81.outbound-spans`** (R17-81, live, core, since 0.6.0)

- Given: the external systems example app (`0010-external-systems`) and the live app events example app (`0016-live-app-events`), with `telemetry: signals` and a collector
- When: an outbound call that is retried once, and a webhook attempt
- Then: two CLIENT spans with the host only, without path, query or credential; both attempts are counted
- Old code: outbound calls left no trace

**`R17-82.stream-span`** (R17-82, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`) with `telemetry: signals` and a collector
- When: a stream is held open past its first message, then the client leaves
- Then: its HTTP span ends then, with `esdm.stream.sent` and `esdm.stream.end` = `client`; the stream gauge and counter move
- Old code: a stream left no trace

**`R17-83.runtime-metrics`** (R17-83, live, core, since 0.6.0)

- Given: the library example app (`library`) with `telemetry: signals` and a halted read model
- When: the metrics are read
- Then: `esdm_halted{kind="subscription"}` is 1 and each subscription has its lag behind the store head
- Old code: a halted read model was seen only in `/health`

**`R17-84.security-counters`** (R17-84, live, core, since 0.6.0)

- Given: the live app events example app (`0016-live-app-events`) and the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`, with `telemetry: signals`
- When: a failed sign-in, a refresh reuse, a 401, a 403 (also the origin refusal of `/mcp`) and a 429
- Then: each raises its counter by one, a 403 by the code its answer carries
- Old code: refusals were not counted

**`R17-86.json-logs`** (R17-86, live, core, since 0.6.0)

- Given: a help desk app with `telemetry: signals` and a collector
- When: a door call starts a policy, its command and the read model
- Then: every log line parses as JSON with `time`, `level` and `message`; a line in a span has `trace_id`
- Old code: log lines could not be joined to a trace

**`R17-87.export-interval`** (R17-87, live, core, since 0.6.0)

- Given: a help desk app with `telemetry: signals`, a collector and `OTEL_METRIC_EXPORT_INTERVAL=1000`
- When: the app runs for 2 s
- Then: metrics are exported within 2 s; `otel.ts` reads the export interval and the span delay
- Old code: the app had no telemetry signals

**`R17-88.alert-file`** (R17-88, unit, core, since 0.6.0)

- Given: the runtime telemetry example app (`1006-runtime-telemetry`) with sign-in
- When: `alerts/security.yaml` is read
- Then: it is Prometheus rule YAML with the alerts of the metrics the app has
- Old code: an operator wrote the alerts by hand

### Proposal 1007 (10 tests)

**`R17-172.switch`** (R17-172, unit, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`)
- When: the app is generated with and without `mcp: true` on both targets
- Then: without it the app has no MCP module; with it `/mcp` and both metadata paths exist
- Old code: the app had no MCP server

**`R17-177.audience`** (R17-177, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`
- When: a token whose `aud` is the MCP resource alone calls a tool and an HTTP door
- Then: it passes the door of the tool call and no HTTP door
- Old code: the app had no MCP server

**`R17-179.names-equal-openapi`** (R17-179, unit, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`
- When: the tool list and `openapi.json` are read
- Then: the tool names are the operation ids of the command and query routes
- Old code: the app had no MCP server

**`R17-179.tool-set`** (R17-179, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true` with a command door another part adds
- When: the tool list is read
- Then: that door is a tool without a change of the MCP part
- Old code: the app had no MCP server

**`R17-181.rate-buckets`** (R17-181, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true` with rate limits
- When: a door is called as a tool and over HTTP from one address
- Then: both share one bucket
- Old code: the app had no MCP server

**`R17-182.crash-is-rpc-error`** (R17-182, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`
- When: a tool call whose door answers 500
- Then: the answer is -32603 with `Internal error` and no detail
- Old code: the app had no MCP server

**`R17-183.concurrent-same-key`** (R17-183, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`
- When: two tool calls with one `_idempotencyKey` at once
- Then: one event is written
- Old code: the app had no MCP server

**`R17-183.same-call-once`** (R17-183, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`
- When: a keyed tool call
- Then: its command stores the causation of the call
- Old code: the app had no MCP server

**`R17-184.catalog-hidden`** (R17-184, live, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) with `mcp: true`
- When: the catalog is listed and read outside and inside dev mode
- Then: outside dev mode it is neither listed nor readable
- Old code: the app had no MCP server

**`R17-185.lint-codes-mcp`** (R17-185, unit, core, since 0.6.0)

- Given: the agent MCP server example app (`1007-agent-mcp-server`) and fixture models
- When: each fixture is linted with and without `mcp: true`
- Then: 1007-E1, E2, W1 and W2 are raised with it; none without it
- Old code: the app had no MCP server

### Proposal 1008 (3 tests)

**`R16-53.sbom`** (R16-53, unit, core, since 0.5.0)

- Given: the image of an app
- When: the image is built and `/app/sbom.cdx.json` is read
- Then: it is valid CycloneDX 1.6 with every package of the lock and the base image digest
- Old code: nobody could tell which packages an app ships

**`R16-54.audit-and-waivers`** (R16-54, unit, core, since 0.5.0)

- Given: a recorded scanner output and a waiver file
- When: `deno task audit` runs
- Then: a high finding fails, a waived one passes, an expired waiver fails, a finding without a score fails
- Old code: a known high vulnerability shipped unseen

**`R16-55.security-set-generate`** (R16-55, live, core, since 0.5.0)

- Given: the two probe models of the security set
- When: the 1008 runner runs in `generate` mode
- Then: every check passes, a skip only with a reason
- Old code: the security properties were claimed but not checked from outside

### Proposal 1009 (7 tests)

**`R16-56.prod-files`** (R16-56, unit, core, since 0.5.0)

- Given: an app generated from any example
- When: the production files are read and `compose.prod.yaml` is started without each named secret
- Then: the files of R16-56 exist, and the compose file refuses to start without each named secret
- Old code: an app had no way to run in production but the dev compose

**`R16-57.proxy`** (R16-57, live, core, since 0.5.0)

- Given: an app with `compose.prod.yaml` and `APP_DOMAIN=localhost`
- When: ports are probed, a body above the limit is sent, and `/health` and `/_dev` are read through the proxy
- Then: only 80 and 443 answer; the body is 413 at the proxy; `/health` and `/_dev` are 404; the client address is read through the proxy
- Old code: the stores and the dev routes were reachable from outside

**`R16-58.stores-need-login`** (R16-58, live, core, since 0.5.0)

- Given: an app with `compose.prod.yaml`
- When: a connection without credentials is made to each store, and the published ports are listed
- Then: each store refuses it, and no store port is published
- Old code: a store answered anyone on the network

**`R16-59.backup-order`** (R16-59, unit, core, since 0.5.0)

- Given: `ops/backup.sh` with each step stubbed
- When: it runs, once with every step passing and once with a failing step
- Then: it runs MongoDB, event store, PostgreSQL, forget list, files, restic, in that order, and stops at the first failure
- Old code: a backup skipped a failed part and reported success

**`R16-60.restore-test`** (R16-60, live, core, since 0.5.0)

- Given: an app with `compose.prod.yaml` and some data
- When: `backup` then `restore-test` run
- Then: the restore test answers `ok` with zero broken chains
- Old code: a backup was never shown to restore

**`R16-61.runbook`** (R16-61, unit, core, since 0.5.0)

- Given: the README of an app
- When: its section Production is read
- Then: the runbook holds the steps of R16-61 in order and names how long a retired key stays
- Old code: an operator restored without the forget list and brought back forgotten people

**`R16-62.profiles`** (R16-62, unit, core, since 0.5.0)

- Given: the production compose file of an app with uploads
- When: each profile is turned on alone
- Then: each profile adds only its services; `scan` sets StreamMaxLength from the model
- Old code: an optional service ran by default or the scanner refused large uploads

### C4: the conformance runner (7 tests)

**`C4-3.override-publishes-only-the-api`** (C4 §3, unit, core)

- Given: the conformance runner and the scenario of `external-systems`
- When: the compose file of a run is built from both files of the app
- Then: only the api publishes a port; api and worker get `<SYSTEM>_BASE_URL` of the mock for every system of the wiring, a value for every credential of it (R11-24) and the route secrets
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
