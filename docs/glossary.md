# Glossary

One name per thing. Use the bold name in new docs and code comments; the others are aliases found in older docs.

| Name | Meaning | Aliases seen |
| --- | --- | --- |
| **DART** | Disposable Agent Runtime: the per-user microVM holding `slyyd`, upstream `pi` and the user data volume, nothing else (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)) | user microVM, user VM, Slyy VM |
| **Slyyd** | The DART's Rust binary `slyyd`: front door (TLS, RACP-WS upgrade checks), RACP v1 server, credential authority, policy and approvals, metering, audit, model gateway and MCP tool server for `pi` (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)); ≤ 1000 kB (ADR [0013](adr/0013_slyyd_size_budget.md)). Steward, org and audit modes are deferred, not "the same binary" | Rust gateway, host-core gateway mode, Slyy Host (slyy-mo README) |
| **Pi-Host** | slyy-desktop's Node host (`apps/pi-host`, `packages/racp`): own code that launches the `pi` sidecar (ADR [0010](adr/0010_lineage_and_licences.md)). Not in the DART: there "Pi-Host" means upstream `pi` only, and the RACP server is ported to `slyyd` (ADR [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)) | pi-host, `apps/pi-host` |
| **host-core** | Rust crate in slyy-desktop. Seeds `slyyd` with history, slimmed to ≤ 1000 kB (ADR [0004](adr/0004_slyyd_own_repo.md), [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](adr/0013_slyyd_size_budget.md)); desktop-only modules stay in slyy-desktop | `pi-desktop-host-core` (package name) |
| **Slyy Desktop** | Desktop app, rebrand of upstream vastsa/PI-Desktop | PI-Desktop |
| **Slyy Haven** | Local device conduit, macOS only (ADR [0011](adr/0011_macos_only_v1.md)); daemon `havend`, CLI `haven` (same binary; no tray app, ADR [0009](adr/0009_haven_without_tray.md)) | Haven, Haven Lite |
| **Haven (Mailr assistant)** | Mailr's "Ask Haven" AI feature, which calls Slyy Haven | Ask Haven |
| **HavenKit** | Haven client library (Swift, TS, Kotlin); on mobile it is Haven itself, embedded in each app | - |
| **Slyy Office** | Office client app; reaches the DART through Haven | - |
| **Edge router** | Stateless SNI-passthrough front door; wakes DARTs | - |
| **Steward VM** | One microVM per team / dept / org space; steward mode | - |
| **Org VM** | One per tenant: directory, connections, push relay | org microVM |
| **AUD VM** | One per tenant, audit only | - |
| **RACP** | Remote Agent Control Protocol: JSON-RPC 2.0 over WebSocket `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc` | - |
| **haven.v1** | App ↔ Haven protocol: JSON-RPC 2.0, NDJSON, local socket. Minor haven.v1.1 adds `assist/*` and `app_tools/call` (ADR [0008](adr/0008_app_assist_on_pi_host.md)) | - |
| **pi sidecar** | In slyy-desktop: the `@earendil-works/pi-*` npm packages, pinned and patched, run by Pi-Host's `AgentSidecar`. On the DART: upstream `pi`, pinned, unmodified, driven by `slyyd` over `--mode rpc` (ADR [0010](adr/0010_lineage_and_licences.md), [0012](adr/0012_dart_is_slyyd_and_upstream_pi.md)). Never vendored source | `pi`, earendil-works/pi |
| **haven-core** | Haven's dependency-free Rust crate (JSON, JSON-RPC, HTTP, WS, crypto, grants). Platform-free, and Slyyd's shared dependency (ADR [0013](adr/0013_slyyd_size_budget.md)) | - |
| **Relayed tool** | A tool the Host advertises into a session but executes on the client over `tool/execute`. Owner profile = a desktop's MCP / plugin tools; controller profile = one app run's `<agent>__<tool>` tools ([specs/002](../specs/002_racp_session_scoped_relayed_tools.md)) | app tool |
| **Model class** | fast, smart, vision, embed; Slyyd maps to concrete models | - |
| **Space** | user / team / dept / org scope of memory, instructions, artifacts in a git-style graph | - |
| **RC4** | re-cloud admin plane proposed for fleet, policy, cost | - |
| **Gateway desktop build** | Desktop build that talks to a DART; `main` since desktop PR #7 (C5) | - |
| **Local-only desktop** | Desktop build on `main` with embedded host-core and pi | - |
