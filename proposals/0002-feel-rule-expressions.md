# ESDM Extension Proposal 0002 — FEEL Rule Expressions

- **Status:** Draft / proposed (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over existing core string fields — **no schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `aggregate.invariants[].rule`, `policy.constraints[].rule`, `event-handler.constraints[].rule`,
  the process manager strings of [0006](0006-process-manager-semantics.md), the boundary strings of
  [0007](0007-dynamic-consistency-boundary-semantics.md) and `admits[].when` of
  [0001](0001-aggregate-state-machine.md), by interpretation only
- **Related:** complements [0001 — Aggregate State Machine](0001-aggregate-state-machine.md)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked.

## Summary

ESDM already has fields for rules — `invariants`, `constraints`, `endsWhen.condition` — but
they are **prose**: `type: string`, and ESDM's docs state outright that invariants are
*"descriptive, not executable."* This proposal adopts a **subset of FEEL** (the expression
language of OMG's **DMN** standard) as the agreed content of those existing string fields, so
the same descriptive rule a domain expert reads can also be **compiled to enforcement code**.

Crucially this is a **convention, not a schema change**: the fields stay `type: string`,
`esdm lint` stays green, and nothing in ESDM breaks. The new machinery lives entirely in the
generator — a model-aware FEEL validator (a second lint gate) and a FEEL→code compiler.

## Motivation

When generating code from an ESDM model, the same seam keeps appearing: **ESDM models structure
formally, but behaviour only as prose.** Value-shape rules already have a formal home (JSON
Schema constraints — `minimum`, `enum`, `pattern`). What has *no* formal home is
cross-field / stateful / temporal logic:

- "a quote can only be accepted while it is sent and not past its validity date"
- "the quoting process ends once the quote is accepted, rejected or expired"
- "expire the quote 14 days after it was sent"
- "a customer may not hold more than 5 open quotes"

Today these live in `rule`/`condition` as English. A generator can repeat the sentence as a
doc-comment but cannot *enforce* it. To turn ESDM into a **lossless intermediate** for a
domain-expert authoring pipeline (BPMN/DMN → **ESDM** → code), the one missing construct is a
machine-readable condition. This proposal supplies it without inventing a language: **FEEL is
that language**, it is a published OMG standard, it is small, and it reads almost like the
prose it replaces.

## Why FEEL, and why a convention (not a new kind)

- **Don't invent.** A bespoke rule DSL throws away a settled, tool-supported standard and
  trends toward reinventing a programming language. FEEL is the established rule/expression
  language (the "F" is literally *Friendly Enough Expression Language*).
- **Don't ingest BPMN/DMN XML.** Heavyweight tool formats fight ESDM's lightweight, git-native
  ethos. We borrow FEEL's *syntax and semantics*, expressed inside ESDM's existing fields.
- **Don't change the schema.** Unlike [0001] (which proposes a new `state-machine` *kind*),
  0002 needs **no** new kind and **no** new field. The `rule`/`condition` strings already
  exist; we only fix their interpretation. That is the lightest possible extension — it rides
  entirely on convention.

## Specification

### The convention

A `rule` / `condition` string MAY be a FEEL expression. Identifiers are field names. A predicate gives a
boolean, a mapping gives a value. These places are compiled:

| Place                                                           | Names in scope                                                    | Meaning                                                |
|-----------------------------------------------------------------|-------------------------------------------------------------------|--------------------------------------------------------|
| `admits[].when` (0001), always FEEL                             | the aggregate's `state` and `status`, not the data of the command | checked before the command, see 0001                   |
| `aggregate.invariants[].rule`                                   | the aggregate's `state` and `status`                              | [below](#aggregate-invariants)                         |
| `policy.constraints[].rule`, `event-handler.constraints[].rule` | the data of the handled event                                     | [below](#constraints-of-a-policy-and-an-event-handler) |
| the mapping annotation (0005), always FEEL                      | the data of the handled event                                     | 0005                                                   |
| a process manager (0006)                                        | process state, event data                                         | 0006                                                   |
| a consistency boundary (0007)                                   | keys, events                                                      | 0007                                                   |

`status` is in scope when the aggregate has a state machine, and its values are the names of the states.

Not compiled, with a warning (W2) when they are FEEL: the `constraints` of a command, and the rules of
a value object, an entity and a domain service. The `invariants` and `constraints` of a process manager
are not compiled either: its state is derived from events that have happened, so there is nothing left
to refuse (0006).

### Aggregate invariants

An invariant says what is true for the aggregate after every command.

- It is checked after the decide step, on the state the new events lead to, and before they are stored.
  A command that stores several events is checked once, on the state after the last one.
- It is checked for every command of the aggregate, also for the one that creates it.
- All invariants must hold. A predicate that is null is not true, so that invariant is broken. An
  optional field therefore needs `note = null or ...`.
- A broken invariant stores nothing and answers **409** `INVARIANT_VIOLATION` with
  `details: {errorCode, command, invariant}`. Of several broken ones, the first in the order of the
  model is named. A broken invariant of a boundary (0007) has `boundary` in addition.
- The check is part of the guarded write: a command that loses a race reads the stream again, decides
  again and is checked again.
- **It is never checked when events are read.** Events stored before the invariant existed stay
  readable; the next command on that aggregate has to lead to a state that keeps the rule.
- The guards of 0001 come first: an inadmissible command answers `ILLEGAL_TRANSITION`.
- `today()` and `now()` are the time of the attempt. In an invariant they warn (W4; 0007 W5 for a boundary):
  time alone breaks such a rule, and then it stops every command. A guard is the place for a time.
- **A field no event has set is null**, and only the `default` of its schema in `state` stands in for it. No
  type has an empty value: an unset text is null and not `""`, an unset number is not 0. So `note = null`
  asks whether a note was ever given. This holds for guards (0001) and for the state of a process manager
  (0006) too. A guard or an invariant that reads a state field which no event carries and which has no
  `default` is an error (E7), because it would always read null.

**What it costs.** A command reads all events of its aggregate, with or without invariants, and judging them adds little.
**MEASURED** on one laptop, median of a command on a stream of 0, 1,000 and 10,000 events: 12, 45 and 315 ms on EventSourcingDB 1.3.0, and
3, 12 and 282 ms on PostgreSQL 16; without invariants 313 and 296 ms at 10,000. An aggregate that gets events without end is better cut into
one per period. Stored states (snapshots) are out of scope.

#### When a rule is broken already

A rule can be broken without a command that broke it: the rule is newer than the events, or an import
wrote them. Then it stops every command that leaves it broken. That is meant, because a course with more
students than seats should not take one more. Two kinds of command pass:

- **A command that ends the aggregate** (lifecycle `delete`) is not judged by the invariants of the
  aggregate. Its state is of no use to anybody afterwards. Boundaries (0007) still judge it, since they are
  about what stays.
- **A command that makes it better** can be named as such. The annotation holds the names of the rules,
  with commas between them, of its aggregate or of a boundary that judges it:

  ```yaml
  kind: command
  name: release-seat
  metadata:
    annotations:
      esdm-extensions.io/allowed-while-broken: no-more-students-than-seats
  ```

  Such a rule lets the command pass when it was not true before the write either. If it was true before, it
  must be true after, as always, so the command cannot be what breaks it. Every other rule judges the
  command as usual. Whether the command really makes it better is not computed: the model says so.

A name that is no FEEL invariant, or one that does not judge the command, is an error (E8). The invariants
of the aggregate judge neither its create (there is no state before it that could be broken) nor its end.

### Constraints of a policy and an event handler

A constraint says for which events the reaction runs.

- All constraints must hold, on the data of the handled event. Null is not true.
- If one does not hold, the reaction sends no command and makes no call. The event counts as handled,
  and one log line names the policy (or the handler), the event and the first constraint that does not
  hold.
- The skip is final: the event is not looked at again, also when the constraint is about the time.
- Every constraint must bind to every event the policy handles.

### Declaring the language (optional, lint-clean)

Because `rule` is just a string, *"this string is FEEL"* is the generator's convention, not
ESDM's knowledge. Make it explicit one of two ways (both leave `esdm lint` green):

- **Generator config (recommended)** — the generator's own config file, keeps ESDM docs
  pristine:
  ```yaml
  options:
    rules:
      lang: feel        # interpret all rule/condition strings as FEEL
  ```
- **Document-level annotation** — ESDM-native, for models that mix languages per document:
  ```yaml
  metadata:
    annotations: { "esdm-extensions.io/lang": "feel" }
  ```

> Per-rule marking is **not** available: `invariants[]` / `endsWhen[]` entries are
> `additionalProperties: false`, so no metadata can attach to a single entry. If a single
> document must mix FEEL and prose, prefix the string (`rule: "feel: amount >= 0"`); otherwise
> declare the language at document or project level.

The rules:

- `feel` is the only value of `options.rules.lang` and of the annotation. Another one is an error (E5).
- The config says it for every document of the model, the annotation for one document, the prefix for
  one string. There is no way to switch it off below.
- The prefix `feel: ` is always removed, also in a document that is FEEL anyway and in `admits[].when`.
- In an aggregate, a policy and an event handler every rule stands alone, so a document may have FEEL
  rules next to prose ones. In a process manager and a boundary the strings depend on each other: either
  all of them are FEEL or none is, and the prefix on some of them only is an error (E6).
- A rule that is prose is not compiled and warns (W1; 0006 and 0007 have codes of their own).
- A prose invariant of an aggregate does not warn when a scenario of that aggregate names it in
  `then.rejection.invariant`: something else refuses the command, such as the state machine of
  [0001](0001-aggregate-state-machine.md), and the emitted test of the scenario proves it.

### Supported FEEL subset (v1)

The generator compiles a bounded subset — the regular-shaped ~80% that covers real invariants
without becoming a general-purpose language.

Each row is an expression rather than a category, so that a reader can tell what a generator accepts
without reading a generator. The shared vectors (`feel`) have cases for all of them.

| Expression                                                        |                                               |
|-------------------------------------------------------------------|-----------------------------------------------|
| `amount >= 100` · `status != "sent"`                              | the six comparisons                           |
| `amount > 1 and status = "sent"` · `not(amount > 1)`              | boolean                                       |
| `(a or b) and c`                                                  | grouping                                      |
| `status = "sent"` · `amount = 12.5` · `a = true` · `a = null`     | string, number, boolean and null literals     |
| `validUntil >= today()` · `now()`                                 | clock, the time of the attempt                |
| `status in ["sent","draft"]` · `qty in [1,2,3]`                   | membership over a literal list                |
| `amount > -1`                                                     | negative literals                             |
| `qty between 1 and 10` · `qty in [1..10]`                         | both desugar to two comparisons               |
| `amount + 1` · `amount * qty` · `total / count`                   | arithmetic, per the amendment below           |
| `if qty > 1 then "bulk" else "single"`                            | conditional, lowest precedence                |
| `date("2026-01-01")` · `validUntil + duration("P14D")`            | temporal                                      |
| `starts with(s, "x")` · `ends with(s, "x")` · `contains(s, "en")` | string functions                              |
| `count(tags)` · `sum(amounts)` · `list contains(tags, "rush")`    | collection functions                          |
| `every t in tags satisfies t != ""` · `some …`                    | quantifiers, variable scoped to the predicate |
| `customer.name`                                                   | path access                                   |
| `lines[qty > 1]` · `count(quotes[status = "sent"])`               | list filters                                  |

**List filters.** The predicate in the brackets is asked for each item, and the items for which it is
true stay, in their order. In it, the properties of the item win over names from outside, and `item` is
the item itself (`amounts[item > 10]`). Null and false both leave the item out. A filter over null is
null. A filter is a list, so it goes into `count`, `sum`, a quantifier or another filter. Where the type of the
items is not known, only `item.<name>` reaches a property. A number in the brackets (DMN: the n-th item) is an error.

Everything outside this table is **rejected at generation**, never silently miscompiled.

## Amendment (2026-08-14): arithmetic

### Why now

[0005](0005-reaction-payload-mapping.md) makes a reaction's payload a FEEL context literal, so a
mapping can say *which* value a field takes. It cannot say `durationSeconds * rateCentsPerHour`,
because this subset has no arithmetic at all - a gap found by writing that example into 0005 and
then discovering it does not parse. Every computed value therefore stays hand-written, which is
precisely the seam these proposals exist to close.

### Operators

`+`, `-`, `*`, `/`, and unary `-`. No exponent, no modulo: both are rare in domain rules and each
adds a semantics argument (negative exponents, sign of the remainder) that buys nothing here.

Unary minus also fixes an accidental hole: **negative literals are not expressible today**, so
`amount > -1` cannot be written at all.

### Precedence and associativity

Tightest to loosest, all left-associative:

```
unary -        →  * /        →  + -        →  comparison        →  not(…)  →  and  →  or
```

Parentheses already group and already parse, so `(a + b) * c` needs no new syntax. This ordering is
the conventional one; it is written down because four hand-written recursive-descent parsers have to
agree, and a table is cheaper to agree on than four implementations.

### The number domain, and the trap that makes this worth specifying

**All arithmetic evaluates in the real-number domain. Integer division must never occur.**

This is not pedantry, and it is measured rather than assumed: of the four implementation languages
only Java divides integers as integers (`7 / 2` on two `long` fields is `3`, against `3.5`
everywhere else - see the table below). A model that says `total / count` would then mean different
things on different targets while every generator looked correct - the identical failure mode 0002
already documents for comparisons, where
`Objects.equals(Long, Integer)` silently answers false. The remedy is the same one the reference
toolchain already applies to comparisons: **arithmetic compiles through the emitted per-target
helper**, not to bare operators, so the coercion lives in one place per target and is testable
there.

**Division by zero.** A literal zero divisor is a validation error. At runtime a zero divisor
yields FEEL's `null`, and the two contexts differ deliberately: in a predicate, an order comparison
with that `null` is `null` and counts as false, so a guard such as `total / count > 1` refuses (`!=` is
true, see the [amendment of 2026-12-06](#amendment-2026-12-06-null-types-and-dates)); in a 0005 mapping, see *Null in a mapping* in the amendment of 2026-12-07.

**Precision, and what actually goes wrong.** DMN specifies decimal arithmetic; all four reference
targets use binary64. This amendment does **not** claim decimal semantics, because none of the four
implement it. But the usual warning that follows - *don't compute money* - is too blunt, and the
interesting part is which half of it survives measurement.

**MEASURED (2026-08-14)**, the same expressions in all four implementation languages. Numeric
semantics belong to the language rather than the target, so this is four rows and not eight:

|                               | PHP                   | TypeScript            | Python                | Java                  |
|-------------------------------|-----------------------|-----------------------|-----------------------|-----------------------|
| `0.1 + 0.2`                   | `0.30000000000000004` | `0.30000000000000004` | `0.30000000000000004` | `0.30000000000000004` |
| `1234567 * 89`                | `109876463`           | `109876463`           | `109876463`           | `109876463`           |
| `7 / 2`, integer operands     | `3.5`                 | `3.5`                 | `3.5`                 | **`3`**               |
| rendering of the value `93.0` | `93`                  | `93`                  | **`93.0`**            | **`93.0`**            |

So **arithmetic does not diverge**: binary64 is deterministic, and identical inputs in identical
order give identical bits in all four. Two things do diverge, and neither is the sum itself.

The first is the integer division above, and it is a single-language problem with a single-language
remedy - but the remedy has to be placed carefully.

**Where the coercion goes in Java.** Not `(double)` at each emission site: that is a cast a
generator can forget at one call site out of twenty, and nothing would catch it. It goes in the
emitted helper, exactly where comparisons already live for the same reason - `Guards.compare` and
`Guards.equal` exist because Java has no operator that spans FEEL's comparisons, and Java has no
operator that spans FEEL's division either. One place per target, tested there.

**And the whole expression, not the division node.** `a * b / c` would otherwise multiply two longs
and then divide two longs. So arithmetic evaluates in the double domain throughout, which means the
result arrives as a double and must be **coerced to the field's declared type on assignment** - the
same declared-type rule that settles the rendering split below, doing double duty.

**The boundary, admitted rather than discovered.** Binary64 is exact to 2^53. Inside that, the four
languages agree; outside it they genuinely differ, since Java `long` and Python `int` stay exact
where TypeScript and PHP floats do not. A model is expected to stay inside, and nine quadrillion is
a comfortable ceiling for quantities and for money in minor units alike.

**The second is rendering, and it splits two against two.** Java and Python print `93.0` where PHP and TypeScript
print `93`, so a conformance golden recorded from one oracle would flag the others on a value that
is numerically identical everywhere. This needs a rule, and it is not an arithmetic rule:

> A field's declared type governs its emitted representation. A non-integral result assigned to a
> field declared `integer` is a validation error, not a silent `93.0`.

That leaves the ordinary float-money problem, which is not special to ESDM. It has the ordinary
answer: **money in integer minor units**. In cents, `+`, `-` and `*` by an integer are *exact* in
binary64 up to 2^53 - about nine hundred billion euro - so a model may compute money that way with
no caveat at all.

**Division is the real exclusion, and not because floats are frightening.** A money quotient needs a
rounding rule - half-up, half-even, floor - and this subset cannot express one: `round(x, 2)` is a
call with arguments, and the AST's call node carries none. So the rule is not "no money" but:

> Do not divide money in the model until rounding can be stated. An unrounded monetary quotient is
> wrong in every language equally.

0005's own motivating example, `durationSeconds * rateCentsPerHour / 3600`, is exactly that case: the
multiplication is exact and unproblematic, and it is the `/ 3600` that has no defensible answer here
yet. A future amendment can add rounding (it needs call arguments) or decimal semantics (it needs
all four targets to change), and either would lift this restriction.

### What the gate must additionally reject

Beyond the existing binding check, two rules the model already has the information to enforce:

1. **Operands must be numeric.** A field declared `type: string` or `type: boolean` in `state` or
   `data` is a validation error under an arithmetic operator. The model knows every field's type;
   this is the first place 0002 would use it.
2. **A literal zero divisor** is a validation error, as above.
3. **A division assigned to an `integer` field** is a validation error, because a quotient is not
   generally integral and the two halves of the family render such a value differently (`93` against
   `93.0`). Either the field is a `number`, or the expression is not a division.

All three abort before the adapter, like every other gate.

## Amendment (2026-12-06): null, types and dates

What an expression gives where the sections above left it open (the instants, the order of texts, equal objects and the years since 2026-12-07). The shared vectors of the
[blueprint](../blueprint/vectors/README.md) (`feel`, `feel-product`) hold the cases.

- **`and` and `or` have three values.** `false and null` is false, `true or null` is true, every other
  mix with null is null, and so is `not(null)`. Null as the result of a predicate (guard, invariant,
  `condition`, `endsWhen`) is false.
- **Null goes through.** Arithmetic with a null operand, the minus of null, a function with a null
  argument (`count`, `sum`, `contains`, `starts with`, `ends with`, `date`), a date plus or minus a
  duration where one of them is null, a path through null or to a field that is not there, and a quantifier over null are null.
  `sum` of a list with a null item is null; `count` counts the item.
- **Equality with null answers true or false**, as in DMN. `null = null` is true, `null = 1` is false and
  `null != 1` is true, for a literal, a field and a computed value alike. So `status != "sent"` is true
  while `status` is null.
- **An order with null is null:** `<`, `<=`, `>`, `>=`. `between` and a range are two of them joined with
  `and`, so they are false when one half is false, else null. A null limit (`x in [a..b]`
  with `a` null) is such a null operand. It does not mean "no limit".
- **A zero divisor is null**, so the two rules above apply to it. With `count` 0, `total / count > 1` is
  null and a guard refuses; `total / count != 1` is true and a guard passes. A rule that must refuse
  then says so: `count != 0 and total / count != 1`.
- **`x in [p, q]` is true when an item equals `x`, else false**, as in DMN, and never null. An item of another
  type does not match, and a null `x` matches a null item only.
- **Two types.** Every comparison between two types is null, `=` and `!=` as well, so it counts as false in a
  guard. Booleans have no order, so `<`, `<=`, `>` and `>=` between two of them are null.
- **Date-times compare as instants**, in all six comparisons, in `in`, `between` and `list contains`:
  `2026-01-01T10:00:00Z` equals `2026-01-01T11:00:00.000+01:00`. It applies when both sides are dates by
  their type (`format: date-time` or `date`, or an expression that gives one) and one of them is a date-time;
  a date is its midnight in UTC. A text that is no date-time is null there. Digits after the millisecond are
  cut off. Between two dates, and for every text without such a format, the texts are compared.
- **Texts have the order of their code points**, which is the order of their UTF-8 bytes. Languages with
  UTF-16 strings order an emoji before U+FF5E; that is not the order here.
- **Two objects are equal** when they have the same keys with equal values, whatever their order. Two lists
  are equal when they have equal items in the same order.
- **Years are 0001 to 9999.** A date plus a duration that leaves them is null.
- **`sum` adds in list order**, as 64-bit floating point numbers, without correcting the rounding. `sum` of
  an empty list is 0.
- **Dates.** `today()` is `YYYY-MM-DD`; `now()` is UTC with milliseconds and `Z`. A day that does not
  exist (`2026-02-30`) is null at run time and refused as a literal; a text that is no existing day,
  plus or minus a duration, is null too. A date plus or minus a duration
  stays a date; a date-time keeps its time of day and is UTC with milliseconds and `Z`. Durations are
  in weeks and days, not in months or years.
- **A quantifier takes the rest of the expression** as its condition: `some x in xs satisfies x = 1 and a = 2`
  asks both for each `x`. Parentheses around the quantifier end it.
- **Small letters only** for keywords, literals and function names: `NOT(p)` does not parse, and `True` is
  an unknown field.

### Where this differs from DMN on purpose

| Here                                                                                        | DMN                                                            |
|---------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| `sum([])` is 0, the total of nothing                                                        | null                                                           |
| Durations may be in weeks (`P2W`), and not in months or years                               | days and times, or years and months; no weeks                  |
| A date is a text (`2026-01-01`), so it compares with a text; date-times compare as instants | dates are types of their own; a date and a text do not compare |
| Numbers are 64-bit floating point                                                           | decimal numbers                                                |

Beyond this table the subset is smaller than FEEL: what it does not know is refused before generation.

## Amendment (2026-12-07): types, null in a mapping, codes

### Types at generation

A field has the type its JSON Schema declares. A field without a type, with several types (except one
type and `null`), or inside an open object (`type: object` without `properties`) has an unknown type:
everything is allowed with it, and the rules at run time apply. For known types these are errors (E3):

- a comparison between two types (`amount >= "0"`), and a list or an object in a comparison of order.
  Booleans have no order. `= null` and `!= null` are always allowed;
- a literal outside the `enum` of the field it is compared with, also in `in [...]` and for `status`;
- a date (`today()`, `now()`, `date(...)`, a date plus a duration) against a field that is not a string
  with `format: date` or `format: date-time`, and a duration added to such a field. The format is what
  tells a date from a text;
- arithmetic on something that is not a number, a division or a fraction for an `integer` field;
- an argument a function does not take: `count` and `list contains` need a list, `sum` a list of numbers,
  `contains`, `starts with` and `ends with` a text;
- a filter or a quantifier over something that is not a list, and a part of `and`, `or`, `not`, `if`,
  `satisfies` or a filter that is not a boolean.

A name the scope does not have, a property an object does not declare, and a path on something that is
not an object are E2.

### Values of a command

JSON Schema has words that limit a value, and the model is their only place. They are asked where a value
comes in: in a command over HTTP and in the payload of a webhook (0010), at every depth. A value that
breaks one is 400 `INVALID_INPUT`, with an issue whose `path` leads to it.

- Asked: `type`, `enum`, `const`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`,
  `multipleOf`, `minLength`, `maxLength`, `minItems`, `maxItems`, `uniqueItems`, `required`,
  `format: date` and `format: date-time`. The exact meaning is in the
  [blueprint](../blueprint/BLUEPRINT.md#write), the cases in the vector suite `door-value`.
- A `date-time` is stored in UTC with milliseconds: `2026-01-01T00:30:00+02:00` becomes
  `2025-12-31T22:30:00.000Z`. So stored times have one form and their text order is their time order.
- A word that limits a value and is not in the list (`pattern`, another `format`, `oneOf`, `anyOf`, `allOf`, `not`,
  `additionalProperties: false`) gives the warning `core`, "not checked". A word on the identity field does too, because an
  id has a rule of its own (1002).
- A command that a policy or a process manager sends is not asked, and a stored event never is. Both would
  stop a reaction for ever on something that has happened, only because a limit is newer.

### Null in a mapping

A mapping value (0005), an `emit` value (0006) or a payload value of a route (0010) that is null leaves an
**optional** command field with a type out. For a **required** field, and for a field without a type, the
null is sent and the input check of the command decides. Where the schema does not admit null, that check
refuses it: nothing is stored, and the event is tried again and then counted as failed, like every other
failure of a reaction (1002). It is never filled with a zero or an empty text.

### Codes

| Code | Condition                                                                                                                                                                                       |
|------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | The string does not parse, uses FEEL outside the subset, calls a function with the wrong number of arguments, divides by a literal zero, or has a literal date or duration that does not exist. |
| E2   | A name does not exist in the scope of this place.                                                                                                                                               |
| E3   | The types do not fit, see above.                                                                                                                                                                |
| E4   | A predicate gives something other than a boolean.                                                                                                                                               |
| E5   | `options.rules.lang` or the annotation `esdm-extensions.io/lang` has a value other than `feel`.                                                                                                 |
| E6   | A process manager or a boundary has the prefix `feel: ` on some of its strings only.                                                                                                            |
| E7   | A guard or an invariant of an aggregate reads a state field that no event carries and that has no `default`.                                                                                    |
| E8   | `allowed-while-broken` is empty, or names something that is no FEEL invariant that can be broken before this command.                                                                           |
| W1   | A rule of an aggregate, a policy or an event handler is prose, so it is not compiled. One warning per rule. An invariant that a rejection names does not warn.                                  |
| W2   | A rule is FEEL at a place that is not compiled, or a document has a kind no generator knows.                                                                                                    |
| W3   | An annotation `esdm-extensions.io/...` is unknown or stands on a kind of document where it means nothing.                                                                                       |
| W4   | An invariant of an aggregate reads `today()` or `now()`.                                                                                                                                        |

E1 to E4 are used for the places of this document and for `admits[].when`. The other proposals give the
same errors their own codes where they say so. Every message has one form in all generators, one line
each:

```
error 0002 E3: aggregate "quote": invariant "not-negative": amount is a number and "0" is a string, they do not compare
warning 0002 W1: policy "confirm": constraint "only-large" is prose, so it is not compiled
```

That is the severity, the proposal and the code, the document as kind and name, and a text that names
the part of the document. The wording of the text is free, the names in it are not. A generator runs
all its checks before it stops, so one run shows every finding. `--strict` (in the config `lint.strict`)
turns every warning into an error. References that belong to core ESDM, such as a command that
publishes an event of another aggregate, have the code `core`.

## Amendment (2026-12-13): flags

One new value source `flags` for 0002 expressions, and one annotation `esdm-extensions.io/when`
that gates a reaction or a door. No schema change. The example is
[`examples/0002-flags/model/`](../examples/0002-flags/model/).

The core already names the seat: an `event-handler`'s `constraints` are "Rules under which the
handler runs (e.g., time windows, feature flags, environment conditions)", in prose. No generator
reads them, so a flagged reaction either always runs or never.

This amendment needs no new grammar. A flag is one more name a 0002 expression can read, beside
`event`, `command`, `state` and `data`:

1. **Flags are declared** on the domain document: `esdm-extensions.io/flags: newPricing, betaCohort`.
2. **`esdm-extensions.io/when`** holds one boolean 0002 expression. It may sit on a reaction
   (`event-handler`, `policy`, `process-manager`) or on a door (`command`, `query`).
3. **Values come from the runtime**, never from the model: env vars read at start, or a polled
   `FLAGS_URL` whose values may flip while the app runs. A missing value is `false`.
4. **A false reaction gate skips the reaction** with one log line. The skip is final.
5. **A false door gate answers `501`** before validation, guards or actors run.
6. **No percentages, cohorts or per-user flags.** A flag is on or off for the whole app.

```yaml
kind: domain
name: shop
metadata:
  annotations:
    esdm-extensions.io/flags: newPricing
---
kind: policy
name: charge-with-new-pricing
metadata:
  annotations:
    esdm-extensions.io/when: flags.newPricing = true and event.total > 0
```

With the flag on, the policy charges. With it off, the order is stored, no charge command is
sent, and one log line records the skip.

### 1. Declaring flags

On the domain document, a comma list of names:

```yaml
metadata:
  annotations:
    esdm-extensions.io/flags: newPricing, betaCohort
```

A flag name is a FEEL name: a lower-case letter, then letters and digits (`newPricing`). A hyphen
is not allowed, because FEEL reads `-` as minus. Flags are global to the domain.

### 2. The value source `flags`

`flags.<name>` is a boolean in every expression of a `when`. It reads the value the app holds at
the moment the gate is checked.

| Shape           | Generator config | Rule                                                                                                                                                                     |
|-----------------|------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `env` (default) | `flags: env`     | one variable per flag: `FLAGS_` plus the name in upper snake case (`newPricing` is `FLAGS_NEW_PRICING`), `true` or `false`; read once at start, a change needs a restart |
| `url`           | `flags: url`     | `FLAGS_URL` answers `{ "newPricing": true }`; the app fetches it at most every 10 seconds and the values may flip while it runs; a failed fetch keeps the last values    |

A missing value is `false`. The model never holds values (E3). With `url`, until the first fetch
succeeds a gated door answers `503` with the error code `STARTING`: the values are not known yet, so
the gate neither passes nor refuses.

### 3. Reaction gates

On an `event-handler`, a `policy` or a `process-manager`, the expression reads `flags` and, where
the document gives it, `event` (handlers, policies) or `state` (process managers). A process
manager's `when` and its own 0006 `condition` must both hold.

A false gate skips the reaction for that event: no command, no side effect, one log line
(`flag-skip`, the document, the event id, the flag values seen). The event is stored already and
does not change. **The skip is final.** The runtime contract (1002) does not replay events into
reactions, so a later flip of the flag does not run the skipped reaction.

### 4. Door gates

On a `command` or a `query`, the same annotation gates the door:

- A command's expression may read `flags` and `data` (the request body, before validation). A
  query's expression reads `flags` only.
- A false gate answers `501 Not Implemented` with the 1003 error shape, naming the door and the
  expression. Not `403`: the caller is not forbidden, the feature is not there yet.
- The gate runs first, before validation, guards and actors. Nothing is read or written. On an
  upload door (0012) the multipart body is read after the gate and the token check; only a `when`
  that reads `data` makes the body be read before the gate.

**A command sent by a policy** meets the same gate where the command enters its handler, not only
at the HTTP door. A false gate there is a skip, like a reaction gate (section 3): one
`flag-skip` log line, no event, no failure and no halt. A flag that is off is not an error of
the policy.

### 5. Conformance

The C4 scenario [`feature-flags.yaml`](../conformance/scenarios/feature-flags.yaml) runs the app
with `flags: url` and changes the values through the runner's flag endpoint between steps:

- flag on: a placed order is charged; flag off: the next order is stored and not charged,
- a gated command with the flag off answers `501` and writes nothing,
- the flag flips on while the app runs, and the same command now lands,
- an order skipped while the flag was off stays uncharged after the flip.

### Validation of flags

Errors (codes `0002-flags-E<n>`):

| Code | Rule                                                                                     |
|------|------------------------------------------------------------------------------------------|
| E1   | `when` names an undeclared flag, or a name other than `flags`, `event`, `state`, `data`. |
| E2   | `when` is not one boolean 0002 expression.                                               |
| E3   | The flags annotation holds a value (`=`), not a name list.                               |
| E4   | `when` on a document that has no door and no reaction (an event, a read model).          |
| E5   | `when` on a query reads `data`: a query has no body.                                     |
| E6   | A flag name is not a FEEL name (a hyphen, a leading digit, an upper-case first letter).  |

Warnings (codes `0002-flags-W<n>`):

| Code | Rule                                                                                         |
|------|----------------------------------------------------------------------------------------------|
| W1   | A declared flag that no `when` reads: a dead switch.                                         |
| W2   | A command gate reads `data`: a door that depends on the request's shape, a choice by intent. |

### Compiled form of flags

```
// before a reaction runs, and where a command enters its handler from a policy
if (when and not feel(when, { flags: currentFlags(), event, state })):
    log("flag-skip", document, event.id, currentFlags())
    return

// at a gated HTTP door, before anything else
if (when and not feel(when, { flags: currentFlags(), data: request.body })):
    return 501 { error: "NOT_IMPLEMENTED", door: name, needs: when }
```

### How flags compose

- **0005.** A mapping runs when its reaction runs; the flag gates the whole reaction.
- **0006.** A process manager's `when` and its `condition` must both hold.
- **0010.** An outbound call is gated with its reaction.
- **0004.** A door gate runs before the actor check: a dark feature stays dark to the right actor.
- **1003.** The `501` answer uses the 1003 error shape; the catalog lists the gate beside the actors.
- **1004.** A gated operation stays in the OpenAPI document, with its `501` answer listed.

### Backwards compatibility of flags

A model without the annotations reacts as today. The change to 0002 is additive: one new name in
the binder.

### Out of scope for flags

- **Percentage rollouts, cohorts, per-user flags.** A flags service can stand behind `FLAGS_URL`.
- **Flag history.** The log line is the record; the event store stays clean.

### Prior art for flags

- **Unleash, Flipt, LaunchDarkly:** flags services with cohorts and percentages; this amendment is
  the model-side condition they can feed through `FLAGS_URL`.
- **Martin Fowler, FeatureToggle:** switches that hide a feature and switches that change
  behaviour; here both are one `when`.

## Validation — two layers, both before codegen

Putting logic in a string means `esdm lint` can only confirm the string *exists*, not that it
is correct. A second, **model-aware** gate restores the safety net:

```
esdm lint (raw files, structure)          ← existing gate, pre-parse
   → load documents
   → ModelFactory.create  (resolved model)
   → FEEL validate        ← NEW gate, post-parse (needs the model to bind identifiers)
   → adapter.generate
```

The FEEL validator does three escalating checks. The last two are things `esdm lint`
*cannot* do, because it does not hold the model:

1. **Parse (syntactic).** Valid FEEL grammar — catches `status == "sent"` (FEEL uses `=`),
   unbalanced parens, bad operators.
2. **Bind + type-check against the model.** Every identifier resolves to a real field
   (`statuss` → error); types are compatible (`amount >= "0"` → error; `validUntil >= today()`
   requires `validUntil` be a date); `in [...]` values respect the field's `enum`.
3. **Subset check.** Reject valid-but-unsupported FEEL with a clear *"unsupported FEEL
   feature"* rather than failing at codegen.

Result: **lint-green again means both structure *and* logic are valid** — a bad rule is caught
at generate time, with a location, not at runtime or never.

## What the generator compiles it to

FEEL conditions become **compile-time** predicates in the event-sourcing *decide* step — not a
runtime rule engine. Illustrative:

```yaml
# a guard on accept-quote (0001, admits)
when: status = "sent" and validUntil >= today()
```
```
# generated, in the aggregate's decide step (pseudocode — any target language)
acceptQuote(today):
    if not (status = "sent" and validUntil >= today):
        reject GuardViolation("quote-not-acceptable")
    record QuoteAccepted(id)
```

`endsWhen.condition` becomes the completion check of the process manager and `timers` become due
times (0006). The temporal functions (`today()/now()/duration()`) give ESDM the **time** its prose
fields could only describe.

## Examples

```yaml
# guard of 0001: "can only be accepted while sent and still valid"
when: status = "sent" and validUntil >= today()

# aggregate invariant — "the total can never be negative"
rule: amount >= 0

# process-manager end — "ends once accepted, rejected or expired"
condition: status in ["accepted", "rejected", "expired"]

# a value in a mapping (0005): "orders over 10,000 € need approval"
esdm-extensions.io/mapping: |
  { approval: if amount > 10000 then "needed" else "none" }

# policy constraint: "only for large orders"
rule: amount > 10000

# collection rules
rule: every item in lineItems satisfies item.quantity > 0
rule: count(quotes[status = "sent"]) <= 5
```

## Relationship to 0001 and to ESDM kinds

- **0001 (state machine)** handles *lifecycle transitions* — which command is admissible from
  which state. **0002 (FEEL)** handles *data and temporal predicates* — the conditions over
  field values and time. They are complementary: a guard often combines both (*"admissible
  from `sent`"* is 0001; *"and `validUntil >= today()`"* is 0002). Together they cover most of
  the behaviour gap ESDM leaves as prose.
- **`invariants` / `constraints` / `endsWhen`** keep their schema; their string content simply
  graduates from prose to FEEL where declared.
- **JSON Schema constraints** (`minimum`, `enum`, …) still cover single-field value rules;
  FEEL covers cross-field, stateful and temporal ones.

## Backwards compatibility

Fully additive and reversible. A `rule` left as prose is untouched (the validator skips it
unless the document/project declares FEEL). No core schema changes; `esdm lint` behaviour is
unchanged. A model with zero FEEL behaves exactly as today.

## Out of scope (v1)

- **Full FEEL** — only the subset above; unsupported features are a lint error, not silent.
- **A runtime rule engine** — rules compile to code; they are not evaluated from data at
  runtime (that is a different, heavier integration; see DMN engines like Camunda).
- **DMN decision *tables*** — the tabular rule format is a natural follow-up (very
  business-friendly), but v1 is FEEL *expressions* only.
- **Editing rules without regeneration** — out of band for a compile-time approach.

## Implementation status

Implemented in all seven generators (see the repository [README](../README.md)), on both event stores: the whole subset, the type checks, every place of the table in *The convention*, and all codes.
There is one parser, one checker and one compiler for all places, and the expressions become code of the
target language, not a rule engine. The shared vectors `feel`, `feel-product` and `model-gates` hold the
cases; the scenario `courses` runs invariants and constraints against a real app.

The flags amendment of 2026-12-13 is implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4, rule R15-51 and
the `FLAG_OFF` and `STARTING` answers), on both event stores, with all codes; the other generators stay at
blueprint 0.3 for now. The scenario [`feature-flags.yaml`](../conformance/scenarios/feature-flags.yaml)
runs it against a real app.

## Prior art

- **DMN + FEEL** — OMG's Decision Model and Notation and its *Friendly Enough Expression
  Language*: the standard, small, business-readable rule/expression language this proposal
  adopts wholesale (subset).
- **SBVR** — the descriptive-rules lineage ESDM's prose `invariants` already echo; FEEL is the
  executable counterpart.
- **Event sourcing "decider"** (Chassaing) — FEEL conditions compile into exactly the *decide*
  half (`decide(command, state) → events|reject`).
- The audience framing (BPMN/DMN authored by domain experts → ESDM intermediate → code) makes
  FEEL the single construct needed to keep the **decision logic** from being lost at the ESDM
  layer — the one place that pipeline otherwise leaks.

## References

- DMN / FEEL specification (OMG): https://www.omg.org/spec/DMN/
- FEEL overview (Camunda docs): https://docs.camunda.io/docs/components/modeler/feel/what-is-feel/
- ESDM: https://www.esdm.io/  · the native web: https://www.thenativeweb.io/
- Proposal 0001 — Aggregate State Machine: ./0001-aggregate-state-machine.md
