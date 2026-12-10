# ESDM Extension Proposal 0007: Dynamic Consistency Boundary Semantics

- **Status:** Accepted in esdm-extensions on 2026-10-24 (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over the core `dynamic-consistency-boundary` kind: its existing string
  fields and its existing structure. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `dynamic-consistency-boundary` (what a generator compiles it to), **by interpretation only**
- **Related:** writes `consults[].criteria` and `invariants[].rule` in
  [0002](0002-feel-rule-expressions.md)'s FEEL and adds list filters to 0002's subset; refuses a
  command the same way as [0001](0001-aggregate-state-machine.md) and 0002 do; observable through
  [1003](1003-domain-console-contract.md)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

Some rules cover many records at once: one account per e-mail address, one company per domain.
An aggregate cannot keep such a rule, because it sees only its own events. Core ESDM already has a
kind for it, the dynamic consistency boundary (DCB): a boundary names the events it consults, the
values that pick one instance (the e-mail address), and the invariants that must hold. What the
core leaves open is **what the code does**. Which events belong to one instance is a prose
sentence, and so is every invariant.

**MEASURED:** four independent generators (TypeScript, PHP, Python, Java) compile no DCB at all. A
model's DCBs produce zero lines of code. Our products keep these rules outside the event store
instead: in a side database, or in a check before the write that two requests at the same moment
can both pass.

This proposal closes the gap in two parts, without new syntax and without a schema change:

1. **A formal boundary.** `consults[].criteria` is a FEEL selector: which events of that type
   belong to one instance (`event.email = email`). `invariants[].rule` is a FEEL predicate over
   those events.
2. **Runtime semantics** every generator implements the same way: which writes are checked, what
   the check sees, how the store refuses a write that raced with another one, and what the caller
   gets back.

## The idea in one example

A user signs up with an e-mail address. No two current users may share one address. Removing a
user frees the address again. **MEASURED** on 2026-10-23: one of our products keeps this rule today
as a unique key in a side database, next to its event store ([Motivation](#motivation) lists it
with three more). The full model is in
[`examples/0007-dynamic-consistency-boundary/`](../examples/0007-dynamic-consistency-boundary/).
This is its boundary, without `scope` and `description`:

```yaml
kind: dynamic-consistency-boundary
name: one-user-per-email
metadata: { annotations: { esdm-extensions.io/lang: feel } }   # the rule strings are FEEL
identifiedBy:
  - { name: email, source: command-payload, field: email }     # one instance per address
consults:
  - boundedContext: identity
    aggregate: user
    event: registered
    criteria: event.email = email
  - boundedContext: identity
    aggregate: user
    event: removed
    criteria: event.email = email
invariants:
  - name: at-most-one-user
    rule: count(events[type = "registered"]) - count(events[type = "removed"]) <= 1
```

Everything in this document except the `criteria` and `rule` strings is core ESDM already. The two
strings are what this proposal adds. The commands `register-user` and `remove-user` stay on the
`user` aggregate. Here is what the generated app does, for one address:

| Step   | Request                                     | Events the check sees for `ada@example.org` | Check                | Result                                                                                                                                  |
|--------|---------------------------------------------|---------------------------------------------|----------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| 1      | `register-user` Ada, `ada@example.org`      | registered                                  | 1 - 0 = 1, at most 1 | Accepted. User A holds the address.                                                                                                     |
| 2      | `register-user` Ada Two, the same address   | registered, registered                      | 2 - 0 = 2            | Refused with 409. Nothing is written.                                                                                                   |
| 3      | `remove-user` A                             | registered, removed                         | 1 - 1 = 0            | Accepted. The address is free.                                                                                                          |
| 4      | `register-user` Ada Again, the same address | registered, removed, registered             | 2 - 1 = 1            | Accepted. User A2 holds the address.                                                                                                    |
| 5      | `register-user` Ada Three, the same address | registered, removed, registered, registered | 3 - 1 = 2            | Refused with 409.                                                                                                                       |
| 6      | `remove-user` A, again                      |                                             |                      | Refused by A's state machine (0001), so the address is not freed twice.                                                                 |
| (rare) | two sign-ups with one new address, at once  | both see no event                           | both pass            | The store accepts the first write. The second write fails its store check, the app decides again, sees 2 - 0 = 2, and refuses with 409. |

The specification below writes each of these behaviours down, so that four generators produce the
same table.

## Motivation

### The rules exist, outside the model

**MEASURED** on 2026-10-23, read from the product sources. Each rule below covers many records:

| Rule                                                                 | Product   | Where it lives today                                                                            |
|----------------------------------------------------------------------|-----------|-------------------------------------------------------------------------------------------------|
| One account per e-mail address. Removing the member frees it.        | product A | A unique key in a side SQLite database. The sign-up writes the events first and the key second. |
| A changed e-mail address must be free; the old address becomes free. | product A | A check in the same side database before the update.                                            |
| One organisation per verified domain.                                | product A | A primary key in the side database, set in one transaction with the claim.                      |
| One company per domain slug, made from the company name.             | product B | A unique index in the document database, plus a check before the insert. A clash is a 409.      |

Two problems follow. First, the rule is not in the model, so a generator cannot keep it, and a
second write path (an import, a console, another service) can skip it. Second, where the rule sits
beside the event store, the two can disagree: in the first row, two sign-ups at once can both write
their events before one of them fails on the unique key.

### The structure is there; the meaning is prose

**DOCUMENTED**, from the core schema (the embedded schemas of `esdm` v0.12.0 and v0.15.0
agree on every point below). A `dynamic-consistency-boundary` carries `scope` (one bounded
context), `identifiedBy`, `consults` and `invariants`. The schema's own comments already fix several
rules:

- `identifiedBy` lists the values that pick one instance. Each comes from the triggering command's
  data (`command-payload`), is fixed (`static`), or is minted (`generated`).
- `consults` names the events that make up the decision state. Each entry has a `criteria`
  "describing which occurrences of that event are relevant for one instance", realised by "tags,
  EventQL, stream queries, or other mechanisms".
- "The append condition is implicit: by default, an instance may append only if no new event
  matching its `consults` selectors has appeared since the read position." Tighter or looser
  conditions "remain an implementation concern".
- `invariants` are "rules that must hold over the consulted decision state before new events may be
  appended".
- A command belongs to exactly one consistency unit: an aggregate or a DCB. The decision logic
  belongs to "the writer that operates within the boundary, typically a DCB-bound `command`".

`criteria` and `invariants[].rule` are prose. They are exactly the two parts a generator needs.

### Nothing compiles it, measured

**MEASURED** on 2026-10-23: the sources of four generators contain no reference to
`dynamic-consistency-boundary`, `consults` or an EventQL precondition. The TypeScript generator
reads a fixed list of kinds and drops the rest without a warning. Every generated write checks only
the subject it writes to.

### Every generator would have to answer the same questions alone

1. which writes a boundary checks;
2. which events belong to one instance, and how the store finds them;
3. whether an invariant sees the state before or after the write;
4. how the check and the write stay one step when two requests race;
5. what the caller gets when the rule is broken, and when the race is lost;
6. what the store's check costs as the store grows.

## Why a convention over the strings, and not a new field

- **There is no other place.** A `consults` entry is `additionalProperties: false`. Its only free
  field is `criteria`, and an invariant's only free field is `rule`.
- **The fields already mean this.** `criteria` already describes which events belong to one
  instance, and `rule` already states what must hold. This proposal writes the same content
  formally.
- **Don't invent.** [0002](0002-feel-rule-expressions.md) already makes a rule string FEEL, with
  `count`, path access and quantifiers live. One addition is needed: list filters. 0002 kept them
  out because a filtered collection "only pays off alongside more collection functions than this
  subset has". An invariant over consulted events is the case where it pays off.
- **The switch already exists.** Whether a string is FEEL is declared exactly as 0002 says:
  generator config, the document annotation `esdm-extensions.io/lang: feel`, or a `feel:` prefix on
  one string. **MEASURED**: the example model below lints with **zero findings** on `esdm`
  v0.15.0.

## Specification

### 1. The selector: `consults[].criteria`

A `criteria` is a FEEL boolean expression that the store can search with. It may contain:

- comparisons `event.<field> = <key>` and `event.<field> = <literal>`, where `<field>` is a data
  property of the consulted event and `<key>` is a `name` from `identifiedBy`;
- `and`, `or` and parentheses.

Nothing else: no functions, no other comparison. A consulted event belongs to an instance when its
`criteria` is `true` for that instance's keys.

```yaml
criteria: event.email = email                                # one field
criteria: event.oldEmail = email or event.newEmail = email   # an event that frees one value and takes another
```

### 2. The rule: `invariants[].rule`

A `rule` is a FEEL boolean expression over two kinds of names:

| Name     | Value                                                                                                                                                               |
|----------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `events` | The events of this instance: a list of `{ type, data }`, oldest first, **including the events this write appends**. `type` is the event's name, `data` its payload. |
| each key | The value of that `identifiedBy` entry for this instance, for example `email`.                                                                                      |

Inside a list filter, `type` and `data` name the current item:
`count(events[type = "removed" and data.reason = "spam"])`.

This proposal adds **list filters** (`list[condition]`) to 0002's subset. Everything else the rule
uses (`count`, `sum`, `every`, `some`, path access, arithmetic) is live in 0002 already.

### 3. Which writes are checked

A write is checked by a boundary when it appends an event that the boundary consults. That holds
for any command: one bound to the boundary, and one bound to an aggregate.

- **The keys of the check.** For an event the boundary consults, each comparison
  `event.<field> = <key>` in its `criteria` gives that key the event's value of `<field>`. A command
  bound to the boundary also takes its keys from `identifiedBy` (`command-payload`, `static`,
  `generated`), as the core says.
- **One write, many instances.** A write that touches several instances (an address that is freed
  and one that is taken) checks each of them.
- **A static key is always known.** A key with `source: static` has its fixed text in every check, also when
  a command of an aggregate writes. It then acts like a literal in the `criteria`.
- **The aggregate checks stay.** A command bound to an aggregate keeps its own checks (0001, 0002,
  the subject check of the store). The boundary adds to them in the same write.

Why every writer, and not only commands bound to the boundary: a rule that another command can
skip is not a rule. And products keep their aggregates: `register-user` stays on `user`.

### 4. One write, step by step

1. Decide the command as today: the aggregate, 0001 and 0002. This gives the events to append.
2. Take the **read position** first, then read the events of all instances that the new events touch
   (section 3), with their `criteria` joined in **one query**.
3. Build `events` for each instance: the events read, then the new events that belong to it.
4. Evaluate every invariant of each boundary. If one is not `true`, refuse (section 6). Nothing is
   written. Only an invariant that the command names in `allowed-while-broken` and that was not `true` over the
   events read alone does not refuse ([0002](0002-feel-rule-expressions.md#when-a-rule-is-broken-already)).
5. Append all events in one write, with one store check over all instances: **no event of them
   was appended after the position of step 2**.
6. If a store check fails, another write came in between. Wait a random part of a pause that doubles with
   each attempt (25 ms, at most 1 s), and start again at step 1, at most 16 attempts in total and not after 20 s.
   Then refuse (section 6).

Why 16 attempts, and not the 3 of an aggregate: many commands of different callers meet on one instance
of a boundary, and every one of them may be accepted. **MEASURED**: with 3 attempts and short pauses, 3 to 5 of 20
bookings at once on 20 free seats were accepted, and the others were told to try again. With the rule above
all 20 are, the last one after 0.5 s on PostgreSQL and 0.9 s on EventSourcingDB; of 50 at once all 50 are, after
0.6 s and 2.7 s. A command that breaks the rule is still refused at once, on its first attempt that sees it.

The read position is the id of the newest event in the store. ESDM core uses the same term in
`dynamic-consistency-boundary`; the DCB specification calls it the sequence position and sends it
as `after`. Taking it before the read is what makes step 5 safe: an event appended after the
read position fails the check, whether the read saw it or not.

### 5. What the store does

The behaviour is the same on every store; the mechanism is the generator's.

- **EventSourcingDB.** Step 2 takes the read position with `read-events` on the subject `/`,
  `recursive`, in `antichronological` order, and stops after the first event: its id is the read
  position. An empty store has none; the bound is then `-1`. Step 2 then reads with an EventQL
  query built from the `criteria`. Reads do not block writes. Step 5 adds one `isEventQlQueryTrue`
  precondition over all instances, **bounded by the read position**: `FROM e IN events WHERE e.id AS INT
  > <read position> AND (<criteria as EventQL>) PROJECT INTO COUNT() == 0`. **DOCUMENTED** by the
  vendor: while an EventQL precondition runs, every other write waits, and an unbounded query reads
  the whole store. A generator **never** emits an unbounded one.

  **MEASURED** on EventSourcingDB 1.2.0, the newest release, on 2026-10-23, at 1,000 and at 24,000
  events (the evaluation licence stops at 25,000):
  - The bound as the documentation writes it, `e.id > <n>`, fails with HTTP 500 ("unknown
    operator: STRING > STRING") as soon as one event above `<n>` exists. It fails in exactly the
    case it is for.
  - `e.id AS INT > <n>` works: accepted for a free address, refused (`precondition-violated`)
    for an address written after the read position, accepted for one written only before it.
  - The cast must not stand in parentheses. `(e.id AS INT) > <n>` gives the same answers but reads
    the whole store: 472 ms against 26 ms at 24,000 events.
  - A write with the bounded check took 26 ms, in the range of a write without a check (40 to 68
    ms in the same run). Without a bound it took 82 ms at 1,000 events and 481 ms at 24,000.
  - Taking the read position with `read-events` newest first took 0.9 ms at both sizes. The EventQL
    query `ORDER BY e.id DESC TOP 1` took 3.7 ms and 43.7 ms: it grows with the store.
  - A query the store cannot evaluate answers 500 on 1.2.0, where the current documentation names
    400.
  **MEASURED** on 1.3.0: a text in EventQL knows the escapes `\"`, `\\`, `\n`, `\r` and `\t` only. Others of JSON (`\u0041`,
  `\b`) are taken and match nothing, so a rule would be checked against no event. A generator escapes the
  quote, the backslash, the line feed and the carriage return and leaves every other character as it is.
- **PostgreSQL.** Steps 2 to 5 run in one transaction that holds a lock covering the instance. A
  lock that serialises all appends qualifies; an advisory lock on a hash of the boundary name and
  the keys is the finer choice.
- **What it costs.** The command reads every event of the instances it touches, each time, so the cost grows with them. On
  EventSourcingDB it also grows with the whole store, because an EventQL query has no index. **MEASURED** on one laptop with
  EventSourcingDB 1.3.0 and PostgreSQL 16, median time of a `book-seat` of the example `courses`, which three
  boundaries judge:

  | Events in the store | Events of the course | EventSourcingDB | PostgreSQL |
  |---|---|---|---|
  | 100 | 0 | 37 ms | 4 ms |
  | 100 | 100 | 41 ms | 5 ms |
  | 1,000 | 0 | 52 ms | 4 ms |
  | 1,000 | 1,000 | 85 ms | 8 ms |
  | 10,000 | 0 | 194 ms | 14 ms |
  | 10,000 | 10,000 | 522 ms | 46 ms |

  With one head read and one query per boundary, the same command took 1.8 s in the last row on EventSourcingDB, and 90 ms on PostgreSQL.
  So choose keys that keep an instance small (one course, one address, one day), and not one instance for a whole company.
- **Faster ways are allowed.** The core leaves "tighter" append conditions to the platform. A
  generator may keep one index subject or one row per instance, so step 2 reads one instance
  instead of searching. It must give the same results as the steps above.

### 6. What the caller gets

A refusal is a `409`, in the shape every generator already uses for 0001 and 0002:

```json
{
  "error": "CONFLICT",
  "message": "register-user breaks at-most-one-user of one-user-per-email",
  "details": {
    "errorCode": "INVARIANT_VIOLATION",
    "command": "register-user",
    "boundary": "one-user-per-email",
    "invariant": "at-most-one-user"
  }
}
```

- The body never contains a key's value. An e-mail address is personal data, and error bodies end
  up in logs.
- After the last lost race, `errorCode` is `CONCURRENT_WRITE` and `invariant` is absent. The caller may
  send the command again.

### 7. Scope of v1

- One bounded context per boundary, as the core says.
- Values are compared exactly as stored. Lower-casing, trimming or any other normalisation is the
  job of whoever writes the event. **MEASURED**: the product in the first motivation row lower-cases
  and trims the address before it stores it.
- An event that frees a value must carry that value, or the selector cannot find it.
- A boundary whose strings are prose is not compiled, with a warning that names it (W4). `--strict` makes this
  an error. Its strings are FEEL as a whole or not at all (0002 E6).

### 8. Commands bound to a boundary, and free-standing events

Core ESDM lets a command name a boundary instead of an aggregate, and lets an event stand in a bounded context
without an aggregate:

```yaml
kind: event
name: seat-booked
scope: { domain: courses, boundedContext: enrolment }
---
kind: command
name: book-seat
scope: { domain: courses, boundedContext: enrolment, dynamicConsistencyBoundary: booking }
publishes: [seat-booked]
```

Such a fact belongs to no single record: a booking is as much a matter of the course as of the student.

- **The stream.** Each bound command writes **one new stream**: subject `/<context>/<id>` with a minted id. All
  events of the command go into it, in the order of `publishes`, in one write. Nothing is appended to it later.
  The type of a free-standing event is `<domain>.<context>.<event>`.
- **The route** is `POST /<context>/<command>` like that of every command, and the answer is `{ "id": <id> }` with
  the minted id. The command has no identity field and no lifecycle word: it always creates.
- **The keys of its own boundary** come from `identifiedBy`:
  - `command-payload`: the field of the command, which must be required or have a default;
  - `static`: the fixed text;
  - `generated`: a new value for each command. `uuid` is the only generator, and the value **is** the minted id
    of the stream.
- **What is checked.** The instance of the command's own boundary is checked always, also when the boundary
  consults none of its events: that is how a booking asks whether the course exists. Every other boundary that
  consults one of the new events is checked as in section 3.
- **The data of an event** is filled by name: from the command's field, else from the key of that name, else from
  the default of the event's schema. An optional field nothing fills is left out. A required one is an error (E9).
- **Reactions** may send a bound command (0005, 0006). The minted id is then derived from the deterministic id of the
  command, as for a create, so a repeat finds its own stream and does nothing.
- **Read models** project free-standing events like others, with `boundedContext` and `event` in the projection. Each
  of them **inserts** a row of its own, unless the annotation `esdm-extensions.io/lifecycle` on the event says
  `mutate` or `delete`. The row key is the first field of the read model's schema, so the event carries it: a
  `generated` key as a field of the event is the usual way.

The example [`courses`](../examples/courses/) has three bound commands.

## Validation: the same two layers as 0002 and 0005

```
esdm lint (raw files, structure)        ← existing gate, unchanged, stays green
   → load documents
   → ModelFactory.create (resolved model)
   → FEEL validate (0002)               ← existing gate
   → mapping validate (0005)            ← existing gate
   → boundary validate                  ← NEW gate, same place, same failure mode
   → adapter.generate
```

**Errors** (generation stops before the adapter runs):

- **E1** A `criteria` is not a selector of section 1: another operator or function, a field that
  the consulted event does not declare, a name that `identifiedBy` does not declare, or two types that do
  not compare. Also: the consulted event does not exist.
- **E2** An `invariants[].rule` is not a boolean FEEL expression over `events` and the keys.
- **E3** A key used in FEEL is named `event`, `events`, `type`, `data` or `item`, or contains `-`. 0002's
  lexer reads `-` as minus.
- **E4** Two `consults` entries name the same event name, so `type` in a rule is ambiguous.
- **E5** A `consults` entry names an event of another bounded context than the boundary's `scope`.
- **E6** A command bound to the boundary lacks a data property that a `command-payload` entry of
  `identifiedBy` names, or the property is optional without a default.
- **E7** A bound command names a boundary that does not exist in its context or publishes an event that is not
  free-standing, or the scope of a command names neither an aggregate nor a boundary.
- **E8** A `generated` key names a generator other than `uuid`.
- **E9** Nothing fills a required field of an event that a bound command publishes, or what fills a field (the command, a key)
  has another type.
- **E10** A context with free-standing events has the name of an aggregate, in whatever context, so their subjects would meet.

E6 to E9 are checked for a boundary of prose strings too.

**Warnings:**

- **W1** A boundary has no invariants, so it checks nothing.
- **W2** No command publishes a consulted event, so no write is ever checked against it.
- **W3** A key never appears in a `criteria`, so a command bound to an aggregate cannot fill it.
  Only for `command-payload` keys, and only when a command outside the boundary writes an event it consults.
- **W4** The strings are prose, so the boundary is not compiled and checks nothing.
- **W5** An invariant reads `today()` or `now()`, so time alone can break it (0002 W4).

## What the generator compiles it to

```yaml
# ESDM (the boundary of the example at the top)
consults:
  - { boundedContext: identity, aggregate: user, event: registered, criteria: event.email = email }
  - { boundedContext: identity, aggregate: user, event: removed,    criteria: event.email = email }
invariants:
  - { name: at-most-one-user, rule: 'count(events[type = "registered"]) - count(events[type = "removed"]) <= 1' }
```

```
// generated (pseudocode), command register-user, on EventSourcingDB
handle(command):
    repeat at most 16 times, within 20 s:
        newEvents = decide(command)                                   // aggregate, 0001, 0002
        email = newEvents[0].data.email                               // from criteria: event.email = email
        position = store.newestEventId()                              // before the read; -1 if empty
        selector = "(e.type == '<registered>' OR e.type == '<removed>') AND e.data.email == " + quote(email)
        seen = store.query("FROM e IN events WHERE " + selector + " ORDER BY e.id PROJECT INTO e")
        events = toItems(seen) + toItems(newEvents)
        if not (count(events, "registered") - count(events, "removed") <= 1):
            refuse(409, "INVARIANT_VIOLATION", "one-user-per-email", "at-most-one-user")
        try:
            store.write(newEvents, [
                isSubjectPristine(newEvents[0].subject),                                  // the aggregate, as today
                isEventQlQueryTrue("FROM e IN events WHERE e.id AS INT > " + position +
                                   " AND " + selector + " PROJECT INTO COUNT() == 0") ])  // the boundary
            return accepted
        catch PreconditionFailed:
            wait(random(min(25 ms * 2^n, 1 s)))                       // another write came in between
    refuse(409, "CONCURRENT_WRITE", "one-user-per-email")
```

`quote` escapes the value for EventQL (section 5), so every text can be a key.

## Examples

### Changing an address

**MEASURED**: the product in the first motivation row lets a user change the address, and the old
address becomes free. Its model today has one event, `email-change-requested`, which carries only
the new address. With this proposal, that event cannot free the old address, because the selector
cannot find it by an address it does not carry. The model has to carry both. A sketch, with a
new event name:

```yaml
consults:
  - { boundedContext: identity, aggregate: user, event: registered,    criteria: event.email = email }
  - { boundedContext: identity, aggregate: user, event: email-changed, criteria: event.oldEmail = email or event.newEmail = email }
  - { boundedContext: identity, aggregate: user, event: removed,       criteria: event.email = email }
invariants:
  - name: at-most-one-user
    rule: >-
      count(events[type = "registered"]) + count(events[type = "email-changed" and data.newEmail = email])
      - count(events[type = "email-changed" and data.oldEmail = email]) - count(events[type = "removed"]) <= 1
```

One `email-changed` touches two instances: the old address (one fewer holder) and the new one (one
more). The write checks both, in one step.

### One organisation per verified domain

**MEASURED**: the same product lets one organisation verify a domain, and a second organisation
that tries the same domain gets a 409. Disabling the domain or closing the organisation frees it.
The rule lives in a side database today, so its model has no such events yet. A sketch, with new
event names:

```yaml
identifiedBy:
  - { name: domain, source: command-payload, field: domain }
consults:
  - { boundedContext: account, aggregate: organisation, event: domain-verified, criteria: event.domain = domain }
  - { boundedContext: account, aggregate: organisation, event: domain-disabled, criteria: event.domain = domain }
invariants:
  - name: one-owner
    rule: count(events[type = "domain-verified"]) - count(events[type = "domain-disabled"]) <= 1
```

## How it composes

- **0001** keeps the aggregate's own lifecycle. In the example, it is what stops a second
  `remove-user` from freeing an address twice.
- **0002** is the language of `criteria` and of every invariant. This proposal adds list filters to
  its subset.
- **1003** shows a refusal like any other 409. Showing a boundary's instances in the console is a
  follow-up amendment of 1003, not part of this proposal.
- **0006**: a process manager can react to the events a boundary allowed. A boundary never reacts;
  it only allows or refuses a write.

## Backwards compatibility

Total for the schema: no field is added, and the example lints with zero findings on `esdm`
v0.15.0 (**MEASURED**). Models whose boundaries keep prose strings stay valid. Generators compile
nothing for them today and skip them with a warning under this proposal, so their output does not
change. A strict mode turns that warning into an error.

## Out of scope (v1)

- **Normalising values** (lower case, trim) inside the model. v1 compares exactly; the writer
  normalises.
- **Holding a freed value back for a while** before someone else may take it. dcb.events shows how:
  the events carry the day they happened, and the command carries today's date.
- **A new rule over old data.** If the history already breaks the rule for one instance, every
  write that touches that instance is refused until someone fixes the data. v1 has no check that
  finds such instances before the rule goes live.
- **Rules across bounded contexts.** The core leaves them to process managers.
- **Hashed keys in the store.** dcb.events and the EventSourcingDB documentation both advise hashing
  personal values in tags and subjects. v1 stores no tag and no subject per key, so nothing extra is
  stored; a generator that adds an index (section 5) hashes its keys.

## Implementation status

Implemented in all seven generators (see the repository [README](../README.md)), on both event stores, with section 8 and all codes. The scenarios
[`users`](../conformance/scenarios/users.yaml) (commands of an aggregate) and
[`courses`](../conformance/scenarios/courses.yaml) (bound commands, free-standing events, static and generated
keys) run the examples against golden answers that were checked by hand against this text. The vector suites
`boundary-check` and `model-gates` hold the pure parts. On EventSourcingDB the precondition is the EventQL query
of section 5, checked against a real store.

## Prior art

- **The DCB specification** (dcb.events): an append condition is a query of event types and tags
  plus an "after" position, and the store fails the append if a matching event came after it. Its
  unique username example tags every event that takes or frees a username with that username, and
  its username change emits one event that frees and one that takes. This proposal uses event
  fields instead of tags, because ESDM events have no tags.
- **EventSourcingDB**: supports the DCB pattern through the `isEventQlQueryTrue` precondition. Its
  documentation states that every other write waits while such a precondition runs, and that an
  unbounded query reads the whole store; it shows the bound `e.id > <position>`, which fails on
  1.2.0 (section 5 has the form that works). Its article on
  e-mail uniqueness advises against an unbounded query per sign-up, and names a subject per hashed
  address and a reservation as alternatives. Section 5 keeps the bound, and allows the index.
- **Axon Framework 5**: `AppendCondition` with event criteria built from tags and types, checked
  against a consistency marker, the position the decision read up to.
- **Marten**: uniqueness through a unique index on a projection that commits in the same
  transaction as the events.
- **Disintegrate**: validation queries per decision; its PostgreSQL store runs the check in a
  serialisable transaction and turns a serialisation failure into a concurrency error.
- **Greg Young, "Eventual Consistency and Set Validation"**: first ask what a duplicate costs the
  business; often detecting and fixing it later is enough. This proposal is for the rules where a
  duplicate is not acceptable.
- **The reservation pattern** (for example Oskar Dudycz on uniqueness in event sourcing): reserve
  the value in a stream of its own first, then write the record. Section 5's index is the same idea
  inside one atomic write.

## References

- ESDM core schema, `dynamic-consistency-boundary`: https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- DCB specification: https://dcb.events/specification/ and unique username: https://dcb.events/examples/unique-username/
- EventSourcingDB preconditions: https://docs.eventsourcingdb.io/fundamentals/preconditions/
- EventSourcingDB, dynamic consistency boundaries: https://docs.eventsourcingdb.io/best-practices/dynamic-consistency-boundaries/
- EventSourcingDB blog, e-mail uniqueness (2026-04-30): https://docs.eventsourcingdb.io/blog/2026/04/30/email-uniqueness-in-event-sourcing/
- EventSourcingDB blog, there is no row to lock (2026-08-27): https://docs.eventsourcingdb.io/blog/2026/08/27/there-is-no-row-to-lock/
- Axon Framework `AppendCondition`: https://apidocs.axoniq.io/latest/org/axonframework/eventsourcing/eventstore/AppendCondition.html
- Marten, unique constraints: https://event-driven.io/en/unique_constraint_in_marten_event_store/
- Oskar Dudycz, uniqueness in event sourcing: https://event-driven.io/en/uniqueness-in-event-sourcing/
- PostgreSQL, constraints and explicit locking: https://www.postgresql.org/docs/current/ddl-constraints.html and https://www.postgresql.org/docs/current/explicit-locking.html
- [0001](0001-aggregate-state-machine.md), [0002](0002-feel-rule-expressions.md),
  [1003](1003-domain-console-contract.md), [0006](0006-process-manager-semantics.md)
