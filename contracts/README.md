# Contracts

Wire contracts more than one repo depends on. Rules: `../docs/adr/0002_shared_contracts.md`.

| Contract | Path | Between | Transport | Authored in | Status |
| --- | --- | --- | --- | --- | --- |
| RACP v1 | `racp/v1/racp.schema.json` | Clients (Desktop gateway build, slyy-mo, Haven) ↔ Slyyd | JSON-RPC 2.0 over WSS `/v1/racp/ws`, subprotocol `pi-racp.v1.jsonrpc`, `Authorization: Bearer` | Here (ADR [0006](../docs/adr/0006_racp_authored_in_hub.md)); TypeBox generated | v1; `$defs` from slyy-desktop `main@d43bcfb`, catalog added 2026-11-29 |
| haven.v1 | `haven/v1/` | Mailr, Shot, Desktop ↔ havend | JSON-RPC 2.0, one JSON object per line, local socket 0600 | Here | v1 written 2026-11-29 from havend `main@369afcb`; chat methods phase 3 |

## Change a contract

1. PR here: change the schema, bump [`compat/matrix.toml`](../compat/matrix.toml) hash, note it in the PR.
2. Every repo re-vendors the file and regenerates; its CI `verify` step fails until it does.

## Generate code (B1)

[`scripts/gen_contracts.py`](../scripts/gen_contracts.py) (Python 3.11+, stdlib only) makes code from one vendored schema. No hand-written copy of a contract type anywhere.

| Target `--lang` | For | Output |
| --- | --- | --- |
| `swift` | Mailr, HavenKit, slyy-mo | `Codable` types inside a namespace enum (`--namespace HavenV1`); `--swift-any` names an existing JSON type |
| `rust-haven` | havend (and its RACP client in B4) | plain types with `from_json` / `to_json` over haven-core `crate::json::Value`; no serde (Haven rule) |
| `typebox` | slyy-desktop | TypeBox 1.x consts; `JSON.stringify` of each equals the hub `$defs` entry, plus `METHODS`, `NOTIFICATIONS`, `ERRORS` |

Types cover shape, optionality, null and string enums (a required field that allows null must be present; v2); an unknown enum value decodes to `unknown` (ADR [0002](../docs/adr/0002_shared_contracts.md)). Decoders ignore unknown keys. Value rules (lengths, patterns, ranges) stay with the receiver's validation. Object unions (only RACP `WorkspacePluginFilesResult`) are open JSON in Swift / Rust, typed in TypeBox.

In a consuming repo:

- Vendor the schema byte for byte (e.g. `contracts/haven.v1.schema.json`) and record the hub commit in `contracts/hub_ref`.
- Generate: `python3 <hub>/[scripts/gen_contracts.py](../scripts/gen_contracts.py) gen --schema contracts/haven.v1.schema.json --lang rust-haven --out crates/haven-core/src/proto.rs --label [contracts/haven/v1/haven.schema.json`](haven/v1/haven.schema.json)
- CI: clone this repo at `contracts/hub_ref`, then `gen_contracts.py verify --hub .hub --contract haven-v1 ...` with the same flags. It fails if the vendored file does not hash to the matrix pin, or the generated file is not exactly what the generator makes.
- Never edit generated files; they carry the schema hash and generator version in their header.

Breaking change → new `v<N+1>/` folder; keep the old one until no row in the matrix uses it.
