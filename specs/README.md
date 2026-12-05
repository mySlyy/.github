# Cross-cutting specs

Numbered `NNN_title.md`, referenced by number in code and docs. Only specs that span repos (e.g. a RACP operation all clients need). Component specs stay in their repo:

| Repo | Specs |
| --- | --- |
| slyy-desktop | `docs/spec/` |
| slyy-go | `specs/001–007` |
| slyy-haven | `docs/spec.md`, `docs/build-plan.md` (moved into the repo) |
| slyy-mailr | `Docs/project-book/spec.html` |

| No | Spec | Status |
| --- | --- | --- |
| 001 | [RACP one-shot streamed completion](001_racp_one_shot_completion.md) (P4) | accepted |
| 002 | [RACP session-scoped relayed tools for app assistants](002_racp_session_scoped_relayed_tools.md) (ADR 0008 §7) | accepted |
