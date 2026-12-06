# ESDM Extension Proposal 0010: External Systems In and Out

- **Status:** Accepted in esdm-extensions on 2026-11-07 (not part of upstream ESDM). Implemented 2026-11-28 in all five generators, see *Implementation status*
- **Target:** a *convention* over the core `external-system` kind and the core
  `event-handler.sideEffects` `external-call`: two new file conventions, an auth rule, and a route
  mapping. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `external-system` and `event-handler` (what a generator compiles them to), **by
  interpretation only**; adds an inbound HTTP route to the app 0004 describes
- **Related:** uses [0005](0005-reaction-payload-mapping.md) for the payload mapping of an inbound
  call; the catalog surface extends [0004](0004-domain-console-contract.md); the outbound retry
  composes with the outbox decision

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

Core ESDM models an external system as a catalog entry: name, direction, category, capabilities.
**DOCUMENTED**, in the core schema: "Authentication, endpoint URLs, request/response schemas and
rate-limit details are implementation concerns and not modeled here", and capabilities are
"Documentation, not a callable surface". **MEASURED:** no generator reads `external-system` or the
`external-call` side effect; every product wires its providers by hand (storefront: Postbox calls in
`projects/api`, Traefik reconfigured by hand; Sample app: none yet).

This proposal makes both directions generate, without putting secrets or foreign API shapes into
the model:

1. **Outbound: the calls we make.** One YAML per system, in `external-systems/outbound/`, declares
   the base URL, the auth (an env var name, never a key), and one call per capability: method,
   path, body fields, retry. A capability with a declared call generates a typed HTTP request; a
   capability without one generates a typed stub and a lint warning.
2. **Inbound: the calls they make to us.** One YAML per system, in `external-systems/inbound/`,
   declares one route per capability: path, token check (env var name), the payload mapping into
   exactly one command (0005's FEEL context), and the answer.
3. **The catalog stays core.** `external-systems.esdm.yaml` keeps the domain words. A call in a
   wiring file whose capability is not in the catalog is a lint error; a catalog capability with
   no wiring is a stub.
4. **The folder is part of the contract.** The generator looks for `external-systems/outbound/`
   and `external-systems/inbound/` under the domain root. This is the only file-layout rule in
   the family: everywhere else, a document's `scope` binds it, not its path.
5. **Two safety rules.** No external call runs inside the write transaction (0006 §5 already
   forbids it for reactions); every inbound route checks a token before a command is built.

## The idea in one example

A payment provider we charge and that calls back. The catalog (core, unchanged):

```yaml
kind: external-system
name: psp
scope: { domain: storefront }
direction: bidirectional
category: payment
capabilities: [create-charge, receive-payment-settled]
```

The outbound wiring, `external-systems/outbound/psp.yaml`:

```yaml
system: psp
base-url: https://api.psp.example
auth: { kind: bearer, env: PSP_API_KEY }
calls:
  create-charge:
    method: POST
    path: /charges
    body:
      amount: { type: integer, from: command.amount }
      currency: { type: string, from: command.currency }
    retry: { times: 3, backoff: 2s }
```

The inbound wiring, `external-systems/inbound/psp.yaml`:

```yaml
system: psp
routes:
  receive-payment-settled:
    capability: receive-payment-settled
    path: /hooks/psp/payment-settled
    token: { kind: hmac, env: PSP_WEBHOOK_SECRET, header: X-Signature }
    payload: "{ paymentId: paymentId, amount: amount }"
    command:
      boundedContext: billing
      aggregate: payment
      name: settle-payment
    answer: { status: 200, idempotent: true }
```

The handler that calls out, already writable in core today:

```yaml
kind: event-handler
name: register-domain-route
scope: { domain: storefront, boundedContext: listing }
handles:
  - { boundedContext: listing, aggregate: company, event: domain-added }
sideEffects:
  - { type: external-call, externalSystem: traefik, rule: register the router and request the certificate }
```

## Motivation

### What the core says and what it refuses to say

The core names the kinds and leaves the wires to code, on purpose: a model should not carry a
provider's URL. But the result is that every generated app does the same three hand-written jobs:
an HTTP client per provider, a webhook route per inbound call, and a token check. That is exactly
the kind of repeated wiring a generator exists to remove, and none of it needs a secret or a
foreign response schema in the model.

### What the products carry by hand today

**MEASURED:** storefront's api calls Postbox from Nest services (`projects/api`, template ids in
code); the portal's search-side systems (Traefik, Directus) are configured by hand. The portal model
(storefront-ddd) already writes the full catalog (`external-systems.esdm.yaml`: postbox, traefik
and more) and full `event-handlers.esdm.yaml` documents with
`external-call` side effects, so the model side is written and the generator side is empty.

