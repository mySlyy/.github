# 001 RACP one-shot streamed completion

Status: accepted · Date: 2026-11-29, accepted 2026-11-30 · Closes: [P4](../docs/decisions_open.md) (schema change in the same PR)

## Why

Mailr (summarise, draft) and later Shot need a plain model call: messages in, streamed text out, no session, no tools, no transcript. RACP has only sessions and turns; `completeOneShot` exists only in Electron Main. Haven's `chat/stream` (haven.v1) maps onto this operation.

## Operation

| | |
| --- | --- |
| Method | `completion/stream` (request, mutation) |
| Params | `{ context: RequestContext (idempotencyKey required), class: "fast"\|"smart", messages: [{role: "system"\|"user"\|"assistant", content: string}] (≥ 1), maxTokens?: integer ≥ 1, app?: string }` |
| Result | `{ streamId: string }` |
| Notifications | `completion/delta { streamId, text?, finish?: "stop"\|"length"\|"cancelled"\|"error", error?: RemoteError }`; zero or more with `text`, then exactly one with `finish`; `error` only with `finish: "error"` |
| Cancel | `completion/cancel { context, streamId }` → `{ cancelled: boolean }` (false if already finished) |
| Roles | `controller` (owner has it too) |
| Limits | prompt size ≤ `Limits.maxPromptBytes`; at most 4 open streams per device, else `RATE_LIMITED` (retriable) |

- Idempotency: the same `idempotencyKey` from the same device within the idempotency window returns the same `streamId` and starts no second model call (no double billing). Same key with other params → `IDEMPOTENCY_CONFLICT`.
- Classes: v1 has `fast` and `smart` only. `vision` comes with image parts in messages (additive, also in haven.v1). `embed` is not streamed text and gets its own operation later. Other classes → `INVALID_ARGUMENT`.
- `app` is the haven.v1 app key Haven passes, for metering per app (P8). Set by the sender: never used for authorisation, and budgets (P9) must not rely on it alone.
- Slyyd maps class → model from the admin-approved list; nothing is stored except usage (tokens, app, class, device) and an audit event.
- Field case: RACP is camelCase (`streamId`, `maxTokens`), haven.v1 snake_case (`stream_id`, `max_tokens`); Haven maps between them.
- Schema: [`contracts/racp/v1/racp.schema.json`](../contracts/racp/v1/racp.schema.json) → `x-methods` (`completion/stream`, `completion/cancel`), `x-notifications` (`completion/delta`), `$defs` `Completion*`. Minor addition, stays v1.

## Changes

1. Hub: schema entries above, hash in [`compat/matrix.toml`](../compat/matrix.toml) (done with this spec).
2. B1: generate the new types in all repos.
3. B3 Slyyd: handler, idempotency, stream cap and metering in `slyyd` (ADR [0012](../docs/adr/0012_dart_is_slyyd_and_upstream_pi.md): no Pi-Host in the DART; model calls go through `slyyd`'s model gateway, `slyyd/spec.md` S2).
4. B4 Haven phase 3: `chat/stream` → `completion/stream`, `chat/cancel` → `completion/cancel`.
5. Haven haven.v1: `ModelClass` keeps four values; Haven answers `vision` / `embed` with an error until the RACP side has them.
