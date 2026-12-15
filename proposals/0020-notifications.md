# ESDM Extension Proposal 0020: Notifications

- **Status:** Accepted in esdm-extensions on 2026-12-15 (not part of upstream ESDM), see
  *Implementation status*
- **Target:** a new ESDM *extension kind* `notification` (in `*.notify.yaml` files): "on event Y,
  notify recipients Z with template T". The generated app resolves the recipients, keeps an in-app
  inbox, and delivers through channel adapters. **No change to the core schema**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** the generated runtime (a notification subscription and a delivery worker beside the
  projections), the HTTP surface (inbox, preferences and push doors), PostgreSQL tables on both
  targets
- **Related:** 0014 (the template approach, and mail as a channel), 0010 (chat channels and mail
  are outbound calls), 0015 (webhooks as a channel), 0016 (the inbox goes live over the stream),
  0003 (personal values in a notification, forget), 0004 (recipients by actor, tenants, access to
  the inbox), 0002 (conditions and holes), 0011 host platforms amendment (the host activity feed
  channel), 1002 (cursor and failures), 1004 (the doors in OpenAPI), 0019 (the export lists the
  inbox)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

"Tell the customer when the order ships." "Tell the company's admins when an inquiry comes in."
Every product says this, and every product builds it by hand: a handler that looks up who to tell,
a table for the bell icon, a mail call, maybe a push message, a Slack hook for the team. Each piece
has its own retry logic and its own idea of who opted out.

This proposal makes the rule a model fact and the plumbing a generator fact:

1. **A `notification` document** names the event, an optional condition, the recipients and the
   template. Recipients are subjects from the event, every holder of an actor in a tenant, or
   everyone who worked on the record.
2. **One template, rendered per channel**: a title, a text and a link per locale, with 0014's
   `{{ expression }}` holes.
3. **Channels are adapters**: the in-app inbox (a generated table with doors, live over 0016),
   mail (an 0010 call, as 0014), web push (RFC 8030 with VAPID), chat platforms (incoming webhooks
   of Slack, Microsoft Teams, Mattermost, as 0010 calls), webhooks (0015), and the host activity
   feed of the 0011 host platforms amendment.
4. **Each person picks their channels** per notification, within what the model allows.
5. **Personal values are rendered late**: the inbox stores references and renders at read time, so
   `forget` (0003) also clears what notifications showed. What left the app (a sent mail) is out of
   reach, and the lint says so.

## The idea in one example

```yaml
apiVersion: schema.esdm.io/notification/v1   # extension group (illustrative; to be assigned)
kind: notification
name: inquiry-received
scope: { domain: directory }
on: { boundedContext: inquiries, aggregate: inquiry, event: inquiry-sent }
when: event.spam = false
tenant: event.companyId
recipients:
  - actors: [company-admin]
template: inquiry-received.notice.yaml
channels:
  inbox: { default: on, locked: true }
  mail: { default: on, call: postbox.send-mail, address: { query: contact, field: email } }
  push: { default: off }
  chat: {}
```

`inquiry-received.notice.yaml`:

```yaml
locales:
  de:
    title: "Neue Anfrage von {{ event.senderName }}"
    text: "{{ event.subject }}"
  en:
    title: "New inquiry from {{ event.senderName }}"
    text: "{{ event.subject }}"
link: '"/inquiries/" + event.inquiryId'
default-locale: de
erased: { de: "(gelöscht)", en: "(erased)" }
```

When an inquiry for company `t-7` is stored, every known `company-admin` of tenant `t-7` gets an
inbox item (live in an open browser over 0016) and a mail; those who turned push on get a push
message; and the company's registered team channel gets one chat post. The sender's name is a
personal value: after the sender is forgotten, the inbox shows "(gelöscht)" in its place.

## Motivation

### Who to tell is a domain fact

"The admins of the company the inquiry is for" is as much a domain rule as a guard. It reads the
event and the actors of 0004. Written in a handler, it hides in code the next regeneration owns;
written in the model, the console can show it and the lint can check it.

### The delivery is the same every time

An inbox, a mail, a push message and a chat post differ in their last step only. The hard parts are
shared: render per locale, respect the person's choice, retry what failed, never send twice, and
forget what must be forgotten. Those belong in the generator, once.

