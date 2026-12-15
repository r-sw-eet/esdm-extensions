# Runtime Proposal 1005: Custom Code Stubs

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *generator proposal*: the mechanism that lets hand-written code sit inside a
  generated app through named stubs, with the ownership rules fixed once for the family. **No
  model change beyond two annotation keys**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** every generator's emission (a file pair per stub, a hash ledger, two CLI verbs), the
  model (one annotation on the documents that need bespoke logic, one for the refusal codes); fits
  1001's module map as a new module
- **Related:** 1001 (the module map), 1002 (the configuration-error discipline), 1003 (the error
  envelope a stub refusal answers with), 0005 (the policy mapping a stub replaces), 2001 (the mapper
  may emit the annotation where a BPMN task is bespoke), 1007 (where a human confirm belongs)

> This document is a generator proposal. It describes the family's generators and the apps
> they generate, not the ESDM model: the 1xxx range, never mixed with the 0xxx model
> extensions.

## Summary

The family rule is: generated output is fully disposable or fully owned, never merged; hand-written
code lives outside the generated tree, and generated code holds the monopoly of appending events.
But the genuinely bespoke part of a real product (a pricing rule, a fraud check, a provider's odd
payload shape) still needs a *place* inside the app's flow, called from generated code, without
being overwritten by the next generation.

Products carry such code today as glue *around* the generated app, and the proposals that touched
post-processing (0012's thumbnails, 0014's rendering) drew the line at "product code behind the
store" without saying where that code lives.

This proposal adds one mechanism:

1. **A stub is a generated file pair with a signature from the model**: an interface file and a
   body file. The annotation `esdm-extensions.io/custom: <name>` on a command or a policy names the
   seat.
2. **The interface file is always regenerated, never owned.** The signature (seat, inputs, output,
   the refusal codes it may answer) derives from the model, and the model is its only truth.
3. **The body file is regenerated while untouched.** The generator keeps a hash ledger of every
   body it emitted. A body whose bytes still match the ledger regenerates freely; a body that
   differs, or that the ledger does not know, is **owned**: the generator never writes it again.
4. **Owned body against the current interface.** Each body carries a marker line with the id of
   the signature it was written for. A marker that names another id than the current interface is
   a **loud error at generation time**: the generation is refused, and the error names the stub,
   the old and the new signature. The generator checks the marker itself, so the rule holds in
   soft-typed languages too, and no parser of hand-written code is needed.
5. **Ownership ends only on purpose**: by deleting the body (the next generation emits a fresh one)
   or by the generator's `custom adopt` verb, which overwrites it. There is no merge path.
6. **Stubs never write events.** A stub computes, checks or translates; the generated caller (the
   command handler, the policy) stays the only writer.

## The idea in one example

The model declares a bespoke check on a command:

```yaml
kind: command
name: place-order
metadata:
  annotations:
    esdm-extensions.io/custom: order-limit
    esdm-extensions.io/custom-errors: LIMIT_EXCEEDED
```

The generator emits the pair, first run (paths of a TypeScript generator):

```
src/custom/orderLimit.interface.ts   // always generated: the signature from the model
custom/orderLimit.ts                  // generated once: answers "not implemented" (501)
```

A developer fills the body; its bytes no longer match the ledger, so it is owned. The model
changes: the command gains a field. Regeneration rewrites the interface, then reads the owned
body's marker:

```
error 1005-E3: custom stub 'order-limit' drifted
  body written for:  3f0c9a1e7b2d4c55  (command place-order: id, items)
  interface now:     91aa04c3e8f21b07  (command place-order: id, items, coupon)
  fix: `custom adopt order-limit` (overwrites the body), or move the body to the new
       signature by hand and set its marker line to: esdm-stub: order-limit 91aa04c3e8f21b07
```

Nothing was written and nothing was merged.

## Motivation

### The seat was missing

Hand-written code must run *inside* the app's flow, at points the model names. Without a stub
mechanism it either wraps the app from outside (doubling every call) or is edited into the
generated tree (lost on the next generation).

### One rulebook for the family

Each generator would otherwise invent its own "do not touch this file" convention (a header
comment, a folder name, an ignore file). The ownership rules here are one cut, bound per language,
the 1001 pattern.

### The check must live in the generator

A drift that fails only in the target language's type checker leaves soft-typed languages
unprotected, and a drift that still type-checks (a changed refusal code) fails only at runtime. The
generator holds the model and the ledger, so the generator does the check.

