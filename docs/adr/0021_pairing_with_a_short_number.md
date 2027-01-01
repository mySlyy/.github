# 0021 Pairing with a short number

Status: proposed · Date: 2027-01-01 · Amends: 0005 (P7), builds on 0016 (part 2) and 0018 · Closes: none

Numbers 0019 and 0020 are used by drafts outside this folder.

## Context

Pairing the first Mac with a real DART on 2026-12-31 took a login on the server, a script, a restart of Slyyd and a 200-character code that had expired once before it was used.

| Problem | Cause |
| --- | --- |
| Restart, AI sessions lost | The installed Slyyd issues codes only at start |
| Long code | It carries a 256-bit token and two key fingerprints |
| Time pressure | 5 minutes, because whoever holds the code can use it |
| Nobody can read it out | Copy and paste only, so it ends up in mail and chat |

Goal: the admin reads out an address and a number, the user types them, done.

## Options

| Option | Work for people | Both sides checked | Verdict |
| --- | --- | --- | --- |
| Long code, issued without a restart (0016) | Copy, send, paste | yes | First step, see Rollout |
| Typed code of 32 characters (Haven Lite) | Type 32 characters | yes | Possible, but still long |
| Haven shows a number, the admin types it on the DART | Click, read out, type | **no** | Rejected. The DART learns that the Mac is genuine, the Mac learns nothing. Someone in between can answer "approved" |
| The same, with a second number back to the Mac | Two numbers in two directions | yes | Works with hashes only, but is more effort |
| **The DART shows a number, the user types it in Haven, both prove it with a PAKE** | **Type 8 digits** | **yes** | **Recommended** |

A PAKE (password-authenticated key exchange) lets both sides prove that they know the same short secret without revealing it. Someone in between cannot collect data and try numbers offline; each guess costs one attempt at the DART.

## Decision (proposed)

1. The admin runs `slyyd pair`. Slyyd keeps running and prints, for example, `203.0.113.7  4829 1307`.
2. The user opens Haven, enters the address and the number, and clicks Connect. An address known from the organisation's settings is filled in.
3. Haven opens TLS and notes the SHA-256 of the key the server shows. It does not trust the server yet and sends nothing but the PAKE messages.
4. Both run SPAKE2 (RFC 9382, P-256) with the number as the password. The key fingerprint, the address and the protocol version are part of the transcript. Both must confirm.
5. Only then does Slyyd send the device token, and Haven stores the token and the fingerprint. If a key was swapped, the confirmation fails and nothing is stored.
6. From there on everything stays as in 0005 and 0018: pin, roles, device list, revoke.

**Limits**

- 8 digits, random, single use, in memory only, never in a log.
- 5 wrong attempts void the number. The chance to guess it is 1 in 20 million.
- One number at a time; a new one replaces the old one.
- Valid for 60 minutes instead of 10. This needs approval.

## MITM risk

| Path | Risk | Why |
| --- | --- | --- |
| Someone between Mac and DART | Low | The fingerprint is part of the proof, and a wrong guess uses up an attempt |
| Number overheard or forwarded | Medium, as in 0005 | Whoever has it can use it before the user does. Single use, and the DART shows each new device |
| User is given a false address and number | Medium, as in 0005 | No method on the Mac can detect this. Haven shows the address before it connects |
| Attacker uses up the 5 attempts | Low, a nuisance | The admin issues a new number. Attempts are also limited per address |
| Error in the cryptography | High until reviewed | No own implementation of SPAKE2 without an outside review; prefer a reviewed library |

## Consequences

- Slyyd: the PAKE and one pairing method before authentication. Haven: the same, and two input fields.
- `racp.v1` and `haven.v1` get additions. Old codes stay valid.
- Size is not measured: Slyyd's budget is in 0013, and Haven's disk image may have 250,000 bytes and is at 245,193. **This may not fit** and has to be tried first.
- `spki_next` is not part of the number. Slyyd sends it after the confirmation.

## Rollout

1. Publish `slyyd pair` from 0016 and install it on the DARTs. This ends the restart, without any change in Haven.
2. Trial of SPAKE2 in Slyyd and Haven: size, library, licence.
3. Security review, then the build.

## To decide

1. The method: PAKE, or the 32-character code if the PAKE does not fit.
2. Valid for 60 minutes, or 10 as today.
3. Who reviews the security.
