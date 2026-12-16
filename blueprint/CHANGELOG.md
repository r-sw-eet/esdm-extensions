# Blueprint changelog

Newest first. Each version lists the rules it added and the gap each one closed, grouped by the round in which they were
found. The rules themselves are in [BLUEPRINT.md](BLUEPRINT.md), their cases in [tests.md](tests.md).

## esdm-2-nimbus 0.6.1 (2026-12-16)

A patch of the generator alone (change rule 7). The blueprint stays at 0.6.0, no test ID changes.

**Fixed**

- 0004, own sign-in: `start-acting` answered no token, so nobody could act for a user. It now answers an access token
  with the `act` claim for 15 minutes.
- 0012: a file field with the data class `personal` answered 403 to everyone, its owner included.
- 0009: a row without a point was stored at 0,0 and got a distance. Its coordinates are now `null`, also in
  `openapi.json`, and it sorts last.
- 0010: a declared call without a template sent the reference of a personal value, not the value.
- 0005: a mapped field that can be `null` and has a default did not compile. The default now stays when the mapping
  gives `null`.
- 0004: a `rows` rule with `and` on a read model with a file column did not compile.
- 0010: a capability named like something the calls module already uses, such as `send`, did not compile. Its function
  now has the name of the system in front.
- 1003: the timers of a process manager follow `advance-clock`.
- 0017: a `pattern` on a typed field warned as not checked although it is checked.
- The lookup that a file read makes has an index.

**New findings of the gates**

- Error: a state field named `status` on an aggregate that has a state machine. It did not compile before.
- Error 0012-E1: an upload annotation on an item of a list or on a nested property. It was ignored before.
- Warning: a default in an event that never applies, because the state has a field of the same name.
- Warning: a projected event of another aggregate that writes the row of its own id.
- Warning: a read model column that no projected event has, such as a count that only the prose of a rule names.

**Before you update**

- A read model with `geo-point` that already holds rows at 0,0 needs a rebuild.
- A client that reads coordinates must accept `null` where the event may lack them.
- A filter that asks for `row.lat != 0` to find rows with a point must ask for `row.lat != null`.
- A model with a state field `status` beside a state machine must rename the field.
- A person with the `acting-as` actor can act as every account of the app. Give that actor to few people.

## 0.6.0 (2026-12-15)

Built by esdm-2-nimbus only. The other six generators stay at 0.3.1 (change rules 2 and 8); they read this repository at
the tag `v0.3.1`, and every new test carries since 0.6.0.

### Release notes for the generators

**New**

- [0013 Recurring Jobs](../proposals/0013-recurring-jobs.md), [0014 Mail Content](../proposals/0014-mail-content.md),
  [0015 Outbound Webhooks](../proposals/0015-outbound-webhooks.md), [0016 Live App Events](../proposals/0016-live-app-events.md),
  [0018 Model Versioning](../proposals/0018-model-versioning.md), [0019 Personal Data Export](../proposals/0019-personal-data-export.md),
  [0020 Notifications](../proposals/0020-notifications.md), [1005 Custom Code Stubs](../proposals/1005-custom-code-stubs.md),
  [1006 Runtime Telemetry](../proposals/1006-runtime-telemetry.md) with its security signals,
  [1007 Agent MCP Server](../proposals/1007-agent-mcp-server.md), the export amendment of 0008 (with the background
  exports it shares with 0019), the bulk import amendment of 1004 and the host platforms amendment of 0011 are built
  completely in esdm-2-nimbus 0.6.0, on both event stores.
- Two generator options: `telemetry: signals` (1006) and `mcp: true` (1007). Without them, and without a feature of 0.6
  in the model, the app is the app of 0.5.
- 1003: `POST /_dev/run-schedule` and `GET /_dev/schedules` (0013). In dev mode the app clock is shared between
  processes: `advance-clock` reaches the worker too, so schedules, delivery retries and job expiry follow it.
- Generated apps use @nimbus-cqrs 3.0.0 from npm (`npm:@nimbus-cqrs/{core,hono,mongodb}@^3.0.0`; JSR stops at 2.5.0).
  `@nimbus-cqrs/utils` is gone, and every module imports `getEnv` from `@nimbus-cqrs/core`. The app pins the MongoDB
  driver `npm:mongodb@7.10.0` and hono `^4.13.7`. `security-waivers.yaml` ships with `waivers: []`.
- The SBOM lists the embedded PDF font (Noto Sans Regular 2.015, OFL-1.1) as a file component; the app ships its licence
  as `licenses/NotoSans-OFL.txt`.
- Their examples are in [examples/](../examples/README.md), their conformance scenarios in
  [conformance/](../conformance/README.md), the vectors of 0.6 in [vectors/0.6/](vectors/README.md).

**Before you update**

- The library lines of the import map change (see above), and so does the module that `getEnv` comes from. An app
  regenerated with 0.6.0 differs from its 0.5 build in these lines also when the model uses nothing of 0.6.
