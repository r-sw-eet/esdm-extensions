# ESDM Extension Proposal 0009: Search Index

- **Status:** Accepted in esdm-extensions on 2026-10-24 (not part of upstream ESDM), with two
  changes by the owner: umlauts keep a second spelling (section 2), and the prefix, typo and
  second-spelling rules are settings of the read model (section 1). Implemented 2026-11-28 in all five generators,
  see *Implementation status*
- **Target:** a *convention* over the core `paradigm: search-index` of a read model and a query:
  six annotations, two reserved parameters and two sort values. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `read-model` and `query` with `paradigm: search-index` (what a generator compiles
  them to), **by interpretation only**; adds to the answer of
  [0008](0008-query-parameters.md) §5
- **Related:** builds on [0008](0008-query-parameters.md) (filters, sort, pages, `{ items, total }`,
  `400`); observable through [0004](0004-domain-console-contract.md)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

Core ESDM lets a read model and a query say `paradigm: search-index`, but says nothing about what
that means. **MEASURED:** four independent generators (TypeScript, PHP, Python, Java) read the
paradigm and never use it, so a search index becomes a plain table, and no generator can search
for a word.

This proposal says what a search index does, so that every generator returns the same companies
for the same words:

1. **The read model names its search fields**, with a weight each: `name^3, description`.
2. **Text becomes words by one fixed rule**, the one of 0008's sort copy: lower case, `ä` to `ae`,
   `ß` to `ss`, accents off, cut at everything that is not a letter or a digit. The same rule runs
   on the stored text and on what the visitor types. A stored word with `ä`, `ö` or `ü` also keeps
   a second spelling with `a`, `o`, `u`, so `Muller` finds `Müller`.
3. **The reserved parameter `q`** holds the visitor's words. Every word must match: exactly, as the
   start of a stored word (from 3 letters), or with a typo (1 from 5 letters, 2 from 9). A read
   model may change these limits, or switch prefixes, typos and second spellings off.
4. **The sort value `relevance`** orders by a score the proposal defines, so the order is the same
   on every store.
5. **Facet counts** tell how many rows each filter value would give.
6. **The sort value `distance`** orders by the distance from a point the request gives, in whole
   meters.

## The idea in one example

A company directory. The read model names what word search reads and where a company is:

```yaml
kind: read-model
name: companies
metadata:
  annotations:
    esdm-extensions.io/search-fields: name^3, branchTitles^1.5, city, description
    esdm-extensions.io/geo-point: lat, lng
paradigm: search-index
```

The query adds `q`, `near` and the facets to the parameters of 0008:

```yaml
kind: query
name: find-companies
metadata:
  annotations:
    esdm-extensions.io/lang: feel
    esdm-extensions.io/facets: district, branchCodes
readModel: companies
paradigm: search-index
parameters:
  type: object
  properties:
    q: { type: string, maxLength: 120 }
    districts: { type: array, items: { type: string } }
    near: { type: string }
    sort: { type: string, enum: ["relevance,name", name, distance], default: "relevance,name" }
    pageSize: { type: integer, minimum: 1, maximum: 50, default: 15 }
constraints:
  - name: in-districts
    rule: list contains(districts, row.district)
result: { type: array, items: { type: object } }
```

What the generated app answers with five companies listed (the full table is in *Examples*):

| Request                              | Answer                                                                                                  |
|--------------------------------------|---------------------------------------------------------------------------------------------------------|
| `?q=fraesen`                         | Acme Fräsen (the word is in its name, score 3), then Öhler Stahl ("Fräsen" in its description, score 1) |
| `?q=Fräsen`                          | the same: the visitor's text is folded like the stored text                                             |
| `?q=gies`                            | Bergmann Gießerei: "gies" is the start of "giesserei"                                                   |
| `?q=Werkzueg`                        | Altrup Werkzeug: two swapped letters are one typo                                                       |
| `?q=fräsen lüdenbracht`              | Acme Fräsen only: every word must match, here in the name and in the city                               |
| `?q=C%2B%2B`                         | nothing, `200`: "C++" is the word "c", never a pattern                                                  |
| `?q=fraesen&districts=ML`            | Acme Fräsen; the district counts still show `SP: 1`, because a facet ignores its own filter             |
| `?sort=distance&near=51.2195,-12.3727` | all five, nearest first, each with its distance in meters                                               |
| `?sort=distance`                     | `400`: a distance needs a point                                                                         |

