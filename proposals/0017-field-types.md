# ESDM Extension Proposal 0017: Field Types

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM), see *Implementation status*
- **Target:** a *convention* over JSON Schema properties: one annotation gives a field a business
  type (select, rating, link, location...) with its checks and display hints. The same types are
  the types of custom fields (0003 section 8), one to one. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `command`, `event`, `aggregate` and `read-model` data properties (annotations); the
  generated input check; the 1003 catalog and the 1004 OpenAPI document (display hints)
- **Related:** 0003 (custom fields use these types), 0012 (file and image), 0009 (location),
  0004 (user, link visibility), 0002 (`check` expressions)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

JSON Schema knows `string`, `number`, `integer`, `boolean`, `array` and `object`. A form needs
more: a select list with labels and colors, a rating, a link to another record, a location. Each
product writes these by hand, and custom fields (0003) would invent a second list.

This proposal names one list of field types. Each type is:

1. a fixed **JSON Schema shape** (so every existing tool still reads the field),
2. a fixed set of **options** (keywords and type options),
3. a **check** the generated app runs at the door,
4. **display hints** for the console and the client contract.

A model field takes a type with `x-field-type: rating`. A custom field takes it with
`type: rating`. A named type (section 3) adds a customer's or the model's own rule, such as a
pattern, under a name. Both have the same options and the same checks, so a field can move from custom to
model (or back) without a change in behaviour.

## The idea in one example

```yaml
properties:
  tier:
    type: string
    x-field-type: select
    x-options:
      - { value: gold, label: Gold, color: amber }
      - { value: silver, label: Silver, color: gray }
  stars: { type: integer, x-field-type: rating, x-max: 5 }
  site: { type: object, x-field-type: location }
  supplier: { type: string, x-field-type: link, x-to: company }
  seats: { type: integer, x-field-type: integer, minimum: 1, x-check: "value <= 500" }
```

The same fields as custom field definitions:

```yaml
- { name: tier, type: select, options: [ { value: gold, label: Gold, color: amber }, { value: silver, label: Silver, color: gray } ] }
- { name: stars, type: rating, max: 5 }
- { name: site, type: location }
- { name: supplier, type: link, to: company }
- { name: seats, type: integer, rules: { minimum: 1 }, check: "value <= 500" }
```

## Motivation

Customers know these types from spreadsheet-like tools. A product that offers custom fields with
fewer types than its own model, or with other checks, gives two behaviours for the same field. One
list, one check, one display removes that.

## Why a convention

Every type is plain JSON Schema plus annotations. A tool that does not know this proposal still
reads a valid schema. The checks borrow JSON Schema keywords where they exist; only the parts
JSON Schema cannot say (a link, a select label) get an `x-` option.

## Specification

### 1. The types

| Type           | JSON Schema shape                                       | Options (model: `x-` prefix; custom field: plain)                                                           | Check at the door                                                                        |
|----------------|---------------------------------------------------------|-------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| `text`         | `string`                                                | `minLength`, `maxLength` (default and limit 1000), `pattern`                                                | one line, no control characters                                                          |
| `long-text`    | `string`                                                | `minLength`, `maxLength` (default and limit 10000), `markdown` (true/false)                                 | no control characters except line breaks                                                 |
| `email`        | `string`                                                | none                                                                                                        | one `@`, a domain with a dot, at most 254 characters; the domain is stored in lower case |
| `url`          | `string`                                                | `schemes` (default `https`, `http`)                                                                         | an absolute URL with an allowed scheme                                                   |
| `phone`        | `string`                                                | `region` (default country for numbers without `+`)                                                          | parses as a phone number; stored as E.164 (`+4923...`)                                   |
| `integer`      | `integer`                                               | `minimum`, `maximum`, `multipleOf`                                                                          | the keywords                                                                             |
| `number`       | `number`                                                | `minimum`, `maximum`, `decimals` (0 to 6), `format` (`plain`, `percent`, `currency`), `currency` (ISO 4217) | the keywords; at most `decimals` decimal places                                          |
| `rating`       | `integer`                                               | `max` (1 to 10, default 5)                                                                                  | 1 to `max`                                                                               |
| `boolean`      | `boolean`                                               | none                                                                                                        | none                                                                                     |
| `date`         | `string`, `format: date`                                | `minimum`, `maximum` (a date or `today`)                                                                    | a real calendar date in range                                                            |
| `datetime`     | `string`, `format: date-time`                           | `minimum`, `maximum` (a time or `now`), `precision` (`minute`, `second`)                                    | RFC 3339 with an offset; stored in UTC as `2026-12-13T13:00:00Z`, without a fraction     |
| `duration`     | `integer` (seconds)                                     | `minimum`, `maximum`, `precision` (`minute`, `second`)                                                      | whole minutes when the precision is `minute`                                             |
| `select`       | `string`, `enum`                                        | `options`: a list of `{ value, label, color }`, in display order                                            | one of the values                                                                        |
| `multi-select` | `array` of `string`, `uniqueItems`                      | `options` as above; `minItems`, `maxItems` (limit 50)                                                       | every item one of the values, no duplicates                                              |
| `link`         | `string` (one id) or `array` of `string` (`many: true`) | `to` (an aggregate of the domain), `many`, `maxItems` (limit 50)                                            | every id is a record of `to` that the caller may see (section 3)                         |
| `user`         | `string`                                                | `actors` (optional: the user must hold one of them)                                                         | a subject id; with own sign-in (0004 section 10), an existing account                    |
| `file`         | `string` (a file id)                                    | `upload-max`                                                                                                | the 0012 upload rules, kind `any` or `document` (option `kind`)                          |
| `image`        | `string` (a file id)                                    | `upload-max`                                                                                                | the 0012 upload rules, kind `image`                                                      |
| `location`     | `object` with `lat`, `lng` (`number`)                   | none                                                                                                        | latitude -90 to 90, longitude -180 to 180 (WGS 84)                                       |

