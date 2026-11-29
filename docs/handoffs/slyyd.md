# Handoff: Slyyd (DART gateway)

As of 2026-11-29. Repo [mySlyy/slyyd](https://github.com/mySlyy/slyyd): created 2026-11-29, **private, empty** (no commits, no default branch).

## State

- No code in the repo yet. The gateway exists only as host-core gateway mode on slyy-desktop `slyy-desktop-main` (`3f767cc`), plus `apps/pi-host` as the agent runtime.
- Planned modes of one binary: user (DART), steward, org, audit (`architecture/overview.md`).
- Talks RACP v1 (server) to Haven; internal RPC to Pi-Host; mTLS to steward/org VMs; one-way audit to AUD.

## Conflicts this repo raises

| ID | Conflict | Proposal |
| --- | --- | --- |
| U-C1 | Visibility: repo is private; `components.md` lists Slyyd as public (inside public slyy-desktop) and ADR 0001 keeps the hub public | Decide in ADR 0004. Code copied from public slyy-desktop is already public |
| U-C2 | RACP authoring: ADR 0002 makes the TypeBox in slyy-desktop the producer; the server moves to Slyyd | Author RACP JSON Schema in the hub (like haven.v1); generate TS, Rust, Swift from it |
| U-C3 | Desktop ADR 0004 "no gateway in MVP" and 0011 "no network port" | Superseded for Slyyd by ADR 0004 (hub) + P5 |

## First steps (after U-A3 is merged)

1. Seed `slyyd` from host-core with history (`git filter-repo` on `crates/host-core` + needed `packages/shared` parts), not a copy, so blame survives.
2. Decide the split: desktop-local concerns (window state, keyboard, computer use, data relocation) stay in slyy-desktop; gateway, RACP server, sessions, audit, schedules, secrets, egress proxy go to Slyyd. Shared crates via git dependency, not a third copy.
3. Pi-Host: stays in slyy-desktop for now, or moves with Slyyd (one DART image). Decide in ADR 0004.
4. CI: vendored RACP schema checked by hash against `compat/matrix.toml`.
