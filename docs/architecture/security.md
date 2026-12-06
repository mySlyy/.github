# Security: threat model and MITM risk

As of 2026-11-28.

## Cross-user threats (from the architecture)

| # | How it happens | Closed by |
| --- | --- | --- |
| 1 | A compromised DART asks a steward / org VM for another user's items or pushes, and the VM trusts a user ID in the request | Orchestrator issues each DART its own certificate; steward and org VMs take identity only from it, filter by caller's memberships, push only to caller's devices |
| 2 | Any VM is reachable through the edge router; if tokens are checked against a shared key without audience, Alice's token opens Bob's VM | Edge router only routes; each Slyyd accepts only tokens issued for its own VM (device tokens, approval links) |
| 3 | Leftover state: wrong volume on rollback, pooled VM handed on, identical secrets after snapshot restore, one shared backup credential | Per-volume keys; never reuse volumes or pool VMs that held user data; only orchestrator holds backup creds; Slyyd creates secrets after start / resume |
| also | Shared technical accounts on a source | Org VM connection registry refuses them |
| also | Hypervisor escape | Least likely; patch rings |

## Man-in-the-middle risk assessment

Likelihood × impact, before → after the listed mitigation.

| Link | Attack | Today | Mitigation | Residual |
| --- | --- | --- | --- | --- |
| App ↔ Haven (local socket) | Malicious local process impersonates a Slyy app, or a fake `havend` listens on the socket path | **High**: release builds unsigned, Team ID check off (no `APPLE_TEAM_ID` / signing secrets yet). The env-var half of C3 is gone: Mailr uses `HAVEN_SOCKET` since 0.13.8. ADR [0011](../adr/0011_macos_only_v1.md) helps here - peer identity is now only the macOS signing identifier, no Linux executable-path fallback (Haven CRIE C1/C2) | Set signing secrets; one Team ID + app group for all apps (P14); socket in app-group container, mode 0600; apps verify `havend` code signature before sending data | Low |
| Haven ↔ edge router ↔ Slyyd | TLS interception (corporate proxy, rogue CA), DNS spoofing of the DART host | Medium: conduit **built** (Haven PR #8) - SPKI pins, pairing and reconnect ship; `assist/*` still pending (B4) | TLS passthrough so TLS ends in the DART; SPKI pins (current + next key) from the pairing QR, no fallback on mismatch (ADR [0005](../adr/0005_haven_slyyd_link.md)); bearer `pdt1.` in OS keystore now, DPoP in v1.x so a captured token is useless | Low (medium for a stolen token until DPoP) |
| macOS TLS stack in Haven | Downgrade: SecureTransport caps at TLS 1.2 | Medium | Move to Network.framework before release (P13) | Low |
| TLS stack in Slyyd (server side) | ADR [0013](../adr/0013_slyyd_size_budget.md) drops `rustls` for OS TLS to meet the 1000 kB budget, so the DART's TLS termination becomes new, hand-written configuration code | **Medium, new**: not written yet | Configuration of a vetted library, never own cryptography; TLS 1.3 with 1.2 fallback; a stable SPKI so Haven's `spki` / `spki_next` pins keep matching (ADR [0005](../adr/0005_haven_slyyd_link.md)); fuzz target and an integration test against a real client before it carries traffic | Low, once tested |
| Mobile (HavenKit) ↔ edge ↔ Slyyd | Pairing QR holds `ppt1.` token and URL; photographed QR or phishing URL; token copied out of a non-shared Keychain | Medium | Short QR expiry, single use; URL host allowlist (`*.slyy.ai`); one device credential in the app-group Keychain, Secure Enclave-bound (P2, P3, P6); Face ID before approvals | Low |
| Desktop ↔ Haven ↔ Slyyd | Desktop holds no DART token any more (ADR [0003](../adr/0003_all_clients_through_haven.md)); risk moves to the Haven socket (row 1) | Medium | Same as row 1; DPoP in Haven (P6) | Low |
| DART ↔ steward / org VM | Spoofed internal VM | Low | mTLS with orchestrator-issued VM certs | Low |
| DART ↔ data sources | Interception on customer networks | Medium (per source) | TLS only; egress proxy allowlist; user-scoped credentials | Low–medium (depends on source) |
| Mailr ↔ IMAP / SMTP / CalDAV | STARTTLS stripping | Medium | Reject plain transports; implicit TLS (993 / 465) preferred | Low |
| Self-update feeds (Haven, apps) | Feed or binary swap | Medium | Signed feed on mySlyy/releases with signer pinning; atomic swap, rollback | Low |
| Org VM → APNs / FCM | Push content leak | Low | Push carries event ID and fixed title only | Low |

Highest priority now: signing secrets for Haven and apps (row 1) - still the top item, and now the only thing standing between a local process and an app's assistant traffic. Then P13, and Slyyd's server-side TLS (ADR [0013](../adr/0013_slyyd_size_budget.md)) before it carries traffic. Haven's phase-3 link and its pin rotation already ship.
