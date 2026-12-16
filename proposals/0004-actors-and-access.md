# ESDM Extension Proposal 0004: Actors and Access

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM); the second
  factor amendment added 2026-12-15, see *Implementation status*
- **Target:** a *convention* over the core `actor` kind: a command or query names who may run it,
  the generated app checks the caller's token, knows who the caller is, keeps each caller to their
  own rows, lets a customer define roles of their own, and lets a person act for another user.
  **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `command`, `query` and `domain` documents (annotations), the generated HTTP layer
  (the token check), the decide step (access rules), the query layer (row rules, amending 0008),
  the event metadata (who did it), and a generated `access` context (custom roles, acting sessions)
- **Related:** 0011 (keys from an OIDC issuer), 0008 (query constraints), 0002 (the expression
  language), 0010 (inbound routes), 1002 (refusals), 1003 (the console lists every door)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

Core ESDM models *who exists* (the `actor` kind) and leaves *who may do what* open: "whether an
actor is allowed to issue a given command is later expressed on the command". No generator reads
`actor` today, so every generated app serves every door to any caller, and each product builds its
own gate around it.

This proposal fills that seat. The generated API checks the caller itself, and it can also sign
people in, so a product needs neither hand-written login code nor an identity provider.

1. **A door names its actors**: `esdm-extensions.io/actors: customer, support-agent` on a command or
   query. A door without the annotation is public by intent, and the lint warns.
2. **The app verifies the token** (a JWT) and reads three things from it: the caller's id, the
   caller's tenant and the caller's roles. The claim names are configuration, not model.
3. **One refusal rule**: `401` for a missing or invalid token, `403` for a valid token that may not
   pass.
4. **`caller` is a value source** for 0002 expressions: `caller.subject`, `caller.tenant`,
   `caller.actors`. An access rule on a command can say `state.id = caller.tenant`; a row rule on a
   query can say `row.companyId = caller.tenant`. The client never sends the owner.
5. **Every event records who did it**: the caller's subject, tenant and, when acting for someone,
   the real person. Ids only, never names.
6. **Custom roles**: a customer defines roles of its own while the app runs (a name and the doors
   it opens). They are data with their own events, scoped to one tenant, and can never open more
   than the person who grants them can pass.
7. **Acting as another user**: a support person works as a customer. The check uses the
   customer's rights; every event names both people; a command can refuse this mode; a session's
   start and end are events.

8. **Own sign-in, optional**: register, sign in, refresh, sign out, change and reset a password,
   confirm an e-mail address. The app signs its own tokens; an identity provider (0011) is the
   other choice.

## The idea in one example

```yaml
kind: domain
name: directory
metadata:
  annotations:
    esdm-extensions.io/role-admins: company-admin
    esdm-extensions.io/acting-as: support-agent
---
kind: actor
name: company-admin
scope: { domain: directory, boundedContext: companies }
type: human
---
kind: actor
name: support-agent
scope: { domain: directory, boundedContext: companies }
type: human
---
kind: command
name: change-company-profile
scope: { domain: directory, boundedContext: companies, aggregate: company }
metadata:
  annotations:
    esdm-extensions.io/actors: company-admin, support-agent
    esdm-extensions.io/access: state.id = caller.tenant or "support-agent" in caller.actors
---
kind: command
name: delete-company
scope: { domain: directory, boundedContext: companies, aggregate: company }
metadata:
  annotations:
    esdm-extensions.io/actors: company-admin
    esdm-extensions.io/access: state.id = caller.tenant
    esdm-extensions.io/acting-as: refuse
---
kind: query
name: list-my-inquiries
scope: { domain: directory, boundedContext: inquiries }
metadata:
  annotations:
    esdm-extensions.io/actors: company-admin
    esdm-extensions.io/rows: row.companyId = caller.tenant
```

What the app does:

- No token: `change-company-profile` answers `401`.
- A company admin of company A changes company A: it passes. Company B: `403`.
- `list-my-inquiries` answers only company A's rows, whatever the client sends.
- A support agent acting for company A's admin changes the profile. The event records both people.
  The same session cannot delete the company: `403`.
- Company A's admin creates a role "editor" that opens `change-company-profile` and grants it to a
  colleague. The colleague passes that door for company A, and no other.

## Motivation

Every webapp answers "who is this and what may they do" before anything else. That is the one
answer the model cannot state today. Products with several customers need more than a fixed role
list: the customer's own roles, and support staff who can see what a customer sees. Each product
builds those by hand, differently, and the event history does not say who did what.

## Why a convention

The core names the seat ("on the command") and leaves the mechanics out. Annotations add the
meaning without a schema change; the rules are 0002 expressions, so there is no new language. The
custom roles and acting sessions are ordinary aggregates, events and read models the generator
emits, so they replay, show in the console and follow 1002 like any other part of the app.

## Specification

### 1. Doors and actors

A `command` or `query` may carry

```yaml
esdm-extensions.io/actors: company-admin, support-agent
```

- A comma list of `actor` names of the same domain. Actor names are unique in a domain (E4), so a
  role string in a token means one actor.
- Without the annotation the door is **public**. The lint warns (W1).
- A `system` actor may appear only on doors that a system calls (E1).

### 2. The token

The app reads its configuration from `auth.yaml` beside the 0010 wiring:

```yaml
auth:
  key: ${AUTH_PUBLIC_KEY}         # or issuer: ... (0011)
  audience: ${AUTH_AUDIENCE}      # required
  claims:
    subject: sub                  # default
    tenant: tenant                # the claim that names the caller's customer
    actors: roles                 # a string or a list of actor names
```

- `key` (a public key or a shared secret, from an env var), `issuer` (0011) or `issue` (own sign-in, section 10): exactly one.
- `audience` is required (E5): with a shared issuer, a token for another product must not pass.
- `claims` maps the three values to claim names. Defaults: `sub`, `tenant`, `roles`. A claim path
  with dots reads a nested claim (`realm_access.roles`).
- The `act` claim is never a role claim: it is the delegation claim of RFC 8693 (section 7).

Per request:

