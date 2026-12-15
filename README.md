# ESDM Extensions

**Write business rules into an ESDM model, precisely enough to generate a running application from it.**

[ESDM](https://www.esdm.io/) (Event-Sourced Domain Modeling) describes an event-sourced domain in
YAML: its aggregates, commands, events and read models. The rules of that domain, such as "a quote
can only be accepted before it expires", are written as plain sentences. People can read them, but
tools cannot enforce them.

This repository specifies how to write those rules in a form that tools can check and compile. The
ESDM core schema stays unchanged. Seven open-source code generators implement the specification.

> This is an independent project. ESDM is created by [the native web](https://www.thenativeweb.io/),
> which is not affiliated with this repository. The proposals are not part of official ESDM.

## Example

In plain ESDM, the rule is a sentence:

```yaml
invariants:
  - name: accept-only-valid-quotes
    rule: A quote can only be accepted after it was sent and before it expires.
```

With the extensions, it is an entry in the quote's state machine:

```yaml
admits:
  - { command: accept-quote, from: [sent], when: 'validUntil >= today()' }
```

A generator turns this line into a check in the application. If the quote was not sent or has
expired, the application rejects the command with `409 Conflict`.

The full file is [quote.statemachine.yaml](examples/0002-feel/quote.statemachine.yaml).

## How it fits together

```mermaid
flowchart LR
    ESDM[ESDM model<br/>+ extensions] --> GEN[Code generator]
    GEN --> APP[Running application]
    APP -->|1003| CONSOLE[Domain console]
```

You write the model in YAML. Each generator produces an application for its own language and
framework. One console works with all of them.

## Proposals

### Model extensions

Proposals from 0001 upwards extend the model. A missing number belongs to a draft that is not built yet.

| Proposal                                                                                                | What it adds                                                                                                               | Status                        |
|---------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------|-------------------------------|
| [0001 Aggregate State Machine](proposals/0001-aggregate-state-machine.md)                               | Which commands are allowed in which state                                                                                  | Implemented                   |
| [0002 FEEL Rule Expressions](proposals/0002-feel-rule-expressions.md)                                   | Conditions on data and time, in a subset of the DMN expression language; flags that switch a reaction or a door            | Implemented; flags in nimbus  |
| [0003 Data Classes](proposals/0003-data-classes.md)                                                     | Personal and secret data apart from the event store, so a person can be forgotten; custom fields; a key ring; an audit log | Implemented in nimbus         |
| [0004 Actors and Access](proposals/0004-actors-and-access.md)                                           | Who may run a command or read a query, rows per tenant, custom roles, the app's own sign-in; a second factor and passkeys  | Implemented in nimbus         |
| [0005 Reaction Payload Mapping](proposals/0005-reaction-payload-mapping.md)                             | Which data a policy passes on to the command it triggers                                                                   | Implemented                   |
| [0006 Process Manager Semantics](proposals/0006-process-manager-semantics.md)                           | Long-running processes with state and timers                                                                               | Implemented                   |
| [0007 Dynamic Consistency Boundary Semantics](proposals/0007-dynamic-consistency-boundary-semantics.md) | Rules across many records, such as one account per email address                                                           | Implemented                   |
| [0008 Query Parameters](proposals/0008-query-parameters.md)                                             | Filters, sorting and paging for queries; a whole list as a CSV, JSON or PDF file                                           | Implemented; export in nimbus |
| [0009 Search Index](proposals/0009-search-index.md)                                                     | Full-text search, facet counts and distance search                                                                         | Implemented                   |
| [0010 External Systems](proposals/0010-external-systems.md)                                             | Incoming webhooks and outgoing calls to other systems                                                                      | Implemented                   |
| [0011 OIDC Verification](proposals/0011-oidc-verification.md)                                           | Token keys from an OpenID Connect issuer; ending tokens early; sign-in from a host platform such as a team chat            | Implemented in nimbus         |
| [0012 Uploads](proposals/0012-uploads.md)                                                               | File and image fields, stored beside the event; safe downloads and a virus scan                                            | Implemented in nimbus         |
| [0013 Recurring Jobs](proposals/0013-recurring-jobs.md)                                                 | Commands that run on a schedule, once or once per row of a query                                                           | Implemented in nimbus         |
| [0014 Mail Content](proposals/0014-mail-content.md)                                                     | The subject and text of a mail per language, beside the model                                                              | Implemented in nimbus         |
| [0015 Outbound Webhooks](proposals/0015-outbound-webhooks.md)                                           | Signed deliveries of events to systems that register for them                                                              | Implemented in nimbus         |
| [0016 Live App Events](proposals/0016-live-app-events.md)                                               | A live stream of events to the browser                                                                                     | Implemented in nimbus         |
| [0017 Field Types](proposals/0017-field-types.md)                                                       | Business types for fields, such as select, rating, phone or link                                                           | Implemented in nimbus         |
| [0018 Model Versioning](proposals/0018-model-versioning.md)                                             | Versions of events and of the API, with steps that move stored events to the current shape                                 | Implemented in nimbus         |
| [0019 Personal Data Export](proposals/0019-personal-data-export.md)                                     | Everything the app holds about one person, as one document                                                                 | Implemented in nimbus         |
| [0020 Notifications](proposals/0020-notifications.md)                                                   | Telling people about an event: inbox, mail, push, chat and webhooks                                                        | Implemented in nimbus         |

### Generated applications

Proposals from 1001 upwards do not change the model. They define how generators and their
applications behave.

| Proposal                                                                  | What it defines                                                                                  | Status                                         |
|---------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------|------------------------------------------------|
| [1001 Runtime Module Map](proposals/1001-runtime-module-map.md)           | A common internal structure for all generated applications                                       | Implemented                                    |
| [1002 Runtime Contract](proposals/1002-runtime-contract.md)               | Behaviour under concurrent writes, failures and restarts; rate limits, framing and proof of work | Implemented; rate limits and framing in nimbus |
| [1003 Domain Console Contract](proposals/1003-domain-console-contract.md) | A development API that lets one console work with every generated application                    | Implemented                                    |
| [1004 Client Contract](proposals/1004-client-contract.md)                 | An OpenAPI document that every generated application serves; bulk import from CSV or JSON        | Implemented in nimbus                          |
| [1005 Custom Code Stubs](proposals/1005-custom-code-stubs.md)             | Hand-written code in fixed places that the next generation keeps                                 | Implemented in nimbus                          |
| [1006 Runtime Telemetry](proposals/1006-runtime-telemetry.md)             | Traces from the door to the read model, and security signals                                     | Implemented in nimbus                          |
| [1007 Agent MCP Server](proposals/1007-agent-mcp-server.md)               | An MCP endpoint that gives agents the doors of the application as tools                          | Implemented in nimbus                          |
| [1008 Security Test Set](proposals/1008-security-test-set.md)             | Security checks every generated application passes, its bill of materials and their audit        | Implemented in nimbus                          |
| [1009 Production Setup](proposals/1009-production-setup.md)               | Production files: a proxy, closed stores, backups and a restore test                             | Implemented in nimbus                          |

### Other notations

Proposals from 2001 upwards produce an ESDM model from another notation.

| Proposal                                                          | What it defines                      | Status                                                                        |
|-------------------------------------------------------------------|--------------------------------------|-------------------------------------------------------------------------------|
| [2001 BPMN to ESDM Mapper](proposals/2001-bpmn-to-esdm-mapper.md) | A BPMN diagram becomes an ESDM model | Partly implemented, in [bpmn-2-esdm](https://github.com/r-sw-eet/bpmn-2-esdm) |

Each proposal has an *Implementation status* section with the details.

## Generators and console

| Generator                                                      | Generated application          |
|----------------------------------------------------------------|--------------------------------|
| [esdm-2-nimbus](https://github.com/r-sw-eet/esdm-2-nimbus)     | TypeScript, Nimbus             |
| [esdm-2-symfony](https://github.com/r-sw-eet/esdm-2-symfony)   | PHP, Symfony                   |
| [esdm-2-python](https://github.com/r-sw-eet/esdm-2-python)     | Python, Django                 |
| [esdm-2-opencqrs](https://github.com/r-sw-eet/esdm-2-opencqrs) | Java, Spring Boot and OpenCQRS |
| [esdm-2-rust](https://github.com/r-sw-eet/esdm-2-rust)         | Rust, axum                     |
| [esdm-2-golang](https://github.com/r-sw-eet/esdm-2-golang)     | Go, net/http                   |
| [esdm-2-csharp](https://github.com/r-sw-eet/esdm-2-csharp)     | C#, ASP.NET Core               |

Every generator supports PostgreSQL and
[EventSourcingDB](https://www.eventsourcingdb.io/) as the event store.

[esdm-vue-reader](https://github.com/r-sw-eet/esdm-vue-reader) is the domain console for all
generated applications.

## Support by version

The first release of each generator that builds a proposal completely. A dash means the generator
does not build it yet. Release notes per version are in the
[blueprint changelog](blueprint/CHANGELOG.md).

| Proposal                     | nimbus | symfony | python | opencqrs | rust  | golang | csharp |
|------------------------------|--------|---------|--------|----------|-------|--------|--------|
| 0001                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0002                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0002 flags                   | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 0003                         | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 0003 key ring                | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 0003 audit log               | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 0004                         | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 0004 second factor           | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 0005                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0006                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0007                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0008                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0008 export                  | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0009                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0010                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 0011                         | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 0011 early token end         | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 0011 host platforms          | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0012                         | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 0012 downloads and scan      | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 0013                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0014                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0015                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0016                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0017                         | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 0018                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0019                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 0020                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 1001                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 1002                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 1002 rate limits and framing | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 1003                         | 0.3.0  | 0.3.0   | 0.3.0  | 0.3.0    | 0.3.0 | 0.3.0  | 0.3.0  |
| 1004                         | 0.4.0  | -       | -      | -        | -     | -      | -      |
| 1004 bulk import             | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 1005                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 1006                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 1007                         | 0.6.0  | -       | -      | -        | -     | -      | -      |
| 1008                         | 0.5.0  | -       | -      | -        | -     | -      | -      |
| 1009                         | 0.5.0  | -       | -      | -        | -     | -      | -      |

Versions before 0.3.0 built parts of 0001 to 0010 and are not tracked here. A new proposal gets its row
when the first generator release builds it; a built amendment gets a row of its own. Blueprint 0.4, 0.5 and 0.6 are built by
nimbus only: the other six generators stay at 0.3 for now, so their 0.4, 0.5 and 0.6 cells are dashes.

## Getting started

- **See what a model looks like:** start with the [examples](examples/README.md). The
  [library](examples/library/) model is the largest one. The examples of the 0.4, 0.5 and 0.6 proposals need a generator at that blueprint version or later.
- **Generate an application:** choose a generator above and follow its README.
- **Build your own generator:** read the proposals, then the
  [blueprint](blueprint/README.md), which is the detailed contract the generators share. The
  [conformance suite](conformance/README.md) contains test scenarios and their expected results.

## Design principles

- **Use existing standards.** The extensions build on UML state machines and on FEEL, the expression
  language of DMN.
- **Leave the core schema alone.** Extended models still pass `esdm lint`.
- **Find mistakes early.** Generators check rules against the model before they generate code.
- **Keep special logic in code.** A pricing algorithm or fraud check does not belong in the model.

## Contributing

Questions, criticism and ideas are welcome as
[issues](https://github.com/r-sw-eet/esdm-extensions/issues). To suggest a new extension, please
open an issue before writing a full proposal.

## License

[MIT](LICENSE) © 2026 Ralf Süss
