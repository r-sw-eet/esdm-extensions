# ESDM Extension Proposal 0015: Outbound Webhooks

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *convention* over the core `event-handler` and 0010's outbound machinery: the
  app delivers domain events to customer URLs after the commit. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the app's runtime (a delivery module beside the read model feeder), a small
  registration API on the 1003 surface; the model gains one optional annotation
- **Related:** 0010 (the in/out discipline this follows), 1003 (the route surface and error
  shape), 0006 (the after-the-commit rule), 0014 (the same "after the commit" send, for mail),
  1002 (halts, retries, the repair CLI), 1004 (delivery routes appear in the OpenAPI document)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

0010 covers the systems *the product* talks to: a payment provider calls in, a mail provider
sends out. **MEASURED:** no proposal covers the systems *the customers* bring: "call my URL when
the order ships". 1004 names exactly this door as future work (its out-of-scope list: async
APIs, CloudEvents subscriptions). Today every product that offers webhooks hand-writes the
register-check-retry loop, and the 1003 discipline (the model describes, the app serves) has
nothing to describe.

This proposal adds outbound event delivery to the generated app:

1. **A subscription is registered at runtime, not in the model**: `POST /webhooks` with a URL
   and the event types wanted. The app answers with a subscription id and, unless the customer
   brought one, a secret it minted, shown once. Registration is data (a table), not wiring, and
   belongs to the caller's tenant.
2. **The model names the deliverable events**: `esdm-extensions.io/delivers: true` on an event
   document (or a list of event names on the domain document). Only a named event is ever sent
   out; a model without the annotation registers nothing and serves no routes.
3. **Delivery follows 0010's outbound rule**: after the event is stored, never inside the write
   transaction. Each event goes to each matching subscription as one signed POST.
4. **The envelope is CloudEvents 1.0**, the format the event store already speaks: `id` (the
   event id), `type` (the event name), `source` (the domain), `data` (the event payload), plus
   `time` and `subject` (the aggregate id) where the store has them.
5. **The signature is 0010's**: lowercase hex HMAC-SHA256 of the raw body with the
   subscription's secret, in the header the registration names (default `X-Signature`), so a
   customer verifies exactly the way 0010's inbound routes do, and an app of the family takes
   another one's webhooks with its own 0010 inbound route.
6. **Failure follows 1002**: retries with backoff, a per-subscription queue in store order, a
   halt after the configured attempts, a `/health` line and the `ops` repair verbs. A dead
   customer URL can never lose the domain event and never holds up another subscription.

## The idea in one example

The model marks one event deliverable:

```yaml
kind: event
name: order-shipped
# ...
metadata:
  annotations:
    esdm-extensions.io/delivers: "true"
```

A customer registers:

```
POST /webhooks
{ "url": "https://shop.example/hooks", "types": ["ordering.order.order-shipped"] }

200 { "id": "...", "secret": "<shown once>", ... }
```

and the app posts, after the commit:

```
POST https://shop.example/hooks
X-Signature: <hmac-sha256 of the body, key from the subscription's stored secret>
Content-Type: application/cloudevents+json

{ "specversion": "1.0", "id": "<event id>", "source": "https://esdm-extensions.io/ordering",
  "type": "ordering.order.order-shipped", "subject": "order-42", "time": "<stored>",
  "datacontenttype": "application/json",
  "data": { "orderId": "order-42", "shippedAt": "..." } }
```

## Motivation

### Every B2B product owes its customers this door

A permit office's customers want their systems told when a permit moves; a marketplace tells
sellers when an order moves. The question each customer asks is the same, and today each product answers it
with hand-written, unreviewed delivery code around the event store.

### The hard parts are already specified

The signature, the after-the-commit rule, the retry and halt discipline, the outbox pattern:
0010, 0006 and 1002 carry them all. This proposal assembles the known parts behind one
registration API; it invents no new mechanism.

### CloudEvents is the borrowed envelope

The event store speaks CloudEvents; the ecosystem of receivers, relays and SDKs speaks
CloudEvents. Borrowing the envelope means a customer needs no knowledge of ESDM to consume.

## Why a convention

The model says *which events may leave*; the runtime does *how they leave*; the customer says
*where*. That is the same three-way cut as 0010 (catalog, wiring, provider), with the customer's
URL in the place of the wiring file, registered as data because it changes without a deploy.

## Specification

### 1. The model annotation

| Annotation                                              | Rule                                                                                                                       |
|---------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------|
| `esdm-extensions.io/delivers: "true"`                   | on an `event` document: this event may be delivered. Without it, the event never leaves                                    |
| `esdm-extensions.io/delivers: <aggregate>.<event>, ...` | on the domain document: the same, as a list (event names alone may repeat across aggregates); an entry `notification.<name>` names a notification of 0020, which a subscription may then list like an event |
| `esdm-extensions.io/webhook-actors: <actors>`           | on the domain document: who registers webhooks (0004 actor list, never `anonymous`). Without it there are no webhook doors |

