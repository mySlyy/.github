# 002 RACP for app assistant runs: session-scoped relayed tools, app context, proposals

Status: accepted · Date: 2026-12-05 · Closes: the RACP gaps in ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md) §6–7 · Needed by: B3 (`slyyd`), B4 (Haven), B2 (Mailr) · Server: `slyyd` (ADR [0012](../docs/adr/0012_dart_is_slyyd_and_upstream_pi.md)); requirements in [`docs/slyyd/spec.md`](../docs/slyyd/spec.md) A1–A8, W1–W3, P4 · Schema: `contracts/racp/v1`

## Why

ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md) runs app assistant loops in the DART and lets the app answer its own tools
(`app_tools/call`). In the DART that is `slyyd` driving upstream `pi` (ADR [0012](../docs/adr/0012_dart_is_slyyd_and_upstream_pi.md)). Haven maps a run
onto RACP as `session/create` + `tools/advertise` + `turn/start`. RACP lacks three things: the
authorisation for a controller to relay tools (below), a way to name the agent profile and app
on a session, and a typed place for app context and proposals (§ Session, turn and item fields).
For relayed tools RACP has the mechanism but not the authorisation:

- `tools/advertise` exists and is already session-scoped - spec 19 §6.1: *"Advertise
  client-executed tools for a session; replaces the connection's previous set; cleared on
  disconnect"* - but it is **owner** only, written for a paired desktop relaying its MCP and
  plugin tools.
- `tool/execute` exists as a server request with its payload and rules fixed in spec 19 §9.4.
- Haven pairs as **controller + approver, never owner** (ADR [0005](../docs/adr/0005_haven_slyyd_link.md)). So today it cannot advertise.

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
| Params | `ToolsAdvertiseParams`: `{ context (idempotencyKey required), sessionId, tools: RelayedTool[] }` (`app` is on the session) |
| `RelayedTool` | `{ name, description, inputSchema }` |
| Result | `ToolsAdvertiseResult`: `{ tools: string[] }` - the fully qualified names now active for the session |
| Server request | `tool/execute` `{ executionId, sessionId, turnId, toolCallId, toolName, args }` → `{ result, isError? }` (spec 19 §9.4, unchanged) |
| Capability | the existing `toolRelay`; no new capability |
| Roles | `controller` (owner keeps its own profile) |
| Limits | ≤ 32 tools per advertisement; each `inputSchema` ≤ 8 KiB (Haven rejects larger ones at `assist/run` with `INVALID_PARAMS`); the set counts against `Limits.maxPromptBytes` |

## Session, turn and item fields

| Where | Addition (all optional) | `$defs` |
| --- | --- | --- |
| `session/create` params | `agent` (`^[a-z][a-z0-9_]{0,31}$`), `app` (haven.v1 app key), `ephemeral` | `SessionCreateAssistFields` |
| `turn/start` params | `appContext` (object, ≤ `Limits.maxPromptBytes`, untrusted) | `TurnStartAssistFields` |
| `item.completed` item | `proposal` (`draft` / `event`, flat fields as haven.v1.1 `Proposal`, camelCase) | `Proposal`, `ItemSummary.proposal` |
| `tool/execute` result | `result` = text parts (`ToolContent[]`), `isError?` | `ToolExecuteResult` |

`app` sits on the session, not on `tools/advertise`, so runs without tools are metered too.

## Rules for the controller profile

1. **Namespace.** `name` matches haven.v1.1 `AppTool` (`^[a-z][a-z0-9_]{0,31}__[a-z][a-z0-9_]{0,63}$`,
   description ≤ 2048) and the part before `__` equals the session's `agent`. ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md) §5 requires rejecting anything else:
   `INVALID_ARGUMENT`. The call is **all or nothing** - one bad name rejects the whole set, so a
   caller never has to reason about partial state.
2. **Ownership.** Only the connection that created the session may advertise into it. Any other
   controller gets `FORBIDDEN`, even for the same session and the same user.
3. **No shadowing.** A name already taken by a Host (`slyyd`) tool, a data-source tool or another app's
   namespace is `CONFLICT`. Host tools always win; an app can never displace one.
