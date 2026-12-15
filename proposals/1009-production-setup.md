# Generator Proposal 1009: Production Setup

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *generator proposal*: next to the dev compose file, every generated app gets a
  production compose file with a TLS proxy in front, stores that need a login, backups in a fixed
  order, a restore test, and optional profiles for heavier guards. **No model change, no schema
  change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generator's emission (a second compose file, a proxy config, backup and restore
  scripts, a runbook in the README)
- **Related:** [1002](1002-runtime-contract.md) and its rate limits and framing amendment
  (`TRUSTED_PROXIES`, timeouts), [0003](0003-data-classes.md) and its key ring and restore amendment
  (the forget list, the stores to back up), [0012](0012-uploads.md) and its safe downloads and scan
  amendment (the scanner profile), [1008](1008-security-test-set.md) (the test set checks this
  setup), blueprint R15-75 to R15-77

> This document is a generator proposal. It describes the family's apps, not the ESDM model: the
> 1xxx range, never mixed with the 0xxx model extensions.

## Summary

The generated `compose.yaml` is a dev setup: plain HTTP, the API port published on 127.0.0.1, no
backups. Blueprint 0.4 hardens it (R15-75 to R15-77: a pinned image, a user without root, a read
store with a login). It is still not what a product runs on the internet, and the parts that are
easy to forget (backups in the right order, a restore that is ever tried, a forget that survives a
restore) are the ones that get forgotten.

The generator writes `compose.prod.yaml` beside the dev file:

1. **Caddy in front** with automatic TLS. Only ports 80 and 443 are published. Body limits and
   timeouts at the proxy; a higher open-file limit.
2. **Every store needs a login.** MongoDB with users and passwords, PostgreSQL with the two roles
   of R15-35, EventSourcingDB with its token.
3. **A backup service**: MongoDB, then the event store, then PostgreSQL, then the forget list and
   the files, all pushed with restic as one snapshot to a repository off the host.
4. **A restore test** that restores into throwaway containers and runs `ops verify`.
5. **Optional profiles**: CrowdSec, a rate limit at the proxy, a Coraza WAF, a clamd scanner,
   point in time recovery.

## The idea in one example

```
$ docker compose -f compose.prod.yaml --env-file prod.env up -d
$ docker compose -f compose.prod.yaml --profile scan up -d          # add the scanner
$ docker compose -f compose.prod.yaml --profile ops run --rm backup
$ docker compose -f compose.prod.yaml --profile ops run --rm restore-test
{"ok":true,"snapshot":"4f1c...","verify":{"broken":0,"personalBroken":0}}
```

`prod.env` names `APP_DOMAIN`, the store passwords and the restic repository; each secret comes
from the operator's secret store, never from a file in git.

## Motivation

A generated app should be safe to put on the internet without a product writing its own operations
setup first. A restore can bring a forgotten person back; MongoDB is not fully rebuildable
(policies and process managers keep their state there); an app alone has weak guards against slow
clients. Each of these is fixed once, in the generator, for every app.

## Specification

### 1. The proxy

- **Image:** the official Caddy image, pinned by digest, without plugins. Plugins need a custom
  build; they live in the optional profiles (section 6).
- **Network:** the proxy sits on a network `edge` with the subnet PROXY_SUBNET at the fixed address
  PROXY_ADDRESS. The API container gets `TRUSTED_PROXIES=<PROXY_ADDRESS>/32`: only the proxy's own
  address, never the whole subnet, which would trust any container on it. So the app reads the
  client address from the rightmost entry (1002 rate limits amendment, section 1).
- **Ports:** only the proxy publishes ports: 80/tcp, 443/tcp and 443/udp (HTTP/3). HTTP redirects
  to HTTPS. The API container publishes nothing.
- **TLS:** certificates for `APP_DOMAIN` by ACME; `Strict-Transport-Security: max-age=<HSTS_MAX_AGE>`.
- **Forwarded address:** Caddy is the first hop, so it trusts no incoming `X-Forwarded-For` and
  sets its own.