Common options for every type: `required` (custom fields; a model field uses the schema's
`required` list), `default`, and `check`: one boolean 0002 expression over `value`. A check given
while the app runs may read only `value` and its quantifiers' variables, and the app interprets it
(R15-89); one that does not parse or reads another name is refused at definition. On a model field
the options are written `x-max`, `x-options`, `x-check` and so on; JSON Schema keywords (`minimum`,
`maxLength`, `pattern`) keep their own names on both sides. The limits of `date` and `datetime`
are no JSON Schema numbers, so a model field writes them `x-minimum` and `x-maximum`. A `select`
model field also carries `enum` with exactly the option values, so plain JSON Schema tools check it.

`color` is one of 12 names (`gray`, `red`, `orange`, `amber`, `yellow`, `lime`, `green`, `teal`,
`blue`, `indigo`, `purple`, `pink`), so every client can map it to its own palette.

### 2. Check order and errors

The app checks each field in this order: missing (`required`), JSON type, the type's own check,
the keywords, then `check`. The first failure per field is reported; every failing field is listed, in the order of the schema.
Custom fields (0003 section 8) follow the model fields, in the order of their definitions; when both
fail, one answer holds all their issues.
The answer is the family's `400 INVALID_INPUT` envelope; each entry of `details.issues` has the
field's `path` from the root of the command, plus the `rule` that failed and its `limit` when it has
one. A wrong JSON type and a value the type's own check refuses are both rule `type`; a keyword or an
option names itself (`maxLength`, `options`, `to`) (blueprint R15-85):

```json
{ "error": "INVALID_INPUT", "message": "...",
  "details": { "errorCode": "INVALID_INPUT",
               "issues": [ { "path": ["data", "stars"], "rule": "max", "limit": 5 },
                           { "path": ["data", "customFields", "tier"], "rule": "options" } ] } }
```

A `pattern` is an ECMA-262 regular expression, checked at generate time (model) or at definition
time (custom field) to run in linear time, and run with a 50 ms limit.

### 3. Named types

A named type is one type of section 1 with fixed options, saved under a name, so many fields share
one rule (a postal code, an order number, an internal article code):

```yaml
postal-code-de:
  base: text
  pattern: "^[0-9]{5}$"
  label: Postal code
  message: "Five digits, e.g. 12345"
```

- `base` is a type of section 1, never another named type. The named type takes the options of its
  base. A field that uses it may tighten them (a shorter `maxLength`, a higher `minimum`), never
  loosen them; the stricter value wins.
- `label` is for forms and the console; `message` is the text a client shows when the value fails.
  The failing issue names the type and carries the message:
  `{ "path": [...], "rule": "pattern", "type": "postal-code-de", "message": "Five digits, e.g. 12345" }`.
- Names are lower-case kebab-case and never the name of a type of section 1.

**Two places, one meaning.** A named type is defined either in the model or by a customer while the
app runs. Both are used the same way, by a model field (`x-field-type: postal-code-de`) or by a
custom field (`type: postal-code-de`).

| Where       | How                                                                                                             | Seen by                                                                        |
|-------------|-----------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| model       | a file `<domain>.fieldtypes.yaml` beside the model, an extension kind like 0001's `*.statemachine.yaml` (below) | every tenant; checked at generate time                                         |
| at run time | the generated commands `define-type`, `change-type`, `remove-type` of the `custom-fields` context               | only the tenant that defined it; checked at definition time with the same lint |

The model file:

```yaml
apiVersion: esdm-extensions.io/field-types/v1
kind: field-types
domain: sites
types:
  postal-code-de: { base: text, pattern: "^[0-9]{5}$", label: Postal code, message: "Five digits, e.g. 12345" }
  article-code: { base: text, pattern: "^[A-Z]{2}-[0-9]{4}$", label: Article code, message: "Two letters, a hyphen, four digits" }
```

ESDM's own lint does not read this file, as with 0001, so `esdm lint` stays green.

- A tenant's name may not repeat a model name; the model always wins.
- `change-type` applies to new commands only. An old value that no longer fits stays readable and is
  treated as missing by filters and sorts, as for a changed field definition (0003 §8).