Everything in this document except the annotations, `q`, `near`, `relevance` and `distance` is
core ESDM or 0008 already.

## Motivation

### What the core says

**DOCUMENTED** in the core schema (v0.15.0, unchanged on `main`):

- `paradigm` is an optional hint on a read model and on a query, with `search-index` among its
  values.
- A read model's `schema`: "Graph, search-index, time-series and other paradigms use their own
  conventions", for example "an indexed document form".
- A query's `result`: "Non-tabular paradigms may use any shape", for example a "search hit set".
- `metadata.annotations`: "free-form key/value data for tooling, integration, and provenance".

So the core names the paradigm and leaves its meaning to a convention. This proposal is one.

### What the generators do today

**MEASURED** in the working trees of the four generators (esdm-2-nimbus @ 84bd84c, esdm-2-symfony
@ 310d671, esdm-2-python @ 88aaacc, esdm-2-opencqrs @ 0da0edd):

- Each parses `paradigm` and stores it: `src/model/modelFactory.ts:195` (nimbus),
  `src/Model/ModelFactory.php:176` (symfony), `src/esdm2python/model.py:501` (python),
  `src/main/java/io/github/rsweet/esdm2opencqrs/model/ModelFactory.java:165` (opencqrs). No
  adapter reads it.
- A search-index read model becomes the same collection or table as any other, with one unique
  index on the key (nimbus: `src/adapter/nimbus/nimbusAdapter.ts:659`).
- No generator emits text search of any kind: no `LIKE`, no regular expression, no `$text`, no
  `tsvector`, no trigram index, no geo index.

### What products need

| Product                                                                                       | Need                                                                                                                                                                                | Today                                                                                                                                                                                                                                                                                                                                                                             |
|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| A regional company directory (1,453 companies, 381 of them with an umlaut or `ß` in the name) | the accepted design: one search box, filters with a count on every value, sort by relevance, distance, last update or name, and "Treffer in" (where the words matched) on each card | the redesign searches in memory on its web server, with a hand-written index: 10 fields, every word must match, a prefix from 3 letters, typos from 5 letters, the name weighted 3 and the branch 1.5, umlauts folded to `ae`, and facet counts that ignore their own filter. Its ESDM model declares `paradigm: search-index` and one `search` parameter that no generator reads |
| A subscription service                                                                        | none yet                                                                                                                                                                            | every read model is `paradigm: tabular`                                                                                                                                                                                                                                                                                                                                           |

Search written by hand has a known failure: code that turns the visitor's text into a pattern for
the store fails on "C++", and a text built to be slow can keep the store busy. A spec that defines
words, not patterns, closes that class of bug for every generated app.

### What is open

1. Which fields does a search read, and does a hit in the name count more?
2. When are two spellings the same word (`Fräsen`, `fraesen`, `FRÄSEN`)?
3. Must every word match, or one of them? Does a part of a word match? A typo?
4. In which order do hits come back, so that every store returns the same page?
5. How many rows would each filter value give?
6. How far is each row from a point, and in which order?
7. What does the answer carry next to the rows?

## Why a convention

- **The core asks for one.** It names `search-index` and says such paradigms "use their own
  conventions". Annotations are the core's place for "tooling" data.
- **No schema change.** The annotations are strings, `q` and `near` are ordinary parameters,
  and `relevance` and `distance` are values of 0008's `sort` enum. A model written for this
  proposal lints clean on `esdm` today.
- **Opt in per read model.** Only a read model with `paradigm: search-index` and the annotation
  `esdm-extensions.io/search-fields` gets word search. Every other read model is unchanged.
- **Defined by the words, not by the store.** The stores disagree: PostgreSQL joins the words of a
  web search with AND, MongoDB's `$text` with OR, and MongoDB matches no prefix (see *Prior art*).
  So the generated code makes the words and compares them itself, and the store only holds them.

## Specification

### 1. Search fields

A read model with `paradigm: search-index` may carry the annotation

```yaml
esdm-extensions.io/search-fields: name^3, branchTitles^1.5, city, description
```

- It is a comma-separated list of fields of the read model's `schema`. Each is a `string` or an
  `array` of `string`.
- `^<weight>` gives the field's weight, a positive multiple of 0.5. Without it the weight is 1.
  The notation is Elasticsearch's (see *Prior art*).
