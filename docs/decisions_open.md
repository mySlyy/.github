# Open design decisions

One register for all repos. Close an ID by merging an ADR that names it. As of 2026-11-29.
IDs: `P` from the Haven spec (kept as-is), `A` from the architecture page, `C` conflicts found in the CRIE review of 2026-11-28, `U-C` in the unification CRIE of 2026-11-29. Work items U-A / B: `unification/plan.md`.

## Blocking (decide first)

| ID | Decision | Options / note | Owner | Blocks |
| --- | --- | --- | --- | --- |
| P3 | Form of Haven on mobile (path decided: through Haven, ADR 0003) | HavenKit inside each app, one device token shared via app-group Keychain (iOS) or a signature-protected service (Android) | Product | slyy-mo migration onto HavenKit |
| P5 | Slyyd network API + ADR lifting "no network port" (desktop ADR 0004, 0011, 0205) | RACP v1 over WSS 443 | Slyyd team | Haven phase 3, mobile |
| P2 | Where the device credential lives (Haven has no keystore) | Non-exportable Secure Enclave key held by Haven; or app hands Haven the token | Product / security | Haven phase 3 |
| P6 | Device binding | RACP bearer `pdt1.` / `ppt1.` paired by QR vs DPoP-bound tokens; reconcile | Slyyd team / security | Haven phase 3, mobile |
| P7 | Who sets the DART URL / port, and cert trust | User setting or org policy; pin on first connect or key published in Slyy account | Product / security | Haven phase 3 |
| P4 | Streamed one-shot completion for Mailr and Shot | RACP has none; `completeOneShot` only in Electron Main. Add a RACP operation | Slyyd team | Mailr / Shot AI via Haven |
| C3 | haven.v1 wire mismatch between Mailr and havend | Schema written 2026-11-29 (`contracts/haven/v1`); remaining: generate both sides (B1, B2) | Haven + Mailr | Mailr "Ask Haven" against real Haven |
| C4 | Where agent loops run for app assistants (deferred 2026-11-29, not blocking now) | Mailr runs its own tool loop (`MailAssistant`, class smart, own tools). Architecture: agents run on Pi-Host. Keep app-local loops for app-local tools, or move to Pi-Host | Product | Mailr, Shot |
| P14 | One Apple Team ID + one app group for all Slyy apps | Needed for socket path and signature check. Same fix as Haven CRIE C1 (decide by signing identifier, U-C5) | Product | Haven identity check |

## Other open

| ID | Decision | Options / note | Owner |
| --- | --- | --- | --- |
| U-C9 | Terminals for non-owner devices | RACP lets `controller` open a pty on the Host if Host policy allows (security §4.1); Haven and phones pair as controller + approver (ADR 0005). Proposed: Slyyd default deny for non-owners, owner opts in per device | Slyyd team / security |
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
| P22 | Haven tray app build and scope | AppKit NSStatusItem ~160 KB; Win32 tray pulls Windows work forward | Haven |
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

Per-extension decisions (Odoo, Salesforce, SAP, Google, M365, Exchange, Mail, migrations) stay in the architecture backlog: `architecture/backlog.md`.
