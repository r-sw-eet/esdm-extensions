# ESDM Extensions

Proposals — with working examples — for making more of an [ESDM](https://www.esdm.io/)
model's *behaviour* formal, and therefore generatable, without giving up what makes ESDM
good: lightweight YAML, `esdm lint`, git-native, descriptive.

> [ESDM](https://www.esdm.io/) (Event-Sourced Domain Modeling) is created by
> [the native web](https://www.thenativeweb.io/). This repository is independent and
> unaffiliated: the proposals are written in ESDM's idiom, but nothing here is a statement
> of shipping ESDM behaviour.

## The gap

ESDM expresses domain *structure* formally — aggregates, commands, events and read models
are schema-checked YAML. *Behaviour*, however, lives in prose fields (`invariants[].rule`,
`endsWhen[].condition`): a human can read them, but a generator cannot enforce them.

| Concern                                                                                          | Formal in ESDM today?      | Covered by                                                           |
|--------------------------------------------------------------------------------------------------|----------------------------|----------------------------------------------------------------------|
| domain structure (aggregates, events, commands, read models)                                     | **yes**                    | core ESDM                                                            |
| value-shape rules (range, enum, format, required)                                                | **yes**                    | JSON Schema in `state`/`data`                                        |
| long-running flow, timers, correlation (structure)                                               | **yes**                    | core `process-manager`                                               |
| **process-manager behaviour** (state changes, timers at runtime, redelivery)                     | no, prose                  | **[0006](proposals/0006-process-manager-semantics.md)**              |
| **rules across many records** (one account per e-mail address)                                   | no, prose                  | **[0007](proposals/0007-dynamic-consistency-boundary-semantics.md)** |
| **query filters, sort and paging** (the invoices of one account)                                 | no, prose                  | **[0008](proposals/0008-query-parameters.md)**                       |
| **word search, facet counts, distance** (find a company by its words)                            | no, a `paradigm` hint only | **[0009](proposals/0009-search-index.md)**                           |
| **external systems, in and out** (a webhook becomes a command; a mail goes out after the commit) | no, a catalog only         | **[0010](proposals/0010-external-systems.md)**                       |
| **races, failures and restarts at runtime** (a taken identity, a lost race, a halted policy)     | no, left to each generator | **[1002](proposals/1002-runtime-contract.md)**                       |
| **lifecycle transitions** (which command is valid in which state)                                | no — prose                 | **[0001](proposals/0001-aggregate-state-machine.md)**                |
| **data & temporal predicates** (guards, conditions, decisions)                                   | no — prose                 | **[0002](proposals/0002-feel-rule-expressions.md)**                  |
| **reaction payloads** (what an emitted command carries)                                          | no — *no field at all*     | **[0005](proposals/0005-reaction-payload-mapping.md)**               |
| bespoke logic (a pricing algorithm, a fraud check)                                               | no                         | out of scope — stays code                                            |

Together, 0001 and 0002 convert most of that prose-behaviour gap into formal, generatable
model — the regular-shaped ~80%. The genuinely bespoke rest stays hand-written code, by
design.

## The proposals

| #                                                                | Title                                  | Shape                                                                                                                                        | Status                                                                                                                                                             |
|------------------------------------------------------------------|----------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [0001](proposals/0001-aggregate-state-machine.md)                | Aggregate State Machine                | new ESDM *extension kind* (`*.statemachine.yaml`)                                                                                            | draft — implemented (subset) in the reference generator                                                                                                            |
| [0002](proposals/0002-feel-rule-expressions.md)                  | FEEL Rule Expressions                  | *convention* over existing string fields                                                                                                     | draft — implemented (subset); arithmetic amended in, not yet built                                                                                                 |
| [0003](proposals/0003-bpmn-to-esdm-mapper.md)                    | BPMN → ESDM Mapper                     | *top-down transformation*, emits core + 0001 + 0002                                                                                          | draft — implemented (subset)                                                                                                                                       |
| [0004](proposals/0004-domain-console-contract.md)                | Domain Console Contract                | *runtime HTTP contract* exposed by generated apps                                                                                            | draft — implemented                                                                                                                                                |
| [0005](proposals/0005-reaction-payload-mapping.md)               | Reaction Payload Mapping               | *convention* over an annotation, reusing 0002's FEEL                                                                                         | draft, implemented in all five generators, 9/9 targets conform                                                                                                     |
| [0006](proposals/0006-process-manager-semantics.md)              | Process Manager Semantics              | *convention* over the core `process-manager` kind, reusing 0002 and 0005                                                                     | accepted 2026-10-23, implemented 2026-11-28, 9/9 targets conform                                                                                                   |
| [0007](proposals/0007-dynamic-consistency-boundary-semantics.md) | Dynamic Consistency Boundary Semantics | *convention* over the core `dynamic-consistency-boundary` kind, reusing 0002                                                                 | accepted 2026-10-24, committed 2026-11-05, implemented 2026-11-28, 9/9 targets conform                                                                             |
| [0008](proposals/0008-query-parameters.md)                       | Query Parameters                       | *convention* over the core `query` kind, reusing 0002; amends 0004 for queries                                                               | accepted 2026-10-24, committed 2026-11-05, implemented 2026-11-28, 9/9 targets conform                                                                             |
| [0009](proposals/0009-search-index.md)                           | Search Index                           | *convention* over the core `paradigm: search-index`, building on 0008                                                                        | accepted 2026-10-24, amended 2026-11-07 (synonyms, light stemming, prefix cutting against the branch words: settings), implemented 2026-11-28, 9/9 targets conform |
| [0010](proposals/0010-external-systems.md)                       | External Systems In and Out            | *convention* over the core `external-system` kind and `external-call`, reusing 0005                                                          | accepted 2026-11-07, implemented 2026-11-28, 9/9 targets conform                                                                                                   |

**Two number ranges.** Proposals 0001 to 0999 extend the ESDM model. Proposals from 1001 up are
*generator proposals*: they describe the family's generators and the apps they generate (how an
app behaves at runtime, how a generator is cut into modules), never the model, so the two kinds
never mix.

| #                                            | Title              | Shape                                                                                                                                                                                                                                          | Status                                                                                             |
|----------------------------------------------|--------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| [1001](proposals/1001-runtime-module-map.md) | Runtime Module Map | 16 modules with fixed function interfaces, two store seams, operator-visible names, `modules.json` check                                                                                                                                       | draft 2026-11-30, not implemented; `conformance/modules.py` ready                                  |
| [1002](proposals/1002-runtime-contract.md)   | Runtime Contract   | a *runtime contract* of generated apps: lost races, taken identities, subscription halts, `/health`, durable cursors, feed reads, configuration errors, durable halts, the `ops` repair CLI                                                    | draft 2026-11-29, rules 1-9 implemented in all five generators; rules 10-17 (2026-11-30) pending   |

Three different layers live here:

- **0001, 0002, 0005 and 0006 extend the ESDM *model***. They add (or formalize) what the
  intermediate representation can express: lifecycles, conditions, what a reaction carries, and
  what a process manager does.
- **0003 targets ESDM from above** — it lets non-programmer domain experts author in BPMN
  and *emits* ESDM. It adds nothing to ESDM itself.
- **0004 sits after code generation** — a small dev-time HTTP surface every generated app
  exposes (model catalog, authoring BPMN, raw event stream), so **one** stack-agnostic
  console/viewer can drive apps from *any* generator target. It, too, adds nothing to ESDM.

```
BPMN / DMN  ──0003──▶  ESDM (core + 0001 + 0002)  ──generator──▶  app  ──0004──▶  console
(authoring)            (intermediate representation)            (runtime)      (one UI, all targets)
```

## How 0001 and 0002 compose

A single real guard usually needs both — *"a quote can be accepted only from `sent`*
**(0001 — a lifecycle transition)** *and while `validUntil >= today()`"* **(0002 — a FEEL
predicate)**:

```yaml
admits:
  - { command: accept-quote, from: [sent], when: 'validUntil >= today()' }
```

## Design stance

- **Borrow, don't invent.** 0001 takes its semantics from UML statecharts and the decider
  pattern; 0002 adopts a subset of DMN's FEEL; 0003 maps from OMG BPMN. No new language.
- **Stay lightweight.** Everything is ESDM's own YAML idiom (or standard `.bpmn` XML) —
  hand-writable, diff-able, git-friendly.
- **Keep `esdm lint` green.** 0001 is a separate extension kind (core never validates
  against extensions); 0002 is a pure convention over existing `type: string` fields.
  Nothing changes the core schema.
- **Validation stays a gate.** Everything formal added here is checked *before* codegen —
  0002 pairs `esdm lint` (structure) with a model-aware FEEL validator (logic).

## Examples

Working documents, lifted from the reference generator's example apps — see
[examples/](examples/):

- [`examples/0001-state-machine/`](examples/0001-state-machine/) — the smallest useful
  lifecycle: a todo task that admits nothing once deleted.
- [`examples/0002-feel/`](examples/0002-feel/) — a quote lifecycle whose `accept-quote`
  admit carries a temporal FEEL guard.
- [`examples/0003-bpmn-to-esdm/`](examples/0003-bpmn-to-esdm/) — a full input/output pair:
  `order.bpmn` in, ESDM core + state machine (including a FEEL guard) out. This one
  exercises all three proposals at once.
- [`examples/0004-console-contract/`](examples/0004-console-contract/) — what a conforming
  app answers on the wire: a real `catalog.json` and an `events.json` slice.

## Reference implementation

The proposals are implemented (to the subset noted per proposal) by the **ESDM toolchain**,
a family of standalone code generators: draw the business process in BPMN, the 0003 mapper
compiles it to ESDM and a generator emits a complete, running event-sourced application.
Which languages and frameworks are targeted is the generators' concern, not this spec's:
everything here is target-agnostic.

The generators: [esdm-2-symfony](https://github.com/r-sw-eet/esdm-2-symfony) (PHP · Symfony),
[esdm-2-nimbus](https://github.com/r-sw-eet/esdm-2-nimbus) (TypeScript · Nimbus),
[esdm-2-python](https://github.com/r-sw-eet/esdm-2-python) (Python · Django),
[esdm-2-opencqrs](https://github.com/r-sw-eet/esdm-2-opencqrs) (Java · Spring Boot + OpenCQRS) and
[esdm-2-rust](https://github.com/r-sw-eet/esdm-2-rust) (Rust · axum),
each with a PostgreSQL or EventSourcingDB + MongoDB event-store target - five generators, ten
targets, one conformance suite.

The five share one contract, the [blueprint](blueprint/BLUEPRINT.md): types, functions, error codes, constants and
stored shapes they implement alike, plus the rules for changing it. It is versioned; a generator implementing
blueprint 0.3 carries version 0.3.z, and every generated app names both versions in its `modules.json`.

## Status & discussion

All proposals are drafts, not upstream ESDM. Issues and discussion are welcome — the
point of publishing is to find out whether any of this is worth carrying upstream.

New proposals: number sequentially (`NNNN-kebab-title.md`), follow the existing structure
(Status, Motivation, Specification, Backwards compatibility, Out of scope, Prior art,
References), and add a row to the table above.

## License

[MIT](LICENSE) © 2026 Ralf Süss
