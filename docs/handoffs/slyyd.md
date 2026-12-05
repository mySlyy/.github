# Brief: Slyyd (the DART perimeter)

Agent brief. As of 2026-12-05. Repo [mySlyy/slyyd](https://github.com/mySlyy/slyyd): public,
created 2026-11-29, **still empty** (no commits). Licence will be LGPL-3.0-or-later once seeded
(ADR 0010). The hub wins on anything cross-repo (ADR 0001).

## What Slyyd is - and is not

Slyyd is the DART's **perimeter** (ADR 0012). It terminates TLS, vets the RACP-WS upgrade,
throttles credential failures, caps connections and frame size, and pumps frames to Pi-Host's
loopback listener. It stores nothing: no tokens, no SQLite, no session state, and it implements
**no RACP operation**.

It is *not* the RACP server. `packages/racp` inside Pi-Host is, and Pi-Host remains the DART's
only credential authority. Older docs saying otherwise are corrected; if you find another, fix it.
Steward, org and audit modes are deferred and are not assumed to be this binary.

## Where the code is today

In slyy-desktop, `crates/host-core/src/gateway/`, reachable as `pi-desktop-host-core --gateway`:

| File | Lines | What |
| --- | --- | --- |
| `handshake.rs` | ~380 | Pure functions over the parsed request head. Path `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`, bearer shaped `pdt1.`/`ppt1.` ≤ 256 B, Origin allowlist, `Host` match (421 on mismatch), `/healthz`, and a hard refusal of any credential in the URL. Everything else is dropped and never relayed. **Its unit tests are the perimeter's specification** |
| `relay.rs` | ~200 | One loopback RACP-WS connection to Pi-Host per device connection, and the frame pump |
| `config.rs` | ~200 | CLI args; mirrors the RACP constants from `packages/shared/src/racp.ts` and has a test that fails if they drift |
| `throttle.rs` | ~80 | Per-IP auth-failure throttle (429) |
| `mod.rs` | ~240 | Listener, TLS accept, head read, upgrade, connection slots |
| `tests.rs` | ~300 | Integration tests |

## Two constraints that shape every decision here

1. **≤ 1000 kB** (ADR 0013). Today's binary is 12.8 MB because `--gateway` is a flag on all of
   host-core. The fix is a new minimal crate, not a feature flag.
2. **No async runtime, no Rust TLS stack.** `tokio`, `tokio-rustls`, `tokio-tungstenite`,
   `futures-util`, `rustls`, `ring`, `serde_json`, `rusqlite`, `reqwest`, `regex`, `mimalloc` are
   banned in `deny.toml`. Threads, OS TLS, and `crates/haven-core` from slyy-haven as a pinned git
   dependency for JSON, HTTP, WS and crypto.

## Build order (B3, part 1)

1. **Measure first.** Extract the gateway as-is into its own crate and record the release size.
   That number decides how much of the rewrite is actually needed, and it belongs in ADR 0013.
2. Seed with history (`git filter-repo` on a fresh slyy-desktop clone), keeping the five
   `gateway/` files plus `apps/pi-host` and the packages Pi-Host needs (`racp`, `agent-host`,
   `agent-runtime`, `host-runtime`, `shared`). Not all of host-core. Blame must survive.
3. **Keep `handshake.rs`, `config.rs` and `throttle.rs` as they are** - they are runtime-free
   already. Rewrite only the I/O layers (`mod.rs`, `relay.rs`) against threads and haven-core.
   `tests.rs` and `handshake.rs`'s own tests are the acceptance criteria.
4. Server-side TLS against the OS (the DART runs Linux). Keep a **stable SPKI** or Haven's
   `spki`/`spki_next` pins stop matching (ADR 0005). Haven's `tls/linux.rs` is deleted by
   ADR 0011, so this is written fresh - and it is the highest-risk code in the plan. Fuzz target
   and an integration test against a real client before it carries traffic.
5. slyy-desktop consumes Slyyd as a git dependency (pnpm for the TS packages, Cargo for the
   crate), never a third copy. If that re-wiring turns out large, land the seed and leave the
   desktop gateway build disabled - that is B6 and not on chain #1's path.
6. CI: vendor `racp.v1.schema.json` + `hub_ref`, `gen_contracts.py verify`, `deny.toml`,
   `size-check.sh` at 1000 kB, `LICENSE` (LGPL-3.0-or-later), and the slyyd row in
   `compat/matrix.toml`. Move desktop spec 19 (RACP prose) here with the seed.

## Then B3 part 2, in this repo

specs/002 in `packages/racp` (replace the `unavailable("tool relay")` stub at
`operations.ts:336`), the Pi-Host agent profile `mailr` with a propose tool and no terminal tools
(ADR 0007), and `assist/confirm` → `approval/respond {allow-once}` on the existing `ApprovalPort`.
Not in chain #1: `completion/stream` (specs/001) - it serves Haven's `chat/stream`, not
`assist/run`.

One unknown worth scouting before you commit to a design: `TurnStartRequest` in
`packages/agent-host/src/ports.ts` carries **no tool list**, so how the relayed-tool registry
reaches the runtime through `RuntimePort.prompt` is not yet visible from the code. Read
`agent-runtime`'s tool assembly first.

## Decided elsewhere, binding here

ADR 0003 (all clients through Haven) · 0004 (own repo, Pi-Host moves with it) · 0005 (endpoint,
pairing, SPKI pins, controller + approver roles) · 0007 (no `terminal` scope by default; enforced
by Pi-Host, which holds the device records - the perimeter cannot) · 0010 (licence, and leaving
the PI-Desktop merge stream) · 0012 · 0013 · specs/002.
