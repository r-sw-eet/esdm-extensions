# Examples

Real documents from the reference generator's example applications — each is consumed by
the generator to produce a running event-sourced app.

The examples of the proposals new in blueprint 0.4 (0002 flags, 0003, 0004, 0012 and 0017) and of the
amendments of blueprint 0.5 (0003 key ring and audit log, 0004 second factor, 0011 early token end, 0012 safe
downloads, 1002 rate limits) are built by esdm-2-nimbus only; the generators that stay at blueprint 0.3.1 read
this repository at the tag `v0.3.1`, which does not hold them. A 0.5 example sits beside its 0.4 example when its
model changes what the 0.4 scenarios rely on.

## [`0001-state-machine/`](0001-state-machine/)

[`task.statemachine.yaml`](0001-state-machine/task.statemachine.yaml) — the smallest useful
lifecycle. A todo task is `open` until `deleted` (a final state); every command admits only
from `open`, so nothing can mutate a deleted task. The generator turns this into
decide-step guards that reject illegal transitions with **409 Conflict**.

## [`0002-feel/`](0002-feel/)

[`quote.statemachine.yaml`](0002-feel/quote.statemachine.yaml) — 0001 and 0002 composed. A
quote walks `drafted → sent → accepted | rejected`; `accept-quote` is admissible from
`sent` **and** only while `validUntil >= today()`. The `when:` string is a FEEL expression,
validated against the aggregate's declared fields before codegen and compiled into the
same generated guard.

## [`0002-flags/`](0002-flags/)

[`shop.esdm.yaml`](0002-flags/model/shop.esdm.yaml): the flags amendment of 0002. A shop whose policy
`charge-with-new-pricing` runs only while the flag `newPricing` is on; the command `create-charge` is gated by
the same flag.

## [`0003-data-classes/`](0003-data-classes/)

[`crm.esdm.yaml`](0003-data-classes/model/crm.esdm.yaml): a customer register whose e-mail is personal and whose
password is secret. `forget-customer` erases the person, and the tenant's custom fields end with the `forgotten`
event. The actor `account-manager` defines the custom fields of a tenant (0003 section 8).
[`customer.statemachine.yaml`](0003-data-classes/model/customer.statemachine.yaml) makes a forgotten customer
final (0001), and [`wiring/auth.yaml`](0003-data-classes/wiring/auth.yaml) holds the test key.

## [`0003-key-ring/`](0003-key-ring/)

[`crm.esdm.yaml`](0003-key-ring/model/crm.esdm.yaml): the customer register of `0003-data-classes/` for the
key ring and restore amendment of 0003 (blueprint 0.5). The bank account is a secret kept encrypted, and the
boundary `one-customer-per-email` (0007) finds a personal e-mail address by its keyed hash, so a key rotation
must keep both readable. The scenarios [`key-ring.yaml`](../conformance/scenarios/key-ring.yaml),
[`forget-after-restore.yaml`](../conformance/scenarios/forget-after-restore.yaml) and
[`production-setup.yaml`](../conformance/scenarios/production-setup.yaml) run on it.

## [`0003-audit-log/`](0003-audit-log/)

[`directory.esdm.yaml`](0003-audit-log/model/directory.esdm.yaml): the audit log amendment of 0003 (blueprint
0.5). A company directory whose `company` aggregate carries `audit`, `audit-access` and `audit-personal`, with a
personal phone number, a secret bank account and acting as another user; the domain carries `audit-callers`.
[`wiring/auth.yaml`](0003-audit-log/wiring/auth.yaml) holds the test key.

## [`0004-actors/`](0004-actors/)

[`directory.esdm.yaml`](0004-actors/model/directory.esdm.yaml): a company directory with the actor
`company-admin`, access rules, row rules per tenant, custom roles and acting as another user;
[`wiring/auth.yaml`](0004-actors/wiring/auth.yaml) holds the test key.

## [`0004-sign-in/`](0004-sign-in/)

[`notes.esdm.yaml`](0004-sign-in/model/notes.esdm.yaml): notes behind the app's own sign-in of 0004 section 10:
register, sign-in, refresh, reset and confirmation. [`wiring/auth.yaml`](0004-sign-in/wiring/auth.yaml) issues
the tokens.

## [`0004-factor-claims/`](0004-factor-claims/)

[`directory.esdm.yaml`](0004-factor-claims/model/directory.esdm.yaml): the directory of `0004-actors/` where
`delist-company` carries `needs-factor` (the second factor amendment of 0004, blueprint 0.5);
[`wiring/auth.yaml`](0004-factor-claims/wiring/auth.yaml) says which tokens show a second factor
(`claims.factor: {amr: [mfa]}`).