## Why a convention

- **The core asks for one.** Its own comment says the details are "implementation concerns"; a
  convention puts them in files the generator owns, next to the model, without touching the
  schema.
- **Per-system files, split by direction.** `outbound/` is dependency review (URLs, keys, retry);
  `inbound/` is attack surface review (routes, tokens, payload checks). The path says which review
  a file needs, and a bidirectional system simply has one file on each side.
- **Env names, never keys.** The auth line names the environment variable; the value lives in the
  secret store. A model file can be committed, shown, and diffed without leaking anything.
- **The payload mapping is 0005.** An inbound call maps its body into exactly one command with the
  same FEEL context expression the family already defines; nothing new is invented.

## Specification

### 1. The catalog (core, unchanged)

`external-systems.esdm.yaml` stays exactly as the core defines it: one document per system, at
domain scope, with `direction` and free-form `capabilities`. This proposal adds no field to it.
The capabilities a wiring file may reference are the catalog's strings; that is the whole join.

### 2. Outbound wiring files

One file per system under `external-systems/outbound/`, named `<system>.yaml`. Its shape:

| Key        | Rule                                                                                                                                |
|------------|-------------------------------------------------------------------------------------------------------------------------------------|
| `system`   | must name a catalog `external-system` with `direction` `outbound` or `bidirectional`                                                |
| `base-url` | an absolute URL, or `${ENV_NAME}`                                                                                                   |
| `auth`     | `none`, or `{ kind: bearer \| basic \| header, env: NAME }` (and `header:` for `header`). The env var name is a name, never a value |
| `calls`    | a map of capability name to call; every key must be a capability of the system                                                      |

Each call:

| Key                 | Rule                                                                                                                                                           |
|---------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `method` and `path` | an HTTP method and a path; the path may hold `{param}` holes                                                                                                   |
| `body`              | a map of field name to `{ type, from }`, or `{ type, value }` for a constant; `from` is a FEEL expression over `event` and `command` (0002 subset, as in 0005) |
| `retry`             | optional `{ times, backoff }`; without it, one attempt                                                                                                         |
| `response`          | optional `log: true`. We never model a foreign response shape; the generated code logs what came back                                                          |

**What generates:** a typed function per call, `sendTransactionalTemplate(payload)`, that does the
HTTP request with the auth header from the env var, the retry, and a structured log line. The
handler's `external-call` names the capability; the generator binds the two. **When it runs:** after
the event is stored, never inside the write transaction; a failed call is retried by the handler,
and the failure is logged, never swallowed.

**A capability without a call** is legal: the generator emits a typed stub that throws
"not wired", and the lint warns (W1), so nothing silently does nothing.

### 3. Inbound wiring files

One file per system under `external-systems/inbound/`, named `<system>.yaml`. Its shape:

| Key      | Rule                                                                                            |
|----------|-------------------------------------------------------------------------------------------------|
| `system` | must name a catalog `external-system` with `direction` `inbound` or `bidirectional`             |
| `routes` | a map of route name to route; the name is free, the `capability` inside names the catalog entry |

Each route:

| Key          | Rule                                                                                                                                              |
|--------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| `capability` | a capability of the system, for the console                                                                                                       |
| `path`       | where the route is served, under `/hooks/<system>/...`                                                                                            |
| `token`      | `{ kind: hmac \| bearer, env: NAME }` (and `header:` for `hmac`). Checked before anything else; a bad token answers `401` and no command is built |
| `payload`    | a FEEL context expression over the request body (0005), producing the command's `data`                                                            |
| `command`    | `{ boundedContext, aggregate, name }`: **exactly one** command. The aggregate decides; the route never writes an event                            |
| `answer`     | `{ status: 200, idempotent: true \| false }`. With `idempotent`, a repeated identical call answers `200` without a second command                 |

