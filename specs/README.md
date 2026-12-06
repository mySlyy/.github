# Cross-cutting specs

Numbered `NNN_title.md`, referenced by number in code and docs. Only specs that span repos (e.g. a RACP operation all clients need). Component specs stay in their repo:

| Repo | Specs |
| --- | --- |
| slyy-desktop | `docs/spec/` |
| slyy-go | [`specs/001](001_racp_one_shot_completion.md)–007` |
| slyy-haven | `docs/spec.md` (functional spec), `docs/build-plan.md`, `docs/install_macos.md` |
| slyy-mailr | `Docs/project-book/spec.html`; its Haven client follows [spec 003](003_haven_consumer_contract.md) |
| slyyd | functional spec in the hub, [`docs/slyyd/spec.md`](../docs/slyyd/spec.md), until the B3 seed |

| No | Spec | Status |
| --- | --- | --- |
| 001 | [RACP one-shot streamed completion](001_racp_one_shot_completion.md) (P4) | accepted |
| 002 | [RACP for app assistant runs: session-scoped relayed tools, app context, proposals](002_racp_session_scoped_relayed_tools.md) (ADR [0008](../docs/adr/0008_app_assist_on_pi_host.md) §6–7) | accepted |
| 003 | [Haven consumer contract (apps → Haven)](003_haven_consumer_contract.md) | draft |