- Whenever the generated projector writes a row, it also stores the words (section 2) of each
  search field, out of sight: they never appear in an answer.

**Settings.** Three more annotations on the same read model change how words match. Each is
optional; without it, the default applies. Annotation values are strings, so a number is quoted:
`"4"`. **MEASURED:** `esdm` v0.12.0 lint rejects an unquoted number
(`esdm/structure/type-mismatch`).

| Annotation                                  | Default    | Other values                                        | Meaning                                                                                                             |
|---------------------------------------------|------------|-----------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|
| `esdm-extensions.io/search-prefix`          | `"3"`      | a whole number from 1, or `"off"`                   | a query word with at least this many characters also matches the start of a stored word (section 3)                 |
| `esdm-extensions.io/search-typos`           | `"5, 9"`   | two whole numbers `a, b` with 1 ≤ a ≤ b, or `"off"` | a query word with at least `a` characters may have 1 typo, with at least `b` characters 2 (section 3)               |
| `esdm-extensions.io/search-second-spelling` | `"on"`     | `"off"`                                             | a stored word with `ä`, `ö` or `ü` also keeps a second spelling (section 2)                                         |
| `esdm-extensions.io/search-synonyms`        | `""` (off) | `a = b, c`, one entry per line in one string        | a query word `a` also matches the stored words listed after `=` (below)                                             |
| `esdm-extensions.io/search-stemming`        | `"off"`    | `"light"`                                           | a light German stemmer runs on the stored text and on the visitor's words, before matching (below)                  |
| `esdm-extensions.io/search-prefixes`        | `""` (off) | `"branches"`                                        | a query word that no row stores may cut one German verb prefix when the rest is a word of the branch fields (below) |

The rest of this document states the defaults. The settings change no other rule: the word rule,
the score and the order stay as written, so every store still returns the same page for the same
settings.

**Synonyms.** One entry per line, `a = b, c`: a query word `a` also matches the stored words `b`
and `c`, and the other way round, as an exact match of the same kind (whole word, so a synonym
never fires a prefix or typo match). Synonyms are query-side only: the stored words do not
change, so a model stays honest about what its rows actually say. A synonym lists only words
(warning W3 otherwise).

**Stemming.** `"light"` turns on one fixed German stemmer, defined by this proposal (not by the
store): the stem of a word is the word with a fixed suffix list cut (`e`, `en`, `er`, `ern`, `em`,
`en`, `es`, `s`, `n`), applied only when the rest is at least 5 characters long, never twice,
and `ue`/`ae`/`oe` never lose their second letter. The suffixes are tried in the order `ern`, `em`,
`en`, `er`, `es`, `e`, `s`, `n`. One that would take the second letter of `ae`, `oe` or `ue` is passed
over and the next one is tried. The first other suffix the word ends with decides, and the word stays
whole when fewer than 5 characters would remain: `treuen` becomes `treue`, `genauer` stays. The stemmer runs on the stored text and on the
visitor's words, so both sides meet in the middle. Stemming composes with everything above: a
stem matches exactly, as a prefix, or with a typo, and the score rules are unchanged. Store
stemmers are not used, for the reason PostgreSQL's own history gives (below).

**Prefix cutting.** A query word that no row stores (after stemming) may cut one German verb
prefix: `be`, `ge`, `ver`, `zer`, `ent`, `er`, `miss`. The cut only counts when the rest is a word
of the branch fields (`branchTitles`, or the fields the model lists in the value: `"branches:
branchTitles, keywords"`), after the same stemming. A hit through a cut counts half, like a
second spelling. Synonyms also apply to the cut word, at the same half: `verfräsen` finds the synonyms of
`fräsen`. Stored words never lose their prefix, and a query word that a row stores never
cuts: the corpus wins before the list. The branch fields are the industrial word list, kept
in the model; the rule never consults a general dictionary.

**Why these are settings and not defaults:** they change what a visitor finds, and both
directions are defensible; `auto` finding `kfz` is right in a car directory and wrong in a parts
catalog. Each read model opts in, and the defaults stay exactly as accepted on 2026-10-24.

### 2. Words

