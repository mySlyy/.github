# Handoff: Slyy Haven

As of 2026-11-29. Repo [mySlyy/slyy-haven](https://github.com/mySlyy/slyy-haven), Rust. No tray app since 2026-12-05 (ADR 0009); current state in the repo's README and `docs/`.

## State

| Item | Value |
| --- | --- |
| `main` | `369afcb` merge of PR #1 (phase 2: local broker, per-app grants, app identity; Haven holds no secrets) |
| Version | 0.1.0, untagged |
| Crates | `haven-core`, `havend` (daemon + `haven` CLI) |
| Size | release `havend` 459,720 B on Linux x86-64 (rustc 1.97) |
| haven.v1 methods (server) | `haven/initialize`, `models/list`, `grants/request`, `grants/list`, `grants/decide`, `grants/revoke`, `config/get`, `config/set`, `chat/stream`, `chat/cancel`; notifications `grants/decided`, `chat/delta` |
| Phase 3 (RACP client to Slyyd) | not built; `chat/stream` returns `SLYYD_UNAVAILABLE` after the grant check |

## CRIE review 2026-11-29 (repo-level, from the Haven spec page)

Top 5, all small:

1. I1: weak writers for pending requests, send `grants/decided` after unlocking, socket write timeout. Fixes E1 (one stuck app hangs the daemon) and E2 (pending requests leak fds). +352 B.
2. E3: cap JSON object members at 1024 (O(n²) duplicate-key check: 2.6 MB → 71 s). +16 B.
3. R1: pending requests in a `Vec` instead of `HashMap`. −12,504 B.
4. C1 + C2: "only Haven may decide" keyed on executable path (any same-user process can approve itself; breaks after atomic update on Linux). Use the macOS signing identifier; resolve own path once.
5. C6/C7 + E9: provider-era leftovers in README/comments ("owns API keys", Ollama, Anthropic/OpenAI); three size targets (1.25 MB / 825 KB / 1 MB); prebuilt cargo-fuzz, lint the macOS target.

Full table (C1-C10, R1-R6, I1-I5, E1-E10) stays in the spec page's "CRIE review" tab until copied to `slyy-haven/docs/CRIE/`.

Phase-3 notes from the review: WS handshake needs SHA-1 + base64 (1-2 KB); `write_request` hard-codes `Connection: close`; one I/O thread with a write queue for many apps on one connection; SecureTransport has no TLS 1.3 (P13: Network.framework could also give the WebSocket).

## Touch points with the other repos

| Topic | State |
| --- | --- |
| haven.v1 schema | Written in hub (`contracts/haven/v1`); havend to generate from it (B1) and add `chat/cancel`, `stream_id` |
| RACP client | Phase 3; P2, P5, P6, P7 decided (ADR 0005): pair by QR, `pdt1.` in OS keystore, SPKI pins incl. rotation, state `repair_needed`; `chat/stream` → RACP `completion/stream` (specs/001). Needs a Slyyd to talk to (B3) |
| App identity | C1 (Haven CRIE) and P14 are the same fix; P14 decided (ADR 0005): one Team ID + app group, identity by signing identifier |
| Spec + build plan | Still only in the claude.ai page; ADR 0001 says move to `slyy-haven/docs/` (not done) |

## Open, for the unified session

1. Fix Haven CRIE top 5 (repo-local, no cross-repo dependency). Also: strip format/bidi characters (Unicode Cf) from the app name, not only control chars (`server.rs` `initialize`); consent sheet leads with the verified app key.
2. Move spec, build plan and CRIE tab into `slyy-haven/docs/`.
3. Phase 3 after U-A3 / U-A4 (Slyyd endpoint and device credential decided).
4. haven.v1.1 (ADR 0008): serve `assist/*`, send `assist/event`, call apps with `app_tools/call` (30 s timeout, size cap, only tools listed in the run, names `<agent>__*`); map to RACP per the ADR table (B4).

## Sources

- Haven analysis session: https://claude.ai/code/cshk_01QvF398xWEdnYLymxqMEYzx7p1nUc8THcNTV4pbgUYT6E
- Spec page (tabs: spec, build plan, CRIE review 2026-11-29): https://claude.ai/artifact/VJs8JiHLpNo2aT6z4j8ZZG