1. No `Authorization: Bearer` header: the caller is anonymous.
2. A token that fails the signature, `exp`, `nbf`, `iss` (with an issuer) or `aud` check: `401`
   `UNAUTHENTICATED`, whatever the door.
3. A valid token: `caller` is `{ subject, tenant, actors }` from the mapped claims. A missing tenant
   claim leaves `caller.tenant` null; a missing roles claim leaves `caller.actors` empty.

### 3. One refusal rule

| Case                                                                                | Answer                                                    |
|-------------------------------------------------------------------------------------|-----------------------------------------------------------|
| Missing token on a gated door, or an invalid token on any door                      | `401 UNAUTHENTICATED`                                     |
| Valid token, the caller passes neither the actor list nor a custom role (section 6) | `403 FORBIDDEN`, naming the door and the actors that pass |
| Valid token, the door's access rule is false (section 4)                            | `403 FORBIDDEN`, naming the door                          |
| Acting-as token on a door that refuses it (section 7)                               | `403 ACTING_AS_REFUSED`                                   |

All use the 1003 error shape. The order is fixed: token, actor list, acting-as mode, access rule,
then validation and the handler. A refusal writes nothing.

### 4. Access rules on commands

```yaml
esdm-extensions.io/access: state.id = caller.tenant
```

- One boolean 0002 expression over `caller`, `data` (the request) and `state` (the aggregate's
  current state; null on a create).
- It runs in the decide step, after the actor check, before guards (0001) and invariants (0002).
  It also runs before the check that the aggregate exists, so a refusal never tells a caller whether
  a foreign id exists.
- False is `403 FORBIDDEN`, not `409`: the caller may not do this, the state is not wrong.
- An answer that is not a boolean (null included) is an error of the expression: `500`, logged,
  never a pass.
- `caller` is a reserved name: a state field may not be named `caller` (E14), because guards and
  invariants read the state fields and `caller` side by side.
- A command sent by a policy or a process manager has no access rule check: the model wired it.

### 5. Row rules on queries (amends 0008)

```yaml
esdm-extensions.io/rows: row.companyId = caller.tenant
```

- One boolean 0002 expression over `row` (a read model row) and `caller`. The app applies it to
  every answer of the query, as a constraint the client cannot change or drop.
- The rule runs as a store filter, so its form is fixed (E7): parts joined by `and`, `or` and
  `not`, and each part that reads `row` compares one row field (`=`, `!=`, `<`, `<=`, `>`, `>=`,
  `in`, `list contains`) with values that do not read `row`.
- **Fails closed:** a part that reads `caller.*` is false for an anonymous caller (`caller.subject`
  null). So `row.owner = caller.tenant` never shows a row with a null owner to a public caller.
- Total counts, pages and facet counts (0009) count only the rows the rule lets through.
- A query parameter may not filter a field that the row rule reads (E6): the owner never comes
  from the client.
- A gated query that answers per caller is never cached by a shared cache: the app sends
  `Cache-Control: private` on it.

### 6. Custom roles

A customer defines roles of its own: a name and the doors the role opens. The model owns the list
of doors; a custom role picks from it.

**Who may manage them.** The domain names the actors that manage roles:
`esdm-extensions.io/role-admins: company-admin`. Without it, the app has no custom roles.

**The generated `access` context.** The generator emits one bounded context `access` with:

| Command       | Event                                         | Rule                            |
|---------------|-----------------------------------------------|---------------------------------|
| `define-role` | `role-defined` (tenant, role id, name, doors) | a name is unique per tenant     |
| `change-role` | `role-changed` (role id, doors)               |                                 |
| `remove-role` | `role-removed` (role id)                      | revokes every grant of the role |
| `grant-role`  | `role-granted` (tenant, role id, subject)     |                                 |
| `revoke-role` | `role-revoked` (tenant, role id, subject)     |                                 |

and a read model `role-grants` (tenant, subject, doors). The commands are open to the role-admin
actors only.

**Scope.** A role belongs to the tenant of the caller who defines it (`caller.tenant`). A caller
manages only roles of their own tenant. A role opens a door only for a caller of that tenant.

**The bodies.** A role names each door by its route, `<context>/<command or query>`
(`companies/change-company-profile`), so equal names in two contexts never share a grant. The client
names a new role's id, as it names any record's: `define-role` takes `{id, name, doors}` and answers
`{id}`; `change-role` takes `{id, doors}`, `remove-role` `{id}`, `grant-role` and `revoke-role`
`{roleId, subject}` (blueprint R15-82).

**Never more than the grantor.** A role may list only doors that the grantor can pass with their
own actors and roles at the moment of the command; `define-role`, `change-role` and `grant-role`
refuse with `403 FORBIDDEN` otherwise. A door marked `esdm-extensions.io/grantable: false` (a
platform door) cannot be in any custom role.

**The check.** A caller passes a door's actor list when the token names a listed actor, or when
`role-grants` holds a role of `caller.tenant` for `caller.subject` that opens the door. The access
rule (section 4) and the row rule (section 5) still apply.

**How fast a change takes effect.** `grant-role`, `revoke-role`, `change-role` and `remove-role`
answer only after the `role-grants` read model has applied their event (a bounded wait of 5
seconds; then `503 STORE_UNAVAILABLE` per 1002). After the answer, the next request sees the
change.

### 7. Acting as another user

A support person works with the rights of a customer, for example to see what the customer sees.

**The token.** The issuer puts the user acted for in `sub` (and their tenant and roles in the mapped
claims) and the real person in the RFC 8693 `act` claim: `"act": { "sub": "<real person>" }`. The
generated app never issues such a token; the product's sign-in does.

**Who may do it.** The domain names the actors: `esdm-extensions.io/acting-as: support-agent`.
Without it, the app refuses every token with an `act` claim (`401`).

**Sessions.** The `access` context has two more commands:

| Command        | Event                                                              | Rule                                                                                                |
|----------------|--------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| `start-acting` | `acting-started` (real subject, acted-for subject, tenant, reason) | called with the real person's own token, which must name an actor of `esdm-extensions.io/acting-as` |
| `end-acting`   | `acting-ended` (real subject, acted-for subject)                   | by the same person; after 8 hours the app ends the session itself                                   |

