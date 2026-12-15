# Runtime Proposal 1004: The Client Contract

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM), see *Implementation status*
- **Target:** a *generator output*, not a model change: each generated app also serves its own
  API contract. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generator's emission (one new file per app), and the app's HTTP surface (one
  new route); the model is untouched
- **Related:** 1003 (the contract is the console's catalog, in OpenAPI form), 0008 (the query
  parameters become OpenAPI parameters), 0010 (inbound routes appear as webhooks), 0004 (actor
  lists become security schemes), 0012 (upload fields become multipart requestBody)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

**MEASURED:** every generated app serves its commands and queries as HTTP, and describes itself
only through the 1003 console catalog (`/_dev/catalog`), a JSON the console reads. No machine
can generate a client from it: it is a listing, not a contract. Every product hand-writes its
client types, and a new portal needs a client the day its backend exists.

This proposal makes the generator emit one OpenAPI 3.1 document per app, served at
`/openapi.json` beside the 1003 routes:

1. **Commands become POST operations**, one path per command (`/{context}/{command}`), the
  request body from the command's `data` schema.
2. **Queries become GET operations** with the parameters of 0008: every declared property a
  query parameter, lists repeat, `sort` and `page` included, the `{ items, total }` answer as
  the response schema.
3. **The extensions are included**: actors (0004) become a security scheme per actor list,
  uploads (0012) become `multipart/form-data` bodies, inbound routes (0010) appear with their
  token requirement, every refusal of section 3 is a response.
4. **One file, generated, never hand-edited**: `openapi.json` in the generated app, served as is.
  Regenerating the model regenerates the contract, so the contract can never drift from the routes.
5. **A typed client falls out for free**: any OpenAPI client generator turns the document
  into the product's client. The proposal ships none of them; it ships the document.

## The idea in one example

The model's `find-companies` query (0008's example) becomes:

```json
{
  "paths": {
    "/listing/find-companies": {
      "get": {
        "operationId": "find-companies",
        "parameters": [
          { "name": "districts", "in": "query", "schema": { "type": "array", "items": { "type": "string" } } },
          { "name": "sort", "in": "query", "schema": { "type": "string", "enum": ["name", "-listedOn"], "default": "name" } },
          { "name": "page", "in": "query", "schema": { "type": "integer", "minimum": 1, "default": 1 } }
        ],
        "responses": {
          "200": { "description": "items and total" },
          "400": { "description": "refused: unknown parameter, wrong type, above a limit" }
        }
      }
    }
  }
}
```

and any OpenAPI client generator turns it into a typed client for the portal.

## Motivation

### The BFF is hand-typed because nothing else exists

