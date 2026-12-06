# 0011 v1 ships macOS only; Linux and Windows leave the contract and the code

Status: accepted · Date: 2026-12-05 · Closes: [P17](../decisions_open.md), [P18](../decisions_open.md) (not pursued); narrows [P22](../decisions_open.md)

## Context

- Mailr already ships macOS and iOS only: both workflows are `runs-on: macos-15`.
- Haven carries a second and a third platform that nothing ships: `crates/havend/src/tls/linux.rs`
  (269 lines, OpenSSL via `dlopen`), the libsecret half of `keystore.rs`, Linux branches in
  `paths.rs` and `peer.rs`, `packaging/linux/slyy-havend.service`, and a Windows named pipe that
  exists only as a plan (P18).
- haven.v1 declares all three: `x-transport.socket` names a Linux path and a planned Windows pipe.
- The cost is not only code. It is a second peer-identity model (`peer.rs` keys "Haven only" on
  the executable path on Linux, which any same-user process can satisfy and which breaks after an
  atomic update - Haven CRIE C1/C2), a second keystore, a second TLS stack, and a size budget
  spent on none of the shipping product.

## Decision

1. **v1 is macOS only** for Slyy Haven and Slyy Mailr. Linux and Windows are not supported
   targets and not planned for v1.
2. **The contract changes with the product.** `x-transport.socket` in
   [`contracts/haven/v1/haven.schema.json`](../../contracts/haven/v1/haven.schema.json) keeps `macos` and `override_env` only; `linux` and
   `windows` are removed, as is the Windows row in [`contracts/haven/v1/README.md`](../../contracts/haven/v1/README.md). The new sha256
   goes into [`compat/matrix.toml`](../../compat/matrix.toml) in this PR; consumers re-vendor and bump `contracts/hub_ref`
   in their own PRs afterwards (hub first, ADR [0001](0001_architecture_home.md)).
3. **The Linux code is deleted** from `crates/havend`: `tls/linux.rs` and the `linux` arm of
   `tls/mod.rs`, the libsecret backend in `keystore.rs`, the Linux branches of `paths.rs` and
   `peer.rs`, `packaging/linux/`, and the `cfg(target_os = "linux")` gates in the tests. The
   macOS Keychain backend and the `#[cfg(debug_assertions)]` `HAVEN_TEST_KEYSTORE_DIR` test hook
   stay.
4. **This ADR scopes to shipped artefacts, not to `crates/haven-core`.** haven-core has no OS
   code at all - every backend lives in `havend` - and Slyyd depends on it while running Linux
   inside the DART (ADR [0013](0013_slyyd_size_budget.md)). haven-core therefore stays platform-free and portable, and no
   macOS assumption may be added to it.
5. **Linux stays a CI runner, not a target.** `haven-core` is portable, so the cheap gates stay on
   ubuntu: the hub contract verification (pure Python), `cargo fmt`, `cargo-deny`, the
   `haven-core` tests, and the `fuzz` job's five parser targets. Everything that needs `havend` to
   compile moves to the macOS job, which becomes the only place the daemon is built: `cargo test
   --workspace`, `cargo build --release` and `size-check.sh`, **and the host-target clippy pass** -
   once the Linux backends are gone `havend` no longer builds for `x86_64-unknown-linux-gnu`, so
   a `--workspace --all-targets` clippy on ubuntu fails. Either scope the ubuntu clippy to
   `-p haven-core` or keep only the existing cross-target
   (`--target aarch64-apple-darwin`) invocation, which needs that target's std installed on the
   runner. Decide this while writing the workflow, not after it goes red.
6. **P13 stays open.** macOS TLS in Haven (SecureTransport is TLS 1.2 max; Network.framework
   before release) is now the only TLS question in Haven and does not close with this ADR.

## Consequences

- `havend` loses roughly 500 lines and drops further below its 512 KB gate; the new size is
  recorded in the Haven handoff.
- Peer identity collapses to one model: the macOS code-signing identifier. Haven CRIE C1/C2 stop
  being a dual-platform problem.
- Slyyd still needs **server-side TLS on Linux** inside the DART. It does not inherit
  `tls/linux.rs`: that file is deleted here and Slyyd writes its own server-side binding when its
  size work starts (ADR [0013](0013_slyyd_size_budget.md)). This is a deliberate, accepted duplication of effort, chosen over
  keeping Linux code alive in a macOS-only repo.
- Reversing this costs a contract minor plus the deleted backends from git history. Nothing about
  the decision is one-way beyond that.
- Not affected: `slyy-mo` (iOS / Android on its own track, A5), the Desktop app's own platform
  matrix - Electron builds for three platforms are a separate question, which this ADR does not
  decide; `architecture/overview.md`'s Desktop row is left to that decision and only Haven and
  Mailr rows change here.
