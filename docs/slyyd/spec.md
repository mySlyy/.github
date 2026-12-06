# Slyyd — functional spec

Status: draft · As of 2026-12-05 · Moves to `mySlyy/slyyd/docs/spec.md` with the B3 seed (as Haven's spec moved into its repo).

Built from what the clients actually send, not from intent:

- Haven `main@cf2c85c` (phase 3: pairing, RACP link, `chat/stream` forwarding; `crates/havend/src/link.rs`, `crates/haven-core/src/link.rs`, mock Slyyd in `crates/havend/tests/link.rs`).
- Mailr `main@6634bcd` (haven.v1.1 client: `Packages/SlyyMailKit/Sources/SlyyMailKit/Haven/`, `App/Sources/Views/AskHavenView.swift`).
- Upstream pi `earendil-works/pi@800bd82` (`@earendil-works/pi-coding-agent` 1.8.0): RPC mode, MCP client, custom providers (`packages/coding-agent/docs/rpc.md`, `mcp.md`, `models-configuration.md`, `security.md`).
- slyy-desktop `main@d43bcfbb0` as reference only: host-core (incl. `--gateway`), and the TypeScript RACP server in `packages/racp`, `packages/agent-host`, `apps/pi-host`.
- Hub: ADR [0003](../adr/0003_all_clients_through_haven.md)–0008, [spec 001](../../specs/001_racp_one_shot_completion.md), `contracts/racp/v1`, `architecture/*`.

IDs in this file (E, D, C, M, P, A, W, T, U, Q, K, R) are local; cite them as `slyyd M2`.

## Decisions this spec builds on (2026-12-05)

1. The DART runs exactly two things: **`slyyd`** and **pi**. No other services, no workspace runners, no Slyy RACP server in Node.
2. **host-core is part of `slyyd`**: one Rust binary.
3. **`slyyd` ≤ 1 MB** per architecture (stripped release build, CI gate as in Haven).
4. **pi is upstream `earendil-works/pi`, unmodified, swappable drop-in.** Slyyd drives it only through pi's public interfaces: CLI flags, `--mode rpc` (JSONL over stdio), `mcp.json` (MCP over streamable HTTP), `models.json` (custom provider `baseUrl`), system prompt files. No patches, no Slyy extensions inside pi, no fork. A pi upgrade is a package swap.

Consequence: everything Slyy adds on the server (devices, RACP, policy, approvals, secrets, metering, audit, relayed app tools) lives in `slyyd`.

## Scope

Goals

- One public endpoint per DART: RACP v1 over WSS 443, `/v1/racp/ws` (ADR [0005](../adr/0005_haven_slyyd_link.md), P5).
- Devices pair once by code and are revocable one by one; identity comes from the device token, never from request fields.
- Model calls by class (`fast`, `smart`) with idempotency and metering per app ([spec 001](../../specs/001_racp_one_shot_completion.md)).
- Agent runs on pi for apps and desktop, with app tools relayed through Haven and writes only after user confirmation (ADR [0008](../adr/0008_app_assist_on_pi_host.md)).
- Secrets stay in `slyyd`: provider keys, source credentials, MCP auth. pi never sees them.

Non-goals

- Local app identity, per-app consent: Haven. Mail credentials: Mailr.
- Agent loop, context handling, compaction, session files: pi.
- Steward, org and audit modes: deferred, not assumed to be this binary (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](../adr/0013_slyyd_size_budget.md)).
- Orchestration, wake, image upgrade: orchestrator (A4); `slyyd` is restart-safe (R1).

## Architecture

```
Haven (per device) ──RACP v1, WSS 443, bearer pdt1., SPKI-pinned──► edge router (SNI passthrough, wake)
                                                                        │
DART (microVM) ─────────────────────────────────────────────────────────▼─────────────────
  slyyd (Rust, ≤ 1 MB, uid slyyd)
    front door · devices + pairing · RACP server · policy + approvals · secrets
    · metering + audit · model gateway (loopback) · MCP tool server (loopback)
        │ spawns, JSONL over stdio (pi --mode rpc)
        │ ▲ model calls to http://127.0.0.1:<port>/v1/<provider>  (custom provider baseUrl,
        │ │   per-process token; slyyd adds the real key, meters, streams back)
        │ ▲ tool calls to http://127.0.0.1:<port>/mcp  (per-session bearer)
  pi (upstream, Node, uid pi): agent loop, sessions, compaction
        │ built-in tools only inside the session directory, as allowed by --tools
  model providers ◄── slyyd                       data sources ◄── slyyd (user's credential)
```

