# Runtime Proposal 1007: Agent MCP Server

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *generator proposal*: a generated app also exposes its commands and queries as an
  MCP server, so an AI agent can operate the domain through the same doors as every other caller.
  **No model change, no schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generator's emission (one new module beside the HTTP surface, switched on by a
  generator option), the app's served endpoints (`/mcp` and two metadata documents); the model is
  untouched
- **Related:** 1004 (the same operations and ids, OpenAPI shape), 1003 (the error envelope the
  tools answer with, the catalog), 0004 and its second factor amendment (every check a tool call
  passes), 0011 (the issuer that is the authorization server), 0010 (the idempotent answer this
  borrows), 1002 rate limits amendment (the buckets a tool call takes from), 1005 (where a human
  confirm belongs), 1001 (the module map)

> This document is a generator proposal. It describes the family's generators and the apps
> they generate, not the ESDM model: the 1xxx range, never mixed with the 0xxx model
> extensions.

## Summary

A generated app serves two kinds of caller today: people through the console (1003) and programs
through HTTP (1004). A third kind is now normal: an AI agent that operates the domain by calling
tools ("place order", "list my orders"). Each product wires agents by hand today, or keeps them
out.

MCP (Model Context Protocol) is the common tool interface for that caller: a server exposes
*tools* with JSON Schema inputs, and any MCP client can call them without product glue. Every
command and query of a generated app is already one operation with one input schema, named by the
model. This proposal wraps those operations in MCP, the way 1004 wraps them in OpenAPI:

1. **One MCP endpoint per app, generated on request.** Streamable HTTP at `/mcp`, served by the
   same process as the 1003 routes, emitted only when the generator option `mcp: true` is set.
2. **Every door is one tool.** The tool name is the door's 1004 operation id; the input schema is
   the command's `data` or the query's parameters, as the model writes them.
3. **The tool call is the door.** The adapter runs the door's own checks in the door's own order
   (0004, its second factor amendment, the 1002 rate limits), with the request's token. It decides
   nothing and validates nothing twice.
4. **A refusal is a tool result.** A door's error answer becomes a result marked `isError` that
   holds the 1003 envelope, so the agent reads the domain's own words.
5. **The token comes the OAuth way.** The app is an OAuth 2.1 resource server as the MCP
   authorization spec describes: it publishes protected resource metadata, points to it from every
   401, and accepts a token issued for it. The authorization server is the 0011 issuer.
6. **A retried call with a key does not land twice.** A command tool call that carries
   `_idempotencyKey` is answered with the first call's answer when it comes again with the same
   key, as 0010's idempotent inbound routes do. A call without a key is exactly the HTTP call.
7. **Discovery resources.** The 1004 document is a resource; the 1003 catalog is one too, in dev
   mode only, as on HTTP.

## The idea in one example

The model says:

```yaml
kind: command
name: place-order
metadata:
  annotations:
    esdm-extensions.io/actors: customer
data: { type: object, properties: { id: { type: string }, items: { type: integer } } }
```

The agent lists tools and sees:

```json
{ "name": "place-order",
  "description": "ordering/place-order",
  "inputSchema": { "type": "object",
    "properties": { "id": { "type": "string" }, "items": { "type": "integer" },
                    "_idempotencyKey": { "type": "string" } } } }
```

It calls the tool with a token for the actor `customer`; the app runs `POST /ordering/place-order`
in process and answers `{ "id": "o-1" }` as the result. A caller without the actor gets:

```json
{ "isError": true,
  "content": [{ "type": "text", "text": "{\"error\":\"FORBIDDEN\",\"message\":\"...\",\"details\":{\"errorCode\":\"FORBIDDEN\",\"door\":\"place-order\",\"actors\":[\"customer\"]}}" }],
  "structuredContent": { "status": 403, "error": "FORBIDDEN", "details": { "errorCode": "FORBIDDEN", "door": "place-order", "actors": ["customer"] } } }
```

## Motivation

### The agent caller is now a normal caller

An agent that runs "list the overdue orders and send the reminder" is a caller with a role, and the
domain already has roles (0004). What is missing is the wire format agents speak. MCP is that
format, and it is JSON Schema shaped, as the model is.

### 1004 paid the same cost

The client contract exists because a hand-written client drifts from a moving app. Hand-written
MCP glue per product drifts the same way. One generated adapter ends it.

## Why a generator proposal, not a model extension

Nothing in the model changes: the tools are the operations the model declares, with the schemas
the model carries. What changes is one more served surface, which is the 1xxx definition. The same
reasoning put 1004 in this range.

## Specification

### 1. The endpoint

