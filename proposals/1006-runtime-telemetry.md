# Runtime Proposal 1006: Runtime Telemetry

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *generator proposal*: what a generated app must emit as traces, metrics and
  logs, in OpenTelemetry shape, uniformly across the family. **No model change, no schema
  change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** every module of 1001 that handles a request, dispatches a command, feeds a read
  model or performs an outbound effect; the emitted signals are a generator output, like the
  OpenAPI document of 1004
- **Related:** 1001 (the modules whose work is traced), 1002 (the failure states the signals
  must expose), 1003 (the dev surface this is the production counterpart of), 0010/0014/0018
  (outbound effects get their own spans and metrics)

> This document is a generator proposal. It describes the family's apps, not the ESDM model:
> the 1xxx range, never mixed with the 0xxx model extensions.

## Summary

**MEASURED (blueprint 0.5):** every generated app already emits a small fixed set over OTLP
when `OTEL_EXPORTER_OTLP_ENDPOINT` is set (blueprint section 10): the HTTP span, the
`router.route` span of each command, the event store's append span, and the router and store
counters. Those names stay; this proposal adds what they lack (the work after the append, the
outbound calls, the halts, the security counters, the logs).

Beyond that, a generated app's outside view is logs and the 1003 dev routes: enough for the console,
not for an operator with a Grafana dashboard or a page at 03:00. **MEASURED:** every product
that runs generated apps answers "is it slow, is it stuck, where did this request die" by
ssh-ing in and reading the logs. The five generators would each invent their own answer; the
family holds one cut instead (1001's own discipline, and its stated prior art: OpenTelemetry's
one-API, per-language-bindings model).

This proposal fixes what every generated app emits, not how:

1. **One trace per command.** The HTTP span and the `router.route` span of section 10 stay the
   command's spans. Every guard, boundary and state-machine refusal shows on them (status and
   the error code), not as a separate span.
2. **The whole dispatch tree is connected.** Each event a subscription handles (a read model, a
   policy, a process manager, an event handler, a webhook fan-out) opens a `subscription.handle`
   span whose parent is the trace context stored with the event (`traceparent`, which the event
   store already keeps), and each outbound attempt (0010, 0015) opens a CLIENT span. A customer
   complaint ("order 42 never shipped") becomes one search: find the trace, see every step.
3. **A fixed metric set beside section 10**, named once for the family:

| Metric                                          | Type           | Labels                                         |
|-------------------------------------------------|----------------|------------------------------------------------|
| `esdm_subscription_lag`                         | gauge          | subscription                                   |
| `esdm_halted`                                   | gauge          | kind (`subscription`, `process`, `webhook`)    |
| `esdm_outbound_total`                           | counter        | system, capability, outcome (`sent`, `failed`) |
| `esdm_webhook_deliveries_total`                 | counter        | outcome (`delivered`, `failed`, `halted`)      |
| `esdm_webhook_pending`                          | gauge          | none                                           |
| `esdm_streams_open`, `esdm_stream_events_total` | up-down counter, counter | none                                 |

   Commands are counted by `router_messages_routed_total` and timed by
   `router_routing_duration_seconds` of section 10; no second command counter.

4. **Logs are structured and join the trace.** Every line the app already writes (1001 names
   the levels and the messages: halt lines, skip lines, configuration errors) keeps its words,
   gains the trace id and the operator names of 1001 (subscription id, command name, event id),
   and ships as JSON.
5. **The export is config, not code.** The app reads `OTEL_EXPORTER_OTLP_ENDPOINT` and friends
   (the standard OpenTelemetry environment variables), and each generator binds its language's
   own OTel SDK. With no endpoint configured, the app runs exactly as today: signals are
   internal, logs stay the only output.
6. **The names are the spec, the SDKs are the code.** The proposal pins names, labels and
   semantics; it ships no library and writes no tracing code into hand-written seams: the
   signals come from the generated side only.
7. **A generator option.** An app generated with `telemetry: signals` emits all of this; without
   the option an app emits exactly the set of blueprint section 10, so an existing model
   generates the same app as before.

## The idea in one example

A customer places an order; the inventory is short; a policy reacts; the read model follows:

```
trace 9f2c (trace id, carried everywhere below)
└─ HTTP POST /ordering/place-order               status 200, 14 ms
   └─ router.route place-order
      └─ eventsourcingdb.writeEvents
         ├─ subscription.handle short-stock      esdm.outcome=handled (a policy)
         │  └─ router.route backorder
         │     └─ eventsourcingdb.writeEvents
         │        └─ subscription.handle orders  esdm.outcome=handled (the read model)
         └─ subscription.handle orders           esdm.outcome=handled
metrics: router_messages_routed_total{message_type="place-order",...} +1
```

An operator asks "what happened to order 42", gets the trace in one search, and sees the refusal
attribute, the reaction, the backorder command and the read model catch-up in one picture.

## Motivation

### The console shows the domain; nothing shows the machine

1003 answers "what does this app do". Nothing generated answers "is it healthy": the halts of
1002 §3 are visible in `/health` as a list, but no timeline, no rates, no answer to "when did
this start". Every product builds that by hand or goes without.

### Five generators would mean five dialects

The family's rule since 1001: fix the cut once, let each language bind. Telemetry is the
clearest case yet, because OpenTelemetry already made the same cut for the whole industry.

### The event store is already traceable material

Every event already carries a causation chain (the model mints it, 1001 names it). Wiring spans
onto that chain costs nothing new in the model; it only reads what is already there.

## Why a generator proposal, not a model extension

A model annotation like "trace this command" would put a deployment concern into the domain,
the one thing every accepted 0xxx proposal has avoided: the model describes what happened, the
runtime describes how it ran. Telemetry is uniform or worthless: a trace that stops at the
first un-annotated command answers nothing. So the emission is a property of the generated app
(switched on as a whole by the generator option, never per command), specified here beside 1001
and 1002.

## Specification

### 1. Spans

The spans of blueprint section 10 (`HTTP <METHOD> <path>`, `router.route`,
`<store>.writeEvents`) stay as they are. New beside them:

| Span name                        | Kind     | One per                                   | Fixed attributes                                                                                                                                |
|----------------------------------|----------|-------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| `subscription.handle`            | CONSUMER | event a subscription hands to its handler | `messaging.system` = `esdm`, `esdm.subscription`, `esdm.event.type`, `esdm.event.id`, `esdm.outcome` (`handled`, `skipped`, `failed`, `halted`) |
| `outbound <system>.<capability>` | CLIENT   | attempt of a 0010 call                    | `http.request.method`, `server.address` (host only), `http.response.status_code`, `esdm.attempt`, `esdm.outcome` (`sent`, `failed`)             |
| `webhook.deliver`                | CLIENT   | attempt of a 0015 delivery                | the same, plus `esdm.delivery.id`                                                                                                               |
| `reaction.send`                  | INTERNAL | command a reaction sends                  | `esdm.reaction`, `esdm.command.type`, `esdm.causation`                                                                                          |

The HTTP span of a 0016 stream lasts as long as the connection and carries `esdm.stream.sent` (the
event and item messages written, not `retry`, keep-alives or control messages) and
`esdm.stream.end` (`client`, `token`, `shutdown`, `slow`). No span holds a path with values, a query, a body, a header value or a
credential.

### 2. Traces and the causation chain

The append stores the active trace context with each event (`traceparent`, `tracestate`: a
CloudEvents attribute on EventSourcingDB, a column on PostgreSQL), which the generators already
do. The worker opens each `subscription.handle` span as a child of that context, and a command a
reaction sends runs inside it, in a `reaction.send` span whose child is the command's
`router.route` span, so its events carry the same trace on. A `webhook.deliver` span has no parent:
the delivery row keeps no trace context. Across processes (api,
worker) the context travels in the event, so a worker's span joins the api's trace without a new
wire format.

### 3. Metrics and their guarantees

The table in the Summary. `esdm_subscription_lag` is the store head minus the subscription's
saved position, read at export. `esdm_halted` counts what `/health` lists as halted, so the gauge
and the health answer cannot disagree. The gauges are read by the worker role at each export.
`esdm_streams_open` is counted per process, so the open streams are the sum over the instances.
`esdm_webhook_deliveries_total` counts each attempt once: `halted` for the failed attempt that
halts the subscription, `failed` for every other failed one. `esdm_access_refused_total` counts each
`403` once, with `code` the `details.errorCode` the answer carries and `door` the door it names. No label value holds a subject, a tenant, a name, an
address, a token, a URL, a record id or a subscription id: label values come from closed sets
and model names only.

### 4. Logs