Boundaries inside the DART:

- pi runs as its own OS user. It cannot read `slyyd`'s data directory (0700), keys or device registry. Its environment holds only loopback URLs and short-lived per-process / per-session tokens (pi `security.md`: pi asks no approval before tool calls, so the OS user is the boundary).
- pi reaches the network only through `slyyd` (microVM egress rule: loopback only for uid `pi`).
- Every write to a data source is a `slyyd` MCP tool that blocks on an approval (W1–W3). pi's built-in `bash` / `write` / `edit` are off for app assistants (`--tools` allowlist per profile).

### Reference code (slyy-desktop, not shipped to the DART)

| Today | Size / language | Becomes |
| --- | --- | --- |
| host-core (`crates/host-core`): SQLite, secrets (AES-256-GCM), permissions, audit, usage, plans, `--gateway` front door (TLS, upgrade checks, throttle, relay) | 13.2 MB (macOS arm64; tokio, rustls + ring, bundled SQLite, serde_json) | `slyyd`, seeded with history (ADR [0004](../adr/0004_slyyd_own_repo.md)), slimmed to the cap: desktop-only modules out, heavy crates replaced (S1) |
| RACP server, pairing (`ppt1.` → `pdt1.`, hashed, single use), roles, device registry, `device/revoke` → 4401, sessions, events, approvals (`packages/racp`, `agent-host`, `apps/pi-host`) | TypeScript | Ported to Rust in `slyyd`; the TS code is the behavioural reference and its tests the conformance list |
| Agent sidecar (`packages/agent-runtime`), pi patches | TypeScript | Dropped on the DART: upstream pi instead |

Naming: slyy-desktop's `apps/pi-host` is Slyy code around pi. On the DART, "Pi-Host" means upstream pi only (glossary, ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)).

## Clients and what each needs

| Client | Path | Needs from Slyyd | When |
| --- | --- | --- | --- |
| Haven phase 3 (built) | `chat/stream` → `completion/stream` | E, D1–D4, C1–C5, M1–M5 | B3, first |
| Haven phase 4 + Mailr "Ask Haven" | `assist/*` → sessions / turns + relayed tools | P1–P4, A1–A8, W1–W3 | B3 with [spec 002](../../specs/002_racp_session_scoped_relayed_tools.md) |
| Shot | `chat/stream` class `vision` | M5 (image parts) | Later |
| Slyy Desktop (gateway build) | Opaque RACP through Haven | RACP v1 sessions / turns / events / approvals; remote-host profile where pi has an equivalent | After Mailr |
| Mobile (HavenKit) | Same as Haven | E, D, C | P3 |

## Functional requirements

Status: **Ref** = behaviour exists in slyy-desktop and is ported · **Gap** = exists but differs from what clients need · **New** = not built anywhere.

### Endpoint (E)

| ID | Requirement | Status |
| --- | --- | --- |
| E1 | WSS 443, path `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`, `Authorization: Bearer ppt1.…` / `pdt1.…` on the upgrade; never a token in the URL. Other paths 404, `/healthz` 200 without auth | Ref |
| E2 | Refused or revoked token on upgrade → HTTP 401 (Haven stops retrying, shows "revoked") | Ref |
| E3 | Text frames only; one frame cap (1 MiB), advertised as `limits.maxFrameBytes` and enforced | Gap (2 MiB front door vs 1 MiB server) |
| E4 | Throttle failed credentials per IP (10 / 60 s → 429); global and per-device connection caps | Ref; per device New |
| E5 | `ws://` only on loopback (dev, tests); release refuses plain listeners off loopback | Ref |