The same function turns stored text and the visitor's text into words: steps 1 to 4 of the sort
copy in 0008 §4. In short: Unicode NFC and lower case; `ä` as `ae`, `ö` as `oe`, `ü` as `ue`, `ß`
as `ss`; accents off; cut at every character that is not a letter or a decimal digit. Each piece is
a word.

So "Gießerei", "giesserei" and "GIESSEREI" are all the word `giesserei`, "Fräsen" and "fraesen" are
`fraesen`, and "5-Achs-Fräsen" is `5`, `achs` and `fraesen`. Word length counts characters after
this rule: `ae` counts 2.

A word contains only letters and digits, so no word is a pattern, and the generated code never
builds one from the visitor's text.

**A second spelling.** Unless the read model switches it off (section 1), a stored word that had
`ä`, `ö` or `ü` is stored a second time, with `a`,
`o` and `u` in their place: `Müller` as `mueller` and `muller`, `für` as `fuer` and `fur`. The
visitor's text gets only the first spelling. So `Müller`, `Mueller` and `Muller` all find Müller as
a whole word; a match on a second spelling counts half (section 4). `ß` has no second spelling: it
is `ss` in both.

**MEASURED** on that directory (company names, towns and branch titles, 1,453 companies): 312
different words hold `ä`, `ö`, `ü` or `ß`. Typed with `a`, `o`, `u`, 15 of them would find nothing
without the second spelling: 14 are shorter than 5 letters, where no typo is allowed (`für`,
`grün`, `büro`, `säge`), and `güngör` holds two umlauts, which are two typos. In 3 cases a second spelling equals another stored word (`Günter` and `Gunter`,
`Löhmann` and `Lohmann`, `ä` and `a`), so a search for the one also finds the other, at half the
points.

### 3. Matching: `q`