### Personal data spreads through notifications

A notification text is the easiest way for a name to end up copied into a table that `forget` does
not know. Rendering at read time from references keeps the inbox inside 0003's rules.

## Why an extension kind

A notification is not a core `event-handler`: it has recipients, a template and per-person
choices, none of which the core kind can hold without stuffing strings into annotations. A
separate kind keeps `esdm lint` green, as 0001 did. Every expression inside it is 0002; the
template is 0014's grammar. No new language.

## Specification

### 1. The notification document

| Key             | Rule                                                                                                                                                                          |
|-----------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `on`            | one event: `{ boundedContext, aggregate, event }`                                                                                                                             |
| `when`          | optional: one boolean 0002 expression over `event` and `caller`, also `flags` (0002 flags amendment)                                                                          |
| `tenant`        | optional: one 0002 expression over `event` and `caller` answering the notification's tenant; default the tenant of the event's record (the caller of its first event, R15-67) |
| `recipients`    | a list of recipient rules (section 2); at least one, unless the only channels are `chat` and `webhook`                                                                        |
| `notify-caller` | `false` by default: the person who caused the event (`caller.subject`) is taken out of the recipients                                                                         |
| `template`      | a template file (section 3) beside the document                                                                                                                               |
| `channels`      | a map of channel name to its settings (section 4); at least one                                                                                                               |

`event` is the event in its current shape (0018), with its personal values joined (R15-61 lets a
reaction read them by reference). `caller` is the event's caller metadata (0004 section 8).

### 2. Recipients

A recipient is a subject (a `caller.subject` of 0004). Each rule adds subjects:

| Rule                     | Adds                                                                                       |
|--------------------------|--------------------------------------------------------------------------------------------|
| `subject: <expression>`  | the subject id, or each id of a list, that the 0002 expression answers                     |
| `actors: [<actor>, ...]` | every known subject of the notification's tenant that holds one of the actors (below)      |
| `record-callers: true`   | every distinct `caller.subject` of the record's earlier events (everyone who worked on it) |

The union is taken, null and duplicates dropped, then the caller (`caller.subject`, and
`caller.realSubject` when someone acted for them) is removed unless `notify-caller`.

**Known subjects.** The app does not own the identity provider's user list, so `actors` reads a
generated directory, `notification_directory` (subject, tenant, actors, seen at). It is filled from:

- own sign-in accounts (0004 section 10: `sign_in_accounts`),
- custom role grants (0004 section 6: `role-grants`, for the doors' actors a role opens),
- every authenticated request: the app writes the caller's subject, tenant and actors, at most once
  per `NOTIFY_DIRECTORY_REFRESH_MS` per subject.

A person who never used the app and has no own account is not known; see the open points. The
directory holds ids only (`none` data).

**Tenants.** An `actors` rule reads the notification's tenant: recipients by role never cross
tenants, and a notification without a tenant reaches nobody by role. An inbox item of an `actors`
recipient carries that tenant and shows only when its recipient calls from it, also when a
`subject` rule reaches the same recipient. A `subject` or `record-callers` rule may name anyone; an
item of a recipient that only such rules reach carries no tenant and shows whatever tenant the
recipient calls from.

### 3. The template

A file `*.notice.yaml`, 0014's shape with other keys:

| Key              | Rule                                                                                                                                          |
|------------------|-----------------------------------------------------------------------------------------------------------------------------------------------|
| `locales`        | locale code to `{ title, text, html? }`; `title` and `text` required, holes `{{ expr }}` as 0014                                              |
| `link`           | optional: one 0002 expression answering a path or URL, or a `+` chain of such parts joined as texts (`"/inquiries/" + event.inquiryId`); a path is resolved against `APP_BASE_URL` (1009), and stays a path while that is unset |
| `default-locale` | required (every recipient may have another locale)                                                                                            |
| `erased`         | optional: locale code to the text that stands for an erased personal value; default `-`                                                       |

Holes read `event`, `caller` and `recipient` (`{ subject, locale }`). Like 0014: no loops, no
conditions, no filters (E5).

**The recipient's locale** is their preference (section 6), else `default-locale`.

**Per channel:**

| Channel     | Gets                                                                             |
|-------------|----------------------------------------------------------------------------------|
| `inbox`     | title, text, link                                                                |
| `mail`      | subject = title; text, with the link as its last line; `html` when given         |
| `push`      | title; body = text cut to `NOTIFY_PUSH_TEXT_MAX` code points; the link as `url`  |
| `chat`      | title, text and link, formatted by the platform adapter (section 4)              |
| `webhook`   | title, text, link, locale, the notification name and the recipients' subject ids |
| `host-feed` | title, text, link, per the host (0011 host platforms amendment)                  |

Rendering beyond that (a branded HTML mail) is a 1005 stub at the mail channel, as 0014 says.

### 4. Channels

| Channel     | Settings                                                                  | Delivers to                                  |
|-------------|---------------------------------------------------------------------------|----------------------------------------------|
| `inbox`     | `default`, `locked`                                                       | each recipient                               |
| `mail`      | `default`, `locked`, `call` (an 0010 outbound call), `address` (below)    | each recipient                               |
| `push`      | `default`, `locked`                                                       | each push subscription of each recipient     |
| `chat`      | none                                                                      | each chat target of the event's tenant, once |
| `webhook`   | none                                                                      | the 0015 subscriptions, once                 |
| `host-feed` | `default`, `locked`, `host` (a host of the 0011 host platforms amendment) | each recipient signed in through that host   |

`default` is `on` or `off`; `locked: true` means the person cannot turn the channel off (a security
notice). `locked` needs `default: on` (E6).

**Inbox.** A row per recipient in `notification_inbox` (section 5). No outside call.

**Mail.** The `call` names a call of an outbound wiring file (0010) as `<system>.<call>`, with no
`template` and no provider template id of its own (the notification is the template). Its body
fields read the value `mail` of 0014: `mail.subject` is the title, `mail.text` the text with the
link as its last line, `mail.html` the html or null, `mail.locale` the recipient's locale, and
`mail.to` the recipient's address; `mail.sender` is null, so a sender is a constant of the body.
The address comes from `address: { query, field }`: the app calls the 0008 query as that recipient
(their subject, tenant and actors from the directory, so their row rule applies), without
parameters, and takes the field of its first row. With own sign-in and no `address`, it is the
sign-in name when that field is an e-mail (0017 `email`). A recipient without an address is
skipped with a log line.

**Push.** Web Push (RFC 8030), with VAPID (RFC 8292) and the payload encrypted for the browser (RFC
8291). The app reads `PUSH_VAPID_PRIVATE_KEY` and `PUSH_VAPID_SUBJECT` (a `mailto:` or `https:` URL);
a model with a `push` channel does not start without them (exit 78). The payload is JSON
`{ id, title, body, url }`, sent with `TTL` `NOTIFY_PUSH_TTL_S` and `Urgency: normal`. A `404` or
`410` from the push service deletes that subscription.

**Chat.** A chat target is registered at runtime by a tenant's admins, like a 0015 webhook:

| Door                                      | Rule                                                                                                                      |
|-------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| `POST /notifications/chat-targets`        | `{ platform, url, notifications }`; `platform` is `slack`, `teams` or `mattermost`; `url` an `https` incoming webhook URL |
| `GET /notifications/chat-targets`         | the targets of `caller.tenant`, without the URL                                                                           |
| `DELETE /notifications/chat-targets/{id}` | removes it                                                                                                                |

The doors are open to the domain's `role-admins` actors (0004 section 6) and need a caller with a
tenant. The URL passes the same check as a 0015 subscription URL. It works as a credential, so it
is stored as an `encrypt` secret (0003 section 5), never logged and never answered; a log line
names the target by its id. One post goes to each target of the notification's tenant that lists
the notification, rendered in the template's `default-locale`. The adapters are generated 0010
calls with the target's URL as their base URL:

| Platform     | Body                                                                                                                     |
|--------------|--------------------------------------------------------------------------------------------------------------------------|
| `slack`      | `{ "text": "*<title>*\n<text>\n<link>" }`                                                                                |
| `mattermost` | the same body (its incoming webhooks take the Slack shape)                                                               |
| `teams`      | a message with one Adaptive Card: a `TextBlock` for the title (bold), one for the text, an `Action.OpenUrl` for the link |

**Webhook.** The notification goes out through 0015 as one CloudEvent of type
`notification.<name>`, to the subscriptions that list that type. A subscription may list it only when
the notification is named in the domain's `esdm-extensions.io/delivers` list (0015 E1 applies). The
webhook carries the finished text: its `data` is `{ notification, title, text, link, locale,
recipients }`, rendered in `default-locale` when the delivery is handed to 0015. The CloudEvent's
`id` is the delivery key, its `subject` the record id and its `time` the time the delivery row was
written; `recipients` are the sorted subjects of the inbox rows and outside deliveries of that
event.
From then on the delivery is 0015's: its signature, headers, retries and halt per subscription.

**Host feed.** Defined by the [0011 host platforms amendment](0011-oidc-verification.md#amendment-2026-12-15-host-platforms):
an 0010 call to the host's activity feed API for each recipient whose subject came from that host.
The call reads the value `feed: {user, organisation, title, text, link, locale}`, as the mail call
reads `mail`.

### 5. What the app runs

**The notification subscription.** One subscription per notification document on the event feed,
with its own durable cursor (1002 section 7). For each event of the `on` type:

1. Evaluate `when`; false is a skip (no log line per event, one counter).
2. Resolve the recipients (section 2); apply each recipient's preferences (section 6).
3. In one PostgreSQL transaction, write the inbox rows and one `notification_deliveries` row per
   outside delivery, each with the key `<notification>:<event id>:<recipient or target>:<channel>`,
   which is unique. A second run of the same event writes nothing new.
4. Move the cursor.

A failure in steps 1 to 3 (a query that fails, a store that is down) follows 1002: transient
failures retry, other failures count and halt this notification's subscription. The other
subscriptions go on.

**The delivery worker.** Sends the pending `notification_deliveries` rows, rendering each at send
time (section 7):

- A transient answer (no answer, `429`, `502`, `503`, `504`, as 1002 section 16) retries with
  backoff, until `NOTIFY_MAX_AGE_MS` after the row was written.
- Any other answer without `2xx` counts; after `NOTIFY_ATTEMPTS` the row is `failed`.
- Every call sends the delivery key as its `Idempotency-Key` (1002 section 16).
- **A failed delivery does not halt anything.** One person's dead push endpoint or one tenant's
  broken chat hook must not stop everyone else's notifications. It is logged at error level and
  counted on `/health` (`notifications: { pending, failed }`); `ops notifications retry
  <delivery id | --failed>` sends it again. This is a deliberate difference from 1002 section 2:
  the event was handled (the delivery row exists); a delivery is data with a state, not a step of
  the feed.

**The inbox is not a read model.** Its rows depend on who was a known recipient at the time of the
event, so a replay would give other rows. `ops rebuild` leaves it alone, and the projections'
replay does not touch it. On a first start a notification subscription begins at the newest event,
as a policy does: nobody is told about the past. `ops notifications rewind <notification>` marks
its cursor for a rewind, and the delivery worker replays that notification from the start up to the
head, then moves the cursor on; the unique keys make that write nothing twice.

### 6. Doors for the recipient

All need a token (`401` without one). They answer in the 0008 and 1003 shapes.

| Door                                            | What it does                                                                                                                                                                                                      |
|-------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `GET /notifications`                            | the caller's inbox, newest first, rendered in the caller's locale: `{ items, total, unread }`, an item `{ id, notification, title, text, link, createdAt, readAt }`; parameters `unread=true`, `page`, `pageSize` |
| `POST /notifications/read`                      | `{ ids }` or `{ all: true }`; marks them read; answers `{ marked }`. Ids that are not the caller's are ignored, so the door never tells whether an id exists                                                      |
| `GET /notifications/preferences`                | every notification that can reach the caller, each channel with `on` and `locked`, and the caller's `locale`                                                                                                      |
| `PUT /notifications/preferences`                | `{ locale?, channels: [{ notification, channel, on }] }`; turning off a `locked` channel is `409 CONFLICT`, `details.errorCode` `PREFERENCE_LOCKED`                                                               |
| `GET /notifications/push-key`                   | the VAPID public key                                                                                                                                                                                              |
| `GET /notifications/push-subscriptions`         | the caller's subscriptions: `id`, `createdAt` and the endpoint's origin, never the full endpoint                                                                                                                  |
| `POST /notifications/push-subscriptions`        | a browser `PushSubscription` (`endpoint`, `keys.p256dh`, `keys.auth`); the endpoint passes the URL check of a 0015 subscription; answers its id                                                                   |
| `DELETE /notifications/push-subscriptions/{id}` | removes one of the caller's subscriptions                                                                                                                                                                         |

- An item belongs to `caller.subject`. The inbox shows the items of the caller's tenant and the
  items with no tenant.
- **Acting as** (0004 section 7): a support person acting for a user may read the inbox (they see
  what the user sees); `read`, `preferences` and push doors refuse with `403 ACTING_AS_REFUSED`.
- **Live.** The stream of 0016 takes the reserved type `notifications`:
  `GET /events/stream?types=notifications` sends each new inbox item of the caller as an SSE event
  `notification`, rendered, after it is written. This amends 0016 section 1: a reserved type that is
  filtered per caller, not per event type, and a model with a notification has the stream door when
  the domain names `stream-actors`. A model event may not be named `notifications` (E8).
- Preferences, push subscriptions and the read state are runtime rows in PostgreSQL, not events:
  they are the person's settings, like the sessions of 0004 section 10.

### 7. Personal data and forget (0003)

- **The inbox stores references, not text.** A row holds the notification name, the event id, the
  recipient, the tenant, the time and the read time. The title and text are rendered on each read
  from the event, with the personal values joined then. An erased value renders as the template's
  `erased` text.
- **Outside channels render at send time.** A value erased before the send is sent as `erased`.
- **What was sent is out of reach.** A mail, a push message, a chat post or a webhook delivery
  cannot be called back. The lint warns (W2) when a hole reads a personal field and the channel
  leaves the app to someone who is not that field's data subject (`chat`, `webhook`, and `mail`,
  `push` or `host-feed` to recipients by `actors` or `record-callers`).
- **Forget of a recipient** deletes their inbox rows, preferences, push subscriptions, directory row
  and pending deliveries to them, after the forget write, retried until done and repeated at boot
  (as 0003 section 7 does for files).
- **Export (0019)** lists the person's inbox, preferences and push subscriptions.

### 8. Stored shapes (PostgreSQL, both targets)

| Table                      | Columns                                                                                                                                    |
|----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------|
| `notification_directory`   | `subject`, `tenant`, `actors` (jsonb), `seen_at`                                                                                           |
| `notification_inbox`       | `id`, `notification`, `event_id`, `subject` (the event's store subject), `recipient`, `tenant`, `created_at`, `read_at`                    |
| `notification_deliveries`  | `key` (unique), `notification`, `event_id`, `subject`, `tenant`, `channel`, `recipient` or `target`, `state`, `attempts`, `next_at`, `last_error`, `created_at` |
| `notification_preferences` | `subject`, `notification`, `channel`, `on`; one row per choice that differs from the default                                               |
| `notification_locales`     | `subject`, `locale`                                                                                                                        |
| `push_subscriptions`       | `id`, `subject`, `endpoint`, `p256dh`, `auth`, `created_at`                                                                                |
| `chat_targets`             | `id`, `tenant`, `platform`, `secret_key` (the `secrets` row of the URL), `notifications` (jsonb), `created_at`                             |

On the EventSourcingDB target the app needs PostgreSQL for these, as for 0003 (exit 78 without
`PG_URL`). The notification subscription reads the same feed on both targets.

### 9. Conformance

A C4 scenario on both targets, with the runner's outbound mock standing in for the mail provider
and its webhook receivers for the push service and the chat platforms:

- an inquiry for tenant `t-7` puts an item into the inbox of each known `company-admin` of `t-7`
  and none of `t-8`; the sender (the caller) gets none;
- the inbox answers the rendered German title for a recipient with locale `de`; `read` marks it;
  a foreign id in `read` is ignored;
- a recipient who turned mail off gets no mail; turning off the locked inbox is `409`;
- the mail mock receives one mail per recipient with the rendered subject; a `500` then `200`
  records two attempts with one `Idempotency-Key`;
- a push subscription receives an encrypted message the runner can decrypt with its test keys; a
  `410` deletes the subscription;
- a `teams` and a `slack` target each receive one post of their shape; the target URL appears in no
  answer and no log;
- an open stream with `types=notifications` receives the new item;
- after `forget` of the sender, the item renders the `erased` text; after `forget` of a recipient,
  their inbox, preferences and push subscriptions are gone;
- `ops notifications rewind` writes no second inbox row and sends nothing twice.

## Validation

Errors:

| Code | Rule                                                                                                                                                                                                                                                                                           |
|------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| E1   | `on` names no event of the model; `template` names no template file; a template file nothing names.                                                                                                                                                                                            |
| E2   | `when` or a recipient expression is not one 0002 expression, or reads a name other than `event`, `caller`, `flags`.                                                                                                                                                                            |
| E3   | `actors` names an actor that does not exist.                                                                                                                                                                                                                                                   |
| E4   | A recipient rule with an unknown key or with more than one of `subject`, `actors`, `record-callers`; `tenant` that is not one 0002 expression over `event`, `caller`.                                                                                                                          |
| E5   | A template hole that is not one 0002 expression over `event`, `caller`, `recipient`; a locale without `title` or `text`; no `default-locale`.                                                                                                                                                  |
| E6   | An unknown channel; `locked` without `default: on`; `mail` without `call`, a `call` that is no outbound call, has its own template, or whose body does not use `mail.to`, `mail.subject` and `mail.text`; `address` naming no query or no field of its read model; `host-feed` naming no host. |
| E7   | No recipients while a channel other than `chat` and `webhook` is set; a `webhook` channel for a notification not in `delivers`.                                                                                                                                                                |
| E8   | In a model with a notification: a model event named `notifications`; a model aggregate named `notifications`.                                                                                                                                                                                  |

Warnings:

| Code | Rule                                                                                                                       |
|------|----------------------------------------------------------------------------------------------------------------------------|
| W1   | A `mail` channel without `address` while the model has no own sign-in with an e-mail name: no recipient has an address.    |
| W2   | A hole reads a personal field and the channel sends it outside the app to someone other than its data subject (section 7). |
| W3   | A `chat` channel while the domain has no `role-admins`: nobody can register a target.                                      |

## What the generator compiles it to

```
// one subscription per notification document
on event e of type ON:
    if WHEN and not feel(WHEN, { event: e, caller: e.caller, flags }): return
    tenant = TENANT ? feel(TENANT, e) : recordTenant(e)
    rs = resolve(RECIPIENTS, e, tenant) - (NOTIFY_CALLER ? {} : { e.caller.subject, e.caller.realSubject })
    tx:
        for r in rs, ch in personChannels where prefs(r, ch).on:
            if ch == inbox: insertInbox(NAME, e.id, r, r.byActors ? tenant : null)
            else: insertDelivery(key(NAME, e.id, r, ch))
        for t in chatTargets(tenant, NAME): insertDelivery(key(NAME, e.id, t, chat))
        if WEBHOOK: insertDelivery(key(NAME, e.id, "-", webhook))
    moveCursor(e)

// the delivery worker
for d in pending():
    msg = render(TEMPLATE, loadJoined(d.event_id), d.recipient)   // erased -> ERASED text
    send(d.channel, msg, idempotencyKey: d.key)                   // 0010 call, push, chat adapter
```

## How it composes

- **0002.** `when`, the recipient expressions, the holes and `link` are 0002 expressions; `flags`
  works in `when`.
- **0003.** References in the inbox, late rendering, forget of the recipient, W2.
- **0004.** Recipients by actor and tenant; the directory from sign-in accounts, role grants and
  callers; acting-as on the doors; `role-admins` registers chat targets.
- **0010.** Mail, chat and host feed are outbound calls: the same auth, log, retry and
  `Idempotency-Key`.
- **0014.** The template grammar; a notification's mail replaces a 0014 template on its call.
- **0015.** The webhook channel; the chat target registration follows its pattern.
- **0016.** The reserved stream type `notifications`.
- **0018.** Holes read the event in its current shape.
- **0019.** The export lists the inbox, the preferences and the push subscriptions.
- **1002.** The notification subscription keeps a cursor and halts like any subscription; a failed
  delivery does not (section 5).
- **1003.** The catalog lists each notification (event, condition, recipient rules, channels); the
  dev routes gain `/_dev/notifications` (pending and failed deliveries).
- **1004.** The doors of section 6 and of the chat targets.
- **0011 host platforms amendment.** The `host-feed` channel.

## Backwards compatibility

A model without `notification` documents generates no tables, no doors and no worker. An existing
0010 event handler that sends a mail keeps working; moving it to a notification is the product's
choice.

## Out of scope

- **Digests** ("one mail per day with everything"): a later amendment; today a 0013 recurring job
  with a 0014 mail can do it.
- **SMS and voice.** The adapter shape fits; nothing is modeled until a product asks.
- **Direct messages in chat platforms** to a person (they need the platform's user id and a bot
  account). Chat posts go to a team channel.
- **Read receipts outside the inbox** (did the mail get opened). The provider tracks that.
- **Quiet hours and per-person time zones.**

## Open points

- **Recipients who never signed in** (with an identity provider and no own sign-in) are not in the
  directory and cannot be reached by an `actors` rule. A sync from the provider's user list (SCIM)
  would close that gap; it is a proposal of its own.
- **Teams incoming webhooks** move from connectors to workflow webhooks; the body above is the
  Adaptive Card message both accept today. The adapter may need a second shape later.

## Constants

| Name                        | Value                |
|-----------------------------|----------------------|
| NOTIFY_DIRECTORY_REFRESH_MS | 3 600 000 (one hour) |
| NOTIFY_ATTEMPTS             | 5                    |
| NOTIFY_MAX_AGE_MS           | 86 400 000 (one day) |
| NOTIFY_PUSH_TTL_S           | 86 400               |
| NOTIFY_PUSH_TEXT_MAX        | 200                  |

## Implementation status

Implemented in esdm-2-nimbus 0.6.0 (blueprint 0.6), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The rules are
R17-23 to R17-48 of the [blueprint](../blueprint/BLUEPRINT.md), and the `host-feed` channel is
R17-156 of the host platforms amendment. The example is
[`examples/0020-notifications/`](../examples/0020-notifications/), and the C4 scenario
[`notifications.yaml`](../conformance/scenarios/notifications.yaml) runs it on both targets, with
the runner's outbound mock for the mail provider and its HTTP recorder for the push service and the
chat platforms. The `webhook` channel is tested inside the generator's suite only; the scenario has
no row for it yet.

## Prior art

- **Notification services** (Novu, Knock, Courier): one workflow per trigger, recipients,
  per-channel templates, a user preference center, an in-app inbox; this proposal is that shape
  generated from the model.
- **RFC 8030 (Web Push)**, **RFC 8291 (message encryption)**, **RFC 8292 (VAPID)**.
- **Incoming webhooks** of Slack, Mattermost and Microsoft Teams, and **Adaptive Cards**.
- **The transactional outbox**: the delivery rows are written with the cursor's progress and sent
  by a worker, as 0003 section 6 and 0015 do.

## References

- RFC 8030: https://www.rfc-editor.org/rfc/rfc8030
- RFC 8291: https://www.rfc-editor.org/rfc/rfc8291
- RFC 8292: https://www.rfc-editor.org/rfc/rfc8292
- Adaptive Cards: https://adaptivecards.io
- [0002](0002-feel-rule-expressions.md), [0003](0003-data-classes.md),
  [0004](0004-actors-and-access.md), [0010](0010-external-systems.md),
  [0011 host platforms amendment](0011-oidc-verification.md#amendment-2026-12-15-host-platforms),
  [0013](0013-recurring-jobs.md), [0014](0014-mail-content.md),
  [0015](0015-outbound-webhooks.md), [0016](0016-live-app-events.md),
  [0018](0018-model-versioning.md), [0019](0019-personal-data-export.md),
  [1002](1002-runtime-contract.md), [1003](1003-domain-console-contract.md),
  [1004](1004-client-contract.md)
