# Glossary

One name per thing. Use the bold name in new docs and code comments; the others are aliases found in older docs.

| Name | Meaning | Aliases seen |
| --- | --- | --- |
| **DART** | Disposable Agent Runtime: the per-user microVM holding Slyyd, Pi-Host, workspace sandboxes and the user data volume | user microVM, user VM, Slyy VM |
| **Slyyd** | The DART's Rust **perimeter**: TLS, RACP-WS upgrade checks, frame relay. Stores nothing and implements no RACP operation (ADR 0012); ≤ 1000 kB (ADR 0013). Steward, org and audit modes are deferred, not "the same binary" | Rust gateway, host-core gateway mode, Slyy Host (slyy-mo README) |
| **Pi-Host** | The Node host behind Slyyd: RACP v1 server, agent runs, model calls, and the DART's credential authority. Own code; it *launches* the `pi` sidecar, it is not `pi` (ADR 0010) | pi-host, `apps/pi-host` |
| **host-core** | Rust crate in slyy-desktop. Its `src/gateway` becomes Slyyd (ADR 0004, 0012); the rest stays desktop-local | `pi-desktop-host-core` (package name) |
| **Slyy Desktop** | Desktop app, rebrand of upstream vastsa/PI-Desktop | PI-Desktop |
| **Slyy Haven** | Local device conduit, macOS only (ADR 0011); daemon `havend`, CLI `haven`, tray app `Slyy Haven.app` | Haven, Haven Lite |
| **Haven (Mailr assistant)** | Mailr's "Ask Haven" AI feature, which calls Slyy Haven | Ask Haven |
| **HavenKit** | Haven client library (Swift, TS, Kotlin); on mobile it is Haven itself, embedded in each app | - |
| **Slyy Office** | Office client app; reaches the DART through Haven | - |
| **Edge router** | Stateless SNI-passthrough front door; wakes DARTs | - |
| **Steward VM** | One microVM per team / dept / org space; steward mode | - |
| **Org VM** | One per tenant: directory, connections, push relay | org microVM |
| **AUD VM** | One per tenant, audit only | - |
| **RACP** | Remote Agent Control Protocol: JSON-RPC 2.0 over WebSocket `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc` | - |
| **haven.v1** | App ↔ Haven protocol: JSON-RPC 2.0, NDJSON, local socket. Minor haven.v1.1 adds `assist/*` and `app_tools/call` (ADR 0008) | - |
| **pi sidecar** | The `@earendil-works/pi-*` npm packages, pinned and patched, run as a child process by Pi-Host's `AgentSidecar`. A dependency, never vendored source (ADR 0010) | `pi`, earendil-works/pi |
| **haven-core** | Haven's dependency-free Rust crate (JSON, JSON-RPC, HTTP, WS, crypto, grants). Platform-free, and Slyyd's shared dependency (ADR 0013) | - |
| **Relayed tool** | A tool the Host advertises into a session but executes on the client over `tool/execute`. Owner profile = a desktop's MCP / plugin tools; controller profile = one app run's `<agent>__<tool>` tools (specs/002) | app tool |
| **Model class** | fast, smart, vision, embed; Slyyd maps to concrete models | - |
| **Space** | user / team / dept / org scope of memory, instructions, artifacts in a git-style graph | - |
| **RC4** | re-cloud admin plane proposed for fleet, policy, cost | - |
| **Gateway desktop build** | Desktop build that talks to a DART; `main` since desktop PR #7 (C5) | - |
| **Local-only desktop** | Desktop build on `main` with embedded host-core and pi | - |