## Why a generator proposal

The annotation in the model is a pointer; the device (file pairs, hash ledger, marker check, CLI
verbs) is generator behaviour. That is the 1xxx definition.

## Specification

### 1. The annotations

```yaml
metadata:
  annotations:
    esdm-extensions.io/custom: <name>
    esdm-extensions.io/custom-errors: CODE_ONE, CODE_TWO    # command seat only, optional
```

- `name`: lower case letters, digits and hyphens, starting with a letter, unique within the domain.
  It names the stub; the generator derives the file names.
- `custom-errors`: the refusal codes the stub may answer, upper case letters, digits and
  underscores. They are part of the signature.

### 2. The seats

| Seat      | Runs                                                                                          | Inputs                                                            | Answers                                                     |
|-----------|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------|-------------------------------------------------------------|
| `command` | in the decide step, after the fold and the access rule (0004) and before the absence guard, guards, invariants and boundaries | `data` (the request), `state` (null when the subject has no events), `caller`, `now` | `ok`, or a refusal `{ code, message }` with a declared code |
| `policy`  | in place of the policy's 0005 mapping, after its `when`                                                                       | `event` (the payload as the feed holds it), `caller`, `now`                          | the emitted command's `data`, or `skip`                     |

- `now` is the app clock as ISO 8601 text; `caller` is the plain `{ subject, tenant, actors, roles,
  system }`, null in an app that knows no callers. Every input is a frozen copy.
- A command stub's refusal answers `409`, `error` `CUSTOM_REFUSAL`, `details.errorCode` the code,
  `details.stub` the name, and the stub's message. A code that is not declared, a thrown error, an
  answer of another shape or no answer within CUSTOM_STUB_MS is `500`, logged with the stub's name.
- A policy stub's `data` is checked against the command's schema like a mapping's result; a failure
  counts as a deterministic failure of the reaction. A thrown error or a timeout counts too. A
  policy with a stub sends exactly one command; with several handled events, its `event` input is
  the list of their data schemas in the order of `handles`.
- A command stub's `409 CUSTOM_REFUSAL` or `501 STUB_EMPTY` in a command that a reaction sends is a
  counted failure of the reaction, not a domain refusal.
- A stub sees what its caller sees: a command stub the joined personal values of the decision, a
  policy stub the references of the feed (0003). It gets plain values, never a store or a client.
- Other seats (a query filter, an outbound call mapper, a projection step) are not in this version;
  each would add a row to this table in an amendment.

### 3. The files and the ledger

- **Interface file**: generated into the generated tree, rewritten on every generation.
- **Body file**: in the folder `custom/` at the root of the generated app, one file per stub. The
  fresh body holds the marker line `esdm-stub: <name> <signature id>` in a comment, and answers
  "not implemented": a command stub `501`, `error` `NOT_IMPLEMENTED`, `details.errorCode`
  `STUB_EMPTY`, `details.stub`; a policy stub a deterministic failure of the reaction.
- **Ledger**: `.custom-stubs.json` at the root of the generated app, the generator's own record:
  per stub its body path, the SHA-256 of the body bytes it last wrote, and the signature id.
- **Signature id**: the first 16 hex digits of the SHA-256 of the canonical JSON of
  `{ seat, name, inputs, output, errors }` (keys sorted, no white space), where `inputs` and
  `output` are the JSON Schemas the seat takes from the model.

| Body on disk                                             | Generation does                         |
|----------------------------------------------------------|-----------------------------------------|
| missing                                                  | writes the fresh body, records its hash |
| bytes match the ledger                                   | rewrites it freely                      |
| bytes differ from the ledger, or the ledger has no entry | never writes it: **owned**              |

### 4. The drift check

Before it writes any file, the generator reads the marker of every owned body. A missing marker,
or one whose id is not the current signature id, refuses the generation with 1005-E3: the stub, the
old and the new signature, and both fixes. A refused generation writes nothing.

### 5. The CLI verbs

- `custom status`: one JSON line, `{ stubs: [{ name, seat, state, signature, body }] }`, `state`
  one of `fresh`, `owned`, `drifted`, `missing`.
- `custom adopt <name>`: overwrites the body with the fresh one and records its hash. An unknown
  name is an error.

Both are verbs of the generator's own CLI, with the generator's exit codes.

### 6. Conformance

