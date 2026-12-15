# ESDM Extension Proposal 0011: OIDC Verification Config

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM); the early
  token end amendment added 2026-12-15, see *Implementation status*
- **Target:** a *convention* over 0004's token check: the app reads its verification keys from an
  OIDC issuer instead of a fixed key. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generated HTTP layer of 0004 (where the key comes from) and its `auth.yaml`
- **Related:** 0004 (the token check, claims and refusals this plugs into), 0010 (inbound routes
  keep their own check), 1002 (start failures, degraded state), 1004 (the security scheme)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

0004 verifies the caller's token with one fixed key from an env var. That only works when the
product issues its own tokens. Identity providers (Keycloak, Zitadel, Auth0, Okta, Microsoft Entra)
rotate their keys and publish them at a discovery URL; a fixed key goes stale between deploys.

This proposal adds one alternative to 0004's `key`:

1. **`issuer`** in `auth.yaml` names the OIDC issuer. The app fetches the issuer's discovery
   document and its key set (JWKS) itself, caches them, and picks up rotated keys without a
   restart.
2. **Everything else is 0004's**: the required `audience`, the claim mapping (`subject`, `tenant`,
   `actors`), the `act` claim for acting as another user, and the one refusal rule (`401` for a
   missing or invalid token, `403` for a valid token that may not pass).
3. **Sign-in stays out.** The app never redirects, never shows a login page, never issues a token.
   The product's sign-in hands the app an access token.

## The idea in one example

```yaml
auth:
  issuer: ${OIDC_ISSUER}          # e.g. https://id.example.com/realms/portal
  audience: ${OIDC_AUDIENCE}      # required (0004 E5)
  claims:
    tenant: org_id
    actors: realm_access.roles
```

A customer signs in at the portal; the portal sends the access token; the generated app checks it
against the issuer's current keys, maps `org_id` to `caller.tenant` and the realm roles to
`caller.actors`, and runs 0004's checks. Nothing is hand-written.

## Motivation

The fixed key fits only products that sign their own tokens. Once sign-in moves to a provider, the
provider owns the keys and rotates them. OIDC Discovery is the one convention all providers share:
the same two URLs and the same kind of signed token. Borrowing it covers every provider that speaks
OIDC.

## Why a convention

The token check is 0004's and stays as it is. This proposal changes only where the key comes from.
The issuer is a deployment fact: a URL in the wiring, never a value in the model.

## Specification

### 1. The issuer in `auth.yaml`

| Key                  | Rule                                                                                                     |
|----------------------|----------------------------------------------------------------------------------------------------------|
| `issuer`             | an absolute HTTPS URL, or `${ENV_NAME}`; the provider serves `<issuer>/.well-known/openid-configuration` |
| `audience`, `claims` | as in 0004 section 2; `audience` is required                                                             |

`issuer` and `key` are mutually exclusive (0004 E5).

For tests only, `AUTH_ISSUER_INSECURE=true` lets the issuer use plain HTTP. The app allows it only in
its dev mode (`DEV_CONSOLE=true`, the 1003 console); anywhere else it does not start (exit 78).

### 2. What the generated app does

1. At start: fetch the discovery document, check that its `issuer` equals the configured one, read
   `jwks_uri`, fetch the key set. Cache it for its `Cache-Control` max-age, else one hour.
2. Per request: verify the bearer token with the key its `kid` names, and check `iss`, `aud`,
   `exp` and `nbf` (60 seconds of clock skew). A `kid` the cache does not hold triggers one key set
   refresh (at most one per 30 seconds), then one retry, then `401 UNAUTHENTICATED`.