### Devices and pairing (D)

| ID | Requirement | Status |
| --- | --- | --- |
| D1 | `device/issuePairing` (owner) → single-use `ppt1.`, 5 min (max 10), role ceiling; QR `{"slyy":1,"url","token","exp","spki","spki_next"}` | Gap (no pins) |
| D2 | `connection/pair {context, deviceLabel}` on a `ppt1.` connection → `{deviceId, deviceToken: "pdt1.…", roles}`; Haven requires `controller` (or `owner`); Haven / phones get `controller` + `approver` | Ref |
| D3 | `device/list`, `device/revoke` (owner); revoke and `session/revoke` close the device's live connections with 4401 | Gap (`session/revoke` keeps them) |
| D4 | Tokens stored as hashes; ≥ 256 bit; constant-time compare; accept only tokens this `slyyd` issued (security threat 2) | Ref |
| D5 | Per-device `terminal` scope: owner-only grant / revoke, never by pairing or role change; `terminal/*` → `FORBIDDEN` without it; `capabilities.terminal = false`; grant, revoke, open audited (ADR [0007](../adr/0007_terminal_owner_opt_in.md)) | New |

### Connection (C)

| ID | Requirement | Status |
| --- | --- | --- |
| C1 | `connection/initialize` accepts Haven's params: `protocolVersion "1.0"`, `client {name: "slyy-haven", version}`, `bindings ["RACP-WS"]`, `capabilities {}`, `maxReceiveBytes` (4 MiB); never send a frame above it | Ref (check `maxReceiveBytes`) |
| C2 | Result carries `principal.roles`, `capabilities`, `limits` (Haven sizes requests by `limits.maxFrameBytes`, default 1 MiB); then `notifications/initialized` | Ref |
| C3 | `connection/ping` answered well within 25 s; any request answered within 15 s (else Haven fails it as `AGENT_UNAVAILABLE`, retriable); long work answers early and streams | Ref |
| C4 | Errors: JSON-RPC error with RACP `RemoteError {code, message, retriable}` in `error.data` (Haven maps the code) | Ref |
| C5 | No server requests to Haven until Haven phase 4 (it answers each with `METHOD_NOT_FOUND`); approvals reach devices as `approval.requested` events | Ref |
| C6 | Version skew: one RACP minor behind / ahead during rings (P20) | New |

### Model gateway and completion (M, [spec 001](../../specs/001_racp_one_shot_completion.md))

