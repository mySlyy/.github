# haven.v1

Schema to be written here (`haven.schema.json`). Until then this file records the two implementations and where they disagree, as of 2026-11-28.

## Methods

| Method | Who may call | havend (slyy-haven `main`) | Mailr `HavenClient` (0.6.1) |
| --- | --- | --- | --- |
| `haven/initialize` | any app | yes | yes |
| `models/list` | any app | yes | yes |
| `grants/request` | any app | yes; required before `chat/stream` | **never called** → `GRANT_DENIED` |
| `grants/list` | any app / Haven | yes | no |
| `grants/decide`, `grants/revoke`, `config/get`, `config/set` | Haven only | yes | no |
| `chat/stream` | granted apps | grant check, then `SLYYD_UNAVAILABLE` until phase 3 | yes; expects `{streamId}`, tools in params |
| `chat/cancel` | granted apps | param `id` | param `streamId` |
| `sources/list`, `tools/list`, `tools/call` | - | **not in haven.v1** (moved to Slyyd) | called |

Notifications: `grants/decided {request_id, allowed}`, `chat/delta`.
Errors: -32001 `PROTOCOL_MISMATCH`, -32002 `NOT_INITIALIZED`, -32003 `GRANT_DENIED`, -32004 `FORBIDDEN`, -32005 `BUDGET_EXCEEDED` (reserved), -32006 `PROVIDER_ERROR` (reserved), -32007 `SLYYD_UNAVAILABLE`.

## Socket

| | havend | Mailr |
| --- | --- | --- |
| macOS path | `~/Library/Group Containers/<TeamID>.ai.slyy/haven.sock` | same |
| Linux path | `$XDG_RUNTIME_DIR/slyy-haven.sock` | - |
| Override env var | `HAVEN_SOCKET` | `SLYY_HAVEN_SOCKET` |

## To decide while writing the schema

- Do apps get tool access through Haven (Mailr's assistant needs mail tools)? Tie to C4.
- Stream id field name (`id` vs `streamId`) and `chat/delta` shape (`text`, `toolCalls`, `finish`).
- One env var name for the socket override.
