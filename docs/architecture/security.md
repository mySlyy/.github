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
| App ↔ Haven (local socket) | Malicious local process impersonates a Slyy app, or a fake `havend` listens on the socket path | **High**: release builds unsigned, Team ID check off (no `APPLE_TEAM_ID` / signing secrets yet); Mailr uses a different socket env var (C3) | Set signing secrets; one Team ID + app group for all apps (P14); socket in app-group container, mode 0600; apps verify `havend` code signature before sending data | Low |
| Haven ↔ edge router ↔ Slyyd | TLS interception (corporate proxy, rogue CA), DNS spoofing of the DART host | Medium: conduit not built; trust decided (ADR 0005) | TLS passthrough so TLS ends in the DART; SPKI pins (current + next key) from the pairing QR, no fallback on mismatch (ADR 0005); bearer `pdt1.` in OS keystore now, DPoP in v1.x so a captured token is useless | Low (medium for a stolen token until DPoP) |
| macOS TLS stack in Haven | Downgrade: SecureTransport caps at TLS 1.2 | Medium | Move to Network.framework before release (P13) | Low |
| Mobile (HavenKit) ↔ edge ↔ Slyyd | Pairing QR holds `ppt1.` token and URL; photographed QR or phishing URL; token copied out of a non-shared Keychain | Medium | Short QR expiry, single use; URL host allowlist (`*.slyy.ai`); one device credential in the app-group Keychain, Secure Enclave-bound (P2, P3, P6); Face ID before approvals | Low |
| Desktop ↔ Haven ↔ Slyyd | Desktop holds no DART token any more (ADR 0003); risk moves to the Haven socket (row 1) | Medium | Same as row 1; DPoP in Haven (P6) | Low |
| DART ↔ steward / org VM | Spoofed internal VM | Low | mTLS with orchestrator-issued VM certs | Low |
| DART ↔ data sources | Interception on customer networks | Medium (per source) | TLS only; egress proxy allowlist; user-scoped credentials | Low–medium (depends on source) |
| Mailr ↔ IMAP / SMTP / CalDAV | STARTTLS stripping | Medium | Reject plain transports; implicit TLS (993 / 465) preferred | Low |
| Self-update feeds (Haven, apps) | Feed or binary swap | Medium | Signed feed on mySlyy/releases with signer pinning; atomic swap, rollback | Low |
| Org VM → APNs / FCM | Push content leak | Low | Push carries event ID and fixed title only | Low |

Highest priority now: signing secrets for Haven and apps (row 1), then P13 and the SPKI pin rotation (ADR 0005) before Haven phase 3.
