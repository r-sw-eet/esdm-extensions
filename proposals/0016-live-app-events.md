# ESDM Extension Proposal 0016: Live App Events

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *convention* over 0015's delivery machinery: the app pushes new events to a
  subscribed frontend over one long-lived connection, instead of the frontend polling. **No
  schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the app's runtime (a stream worker beside 0015's delivery worker), the app's
  HTTP surface (one subscription route per connection); the model gains the same `delivers`
  annotation 0015 introduced, on the same events
- **Related:** 0015 (the deliverable set, the envelope, the after-the-commit rule this reuses),
  1003 (the dev event slice this is the app-facing counterpart of), 0008 (the selector
  vocabulary a stream filter borrows), 0004 (the actor check on the stream door), 1004 (the
  stream appears in the OpenAPI document), 1002 (a dropped connection is not a failure)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

**MEASURED:** a generated app's frontends get their data by polling the 0008 queries. The
event stream the console uses (`/_dev/events`, 1003) is dev-only, bounded, and live streaming
is explicitly out of scope there. Every product that wants a live list ("the orders update
themselves") hand-writes a socket, a poll timer, or a BFF relay, and each of the five
generators would wire it differently.

This proposal gives the generated app one push surface:

1. **One route, one protocol: `GET /events/stream`, Server-Sent Events.** SSE, not WebSocket:
   one direction is enough (the frontend already writes through commands), SSE survives proxies
   and reconnects by design, and every browser speaks it with one constructor.
2. **A stream filters like a webhook subscribes** (0015): event types, and an optional record
   (`?subject=order-42`). The client holds its position: the last event id it saw, sent back as
   `Last-Event-ID` on a reconnect, so the stream resumes where it stopped and the app keeps no
   state for a dropped connection.
3. **The envelope is 0015's**: the CloudEvents 1.0 shape, one SSE `data:` line per event, the
   store's event id as the resume token, sent after the commit, in stored order.
4. **The model names the deliverable events, the same `esdm-extensions.io/delivers` as 0015.**
   One annotation feeds both doors: a customer's webhook and a portal's stream see the same
   allowed set, and an event marked personal by 0003's trinity (when it exists) never leaves
   either door.
5. **The actor rule is 0004's**: the domain names who may listen (`stream-actors`); the
   frontend brings its token in the `Authorization` header, and the app sends only the events
   of the caller's tenant, refined by an optional FEEL rule (`stream-access`). Read-shaped
   filtering stays a query (0008).
6. **Drops are not failures** (1002's cut): a closed connection ends the stream, nothing is
   stored, halted or retried. The client reconnects with `Last-Event-ID`.

## The idea in one example

The model marks one event deliverable (0015's annotation):

```yaml
kind: event
name: order-shipped
# ...
metadata:
  annotations:
    esdm-extensions.io/delivers: "true"
```

The portal opens one stream with the customer's token:

```
GET /events/stream?types=ordering.order.order-shipped,ordering.order.order-placed&subject=order-42
Authorization: Bearer <token>

retry: 3000

id: <event id>
data: {"specversion":"1.0","id":"<event id>","type":"ordering.order.order-placed","subject":"order-42", ...}
```

The list in the browser fills itself; on a lost network the client reconnects,
`Last-Event-ID` names the last seen event, and the stream replays everything missed. The browser
reads the stream with `fetch`, since `EventSource` cannot send an `Authorization` header and a
token in the URL would end in proxy logs; `EventSource` fits a public stream.

## Motivation

### Polling answers the wrong question

A portal that polls every 5 seconds pays 12 requests a minute to learn "nothing changed" most
of the time, and still shows data up to 5 seconds old. The event store already knows the
moment something changed; the app only needs a door that says so.

### The hard parts are 0015's, already specified

The envelope, the tenant scope, the after-the-commit rule, the deliverable-events annotation:
0015 carries them all for webhooks. A stream sends the same envelope over a socket in place of
a POST, so this proposal is small because 0015 paid the cost.

### One protocol for five generators

The family's rule (1001's cut, fixed once, bound per language): one SSE shape, one header
vocabulary, one resume rule, and every target's app speaks the same stream a frontend can
consume without knowing which generator built the app.

## Why a convention

The model says which events may leave; the runtime holds the connections; the frontend says
what it wants to hear. The same three-way cut as 0015, with the connection standing where the
registered URL stands - data that changes without a deploy, which is why a stream is opened
per request, not wired per file.

## Specification

### 1. The route

`GET /events/stream`, served by the app on its normal surface (1003's app, not its dev
routes), when the model has deliverable events or a 0020 `notification` document (whose inbox goes live
through the reserved type `notifications`) and the domain names
`esdm-extensions.io/stream-actors` (an actor list of 0004; `anonymous` makes it public). Door
name `events-stream`: a connection takes one rate limit token. Query parameters:

| Parameter | Rule                                                                                                                                                                    |
|-----------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `types`   | optional, a comma list of deliverable stored types (the set 0015's registration accepts), default all; an unknown or non-deliverable name answers `400`, the 1003 shape |
| `subject` | optional, a record id: the stream carries only events whose envelope `subject` matches                                                                                  |
| `after`   | optional, an event id, the same as the `Last-Event-ID` header (section 3)                                                                                               |

A refused request (token, actors, rate limit, parameters) answers the JSON error, never a
stream. The answer is `text/event-stream`: a `retry: 3000` line first, then one message per
event (`id:` the store's event id, one `data:` line, no `event:` field) and a comment line
`: keep-alive` after 15 seconds without a message. Control messages carry an `event:` name:
`resume-lost` (section 3) and `end` with a reason (`token`, `shutdown`, `slow`). An item of the
reserved type `notifications` (0020) is a message with `event:` and `data:` and no `id:`, so
`Last-Event-ID` always stays a store event id. A parameter given twice, and an empty `subject`, are
`400 INVALID_PARAMETER`.

### 2. The envelope and ordering

Each line is 0015's CloudEvents envelope as JSON. Events arrive in stored order, after the
commit, never inside the write transaction. No batching, no coalescing: what the store
appended is what the stream says.

### 3. Start and resume

Without a resume id a stream starts with the first event stored after it opened. With
`Last-Event-ID` (or `after`) it first replays the matching events stored after that id, then
goes on live. When the id is not a number, lies above the store's head, or more than 1 000
events lie after it, the stream sends `event: resume-lost` first and goes on from the head, so
the client knows to re-read through the queries instead of assuming silence.

### 4. The actor rule

The actors are checked once, at the door. Per event the app sends only:

- events of records of the caller's tenant (the caller tenant of the record's first event); a
  caller without a tenant, anonymous too, sees only records without one;
- when the domain has `esdm-extensions.io/stream-access` (a boolean FEEL rule over `event` and
  `caller`, where `event` is the envelope as sent), events for which it answers `true`;
- deliverable events: a stream never widens the set, whatever the parameters say.

The stream ends when the caller's token expires or is ended early (0011, an account lock): the
app sends `event: end` with the reason `token`, and the client reconnects with a fresh token.

**Limits.** At most 5 open streams per caller (one more is `429 TOO_MANY_STREAMS`) and 1 000
per API process (`503 BUSY`), both with `Retry-After: 3`; one live read of the store per process feeds all its streams; a
connection that does not read its messages is ended with the reason `slow`.

### 5. What the console and contract show

- **1003:** the catalog lists the deliverable event types (already 0015's listing) and the
  stream route with its parameters.
- **1004:** the route appears in the OpenAPI document as one GET with the `text/event-stream`
  response and the two parameters.

### 6. Conformance

The C4 scenario opens a stream against a running app (the runner already drives apps over
HTTP), records the first event after a command lands, drops the connection, replays a
command, reconnects with `Last-Event-ID`, and records that the missed event arrives exactly
once (no duplicate id on the wire). A `types` filter with a non-deliverable name answers
`400`. No real frontend is needed; the runner reads the SSE body as text.

## Validation

Errors, raised by a generator's lint (model side) or answered at the door (request side):

| Code | Rule                                                                                          |
|------|-----------------------------------------------------------------------------------------------|
| E1   | The `types` parameter names an event that does not exist or is not deliverable (door: `400`). |
| E2   | `stream-actors` is empty, names an actor the model does not have (0004 E2's rule, same check) or names an actor without an auth file; `stream-access` is no boolean FEEL rule over `event` and `caller`. |
| E3   | `delivers` on a document that is not an event (0015 E3, shared).                              |
| E4   | A context named `events` has a query named `stream`, the path of the stream door.             |

No warnings: a model without `delivers` raises nothing new.

## What the generator compiles it to

```
// generated (pseudocode), one handler per connection
route("GET /events/stream", (request):
    actor = checkActors(request, streamDoor.actors)          // 0004, once
    types = parseTypes(request.query.types)                   // E1 at the door
    position = request.header("Last-Event-ID") or storeHead()   // replay bound, resume-lost
    connection = sse(request)                                 // text/event-stream
    while connection.open:
        for event in feed(from: position, types: types, subject: request.query.subject)
                      where visible(event, actor):            // tenant, stream-access
            connection.send(id: event.id, data: cloudevents(event))
            position = event.id                               // moved after the write
        connection.comment(keepAlive)                         // every 15 s
    // a drop: nothing stored, nothing halted
```

## How it composes

- **0015.** The same deliverable set, the same envelope, the same after-the-commit rule; the
  stream is 0015's delivery worker with a socket instead of a POST, minus the retry and halt
  rulebook (a drop is not a failure).
- **1003.** `/_dev/events` stays the dev slice; this is the app door. Both read the same
  store; neither changes the other.
- **0008.** The `subject` filter uses the same record id the read model keys on; anything
  row-shaped stays a query.
- **0020.** A notification inbox goes live through the reserved type `notifications`.
- **0004.** The door carries an actor list; the check runs once per connection.
- **1004.** One route in the document, parameters and media type included.
- **1002.** A dropped connection is not a failure: nothing retries, nothing halts; the client
  holds its position.
- **1006.** One span per connection, duration and sent-count; the feed span names the stream
  like it names a read model.

## Backwards compatibility

A model with no `delivers` annotation and no `notification` document serves no stream route (the door exists only when
something can flow through it). Nothing in the core changes; no existing route changes.

## Out of scope

- **WebSocket, bidirectional streams**: writes stay commands; SSE is the read door. A
  WebSocket bridge can be a later amendment if a product needs one protocol for both.
- **Payload filtering** ("only events where amount > 100"): a selector over payload fields is
  0008's grammar; if a real product needs it in the stream, it is an amendment with a FEEL
  filter, not v1.
- **Read-model deltas** (push the changed rows, not the events): the stream carries domain
  events; a delta surface would double the read model's job. The frontend projects, or a
  later proposal does it app-side.
- **A stream across tenants** for staff without a tenant: needs an actor rule of its own.

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-67 to R17-77 of the [blueprint](../blueprint/BLUEPRINT.md). The example is
[`examples/0016-live-app-events/`](../examples/0016-live-app-events/), and the C4 scenario
[`live-events.yaml`](../conformance/scenarios/live-events.yaml) runs it on both targets with the
runner's stream client.

## Prior art

- **Server-Sent Events (SSE), the WHATWG HTML spec:** the reconnect and `Last-Event-ID`
  resume semantics this proposal leans on, borrowed as-is.
- **CloudEvents 1.0:** the envelope, shared with 0015 and the store.
- **Mercure**: the same idea (a hub that pushes to subscriptions), over SSE;
  the differences here: no external hub, the model owns the deliverable set, and the cursor is
  the store's own id.

## References

- SSE in the HTML spec: https://html.spec.whatwg.org/multipage/server-sent-events.html
- CloudEvents 1.0: https://github.com/cloudevents/spec/blob/v1.0/spec.md
- [0015](0015-outbound-webhooks.md), [1003](1003-domain-console-contract.md),
  [0008](0008-query-parameters.md), [0004](0004-actors-and-access.md),
  [1004](1004-client-contract.md), [1002](1002-runtime-contract.md),
  [1006](1006-runtime-telemetry.md)
