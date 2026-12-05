# 0010 Pi-Host is own code; `pi` is an embedded sidecar, PI-Desktop is the fork parent

Status: accepted · Date: 2026-12-05 · Closes: - (corrects `components.md`, `glossary.md`; adds the licence column) · Source: direct inspection of the three repos, 2026-12-05

## Context

Docs here let a reader conclude that Pi-Host descends directly from
[earendil-works/pi](https://github.com/earendil-works/pi). Two lines cause it:

- `components.md` put "Retrofit of earendil-works/pi" and "Shares Pi lineage with Pi-Host" in one row.
- `glossary.md` called Pi-Host both "Pi agent runtime" and "pi sidecar".

That reading changes engineering decisions: upstream code is kept pristine and changes are pushed
up or carried as patches, own code is simply edited. It is wrong. What the repos actually show:

| Claim | Evidence |
| --- | --- |
| `pi` has none of our host code | `earendil-works/pi` (MIT) holds `packages/{agent,ai,chord,codemode,coding-agent,durable,env,evals,mcp,schema,telemetry,tui}` and `apps/{p2,p4,...}`. No `pi-host`, `racp`, `agent-host`, `agent-runtime`, `host-runtime`; zero occurrences of "racp" |
| The fork parent is PI-Desktop | `vastsa/PI-Desktop` (LGPL-3.0) holds `apps/pi-host` and those `packages/` verbatim; slyy-desktop `README.md:54` says "Slyy is based on PI-Desktop and its Pi agent runtime" |
| `pi` enters as a dependency | `@earendil-works/pi-{agent-core,ai,coding-agent}` pinned at `1.5.2`, local `pnpm patch` diffs in `patches/`, launched over stdio NDJSON by `AgentSidecar` (slyy-desktop ADR 0284) |
| Pi-Host was written here | Oldest commit on `apps/pi-host` is `cb8898a8` (2026-09-18) "feat(pi-host): headless RACP-WS agent host", then ordinary incremental commits. No squashed import |
| The boundary is tested | `packages/agent-runtime/src/pi-upstream-1.5-contract.test.ts` and siblings assert the sidecar contract |

So Pi-Host sits **two hops** from `pi`: `pi` is a patched npm sidecar inside PI-Desktop; PI-Desktop
is forked and rebranded as slyy-desktop; `apps/pi-host`, `packages/racp` and `packages/agent-host`
are ours.

## Decision

1. **`apps/pi-host`, `packages/racp`, `packages/agent-host`, `packages/host-runtime` are own code.**
   Edit them directly. No upstream to push to, no patch file to maintain.
2. **`pi` is an embedded, version-pinned, patched sidecar.** Changes to its behaviour go in
   `patches/` or into the sidecar boundary, never by editing the dependency in place. Its contract
   stays covered by the `pi-upstream-*-contract` tests.
3. **"Upstream" in all hub docs means `vastsa/PI-Desktop`**, matching
   `architecture/backlog.md` ("PI-Desktop 0.24 merged"). When `pi` is meant, write
   "the pi sidecar" and name the package.
4. **Only slyy-terminal and slyy-go are retrofits of `pi`.** They share no lineage with Pi-Host;
   `components.md` says so.
5. **Licences are recorded per component.** `components.md` gains a licence column:
   slyy-desktop and anything seeded from it are **LGPL-3.0-or-later** (from PI-Desktop); `pi` is
   MIT and used as a dependency; slyy-haven is `UNLICENSED, publish = false`.

## Consequences

- **Moving Pi-Host to Slyyd leaves the PI-Desktop merge stream, and that is intended.**
  slyy-desktop merges PI-Desktop upstream (weekly after v1, `architecture/backlog.md`). Every RACP
  operation we add to `packages/racp` and `apps/pi-host` while they live in slyy-desktop is merge
  surface against that stream. ADR 0004 moves them to `mySlyy/slyyd`, which ends it for those
  paths: Slyyd stops receiving PI-Desktop changes to them, and nobody should expect it to. The
  cost is that an upstream fix to those paths must be ported by hand; the benefit is that spec 002
  and the `mailr` profile are not rebased weekly. This is why the chain's Pi-Host work happens
  **after** the seed (ADR 0004), not before.
- **slyyd inherits LGPL-3.0-or-later** by being seeded from slyy-desktop. Its `LICENSE` must say
  so, and anything it links has to be compatible. `crates/haven-core`, which Slyyd takes as a
  dependency (ADR 0013), is `publish = false` with no licence file and needs one; in-house use is
  unaffected either way, but the file should exist before the dependency is declared.
- `pi`'s MIT licence is unaffected: it is a dependency, not vendored source.
- No code changes. This ADR only fixes what the docs assert.
