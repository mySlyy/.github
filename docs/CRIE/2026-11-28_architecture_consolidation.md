# CRIE 2026-11-28: architecture consolidation

Scope: 3 claude.ai pages, repos slyy-desktop, slyy-haven, slyy-mailr, slyy-mo, shot, slyy-go, releases.

## Conflicts

| ID | Conflict | Evidence | Action |
| --- | --- | --- | --- |
| C1 | Desktop path to DART: via Haven vs direct to edge router | Haven spec (P1) vs swimlanes topology | **Resolved, ADR [0003](../adr/0003_all_clients_through_haven.md): through Haven.** Update swimlanes page |
| C2 | Mobile path: HavenKit vs direct RACP | Haven spec P3 vs slyy-mo (direct, own Keychain token) | **Resolved, ADR [0003](../adr/0003_all_clients_through_haven.md): through Haven (HavenKit).** Migrate slyy-mo |
| C3 | haven.v1 wire mismatch, Mailr ↔ havend | Mailr `Packages/SlyyMailKit/Sources/SlyyMailKit/Haven/HavenClient.swift:121,170-202` vs slyy-haven `crates/havend/src/paths.rs:32`, `server.rs:168` | Write `contracts/haven/v1` schema; generate both sides. Until then Mailr "Ask Haven" cannot work against real havend |
| C4 | Agent loop location | Mailr `MailAssistant.swift:154` runs its own tool loop; architecture says agents run on Pi-Host | Decide; affects haven.v1 tool methods |
| C5 | Two long-lived desktop branches | `main` vs `slyy-desktop-main` (+4 commits, RACP pairing types) | Name gateway vs local-only branch explicitly |
| C6 | Mailr book architecture outdated | Book: web PWA + Node backend + Tauri. Code: native Swift, no backend | Mark section historical in slyy-mailr |
| C7 | Naming drift | Slyyd / Rust gateway / Slyy Host / host-core; DART / user VM / Slyy VM | [`docs/glossary.md`](../glossary.md) |

## Redundancies

| Item | Where | Saving | Action |
| --- | --- | --- | --- |
| RACP schema copies (already drifted: 22 vs 26 defs) | slyy-desktop `packages/shared/fixtures/racp.schema.json`, slyy-mo `contract/racp.schema.json` | 1 canonical file (53 KB), drift check in CI | Done here: `contracts/racp/v1`; follow-up: consumers pin by hash |
| Three type generators planned for RACP (Swift, Rust, Kotlin) + one for haven.v1 | slyy-mo `scripts/gen-racp-swift.mjs`, Haven plan, HavenKit plan | One generator per language, here or shared | Follow-up: move `gen-racp-swift.mjs` to a shared location once Haven needs Swift HavenKit |
| macOS sign + notarize CI copied per repo | shot, slyy-go, slyy-haven, slyy-mailr, slyy-desktop | ~5 copies of the same secret handling → 1 reusable workflow | Follow-up PR: `.github/workflows/macos_sign_notarize.yml` (`workflow_call`) |
| Size gate scripts | slyy-haven `scripts/size-check.sh`; Mailr analytics | 1 reusable gate | Follow-up, after sign/notarize |
| Release publish to mySlyy/releases | shot, desktop, haven (planned) | 1 reusable workflow | Follow-up |
| Issue templates / SECURITY.md per repo | releases, slyy-mo, slyy-desktop | Org defaults from this repo | Follow-up: move to `.github` root (community health defaults) |
| Agent / extension code in several places | .slyy (odoo, m365, mailcow ext.), agentix drivers (Odoo, SAP), planned Odoo Toolkit + SAP migration | Not quantified | Review before building hub extensions (A2) |
| Memory stores | slyy_mem service vs planned spaces graph in host-core | Not quantified | Decide whether slyy_mem is retired or becomes the spaces backend |

## Integration efficiencies

- One compatibility matrix ([`compat/matrix.toml`](../../compat/matrix.toml)) checked in CI; releases update their row.
- One open-decision register ([`docs/decisions_open.md`](../decisions_open.md)) instead of four lists (Haven spec, build plan, swimlanes "to decide", Mailr open questions).
- P4 (one-shot completion in RACP) unblocks Haven phase 3, Mailr and Shot at once: write [`specs/001`](../../specs/001_racp_one_shot_completion.md).
- Signing secrets set once at org level (`APPLE_TEAM_ID`, cert, notary key) serve all repos via the reusable workflow; also closes the top MITM risk (`architecture/security.md`).

## Done in this change

- Hub structure, ADR [0001](../adr/0001_architecture_home.md), [0002](../adr/0002_shared_contracts.md), migrated architecture, decisions register, glossary, components, MITM assessment.
- [`contracts/racp/v1/racp.schema.json`](../../contracts/racp/v1/racp.schema.json) (sha256 `d0bf6220…`), [`contracts/haven/v1/README.md`](../../contracts/haven/v1/README.md) with the mismatch table.
- [`compat/matrix.toml`](../../compat/matrix.toml), [`scripts/check_contracts.py`](../../scripts/check_contracts.py), CI `contracts.yml`.
