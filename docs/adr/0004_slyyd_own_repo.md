# 0004 Slyyd lives in mySlyy/slyyd, extracted from host-core

Status: accepted, amended by [0012](0012_dart_is_slyyd_and_upstream_pi.md) (DART = `slyyd` + upstream `pi`; Pi-Host does not move, its RACP server is ported to Rust: the "Pi-Host moves with Slyyd" consequence below no longer holds) and [0013](0013_slyyd_size_budget.md) (≤ 1000 kB: host-core seeded with history, then slimmed) · Date: 2026-11-29 · Closes: [U-C1](../decisions_open.md), [U-C3](../decisions_open.md), [U-C8](../decisions_open.md), [C5](../decisions_open.md)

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

- RACP's producer moves to the hub (U-A6, amends ADR [0002](0002_shared_contracts.md)).
- [`compat/matrix.toml`](../../compat/matrix.toml) gets a `slyyd` row; slyy-desktop's gateway row goes away after the move.
