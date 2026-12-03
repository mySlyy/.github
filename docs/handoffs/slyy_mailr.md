# Handoff: Slyy Mailr

As of 2026-11-29. Repo [mySlyy/slyy-mailr](https://github.com/mySlyy/slyy-mailr), Swift, macOS + iOS.

## State

| Item | Value |
| --- | --- |
| `main` | `70b7a21` Release 0.11.9 (latest tag `v0.11.8`: tag for 0.11.9 missing) |
| Stale branch | `feat/contact-messages`: 1 ahead, 67 behind `main` (its commit `10a66b9` looks superseded by later contact work); merge or delete |
| Packages | `Packages/SlyyMailKit` (IMAP, SMTP, CalDAV, CardDAV, Haven client) |
| Own docs | `Docs/project-book/` (spec, wireframe copies, backlog, analytics, review + cleanup data), built by `build.py` into the Project Book page |
| Tooling | `Tools/slyy-analytics`: reusable code analytics (size, history, coverage, deps, security) |

28 + 29.11: 151 commits, 0.6.1 → 0.11.9. Cleanup C1-C11 done, review R1-R7 fixed, Mailr CRIE (44 findings) fixed in 0.11.0. Rest is mail/calendar/contacts features.

## Touch points with the other repos

| Topic | Where | State |
| --- | --- | --- |
| haven.v1 client | `SlyyMailKit/Haven/HavenClient.swift`, `JSONValue.swift` | Hand-written. Unchanged since 0.6.1. Still incompatible with havend (hub C3): calls `sources/list`, `tools/list`, `tools/call`; never calls `grants/request`; uses `streamId`; env var `SLYY_HAVEN_SOCKET` |
| App-local agent loop | `SlyyMailKit/Haven/MailAssistant.swift` | Own tool loop, class `smart`, own mail tools (hub C4) |
| Signing / notarize CI | repo workflows | Copy of the per-repo macOS job (hub CRIE R: one reusable workflow) |
| Video / meeting links | app settings | Own meeting link, no Slyy dependency |

## Open, for the unified session

1. Replace `HavenClient` with generated HavenKit once `contracts/haven/v1/haven.schema.json` exists (U-A1).
2. C4 decided (ADR 0008, 2026-12-03): Mailr's `assist/*` proposal is haven.v1.1 in the hub. B1: generate `HavenV1` Swift types; B2: send `app` (not `client`) in `haven/initialize`, read numeric error codes (not `data.code`), ask for `haven.v1.1`, `HAVEN_SOCKET`, `grants/request`.
3. Tag `v0.11.9`; merge or delete `feat/contact-messages`.
4. Mark the Project Book's old architecture section (web PWA + Node + Tauri) historical (hub C6).

## Sources

- Mailr coding session: https://claude.ai/code/cshk_01QvF39BhhqKGbr78Kij3V8X57w5rfAhGCGwqfWPdhCW3u
- The artifact linked from that session is the **Desktop wireframes** canvas (https://claude.ai/artifact/7yfV67qxuqKTVbsANcKoum, 20 artboards incl. 8 Mobile*), not a Mailr page. Mailr's own canvas: https://claude.ai/artifact/4uEdFGq4abjGre83GPsda3; Project Book: https://claude.ai/artifact/4QHky2pUAWPXuEztduLXyy