A backend-for-frontend that reads whole lists and filters in memory (0008's motivation) writes
its client types by hand against a moving target, and a new portal needs a client the day the
backend exists. A generated contract removes the drift between the app and every client that talks to
it: both come from the same model.

### 1003 already built the catalog this grows from

The catalog lists every command and query with its parameters. The OpenAPI document is the same
listing in the industry's shape, so whatever OpenAPI consumer a product already uses works
on day one.

## Why a generator output, not a model field

- **The contract is derived, not decided.** Every line of it follows from the model plus the
  accepted extensions; a hand-written copy would be the third place the same truth lives.
- **OpenAPI is a tool's format, not a domain's.** The model stays YAML in the family's idiom;
  the machine format is an output, like the generated app itself.
- **Per target, one emitter, byte-free.** Unlike the C4 golden, the document is allowed to differ
  cosmetically between generators (key order), because OpenAPI consumers compare semantically;
  a shared test pins the semantic diff (below).

## Specification

### 1. The document

OpenAPI 3.1.0, `info.title` the app name, `info.version` the generator version plus the first 12
hex digits of the SHA-256 of the contract itself (the document without `info.version`), so a model
change that does not change a door leaves the version as it is. Paths as above; components named after the model's
documents (`PlaceOrderCommand`, `FindCompaniesResponse`). Every schema is the command's or
query's own JSON Schema, so formats, `minimum`, `enum` travel unchanged.

**Two places, one content.** The generator writes `openapi.json` into the generated app, so a client
can build its types without a running app; the app serves the same bytes at `GET /openapi.json`.
The route is not a `/_dev` route: it answers in production too, because a door's shape is not a
secret. Every generated app has the document, also one that uses none of the extensions below.
When the outputs of two generators are compared, `openapi.json` is an allowed difference, like
`modules.json`.

### 2. What each extension adds

| Extension        | In the document                                                                                                                              |
|------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| 0008             | parameters per declared property; lists repeat the key; sort, page, pageSize; the `{ items, total }` response                                |
| 0009             | the search query's `q`, `near`; facets and hits in the response schema                                                                       |
| 0010             | inbound webhook paths with their token security requirement                                                                                  |
| 0004             | the `bearerAuth` scheme on every gated operation (with `openIdConnectUrl` under 0011); `401` on every operation, `403` on gated ones         |
| 0004 own sign-in | the `/auth/*` doors with their bodies, and the token answer as the component `TokenPair`                                                     |
| 0012             | a `multipart/form-data` body with a binary part per upload field; `upload-max` in the part's description; `413` and `415`                    |
| 0002 flags       | `501` on a door with a `when`                                                                                                                |
| 0003             | a `secret` field is `writeOnly: true` and never appears in a response; a `personal` field in a query response is nullable (null once erased) |

### 3. Responses

Every operation lists the answers it can give, each with the 1003 error shape as the component
`Error`:

| Code  | When                                                                                                         |
|-------|--------------------------------------------------------------------------------------------------------------|
| `200` | the command is stored, or the query answers                                                                  |
| `400` | invalid input (1003)                                                                                         |
| `401` | the caller (0004); on every operation of an app with `auth.yaml`, because an invalid token fails on any door |
| `403` | the caller (0004); only on gated operations                                                                  |
| `409` | a guard, an invariant or a boundary (0001, 0002, 0007)                                                       |
| `413` | a body above its limit: on every command; for an upload above its limit (0012) too                           |
| `415` | an upload of the wrong kind (0012)                                                                           |
| `429` | too many failed sign-ins (0004 section 10); with `Retry-After`                                               |
| `501` | a door switched off by a flag (0002)                                                                         |
| `503` | the store is not available (1002), or the flags are not read yet (`STARTING`, 0002 flags)                    |

### 4. Conformance

- **The golden:** every target serves `/openapi.json`; the runners parse it and compare paths,
  methods, parameters, response codes and schemas against the recorded golden. Key order may
  differ; the comparison normalises it. The served bytes equal the generated file.
- **The compile check:** the generator's test suite turns the document of an example model into a
  typed client with a common OpenAPI client generator, and type-checks one command call and one
  query call against it. A renamed field breaks the check.

### 5. What the console does

1003's catalog stays as it is; the console may link each entry to the OpenAPI operation id. No
console change is required by this proposal.

## Validation

Errors (in the generator's emission, not the model):

| Code | Rule                                                                                                                                       |
|------|--------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | A model document that maps to no path (an event handler, for instance, is not a route; its side effects appear only where 0010 puts them). |
| E2   | The document does not parse as OpenAPI 3.1 (a generator bug; the gate is a JSON Schema check on the emitted file).                         |

No warnings: nothing here is optional.

## What the generator compiles it to

```
// emitted once per app, served beside the 1003 routes
route("GET /openapi.json", () => openapiDocument)   // a static object, generated with the app
```

## How it composes

- **1003.** The same listing, two shapes; the catalog for the console, OpenAPI for tools.
- **0008/0009/0010/0004/0012.** Each contributes its part of the document, as the table above.

## Backwards compatibility

Nothing existing changes: the routes, the catalog and the 1003 console stay as they are. The
new route is additive. A client that never asked for `/openapi.json` is unaffected.

## Consumers

The document is written once; what reads it is a product choice. The format is the industry's,
so every OpenAPI consumer works on day one, and the family ships none of them:

- **OpenAPI consumers in general:** any viewer, client generator or IDE REST client reads
  `/openapi.json` unchanged, because the format is not ours.
- **Our viewer:** the 1003 console stays the family's GUI; each catalog entry may link its
  OpenAPI operation id (already this proposal's rule). A generated app may also serve one
  tiny static page that loads an OpenAPI viewer against its own document; that would be an
  additive line to this proposal, not a new one.
- **Bruno collections:** the family's own API client is Bruno (open source, git-native). A
  collection is a folder of `.bru` files, plain text, reviewable, living in git beside the
  app it tests. One import of the document turns every operation into a request file; a later
  amendment may go further and emit the `.bru` files directly from the model (the generator
  knows every route, parameter and actor). `.bru` files carry asserts and pre-request scripts,
  so a collection doubles as a smoke test (`bru run` exits non-zero on failure; HMAC-signed
  webhook requests can be scripted this way too - the signature must cover the exact
  bytes sent, body mode `text`, never re-serialized JSON).

## Out of scope

- **GraphQL** (named, deliberately deferred): the model is command-shaped; a GraphQL schema is
  a mapping someone may write later *on top of this document* (mutations to commands, queries
  to read models), an add-on generator output, never a model change.
- **gRPC, async APIs (CloudEvents subscriptions, webhooks, server-sent events):** same door,
  later proposals.
- **Client SDK generation itself:** the product picks its tool; the family ships none.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4); the other generators stay at blueprint 0.3 for
now (see the repository [README](../README.md)). The rules are R15-52, R15-53, R15-81 (the
`facets` parameter) and R15-92 (the 200 answers of the sign-in doors) of the
[blueprint](../blueprint/BLUEPRINT.md). The C4 scenario
[`conformance/scenarios/client-contract.yaml`](../conformance/scenarios/client-contract.yaml)
reads the document of the 0008 example model and compares it, parsed, with the golden answers
recorded from esdm-2-nimbus.

## Prior art

- **OpenAPI 3.1:** the JSON Schema 2020-12 alignment; a command's `data` is already JSON Schema,
  so the schemas travel unchanged.
- **Bruno:** a git-native, open-source API client; collections are
  folders of `.bru` files, CI-able through `bru run`'s exit code.

## References

- OpenAPI 3.1: https://spec.openapis.org/oas/v3.1.0
- [1003](1003-domain-console-contract.md), [0008](0008-query-parameters.md),
  [0009](0009-search-index.md), [0010](0010-external-systems.md),
  [0004](0004-actors-and-access.md), [0012](0012-uploads.md)
