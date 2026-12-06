# mySlyy architecture hub

Single home for Slyy architecture, cross-repo decisions, shared contracts and the compatibility matrix.
Code stays in each program's repo. This repo holds what more than one repo must agree on.

Source of truth: git (ADR [0001](docs/adr/0001_architecture_home.md)). claude.ai pages are drafting canvases; a design is decided when its PR here is merged.

## Layout

| Path | What | Owner |
| --- | --- | --- |
| `docs/architecture/` | System overview, DART, client conduit (Haven), security + MITM risk | Architecture |
| `docs/adr/` | Cross-repo decisions, numbered `NNNN_title.md` | Architecture |
| [`docs/decisions_open.md`](docs/decisions_open.md) | One register of open design decisions (P-, C-, A- IDs) | Architecture |
| [`CLAUDE.md`](CLAUDE.md) | How to work in this repo: hub-first rule, where things go, the contract gates | Architecture |
| [`docs/components.md`](docs/components.md) | Every repo: role, artefact, version, docs location | Architecture |
| [`docs/glossary.md`](docs/glossary.md) | One name per thing | Architecture |
| `docs/CRIE/` | Conflict / redundancy / integration reviews | Architecture |
| `docs/unification/` | Plan to unify Mailr, Desktop, Slyyd, Haven (phase A architecture, phase B code) | Architecture |
| `docs/handoffs/` | Per-repo agent briefs: what is built, what is not, repo rules, build commands; removed after phase B | Architecture |
| `contracts/` | Wire contracts shared by apps and DART: RACP v1, haven.v1 | Protocol owners (see [`contracts/README.md`](contracts/README.md)) |
| [`compat/matrix.toml`](compat/matrix.toml) | Which component version speaks which contract version | Release owners |
| `specs/` | Cross-cutting specs, numbered `NNN_title.md` | Architecture |
| `scripts/` | Checks run by CI on this repo | - |
| `profile/README.md` | Public org landing page | - |

## Design flow

1. Draft in a claude.ai page or an issue here (label `design`).
2. Open a PR here: ADR (status `proposed`) + changes to `docs/architecture/` and, if needed, `contracts/`.
3. Merge = decided. Close the matching ID in [`docs/decisions_open.md`](docs/decisions_open.md).
4. Program repos implement against the merged contract version and bump their row in [`compat/matrix.toml`](compat/matrix.toml).

## Parallel evolution of code and binaries

- Contracts are versioned (`contracts/<proto>/v<major>/`). Minor additions keep the major; a new major gets a new folder.
- Each program pins a contract by path + SHA-256 (listed in [`compat/matrix.toml`](compat/matrix.toml)) and fails CI when its vendored copy differs.
- Releases of every program publish to [mySlyy/releases](https://github.com/mySlyy/releases); the matrix row is updated in the same release.
- Rollout rings in the DART (org/AUD first, then stewards, users) tolerate one version of skew (see [`docs/architecture/dart.md`](docs/architecture/dart.md)).

## Sources migrated

See [`docs/sources.md`](docs/sources.md) for which claude.ai pages were folded into which files.

## Current focus

Chain #1: Mailr → Haven → `slyyd` → `pi`, one `assist/run` with one `app_tools/call` round trip
(ADR [0008](docs/adr/0008_app_assist_on_pi_host.md)). Mailr and Haven's link are built; Slyyd's repo is still empty. Order and state:
[`docs/unification/plan.md`](docs/unification/plan.md). What is actually built versus what older docs claim:
[`docs/CRIE/2026-12-05_chain1_readiness.md`](docs/CRIE/2026-12-05_chain1_readiness.md).

## Checks

```sh
python3 scripts/check_contracts.py     # paths, hashes, matrix consistency
```

Plus the generator determinism gate in `.github/workflows/contracts.yml`. Read [`CLAUDE.md`](CLAUDE.md) before
editing a contract.