4. **Frozen at `turn/start`.** The toolset for a turn is fixed when the turn starts. An
   advertisement during a running turn applies to the next one and never changes a turn in flight.
5. **Lifetime.** The set is dropped when the turn reaches a terminal state (`turn.completed`,
   `turn.failed`, `turn.canceled`), when a later advertisement replaces it, or when the
   advertising connection drops. A dropped set is not restored on reconnect; the caller
   re-advertises.
6. **Execution.** Unchanged from §9.4 ("Host" = `slyyd`): the permission decision precedes the relay request;
   the tool never runs on the Host and never receives Host secrets; the deadline is the tool's own
   timeout (default 30 s, matching ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md)'s `app_tools/call` timeout); if the connection is gone
   or does not answer, the tool fails `TOOL_FAILED` and **the turn continues**. Nothing is retried
   on another connection. `CLIENT_TOO_SLOW` is not used here - a slow tool is a tool failure, not
   a transport failure.
7. **Read-only by contract.** ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md) §3 makes app tools read-only; writes reach a source only as
   a proposal the user confirms (`assist/confirm` → `approval/respond {allow-once}`). This spec
   adds no write path, and a relayed tool result is untrusted input like any other tool result.
8. **Metering only.** `app` identifies the haven.v1 app key for metering per app (P8), exactly as
   in [specs/001](001_racp_one_shot_completion.md): never used for authorisation, and budgets (P9) must not rely on it alone.
9. **No terminal rights.** Advertising tools grants nothing else. ADR [0007](../docs/adr/0007_terminal_owner_opt_in.md) still governs
   `terminal/*`, and a controller device without the owner-granted `terminal` scope is refused.
10. **Audit.** The advertisement, each relayed execution and each rejection are audit events on
    both sides (§9.4 rule 5), carrying `app` and the agent profile.
11. **Agent is a request.** `slyyd` checks `agent` against the profiles allowed for `app`
    (slyyd A1); not allowed → `FORBIDDEN` (Haven → `GRANT_DENIED`). Advertising without an
    `agent` on the session → `INVALID_ARGUMENT`.
12. **Ephemeral sessions** (`ephemeral: true`, Haven sets it for `assist/run`) are not in other
    devices' `session/list` and are archived 15 min after their last turn; `pi`'s session file is
    kept per retention.
13. **Proposals.** `draft` / `event` come from `slyyd`'s propose MCP tool and reach the client as
    `item.completed {proposal}`; only the user applies them, in the app (slyyd A6).
14. **Writes** run only as `slyyd` data-source write tools: `approval.requested` →
    `approval/respond {allow-once}` from an approver device; confirmable 15 min after the turn ends
    or until the connection closes; a second response → `APPROVAL_STALE` (slyyd W1–W3).
15. **Idempotency.** `session/create`, `tools/advertise` and `turn/start` require
    `context.idempotencyKey`; same key → same ids.

## How `slyyd` runs it (pi side)

Relayed tools reach `pi` only through `slyyd`'s MCP server for that session (`pi` sees
`mcp__<name>`, `slyyd` maps both ways; slyyd A3). `pi` runs as `pi --mode rpc` with the profile's
`--tools` allowlist (no built-ins for app assistants).

| haven.v1.1 | RACP | `pi` (slyyd P4) |
| --- | --- | --- |
| `assist/run {agent, prompt, context?, tools?}` → `{run_id}` | `session/create {agent, app, ephemeral: true}` + `tools/advertise {sessionId, tools}` + `turn/start {input.text: prompt, appContext: context}`; `run_id` = `turnId` | spawn `pi --mode rpc` with the profile; `prompt` |
| `app_tools/call {run_id, name, arguments}` → `{content, is_error?}` | `tool/execute {toolName, args}` → `{result: content, isError}` | MCP `tools/call` on slyyd's server |
| `assist/event text` / `step` | `item.delta` / `tool.progress`, `item.started` | `message_update` / `tool_execution_*` |
| `assist/event source` | `item.completed` with sources | tool results with citations |
| `assist/event proposal` draft / event | `item.completed {proposal}` | propose MCP tool call |
| `assist/event proposal` action | `approval.requested` (`proposal_id` = approval `id`) | write MCP tool call, blocked |
| `assist/event done` / `error` | `turn.completed` / `turn.failed`, `turn.canceled` | `agent_settled` / error |
| `assist/confirm {run_id, proposal_id}` | `approval/respond {approvalId, decision: "allow-once"}` | write MCP call returns |
| `assist/cancel {run_id}` | `turn/cancel` | `abort` |

