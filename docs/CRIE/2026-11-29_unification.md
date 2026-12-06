# CRIE 2026-11-29: unification Mailr, Desktop, Slyyd, Haven

Scope: what changed since the 2026-11-28 review, read from the repos and the three session pages (Haven spec + CRIE tab, Desktop decisions page, Desktop wireframes canvas). Repo-level findings stay in each repo; only cross-repo ones are here.

## Conflicts

| ID | Conflict | Evidence | Action |
| --- | --- | --- | --- |
| U-C1 | Slyyd visibility | `mySlyy/slyyd` private; `components.md` + host-core public in slyy-desktop | ADR [0004](../adr/0004_slyyd_own_repo.md) (U-A3) |
| U-C2 | RACP producer in the wrong repo once Slyyd moves | ADR [0002](../adr/0002_shared_contracts.md): TypeBox in slyy-desktop is the source; server moves to slyyd | Done: ADR [0006](../adr/0006_racp_authored_in_hub.md) (U-A6) |
| U-C3 | Desktop ADRs forbid a network port | slyy-desktop `docs/adr/0004-no-gateway-in-mvp.md`, `0011-host-rpc-and-storage-defaults.md` vs gateway mode `3f767cc` | Supersede for Slyyd only (U-A3 + P5) |
| C3 (open) | haven.v1 mismatch still there | Mailr `HavenClient.swift` unchanged since 0.6.1 (no commits under `SlyyMailKit/Haven/` on 28-29.11) | U-A1, B2 |
| U-C4 | Haven README says Haven "owns API keys" | Haven CRIE C6; ground rule 11 "Haven holds no secrets" | B0 (Haven docs fix) |
| U-C5 | App identity solved twice | Haven CRIE C1 (path-based "only Haven may decide") and hub P14 (one Team ID + app group) | One decision in U-A4: signing identifier |
| U-C6 | Session page labels | "Mailr coding session" links the Desktop wireframes canvas (8 mobile artboards inside); Mailr's canvas is another page | Recorded in `sources.md`; mobile wireframes owner to name |
| U-C7 | Naming: "PI-Desktop" in the Desktop decisions page and package `pi-desktop-host-core` | Rebrand to Slyy | Glossary alias; rename the crate when it moves to Slyyd (B3) |

## Redundancies

| Item | Where | Action |
| --- | --- | --- |
| JSON-RPC framing written 3 times | havend `json.rs`/`rpc.rs` (hand-rolled, size budget), Mailr `JSONValue.swift`, host-core `rpc/` (serde) | Keep 3 runtimes (budgets differ: havend < 1 MB); share only generated types from one schema (B1). No shared runtime crate: would pull serde/tokio into Haven |
| Code analytics / size gates | Mailr `Tools/slyy-analytics`, Haven `scripts/size-check.sh`, Desktop architecture budgets ([ADR 0235](https://github.com/mySlyy/slyy-desktop/blob/main/docs/adr/0235-domain-facades-and-architecture-budgets.md)) | One reusable gate (B5) |
| CRIE reviews in 3 places | Mailr Project Book `data/review.json`, Haven spec page tab, hub `docs/CRIE/` | Repo-level → `<repo>/docs/CRIE/`, cross-repo → hub (plan rules) |
| WebSocket client to build in Haven | Haven phase 3 (SHA-1, base64, framing) while pi-host already speaks RACP-WS | Network.framework WS on macOS (P13) before hand-rolling; Linux hand-rolled |

## Integration efficiencies

- One milestone (Mailr → Haven → Slyyd → Pi-Host) orders all items; U-A4 + U-A5 unblock Haven, Slyyd and Mailr at once.
- Seeding Slyyd with `git filter-repo` keeps ~126k lines of host-core history and blame instead of a copy.
- Haven CRIE R1 + I1 + E3 together: −12.1 KB and fixes both daemon-stall bugs before phase 3 adds a network link.

## Done in this change

- `docs/handoffs/` (4 files), [`docs/unification/plan.md`](../unification/plan.md), ADR [0004](../adr/0004_slyyd_own_repo.md) (proposed), this review.
- `decisions_open.md`, `components.md`, `sources.md`, [`compat/matrix.toml`](../../compat/matrix.toml), `glossary.md` updated.
