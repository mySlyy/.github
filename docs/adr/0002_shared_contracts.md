# 0002 Shared wire contracts live in mySlyy/.github/contracts

Status: accepted, amended by [0006](0006_racp_authored_in_hub.md) (RACP producer) · Date: 2026-11-28 · Closes: part of [P20](../decisions_open.md), [C3](../decisions_open.md)

## Context

- RACP schema exists in two copies that already differ: slyy-desktop `main` fixture has 22 definitions, slyy-mo's vendored copy 26 (pairing and device types from branch `slyy-desktop-main`).
- haven.v1 has no schema. Mailr's `HavenClient` and `havend` disagree on methods, params and the socket env var (C3).
- Haven, slyy-mo and Desktop each plan their own generators (Rust, Swift, TS).

## Decision

- Canonical JSON Schemas: `contracts/<proto>/v<major>/`. RACP v1 imported from slyy-desktop `slyy-desktop-main@527bbfb` (equal to slyy-mo's copy).
- Producers (RACP part superseded by 0006: authored here, TypeBox generated): RACP is authored as TypeBox in slyy-desktop `packages/shared/src/racp.ts`. A change lands as two PRs: here first (schema), then desktop (TypeBox), whose test asserts its generated bundle equals the pinned schema here.
- haven.v1 is authored here directly as JSON Schema; havend and HavenKit are generated from it.
- Consumers vendor a pinned copy and check its SHA-256 against [`compat/matrix.toml`](../../compat/matrix.toml) in CI (`--check` mode of their generators).
- Minor additions keep the major (unknown enum values decode to `unknown`); a breaking change creates `v2/`.

## Consequences

- `.github` becomes the contract owner for review: protocol changes need a PR here.
- slyy-desktop `main` fixture is behind; desktop must reconcile its two long-lived branches (C5).
- Mailr's hand-written `HavenClient` is replaced by generated HavenKit once `contracts/haven/v1` exists.
