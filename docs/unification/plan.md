# Unification plan: Mailr, Desktop, Slyyd, Haven

As of 2026-12-05. Phase A harmonises architecture (decisions, contracts), phase B harmonises code. Repos stay separate; one cloud session works across them, starting from this file.
Out of scope: Shot (joins later as a haven.v1 client), slyy-mo (follows ADR 0003 on its own track).

Handoffs: [Mailr](../handoffs/slyy_mailr.md) · [Haven](../handoffs/slyy_haven.md) · [Desktop](../handoffs/slyy_desktop.md) · [Slyyd](../handoffs/slyyd.md). Cross-repo review: [CRIE 2026-11-29](../CRIE/2026-11-29_unification.md).

## Target

```mermaid
flowchart LR
  M[Mailr<br/>Swift] -->|haven.v1| H[Haven<br/>havend, Rust]
  D[Desktop<br/>Electron] -->|haven.v1, opaque RACP| H
  H -->|RACP v1, WSS 443| G
  subgraph DART
    G[Slyyd<br/>Rust, mySlyy/slyyd] --> P[Pi-Host]
  end
  P --> LLM[(LLM)]
```

First end-to-end milestone: **one "Ask Haven" `assist/run` from Mailr answered via Haven → Slyyd → Pi-Host, with one `app_tools/call` round trip** (ADR 0008). Every item below is ordered towards it.

## Phase A: architecture (hub PRs, no product code)

| ID | Item | Closes | Repos touched | Gate for |
| --- | --- | --- | --- | --- |
| U-A1 | **Done:** `contracts/haven/v1/haven.schema.json` written from havend; `stream_id`, snake_case, `HAVEN_SOCKET`, no tools in v1 | C3 (design) | hub | B1 |
| U-A2 | **Done:** ADR 0008 accepted 2026-12-03: loops on Pi-Host, haven.v1.1 `assist/*` + `app_tools/call` (from Mailr's proposal); RACP side in spec 002 (B3) | C4, I-14 | hub | B1, B2, B3 |
| U-A3 | **Done:** ADR 0004 accepted: slyyd public, seeded from host-core with history, Pi-Host moves with it | U-C1, U-C3, U-C8 | hub | B3 |
| U-A4 | Haven ↔ Slyyd link: **Done:** ADR 0005 accepted 2026-11-30 (reuse gateway-mode pairing + `pdt1.` token in OS keystore, DPoP later, SPKI pin, signing-identifier identity) | P2, P5, P6, P7, P14 | hub | B4 |
| U-A5 | RACP one-shot streamed completion: **Done:** `specs/001` accepted, in `contracts/racp/v1` (`completion/stream`) | P4 | hub | B4 |
| U-A6 | **Done:** ADR 0006; `contracts/racp/v1` is the source (catalog, roles, errors added; `$defs` unchanged), TypeBox generated in B1 | U-C2 (amends ADR 0002) | hub | B1 |
| U-A7 | **Done:** `slyy-desktop-main` merged into `main` (desktop PR #7) | C5 | hub, desktop | B3 |

Order: phase A done. **B1 and B2 are done; B4's link half is done.** What is left for the first milestone:

1. **Phase A2 (hub, 2026-12-05):** ADR 0009 (Pi-Host provenance), 0010 (macOS only), 0011 (Slyyd is the perimeter), 0012 (Slyyd ≤ 1000 kB), specs/002 (session-scoped relayed tools), and the schema edits both imply. See [CRIE 2026-12-05](../CRIE/2026-12-05_chain1_readiness.md).
2. **B7 (haven, mailr):** re-vendor both schemas, bump `contracts/hub_ref`, regenerate. haven also deletes its Linux backends (ADR 0010). Mailr adds the `grants/request` call that B2 left out.
3. **B3** seed slyyd, then spec 002 + the `mailr` profile in Pi-Host.
4. **B4-assist** Haven's `assist/*` dispatch and RACP mapping.

Only then is the milestone reachable. B6 is not on its path.

## Phase B: code (one PR per repo per item)

| ID | Item | Repos | Needs |
| --- | --- | --- | --- |
| B0 | **Done / superseded:** Haven's CRIE items are all resolved (2026-12-04). Mailr's housekeeping remains: stale origin branches `feat/contact-messages` and `feat/b1-haven-v1-types` | haven, mailr | - |
| B1 | **Done:** hub generator `scripts/gen_contracts.py` (swift, rust-haven, typebox; `verify` for repo CI). Generators from hub schemas: haven.v1 → Rust (havend) + Swift HavenKit; RACP → Rust, TS, Swift. CI checks vendored hash against `compat/matrix.toml` | hub, haven, mailr, desktop | U-A1, U-A6 |
| B2 | **Mostly done** (Mailr 0.13.8, PR #8): generated `HavenV1.generated.swift`, `app` in `haven/initialize`, numeric error codes, asks for `haven.v1.1`, hub pin verified in CI. **Outstanding:** `HavenClient` sends only `haven/initialize`, `assist/run`, `assist/cancel`, `assist/confirm` - it never calls `grants/request`, so the agent grant is never asked for and the first run would be refused. Needs the `grants/request {agent: true}` call plus `pending` / `grants/decided` handling, as the contract already requires before `chat/stream` | mailr | B1, U-A2 |
| B3 | Seed `slyyd` from host-core (filter-repo): the five `gateway/` files with history, plus `apps/pi-host` and the packages it needs - **not** all of host-core (ADR 0011, 0012). Then spec 002 in `packages/racp` and the Pi-Host agent profile `mailr`. Desktop consumes slyyd as a git dependency | slyyd, desktop | U-A3, U-A7, U-A2, specs/002 |
| B4 | **Link half done** (PR #8, `aca5367`): RACP client over WSS, pairing, SPKI pins, reconnect, `chat/stream` forwarding. **Left (B4-assist):** `assist/run|cancel|confirm` dispatch in `havend/src/server.rs` and the RACP mapping of specs/002; `completion/stream` (P4) in the DART is separate and not on the milestone's path | haven, slyyd | U-A4, U-A5, U-A2, B3 |
| B5 | Shared CI: reusable macOS sign + notarize, release publish, size gate (from `slyy-analytics` + Haven `size-check.sh`) | hub, haven, mailr, desktop | - |
| B6 | Desktop gateway build through Haven (opaque pass-through) | desktop, haven | B4 |
| B7 | Re-vendor both schemas, bump `contracts/hub_ref`, regenerate; haven also deletes its Linux backends and moves its build gates onto the macOS job (ADR 0010) | haven, mailr | phase A2 |

B0 and B5 can start at once, in parallel with phase A.

## Rules for the unified session

- Hub first: a cross-repo change is a hub PR (ADR / contract) before any program PR (ADR 0001, 0002).
- One PR per repo per item; link the U- / B- ID in the PR title.
- Repo-level CRIE results go to `<repo>/docs/CRIE/`; cross-repo results to `docs/CRIE/` here.
- Update the handoff file of a repo when its row in this plan changes state; delete the handoffs once phase B is done.