Every existing log line (halt, skip, retry, configuration error: 1001 fixes their words and
levels) ships as one JSON object per line with `time`, `level`, `message`, and `trace_id`,
`span_id`, `event_id`, `command`, `subscription` where they exist. No line's words change, so a
search for a line's words keeps working.

### 5. The export seam

The generated app reads only the standard `OTEL_*` environment variables
(`OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SERVICE_NAME`, `OTEL_METRIC_EXPORT_INTERVAL`,
`OTEL_BSP_SCHEDULE_DELAY`) and emits OTLP over HTTP. No collector, no backend, no sampling policy
ships or is prescribed: the operator's stack receives what it receives from any OTel source.
With no endpoint set, nothing is exported.

### 6. Security signals

The security review found that failed sign-ins and refusals are logged but never counted, so
nothing alerts. An app generated with `telemetry: signals` adds these metrics, under the same
export rules (section 5); a metric whose part the app does not have is not created:

| Metric                       | Type    | Labels                                                                                           | Counts                                                  |
|------------------------------|---------|--------------------------------------------------------------------------------------------------|---------------------------------------------------------|
| `esdm_sign_in_total`         | counter | `outcome` (`ok`, `failed`, `slowed`, `factor_required`)                                          | each sign-in try (0004 section 10)                      |
| `esdm_sign_in_wait_total`    | counter | `key` (`name`, `address`)                                                                        | each time a key starts a wait (R15-23)                  |
| `esdm_refresh_reuse_total`   | counter | none                                                                                             | each reused refresh token, which ends a family (R15-25) |
| `esdm_token_refused_total`   | counter | `reason` (`invalid`, `missing`, `locked`, `ended`)                                               | each `401` of the token check                           |
| `esdm_access_refused_total`  | counter | `door`, `code` (`ACCESS_DENIED`, `ACTING_AS_REFUSED`, ...)                                       | each `403`                                              |
| `esdm_rate_limited_total`    | counter | `door`, `code` (`RATE_LIMITED`, `TOO_MANY_ATTEMPTS`, `PERSONAL_WRITE_LIMIT`, `TOO_MANY_STREAMS`) | each `429`                                              |
| `esdm_mail_suppressed_total` | counter | `purpose` (`confirm`, `reset`)                                                                   | each mail the limit held back (R15-72)                  |
| `esdm_hash_busy_total`       | counter | none                                                                                             | each `503 BUSY` of the hashing cap (R15-73)             |
| `esdm_challenge_total`       | counter | `door`, `outcome` (`passed`, `required`, `failed`)                                               | the proof of work of the 1002 amendment, when on        |
| `esdm_upload_infected_total` | counter | `field`                                                                                          | the scan of the 0012 amendment, when on                 |

- No label holds a name, an address, a subject or a token. A key's kind is a label; the key itself
  never is (the 1002 amendment logs the same way).
- The log line of each refusal keeps its words and level; the metric is additive.

**Alert rules.** The generator writes `alerts/security.yaml` beside the app, in the Prometheus rule
format, as a starting point the operator tunes. The format has no variables, so each threshold is
written as a number from the family constants (ALERT_SIGN_IN_FAILED_PER_5M 50, ALERT_429_PER_5M
200, ALERT_CHALLENGE_FAILED_PER_5M 100) and the operator edits the copy. The file holds one group
`<domain>-security` with a rule for each alert whose metric the app has; an app with none gets
`rules: []`.

| Alert                   | Fires when                                                                   |
|-------------------------|------------------------------------------------------------------------------|
| `SignInFailuresHigh`    | `failed` sign-ins over ALERT_SIGN_IN_FAILED_PER_5M in 5 minutes              |
| `SignInLockouts`        | any `address` wait started in 15 minutes (a source guessing over many names) |
| `RefreshTokenReuse`     | any refresh reuse in 15 minutes (a stolen refresh token is likely)           |
| `RateLimitedHigh`       | 429 answers over ALERT_429_PER_5M in 5 minutes, per door                     |
| `ChallengeFailuresHigh` | failed challenges over ALERT_CHALLENGE_FAILED_PER_5M in 5 minutes            |
| `HashingBusy`           | any `503 BUSY` in 5 minutes (a register or sign-in flood)                    |
| `UploadInfected`        | any infected upload                                                          |

### 7. Conformance

