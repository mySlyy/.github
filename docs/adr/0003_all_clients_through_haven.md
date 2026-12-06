# 0003 All clients reach the DART only through Haven

Status: accepted, amended by 0012 (in the DART, Slyyd's peer is upstream `pi` driven by `slyyd`, and `slyyd` calls the LLM providers; read "Pi-Host" below that way) · Date: 2026-11-28 · Closes: P1, C1, C2 (P3 narrowed)

## Context

The Haven spec routed apps through Haven; the architecture page had Desktop and mobile talk RACP straight to the edge router (C1, C2). Decided in a design sketch on 2026-11-28.

## Decision

```mermaid
flowchart LR
  MO[Mobile] & D[Desktop] & M[Mailr] & S[Shot] & O[Slyy Office] --> H[Haven]
  H --> GW
  subgraph DART["DART (microVM)"]
    GW["Slyyd (Rust)"] --> PH[Pi-Host]
  end
  PH --> LLM[(LLM)]
```

- Every Slyy client (Mobile, Desktop, Mailr, Shot, Slyy Office) talks only to Haven. Haven is the single conduit to Slyyd.
- Haven talks only to Slyyd. Slyyd talks to Pi-Host inside the DART. Pi-Host calls the LLM providers.
- No client opens its own connection to the edge router or holds its own DART device token.
- On desktop OSes Haven is the shared daemon (`havend`). On mobile, where no shared background daemon is allowed, Haven is HavenKit inside each app; the apps share one device credential (form: P3).

## Consequences

- The architecture page (swimlanes) must change: mobile and Desktop rows go through Haven, not straight to the edge router.
- slyy-mo today connects RACP direct with its own Keychain token: move it onto HavenKit. RACP types stay generated from `contracts/racp/v1` inside HavenKit.
- Desktop gateway build: agent traffic as opaque pass-through via Haven (all-or-nothing grant).
- Haven becomes a hard dependency of the Desktop gateway build and mobile; for Mailr and Shot it stays optional (no AI without it).
- Haven gains a mobile build target (HavenKit Swift, later Kotlin) earlier than phase 5.
- Slyy Office is a planned future client with no repo yet; when it starts, it uses haven.v1 like Mailr and Shot.

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
