# 0011 Slyyd is the perimeter; the RACP server stays in Pi-Host for v1

Status: accepted · Date: 2026-12-05 · Closes: - (corrects `components.md`, `glossary.md`, `architecture/overview.md`)

## Context

`components.md` listed Slyyd's deliverable as "RACP v1 server", and `overview.md` gave Slyyd the
DART's state: "SQLite, user space graph, source credentials, pending approvals, audit log", with
steward, org and audit modes as "the same Rust binary". The code says something else.

- `crates/host-core/src/gateway/` is a **perimeter**, 1,100 lines over five files. Its own doc
  comment: *"it terminates TLS, applies perimeter checks to the RACP-WS upgrade, and relays each
  device connection to pi-host's loopback RACP-WS listener. pi-host stays the only credential
  authority; the gateway never stores tokens and never opens SQLite."*
- `handshake.rs` vets the upgrade only: path `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`,
  bearer shaped `pdt1.` or `ppt1.`, Origin allowlist, `Host` match, no credential in the URL.
  Everything else in the request is dropped and never relayed.
- The **RACP server is TypeScript**: `packages/racp/src/server.ts` with 51 operations in
  `operations.ts`, mounted by `apps/pi-host/src/app.ts:261`. Sessions, approvals, events, devices
  and the agent loop all live behind it.

Writing a Rust RACP server would mean reimplementing 51 tested operations and creating a second
source of truth for session and approval semantics - the thing slyy-desktop ADR 0284 rejected
when it drew the headless runtime boundary.

## Decision

1. **Slyyd is the DART's perimeter.** It terminates TLS, vets the upgrade, throttles credential
   failures, caps connections and frame size, and pumps frames. It stores nothing: no tokens, no
   SQLite, no session state.
2. **The RACP v1 server stays `packages/racp` inside Pi-Host** for v1, and Pi-Host remains the
   only credential authority in the DART. Slyyd's RACP role in `compat/matrix.toml` describes the
   DART as a whole; the Rust binary itself implements no RACP operation.
3. **The DART's durable state belongs to Pi-Host**, not to Slyyd: sessions, transcripts,
   approvals, the space graph, source credentials and the audit log. `overview.md`'s component
   table is corrected accordingly.
4. **Steward, org and audit modes are not Slyyd's Rust binary.** "The same binary in four modes"
   is incompatible with ADR 0012's 1000 kB budget - SQLite alone exceeds it. Those modes are
   deferred and unassigned; whoever implements them decides their home then. `overview.md` stops
   asserting one binary.
5. The RACP server moves to Rust only if a measurement demands it - a throughput or memory
   ceiling in Pi-Host attributable to the protocol layer, or a security requirement that the
   credential authority be in the perimeter. Neither exists. Until one does, this ADR holds.

## Consequences

- Chain #1's protocol work (spec 002, the `mailr` profile) is **TypeScript in Pi-Host**, not Rust.
- Slyyd's Rust scope shrinks to the perimeter, which is what makes ADR 0012's 1000 kB budget
  reachable at all. The two decisions only stand together.
- Seeding changes shape. ADR 0004's "seed from host-core with history" no longer means the whole
  12.8 MB crate: Slyyd takes the five `gateway/` files with their history, plus `apps/pi-host` and
  the packages it needs. The rest of host-core stays in slyy-desktop.
- ADR 0005 is unaffected: the endpoint is still Slyyd's listener, pairing and SPKI pins unchanged.
- ADR 0007 is unaffected but worth restating: the `terminal` scope is enforced by Pi-Host, which
  holds the device records. The perimeter cannot enforce it and must not appear to.
- Ground rule 3 ("public protocol only; host-core's internal RPC never leaves the VM") is
  unchanged and now has a clear owner: Pi-Host draws that line, Slyyd carries no RPC of its own.
