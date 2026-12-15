# ESDM Extension Proposal 0008: Query Parameters

- **Status:** Accepted in esdm-extensions on 2026-10-24 (not part of upstream ESDM); amended the
  same day: text sorts like a German phone book (section 4), and a text parameter is normalised to
  NFC (section 2). See *Implementation status*
- **Target:** a *convention* over the core `query` kind: its existing `parameters`, `constraints`
  and `result` fields. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `query` (what a generator compiles it to), **by interpretation only**; amends the
  query part of [1003](1003-domain-console-contract.md) §1 and §2
- **Related:** writes `constraints[].rule` in [0002](0002-feel-rule-expressions.md)'s FEEL, as a
  selector in the style of [0007](0007-dynamic-consistency-boundary-semantics.md) §1; the search
  index proposal ([0009](0009-search-index.md)) builds on it

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

A query reads a read model. Core ESDM lets it declare `parameters` (a JSON Schema) and
`constraints` ("all rules that shape the query result: filtering, sorting, limiting,
offsetting"), but the constraints are prose. So no generator knows which parameter filters which
field, and all four generators measured here drop every parameter except one key.

This proposal gives the existing fields a formal meaning:

1. **A constraint is a FEEL selector** over the row and the parameters, opted in per query like
   0007. A constraint whose parameter is absent from the request is skipped.
2. **Three parameter names are reserved:** `page`, `pageSize` and `sort`. Every list query is
   paged, and `sort` follows the JSON:API syntax.
3. **Every query answers `{ items, total }`.** A list query pages its rows. A one-row query has
   at most one item, and no match is an empty answer, not `404`.
4. **A request that does not fit the parameters is refused with `400`**, so a misspelled filter
   never returns the whole read model.
5. **Text sorts like a German phone book**: case does not count, `ä` counts as `ae`, and numbers
   count by value. So `baco` sorts between `Altrup` and `Bergmann`, `Öhler` before `Zimmer`, and
   `2` before `10`, on every store alike.

## The idea in one example

A company directory. Visitors filter by district and branch, sort by name or by the day a company
was listed, and page through the result:

```yaml
kind: query
name: find-companies
metadata:
  annotations:
    esdm-extensions.io/lang: feel
readModel: companies
parameters:
  type: object
  properties:
    districts: { type: array, items: { type: string } }
    branch: { type: string }
    sort: { type: string, enum: [name, -listedOn], default: name }
    page: { type: integer, minimum: 1, default: 1 }
    pageSize: { type: integer, minimum: 1, maximum: 50, default: 15 }
constraints:
  - name: in-districts
    rule: list contains(districts, row.district)
  - name: in-branch
    rule: list contains(row.branchCodes, branch)
result:
  type: array
  items: { type: object }
```

What the generated app does with five companies listed:

| Request                             | Answer                                                              |
|-------------------------------------|---------------------------------------------------------------------|
| `GET /listing/find-companies`       | the first 15 rows by name, and `total: 5`                           |
| `?districts=ML&districts=OQ`        | rows in ML or OQ; `branch` is absent, so `in-branch` is skipped     |
| `?districts=ML&branch=25.73`        | rows in ML that carry branch 25.73                                  |
| `?sort=-listedOn&pageSize=2&page=2` | the third and fourth newest rows, and `total: 5`                    |
| `?page=9`                           | `items: []` and `total: 5`                                          |
| `?pageSize=51`                      | `400`: above the declared maximum                                   |
| `?district=ML`                      | `400`: `district` is not a parameter (the parameter is `districts`) |

Everything in this document except the `rule` strings and the reserved names is core ESDM
already.

## Motivation

### What the core says

**DOCUMENTED** in the core schema, `query` kind (v0.15.0, unchanged on `main`):

- `parameters` is `type: object`, with no further rule.
- `constraints`: "All rules that shape the query result: filtering, sorting, limiting, offsetting,
  paradigm-specific traversal rules. Natural-language entries."
- `result`: "For tabular/document paradigms this is commonly either a single object
  (single-result query) or `type: array` with `items` (collection query); the cardinality is
  evident from the shape." And: "concrete API response shapes (envelope fields, pagination
  wrappers) belong to a separate API layer."

So the core already places filtering, sorting and paging in `constraints`, and the answer's
envelope in an API layer. This proposal formalises the first, and 1003 is that API layer.

### What the generators do today

**MEASURED** in the working trees of the four generators (line numbers from the working tree at
the named commit):

| Generator                 | A query with parameters                                                                                                                                                                                                    | A query without parameters                                  |
|---------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------|
| esdm-2-nimbus @ 84bd84c   | `byId = query.parameters.fields.length > 0` (`src/adapter/nimbus/nimbusAdapter.ts:884`), then a lookup by key from `?id=`                                                                                                  | `find({ filter: {}, limit: 0, skip: 0 })`, no sort (`:919`) |
| esdm-2-symfony @ 310d671  | `$request->query->get('id')`, lookup by key, `404` if none (`src/Adapter/SymfonyPatchlevelPostgres/SymfonyPatchlevelPostgresAdapter.php:1267`, `src/Adapter/SymfonyEventSourcingDb/SymfonyEventSourcingDbAdapter.php:837`) | every row, ordered by key                                   |
| esdm-2-python @ 88aaacc   | `request.GET.get("<first parameter>")`, used as the key (`src/esdm2python/adapters/django/adapter.py:752`, `.../django_esdb/adapter.py:615`)                                                                               | every row, ordered by key                                   |
| esdm-2-opencqrs @ 0da0edd | `findById(<first parameter>)` (`src/main/java/io/github/rsweet/esdm2opencqrs/adapter/opencqrs/OpenCqrsAdapter.java:568`)                                                                                                   | `findAll()`, no sort (`:584`)                               |

The word `constraints` appears in no generator's `src/`. No generator filters, sorts on request,
limits or pages.

### What products need

| Product                      | Need                                                                                                                                                                                                                      | Today                                                                        |
|------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| A regional company directory | the accepted design: filter by branch, district and certification, sort by name or newest, 15 per page with "load more"; the redesign code: a map with a pin for every match (1,453 companies) and a company page by slug | the probe of esdm-2-nimbus gets a lookup by key and an unbounded list        |
| A subscription service       | the invoices and jobs of one account                                                                                                                                                                                      | the client reads every subscription, invoice and job, then filters in memory |

### What is open

1. Which field does a parameter filter, and how (equal, one of, contains)?
2. What happens when a filter parameter is absent?
3. How does a caller sort and page, and what are the limits?
4. What does a list answer, and does it say how many rows matched?
5. What does a request that does not fit the parameters get?
6. In which order do rows come back, so that every generator returns the same page?

## Why a convention

- **The fields already mean this.** The core gives `constraints` exactly this job and says the
  entries are natural language. A convention turns them into FEEL, as 0002 did for invariants and
  0007 for `criteria`.
- **No schema change.** `parameters` stays JSON Schema, `constraints` stays `namedRule[]`. A model
  written for this proposal lints clean on `esdm` today.
- **Opt in per query.** The annotation `esdm-extensions.io/lang: feel` (the same one 0007 uses)
  marks the constraints of one query as FEEL. A query without it keeps prose constraints, and a
  generator warns that it cannot apply them.

## Specification

### 1. One row or a list

Every query answers `{ items, total }` (section 5). The envelope is the API layer that the core's
`result` comment leaves open, so `result` keeps describing the rows. Its shape says what one item
is and how many rows may match, as the core says:

- `result.type: array`: a **list query**. Each item is a `result.items`; many rows may match.
- any other `result`: a **one-row query**. Each item is a `result`; at most one row should
  match.

### 2. The selector: `constraints[].rule`

A `rule` is a FEEL boolean expression over two kinds of names:

| Name           | Value                                                                               |
|----------------|-------------------------------------------------------------------------------------|
| `row`          | one row of the read model; `row.<field>` is a property of the read model's `schema` |
| each parameter | the request's value of that parameter, typed by its JSON Schema                     |

It may contain:

- comparisons `row.<field> <op> <value>`, where `<op>` is one of `=`, `!=`, `<`, `<=`, `>`, `>=`
  and `<value>` is a parameter or a literal;
- comparisons `<parameter> <op> <literal>` with the same operators;
- `list contains(<list parameter>, row.<field>)`: the field equals one of the values;
- `list contains(row.<list field>, <parameter>)`: the list field holds the value;
- `some x in row.<list field> satisfies list contains(<list parameter>, x)`: the list field holds
  one of the values;
- `and`, `or`, `not(...)` and parentheses.

Nothing else: no functions, no arithmetic, no paths deeper than `row.<field>`. A row is in the
result when every applied constraint is `true` for it.

An optional field that is absent or null in a row is null, and the rules of
[0002](0002-feel-rule-expressions.md) apply. `row.seats != seats` keeps such a row, `row.seats = seats` does not.
`row.seats < seats` is null, and so is `not(row.seats < seats)`, so neither keeps it.

**An absent parameter skips its constraint.** A constraint is applied only when every parameter it
names is present in the request. A parameter with a JSON Schema `default` is always present.

```yaml
rule: list contains(districts, row.district)                       # one of
rule: list contains(row.branchCodes, branch)                       # the list holds the value
rule: some code in row.branchCodes satisfies list contains(branches, code)    # holds one of
rule: row.employeeCount < 50 and size = "small" or row.employeeCount >= 50 and size = "large"
```

Strings compare exactly, numbers numerically. A string parameter is first normalised to Unicode
NFC, so an `ü` sent as `u` plus a combining mark equals a stored `ü`. A `format: date` string (`2026-03-01`) and a `format: date-time` string compare as
text. That is their time order, because a date-time that came in from outside is stored in UTC with milliseconds
([0002](0002-feel-rule-expressions.md#values-of-a-command)) and a parameter is brought into the same form (section 5). Rows from events
that were stored before in another form keep their text, so they filter and sort by it.

### 3. Reserved parameters

Three names have a fixed meaning. A query may declare them to change their default or limit; it
may not use them for anything else.

| Name       | Type                                      | Meaning               | When the query does not declare it                   |
|------------|-------------------------------------------|-----------------------|------------------------------------------------------|
| `page`     | integer, `minimum: 1`                     | which page, from 1    | present on every list query, default 1               |
| `pageSize` | integer, `minimum: 1`, `maximum` required | rows per page         | present on every list query, default 50, maximum 200 |
| `sort`     | string with an `enum`                     | the order (section 4) | the list is ordered by key                           |

**Every list query is paged.** A list query that declares neither name still accepts `page` and
`pageSize`, with default 50 and maximum 200. A model raises the maximum where a client needs
more rows at once, for example a map with a pin for every company.

A one-row query takes no reserved parameter.

### 4. The order

- A `sort` value names fields of the read model, ascending, or descending with a leading `-`;
  several fields are separated by commas: `-listedOn,name`. This is the JSON:API syntax. The
  `enum` lists the orders a caller may ask for.
- **Every field a `sort` value names must be in the read model's `required` list.** An absent
  value has no defined place in the order.
- **The key is always the last sort field**, ascending, so that rows which tie on every named
  field still come back in one fixed order.
- **Text sorts by its sort copy**, in the order of a German phone book (DIN 5007, variant 2). The
  sort copy of a string is made in five steps:

  1. Normalise to Unicode NFC, then lower case (the default Unicode mapping, independent of the
     locale).
  2. Write `ä` as `ae`, `ö` as `oe`, `ü` as `ue`, and `ß` as `ss`. (`ẞ` lower-cases to `ß` first.)
  3. Decompose (NFD) and remove every nonspacing mark (Unicode category `Mn`), so `é` becomes `e`.
  4. Cut at every character that is not a letter (category `L`) or a decimal digit (`Nd`). Each
     piece is a word.
  5. Write every run of digits without leading zeros (but at least one digit), with its number of
     digits in front as two digits: `2` becomes `012`, `10` becomes `0210`. A run of more than 99
     digits is cut after every 99. Then join the words with one space.

  Sort copies compare in byte order of their UTF-8 form. Two rows with the same sort copy compare
  by the bytes of the text itself, then by the key.

  | Text | Sort copy |
  |---|---|
  | `Öhler Stahl` | `oehler stahl` |
  | `baco Metall` | `baco metall` |
  | `b & p Metall` | `b p metall` |
  | `10 Achsen` | `0210 achsen` |

  So a list by name reads `2 Achsen`, `10 Achsen`, `Altrup`, `baco`, `Bergmann`, `Mueller`,
  `Müller`, `Öhler`, `Zimmer`. Case does not count, `Ö` sorts as `Oe`, and `Mueller` comes before
  `Müller`: their copies are equal, and `u` is a smaller byte than `ü`.
- **Why a copy and not a collation.** MongoDB and PostgreSQL can sort German text with a collation,
  but each store and each language runtime brings its own collation tables. The generated code
  makes the sort copy itself, so all targets give the same order and C4 can compare them.
- A string with `format: date` or `date-time` sorts by its own bytes, which for those formats is
  the time order. Numbers sort numerically, and a boolean `false` before `true`.
- A descending field (`-name`) reverses its whole comparison: the sort copy, then the bytes.
- Without `sort`, a list is ordered by key alone.

### 5. What the caller gets

This section amends 1003 §1 for queries.

- **Every query** answers `200` with

  ```json
  { "items": [ { "id": "c1", "name": "Acme Fräsen" } ], "total": 5 }
  ```

  `total` is the number of rows that match all applied constraints, across all pages.
- **A list query**: `items` is the requested page in the order of section 4. A page past the
  last one has `items: []` and the same `total`.
- **A one-row query**: `items` holds the matching row, or is empty when no row matches
  (`{ "items": [], "total": 0 }`), not `404`. If several rows match, `items` holds the first in
  key order and `total` says how many matched, so the broken data shows. A page that shows one
  row turns an empty `items` into its own not-found page.
- **Parameters travel in the query string.** A list parameter repeats its key:
  `?districts=ML&districts=OQ`. One value of a list parameter is a list of one.
- **A request that does not fit is refused with `400`** in 1003's error shape: a key that is not a
  parameter of the query, a value that does not convert to the parameter's type, or a value that
  breaks its JSON Schema (`minimum`, `maximum`, `maxLength`, `enum`, `required`, `format: date`, `format: date-time`). A list parameter has these words on its
  `items`, and every value of the list is checked. These are all the words a target checks, so a model with another one
  (`pattern`, another `format`, `minItems`) is refused at generation (E7). The answer names the parameter. The order in which two faults of one request are found is not fixed.
- **A date-time is brought into UTC with milliseconds**, like one in a command, and its default too. In a query string a `+` is a
  space, so an offset is sent as `%2B02:00`.
- **A number follows the JSON number grammar** and is finite, and an integer lies within 2^53. `5e1` is
  the number 50; `+1`, `.5`, `1.`, `007`, a space, `NaN` and `Infinity` are refused; `-0` reads as 0.
  Only `page` has no upper limit: a page beyond 2^53 is a page past the last one.
- **The catalog** (1003 §2) lists, per query, each parameter with its `type`, `required`,
  `default`, `maximum` and `enum`.

### 6. What the store does

The behaviour is the same on every store; the mechanism is the generator's.

- **MongoDB** (every target of the family keeps its read models there). A constraint becomes a filter
  document: `=` and the comparisons become `$eq`, `$ne`, `$lt` and friends; `list contains(p, row.f)`
  becomes `{ f: { $in: p } }`; `list contains(row.f, p)` becomes `{ f: p }`, because MongoDB
  matches an array field when one element equals the value; the `some` form becomes
  `{ f: { $in: p } }` on the list field. The projector stores the sort copy of every string field
  that a `sort` value names next to the row, out of sight (for example `_sort.name`). The sort is a
  sort document on the copy, then the field, ending with the key, with no collation, so strings
  compare in byte order. **DOCUMENTED** by MongoDB: "If consistent sort order is desired,
  include at least one field in your sort that contains unique values." `total` is
  `countDocuments` with the same filter.
- **PostgreSQL** (for a target that keeps its read models there). A constraint becomes a `WHERE` clause; a list field stored as
  `JSONB` uses `@>` for "holds the value" and `?|` for "holds one of". The sort copy is a column
  of its own, and every string sort key carries `COLLATE "C"`. **DOCUMENTED** by PostgreSQL: the C collation sorts "by byte values rather
  than natural language order", and "If sorting is not chosen, the rows will be returned in an
  unspecified order". The page is `LIMIT` and `OFFSET`; `total` is a `COUNT(*)` with the same
  `WHERE`.
- **Indexes are allowed, never required.** A generator may index the fields that constraints and
  sort values name.

### 7. Conformance

The C4 runners sort every list body by its canonical JSON before they compare it, which erases
the order. For a list query that declares `sort`, the runner keeps the order of `items`, so the
golden pins the order. For a list query without `sort`, the runner compares `items` as a set,
because keys, and so the key order, differ between targets.

A scenario never lets two rows tie on every sort field, for the same reason. Two rows may share a
sort copy (`Mueller` and `Müller`), because their texts still differ.

## Amendment (2026-12-14): row rules

[0004](0004-actors-and-access.md) section 5 adds one more constraint to a query: the row rule
`esdm-extensions.io/rows`, a boolean 0002 expression over `row` and `caller` that the app adds to
every answer as a fixed part of the store filter. The client cannot change or drop it. Totals,
pages and the facet counts of 0009 count only the rows it lets through, and a query parameter may
not filter a field that the row rule reads (0004-E6). A model without the annotation answers as
before. Built in the generators that implement blueprint 0.4 (rules R15-15 and R15-81).

## Validation

Errors. E1, E2 and E5 are about constraints, so they need FEEL (the annotation `esdm-extensions.io/lang: feel`, the
config or the prefix of 0002). All others are raised for every query, because every query is paged and every parameter
is checked.

| Code | Rule                                                                                                                                                                |
|------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | A constraint does not parse or is not a selector of section 2.                                                                                                      |
| E2   | A constraint names a field that is not in the read model's `schema`, or a name that is neither `row` nor a parameter, or compares two types that do not fit (0002). |
| E3   | A `sort` value names a field that is not in the read model's `schema`, one that is not `required`, or a list or an object, which has no order.                      |
| E4   | `pageSize` is declared without `maximum`, or its `default` is above its `maximum`.                                                                                  |
| E5   | A query has constraints, and a declared parameter other than the reserved ones is named by none of them.                                                            |
| E6   | A reserved parameter has the wrong type, a one-row query declares one, or `sort` has no `enum`.                                                                     |
| E7   | A parameter has a type that no query string carries (an object, a list of lists, none at all), or a JSON Schema word that no target checks.                         |
| E8   | The `default` of a parameter breaks its own schema.                                                                                                                 |

Warnings:

| Code | Rule                                                                                                                                                                                                                              |
|------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| W1   | A constraint is prose, so it is not applied. One warning per constraint.                                                                                                                                                          |
| W2   | A one-row query has parameters but no constraints, and more than one parameter. Only the old key lookup (see *Backwards compatibility*) applies, with the first parameter.                                                        |
| W3   | A one-row query's `result` has an array property named `items`. The model probably means a list query and wrote the answer's envelope into `result`; section 5 adds the envelope, so `result` declares the rows as `type: array`. |

E5 is the error that today's behaviour hides: a parameter that nothing reads.

## What the generator compiles it to

```
// generated (pseudocode), query find-companies, on MongoDB
handle(request):
    params = parse(request.query, schema)        // 400 on an unknown key, a wrong type, a broken limit
    filter = {}
    if present(params.districts): filter.district = { $in: params.districts }    // in-districts
    if present(params.branch):    filter.branchCodes = params.branch             // in-branch
    order = { "name": [ ["_sort.name", 1], ["name", 1] ],         // the projector writes _sort.name
              "-listedOn": [ ["listedOn", -1] ] }[params.sort] + [ ["pk", 1] ]
    items = collection.find(filter).sort(order).skip((params.page - 1) * params.pageSize).limit(params.pageSize)
    total = collection.countDocuments(filter)
    return 200, { items: rows(items), total }
```

```
-- generated (pseudocode), the same query on PostgreSQL
SELECT * FROM companies
WHERE ($1::text[] IS NULL OR district = ANY($1))           -- in-districts, skipped when absent
  AND ($2::text IS NULL OR branch_codes @> to_jsonb(ARRAY[$2]))   -- in-branch
ORDER BY name_sort COLLATE "C", name COLLATE "C", pk     -- name_sort holds the sort copy
LIMIT $3 OFFSET ($4 - 1) * $3;
```

## Examples

**The invoices of one account** (a sketch of the subscription service):

```yaml
kind: query
name: list-invoices
metadata: { annotations: { esdm-extensions.io/lang: feel } }
readModel: invoices
parameters:
  type: object
  properties:
    accountId: { type: string }
    sort: { type: string, enum: [-period], default: -period }
  required: [accountId]
constraints:
  - name: of-account
    rule: row.accountId = accountId
result: { type: array, items: { type: object } }
```

The account comes from the client, which knows who is signed in. This proposal does not make the
generated app know the caller (see *Out of scope*).

**A company page by slug** (one row):

```yaml
kind: query
name: get-company-by-slug
parameters:
  type: object
  properties:
    slug: { type: string }
  required: [slug]
constraints:
  - name: by-slug
    rule: row.slug = slug
result: { type: object }
```

It answers `{ "items": [ <the row> ], "total": 1 }`, or `{ "items": [], "total": 0 }` when no
company has the slug.

The full example model is
[`examples/0008-query-parameters/model/`](../examples/0008-query-parameters/model/).

## How it composes

- **0002.** The selector uses 0002's comparisons, boolean operators and `some` quantifier, which
  are live. It adds one FEEL built-in function to 0002's subset: `list contains(list, element)`.
  0008 does not use `in` over a list parameter: FEEL documents `in` with a written-out list
  (`5 in [2,4,6,8]`), not with a list held in a variable.
- **1003.** Every query's answer becomes `{ items, total }`: a list's instead of a bare array,
  a one-row query's instead of the bare row, and a missing row gives an empty `items` instead of
  `404`. Refusals get `400`. The catalog gains the parameter details.
- **0007.** The same opt-in annotation and the same idea of a selector that a store can search
  with.
- **The search index proposal** adds word search, facet counts and distance to a list query. It
  adds fields to the answer next to `items` and `total`.

## Backwards compatibility

- **A one-row query with exactly one parameter and no constraints** keeps today's meaning: a lookup
  by key with that parameter's value. Every model written for today's generators still compiles.
  Its answer changes shape: `{ items: [ <the row> ], total: 1 }` instead of the bare row, and an
  empty `items` instead of `404`. A client that reads one row must read `items[0]`.
- **A list without parameters** answers `{ items, total }` instead of a bare array, and at most 50
  rows unless the client asks for more pages. This breaks every client that reads a list as an
  array. Such clients must read `items`, and page or filter: the subscription client above reads three
  whole lists today.
- **The C4 goldens** of every scenario with a list checkpoint change shape and are recorded again.
- **A query without the annotation** behaves as above for lists and lookups, and its prose
  constraints are not applied (W1).
- **A model that writes the envelope into `result`**, as `{ items, total }`, now declares a one-row
  query (section 1). W3 points at it; the fix is `result: { type: array, items: ... }`.

## Out of scope

- **The caller.** A constraint such as "only rows of the signed-in company" needs an identity in
  the generated app. No generator has one; the client passes the value as a parameter.
- **Word search, facet counts, distance.** The search index proposal.
- **Totals over groups** (sums, counts per value). A read model computes them.
- **Other orders for text**: German dictionary order (`ä` as `a`), and the orders of other
  languages; Swedish, for example, puts `Ö` after `Z`. One fixed order is the only one every store
  gives alike.
- **Cursor paging** ("after this row"). Pages are numbered.
- **A time the store sets**, such as when an event was written. A row only holds what the events
  carry, so a model that sorts by date carries the date in the event, as the example's `listedOn`
  does.
- **Joins** across read models.

## Implementation status

Implemented in all seven generators (see the repository [README](../README.md)), on both event stores,
with all codes. The scenario [`conformance/scenarios/directory.yaml`](../conformance/scenarios/directory.yaml) runs the
example against golden answers that were checked by hand against this text. The vector suites `parse-params`,
`sort-copy`, `list`, `list-product` and `model-gates` hold the pure parts. The 400 answer is normative: `{ error: "INVALID_INPUT", message, details: { errorCode:
"INVALID_PARAMETER" | "UNKNOWN_PARAMETER", query, parameter } }`, with the message texts in the golden.

**Every query** answers `{ items, total }`, with or without the annotation, and a one-row query with no match
answers `{ items: [], total: 0 }`, not `404`.

## Prior art

- **JSON:API 1.1**, sorting: "The sort order for each sort field MUST be ascending unless it is
  prefixed with a minus (U+002D HYPHEN-MINUS, “-“), in which case it MUST be descending", several
  fields "comma-separated", and "If the server does not support sorting as specified in the query
  parameter sort, it MUST return 400 Bad Request". Section 4 takes the syntax and the `400`.
- **OData 4.01**: `$filter`, `$orderby`, `$top`, `$skip` and `$count` as system query options. This
  proposal keeps the filter in the model instead of the URL, so a caller can only ask what the
  model allows.
- **PostgREST v14**: operators per column in the query string, among them `in` ("one of a list of
  values") and `cs` ("contains"). The same three relations as section 2, chosen by the caller
  instead of the model.
- **MongoDB** sort: "include at least one field in your sort that contains unique values". Section
  4 makes that field the key.
- **DIN 5007**, as the `dinsort` library documents it: two variants, variant 1 where "'ä' equals
  'a'" and variant 2 where "'ä' equals 'ae'", and "In both variants other diacritics are removed".
  Its example turns "Müßig" into `muessig` under variant 2. Section 4 is variant 2. The DIN text
  itself was not checked.
- **ICU** offers variant 2 as the collation `de-u-co-phonebk`. **MEASURED** with Node 22.22.2
  (ICU 78.2): it sorts `Mueller` before `Müller`, and both before `Muller`, as section 4 does.
  Section 4 computes the copy instead, so no store needs that collation.

## References

- ESDM core schema, `query` kind: https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- JSON:API 1.1, Fetching Data, Sorting: https://jsonapi.org/format/1.1/
- OData 4.01 Part 2, URL Conventions, §5.1: https://docs.oasis-open.org/odata/odata/v4.01/odata-v4.01-part2-url-conventions.html
- PostgREST v14, Tables and Views: https://docs.postgrest.org/en/v14/references/api/tables_views.html
- MongoDB `$sort`: https://www.mongodb.com/docs/manual/reference/operator/aggregation/sort/
- MongoDB collation: https://www.mongodb.com/docs/manual/reference/collation/
- dinsort (DIN 5007 in Python), README: https://github.com/ulif/dinsort
- PostgreSQL 17, Collation Support: https://www.postgresql.org/docs/17/collation.html
- PostgreSQL 17, Sorting Rows: https://www.postgresql.org/docs/17/queries-order.html
