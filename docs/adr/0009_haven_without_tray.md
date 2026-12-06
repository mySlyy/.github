# 0009 Haven ships without a tray app; macOS gets havend alone

Status: accepted · Date: 2026-12-05 · Closes: P22 · Source: slyy-haven PR #11, #12, `docs/install_macos.md`, `docs/spec.md` decision log

## Context

- P22 asked how to build the Haven tray app and what it covers. slyy-haven built one (AppKit menu bar, `SlyyHaven.app`): consent alerts, revoke, doctor, launch agent via `SMAppService`.
- Measured on macOS (2026-12-05): the tray used ~8.6 MB RAM (havend: ~1.5 MB idle) and ~148 KB of the 625 KB install, and polled havend through two CLI processes every 3 s, each costing a code-signature check in the daemon.
- Apps talk to havend directly (spec 003); the tray was never in that path. It was only the consent and management UI.

## Decision

1. No tray app on any platform (the Win32 tray is dropped with it). Haven is the `havend` binary: daemon and `haven` CLI.
2. macOS ships one file, `havend`, signed with the Slyy Developer ID (identifier `ai.slyy.havend`, hardened runtime, app group `<TeamID>.ai.slyy`) and notarized. `havend install` makes it a per-user launch agent; launchd owns the socket in the app-group container (socket activation).
3. Consent, revoke, pairing and status go through the CLI (`haven grants approve|deny|revoke`, `haven pair`, `haven doctor`). Only `ai.slyy.havend` counts as "Haven itself" (decide, revoke, config, pair).
4. Apps keep their contract: a pending `grants/request` waits until the user decides (spec 003 G2, no timeout).

## Consequences

- Consent has no window: users must run `haven grants approve <id>`; havend logs `consent needed: …; request rN`. A consent UI can come back as part of an app that is always present (e.g. Slyy Desktop with its own Haven identifier) through a new ADR.
- ADR 0007's "later Haven tray" for terminal scope grants no longer applies: owner-only grant / revoke UI stays in Slyy Desktop.
- P15 (which app installs Haven first) is unchanged but now means "which app ships `havend`".
- Install size on macOS: `havend` alone (~0.47 MB signed). Memory targets: < 2 MB idle and in use (Haven spec).

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
