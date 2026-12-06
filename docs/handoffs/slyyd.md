# Brief: Slyyd (`slyyd`, the DART's server)

Agent brief. As of 2026-12-05. Repo [mySlyy/slyyd](https://github.com/mySlyy/slyyd): public,
created 2026-11-29, **still empty** (no commits). Licence will be LGPL-3.0-or-later once seeded
(ADR [0010](../adr/0010_lineage_and_licences.md)). The hub wins on anything cross-repo (ADR [0001](../adr/0001_architecture_home.md)).

Functional spec (draft, from what Haven and Mailr actually send): [`../slyyd/spec.md`](../slyyd/spec.md).

## What Slyyd is

The DART runs exactly two processes: **`slyyd`** and upstream **`pi`** (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md), U-C10).
`slyyd` is the front door (TLS, RACP-WS upgrade checks, throttle), the **RACP v1 server**, the
DART's only credential authority (devices, pairing, secrets), policy and approvals, metering,
audit, and on loopback the model gateway and the MCP tool server for `pi`. `pi` is unmodified,
pinned and swappable; `slyyd` drives it only through `--mode rpc`, `mcp.json` and `models.json`.
Steward, org and audit modes are deferred and not assumed to be this binary.

## Where the code is today (slyy-desktop, reference only)

| Part | Where | Becomes |
| --- | --- | --- |
| Front door | `crates/host-core/src/gateway/` (~1,100 lines): `handshake.rs` ~380 (pure functions over the request head; path, subprotocol, bearer shape ≤ 256 B, Origin allowlist, `Host` match, `/healthz`, no credential in the URL; **its tests are the front door's specification**), `relay.rs` ~200, `config.rs` ~200, `throttle.rs` ~80, `mod.rs` ~240, `tests.rs` ~300 | Kept with history; only `mod.rs` and `relay.rs` rewritten (threads, `haven-core`), `relay.rs` hands frames to the in-process RACP server (ADR [0013](../adr/0013_slyyd_size_budget.md) §7) |
| host-core rest | SQLite, secrets (AES-256-GCM), permissions, audit, usage; 12.8–13.2 MB release binary | Seeded with history, slimmed: desktop-only modules out, deps replaced (ADR [0013](../adr/0013_slyyd_size_budget.md)) |
| RACP server | TypeScript: `packages/racp` (51 ops, `server.ts`, `operations.ts`), `packages/agent-host`, `apps/pi-host` | **Ported to Rust** in `slyyd`; code and tests are the behavioural reference (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) |
| Agent runtime | `packages/agent-runtime`, `pi` patches | Dropped on the DART: upstream `pi` instead |

## Constraints that shape every decision

1. **≤ 1000 kB** (ADR [0013](../adr/0013_slyyd_size_budget.md); plan ~850 KB in `slyyd/spec.md` Size budget). CI size gate from day one.
2. **No async runtime, no Rust TLS stack, no bundled SQLite.** `tokio`, `tokio-rustls`,
   `tokio-tungstenite`, `futures-util`, `rustls`, `ring`, `serde_json`, `rusqlite`, `reqwest`,
   `regex`, `mimalloc` banned in `deny.toml`. Threads; OS `libssl` and `libsqlite3` via `dlopen`;
   `crates/haven-core` from slyy-haven as a pinned git dependency for JSON, HTTP, WS and crypto.
3. **Stable SPKI** for the server key, or Haven's `spki` / `spki_next` pins stop matching (ADR [0005](../adr/0005_haven_slyyd_link.md)).
   Server-side TLS configuration is the highest-risk code here: fuzz target and an integration test
   against a real client before it carries traffic.

## Build order (B3)

1. **Measure first.** Build the gateway as-is in its own crate and record the release size in ADR [0013](../adr/0013_slyyd_size_budget.md).
2. Seed with history (`git filter-repo` on a fresh slyy-desktop clone) from `crates/host-core`; slim it under the gate. Blame must survive.
3. Front door: keep `handshake.rs`, `config.rs`, `throttle.rs`; rewrite the I/O layers.
4. RACP server in Rust (port), then [specs/001](../../specs/001_racp_one_shot_completion.md) `completion/stream|cancel` (Haven's `chat/stream` uses it) with idempotency, 4 streams per device, metering per `app`.
5. `pi` supervisor + RPC mapping (`slyyd/spec.md` P), MCP server, [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md) (`tools/advertise` controller profile, `tool/execute`, proposals, approvals), agent profile `mailr` with a propose tool and no terminal tools (ADR [0007](../adr/0007_terminal_owner_opt_in.md)).
6. CI: vendor `racp.v1.schema.json` + `hub_ref`, `gen_contracts.py verify`, `deny.toml`, size gate at 1000 kB, `LICENSE` (LGPL-3.0-or-later), the slyyd row in [`compat/matrix.toml`](../../compat/matrix.toml). Spec 19 (RACP prose) moves here from slyy-desktop with the seed.

## Decided elsewhere, binding here

ADR [0003](../adr/0003_all_clients_through_haven.md) (all clients through Haven) · 0004 (own repo, seeded from host-core; amended by 0012) ·
0005 (endpoint, pairing, SPKI pins, controller + approver roles) · 0007 (no `terminal` scope by
default; enforced by `slyyd`, which holds the device records) · 0010 (licence; `pi` never edited) ·
0012 (DART = `slyyd` + upstream `pi`) · 0013 (≤ 1000 kB) · [specs/001](../../specs/001_racp_one_shot_completion.md) · [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md).
