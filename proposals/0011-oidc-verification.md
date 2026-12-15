# ESDM Extension Proposal 0011: OIDC Verification Config

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM); the early
  token end and host platforms amendments added 2026-12-15, see *Implementation status*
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

## Amendment (2026-12-15): host platforms

Sign-in when the app runs inside another platform (a tab in a team chat or an office suite): the
platform's single sign-on token is checked like a token of an OIDC issuer, mapped to 0004's caller,
and linked to the app's tenants and accounts. No schema change. The example is
[`examples/0011-host-platforms/`](../examples/0011-host-platforms/).

A business app is more and more often opened inside the platform people work in all day: as a tab
in a team chat, a side panel in an office suite. The platform signs the user in already and hands
the tab a token on request (single sign-on). Today the generated app cannot read that token: 0004
and 0011 know one token source, and the host's users would have to sign in a second time.

This amendment adds host platforms beside the app's own token source:

1. **`hosts:` in `auth.yaml`** names each host's issuer (with the host's tenant id as a placeholder
   for multi-tenant issuers), audience and claim mapping. The host's keys are fetched as 0011 fetches
   an issuer's keys.
2. **The token's `iss` picks the source.** A host token is checked with the host's keys and rules;
   any other token goes to the app's own source, as today.
3. **The caller is mapped**: a host user's subject is `<host>:<user id>`, unless the person linked
   the host account to an app account; the tenant comes from a **tenant link** between the host's
   organisation and an app tenant.
4. **Links need proof from both sides.** An app admin starts a link and gets a short code; a host
   admin of that organisation completes it from inside the host. The same flow links one person's
   host account to their app account.
5. **Framing and notifications** are the other two pieces: the [1002
   amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing) lets the host frame the app, and the
   host's activity feed is a channel of [0020](0020-notifications.md).

### Example of host platforms

```yaml
auth:
  issue: { privateKey: ${AUTH_PRIVATE_KEY} }
  audience: directory
  hosts:
    - name: chat
      issuer: https://login.example-host.com/{tenant}/v2.0
      discovery: https://login.example-host.com/common/v2.0/.well-known/openid-configuration
      audience: ${HOST_CHAT_AUDIENCE}
      tenant-claim: tid
      claims: { subject: oid, actors: roles }
      admin: "Admin" in claims.roles
      actors: [company-member]
      feed: { system: host-chat, call: send-activity }
```

With `FRAME_ANCESTORS` set to the host's origins, a user opens the app's tab; the tab asks the host
for a token and sends it as `Authorization: Bearer`. Its `iss` is
`https://login.example-host.com/9f2.../v2.0`, so the app checks it against the `chat` host. The
host organisation `9f2...` is linked to app tenant `t-7`; the caller is `{ subject: "chat:5c1...",
tenant: "t-7", actors: [company-member] }`, and 0004's checks run as for any caller.

### Specification of host platforms

#### 1. Hosts in `auth.yaml`

`hosts` is a list beside the one source of 0004 section 2 (`key`, `issuer` or `issue`), which stays
required: the host is an extra door in, never the only one.

