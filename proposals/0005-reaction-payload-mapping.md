# ESDM Extension Proposal 0005 — Reaction Payload Mapping

- **Status:** Draft / proposed (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over the generator's config and the `esdm-extensions.io/*` annotation
  channel — **no schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `policy` (what the commands in `emits[]` carry), additively: without a mapping the default
  convention applies. What an event handler sends is [0010](0010-external-systems.md)
- **Related:** builds directly on [0002 — FEEL Rule Expressions](0002-feel-rule-expressions.md)
  (same language, same evaluator, same validation gate); composes with
  [0001](0001-aggregate-state-machine.md); observable through
  [1003](1003-domain-console-contract.md)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

A `policy` document states, with real structure, *which event* it handles and *which command* it
emits. It does not state **what that command carries**. Nothing in core ESDM does: there is no
mapping, no payload, no field-correspondence construct anywhere in the `policy` block.

Every generator therefore invents one. **MEASURED:** two independent implementations converged on
the *same* unwritten three-rule cascade, which is the good news, and neither can express a rename
or a computed value, which is the bad news — those fall through to a silent type default rather
than an error.

This proposal fills that gap without inventing a language and without touching the schema: **a
reaction's payload mapping is a FEEL context expression**, evaluated against the handled event's
data, carried as a string in generator config or in an `esdm-extensions.io/mapping` annotation.

## Motivation

### The construct stops one field short

**DOCUMENTED**, from the core schema. A policy carries `scope`, `deliveryGuarantee`,
`idempotency`, `handles[]` (event reference triples), `emits[]` (full command reference triples)
and `constraints[]` (prose rules). Real, closed, checkable structure — the schema even requires
`idempotency` when `deliveryGuarantee: at-least-once`.

Here is a complete, valid, lint-clean policy:

```yaml
kind: policy
name: draft-quote-on-request
scope: { domain: manufacturing }
deliveryGuarantee: at-most-once
handles: [{ boundedContext: intake,  aggregate: request, event: request-submitted }]
emits:   [{ boundedContext: quoting, aggregate: quote,   command: draft-quote }]
```

`draft-quote` declares `data: { requestId: string }`, `required: [requestId]`. The document does
not say that `requestId` comes from the handled event's `id`. It does not say whether the new
`quote` gets a fresh identity or inherits the request's. Both are decisions a code generator
**must** make, and the model is silent on both.

### What the generators actually do, measured

**MEASURED**, by reading the reaction emitters of two independent generators (a TypeScript one and
a Java one) and by generating the same model through both. Each fills the emitted command field by
field, with the identical cascade:

| # | Rule | Result |
|---|------|--------|
| 1 | the field is named `<handledAggregate>Id` | the handled event's identity |
| 2 | the field is the reacting aggregate's identity and the command does not declare it | a minted id |
| 3 | the handled event has a field of **exactly** the same name | passthrough |
| 4 | anything else | **a type default literal, silently** |

Generated from the same model, they emit the same mapping:

```java
// Java target
new DraftQuoteCommand(UUID.randomUUID().toString(), event.id(),
                      event.customerName(), event.product(), event.quantity())
```
```ts
// TypeScript target
data: { requestId: event.data.id, customerName: event.data.customerName,
        product: event.data.product, quantity: event.data.quantity }
```

So the situation is **not** four generators disagreeing. It is four generators quietly agreeing on
a rule that no document states, that no reviewer can see, and whose rule 4 turns *"this field is
not expressible"* into *"this field is `0`"* with no diagnostic. A model can look complete and
correct while a reaction invents data.

That also bounds this proposal honestly: it does not fix a divergence, it makes an existing
convention **declared**, and adds the two cases the convention cannot reach.

### The silence is not harmless: two apps need opposite answers

- A quoting policy must **mint** a new `quote` id and carry the request id as a *reference*.
  Reusing the handled id keys every quote by its request, which is a different domain model.
- A metering policy in another application does the reverse **on purpose**: the usage record *is*
  keyed by the job it meters, so one terminal job can only ever produce one usage row. That
  identity choice is what makes its deduplication work.

Same construct, opposite semantics, and nothing in either document distinguishes them. Both were
discovered by a generator producing the wrong one and a conformance suite catching it.

### Conformance only pins what a fixture happens to touch

**MEASURED**, over the published conformance data and example models:

| | |
|---|---|
| policies across all example models | 6 |
| of those exercised by a conformance scenario | **1** |
| properties in that policy's emitted command | **1** (`requestId`, required) |
| example models declaring `policy.constraints` | **0** |
| example policies with `deliveryGuarantee: at-least-once` | **0** |

Where a fixture does reach the mapping, the golden pins it well — captured identifiers are
normalized to placeholders, so `{"id": "«Q1»", "requestId": "«R1»"}` encodes the *relationship*
and not just the values, and a generator that reused the request id as the quote id fails. But
that covers a one-field mapping and one identity decision. Multi-field mappings, renames,
constants, computed values and conditional firing are exercised **nowhere**, so four
implementations may already disagree about them without any signal.

The remedy is not more fixtures alone. A shared convention that no document states is a
convention that drifts; conformance can only report the drift after the fact.

## Why a FEEL context expression, and why not a new field

- **Don't invent.** [0002](0002-feel-rule-expressions.md) already adopts FEEL for the *predicate*
  half of behaviour, and FEEL already has a context literal — `{ a: x, b: y.z }` — whose entire
  purpose is building a structured value out of an input. A mapping is that, exactly. Using it
  means the "language" for mappings needs no design at all.
- **The evaluator already exists.** Every generator that implements 0002 has a
  FEEL lexer, parser, binder and compiler. This proposal reuses them for a value-typed expression
  instead of a boolean-typed one.
- **The binding rule already exists.** 0002 already states that in a `policy` constraint,
  identifiers bind *against the handled event's data*. 0005 evaluates in the same context, so an
  author who has learned one has learned both.
- **A string is the only carrier available, and it is enough. MEASURED**, on a `policy` document:
  `metadata.annotations: { "esdm-extensions.io/mapping": "{ requestId: id }" }` lints **identical
  to baseline** (8 findings, 0 errors); the same key with a structured YAML value is **rejected**
  with `esdm/structure/type-mismatch: expected [string], got object`. Annotations are pinned to
  strings, and a FEEL context literal is a string. No schema change is needed or possible.

## Specification

### The convention

A reaction MAY carry a **mapping expression**: a FEEL context literal whose keys are properties of
the emitted command's `data`, and whose values are FEEL expressions evaluated against the handled
event's payload.

```yaml
kind: policy
name: draft-quote-on-request
metadata:
  annotations:
    esdm-extensions.io/mapping: "{ requestId: id }"
```

Where a document must not be touched, the same expression may live in generator config, keyed by
policy name (recommended for models shared across generators with differing rollout):

```yaml
options:
  reactions:
    draft-quote-on-request: "{ requestId: id }"
```

Config wins over annotation when both are present, so a generator can be pinned without editing
the model. A name in `options.reactions` that is no policy is an error (E7).

### Several events, several commands

A policy says "whenever one of these events happens, send these commands". So:

- **Every** event in `handles` sends **every** command in `emits`, in the order of `emits`.
- The mapping is written once and must bind to every handled event: it is checked against each
  of them, so each must declare every name in it, with a type that fits. The same is true for `constraints`.
- Without a mapping, the default convention applies to each pair of event and command on its own.
- A mapping fits one command. With several commands in `emits` it is an error (E5); the default
  convention still applies, or one policy per command is written.
- The commands are sent one after the other. Each has its own idempotency key of the handler, the event
  and the index of the command in `emits` (1002 rule 16), so a repeated event does nothing twice. Because
  the index is in the key, **a new command is only ever added at the end of `emits`**: a command put before
  the others, or taken out, moves the keys of those behind it, and an event that is handled again then
  sends a command twice or not at all.
- A command that is refused by the domain (a guard, an invariant) is final and does not stop the next
  one. The same goes for a create whose identity somebody else has taken (`SUBJECT_NOT_PRISTINE`). Another
  failure stops the event and it is tried again; the commands that had taken effect do nothing then. A
  refused one left no trace, so it is judged again and can be accepted the second time.
- A command of a policy is not asked for the limits of its schema (`maximum`, `enum` and so on, see
  [0002](0002-feel-rule-expressions.md#values-of-a-command)) nor for the keys of an open value: it passes on what is stored.
- Order: events for the same target aggregate are handled in the order in which they happened. The
  target is the identity the command acts on. When every command creates an aggregate with a minted
  identity, order is kept per stream of the handled event. When the commands of one event act on several
  existing aggregates, all events of the policy are handled one by one.

### Identity, the rule that makes both applications expressible

The emitted command targets an aggregate with a declared identity field.

- If the mapping **assigns** that field, the reaction uses the assigned value. The command must declare
  the field, like every other key of a mapping.
  `"{ id: id, accountId: accountId, seconds: durationSeconds }"` keys the new aggregate by the
  handled event's id — the metering case.
- If the mapping **omits** it, the generator mints a fresh identity: the quoting case. This holds also when the
  command declares the field and the event has one of the same name.

That single rule is the whole difference between the two applications above, and it is now stated
in the document rather than chosen by the generator.

### A mapping stands alone

A policy with a mapping uses **only** the mapping. A field that the mapping omits is never filled by the
convention of names below, whatever the event has under that name: an omitted identity is minted, a field with a
default takes the default, another optional field stays away, and a required field without a default is an error (E2).

### Defaults, so nothing changes for existing models

With **no** mapping present, each field of the command is filled by name:

1. a field called `<handledAggregate>Id` takes the identity of the handled aggregate (a free-standing
   event of 0007 has no aggregate, so this rule does not apply to it);
2. a field the event has under the same name takes its value, when the types fit;
3. every other field is left out. The default of its schema fills it, or it is optional.

A **required** field without a default that none of these rules fills is an error (E2): the command could
never be accepted, and a zero or an empty text would be invented data. The identity of the command's
aggregate is minted when the command does not declare it.

### A null for an optional field

A value that evaluates to `null` for an **optional** field with a type leaves the field out of the
command: the event did not state it. The whole rule is in
[0002](0002-feel-rule-expressions.md#null-in-a-mapping). The same holds for the `emit` of 0006 and the
payload mapping of a route in 0010.

### A mapping says *which* value, not *how* the target reads it

A generator must apply its own accessor and coercion conventions to a mapped value, exactly as it
does to a value the default convention supplies. **MEASURED** while implementing this in four
generators, where three got it wrong in three different ways and the byte-identity check below
caught each one:

- one target reads an untyped payload map into a typed constructor, so the mapped value needs the
  same cast the fallback applies;
- another supplies a per-field zero-literal default on every payload read, and the mapped value
  must too;
- on a third, the handled aggregate's identity is not a payload attribute at all but the stream
  id, so an identifier naming it resolves differently from every other field.

A mapping is a statement about *which* value belongs in a field. Rendering it is still the
target's business.

### The supported subset

Exactly [0002](0002-feel-rule-expressions.md)'s v1 subset, plus the context literal `{ k: expr }`
and nothing else. Values may be any 0002 expression: a field access, a literal, a conditional, an
arithmetic or temporal expression. Anything outside the subset is rejected at validation time,
never silently miscompiled.

## Validation — the same two layers as 0002

```
esdm lint (raw files, structure)        ← existing gate, unchanged, stays green
   → load documents
   → ModelFactory.create (resolved model)
   → FEEL validate (0002)               ← existing gate
   → mapping validate                   ← NEW gate, same place, same failure mode
   → adapter.generate
```

The gate needs the resolved model because it compares two documents against each other:

| Code | Condition |
|------|-----------|
| E1   | A key of the mapping is no field of the command's `data`. |
| E2   | A required field of the command without a default is filled neither by the mapping nor, without a mapping, by the default convention. |
| E3   | A name does not bind in every handled event, or a type does not fit its field, also when the default convention fills it. |
| E4   | The mapping or one of its values does not parse, or it assigns a key twice. |
| E5   | A mapping on a policy with several commands in `emits`. |
| E6   | The annotation stands on a document that is no policy. |
| E7   | `handles` names an event or `emits` a command that does not exist, or `options.reactions` names no policy. |

All are errors, and all abort before the adapter is fetched: an invalid model never reaches the adapter.
The constraints of a policy have the codes of 0002.

## What the generator compiles it to

```yaml
# ESDM
handles: [{ intake, request, request-submitted }]
emits:   [{ quoting, quote, draft-quote }]
metadata: { annotations: { "esdm-extensions.io/mapping": "{ requestId: id }" } }
```

```ts
// generated reaction (pseudocode — any target language)
onRequestSubmitted(event) {
    const command = {
        id:        newId(),          // identity not assigned by the mapping → minted
        requestId: event.payload.id, // from the mapping
    };
    commandRouter.route('quoting.quote.draft-quote', command);
}
```

## Examples

```yaml
# mint a new aggregate, carry the source as a reference
esdm-extensions.io/mapping: "{ requestId: id }"

# key the new aggregate BY the handled event, and carry three fields
esdm-extensions.io/mapping: "{ id: id, accountId: accountId, seconds: durationSeconds }"

# rename across the boundary
esdm-extensions.io/mapping: "{ jobId: id, startedAt: occurredAt }"

# a constant, for a reaction that always reports the same channel
esdm-extensions.io/mapping: "{ orderId: id, channel: \"email\" }"

# a conditional, which IS in 0002's subset
esdm-extensions.io/mapping: "{ id: id, tier: if amount >= 1000 then \"priority\" else \"standard\" }"
```

## How it composes

- **0002 decides whether a reaction fires** (`policy.constraints[].rule`, already in 0002's
  scope); **0005 decides what it carries.** Neither is useful alone for a code generator.
- **0001** governs whether the *emitted* command is admissible in the target aggregate's current
  state. A mapping produces a command; the state machine may still refuse it, and that refusal is
  the correct behaviour, not a mapping error.
- **1003** is how this becomes checkable across generators. A reaction's declared mapping is model
  data, so a generated app can list its reactions in `/_dev/catalog` alongside aggregates and read
  models. That makes the seam **observable**, and therefore something the conformance suite can
  compare, instead of a convention four implementations hold privately.

## Backwards compatibility

Total. The annotation is optional and measured lint-clean; absent it, generators emit exactly what
they emit today, which this document specifies as the default. A model that adopts a mapping keeps
linting with the unmodified upstream `esdm` binary, because the carrier is a string in a free-form
annotation map.

## Out of scope (v1)

- **`process-manager` reaction logic and timers.** A process manager has state, correlation and a
  lifecycle; its reactions map from *accumulated state* rather than from one event, and its
  `timers[].at` and `endsWhen` are a separate design. Worth its own proposal.
- **Several commands with different mappings in one policy.** Write one policy per command.
- **Money that must be rounded.** [0002](0002-feel-rule-expressions.md#amendment-2026-08-14-arithmetic) has
  arithmetic, so a mapping may compute, but it has no rounding.
- **Anything requiring data the handled event does not carry.** A mapping is a pure function of one
  event. Enrichment by lookup is a process manager or an application concern, deliberately.
- **Cross-store references.** Where an application keeps two event stores, the reference between
  them is a modelled field like any other and gets its value from a mapping like any other. The
  rules governing *which direction* such a reference may point are an application's design
  decision, not this proposal's.

## Implementation status

Implemented in all seven generators (see the repository [README](../README.md)), on both event stores: the mapping from the annotation and from the config, the default convention, several events and
several commands, constraints, and all codes. The shared tests hold the cases: the vector suites `mapping`
and `model-gates`, and the scenarios `manufacturing` (one event, one command, a mapping) and `courses` (two
events, two commands, a constraint). A feature whose fixture does not use it is covered by nothing, however
green the suite looks: both scenarios carry the construct in the model itself.

## Prior art

- **DMN / FEEL context expressions** — the exact construct borrowed here, used in DMN for building
  structured decision output.
- **Camunda input/output mappings** — the same idea in a workflow engine: a small expression per
  target field, evaluated against the incoming payload.
- **EventStorming** — policies are drawn as "whenever X, then Y", and the payload correspondence is
  precisely what the sticky note leaves implicit and an implementation must supply.

## References

- [0002 — FEEL Rule Expressions](0002-feel-rule-expressions.md), whose subset, evaluator and
  validation gate this proposal reuses wholesale
- [1003 — Domain Console Contract](1003-domain-console-contract.md), for the catalog surface that
  would make reactions observable
- ESDM core schema, `policy` and `event-handler` blocks