- A model whose system actor is on a door no inbound route calls was refused by 0004-E1; with a schedule it is now valid.
  Nothing else changes for a model without the new constructs.
- A model with notifications needs PostgreSQL on both targets, and `SECRETS_KEY` when it has a push or chat channel; a
  push model needs `PUSH_VAPID_PRIVATE_KEY` and `PUSH_VAPID_SUBJECT`. Set `APP_BASE_URL` so notification links are
  absolute outside the app.
- An EventSourcingDB app that uses `delivers`, `export`, `personal-export` or `hosts` needs PostgreSQL.
- Webhook URLs must be `https` and public; a receiver inside the deployment's network goes into WEBHOOK_PRIVATE_HOSTS.
- The first run of the 0.6 generator on a model with a `versions` document writes `model/versions.lock.json`. Commit it:
  it is what lets the next run tell a breaking change.
- `modules.json` of every app lists the seventeen modules of 0.6 (1001, M35 to M51), with empty `files` and `functions`
  where the app does not use one. This is the one other change in an app that uses nothing of 0.6.
- The annotations `export`, `import` and `personal-export` no longer warn as unknown.
- A model that has a document annotated `esdm-extensions.io/custom` from an older experiment now gets a stub pair.
- With `telemetry: signals` every log line of the app is JSON (`LOG_FORMAT=json`).
- The other six generators stay at 0.3.1.

**Fixed**

- R15-51, feature flags from FLAGS_URL: one isolate per process reads the flags and hands them to every HTTP worker. In
  0.5.0 each isolate polled on its own, so after a flag change a door could answer for the old value until its own next
  poll, up to FLAG_POLL_MS later than another door of the same process.

**Known limits**

- Staff without a tenant see no tenant's events on the webhook and stream doors (they fail closed); a support stream across
  tenants needs a rule of its own.
- Recipients who never used the app stay out of the notification directory.
- The audit doors are not MCP tools; an agent reads the history over HTTP. One app tenant per host organisation.
- Splitting or merging events, steps inside list items and versions per tenant stay out of scope of 0018.

### Contract

- **Change rules 2 and 8** extend the exemption to 0.6; the gate adds every ID and scenario of 0.6.
- **Section 2 and section 4** have a part "From 0.6" with the new refusals and constants; the new **section 13** holds the
  tables of 0.6. The dev console part says how the dev clock is shared between processes.
- **tests.json** gives each test of 0.6 `since` 0.6.0. The vector files of 0.6 live in `vectors/0.6/`, read by the unit
  tests of their rules.

### Round 17: blueprint 0.6

The proposals behind each group are named; each rule closes the gap after it.

- R17-1 to R17-3 and R17-139, the generator (1001): the new lints, the modules of `modules.json`, and an app without a
  feature of 0.6 that must stay the app of 0.5.
- R17-4 to R17-15, recurring jobs (0013): a command could run only when a caller or an event sent it, never on a time.
- R17-16 to R17-22, mail content (0014): the words of a mail lived in code or in the provider, not beside the model.
- R17-23 to R17-48, notifications (0020): nobody was told when something happened, neither in the app nor by mail, push or
  chat.
- R17-49 to R17-66 and R17-186, outbound webhooks (0015): another system learned of an event only by asking again and
  again, and a receiver that stayed down could grow the queue without end.
- R17-67 to R17-77, live app events (0016): a client saw a change only after a reload.
- R17-78 to R17-89, runtime telemetry (1006): a trace ended at the door, and attacks on sign-in, limits and uploads were not
  counted.
- R17-90 to R17-107, model versioning (0018): a change of an event or a door broke the stored events or every client.
- R17-108 to R17-120, export (0008): a list could be read only page by page, never as one file.
- R17-121 to R17-129, personal data export (0019): a person could not get the data the app holds about them.
- R17-130 to R17-138, bulk import (1004): records could be entered only one request at a time.
- R17-140 to R17-157, host platforms (0011): an app opened inside a team chat or an office suite needed a second sign-in.
- R17-158 to R17-171, custom code stubs (1005): code beside the model was overwritten by the next generation.
- R17-172 to R17-185, the MCP server (1007): an agent could use the app only through hand-written tools.

## 0.5.0 (2026-12-15)

Built by esdm-2-nimbus only. The other six generators stay at 0.3.1 (change rules 2 and 8); they read this repository at
the tag `v0.3.1`, and every new test carries since 0.5.0.

### Release notes for the generators

**New**

- The rate limits and framing amendment of 1002 (rate limits, framing and a proof of work challenge), the key ring and
  restore amendment and the audit log amendment of 0003, the second factor amendment of 0004 (TOTP, recovery codes,
  passkeys and the lock doors), the early token end amendment of 0011, the safe downloads and scan amendment of 0012,
  [1008 Security Test Set](../proposals/1008-security-test-set.md) and [1009 Production Setup](../proposals/1009-production-setup.md)
  are built completely in esdm-2-nimbus 0.5.0, on both event stores.
- 1003: `POST /_dev/advance-clock` takes `{seconds}` and moves one app clock that every rule of 0.5 that measures time
  reads, the token checks included while the console is on.
