# Components and repos

As of 2026-12-05. Versions and contract pins live in [`compat/matrix.toml`](../compat/matrix.toml); this file says what each repo is.
Licences: anything seeded from slyy-desktop carries PI-Desktop's LGPL-3.0-or-later (ADR [0010](adr/0010_lineage_and_licences.md)).

## On the Slyy path (device ↔ DART)

| Component | Repo | Visibility | Licence | Language | Deliverable | Speaks | Own docs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Slyy Desktop | [slyy-desktop](https://github.com/mySlyy/slyy-desktop) | public | LGPL-3.0-or-later | TS / Electron + Rust | Desktop app; hosts host-core (seeds `slyyd`) and `apps/pi-host` (local-only; reference for `slyyd`'s RACP server, ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)). Rebrand of upstream vastsa/PI-Desktop; embeds the `pi` sidecar as pinned, patched npm deps (ADR [0010](adr/0010_lineage_and_licences.md)) | RACP v1 (server in pi-host locally, client in gateway build) | `docs/adr` (~390 ADRs), `docs/spec` |
| Slyyd | [slyyd](https://github.com/mySlyy/slyyd) (empty, created 2026-11-29); seed: slyy-desktop `crates/host-core` with history | public | LGPL-3.0-or-later (seeded from slyy-desktop) | Rust | `slyyd`, one of the two processes in the DART (with upstream `pi`): front door, RACP v1 server (ported from `packages/racp`), credential authority, approvals, metering, audit, model gateway and MCP server for `pi` (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)). Binary ≤ 1000 kB, no async runtime, OS TLS and SQLite via `dlopen`, shares `haven-core` (ADR [0013](adr/0013_slyyd_size_budget.md)). Steward / org / audit modes deferred | RACP v1 server; `pi` RPC (stdio) | `slyyd/spec.md` (hub, until the seed); hub ADR [0004](adr/0004_slyyd_own_repo.md), [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](adr/0013_slyyd_size_budget.md); slyy-desktop ADR [0004](adr/0004_slyyd_own_repo.md), [0011](adr/0011_macos_only_v1.md), 0205, 0284, 0285 |
| Pi-Host | slyy-desktop `apps/pi-host` (stays there; not shipped to the DART, ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)) | public | LGPL-3.0-or-later | Node / TS | Local-only desktop's agent host and RACP server (`packages/racp`); behavioural reference for `slyyd`. Own code, not a fork of `pi`: it launches `@earendil-works/pi-*` as a patched sidecar (ADR [0010](adr/0010_lineage_and_licences.md)) | RACP v1 server (local); internal RPC to host-core | slyy-desktop |
| Slyy Haven | [slyy-haven](https://github.com/mySlyy/slyy-haven) | public | UNLICENSED, `publish = false` (needs a licence file, ADR [0010](adr/0010_lineage_and_licences.md)) | Rust | `havend` (daemon + `haven` CLI, one signed binary; no tray app, ADR [0009](adr/0009_haven_without_tray.md)). **macOS only** (ADR [0011](adr/0011_macos_only_v1.md)). `crates/haven-core` is platform-free and is also Slyyd's dependency (ADR [0013](adr/0013_slyyd_size_budget.md)) | haven.v1 server; RACP v1 client (link shipped; `assist/*` pending, B4) | `README.md`, `docs/spec.md`, `docs/build-plan.md` |
| Slyy Mailr | [slyy-mailr](https://github.com/mySlyy/slyy-mailr) | public | - | Swift | macOS + iOS app (**macOS only** for the assistant, ADR [0011](adr/0011_macos_only_v1.md)). Speaks haven.v1.1 with generated types since 0.13.8; waiting on `assist/*` | haven.v1 client; IMAP / SMTP / CalDAV | `Docs/project-book`; handoff `handoffs/slyy_mailr.md` |
| Slyy Shot | [shot](https://github.com/mySlyy/shot) | public | - | Swift | macOS app | haven.v1 client (planned) | README |
| Slyy mobile | [slyy-mo](https://github.com/mySlyy/slyy-mo) | public | - | Swift (iOS), Kotlin later | iOS app | RACP v1 client direct today; moves onto HavenKit (ADR [0003](adr/0003_all_clients_through_haven.md)) | README |
| Slyy Office | planned, no repo yet | - | - | - | Future office client | haven.v1 client (ADR [0003](adr/0003_all_clients_through_haven.md)) | - |
| Releases | [releases](https://github.com/mySlyy/releases) | public | - | - | Update feeds, downloads | - | README |

## Alongside

| Component | Repo | Visibility | What | Relation |
| --- | --- | --- | --- | --- |
| slyy terminal agent | [slyy-terminal](https://github.com/mySlyy/slyy-terminal) | private | Retrofit of earendil-works/pi (TS) | A real retrofit of `pi`. **No lineage shared with Pi-Host**, which is own code that embeds `pi` as a sidecar (ADR [0010](adr/0010_lineage_and_licences.md)); the DART runs upstream `pi` (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)) |
| slyy-go | [slyy-go](https://github.com/mySlyy/slyy-go) | private | Go port of the terminal agent | Own [`specs/001](../specs/001_racp_one_shot_completion.md)–007` |
| slyy_mem | [slyy_mem](https://github.com/mySlyy/slyy_mem) | private | Memory service (Python) | Overlaps with spaces graph? see CRIE |
| .slyy | [.slyy](https://github.com/mySlyy/.slyy) | private | Agent config, extensions (odoo, m365, mailcow) | Candidates for hub extensions |
| slyy-web | [slyy-web](https://github.com/mySlyy/slyy-web) | private | Website (Vue) | - |
| agentix, drivers | agentix, agentix-SAP-driver, agentix-driver-odoo | mixed | Python agent framework + ERP drivers | Overlap with Odoo Toolkit / SAP extension, see CRIE |
| Architecture hub | [.github](https://github.com/mySlyy/.github) | public | This repo | - |
| `pi` upstream | [earendil-works/pi](https://github.com/earendil-works/pi) | public, **not ours** | MIT. The DART's agent runtime: pinned, unmodified, driven by `slyyd` (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)). In slyy-desktop also Pi-Host's pinned, patched npm sidecar (`@earendil-works/pi-*` at `1.5.2`) | **Drop-in only.** Consumed as a dependency, never vendored or edited (ADR [0010](adr/0010_lineage_and_licences.md)). A local clone is a read-only reference: configure it so nothing can be pushed (see [`CLAUDE.md`](../CLAUDE.md)) |
