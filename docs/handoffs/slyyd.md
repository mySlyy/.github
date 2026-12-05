# Handoff: Slyyd (DART gateway)

As of 2026-11-29. Repo [mySlyy/slyyd](https://github.com/mySlyy/slyyd): created 2026-11-29, **public** (since 2026-11-29), empty. ADR 0004 accepted.

Functional spec (draft 2026-12-05, from what Haven and Mailr send): [`../slyyd/spec.md`](../slyyd/spec.md). Finding: the RACP server, pairing and device registry are TypeScript (`packages/racp`, `agent-host`, `apps/pi-host`); host-core `--gateway` is only the TLS front door. Seeding from `crates/host-core` alone misses them, and host-core (13.2 MB) is far over the 1 MB cap on the `slyyd` binary decided 2026-12-05 (open decision U-C10).

## State

- No code in the repo yet. The gateway exists only as host-core gateway mode on slyy-desktop `slyy-desktop-main` (`3f767cc`), plus `apps/pi-host` as the agent runtime.
- Planned modes of one binary: user (DART), steward, org, audit (`architecture/overview.md`).
- Talks RACP v1 (server) to Haven; internal RPC to Pi-Host; mTLS to steward/org VMs; one-way audit to AUD.

## Conflicts this repo raises

| ID | Conflict | Proposal |
| --- | --- | --- |
| U-C1 | Visibility | Decided: public (ADR 0004) |
| U-C2 | RACP authoring: ADR 0002 makes the TypeBox in slyy-desktop the producer; the server moves to Slyyd | Decided: authored in the hub (ADR 0006); Slyyd generates Rust types from it |
| U-C9 | Terminals for non-owner devices (Haven, phones pair as controller) | Decided: owner only; per-device `terminal` scope granted by owner, logged (ADR 0007) |
| U-C3 | Desktop ADR 0004 "no gateway in MVP" and 0011 "no network port" | Superseded for Slyyd by ADR 0004 (hub) + P5 |

## First steps (after U-A3 is merged)

1. Pending U-C10: new small `slyyd` binary (≤ 1 MB, built like Haven); import Pi-Host, its RACP server (`packages/racp`, `agent-host`, `apps/pi-host`) and host-core with history (`git filter-repo`), not a copy, so blame survives.
2. Decide the split: desktop-local concerns (window state, keyboard, computer use, data relocation) stay in slyy-desktop; gateway, RACP server, sessions, audit, schedules, secrets, egress proxy go to Slyyd. Shared crates via git dependency, not a third copy.
3. Pi-Host moves with Slyyd (ADR 0004): one DART image; the desktop consumes it as a dependency.
4. CI: vendored RACP schema checked by hash against `compat/matrix.toml`.
5. Spec 19 (RACP prose) moves here from slyy-desktop with the seed.
6. Build what hub decisions add: `completion/stream|cancel` handler in Pi-Host with idempotency, 4 streams per device, metering per `app` (specs/001); SPKI current + next key, key-keeping renewal, rotation notice (ADR 0005); per-device `terminal` scope (ADR 0007); spec 002 session-scoped relayed tools for controller devices and the Pi-Host agent profile `mailr` with a propose tool (ADR 0008).