`q` is a reserved parameter (next to 0008's `page`, `pageSize` and `sort`): the words to search.
A list query takes it when it declares it, as a `string` with a `maxLength`.

- **Absent or only white space:** no word search; the constraints of 0008 alone decide.
- **Otherwise** the words of `q` (section 2, each word once) decide, together with the constraints.
  A `q` that has characters but no word (`++`) matches no row.

A query word **matches** a stored word in one of three ways:

| Kind   | Rule                                                                                                                                           | Example                           |
|--------|------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------|
| exact  | the words are equal                                                                                                                            | `fraesen` matches `fraesen`       |
| prefix | the query word has at least 3 characters (`search-prefix`), and the stored word starts with it                                                 | `gies` matches `giesserei`        |
| typo   | the query word has at least 5 characters (1 typo) or at least 9 (2 typos) (`search-typos`), and the distance between the words is at most that | `werkzueg` matches `werkzeug` (1) |

The distance is the *optimal string alignment* distance: the fewest single steps from one word to
the other, where a step inserts, deletes or replaces one character, or swaps two neighbours, and no
part is changed twice.

**A row is a hit when every query word matches a stored word in at least one search field.** The
words may match in different fields. Second spellings (section 2) are stored words too. There is no stemming and there are no stop words.

### 4. Relevance

A query may list the sort value `relevance` in its `sort` enum, as the first or a later field of a
value: `relevance,name`. It orders the best hit first.

- A match counts the field's weight: exact the full weight, prefix half, typo a quarter. A match
  on a second spelling (section 2) counts half of that.
- A query word counts its **best** match over all fields.
- The **score** of a row is the sum over the query words.
- Ties go to the next field of the sort value, and then to the key (0008 §4).
- Without query words every score is 0, so the next field decides: `relevance,name` is then the
  order by name.

Weights are multiples of 0.5, so every score is a multiple of 0.0625 and exact in binary floating
point: two languages never order two scores differently. `-relevance` is not allowed.

| Request                | Score of Acme Fräsen | Why                                                                  |
|------------------------|----------------------|----------------------------------------------------------------------|
| `q=fraesen`            | 3                    | exact in `name` (weight 3)                                           |
| `q=werkzeug`           | 0.75                 | prefix of `werkzeugmaschinen` in `branchTitles` (1.5 / 2)            |
| `q=fräsen lüdenbracht` | 4                    | `fraesen` exact in `name` (3) and `luedenbracht` exact in `city` (1) |
| `q=fraeser`            | 0.75                 | typo of `fraesen` in `name` (3 / 4)                                  |
| `q=frasen`             | 1.5                  | exact on the second spelling `frasen` in `name` (3 / 2)              |

### 5. Facet counts

A query may carry the annotation

```yaml
esdm-extensions.io/facets: district, branchCodes
```

Each named field is a `string` or an `array` of `string` of the read model. The answer then says,
for each facet, how many rows carry each value:

```json
"facets": { "district": [ { "value": "ML", "count": 1 }, { "value": "SP", "count": 1 } ] }
```

- **A facet ignores its own filter.** Its counts apply `q` and every applied constraint except the
  constraints whose `rule` names `row.<the facet's field>`. So a visitor who picked district ML still
  sees how many rows the other districts would give.
- A row counts once for each distinct value of an array field.
- Values are ordered by count, highest first, then by value in byte order. A value with count 0 is
  left out.
- The counts cover all pages, not only the page in `items`.

### 6. Distance

A read model with `paradigm: search-index` may carry the annotation

```yaml
esdm-extensions.io/geo-point: lat, lng
```

It names two `number` fields of the read model, latitude and longitude in degrees (WGS 84). Both
must be in `required`.

- `near` is a reserved parameter: a point `<lat>,<lng>` in decimal degrees, latitude from -90 to
  90, longitude from -180 to 180. Anything else is refused with `400`.
- A query may list the sort value `distance`: nearest first. `distance` without `near` is refused
  with `400`. `-distance` is not allowed.
- The distance is the haversine distance on a sphere of radius 6,371,000 m, rounded to whole meters
  (a half rounds up):

  ```
  a = sin²((φ2 - φ1) / 2) + cos φ1 · cos φ2 · sin²((λ2 - λ1) / 2)
  d = 2 · 6371000 · asin(√min(1, a))
  ```

- Rows at the same whole meter go to the next sort field, then to the key.
- There is no radius filter (see *Out of scope*).

### 7. What the caller gets

This section adds to 0008 §5. A query on a search index answers `200` with `items` and `total`
as in 0008, and

- `facets`, when the query declares facets (section 5);
- `hits`, when the request carries words in `q` or a `near`: one entry per item, in the same
  order. `hits[i]` describes `items[i]`:

  ```json
  {
    "items": [ { "id": "c1", "name": "Acme Fräsen" }, { "id": "c5", "name": "Öhler Stahl" } ],
    "total": 2,
    "hits": [ { "matchedIn": ["name"] }, { "matchedIn": ["description"] } ]
  }
  ```

  - `matchedIn` lists the search fields in which at least one query word matched, in the order of
    the annotation. A page shows it as "Treffer in".
  - `distance` is the distance in whole meters (section 6), when the request carries `near`.

`total` counts every row that matches `q` and the applied constraints. `q` above its `maxLength`
is refused with `400`, as every value that breaks its JSON Schema (0008 §5).

The **catalog** (0004 §2) lists for such a query its search fields and weights, its settings, its
facets, and whether it takes `near`.

### 8. What the store does

The behaviour is the same on every store; the mechanism is the generator's.

- **The words live next to the row.** The projector writes, per search field, the list of its words
  and the list of its second spellings into the row's document (MongoDB), or into a side table of
  `(key, field, word, second)` (PostgreSQL).
- **MongoDB** (six of the eight targets keep read models there). An exact match is equality on the
  word list, which MongoDB matches when one element equals the value; a prefix is an anchored,
  case-sensitive regular expression `^<word>` on the list, built from a word, which holds only
  letters and digits. **DOCUMENTED** by MongoDB: such a "prefix expression" lets MongoDB "construct
  a 'range' from that prefix and only match values from the index within the specified range". The
  score, `matchedIn` and the distance are computed in an aggregation or in the generated code.
  `$text` is not used: it joins words with OR and matches no prefix.
- **PostgreSQL** (two targets). Exact and prefix matches are `word = $1` and `word LIKE $1 || '%'`
  on the side table, with the word column in `COLLATE "C"`. `tsvector` is not used: its stemming
  differs between major versions.
- **Typos.** No store finds a word within an edit distance through an index. The generator keeps the
  set of distinct stored words (the vocabulary), finds the words within the distance in its own
  code, and then searches for those as exact matches.
- **Facets** are one count per facet, each with its own filter.
- **Indexes are allowed, never required**, as in 0008.

### 9. Conformance

The scenario `conformance/scenarios/search.yaml` pins the answers. Every checkpoint sorts (the
query has a sort default), so the runner keeps the order of `items` and `hits` (0008 §7). Text in a
checkpoint's query string is percent-encoded: a raw `+` may arrive as a space.

The scenario never lets two rows tie on score or on distance, and no distance lies within a few
centimetres of a half meter, where two languages might round apart.

## Validation

Errors, raised by a generator's lint:

| Code | Rule                                                                                                                                                                                                                                                                           |
|------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | `search-fields` or `geo-point` on a read model that is not `paradigm: search-index`.                                                                                                                                                                                           |
| E2   | A search field is not in the read model's `schema`, or is not a `string` or an `array` of `string`; or a weight is not a positive multiple of 0.5.                                                                                                                             |
| E3   | A query declares `q`, but its read model has no search fields; or `q` is not a `string` with a `maxLength`.                                                                                                                                                                    |
| E4   | A facet field is not in the read model's `schema`, or is not a `string` or an `array` of `string`.                                                                                                                                                                             |
| E5   | A `sort` value names `relevance` while the query does not declare `q`, or names `-relevance`.                                                                                                                                                                                  |
| E6   | A `sort` value names `distance` while the read model has no `geo-point` or the query does not declare `near`, or names `-distance`.                                                                                                                                            |
| E7   | A `geo-point` field is not a `number`, or not in `required`.                                                                                                                                                                                                                   |
| E8   | A one-row query (0008 §1) declares `q` or `near`, or carries `facets`.                                                                                                                                                                                                         |
| E9   | `search-prefix`, `search-typos`, `search-second-spelling`, `search-synonyms`, `search-stemming` or `search-prefixes` has a value outside its form (section 1), or sits on a read model without `search-fields`; or `search-prefixes: "branches"` names no field of the schema. |

Warnings:

| Code | Rule                                                                                                                          |
|------|-------------------------------------------------------------------------------------------------------------------------------|
| W1   | A read model is `paradigm: search-index` without `search-fields`: it is built as a plain read model, and nothing searches it. |
| W2   | A query on a search index has a parameter named like `search`, `query` or `text` and no `q`: the model probably means `q`.    |

## What the generator compiles it to

```
// generated (pseudocode), query find-companies, on MongoDB
handle(request):
    params = parse(request.query, schema)                  // 400 as in 0008, plus near and q length
    filter = constraintsFilter(params)                    // 0008
    words = unique(wordsOf(params.q))                     // section 2
    if blank(params.q): wordFilter = {}
    elif words == []:   return 200, { items: [], total: 0, facets: emptyFacets }
    else: wordFilter = { $and: [ for w in words: { $or: [ for f in fields, for list in ["_words.", "_second."]:
              { list + f: { $in: [w] + typoNeighbours(w, list + f) } },
              len(w) >= 3 ? { list + f: regex("^" + w) } : nothing ] } ] }
    rows = collection.find({ ...filter, ...wordFilter })
    scored = rows.map(r => r + { score: score(r, words), matchedIn: fieldsHit(r, words),
                                 distance: params.near ? haversine(params.near, r.lat, r.lng) : null })
    page = sortBy(scored, params.sort, then key).slice((params.page - 1) * params.pageSize, params.pageSize)
    facets = for f in facetFields: countValues(f, filterWithout(f) + wordFilter)
    return 200, { items: rows(page), total: count(scored), facets, hits: hitsOf(page) }
```

## Examples

The answers below come from the example model with five companies, after Cramer Werkzeug was
renamed to Altrup Werkzeug (`sort=relevance,name`, the default, unless the request says otherwise).

| Request                             | `items` (in order)                                                         | `total` | `hits`                                               |
|-------------------------------------|----------------------------------------------------------------------------|---------|------------------------------------------------------|
| (none)                              | Acme, Altrup, Bergmann, Dorn, Öhler (by name)                              | 5       | none                                                 |
| `q=fraesen`                         | Acme, Öhler                                                                | 2       | `[name]`, `[description]`                            |
| `q=Gießerei`                        | Bergmann                                                                   | 1       | `[name]`                                             |
| `q=gies`                            | Bergmann (prefix)                                                          | 1       | `[name]`                                             |
| `q=gi`                              | none: 2 letters only match exactly                                         | 0       | none                                                 |
| `q=werkzeug`                        | Altrup (exact, 3), Acme (prefix, 0.75)                                     | 2       | `[name, branchTitles]`, `[branchTitles]`             |
| `q=frasen`                          | Acme (second spelling, 1.5), Öhler (second spelling, 0.5)                  | 2       | `[name]`, `[description]`                            |
| `q=fur`                             | Acme (0.75), Altrup (0.75), Bergmann (0.5): the second spelling of `für`   | 3       | `[branchTitles]`, `[branchTitles]`, `[description]`  |
| `q=Werkzueg`                        | Altrup (typo)                                                              | 1       | `[name]`                                             |
| `q=giesserai`                       | Bergmann (typo)                                                            | 1       | `[name]`                                             |
| `q=cramer`                          | none: the words follow the renamed row                                     | 0       | none                                                 |
| `q=altrup`                          | Altrup                                                                     | 1       | `[name, city]`                                       |
| `q=sta`                             | Öhler (1.5), Altrup (0.5)                                                  | 2       | `[name, branchTitles, description]`, `[description]` |
| `q=C%2B%2B`                         | none                                                                       | 0       | none                                                 |
| `q=fraesen&districts=ML`            | Acme; `facets.district` = ML 1, SP 1                                       | 1       | `[name]`                                             |
| `sort=distance&near=51.2195,-12.3727` | Acme 0 m, Altrup 9,355 m, Bergmann 26,340 m, Dorn 47,875 m, Öhler 51,442 m | 5       | distances                                            |

The example also has a tuned read model, `companies-tuned`, with `search-prefix: "4"`,
`search-typos: "4, 8"` and `search-second-spelling: "off"`, searched by `find-companies-tuned`:

| Request  | `companies` (defaults)                   | `companies-tuned`              |
|----------|------------------------------------------|--------------------------------|
| `q=sta`  | Öhler, Altrup (prefix)                   | none: a prefix needs 4 letters |
| `q=gies` | Bergmann (prefix)                        | Bergmann (prefix)              |
| `q=dron` | none: a typo needs 5 letters             | Dorn (typo, 0.75)              |
| `q=fur`  | Acme, Altrup, Bergmann (second spelling) | none: no second spelling       |

The full model is [`examples/0009-search-index/model/`](../examples/0009-search-index/model/).

## How it composes

- **0008.** A search is a list query: its filters, sort syntax, pages, `{ items, total }` and `400`
  are 0008's. 0009 adds two reserved parameters (`q`, `near`), two sort values (`relevance`,
  `distance`) and two answer fields (`facets`, `hits`). 0008 E5 ("a parameter that nothing reads")
  does not apply to `q` and `near`, which are reserved, and 0008 E3 (sort fields must be
  `required`) does not apply to `relevance` and `distance`, which are not fields.
