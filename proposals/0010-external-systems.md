# ESDM Extension Proposal 0010: External Systems In and Out

- **Status:** Accepted in esdm-extensions on 2026-11-07 (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over the core `external-system` kind and the core
  `event-handler.sideEffects` `external-call`: two new file conventions, an auth rule, and a route
  mapping. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `external-system` and `event-handler` (what a generator compiles them to), **by
  interpretation only**; adds an inbound HTTP route to the app 1003 describes
- **Related:** uses [0005](0005-reaction-payload-mapping.md) for the payload mapping of an inbound
  call; the catalog surface extends [1003](1003-domain-console-contract.md); a failed outbound call is
  the matter of [1002](1002-runtime-contract.md) §16

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

Core ESDM models an external system as a catalog entry: name, direction, category, capabilities.
**DOCUMENTED**, in the core schema: "Authentication, endpoint URLs, request/response schemas and
rate-limit details are implementation concerns and not modeled here", and capabilities are
"Documentation, not a callable surface". **MEASURED:** no generator reads `external-system` or the
`external-call` side effect; every product wires its providers by hand.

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
scope: { domain: portal }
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
      amount: { type: integer, from: event.amount }
      currency: { type: string, from: event.currency }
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
scope: { domain: portal }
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

**MEASURED** in one of our products: the API calls its mail provider from hand-written services,
with template ids in code, and other systems are configured by hand. Its model already writes the
catalog and the event handlers with `external-call` side effects, so the model side is written and
the generator side is empty.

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
| `method` and `path` | `GET`, `HEAD`, `POST`, `PUT`, `PATCH` or `DELETE`, and a path that begins with `/`; the path may hold `{name}` holes |
| `params` | a map of hole name to the value that fills it, written like a `body` field. Every hole needs an entry, and every entry a hole |
| `body` | a map of field name to `{ type, from }`, or `{ type, value }` for a constant; `from` is a FEEL expression (0002) over `event`, the data of the handled event. `GET` and `HEAD` have no body |
| `retry` | optional `{ times, backoff }`, `backoff` as `500ms`, `2s` or `1m`; without it, one attempt |
| `response` | optional `{ log: true }`, default `false`, see below. We never model a foreign response shape |

```yaml
  cancel-charge:
    method: DELETE
    path: /charges/{charge}
    params:
      charge: { type: string, from: event.chargeId }
    retry: { times: 3, backoff: 2s }
```

- **A hole is one path segment.** The value is percent-encoded. A value that is null, empty, `.` or `..` would address
  another resource, so the call fails before it is sent, like every failed call.
- **What the log holds.** One line per attempt with the system, the capability, the attempt and the HTTP status. The
  body of the answer is foreign data that may be personal, so it is not logged. `response: { log: true }` adds it, cut to
  2000 characters. The request body and the auth header are never logged.
- **What counts.** An answer `429`, `502`, `503` or `504` is treated like no answer: the provider is overloaded or being deployed,
  and the call is tried again until it passes (1002 §1). Every other answer without `2xx` counts, and the third failed run halts the
  handler.
- **Without its credential a call is not sent.** When the variable of `auth`, or a `${ENV_NAME}` in `base-url`, is unset or empty, the
  call fails before any attempt, like every failed call. An app somebody starts without settings sends nothing to anybody.
- **A redirect is not followed.** A `3xx` is an answer without `2xx` like a `500`. The address in it gets neither the body
  nor the auth header nor the idempotency key. A provider that moved is a change of `base-url`.
- **What an error says.** `<system>.<capability> <METHOD> <path>: <reason>`, with the path as it stands in the file, its holes
  unfilled. The reason is `HTTP <status>`, or one of `refused`, `timeout`, `dns`, `tls`, `reset` when no answer came, `broken-answer` when an answer was cut off, or
  `<VARIABLE> is not set`. The text of the HTTP client is never in it: it holds the filled URL, and
  errors are shown on `/health` and kept in logs.
- **A handler with several events** has one `from` for all of them, so each event must declare what it names.

**What generates:** a typed function per call, `sendTransactionalTemplate(payload)`, that does the
HTTP request with the auth header from the env var, the retry, and a structured log line. The
handler's `external-call` names the capability; the generator binds the two. **When it runs:** after
the event is stored, never inside the write transaction; a failed call is retried by the handler,
and the failure is logged, never swallowed.

**A capability without a call** is legal: the generator emits a typed stub that throws
"not wired", and the lint warns (W1), so nothing silently does nothing.

**A call that no event handler makes** is legal too, with a warning (W5): the typed function is generated for code of
one's own, and nothing in the app calls it. In its `from`, `event` and `command` stand for whatever that code hands in, so
the names behind them are not checked. A command never makes a call by itself: what a command leads to is an event, and
an event handler reacts to it.

**Constraints of an event handler** decide for which events it runs, as those of a policy do
([0002](0002-feel-rule-expressions.md#constraints-of-a-policy-and-an-event-handler)). A side effect of `type: other` is prose and
is not compiled (W4).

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
| `command`    | `{ boundedContext, aggregate, name }`, or `dynamicConsistencyBoundary` instead of `aggregate` for a bound command (0007 §8): **exactly one** command. The aggregate decides; the route never writes an event                            |
| `answer`     | `{ status: 200, idempotent: true \| false }`. With `idempotent`, a repeated identical call (same path, same raw body) answers `200` without a second event, see below |

**A repeated call.** A provider sends a webhook again when it got no answer in time, sometimes while the first one is still
running. With `idempotent: true`, the SHA-256 of path and raw body is the identity of the call. It is remembered in the read store,
and it is also the causation of the command (`inbound:<fingerprint>`), from which a minted id is derived. So the event store itself
refuses the second write, also when both calls run at once or the app dies between the event and the note. A call that was
refused is not remembered and is judged again.

**What generates:** one HTTP route per entry, served by the same app 1003 describes, that checks
the token, evaluates the payload mapping, dispatches the command, and answers from the `answer`
rule. The command runs through the aggregate like any other: guards (0001), FEEL (0002), and a
boundary (0007) all apply. **The outside never writes an event.**

### 4. Both directions in the console

The catalog listing (1003 §2) gains, per system, its direction and its wired state: which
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
| E7   | A setting has a wrong form: `base-url`, `auth.kind`, a missing `env` or `header`, `method`, `path`, a field `type`, a body on `GET` or `HEAD`, `retry`, `response.log`, `token.kind`, a route path outside `/hooks/<system>/`, an answer `status` outside 200 to 299, `idempotent`. |
| E8   | A value of `body` or `params` has both or neither of `from` and `value`, its FEEL is wrong (0002), its constant is not of its `type`; or a hole of the path has no entry in `params`, or an entry has no hole. |
| E9   | An event handler names an event or an external system that does not exist, or its rule does not tell which of several calls it makes. |
| E10  | A wiring file has a key this document does not know. |

Warnings:

| Code | Rule                                                                                                                                               |
|------|----------------------------------------------------------------------------------------------------------------------------------------------------|
| W1   | A catalog capability has no declared call and no route: it is a stub; the generator emits a throwing stub for it.                                  |
| W2   | An outbound call has no `retry`: one attempt only.                                                                                                 |
| W3   | A route answers `idempotent: false`: a repeated identical call will dispatch the command again (safe only if the command is idempotent by itself). |
| W4   | A side effect has `type: other`: it is prose and is not compiled. |
| W5   | No event handler makes a declared call. |
| W6   | A YAML file in `outbound/` or `inbound/` is not named `<system>.yaml` (such as `psp.draft.yaml`), so it is not read. |

## What the generator compiles it to

```
// generated (pseudocode), inbound route receive-payment-settled
route("POST /hooks/psp/payment-settled", (request):
    if not hmacOk(request.header("X-Signature"), request.body, env.PSP_WEBHOOK_SECRET):
        return 401
    key = sha256(request.path + "\n" + request.rawBody)      // idempotent: true
    if readStore.knows(key): return 200
    data = feelContext(route.payload, request.body)          // 0005, then the value words of 0002
    try:
        dispatch(command("billing/payment/settle-payment", data), causation: "inbound:" + key)
        readStore.remember(key)
        return 200                                          // a repeat found its own event and wrote nothing
    catch InvariantRefused:
        return 409

// generated (pseudocode), outbound call create-charge, called by the handler after the commit
const createCharge = async (payload):
    for attempt in 1..retry.times:
        answer = http(fetch(base-url + "/charges", {
            method: "POST",
            headers: { Authorization: "Bearer " + env.PSP_API_KEY },
            redirect: never, body: mapFields(payload, call.body) }))
        if answer.ok: return log("psp.create-charge", answer.status)
        sleep(retry.backoff * attempt)
    log("psp.create-charge failed", attempts)
```

## How it composes

- **0005.** The inbound `payload` is a 0005 FEEL context over the request body; the outbound
  `body.from` expressions are 0002 FEEL over `event`, exactly as a reaction's
  mapping.
- **0001/0002/0007.** An inbound call becomes one command, so the state machine, the guards and
  any boundary apply unchanged. A forged or repeated webhook stops where a hand-typed form post
  would.
- **1003.** The catalog listing carries the direction and the wired state of every system.
- **0006.** The "after the commit, never inside the transaction" rule is 0006 §5's, stated for
  reactions there and applied to side effects here.
- **1002 §16.** A run that fails is tried again, counted, and halts the handler after 3, so a call is not lost silently.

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

Implemented in all seven generators (see the repository [README](../README.md)), on both event stores, with all
codes. The scenario [`conformance/scenarios/external-systems.yaml`](../conformance/scenarios/external-systems.yaml) runs the
example against golden answers that were checked by hand against this text. Readings that came out of the build, now
normative:

- **Retry.** A call makes `retry.times` attempts, one when `retry` is absent (W2). Independently,
  the handler runs a failed side effect one more round, so a call without `retry` is tried twice
  in all. The scenario's `attempts: 2` for `postbox` pins this.
- **A failed outbound effect** (2026-11-30): what follows a run that fails, retry, count, halt
  after 3, `/health` and the `ops` repair, is governed by [1002](1002-runtime-contract.md)
  §16, not by logging alone; one such run is one attempt there.
- **HMAC.** The token is the lowercase hex HMAC-SHA256 of the raw request body, in the header the
  route names; a `sha256=` prefix is accepted.
- **Base URL.** `<SYSTEM>_BASE_URL` (upper case, `-` as `_`) overrides a literal `base-url`, so a
  test or a mock can stand in for the provider.
- **Which call a side effect runs.** The system's only call; with several, the call whose name the
  handler's rule text spells out; otherwise generation fails.
- **A route's errors** use the app's normal error answers (1003), so a webhook stops exactly where
  the same command sent by a form would.
- `settle-payment` in the example is a `create`: the webhook is the first word about a payment.

- **Two systems with a capability of the same name** get functions with the system in their names.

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
- [0005](0005-reaction-payload-mapping.md), [1003](1003-domain-console-contract.md),
  [0006](0006-process-manager-semantics.md)
- Stripe webhook signatures: https://docs.stripe.com/webhooks