- 0004: `actors: [anonymous]` marks a door that is open on purpose; it gets no lint warning.
- Every app gets a software bill of materials in its image, `deno task audit` against it, and the production files of
  1009 (`compose.prod.yaml`, `Caddyfile`, backup and restore test).
- Their examples are in [examples/](../examples/README.md), their conformance scenarios and the security set in
  [conformance/](../conformance/README.md), the vectors of 0.5 in [vectors/0.5/](vectors/README.md#the-files-of-05).

**Before you update**

- In an app with a runtime part of 0.5 every answer carries `X-Frame-Options: DENY` and `frame-ancestors 'none'`. A
  deployment that framed the app sets `FRAME_ANCESTORS` first.
- A file other than an image downloads as an attachment, also a PDF, and every file answer carries
  `Cross-Origin-Resource-Policy: same-origin`; a public file that other sites embed needs `FILES_CORP=cross-origin`.
- The boot check of the key ring (R16-24) refuses a `SECRETS_KEY` that does not open the stored rows. Check the key before
  the update; move to the new row format with `ops rekey` after it.
- An app in `issue` mode needs a `SECRETS_KEY` that decodes, also when the model keeps no `encrypt` secret: the TOTP
  secrets are sealed with it. `ops migrate` no longer needs the key.
- An EventSourcingDB app with an audit door or a back-channel logout needs PostgreSQL.
- `ops forgotten-export` and `ops forgotten-import` read and write only `OPS_FILES_DIR` (default `/app/ops-files`).
- The conformance runner expands `{repeat, times}` in every scenario body. The public scenario `data-classes` step
  `too-long` now sends 10 001 characters and expects rule `maxLength`; its golden answer changed with it.
- The other six generators stay at 0.3.1.

**Known limits**

- Rate buckets and used challenges are counted per API process; a shared store comes later.
- The golden answers of the 0.5 scenarios are recorded from esdm-2-nimbus alone, the one generator at 0.5.
- An index for values that may occur only once still waits for a measured prototype.

### Contract

- **Change rules 2 and 8** extend the exemption to 0.5; the release gate adds the 1008 set in `generate` mode.
- **Section 2 and section 4** have a part "From 0.5" with the new refusals and constants; the exit codes name the new
  `ops` verbs; the new **section 12** holds the tables of 0.5.
- **tests.json** gives each test of 0.5 `since` 0.5.0. The five vector files of 0.5 have shapes of their own and live in
  `vectors/0.5/`, read by the unit tests of their rules.

### Round 16: blueprint 0.5

The proposals behind each group are named; each rule closes the gap after it.

- R16-1 to R16-3, the order of refusals, the client contract and PostgreSQL (1002, 1004, 0003): the new checks needed a
  place in the order, a client could not know the new answers, and an audit or logout app had nowhere to keep its rows.
- R16-5 to R16-12, rate limits (1002): any caller could send any number of requests to any door.
- R16-13 and R16-14, framing (1002): an answer of the app could be framed by another site.
- R16-15 to R16-19, the challenge (1002): an open door such as register could be scripted at no cost.
- R16-20 to R16-25, the key ring (0003): `SECRETS_KEY` could not be changed without losing every sealed value.
- R16-26 and R16-27, forget after a restore (0003): a restore brought back the personal data of forgotten people.
- R16-28 to R16-34, the audit log (0003): nobody could see who changed a record, or what one user did.
- R16-35 to R16-42, R16-44 and R16-45, the second factor and the lock doors (0004): a password alone opened every door, and
  an admin could lock an account only on the server.
- R16-43, passkeys (0004): the app's own sign-in had no phishing-resistant factor.
- R16-46, lint warnings (0004): a door that ends records could be public without a word.
- R16-47 to R16-49, early token end (0011): a provider token of a forgotten or logged out person stayed valid until its
  `exp`.
- R16-50 to R16-52, safe downloads and the scan (0012): an uploaded file could run in the app's origin, and an infected file
  was stored and served.
- R16-53 to R16-55, the security set (1008): nobody could tell which packages an app ships, and the security properties were
  not checked from outside.
- R16-56 to R16-62, the production setup (1009): an app had only a dev compose file, no backup and no tested restore.
- R16-4 and R16-63, the generator (1001): the lints of the new proposals and the new modules of `modules.json`.

## 0.4.0 (2026-12-15)

Built by esdm-2-nimbus only. The other six generators stay at 0.3.1: they were frozen on 2026-12-07, and change rules 2
and 8 say how the release gate reads for this version.

### Release notes for the generators

**New**

- The flags amendment of 0002, 0003 Data Classes, 0004 Actors and Access (own sign-in included), 0011 OIDC Verification,
  0012 Uploads, 0017 Field Types and 1004 Client Contract are built completely in esdm-2-nimbus 0.4.0, on both event stores.
- Their examples are in [examples/](../examples/README.md) and their conformance scenarios in
  [conformance/scenarios/](../conformance/README.md). The generators at 0.3 read this repository at the tag `v0.3.1`.
- Every app serves its OpenAPI document at `/openapi.json` (1004), also an app that uses none of the new proposals.

**Before you update**

- The PostgreSQL event store writes `hash_version` 2 rows from now on, and `ops verify` checks both versions. Nothing to
  migrate. Run `ops verify` from the new release only: an older release reports v2 rows as broken.
- The PostgreSQL event store gets an owner role and an app role, neither a superuser (R15-35). A new volume gets them from
  the init script; an existing volume is moved by a dump and a restore as the owner.
- A model with personal or secret fields, custom fields or own sign-in needs PostgreSQL also on the EventSourcingDB target
  (`PG_URL` and its own `PG_PASSWORD`), and `SECRETS_KEY` for `encrypt` secrets and for a boundary over a personal field.
- In a model that uses 0004, doors without an actors annotation stay public and now warn in the lint (0004-W1). A model that
  does not use 0004 lints as before.
- The generator refuses any model name outside the patterns of R15-68, also with `--skip-lint`. Every example passes; a
  model with a field name like `order_id` must rename it.
- The container runs as a user without root and with the rights of R15-76. The read store needs a login (R15-77): set
  `MONGO_PASSWORD` before the update (`MONGO_USER` defaults to `app`, `MONGO_AUTH_SOURCE` to `admin`). The api port is
  published on 127.0.0.1 only; a setup that reached it from another host needs a reverse proxy or its own compose override.

**Known limits**

- A unique sign-in name is a 0007 boundary over the register event, as before. An index for values that may occur only once
  comes later, after a measured prototype.
- The golden answers of the 0.4 scenarios are recorded from esdm-2-nimbus alone, the one generator at 0.4; the registry
  masks the values a run makes (file ids, the test clock, the times and hashes of a personal chain).
- A `link` checks that its id names a record (R15-87); that the caller also passes the row rule of the query showing the
  linked records (0017 section 4) is not checked yet.

### Contract

- **Change rules 2 and 8** name the exemption for 0.4: "all seven" reads "every generator that is not frozen".
- **Section 2 and section 4** have a part "From 0.4" with the new refusals and constants; **section 9** has the hash formula
  of version 2; the new **section 11** holds the PostgreSQL tables and the two database roles.
- **tests.json** gives each test of 0.4 the field `since`. `conformance/blueprint_tests.py --blueprint 0.3` leaves them out,
  for a generator that stays at 0.3.

### Round 15: blueprint 0.4

The proposals behind each group are named; each rule closes the gap after it.

- R15-1 to R15-4, the order of refusals, the token only from the `Authorization` header, one 401 body, private caching
  (0004): 0.3 had no token check, and a check in the order of the framework would tell a caller without a token which fields
  a door takes.
- R15-5 to R15-8 and R15-63, the token check (0004, 0011): a half-configured check, `alg: none`, a key confusion or a token
  without `exp` would let a forged token pass; a test switch for plain HTTP could reach production.
- R15-9, R15-12, R15-13, R15-57 and R15-61, the caller (0004, 0003): nobody could tell from an event who wrote it, a reaction
  lost the caller, an inbound route could not reach a gated command, and a policy could copy a personal value into another
  event.
- R15-10 and R15-11, keys from an issuer (0011): a new key needed a restart, and an app without keys reported ready.
- R15-14 to R15-20, access, rows, roles and acting (0004): any caller with the actor could change any tenant's record,
  totals and facets counted other tenants' rows, a role name opened the door in every tenant, a grantor could hand out more
  than they hold, a revoke showed late, and an acting token outlived its session.
- R15-82, role doors by route (0004): a role that named a door by its bare name opened the door of the same name in every
  context, and a role had no id the client could name.
- R15-21 to R15-28 and R15-62, own sign-in (0004): passwords, refresh tokens and reset links need the rules of a sign-in that
  is not an identity provider: same answers for unknown names, a slow-down, single use, sessions that end, and no secret in an
  event, a log or a second table.
- R15-91 to R15-94, the sign-in doors in use (0004, 1003, 1004): the doors named their body fields each in its own way, the
  doors that hand nothing back answered 204 where the client contract names 200, a test could read a sign-in token only
  through a `/_dev` route, and the test clock left the sign-in tables as they were.
- R15-29 to R15-35, R15-59, R15-60 and R15-74, data classes (0003): personal data in the event store cannot be erased; the
  write order, the relay, the newest-value join, forget after a restore, the secret kinds, the two database roles, boundaries
  over personal fields and the newest-value rows keep erasure possible without losing an event.
- R15-36 to R15-38 and R15-64, the hash chain v2 (0003): the caller and the metadata were not covered by the hash, the
  personal chains were not verified, and the two targets stored different envelopes.
- R15-39 to R15-46, R15-56, R15-58, R15-67, R15-81 and R15-85 to R15-90, custom fields and field types (0003, 0017): custom
  values need an erasable index, retention per tenant, fixed messages and facet counts; field types need one check order, a
  select order, a guard against slow patterns and one stored spelling per value. A refused value had no rule a client could
  map, a datetime had several spellings, a link could name a record that does not exist, an app without definitions took
  any custom value, a custom check was not applied, and a custom field could not hold a file.
- R15-47 to R15-50, R15-65 and R15-66, uploads (0012): a file was read whole before its limit, its name decided its kind,
  refused uploads filled the disk, a file id was enough to read any file, and a personal file of a create lay under no
  record.
- R15-51, flags (0002): a flag needed a restart, and a failed fetch turned every flag off.
- R15-52 and R15-53, the client contract (1004): no client could be generated from an app.
- R15-54 and R15-55, the generator (1001): the lints of the new proposals and the new modules of `modules.json`.
- R15-83 and R15-84, the dev console (1003): the console could not show who caused an event, and the personal data could be
  checked only with database access.

**Security.** A security review of 2026-12-14 found the gaps that R15-68 to R15-80 close: crafted names in a model and its
wiring, the register race, a lockout a stranger could use as a weapon, the client address behind a proxy, mail floods, the
hashing load, unbounded personal reads, the container's rights and its pinned build, the read store login, API answer
headers, slow bodies and client aborts, the issuer of own tokens and a key change, and live tokens of a locked account.

## 0.3.1 (2026-12-11)

### Release notes for the generators

**Before you update**

- Every target slug names its store (R7-19): `nimbus-esdb`, `symfony-postgres`, `python-postgres`, `opencqrs-esdb`,
  `rust-esdb`, `golang-esdb` and `csharp-esdb` replace the bare `nimbus`, `symfony`, `python`, `opencqrs`, `rust`, `golang` and
  `csharp`. The slugs that already named a store stay. A generated app now lands in `generated/<new slug>/`; remove the old folder
  once. Scripts and CI that pass a bare slug need the new name.

### Rules

- **R7-19:** a slug without its store meant a different store per generator (`rust` was EventSourcingDB, `symfony` was
  PostgreSQL), so a report or a target list could not be read without knowing each generator's history. A third store would have
  made it worse.

## 0.3.0 (2026-12-09)

First tracked version; earlier rounds were a working file next to the generators.

### Release notes for the generators

**New**

- The proposals 0001, 0002, 0005 to 0010 and 1001 to 1003 are built completely in all five generators.
- Models use ESDM 0.15.0, and the EventSourcingDB targets speak the v2 API of the store.
- Two proposals have a new number: the BPMN mapper is 2001 (was 0003), the console contract is 1003 (was 0004).

**Before you update**

- ESDM 0.15.0: the rejection of a scenario names an invariant (`then.rejection.invariant`). The free text `reason` is gone.
- An app generated before 0.3 needs an empty output folder once. Older folders have no list of generated files, so old files would
  stay.
- EventSourcingDB 1.3.0 or newer is needed. A proxy in front of the store must let the HTTP method `QUERY` through.
- On PostgreSQL stop the older app once before the 0.3 app starts. It misreads rows while the new columns are added.
- Docker Compose 2.24 or newer is needed.
- An old generated `.env` stays as it is, and an old PostgreSQL volume keeps its password.

**In production**

- Name the file: `docker compose -f compose.yaml up`. Without `-f`, Compose also loads the override for development.
- A public proxy passes on `/health/ready` only. The other health routes are for the operator.

**Known limits**

- A caller that sends the same command twice can have it counted twice. There is no idempotency key for callers yet.
- On EventSourcingDB a consistency boundary over a value inside events (such as one account per e-mail) gets slower as the store
  grows, because the store has no index there. The PostgreSQL targets have one.

### Contract

- **Shape.** Every rule stands in the section of its topic, as one sentence with its ID. The tables per round, with what a rule
  replaced and where it was proven, are gone.
- **Family tests.** [tests.md](tests.md) with the test IDs and [vectors/](vectors/README.md) with the shared vectors. The tests
  of all five generators that are not about their language are merged into one set. Each ID has a tier (`core` on every run,
  `full` on demand and before a release) and a proposal.
- **Change rules** and the version scheme (rule 7).

### Round 14: the v2 API of EventSourcingDB

- R14-1, the v2 API: v1 is supported until 2027-01-31. A store over the events of its licence looked like a lost race on v1 and was
  tried again for ever.

### Round 13: ESDM 0.15.0

- R13-1, the rejection of a scenario: ESDM 0.15.0 names the invariant and no longer takes a `reason`.

### Round 12: found by the last runs

- R12-1, a row without a point: a search with `near` was a 500.
- R12-2, large rows in the upgrade at boot: one request above 16 MB was refused, and the worker ended at every boot.
- R12-3, a worker that boots beside a busy one: took the event store for another one and ended with 78.
- R12-4, a shared reader of the feed: gave a page to a subscription that had asked for another one, and events were lost.
  It also took the end of a page for the place of its open stream, so a subscription that was more than a page behind lost whole ranges.

### Round 11: what breaks a running app

Two reviews broke generated apps: stores that fall silent, backups, restarts, large and old data.

- R11-1, due timers: fired before events that were already stored. After downtime, after a repair and after a replay, customers who had
  subscribed in time were moved to the free plan. Later corrected: after a restore of the event store a timer still fired, from a halted feed.
- R11-2, `ops skip` and halts: the skip moved the cursor, so an older event that was still being retried was lost. The feed waited for it
  without limit.
- R11-3, arming ids: were random, so a read store that was restored from a backup repeated the effects of timers.
- R11-4, the event store of a cursor: an event store restored from an older backup lost its new events in silence.
- R11-5, deadlines on PostgreSQL: gave up the wait and kept the connection, so a pool of silent connections never recovered.
  Then: closing the socket left the statement on the server, so one blocked table filled the server with connections of one app, and
  commands that were answered 503 were stored up to 100 s later. The server has a `statement_timeout` now, and given up connections count.
- R11-6, memory of a feed: grew with every event until the worker died.
- R11-7, 429, 502, 503 and 504 of a receiver: halted the handler for good after a few seconds.
- R11-8, isolation level: another default of the database let two bookings take one seat and broke the hash chain.
- R11-9, events without the correlation field: all landed in one instance with an empty key.
- R11-10, reads that open and fail: cleared their count each time, so they never halted and never showed as DEGRADED.
- R11-11, the deadline of an append: did not include the queue, and a timeout on another thread became a 500.
- R11-12, a worker that stops: did not save its cursor, so mails were sent again after every deploy.
- R11-13, an instance whose start was skipped: took later events as if it had started.
- R11-14, several workers: what is guaranteed was open. R11-15, lanes: had two readings, and one blocked key stopped a feed.
- R11-16, the window of a feed: had a limit in events only, and 1024 waiting events of 1 MiB are more than the memory of a worker.
- R11-20, the size of a body: had no limit, and 17 MB ended in a 500 or in an event that no projection could store. An event above the 64 KiB of
  EventSourcingDB was a 500 and is a 413 now. R11-21, pages of the
  feed: 100 large events did not fit into the memory or the deadline of one read.
- R11-22, the stop of the api: broke requests off, so a client repeated commands that were stored.
- R11-23, compose: the file people deploy published both stores on every address, with a password everybody knows. It corrects R10-18.
- R11-24, missing credentials: a call went out with an empty key, to the real system.
- R11-25 and R11-26, 16 MB: one page of large rows was a 500, and a search index with many words did not start.
- R11-27, boot: an error that nobody can wait out was waited out for ever.
- R11-28 and R11-29, a worker that is gone or stands still: /health said OK for days, and nothing restarted it.
- R11-30, dead parts: an api with a dead HTTP thread ran on and answered nobody.
- R11-31, a read store that is gone: each query waited 30 s. R11-33, answers: named the host and the port of the store.
- R11-32, spans: held what people searched for.
- R11-34, long ids: were stored and then refused by an index, so the feed halted. R11-35, a full disk: halted feeds for good.
- R11-36, bytes that are not UTF-8: were replaced and stored. A byte order mark and packed bodies had no rule, and frameworks differ. R11-37, the correlation header: took any text of any length.

Last corrections of these rules: R4-4 and R11-7 agree on answers that are cut off, R11-13 and R6-2f on a missing `position`; a 503 of a command
has a meaning (1002 §10); api and worker have 15 s to stop; the heartbeat begins before the upgrade of rows, and every step of the boot waits
out an outage (R11-27, R11-28); an empty password ends an app with PostgreSQL (R11-23b).
Three rules were read in two ways and are plain now: a mapping is never completed by names (0005, R9-18); a timer step never writes `position`
(R11-13); 0001 E5 does not apply to a create (R8-17).

**For whoever runs an app.** `docker compose up` reads `compose.override.yaml` too, which is for local work: it binds the api to 127.0.0.1 and turns
the dev console on. Whoever deployed with plain `docker compose up` names the file from now on: `docker compose -f compose.yaml up -d`,
with the secret of the event store in the environment.

### Round 10: rules that were missing or unwise

A review of the first complete generator asked what the rules do to the people who run an app.

- R10-1, unset state fields: were an empty text, 0 or false in a rule, so a rule could hold or break on a value nobody gave.
- R10-2, rules that are broken already: an aggregate that broke its rule could not be deleted, and an overbooked course could not give
  back a seat. A delete is free, `allowed-while-broken` names the commands that repair, and a clock in an invariant warns.
- R10-3, value words of a command: `minimum`, `enum`, `maxLength` and the others were in the model and checked by nothing.
- R10-4, a create on a taken subject by a policy or a process manager: counted as a failure and halted it for ever.
- R10-5, redirects: were followed, so a key went to an address that the wiring file does not name.
- R10-6, the error text of a call: was the text of the client library and could hold a filled path.
- R10-7, the order of `emits`: says now what a change of it does to events that are handled again.
- R10-8, a repeated webhook: two at once, or one after a crash, could write twice.
- R10-9, open values: the check ran for commands of a policy too, so one old event could halt it.
- R10-10, date-time: each form was stored as it came, and as texts `10:00+02:00` was after `09:00Z`.
- R10-11, lost races on a boundary: after three, most of 20 parallel bookings on 20 free seats were refused.
- R10-12, reads of a boundary: one head read and one query per boundary.
- R10-13, names: two aggregates of one name in two contexts shared their streams. The same for two events of one type, and for read
  models and boundaries.
- R10-14, types between schemas: only FEEL rules were compared.
- R10-15, characters of a key: one store refused a quote, the other took it.
- R10-16, unknown paths: the text page of the framework. R10-17, a duplicate document: had the text of another error.
- R10-18, compose: the file people deploy switched the event log on. R10-19, old files: a policy taken out of the model went on working.
- R10-20, comparing values: date-times as text, texts by UTF-16 units, objects by the order of their keys.
- R10-21, the date of a timer: an old event with another form, or with a text that is no date, armed a wrong timer or halted.
- R10-22, columns of the event table: an app beside a newer release misread rows when that release added a column.
- R10-23, names of query parameters: `__proto__` was taken and the whole list came back. R9-11 covers all value words now.
- R10-24, process managers: a rule could read a state property that nothing sets.

### Round 9: the proposals complete

Every statement of the proposals 0001, 0002, 0005 to 0010 and 1003 was compared with the five generators. What was dropped in silence,
or had two meanings, has one rule now.

- R9-1, several events of one command: only the first one was stored.
- R9-2, invariants of an aggregate: were text in a comment.
- R9-3, several `handles` and `emits`: only the first pair was compiled. R9-17, their order. R9-18, filler values: a field nothing
  gave was sent as an empty text or 0.
- R9-4, constraints of a policy and an event handler: were not looked at.
- R9-5, R9-6 and R9-19, commands bound to a boundary and free-standing events: had no code.
- R9-7, DEV_CONSOLE: the event log and open CORS were there in every deployment. R9-8, readiness: the runners asked the catalog.
- R9-9 and R9-20, outbound calls: a hole in a path had no value, and what is logged was open.
- R9-10, the catalog: the proposal had no shape for the search part, and two generators differed in `listPath`.
- R9-11, values of a list parameter: their `enum` was not checked.
- R9-12, open values: were never tested. A key `_bsontype` halted a projection, `__proto__` got lost, and a whole number beyond
  2^53 came back as another one.
- R9-13, half a character: the two stores of one generator answered 500 and stored another text.
- R9-14, codes: each generator had messages of its own, and some checks were missing in some. A key of `esdmgen.yaml` that nothing
  reads, a config file that is no YAML, a model document that is a list, a second domain and a missing wiring folder were ignored.
- R9-15, the default of an event: an optional command field left out made an event without a required field.
- R9-16, a repeated create: met its own first write in a boundary and was refused.
- The lifecycle of several events of one command, and the `core` checks, are in the tables under *generator*.
- `modules.json` lists the unit of free-standing events and bound commands as an aggregate with the name of the context (1001 M3).

- The scenario `feel` places each order after the timer of the one before has fired: timers of two instances have no order.
- `S7.tick-has-its-indexes` also accepts a partial index over the instances with a command in `outbox`.

### Round 8: found in a review of the reference

A review of the first generator that has every test of round 7 found these in code that passed all of them. The numbers R8-7 and
R8-12 are not used.

- R8-1, pools: a pool with no free connection counted as an error, so load alone could halt a subscription.
- R8-2, upgrade of older rows: every boot read every row, and a timeout started it again from zero.
- R8-3, versioned names in PostgreSQL: an older release that booted once more put its own trigger back and broke the chain.
- R8-4, MAX_WAKE_MS: a timer more than 24.8 days away fired at once, in a loop.
- R8-5, background work: one failed read in a wake-up ended the process.
- R8-6, schema statements: every boot and every probe asked for an exclusive lock and stood in line behind a long reader, and
  everybody else behind it. `ops verify` was one statement over the whole table.
- R8-8, deep bodies: 10 000 nested lists ended the stack and gave 500.
- R8-9, absent optional fields: an update without a field set the column to null.
- R8-10, memory of deleted rows: it only grew. R7-6 also covers a row that a crash left behind.
- R8-11, null correlation: was read as the text `null`.
- R8-13, deep pages of the nearest rows: the read store refused a document above 16 MB.
- R8-14, idle transactions: a process that stood still inside an append kept the lock, and no other process could append.
- R8-15, standstill: a feed whose event got no answer showed `running` for ever.
- R8-16, waiting while holding: process manager steps held every thread while they waited for an append that needed one.
- R8-17, a create under `admits`: 0001 did not say what it means, and one generator built an app that did not compile.
- R6-6: reading the record and the commit belong to the step, and a refused commit counts on the instance.
- `failures` of a subscription has the event id itself as its key, without an encoding. Both stores have numeric ids.
- SQLSTATE 42703 is misconfigured, 55P03 and 25P03 are transient.
- Section 7 names the two indexes the tick needs. No other index is required.
- `externalSystems` in `/_dev/catalog` has one shape (1003 §2).

### Round 7: behaviours that had no rule

R7-1 to R7-14 were found when the test suites of the five generators were merged, R7-15 to R7-18 when the shared vectors were
made.

- R7-1, lifecycle of a command and the anchor event of a read model: both were only in code. One generator lacked the verb
  `list`, and one took the insert from the text of the projection rule.
- R7-2, default event source: was only in code.
- R7-3, three-valued logic and dates: two generators gave two due dates for one month after 31 January.
- R7-4, NUL, whole numbers and store times: PostgreSQL cannot store NUL, and the two targets answered differently.
- R7-5, search: two generators skipped the synonyms of a cut word.
- R7-6, deleted rows: an insert that was delivered again brought the row back.
- R7-7, rows of an older release: an upgrade left them out of search and sort.
- R7-8, halted reads, halt texts, undeclared subscriptions: held in some generators only.
- R7-9, waiting instances: held in one generator only.
- R7-10, first start and heartbeat: a policy that starts at the end missed the first events.
- R7-11, external systems: generators passed an event whose call has no wiring, and 0010 left the bad inbound body and the answer
  of a mutate open.
- R7-12, compose file: held in some generators only.
- R7-13, `targets --json`: was tested in some generators only.
- R7-14, hash chain and `ops verify`: three generators had a chain over different fields, two had none.
- R7-15, the open ends of FEEL: each language gave its own answer to null (1, an error, or a text with `null` in it). `=` and `!=`
  with null and between two types follow DMN.
- R7-16, a timer set again with a null date: the old arming stayed and fired at the old date.
- R7-17, list queries: an example of 0008 compared a parameter with a literal and its list of forms did not; the order of
  booleans and rows with a null field were not stated.
- R7-18, `/_dev/events`: the number 50 held for some implementations only.

### Round 6: process manager writes

- R6-1, guarded step commit: a feed lane that replaced the whole record dropped a command of a concurrent step, sent a command
  twice, or lifted a halt.
- R6-2, its details: each generator had added another part of the guard, and the number of commits tried was 3, 16 or without
  limit. A timer guard that wanted exactly -1 stranded the timers of a record without a position for ever.
- R6-3, no whole-record writes: dispatch, park, drain and repair still saved whole records in some generators.
- R6-4, lanes never die silently: a lane that ended without closing its event froze the cursor while the subscription still
  said `running`.
- R6-5, versions in `modules.json`: nothing tied a generated app to the contract it was built against.
- R6-6, throws count on the instance: one bad instance could halt every instance of its manager.
- R6-7, transport failures are outages: a broken connection on a quiet feed counted as fatal, and the feed stayed `retrying`
  after the store came back.

### Round 5: exactly-once under process kills

- R5-1, a sent command leaves the outbox alone: a whole-record save after a send brought the command back, and it was sent
  twice.
- R5-2, MongoDB bounds: driver defaults wait 120 s or without limit on the dead connections after a kill, while the lanes froze and
  reactions were skipped.
- R5-3, count writes survive an outage: a lost count let an event fail more than 3 times.

### Round 4

- R4-1, SQLSTATE 42501: a missing right was fatal instead of misconfigured.
- R4-2, a caller's id is a JSON string: a wrong type answered INVALID_INPUT, and a null minted an id.
- R4-3, text of INVALID_ID: it still named `.` and `~`.
- R4-4, cut-off answers: a 2xx counted as delivered as soon as its status line arrived.
- R4-5, bodies and field issues: no shape was stated.
- R4-6, correlation id: the headers and the path of a reaction were not stated.

### Round 3

- R3-1, one safe id alphabet: `.` and `~` passed the check and gave 500 on EventSourcingDB, whose subjects accept only this
  alphabet (measured on 1.3.0: `.`, `~`, `:`, `@`, `+`, `=`, `'`, `%` and non-ASCII answer 400).
- R3-2, position -1: an instance started at 0, so EventSourcingDB's first event (position 0) was dropped on its retry. PostgreSQL
  ids start at 1.
- R3-3, the cursor before its first save: it was confused with the position of an instance.
- R3-4, MongoDB index conflicts: the codes were listed without how to prove them.
- R3-5, telemetry names: only the export interval was stated, and one target had no store span.
- R3-6, refused input is a router error: one generator refused input before the span.
- R3-7, query refusals: the blueprint named another code (INVALID_QUERY_PARAMETER) than 0008.
- R3-8, UUIDv7: UUIDv4 was stated and a ULID was built.
- R3-9, the probe of EventSourcingDB: it looked at the `Server` header, which a proxy drops and one SDK cannot read. `/api/v1/ping`
  is deprecated (Sunset 2027-01-31 on 1.3.0).
- R3-10, `halted: false`: such an instance was listed as halted and never sent its commands.
- R3-11, skip of a timer halt: the arming stayed, so the timer fired and halted again.
- R3-12, one count per step: steps shared a count, so an instance halted on the first failure of another step.
