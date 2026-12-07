# Blueprint changelog

Newest first. Each version lists the rules it added and the gap each one closed, grouped by the round in which they were
found. The rules themselves are in [BLUEPRINT.md](BLUEPRINT.md), their cases in [tests.md](tests.md).

## 0.3.0 (not released yet)

Released when the release gate (change rule 8) holds. First tracked version; earlier rounds were a working file next to the
generators.

- **Shape.** Every rule stands in the section of its topic, as one sentence with its ID. The tables per round, with what a rule
  replaced and where it was proven, are gone.
- **Family tests.** [tests.md](tests.md) with the test IDs and [vectors/](vectors/README.md) with the shared vectors. The tests
  of all five generators that are not about their language are merged into one set. Each ID has a tier (`core` on every run,
  `full` on demand and before a release) and a proposal.
- **Change rules** and the version scheme (rule 7).

### Round 7: behaviours that had no rule

R7-1 to R7-14 were found when the test suites of the five generators were merged, R7-15 to R7-18 when the shared vectors were
made.

- R7-1, lifecycle of a command: was only in code, and one generator lacked the verb `list`.
- R7-2, default event source: was only in code.
- R7-3, three-valued logic and dates: two generators gave two due dates for one month after 31 January.
- R7-4, NUL, whole numbers and store times: PostgreSQL cannot store NUL, and the two targets answered differently.
- R7-5, search: two generators skipped the synonyms of a cut word.
- R7-6, deleted rows: an insert that was delivered again brought the row back.
- R7-7, rows of an older release: an upgrade left them out of search and sort.
- R7-8, halted reads, halt texts, undeclared subscriptions: held in some generators only.
- R7-9, waiting instances: held in one generator only.
- R7-10, first start and heartbeat: a policy that starts at the end missed the first events.
- R7-11, external systems: generators passed an event whose call has no wiring, and 0010 left the bad inbound body and the answer
  of a mutate open.
- R7-12, compose file: held in some generators only.
- R7-13, `targets --json`: was tested in some generators only.
- R7-14, hash chain and `ops verify`: three generators had a chain over different fields, two had none.
- R7-15, the open ends of FEEL: each language gave its own answer to null (1, an error, or a text with `null` in it). `=` and `!=`
  with null and between two types follow DMN.
- R7-16, a timer set again with a null date: the old arming stayed and fired at the old date.
- R7-17, list queries: an example of 0008 compared a parameter with a literal and its list of forms did not; the order of
  booleans and rows with a null field were not stated.
- R7-18, `/_dev/events`: the number 50 held for some implementations only.

### Round 6: process manager writes

- R6-1, guarded step commit: a feed lane that replaced the whole record dropped a command of a concurrent step, sent a command
  twice, or lifted a halt.
- R6-2, its details: each generator had added another part of the guard, and the number of commits tried was 3, 16 or without
  limit. A timer guard that wanted exactly -1 stranded the timers of a record without a position for ever.
- R6-3, no whole-record writes: dispatch, park, drain and repair still saved whole records in some generators.
- R6-4, lanes never die silently: a lane that ended without closing its event froze the cursor while the subscription still
  said `running`.
- R6-5, versions in `modules.json`: nothing tied a generated app to the contract it was built against.
- R6-6, throws count on the instance: one bad instance could halt every instance of its manager.
- R6-7, transport failures are outages: a broken connection on a quiet feed counted as fatal, and the feed stayed `retrying`
  after the store came back.

### Round 5: exactly-once under process kills

- R5-1, a sent command leaves the outbox alone: a whole-record save after a send brought the command back, and it was sent
  twice.
- R5-2, MongoDB bounds: driver defaults wait 120 s or without limit on the dead connections after a kill, while the lanes froze and
  reactions were skipped.
- R5-3, count writes survive an outage: a lost count let an event fail more than 3 times.

### Round 4

- R4-1, SQLSTATE 42501: a missing right was fatal instead of misconfigured.
- R4-2, a caller's id is a JSON string: a wrong type answered INVALID_INPUT, and a null minted an id.
- R4-3, text of INVALID_ID: it still named `.` and `~`.
- R4-4, cut-off answers: a 2xx counted as delivered as soon as its status line arrived.
- R4-5, bodies and field issues: no shape was stated.
- R4-6, correlation id: the headers and the path of a reaction were not stated.

### Round 3

- R3-1, one safe id alphabet: `.` and `~` passed the check and gave 500 on EventSourcingDB, whose subjects accept only this
  alphabet (measured on 1.3.0: `.`, `~`, `:`, `@`, `+`, `=`, `'`, `%` and non-ASCII answer 400).
- R3-2, position -1: an instance started at 0, so EventSourcingDB's first event (position 0) was dropped on its retry. PostgreSQL
  ids start at 1.
- R3-3, the cursor before its first save: it was confused with the position of an instance.
- R3-4, MongoDB index conflicts: the codes were listed without how to prove them.
- R3-5, telemetry names: only the export interval was stated, and one target had no store span.
- R3-6, refused input is a router error: one generator refused input before the span.
- R3-7, query refusals: the blueprint named another code (INVALID_QUERY_PARAMETER) than 0008.
- R3-8, UUIDv7: UUIDv4 was stated and a ULID was built.
- R3-9, the probe of EventSourcingDB: it looked at the `Server` header, which a proxy drops and one SDK cannot read. `/api/v1/ping`
  is deprecated (Sunset 2027-01-31 on 1.3.0).
- R3-10, `halted: false`: such an instance was listed as halted and never sent its commands.
- R3-11, skip of a timer halt: the arming stayed, so the timer fired and halted again.
- R3-12, one count per step: steps shared a count, so an instance halted on the first failure of another step.
