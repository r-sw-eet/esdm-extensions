# ESDM Extension Proposal 0014: Mail Content

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*. Rendering beyond plain text and holes (HTML generation, inlining,
  design) is a 1005 stub, not a mail rule
- **Target:** a *convention* over 0010's outbound wiring: a call may name a template in the
  model. **No schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the outbound files of 0010 (one new optional key per call), the app's served
  files
- **Related:** 0010 (the send), 0002 (the expressions that fill a template's holes), 0020 (a
  notification's mail channel renders the same way)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour. Where it makes claims about existing ESDM, those are marked **MEASURED** or
> **DOCUMENTED**.

## Summary

0010 sends a provider's template by id: `templateId: 12`. **MEASURED:** the products that mail
people hold the words in the provider's web UI (templates maintained in a browser; a text change
means a provider login, no review, no git history). The words a product
sends are product content, like a page's text, and belong where the model lives.

This proposal adds one optional key to an outbound call:

1. **`template`** names a file next to the wiring: `template: welcome.mail.yaml`.
2. **That file holds the mail as content**: subject and body per locale, holes for the values
   (0002 FEEL expressions over `event` and `command`, like 0010's body fields), the sender.
3. **The generated handler renders before it sends**: it evaluates the holes, picks the locale
   (the template names the field that carries it, default `event.locale`), and hands the
   rendered mail to the call's body fields as the value `mail` (`mail.subject`, `mail.text`,
   ...), so each provider's own body shape is written in the wiring, as every 0010 body is.
4. **Plain text, then HTML**: a body is `text` (required) and `html` (optional); no markdown, no
   templating language, no conditionals. A hole is `{{ expression }}`, nothing else.
5. **A call names either a `template` or the provider's own template id, never both.**

## The idea in one example

`external-systems/outbound/postbox.yaml`:

```yaml
system: postbox
base-url: https://api.postbox.example/v3
auth: { kind: header, env: POSTBOX_API_KEY, header: api-key }
calls:
  send-welcome-mail:
    method: POST
    path: /smtp/email
    template: welcome.mail.yaml
    body:
      to: { type: string, from: event.email }
      subject: { type: string, from: mail.subject }
      text: { type: string, from: mail.text }
      sender: { type: object, from: mail.sender }
```

`external-systems/outbound/welcome.mail.yaml`:

```yaml
locales:
  de:
    subject: "Willkommen, {{ event.name }}"
    text: |
      Hallo {{ event.name }},

      Ihre Firma ist jetzt im Verzeichnis.
  en:
    subject: "Welcome, {{ event.name }}"
    text: |
      Hello {{ event.name }},

      your company is now listed.
sender: { name: Directory, email: noreply@directory.example }
locale-from: event.locale
default-locale: de
```

The handler renders the German or English mail from the event's locale and posts it. A wording
change is a git commit.

## Motivation

### Wording is product surface

The welcome mail is the first thing a customer reads. It changes with the product (new plan,
new tone, a legal line), it is reviewed by the same people who review pages, and it must be
per-locale. Provider template UIs give none of that: no review, no diff, no locale file next
to the code.

### The holes are already defined

0010's body fields map values with 0002 expressions; the same expressions fill a subject hole.
The template file adds no language, only content.

## Why a convention

- **Content next to wiring, next to model.** The mail file lives where the wiring lives, under
  `external-systems/outbound/`, so one review sees the send and the words.
- **No new templating language.** `{{ expression }}` with 0002's subset is the whole grammar;
  loops, conditionals and filters are refused (E3). A mail is a page of text, not a program.
- **The provider stays the sender.** We render; the provider delivers, tracks bounces and
  manages suppression. Nothing about 0010's auth, retry or logging changes.

## Specification

### 1. The template file

Next to the outbound wiring, named by the call's `template` key. Shape:

| Key              | Rule                                                                                                                |
|------------------|---------------------------------------------------------------------------------------------------------------------|
| `locales`        | a map of locale code to `{ subject, text, html? }`; at least one; each subject and text may hold `{{ expr }}` holes |
| `sender`         | `{ name, email }`; the email is a literal or `${ENV_NAME}`                                                          |
| `locale-from`    | a 0002 expression naming where the locale value lives, default `event.locale`                                       |
| `default-locale` | required: a locale of the file, used when the value names no locale of the file                                     |

**Picking the locale.** The value of `locale-from` is compared without case: a locale of the file
with the same code wins, else one with the same primary language (`de-AT` picks `de`), else
`default-locale`. The primary language is the part before the first `-`; among the file's locales
of that language, one that is exactly the primary language wins over a regional one, else the
first in file order. A null value picks `default-locale`.

Holes: `{{ ` and ` }}` around one 0002 expression, evaluated over the same context as 0010's
body fields (`event`, `command`). Anything else inside the braces is an error at generation
time, never at send time.

