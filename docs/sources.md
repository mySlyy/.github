# Sources migrated into this repo

claude.ai pages stay as drafting canvases. After migration, change the page, then open a PR here; the PR is what counts (ADR 0001).

| Page | Link | Migrated to | Left where |
| --- | --- | --- | --- |
| Slyy Gateway Swimlanes (architecture page) | https://claude.ai/artifact/APYENQTuScZr14HNkSj89S | `architecture/overview.md`, `dart.md`, `security.md`, `backlog.md`, `decisions_open.md` (A-IDs) | Feature-by-component swimlane grid, end-to-end flow picture, mobile stack table: page only for now |
| Slyy Haven: functional spec + Build plan | https://claude.ai/artifact/VJs8JiHLpNo2aT6z4j8ZZG | `architecture/client_conduit.md`, `decisions_open.md` (P-IDs), `security.md` | Requirements, client API detail, size budget, phases: move into `mySlyy/slyy-haven/docs/` (component scope) |
| Slyy Mailr Project Book | https://claude.ai/artifact/4QHky2pUAWPXuEztduLXyy | `components.md` (role only) | Product spec, wireframes, backlog, analytics: already generated from `slyy-mailr/Docs/project-book` (build.py). Its Architecture section (web app + Node backend + Tauri) is superseded by the native Swift apps; mark it historical there |
| Desktop wireframes (20 artboards, 8 of them mobile) | https://claude.ai/artifact/7yfV67qxuqKTVbsANcKoum | `handoffs/slyy_desktop.md` (link only) | Page only. Linked from the Mailr coding session, but it is the Desktop / mobile canvas (U-C6) |
| Slyy Haven spec, tab "CRIE review (2026-11-29)" | https://claude.ai/artifact/VJs8JiHLpNo2aT6z4j8ZZG | `handoffs/slyy_haven.md` (top 5), `CRIE/2026-11-29_unification.md` | Full C/R/I/E tables: move into `slyy-haven/docs/CRIE/` |
| PI-Desktop: Design & Architecture Decisions | https://claude.ai/artifact/3yCrurTVobMu4hetE6APAB | `handoffs/slyy_desktop.md` (adopt / adapt / avoid) | Narrative of ~390 desktop ADRs and reversals: page only |
| Mailr design canvas | https://claude.ai/artifact/4uEdFGq4abjGre83GPsda3 | - | Copies in `slyy-mailr/Docs/project-book/wireframes` |

Migration date: 2026-11-28; session pages added 2026-11-29.

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
