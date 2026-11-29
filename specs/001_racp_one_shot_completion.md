# 001 RACP one-shot streamed completion

Status: proposed · Date: 2026-11-29 · Closes (when merged with its RACP schema change): P4

## Why

Mailr (summarise, draft) and later Shot need a plain model call: messages in, streamed text out, no session, no tools, no transcript. RACP has only sessions and turns; `completeOneShot` exists only in Electron Main. Haven's `chat/stream` (haven.v1) maps onto this operation.

## Operation

| | |
| --- | --- |
| Method | `completion/stream` (request) |
| Params | `{ class: "fast"\|"smart"\|"vision"\|"embed", messages: [{role: "system"\|"user"\|"assistant", content: string}], maxTokens?: integer, app?: string }` |
| Result | `{ streamId: string }` |
| Notifications | `completion/delta { streamId, text?, finish?: "stop"\|"length"\|"cancelled"\|"error", error?: RemoteError }`; exactly one carries `finish` |
| Cancel | `completion/cancel { streamId }` → `{ cancelled: boolean }` |
| Roles | `controller` or `owner` |
| Limits | `maxPromptBytes` from `Limits`; one more per-device cap on open streams |

- `app` is the haven.v1 app key Haven passes, for metering per app (P8). Slyyd never trusts it for authorisation.
- Slyyd maps class → model from the admin-approved list; nothing is stored except usage (tokens, app, class) and an audit event.
- Field case: RACP is camelCase (`streamId`), haven.v1 snake_case (`stream_id`); Haven maps between them.

## Changes

1. Hub: add the four definitions to `contracts/racp/v1/racp.schema.json` (minor addition, stays v1), bump hash in `compat/matrix.toml`.
2. Slyyd: handler in Pi-Host (model calls live there), metering in Slyyd.
3. Haven phase 3: `chat/stream` → `completion/stream`.