A token with an `act` claim passes only while a session for that pair is open. This is the check
that the real person may act at all, because the acting token carries only the acted-for user's
roles.

**The check.** The door uses the acted-for user's rights: actors, custom roles, access and row
rules. A command marked `esdm-extensions.io/acting-as: refuse` (change a password, delete an
account, grant a role) answers `403 ACTING_AS_REFUSED`. The commands of the `access` context refuse
acting-as by default.

### 8. Who did it: the event metadata

Every event written by a door carries, beside the existing correlation and causation:

| Field                | Value                                                     |
|----------------------|-----------------------------------------------------------|
| `caller.subject`     | the caller's subject, or null when anonymous              |
| `caller.tenant`      | the caller's tenant, or null                              |
| `caller.realSubject` | the real person when acting for another user, else absent |

An event written by a policy or a process manager carries `caller.system: <document name>` and
copies `caller` of the event that caused it, so the history leads back to the person. A command a
process manager sends when a timer fires has no causing event: its caller is `caller.system` only,
with `subject` and `tenant` null. Only ids are stored, never names or e-mail addresses (0003: an id
is `none` data).

A console reads it in the `metadata` field of a `/_dev/events` row (1003), beside the correlation
and causation (blueprint R15-83).

### 9. Inbound routes (0010)

An inbound route has no user token: its own token check stays 0010's, and the route sets the
caller from the wiring (`actor: payment-provider`, a `system` actor): `caller.system` is the route's
name, `caller.actors` is that one actor, `subject` and `tenant` are null. The route's command checks
its actor list against that actor and passes with it (E3); the event records `caller.system`.

### 10. Own sign-in

Instead of an identity provider (0011), the app can sign people in itself. Then it issues the
tokens that section 2 checks.

**In `auth.yaml`.** `issue` replaces `key` and `issuer`:

```yaml
auth:
  issue:
    privateKey: ${AUTH_PRIVATE_KEY}   # Ed25519; the public half is served as a key set
    accessMinutes: 15
    refreshDays: 30
  audience: directory
```

**In the model.** One aggregate is the account. Its create command is marked
`esdm-extensions.io/sign-in: register`, and its fields say what they are. A register command needs
`issue` in `auth.yaml` (E12):

| Field mark            | Meaning                                                                 |
|-----------------------|-------------------------------------------------------------------------|
| `x-sign-in: name`     | the sign-in name, usually the e-mail address; unique; `personal` (0003) |
| `x-sign-in: password` | the password; must be `secret` with `x-secret: hash` (0003)             |
| `x-sign-in: tenant`   | optional: the tenant claim of the account's tokens                      |
| `x-sign-in: actors`   | optional: the actor names of the account's tokens                       |

`esdm-extensions.io/sign-in-actors: company-admin` on the register command gives a new account its
first actors when the command sets none. Custom roles (section 6) need no token claim: the check
reads them from `role-grants`.

**The generated doors.** All are public, all answer in the 1003 error shape:

| Door                         | What it does                                                                                                    |
|------------------------------|-----------------------------------------------------------------------------------------------------------------|
| the register command         | stores the account (0003 puts the name and the password hash in their stores); a taken name is `409 NAME_TAKEN` |
| `POST /auth/sign-in`         | name and password in, an access token and a refresh token out                                                   |
| `POST /auth/refresh`         | a refresh token in, a new pair out; the old refresh token stops working                                         |
| `POST /auth/sign-out`        | ends the refresh token and every token issued from it                                                           |
| `POST /auth/change-password` | current and new password; ends every other session of the account                                               |
| `POST /auth/reset-request`   | a name in; always `202`, whether the name exists or not                                                         |
| `POST /auth/reset`           | a reset token and a new password; ends every session of the account                                             |
| `POST /auth/confirm`         | a confirmation token; marks the e-mail address as confirmed                                                     |
| `GET /.well-known/jwks.json` | the public key, so other services can check the tokens                                                          |

The bodies name their fields: `sign-in` `{name, password}`, `refresh` and `sign-out`
`{refreshToken}`, `change-password` `{currentPassword, newPassword}`, `reset-request` `{name}`,
`reset` `{token, password}` (one password only), `confirm` `{token}`. A door that hands nothing back
(`sign-out`, `change-password`, `reset`, `confirm`) answers `200` with `{ "ok": true }`, never `204`:
the client contract (1004 section 3) names `200` for a success.

**Rules.**

- **Passwords:** 10 to 128 characters, nothing else enforced (NIST SP 800-63B). Stored only as an
  Argon2id hash in the `secrets` row of the password field (0003 section 5); the sign-in account
  holds no copy of it.
- **Same answer for every failure:** an unknown name and a wrong password both answer
  `401 SIGN_IN_FAILED` and take the same time (the app checks a dummy hash for an unknown name).
- **Slow down guessing:** failures are counted per sign-in name and per client address. The check
  and the count are one atomic step (one SQL statement, or a row lock), so parallel tries cannot
  all pass the check before any of them is counted. After 5 failures in 15 minutes the key waits:
  the sign-in door answers `429 TOO_MANY_ATTEMPTS` with `Retry-After`, and the wait doubles with
  each further failure.
  - The **name** key only slows down: its wait doubles from SIGN_IN_WAIT_MS to SIGN_IN_MAX_WAIT_MS,
    a few minutes at most. A stranger who knows a name can never keep its owner out for longer
    than that, however many tries they send.
  - The **address** key may lock longer: it stops one source from guessing over many names. A
    success clears the name key.
  - The **client address** is the TCP peer. Only when the peer is in `TRUSTED_PROXIES` (a list of
    CIDR ranges, empty by default) is it the rightmost `X-Forwarded-For` entry that is not in the
    list. An IPv6 address counts as its /64. This is blueprint rule R15-71, and the sign-in
    slow-down uses the same function. Without it, every caller behind a proxy shares one key.
  - A slowed-down try runs no Argon2id hash.
