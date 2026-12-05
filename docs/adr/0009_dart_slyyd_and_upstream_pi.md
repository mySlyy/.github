# 0009 The DART is `slyyd` (≤ 1 MB, host-core inside) + upstream pi

Status: accepted · Date: 2026-12-05 · Closes: U-C10, A6 · Amends: 0004, 0003 (who calls models), 0008 (where profiles live) · Spec: [`../slyyd/spec.md`](../slyyd/spec.md)

## Context

- ADR 0004 seeds Slyyd from host-core and moves Pi-Host along, one image. It left the size, the RACP server's language and the shape of Pi-Host open.
- As built (slyy-desktop `main@d43bcfbb0`): host-core is 13.2 MB (tokio, rustls + ring, bundled SQLite, serde_json); `--gateway` is only a TLS relay. Pairing, devices, roles and the RACP server are TypeScript in `packages/racp`, `packages/agent-host`, `apps/pi-host`, around patched pi.
- Architecture docs still had workspace runners and a Node Pi-Host that calls the model providers.
- Upstream pi (`earendil-works/pi`, 1.8.0) can be driven fully from outside: `--mode rpc` (JSONL over stdio), `mcp.json` (MCP over streamable HTTP), `models.json` (custom provider `baseUrl` / `apiKey`), `--tools`, `--system-prompt`, `--session-dir`. It asks no approval before tool calls; its docs name the OS boundary as the sandbox.

## Decision

1. The DART runs exactly two programs: **`slyyd`** and **pi**. No workspace runners, no Node RACP server, no other services.
2. **host-core is part of `slyyd`**: one Rust binary.
3. **`slyyd` ≤ 1 MB** (stripped release build, per architecture), CI size gate from the first PR, as in Haven.
4. **pi is upstream `earendil-works/pi`, unmodified, a 100 % swappable drop-in.** Version pinned per image, listed in `compat/matrix.toml`. `slyyd` drives it only through public interfaces: CLI flags, `--mode rpc`, `mcp.json`, `models.json`, prompt files. No fork, no patches, no Slyy extensions in pi. An upgrade is a package swap after the RPC contract test passes.
5. Everything Slyy adds on the server lives in `slyyd`: front door, devices + pairing, RACP server (ported from the TS reference to Rust), policy + approvals, secrets, metering + audit, a loopback model gateway, a loopback MCP tool server (relayed app tools, data-source tools, propose tool).
6. Only `slyyd` calls model providers. pi reaches them through the model gateway with a per-process token; `slyyd` adds the real key and meters. One-shot `completion/*` (spec 001) is served by the model gateway directly, no pi process (spec S2).
7. Boundary inside the DART: pi runs as its own OS user, no access to `slyyd`'s data, egress loopback only. Tool policy (A6) is enforced outside pi: `slyyd` sets the `--tools` allowlist per profile and serves only allowed MCP tools; every write is an approval-gated `slyyd` MCP tool. App profiles get no built-in pi tools.
8. Agent profiles (ADR 0008, e.g. `mailr`) are `slyyd` config: system prompt file, model class, tool allowlist, MCP tools. The propose tool is a `slyyd` MCP tool.
9. Seeding (spec S1): `slyyd` is seeded from `crates/host-core` with history (ADR 0004), then slimmed under the gate: tokio → threads, rustls / ring → system libssl, bundled SQLite → libsqlite3, serde_json → codec shared with haven-core, desktop-only modules out. The local-only desktop keeps its own host-core and `apps/pi-host` until it can depend on `slyyd` crates (tracked as a transition item, not a third copy).
10. First chain to build: **Mailr → Haven → `slyyd` → pi** (spec build order 1–4).

## Consequences

- "Pi-Host" on the DART now means upstream pi. slyy-desktop's `apps/pi-host` is reference code (behaviour + tests), not shipped to the DART.
- ADR 0004: "Pi-Host moves with Slyyd" becomes "pi is a pinned upstream package in the image"; "desktop takes Pi-Host from slyyd" is dropped. Split and visibility stand.
- ADR 0003: "Pi-Host calls the LLM providers" becomes "`slyyd` calls them; pi only via the loopback model gateway".
- Spec 001 step 3: handler in `slyyd`'s model gateway, not in Pi-Host.
- Workspaces: pi's built-in tools work in the session directory on the user volume as uid `pi`. Separate sandboxes per workspace return only by a new ADR.
- Size forces two codebases for a while (desktop host-core 13.2 MB vs `slyyd` ≤ 1 MB). Shared code moves into `slyyd` crates the desktop can depend on.
- Risk: pi changes its RPC or MCP behaviour. Mitigation: pinned version, contract test per release (spec P5), RACP operations without a pi equivalent answer `CAPABILITY_UNAVAILABLE`.
- MITM: no new network hop. pi ↔ `slyyd` is loopback between OS users with per-process / per-session tokens (low). `slyyd` → providers is verified TLS to allowlisted hosts (low). Haven ↔ `slyyd` unchanged (ADR 0005, low). Prompt injection stays medium (pi has no approvals); mitigated by no built-in tools for app profiles and writes only via approval-gated MCP tools.
