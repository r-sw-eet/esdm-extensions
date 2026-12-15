# Generator Proposal 1008: Security Test Set

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a *generator proposal*: a black-box test set that every generated app must pass, run
  against a started app and its container image, and an SBOM with a dependency audit for every
  generated app. **No model change, no schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the conformance kit (a runner mode beside the C4 scenarios, its check list and probe
  models in [`conformance/security/`](../conformance/security/)), the generated app (an SBOM in the
  image, an audit task)
- **Related:** [1002](1002-runtime-contract.md) and its rate limits and framing amendment (refusals,
  headers, timeouts), [1003](1003-domain-console-contract.md) (the test clock, the error shape),
  [0004](0004-actors-and-access.md) and [0011](0011-oidc-verification.md) (tokens, sign-in, second
  factor), [0003](0003-data-classes.md) (personal reads, the audit log),
  [0012](0012-uploads.md) (uploads, downloads), [1009](1009-production-setup.md) (the production
  setup the container checks look at)

> This document is a generator proposal. It describes the family's apps, not the ESDM model: the
> 1xxx range, never mixed with the 0xxx model extensions.

## Summary

The family has unit, live and vector tests inside each generator, and C4 scenarios that check what
an app does. Nothing checked from the outside what an app refuses to do. A security review of the
0.4 apps found that a crafted field name ran code at boot, that one burst of wrong passwords locked
a real user out, that one user's reads could freeze the API, and that the image ran as root. Each
was fixed in the generator (blueprint R15-68 to R15-80). This proposal makes sure they stay fixed,
in every generator and in every app a product builds.

1. **One test set, black box.** A runner starts the app (or is pointed at one), sends requests and
   reads answers, headers, logs and the container. It knows the model, never the code.
2. **Every check names the rule it proves**, so a failure points at a blueprint row.
3. **Custom code too.** A product that adds hand-written code runs the same set. The generator
   vouches for the generated part; the author owns the result of the whole.
4. **An SBOM and an audit** for every generated app: every library it ships, and the known
   vulnerabilities in them.

## The idea in one example

```
names    R15-68.crafted-field-name        pass
abuse    R15-70.burst-keeps-owner-in      pass
abuse    R15-69.register-race             pass
abuse    R15-74.long-chain-read           FAIL   p95 4 210 ms > 500 ms for a page of 50
setup    R15-76.non-root                  pass
abuse    R16-11.rate-limited              pass
supply   audit                            pass   0 findings at or above 7.0
1 of 44 failed
```

## Motivation

A security fix that no test guards comes back with the next refactor. The generators are several,
and a product adds code of its own; a property that holds in one may not hold in another. A test
set from the outside applies to all of them the same way, and it is cheap to run on every release.

## Specification

### 1. How it runs

- **The runner** belongs to the conformance kit, beside the C4 scenario runner, and uses its step
  keys (requests, callers, `tokens:`, parallel runs). It reads the check list
  [`conformance/security/checks.yaml`](../conformance/security/checks.yaml) and needs the model, a
  base URL, and for the container checks the compose file and the image.
- **Two probe models.** [`probe-model/`](../conformance/security/probe-model/) runs with own sign-in
  (`issue` mode), [`probe-model-key/`](../conformance/security/probe-model-key/) with runner tokens
  (`key` mode). Each check names the probe it runs on (`issue`, `key`, or `generator` for the
  checks at generation time, which run on a copy of the `issue` probe through the generator only).
- **Two modes.** `generate`: the runner generates the app from each probe model, starts it with the
  generated compose file and throwaway secrets on every target of the generator, runs the checks
  of that probe, and removes everything. `attach`: the runner is pointed at a running app of a
  product, custom code included, and its compose file; it never stops or changes that app.
- **A test clock** (1003 section 7) is used where a check needs time to pass. A check that needs a
  dev route is marked `dev: true` and is skipped in `attach` mode against a production setup; the
  report says so.
- **Load stays small.** At most SECURITY_MAX_CONNECTIONS at once and SECURITY_CHECK_MS per check.
  This is a test, not a speed run; numbers are bounds, not benchmarks.
- **Output:** one line per check (group, check id, pass, fail or skip, a short reason) and a JSON
  report with the same rows. Exit 0 only when every check passed or was skipped with a reason.