- `remove-type` is refused (`409 TYPE_IN_USE`) while a custom field of the tenant uses the type.
- A model field may use only model types, because the model must not depend on data of one tenant.
- At most 50 named types per tenant.

### 4. Links

A `link` names an aggregate of the same domain. The app checks that each id is a record of that
aggregate (it has at least one event; else the issue has rule `to`) and that the caller may see it: when the aggregate's
records are shown through a query with a row rule (0004 section 5), the caller must pass it. So a
link never points across tenants. A link to a record that is later deleted or erased stays stored;
a read shows it as a dangling id, and a client renders it as "removed".

### 5. Where the types show

- **1003 catalog:** each field with its type and options, so the console renders a select with its
  colors, a rating with stars, a map for a location.
- **1004 OpenAPI:** the JSON Schema shape, plus `x-field-type` and the options as `x-` extensions.
  The checks that JSON Schema can say are plain keywords, so a generated client checks them in the
  browser.
- **0008 and 0009:** filters and sorts follow the type: a range for `integer`, `number`, `rating`,
  `date`, `datetime`, `duration`; equals and lists for `select` and `link`; "contains any" for
  `multi-select`; a select sorts by its option order, not by the value; a `location` is a geo point
  for `near` (0009 section 6 may name a `location` field instead of two numbers).

### 6. Data classes (0003)

A typed field takes its `x-data-class` mark like any field. `email`, `phone`, `user` and `location`
are usually `personal`; the lint warns when they are `none` (W1). `file` and `image` follow 0012
section 6.

### 7. Conformance

The C4 scenario `field-types.yaml` sends, for each type, one valid value (`200`, answered unchanged,
or normalised for `email`, `phone` and `datetime`) and one value per check that fails (`400` with
the right field and rule). It runs the same rows against a model field and a custom field of the
same type, and the answers must be equal. It also checks a named type defined in the model and the
same named type defined by a tenant: both refuse the same values with the same issue and message,
and another tenant cannot use the tenant's type.

## Validation

Errors:

| Code | Rule                                                                                                                                                                                                          |
|------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | `x-field-type` names no type of section 1.                                                                                                                                                                    |
| E2   | The property's JSON Schema shape does not match the type.                                                                                                                                                     |
| E3   | An option that the type does not take, or a value out of its limits (`max` 11, `decimals` 7).                                                                                                                 |
| E4   | A `select` or `multi-select` without options, or with a duplicate value; a `color` not in the list; a model field whose `enum` differs from its option values.                                                |
| E5   | A `link` whose `to` is no aggregate of the domain.                                                                                                                                                            |
| E6   | A `pattern` that is not valid or not linear; an `x-check` that is not a boolean 0002 expression over `value`.                                                                                                 |
| E7   | A named type whose `base` is not a type of section 1, whose name is a type of section 1 or not kebab-case; a field that loosens an option of its named type; a model field that uses a type no model defines. |

Warnings:

| Code | Rule                                                                         |
|------|------------------------------------------------------------------------------|
| W1   | An `email`, `phone`, `user` or `location` field marked `x-data-class: none`. |

## How it composes

- **0003.** A custom field's `type` is a type of this list, with the same options and checks.
- **0004.** `user` checks accounts under own sign-in; `link` respects row rules.
- **0008 / 0009.** Filters, sorts and `near` follow the type.
- **0012.** `file` and `image` are upload fields, as model and as custom fields: a custom one is the
  file part `<property>.<field>` of the record's multipart doors (R15-90).
- **1003 / 1004.** Catalog and OpenAPI carry the type and its options.

## Backwards compatibility

A property without `x-field-type` keeps plain JSON Schema behaviour.

## Out of scope

- Computed fields (formulas), buttons, signatures: not field values.
- Creator, created and changed times, running numbers: the event metadata already holds them.
- Rich text beyond Markdown.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The example
[`examples/0017-field-types/model/`](../examples/0017-field-types/model/) and the C4 scenario
[`conformance/scenarios/field-types.yaml`](../conformance/scenarios/field-types.yaml) cover
section 7. The rules are R15-39, R15-44 to R15-46, R15-56 and R15-85 to R15-90 of the
[blueprint](../blueprint/BLUEPRINT.md). Of section 4, the check that a link names a record is
built; the check that the caller passes the row rule of the linked records is not yet.

## Prior art

- **JSON Schema 2020-12:** the shapes and keywords.
- **Spreadsheet-like databases (SeaTable, Airtable, Baserow):** the list of business types users
  expect: select with colors, rating, duration, link, collaborator, location.
- **E.164** (phone numbers), **RFC 3339** (times), **ISO 4217** (currencies), **WGS 84** (positions).

## References

- JSON Schema validation vocabulary: https://json-schema.org/draft/2020-12/json-schema-validation
- [0002](0002-feel-rule-expressions.md), [0003](0003-data-classes.md),
  [0004](0004-actors-and-access.md), [0008](0008-query-parameters.md),
  [0009](0009-search-index.md), [0012](0012-uploads.md),
  [1003](1003-domain-console-contract.md), [1004](1004-client-contract.md)
