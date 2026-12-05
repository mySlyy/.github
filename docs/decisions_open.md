# Open design decisions

One register for all repos. Close an ID by merging an ADR that names it. As of 2026-12-05.
IDs: `P` from the Haven spec (kept as-is), `A` from the architecture page, `C` conflicts found in the CRIE review of 2026-11-28, `U-C` in the unification CRIE of 2026-11-29. Work items U-A / B: `unification/plan.md`.

## Blocking (decide first)

| ID | Decision | Options / note | Owner | Blocks |
| --- | --- | --- | --- | --- |
| P3 | Form of Haven on mobile (path decided: through Haven, ADR 0003) | HavenKit inside each app, one device token shared via app-group Keychain (iOS) or a signature-protected service (Android) | Product | slyy-mo migration onto HavenKit |
| U-C10 | Slyyd shape (decided 2026-12-05: DART = `slyyd` + upstream pi only; host-core part of `slyyd`; `slyyd` ≤ 1 MB; pi unmodified drop-in) vs ADR 0004 / architecture docs (workspace runners, Slyy Pi-Host with a TS RACP server, host-core 13.2 MB) | Amend ADR 0004: seed from host-core with history and slim it to the cap; port the TS RACP server to Rust; drive pi only via `--mode rpc`, `mcp.json`, `models.json` (`slyyd/spec.md` S1, S2) | Slyyd team | B3 seed |
| C3 | haven.v1 wire mismatch between Mailr and havend | Schema written 2026-11-29 (`contracts/haven/v1`); remaining: generate both sides (B1, B2) | Haven + Mailr | Mailr "Ask Haven" against real Haven |

## Other open

| ID | Decision | Options / note | Owner |
| --- | --- | --- | --- |
| P8 | Where usage is metered | Slyyd meters per app ID that Haven passes | Slyyd team |
| P9 | Budgets per app | In Slyyd, or none | Product |
| P10 | Audit of grant decisions | Haven consent / revoke events to AUD VM | Security / compliance |
| P11 | Folder-sync details | Mirror deletions?; file types; 25 MB cap fixed | Product |
| P12 | Consent for synced data | How the user is told; fit with "Only me" sources | Product / privacy |
| P13 | macOS TLS in Haven | SecureTransport (TLS 1.2 max) → Network.framework before release | Haven |
| P15 | Which app installs Haven first | Desktop or Mailr | Product |
| P16 | Third-party apps | Ever, under what review | Product |
| P17 | Linux UI for Haven | GTK via system libs, or CLI + notification in v1 | Haven |
| P18 | Windows app identity | Authenticode check of pipe client, named-pipe ACLs | Haven |
| P19 | Trademark "Slyy Haven" | EU + US, classes 9, 42 | Legal |
| P20 | Version skew with the DART | Accept one RACP version behind / ahead during rings; enforce via `compat/matrix.toml` | Slyyd team / Haven |
| P21 | Filtering client data before it reaches the DART | Size / schema limits, secret / PII patterns, injection markers, malware in synced files | Product / security |
| A1 | Promoting artifacts built from source data | Proposed: lineage shown, steward decides; alt: free, or only if all members can read sources | Product |
| A2 | Extension hub hub.slyy.ai | Who publishes; artifact hosting; keep upstream plugins.aiuo.net? | Platform |
| A3 | RC4 as admin plane | Replace or manage orchestrator; repo; one per customer or shared | Platform |
| A4 | Orchestrator | K8s + Kata + operator (proposed) vs Nomad + Firecracker vs custom | Platform |
| A5 | Mobile platforms first | iOS, Android, both | Product |
| A6 | Tool-policy enforcement in Pi-Host | Record the harness exception as a decision | Core |
| A7 | Latency targets | First token < 1.5 s p95 warm, < 2.5 s suspended | Core |
| A8 | Inbox (letterbox) for async work and waking a DART without a client | Proposed in `architecture/dart.md`: one SQLite inbox per DART, Pi-Host dispatcher, org VM stores events and asks the operator to wake; depends on A4 | Core / Platform |

## Closed

| ID | Decision | ADR |
| --- | --- | --- |
| P1 / C1 | Desktop reaches the DART through Haven | 0003 |
| C2 | Mobile reaches the DART through Haven (HavenKit) | 0003 |
| U-C1, U-C3, U-C8, C5 | Slyyd in mySlyy/slyyd (public), Pi-Host moves with it, one desktop branch | 0004 |
| U-C2 | RACP authored here as JSON Schema; TypeBox generated | 0006 |
| P2, P5, P6, P7, P14 | Haven ↔ Slyyd: WSS 443 `/v1/racp/ws`; pairs by `ppt1.` code as controller + approver, `pdt1.` bearer in OS keystore (DPoP v1.x); URL + SPKI pins (current + next) from QR; one Team ID, identity by signing identifier | 0005 |
| P4 | RACP `completion/stream` / `delta` / `cancel`, classes fast + smart, idempotent | specs/001 |
| U-C9 | Terminals: owner only; non-owner devices need the `terminal` scope, granted per device by the owner | 0007 |
| C4, U-A2 | App assistants: loop on Pi-Host, apps expose read-only tools and confirm writes (haven.v1.1 `assist/*`, `app_tools/call`); RACP session-scoped relayed tools in spec 002 | 0008 |
| P22 | No Haven tray app; macOS ships `havend` alone (signed, notarized, self-installing launch agent), consent via CLI | 0009 |

Per-extension decisions (Odoo, Salesforce, SAP, Google, M365, Exchange, Mail, migrations) stay in the architecture backlog: `architecture/backlog.md`.