- **Limits:** `request_body max_size` per route: MAX_BODY_BYTES, or for an upload door the sum of
  its fields' limits plus MAX_BODY_BYTES (0012). Server timeouts `read_header`
  PROXY_READ_HEADER_S, `read_body` PROXY_READ_BODY_S, `idle` PROXY_IDLE_S: slow clients end at the
  proxy.
- **Open files:** `ulimits.nofile` PROXY_NOFILE for the proxy and the API.
- **Paths:** the proxy answers `404` itself for `/health`, `/health/subscriptions`, every other
  `/health/*` path except `/health/ready`, and `/_dev` with `/_dev/*`.

### 2. The stores

- **No store publishes a port.**
- **MongoDB** starts with `MONGO_INITDB_ROOT_USERNAME` (`root`) and `MONGO_INITDB_ROOT_PASSWORD`.
  `ops/mongo-init.js` makes the user `MONGO_USER` with `readWrite` on the app's database only, which
  the app connects as (R15-77), and the user `backup` with the built-in role `backup` and the
  password `MONGO_BACKUP_PASSWORD`, so a dump never needs the root password.
- **PostgreSQL** has the owner and app roles of R15-35, neither a superuser.
- **EventSourcingDB** has its API token from the secret store.
- Every password, token and key of the file is read as `${NAME:?}` and named in the file's header,
  so the file refuses to start without each one and a missing secret never falls back to a
  default. That includes `APP_DOMAIN` (the app gets `APP_BASE_URL=https://${APP_DOMAIN}`): the
  generator cannot know the deployment's domain, so it always writes the file and the domain is
  needed at start.
- Each store's data is on a named volume; the files of 0012 on `files-data`.

### 3. Backups

The service `backup` (profile `ops`) is started by a host timer at BACKUP_SCHEDULE; no scheduler
container has to be kept alive. It runs `docker:cli` with the Docker socket, and restic in a helper
container. It runs in this order and stops at the first failure with a non-zero exit:

1. **MongoDB:** `mongodump --archive --gzip` of the app database, as `backup`. Read models, and the
   state of policies, process managers, handlers and timers, which cannot be rebuilt from the
   events.
2. **The event store:** `pg_dump -Fc` of the event store database on the PostgreSQL target. On
   EventSourcingDB its backup API (`create-backup`, restored with `restore-backup`): a full backup
   on Sundays or when no chain exists, else an increment after the last backed up event. The chain
   lives in a `backup-state` volume and every snapshot holds the whole chain. An increment the
   store refuses starts a new chain with a full backup. Export and import of EventSourcingDB do not
   keep hashes and are not a backup.
3. **PostgreSQL** (EventSourcingDB target): `pg_dump -Fc` of the personal, secret and sign-in
   tables. On the PostgreSQL target step 2 holds them already, in one consistent snapshot.
4. **The forget list:** `ops forgotten-export` (0003 key ring and restore amendment, section 7).
5. **The `files-data` volume.**
6. **restic** pushes everything as one snapshot to `RESTIC_REPOSITORY` (off the host), encrypted
   with `RESTIC_PASSWORD`, then `restic forget --prune` with BACKUP_KEEP, and on Sundays
   `restic check`. A local repository keeps the owner of its folder.

It ends with one JSON line `{"ok", "snapshot", "parts": [{"name", "kind", "bytes"}]}`, where `name`
is one of `eventstore`, `postgres`, `mongo`, `files` and `kind` is `full` or `incremental`; a
target lists only the parts it has.

**Why this order.** The app refuses to boot when a read store cursor is ahead of the event store.
So MongoDB is the oldest part of a snapshot: dumped first, it can only be behind, and the
projections catch up. On the EventSourcingDB target PostgreSQL newer than the event store is safe
(the outbox relay settles it), while an event store newer than PostgreSQL would hold references to
personal values that are not there; so PostgreSQL comes after the event store. The forget list
comes last of the databases, so it holds every forget the snapshot might miss.

