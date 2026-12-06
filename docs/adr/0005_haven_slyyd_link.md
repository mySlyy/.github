# 0005 Haven reaches Slyyd with what gateway mode already built

Status: accepted, narrowed by [0011](0011_macos_only_v1.md) (macOS only: the Linux Secret Service and Windows DPAPI keystores in P2 are not pursued) · Date: 2026-11-29, accepted 2026-11-30 · Closes: [P2](../decisions_open.md), [P5](../decisions_open.md), [P6](../decisions_open.md), [P7](../decisions_open.md), [P14](../decisions_open.md)

## Context

- Haven phase 3 needs an endpoint, a device credential, a binding and a trust rule (P2, P5, P6, P7).
- slyy-desktop `main@3f767cc` (desktop ADR `slyy-gateway-mode`, accepted 2026-11-26) already built: host-core `--gateway` as the DART's public TLS entry on `/v1/racp/ws`, bearer device tokens `pdt1.` minted from single-use pairing tokens `ppt1.`, role ceilings (`viewer`, `controller`, `approver`, `owner`), `device/list|revoke`, QR payload `{"slyy":1,"url","token","exp"}`, throttle, 25 s ping.
- `architecture/client_conduit.md` recommends OAuth + DPoP (option C). Nothing of it is built.
- Simple first, harden later (no security compromise): v1 reuses the built path; DPoP stays the hardening step.

## Decision

| ID | Decision |
| --- | --- |
| P5 | Endpoint = Slyyd's gateway listener (today host-core `--gateway`), RACP v1 over WSS 443, path `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`. Desktop ADR [0004](0004_slyyd_own_repo.md) / 0011 do not apply to Slyyd (ADR [0004](0004_slyyd_own_repo.md) here) |
| P6 | v1: Haven pairs as one RACP device per OS user (`connection/pair` with a `ppt1.` code, roles `controller` + `approver`), then uses its `pdt1.` bearer. Pairing never grants the `terminal` scope (ADR [0007](0007_terminal_owner_opt_in.md)). v1.x: bind the token with DPoP to a non-exportable key (client_conduit option C) |
| P2 | Haven keeps exactly one credential, the device token, in the OS keystore (macOS Keychain item with Haven-only access, Linux Secret Service, Windows DPAPI). Ground rule 11 reads: Haven holds no provider keys or source credentials; its only secret is its own device credential. With DPoP the key moves to Secure Enclave / TPM |
| P7 | The DART URL comes from the pairing QR / code (`url` field), issued by the owner's desktop or by org policy; Haven never asks the user to type it. Trust: WebPKI certificate for the DART hostname, plus SPKI pin recorded at pairing (pin hashes added to the QR payload). Pin rotation: see below |
| P14 | One Apple Team ID and app group `<TeamID>.ai.slyy` for all Slyy apps. Haven decides "who is Haven / which app" by code-signing identifier, not executable path (also fixes Haven CRIE C1, C2) |

Mobile (HavenKit, P3): same pairing; the token lives in the app-group Keychain shared by the Slyy apps.

### SPKI pin rotation

- A pin is the SHA-256 of a public key (SPKI), not of a certificate. Certificate renewal must keep the key (ACME clients create a new key by default: set reuse-key). Keys rotate on purpose only.
- The QR carries two pins: `spki` (current key) and `spki_next` (the pre-generated next key, private part kept offline or in the DART's secret store). Haven accepts either.
- Planned rotation: Slyyd switches to the next key, generates a new next key, and tells paired devices the new pair over the pinned connection before switching (`device` notice; added to RACP when B3 builds it). Haven stores both.
- Pin mismatch on both pins: Haven refuses the connection (no fallback to WebPKI only), shows "re-pair needed", and the user pairs again with a fresh code from the owner. Never auto-accept.

## MITM risk

| Path | Risk | Why |
| --- | --- | --- |
| Haven ↔ DART | Low | TLS ends inside the DART (edge router passes through); WebPKI + SPKI pin (current + next key); token ≥ 256 bit, never in URLs |
| Pairing code in transit | Medium | A shoulder-surfed or forwarded QR within its 5-10 min lifetime pairs an attacker. Mitigation: single use, short lifetime, role ceiling, device list + revoke in the desktop |
| Stolen `pdt1.` token (v1) | Medium | Works from anywhere until revoked, incl. confirming agent writes (approver role). No terminal (ADR [0007](0007_terminal_owner_opt_in.md)). Mitigation: OS keystore, revoke closes live connections (4401); DPoP in v1.x makes a stolen token useless |
| App ↔ Haven socket | Low | Local socket 0600, peer identity from the OS, signing identifier check on macOS |

## Consequences

- Haven phase 3 builds: pairing (`haven pair <code>`), RACP client over WSS, keystore access, SPKI pin. No OAuth server needed for v1.
- Gateway QR payload gains `spki` and `spki_next` (desktop `packages/shared/src/mobile-pairing.ts`, then slyyd); Slyyd needs key-keeping renewal and the rotation notice (B3).
- `architecture/client_conduit.md` and ground rule 11 updated with this ADR.
- P14 is also an account step: one Apple Team ID for Mailr, Shot, Desktop, Haven (B5 signing).