3. Only signed JWTs are accepted (`RS256`, `ES256`, `EdDSA`; never `none`, never `HS*` with an
   issuer). An opaque access token, which some providers issue for their own APIs, cannot be checked
   locally and is `401`: the product then signs users in through an issuer that issues JWT access
   tokens for this audience, or issues its own token (0004's `key`).
4. The verified claims feed 0004: `caller` from the mapped claims, acting-as from `act`, and the
   confirmed state of `needs-confirmed` (0004 section 10) from `email_verified`, where only `true`
   counts.

### 3. Failures (1002)

- The discovery or key fetch fails at start: the app does not become ready (1002 readiness), and
  `/health` names the issuer as the failing part. It retries with the 1002 back-off.
- A refresh fails while running: the app keeps the cached keys, logs it, and `/health` shows
  `auth: degraded`. Tokens signed with a new key answer `401` until a refresh succeeds.

### 4. What the console and contract show

- **1002 health:** one line `auth: issuer` or `auth: key`, and `degraded` when a refresh fails.
- **1004:** the security scheme is `bearerAuth` with `openIdConnectUrl` set to the discovery URL;
  every operation lists `401`, every gated operation `403`.

### 5. Conformance

The C4 scenario runs a small OIDC issuer as a scenario container with keys the runner generates; no
real provider is contacted. It checks: a valid token passes 0004's checks; a token signed by another
key `401`; a wrong `aud` `401`; an expired token `401`; an `HS256` token `401`; a rotated key (the
container serves a new key set under the same issuer) is picked up without a restart; the issuer
down at start keeps the app not ready.

## Amendment (2026-12-15): early token end

A token that the app did not sign (`key` or `issuer` mode) can end before its `exp`: a not-before
row per subject, written by forget, by `ops token-end` and by an optional back-channel logout door.
No schema change. The example is
[`examples/0011-early-token-end/`](../examples/0011-early-token-end/).

An own token (0004 section 10) ends at once: every request checks its session family. A token of a
provider or of a fixed key is checked on its signature and claims only, so nothing ends it before
`exp`: not a forget, not a lock at the provider, not a sign-out there.

```yaml
auth:
  issuer: ${AUTH_ISSUER}
  audience: directory
  logout:
    backChannel: true          # serves POST /auth/backchannel-logout
    clientId: directory-app
```

The provider signs a person out and posts a logout token naming `sub: u-42`. The app writes the
not-before row of `u-42`, and the next request with a token of `u-42` issued before it answers
`401`. Keep the provider's access token lifetime short (5 to 10 minutes): the row ends what the app
knows about, a short lifetime bounds what it does not.

### 1. The not-before table

- PostgreSQL table `token_not_before` (`subject` key, `not_before` timestamptz in whole seconds).
- It exists in a `key` or `issuer` app that has PostgreSQL: the PostgreSQL target, or an
  EventSourcingDB app with personal data, an audit door (0003) or `logout.backChannel`, which
  brings `PG_URL` with it (boot exits 78 without it). An `issue` app has no table: it ends tokens
  by their session family.
- The gate reads the row of the token's `sub` after the signature and claims checks, and for an
  acting token also the row of `act.sub`, the real person. A token whose `iat` is before the row's
  `not_before`, or that has no `iat` while a row exists, is `401 TOKEN_INVALID` with the one body
  of every token failure (0004 section 3). A missing table reads as no row.
- The read is one indexed lookup per request, with no cache: a cache per isolate would let an ended
  token pass for a while in another isolate.

### 2. Who writes it

A row holds the next whole second after the write (`floor(now) + 1`), since `iat` has seconds only:
a token issued in the same second as the write ends too. A write keeps the later time on a
conflict.

| Writer                                   | When                                                                                |
|------------------------------------------|-------------------------------------------------------------------------------------|
| forget (0003 section 7)                  | after the forget write, retried until done, repeated at boot for every forgotten id |
| the back-channel logout door (section 3) | for each valid logout token                                                         |
| `ops token-end <subject>`                | by hand; answers `{"ended": <subject>, "notBefore": <ISO>}`                         |

- `ops token-end` in an app without the table exits 2 with `NO_TOKEN_TABLE`. In dev mode it takes
  the app clock of the running API (1003) and falls back to the system clock when no API answers.
- Rows are never deleted: the app does not bound the lifetime of a provider's token, so a swept row
  could let an old long-lived token pass again. The app role never gets DELETE on the table.

### 3. Back-channel logout (optional)

- `logout.backChannel: true` (needs `issuer` mode, E8, and `logout.clientId`, E9) serves `POST
  /auth/backchannel-logout` with an `application/x-www-form-urlencoded` body
  `logout_token=<JWT>`.
- The logout token passes when its signature verifies with the issuer's key set, `iss` is the
  issuer, `aud` holds `logout.clientId`, `iat` and `exp` are there and `exp` is not past (within
  CLOCK_SKEW_S), `events` holds the key `http://schemas.openid.net/event/backchannel-logout`,
  `sub` is there, `nonce` is not, and its `jti` was not seen before. A `jti` is kept, as a SHA-256
  hash, in `logout_jti` until its `exp`; spent rows are swept on each logout write.
- Then the row of section 2 is written for `sub` and the answer is `200` with an empty body and
  `Cache-Control: no-store`. A valid token that names an unknown subject is answered and written
  the same way, so the answer tells nothing about which subjects exist.
- Every failure, a `sid` without `sub` included (the app keeps no session id of the provider), a
  body over 16 KiB or a body that is not a form, is `400 INVALID_INPUT` with `details.errorCode`
  `LOGOUT_TOKEN_INVALID` and `Cache-Control: no-store`, in the family envelope; the reason is
  logged at info level, never answered. Before the issuer's keys are loaded the door answers `503
  STARTING`.
- The door has no token of its own and is open; it takes the rate limit of the door
  `auth/backchannel-logout` (1002).

### 4. Conformance

The C4 scenario [`early-token-end.yaml`](../conformance/scenarios/early-token-end.yaml), on both
targets with the runner's issuer:

- after forget, a live token of the subject is `401`; a token whose `iat` is one second after
  `not_before` passes;
- a row for the real person ends an acting token too;
- a valid logout token ends the subject's tokens; a replayed one, one with a `nonce`, one with a
  `sid` only and one with a wrong `aud` are `400`;
- `ops token-end` writes the row, and a second call keeps the later time.

### Constants of early token end

| Name              | Value                                                |
|-------------------|------------------------------------------------------|
| BACKCHANNEL_EVENT | `http://schemas.openid.net/event/backchannel-logout` |

### How early token end composes

- **0003.** Forget writes the row; the forget replay at boot writes it again.
- **0004.** Own tokens keep their family check. The lock doors of the second factor amendment exist
  in `issue` mode only and write no row.
- **1002.** Failures of the door follow 1002; the door takes a rate limit.
- **1004.** The door and its answers are in the OpenAPI document.

### Backwards compatibility of early token end

Without a row every token behaves as before. The door exists only when configured. An
EventSourcingDB app in `key` or `issuer` mode with forget now needs PostgreSQL.

### Out of scope for early token end

- **Token introspection (RFC 7662):** a call to the provider per request, against this proposal's
  local check.
- **Front-channel logout** and browser session management: the product's client.
- **Per-session logout by `sid`:** needs `sid` in access tokens.

### Prior art for early token end

- **OpenID Connect Back-Channel Logout 1.0.**
- **RFC 9700** (OAuth 2.0 Security BCP): short access token lifetimes.
- **Per-user "tokens valid after" times**, as Firebase Auth (`tokensValidAfterTime`) and Keycloak
  (`notBefore`) keep them.

## Validation

Errors, raised by the generator's lint (beside 0004 E5):

| Code | Rule                                                                    |
|------|-------------------------------------------------------------------------|
| E1   | `issuer` is not an absolute HTTPS URL or a `${ENV_NAME}` reference.     |
| E2   | A claim path in `claims` is empty or has an empty segment.              |
| E8   | `logout.backChannel` outside `issuer` mode (early token end amendment). |
| E9   | `logout.backChannel` without `logout.clientId`.                         |

The codes E3 to E7 are reserved.

## What the generator compiles it to

```
// at start
keys = fetchJwks(discover(auth.issuer))
// per request, replacing 0004's fixed-key verify
caller = verifyOidc(request.bearer, keys, auth)     // 401 on any failure
// then 0004's checks, unchanged
```

## How it composes

- **0004.** The token check, claims, refusals, roles and acting-as are all 0004's.
- **0010.** Inbound routes keep their own check; the issuer does not apply to them.
- **1002.** Start failures and refresh failures as in section 3.
- **1004.** The security scheme names the discovery URL.

## Backwards compatibility

Without `issuer`, 0004's fixed key applies unchanged.

## Out of scope

- Sign-in flows: redirects, code exchange, refresh tokens, sessions, front-channel logout.
- Several issuers per app.
- Token introspection (asking the issuer about an opaque token on every request).
- Token issuing.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R15-5 to R15-11 and R15-63 of the [blueprint](../blueprint/BLUEPRINT.md); their live tests run the
issuer container of section 5 inside the generator's suite.

The [early token end amendment](#amendment-2026-12-15-early-token-end) is implemented in
esdm-2-nimbus 0.5.0 (blueprint 0.5), on both event stores, with all codes. Its example is
[`examples/0011-early-token-end/`](../examples/0011-early-token-end/), and the C4 scenario
[`early-token-end.yaml`](../conformance/scenarios/early-token-end.yaml) runs it against the C4
runner's own issuer (a container on the run's compose network). The rules are R16-47 to R16-49 of
the blueprint.

## Prior art

- **OIDC Discovery 1.0** and **RFC 8414**: the discovery document and `jwks_uri`.
- **RFC 7517 (JWK)**, **RFC 7519 (JWT)**, **RFC 8725 (JWT best practices)**: the key set, the token
  and the algorithm rules of section 2.

## References

- OIDC Discovery: https://openid.net/specs/openid-connect-discovery-1_0.html
- RFC 8725: https://www.rfc-editor.org/rfc/rfc8725
- [0004](0004-actors-and-access.md), [0010](0010-external-systems.md),
  [1002](1002-runtime-contract.md), [1004](1004-client-contract.md)
- OIDC Back-Channel Logout 1.0: https://openid.net/specs/openid-connect-backchannel-1_0.html
- RFC 9700: https://www.rfc-editor.org/rfc/rfc9700.html
- [0003](0003-data-classes.md)