A delivered event is named by its stored type, `<domain>.<aggregate>.<event>`, in the
registration and in the envelope. The envelope's `data` holds only the `none` fields: a
`personal` or `secret` field (0003) and a custom field never leave, since a customer's
receiver is out of reach of `forget`. When the event type has a version of 2 or more (0018), the
envelope carries the extension attribute `dataversion` (a number) after `datacontenttype`, and
`data` is the current shape.

### 2. The registration routes

Served on the app's normal surface, gated by the domain's `webhook-actors` (0004 rules, door
name `webhooks`). A subscription belongs to the caller's tenant; each door sees only that tenant's
subscriptions, and a foreign id answers like an unknown one (403).

| Route                        | Rule                                                                                                                                                                                                                                  |
|------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `POST /webhooks`             | body `{ url, types, secret?, secretEnv?, signatureHeader?, attempts? }`; `types` must name only deliverable events (E1). Answers 200 `{ id, url, types, signatureHeader, attempts, createdAt }`, plus `secret` when the app minted it |
| `GET /webhooks`              | the subscriptions with their state: `{ id, url, types, signatureHeader, attempts, state, position, lastError, since, createdAt }`                                                                                                     |
| `DELETE /webhooks/{id}`      | removes the subscription and its pending deliveries                                                                                                                                                                                   |
| `POST /webhooks/{id}/resume` | clears a halt, the customer's form of `ops retry`                                                                                                                                                                                     |

**The secret.** Without `secret` and `secretEnv` the app mints 32 random bytes and answers them
once. `secret` (32 to 256 characters) is for a receiver that needs a known value. `secretEnv`
names a variable for subscriptions the product registers itself; it must start with
`WEBHOOK_SECRET_`, so no registration can point the HMAC at another credential. Both at once is
E2. A secret is stored encrypted (0003), never logged, never answered again.

**The URL.** `https` only, no user info, no fragment. A customer URL is a request the app makes
for a stranger, so it may not reach the app's own network: a host that is a private, loopback or
link-local address (or `localhost`) is refused at the door, and every address a name resolves to
is checked again before each send. A receiver inside the deployment is named in
`WEBHOOK_PRIVATE_HOSTS`, the only hosts that may also use plain `http`.

### 3. What the generated app runs

1. **The fan-out.** One subscription of the worker (1002 §7: cursor, halt, `ops`) reads the
   deliverable events and writes one delivery row per matching subscription: its `types` hold
   the event's type and the event's record has the subscription's tenant (the caller tenant of
   the record's first event). A subscription gets only events handled after its registration.
   The row holds the envelope, built once, so every attempt sends the same bytes.
2. **The signed delivery.** The rows of one subscription go out one at a time, in order: a
   signed `POST` with `Idempotency-Key` (the event id) and `Webhook-Attempt`, no redirects, a
   timeout of 10 s. A `2xx` answer delivers the row and moves the subscription's `position`.
   Every other outcome fails the attempt, a 429, a 503 and no answer included: a customer's
   receiver gets no endless silent retry. The next attempt waits 10 s, 1 min, 5 min, 30 min,
   2 h, then 2 h each, on the app's clock.
