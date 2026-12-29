# 0018 A DART at an IP address is trusted by its key

Status: proposed · Date: 2026-12-28 · Amends: 0005 (P7: the trust rule for IP addresses) · Closes: none

## Context

- Every user has their own DART with its own IP address. 0005 (P7) asks for a WebPKI certificate for the DART's host name and for the SPKI pin from the pairing code.
- A DART without a DNS name has no such certificate. Haven therefore refuses it today, although the pairing code already says which key the DART must have.
- Public authorities issue certificates for IP addresses only for about 6 days, only for public addresses, and only if the DART can be reached from the internet on port 80 or 443.

## Decision

| Address in the pairing code | Who vouches for the server | Pin | Address, dates, purpose, algorithms |
| --- | --- | --- | --- |
| DNS name | Public authorities, as in 0005 | Checked on top, as in 0005 | Checked by the OS |
| IP address, code with a pin | **The pin.** The certificate the server shows is the only anchor, for this one connection | **Must match before anything else** | Checked by the OS |
| IP address, code without a pin | Public authorities, as in 0005 | None | Checked by the OS |

1. Haven stops the TLS handshake at the server's certificate, compares its key with `spki` and `spki_next`, lets the OS run its complete server check with this certificate as the only anchor, finishes the handshake, and only then sends the token.
2. Every failure ends the connection. There is no fallback, no "connect anyway", nothing is written to the Keychain's trust settings, and other apps are not affected.
3. A different key gives `repair_needed`, as in 0005. A certificate that is expired, for another address or for another purpose counts as "cannot confirm that the server is genuine".
4. Haven sends no server name (SNI) for an IP address (RFC 6066).
5. The DART creates its key itself at first start, never in an image or snapshot that is copied. It signs its own certificate for the address that devices use: P-256, server use, at most 398 days, valid from the day before. A timer renews it with the **same key**.
6. The pairing code (0016 and JSON), RACP and `haven.v1` do not change.

## Alternatives

| Option | Why not |
| --- | --- |
| Public certificate for the IP address | 6 days, public addresses only, needs inbound traffic. Works with 0005 already, so a DART may still use it |
| One certificate authority for all DARTs | One key opens every customer's DART |
| One certificate authority per DART | More to run, and the same trust: its key would be in the same code |
| Trust on first use | Weaker than the code Haven already has |
| Certificate in the user's Keychain | Password prompt, manual step, and it affects other apps |

## MITM risk

| Path | Risk | Why |
| --- | --- | --- |
| Haven ↔ DART at an IP address | Low | The key must match the pin before the token is sent, and the handshake proves that the server holds the key |
| Pairing code in transit | Medium, as in 0005 | Whoever can replace the code can lead Haven to another server. With a name this needs a valid certificate for a name that looks right; with an address it does not. The code has to come through a trusted channel, and Haven shows the address before it connects |
| Stolen DART key | High until replaced | No authority can revoke the certificate. New key and new pairing codes. Do not use `spki_next` if its private key was on the same machine |
| Address given to another customer | Low | The other DART has another key |

## Consequences

- Haven: about 80 lines in the TLS layer. macOS CI must pass `scripts/ip_trust_check.py` before a release has it.
- DART: a small script and timer. Slyyd does not change; it reads a renewed certificate without a restart.
- Slyyd's edge router finds a DART by its name, which clients do not send for an IP address. A DART needs an address of its own, or a port of its own on a shared one. Open.
- Address changes need a new pairing code, so addresses should be stable. IPv6 is not covered.
- The rotation notice of 0005 is needed before keys change regularly.
- Phones (HavenKit) need the same rule.
