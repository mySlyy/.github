# 0012 The DART runs `slyyd` and upstream `pi`; the RACP server moves into `slyyd`

Status: accepted · Date: 2026-12-05 · Closes: [U-C10](../decisions_open.md) · Amends: [0004](0004_slyyd_own_repo.md) · Source: decision 2026-12-05 (`slyyd/spec.md` "Decisions this spec builds on"), hub PR #11; replaces the draft "Slyyd is the perimeter; the RACP server stays in Pi-Host" from PR #14

## Context

- ADR [0004](0004_slyyd_own_repo.md) and the architecture docs describe a DART with Slyyd (gateway), Pi-Host (Node: RACP server, sessions, approvals, model calls), workspace runners and a 13.2 MB host-core.
- In slyy-desktop today the gateway is a perimeter: `crates/host-core/src/gateway/` (~1,100 lines) terminates TLS, vets the upgrade and relays frames to `apps/pi-host`, whose `packages/racp` (51 operations, TypeScript) is the RACP server and credential authority.
- Decided 2026-12-05 (U-C10): the DART runs exactly two things, `slyyd` and upstream `pi`. Keeping a Node RACP server and a patched agent runtime in the DART would make three moving parts, two languages holding secrets, and a permanent rebase against PI-Desktop (ADR [0010](0010_lineage_and_licences.md)).
- The counter-argument recorded in PR #14: a stateful Rust binary cannot meet 1000 kB because bundled SQLite alone exceeds it. `slyyd/spec.md` answers it: the OS's `libsqlite3` and `libssl` via `dlopen` (~30 KB and ~40 KB of glue), ~850 KB planned in total (ADR [0013](0013_slyyd_size_budget.md)).

## Decision

1. **The DART runs `slyyd` and `pi`, nothing else.** No Node RACP server, no workspace runners, no Slyy code inside `pi`.
2. **`slyyd` is the RACP v1 server and the DART's only credential authority**: front door (TLS, upgrade checks, throttle), devices and pairing, sessions and events, policy and approvals, secrets, metering, audit, the model gateway and the MCP tool server on loopback (`slyyd/spec.md` Architecture).
3. **`pi` is upstream `earendil-works/pi`, pinned, unmodified, swappable** (ADR [0010](0010_lineage_and_licences.md) §2). `slyyd` drives it only through `--mode rpc`, `mcp.json` and `models.json`. `pi` holds no secrets and reaches the network only through `slyyd`.
4. **Amends ADR [0004](0004_slyyd_own_repo.md):** `slyyd` is seeded from `crates/host-core` with history and slimmed to the 1000 kB cap (ADR [0013](0013_slyyd_size_budget.md)); Pi-Host does **not** move with it. The TypeScript RACP server (`packages/racp`, `agent-host`, `apps/pi-host`) is ported to Rust; its code and tests are the behavioural reference. "Pi-Host" on the DART means upstream `pi` only.
5. **The DART's durable state is `slyyd`'s** (devices, approvals, usage, audit, idempotency; `libsqlite3`), except agent sessions, which are `pi`'s session files in the session directory.
6. Steward, org and audit modes are out of scope for v1 and not assumed to be this binary (`slyyd/spec.md` non-goals).

## Consequences

- Chain #1's server work ([specs/001](../../specs/001_racp_one_shot_completion.md), [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md), the `mailr` profile) is Rust in `slyyd`, not TypeScript in Pi-Host.
- RACP semantics get a second implementation (Rust next to the TypeScript reference in slyy-desktop). The hub schema (ADR [0006](0006_racp_authored_in_hub.md)) and spec 19, moving to slyyd with the seed, keep both honest; the reference tests are ported with the code.
- ADR [0007](0007_terminal_owner_opt_in.md) is enforced by `slyyd`, which holds the device records.
- ADR [0005](0005_haven_slyyd_link.md) unchanged: the endpoint is `slyyd`'s listener, pairing and SPKI pins as before.
- Docs that still place Pi-Host, workspace runners or a Node RACP server in the DART are wrong and get fixed when touched (architecture overview, system map).
