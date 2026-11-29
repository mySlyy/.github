# 0004 Slyyd lives in mySlyy/slyyd, extracted from host-core

Status: proposed · Date: 2026-11-29 · Closes (when accepted): U-C1, U-C3; part of C5

## Context

- The DART gateway exists only as host-core gateway mode on slyy-desktop `slyy-desktop-main` (`3f767cc`).
- `mySlyy/slyyd` was created on 2026-11-29, private and empty.
- Desktop ADRs 0004 and 0011 say the Rust core opens no network port; Slyyd must (RACP v1 over WSS, P5).
- host-core is ~126k lines and also serves the local-only desktop.

## Proposal

- Slyyd's code lives in `mySlyy/slyyd`, seeded from `crates/host-core` with history (`git filter-repo`), crate renamed from `pi-desktop-host-core`.
- Split: gateway, RACP server, sessions, audit, schedules, secrets, egress proxy → Slyyd. Desktop-only parts (window, keyboard, computer use, data relocation) stay in slyy-desktop. Shared code is a git dependency of slyy-desktop on slyyd crates, never a copy.
- Desktop ADRs 0004 / 0011 stay valid for the local-only desktop; Slyyd is exempt.

## To decide before accepting

1. Visibility: private (as created) or public (host-core already is public).
2. Pi-Host: moves with Slyyd (one DART image, one repo) or stays in slyy-desktop.
3. Which desktop branch carries the gateway build until the move (C5).

## Consequences

- RACP's producer moves to the hub (U-A6, amends ADR 0002).
- `compat/matrix.toml` gets a `slyyd` row; slyy-desktop's gateway row goes away after the move.