A C4 scenario drives the generator: generate, call the command (501), write a body, regenerate and
see it kept, call the command (pass and refusal), change the model's signature, regenerate and see
the refusal with the generation unchanged, adopt, regenerate, delete the body, regenerate and see a
fresh body. It needs the runner's generator step.

## Validation

Errors, raised by a generator's lint or generation:

| Code | Rule                                                                                                                          |
|------|-------------------------------------------------------------------------------------------------------------------------------|
| E1   | `custom` on a document that is not a command or a policy; a name that breaks the form; a policy with `custom` that emits more than one command. |
| E2   | Two documents declare the same stub name in one domain.                                                                       |
| E3   | The drift check: an owned body's marker is missing or names another signature. Refuses the generation.                        |
| E4   | `custom-errors` without `custom`, on a policy, or with a code that breaks the form or is a code of the family's error tables. |
| E5   | A policy with both `custom` and `esdm-extensions.io/mapping`.                                                                 |

Warnings:

| Code | Rule                                                                                       |
|------|--------------------------------------------------------------------------------------------|
| W1   | A stub whose body is still the fresh one: the seat answers "not implemented".              |
| W2   | An owned body whose stub is no longer in the model: the file is kept and no longer called. |

W1 and W2 come from the generation (they read the output folder): they are printed as warnings and
never refuse it, also not with `--strict`.

## What the generator compiles it to

```
// generated (pseudocode), the pair for a command stub
// src/custom/orderLimit.interface.ts, always regenerated
export type OrderLimit = (input: { data: PlaceOrder; state: Order | null; caller: Caller | null; now: string })
    => Promise<'ok' | { code: 'LIMIT_EXCEEDED'; message: string }>;
// custom/orderLimit.ts, generated once, owned on first touch
// esdm-stub: order-limit 3f0c9a1e7b2d4c55
export const orderLimit: OrderLimit = async () => notImplemented('order-limit');
```

## How it composes

- **1001.** A new module (M50 `customStubs`); the ledger and the marker check live in the generator.
- **1002.** A drift is found at generation, never at runtime.
- **1003.** A refusal uses the envelope; the catalog names each door's stub (`custom` on the command
  entry) and lists policy stubs in a top-level `policyStubs` map `{ <policy>: { name, seat } }`.
- **1004.** A door with a command stub lists `409` CUSTOM_REFUSAL and `501` STUB_EMPTY.
- **0005.** A policy stub replaces the mapping, not the `when`.
- **2001.** The BPMN mapper may emit `custom` where a diagram task is bespoke.
- **1007.** A human confirm on a destructive command belongs in a command stub, where it runs for
  every caller.

## Backwards compatibility

A model without `custom` generates exactly today's app: no pair, no `custom/` folder, no ledger.

## Out of scope

- **Merging an owned body with a new signature**: rejected by design.
- **Stubs that write events**: rejected; the stub returns values, the generated caller writes.
- **Per-environment bodies**: environments are deployment.
- **Hot reload of owned bodies**: the target's own dev tooling.
- **More seats**: later amendments (section 2).

## Constants

| Name           | Value                               |
|----------------|-------------------------------------|
| CUSTOM_DIR     | `custom/`                           |
| CUSTOM_LEDGER  | `.custom-stubs.json`                |
| CUSTOM_MARKER  | `esdm-stub: <name> <16 hex digits>` |
| CUSTOM_STUB_MS | 5 000                               |

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-158 to R17-171 of the [blueprint](../blueprint/BLUEPRINT.md). The example is
[`examples/1005-custom-code/`](../examples/1005-custom-code/), and the C4 scenario
[`custom-code.yaml`](../conformance/scenarios/custom-code.yaml) runs it on both targets through the
runner's generator step.

## Prior art

- **Protected regions and the generation gap pattern** (classic code generation): the same problem,
  solved with merge markers; rejected here because merges are what the family forbids.
- **Content hashes** (as in git): the ledger's ownership record is the same device.
- **Generated interfaces with hand-written implementations** (gRPC and similar): the pair shape;
  the drift check in the generator, not the compiler, is the family's addition.

## References

- [1001](1001-runtime-module-map.md),
  [1002](1002-runtime-contract.md),
  [1003](1003-domain-console-contract.md),
  [0005](0005-reaction-payload-mapping.md),
  [2001](2001-bpmn-to-esdm-mapper.md),
  [1007](1007-agent-mcp-server.md)
