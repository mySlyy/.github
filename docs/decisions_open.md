# Open design decisions

One register for all repos. Close an ID by merging an ADR that names it. As of 2026-12-05.
IDs: `P` from the Haven spec (kept as-is), `A` from the architecture page, `C` conflicts found in the CRIE review of 2026-11-28, `U-C` in the unification CRIE of 2026-11-29. Work items U-A / B: `unification/plan.md`.

## Blocking (decide first)

| ID | Decision | Options / note | Owner | Blocks |
| --- | --- | --- | --- | --- |
| P3 | Form of Haven on mobile (path decided: through Haven, ADR [0003](adr/0003_all_clients_through_haven.md)) | HavenKit inside each app, one device token shared via app-group Keychain (iOS) or a signature-protected service (Android) | Product | slyy-mo migration onto HavenKit |

## Other open

| ID | Decision | Options / note | Owner |
| --- | --- | --- | --- |
| P8 | Where usage is metered | Slyyd meters per app ID that Haven passes | Slyyd team |
| P9 | Budgets per app | In Slyyd, or none | Product |
| P10 | Audit of grant decisions | Haven consent / revoke events to AUD VM | Security / compliance |
| P11 | Folder-sync details | Mirror deletions?; file types; 25 MB cap fixed | Product |
| P12 | Consent for synced data | How the user is told; fit with "Only me" sources | Product / privacy |
| P13 | macOS TLS in Haven | SecureTransport (TLS 1.2 max) → Network.framework before release. The only TLS question left in Haven after ADR [0011](adr/0011_macos_only_v1.md); Slyyd's server-side TLS is separate (ADR [0013](adr/0013_slyyd_size_budget.md)) | Haven |
| P15 | Which app installs Haven first | Desktop or Mailr | Product |
| P16 | Third-party apps | Ever, under what review | Product |
| P19 | Trademark "Slyy Haven" | EU + US, classes 9, 42 | Legal |
| P20 | Version skew with the DART | Accept one RACP version behind / ahead during rings; enforce via [`compat/matrix.toml`](../compat/matrix.toml) | Slyyd team / Haven |
| P21 | Filtering client data before it reaches the DART | Size / schema limits, secret / PII patterns, injection markers, malware in synced files | Product / security |
| P23 | Desktop platform matrix | ADR [0011](adr/0011_macos_only_v1.md) made Haven and Mailr macOS-only but deliberately did not decide the Electron app, which PI-Desktop builds for macOS, Windows and Linux. Decide before the Desktop's own release | Product |
| A1 | Promoting artifacts built from source data | Proposed: lineage shown, steward decides; alt: free, or only if all members can read sources | Product |
| A2 | Extension hub hub.slyy.ai | Who publishes; artifact hosting; keep upstream plugins.aiuo.net? | Platform |
| A3 | RC4 as admin plane | Replace or manage orchestrator; repo; one per customer or shared | Platform |
| A4 | Orchestrator | K8s + Kata + operator (proposed) vs Nomad + Firecracker vs custom | Platform |
| A5 | Mobile platforms first | iOS, Android, both | Product |
| A6 | Tool-policy enforcement in `slyyd` (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)) | `slyyd` exposes only allowed tools to `pi`; record the harness exception as a decision | Core |
| A7 | Latency targets | First token < 1.5 s p95 warm, < 2.5 s suspended | Core |
| A8 | Inbox (letterbox) for async work and waking a DART without a client | Proposed in `architecture/dart.md`: one SQLite inbox per DART in `slyyd`, which dispatches `pi` runs, org VM stores events and asks the operator to wake; depends on A4 | Core / Platform |

## Closed

| ID | Decision | ADR |
| --- | --- | --- |
| P1 / C1 | Desktop reaches the DART through Haven | 0003 |
| C2 | Mobile reaches the DART through Haven (HavenKit) | 0003 |
| U-C1, U-C3, U-C8, C5 | Slyyd in mySlyy/slyyd (public), one desktop branch (Pi-Host moving with it: amended by 0012) | 0004 |
| U-C2 | RACP authored here as JSON Schema; TypeBox generated | 0006 |
| P2, P5, P6, P7, P14 | Haven ↔ Slyyd: WSS 443 `/v1/racp/ws`; pairs by `ppt1.` code as controller + approver, `pdt1.` bearer in OS keystore (DPoP v1.x); URL + SPKI pins (current + next) from QR; one Team ID, identity by signing identifier | 0005 |
| P4 | RACP `completion/stream` / `delta` / `cancel`, classes fast + smart, idempotent | [specs/001](../specs/001_racp_one_shot_completion.md) |
| U-C9 | Terminals: owner only; non-owner devices need the `terminal` scope, granted per device by the owner | 0007 |
| C4, U-A2 | App assistants: loop in the DART (`pi`, driven by `slyyd` per 0012), apps expose read-only tools and confirm writes (haven.v1.1 `assist/*`, `app_tools/call`); RACP session-scoped relayed tools in [spec 002](../specs/002_racp_session_scoped_relayed_tools.md) | 0008 |
| P22 | No Haven tray app; macOS ships `havend` alone (signed, notarized, self-installing launch agent), consent via CLI | 0009 |
| C3 | haven.v1 wire mismatch Mailr ↔ havend: gone. Mailr 0.13.8 generates `HavenV1.generated.swift` from the hub schema and pins the hub commit in `contracts/hub_ref`, verified in CI; havend generates `proto.rs` from the same pin. What remains is missing *behaviour* (`assist/*` dispatch, B4), not a wire mismatch | B1 + B2, recorded in CRIE 2026-12-05 |
| P17, P18 | Linux UI and Windows app identity: not pursued. v1 is macOS only; both leave the contract and the code | 0011 |
| - | Lineage: PI-Desktop is the fork parent, Pi-Host / `packages/racp` own code (desktop-side reference); `pi` never edited in place, upstream and unmodified on the DART; licences per component | 0010 |
| U-C10 | DART = `slyyd` + upstream `pi` only; `slyyd` is the RACP server and credential authority (ported from `packages/racp`), seeded from host-core with history; Pi-Host does not move; steward / org / audit modes deferred | 0012 |
| - | Slyyd ships ≤ 1000 kB: no async runtime, no Rust TLS stack, no bundled SQLite (OS `libssl` / `libsqlite3` via `dlopen`), `haven-core` shared by git dependency, CI size gate and `deny.toml` bans | 0013 |
| - | RACP for app assistant runs: `tools/advertise` gains a controller profile (`<agent>__<tool>`, turn-scoped); `session/create` agent / app / ephemeral, `turn/start` appContext, `item.completed` proposal; `tool/execute` typed (§9.4) | [specs/002](../specs/002_racp_session_scoped_relayed_tools.md) |

Per-extension decisions (Odoo, Salesforce, SAP, Google, M365, Exchange, Mail, migrations) stay in the architecture backlog: `architecture/backlog.md`.