## [`0004-second-factor/`](0004-second-factor/)

[`notes.esdm.yaml`](0004-second-factor/model/notes.esdm.yaml): the notes of `0004-sign-in/` with a second
factor (blueprint 0.5). Deleting a note needs TOTP, a recovery code or a passkey; each account belongs to a
team (the tenant), and the writers of a team may lock and unlock its accounts.
[`wiring/auth.yaml`](0004-second-factor/wiring/auth.yaml) issues the tokens and switches passkeys on.

## [`0006-process-manager/`](0006-process-manager/)

[`model/`](0006-process-manager/model/) is a complete small app, taken from a rule a product runs
today: a paid trial that ends without a subscription moves the account to the free plan. The
`trial-expiry` process manager arms a timer when a trial starts, retires when the account
subscribes, moves to the free plan or tries the free plan, and sends `move-to-free-plan` when the
timer fires. Its reaction rules are FEEL contexts (`set`, `emit`). The account's state machine
does not admit `move-to-free-plan` from `free`, so a repeated move is rejected. The trial lasts 3
seconds, so the conformance scenario [`trials.yaml`](../conformance/scenarios/trials.yaml) can
watch it fire. The model lints with zero findings on `esdm` v0.15.0.

## [`0007-dynamic-consistency-boundary/`](0007-dynamic-consistency-boundary/)

[`model/`](0007-dynamic-consistency-boundary/model/) is a complete small app, taken from a rule a
product keeps today in a side database: one current user per e-mail address, and removing a user
frees the address. The commands `register-user` and `remove-user` stay on the `user` aggregate. The
boundary `one-user-per-email` consults `registered` and `removed` by address (`criteria: event.email
= email`) and allows at most one holder (`count(events[type = "registered"]) - count(events[type =
"removed"]) <= 1`). The user's state machine does not admit `remove-user` from `removed`, so an
address is not freed twice. The conformance scenario [`users.yaml`](../conformance/scenarios/users.yaml)
signs up the same address four times. The model lints with zero findings on `esdm` v0.15.0.

## [`0008-query-parameters/`](0008-query-parameters/)

[`model/`](0008-query-parameters/model/) is a small company directory, taken from the needs of a
regional directory and of a client that today filters whole lists in memory. The read model
`companies` has three queries. `find-companies` filters by `districts` (`list contains(districts,
row.district)`) and `branch` (`list contains(row.branchCodes, branch)`) or any of several `branches`
(`some code in row.branchCodes satisfies list contains(branches, code)`), sorts by `name` or
`-listedOn`, and pages 15 rows at a time, at most 50. `map-companies` allows pages of up to 5,000
rows, for a map with a pin for every match. `get-company-by-slug` answers at most one row; `items`
is empty when no company has the slug. The conformance scenario
[`directory.yaml`](../conformance/scenarios/directory.yaml) lists eleven companies, renames one,
then reads pages, orders, filters and three refused requests. `baco Metall`, `Öhler Stahl`,
`Mueller Draht`, `Müller Draht` and `5-Achs Technik` pin the phone-book order: case does not count,
`Ö` sorts as `Oe`, and numbers count by value. The model lints with zero findings on
`esdm` v0.15.0.

## [`0009-search-index/`](0009-search-index/)

[`model/`](0009-search-index/model/) is the company directory of 0008 with word search. The read
model `companies` is `paradigm: search-index` and names its search fields with weights
(`name^3, branchTitles^1.5, city, description`) and its position (`lat, lng`). The query
`find-companies` takes the words in `q`, the point in `near`, sorts by `relevance,name`, `name`,
`-listedOn` or `distance`, and counts the companies per `district` and `branchCodes`. A second
read model, `companies-tuned`, sets other rules (`search-prefix: "4"`, `search-typos: "4, 8"`,
`search-second-spelling: "off"`, `search-synonyms: "zerspanung = fraesen, drehen"`,
`search-stemming: "light"`, `search-prefixes: "branches"`), so the scenario proves that a
generator reads the settings: a synonym match, a plural that stems onto a stored singular, and
a prefixed query word that cuts onto a branch word at half weight (and one that does not). The
conformance scenario [`search.yaml`](../conformance/scenarios/search.yaml) lists five companies,
renames one, then searches with folded words, second spellings (`fur` finds `für`), prefixes,
typos, facets, distances and four refused requests. The model lints with zero findings on `esdm`
v0.15.0.

## [`0010-external-systems/`](0010-external-systems/)

