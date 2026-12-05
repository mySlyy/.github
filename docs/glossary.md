# Glossary

One name per thing. Use the bold name in new docs and code comments; the others are aliases found in older docs.

| Name | Meaning | Aliases seen |
| --- | --- | --- |
| **DART** | Disposable Agent Runtime: the per-user microVM holding exactly `slyyd`, pi and the user data volume (ADR 0009) | user microVM, user VM, Slyy VM |
| **Slyyd** | One Rust binary (`slyyd`, ≤ 1 MB, host-core inside) in the DART: RACP server, devices, policy, approvals, secrets, model gateway, MCP tool server. Later also steward, org and audit mode | Rust gateway, host-core gateway mode, Slyy Host (slyy-mo README) |
| **Pi-Host** | On the DART: upstream `earendil-works/pi`, unmodified, pinned, run by `slyyd` as `pi --mode rpc`; runs agent loops, calls models only through `slyyd` (ADR 0009). slyy-desktop's `apps/pi-host` is reference code, not shipped | pi, pi-host, `apps/pi-host`, pi sidecar |
| **Agent profile** | `slyyd` config for a pi run: system prompt, model class, tool allowlist, MCP tools (e.g. `mailr`) | Pi-Host agent profile |
| **host-core** | Rust crate in slyy-desktop (13.2 MB) that seeds `slyyd` and is slimmed into it (ADR 0004, 0009) | `pi-desktop-host-core` (package name) |
| **Slyy Desktop** | Desktop app, rebrand of upstream vastsa/PI-Desktop | PI-Desktop |
| **Slyy Haven** | Local device conduit; daemon `havend`, CLI `haven`, tray app `Slyy Haven.app` | Haven, Haven Lite |
| **Haven (Mailr assistant)** | Mailr's "Ask Haven" AI feature, which calls Slyy Haven | Ask Haven |
| **HavenKit** | Haven client library (Swift, TS, Kotlin); on mobile it is Haven itself, embedded in each app | - |
| **Slyy Office** | Office client app; reaches the DART through Haven | - |
| **Edge router** | Stateless SNI-passthrough front door; wakes DARTs | - |
| **Steward VM** | One microVM per team / dept / org space; steward mode | - |
| **Org VM** | One per tenant: directory, connections, push relay | org microVM |
| **AUD VM** | One per tenant, audit only | - |
| **RACP** | Remote Agent Control Protocol: JSON-RPC 2.0 over WebSocket `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc` | - |
| **haven.v1** | App ↔ Haven protocol: JSON-RPC 2.0, NDJSON, local socket | - |
| **Model class** | fast, smart, vision, embed; Slyyd maps to concrete models | - |
| **Space** | user / team / dept / org scope of memory, instructions, artifacts in a git-style graph | - |
| **RC4** | re-cloud admin plane proposed for fleet, policy, cost | - |
| **Gateway desktop build** | Desktop build that talks to a DART, maintained on its own branch | - |
| **Local-only desktop** | Desktop build on `main` with embedded host-core and pi | - |
