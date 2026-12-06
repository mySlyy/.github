# Brief: Slyy Haven (the device conduit)

Agent brief. As of 2026-12-05. Repo [mySlyy/slyy-haven](https://github.com/mySlyy/slyy-haven),
Rust, **macOS only** (ADR [0011](../adr/0011_macos_only_v1.md)), **no tray app** (ADR [0009](../adr/0009_haven_without_tray.md)): one signed, notarized `havend` that
installs itself as a launch agent. HEAD `edff3cc`, version 0.1.0, untagged. Install guide:
`docs/install_macos.md`. The hub wins on anything cross-repo (ADR [0001](../adr/0001_architecture_home.md)).

## What it is

The only path from a Slyy app to the user's DART (ADR [0003](../adr/0003_all_clients_through_haven.md)). Apps speak haven.v1 over a local
NDJSON socket; Haven speaks RACP v1 to Slyyd over WSS 443. It runs no model and no agent loop, and
holds exactly one secret: its own `pdt1.` device token, in the Keychain.

| Crate | Role | Platform |
| --- | --- | --- |
| `crates/haven-core` | JSON, JSON-RPC/NDJSON, HTTP/1.1, RFC 6455 WS, SHA-1/SHA-256/base64, grants, generated types. **Zero dependencies, platform-free.** Also Slyyd's shared dependency (ADR [0013](../adr/0013_slyyd_size_budget.md)) | any |
| `crates/havend` | The daemon, and the `haven` CLI via `argv[0]`. All OS code lives here | macOS |

## State: what works, what does not

| Area | State |
| --- | --- |
| haven.v1 server | `haven/initialize`, `models/list`, `grants/{request,list,decide,revoke}`, `config/{get,set}`, `chat/stream`, `chat/cancel`, `link/{pair,status,unpair}`; notifications `grants/decided`, `chat/delta`. Dispatch table: `crates/havend/src/server.rs:199-299` |
| RACP link (phase 3) | **Shipped** in PR #8 / `aca5367`: own WS client (`haven-core/src/ws.rs`), OS TLS, SPKI pin with `spki`/`spki_next` rotation checked *before* the token is sent (`haven-core/src/link.rs:177-198`), `pdt1.` bearer on the upgrade, subprotocol `pi-racp.v1.jsonrpc`, backoff 1 s→60 s, 25 s pings, close code 4401 = revoked. State machine `Link::run()` at `havend/src/link.rs:647-685` |
| `assist/*` | **The gap.** `assist/run|cancel|confirm`, `assist/event` and the server request `app_tools/call` are generated into `haven-core/src/proto.rs` but have **no dispatch arm** in `server.rs`, so they return `-32601`. Mailr maps that to "Ask Haven is not available yet" |
| `link/changed` | Declared in the schema, **never emitted**. No sender exists |
| `chat/stream` | Grant-checks, then needs RACP `completion/stream` in the DART ([specs/001](../../specs/001_racp_one_shot_completion.md)), which does not exist yet |
| Device key | A bearer token only. No Secure Enclave keypair, no DPoP - deferred to v1.x (ADR [0005](../adr/0005_haven_slyyd_link.md)) |

Grants: `grants/request` → Granted / Denied (24 h cooldown) / Ask; pending capped at 64, TTL 1 h;
decisions persisted to `grants.json` (0600, atomic rename) **before** being applied and before
waiters are notified. "Haven only" methods require Haven's own signed binary.

## Your next job (B4-assist, after B3)

1. Dispatch `assist/run|cancel|confirm` in `server.rs`. Types already exist - do not hand-edit
   `proto.rs`.
2. Map to RACP per [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md) (its mapping table): `assist/run` → `session/create {agent, app,
   ephemeral: true}` + `tools/advertise` (controller profile, names `mailr__*`) +
   `turn/start {appContext}`; `item.completed {proposal}` → `assist/event proposal`; `session/event` →
   `assist/event`; the `tool/execute` server request → `app_tools/call` and the answer back;
   `assist/confirm` → `approval/respond {allow-once}`; `assist/cancel` → `turn/cancel`.
3. Haven owns the case translation: RACP camelCase ↔ haven.v1 snake_case, and RACP
   `{result, isError}` ↔ haven.v1 `{content, is_error}`.
4. Gate `app_tools/call` on the app having initialized with `capabilities.app_tools`, and expect a
   call to arrive **before** the `assist/run` response. Time out at 30 s, cap by
   `max_message_bytes`, drop calls for runs that ended.
5. Emit `link/changed`.

Also outstanding: delete the Linux backends and restructure CI (B7, ADR [0011](../adr/0011_macos_only_v1.md)). Note the trap -
once `tls/linux.rs` and the libsecret backend are gone, `havend` no longer builds for Linux, so
the ubuntu job's `cargo test --workspace`, `cargo build --release`, `size-check.sh` **and its
`--workspace --all-targets` clippy** all stop working there. Scope the ubuntu clippy to
`-p haven-core` (or keep only the `--target aarch64-apple-darwin` pass) and move the rest to the
macOS job. The `fuzz` job is unaffected: it only fuzzes `haven-core`.

## Repo rules (do not violate)

- **No serde, no tokio, no rustls, no regex, no chrono.** `deny.toml` bans them. Concurrency is
  threads. OS TLS via `dlopen`, own WebSocket code.
- **Size and memory are gates, not goals:** `size-check.sh` fails above 512 KB (macOS arm64
  447 KB unsigned on 2026-12-05); `footprint_check.py` gates memory at 2 MB idle / 2.3 MB after 5
  connections on CI (Mac: 1.46 / 1.65 MB). The signature check runs in a child process.
- Generated files (`proto.rs`, `racp.rs`) come from the hub schema via `gen_contracts.py`.
  Re-vendor the schema and bump `contracts/hub_ref` instead of editing them.
- Every hand-written parser on a trust boundary gets a fuzz target; there are five
  (`json`, `rpc`, `http`, `grants`, `ws`).

## Build and test

```sh
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo build --release                       # target/release/havend
HAVEN_SOCKET=/tmp/h.sock target/release/havend &
haven status | doctor | grants list | pair '<code>'
```

## Known-stale in this repo

`docs/spec.md`'s requirement table still marks L1-L3 and M1-M2 as "Phase 3" (future). They
shipped. `README.md` is right; fix the spec table. [`docs/CRIE/2026-11-29.md`](https://github.com/mySlyy/slyy-haven/blob/main/docs/CRIE/2026-11-29.md) is fully resolved
(all items closed 2026-12-04), and its C1/C2 dual-platform identity problem disappears with
ADR [0011](../adr/0011_macos_only_v1.md).

## Sources

- Haven analysis session: https://claude.ai/code/cshk_01QvF398xWEdnYLymxqMEYzx7p1nUc8THcNTV4pbgUYT6E
- Spec page (spec, build plan, CRIE review): https://claude.ai/artifact/VJs8JiHLpNo2aT6z4j8ZZG