- **Register is atomic:** the register command reserves the sign-in name before it writes, and a
  request that does not hold the reservation never sends the command. A lost race releases only
  its own reservation. So two parallel registers end with one account that can sign in and one
  `409`, never with an account that has an event but no sign-in row. The sign-in store is prepared
  at boot in every process that serves a door, so the first register after a start does not fail.
- **Mail limits:** the doors that send a mail (the register command, `/auth/reset-request`, and a
  resend of the confirmation where the app has one) send at most MAIL_PER_NAME mails per name and
  MAIL_PER_ADDRESS per client address in MAIL_WINDOW_MS. Above that the answer is the same as a
  normal answer and no mail goes out: a caller cannot tell a limited name from an unknown one.
  A successful `/auth/reset` also confirms the account. Its token came by mail, so it proves the
  mailbox, and an account whose confirmation mail was held back can still be confirmed.
- **Hashing load:** at most ARGON2_MAX_INFLIGHT Argon2id runs at once per process. A request above
  the cap waits up to ARGON2_QUEUE_MS, then answers `503 SERVICE_UNAVAILABLE` with `Retry-After`. So
  a flood of registers or sign-ins cannot push the process past its memory limit (each run holds
  19 MiB).
- **Refresh tokens** are random, stored only as a hash in the PostgreSQL table `sessions`, and
  rotate on every use. A refresh token used twice ends its whole family (a stolen token is detected).
- **Reset and confirmation tokens** are random, single use, stored as a hash, valid 30 minutes
  (reset) or 7 days (confirmation). The app hands them to a custom code stub
  `deliverSignInToken(account, purpose, token)`, which sends the mail. They never enter an event,
  a log, a read model or a `/_dev` answer. Until the product fills the stub, it posts
  `{account, purpose, token}` to `SIGN_IN_DELIVERY_URL` when that is set, else it logs one line
  without the token; a test reads the tokens at the address it sets.
- **Test clock:** with the console on, `/_dev/advance-clock` (1003 additions) ages every stored time
  of the sign-in tables by the same span, so waits, mail windows and token and session lifetimes
  run out as if that time had passed.
- **Unconfirmed accounts** may sign in. A door marked `esdm-extensions.io/needs-confirmed: true`
  refuses them with `403 NOT_CONFIRMED`. For the app's own tokens the state comes from the
  account's `confirmed_at` (PostgreSQL table `sign_in_accounts`); with `key` or `issuer` it comes
  from the token's `email_verified` claim, and only `true` counts.
- **The issuer:** the `iss` of the app's own tokens is its base URL, `APP_BASE_URL`, and the app
  checks it on every own token: a token with another `iss` is `401`.
- **A changed signing key:** `AUTH_ISSUE_KEY_OLD` holds the previous private key's public half.
  The app checks tokens with both keys and serves both in its key set, and signs only with the new
  one. An access token lives ACCESS_MS, so the old key can leave the setting one access token
  lifetime after the change; until then no signed-in person is signed out by a key change.
  Refresh tokens are opaque and survive a key change anyway.
- **What ends a live token at once:** every request with an own token reads, in one query, whether
  its session family lives, whether the account is confirmed, whether it is locked
  (`sign_in_accounts.locked_at`), and the account's current actors. A locked account answers
  `401` on its next request and cannot sign in or refresh; a lock ends every family. The token's
  actors claim is not trusted beyond that query: a changed actor list counts on the next request.
- **An absolute session limit:** a session family ends SESSION_MAX_MS after its first sign-in,
  however often it is refreshed. Then the person signs in again (RFC 9700 section 4.14: refresh
  tokens expire).
- **Acting as (section 7):** with own sign-in, `start-acting` answers an access token for the
  acted-for user with the `act` claim, valid until the session ends or 15 minutes pass. The answer
  is `{subject, accessToken, tokenType: "Bearer", expiresIn}`. The token lives as long as the real
  person's own session: a sign-out or a lock of either account ends it. A subject that has no
  account, or a locked one, answers `400 INVALID_INPUT` with the issue rule `account`.
- **Events:** the register command writes an ordinary event with the 0003 marks. A sign-in, a
  refresh, a failure, a password change, a reset and a confirmation write no event: the counters,
  sessions, tokens and the account's confirmation live in PostgreSQL, and the password hash in its
  `secrets` row.
- **Forget (0003):** forgetting the account's data subject deletes its sign-in account, sessions
  and tokens after the forget write, retried until done and repeated at boot.

### 11. Conformance

The C4 scenario `actors.yaml` uses fixed test keys the runner generates; no identity provider is
needed. It checks:

- no token on a gated door `401`, a token with a wrong `aud` `401`, a valid token with another actor
  `403`, the right actor `200`, a public door without a token `200`;
- an access rule: company A's admin changes company A (`200`) and company B (`403`);
- a row rule: the inquiries list answers only company A's rows;
- custom roles: a defined and granted role opens its door; after `revoke-role` answers, the next
  request is `403`; a role that lists a door the grantor cannot pass is refused;
- acting as: without a session the acting token is `401`; with an open session the acted-for
  user's door passes, and the event's metadata holds both subjects; a door marked `refuse` answers
  `403 ACTING_AS_REFUSED`; after `end-acting` the token is refused again;
- a policy's command carries `caller.system` and the triggering event's caller;
- own sign-in: register, sign in, call a gated door with the token (`200`), a wrong password and an
  unknown name both `401` with the same body, the sixth failure `429`, 20 parallel wrong passwords
  count as 20 and still leave the name's owner a wait of at most SIGN_IN_MAX_WAIT_MS, a forged
  `X-Forwarded-For` without `TRUSTED_PROXIES` does not change the address key, 200 parallel
  registers of one id leave one account that signs in, reset requests above MAIL_PER_NAME answer
  `202` and send nothing, a token with another `iss` is `401`, a token of the previous key passes
  with `AUTH_ISSUE_KEY_OLD`, a locked account's token is `401` on the next request, refresh rotates and a reused
  refresh token ends the family, sign-out ends the token, a reset token from the stub sets a new
  password and ends the old sessions, a second use of the reset token is refused, a door marked
  `needs-confirmed` refuses until `confirm`, and no event, log line or answer holds a password or a
  token.

