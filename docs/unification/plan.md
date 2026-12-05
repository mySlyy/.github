# Unification plan: Mailr, Desktop, Slyyd, Haven

As of 2026-11-29. Phase A harmonises architecture (decisions, contracts), phase B harmonises code. Repos stay separate; one cloud session works across them, starting from this file.
Out of scope: Shot (joins later as a haven.v1 client), slyy-mo (follows ADR 0003 on its own track).

Handoffs: [Mailr](../handoffs/slyy_mailr.md) · [Haven](../handoffs/slyy_haven.md) · [Desktop](../handoffs/slyy_desktop.md) · [Slyyd](../handoffs/slyyd.md). Cross-repo review: [CRIE 2026-11-29](../CRIE/2026-11-29_unification.md).

## Target

```mermaid
flowchart LR
  M[Mailr<br/>Swift] -->|haven.v1| H[Haven<br/>havend, Rust]
  D[Desktop<br/>Electron] -->|haven.v1, opaque RACP| H
  H -->|RACP v1, WSS 443| G
  subgraph DART
    G[slyyd<br/>Rust ≤ 1 MB, mySlyy/slyyd] -->|--mode rpc| P[pi<br/>upstream, unmodified]
    P -->|loopback MCP + model gateway| G
  end
  G --> LLM[(LLM)]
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
| U-A8 | **Done:** ADR 0009 accepted 2026-12-05: DART = `slyyd` (≤ 1 MB, host-core inside) + upstream pi; first chain Mailr → Haven → `slyyd` → pi; spec `../slyyd/spec.md` | U-C10, A6 | hub | B3 |

Order: phase A done. Next B1 → B3 → B4 → B2 (first milestone).

## Phase B: code (one PR per repo per item)

| ID | Item | Repos | Needs |
| --- | --- | --- | --- |
| B0 | Repo-local fixes with no cross-repo effect: Haven CRIE top 5; Mailr tag 0.11.9 + stale branch | haven, mailr | - |
| B1 | **In progress:** hub generator `scripts/gen_contracts.py` (swift, rust-haven, typebox; `verify` for repo CI). Generators from hub schemas: haven.v1 → Rust (havend) + Swift HavenKit; RACP → Rust, TS, Swift. CI checks vendored hash against `compat/matrix.toml` | hub, haven, mailr, desktop | U-A1, U-A6 |
| B2 | Mailr: replace `HavenClient` with HavenKit; `grants/request` flow; `app` (not `client`) in `haven/initialize`, numeric error codes, ask for `haven.v1.1` | mailr | B1, U-A2 |
| B3 | Seed `slyyd` from host-core (filter-repo), slim under the 1 MB gate; port the RACP server to Rust; model gateway + `completion/*`; pi supervisor (`--mode rpc`), MCP tool server, spec 002 (session-scoped relayed tools), agent profile `mailr` (slyyd spec build order 1–4); desktop keeps local-only build | slyyd, desktop | U-A3, U-A7, U-A2 |
| B4 | Haven phase 3: RACP client over WSS to Slyyd; P4 operation in Slyyd; `assist/*` mapped to RACP (ADR 0008) | haven, slyyd | U-A4, U-A5, U-A2, B3 |
| B5 | Shared CI: reusable macOS sign + notarize, release publish, size gate (from `slyy-analytics` + Haven `size-check.sh`) | hub, haven, mailr, desktop | - |
| B6 | Desktop gateway build through Haven (opaque pass-through) | desktop, haven | B4 |

B0 and B5 can start at once, in parallel with phase A.

## Rules for the unified session

- Hub first: a cross-repo change is a hub PR (ADR / contract) before any program PR (ADR 0001, 0002).
- One PR per repo per item; link the U- / B- ID in the PR title.
- Repo-level CRIE results go to `<repo>/docs/CRIE/`; cross-repo results to `docs/CRIE/` here.
- Update the handoff file of a repo when its row in this plan changes state; delete the handoffs once phase B is done.
