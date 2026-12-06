# Blueprint changelog

Newest first. Each version lists the rows it added; the rows themselves are in [BLUEPRINT.md](BLUEPRINT.md).

## 0.3.0 (not released yet)

Released when the release gate (rule 8) holds: the family test catalog, its checker, the shared vectors
and the black-box checks pass everywhere.

First tracked version. Earlier rounds were kept as a working file next to the generators.

- **Round 6, process-manager writes:** R6-1 a step commit is one guarded update and the outbox only grows; R6-2 the
  guard details (live instance, timer arming, a record without a stored position, 16 commit races then transient, insert shape, legacy `halted: false`);
  R6-3 no lane writes the whole instance record (dispatch, strike, forgive, park, drain, ops repair);
  R6-4 a subscription lane never dies silently; R6-5 `modules.json` names the generator and blueprint versions; R6-6 a PM step or send that throws anything counts on the instance, a stop goes to the lane, an unreadable error counts as `unreadable error`; R6-7 any transport failure of the event store is an outage.
- **Change rules** and the version scheme (rule 7).
- Carried over unchanged: sections 0-7, rounds 3, 4 and 5 (2026-12-01 to 2026-12-04).
