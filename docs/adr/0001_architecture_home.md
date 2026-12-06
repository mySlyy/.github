# 0001 Architecture lives in mySlyy/.github, git is canonical

Status: accepted · Date: 2026-11-28

## Context

Architecture was spread over three claude.ai pages (Haven spec, Mailr project book, gateway swimlanes) and ~390 ADRs in slyy-desktop. The pages disagreed (P1, P3) and nothing tracked which version of one program works with which version of another.

## Decision

- `mySlyy/.github` holds cross-repo architecture, ADRs, open decisions, contracts and the compatibility matrix.
- Git is the source of truth. A design is decided when its PR is merged here. claude.ai pages are drafting canvases and link back.
- Program repos keep their code and component-scope docs (specs, build plans, backlogs, repo-local ADRs).
- The repo is public, like the main product repos. No secrets, hostnames of customer systems or credentials in it.

## Consequences

- Each claude.ai page gets a banner line pointing to the migrated file (`../sources.md`).
- Repo READMEs link here for architecture and contracts.
- Haven spec and build plan move into `slyy-haven/docs/`; Mailr book's architecture section is marked historical.

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
