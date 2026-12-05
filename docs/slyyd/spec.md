# Slyyd — functional spec

Status: draft · As of 2026-12-05 · Moves to `mySlyy/slyyd/docs/spec.md` with the B3 seed (as Haven's spec moved into its repo).

Built from what the clients actually send, not from intent:

- Haven `main@cf2c85c` (phase 3 merged: pairing, RACP link, `chat/stream` forwarding; `crates/havend/src/link.rs`, `crates/haven-core/src/link.rs`, mock Slyyd in `crates/havend/tests/link.rs`).
- Mailr `main@6634bcd` (haven.v1.1 client: `Packages/SlyyMailKit/Sources/SlyyMailKit/Haven/`, `App/Sources/Views/AskHavenView.swift`).
- slyy-desktop `main@d43bcfbb0`: what exists of the gateway today (host-core `--gateway`, `packages/racp`, `packages/agent-host`, `apps/pi-host`).
- Hub: ADR 0003–0008, spec 001, `contracts/racp/v1`, `architecture/*`.

IDs in this file (E, D, C, M, A, W, T, U, Q, K, R) are local; cite them as `slyyd M2`.

## Scope

Slyyd is the user's gateway inside their DART: the only thing a device talks to. It authenticates devices, serves RACP v1, holds provider keys and source credentials, meters and audits, and runs Pi-Host behind it.

Goals

- One public endpoint per DART: RACP v1 over WSS 443, `/v1/racp/ws` (ADR 0005, P5).
- Devices pair once by code and are revocable one by one; identity comes from the device token, never from request fields.
- Model calls by class (`fast`, `smart`) with idempotency and metering per app (spec 001).
- Agent runs for app assistants on Pi-Host, with the app's read-only tools relayed through Haven and writes only after user confirmation (ADR 0008).
- Secrets stay in the DART: provider keys, source credentials, MCP auth. Never sent to a device.
- Small: the `slyyd` binary is ≤ 1 MB per architecture (decision 2026-12-05). Pi-Host, its Node runtime and host-core are separate processes in the DART image and do not count.

Non-goals

- Local app identity, per-app consent: Haven.
- Mail credentials and mail sync: Mailr keeps its own.
- Agent loop, model calls, transcripts: Pi-Host (replaceable component behind Slyyd).
- Steward, org and audit modes of the same binary: later (overview), not in this spec.
- Orchestration, wake, image upgrade: orchestrator (A4); Slyyd only has to be restart-safe (R1–R3).

## Architecture

```
Haven (per device) ──RACP v1, WSS 443, bearer pdt1., SPKI-pinned──► edge router (SNI passthrough, wake)
                                                                        │
DART ───────────────────────────────────────────────────────────────────▼──────────────
  slyyd (Rust, ≤ 1 MB): TLS, upgrade checks, throttle, device auth, pairing,
  scopes, completion routing + idempotency + metering, audit out
        │ ws:// loopback, principal passed by slyyd
  Pi-Host RACP server (TypeScript): sessions, turns, events, approvals
        │ stdio RPC                         │ agent sidecar
  host-core (Rust, ~13 MB, not slyyd):    Pi agent runtime (Node): loop, model calls,
  SQLite, secrets, permissions, usage     tools, agent profiles
        │
  egress proxy (user's credential) ──► data sources          providers ◄── model calls
```

### As built today (finding, 2026-12-05)

| Part | Where it lives today | Language |
| --- | --- | --- |
| TLS front door: `/v1/racp/ws`, subprotocol, bearer pre-check, Origin / Host checks, throttle (10 failures / IP / 60 s → 429), 256 connections, 25 s ping, 2 MiB frames, `/healthz` | `crates/host-core/src/gateway/` (`--gateway`), relays to a loopback upstream | Rust |
| RACP server, pairing (`ppt1.` → `pdt1.`, SHA-256 hashed, single use), roles, device registry (`credentials.json` 0600), `device/revoke` → close 4401, sessions, turns, events, approvals | `packages/racp`, `packages/agent-host`, `apps/pi-host` | TypeScript |
| SQLite, secrets (AES-256-GCM, machine key), permissions, audit table, usage records | `crates/host-core` (spawned by pi-host over stdio) | Rust |
| Agent loop, model calls | `packages/agent-runtime` sidecar | TypeScript |

ADR 0004 says "seed from `crates/host-core`". Two problems: that seed carries only the front door (the RACP server Haven pairs with is TypeScript), and host-core is 13.2 MB (macOS arm64, PI-Desktop.app; tokio, rustls + ring, bundled SQLite), 13× the cap. See S1.

## Clients and what each needs

| Client | Path | Needs from Slyyd | When |
| --- | --- | --- | --- |
| Haven phase 3 (built) | `chat/stream` → `completion/stream` | D1–D4, C1–C5, M1–M4 | B3, first |
| Haven phase 4 + Mailr "Ask Haven" | `assist/*` → sessions / turns + relayed tools | A1–A8, W1–W3 | B3 with spec 002 |
| Shot | `chat/stream` class `vision` | M5 (image parts) | Later |
| Slyy Desktop (gateway build) | Opaque RACP through Haven | Full RACP v1 + remote-host profile, as pi-host serves today | Existing |
| Mobile (HavenKit) | Same as Haven | D1–D4, C1–C5 | P3 |

## Functional requirements

Status: **Built** = in slyy-desktop today, moves with the seed · **Gap** = in desktop but differs from what clients need · **New** = not built anywhere.

### Endpoint (E)

| ID | Requirement | Status |
| --- | --- | --- |
| E1 | Listen on WSS 443, path `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`, `Authorization: Bearer ppt1.…` or `pdt1.…` on the upgrade; never a token in the URL. Other paths 404, `/healthz` 200 without auth | Built (front door) |
| E2 | Refused or revoked token on upgrade → HTTP 401 (Haven stops retrying and shows "revoked") | Built |
| E3 | Text frames only; frame cap advertised as `limits.maxFrameBytes` and enforced (front door 2 MiB, RACP server 1 MiB today: one value, the smaller one) | Gap |
| E4 | Throttle failed credentials per IP; connection cap; per-device cap on concurrent connections | Built (per IP, global); per device New |
| E5 | `ws://` only on loopback (dev and tests); release builds refuse plain listeners off loopback | Built |

### Devices and pairing (D)

| ID | Requirement | Status |
| --- | --- | --- |
| D1 | `device/issuePairing` (owner) → single-use `ppt1.` token, lifetime 5 min (max 10), role ceiling; QR `{"slyy":1,"url","token","exp","spki","spki_next"}` | Built without `spki` / `spki_next`: Gap |
| D2 | `connection/pair {context, deviceLabel}` on a `ppt1.` connection → `{deviceId, deviceToken: "pdt1.…", roles}`. Haven requires `controller` (or `owner`) in `roles` and rejects otherwise. Haven / phones get `controller` + `approver` | Built |
| D3 | `device/list`, `device/revoke` (owner); revoke closes the device's live connections with 4401. `session/revoke` must do the same (today it does not drop live connections) | Gap |
| D4 | Tokens stored only as hashes; ≥ 256 bit; constant-time compare; each Slyyd accepts only tokens it issued (security threat 2) | Built |
| D5 | Per-device `terminal` scope: owner-only grant / revoke; pairing and role changes never grant it; `terminal/*` → `FORBIDDEN` without it; `capabilities.terminal = false` for such devices; grant, revoke and every `terminal/open` audited (ADR 0007) | New (desktop has roles only) |

### Connection (C)

| ID | Requirement | Status |
| --- | --- | --- |
| C1 | `connection/initialize` accepts what Haven sends: `protocolVersion "1.0"`, `client {name: "slyy-haven", version}`, `bindings ["RACP-WS"]`, `capabilities {}`, `maxReceiveBytes` (4 MiB). Never send Haven a frame above its `maxReceiveBytes` | Built (check `maxReceiveBytes` honoured) |
| C2 | Initialize result carries `principal.roles`, `capabilities`, `limits` (Haven sizes its requests by `limits.maxFrameBytes`, default 1 MiB), then expects `notifications/initialized` | Built |
| C3 | `connection/ping` answered well within 25 s (Haven pings every 25 s; an unanswered ping by the next one drops the link). Any request answered or failed within 15 s, else Haven fails it as `AGENT_UNAVAILABLE` (retriable) | Built (timing not tested against Haven) |
| C4 | Errors as JSON-RPC errors with a RACP `RemoteError {code, message, retriable}` in `error.data`; Haven maps `INVALID_ARGUMENT`, `PAYLOAD_TOO_LARGE`, `IDEMPOTENCY_CONFLICT` → invalid params; `UNAUTHORIZED`, `FORBIDDEN`, `METHOD_NOT_FOUND`, `CAPABILITY_UNAVAILABLE`, `PROTOCOL_MISMATCH`, `AGENT_UNAVAILABLE` → "Slyyd unavailable"; others → provider error | Built |
| C5 | No server requests to Haven until Haven phase 4: Haven answers every server request (`approval/request`, `input/request`, `tool/execute`) with `METHOD_NOT_FOUND`. Approvals reach devices as `approval.requested` events (as built) | Built |
| C6 | Version skew: serve clients one RACP minor behind / ahead during rollout rings (P20); report the version in `protocolVersion` | New (policy) |

### Model completion (M, spec 001)

| ID | Requirement | Status |
| --- | --- | --- |
| M1 | `completion/stream {context, class: fast\|smart, messages ≥ 1, maxTokens?, app?}` → `{streamId}`; role `controller`. Haven passes `app` = the caller's verified app key; metering only, never authorisation | New |
| M2 | `completion/delta {streamId, text?}`*, then exactly one with `finish: stop\|length\|cancelled\|error`; `error` only with `finish: error` | New |
| M3 | `completion/cancel {context, streamId}` → `{cancelled}` (false if already finished); Haven cancels every stream of an app that disconnects | New |
| M4 | Idempotency: same `idempotencyKey` from the same device in the window → same `streamId`, no second model call; other params → `IDEMPOTENCY_CONFLICT`. Haven uses one key per request, also as `requestId`. Max 4 open streams per device, else `RATE_LIMITED` (retriable); prompt ≤ `limits.maxPromptBytes` (256 KiB today) | New (idempotency store exists for turns) |
| M5 | Class → model from the admin-approved list; `vision` with image parts and `embed` as its own operation later; other classes `INVALID_ARGUMENT` | New |

### App assistants (A, ADR 0008, spec 002)

What Mailr sends through Haven, and Slyyd must serve once Haven maps `assist/*` to RACP:

| ID | Requirement | Status |
| --- | --- | --- |
| A1 | Agent profiles on Pi-Host, selected by name (`agent`). Slyyd decides which profiles an app key may run; unknown or not allowed → error Haven maps to `GRANT_DENIED` | New (pi-host has session modes, no profiles) |
| A2 | Profile `mailr`: mail assistant over the context Mailr sends (`kind: composing\|reading\|mailbox`, `text` ≤ ~72k chars, `time_zone`, `now`); answers in the mail's language; cites `[n]` from `mailr__search_mail` results; Markdown output; drafts and events only through the propose tool | New |
| A3 | Session-scoped relayed tools: the run's app tools (`mailr__search_mail {query}`, `mailr__read_mail {ref}`) exist only for that session, namespaced per app key, never shadow data-source tools, gone when the run ends. Today `tools/advertise` is owner-only and a stub (`toolRelay: false`) | New (spec 002) |
| A4 | Relayed call = server request `tool/execute` (§9.4) to the device; Haven answers within 30 s with `{content: [{type: "text", text}], is_error?}`; results up to 20k chars per mail; a call for an ended run is refused | New |
| A5 | Events Mailr renders: text deltas, step (`text`), source (`title`, `uri?`; non-app sources only), proposal, done, error. Mapping: `item.delta`, `tool.progress`, cited sources → `session/event`; `turn.completed` / `turn.failed` / `turn.canceled` | Built (events) + New (sources) |
| A6 | Propose tool in the profile, output as proposals: `draft {body, subject?, to?, cc?}`, `event {title, start, end?, video?}` (ISO with offset, or local in `time_zone`, or date only); applied by the user in the app, never by the agent | New |
| A7 | Cancel (`turn/cancel`) stops provider billing; no events or tool calls after it | Built (turn cancel) |
| A8 | Grants: run needs the app's `agent` grant (Haven); data-source reads follow what Slyyd allows the app key | New |

### Writes and approvals (W)

| ID | Requirement | Status |
| --- | --- | --- |
| W1 | Data-source writes only as `action` proposals = `approval.requested` (`proposal_id` = approval id, `title`, `tool` `<source>__<tool>`, `detail?`, `arguments?`) | Built (approvals); New (`proposal` shape) |
| W2 | `approval/respond {decision: allow-once}` from an `approver` device runs the write with the user's credential and returns the result text; confirmable 15 min after `done` or until the run's connection closes (desktop default: 30 min, align) | Gap |
| W3 | Write grant per app key checked in Slyyd before the write | New |

### Tools, sources, secrets (T)

| ID | Requirement | Status |
| --- | --- | --- |
| T1 | Effective toolset = org ∩ dept ∩ team ∩ user (deny wins); Pi-Host gets only those tools (A6 in register) | Partial (host-core permissions) |
| T2 | Egress proxy adds the user's credential for allowlisted hosts; SQL / SMB via broker; no credential in the sandbox | New |
| T3 | Provider keys and MCP credentials in Slyyd's secret store; provisioning without SSH (today: SSH stdin or owner-only admin socket) | Gap |

### Usage and audit (U, Q)

| ID | Requirement | Status |
| --- | --- | --- |
| U1 | Usage per device, app key, class, day (tokens, calls); nothing else stored for completions (P8) | New (per-turn usage exists) |
| U2 | Budgets per app → `BUDGET_EXCEEDED` (Mailr shows "AI budget reached") (P9 open) | New |
| Q1 | Audit events for pairing, device revoke, scope grant / revoke, terminal open, approvals, completion use; no prompts or content; one-way to AUD later (P10) | New for RACP (host-core table exists) |
| Q2 | Logs: method, device, app, error; never tokens, prompts or content | Built (logger strips secrets) |

### Keys and certificates (K, ADR 0005)

| ID | Requirement | Status |
| --- | --- | --- |
| K1 | Certificate renewal keeps the key (ACME reuse-key); pin = SHA-256 of SPKI | New |
| K2 | Pre-generated next key; QR carries `spki` + `spki_next`; before switching, tell paired devices the new pair over the pinned connection (`device` notice, RACP addition) | New |
| K3 | Hot certificate reload without dropping the DART (today: restart) | New |

### Runtime in the DART (R)

| ID | Requirement | Status |
| --- | --- | --- |
| R1 | Survive suspend / resume and image upgrade: device registry, sessions, pending approvals on the data volume. The event log is in memory today: a resumed DART must answer old cursors with a resync, never with wrong events | Gap |
| R2 | Config only from environment (12-factor): listen address, public host, TLS paths, upstream, data dir, limits; three environments dev / stag / prod with the same image | New |
| R3 | Health: `/healthz` for the orchestrator; metrics without content (first-token latency, streams, errors) | Partial |
| R4 | Secrets created after start / resume, never baked into the image (security threat 3) | New |

## Non-functional targets

| Measure | Target | Source |
| --- | --- | --- |
| `slyyd` binary | ≤ 1 MB per architecture, stripped release build; CI gate like Haven's `size-check` | decision 2026-12-05 |
| First token | < 1.5 s p95 warm, < 2.5 s from suspended | A7 (proposed) |
| Added latency in Slyyd | ≤ 10 ms over Pi-Host's own | proposed |
| Concurrent clients | ≥ 16 per DART (pi-host limit today) | as built |
| Open completion streams | 4 per device | spec 001 |
| Frame / prompt | 1 MiB / 256 KiB (one advertised value each) | as built |
| Idempotency store | 2,000 keys per device today; window not defined yet (spec 001 says "window") | as built (turns) |
| Event replay | 10,000 events / 24 h | as built |

## Security and MITM

| Link | Risk | Why |
| --- | --- | --- |
| Haven ↔ edge ↔ Slyyd | Low | TLS ends in the DART (SNI passthrough); Haven checks `spki` / `spki_next` before sending any token, no fallback to WebPKI alone; token only in a header |
| Pairing code | Medium | Valid 5–10 min, single use; a forwarded QR pairs an attacker. Mitigation: short lifetime, role ceiling, device list + revoke |
| Stolen `pdt1.` (v1) | Medium | Works until revoked, incl. approving writes; no terminal (D5). DPoP in v1.x |
| Relayed app tools (A3, A4) | Medium | Prompt injection via mail text and tool results; writes only through W1–W3, tools never shadow data-source tools |
| DART ↔ data sources | Low–medium | TLS only, egress allowlist, user-scoped credentials |

Highest priority before exposing a DART: K1 / K2 (Haven requires pins in the QR), D3 (session revoke drops connections), D5.

## Open decisions

| ID | Decision | Options / recommendation |
| --- | --- | --- |
| S1 | What the ≤ 1 MB `slyyd` binary is, and where the RACP server lives (blocks the B3 seed) | **Recommended:** `slyyd` is a new small Rust binary built the Haven way (no tokio, no rustls / ring, no bundled SQLite; own HTTP / WebSocket / JSON over the system's libssl and libsqlite3 in the DART image), reusing Haven's fuzzed `haven-core` codecs as a shared crate. v1 = front door + device auth + pairing + scopes + `completion/*` routing and metering; it relays sessions / turns to Pi-Host's TypeScript RACP server on loopback. host-core (13 MB) and Pi-Host move to slyyd as separate components of the DART image (ADR 0004), not into the binary. Rejected: seed host-core `--gateway` as the binary (13× over cap); port the whole RACP server to Rust first (months, no client gain). Amends ADR 0004 |
| S2 | One frame limit (front door 2 MiB vs server 1 MiB) | Advertise and enforce 1 MiB everywhere |
| S3 | Approval lifetime: 30 min (desktop) vs 15 min after `done` (ADR 0008) | 15 min for app proposals, 30 min for desktop sessions |
| S4 | Tool name prefix: `<agent>__` (ADR 0008, schema) vs `<app>__` (Mailr proposal doc) | `<agent>__` (schema wins); fix the Mailr doc |
| — | P8, P9, P10, P20, P21, A4, A6, A8 | Hub register |

## Build order towards the first milestone

1. S1 decided; set up `slyyd` (B3): the small binary with the size gate and fuzz targets from day one, Pi-Host + host-core imported with history; CI checks the RACP contract against the hub pin (as Haven, Mailr, desktop).
2. K1 / K2 pins in the QR, D3 fix: Haven can pair against a real Slyyd.
3. M1–M5 in Pi-Host + idempotency, stream cap, U1: Haven phase 3 end to end (Mailr one-shot calls).
4. Spec 002 (A3, A4), profile `mailr` (A1, A2, A6), W1–W3: with Haven phase 4, one `assist/run` from Mailr with one `app_tools/call` round trip.
5. D5, Q1, R1–R4, T2, T3: before any non-Wapsol user.
