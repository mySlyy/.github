# 0016 One short pairing code, issued while Slyyd runs

Status: proposed · Date: 2026-12-28 · Amends: 0005 (P7: a second form of the code) · Closes: none

## Context

- Today's pairing code is the JSON object of 0005: `{"slyy":1,"url","token","exp","spki","spki_next"}`. For a 13-character host name that is 254 characters with braces and quotes. People copy it incompletely, and chat programs change its quotes.
- An ordinary user should paste one string, see which server it belongs to, and confirm.
- Every DART is independent. There is no service that knows all DARTs, and pairing must not need one.
- Slyyd issues codes in two ways: `--pair` at start, which interrupts every connected user, and `device/issuePairing`, which needs a paired `owner` device. An operator on the server has only the restart.
- What must stay: WebPKI certificate for the host name, SPKI pin checked before the token is sent, single use, at most 10 minutes, role ceiling, hashes only on the server, device list and revoke.

## Part 1: the code

### Options

| Option | Length (13-character host) | Verdict |
| --- | --- | --- |
| Bare UUID | 36 | Does not say which DART it belongs to. Needs a central directory that sees every pairing, and is a single point of failure for all customers. Rejected |
| Host name and secret in clear, `host/secret` | about 40 | Chat programs turn it into a link and open it, which sends the secret to a web server log. No pin, so the first connection rests on WebPKI alone: weaker than 0005. Rejected |
| Host name and secret; the server proves its key with a MAC made from the secret | about 52 | Keeps the pin, but adds a protocol step before authentication, on both sides. More to build and to review for 25 characters less. Rejected |
| **A: packed code, sizes of 0005 unchanged** | **164** | **Recommended.** Everything Haven needs is inside: address, token, expiry and both pins at full length. No additional request, no new endpoint, no change to `racp.v1` |
| A1: the same bytes in base58 | 168 | Without `-` and `_`, so a double click selects all of it and no chat program formats it. Needs long division in three programs. Not chosen: Haven's window repairs what mail and chat programs usually change, and the checksum finds the rest |
| A2: packed code, 128-bit token and pin | 77 | Half as long, but it shortens two security values, and the next key's pin would need a new field in `racp.v1`. Nobody types the code, so the length matters little. Rejected |

### Decision (proposed): option A

`slyy_` followed by unpadded base64url of:

| Bytes | Field |
| --- | --- |
| 1 | format version, `1` |
| 1 | number of pins, `1` or `2` |
| 4 | expiry, Unix seconds, big endian |
| 32 | random token |
| 32 | `spki`: SHA-256 of the current key's SPKI |
| 0 or 32 | `spki_next`: SHA-256 of the next key's SPKI |
| 1 to 259 | host name, lower case ASCII, with `:port` only if it is not 443 |
| 4 | CRC-32 (as in zip and PNG) of everything before, big endian |

For a server without a next key and a 13-character host name that is 121 characters.

- **Meaning.** The code stands for `wss://<host>/v1/racp/ws`, the pairing token `ppt1.<base64url of the 32 bytes>` and the pins. From there on pairing runs as in 0005, unchanged. There is no short form for a connection without TLS.
- **Same strength.** Token entropy, both SPKI hashes, single use, lifetime and the checks before the token is sent are those of the JSON object. What Haven stores after pairing is identical, so an older Haven can read it after a rollback.
- **Checksum.** It finds incomplete copies before anything is sent. It is no protection against a forged code, and nothing relies on it as one.
- **Confirmation.** Haven shows the server name, its port if it is not 443, and the time left, and connects only after the user confirms. A forged code can name any server, as it can today; the visible name is the protection. So a name in another alphabet is shown in its `xn--` form, because its letters can look like those of a well-known name.
- **Unknown version, incomplete, expired:** three different messages, all before a connection. The version byte and the CRC keep their place in every later version, so that an older Haven can say "newer version". Used and unknown codes stay indistinguishable for the client, as today.
- **Old codes.** Haven keeps accepting the JSON object, and the bare `ppt1.` token with a URL. Slyyd still prints the JSON object at start and with `--json`; the mobile apps scan it.
- **Secrets.** A short code is a secret for its lifetime. It is never written to a log, an error message or a URL. `slyy_` gives secret scanners something to look for.

## Part 2: issuing a code while Slyyd runs

