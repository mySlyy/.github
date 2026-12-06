# 0013 Slyyd ships under 1000 kB: no async runtime, OS TLS, shared `haven-core`

Status: accepted · Date: 2026-12-05 · Closes: - · Depends on: [0012](0012_dart_is_slyyd_and_upstream_pi.md) (DART = `slyyd` + upstream `pi`; `slyyd` is the RACP server) · Plan: `slyyd/spec.md` Size budget (~850 KB)

## Context

Slyyd must ship under **1000 kB** per architecture. Today it cannot:

| Fact | Source |
| --- | --- |
| Today's Slyyd binary is **12.8 MB** | slyy-desktop `Cargo.toml` `[profile.release]` comment: fat LTO cut it "19.5 MB -> 12.8 MB on macOS arm64", already stripped |
| `--gateway` is a flag on that binary, not a binary | `gateway/mod.rs`: `pi-desktop-host-core --gateway` |
| The gateway code is small | `config.rs` + `handshake.rs` + `relay.rs` + `throttle.rs` + `mod.rs` = ~1,100 lines |
| The dependency floor is the cost | host-core pulls `tokio` (full), `tokio-rustls`, `tokio-tungstenite`, `futures-util`, `httparse`, plus `rusqlite` (bundled), `reqwest`, `ring`, `regex`, `serde_json`, `mimalloc` |
| 1000 kB is reachable without that stack | `havend` ships at **459,720 B** with `libc` as its only dependency |

An extracted gateway crate that keeps `tokio` + `rustls` + `tungstenite` was estimated at roughly
2.5-4 MB (`rustls` with `ring` alone exceeds 1 MB). That estimate is from the dependency set, not
a measurement - **the first task under this ADR is to measure it on the Mac** and record the
number here, so the decision rests on data.

Haven already solved the same problem, and its solution is platform-free: `crates/haven-core` has
zero dependencies and contains `http.rs` (HTTP/1.1 head parse and write, 281 lines), `ws.rs`
(RFC 6455 framing, 385), `crypto.rs` (SHA-1, SHA-256, base64, 253) and `json.rs` (517). Each
parser already has a fuzz target. The hub CRIE of 2026-11-29 declined to share this code because
"budgets differ, no shared runtime crate"; with Slyyd at 1000 kB the budgets now match and that
reasoning no longer holds.

## Decision

1. **Hard budget: the `slyyd` release binary is ≤ 1000 kB** (1,024,000 B) per architecture.
2. **Slyyd is host-core slimmed, not host-core with a flag.** It is seeded from `crates/host-core`
   with git history (ADR [0004](0004_slyyd_own_repo.md) keeps blame), then cut to the cap: desktop-only modules (window,
   keyboard, computer use, data relocation, plugin UI) leave, and the dependencies below are
   replaced. What stays is what `slyyd` needs as the RACP server (ADR [0012](0012_dart_is_slyyd_and_upstream_pi.md)): gateway, secrets
   (AES-256-GCM scheme), permissions, audit, usage.
3. **No async runtime, no Rust TLS stack, no bundled SQLite.** `tokio`, `tokio-rustls`,
   `tokio-tungstenite`, `futures-util`, `rustls`, `ring`, `serde_json`, `rusqlite`, `reqwest`,
   `regex`, `mimalloc` are banned in `deny.toml`. Concurrency is threads, as in `havend`. State
   (devices, approvals, usage, audit, idempotency) uses the OS's `libsqlite3` via `dlopen`
   (~30 KB of glue); the DART image ships it.
4. **`crates/haven-core` is a shared dependency, by git, pinned.** Slyyd reuses its HTTP, WS,
   JSON and crypto code rather than hand-rolling a fourth copy. haven-core stays platform-free
   (ADR [0011](0011_macos_only_v1.md) §4) and gains what a server needs and a client did not: client-frame **unmasking**,
   and the server half of the upgrade (accept-key = SHA-1 + base64, both already present in
   `crypto.rs`). Additions land in slyy-haven with fuzz coverage, like everything else there.
5. **Server-side TLS is Slyyd's own code**, written against the OS on Linux, since the DART runs
   Linux. ADR [0011](0011_macos_only_v1.md) deletes Haven's `tls/linux.rs` rather than moving it, so this is written fresh.
   It must keep what ADR [0005](0005_haven_slyyd_link.md) depends on: a stable SPKI so Haven's `spki` / `spki_next` pins
   match, and TLS 1.3 with 1.2 fallback.
6. **The budget is enforced, not documented.** `scripts/size-check.sh` fails the build above
   1000 kB, `deny.toml` bans the crates above with `multiple-versions = "deny"`, and the repo
   carries a size-budget table like Haven's `docs/build-plan.md`. A release profile of
   `opt-level = "z"`, `lto = "fat"`, `codegen-units = 1`, `panic = "abort"`, `strip = true`.
7. **Reuse before rewrite, in this order:** keep `handshake.rs` as-is - it is pure functions over
   a parsed request head with no runtime dependency beyond `httparse`, and its unit tests are the
   front door's specification. Only the I/O layers are rewritten against threads and haven-core:
   `mod.rs`, and `relay.rs`, which stops relaying to Pi-Host and hands frames to the in-process
   RACP server (ADR [0012](0012_dart_is_slyyd_and_upstream_pi.md)). `throttle.rs` and `config.rs` are runtime-free already.

## Consequences

- Slyyd stops being "host-core in gateway mode". The glossary and `components.md` change with it.
- **Stateful, but not bundled.** A `slyyd` that is the RACP server holds state (ADR [0012](0012_dart_is_slyyd_and_upstream_pi.md)); it fits
  only because SQLite and TLS come from the OS (`dlopen`), not from bundled crates. Steward, org
  and audit modes stay out of this binary; adding one means revisiting this budget in the same PR.
- `httparse` is the one dependency worth keeping (small, no_std-capable, already fuzzed upstream)
  unless haven-core's `http.rs` covers the server side adequately - decide on measurement, not
  preference, and record which won.
- The perimeter's tests survive the rewrite: `gateway/tests.rs` and `handshake.rs`'s own module
  tests are runtime-independent and are the acceptance criteria for the new I/O layer. The RACP
  server's acceptance criteria are the ported `packages/racp` tests (ADR [0012](0012_dart_is_slyyd_and_upstream_pi.md)).
- slyy-haven becomes a dependency of slyyd. It needs a licence file (ADR [0010](0010_lineage_and_licences.md)) and a tag or pinned
  commit, and a haven-core change now has two consumers - CI in slyy-haven must keep passing for
  both.
- Risk, recorded: hand-rolled TLS *configuration* against OpenSSL is the highest-risk code in this
  plan. It is configuration of a vetted library, not cryptography, and it gets a fuzz target and
  an integration test against a real client before it carries traffic.