| Key             | Rule                                                                                                                                                                 |
|-----------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `name`          | a lower-case name, unique; it prefixes the host's subjects and names the host in links, the feed channel and the catalog                                             |
| `issuer`        | an absolute HTTPS URL or `${ENV_NAME}`; may hold `{tenant}` once, standing for the host organisation's id                                                            |
| `discovery`     | the discovery document URL; required when `issuer` holds `{tenant}` (the host's common document), else `<issuer>/.well-known/openid-configuration`                   |
| `audience`      | required: the app's id at the host                                                                                                                                   |
| `tenant-claim`  | the claim with the host organisation's id; required with `{tenant}`                                                                                                  |
| `claims`        | `subject` (required), `actors` and `factor` (optional), as 0004 section 2 and its second factor amendment; without `factor` a host token never shows a second factor |
| `admin`         | one boolean 0002 expression over `claims` (the verified token claims): who is an admin of the host organisation, for links (section 4)                               |
| `actors`        | optional: actor names every caller of this host gets beside the mapped ones                                                                                          |
| `organisations` | optional: a comma list (or `${ENV_NAME}`) of host organisation ids that may sign in; others are refused                                                              |
| `feed`          | optional: `{ system, call }`, an 0010 outbound call for the activity feed (section 6)                                                                                |

#### 2. Checking a host token

Per request, before 0004's checks:

1. Read the token's `iss` without trusting it yet. It names the source: equal to the app's own
   issuer (or the app's base URL with `issue`), the own source; matching a host's `issuer` pattern,
   that host (`{tenant}` matches one path segment); none, `401` `TOKEN_INVALID`. In `key` mode,
   which has no issuer, every token that matches no host is an own token.
2. Check the token with that host's keys exactly as 0011 section 2 checks an issuer's: signature,
   algorithm, `exp`, `nbf`, `aud` against the host's `audience`.
3. With `{tenant}`: the `iss` value must equal the pattern filled with the token's `tenant-claim`
   value. A token whose `iss` names another organisation than its own claim is `401`. With
   `organisations`, the claim must be listed, else `401`.
4. A host token with an `act` claim is `401`: acting as another user (0004 section 7) uses the app's
   own tokens only.

The keys of each host are fetched, cached and refreshed as 0011 sections 2 and 3 say, each host on
its own; `/health` shows `auth: degraded` naming the host when its refresh fails. A host whose keys
are not loaded at start keeps the app not ready, like the own issuer. With `{tenant}` the discovery
document is the host's common one, whose `issuer` is itself a pattern: it is not compared, and only
its `jwks_uri` is used. Every failure in this section is the one `401` body of the token check.

#### 3. The caller

| Caller field     | Value                                                                                                                                                           |
|------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `caller.subject` | the linked app subject (section 4) when the host account is linked; else `<host name>:<subject claim>`                                                          |
| `caller.tenant`  | the app tenant linked to the token's host organisation (section 4); null when the organisation is not linked                                                    |
| `caller.actors`  | the mapped `actors` claim, plus the host's `actors` list; a linked person's other rights come from custom roles (0004 section 6), which follow `caller.subject` |
| `caller.host`    | `{ name, organisation, user }`: the host, its organisation id and the user's id at the host                                                                     |

- `caller.host` is a new value source for 0002 (an access rule may say `caller.host != null`) and is
  stored in the event's caller metadata beside `subject` and `tenant`. It holds ids only.
- Custom roles (0004 section 6) work by `caller.subject` and `caller.tenant` as for any caller.
- An unlinked organisation gives a null tenant, so every row rule that reads `caller.tenant` fails
  closed, and doors that need a tenant refuse. The first thing a new organisation does is the link.

#### 4. Links

The generator adds four commands to the `access` context of 0004 (which then exists also without
custom roles). The doors stay under `access/`; their events live in store contexts of their own
(`host-links`, `host-tenants`, `host-accounts`):

| Command                 | Called by                                                                           | Event                                                                         |
|-------------------------|-------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| `start-host-link`       | an app caller with an actor of `role-admins` and a tenant, with an own-source token | `host-link-started` (link id, tenant, host, kind `tenant`, expires)           |
| `complete-host-link`    | a host caller for whom the host's `admin` rule is true, with `{ code }`             | `host-tenant-linked` (host, organisation, tenant)                             |
| `start-account-link`    | any app caller with an own-source token                                             | `host-link-started` (link id, subject, tenant, host, kind `account`, expires) |
| `complete-account-link` | a host caller, with `{ code }`                                                      | `host-account-linked` (host, host user, subject, the tenant the start recorded) |

and `unlink-host-tenant` (role-admins of that tenant) and `unlink-host-account` (the person or a
role-admin) with their events.

- The code is 8 random characters from the alphabet HOST_LINK_ALPHABET (20 consonants, as RFC 8628
  suggests), shown as `XXXX-XXXX`, read without case, hyphens or spaces. It is valid
  `HOST_LINK_CODE_MS`, single use, stored only as its hash in PostgreSQL (`host_link_codes`), and
  never in an event or a log: not even its hash goes into an event, since a short code's hash is
  found by trying every code.
- The two complete doors take a rate limit of HOST_LINK_RATE by default (the 1002 rate limits
  amendment), so a code cannot be guessed in its ten minutes.
- An account link joins two accounts of the same customer only: `complete-account-link` is refused
  (`403 ACCESS_DENIED`) unless the host organisation is linked to the tenant the person had when
  they started the link (both null in an app without tenants).
- So a tenant link needs two proofs: an admin of the app tenant made the code, an admin of the host
  organisation used it. Neither side alone can pull the other's people into its tenant.
- A host organisation links to one app tenant; a second `complete-host-link` for it is `409
  CONFLICT`, `details.errorCode` `HOST_TENANT_LINKED`. An app tenant may link several organisations.
- A wrong, used or expired code, and a code of another host or kind, is `401`, `details.errorCode`
  `TOKEN_INVALID` (R15-26's answer). On a complete door a token of the own source is `403
  ACCESS_DENIED`, and a host token without an organisation is `403` on `complete-host-link` before
  the code is read.
- The links are read models of the `access` context (`host-tenants`, `host-accounts`), applied before
  the link command answers (the bounded wait of 0004 section 6).
- The commands refuse acting-as, like every command of `access`.

#### 5. Framing

A host shows the app in a frame. The app allows that only when `FRAME_ANCESTORS` lists the host's
origins ([1002 amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing) section 6). A model with `hosts`
and no `FRAME_ANCESTORS` starts, and `/health` says `framing: denied`, so the reason for a blank tab
is visible. The app never relies on cookies (R15-2), so the browser's third-party cookie rules
inside the frame do not break sign-in.

#### 6. The host activity feed (a channel of 0020)

A host's `feed` names an 0010 outbound call that posts to the host's activity feed API. A 0020
notification with the channel `host-feed: { host: chat }` delivers to each recipient whose subject
belongs to that host: an unlinked `chat:<user>` subject, or a linked subject with a
`host-accounts` row for that host. The call gets the holes `{user}` (the host user id) and
`{organisation}`, and the body fields `title`, `text` and `link` rendered by 0020: its `params` and
`body` `from` expressions read one value, `feed: {user, organisation, title, text, link, locale}`,
as a 0020 mail call reads `mail`. The call's `auth`
is the app's own credential at the host (an 0010 auth entry); calling on behalf of the user is out of
scope. Delivery, retries and `Idempotency-Key` are 0020's.

#### 7. Personal data (0003)

- A host user id is an opaque id: `none` data, like any subject.
- `forget` of a linked subject deletes its `host-accounts` rows after the forget write (retried,
  repeated at boot), so the host account is no longer that person. Tenant links hold no person and
  stay.
- The export of 0019 lists the person's account links (host, host user id, linked at).

#### 8. Conformance

A C4 scenario with two OIDC issuer containers (the app's own and a host whose issuer has a tenant
placeholder), keys the runner generates:

- a host token of an unlinked organisation passes a public door and gets `403` on a door with a row
  rule that reads the tenant;
- an app admin starts a link; a host user without the admin claim completing it is refused; a host
  admin completes it; the next host token's caller has the linked tenant;
- a host token whose `iss` names organisation A while its `tid` is B is `401`; an organisation not
  in `organisations` is `401`; an `act` claim is `401`;
- an account link makes the host caller's subject the app subject, and an event written through the
  host carries the app subject and `caller.host`;
- a second link of the same organisation is `409 HOST_TENANT_LINKED`; a used code is `401`;
- the app's own tokens still pass unchanged;
- a 0020 notification with `host-feed` reaches the mock feed with the host user id.

### What the generator compiles host platforms to

```
// before 0004's checks
src = sourceFor(unverifiedIss(token))                  // own, a host, or 401
claims = verify(token, keysOf(src))                    // 0011 rules, per source
if src.host:
    if src.tenantPattern and iss != fill(src.issuer, claims[src.tenantClaim]): return 401
    if claims.act: return 401
    user = claims[src.claims.subject]; org = claims[src.tenantClaim]
    caller = { subject: hostAccounts.get(src.name, user) ?? src.name + ":" + user,
               tenant: hostTenants.get(src.name, org),
               actors: mapped(claims) + src.actors + linkedAccountActors,
               host: { name: src.name, organisation: org, user } }
// then 0004's checks, unchanged
```

### How host platforms compose

- **0004.** The caller and every check after it; the `access` context gains the link commands;
  `caller.host` joins the metadata.
- **0011.** Each host is checked like an issuer, with its own key cache and health line.
- **0003.** Forget removes account links; host ids are `none`.
- **0010.** The feed is an outbound call.
- **0019.** The export lists account links.
- **0020.** The `host-feed` channel.
- **1002 amendment.** `FRAME_ANCESTORS`.
- **1003.** The catalog lists each host and its health; `/_dev` shows the links.
- **1004.** A second security scheme per host (`openIdConnectUrl` its discovery URL) beside the app's
  own; every gated operation accepts either.

### Backwards compatibility of host platforms

`auth.yaml` without `hosts` works as before. The caller metadata gains `host` only for events
written through a host.

### Out of scope for host platforms

- **Calling the host's APIs on behalf of the user** (an on-behalf-of token exchange). The feed uses
  the app's own credential.
- **The host side**: the app manifest, the tab's script that asks the host for a token, the host's
  admin consent. These are files of the product, not of the generated app.
- **Chat bots and message extensions** of a host (the app answering inside a chat).

- **Joining by e-mail**: accounts link by the short code only, never by a
  matching e-mail address, since a host's e-mail claim is not always verified by the host.

### Open points of host platforms

- **Several app tenants per host organisation** (a large customer with departments). One link per
  organisation for now.

### Constants of host platforms

| Name               | Value                                         |
|--------------------|-----------------------------------------------|
| HOST_LINK_CODE_MS  | 600 000 (ten minutes)                         |
| HOST_LINK_ALPHABET | `BCDFGHJKLMNPQRSTVWXZ`, 8 characters          |
| HOST_LINK_RATE     | `10/1h`, key `caller`, on both complete doors |

### Prior art for host platforms

- **Single sign-on for tabs in team chat platforms** (the tab asks the host for a token issued for
  the app's audience; the app validates it as an OIDC token).
- **Multi-tenant issuer validation**: an issuer URL with the tenant id in its path, checked against
  the token's tenant claim.
- **Device and account linking by short code** (RFC 8628 shows a code on one side and confirms it
  on the other).

## Validation

Errors, raised by the generator's lint (beside 0004 E5):

| Code | Rule                                                                    |
|------|-------------------------------------------------------------------------|
| E1   | `issuer` is not an absolute HTTPS URL or a `${ENV_NAME}` reference.     |
| E2   | A claim path in `claims` is empty or has an empty segment.              |
| E3   | Two hosts with one name; a name that is not lower-case letters and digits; a host issuer equal to the own issuer (host platforms amendment). |
| E4   | `{tenant}` more than once, or without `tenant-claim` and `discovery`.                                                                    |
| E5   | A host without `audience` or `claims.subject`; `actors` naming an actor that does not exist.                                             |
| E6   | `admin` is not one boolean 0002 expression over `claims`; a model with `hosts` and without `role-admins` on the domain (no one can start a tenant link). |
| E7   | `feed` naming no outbound call of 0010; a 0020 `host-feed` channel naming a host without `feed`.                                         |
| E8   | `logout.backChannel` outside `issuer` mode (early token end amendment). |
| E9   | `logout.backChannel` without `logout.clientId`.                         |

Warnings:

| Code | Rule                                                                                                                 |
|------|----------------------------------------------------------------------------------------------------------------------|
| W1   | A host with a `{tenant}` issuer and no `organisations` list: any organisation may sign in (host platforms amendment). |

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
- Several own issuers per app (a host of the host platforms amendment is an extra source, not a
  second own issuer).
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

The [host platforms amendment](#amendment-2026-12-15-host-platforms) is implemented in esdm-2-nimbus
0.6.0 (blueprint 0.6), on both event stores, with all codes. Its example is
[`examples/0011-host-platforms/`](../examples/0011-host-platforms/), and the C4 scenario
[`host-platforms.yaml`](../conformance/scenarios/host-platforms.yaml) runs it with the runner's own
issuer and a host issuer whose URL holds the tenant. The rules are R17-140 to R17-157 of the
blueprint; the `host-feed` channel (R17-156) is tested in the scenario of
[0020](0020-notifications.md). Not built yet: the account links in the export of 0019 (section 7).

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
- RFC 8628: https://www.rfc-editor.org/rfc/rfc8628
- [0019](0019-personal-data-export.md), [0020](0020-notifications.md)