| ID | Requirement | Status |
| --- | --- | --- |
| M1 | Model gateway on loopback: pi's `models.json` points each provider's `baseUrl` at `slyyd` with a per-process token as `apiKey`; `slyyd` checks the token, swaps in the real key, streams the provider response through unchanged, and records usage (from the provider's usage fields) per device, app, class, session | New |
| M2 | Class → model from the admin-approved list (`fast`, `smart`); profiles name a class, never a provider key | New |
| M3 | `completion/stream {context, class, messages ≥ 1, maxTokens?, app?}` → `{streamId}`, role `controller`; served by the model gateway directly (no pi process per one-shot call, S2); `app` = Haven's verified app key, metering only | New |
| M4 | `completion/delta {streamId, text?}`*, then one `finish: stop\|length\|cancelled\|error`, `error` only with `error`; `completion/cancel {context, streamId}` → `{cancelled}`; Haven cancels all streams of an app that disconnects | New |
| M5 | Idempotency: same `idempotencyKey` from the same device in the window → same `streamId`, no second provider call; other params → `IDEMPOTENCY_CONFLICT`. 4 open streams per device (`RATE_LIMITED`, retriable); prompt ≤ `limits.maxPromptBytes`. `vision` (image parts) and `embed` later | New |

### pi supervision (P)

| ID | Requirement | Status |
| --- | --- | --- |
| P1 | One `pi --mode rpc` process per active session, as uid `pi`, with `--session-dir` on the user volume, the profile's `--tools` allowlist, `--system-prompt` / `--append-system-prompt`, `--no-extensions` unless the profile names vetted ones, and `PI_CODING_AGENT_DIR` holding only `slyyd`-written `models.json` and `mcp.json` | New |
| P2 | Pool cap on concurrent pi processes (memory); idle processes stopped; sessions resumed from pi's session file on the next turn | New |
| P3 | Strict JSONL on pi's stdout (split on LF only, never on U+2028 / U+2029), read continuously; stderr logged, never parsed | New |
| P4 | Map RACP ↔ pi RPC: `turn/start` → `prompt`; `turn/interrupt` → `steer`; `turn/cancel` → `abort`; `session/compact` → `compact`; `session/fork` → `fork`; `session/rename` → `set_session_name`; pi events (`message_update`, `tool_execution_*`, `agent_end`, `agent_settled`, retries, compaction) → `session/event` items with cursors; a turn ends at `agent_settled`. RACP operations without a pi equivalent → `CAPABILITY_UNAVAILABLE` | New |
| P5 | pi version pinned per image and listed in [`compat/matrix.toml`](../../compat/matrix.toml); a contract test runs the RPC mapping against each new pi release before it ships | New |

### App assistants (A, ADR [0008](../adr/0008_app_assist_on_pi_host.md), [spec 002](../../specs/002_racp_session_scoped_relayed_tools.md))

| ID | Requirement | Status |
| --- | --- | --- |
| A1 | Agent profiles are `slyyd` config, not pi code: name, system prompt file, model class, `--tools` allowlist, MCP tools; `slyyd` decides which profiles an app key may run (else Haven maps to `GRANT_DENIED`) | New |
| A2 | Profile `mailr`: mail assistant over Mailr's context (`kind: composing\|reading\|mailbox`, `text` ≤ ~72k chars, `time_zone`, `now`); answers in the mail's language; cites `[n]` from `mailr__search_mail`; Markdown; no built-in pi tools | New |
| A3 | Relayed app tools (RACP `tools/advertise`, controller profile, [spec 002](../../specs/002_racp_session_scoped_relayed_tools.md)): the run's tools (`mailr__search_mail {query}`, `mailr__read_mail {ref}`) exist for that session only, through `slyyd`'s MCP server (pi sees `mcp__mailr__search_mail`; `slyyd` maps names both ways), namespaced per app key, never shadowing data-source tools, gone when the run ends | New ([spec 002](../../specs/002_racp_session_scoped_relayed_tools.md)) |
| A4 | An MCP call to a relayed tool becomes RACP `tool/execute` (§9.4) to the device; Haven answers within 30 s with `{result: [{type: "text", text}], isError?}` ([spec 002](../../specs/002_racp_session_scoped_relayed_tools.md); haven.v1.1 `content` / `is_error`) (mail text up to 20k chars); calls for an ended run fail | New |
| A5 | Events for Mailr: text deltas, steps, sources (`title`, `uri?`, non-app sources), proposal, done, error, from pi's event stream (P4) | New |
| A6 | Propose tool (a `slyyd` MCP tool): `draft {body, subject?, to?, cc?}`, `event {title, start, end?, video?}` (ISO with offset, local in `time_zone`, or date only); `slyyd` emits a `proposal` event and returns "proposed" to pi; the user applies it in the app, never the agent | New |
| A7 | `turn/cancel` → pi `abort`; no events or tool calls after it; billing stops | New |
| A8 | Run needs the app's `agent` grant (Haven); data-source reads follow what `slyyd` allows the app key | New |

### Writes and approvals (W)

| ID | Requirement | Status |
| --- | --- | --- |
| W1 | Data-source writes exist only as `slyyd` MCP tools; a call emits `approval.requested` (`proposal_id` = approval id, `title`, `tool` `<source>__<tool>`, `detail?`, `arguments?`) and blocks | Ref (approvals) / New |
| W2 | `approval/respond {decision: allow-once}` from an `approver` device runs the write with the user's credential and returns the result text to pi and the device; app runs: 15 min after `done` or until the run's connection closes (S3) | Gap |
| W3 | Write grant per app key checked in `slyyd` before the write | New |

### Tools, sources, secrets (T)

| ID | Requirement | Status |
| --- | --- | --- |
| T1 | Effective toolset per run = org ∩ dept ∩ team ∩ user ∩ profile (deny wins), enforced by what `slyyd` puts in `--tools` and serves over MCP | New |
| T2 | Data-source tools run inside `slyyd` with the user's credential (no credential reaches pi); hosts allowlisted | New |
| T3 | Provider keys, source credentials, MCP auth in `slyyd`'s secret store (host-core AES-256-GCM scheme); provisioning over RACP by the owner, not SSH | Gap |

### Usage and audit (U, Q)

| ID | Requirement | Status |
| --- | --- | --- |
| U1 | Usage per device, app key, class, session, day from the model gateway (M1): the one meter for agent runs and one-shot calls (P8) | New |
| U2 | Budgets per app → `BUDGET_EXCEEDED` (Mailr shows "AI budget reached") (P9 open) | New |
| Q1 | Audit events: pairing, revoke, scope changes, terminal open, approvals and writes, completion use; no prompts or content; one-way to AUD later (P10) | Ref (host-core table) / New |
| Q2 | Logs: method, device, app, error; never tokens, prompts or content | Ref |

### Keys and certificates (K, ADR [0005](../adr/0005_haven_slyyd_link.md))

| ID | Requirement | Status |
| --- | --- | --- |
| K1 | Renewal keeps the key (ACME reuse-key); pin = SHA-256 of SPKI | New |
| K2 | Pre-generated next key; QR carries `spki` + `spki_next`; rotation notice to paired devices over the pinned connection before switching (RACP addition) | New |
| K3 | Certificate reload without restart | New |

### Runtime in the DART (R)

| ID | Requirement | Status |
| --- | --- | --- |
| R1 | Device registry, scopes, pending approvals, usage, idempotency keys on the data volume; after resume, old cursors get a resync, never wrong events | Gap (event log in memory) |
| R2 | Config only from environment (12-factor): listen, public host, TLS paths, data dir, pi binary path, limits; dev / stag / prod from one image | New |
| R3 | `/healthz`; metrics without content (first token, streams, pi processes, errors) | Partial |
| R4 | Secrets and per-process tokens created after start / resume, never in the image (security threat 3) | New |

## Size budget (≤ 1 MB, plan)

Same method as Haven (`slyy-haven/docs/build-plan.md`): stable Rust, opt-level z, fat LTO, panic abort, strip; blocking I/O with threads, no async runtime; the OS's TLS and SQLite (the DART image ships `libssl` and `libsqlite3`; `slyyd` loads them, does not bundle them).

| Part | KB | How |
| --- | --- | --- |
| Rust std floor | 280 | measured in Haven |
| JSON, HTTP/1.1, WebSocket, base64, SHA-256 | 90 | shared with Haven (`haven-core` codecs, fuzzed), server side added |
| TLS server + client glue (libssl via dlopen) | 40 | |
| SQLite glue (libsqlite3 via dlopen) | 30 | devices, approvals, usage, audit, idempotency |
| Devices, pairing, tokens, scopes | 40 | |
| RACP server (dispatch, roles, events, cursors, approvals) | 120 | incl. ~30 of generated types from the hub contract |
| pi supervisor + RPC mapping | 60 | |
| Model gateway (streaming proxy, usage parsing for 2–3 provider APIs) | 70 | |
| MCP server (streamable HTTP, `tools/list`, `tools/call`) | 40 | |
| Secrets (AES-256-GCM via libssl), policy, audit | 60 | |
| CLI, config | 20 | |
| **Total** | **~850** | gate 1 MB, soft target 900 KB |

Not taken over from host-core: tokio, rustls / ring, bundled SQLite, serde / serde_json, desktop-only modules (window, keyboard, computer use, data relocation, plugin UI). Every PR states its KB delta and must fit the gate.

## Non-functional targets

| Measure | Target | Source |
| --- | --- | --- |
| `slyyd` binary | ≤ 1 MB per architecture | decision 2026-12-05 |
| Memory idle / per connection | ≤ 8 MB / ≤ 256 KB (pi processes not counted) | proposed |
| First token | < 1.5 s p95 warm, < 2.5 s from suspended | A7 (proposed) |
| Added latency in `slyyd` | ≤ 10 ms over the provider's / pi's own | proposed |
| Concurrent clients | ≥ 16 per DART | ref |
| Open completion streams | 4 per device | [spec 001](../../specs/001_racp_one_shot_completion.md) |
| Frame / prompt | 1 MiB / 256 KiB | ref |
| Event replay | 10,000 events / 24 h | ref |
| Platforms | Linux x86-64 / arm64 (DART); macOS for development | |

## Security and MITM

| Link | Risk | Why |
| --- | --- | --- |
| Haven ↔ edge ↔ `slyyd` | Low | TLS ends in the DART (SNI passthrough); Haven checks `spki` / `spki_next` before sending a token, no WebPKI-only fallback; token only in a header |
| Pairing code | Medium | Valid 5–10 min, single use; a forwarded QR pairs an attacker. Short lifetime, role ceiling, device list + revoke |
| Stolen `pdt1.` (v1) | Medium | Works until revoked, incl. approving writes; no terminal (D5). DPoP in v1.x |
| pi ↔ `slyyd` (loopback) | Low | Separate OS users; per-process / per-session tokens; pi never holds provider keys or source credentials |
| Prompt injection via mail text and relayed tool results | Medium | pi runs without approvals by design; mitigated structurally: no built-in tools for app profiles, writes only through W1–W3, relayed tools never shadow data-source tools |
| `slyyd` ↔ providers / data sources | Low–medium | TLS only (libssl, verified), allowlisted hosts, user-scoped credentials |

## Open decisions

| ID | Decision | Options / recommendation |
| --- | --- | --- |
| S1 | How host-core reaches ≤ 1 MB inside `slyyd` | **Recommended:** seed `slyyd` from `crates/host-core` with history (ADR [0004](../adr/0004_slyyd_own_repo.md)), then replace tokio → threads, rustls / ring → libssl, bundled SQLite → libsqlite3, serde_json → shared codec, and drop desktop-only modules, behind the size gate from the first PR. The desktop keeps its own host-core until it can depend on `slyyd` crates (CRIE item: two host-cores during the transition) |
| S2 | One-shot `completion/*`: model gateway directly, or a pi process | **Recommended:** model gateway directly (one meter, no Node start per call); [spec 001](../../specs/001_racp_one_shot_completion.md) step 3 now names `slyyd` (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) |
| S3 | Approval lifetime: 30 min (desktop ref) vs 15 min after `done` (ADR [0008](../adr/0008_app_assist_on_pi_host.md)) | 15 min for app runs, 30 min for desktop sessions |
| S4 | Tool prefix `<agent>__` (ADR [0008](../adr/0008_app_assist_on_pi_host.md), schema) vs `<app>__` (Mailr proposal doc) | `<agent>__`; fix the Mailr doc |
| S5 | Terminal (`terminal/*`, `workspace/toolShell`) needs a PTY in `slyyd` | Later, owner + `terminal` scope only; not needed for the first milestone |
| — | P8, P9, P10, P20, P21, A4, A6, A8 | Hub register |

## Build order towards the first milestone

1. ADR [0004](../adr/0004_slyyd_own_repo.md) amendment (decisions above, S1, S2); seed `slyyd` from host-core with history; size gate, fuzz targets and the RACP contract check (hub pin) in CI from day one.
2. Front door, devices, pairing with pins (E, D1–D4, K1–K2), RACP connection (C): Haven pairs against a real `slyyd`.
3. Model gateway + `completion/*` + metering (M, U1): Haven phase 3 end to end, Mailr one-shot calls.
4. pi supervisor + RPC mapping (P), MCP server, [spec 002](../../specs/002_racp_session_scoped_relayed_tools.md) relayed tools, profile `mailr`, propose tool, approvals (A, W): with Haven phase 4, one `assist/run` from Mailr with one `app_tools/call` round trip.
5. D5, Q1, R1–R4, T2, T3, desktop sessions over pi: before any non-Wapsol user.
