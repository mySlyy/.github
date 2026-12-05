# Components and repos

As of 2026-11-29. Versions and contract pins live in `compat/matrix.toml`; this file says what each repo is.

## On the Slyy path (device ↔ DART)

| Component | Repo | Visibility | Language | Deliverable | Speaks | Own docs |
| --- | --- | --- | --- | --- | --- | --- |
| Slyy Desktop | [slyy-desktop](https://github.com/mySlyy/slyy-desktop) | public | TS / Electron + Rust | Desktop app; also hosts host-core (→ Slyyd) and `apps/pi-host` today | RACP v1 (server in pi-host, client in gateway build) | `docs/adr` (~390 ADRs), `docs/spec` |
| Slyyd | [slyyd](https://github.com/mySlyy/slyyd) (empty, created 2026-11-29); code today in slyy-desktop `crates/host-core` gateway mode | public | Rust | DART binary ≤ 1 MB, host-core inside (ADR 0009); user mode first, steward / org / audit later | RACP v1 server; drives pi | hub ADR 0004; slyy-desktop ADR 0004, 0011, 0205, 0284, 0285 |
| Pi-Host | upstream [earendil-works/pi](https://github.com/earendil-works/pi), unmodified, pinned in the DART image (ADR 0009); slyy-desktop `apps/pi-host` is reference only | public | Node / TS | Agent loop in the DART | `--mode rpc` (stdio), MCP + model calls to `slyyd` loopback | upstream `packages/coding-agent/docs` |
| Slyy Haven | [slyy-haven](https://github.com/mySlyy/slyy-haven) | public | Rust + AppKit | `havend` / `haven`, `Slyy Haven.app` | haven.v1 server, RACP v1 client (phase 3) | README; spec + build plan (claude.ai, to move into repo) |
| Slyy Mailr | [slyy-mailr](https://github.com/mySlyy/slyy-mailr) | public | Swift | macOS + iOS app | haven.v1 client; IMAP / SMTP / CalDAV | `Docs/project-book`; handoff `handoffs/slyy_mailr.md` |
| Slyy Shot | [shot](https://github.com/mySlyy/shot) | public | Swift | macOS app | haven.v1 client (planned) | README |
| Slyy mobile | [slyy-mo](https://github.com/mySlyy/slyy-mo) | public | Swift (iOS), Kotlin later | iOS app | RACP v1 client direct today; moves onto HavenKit (ADR 0003) | README |
| Slyy Office | planned, no repo yet | - | - | Future office client | haven.v1 client (ADR 0003) | - |
| Releases | [releases](https://github.com/mySlyy/releases) | public | - | Update feeds, downloads | - | README |

## Alongside

| Component | Repo | Visibility | What | Relation |
| --- | --- | --- | --- | --- |
| slyy terminal agent | [slyy-terminal](https://github.com/mySlyy/slyy-terminal) | private | Retrofit of earendil-works/pi (TS) | Shares Pi lineage with Pi-Host |
| slyy-go | [slyy-go](https://github.com/mySlyy/slyy-go) | private | Go port of the terminal agent | Own `specs/001–007` |
| slyy_mem | [slyy_mem](https://github.com/mySlyy/slyy_mem) | private | Memory service (Python) | Overlaps with spaces graph? see CRIE |
| .slyy | [.slyy](https://github.com/mySlyy/.slyy) | private | Agent config, extensions (odoo, m365, mailcow) | Candidates for hub extensions |
| slyy-web | [slyy-web](https://github.com/mySlyy/slyy-web) | private | Website (Vue) | - |
| agentix, drivers | agentix, agentix-SAP-driver, agentix-driver-odoo | mixed | Python agent framework + ERP drivers | Overlap with Odoo Toolkit / SAP extension, see CRIE |
| Architecture hub | [.github](https://github.com/mySlyy/.github) | public | This repo | - |
