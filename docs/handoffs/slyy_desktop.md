# Handoff: Slyy Desktop

As of 2026-11-29. Repo [mySlyy/slyy-desktop](https://github.com/mySlyy/slyy-desktop), Electron + React + Rust (rebrand of upstream vastsa/PI-Desktop).

## State

| Item | Value |
| --- | --- |
| `main` | `93f60164f` (2026-11-19), version 0.23.0-beta.2 |
| `slyy-desktop-main` | 4 ahead of `main` (`527bbfb`, 2026-11-26): gateway mode for host-core (`3f767cc`), RACP phone pairing with role ceiling (`b7fa3bb`), hosted macOS CI, a known-failing test mark. 30 files, +2,485 lines |
| Local worktrees | `click-dummy-macos`, `keychain-mac-signing` (no commits since 28.11) |
| host-core | `crates/host-core` (package `pi-desktop-host-core`), ~125,800 lines Rust, sole owner of `pi.sqlite`, audit, limits, schedules, secrets, encrypted settings sync |
| pi-host | `apps/pi-host` (Node): headless agent runtime, RACP server over WebSocket |
| ADRs | 394 in `docs/adr/` |

## Design reading (from the "PI-Desktop: Design & Architecture Decisions" page)

| Adopt | Adapt | Avoid |
| --- | --- | --- |
| Rust core as sole owner of state, limits, audit | Plugin permissions: add data classification + user's own identity per connector | Whole-desktop computer-use grants (0344) |
| Approvals that never expire; per-tool session grants | Context compaction tuned for long docs / ERP results | Building features before the need is proven (~35 reversals) |
| Bounded retries, admission limits | Model catalog: admin-approved list instead of models.dev | Trusted extensions outside the sandbox |
| Built-ins as plugins; one activation scope | RACP reused for the company platform | Relaxed trust for user-typed local addresses in managed installs |
| ADR discipline, architecture budgets (0235), upstream adoption reviews | Settings: one destination per subject, admin-locked values | |

Remote control today: Agent Host boundary (0205), RACP over WS (0285), headless pi-host installed over SSH (0292, 0326), version realignment (0327). The Rust core opens no network port (0004 "no gateway in MVP", 0011); gateway mode on `slyy-desktop-main` is the first step away from that (P5).

## Touch points with the other repos

| Topic | State |
| --- | --- |
| Slyyd | Gateway mode lives here today; moves to `mySlyy/slyyd` (ADR 0004) |
| RACP | Source is the hub schema (ADR 0006); `racp.ts` TypeBox to be generated from it in B1, plus a desktop ADR superseding frozen decision 28 for RACP. `main` fixture = hub `$defs` |
| Haven | Gateway desktop build reaches the DART through Haven, opaque pass-through (ADR 0003); not built |
| Two branches | C5 closed: `slyy-desktop-main` merged into `main` (PR #7) |

## Open, for the unified session

1. ~~Decide C5~~ done (PR #7); delete branch `slyy-desktop-main`.
2. Agree the host-core split with Slyyd (U-A3): what stays desktop-local, what becomes Slyyd.
3. Supersede desktop ADR 0004 / 0011 for the gateway build (P5 decided, hub ADR 0005). Pairing QR gains `spki` + `spki_next` (`packages/shared/src/mobile-pairing.ts`).

## Sources

- Desktop analysis session: https://claude.ai/code/cshk_01QvF39B5qKzcX1uHUaoXZGuW46jp1Wd1X26tQnRgky3d1
- Design & Architecture Decisions page: https://claude.ai/artifact/3yCrurTVobMu4hetE6APAB
- Desktop wireframes canvas: https://claude.ai/artifact/7yfV67qxuqKTVbsANcKoum
