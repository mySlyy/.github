# Cross-cutting specs

Numbered `NNN_title.md`, referenced by number in code and docs. Only specs that span repos (e.g. a RACP operation all clients need). Component specs stay in their repo:

| Repo | Specs |
| --- | --- |
| slyy-desktop | `docs/spec/` |
| slyy-go | `specs/001–007` |
| slyy-haven | functional spec + build plan (moving from claude.ai into `docs/`) |
| slyy-mailr | `Docs/project-book/spec.html` |
| slyyd | functional spec in the hub, [`docs/slyyd/spec.md`](../docs/slyyd/spec.md), until the B3 seed |

| No | Spec | Status |
| --- | --- | --- |
| 001 | [RACP one-shot streamed completion](001_racp_one_shot_completion.md) (P4) | accepted |
| 002 | [App assistant runs with session-scoped relayed tools](002_app_assist_relayed_tools.md) (ADR 0008) | draft |
