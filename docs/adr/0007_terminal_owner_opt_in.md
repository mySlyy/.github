# 0007 Slyyd terminals: owner only by default, per-device opt-in

Status: accepted, amended by 0009 (no Haven tray: the grant / revoke UI stays in Slyy Desktop) and 0012 (the scope store is `slyyd`'s) · Date: 2026-11-30 · Closes: U-C9

## Context

- RACP gives `terminal/open|input|resize|close` the minimum role `controller` (`contracts/racp/v1`, copied from slyy-desktop `racp.ts`). `workspace/toolShell` needs `owner`.
- Haven and phones pair as controller + approver (ADR 0005). A role check alone would let every paired device open a shell in the user's DART, which holds the provider credential, repos and mail data.
- slyy-desktop already gates it: a terminal opens only for the SSH-paired owner or a principal with the explicit `terminal` scope; Gateway principals get the scope from policy (security spec §4.1 "policy", §7, gate 20).

## Decision

- Slyyd uses the desktop rule. `terminal/*` succeeds only for an `owner` device or a device holding the `terminal` scope. The default for non-owner devices is no scope.
- Only the owner grants or revokes the scope, per device. Pairing never grants it, and neither does a role change.
- Grant, revoke and every `terminal/open` are logged with the device ID (AUD VM, with P10).
- `connection/initialize` reports `capabilities.terminal = false` to devices without the scope, so clients hide the terminal UI.
- A denied call returns `FORBIDDEN`. The working directory stays inside the session root, with the desktop limits (2 open terminals per session, bounded replay ring).
- No wire change. Roles in the schema stay as they are; the scope is server policy.

## Consequences

- Haven, Mailr and phone users get no terminal until the owner opts the device in: one extra step, by design.
- Slyyd (B3) needs a per-device scope store, owner-only grant / revoke (UI in desktop, later Haven tray) and the audit events.
- A stolen non-owner `pdt1.` token no longer reaches a shell. An opted-in device that gets compromised still does; device revoke (close code 4401) and the scope revoke are the fix.
- If the scope later becomes a RACP operation (grant / revoke over the wire), it is added to `contracts/racp/v1` with role `owner`.

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
