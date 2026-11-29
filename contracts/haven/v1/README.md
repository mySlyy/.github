# haven.v1

Schema: `haven.schema.json` (JSON Schema 2020-12; methods, notifications, errors and transport in its `x-` keys). Written 2026-11-29 from havend `main@369afcb` (U-A1, closes the design part of C3).

## Choices made while writing it

| Question | Decision | Who changes |
| --- | --- | --- |
| Field case | snake_case everywhere (`request_id`, `stream_id`, `signature_verified`), as havend already does | Mailr (`streamId`, `toolCalls`) |
| Stream id | `stream_id` in `chat/stream` result, `chat/cancel` params, `chat/delta` | havend (`chat/cancel` not built), Mailr |
| `chat/delta` | `{stream_id, text?, finish?: stop|length|cancelled|error, error?: {code, message}}`; exactly one delta carries `finish` | havend (phase 3), Mailr |
| Socket override env var | `HAVEN_SOCKET` (havend's) | Mailr (`SLYY_HAVEN_SOCKET`) |
| Tools (`sources/list`, `tools/list`, `tools/call`, `toolCalls`) | Not in v1: C4 deferred. Added as a minor version (`haven.v1.1`) once C4 is decided | Mailr stops calling them |
| App name in `haven/initialize` | Display only; pattern rejects control and bidi/format characters; consent sheet shows the verified `peer.app` and `signature_verified` first | havend (strips only control chars today) |
| Grants | App calls `grants/request` before `chat/stream`; waits for `grants/decided` when `pending` | Mailr (never calls it today) |
| `chat/stream`, `chat/cancel`, `chat/delta` | In the contract now, status "phase 3": havend answers `SLYYD_UNAVAILABLE` until Haven reaches Slyyd | havend |
| `link/pair`, `link/status`, `link/unpair`, `link/changed` | Added 2026-11-29 (phase 3, ADR 0005 proposed): pairing from the QR payload replaces typing `config/set slyyd`; status never carries the token; new error -32008 `PAIRING_REJECTED` | havend |
| `agent/open`, `agent/send`, `agent/close`, `agent/frame`, `agent/closed` | Added 2026-11-29 (phase 4, B6): Desktop gateway build's opaque RACP pass-through (ADR 0003), `agent=true` grant; Haven adds its own device credential, refuses auth frames | havend, slyy-desktop |
| `grants/request` params | Must name at least one class or `agent: true` (`anyOf`) | - |
| `error.data` | `PROTOCOL_MISMATCH {required}`, `GRANT_DENIED {hint, retry_after?}`, `SLYYD_UNAVAILABLE {configured}` (what havend already sends, plus `retry_after`) | havend (`retry_after`) |
| Windows | Named pipe `\\.\pipe\slyy-haven`, planned (P18) | havend |

## Regex dialect

Patterns are ECMA-262 with Unicode (`\p{Cc}`, `\p{Cf}`), as JSON Schema requires. Python `re` cannot compile them: generators and validators must use an ECMA-compatible engine (Rust `regex`, Swift `NSRegularExpression`, or `jsonschema` without the regex format check).

## Versioning

`haven/initialize` accepts `haven.v1` and `haven.v1.<minor>`. Additions keep v1; unknown enum values decode to unknown. Breaking change → `v2/` (ADR 0002).
