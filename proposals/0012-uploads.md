# ESDM Extension Proposal 0012: Uploads

- **Status:** Accepted in esdm-extensions on 2026-12-14 (not part of upstream ESDM); the safe
  downloads and scan amendment added 2026-12-15, see *Implementation status*
- **Target:** a *convention* over a command's `data`: a field marked as an upload turns the route
  into `multipart/form-data`; the file goes to a declared store, the event carries its id. **No
  schema change**
- **Author:** Ralf Süss ([r-sw-eet](https://github.com/r-sw-eet))
- **Affects:** `command` (its HTTP shape and the handler's payload), the generated store seam for
  files
- **Related:** 0003 (personal files are erasable), 0004 (the caller and the tenant), 1002 (write
  order, failures), 1003 (the console lists routes that take files), 1004 (multipart in OpenAPI)

> This document is a proposal written in ESDM's idiom. It is **not** a description of shipping
> ESDM behaviour.

## Summary

Every generated route reads JSON only, so a model cannot say "a company uploads its logo". This
proposal adds the door and the store, and keeps the bytes out of the event store:

1. **An annotation marks an upload field**: `esdm-extensions.io/upload: image` on a command data
   property, with `esdm-extensions.io/upload-max: 5MB`. The field's JSON type stays `string`; its
   value is a file id.
2. **The route becomes `multipart/form-data`.** The app checks the caller (0004), the size while it
   reads, the kind by the file's content, stores the file as pending, runs the command, and only
   then keeps the file. A refused command leaves no file behind.
3. **Only the app mints file ids.** An upload field accepts a file part of this request, never an id
   sent as text. A policy may pass on only an id from an upload field of the event that triggered it.
4. **Files live per tenant**, and a personal file (0003) is deleted with its person.
5. **The store is named, not implemented**: `local`, `minio` or `s3`, configured by env vars.

## The idea in one example

```yaml
kind: command
name: set-company-logo
scope: { domain: portal, boundedContext: listing, aggregate: company }
metadata:
  annotations:
    esdm-extensions.io/lifecycle: mutate
    esdm-extensions.io/upload-store: minio
    esdm-extensions.io/actors: company-admin
data:
  type: object
  properties:
    id: { type: string, x-data-class: none }
    logo:
      type: string
      x-data-class: none
      metadata:
        annotations:
          esdm-extensions.io/upload: image
          esdm-extensions.io/upload-max: 5MB
  required: [id, logo]
publishes: [logo-set]
```

The route takes the parts `id` and `logo` (a file). The app checks the caller, reads at most 5 MB,
checks that the bytes are an image, stores them as pending, runs `set-company-logo` with
`logo: file_01J...`, and keeps the file once the event is stored.

## Motivation

After "who is this" comes "let them hand us a file": logos, photos, documents, drawings. A file id
is a string, so the model is one step away. What is missing is the door (multipart) and the bytes
(a store). An event that holds 5 MB of bytes breaks every store and projection; the id in the
event is the clean shape.

## Why a convention

The annotation names the field and its limits; the store is a seam the generator emits against env
vars. The checks run at the door, before the aggregate, like 0004's token check.

## Specification

### 1. The annotations

On a command data property:

| Annotation                      | Value                                                               |
|---------------------------------|---------------------------------------------------------------------|
| `esdm-extensions.io/upload`     | `image`, `document` or `any`                                        |
| `esdm-extensions.io/upload-max` | a size with a unit: `500KB`, `5MB`, at most `100MB`; default `10MB` |

- The property type is `string` (E1). It holds the file id after the store.
- JSON Schema keywords (`maxLength`, `maximum`) keep their JSON meaning; the file size is
  `upload-max` only.
- `esdm-extensions.io/upload-store` on the command or on the domain document: `local` (the default in
  development), `minio` or `s3`. The app reads `UPLOAD_ENDPOINT`, `UPLOAD_BUCKET`, `UPLOAD_KEY` and
  `UPLOAD_SECRET`; values never stand in the model.
- An upload field may be `x-data-class: none` or `personal` (0003), never `secret` (E4).

On a read model column:

| Annotation                | Value                                           |
|---------------------------|-------------------------------------------------|
| `esdm-extensions.io/file` | `"true"`: the column holds file ids (section 5) |

```yaml
schema:
  type: object
  properties:
    id: { type: string }
    logo:
      type: string
      metadata:
        annotations:
          esdm-extensions.io/file: "true"
```

### 2. Kind and size

- **Size** is counted while the part is read. Above `upload-max` the app stops reading and answers
  `413 PAYLOAD_TOO_LARGE` naming the field. The whole request is limited to the sum of the fields'
  limits plus 1 MB.
- **Kind** is detected from the content (the first bytes), never from the file name or the
  declared MIME type:

| Kind       | Accepted content                                                                                                                        |
|------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| `image`    | PNG, JPEG, WebP, GIF (by their signatures)                                                                                              |
| `document` | PDF; ODF and OOXML (a ZIP whose `mimetype` entry or `[Content_Types].xml` names the format); plain text (valid UTF-8 without NUL bytes) |
| `any`      | anything                                                                                                                                |

  Another content is `415 UNSUPPORTED_MEDIA_TYPE` naming the field and the kind found.
- The detected type is stored with the file and served with it.

### 3. The route and the write order

A command with an upload field serves `multipart/form-data`: one part per normal field (its value
as JSON text) and one file part per upload field. JSON commands are unaffected. Per request:

1. The flag gate (0002 flags, `501`), then the token and the actor check (0004): `401` or `403`
   before the body is read. Only a `when` that reads `data` makes the body be read before the flag
   gate.
2. Read the parts; check size and kind (section 2); check the normal fields against the schema
   (`400 INVALID_INPUT`).
3. Mint a file id per file (`file_` and a ULID) and store the bytes as **pending** under
   `<tenant>/<file id>` (`caller.tenant`, or `_` without a tenant).
4. Run the command with the ids in the upload fields.
5. Stored: mark the files as **kept**. Refused (`4xx`) or failed: delete the pending files, then
   answer.

Keeping and dropping files has one owner, the HTTP door. A reaction carries no files, and the
write path of the command neither keeps nor drops them.

A crash between 3 and 5 leaves pending files. The app deletes pending files older than one hour at
start and once an hour; a pending file never answers a read. So every kept file belongs to a stored
event.

### 4. Who may set a file id

- An upload field accepts only a file part of the same request. A text part or a JSON value in an
  upload field is `400 INVALID_INPUT` ("an upload field takes a file").
- A command sent by a policy or a process manager (0005 mapping) may fill an upload field only from
  an upload field of the event that triggered it (E3). So no caller can point a field at a file of
  another tenant.

### 5. Events, read models and reading files

The event carries the file id in the same field; projections, queries and boundaries see a string.
The generated app serves a kept file at `GET /files/<file id>` with its detected type:

- The caller must pass the actor list (custom roles of 0004 section 6 included) and the row rule
  (0004) of at least one query whose read model holds the id in a column marked
  `esdm-extensions.io/file` (section 1), or the file is public when every
  command that sets the field is public. Otherwise `403 ACCESS_DENIED`, naming the door `files`.
- `Cache-Control: public, max-age=300` on a public file, `private, no-store` on every other.

### 6. Personal files (0003)

An upload field marked `x-data-class: personal` stores its file under the data subject:
`<tenant>/persons/<subject>/<file id>`. `forget` deletes that folder with the person's chain. The
event carries the file id, which is an opaque reference like any personal field.

Without `x-data-subject` the data subject is the record itself. On a create that is the record the
command makes: when the body names no id, the door mints it before it stores the file, and the
command uses that id. So `forget` of the new record deletes the file (E9).

### 7. Conformance

The C4 scenario `uploads.yaml` uses the `local` store in a temp folder:

- a PNG under the limit: `200`, the event holds a file id, `GET /files/<id>` answers the bytes;
- a file above the limit: `413`, and no file in the store;
- an executable named `logo.png`: `415`, and no file in the store;
- a text part with a file id in the upload field: `400`;
- a command refused by its guard after the upload: the pending file is gone;
- a pending file left by a stopped app is deleted at the next start;
- a caller of another tenant reads the file: `403`;
- `forget` on a person deletes their personal files.

## Amendment (2026-12-15): safe downloads and scan

A stored file never runs as a page on the app's origin: files other than images download as
attachments and every file answer carries a sandbox policy. An optional malware scan runs before a
file is stored. No schema change. The example is
[`examples/0012-safe-downloads/`](../examples/0012-safe-downloads/): the portal with a logo
(inline) and a brochure (an attachment).

The kind is sniffed from the content (section 2) and HTML or SVG is served as `text/plain` with
`nosniff`, so no stored script runs. But a PDF, or any content of kind `any`, would open inline on
the app's origin, and nothing else would guard if a later sniff rule let HTML through.

```
UPLOAD_SCAN=clamd://clamd:3310
UPLOAD_SCAN_FAIL=closed
```

An upload of the EICAR test file answers:

```
HTTP/1.1 422 Unprocessable Content

{"error":"UNPROCESSABLE","message":"logo: the file is infected","details":{"errorCode":"FILE_INFECTED","field":"logo","signature":"Eicar-Test-Signature"}}
```

A stored PDF answers:

```
Content-Type: application/pdf
Content-Disposition: attachment; filename="file_01JF....pdf"
Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; sandbox
X-Content-Type-Options: nosniff
Cross-Origin-Resource-Policy: same-origin
```

### 1. Download headers

Every answer of `GET /files/<id>`:

| Header                         | Value                                                                                                                                                                                                    |
|--------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `Content-Security-Policy`      | `default-src 'none'; frame-ancestors 'none'; sandbox`, with the `FRAME_ANCESTORS` list (1002 rate limits and framing amendment) in place of `'none'`                                                     |
| `Content-Disposition`          | `attachment; filename="<file id>.<ext>"` unless the stored type is `image/png`, `image/jpeg`, `image/gif` or `image/webp`; `<ext>` comes from FILE_EXTENSIONS for the stored type, never from the client |
| `X-Content-Type-Options`       | `nosniff`                                                                                                                                                                                                |
| `Cross-Origin-Resource-Policy` | `same-origin`; `cross-origin` only for a public file while `FILES_CORP=cross-origin`, also in dev mode                                                                                                   |

- An image has no `Content-Disposition`, so a public logo still shows in an `<img>`.
- The file name is the file id; the client's name was never stored (section 3).
- The policy keeps `frame-ancestors`: without it any site could frame a file.
- `FILES_CORP` other than empty, `same-origin` or `cross-origin` exits 78. A private file never
  carries `cross-origin`.

### 2. The scan

**Where.** In the write order of section 3, a new step after the size and kind check and before
the file id is minted. So a rejected file never becomes pending. The upload door checks the
command's input schema (each file field holding a file id) before the scan, with the router's own
`400` body, so a request with a bad normal field answers `400` and is never scanned.

**Settings.**

| Setting            | Rule                                                                                                                   |
|--------------------|------------------------------------------------------------------------------------------------------------------------|
| `UPLOAD_SCAN`      | unset: no scan. `clamd://<host>:<port>` or `unix:///<path>`: the built-in clamd adapter; any other value exits 78      |
| `UPLOAD_SCAN_FAIL` | `closed` (default): a scan error is `503`; `open`: the file is accepted and a warning logged; any other value exits 78 |

Each file part is scanned within UPLOAD_SCAN_MS; a timeout is a scan error.

**The adapter** speaks clamd `zINSTREAM`: chunks of at most SCAN_CHUNK_BYTES, each after a 4-byte
big-endian length, then a zero length. `stream: OK` is clean, `stream: <name> FOUND` is infected
with `<name>`, anything else (`INSTREAM size limit exceeded` included) is an error. The scan sits
behind one seam, `scan(bytes, detectedType) -> clean | infected(signature) | error(reason)`; the
clamd adapter is the only built-in one.

**Answers.**

| Case                 | error               | details.errorCode, other details                      | HTTP |
|----------------------|---------------------|-------------------------------------------------------|------|
| an infected file     | UNPROCESSABLE       | FILE_INFECTED, `details.field`, `details.signature`   | 422  |
| a scan error, closed | SERVICE_UNAVAILABLE | SCAN_UNAVAILABLE; `Retry-After: <SCAN_RETRY_AFTER_S>` | 503  |

- Nothing is stored for an infected file or a scan error while closed. The log line names the
  field, the signature and the caller, never the bytes.
- **Health.** The app starts while the scanner is down. `/health` keeps its shape, with a top-level
  `degraded` list, and adds `uploads: "ok" | "degraded"` under `status`: `ok` when the scanner
  answered `PONG` to a `zPING` in the last 30 s or no scanner is set. The ping is tried every
  SCAN_PING_MS.
- The clamd connection carries no authentication or encryption: it stays on an internal network or
  a Unix socket. The `scan` profile of 1009 keeps it on the compose network, never published, and
  sets clamd's `StreamMaxLength` from the largest `upload-max` of the model; a file above it is a
  scan error, not a pass.
- A reaction carries no files, so `422 FILE_INFECTED` never reaches one.

### 3. Conformance

Two C4 scenarios on both targets:

- [`safe-downloads.yaml`](../conformance/scenarios/safe-downloads.yaml): a PDF carries `attachment`
  with `<id>.pdf`; a PNG has no `Content-Disposition` and carries `same-origin`; both carry the
  file policy and `nosniff`.
- [`upload-scan.yaml`](../conformance/scenarios/upload-scan.yaml), with a clamd container: the EICAR
  file is `422 FILE_INFECTED` and leaves no pending file; a clean file is stored and `status.uploads`
  reads `ok`; with the scanner stopped, `503 SCAN_UNAVAILABLE` (closed) or a stored file and a
  warning (open).

### Constants of safe downloads and scan

| Name                                | Value                                                                                |
|-------------------------------------|--------------------------------------------------------------------------------------|
| FILE_CSP                            | `default-src 'none'; frame-ancestors <'none' or FRAME_ANCESTORS>; sandbox`           |
| INLINE_IMAGE_TYPES                  | `image/png`, `image/jpeg`, `image/gif`, `image/webp`                                 |
| FILE_EXTENSIONS                     | png, jpg, gif, webp, pdf, odt, ods, odp, docx, xlsx, pptx, txt; any other type `bin` |
| UPLOAD_SCAN_MS / SCAN_RETRY_AFTER_S | 30 000 / 5                                                                           |
| SCAN_CHUNK_BYTES / SCAN_PING_MS     | 65 536 / 10 000                                                                      |

### How safe downloads and scan compose

- **1002.** The file policy follows `FRAME_ANCESTORS`; a scan error is answered like a transient
  failure, `503` with `Retry-After`.
- **1004.** Every upload operation lists `422 FILE_INFECTED` and `503 SCAN_UNAVAILABLE` (the scan is
  a deployment switch, so the contract always lists it).
- **1009.** The clamd container is the `scan` profile of the production setup.

### Backwards compatibility of safe downloads and scan

Without `UPLOAD_SCAN` uploads behave as before. The download headers are new: a file other than an
image, a PDF too, now downloads as an attachment.

### Out of scope for safe downloads and scan

- **A scan after the file is stored** (with a rejected state): it would change the write order and
  need a reaction when a file is rejected.
- **A new scan of kept files** after a signature update.
- **Other scan engines** and cloud scan APIs: possible behind the seam, never a default.

### Prior art for safe downloads and scan

- **The ClamAV clamd protocol** (`INSTREAM`), used as a separate process over a socket.
- **RFC 3507 (ICAP)**: the common seam for commercial scanners.
- **RFC 6266 (Content-Disposition)** and **CSP Level 3 `sandbox`**: the usual defence for user content
  served from the app's own origin (OWASP File Upload Cheat Sheet).
- **The EICAR test file** for scanner tests.

## Validation

Errors:

| Code | Rule                                                                                                                     |
|------|--------------------------------------------------------------------------------------------------------------------------|
| E1   | An upload annotation on a property that is not `string`, or an unknown kind.                                             |
| E2   | `upload-store` names none of `local`, `minio`, `s3`, or sits on a document that is neither a command nor the domain.     |
| E3   | A policy or process manager maps a value into an upload field from anything but an upload field of its triggering event. |
| E4   | An upload field marked `x-data-class: secret`.                                                                           |
| E5   | `upload-max` is not a size with a unit, or above `100MB`.                                                                |
| E6   | `upload-store` names a store the generator does not build (a generator refuses it here, never at run time).              |
| E7   | A read model column fed from an upload field of a projected event (the same name) without `esdm-extensions.io/file`.     |
| E8   | `esdm-extensions.io/file` with a value other than `"true"` or `"false"`, or on a column that is not a string.            |
| E9   | A create with a personal upload field without `x-data-subject` whose command has no identity field to name the record.   |

Warnings:

| Code | Rule                                                             |
|------|------------------------------------------------------------------|
| W1   | An upload field without `upload-max`: the default 10 MB applies. |
| W2   | An upload field of kind `any`: any content is accepted.          |

## What the generator compiles it to

```
route("POST /listing/set-company-logo", multipart(request):
    caller = check(request, command.actors)                   // 0004: 401 / 403
    parts = readParts(request, limits)                        // 413 while reading
    kind = sniff(parts.logo); if kind not in image: return 415
    validate(parts.fields, command.schema)                    // 400
    id = "file_" + ulid()
    files.putPending(caller.tenant, id, parts.logo, kind)
    result = dispatch(command with { id: parts.id, logo: id })
    if result.stored: files.keep(id) else: files.delete(id)
    return result)
```

## How it composes

- **0003.** Personal files live under the person and go with `forget`.
- **0004.** The caller check runs first; files live per tenant; reads follow the row rules.
- **0005.** A mapping may pass on a file id only from the triggering event's upload field.
- **1002.** A store failure while putting or keeping is a transient failure with the 1002 rules; the
  pending sweep is a loop under the same rules.
- **1003.** The catalog marks routes that take files, with kinds and limits.
- **1004.** The OpenAPI document describes the multipart body and lists `413` and `415`.
- **Custom code.** Thumbnails, scans and conversions are stubs at the projection post-step seat.

## Backwards compatibility

A model without the annotations generates the same JSON routes as today.

## Out of scope

- Processing stored files (thumbnails, conversions): a stub the product fills in. The malware scan
  before a file is stored is the safe downloads and scan amendment.
- Chunked or resumable uploads, progress bars: client concerns.
- Deleting kept files that no event or read model references any more.

## Implementation status

Implemented in esdm-2-nimbus 0.4.0 (blueprint 0.4), on both event stores, with all codes; the other
generators stay at blueprint 0.3 for now (see the repository [README](../README.md)). The example
[`examples/0012-uploads/model/`](../examples/0012-uploads/model/) and the C4 scenario
[`conformance/scenarios/uploads.yaml`](../conformance/scenarios/uploads.yaml) cover the first
three checks of section 7; the rest are tests inside the generator. The rules are R15-47 to R15-50,
R15-65, R15-66 and R15-90 (a custom field of type `file` or `image`) of the [blueprint](../blueprint/BLUEPRINT.md).

The [safe downloads and scan amendment](#amendment-2026-12-15-safe-downloads-and-scan) is
implemented in esdm-2-nimbus 0.5.0 (blueprint 0.5), on both event stores. Its example is
[`examples/0012-safe-downloads/`](../examples/0012-safe-downloads/), and the C4 scenarios
[`safe-downloads.yaml`](../conformance/scenarios/safe-downloads.yaml) and
[`upload-scan.yaml`](../conformance/scenarios/upload-scan.yaml) cover its section 3. The rules are
R16-50 to R16-52 of the blueprint.

## Prior art

- **OpenAPI 3 multipart request bodies:** the same door, described where the route lives.
- **File signatures (magic numbers)** as used by `file(1)` and libmagic: the content check of
  section 2.
- **S3 and MinIO object stores:** the store seam.

## References

- RFC 7578 (`multipart/form-data`): https://www.rfc-editor.org/rfc/rfc7578
- [0003](0003-data-classes.md), [0004](0004-actors-and-access.md),
  [1002](1002-runtime-contract.md), [1003](1003-domain-console-contract.md),
  [1004](1004-client-contract.md)
- clamd protocol: https://docs.clamav.net/manual/Usage/ClamdProtocol.html
- RFC 6266 (`Content-Disposition`): https://www.rfc-editor.org/rfc/rfc6266
- [1009](1009-production-setup.md)