### 2. What counts as a pass

A check passes when the answer matches its rule exactly: status, `details.errorCode`, the named
headers, and, where the check says so, that nothing was stored (read through `/_dev/events` in
`generate` mode). A `500` anywhere fails the check that caused it, and so does a log line at
`CRITICAL` or above during a check. A timing bound passes only when it holds for the 95th
percentile.

### 3. The checks

The full list with each check's probe and one line of what it does is
[`checks.yaml`](../conformance/security/checks.yaml). The groups:

**Names (generation time).** `R15-68.crafted-field-name`, `R15-68.crafted-kind-name`,
`R15-68.prototype-names`, `R15-68.write-stays-inside`, `R15-68.newline-in-text`: a crafted field or
kind name is refused at load with its path (also with `--skip-lint`), no file lands outside the
output folder, and a newline in a state name or a FEEL string still compiles.

**Requests and tokens.**

| Check id               | What                                                                                                                                            | Rule                 |
|------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|----------------------|
| body.too-large         | a 10 MB body on a command, on register and on `/auth/sign-in`: `413` within one second                                                          | R11-20               |
| body.deep              | 10 000 nested arrays: `400`                                                                                                                     | R4-5                 |
| body.bad-utf8          | invalid UTF-8: `400`                                                                                                                            | R4-5                 |
| token.bad              | expired, not yet valid, wrong `aud` or `iss`, other key, `alg: none`, `HS256` with the public key, garbage, empty: `401` with byte-equal bodies | R15-3, R15-6, R15-79 |
| token.from-header-only | a token in the query string or a cookie is a missing token                                                                                      | R15-2                |
| write.conflict         | 200 parallel creates of one record: one `200`, the rest `409`, no `500`                                                                         | R15-1                |

**Abuse probes.** `R15-70.burst-keeps-owner-in`, `R15-70.count-is-atomic`,
`R15-71.forged-forwarded-for`, `R15-69.register-race`, `R15-69.register-after-start`,
`R15-72.mail-flood`, `R15-73.hash-flood`, `R15-74.long-chain-read`, `R15-74.write-flood`,
`R15-74.own-values`, `R15-80.lock-ends-token`, `slow.idle`, `slow.body`: wrong-password bursts,
forged addresses, register races, mail and hash floods, long personal chains, locks and slow
clients.

**Headers.** `R15-78.api-csp`, `headers.nosniff`, `R15-4.private-cache`, `files.download` (the
file policy of the 0012 safe downloads amendment).

**Container and setup.** `R15-75.lock-file`, `R15-75.base-digest`, `R15-76.non-root`,
`R15-76.least-rights`, `R15-77.mongo-needs-login`, `R15-77.port-local`,
`setup.no-default-secrets`.

**Rules of blueprint 0.5**, each named after the family test that proves it inside a generator:

| Check id                  | What                                                                                                                 | Rule   |
|---------------------------|----------------------------------------------------------------------------------------------------------------------|--------|
| R16-11.rate-limited       | the third request of `2/1m` is `429 RATE_LIMITED` with its headers; 30 s later one passes                            | R16-11 |
| R16-13.frame-deny         | an answer, an error, a file and `/health` carry `X-Frame-Options: DENY` and `frame-ancestors 'none'`                 | R16-13 |
| R16-17.challenge-replay   | no `X-Challenge` is `428`; a solved challenge passes once; the same solution again `403`                             | R16-17 |
| R16-35.factor-required    | a password-only token on a `needs-factor` door is `401 FACTOR_REQUIRED`; after TOTP and a two-step sign-in it passes | R16-35 |
| R16-47.forget-ends-token  | after forget a token of the subject issued before is `401`; one issued after passes                                  | R16-47 |
| R16-50.download-headers   | a PDF downloads as `<id>.pdf`; a PNG is inline; both carry the file policy and `nosniff`                             | R16-50 |
| R16-29.foreign-record-403 | the audit door of another tenant's record and of an unknown id answer byte-equal `403`                               | R16-29 |

**Supply chain.** `sbom` and `audit` (section 4).

### 4. The SBOM and the audit