**No key is in a backup.** `SECRETS_KEY`, `SECRETS_KEYS_OLD` and the signing key stay in the
secret store. A retired key stays there as long as a kept snapshot holds rows of its key id.

### 4. The restore test

The service `restore-test` (profile `ops`, a host timer at RESTORE_TEST_SCHEDULE):

1. Boots a throwaway compose project `<project>-restore-test` from `compose.prod.yaml`, without
   ports, on a network of its own.
2. Restores the newest snapshot into it.
3. Runs `ops forgotten-import` of the snapshot's list and `ops verify` (the event chain and every
   personal chain).
4. Boots the app against it until `/health/ready` answers `200`, at most RESTORE_READY_S.
5. Prints one JSON line `{"ok", "snapshot", "verify": {"broken", "personalBroken"}}`, removes
   everything, and exits 0 only when `ok`.

A backup that never passed a restore test does not count.

### 5. The restore runbook

The generated README holds a section "Production" with the host timer lines of sections 3 and 4 and
the restore runbook, in this order: stop the app; restore MongoDB, the event store, PostgreSQL and
the files from one snapshot; `ops forgotten-import` of the newest forget list, which may be newer
than the snapshot; end every session (`UPDATE sessions SET ended_at = now() WHERE ended_at IS NULL`,
as the owner), since sessions come back alive with the restore; boot. At boot the app also erases
every subject of a forget event in the event store (0003 key ring and restore amendment). The
runbook names how long a retired key stays in the secret store.

### 6. Optional profiles

Off by default, each turned on with `--profile <name>`:

| Profile     | What                                                                                                                                                                                                                                                                                 |
|-------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `crowdsec`  | a CrowdSec agent reading the proxy log, and Caddy with the CrowdSec bouncer                                                                                                                                                                                                          |
| `ratelimit` | Caddy with a rate limit plugin, limits per address before the app                                                                                                                                                                                                                    |
| `waf`       | Coraza with the OWASP Core Rule Set in Caddy                                                                                                                                                                                                                                         |
| `scan`      | `clamav/clamav` pinned by digest on the compose network, never published; `ops/clamd.conf` sets `StreamMaxLength` to the largest `upload-max` of the model plus 1 MB, rounded up to whole MB; the API gets `UPLOAD_SCAN=clamd://clamd:3310` (0012 safe downloads and scan amendment) |
| `pitr`      | pgBackRest with WAL archiving on the PostgreSQL target, for a recovery point of minutes                                                                                                                                                                                              |

The profiles `crowdsec`, `ratelimit` and `waf` build one Caddy image from `ops/caddy.Dockerfile`
(`xcaddy build` with the three plugins, each pinned to a tag, builder and base pinned by digest);
`PROXY_IMAGE` and the switches `PROXY_CROWDSEC`, `PROXY_RATELIMIT` and `PROXY_WAF` pick the
snippets the Caddyfile imports. The `scan` profile always exists, also in an app without uploads.

### 7. What a hosting filter does not cover

A host's DDoS filter acts on the network and transport level: reflection attacks, UDP and SYN
floods, invalid packets. It does not look at HTTP. A flood of valid HTTPS requests, many slow
connections, or a bot network that signs in reaches the server. Against those the proxy's limits
and timeouts (section 1), the app's own limits (1002 rate limits amendment, 0004 section 10) and the
optional profiles guard; against a large flood at the HTTP level only a CDN or a scrubbing service
in front helps, which then adds its address ranges to `TRUSTED_PROXIES`.

### 8. Conformance

The C4 scenario [`production-setup.yaml`](../conformance/scenarios/production-setup.yaml) runs with
`compose: prod` and `APP_DOMAIN=localhost`:

- only 80 and 443 answer from outside; the API port and every store port do not;
- a body above the limit ends at the proxy (`413`); `/health` and `/_dev` are `404`; the client
  address is read through the proxy;