The lint vectors cover E1 to E14, including a query parameter on a row-rule field (E6).

## Amendment (2026-12-15): second factor

A door can require a second factor in every token mode; own sign-in offers TOTP with recovery
codes, and passkeys as an option; an admin door locks an account; `actors: [anonymous]` marks a
door open on purpose; and two lint warnings flag doors that allow too much. No schema change. The
examples are [`examples/0004-second-factor/`](../examples/0004-second-factor/) (own sign-in) and
[`examples/0004-factor-claims/`](../examples/0004-factor-claims/) (`key` mode).

Without this amendment the gate reads no `amr` or `acr` claim, so a token from a password-only
login passes every door, and own sign-in has no second factor at all.

```yaml
kind: command
name: change-payout-account
metadata:
  annotations:
    esdm-extensions.io/actors: company-admin
    esdm-extensions.io/needs-factor: "true"
```

```yaml
auth:
  issuer: ${AUTH_ISSUER}
  audience: directory
  claims:
    factor: { acr: [urn:example:loa:2] }    # or amr: [mfa]
```

A token without that `acr` answers:

```
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="insufficient_user_authentication",
  error_description="A second factor is required", acr_values="urn:example:loa:2"

{"error":"UNAUTHORIZED","message":"change-payout-account needs a second factor","details":{"errorCode":"FACTOR_REQUIRED","door":"change-payout-account"}}
```

### 1. The door mark

- `esdm-extensions.io/needs-factor: "true"` on a gated command or query (E15 on a public door).
- The check runs after the rate check (1002 rate limits amendment section 3). A token that does not
  pass `claims.factor` (section 2) answers `401 FACTOR_REQUIRED` (`details.door`) with
  `WWW-Authenticate: Bearer error="insufficient_user_authentication", error_description="A second
  factor is required"`, plus `, acr_values="<the acr values, space separated>"` when the rule names
  `acr` (RFC 9470).
- An acting token (section 7) passes only when the token itself shows the factor: it was issued to
  the real person.
- A reaction has no token and is not checked.
- A door has a factor mark or a proof of work (1002), never both.

### 2. What counts as a factor

`claims.factor` in `auth.yaml` names one rule:

| Form              | Passes when                                    |
|-------------------|------------------------------------------------|
| `{amr: [values]}` | the token's `amr` list holds one of the values |
| `{acr: [values]}` | the token's `acr` string is one of the values  |

- Both keys, an empty list or a value that is not a string is E5.
- Default in `issue` mode: `{amr: [mfa]}`, because the app writes `amr` itself (section 3). In
  `key` and `issuer` mode there is none: a model with a `needs-factor` door and no `claims.factor`
  is E16. Providers differ in which claim they put into access tokens; the product picks the one
  its provider sends.
- Step-up by age (`max_age` and `auth_time` of RFC 9470) is not part of this amendment.

### 3. TOTP and recovery codes (own sign-in)

Every app with own sign-in serves these doors; TOTP is switched on per account. Each needs an own
token and refuses an acting token (`403 ACTING_AS_REFUSED`). Their checks run in this order: the
token, the rate limit, the `mfa` need of an enrollment (below), the acting token, the body fields,
then the state (`409`).

- `POST /auth/factor/totp/start` (no body) stores a new 20-byte secret as the `encrypt` secret
  `<aggregate>/<account>/totp-pending` and answers
  `{"uri": "otpauth://totp/<audience>:<sign-in name>?secret=<base32, no padding>&issuer=<audience>&algorithm=SHA1&digits=6&period=30"}`.
  While TOTP is on it is `409 FACTOR_ON`.
- `POST /auth/factor/totp/confirm {code}` checks the code against the pending secret, moves it to
  `<aggregate>/<account>/totp`, sets `sign_in_accounts.totp_step` to the step of the code, answers
  `{"recoveryCodes": [...]}` and ends every other session family of the account. Without a pending
  secret it is `409 FACTOR_OFF`.
- `POST /auth/factor/totp/remove {code}` with a current code deletes the secret, the recovery
  codes and `totp_step`, and ends every other session family (`409 FACTOR_OFF` while TOTP is off).
- `POST /auth/factor/recovery/renew {code}` with a current TOTP code answers a new set of recovery
  codes and deletes the old one (`409 FACTOR_OFF` while TOTP is off).
- A wrong code on confirm, remove or renew is `400 INVALID_INPUT` with the issue rule `code`, and
  counts one failure of the account's name in the slow-down of section 10. A `401` would make a
  client refresh its token; counting stops guessing with a stolen token.
- **Enrollment needs `mfa`.** On an account that already has a factor (TOTP on or a passkey), TOTP
  start, passkey registration and recovery renew need an own token whose `amr` holds `mfa`;
  otherwise `401 FACTOR_REQUIRED` with the header of section 1, before any state check. So an old
  password-only session cannot add a factor of its own.
- **TOTP** follows RFC 6238: HMAC-SHA1, 6 digits, a 30 s step from the Unix epoch, one step of
  drift either way. A code is accepted only for a step above `totp_step`, which is set to that step
  in the same statement (compare and set), so a code is never accepted twice, also not by two
  parallel requests.
- **Recovery codes.** Confirm and renew answer RECOVERY_CODES new codes, once: each 80 random bits
  as 16 lower case base32 characters (RFC 4648 alphabet) in four groups of four joined by `-`. They
  are stored as the SHA-256 of the code without `-`, spaces and case, in `sign_in_tokens` with
  purpose `recovery`, no expiry, single use. A code sent in is folded the same way.
- No event is written by any of these doors.