**What generates:** one HTTP route per entry, served by the same app 0004 describes, that checks
the token, evaluates the payload mapping, dispatches the command, and answers from the `answer`
rule. The command runs through the aggregate like any other: guards (0001), FEEL (0002), and a
boundary (0007) all apply. **The outside never writes an event.**

### 4. Both directions in the console

The catalog listing (0004 §7) gains, per system, its direction and its wired state: which
capabilities have calls, which are stubs, which routes are served. A reader sees every door the
domain has.

### 5. Conformance

The C4 scenario `conformance/scenarios/external-systems.yaml` exercises both directions end to
end: a webhook posts a payload with a valid token, the command lands, the event appears; the same
post with a bad token answers `401` and nothing is written; the handler's outbound call is served
by a mock endpoint the scenario brings up (C4 already starts containers per target),
and a failure retries without a second event. The outbound mock is part of the scenario, so no
real provider is ever contacted.

## Validation

Errors, raised by a generator's lint:

| Code | Rule                                                                                                                                                                                                                  |
|------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | A wiring file names a `system` that is not in the catalog, or whose `direction` does not allow that side (an `inbound` file for an `outbound` system).                                                                |
| E2   | A `calls` or `routes` key names no capability of the system (outbound), or a route's `capability` names none (inbound).                                                                                               |
| E3   | `auth.env` or `token.env` holds a value that looks like a secret (contains `=`, is longer than 40 characters, or matches a key pattern), instead of an env var name.                                                  |
| E4   | An inbound route's `payload` is not a FEEL context over the request body (0005's parser), or its `command` names no command of the model, or produces a field the command does not declare, or misses a required one. |
| E5   | A wiring file sits outside `external-systems/outbound/` or `external-systems/inbound/`, or two files name the same `system` on the same side.                                                                         |
| E6   | A route's `command` is a one-row or list query, or anything else that is not a plain command.                                                                                                                         |

Warnings:

| Code | Rule                                                                                                                                               |
|------|----------------------------------------------------------------------------------------------------------------------------------------------------|
| W1   | A catalog capability has no declared call and no route: it is a stub; the generator emits a throwing stub for it.                                  |
| W2   | An outbound call has no `retry`: one attempt only.                                                                                                 |
| W3   | A route answers `idempotent: false`: a repeated identical call will dispatch the command again (safe only if the command is idempotent by itself). |

## What the generator compiles it to

```
// generated (pseudocode), inbound route receive-payment-settled
route("POST /hooks/psp/payment-settled", (request):
    if not hmacOk(request.header("X-Signature"), request.body, env.PSP_WEBHOOK_SECRET):
        return 401
    data = feelContext(route.payload, request.body)          // 0005
    try:
        dispatch(command("billing/payment/settle-payment", data))
        return 200                                          // idempotent: true
    catch DuplicateCommand:
        return 200
    catch InvariantRefused:
        return 409

// generated (pseudocode), outbound call create-charge, called by the handler after the commit
const createCharge = async (payload):
    for attempt in 1..retry.times:
        answer = http(fetch(base-url + "/charges", {
            method: "POST",
            headers: { Authorization: "Bearer " + env.PSP_API_KEY },
            body: mapFields(payload, call.body) }))
        if answer.ok: return log("psp.create-charge", answer.status)
        sleep(retry.backoff * attempt)
    log("psp.create-charge failed", attempts)
```

## How it composes

- **0005.** The inbound `payload` is a 0005 FEEL context over the request body; the outbound
  `body.from` expressions are 0002 FEEL over `event` and `command`, exactly as a reaction's
  mapping.
- **0001/0002/0007.** An inbound call becomes one command, so the state machine, the guards and
  any boundary apply unchanged. A forged or repeated webhook stops where a hand-typed form post
  would.
- **0004.** The catalog listing carries the direction and the wired state of every system.
- **0006.** The "after the commit, never inside the transaction" rule is 0006 §5's, stated for
  reactions there and applied to side effects here.