The domain is a payment provider (bidirectional) and a mail provider (outbound). The core model
in `model/` writes the catalog and one event handler with an `external-call` side effect. The
wiring lives in `external-systems/outbound/` (psp, postbox: base URL, auth env var, one call per
capability) and `external-systems/inbound/` (psp: one route, an HMAC token, a 0005 payload mapping
into the `settle-payment` command). The conformance scenario
[`external-systems.yaml`](../conformance/scenarios/external-systems.yaml) posts the webhook with a
good and a bad token and watches the outbound mail retry once on the mock provider.

## [`0011-early-token-end/`](0011-early-token-end/)

[`people.esdm.yaml`](0011-early-token-end/model/people.esdm.yaml): the early token end amendment of 0011
(blueprint 0.5). Members with a personal e-mail address who may be forgotten; tokens come from an OIDC issuer,
and [`wiring/auth.yaml`](0011-early-token-end/wiring/auth.yaml) switches on the back-channel logout door.

## [`0012-uploads/`](0012-uploads/)

[`portal.esdm.yaml`](0012-uploads/model/portal.esdm.yaml): a portal where each listed company can set its logo.
The field `logo` is an image upload into the local file store, and the event carries the file id.

## [`0012-safe-downloads/`](0012-safe-downloads/)

[`portal.esdm.yaml`](0012-safe-downloads/model/portal.esdm.yaml): the portal of `0012-uploads/` with a
`brochure` document beside the logo (the safe downloads and scan amendment of 0012, blueprint 0.5). A logo
shows inline, a brochure downloads as an attachment, and an upload scanner may refuse either.

## [`0017-field-types/`](0017-field-types/)

[`sites.esdm.yaml`](0017-field-types/model/sites.esdm.yaml): a site register with every field type, and named
types in [`sites.fieldtypes.yaml`](0017-field-types/model/sites.fieldtypes.yaml). The actor `site-admin` defines
the custom fields and named types of a tenant; [`wiring/auth.yaml`](0017-field-types/wiring/auth.yaml) holds
the test key.

## [`1002-rate-limits/`](1002-rate-limits/)

[`directory.esdm.yaml`](1002-rate-limits/model/directory.esdm.yaml): the rate limits and framing amendment of
1002 (blueprint 0.5). A company directory with a domain default of `120/1m`, a public inquiry limited by
address, a gated command keyed by caller and tenant, a newsletter whose doors take a proof of work, and a policy
whose commands are never limited. [`wiring/rate-limits.yaml`](1002-rate-limits/wiring/rate-limits.yaml) raises
one door, switches one off, gives a tenant a factor and adds a challenge door;
[`wiring/auth.yaml`](1002-rate-limits/wiring/auth.yaml) holds the test key.

## [`1003-console-contract/`](1003-console-contract/)

What a conforming generated app answers on the wire, taken from the reference `todo` app:
[`catalog.json`](1003-console-contract/catalog.json) (the `GET /_dev/catalog`
self-description a stack-agnostic console renders itself from) and
[`events.json`](1003-console-contract/events.json) (a newest-first `GET /_dev/events`
slice). The model files stay untouched — 1003 lives entirely at the runtime HTTP level.

## [`2001-bpmn-to-esdm/`](2001-bpmn-to-esdm/)

An input/output pair for the mapper:

- [`order.bpmn`](2001-bpmn-to-esdm/order.bpmn) — the human source of truth: place → pay →
  ship with a cancel path, a `paidAmount >= total` condition on the pay→ship flow, and
  `esdm:` hints carrying what BPMN cannot express (resulting state names, field types).
- [`emitted/`](2001-bpmn-to-esdm/emitted/) — what the mapper emits from it:
  [`orders.esdm.yaml`](2001-bpmn-to-esdm/emitted/orders.esdm.yaml) (ESDM core: domain,
  bounded context, aggregate, 4 events, 4 commands, read model, 2 queries) and
  [`order.statemachine.yaml`](2001-bpmn-to-esdm/emitted/order.statemachine.yaml) (the
  graph-derived 0001 lifecycle, with the flow condition as a 0002 FEEL guard on
  `ship-order`).

The emitted YAML is machine-written (hence the flow-style vs block-style difference to the
hand-written examples) and is re-emitted on every mapper run — `order.bpmn` is the file a
human edits.

## [`courses/`](courses/)

A school with courses, bookings and invoices. It has what a rule across several documents needs: FEEL
invariants on an aggregate, a command that publishes two events, free-standing events, commands bound to a
boundary with a generated and a static key (0007 section 8), a policy that handles two events and sends two
commands under a constraint (0005, 0002), and an open object that travels unchanged.

## [`library/`](library/)

The largest model: five bounded contexts with state machines, policies, a process manager, two boundaries,
a search index and a wired mailer and payment provider. Most of the shared tests run on it.
