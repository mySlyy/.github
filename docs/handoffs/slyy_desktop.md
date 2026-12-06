# Brief: Slyy Desktop (where the chain's server code lives today)

Agent brief. As of 2026-12-05. Repo [mySlyy/slyy-desktop](https://github.com/mySlyy/slyy-desktop),
Electron + React + Rust, version 0.23.0-beta.2, LGPL-3.0-or-later. The hub wins on anything
cross-repo (ADR [0001](../adr/0001_architecture_home.md)).

## Provenance - read this before touching anything (ADR [0010](../adr/0010_lineage_and_licences.md))

| Layer | What it is |
| --- | --- |
| `vastsa/PI-Desktop` (LGPL-3.0) | The fork parent. This repo is its rebrand. "Upstream" always means **this** |
| `@earendil-works/pi-{agent-core,ai,coding-agent}` (MIT) | The `pi` **sidecar**: pinned at `1.5.2`, patched in `patches/`, launched as a child process over stdio NDJSON by `AgentSidecar`. A dependency, never vendored source |
| `apps/pi-host`, `packages/{racp,agent-host,agent-runtime,host-runtime,shared}` | **Own code.** None of it exists upstream in `pi`. Edit it directly |

So: Pi-Host is not a fork or drop-in of `pi`. Only slyy-terminal and slyy-go are retrofits of `pi`.
`packages/agent-runtime/src/pi-upstream-1.5-contract.test.ts` guards the sidecar boundary.

**Upstream sync has a cost and an end date.** PI-Desktop is merged (0.24 done, weekly after v1),
so every RACP change made here is merge surface. On the DART the RACP server is ported to Rust in
`mySlyy/slyyd` and runs upstream `pi` (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)); `packages/racp` and `apps/pi-host` stay here as
the local-only desktop's host and as the port's reference. Chain #1's server work ([specs/002](../../specs/002_racp_session_scoped_relayed_tools.md)) is
therefore **not** done here.

## The reference code for `slyyd`'s port, as it stands

| Piece | Path | Note |
| --- | --- | --- |
| RACP server | `packages/racp/src/server.ts`, 51 ops in `operations.ts` | Mounted at `apps/pi-host/src/app.ts:261`. Already issues server→client requests as `srv_N` (`server.ts:105`) - the machinery `tool/execute` needs |
| Relayed tools | `operations.ts:336` | `tools/advertise` is the stub `unavailable("tool relay")`. [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md) is implemented in `slyyd`, not here. Note `rpc/remote_tools.rs` is **unrelated** - that is remote *workspaces* |
| Front door | `crates/host-core/src/gateway/` | Seeds `slyyd` with history (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](../adr/0013_slyyd_size_budget.md)). ~1,100 lines |
| host-core | `crates/host-core` | ~125,800 lines Rust; owns `pi.sqlite`, audit, limits, schedules, secrets. Release binary **12.8 MB** stripped with fat LTO - seeds `slyyd` with history, slimmed to ≤ 1000 kB (ADR [0013](../adr/0013_slyyd_size_budget.md)) |
| Agent host ports | `packages/agent-host/src/ports.ts` | `TurnStartRequest` carries no tool list; relayed tools have to reach the runtime some other way. Scout before designing |

## Open here

1. Agree the host-core split with Slyyd: gateway leaves; window state, keyboard, computer use and
   data relocation stay. Shared code becomes a git dependency, never a copy.
2. Supersede desktop ADR [0004](../adr/0004_slyyd_own_repo.md) / 0011 ("no gateway in MVP", "no network port") for the gateway
   build - P5 is decided by hub ADR [0005](../adr/0005_haven_slyyd_link.md). Pairing QR gains `spki` + `spki_next`
   (`packages/shared/src/mobile-pairing.ts`).
3. B1 leftovers: `racp.ts` TypeBox generated from the hub schema (ADR [0006](../adr/0006_racp_authored_in_hub.md)), plus a desktop ADR
   superseding frozen decision 28 for RACP.
4. Delete the merged branch `slyy-desktop-main` (C5 closed by PR #7).
5. **P23, newly open:** ADR [0011](../adr/0011_macos_only_v1.md) made Haven and Mailr macOS-only but deliberately did **not**
   decide this app's platform matrix, which PI-Desktop builds for three. Decide before release.

## Design reading (from the PI-Desktop design page)

| Adopt | Adapt | Avoid |
| --- | --- | --- |
| Rust core as sole owner of state, limits, audit | Plugin permissions: add data classification + the user's own identity per connector | Whole-desktop computer-use grants (0344) |
| Approvals that never expire; per-tool session grants | Context compaction tuned for long docs / ERP results | Building features before the need is proven (~35 reversals) |
| Bounded retries, admission limits | Model catalog: admin-approved list instead of models.dev | Trusted extensions outside the sandbox |
| Built-ins as plugins; one activation scope | RACP reused for the company platform | Relaxed trust for user-typed local addresses in managed installs |
| ADR discipline, architecture budgets (0235) | Settings: one destination per subject, admin-locked values | |

Remote control today: Agent Host boundary (0205), RACP over WS (0285), headless pi-host over SSH
(0292, 0326), version realignment (0327). 394 ADRs in `docs/adr/`; RACP prose is
`docs/spec/03-runtime/19-remote-agent-control-protocol.md` (§9.4 is relayed tool execution) and it
moves to slyyd with the seed.

## Sources

- Desktop analysis session: https://claude.ai/code/cshk_01QvF39B5qKzcX1uHUaoXZGuW46jp1Wd1X26tQnRgky3d1
- Design & Architecture Decisions page: https://claude.ai/artifact/3yCrurTVobMu4hetE6APAB
- Desktop wireframes canvas: https://claude.ai/artifact/7yfV67qxuqKTVbsANcKoum