### Options

| Option | Verdict |
| --- | --- |
| `--pair` at start (today) | Interrupts all users and voids the other unused codes. Stays for the first start |
| Signal, code written to a file | No roles or lifetime, no answer on failure, and the secret lands on disk. Rejected |
| `owner` device credential kept on the server for a script | A permanent and powerful secret in place of a short-lived one. Rejected |
| HTTP endpoint on loopback | Every local process can reach it, the agent's user included, so it needs a secret of its own. Rejected |
| **B: command `slyyd pair`, over a socket in the data directory** | **Recommended** |

### Decision (proposed): option B

- `slyyd pair --data-dir <dir> [--roles controller,approver] [--minutes 10] [--json]` prints the code to standard output and nowhere else. The pins are those of the key served at that moment.
- Slyyd listens on a Unix socket in its data directory (directory 0700, socket 0600) and also asks the kernel who is connecting. Only its own user and root are served. The agent's user is refused by both.
- The socket answers this command and the one of part 3, and nothing else. Nothing of it is reachable from the network.
- Limits are the ones that exist: at most 10 minutes, at most 32 unused codes, single use. The audit log records `pairing.issued` with `by: "local"`, roles and expiry, never the code.
- The default of this command is 10 minutes, the maximum of 0005, because the code usually has to reach another person first. Codes from `--pair` at start and from `device/issuePairing` keep their default of 5 minutes.

## Part 3: removing a device on the server

When a computer is lost, its device token has to stop working. `racp.v1` has `device/list` and `device/revoke`, but only for a device with the role `owner`, and no program offers them today. An operator on the server cannot remove a device at all.

| Option | Verdict |
| --- | --- |
| Leave it to a later settings screen for `owner` devices | Right for owners, and still to be built. Until then a lost computer keeps its access |
| Edit the device registry by hand | Needs a stop of Slyyd, which interrupts everybody, and a mistake loses all pairings. Rejected |
| **C: command `slyyd devices`, over the socket of part 2** | **Recommended** |

- `slyyd devices --data-dir <dir>` prints the paired devices: id, time of pairing, last use, roles, name. No token and no hash.
- `slyyd devices --data-dir <dir> --remove <device id>` does what `device/revoke` does, through the same code: the token stops working, open connections close with 4401, running work of the device stops. Only a complete id is accepted, one at a time. The other devices keep their connections.
- The same users as in part 2 are served. Whoever can use the socket can already create an `owner` device with `slyyd pair --roles owner` and revoke with that, so the command gives nobody a power they did not have.
- The audit log records `device.revoked` as today, with `by: "local"`.
- Every Haven pairs with the name "Slyy Haven", so the times tell the devices apart. Sending the name of the Mac would be easier to read, but it often holds a person's name; that is a separate decision.
- Slyyd grows by 4,640 bytes, to 786,880.

## Several DARTs

- A code names its own DART. Two customers' servers share nothing, and neither learns about the other.
- A code from one DART is useless at another: the name, the pin and the token are all different.
- Haven keeps one DART per OS user (0005, P6). Pairing with a second one replaces the first after confirmation. Several at once is a separate decision.

## Consequences

- Slyyd: the encoder, the socket and the command. 17 kB more, 782 kB of 1024 kB.
- Haven: a decoder in `haven-core` and one in the window, which shows the server name before connecting. The decoder adds 1 kB to `havend`, and compiling its audit writer once instead of twice takes 1.1 kB away.
- Mobile and desktop: nothing now.
- Rollout: Haven first, then the short form. An older Haven refuses it as "not a pairing code"; `--json` serves it.

## Shared interfaces that need approval

| Where | Change |
| --- | --- |
| 0005, P7 and `docs/slyyd/spec.md`, D1 | the short form as a second form of the code |
| `haven.v1`, `LinkPairParams.code` | description and example only. Type, limit of 2048 characters and errors stay |
| Slyyd's command line | `slyyd pair` and `slyyd devices` with their options |
| Slyyd's audit log | `pairing.issued` gains `expiresAt` and the value `by: "local"`; `device.revoked` gains the value `by: "local"` |
| `racp.v1` | none |

## Open for the decision

1. Option A, the short form.
2. Option B, the local command.
3. Option C, removing a device with it. Parts 1 and 2 do not depend on it.
