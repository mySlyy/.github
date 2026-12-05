# 002 RACP session-scoped relayed tools for app assistants

Status: accepted · Date: 2026-12-05 · Closes: the RACP gap in ADR 0008 §7 · Needed by: B3 (Pi-Host), B4 (Haven)

## Why

ADR 0008 runs app assistant loops on Pi-Host and lets the app answer its own tools
(`app_tools/call`). Haven maps that onto RACP as `session/create` + `turn/start` with the run's app
tools as relayed tools. RACP has the mechanism but not the authorisation:

- `tools/advertise` exists and is already session-scoped - spec 19 §6.1: *"Advertise
  client-executed tools for a session; replaces the connection's previous set; cleared on
  disconnect"* - but it is **owner** only, written for a paired desktop relaying its MCP and
  plugin tools.
- `tool/execute` exists as a server request with its payload and rules fixed in spec 19 §9.4.
- Haven pairs as **controller + approver, never owner** (ADR 0005). So today it cannot advertise.

This spec adds the controller case. It does not replace the owner case: a desktop keeps relaying
its MCP and plugin tools exactly as §9.4 describes.

## Operation

`tools/advertise` keeps its name, its session scope and its replace-the-previous-set semantics,
and gains a second profile distinguished by the caller's role.

| | Owner profile (spec 19 §9.4, unchanged) | Controller profile (this spec) |
| --- | --- | --- |
| Role | `owner` | `controller` |
| Tool names | unrestricted | `<agent>__<tool>`, `<agent>` = the session's agent profile |
| Advertiser | any owner connection | only the connection that created the session |
| Lifetime | while the advertising connection lives | until the turn ends, the set is replaced, or the connection drops - whichever comes first |
| Typical caller | Slyy Desktop paired as owner | Haven, for one app's run |

| | |
| --- | --- |
| Method | `tools/advertise` (request, mutation) |
| Params | `ToolsAdvertiseParams`: `{ context (idempotencyKey required), sessionId, tools: RelayedTool[], app? }` |
| `RelayedTool` | `{ name, description, inputSchema }` |
| Result | `ToolsAdvertiseResult`: `{ tools: string[] }` - the fully qualified names now active for the session |
| Server request | `tool/execute` `{ executionId, sessionId, turnId, toolCallId, toolName, args }` → `{ result, isError? }` (spec 19 §9.4, unchanged) |
| Capability | the existing `toolRelay`; no new capability |
| Roles | `controller` (owner keeps its own profile) |
| Limits | ≤ 32 tools per advertisement; each `inputSchema` ≤ 8 KiB; the set counts against `Limits.maxPromptBytes` |

## Rules for the controller profile

1. **Namespace.** `name` matches `^[a-z][a-z0-9]*__[a-z0-9_]+$` and the part before `__` equals the
   agent profile the session was created with. ADR 0008 §5 requires rejecting anything else:
   `INVALID_ARGUMENT`. The call is **all or nothing** - one bad name rejects the whole set, so a
   caller never has to reason about partial state.
2. **Ownership.** Only the connection that created the session may advertise into it. Any other
   controller gets `FORBIDDEN`, even for the same session and the same user.
3. **No shadowing.** A name already taken by a Host tool, a data-source tool or another app's
   namespace is `CONFLICT`. Host tools always win; an app can never displace one.
4. **Frozen at `turn/start`.** The toolset for a turn is fixed when the turn starts. An
   advertisement during a running turn applies to the next one and never changes a turn in flight.
5. **Lifetime.** The set is dropped when the turn reaches a terminal state (`turn.completed`,
   `turn.failed`, `turn.canceled`), when a later advertisement replaces it, or when the
   advertising connection drops. A dropped set is not restored on reconnect; the caller
   re-advertises.
6. **Execution.** Unchanged from §9.4: the Host's permission decision precedes the relay request;
   the tool never runs on the Host and never receives Host secrets; the deadline is the tool's own
   timeout (default 30 s, matching ADR 0008's `app_tools/call` timeout); if the connection is gone
   or does not answer, the tool fails `TOOL_FAILED` and **the turn continues**. Nothing is retried
   on another connection. `CLIENT_TOO_SLOW` is not used here - a slow tool is a tool failure, not
   a transport failure.
7. **Read-only by contract.** ADR 0008 §3 makes app tools read-only; writes reach a source only as
   a proposal the user confirms (`assist/confirm` → `approval/respond {allow-once}`). This spec
   adds no write path, and a relayed tool result is untrusted input like any other tool result.
8. **Metering only.** `app` identifies the haven.v1 app key for metering per app (P8), exactly as
   in specs/001: never used for authorisation, and budgets (P9) must not rely on it alone.
9. **No terminal rights.** Advertising tools grants nothing else. ADR 0007 still governs
   `terminal/*`, and a controller device without the owner-granted `terminal` scope is refused.
10. **Audit.** The advertisement, each relayed execution and each rejection are audit events on
    both sides (§9.4 rule 5), carrying `app` and the agent profile.

## Why not a separate method

A new `session/advertiseTools` would duplicate `tools/advertise`'s params, result, capability and
server request to express one difference in authorisation. One method with a role-dependent
profile keeps a single code path in `packages/racp`, a single catalog merge in the Host, and one
fuzz surface. The risk - that a reader assumes owner semantics - is handled by the table above
and by the schema's `spec` pointer.

## Changes

1. **Hub, this PR:** the schema entries below and the new sha256 in `compat/matrix.toml`.
   `x-methods["tools/advertise"]` becomes role `controller` with `params`, `result` and a `spec`
   pointer here; `x-server-requests["tool/execute"]` gains `params` and `result`; `$defs` gains
   `ToolsAdvertiseParams`, `RelayedTool`, `ToolsAdvertiseResult`, `ToolExecuteParams`,
   `ToolExecuteResult`. Minor addition, stays v1.
2. **B1:** regenerate types in all repos. New `$defs` means the generated output really changes
   this time, unlike ADR 0010's `x-transport` edit.
3. **B3 Pi-Host:** replace the `unavailable("tool relay")` stub at
   `packages/racp/src/operations.ts:336` with the real handler, a per-session relayed-tool
   registry, and `tool/execute` dispatch over the existing `srv_N` server-request path in
   `packages/racp/src/server.ts:105`. Thread the registry into the turn's toolset; add the agent
   profile `mailr`.
4. **B4 Haven:** `assist/run` → `session/create` + `tools/advertise` + `turn/start`;
   `tool/execute` → `app_tools/call` and the answer back. Haven maps case (RACP camelCase,
   haven.v1 snake_case) and field names: RACP `{result, isError}` ↔ haven.v1
   `{content, is_error}`.
5. **Older servers** answer `tools/advertise` from a controller with `FORBIDDEN` (role check) or
   `METHOD_NOT_FOUND`; Haven reports `assist` as unavailable rather than failing the run late.
