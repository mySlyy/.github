# Components and repos

As of 2026-12-05. Versions and contract pins live in `compat/matrix.toml`; this file says what each repo is.
Licences: anything seeded from slyy-desktop carries PI-Desktop's LGPL-3.0-or-later (ADR 0010).

## On the Slyy path (device ↔ DART)

| Component | Repo | Visibility | Licence | Language | Deliverable | Speaks | Own docs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Slyy Desktop | [slyy-desktop](https://github.com/mySlyy/slyy-desktop) | public | LGPL-3.0-or-later | TS / Electron + Rust | Desktop app; hosts host-core (seeds `slyyd`) and `apps/pi-host` (local-only; reference for `slyyd`'s RACP server, ADR 0012). Rebrand of upstream vastsa/PI-Desktop; embeds the `pi` sidecar as pinned, patched npm deps (ADR 0010) | RACP v1 (server in pi-host locally, client in gateway build) | `docs/adr` (~390 ADRs), `docs/spec` |
| Slyyd | [slyyd](https://github.com/mySlyy/slyyd) (empty, created 2026-11-29); seed: slyy-desktop `crates/host-core` with history | public | LGPL-3.0-or-later (seeded from slyy-desktop) | Rust | `slyyd`, one of the two processes in the DART (with upstream `pi`): front door, RACP v1 server (ported from `packages/racp`), credential authority, approvals, metering, audit, model gateway and MCP server for `pi` (ADR 0012). Binary ≤ 1000 kB, no async runtime, OS TLS and SQLite via `dlopen`, shares `haven-core` (ADR 0013). Steward / org / audit modes deferred | RACP v1 server; `pi` RPC (stdio) | `slyyd/spec.md` (hub, until the seed); hub ADR 0004, 0012, 0013; slyy-desktop ADR 0004, 0011, 0205, 0284, 0285 |
| Pi-Host | slyy-desktop `apps/pi-host` (stays there; not shipped to the DART, ADR 0012) | public | LGPL-3.0-or-later | Node / TS | Local-only desktop's agent host and RACP server (`packages/racp`); behavioural reference for `slyyd`. Own code, not a fork of `pi`: it launches `@earendil-works/pi-*` as a patched sidecar (ADR 0010) | RACP v1 server (local); internal RPC to host-core | slyy-desktop |
| Slyy Haven | [slyy-haven](https://github.com/mySlyy/slyy-haven) | public | UNLICENSED, `publish = false` (needs a licence file, ADR 0010) | Rust | `havend` (daemon + `haven` CLI, one signed binary; no tray app, ADR 0009). **macOS only** (ADR 0011). `crates/haven-core` is platform-free and is also Slyyd's dependency (ADR 0013) | haven.v1 server; RACP v1 client (link shipped; `assist/*` pending, B4) | `README.md`, `docs/spec.md`, `docs/build-plan.md` |
| Slyy Mailr | [slyy-mailr](https://github.com/mySlyy/slyy-mailr) | public | - | Swift | macOS + iOS app (**macOS only** for the assistant, ADR 0011). Speaks haven.v1.1 with generated types since 0.13.8; waiting on `assist/*` | haven.v1 client; IMAP / SMTP / CalDAV | `Docs/project-book`; handoff `handoffs/slyy_mailr.md` |
| Slyy Shot | [shot](https://github.com/mySlyy/shot) | public | - | Swift | macOS app | haven.v1 client (planned) | README |
| Slyy mobile | [slyy-mo](https://github.com/mySlyy/slyy-mo) | public | - | Swift (iOS), Kotlin later | iOS app | RACP v1 client direct today; moves onto HavenKit (ADR 0003) | README |
| Slyy Office | planned, no repo yet | - | - | - | Future office client | haven.v1 client (ADR 0003) | - |
| Releases | [releases](https://github.com/mySlyy/releases) | public | - | - | Update feeds, downloads | - | README |

## Alongside

| Component | Repo | Visibility | What | Relation |
| --- | --- | --- | --- | --- |
| slyy terminal agent | [slyy-terminal](https://github.com/mySlyy/slyy-terminal) | private | Retrofit of earendil-works/pi (TS) | A real retrofit of `pi`. **No lineage shared with Pi-Host**, which is own code that embeds `pi` as a sidecar (ADR 0010); the DART runs upstream `pi` (ADR 0012) |
| slyy-go | [slyy-go](https://github.com/mySlyy/slyy-go) | private | Go port of the terminal agent | Own `specs/001–007` |
| slyy_mem | [slyy_mem](https://github.com/mySlyy/slyy_mem) | private | Memory service (Python) | Overlaps with spaces graph? see CRIE |
| .slyy | [.slyy](https://github.com/mySlyy/.slyy) | private | Agent config, extensions (odoo, m365, mailcow) | Candidates for hub extensions |
| slyy-web | [slyy-web](https://github.com/mySlyy/slyy-web) | private | Website (Vue) | - |
| agentix, drivers | agentix, agentix-SAP-driver, agentix-driver-odoo | mixed | Python agent framework + ERP drivers | Overlap with Odoo Toolkit / SAP extension, see CRIE |
| Architecture hub | [.github](https://github.com/mySlyy/.github) | public | This repo | - |
| `pi` upstream | [earendil-works/pi](https://github.com/earendil-works/pi) | public, **not ours** | MIT. The DART's agent runtime: pinned, unmodified, driven by `slyyd` (ADR 0012). In slyy-desktop also Pi-Host's pinned, patched npm sidecar (`@earendil-works/pi-*` at `1.5.2`) | **Drop-in only.** Consumed as a dependency, never vendored or edited (ADR 0010). A local clone is a read-only reference: configure it so nothing can be pushed (see `CLAUDE.md`) |

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
