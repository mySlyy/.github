# Contracts

Wire contracts more than one repo depends on. Rules: `../docs/adr/0002_shared_contracts.md`.

| Contract | Path | Between | Transport | Authored in | Status |
| --- | --- | --- | --- | --- | --- |
| RACP v1 | `racp/v1/racp.schema.json` | Clients (Desktop gateway build, slyy-mo, Haven) ↔ Slyyd | JSON-RPC 2.0 over WSS `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`, `Authorization: Bearer` | Here (ADR 0006); TypeBox generated | v1; `$defs` from slyy-desktop `main@d43bcfb`, catalog added 2026-11-29 |
| haven.v1 | `haven/v1/` | Mailr, Shot, Desktop ↔ havend | JSON-RPC 2.0, one JSON object per line, local socket 0600 | Here | v1 written 2026-11-29 from havend `main@369afcb`; chat methods phase 3 |

## Change a contract

1. PR here: change the schema, bump `compat/matrix.toml` hash, note it in the PR.
2. Every repo regenerates from the pinned file (desktop TypeBox included); `--check` in CI fails until it does.

Breaking change → new `v<N+1>/` folder; keep the old one until no row in the matrix uses it.