3. **The halt.** After the subscription's `attempts` (default 6) the subscription halts: listed
   in `/health` under `webhooks.halted` (the app's own status stays ok), cleared by `ops retry
   webhook:<id>` or the resume door; `ops skip webhook:<id> <delivery id>` drops the head row. Later
   rows wait, so nothing is lost; other subscriptions go on. A subscription that stays halted for
   30 days (WEBHOOK_HALT_RETAIN_MS) on the app's clock is `disabled`: its rows are removed, a
   critical log line names it, and nothing is written for it any more, so a receiver that stays
   down cannot grow the queue without end. `/health` lists it under `webhooks.disabled`; the
   resume door starts it again at the store's newest event, with no old row.
4. **At least once.** A crash between the answer and the removal of the row sends it again,
   with the same event `id`, key and signature. A customer that must not see a repeat dedupes
   by the envelope `id`, the same key 0010's inbound `idempotent` rule uses on the way in.

Steps 2 to 4 are a unit of their own, **the signed delivery**: a queue of rows `{delivery id,
body, content type}` per subscription, with signature, order, retry and halt. The fan-out of step
1 is one sender. Another proposal can be a second sender with its own rows and body, and gets the
same rules (the webhook channel of 0020 sends a finished notification this way).

### 4. What the console and contract show

- **1003:** the catalog lists the deliverable events with the fields their envelope carries,
  and the dev routes gain `/_dev/webhooks`: every subscription with its tenant, state, position
  and pending rows, never a secret.
- **1004:** the four doors appear in the OpenAPI document with their actor security scheme and
  error responses, as any other route, and the OpenAPI 3.1 `webhooks` object describes one
  `POST` per deliverable type, so a customer generates its receiver from the document.

### 5. Conformance

The C4 scenario brings up a mock receiver container (as it does for 0010's outbound calls): a
subscription is registered, an event lands, the receiver answers 200 and the golden records
exactly one delivery with the right signature and envelope; the receiver then answers 500
twice and 200 once, and the golden records three attempts and no duplicate envelope; a
receiver that always fails exhausts the attempts and the subscription appears halted, and
`ops retry webhook:<id>` resumes it. No real customer URL is ever contacted.

## Validation

Errors, raised by a generator's lint:

| Code | Rule                                                                                                                                                        |
|------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | A subscription's `types` (checked at registration time, answering 400) or a `delivers` annotation names an event (or a `notification.<name>`) that does not exist or is not deliverable. |
| E2   | A registration names both `secretEnv` and `secret` (answering 400).                                                                                         |
| E3   | `esdm-extensions.io/delivers` appears on a document that is not an event (or the domain document names a non-event).                                        |
| E4   | A model has deliverable events and neither `webhook-actors` nor 0016's `stream-actors`: nothing could deliver them; `webhook-actors` without an auth file.  |
| E5   | `webhook-actors` is empty, holds `anonymous` or names an unknown actor.                                                                                     |

No warnings: a model without `delivers` raises nothing new.

## What the generator compiles it to

```
// generated (pseudocode), one worker beside the read model feeder
for event in feed(from: subscription.position, types: subscription.types):
    envelope = cloudevents(event, source: domain.name)
    body = json(envelope)
    signature = hmacSha256(body, subscription.secret)
    response = post(subscription.url, body,
                    headers: { X-Signature: signature,
                               Content-Type: "application/cloudevents+json" })
    if response.status not in 200..299:
        row.failed(...)               // waits, then retries; halts after `attempts`
    else:
        row.remove(); subscription.position = event.position
```

## How it composes

- **0010.** The same in/out discipline, turned around: there the wiring file names the
  provider; here the customer's registration names the URL. The signature and the
  after-the-commit rule are the same.
- **0006.** "After the event is stored, never inside the transaction" is 0006 §5's rule,
  applied to delivery.
- **0004.** The registration routes are commands like any other, gated by an actor.
- **1002.** The fan-out is an ordinary subscription (cursor, halt, `ops`); the delivery rows
  halt per subscription and are repaired with `ops retry` and `ops skip` on `webhook:<id>`.
- **1004.** Four more routes and the `webhooks` object in the document.
- **0016.** The same deliverable set and the same envelope, sent over a stream.
- **0020.** The webhook channel is a second sender of the signed delivery.
- **1006.** One span per attempt, counters of delivered and failed rows.

## Backwards compatibility

A model with no `delivers` annotation generates exactly today's app: no routes, no worker, no
store collection. The annotation is additive; nothing in the core changes.

## Out of scope

- **Customer filtering beyond event type** ("only my orders"): payload-based filtering is a
  query (0008), not a delivery rule; v1 delivers by type only, and a customer that wants its
  own subset brings a relay.
- **Other transports** (SQS, Kafka, WebSocket streams): the registration shape leaves room;
  each transport would be its own amendment.
- **Registration UI.** The routes are the contract; a console page may come later.
- **Rate limiting per subscription.** The retry block is the whole policy surface, as in 0010.

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-49 to R17-66 and R17-186 (a halted subscription is disabled) of the
[blueprint](../blueprint/BLUEPRINT.md). The example is
[`examples/0015-outbound-webhooks/`](../examples/0015-outbound-webhooks/), and the C4 scenario
[`outbound-webhooks.yaml`](../conformance/scenarios/outbound-webhooks.yaml) runs it on both targets
against an HTTP receiver of the runner. No real customer URL is ever contacted.

## Prior art

- **Stripe, webhook endpoints:** the register-a-URL, signed-POST, retry-with-backoff loop this
  proposal follows; Stripe's signature header is the same HMAC-over-raw-body scheme.
- **CloudEvents 1.0:** the envelope, borrowed as-is.
- **SVIX / Hookdeck:** the managed-webhook products; their feature list marks the line between
  what belongs in a generated app and what stays a service.

## References

- CloudEvents 1.0: https://github.com/cloudevents/spec/blob/v1.0/spec.md
- Stripe webhook signatures: https://docs.stripe.com/webhooks
- [0010](0010-external-systems.md), [1003](1003-domain-console-contract.md),
  [0004](0004-actors-and-access.md), [1004](1004-client-contract.md),
  [1002](1002-runtime-contract.md)
