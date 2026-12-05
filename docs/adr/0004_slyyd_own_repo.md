# 0004 Slyyd lives in mySlyy/slyyd, extracted from host-core

Status: accepted, scoped by 0011 (Slyyd is the perimeter) and 0012 (≤ 1000 kB: only the gateway files are seeded, not all of host-core) · Date: 2026-11-29 · Closes: U-C1, U-C3, U-C8, C5

## Context

- The DART gateway exists only as host-core gateway mode on slyy-desktop `slyy-desktop-main` (`3f767cc`).
- `mySlyy/slyyd` was created on 2026-11-29, private and empty.
- Desktop ADRs 0004 and 0011 say the Rust core opens no network port; Slyyd must (RACP v1 over WSS, P5).
- host-core is ~126k lines and also serves the local-only desktop.

## Decision

- Slyyd's code lives in `mySlyy/slyyd`, seeded from `crates/host-core` with history (`git filter-repo`), crate renamed from `pi-desktop-host-core`.
- Split: gateway, RACP server, sessions, audit, schedules, secrets, egress proxy → Slyyd. Desktop-only parts (window, keyboard, computer use, data relocation) stay in slyy-desktop. Shared code is a git dependency of slyy-desktop on slyyd crates, never a copy.
- Desktop ADRs 0004 / 0011 stay valid for the local-only desktop; Slyyd is exempt.

- Visibility: **public**, like slyy-desktop (made public 2026-11-29).
- Pi-Host **moves with Slyyd**: one repo builds one DART image (Slyyd + Pi-Host), versioned together. The local-only desktop takes Pi-Host from slyyd as a dependency.
- Desktop branches (C5): `slyy-desktop-main` is merged into `main` (slyy-desktop PR #7); one branch; slyyd is seeded from `main`.

## Consequences

- RACP's producer moves to the hub (U-A6, amends ADR 0002).
- `compat/matrix.toml` gets a `slyyd` row; slyy-desktop's gateway row goes away after the move.
