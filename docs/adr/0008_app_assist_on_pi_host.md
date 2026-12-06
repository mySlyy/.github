# 0008 App assistants run on Pi-Host; apps expose tools (haven.v1.1)

Status: accepted, amended by [0012](0012_dart_is_slyyd_and_upstream_pi.md) ("Pi-Host" below means the DART's agent runtime: upstream `pi` driven by `slyyd`; profiles, propose tool and the RACP mapping live in `slyyd`, [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md)) · Date: 2026-12-03 · Closes: [C4](../decisions_open.md), [U-A2](../decisions_open.md), I-14 · Source: slyy-mailr `docs/proposals/haven-v1.1-app-tools.md` (Mailr 0.12.7, 29.11)

## Context

- Until Mailr 0.12 the assistant loop ran in the app (`MailAssistant`: rounds of `chat/stream` with tools). None of its tool calls were in haven.v1 (I-10..I-13); C4 was deferred.
- The architecture runs agents on Pi-Host in the user's DART: model keys, data-source credentials and tool policy live there (ADR [0003](0003_all_clients_through_haven.md), [0004](0004_slyyd_own_repo.md)).
- Mailr already moved: since 0.12.7 it only offers read-only tools over its local mail and shows the run (`assist/*`, `app_tools/call`). Haven and Pi-Host do not serve it yet, so Ask Haven answers "not available yet".

## Decision

1. Agent loops for app assistants run on Pi-Host. An app sends the prompt, its context and the tools it answers itself; it never runs a model loop.
2. haven.v1.1 (minor, `contracts/haven/v1`) adds:
   - app → Haven: `assist/run {agent, prompt, context?, tools?} → {run_id}`, `assist/cancel {run_id}`, `assist/confirm {run_id, proposal_id} → {text}`
   - Haven → app: notification `assist/event {run_id, kind: text|step|source|proposal|done|error, ...}`; request `app_tools/call {run_id, name, arguments} → {content, is_error?}` (new section `x-server-requests`)
   - `haven/initialize`: client `capabilities.app_tools`; Haven lists `assist` in its capabilities once it serves it. A haven.v1.0 Haven answers `assist/run` with -32601.
3. Grants: `assist/run` needs the app's `agent` grant. App tools need no grant (the app answers them, read-only by contract). Data-source reads follow what Slyyd allows the app key; writes only as `action` proposals.
4. Writes: the agent never applies a proposal. `draft` and `event` proposals are applied by the user in the app. An `action` runs only after `assist/confirm`, sent after the user confirmed in the app (F-2 / F-13); confirmable for 15 min after `done` or until the connection closes.
5. Tool names are `<agent>__<tool>` and must start with the run's `agent`; Haven rejects others (`INVALID_PARAMS`) and calls only tools listed in that run. `agent` is a request: Slyyd decides which agent profiles an app key may run.
6. RACP mapping in Haven (B4), all as the paired device (controller + approver, ADR [0005](0005_haven_slyyd_link.md)):

| haven.v1.1 | RACP v1 |
| --- | --- |
| `assist/run` | `session/create` (agent profile, app key for metering) + `turn/start` (prompt, context) with the run's app tools as session-scoped relayed tools ([spec 002](../../specs/002_racp_session_scoped_relayed_tools.md)) |
| `app_tools/call` | server request `tool/execute` (§9.4) for a relayed app tool → Haven asks the app → result back |
| `assist/event` text / step / source | `session/event`: `item.delta`, `tool.progress`, cited sources from the agent profile |
| `assist/event` proposal `action` | `approval.requested` (proposal_id = approvalId) |
| `assist/event` proposal `draft` / `event` | output of the profile's propose tool (Pi-Host side, B3) |
| `assist/event` done / error | `turn.completed` / `turn.failed`, `turn.canceled` |
| `assist/confirm` | `approval/respond {decision: allow-once}` |
| `assist/cancel` | `turn/cancel` |

7. RACP gap: `tools/advertise` is owner-only and Host-wide. Session-scoped relayed tools from a controller device (namespace per app key, removed when the run ends, never shadowing data-source tools) are a RACP addition: [spec 002](../../specs/002_racp_session_scoped_relayed_tools.md), written with B3.
8. `chat/stream` ([spec 001](../../specs/001_racp_one_shot_completion.md)) stays for one-shot callers without tools (Shot, simple rewrites).

## Consequences

- Mailr's client already speaks this (0.12.7); B1 generates its types, B2 aligns the rest (`app` not `client` in `haven/initialize`, numeric error codes, `HAVEN_SOCKET`, `grants/request`).
- First milestone becomes "one `assist/run` from Mailr answered via Haven → Slyyd → Pi-Host, with one `app_tools/call` round trip". Needs B3 (Pi-Host agent profile `mailr`, [spec 002](../../specs/002_racp_session_scoped_relayed_tools.md)) and B4 (Haven phase 3).
- Haven gains a request path into apps: it must time out `app_tools/call` (30 s), cap result size (`max_message_bytes`), and drop calls for runs that ended.
- Prompt injection: mail text and app tool results reach the agent as untrusted data. Mitigation is structural: app tools are read-only, writes only as proposals the user confirms in the app, data-source write grants checked in Slyyd. P21 (filtering client data) stays open.
- MITM: the app ↔ Haven hop is the 0600 local socket with peer identity (low); Haven ↔ Slyyd is WSS with SPKI pins (ADR [0005](0005_haven_slyyd_link.md), low). No new network hop.
