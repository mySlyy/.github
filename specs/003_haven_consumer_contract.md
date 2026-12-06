# 003 Haven consumer contract (apps → Haven)

Status: draft · Date: 2026-12-05 · Owner: slyy-haven · Schema: [`contracts/haven/v1/haven.schema.json`](../contracts/haven/v1/haven.schema.json) (wire truth; this spec adds behaviour) · First consumer: Mailr (client code in `slyy-mailr`) · Related: ADR [0003](../docs/adr/0003_all_clients_through_haven.md), [0008](../docs/adr/0008_app_assist_on_pi_host.md); [spec 002](002_racp_session_scoped_relayed_tools.md)

## Scope

What a consumer (Mailr, Shot, Desktop) must do for Haven to talk to it, and what Haven promises in return. Each consumer keeps its own client in its own repo; Haven ships no client library. Conformance is tested against a real `havend`.

## Admission (Haven refuses the connection otherwise)

| ID | Consumer must | Haven checks |
| --- | --- | --- |
| A1 | Run as the same user as `havend` | socket peer uid |
| A2 | macOS release: be signed with the Slyy Team ID (Developer ID or App Store) | audit token → code signature → Team ID |
| A3 | macOS: have app group `<TeamID>.ai.slyy` (socket lives in its container) | socket path + 0600 mode |
| A4 | Not rely on its self-declared name: identity is the signing identifier (`team:<TeamID>/<bundle id>`) | name is display only, sanitised |

## Session

| ID | Rule |
| --- | --- |
| S1 | Socket: `HAVEN_SOCKET` if set, else `~/Library/Group Containers/<TeamID>.ai.slyy/haven.sock`. Connect fails → Haven not installed or not running: hide AI features, no error dialogs |
| S2 | Framing: one JSON-RPC 2.0 object per line (UTF-8, LF); ≤ `max_message_bytes` (8 MiB) each way |
| S3 | First call `haven/initialize {protocol: "haven.v1" \| "haven.v1.<n>", app: {name, version}, capabilities: {app_tools?}}`; anything earlier → `NOT_INITIALIZED` |
| S4 | Version: accept a result `protocol` with the same major; other major → treat as `PROTOCOL_MISMATCH`; never ask the user to downgrade Haven |
| S5 | Read continuously: Haven drops a consumer that stops reading for 5 s (write timeout) |
| S6 | Ids: consumer request ids unique per connection; echo Haven's ids unchanged in responses |
| S7 | Unknown notification → ignore; unknown Haven request → answer `-32601`; unknown enum value → treat as unknown, never fail |
| S8 | Reconnect after close with backoff 1 s → 30 s; re-run S3; open streams and runs are gone (Haven cancels them on close) |

## Grants

| ID | Rule |
| --- | --- |
| G1 | Before `chat/stream`: `grants/request {classes}`; before `assist/run`: `grants/request {agent: true}` |
| G2 | `granted` → go on. `pending` + `request_id` → wait for `grants/decided {request_id, allowed}` on the same connection (no timeout; the user may take time). Connection lost → ask again after reconnect |
| G3 | `GRANT_DENIED` with `data.retry_after` (Unix s) → do not ask again before it; show "not allowed in Slyy Haven" |
| G4 | Grants can be revoked at any time: every call may return `GRANT_DENIED`; go back to G1 on the next user action, never in a loop |

## Calls the consumer may use

| Method | Since | Use |
| --- | --- | --- |
| `models/list` | v1 | classes and whether granted; `slyyd_configured` |
| `chat/stream {class?, messages, max_tokens?}` → `{stream_id}`; `chat/delta` until `finish`; `chat/cancel {stream_id}` | v1 (served) | one-shot calls ([spec 001](001_racp_one_shot_completion.md)); `class` default `smart`; `vision` / `embed` → `PROVIDER_ERROR` for now |
| `assist/run`, `assist/cancel`, `assist/confirm`; `assist/event`; Haven → app `app_tools/call` | v1.1 (Haven phase 4) | app assistant (ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md), [spec 002](002_racp_session_scoped_relayed_tools.md)); until served: `-32601` → show "not available yet" |
| `link/status`; `link/changed` | v1 | show "Slyy not connected" when `state` ≠ `connected` |

Haven-only methods (`grants/decide`, `grants/revoke`, `config/*`, `link/pair`, `link/unpair`) → `FORBIDDEN` for consumers.

## app_tools/call (v1.1)

| ID | Rule |
| --- | --- |
| T1 | Initialize with `capabilities.app_tools: true`, else Haven never sends it |
| T2 | Answer within 30 s with `{content: [{type: "text", text}], is_error?}`, ≤ `max_message_bytes`; later answers are dropped and the agent sees an error |
| T3 | Only tools listed in that run; names `<agent>__<tool>`; read-only; a call may arrive before the `assist/run` response (buffer by `run_id`) |
| T4 | Writes never run from a tool: proposals are applied by the user in the app; `action` only through `assist/confirm` after the user confirmed |

## Errors (numeric, `x-errors`)

| Code | Consumer does |
| --- | --- |
| -32001 PROTOCOL_MISMATCH | "Slyy Haven needs an update" (`data.required`) |
| -32002 NOT_INITIALIZED | bug: re-run S3 |
| -32003 GRANT_DENIED | G3 / G4 |
| -32004 FORBIDDEN | bug: consumer called a Haven-only method |
| -32005 BUDGET_EXCEEDED | "AI budget reached" |
| -32006 PROVIDER_ERROR | show message; `data.hint` `CAPABILITY_UNAVAILABLE` → hide the feature |
| -32007 SLYYD_UNAVAILABLE | `data.configured` false → "Pair Slyy Haven"; true → "Slyy not reachable, retrying" |
| -32601 | method not served by this Haven: feature "not available yet" |
| -32602 | bug: message names the field |

## Haven promises

| ID | Promise |
| --- | --- |
| H1 | Never sends prompts, content or tokens to logs; no secrets in any result |
| H2 | Additive changes only within v1; methods move from "not served" (-32601) to served without a protocol bump beyond the minor |
| H3 | Cancels a consumer's streams and runs when its connection closes |
| H4 | One connection per consumer process is enough; several are allowed |

## Conformance

| Check | Where |
| --- | --- |
| Consumer CI starts a debug `havend` (accepts unsigned peers; artifact from step 3, the release `havend` admits only signed Slyy apps) on a temp socket and runs S3, G1–G2 (approve via `havend grants approve`), `chat/stream` (expects `SLYYD_UNAVAILABLE` unpaired), `-32601` for unserved v1.1 | consumer repo |
| Method names and error codes used by the client match `haven.schema.json` (`x-methods`, `x-errors`) | consumer repo, script |
| `havend` passes the same flows in its own tests | slyy-haven |

## Changes

| Step | Repo | Work |
| --- | --- | --- |
| 1 | hub | this spec; [`specs/README.md`](README.md) component table: Haven client per consumer repo |
| 2 | slyy-mailr | client per this spec (≤ 50 KB compiled, no Codable for wire types): add G1–G4, `chat/stream`, S8, T2 timeouts; conformance CI |
| 3 | slyy-haven | publish a debug `havend` artifact for consumer CI; keep `havend` tests aligned. Done 2026-12-05 (slyy-haven #10): artifact `havend-debug-macos-arm64` from every CI run (use latest green `main`), smoke `scripts/smoke_debug_havend.py`, how-to in slyy-haven README |
