# Sources migrated into this repo

claude.ai pages stay as drafting canvases. After migration, change the page, then open a PR here; the PR is what counts (ADR 0001).

| Page | Link | Migrated to | Left where |
| --- | --- | --- | --- |
| Slyy Gateway Swimlanes (architecture page) | https://claude.ai/artifact/APYENQTuScZr14HNkSj89S | `architecture/overview.md`, `dart.md`, `security.md`, `backlog.md`, `decisions_open.md` (A-IDs) | Feature-by-component swimlane grid, end-to-end flow picture, mobile stack table: page only for now |
| Slyy Haven: functional spec + Build plan | https://claude.ai/artifact/VJs8JiHLpNo2aT6z4j8ZZG | `architecture/client_conduit.md`, `decisions_open.md` (P-IDs), `security.md` | Requirements, client API detail, size budget, phases: move into `mySlyy/slyy-haven/docs/` (component scope) |
| Slyy Mailr Project Book | https://claude.ai/artifact/4QHky2pUAWPXuEztduLXyy | `components.md` (role only) | Product spec, wireframes, backlog, analytics: already generated from `slyy-mailr/Docs/project-book` (build.py). Its Architecture section (web app + Node backend + Tauri) is superseded by the native Swift apps; mark it historical there |
| Desktop wireframes | https://claude.ai/artifact/7yfV67qxuqKTVbsANcKoum | - | Page only |

Migration date: 2026-11-28.
