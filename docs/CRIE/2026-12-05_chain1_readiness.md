# CRIE 2026-12-05: chain #1 readiness (Mailr → Haven → `slyyd` → `pi`)

**Revised on merge (2026-12-05):** this review first resolved X-C2 / X-C3 by keeping the RACP
server in Pi-Host and Slyyd a stateless perimeter. That contradicted U-C10, decided the same morning
(`slyyd/spec.md`): the DART runs `slyyd` and upstream `pi` only. U-C10 stands; ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md) records it,
ADR [0013](../adr/0013_slyyd_size_budget.md) keeps the 1000 kB budget with OS SQLite / TLS via `dlopen`. The evidence below is
unchanged; the affected actions are marked *(revised)*.

Scope: everything on the first end-to-end milestone (ADR [0008](../adr/0008_app_assist_on_pi_host.md)), read from the three local clones
(hub, slyy-haven, slyy-mailr) and from `mySlyy/slyy-desktop` and `earendil-works/pi` over the API.
Trigger: planning the chain, plus two instructions - ship macOS only, and keep Slyyd under
1000 kB. Repo-level findings stay in each repo; only cross-repo ones are here.

**Headline: the chain is further along than the docs said, and the docs were misleading in ways
that change engineering decisions.** Two of four links are done. What was recorded as the blocking
conflict (C3) no longer exists; what was not recorded at all (Pi-Host's provenance, Slyyd's actual
role, Mailr's missing grant call) matters more.

## Conflicts

| ID | Conflict | Evidence | Action |
| --- | --- | --- | --- |
| X-C1 | Docs imply Pi-Host descends from `earendil-works/pi` | `components.md:23` "Retrofit of earendil-works/pi … Shares Pi lineage with Pi-Host"; `glossary.md:9` calls Pi-Host both "Pi agent runtime" and "pi sidecar". Reality: `pi` (MIT) has no `pi-host`, `racp`, `agent-host`, `agent-runtime`, `host-runtime` and zero occurrences of "racp"; `vastsa/PI-Desktop` (LGPL-3.0) has them verbatim; `pi` is pinned at `1.5.2` with `pnpm patch` diffs and launched by `AgentSidecar`; oldest commit on `apps/pi-host` is `cb8898a8` (2026-09-18), incremental | **ADR [0010](../adr/0010_lineage_and_licences.md).** Matters because upstream code is kept pristine while own code is simply edited - the wrong reading changes how the chain gets built |
| X-C2 | Docs call Slyyd the RACP v1 server and give it the DART's state | `components.md:9` "RACP v1 server"; `overview.md:64` gives it "SQLite, user space graph, source credentials, pending approvals, audit log" and four modes in one binary. Reality: `gateway/mod.rs` - "pi-host stays the only credential authority; the gateway never stores tokens and never opens SQLite"; the server is `packages/racp/src/server.ts`, 51 ops, mounted at `apps/pi-host/src/app.ts:261` | *(revised)* **ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)**: the docs were right about the target. `slyyd` becomes the RACP server (Rust port of `packages/racp`, the TS code as reference); the evidence describes today's slyy-desktop, not the DART |
| X-C3 | A 1000 kB Slyyd is incompatible with the stated Slyyd | `rusqlite` bundled alone exceeds the budget; host-core's release binary is 12.8 MB stripped with fat LTO (`Cargo.toml` `[profile.release]`), and `--gateway` is a flag on it | *(revised)* **ADR [0013](../adr/0013_slyyd_size_budget.md)**: no bundled SQLite or Rust TLS; the OS's `libsqlite3` / `libssl` via `dlopen` (~70 KB of glue, `slyyd/spec.md` Size budget ~850 KB) |
| X-C4 | C3 ("haven.v1 wire mismatch Mailr ↔ havend") is stale and was still listed as blocking | Mailr 0.13.8 generates `HavenV1.generated.swift` from the hub schema, pins the hub commit in `contracts/hub_ref` (`ca79167`) and verifies it in CI; havend generates `proto.rs` from the same pin. The env-var half is gone too: Mailr reads `HAVEN_SOCKET` | Closed in `decisions_open.md`. What remains is missing **behaviour** (`assist/*`), not a mismatch |
| X-C5 | [`compat/matrix.toml`](../../compat/matrix.toml) and `components.md` understate two repos | Matrix said mailr `0.11.9` with a "hand-written HavenClient" (actually 0.13.8, generated) and haven's RACP client "phase 3, not built" (shipped in PR #8 / `aca5367`: WSS link, pairing, SPKI pins, reconnect) | Rows corrected |
| X-C6 | slyy-haven `docs/spec.md` contradicts its own README | Its requirement table still marks L1-L3, M1-M2 as "Phase 3"; `git log` and `README.md` show phase 3 merged | Fix in B7; README is authoritative |
| X-C7 | Mailr never asks for the grant its own runs need | `grants/request` appears in `HavenV1.generated.swift` only; no call site in `HavenClient.swift` or anywhere else. ADR [0008](../adr/0008_app_assist_on_pi_host.md) §3 requires the `agent` grant, and the contract expects the app to call `grants/request` and wait for `grants/decided` on `pending`. The first real run would be refused | B2 was recorded as nearly done; it is not. Added to B7 |
| X-C8 | Two instructions collided over the same 269 lines | Linux is to be deleted from Haven (`tls/linux.rs`, OpenSSL via `dlopen`), yet Slyyd runs Linux in the DART and now needs server-side OS TLS | Decided deliberately: delete in Haven (ADR [0011](../adr/0011_macos_only_v1.md)), rewrite in Slyyd (ADR [0013](../adr/0013_slyyd_size_budget.md)). The duplicated effort is accepted, not overlooked |
| X-C9 | Platform scope was asserted in the contract, not only in prose | `haven.schema.json` `x-transport.socket` named a Linux path and a planned Windows pipe; P17/P18 were open | **ADR [0011](../adr/0011_macos_only_v1.md)**: removed from the schema; P17/P18 closed as not pursued |

## Redundancies

| Item | Where | Action |
| --- | --- | --- |
| Hand-rolled HTTP/WS/JSON about to become a fourth copy | `haven-core` (`http.rs` 281, `ws.rs` 385, `crypto.rs` 253, `json.rs` 517; zero deps, each already fuzzed) vs a Slyyd that must drop `tokio`/`rustls` to fit 1000 kB | **Reverses the 2026-11-29 decision.** That review kept the copies apart because "budgets differ, no shared runtime crate"; with Slyyd at 1000 kB the budgets match, so Slyyd takes `haven-core` as a pinned git dependency (ADR [0013](../adr/0013_slyyd_size_budget.md)). Server-side needs only frame unmasking and the accept key - SHA-1 + base64 are already there |
| `tools/advertise` nearly duplicated | A new `session/advertiseTools` would have copied the params, result, capability and server request to express one authorisation difference | [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md) keeps one method with a role-dependent profile. Since roles are additive and owner implies controller, widening `role` from `owner` to `controller` grants the new case **without** removing the existing one |
| Perimeter code about to be rewritten wholesale | `handshake.rs`, `config.rs` and `throttle.rs` are already runtime-free pure functions with their own tests | Only `mod.rs` and `relay.rs` get rewritten (ADR [0013](../adr/0013_slyyd_size_budget.md) §7). The existing tests become the acceptance criteria rather than being rewritten too |
| Generated inline context type | The generator reuses `CompletionStreamParamsContext` for [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md)'s identical inline `context`, so `ToolsAdvertiseParams.init` names a Completion type | Left as is: it is the generator deduplicating correctly, and [specs/001](../../specs/001_racp_one_shot_completion.md) set the inline precedent. Introduce a shared `MutationContext` def when a third mutation params type needs one, as one deliberate rename - not now |

## Integration efficiencies

- **Both schema edits ride one hub PR**, so each consumer re-vendors and bumps `contracts/hub_ref`
  **once** instead of twice. The haven.v1 edit is `x-transport` metadata, so its regenerated
  output should be byte-identical - only the hash pin moves. [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md) adds `$defs`, so that
  output really changes. Verified locally: all six generator runs (2 contracts × 3 languages) are
  deterministic and the new types appear in Swift and Rust.
- *(revised)* **Spec 002 lands in `slyyd` (Rust), not in slyy-desktop's `packages/racp`**, so it is
  never rebased against PI-Desktop and never migrated twice (ADR [0010](../adr/0010_lineage_and_licences.md), [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)).
- **Measure before rewriting Slyyd.** Extracting the gateway as-is and recording the size tells us
  how much of the no-tokio rewrite the budget actually forces. The 2.5-4 MB figure in ADR [0013](../adr/0013_slyyd_size_budget.md) is
  an estimate from the dependency set; no Rust toolchain was available on the planning machine.
- Mailr needs **no client change** for the contract edit, only a pin bump - its generated client
  already speaks haven.v1.1.
- ADR [0011](../adr/0011_macos_only_v1.md) collapses Haven's peer identity to one model (the macOS signing identifier), which
  dissolves Haven CRIE C1/C2 rather than fixing them twice.

## Efficiencies and risks recorded

- `security.md` gains a row: Slyyd's server-side TLS is new hand-written configuration on the
  DART's only public edge. Rated medium until it has a fuzz target and an integration test.
- The Haven↔Slyyd MITM rating stays "low, medium for a stolen token until DPoP" - correct as
  written, and resting on the SPKI pin alone, since Haven holds a bearer token and no device
  keypair (ADR [0005](../adr/0005_haven_slyyd_link.md) defers DPoP).
- Signing secrets for Haven and the apps remain the top security item: without them the app↔Haven
  socket has no peer verification, and it is the hop every assistant request crosses.
- New open decision **P23**: ADR [0011](../adr/0011_macos_only_v1.md) deliberately did not decide the Electron Desktop's platform
  matrix, which PI-Desktop builds for three platforms.

## Code savings

| Change | Effect |
| --- | --- |
| Delete Haven's Linux backends (ADR [0011](../adr/0011_macos_only_v1.md)) | ~500 lines removed: `tls/linux.rs` 269, the libsecret keystore half ~200, `paths.rs`/`peer.rs` branches ~30, plus `packaging/linux/` and two test gates. `havend` drops further below its 512 KB gate (459,720 B before) |
| Slyyd shares `haven-core` instead of hand-rolling (ADR [0013](../adr/0013_slyyd_size_budget.md)) | ~1,400 lines of parser code not written a fourth time, and no fourth fuzz surface |
| Keep `handshake.rs` and its tests through the rewrite | ~680 lines of vetted perimeter logic and tests retained |
| One method for relayed tools instead of two ([specs/002](../../specs/002_racp_session_scoped_relayed_tools.md)) | One code path in `slyyd`, one catalog merge, one fuzz surface |
| *(revised)* Slyyd seeded from host-core with history, desktop-only modules left behind (ADR [0013](../adr/0013_slyyd_size_budget.md) §2) | Secrets, audit, usage and gateway code reused, not rewritten; desktop modules stay in slyy-desktop |

## References

ADRs [0010](../adr/0010_lineage_and_licences.md), [0011](../adr/0011_macos_only_v1.md),
[0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](../adr/0013_slyyd_size_budget.md);
[specs/002](../../specs/002_racp_session_scoped_relayed_tools.md);
briefs in [`docs/handoffs/`](../handoffs/); previous review
[CRIE 2026-11-29](2026-11-29_unification.md).
