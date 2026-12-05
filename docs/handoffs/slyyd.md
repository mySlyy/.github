# Handoff: Slyyd (DART gateway)

As of 2026-12-05. Repo [mySlyy/slyyd](https://github.com/mySlyy/slyyd): created 2026-11-29, **public** (since 2026-11-29), empty. ADR 0004 accepted, amended by ADR 0009.

Functional spec (draft 2026-12-05, from what Haven and Mailr send): [`../slyyd/spec.md`](../slyyd/spec.md). Decided 2026-12-05: the DART runs only `slyyd` and upstream pi (unmodified, swappable); host-core is part of `slyyd`; `slyyd` ≤ 1 MB. host-core is 13.2 MB today and the RACP server is TypeScript in slyy-desktop, so the seed is slimmed and the server ported (ADR 0009, closes U-C10). First chain: Mailr → Haven → `slyyd` → pi.

## State

- No code in the repo yet. The gateway exists only as host-core gateway mode on slyy-desktop `slyy-desktop-main` (`3f767cc`), plus `apps/pi-host` as the agent runtime.
- Planned modes of one binary: user (DART), steward, org, audit (`architecture/overview.md`).
- Talks RACP v1 (server) to Haven; drives pi via `--mode rpc` and serves it loopback MCP + a model gateway; calls model providers; mTLS to steward/org VMs (later); one-way audit to AUD.

## Conflicts this repo raises

| ID | Conflict | Proposal |
| --- | --- | --- |
| U-C1 | Visibility | Decided: public (ADR 0004) |
| U-C2 | RACP authoring: ADR 0002 makes the TypeBox in slyy-desktop the producer; the server moves to Slyyd | Decided: authored in the hub (ADR 0006); Slyyd generates Rust types from it |
| U-C9 | Terminals for non-owner devices (Haven, phones pair as controller) | Decided: owner only; per-device `terminal` scope granted by owner, logged (ADR 0007) |
| U-C3 | Desktop ADR 0004 "no gateway in MVP" and 0011 "no network port" | Superseded for Slyyd by ADR 0004 (hub) + P5 |

## First steps (spec build order 1–4)

1. Seed `slyyd` from host-core with history (`git filter-repo`), then slim it under the 1 MB gate (no tokio, rustls / ring, bundled SQLite, serde_json; desktop-only modules out). Port the RACP server from slyy-desktop's TypeScript; drive upstream pi only through its public interfaces.
2. Decide the split: desktop-local concerns (window state, keyboard, computer use, data relocation) stay in slyy-desktop; gateway, RACP server, sessions, audit, schedules, secrets, egress proxy go to Slyyd. Shared crates via git dependency, not a third copy.
3. One DART image = `slyyd` + upstream pi (pinned version, unmodified). No Slyy code inside pi.
4. CI: vendored RACP schema checked by hash against `compat/matrix.toml`.
5. Spec 19 (RACP prose) moves here from slyy-desktop with the seed.
6. Build what hub decisions add: `completion/stream|cancel` handler in `slyyd`'s model gateway with idempotency, 4 streams per device, metering per `app` (specs/001); SPKI current + next key, key-keeping renewal, rotation notice (ADR 0005); per-device `terminal` scope (ADR 0007); spec 002 session-scoped relayed tools for controller devices and the agent profile `mailr` (slyyd config) with a propose MCP tool (ADR 0008, 0009).