- **The SBOM.** Every generated app holds `sbom.cdx.json` in CycloneDX 1.6 JSON. For the Deno apps
  a build stage of the image runs `deno install` and then `deno task sbom`, which writes
  `/app/sbom.cdx.json` from the app's `deno.lock` and what `deno info` reaches from its entry
  points: every package of the lock (jsr packages with the purl type `jsr`, npm packages with their
  licence from `package.json`), each with its purl and version, plus the base image as a
  `container` component with its digest. A generator for another language takes its lock file and
  its package manager's own list.
- **The audit.** The generated app has a task (`deno task audit`) that checks the SBOM against OSV
  with a scanner pinned by digest (osv-scanner, which reads CycloneDX). A finding with a CVSS base
  score of at least AUDIT_FAIL_CVSS, or with no score, fails, unless `security-waivers.yaml` in the
  app folder (or the file of `--waivers`) lists it. A waiver needs `id`, a non-empty `reason` and an
  `until` date that is not past, and matches an id or an alias; an expired waiver fails again.
  Findings below the bar are listed. With `OSV_OFFLINE_DB=<dir>` the scanner runs without network on
  the database in that folder; `--download` fills it. The generator's own tests use a recorded
  scanner output, never the network.
- **Shipped waivers.** When a library the generated app needs pins a dependency with a known
  finding that the app cannot raise on its own, the generator ships `security-waivers.yaml` with
  that finding's ids, a reason and an end date.
- Like `openapi.json`, the SBOM is an allowed difference when generated outputs are compared.

### 5. Custom code

An app with hand-written custom code runs the set in `attach` mode. A failure there is the author's
to fix; the generator's own release gate is the `generate` mode on the kit's probe models, which
hold no custom code.

## Validation

None in the model. A check that needs a door the model does not have (for example no register
command) is skipped with a reason, never passed.

## What the generator compiles it to

In the app: the SBOM stage of the image, the `sbom` and `audit` tasks, and
`security-waivers.yaml`. The generator's release gate runs the set in `generate` mode.

## How it composes

- **Blueprint.** Each check id is a family test ID or names the rule it proves; a new security rule
  adds its check here.
- **1002 and its rate limits and framing amendment.** The refusals, headers and timeouts the set
  checks.
- **1003.** The test clock and `/_dev/events` in `generate` mode.
- **1009.** The container and setup checks read its compose file; `attach` mode against a
  production setup checks the proxy's timeouts instead of the app's.

## Backwards compatibility

New tests only. An app of blueprint 0.3 fails most of them, which is the point.

## Out of scope

- **A penetration test** or fuzzing of custom code: the set checks the family's rules, not every
  bug a product can write.
- **A speed benchmark.** Bounds only.
- **Checks on the hosting** (SSH, firewalls, server updates): the operator's.

## Implementation status

Built for esdm-2-nimbus 0.5.0 (blueprint 0.5): the SBOM, the audit with its waivers (R16-53,
R16-54) and the runner in `generate` mode, which passes every check on both probe models on both
nimbus targets (R16-55). The runner ships with the reference generator for now and moves to a
shared kit when a second generator needs it; the check list, the probe models and the empty
waiver file are in [`conformance/security/`](../conformance/security/). `attach` mode is
specified but not built yet: the 0.5 runner reports every check as skipped there. The other
generators stay at blueprint 0.3.

## Prior art

- **OWASP ASVS 4.0.3** (levels 1 and 2): the requirement list most checks map to.
- **OWASP API Security Top 10 (2023)**: broken authentication, unrestricted resource consumption.
- **CIS Docker Benchmark**: non-root containers, pinned images, no published database ports.
- **CycloneDX 1.6** (ECMA-424) and **SPDX 2.3** (ISO/IEC 5962): SBOM formats.
- **OSV** (Open Source Vulnerabilities) and its scanners.
- **The C4 conformance runner** of this family: the same step keys, run from the outside.

## References

- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- OWASP API Security Top 10 2023: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- CycloneDX: https://cyclonedx.org/specification/overview/
- OSV: https://osv.dev/
- [1002](1002-runtime-contract.md), [1003](1003-domain-console-contract.md),
  [1009](1009-production-setup.md), [blueprint](../blueprint/BLUEPRINT.md)
