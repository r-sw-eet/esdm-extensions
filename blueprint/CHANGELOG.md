# Blueprint changelog

Newest first. Each version lists the rows it added; the rows themselves are in [BLUEPRINT.md](BLUEPRINT.md).

## 0.3.0 (not released yet)

Released when the release gate (rule 8) holds: the family test catalog, its checker, the shared vectors
and the black-box checks pass everywhere.

First tracked version. Earlier rounds were kept as a working file next to the generators.

- **Round 7, behaviours that had no rule:** R7-1 to R7-14 (lifecycle verbs, FEEL and dates, values, search, deleted and
  old rows, halts, start of an app, external systems, compose file, CLI, one hash chain and
  `ops verify` for the PostgreSQL stores); R7-15 to R7-18 (null, types, sums, date-times and keywords in FEEL, where `=` and `!=` with null and
  between two types follow DMN; a timer set
  again with a null date; a parameter compared with a literal, the order of booleans and rows with a null field in list queries; 50 events on
  `/_dev/events`).
- **Round 6, process-manager writes:** R6-1 a step commit is one guarded update and the outbox only grows; R6-2 the
  guard details (live instance, timer arming, a record without a stored position, 16 commit races then transient, insert shape, legacy `halted: false`);
  R6-3 no lane writes the whole instance record (dispatch, strike, forgive, park, drain, ops repair);
  R6-4 a subscription lane never dies silently; R6-5 `modules.json` names the generator and blueprint versions; R6-6 a PM step or send that throws anything counts on the instance, a stop goes to the lane, an unreadable error counts as `unreadable error`; R6-7 any transport failure of the event store is an outage.
- **Decided while the tests were written:** R6-2 (c) counts 16 commits in all; (e) a revived instance keeps `failures`;
  (f) `position: null` equals missing; R5-2 names what a driver without a setting does; R5-3 also covers `failures`;
  section 3 states null in FEEL, the number grammar of query parameters and the suffix order of the stemmer.
- **Sections 1, 2, 3, 4 and 7** say what the rows R3 to R6 changed, so a section and a row no longer differ.
- **Family tests:** [tests.md](tests.md) with the test IDs, [vectors/](vectors/README.md) with the shared vectors. The
  tests of all five generators that are not about their language are merged into one set. Each ID has a tier (`core` on
  every run, `full` on demand and before a release) and a proposal. Every behaviour in it has a stated rule.
- **Change rules** and the version scheme (rule 7).
- Carried over unchanged: sections 0-7, rounds 3, 4 and 5 (2026-12-01 to 2026-12-04).
