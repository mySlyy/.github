# Cross-repo ADRs

Numbered `NNNN_title.md`, never renumbered. Only decisions that bind more than one repo. Repo-local ADRs stay in their repo (e.g. slyy-desktop `docs/adr`); link them, don't copy.

Template: Status (proposed / accepted / superseded by NNNN) · Date · Closes (IDs from `../decisions_open.md`) · Context · Decision · Consequences.

| No | Title | Status |
| --- | --- | --- |
| 0001 | [Architecture lives in mySlyy/.github, git is canonical](0001_architecture_home.md) | accepted |
| 0002 | [Shared wire contracts live in mySlyy/.github/contracts](0002_shared_contracts.md) | accepted, amended by 0006 |
| 0003 | [All clients reach the DART only through Haven](0003_all_clients_through_haven.md) | accepted, amended by 0012 |
| 0004 | [Slyyd lives in mySlyy/slyyd, extracted from host-core](0004_slyyd_own_repo.md) | accepted, amended by 0012 + 0013 |
| 0005 | [Haven reaches Slyyd with what gateway mode already built](0005_haven_slyyd_link.md) | accepted, narrowed by 0011 |
| 0006 | [RACP is authored here as JSON Schema; TypeBox becomes generated](0006_racp_authored_in_hub.md) | accepted |
| 0007 | [Slyyd terminals: owner only by default, per-device opt-in](0007_terminal_owner_opt_in.md) | accepted, amended by 0009, 0012 |
| 0008 | [App assistants run on Pi-Host; apps expose tools (haven.v1.1)](0008_app_assist_on_pi_host.md) | accepted, amended by 0012 (runs on `pi` via `slyyd`) |
| 0009 | [Haven ships without a tray app; macOS gets havend alone](0009_haven_without_tray.md) | accepted |
| 0010 | [Lineage and licences: PI-Desktop is the fork parent; the DART runs upstream `pi` unmodified](0010_lineage_and_licences.md) | accepted |
| 0011 | [v1 ships macOS only; Linux and Windows leave the contract and the code](0011_macos_only_v1.md) | accepted |
| 0012 | [The DART runs `slyyd` and upstream `pi`; the RACP server moves into `slyyd`](0012_dart_is_slyyd_and_upstream_pi.md) | accepted |
| 0013 | [Slyyd ships under 1000 kB: no async runtime, OS TLS, shared `haven-core`](0013_slyyd_size_budget.md) | accepted |
| 0017 | [Haven gets a window for setup and consent; still nothing resident](0017_haven_window_app.md) | proposed (amends 0009) |

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