The C4 scenario `telemetry` runs with `OTEL_EXPORTER_OTLP_ENDPOINT` pointed at a collector the
runner brings up, reads what the collector received, and asserts: one joined trace from the door
through a policy's command to the read model, and the metric series with their label sets. The sign-in scenario adds: a failed sign-in, a slowed one and a reused
refresh token each raise their counter by one, and no series holds a name or an address. Byte-level OTLP is not goldened (each SDK serializes differently, the
1004 rule for OpenAPI cosmetics applied here: compare semantically).

## Validation

Errors, in a generator's emission (never the model):

| Code | Rule                                                                                                                |
|------|---------------------------------------------------------------------------------------------------------------------|
| E1   | A module of 1001 that opens no span (a coverage list per generator, checked in the module-map conformance of 1001). |

Warnings:

| Code | Rule                                                                                                                            |
|------|---------------------------------------------------------------------------------------------------------------------------------|
| W1   | A generator's OTel dependency pinned at a version older than the family's agreed floor (a compatibility reminder, not a break). |

## What the generator compiles it to

```
// per language, the language's own OTel SDK behind the names of section 1
const parent = propagation.extract(context.active(), { traceparent: event.traceparent })
const span = tracer.startSpan("subscription.handle", { kind: CONSUMER,
    attributes: { "esdm.subscription": id, "esdm.event.type": event.type } }, parent)
try:
    outcome = await handle(event)            // M8, unchanged; a reaction's command runs inside
    span.setAttribute("esdm.outcome", outcome)
finally:
    span.end()
```

## How it composes

- **1001.** Every span opens inside a named module function, so the span names are as stable as
  the module map.
- **1002.** The halt gauge and the lag gauge read the same states `/health` shows; no second
  truth about failure.
- **1003.** The dev surface stays the human door; this is the machine door. Neither changes the
  other.
- **0010/0014/0015.** Every outbound attempt is a CLIENT span, attempts counted, so a halting
  webhook and a halting mail call look the same.
- **0016.** A stream is one long HTTP span with its message count.
- **0013.** A scheduled dispatch opens the same `router.route` span, so nightly jobs appear in
  the same dashboards as customer commands.

## Backwards compatibility

Without the generator option `telemetry: signals` a model generates the same app as before,
byte for byte, with the spans and metrics of blueprint section 10. With the option and no
`OTEL_*` variables set, nothing is exported and only the log lines change their form (JSON). No
route, no store shape, no module signature changes.

## Out of scope

- **Sampling policies, tail-based sampling:** the operator's collector decides.
- **Profiling, continuous profiling:** not an OTLP-golden surface yet, and not a family cut.
- **Console UI:** the esdm-vue-reader console stays a 1003 consumer; a telemetry dashboard is
  Grafana's job, not the console's.
- **A telemetry annotation in the model.** Rejected in *Why a generator proposal*: uniform or
  worthless.

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6) behind the generator option `telemetry:
signals`, on both event stores; the other generators stay at blueprint 0.3 for now (see the
repository [README](../README.md)). The rules are R17-78 to R17-89 of the
[blueprint](../blueprint/BLUEPRINT.md). The example is
[`examples/1006-runtime-telemetry/`](../examples/1006-runtime-telemetry/), and the C4 scenario
[`telemetry.yaml`](../conformance/scenarios/telemetry.yaml) runs it on both targets against an
OpenTelemetry collector the runner brings up.

## Prior art

- **OWASP Logging Cheat Sheet** and **OWASP ASVS chapter 7**: log and count authentication
  failures and access refusals, never with secrets.
- **Prometheus alerting rules**: the format of `alerts/security.yaml`.
- **OpenTelemetry:** one API specification, per-language SDK bindings: the model 1001 already
  cites for its own interface cut. This proposal is that pattern applied to signals.
- **Semantic conventions for messaging and RPC:** OTel's own attribute naming discipline, which
  `esdm_*` metrics follow as a domain-specific extension of.
- **Grafana, Prometheus, Tempo, Loki (the LGTM set):** the receiving stack; nothing here
  prescribes it beyond OTLP.

## References

- OpenTelemetry: https://opentelemetry.io/docs/
- OTLP export: https://opentelemetry.io/docs/specs/otlp/
- [1001](1001-runtime-module-map.md), [1002](1002-runtime-contract.md),
  [1003](1003-domain-console-contract.md), [1004](1004-client-contract.md)
