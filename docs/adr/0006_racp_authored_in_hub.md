# 0006 RACP is authored here as JSON Schema; TypeBox becomes generated

Status: accepted · Date: 2026-11-29 · Closes: U-C2 · Amends: 0002 (producer of RACP)

## Context

- ADR 0002 made the TypeBox in slyy-desktop `packages/shared/src/racp.ts` the producer of RACP and the hub a mirror.
- The RACP server moves to Slyyd (ADR 0004); clients are Haven (Rust), HavenKit (Swift), slyy-mo and the desktop gateway build (TS). A TS file in one client repo is the wrong owner.
- haven.v1 is already authored here as JSON Schema with its catalog (`x-methods`, `x-errors`, `x-transport`); RACP should look the same.
- The mirrored file held only the 26 type definitions. Method catalog, roles, server requests, notifications and error codes existed only as TS constants.

## Decision

- `contracts/racp/v1/racp.schema.json` is the source of RACP v1. Layout like haven.v1: `x-transport`, `x-roles`, `x-methods` (role, profile, mutation, params / result), `x-server-requests`, `x-notifications`, `x-deferred`, `x-errors`, `$defs`.
- The 26 `$defs` are taken unchanged from slyy-desktop `main@d43bcfb` (fixture hash `d0bf6220…`); the catalog is copied from `RACP_OPERATIONS`, `RACP_ERROR_CODES` and spec 19. No wire change.
- Generated from it: TypeBox in slyy-desktop, Rust types in Slyyd and Haven, Swift in HavenKit / slyy-mo (B1). Each repo vendors the file and checks its SHA-256 against `compat/matrix.toml`.
- Prose semantics stay in slyy-desktop `docs/spec/03-runtime/19-remote-agent-control-protocol.md` until Slyyd is seeded (B3), then move with Slyyd. The schema cites its sections (`spec: "§7.3"`).
- Behaviour that is code, not data (role check, permission ceiling, cursor format, event mapping) stays hand-written in the server and client libraries.

## Consequences

- A RACP change is one hub PR (schema + matrix hash), then regenerate in each repo. The desktop's TypeBox stops being edited by hand.
- slyy-desktop needs a local ADR in B1 that supersedes its "TypeBox is the single source" rule (frozen decision 28) for RACP only.
- Pins `d0bf6220…` (slyy-desktop fixture, slyy-mo vendored copy) are the flat pre-0006 layout with the same definitions; they re-vendor in B1.
- Spec 001 (`completion/stream`) lands as an `x-methods` entry plus `$defs` here once accepted.
- Many operations still have no typed params / result (only a `spec` pointer). Typing them is additive and happens per operation, here first.

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
