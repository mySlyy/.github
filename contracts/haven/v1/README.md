# haven.v1

Schema: `haven.schema.json` (JSON Schema 2020-12; methods, notifications, errors and transport in its `x-` keys). Written 2026-11-29 from havend `main@369afcb` (U-A1, closes the design part of C3).

## Choices made while writing it

| Question | Decision | Who changes |
| --- | --- | --- |
| Field case | snake_case everywhere (`request_id`, `stream_id`, `signature_verified`), as havend already does | Mailr (`streamId`, `toolCalls`) |
| Stream id | `stream_id` in `chat/stream` result, `chat/cancel` params, `chat/delta` | done both sides: `chat/cancel` is dispatched in havend (`server.rs`) |
| `chat/delta` | `{stream_id, text?, finish?: stop|length|cancelled|error, error?: {code, message}}`; exactly one delta carries `finish` | havend (phase 3), Mailr |
| Socket override env var | `HAVEN_SOCKET` (havend's) | done: Mailr reads `HAVEN_SOCKET` since 0.13.8 |
| Tools (`sources/list`, `tools/list`, `tools/call`, `toolCalls`) | Replaced by haven.v1.1 (ADR [0008](../../../docs/adr/0008_app_assist_on_pi_host.md)): `assist/run|cancel|confirm`, `assist/event`, Haven → app request `app_tools/call` (`x-server-requests`), client `capabilities.app_tools`, Haven capability `assist`. Taken from Mailr's proposal (0.12.7) | havend (phase 3); Mailr: `app` not `client` in `haven/initialize`, numeric error codes |
| Open objects (`input_schema`, `arguments`) | Written with `"properties": {}` so the generated TypeBox equals the schema | - |
| App name in `haven/initialize` | Display only; pattern rejects control and bidi/format characters; consent listing (`haven grants list`, havend log; no tray, ADR [0009](../../../docs/adr/0009_haven_without_tray.md)) shows the verified `peer.app` and `signature_verified` first | havend (strips only control chars today) |
| Grants | App calls `grants/request` before `chat/stream`; waits for `grants/decided` when `pending` | Mailr (never calls it today) |
| `chat/stream`, `chat/cancel`, `chat/delta` | Status "phase 3" in the schema is stale: Haven's RACP link shipped (PR #8). `chat/stream` still needs RACP `completion/stream` in the DART ([specs/001](../../../specs/001_racp_one_shot_completion.md), B3) | havend |
| `link/pair`, `link/status`, `link/unpair`, `link/changed` | Added 2026-11-29 (phase 3, ADR [0005](../../../docs/adr/0005_haven_slyyd_link.md)): pairing from the QR payload replaces typing `config/set slyyd`; status never carries the token; new error -32008 `PAIRING_REJECTED` | havend |
| `agent/open`, `agent/send`, `agent/close`, `agent/frame`, `agent/closed` | Added 2026-11-29 (phase 4, B6): Desktop gateway build's opaque RACP pass-through (ADR [0003](../../../docs/adr/0003_all_clients_through_haven.md)), `agent=true` grant; Haven adds its own device credential, refuses auth frames | havend, slyy-desktop |
| `grants/request` params | Must name at least one class or `agent: true` (`anyOf`) | - |
| `error.data` | `PROTOCOL_MISMATCH {required}`, `GRANT_DENIED {hint, retry_after?}`, `SLYYD_UNAVAILABLE {configured}` (what havend already sends, plus `retry_after`) | havend (`retry_after`) |
| Platforms | macOS only (ADR [0011](../../../docs/adr/0011_macos_only_v1.md)). The `linux` and `windows` socket entries were removed from `x-transport.socket` on 2026-12-05; P17 and P18 are closed as not pursued | havend (delete the Linux backends), Mailr (re-vendor + bump `hub_ref`) |

## Regex dialect

Patterns are ECMA-262 with Unicode (`\p{Cc}`, `\p{Cf}`), as JSON Schema requires. Python `re` cannot compile them: generators and validators must use an ECMA-compatible engine (Rust `regex`, Swift `NSRegularExpression`, or `jsonschema` without the regex format check).

## Versioning

`haven/initialize` accepts `haven.v1` and `haven.v1.<minor>`. Additions keep v1; unknown enum values decode to unknown. Breaking change → `v2/` (ADR [0002](../../../docs/adr/0002_shared_contracts.md)).