- a store connection without credentials is refused;
- `backup` then `restore-test` answers `ok` with zero broken chains.

The 1008 set checks the container and setup rules (R15-75 to R15-77) of the same app.

## Validation

None in the model. The generator writes the production files for every app.

## What the generator compiles it to

Files only: `compose.prod.yaml`, `Caddyfile` (with the snippets it imports), `ops/backup.sh`,
`ops/restore-test.sh`, `ops/mongo-init.js`, `ops/clamd.conf`, `ops/caddy.Dockerfile`, and the
section "Production" of the README. They change nothing the app does at run time.

## Constants

| Name                                                   | Value                                             |
|--------------------------------------------------------|---------------------------------------------------|
| PROXY_READ_HEADER_S / PROXY_READ_BODY_S / PROXY_IDLE_S | 10 / 60 / 120                                     |
| PROXY_NOFILE                                           | 65 536                                            |
| HSTS_MAX_AGE                                           | 31 536 000                                        |
| PROXY_SUBNET / PROXY_ADDRESS                           | `172.31.250.0/24` / `172.31.250.2`                |
| BACKUP_SCHEDULE / RESTORE_TEST_SCHEDULE                | daily 02:30 / Sundays 04:00, host local time      |
| BACKUP_KEEP                                            | `--keep-daily 7 --keep-weekly 4 --keep-monthly 6` |
| RESTORE_READY_S                                        | 300                                               |

## How it composes

- **1002 rate limits amendment.** `TRUSTED_PROXIES` names the proxy; the proxy's timeouts are the
  main guard against slow clients, the app's the second.
- **0003 and its key ring and restore amendment.** The stores to back up, the forget list, the
  retired keys.
- **0012 safe downloads and scan amendment.** The `scan` profile.
- **1008.** The container and setup checks read this file.

## Backwards compatibility

The dev `compose.yaml` stays as it is. The production file and the `ops` files are new.

## Out of scope

- **Kubernetes, Swarm and other orchestrators.** One host with compose.
- **The host itself:** SSH, a firewall with a default drop, updates of Docker and the OS.
- **High availability** (several hosts, store replicas).
- **A CDN** in front: a deployment choice, named in section 7.
- **Metrics and alerts** on a failed restore test: the exit code and the JSON line are the signal
  for now.

## Implementation status

Built in esdm-2-nimbus 0.5.0 (blueprint 0.5) for both targets, rules R16-56 to R16-62 of the
[blueprint](../blueprint/BLUEPRINT.md). Pinned versions: Caddy 2.11.7, and for the plugin image
caddy-crowdsec-bouncer v0.15.1, caddy-ratelimit v0.1.0 and coraza-caddy v2.7.0, the set that builds
together. The other generators stay at blueprint 0.3.

## Prior art

- **Caddy** (automatic HTTPS, `request_body`, server timeouts) and its rule to ignore forwarded
  headers from untrusted peers.
- **restic** (encrypted, deduplicated backups, `restic check`), **pgBackRest**, **mongodump**, the
  **EventSourcingDB backup API**.
- **The 3-2-1 backup rule** and the advice that an untested backup is no backup.
- **CrowdSec**, **Coraza** with the **OWASP Core Rule Set**, **ClamAV**.
- **CIS Docker Benchmark**: no published store ports, a user without root, pinned images.

## References

- Caddy: https://caddyserver.com/docs/
- restic: https://restic.net/
- pgBackRest: https://pgbackrest.org/
- EventSourcingDB backup and restore: https://www.eventfoundation.io/docs/eventsourcingdb/backup-and-restore
- CrowdSec Caddy bouncer: https://github.com/hslatman/caddy-crowdsec-bouncer
- Coraza for Caddy: https://github.com/corazawaf/coraza-caddy
- [1002](1002-runtime-contract.md), [0003](0003-data-classes.md), [0012](0012-uploads.md),
  [1008](1008-security-test-set.md)