**Two steps at sign-in.** `POST /auth/sign-in` with the right password of an account with TOTP on
answers `401 FACTOR_REQUIRED` with `details.challenge` (32 random bytes as base64url, stored as
SHA-256 in `sign_in_tokens` with purpose `factor`, valid FACTOR_CHALLENGE_MS) and
`details.methods` `["totp", "recovery"]`. `POST /auth/sign-in/factor {challenge, code}` or
`{challenge, recoveryCode}` uses the challenge up on any try, right or wrong: one guess per
password entry.

- Right: the token pair of a sign-in.
- Wrong, unknown, used or expired: `401 SIGN_IN_FAILED`.
- **Counting** (the slow-down of section 10): the password step of an account with TOTP on gives
  its count back on the name and the address key, but does not clear the name's failures, so a
  known password does not reset a code-guessing slow-down. The factor step is checked and counted
  first like a sign-in; a right code clears the name and gives the address its try back. An
  unknown challenge counts under the address only. The Argon2id cap is not touched by this step.

**The token.** An own access token carries `amr` (RFC 8176): `["pwd"]` after a password only,
`["pwd", "otp", "mfa"]` after a TOTP code, `["pwd", "mfa"]` after a recovery code, `["swk", "mfa"]`
after a passkey. `sessions.amr` holds the list of the sign-in that started the family, written on
the family's first row; a refresh issues the same `amr`, and a family without one issues `["pwd"]`.

### 4. Passkeys (optional)

- `auth.yaml` `issue.passkeys: {rpId, origins}` switches them on; without it the doors do not
  exist. A missing `rpId`, an empty `origins`, or an origin that is not a bare origin is E17: each
  origin is `https`, or `http://localhost` (any port) only while `DEV_CONSOLE=true`, which boot
  checks (exit 78).
- Doors: `POST /auth/passkey/register-options` and `/auth/passkey/register` (own token, the rules
  of section 3), `POST /auth/passkey/sign-in-options` and `/auth/passkey/sign-in` (open). The
  options doors take the body `{}`.
- They follow the WebAuthn Level 3 ceremonies. `register-options` answers the creation options JSON
  itself: `rp {id, name}` (the name is the audience), `user {id, name, displayName}` (`id` is the
  base64url SHA-256 of the account id, the names are the sign-in name), `challenge`,
  `pubKeyCredParams` ES256 then RS256, `timeout` FACTOR_CHALLENGE_MS, `excludeCredentials`,
  `authenticatorSelection {residentKey: preferred, requireResidentKey: false, userVerification:
  required}`, `attestation: none`. `sign-in-options` answers `{challenge, rpId, timeout,
  userVerification: required, allowCredentials: []}`. `register` takes the credential's Level 3 JSON
  as its body and answers `{"credentialId": <base64url>}`; `sign-in` takes the assertion's JSON and
  answers the token pair with `amr` `["swk", "mfa"]`.
- A challenge is 32 random bytes, stored as SHA-256 in `sign_in_tokens` with purpose `passkey`,
  valid FACTOR_CHALLENGE_MS, used up on any try. A registration challenge belongs to its account;
  a sign-in challenge has the account `''`. Another account's challenge, or a challenge of the
  other ceremony, is refused. A `userHandle`, when sent, must be the handle of the credential's
  account.
- Only attestation `none` with an empty `attStmt` is taken; any other format, an RSA key below
  2048 bits or a COSE key other than ES256 (P-256) and RS256 is `400 INVALID_INPUT` with the issue
  rule `passkey` (path `response`).
- A sign-in checks the origin, the `rpId` hash, the UV flag, the signature and that the signature
  counter rose (or both are 0). The new counter is written with compare and set on the old one, so
  of two parallel assertions with one counter only one passes. A failure is `401 SIGN_IN_FAILED`.
  A passkey sign-in counts one try under the address key before its checks (the slow-down and
  `429 TOO_MANY_ATTEMPTS` of section 10); a success gives that try back.
- A passkey with user verification counts as a factor on its own. With attestation `none` the app
  cannot tell a hardware key, so it never claims `hwk`.
- A passkey is a row of `sign_in_passkeys` (`credential_id` key, `account`, `public_key` as COSE,
  `counter`, `transports`, `created_at`), never an event. The table exists in every app with own
  sign-in. A new passkey ends no other session.

**Forget** of the account deletes its passkeys, its `totp` and `totp-pending` secrets,
`totp_step`, and its `factor`, `recovery` and `passkey` tokens with the account (0003 section 7).

### 5. The account lock doors

- In `issue` mode with `role-admins` (section 6), the `access` context gets `POST
  /access/lock-account {account, reason}` and `POST /access/unlock-account {account, reason}`
  (`reason` 1 to 500 characters; empty is `400` with the rule `minLength`), open to the role-admin
  actors and refusing an acting token. Both answer `{"account": <id>}`.
- The account must be in `sign_in_accounts` with the caller's tenant; else `403 ACCESS_DENIED`
  (`details.door` `lock-account` or `unlock-account`) with the same body for an unknown and a
  foreign account.
- `lock-account` writes `account-locked {account, reason}` on the tenant's stream of the `access`
  context (one subject per tenant, as roles), then sets `locked_at` and ends every session family
  of the account; the lock check of section 10 refuses its tokens on their next request.
  `unlock-account` writes `account-unlocked {account, reason}` and clears `locked_at`.
- In `key` and `issuer` mode there are no lock doors: the app does not know an account's tenant.
  The provider locks the account, and the not-before row of the 0011 early token end amendment
  ends live tokens.

### 6. Open on purpose, and warnings on open doors

A door without `actors` is open. `actors: [anonymous]` says it is open on purpose: the actor
`anonymous` matches every caller, with or without a token, and the door gets no W5.

| Code | Rule                                                                                                                                                                                                                                                                                                 |
|------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| W4   | A command whose event ends a record (a forget command, an event named in `endEvents`, or an event a state machine (0001) leads into a final state) is public, or its actor list holds every actor of the domain while it has no access rule. Raised only when the model uses this proposal, like W5. |
| W5   | A command that writes events and has neither an actors annotation nor a caller of its own (no route, no reaction, no timer). Raised only when the model uses this proposal (an actor, a gated door or `actors: [anonymous]`). The register command of own sign-in is open by design and gets none.   |

