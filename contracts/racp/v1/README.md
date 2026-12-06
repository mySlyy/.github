# RACP v1

Remote Agent Control Protocol: Haven, the desktop gateway build and slyy-mo ↔ Slyyd. Source: `racp.schema.json` here (ADR [0006](../../../docs/adr/0006_racp_authored_in_hub.md)). Prose semantics: slyy-desktop `docs/spec/03-runtime/19-remote-agent-control-protocol.md`; the schema cites its sections.

## Layout

| Key | Holds |
| --- | --- |
| `x-transport` | WSS endpoint, subprotocol `pi-racp.v1.jsonrpc`, framing, bearer `pdt1.` / `ppt1.`, `params.context`, close code 4401 |
| `x-roles` | viewer, controller, approver, owner; additive rules |
| `x-methods` | 51 operations (incl. `completion/stream`, `completion/cancel`, [spec 001](../../../specs/001_racp_one_shot_completion.md)): role, profile (`v1` or `remote-host (v1.1)`), mutation, params / result (`$defs` name, `[]` = array), spec section |
| `x-server-requests` | `approval/request`, `input/request`, `tool/execute` (typed: `ToolExecuteParams` / `ToolExecuteResult`, §9.4 + [spec 002](../../../specs/002_racp_session_scoped_relayed_tools.md)) |
| `x-notifications` | `session/event`, `events/closed`, `notifications/initialized`, `completion/delta` |
| `x-errors` | string codes in `error.data` (`RemoteError`), retriable flag, numeric `error.code` mapping |
| `$defs` | 26 types unchanged from the TypeBox bundle at slyy-desktop `main@d43bcfb`, plus 6 `Completion*` ([spec 001](../../../specs/001_racp_one_shot_completion.md)), plus 9 for app assistant runs ([spec 002](../../../specs/002_racp_session_scoped_relayed_tools.md): `RelayedTool`, `ToolsAdvertiseParams`, `ToolsAdvertiseResult`, `ToolExecuteParams`, `ToolExecuteResult`, `ToolContent`, `SessionCreateAssistFields`, `TurnStartAssistFields`, `Proposal`; `ItemSummary.proposal`) |

## Rules

- camelCase fields (haven.v1 is snake_case; Haven translates).
- Mutations need `context.idempotencyKey`.
- Unknown enum values decode to `unknown`; same major stays compatible.
- Not typed yet: params / result of most operations (`spec` pointer only). Add them here per operation, additively. `session/create` and `turn/start` list only [spec 002](../../../specs/002_racp_session_scoped_relayed_tools.md)'s additions (`…AssistFields`); their spec 19 fields are untyped.
- Not in the schema: logic (role check, permission ceiling, cursor format `<epoch>:<sequence>`, local event mapping). It stays in the server and client libraries.

## Known gaps vs spec 19

- `METHOD_NOT_FOUND` and `TOOL_FAILED` are in code and here, missing in the spec §13 table.
- Spec 001 `completion/*` is hub-only so far: no prose in spec 19, no code anywhere (B1, B3).
- Spec 002: the controller profile of `tools/advertise`, `session/create` agent / app / ephemeral, `turn/start` appContext and `Proposal` are hub-only; §9.4 has the `tool/execute` fields and the owner profile only.
