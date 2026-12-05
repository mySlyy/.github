# Cross-repo ADRs

Numbered `NNNN_title.md`, never renumbered. Only decisions that bind more than one repo. Repo-local ADRs stay in their repo (e.g. slyy-desktop `docs/adr`); link them, don't copy.

Template: Status (proposed / accepted / superseded by NNNN) · Date · Closes (IDs from `../decisions_open.md`) · Context · Decision · Consequences.

| No | Title | Status |
| --- | --- | --- |
| 0001 | [Architecture lives in mySlyy/.github, git is canonical](0001_architecture_home.md) | accepted |
| 0002 | [Shared wire contracts live in mySlyy/.github/contracts](0002_shared_contracts.md) | accepted, amended by 0006 |
| 0003 | [All clients reach the DART only through Haven](0003_all_clients_through_haven.md) | accepted |
| 0004 | [Slyyd lives in mySlyy/slyyd, extracted from host-core](0004_slyyd_own_repo.md) | accepted, scoped by 0011 + 0012 |
| 0005 | [Haven reaches Slyyd with what gateway mode already built](0005_haven_slyyd_link.md) | accepted, narrowed by 0010 |
| 0006 | [RACP is authored here as JSON Schema; TypeBox becomes generated](0006_racp_authored_in_hub.md) | accepted |
| 0007 | [Slyyd terminals: owner only by default, per-device opt-in](0007_terminal_owner_opt_in.md) | accepted |
| 0008 | [App assistants run on Pi-Host; apps expose tools (haven.v1.1)](0008_app_assist_on_pi_host.md) | accepted |
| 0009 | [Pi-Host is own code; `pi` is an embedded sidecar, PI-Desktop is the fork parent](0009_pi_host_provenance.md) | accepted |
| 0010 | [v1 ships macOS only; Linux and Windows leave the contract and the code](0010_macos_only_v1.md) | accepted |
| 0011 | [Slyyd is the perimeter; the RACP server stays in Pi-Host for v1](0011_racp_server_stays_in_pi_host.md) | accepted |
| 0012 | [Slyyd ships under 1000 kB: no async runtime, OS TLS, shared `haven-core`](0012_slyyd_size_budget.md) | accepted |