## Profile `mailr` (slyyd config, A2)

| Field | Value |
| --- | --- |
| Class | `smart` |
| Tools | relayed `mailr__search_mail {query}`, `mailr__read_mail {ref}`; propose; no `pi` built-ins (`--tools` empty), no terminal tools (ADR [0007](../docs/adr/0007_terminal_owner_opt_in.md)) |
| Context | `appContext {kind: composing\|reading\|mailbox, text ≤ ~72k chars, time_zone, now}` |
| Output | mail's language, Markdown, cites `[n]` from `mailr__search_mail` |

## Acceptance (first milestone)

1. Mailr `assist/run` → Haven → `slyyd` → `pi` profile `mailr` → one `app_tools/call` round trip → streamed text → `done`.
2. One `draft` proposal shown in Mailr; one `action` confirmed → applied once; second confirm → `APPROVAL_STALE`.
3. Tool without `mailr__` prefix → `INVALID_ARGUMENT`, nothing advertised; Mailr quits mid-run → tool fails `TOOL_FAILED`, the turn continues and ends, relayed tools gone.

## Why not a separate method

A new `session/advertiseTools` would duplicate `tools/advertise`'s params, result, capability and
server request to express one difference in authorisation. One method with a role-dependent
profile keeps a single code path and a single catalog merge in `slyyd`, and one
fuzz surface. The risk - that a reader assumes owner semantics - is handled by the table above
and by the schema's `spec` pointer.

## Changes

1. **Hub, this PR:** the schema entries below and the new sha256 in [`compat/matrix.toml`](../compat/matrix.toml).
   `x-methods["tools/advertise"]` becomes role `controller` with `params`, `result` and a `spec`
   pointer here; `x-server-requests["tool/execute"]` gains `params` and `result`; `$defs` gains
   `ToolsAdvertiseParams`, `RelayedTool`, `ToolsAdvertiseResult`, `ToolExecuteParams`,
   `ToolExecuteResult`, `ToolContent`, `SessionCreateAssistFields`, `TurnStartAssistFields`,
   `Proposal`, and `ItemSummary.proposal`; `session/create` and `turn/start` point at their new
   fields. Minor addition, stays v1.
2. **B1:** regenerate types in all repos. New `$defs` means the generated output really changes
   this time, unlike ADR [0011](../docs/adr/0011_macos_only_v1.md)'s `x-transport` edit.
3. **B3 `slyyd` (Rust, ADR [0012](../docs/adr/0012_dart_is_slyyd_and_upstream_pi.md)):** `tools/advertise` with both profiles, a per-session
   relayed-tool registry served to `pi` by the session's MCP server, `tool/execute` dispatch as a
   server request, rules 1–15, the propose tool and the agent profile `mailr`. Reference for the
   semantics: slyy-desktop `packages/racp` (`server.ts:105` `srv_N` server requests; the
   `unavailable("tool relay")` stub at `operations.ts:336` is not extended there).
4. **B4 Haven:** `assist/run` → `session/create` + `tools/advertise` + `turn/start`;
   `tool/execute` → `app_tools/call` and the answer back. Haven maps case (RACP camelCase,
   haven.v1 snake_case) and field names: RACP `{result, isError}` ↔ haven.v1
   `{content, is_error}`.
5. **B2 Mailr:** `capabilities.app_tools`, `haven.v1.1`, proposal and confirm UI.
6. **Older servers** answer `tools/advertise` from a controller with `FORBIDDEN` (role check) or
   `METHOD_NOT_FOUND`; Haven reports `assist` as unavailable rather than failing the run late.

## Open

| ID | Question |
| --- | --- |
| O1 | Profile allow-list per app key: `slyyd` config or org policy (P16) |
| O2 | Retention of ephemeral sessions and their audit (P10) |
| O3 | Image parts in relayed tool results (Shot): `ToolContent` gains a type |
