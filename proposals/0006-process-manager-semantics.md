# ESDM Extension Proposal 0006: Process Manager Semantics

- **Status:** Accepted in esdm-extensions on 2026-10-23 (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over the core `process-manager` kind: its existing string fields and
  its existing structure. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `process-manager` (what a generator compiles it to), **by interpretation only**
- **Related:** writes `reactions[].rule` and `endsWhen[].condition` in
  [0002](0002-feel-rule-expressions.md)'s FEEL; reuses [0005](0005-reaction-payload-mapping.md)'s
  mapping for what an emitted command carries; leans on [0001](0001-aggregate-state-machine.md) to
  make an emitted command safe to repeat; observable through
  [1003](1003-domain-console-contract.md)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

Core ESDM already gives a process manager real structure: a correlation field, start events, end
conditions, named timers, and a list of reactions, each with the commands it emits and the timers
it arms or cancels. What the core leaves open is **what the code does**. The state change of a
reaction is a prose sentence. Nothing says when a reaction applies, what an emitted command
carries, how a timer behaves across a restart, or what a duplicate delivery does.

**MEASURED:** four independent generators (TypeScript, PHP, Python, Java) compile no process
manager at all. A model's process managers produce zero lines of code.

This proposal closes the gap in two parts, without new syntax and without a schema change:

1. **A formal reaction.** A reaction's `rule` is a FEEL context with up to three entries:
   `condition` (does the reaction apply), `set` (the new state) and `emit` (what each emitted command
   carries). `endsWhen[].condition` is a FEEL predicate over the state.
2. **Runtime semantics** every generator implements the same way: instance lifecycle, one ordered
   feed, one atomic step per reaction, durable timers that ignore stale firings, and
   at-least-once command dispatch.

## The idea in one example

A product lets a new account try a paid plan for 4 weeks. When the trial ends and the account
has not subscribed, it moves to the free plan. **MEASURED** on 2026-10-23: this rule runs today in
one of our products as a hand-written daily job ([Examples](#examples) lists it with two more). In
ESDM it is a process manager with a timer. The full model is in
[`examples/0006-process-manager/`](../examples/0006-process-manager/). This is its process manager
with the real trial length (the example uses 3 seconds for its test), without `scope`,
`description` and the delivery fields:

```yaml
kind: process-manager
name: trial-expiry
metadata: { annotations: { esdm-extensions.io/lang: feel } }   # the rule strings are FEEL
correlatedBy: { source: event-field, field: id }      # one instance per account id
state:
  type: object
  properties:
    id: { type: string }
    paid: { type: boolean }
    outcome: { type: string }
startsWhen:
  - { boundedContext: billing, aggregate: account, event: trial-started }
endsWhen:
  - { name: decided, condition: state.outcome != null }
  - { name: free-trial, condition: state.paid = false }
timers:
  - { name: trial-end, after: { value: 4, unit: weeks } }
reactions:
  - when: { boundedContext: billing, aggregate: account, event: trial-started }
    rule: "{ set: { paid: event.paid } }"
    setTimers: [trial-end]
  - when: { boundedContext: billing, aggregate: account, event: subscribed }
    rule: '{ set: { outcome: "subscribed" } }'
  - when: { boundedContext: billing, aggregate: account, event: moved-to-free-plan }
    rule: '{ set: { outcome: "free plan" } }'
  - when: { timer: trial-end }
    rule: '{ set: { outcome: "expired" }, emit: { "move-to-free-plan": { id: state.id } } }'
    emits: [{ boundedContext: billing, aggregate: account, command: move-to-free-plan }]
```

Everything in this document except the `rule` strings is core ESDM already. The `rule` strings
are what this proposal adds. Here is what the generated app does with it, for three accounts:

| When   | What arrives                         | What the generated code does                                                                                                      |
|--------|--------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| day 0  | `trial-started` for A, a paid plan   | Creates instance A (key: A's `id`), state `{ id: A, paid: true, outcome: null }`. Arms `trial-end` for day 28. Commits both.      |
| day 0  | `trial-started` for B, a paid plan   | Creates instance B with its own timer.                                                                                            |
| day 0  | `trial-started` for C, the free plan | Sets `paid` to `false`. `endsWhen` holds at once: instance C retires, and the timer it armed is cancelled.                        |
| day 3  | `subscribed` for B                   | Sets `outcome` to `"subscribed"`. Instance B retires and its timer is cancelled.                                                  |
| day 5  | the app restarts                     | Nothing is lost: state, armed timers and the last applied event are stored. No event is applied twice.                            |
| day 28 | the timer of A fires                 | Sets `outcome` to `"expired"` and commits, together with the command. Instance A retires. Then `move-to-free-plan` is sent for A. |
| day 28 | `moved-to-free-plan` for A           | Instance A has retired: ignored.                                                                                                  |
| (rare) | `move-to-free-plan` for A, again     | Only after a crash between the commit and the send. The account's state machine does not admit it from `free`: rejected.          |

The specification below writes each of these behaviours down, so that four generators produce
the same table.

## Motivation

### The structure is there; the behaviour is prose

**DOCUMENTED**, from the core schema (the embedded schemas of `esdm` v0.12.0 and v0.15.0
agree on every point below). A `process-manager` carries `scope`, `deliveryGuarantee`,
`idempotency`, `correlatedBy`, `state` (a JSON Schema), `invariants`, `constraints`,
`startsWhen`, `endsWhen`, `timers` and `reactions`. The schema's own comments already fix several
rules:

- `correlatedBy: { source: event-field, field }` names a field that exists, with the same value,
  on every event in `startsWhen` and in `reactions[].when`. Its value is the instance key.
- A `startsWhen` event creates an instance when its key does not identify one yet; otherwise it
  is delivered to the existing instance through `reactions`.
- `endsWhen` is evaluated "after each reaction", and the instance retires if any condition holds.
- A timer is either `after` (a structured, calendar-based delay) or `at` (a state field that holds
  the moment, read "when the timer is set").
- A reaction's `rule` is "the natural-language description of the state transition and any
  decisions that follow".

That last sentence is the gap. The state transition, which is the core of a process manager, is
prose by design.

### Nothing compiles it, measured

**MEASURED** on 2026-10-23: the sources of four generators (TypeScript, PHP, Python, Java)
contain no reference to `process-manager` under any spelling. A model that declares one gets no
code for it. In practice the time-driven work moves into hand-written scheduled jobs outside the
model, which is exactly the behaviour a model should own. **MEASURED** in our own products: the
three rules under [Examples](#examples) all run that way today.

### Every generator would have to answer the same questions alone

To compile the kind, a generator must decide, at least:

1. what state a new instance starts with;
2. how an event finds its instance, and what a start event does to a running one;
3. what an event does after its instance has ended;
4. in which order events and timer firings apply;
5. what a redelivered event does;
6. from which moment an `after` delay counts;
7. what happens to a timer that fires after it was cancelled or re-armed;
8. when a timer that fell due during downtime fires;
9. what an emitted command carries, and whether a re-dispatch creates a second aggregate;
10. what a reaction that fails does to the instance.

[0005](0005-reaction-payload-mapping.md) found that two generators converged on the same unwritten
rule for policies. For process managers there is nothing to converge on yet, so this proposal
follows 0005's choice: specification first, before any implementation can drift.

## Why a convention over `rule`, and not a new field

- **There is no other place.** A reaction is `additionalProperties: false`, and annotations exist
  only per document. **MEASURED** on `esdm` v0.15.0: an `annotations` entry on one reaction fails
  `esdm lint`.
- **The field already means this.** The schema defines `rule` as the description of "the state
  transition and any decisions that follow". This proposal writes the same content formally.
- **Don't invent.** [0002](0002-feel-rule-expressions.md) already lets a `rule` string be FEEL and
  already lists `process-manager.endsWhen[].condition` among the fields it affects. FEEL contexts
  nest, so one context per reaction holds the condition, the state change and the payloads.
  [0005](0005-reaction-payload-mapping.md) already uses a context literal as a payload.
- **The switch already exists.** Whether a string is FEEL is declared exactly as 0002 says:
  generator config (`options.rules.lang: feel`), the document annotation
  `esdm-extensions.io/lang: feel`, or a `feel:` prefix on one string. **MEASURED**: the example
  model below, with its FEEL rules and the annotation, lints with **zero findings** on `esdm`
  v0.15.0.

## Specification

### 1. The reaction rule

When FEEL is declared, a reaction's `rule` is a FEEL context literal with up to three entries:

| Entry       | Value                           | Meaning                                                                                        |
|-------------|---------------------------------|------------------------------------------------------------------------------------------------|
| `condition` | a boolean expression            | The reaction applies only when it is `true`. Absent means `true`.                              |
| `set`       | a context of state properties   | New values for the named state properties. Properties not named keep their value.              |
| `emit`      | a context keyed by command name | For each command in the reaction's `emits`, its payload: a 0005 mapping, or `null` (not sent). |

```yaml
reactions:
  - when: { timer: trial-end }
    rule: |
      {
        set:  { outcome: "expired" },
        emit: { "move-to-free-plan": { id: state.id } }
      }
    emits:
      - { boundedContext: billing, aggregate: account, command: move-to-free-plan }
```

- **Two roots, nothing else.** Identifiers are paths from `state` (the instance state before the
  reaction) or `event` (the triggering event's data), plus 0002's functions (`now()`, `today()`,
  `duration()`). In a timer reaction `event` is not bound. In `endsWhen` only `state` is bound.
  Two roots, always written out, keep a reaction readable when the state and the event share a
  property name.
- **Command names are string keys.** Command names are kebab-case, so `emit` uses FEEL's
  string-literal keys: `{ "move-to-free-plan": { ... } }`. FEEL allows a context key to be a name or
  a string literal.
- **`null` means "not this time".** An `emit` value that evaluates to `null` sends no command. With
  0002's `if ... then ... else`, that is conditional emission without new syntax:
  `"move-to-free-plan": if state.paid then { id: state.id } else null`. The branches may be `if` again, so an
  emit value is a context, `null`, or an `if` over emit values. Each context in it is checked on its own.
- **`{}` is a valid rule.** The reaction then only arms or cancels timers.

### 2. One reaction, step by step

1. Evaluate `condition` against `state` and `event`. If it is not `true`, stop: nothing changes except
   the stored position (step 7).
2. Evaluate every `set` value against the **old** state, then apply them together.
3. Cancel the timers in `cancelTimers`.
4. Arm the timers in `setTimers` (section 7). An `at` timer reads the **new** state.
5. Evaluate `emit` against the **new** state and `event`. A reaction that raises a counter emits
   with the raised value.
6. Evaluate `endsWhen` against the new state. If any condition holds, the instance retires and all
   its armed timers are cancelled. The commands from step 5 are still sent.
7. Commit (section 5).
8. Dispatch the commands (section 6).

### 3. Instances

- **Key.** The value of `correlatedBy.field` in the event's data, as a string. An older event without a value (absent,
  null or empty) belongs to no instance and is passed over with a warning.
- **Start.** A `startsWhen` event whose key has no live instance creates one. Its state starts
  with each property's JSON Schema `default`, or `null` where there is none. If the state declares
  a property with the correlation field's name, it is set to the key. Then the event's own
  reaction runs, if the model has one.
- **Running.** A `startsWhen` event whose key has a live instance is an ordinary reaction, as the
  core schema says.
- **No instance.** Any other event whose key has no live instance is ignored. That is not an
  error: a `subscribed` event for an account whose trial started before the process manager was
  deployed finds nothing to change.
- **Retired.** A retired instance is kept as a record of its key and the position at which it
  retired. A later event for that key is ignored, unless it is a `startsWhen` event: that one
  starts a new instance with the same key. A redelivered event sits at or below the retirement
  position, so redelivery never revives an instance.
- **Never started.** An instance whose start event failed and was skipped has applied nothing. It takes only a `startsWhen`
  event, like a retired one.

### 4. One ordered feed

- A process manager reads one feed: every event named in `startsWhen` or `reactions[].when`, in
  the event store's global order. Every store the generators target has one.
- For one instance, events and timer firings apply one at a time. Different instances may run in
  parallel.
- Each instance stores the position of the last event it applied. An event at or below that
  position is skipped. This is what `idempotency.owner: self` means for a generated process
  manager, and it holds by construction.
- The feed's own position is durable. After a restart the process manager resumes after the last
  committed event; it never starts over.
- A process manager deployed into a running system starts at the feed's current end. It does
  **not** replay history, because replaying history would send commands that were sent before.
- "Current end" is fixed **before the app accepts its first request**. A manager that fixes it
  lazily, on its first poll, misses the events of the first requests after boot.

### 5. One atomic step per reaction

The new state, the armed timers, the instance's position, its retirement and the commands to
dispatch are committed **together, or not at all**. Where a target keeps them is its own choice:
a stream of the process manager's own events, a row, or a document. A crash between any two of
them would either lose a command or apply an event twice.

### 6. Dispatching commands

- A command goes through the same path as a command from outside: the same validation, the same
  [0001](0001-aggregate-state-machine.md) lifecycle checks, the same 0002 guards.
- Dispatch starts after the commit and is retried on infrastructure failure until the command is
  accepted or rejected. A **rejection** by a business rule (lifecycle, guard, invariant) is final: it
  is logged, not retried, and in v1 the process manager does not react to it. A refusal of the
  command itself (a schema conflict, an invalid id, a malformed payload) is a failed attempt: 3 halt
  the instance ([1002](1002-runtime-contract.md) §6).
- Each command gets a **deterministic id**: process manager name, instance key, trigger (the
  event's position, or the timer's arming id) and the command's index in `emits`. Logs and the
  console use it to trace a command back to its reaction.
- **Identity.** 0005's rule applies: if the mapping assigns the target aggregate's identity field,
  that value is used. If it omits it, the generator mints one, and for a process manager the
  minted identity **must be derived from the deterministic id**. A re-dispatch then targets the
  same new aggregate, and the store's "subject is new" check rejects the repeat instead of
  creating a second aggregate.
- **Duplicates.** A command can be sent twice only after a crash between the commit and the end
  of its dispatch. The model owns tolerating that, as core ESDM's `idempotency` already says. The
  validation warning W3 below flags an emitted command that a repeat would apply twice.

### 7. Timers

- **Arming.** `setTimers` arms a declared timer. Each arming gets a new arming id, derived from the process manager, the
  instance, the timer and what armed it: the event's position or the arming id of the firing timer, never the time. A replay
  gives the same ids, so a command of a firing that happened before is recognised. Arming a timer
  that is already armed replaces it.
- **`after`** counts from the trigger's time: the recorded time of the triggering event, or the
  due time of the firing timer when a timer reaction re-arms. A process manager that was down
  therefore does not drift, and replays compute the same due times. Arithmetic is calendar-based,
  as the core schema says, in UTC. There is no setting for another time zone.
  A month or year that lands on a day the month lacks gives the last day of that month: one month
  after 31 January is 28 or 29 February.
- **`at`** reads the named state property after `set`. It must hold a date-time. If it is `null`,
  the timer is not armed and the app logs a warning. If the timer was armed before, that arming is
  cancelled. Setting that property to `null` is therefore
  the way to leave a timer unarmed.
- **Firing.** A timer fires at or after its due time, never before. A due time in the past fires
  at once. A timer that fell due while the app was down fires once, after the app is back.
- **Stale firings are dropped.** A firing whose arming id is no longer the armed one (cancelled,
  re-armed, or the instance retired) does nothing. NServiceBus documents the same problem: a
  timeout cannot be revoked, so the saga checks its own state when it arrives (see *Prior art*).
  The arming id makes that check mechanical.
- **Once.** A firing removes the timer from the armed set in the same atomic step as its reaction,
  so it applies once. The reaction may arm the same timer again: that is how reminders and
  retries repeat.
- **Order.** An event that was stored when a timer came due is applied before the timer fires, also after downtime,
  after the repair of a halted instance and in a replay. So a subscription that arrives before the trial ends always cancels
  the timer, however late the process manager reads it. While the feed is halted or behind, no timer of the process manager
  fires. The order between a firing and an event that is stored after the due time is not specified: a model must not depend on
  it, and a conformance scenario must leave time between them.

### 8. Failure

A reaction that fails at runtime (a FEEL evaluation error, a store error, a commit the store
refuses) is retried. If it keeps
failing, **that instance halts**: it applies nothing more and the failure is reported. It never
skips the event, because a skipped event leaves the instance with a state that no longer matches
its history. Other instances continue.

What counts as a retryable failure, and that the feed itself never moves past an event whose
handling threw, is fixed for every subscription by [1002](1002-runtime-contract.md).

### 9. Scope of v1

- v1 compiles `deliveryGuarantee: at-least-once` with `idempotency.owner: self`. Other
  combinations are rejected at generation time.
- A process manager's `invariants` and `constraints` are not compiled. The state of an instance follows from
  events that have happened, so there is nothing left to refuse. A FEEL rule there warns (0002 W2).
- A process manager whose rules are prose is not compiled, with a warning that names it (W5). `--strict` makes
  this an error. Its strings are FEEL as a whole or not at all (0002 E6).

## Validation: the same two layers as 0002 and 0005

```
esdm lint (raw files, structure)        ← existing gate, unchanged, stays green
   → load documents
   → ModelFactory.create (resolved model)
   → FEEL validate (0002)               ← existing gate
   → mapping validate (0005)            ← existing gate
   → process-manager validate           ← NEW gate, same place, same failure mode
   → adapter.generate
```

**Errors** (generation stops before the adapter runs):

- **E1** `correlatedBy.field` is not a required data property of every event in `startsWhen` and
  `reactions[].when`, or one of these events does not exist.
- **E2** `setTimers`, `cancelTimers` or `when: { timer }` names a timer that `timers` does not
  declare.
- **E3** `timers[].at` names a state property that is not a `string` with `format: date-time`, or
  `after` has a unit other than seconds, minutes, hours, days, weeks, months and years.
- **E4** The same trigger appears in more than one reaction. The core calls uniqueness a modeling
  rule; v1 checks it, because two reactions for one trigger have no defined order.
- **E5** A `rule` is not a FEEL context, has an entry other than `condition`, `set` and `emit`, does not
  parse, has a `condition` that is not boolean, or `set` names a property the state does not declare.
- **E6** The keys of `emit` are not exactly the reaction's `emits` commands, or a mapping fails
  0005's checks against the command's `data` (unknown key, missing required property
  without a default). A reaction with `emits` and a rule without `emit` has this error too.
- **E7** An identifier does not bind: `state.x` needs a state property `x`, `event.x` a data
  property `x` of the trigger event; `event` in a timer reaction or in `endsWhen` is an error. The same
  code says that a value of `set` or `emit` does not fit the type of its field.
- **E8** An `endsWhen[].condition` does not parse or is not a boolean expression over `state`.
- **E9** A combination outside v1 (section 9): another `deliveryGuarantee`, `idempotency.owner` or
  `correlatedBy.source`.
- **E10** A rule, an `endsWhen[].condition` or `timers[].at` reads a state property that no `set` assigns, that has no
  `default` and that is not the correlation field. It would be null for ever.

**Warnings:**

- **W1** A `startsWhen` event has no reaction.
- **W2** A declared timer is never armed, or no reaction handles it.
- **W3** An emitted command may apply twice when repeated: its aggregate has no 0001 state
  machine, or the machine admits the command in a state that the command's own event leads to. An event
  without a transition leaves the state as it is, so a command with only such events is admitted again.
  A create and a command bound to a boundary (0007) do not warn when repeated, the store refuses the
  second write.
- **W4** The state does not declare the correlation property, so reactions cannot read the key.
- **W5** The rules are prose, so the process manager is not compiled.

## What the generator compiles it to

```yaml
# ESDM (the timer reaction of the example at the top)
- when: { timer: trial-end }
  rule: '{ set: { outcome: "expired" }, emit: { "move-to-free-plan": { id: state.id } } }'
  emits: [{ boundedContext: billing, aggregate: account, command: move-to-free-plan }]
```

```
// generated (pseudocode, any target language)
onTimer(instance, firing):
    if firing.armingId != instance.timers["trial-end"]?.armingId: return       // stale
    remove instance.timers["trial-end"]
    next = { ...instance.state, outcome: "expired" }                          // set
    commands = [ { name: "move-to-free-plan", id: deterministicId(instance, firing, 0),
                   data: { id: next.id } } ]                                  // emit
    retired = next.outcome != null or next.paid = false                       // endsWhen
    if retired: instance.timers = {}
    store.commit(instance.key, next, instance.timers, instance.position, retired, commands)
    dispatch(commands)                                                        // after the commit
```

## Examples

Each example is a rule that runs today in one of our products as a hand-written scheduled job
(**MEASURED** 2026-10-23, read from the product sources):

| Rule                                                                                               | Product, job      | Timer                            | Here                   |
|----------------------------------------------------------------------------------------------------|-------------------|----------------------------------|------------------------|
| A paid trial that ends without a subscription moves to the free plan.                              | product A, daily  | `after` 4 weeks                  | the example at the top |
| An unpaid invoice is charged again at most once a day, 5 attempts in total.                        | product B, daily  | `after` 1 day, re-armed          | Payment retries        |
| A connection's access token gets one warning 7 days before it expires; a new token gets a new one. | product B, hourly | `at`, re-armed, with a condition | Token expiry warning   |

The same products run two more scheduled jobs: a nightly reset of a demo account and a monthly
invoice run. Neither is a process manager. Both are fixed calendar schedules with no start event
and no instance key (see [Out of scope](#out-of-scope-v1)).

A scheduled job finds a due rule only on its next run, so the daily ones act up to a day late. A
generated process manager acts at the due time.

The two sketches below use camelCase field names, which `correlatedBy.field` and `at` accept from
`esdm` v0.15.0 on, and 0002's temporal functions. They are not part of the lint-checked example.

### Payment retries (`after`, re-armed)

The job keeps the attempt count in its own database today. In a model, a `charge-failed`
event and a `charge-invoice` command carry it; both are new to that model.

```yaml
correlatedBy: { source: event-field, field: invoiceNumber }
state:
  type: object
  properties:
    invoiceNumber: { type: string }
    attempts: { type: integer, default: 0 }
    paid: { type: boolean, default: false }
startsWhen:
  - { boundedContext: billing, aggregate: subscription, event: charge-failed }
endsWhen:
  - { name: paid, condition: state.paid }
  - { name: gave-up, condition: state.attempts >= 5 }
timers:
  - { name: retry, after: { value: 1, unit: days } }
reactions:
  - when: { boundedContext: billing, aggregate: subscription, event: charge-failed }
    rule: '{ set: { attempts: state.attempts + 1 } }'
    setTimers: [retry]               # re-arms: a new arming id, so an older firing is stale
  - when: { boundedContext: billing, aggregate: subscription, event: invoice-paid }
    rule: '{ set: { paid: true } }'
  - when: { timer: retry }
    rule: '{ emit: { "charge-invoice": { invoiceNumber: state.invoiceNumber } } }'
    emits: [{ boundedContext: billing, aggregate: subscription, command: charge-invoice }]
```

The first charge comes from the monthly run, so an invoice that is paid at once never starts an
instance. The fifth `charge-failed` raises `attempts` to 5 and retires the instance, which cancels
the timer that the same reaction armed.

### Token expiry warning (`at`, re-armed, with a condition)

The job reads the expiry from its own database today. The sketch assumes that
`connection-established` carries it as `expiresAt`. The e-mail to the owner is a reaction to
`token-expiring` elsewhere, not part of the process manager.

```yaml
correlatedBy: { source: event-field, field: id }      # the connection id
state:
  type: object
  properties:
    id: { type: string }
    expiresAt: { type: string, format: date-time }
    warnAt: { type: string, format: date-time }
    removed: { type: boolean, default: false }
startsWhen:
  - { boundedContext: connection, aggregate: connection, event: connection-established }
endsWhen:
  - { name: removed, condition: state.removed }
timers:
  - { name: warn, at: warnAt }
reactions:
  - when: { boundedContext: connection, aggregate: connection, event: connection-established }
    rule: |
      {
        condition: event.expiresAt != null and event.expiresAt > now(),
        set: { expiresAt: event.expiresAt, warnAt: event.expiresAt - duration("P7D") }
      }
    setTimers: [warn]                # a new token moves the date; the old firing is stale
  - when: { boundedContext: connection, aggregate: connection, event: connection-removed }
    rule: '{ set: { removed: true } }'
  - when: { timer: warn }
    rule: '{ emit: { "report-token-expiring": { id: state.id, expiresAt: state.expiresAt } } }'
    emits: [{ boundedContext: connection, aggregate: connection, command: report-token-expiring }]
```

The condition skips a connection without a token expiry, or with one that has passed. The job's
query skips the same rows. The job sends each warning once per connection and expiry; here the
arming id does that.

## How it composes

- **0001** makes an emitted command safe to repeat (W3), and rejects one that no longer fits the
  target's state. That rejection is correct behaviour, not a process manager error.
- **0002** is the language of `condition`, of every `set` and `emit` value and of `endsWhen`,
  including its arithmetic and temporal functions.
- **2001** does not map BPMN timer events yet. When it does, its output is a process manager, and
  this proposal is what that compiles to: a `timeDate` becomes `at`, a `timeDuration` becomes
  `after`, and a `timeCycle` becomes a timer reaction that re-arms itself.
- **1003** can show process managers in the console: their live instances, state, armed timers
  and halted instances. That is a follow-up amendment of 1003, not part of this proposal.
- **0005** supplies each `emit` value. This proposal adds one refinement for process managers: a
  minted identity is derived from the command's deterministic id.

## Backwards compatibility

Total for the schema: no field is added, and the example lints with zero findings on `esdm`
v0.15.0 (**MEASURED**). Models whose process managers keep prose rules stay valid. Generators
compile nothing for them today and skip them with a warning under this proposal, so their output
does not change. A strict mode turns that warning into an error.

## Out of scope (v1)

- **Reacting to a rejected command.** v1 logs the rejection. Feeding it back into the instance
  needs a trigger the core does not have.
- **Exactly-once commands.** The deterministic id would let a target drop a repeat by itself. v1
  uses it for tracing and for minted identities only.
- **Backfill.** Starting a process manager over existing history without sending commands.
- **Conditional timers.** `setTimers` always arms. The workaround is an `at` timer whose property
  is set to `null`.
- **Other correlation sources.** The core reserves further `correlatedBy.source` variants; v1
  knows `event-field` only.
- **`invariants` and `constraints` at runtime** (section 9).
- **Kebab-case property names in FEEL.** **MEASURED** in the reference parser: 0002's lexer reads
  `-` as minus, so `trial-ends-at` cannot be addressed. CamelCase avoids that, and upstream `esdm`
  accepts camelCase in field references such as `correlatedBy.field` since v0.15.0. **MEASURED** on
  v0.12.0: a camelCase `correlatedBy.field` fails `esdm lint`. A model that must lint on older
  binaries uses one-word names, as the example does.
- **Calendar schedules.** A job that runs at fixed times for everyone (a nightly reset, a monthly
  invoice run) has no start event and no instance key, so it is not a process manager.
  **MEASURED**: 2 of the 5 scheduled jobs in our products are of this kind. They need a proposal
  of their own.
- **A time zone other than UTC.**

## Implementation status

Implemented in all seven generators (see the repository [README](../README.md)), on both event stores, with all codes. The scenario [`conformance/scenarios/trials.yaml`](../conformance/scenarios/trials.yaml)
runs the example against the golden answers; the vector suites `pm-step`, `pm-schedule` and `model-gates` hold the
pure parts. Two clarifications came out of the build:

- A command a reaction emits gets its schema defaults for every field the `emit` leaves out, the
  same as a command sent over HTTP without that field. `trials` relies on it: `move-to-free-plan`
  is emitted as `{ id }` and takes `plan: free` from its default.
- Projection `rule` prose is never interpreted. A value a projection needs travels as event data.

## Prior art

- **Process Manager** (Hohpe and Woolf, *Enterprise Integration Patterns*): a central unit that
  keeps the state of a sequence of steps and decides the next step from intermediate results. This
  proposal is that pattern, with the state and the decisions written in the model.
- **NServiceBus sagas**: started by declared message types, correlated by a mapped property,
  completed explicitly, with timeouts delivered back to the saga as messages. Its documentation
  states that a requested timeout cannot be changed or revoked, and that a saga can keep flags in
  its data to decide whether an arriving timeout still applies. Section 7's arming id is that
  check, made mechanical.
- **Axon Framework**: sagas start and end on annotated handlers and find their instance through
  association values; its deadline manager schedules deadlines and cancels them one by one or all
  at once. Step 6 of section 2 retires an instance and cancels all its timers in one step, as
  ending a saga does.
- **The decider pattern** (Jérémie Chassaing): `decide`, `evolve`, an initial state and a terminal
  check. A reaction here is an `evolve` (`set`) followed by a decision (`emit`), and `endsWhen` is
  the terminal check.
- **BPMN 2.0 timer events**: `timeDate`, `timeDuration` and `timeCycle` map onto `at`, `after` and
  a self-re-arming timer reaction.
- **Temporal**: durable timers inside a workflow whose code is replayed from its history. v1 does
  not replay code; an instance's state is data, committed after each reaction.
- **DMN FEEL**: contexts as values, string-literal keys, `if ... then ... else` returning any
  value, including `null`.

## References

- ESDM core schema, `process-manager`: https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- Hohpe, Woolf: Process Manager. https://www.enterpriseintegrationpatterns.com/patterns/messaging/ProcessManager.html
- NServiceBus sagas: https://docs.particular.net/nservicebus/sagas/ and timeouts: https://docs.particular.net/nservicebus/sagas/timeouts
- Axon Framework sagas: https://docs.axoniq.io/axon-framework-reference/4.11/sagas/ and deadline managers: https://docs.axoniq.io/axon-framework-reference/4.11/deadlines/deadline-managers/
- Chassaing, Functional Event Sourcing Decider: https://thinkbeforecoding.com/post/2021/12/17/functional-event-sourcing-decider
- OMG BPMN 2.0.2: https://www.omg.org/spec/BPMN/2.0.2/
- OMG DMN (FEEL): https://www.omg.org/spec/DMN/
- Temporal workflows: https://docs.temporal.io/workflows
- [0001](0001-aggregate-state-machine.md), [0002](0002-feel-rule-expressions.md),
  [2001](2001-bpmn-to-esdm-mapper.md), [1003](1003-domain-console-contract.md),
  [0005](0005-reaction-payload-mapping.md)