Both are warnings: a public form that ends a record can be intended.

### 7. Conformance

Four C4 scenarios on both targets:

- [`factor-claims.yaml`](../conformance/scenarios/factor-claims.yaml) (`key` mode, runner tokens):
  `amr: ["pwd"]` on a `needs-factor` door is `401 FACTOR_REQUIRED` with the RFC 9470 header;
  `["pwd", "mfa"]` passes; an acting token passes only when it shows the factor itself.
- [`second-factor.yaml`](../conformance/scenarios/second-factor.yaml) (own sign-in): TOTP start and
  confirm; a sign-in answers the challenge; the right code answers a pair whose `amr` holds `mfa`;
  the same code twice passes once; a recovery code works once; renew voids the old set; failures
  count into the slow-down; enrollment without `mfa` is refused.
- [`passkeys.yaml`](../conformance/scenarios/passkeys.yaml): register and sign in with a software
  authenticator; a replayed challenge is refused.
- [`account-lock.yaml`](../conformance/scenarios/account-lock.yaml): `lock-account` ends a live
  token at the next request and refuses sign-in; `unlock-account` restores it; another tenant's
  account is `403`.

### Constants of the second factor

| Name                | Value                                                                                              |
|---------------------|----------------------------------------------------------------------------------------------------|
| TOTP_PARAMS         | HMAC-SHA1, 6 digits, 30 s step, drift 1 step, secret 20 bytes                                      |
| FACTOR_CHALLENGE_MS | 300 000 (5 min), also the passkey ceremony                                                         |
| RECOVERY_CODES      | 10 codes of 80 bits, 16 base32 characters each                                                     |
| FACTOR_HEADER       | `Bearer error="insufficient_user_authentication", error_description="A second factor is required"` |

### How the second factor composes

- **0003.** The TOTP secrets are `encrypt` secrets under the key ring; forget erases every factor
  datum. An app with own sign-in needs `SECRETS_KEY` also when the model keeps no `encrypt`
  secret.
- **0011.** In issuer mode the provider runs the factor; the app reads the claim.
- **1002.** The factor and passkey doors take rate limits; `auth/sign-in/factor` and
  `auth/passkey/sign-in` may take a proof of work.
- **1004.** Every `needs-factor` operation lists `401 FACTOR_REQUIRED`; `/auth/sign-in` answers
  `401` as `anyOf [Error, FactorChallenge]`; the component `TokenPair` is shared.

### Backwards compatibility of the second factor

A model without `needs-factor` behaves as before. An own token of 0.4 has no `amr` and does not pass
a `needs-factor` door; a session family started before carries on as `["pwd"]`. Accounts without a
factor sign in as before.

### Out of scope for the second factor

- SMS codes (phishable and weak) and e-mail codes as a factor: the inbox already resets the
  password.
- A required factor for every account of a tenant.
- Social sign-in: an identity provider (0011).

### Prior art for the second factor

- **RFC 6238 (TOTP)** and **RFC 4226 (HOTP)**.
- **RFC 8176**: the `amr` values `pwd`, `otp`, `hwk`, `swk`, `mfa`.
- **RFC 9470 (OAuth 2.0 Step-Up Authentication Challenge)**: `insufficient_user_authentication`,
  `acr_values`.
- **WebAuthn Level 3** (W3C) and FIDO2 passkeys.
- **NIST SP 800-63B** and the **OWASP Multifactor Authentication Cheat Sheet**.

## Validation

Errors:

| Code | Rule                                                                                                                                                                                                                                  |
|------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | The actors annotation names no actor of the domain, or a `system` actor on a door no system calls.                                                                                                                                    |
| E2   | The annotation is `*` or empty.                                                                                                                                                                                                       |
| E3   | An inbound route (0010) names an actor that does not exist, or that its command's actor list does not include.                                                                                                                        |
| E4   | Two actors of one domain have the same name.                                                                                                                                                                                          |
| E5   | `auth.yaml` has no `audience`, or not exactly one of `key`, `issuer` and `issue`; or `claims.factor` is not exactly one of `{amr: [...]}` and `{acr: [...]}` with a non-empty list of strings (second factor amendment).              |
| E6   | A query parameter filters a field that the query's row rule reads.                                                                                                                                                                    |
| E7   | An access or row rule is not one boolean 0002 expression, or reads a name other than `caller`, `data`, `state` (access) or `row`, `caller` (rows); or a row rule has a part the query layer cannot run as a store filter (section 5). |
| E8   | `role-admins` or `acting-as` on the domain names an actor that does not exist.                                                                                                                                                        |
| E9   | `acting-as: refuse` on a door while the domain has no `acting-as` actors.                                                                                                                                                             |
| E10  | A `sign-in: register` command without exactly one `x-sign-in: name` and one `x-sign-in: password` field, or more than one register command in a domain.                                                                               |
| E11  | An `x-sign-in: password` field that is not `secret` with `x-secret: hash`, or an `x-sign-in: name` field that is not `personal`.                                                                                                      |
| E12  | A `sign-in: register` command while `auth.yaml` does not hold `issue`.                                                                                                                                                                |
| E13  | A model aggregate named `access` while the domain has `role-admins`, or named `acting` while it has `acting-as`: the names of the app's own contexts.                                                                                 |
| E14  | A state field named `caller`.                                                                                                                                                                                                         |
| E15  | `needs-factor` on a public door, or a value other than `"true"` or `"false"`.                                                                                                                                                         |
| E16  | `needs-factor` on any door while `auth.yaml` holds `key` or `issuer` and no `claims.factor`.                                                                                                                                          |
| E17  | `issue.passkeys` without `rpId`, with no `origins`, or with an origin that is not a bare `https` origin or `http://localhost` (dev mode only, checked at boot).                                                                       |

Warnings:

| Code | Rule                                                                                                                                                                       |
|------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| W1   | A command or query without an actors annotation: public by intent. Raised only when the model uses this proposal (a gated door or an actor).                               |
| W2   | A gated query that answers rows of every tenant (no row rule) while the token config maps a tenant claim.                                                                  |
| W3   | `auth.yaml` holds `issue` while no command is marked `sign-in: register`: no account can be made.                                                                          |
| W4   | A command that ends a record is public, or open to every actor without an access rule. Raised only when the model uses this proposal (second factor amendment, section 6). |
| W5   | A command that writes events without an actors annotation and without a caller of its own (second factor amendment, section 6).                                            |

## What the generator compiles it to

```
// per request, before anything else
caller = verify(request.bearer, auth)            // 401 on a bad token
if caller.realSubject and not sessions.open(caller.realSubject, caller.subject): return 401
if door.actors:
    if caller is anonymous: return 401
    if not (caller.actors ∩ door.actors or roleGrants.opens(caller, door)): return 403
    if caller.realSubject and door.actingAs == refuse: return 403 ACTING_AS_REFUSED
// in decide
if door.access and not feel(door.access, { caller, data, state }): return 403   // before "not found"
// in the query layer
rows = readModel.find(params and door.rows(caller))
// on every event the door writes
event.metadata.caller = { subject, tenant, realSubject? }
```

## How it composes

- **0002.** `caller` and `row` are new value sources; the rules are plain 0002 expressions.
- **0008.** The row rule is a fixed constraint beside the client's parameters (section 5).
- **0009.** Facet counts count only the rows the row rule lets through.
- **0001 / 0007.** The access rule runs before guards and boundaries.
- **0003.** Subject ids in the metadata are `none` data; a person's data stays in their chain.
- **0010.** Inbound routes set a system caller from the wiring.
- **0011.** Keys from an OIDC issuer instead of a fixed key; the other choice to own sign-in (section 10).
- **Custom code.** `deliverSignInToken` is a stub the product fills in.
- **1002.** A refusal writes nothing; the bounded wait of section 6 answers `503` like any store wait.
- **1003.** The catalog lists, per door, its actors, access rule, row rule and acting-as mode.
- **1004.** The OpenAPI document lists `401` on every operation, `403` on every gated operation,
  and the `bearerAuth` scheme.

## Backwards compatibility

A model without the annotations generates the same open app as today and lints as before: W1
applies only to a model that uses this proposal (a gated door or an actor). Events gain the
`caller` metadata; readers that ignore unknown metadata are unaffected.

## Out of scope

- Social sign-in: use an identity provider (0011).
- Sending the mails of section 10: a stub; the mail text is the product's.
- Spam protection beyond rate limits and the proof of work of the
  [1002 amendment](1002-runtime-contract.md#amendment-2026-12-15-rate-limits-and-framing).
- Roles across tenants, and a custom role that spans several tenants.
- Field-level access (hiding single fields of a row): a read model per audience does that today.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The example
[`examples/0004-actors/model/`](../examples/0004-actors/model/) and the C4 scenario
[`conformance/scenarios/actors.yaml`](../conformance/scenarios/actors.yaml) cover sections 1 to 8;
[`examples/0004-sign-in/`](../examples/0004-sign-in/) and
[`conformance/scenarios/sign-in.yaml`](../conformance/scenarios/sign-in.yaml) cover section 10.
Section 5 amends [0008](0008-query-parameters.md#amendment-2026-12-14-row-rules). The rules are
R15-1 to R15-28, R15-57, R15-62, R15-69 to R15-73, R15-79, R15-80, R15-82, R15-83 and R15-91 to R15-94 of the
[blueprint](../blueprint/BLUEPRINT.md).

The [second factor amendment](#amendment-2026-12-15-second-factor) is implemented in
esdm-2-nimbus 0.5.0 (blueprint 0.5), on both event stores, with all codes. Its examples are
[`examples/0004-second-factor/`](../examples/0004-second-factor/) and
[`examples/0004-factor-claims/`](../examples/0004-factor-claims/); the C4 scenarios
[`second-factor.yaml`](../conformance/scenarios/second-factor.yaml),
[`factor-claims.yaml`](../conformance/scenarios/factor-claims.yaml),
[`passkeys.yaml`](../conformance/scenarios/passkeys.yaml) and
[`account-lock.yaml`](../conformance/scenarios/account-lock.yaml) cover its section 7. The rules
are R16-35 to R16-46 of the blueprint.

## Prior art

- **RFC 7519 (JWT)** and **RFC 8693 (token exchange)**: the token and its `act` delegation claim.
- **NIST SP 800-63B** and **OWASP ASVS chapter 2**: password length, no composition rules, slow-down
  on failures, refresh token rotation with reuse detection.
- **RFC 9700 (OAuth 2.0 Security Best Current Practice)**, section 4.14: refresh token rotation,
  reuse detection and an end to every refresh token.
- **RFC 7239** and the common `X-Forwarded-For` practice: trust a forwarded address only from a
  known proxy, take the rightmost untrusted entry.
- **OWASP Authentication Cheat Sheet**: account lockout that a stranger cannot use as a denial of
  service.
- **Zanzibar (Google):** relations between subjects and objects; the access and row rules are the
  same idea in model language.
- **Keycloak, Zitadel, Auth0:** issuers that put roles and organisation ids into claims and support
  impersonation tokens; `claims` maps their names.
- **PostgreSQL row-level security:** a fixed rule applied to every read; section 5 is the same at
  the query layer.

## References

- ESDM core schema, `actor` kind: https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- RFC 8693, section 4.1 (`act`): https://www.rfc-editor.org/rfc/rfc8693
- [0002](0002-feel-rule-expressions.md), [0008](0008-query-parameters.md),
  [0010](0010-external-systems.md), [0011](0011-oidc-verification.md),
  [1002](1002-runtime-contract.md), [1003](1003-domain-console-contract.md)
- Second factor: [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238),
  [RFC 8176](https://www.rfc-editor.org/rfc/rfc8176),
  [RFC 9470](https://www.rfc-editor.org/rfc/rfc9470.html),
  [WebAuthn Level 3](https://www.w3.org/TR/webauthn-3/); [0003](0003-data-classes.md),
  [1004](1004-client-contract.md)