- **Switch.** The generator option `mcp: true` (beside `flags: url` in the generator's options)
  emits the module. Without it the app serves nothing at `/mcp` and no metadata document, and the
  generated app is byte for byte the one without this proposal.
- **Transport.** Streamable HTTP, stateless. `POST /mcp` takes one JSON-RPC 2.0 message and answers
  with one JSON body (`Content-Type: application/json`); the app opens no SSE stream and issues no
  `Mcp-Session-Id`. A notification or a response (a message without `id`, or without `method`)
  answers `202` with no body. `GET /mcp` and `DELETE /mcp` answer `405` with `Allow: POST`. A JSON
  array (a batch) is the JSON-RPC error `-32600`.
- **Order.** Body size (the app's MAX_BODY_BYTES, `413`), then the `Origin` check, then the token
  (section 1b), then `MCP-Protocol-Version` and `?contexts=`, then the JSON-RPC parse (`-32700` with
  HTTP 400), then the method.
- **Origin.** A request with an `Origin` header whose origin is neither the origin of
  `APP_BASE_URL` nor listed in `MCP_ALLOWED_ORIGINS` (a space list) answers `403` (the 1003
  envelope, `details.errorCode` `ORIGIN_REFUSED`). A request without `Origin` (no browser) passes.
  This is the spec's guard against DNS rebinding.
- **Versions.** `initialize` answers the client's `protocolVersion` when the app speaks it (the
  constant MCP_PROTOCOL_VERSIONS), else the newest it speaks. Every later request may carry
  `MCP-Protocol-Version`; a value the app does not speak is `400` (`details.errorCode`
  `PROTOCOL_VERSION`). A request without it is read as the newest version.
- **Capabilities.** `initialize` answers `capabilities: { tools: { listChanged: false },
  resources: { listChanged: false } }` and `serverInfo: { name: <domain name>, version: <the app
  version> }`. The app answers `ping`, `tools/list`, `tools/call`, `resources/list` and
  `resources/read`; any other method is `-32601`.
- **The slice.** `POST /mcp?contexts=<a>,<b>` restricts `tools/list` and `tools/call` to the tools
  of those bounded contexts (`access` and `custom-fields` count as contexts when the app has doors
  there). An unknown or empty context name is `400` (`INVALID_PARAMETER`, `details.parameter`
  `contexts`). The slice is a view, not a permission: anyone may widen it, and
  every call still passes the door's checks.

### 1b. Authorization and discovery

The MCP authorization spec makes a protected MCP server an OAuth 2.1 resource server. The app
already checks bearer tokens (0004, 0011). It follows the spec's server rules:

- **When a token is needed.** In an app with `auth.yaml`, every `POST /mcp` needs a valid token,
  also for `initialize` and for a tool of a public door: an agent always connects as someone. An
  app without `auth.yaml` checks no token and serves no metadata document.
- **Protected resource metadata (RFC 9728).** The app serves
  `GET /.well-known/oauth-protected-resource/mcp` and the same document at
  `GET /.well-known/oauth-protected-resource`: `resource` (the canonical URI, `APP_BASE_URL` plus
  `/mcp`, no trailing slash, no query, no fragment), `authorization_servers` (one entry: the 0011
  issuer, else `APP_BASE_URL`), `bearer_methods_supported: ["header"]`, and
  `resource_name` (the domain name). `Cache-Control: public, max-age=300`. The model has no scopes,
  so `scopes_supported` is absent and no answer names a scope.
- **The 401 points at it.** No token answers `401` with `WWW-Authenticate: Bearer
  resource_metadata="<the path form URL>"`; a token that fails a check adds `error="invalid_token"`
  (RFC 6750 section 3). The body is the 1003 envelope of the token failure, the same body as on any
  door.
- **Audience.** The token's `aud` must hold the canonical URI (RFC 8707) or the `audience` of
  `auth.yaml`. A token for another resource is `401`. A token whose `aud` holds only the canonical
  URI passes the doors a tool call runs, never an HTTP door, where it is `401`. The app never passes a client's token on to
  another service; the adapter runs its own doors in process.
- **The token only from the header**, as 0004 already rules.
- **Own sign-in** is not a full OAuth authorization server (no authorization endpoint, no PKCE
  flow), so an MCP client cannot sign in through it by itself; own sign-in serves MCP only for
  clients configured with a token. A product that wants agents to sign in by themselves uses an
  issuer (0011). The generated README says so.
- **The client's part:** PKCE, the `resource` parameter, client registration. The app checks the
  result; it takes no part in the flow.

### 2. Tools

| Source    | Tool name             | Input schema                                                                         | What a call does             |
|-----------|-----------------------|--------------------------------------------------------------------------------------|------------------------------|
| a command | its 1004 operation id | the command's `data` schema, plus the optional string `_idempotencyKey`              | the command door, in process |
| a query   | its 1004 operation id | an object of the query's declared parameters (0008), plus `page`, `pageSize`, `sort` | the query door, in process   |

- The tools are the command and query doors of the model's bounded contexts and of the generated
  contexts `access` and `custom-fields`. Not tools: the `/auth/*` doors (an agent gets its token
  the OAuth way), files, inbound routes, `/challenge`, the audit doors, upload commands (multipart
  is not an MCP input shape) and doors marked with a proof of work challenge (a challenge stops
  machines on purpose). The lint names the left-out doors (W1). The app reads the tools at boot from
  its own `openapi.json`: each `POST` and `GET` route `/<context>/<name>` of such a context, without a
  multipart body and without an `X-Challenge` header. The generated doors under other prefixes
  (notifications, webhooks, exports, imports) are not tools.
- A tool call carries the headers, the correlation id and the connection of `/mcp` (all but the
  body, transport and correlation headers are passed on), so rate keys and trusted proxies hold as
  on HTTP.
- `description`: the operation's `description` from the model when it has one, else its route
  (`ordering/place-order`). No generated prose.
- `tools/list` answers every tool of the slice in one page, sorted by name, without `nextCursor`.
- A door switched off by a flag stays in the list and answers as 1003 does (`501`): a dark feature
  is not a secret, the line 1004 takes.
- A query tool's arguments become the query string as 0008 reads it: a list repeats the key.

### 2b. Idempotency

- A command tool call has an idempotency key only when the caller gives one, as `_idempotencyKey`.
  It is taken out of the arguments before the door sees them. A call without it runs as the HTTP
  door runs: two identical calls are two calls, since a silent fingerprint would merge two calls
  the agent meant (add one item, twice) into one. A `_idempotencyKey` that is not a string is
  `-32602`.
- Within MCP_IDEMPOTENCY_MS, a call with a key the app already answered with a 2xx answers that
  answer again and runs no command. The key is also the causation id of the command
  (`mcp:<hash of the subject and the key>`, so two callers never share one), from which a minted id is derived (0010's rule), so two calls at once land
  one event. A second call with the key while the first still runs waits for its answer, on every
  process. A refused call is not remembered and is judged again.
- The JSON-RPC `id` is never a key: it is unique only within one connection.
- Query tools read and need no key.

### 3. Results and errors

- A 2xx answer of the door: `isError: false`, `content` one text item with the answer JSON, and
  `structuredContent` the answer when it is a JSON object.
- Any other answer of the door that carries the 1003 envelope (400, 401 such as FACTOR_REQUIRED,
  403, 409, 413, 429, 501, 503): `isError: true`, `content` the envelope JSON, `structuredContent`
  the envelope with `status` added.
- An answer of 500, and an unknown tool name, are JSON-RPC errors (`-32603` with the message
  `Internal error`, `-32602` with `Unknown tool: <name>`), so an agent never mistakes a bug for a
  rule.

### 4. Resources

- `esdm://openapi`: the 1004 document, `application/json`, always.
- `esdm://catalog`: the 1003 catalog, only while `DEV_CONSOLE=true`, as `/_dev/catalog`. In
  production it is neither listed nor readable (`-32602`).
- No prompts, no sampling, no elicitation (out of scope).

### 5. Conformance

A C4 scenario with the runner's OIDC issuer and an MCP client step: discovery from a bare request
(the 401, the metadata, the issuer's metadata); `initialize`; `tools/list` whole and sliced, the
upload door absent; a command tool that lands its event; the same call again answering the same
answer and no second event; a query tool answering `{ items, total }`; a door that refuses by
actor, by access rule and by missing factor, each `isError` with the 1003 envelope; a token for
another resource `401` with `error="invalid_token"`; an unknown tool `-32602`; `GET /mcp` `405`.
A unit golden compares the tool names with the operation ids of `openapi.json`.

## Validation

Errors, in a generator's emission with `mcp: true` (never the model):

| Code | Rule                                                                                                                              |
|------|-----------------------------------------------------------------------------------------------------------------------------------|
| E1   | Two tools share a name (two doors share an operation id), or a name breaks the MCP tool name form (1 to 128 of `[A-Za-z0-9_.-]`). |
| E2   | A command's `data` has a property named `_idempotencyKey`.                                                                        |

Warnings:

| Code | Rule                                                                                                |
|------|-----------------------------------------------------------------------------------------------------|
| W1   | A door generates no tool (an upload command, a challenge door): it is HTTP only.                    |
| W2   | The app has more than MCP_TOOLS_WARN tools: an agent that connects without a slice gets every tool. |

## What the generator compiles it to

```
// generated (pseudocode), the whole adapter
POST /mcp:
    checkSize(); checkOrigin(); caller = gate(request)        // 401 with resource_metadata
    msg = parseJsonRpc(body)
    on tools/call(name, args):
        door = toolsOf(slice)[name] ?? error(-32602)
        if door.command and hit = remembered(key(args, caller)): return result(hit)
        answer = door.run(args, request)                        // the door's own chain, in process
        if answer.status == 500: error(-32603)
        return result(answer)                                   // isError for a refusal
```

## How it composes

- **1004.** The same operations, ids and schemas; OpenAPI for programs, MCP for agents, the catalog
  for the console.
- **1003.** The envelope is the agent's error text; the catalog a dev-mode resource.
- **0004 and its second factor amendment.** Every check of the door, in the door's order, with the
  request's token; acting-as tokens work as on HTTP.
- **0011.** The issuer is the `authorization_servers` entry.
- **1002 rate limits.** A tool call takes from the door's buckets under the door's name; the
  endpoint itself is limited only by what a deployment puts in front of it.
- **0010.** The idempotent answer and the derived minted id.
- **1005.** A human confirm on a destructive command belongs in the command or a stub, where it
  runs for every caller.
- **1001.** One module (M51 `mcp`) beside the HTTP module; no store of its own beside the remembered
  answers.
- **1006.** A tool call is one request span with the tool name as an attribute.

## Backwards compatibility

Without `mcp: true` nothing changes. With it, the app gains `/mcp` and the two metadata paths; the
1003 routes and the 1004 document are unchanged (the document does not list `/mcp` or the metadata
paths).

## Out of scope

- **Prompts, sampling and elicitation.** A door answers or refuses; it does not converse. A human
  confirm belongs in the command handler or a 1005 stub.
- **Agent-specific permissions** beyond 0004's actors.
- **Uploads and challenge doors as tools.**
- **A stream of live events** (0016) as a resource: a later amendment.
- **Other agent protocols**: each would be its own amendment over the same doors.

## Constants

| Name                   | Value                                    |
|------------------------|------------------------------------------|
| MCP_PROTOCOL_VERSIONS  | `2025-06-18`, `2025-11-25`, `2026-07-28` |
| MCP_IDEMPOTENCY_MS     | 600 000 (ten minutes)                    |
| MCP_METADATA_MAX_AGE_S | 300                                      |
| MCP_TOOLS_WARN         | 64                                       |

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6) behind the generator option `mcp: true`, on both
event stores, with all codes; the other generators stay at blueprint 0.3 for now (see the
repository [README](../README.md)). The rules are R17-172 to R17-185 of the
[blueprint](../blueprint/BLUEPRINT.md). E2 cannot fire on nimbus, whose name gate refuses a field
name that starts with `_` first; the lint keeps the rule. The example is
[`examples/1007-agent-mcp-server/`](../examples/1007-agent-mcp-server/), and the C4 scenario
[`mcp-server.yaml`](../conformance/scenarios/mcp-server.yaml) runs it on both targets with the
runner's OIDC issuer and its MCP client.

## Prior art

- **Model Context Protocol:** the tool and resource interface this proposal borrows whole.
- **OpenAPI-to-MCP adapters:** the same mapping done by hand at runtime; here the generator does it
  once, from the model, so it cannot drift from the routes.
- **MCP authorization** (OAuth 2.1, RFC 9728, RFC 8707, RFC 8414): the resource server role of
  section 1b, as the spec writes it.

## References

- MCP: https://modelcontextprotocol.io/
- MCP authorization, revision 2026-07-28 (read 2026-12-14):
  https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
- RFC 9728 (OAuth 2.0 Protected Resource Metadata): https://datatracker.ietf.org/doc/html/rfc9728
- RFC 8707 (Resource Indicators): https://www.rfc-editor.org/rfc/rfc8707.html
- RFC 6750 (Bearer Token Usage), section 3: https://datatracker.ietf.org/doc/html/rfc6750
- [1004](1004-client-contract.md),
  [1003](1003-domain-console-contract.md),
  [0004](0004-actors-and-access.md),
  [0010](0010-external-systems.md),
  [0011](0011-oidc-verification.md),
  [1002](1002-runtime-contract.md),
  [1005](1005-custom-code-stubs.md), [1001](1001-runtime-module-map.md)
