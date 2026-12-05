# 002 App assistant runs with session-scoped relayed tools

Status: draft · Date: 2026-12-05 · Implements: ADR 0008 §6–7 · Chain: Mailr → Haven → `slyyd` → pi (upstream, unmodified) · Requirements: `docs/slyyd/spec.md` A1–A8, W1–W3, P4 · Schema: `contracts/racp/v1` (`$defs` below, this PR)

## Why

ADR 0008 runs app assistants in the DART. An app (first: Mailr) sends a prompt, its context and the read-only tools it answers itself. RACP v1 lacks: agent profile and app key on `session/create`; tools scoped to one session from a controller device (`tools/advertise` is owner-only and Host-wide); a typed `tool/execute` server request (§9.4 has the fields in prose only, and only for owner-advertised tools).

## Operations (RACP v1, minor addition)

| Op | Kind | Role | Params → Result |
| --- | --- | --- | --- |
| `session/create` | method, mutation | controller | `+ SessionCreateAssistFields {agent?, app?, relayedTools?: RelayedTool[] (≤ 32), ephemeral?}` → `{session}` |
| `turn/start` | method, mutation | controller | `+ TurnStartAssistFields {appContext?: object (≤ maxPromptBytes, untrusted)}` → unchanged |
| `tool/execute` | server request | to the creating connection only | `ToolExecuteParams` → `ToolExecuteResult` (§9.4 field names) |
| `approval/respond` | method | approver | unchanged; app proposals use `decision: "allow-once"` |
| `session/event` | notification | viewer | existing kinds; `item.completed` gains `proposal?: Proposal` |

```jsonc
// $defs additions (contracts/racp/v1/racp.schema.json); limits match haven.v1.1 AppTool / Proposal
"RelayedTool":               { "name": "^[a-z][a-z0-9_]{0,31}__[a-z][a-z0-9_]{0,63}$", "description": "string ≤ 2048", "inputSchema": "object (≤ 16 KiB)" },
"SessionCreateAssistFields": { "agent?": "^[a-z][a-z0-9_]{0,31}$", "app?": "string", "relayedTools?": "RelayedTool[] ≤ 32", "ephemeral?": "boolean" },
"TurnStartAssistFields":     { "appContext?": "object" },
"ToolExecuteParams":         { "executionId", "sessionId", "turnId", "toolCallId", "toolName": "string", "args": "object" },   // §9.4
"ToolExecuteResult":         { "result": "ToolContent[] ({type: text, text})", "isError?": "boolean" },                       // §9.4 { result, isError }
"Proposal":                  { "id", "kind": "draft | event", "body?", "subject?", "to?", "cc?", "title?", "start?", "end?", "allDay?", "location?", "attendees?", "video?", "notes?" },
"ItemSummary":               { "+ proposal?": "Proposal" }
```

## Rules

| ID | Rule | Where |
| --- | --- | --- |
| R1 | `agent` is a request: the profile must be allowed for `app` (slyyd A1), else `FORBIDDEN` (Haven → `GRANT_DENIED`). No `agent` → `INVALID_ARGUMENT` | slyyd |
| R2 | Each `relayedTools[].name` starts with `<agent>__`; never equals a data-source, propose or built-in tool; else `INVALID_ARGUMENT` | slyyd |
| R3 | Relayed tools reach pi only through `slyyd`'s MCP server for that session (pi sees `mcp__<name>`, `slyyd` maps both ways); removed when the run ends or the creating connection closes | slyyd (A3) |
| R4 | `tool/execute` timeout 30 s, result ≤ `limits.maxFrameBytes`; else the tool answers pi with an error and `tool.progress` carries `TOOL_FAILED`. Calls for ended runs → `NOT_FOUND` | slyyd (A4), Haven |
| R5 | Relayed tools are read-only by contract; their output and `appContext` are untrusted data | profile prompt, slyyd |
| R6 | `draft` / `event` proposals: `slyyd` propose MCP tool → `item.completed {proposal}`; applied only by the user in the app (A6) | slyyd |
| R7 | Writes (`action`): only `slyyd` data-source write tools → `approval.requested` → `approval/respond allow-once` from an approver device; confirmable 15 min after the turn ends or until the connection closes; second response → `APPROVAL_STALE` | slyyd (W1–W3) |
| R8 | `ephemeral: true`: not in other devices' `session/list`; archived 15 min after its last turn; pi session file kept per retention | slyyd |
| R9 | `session/create`, `turn/start` require `context.idempotencyKey`; same key → same ids. `app` is metering, never authorisation beyond R1 | slyyd |
| R10 | Haven calls only tools listed in the run, answers `tool/execute` only after phase 4 (until then `METHOD_NOT_FOUND`, slyyd C5) | Haven |

## Mapping (Haven: haven.v1.1 ↔ RACP ↔ pi RPC)

| haven.v1.1 | RACP | pi (slyyd P4) |
| --- | --- | --- |
| `assist/run {agent, prompt, context?, tools?}` → `{run_id}` | `session/create {agent, app, relayedTools, ephemeral: true}` + `turn/start {prompt, appContext}`; `run_id` = `turnId` | spawn `pi --mode rpc` with the profile; `prompt` |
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
| Tools | relayed `mailr__search_mail {query}`, `mailr__read_mail {ref}`; propose; no pi built-ins (`--tools` empty) |
| Context | `appContext {kind: composing\|reading\|mailbox, text ≤ ~72k chars, time_zone, now}` |
| Output | mail's language, Markdown, cites `[n]` from `mailr__search_mail` |

## Acceptance (first milestone)

1. Mailr `assist/run` → Haven → `slyyd` → pi `mailr` → one `app_tools/call` round trip → streamed text → `done`.
2. One `draft` proposal shown in Mailr; one `action` confirmed → applied once; second confirm → `APPROVAL_STALE`.
3. Tool without `mailr__` prefix → `INVALID_ARGUMENT`; Mailr quits mid-run → tool error, run ends `error`, relayed tools gone.

## Changes

| Step | Repo | Work |
| --- | --- | --- |
| 1 | hub | `$defs` + `x-methods` / `x-server-requests` above; hash in `compat/matrix.toml` (done, this PR) |
| 2 | all (B1) | regenerate types |
| 3 | slyyd (B3) | R1–R9, MCP server for relayed + propose tools, profile `mailr`, P4 mapping |
| 4 | slyy-haven (B4, phase 4) | `assist/*`, `app_tools/call`, R10; `assist` capability |
| 5 | slyy-mailr (B2) | `capabilities.app_tools`, `haven.v1.1`, proposal and confirm UI |

## Open

| ID | Question |
| --- | --- |
| O1 | Profile allow-list per app key: `slyyd` config or org policy (P16) |
| O2 | Retention of ephemeral sessions and their audit (P10) |
| O3 | Image parts in relayed tool results (Shot) |
