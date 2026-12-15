# ESDM Extension Proposal 0011: OIDC Verification Config

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM), see *Implementation status*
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

## Validation

Errors, raised by the generator's lint (beside 0004 E5):

| Code | Rule                                                                |
|------|---------------------------------------------------------------------|
| E1   | `issuer` is not an absolute HTTPS URL or a `${ENV_NAME}` reference. |
| E2   | A claim path in `claims` is empty or has an empty segment.          |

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

- Sign-in flows: redirects, code exchange, refresh tokens, sessions, logout.
- Several issuers per app.
- Token introspection (asking the issuer about an opaque token on every request).
- Token issuing.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R15-5 to R15-11 and R15-63 of the [blueprint](../blueprint/BLUEPRINT.md); their live tests run the
issuer container of section 5 inside the generator's suite. No C4 scenario yet: the runner has no
issuer container.

## Prior art

- **OIDC Discovery 1.0** and **RFC 8414**: the discovery document and `jwks_uri`.
- **RFC 7517 (JWK)**, **RFC 7519 (JWT)**, **RFC 8725 (JWT best practices)**: the key set, the token
  and the algorithm rules of section 2.

## References

- OIDC Discovery: https://openid.net/specs/openid-connect-discovery-1_0.html
- RFC 8725: https://www.rfc-editor.org/rfc/rfc8725
- [0004](0004-actors-and-access.md), [0010](0010-external-systems.md),
  [1002](1002-runtime-contract.md), [1004](1004-client-contract.md)
