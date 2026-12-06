# Client conduit: apps → Haven → Slyyd

How user-facing apps on a device reach their DART. As of 2026-11-28.
Component detail (size budget, CLI, build phases) stays in [mySlyy/slyy-haven](https://github.com/mySlyy/slyy-haven).

## Decided

| Topic | Decision |
| --- | --- |
| Where Slyyd runs | In the user's DART, reached through the edge router (TLS / SNI passthrough); wakes on connect (~1 s cold) |
| Where Haven runs | On the user's devices; the only conduit for Mobile, Desktop, Mailr, Shot and Slyy Office (ADR [0003](../adr/0003_all_clients_through_haven.md)). Desktop OSes: shared daemon `havend`. Mobile: HavenKit inside each app (P3) |
| Haven's peer | Slyyd only. The DART's other process, upstream `pi`, is driven by `slyyd` over stdio and is replaceable; Haven never reaches it (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) |
| Wire to DART | RACP v1 over WSS 443 (`contracts/racp/v1`). `slyyd` ↔ `pi` RPC never leaves the VM |
| Wire to apps | haven.v1: JSON-RPC 2.0, one message per line, local socket mode 0600 (`contracts/haven/v1`) |
| Credentials | Haven's only secret is its device token, in the OS keystore (ADR [0005](../adr/0005_haven_slyyd_link.md)). Slyyd holds provider keys and MCP credentials. Mailr holds its own mail passwords and Google / Microsoft OAuth |
| Model calls | Apps ask for a class (fast, smart, vision, embed); Haven forwards `chat/stream` to Slyyd; Slyyd maps class → model and calls the provider |
| Agent runs | In the DART: upstream `pi`, driven by `slyyd` (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)). Desktop (gateway build) is a front end; Haven passes its agent traffic through opaquely, all-or-nothing grant per app |
| Write confirms | Shown in Slyy Desktop. Mailr's own automation rules stay in Mailr |
| Caller identity | From the OS (socket peer uid; macOS audit token → code signature vs Slyy Team ID), never from request fields |
| Local files for agents | One-way sync desktop → DART of folders the user picks; read-only mirror; files > 25 MB skipped |
| OpenAI-compatible endpoint | Dropped |
| Desktop offline | DART runs continue; write confirms wait; Desktop catches up on reconnect |

## Haven ↔ Slyyd authentication

| Option | How | Strength | Weakness | Size |
| --- | --- | --- | --- | --- |
| A. Device mTLS | Device key, short-lived client cert from VM | Strongest | Breaks if TLS is terminated; needs a CA on the VM | ~20 KB |
| B. Slyy account OAuth (bearer) | PKCE sign-in, short-lived token | Simplest | Stolen token works anywhere until expiry | ~0 |
| **C. B + DPoP (recommended)** | Token bound to non-exportable Secure Enclave / TPM key; each request signed | Stolen token useless; works through proxies; per-device revoke | One ECDSA signature per request | ~15 KB |
| D. Pasted API key | Manual | Trivial | Weak, no binding | ~0 |
| E. Network tunnel | WireGuard-style | Any protocol | Far over Haven's 1 MB cap | MBs |

Recommendation C, with Slyyd's certificate pinned. Reverse direction (write confirms, sync control): Haven keeps one outbound authenticated stream open; the VM never dials the device.
Decided (ADR [0005](../adr/0005_haven_slyyd_link.md)): v1 uses the RACP `pdt1.` bearer paired by QR, kept in the OS keystore, with SPKI pins (current + next key) from the QR; option C (DPoP) is the v1.x hardening step.

## Slyyd today (slyy-desktop, 2026-11-28)

Reference code only. The DART does not run it: `slyyd` is seeded from host-core and ports the RACP server below to Rust; upstream `pi` replaces the sidecar (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](../adr/0013_slyyd_size_budget.md)).

- host-core (Rust) owns SQLite, tools, permissions, secrets, plans; runs no agent, calls no model. Agent loop and model calls live in the Node pi sidecar (`packages/agent-runtime`).
- `apps/pi-host` bundles host-core + sidecar headless and serves RACP ([ADR 0284](https://github.com/mySlyy/slyy-desktop/blob/main/docs/adr/0284-headless-runtime-boundary.md), [0285](https://github.com/mySlyy/slyy-desktop/blob/main/docs/adr/0285-racp-ws-transport.md)): sessions, turns, `session/event` streams with cursors, `approval/request|respond`, workspace tools. Auth: bearer device tokens `pdt1.` minted by single-use pairing tokens. Loopback only today (SSH port forward).
- host-core speaks only stdio JSON-RPC to a trusted parent (ADR [0011](../adr/0011_macos_only_v1.md), 0205). A network API for Slyyd: decided in hub ADR [0004](../adr/0004_slyyd_own_repo.md) + 0005 (P5).
- No raw model-completion call on any wire; `completeOneShot` exists only in Electron Main. Mailr and Shot need one: RACP `completion/stream` ([specs/001](../../specs/001_racp_one_shot_completion.md), accepted 2026-11-30).

## Flows (v1)

1. First use (Shot): `haven/initialize` → identity from socket peer → `grants/request {classes:["vision"]}` → `pending` → user decides with `haven grants approve|deny` (no tray, ADR [0009](../adr/0009_haven_without_tray.md)) → `grants/decided`.
2. Model call (Mailr summarises): `chat/stream {class:"fast"}` → grant check → RACP to Slyyd (wakes DART) → deltas back as `chat/delta`.
3. Agent write (Desktop sends a mail): session via pass-through → `pi` calls `slyyd`'s write tool → `slyyd` holds the call, approval request → Haven relays to Desktop → user approves → Slyyd sends with user's credentials.
4. Folder sync: user picks folder in Haven → watch, hash, upload ≤ 25 MB → read-only mirror on the DART's data volume, exposed to `pi` sessions by `slyyd`.