- **The outbox.** When a lost mail is not acceptable, the handler writes an outbox row
  in the write transaction and a relay performs the outbound call; this proposal's call files are
  the relay's payload. Independent, composable, separate decision.

## Backwards compatibility

- A model with a catalog and no wiring files generates what it does today: handlers whose
  `external-call` side effects are typed stubs that throw, plus a W1 warning per capability. No
  route is served, no client is emitted.
- A wiring file with a wrong system or capability name is an error, so the catalog and the wiring
  cannot drift apart silently.
- Nothing in the core changes; a model written for today's generators lints and generates exactly
  as before.

## Out of scope

- **Secrets in the model.** Env var names only. The values live in the secret store; a generator
  never sees them.
- **Foreign response schemas.** We log what came back; we do not model someone else's API.
- **Rate limits, circuit breakers, deadline budgets.** The `retry` block is the whole policy
  surface for v1.
- **A foreign API's own spec (OpenAPI) as input.** Hand-written YAML only; importing a provider's
  spec is a tool that can come later, not a spec rule.
- **Which context may call which system.** The catalog is domain-wide by design (the core's note);
  access control lives in the handler that names the capability.

## Implementation status

**Implemented (2026-11-28) in all five generators (nine targets: nimbus, nimbus-postgres, symfony, symfony-esdb, python, python-esdb, opencqrs, opencqrs-postgres, rust).** Every target passes the C4 scenario
[`conformance/scenarios/external-systems.yaml`](../conformance/scenarios/external-systems.yaml) against
`golden/external-systems.observations.json`, recorded by nimbus and checked by hand against this text. Each
generator repo carries the example as `examples/external-systems/`. Readings the implementations share, now normative:

- **Retry.** A call makes `retry.times` attempts, one when `retry` is absent (W2). Independently,
  the handler runs a failed side effect one more round, so a call without `retry` is tried twice
  in all. The scenario's `attempts: 2` for `postbox` pins this.
- **A failed outbound effect** (2026-11-30): what follows a run that fails, retry, count, halt
  after 3, `/health` and the `ops` repair, is now governed by [1002](1002-runtime-contract.md)
  §16, not by logging alone; one such run is one attempt there.
- **HMAC.** The token is the lowercase hex HMAC-SHA256 of the raw request body, in the header the
  route names; a `sha256=` prefix is accepted.
- **Base URL.** `<SYSTEM>_BASE_URL` (upper case, `-` as `_`) overrides a literal `base-url`, so a
  test or a mock can stand in for the provider.
- **Which call a side effect runs.** The system's only call; with several, the call whose name the
  handler's rule text spells out; otherwise generation fails.
- **A route's errors** use the app's normal error answers (0004), so a webhook stops exactly where
  the same command sent by a form would.
- `settle-payment` in the example is a `create`: the webhook is the first word about a payment.

Open: an outbound call a command (not an event handler) names, such as `create-charge`, is
generated but nothing dispatches it yet, because the model has no handler for it.

The text before this paragraph was the plan; where it says "none" or "the first implementation",
read it as history.

**Before 2026-11-28: none.** Specification only. Ready today:

- the example model and wiring,
  [`examples/0010-external-systems/`](../examples/0010-external-systems/), lint-clean on `esdm`
  v0.12.0 (the catalog and handlers are core; the wiring files are a new convention the linter
  does not read);
- the conformance scenario
  [`conformance/scenarios/external-systems.yaml`](../conformance/scenarios/external-systems.yaml).

## Prior art

- **Stripe, webhook signatures:** every inbound event is verified with an HMAC of the raw body
  and a per-endpoint secret. Section 3's token rule is the same shape.
- **Mattermost, incoming webhooks:** one route per integration, one token, one payload shape,
  mapped into one action. The mapping stays on our side, as 0005's does.
- **Nimbus, ESDB observer:** the family's own event feed already carries the "after the commit"
  discipline; section 2's run rule extends it from events to side effects.

## References

- ESDM core schema, `external-system` kind and `event-handler.sideEffects`:
  https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- [0005](0005-reaction-payload-mapping.md), [0004](0004-domain-console-contract.md),
  [0006](0006-process-manager-semantics.md)
- Stripe webhook signatures: https://docs.stripe.com/webhooks