**A hole's text.** Null is the empty text, a text is itself, a number or a boolean is its FEEL
text (a number is its shortest round-trip decimal, never with an exponent, and -0 is `0`), a date
its ISO text, a list or a context its compact JSON in its own order. A subject is one line: line
breaks and tabs become spaces, in its literal text as in its holes. A hole that fails at send
time renders empty. In `html`, the hole's text is HTML-escaped (`&`, `<`, `>`, `"`, `'`), so a value
cannot add markup; `text` is not escaped. Rendering never fails at send time.

### 2. The call

A call with `template` must not carry a provider template id in its body (E2): a body field
whose name, in lower case without `-` and `_`, is `templateid`. Its body fields are 0010's, and
their `from` expressions read one more value, `mail`:

| Value                       | Is                                |
|-----------------------------|-----------------------------------|
| `mail.subject`, `mail.text` | the rendered subject and text     |
| `mail.html`                 | the rendered html, or null        |
| `mail.sender`               | `{ name, email }` of the template |
| `mail.locale`               | the locale code picked            |

The body must use `mail.subject` and `mail.text` (E6), so the rendered words go somewhere.

### 3. What the generated handler does

Before the call runs (after the commit, as 0010 says): evaluate `locale-from`, pick the locale,
evaluate the holes in subject and body, render, and send the rendered mail through the call.
Each attempt renders the same event again and gets the same mail; the attempts share one
`Idempotency-Key` (0010). A `sender.email` of the form `${NAME}` whose variable is unset or empty
is not sent and fails as 0010's unset credential does. The rendered words are never logged.

### 4. Conformance

The scenario's mock provider records every body it received. Listed events with `locale: de`,
`en`, `en-GB` and none must produce mails with the subject and text of the right locale, and a
name with `<` in it arrives as written in the text. A hole referencing an unknown field is a
generation-time error, so no scenario row is needed for it.

## Validation

Errors:

| Code | Rule                                                                                                                     |
|------|--------------------------------------------------------------------------------------------------------------------------|
| E1   | `template` names no file next to the wiring, or the file is not a template; a `*.mail.yaml` file no call names.          |
| E2   | A call carries both `template` and a provider template id in its body.                                                   |
| E3   | A hole is not exactly one 0002 expression, or uses a construct outside the subset (a conditional, loop or filter); `locale-from` is no 0002 expression over the call's values. |
| E4   | No `default-locale`, or it names no locale of the file.                                                                  |
| E5   | A locale block misses `subject` or `text`, an `html` is no text, or `sender.email` is neither a literal (a non-empty text without `$` or white space) nor `${ENV}`. |
| E6   | A call with `template` whose body does not use `mail.subject` and `mail.text`; `mail` read by a call without `template`. |

## What the generator compiles it to

```
// generated (pseudocode), inside the send-welcome-mail call
locale = pick(feel(locale-from, context), template.locales, template.defaultLocale)
block = template.locales[locale]
mail = { subject: render(block.subject, context), text: render(block.text, context),
         html: block.html ? renderEscaped(block.html, context) : null,
         sender: template.sender, locale }
return http(post(call.path, mapFields(call.body, { ...context, mail })))   // 0010
```

## How it composes

- **0010.** The template is one more key on a call; the send, auth, retry and after-commit rule
  are 0010's.
- **0002.** The holes are 0002 expressions; the same binder and evaluator as guards and
  mappings.
- **0013.** A recurring job may send digests: its command's event feeds the holes.
- **1004.** Nothing: mails are outbound, no HTTP surface is added.
- **1005.** Rendering beyond text and holes is a stub at the projection post-step seat.

## Backwards compatibility

A call without `template` sends exactly as 0010 defines it. A template file nothing references
is an error (E1), so no orphan content. Template files end in `.mail.yaml`, so 0010's walk of the
outbound folder reads them as templates, not as wiring (its W6 does not fire for them).

## Out of scope

- **HTML design, headers, footers, inlining, any rendering beyond plain text and holes**:
  a **1005 stub**: the template carries the `text` and the
  holes; a product that needs generated HTML declares `custom: <name>` at the projection
  post-step seat and renders in the stub's hand-written body. If `html` is given, it is
  given whole.
- **Attachments**: 0012's uploads store files; a mail attachment is a later extension.
- **Transactional vs marketing flows, unsubscribe links**: product content inside the text.
- **Other channels** (SMS, push): the same shape would fit, but nothing is modeled until a
  product asks.

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-16 to R17-22 of the [blueprint](../blueprint/BLUEPRINT.md). The example is
[`examples/0014-mail-content/`](../examples/0014-mail-content/) (wiring, one template with two
locales), and the C4 scenario [`mail-content.yaml`](../conformance/scenarios/mail-content.yaml) runs
it on both targets.

## Prior art

- **mjml, handlebars-based mail tooling:** richer grammars for design-heavy mail; this
  proposal deliberately stays under them (text and holes) because the model's mail is
  transactional.
- **gettext `.po` files:** per-locale content with holes, decades old; the locale map is the
  same idea in YAML.

## References

- [0010](0010-external-systems.md), [0002](0002-feel-rule-expressions.md),
  [0020](0020-notifications.md), [1003](1003-domain-console-contract.md)