- **0002.** Unchanged. Word search is not a FEEL rule: `q` needs no constraint.
- **0008 §4.** The word rule is steps 1 to 4 of 0008's sort copy, so a word and a sort copy always
  agree on what a letter is.
- **0004.** The catalog lists the search fields, the facets and `near` (section 7).

## Backwards compatibility

- **A read model with `paradigm: search-index` and no annotation** stays what it is today, a plain
  read model (W1).
- **`q` and `near` become reserved.** A model that uses either name for something else gets E3 or
  E6. None of the models we know does; the directory model above uses `search`, which W2 points at.
- **Answers of other queries** do not change: `facets` and `hits` appear only on a search index.

## Out of scope

- **Store stemmers and stop words.** The settings define the one stemmer the family uses; a
  store's own (PostgreSQL's German stemmer changed in 18 and 19) is never read, so all targets
  keep answering alike. Stop words stay out: cutting `und` and `fuer` helps nothing a smaller page
  does not already do.
- **Parts inside a compound word**: `bau` does not match `maschinenbau`.
- **`ü` matching `u`.** The fold writes `ue`, so "Muller" does not find "Müller"; "Mueller" does.
- **A radius filter** ("within 20 km"). No product asks for one yet; the distance sort does not need
  it.
- **Where the point comes from** (the visitor's position or a chosen town). That is the client's
  choice; the query only takes `near`.
- **Hit counts per field** ("Maschinen (5)") and highlighted snippets.
- **Suggestions while typing** and "often searched" lists.
- **A search service** (Meilisearch, Typesense, Elasticsearch) as a target. A target may use one only
  if it gives the same answers; Meilisearch, for example, matches a prefix only on the last word.
- **A natural-language order of names**, as in 0008.

## Implementation status

**Implemented (2026-11-28) in all five generators (nine targets: nimbus, nimbus-postgres, symfony, symfony-esdb, python, python-esdb, opencqrs, opencqrs-postgres, rust).** Every target passes the C4 scenario
[`conformance/scenarios/search.yaml`](../conformance/scenarios/search.yaml) against
`golden/search.observations.json`, recorded by nimbus and checked by hand against this text. Each
generator repo carries the example as `examples/search/`. Readings the implementations share, now normative: the stemmer cuts the longest listed suffix only when at least 5 characters remain, and never falls back to a shorter suffix; a match found only by prefix cutting counts half on top of its exact, prefix or typo factor; `matchedIn` is `[]` on a hit found by `near` alone; `branchFields` defaults to `branchTitles`.

The text before this paragraph was the plan; where it says "none" or "the first implementation",
read it as history.

**Before 2026-11-28: none.** Specification only. Ready today:

- the example model,
  [`examples/0009-search-index/model/`](../examples/0009-search-index/model/), lint-clean on
  `esdm` v0.12.0;
- the conformance scenario
  [`conformance/scenarios/search.yaml`](../conformance/scenarios/search.yaml). The first
  implementation records its golden answers.

## Prior art

- **Elasticsearch**, `simple_query_string`: "Individual fields can be boosted with the caret (^)
  notation", for example `"fields" : [ "subject^3", "message" ]`. Section 1 takes the notation.
  Its `default_operator` is OR; section 3 joins words with AND, like the directory's redesign.
- **Meilisearch**: the search text is `q`; "Prefix search only applies to the **last word** in a
  multi-word query"; it "accepts one typo for query terms containing five or more characters, and
  up to two typos if the term is at least nine characters long". Section 3 takes the typo limits and
  allows a prefix on every word. `_geoDistance` is in meters, computed by the haversine formula on a
  sphere of 6,371,000 m (geoutils 0.5.1, `formula.rs:459`). Section 6 takes the radius. Its German
  normaliser does "Decomposition, lowercase, nonspacing-marks removal", so its `ü` becomes `u`:
  section 2's second spelling. Section 2 keeps `ue` as the first spelling, the phone-book order of
  0008 §4.
- **Typesense** 30.2: `q` is "The query text to search for in the collection"; typos are counted as
  a Damerau-Levenshtein distance, so a swap is one typo. Section 3 counts a swap as one step too.
- **PostgreSQL** 17, `websearch_to_tsquery`: "text not inside quote marks will be converted to terms
  separated by & operators", that is AND.
- **MongoDB** `$text`: "MongoDB performs a logical OR query on the terms", "If a document field
  contains blueberry, a $search term of blue does not match", and "you cannot combine $text
  expression with the $near operator". Section 8 does not use it.
- **Lin and Yang (2018)**, on repeatable rankings: in Lucene "score ties are broken by internal
  document ids, which are assigned at index time"; the remedy is "to break score ties using external
  collection document ids". Section 4 ends every order with the key, and section 4's scores are
  exact.

## References

- ESDM core schema, `read-model`, `query`, `paradigm`, `metadata`: https://github.com/thenativeweb/esdm/blob/main/schema/core/v1.yaml
- Elasticsearch, simple query string query: https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-simple-query-string-query
- Meilisearch, prefix search: https://www.meilisearch.com/docs/capabilities/full_text_search/how_to/configure_prefix_search.md
- Meilisearch, typo tolerance: https://www.meilisearch.com/docs/capabilities/full_text_search/relevancy/typo_tolerance_settings.md
- Meilisearch, sort by geo point: https://www.meilisearch.com/docs/capabilities/geo_search/how_to/sort_by_geo_point.md
- geoutils 0.5.1, `formula.rs`: https://docs.rs/crate/geoutils/0.5.1/source/src/formula.rs
- Typesense 30.2, search: https://typesense.org/docs/30.2/api/search.md
- PostgreSQL 17, Controlling Text Search: https://www.postgresql.org/docs/17/textsearch-controls.html
- MongoDB `$text`: https://www.mongodb.com/docs/manual/reference/operator/query/text/
- J. Lin, P. Yang, The Impact of Score Ties on Repeatability in Document Ranking: https://arxiv.org/abs/1807.05798
