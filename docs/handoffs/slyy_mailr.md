# Brief: Slyy Mailr (the first app on the chain)

Agent brief. As of 2026-12-05. Repo [mySlyy/slyy-mailr](https://github.com/mySlyy/slyy-mailr),
Swift, macOS + iOS; the assistant is **macOS only** (ADR [0011](../adr/0011_macos_only_v1.md), and iOS has no Haven).
HEAD `6634bcd`, version 0.13.8. The hub wins on anything cross-repo (ADR [0001](../adr/0001_architecture_home.md)).

## Why it matters right now

Mailr is the finished end of chain #1 and is **idle, waiting on the other three links**. Its own
spec says so: *"Ask Haven waits for haven.v1.1 (`assist/run`) in Haven and Pi-Host."* (In the DART that is `slyyd` driving upstream `pi`, ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md).) Until Haven
dispatches `assist/*`, every run fails `-32601` and the UI says "Ask Haven is not available yet."

## Haven integration, as built

| Piece | Path |
| --- | --- |
| Client | `Packages/SlyyMailKit/Sources/SlyyMailKit/Haven/HavenClient.swift` (actor) |
| Generated types | `.../Haven/HavenV1.generated.swift` - **never hand-edit** |
| App-side logic | `.../Haven/MailAssistant.swift` (prompt building, tools, proposal parsing) |
| Transport | `.../Transport/FDByteStream.swift` - unix socket, NDJSON |
| UI | `App/Sources/Views/AskHavenView.swift`; bars in `ComposeView`, `MessageDetailView`; `HavenAnswerView` from search. Connection lifecycle in `AppModel.swift` (`HavenState`, `connectHaven()`) |
| Tests | `Packages/SlyyMailKit/Tests/SlyyMailKitTests/HavenTests.swift` - `FakeHaven` opens a real `AF_UNIX` socket and scripts NDJSON pairs |

- Protocol `haven.v1.1`; compatibility is checked on **major.minor**, so `haven.v1.3` is accepted
  and `haven.v2` throws. `-32601` maps to `.notAvailable`.
- Socket: the app-group container keyed by the running app's signed Team ID; `HAVEN_SOCKET`
  overrides.
- **Methods it actually sends:** `haven/initialize`, `assist/run`, `assist/cancel`,
  `assist/confirm`. It answers the server request `app_tools/call`.
- Its own tools, read-only: `mailr__search_mail {query}`, `mailr__read_mail {ref}`.
- Human-in-the-loop by construction: drafts are inserted by an explicit button, events open the
  editor, and an `action` proposal needs a two-step confirm before `assist/confirm`.

## Outstanding here

1. **`grants/request` is never called.** The constant exists in the generated types; no call site
   exists in `HavenClient` or anywhere else. ADR [0008](../adr/0008_app_assist_on_pi_host.md) §3 requires the app's `agent` grant, and the
   contract already expects an app to call `grants/request` and wait for `grants/decided` on
   `pending`. Without it the first real run is refused. This is the B2 remainder.
2. **B7:** re-vendor `contracts/haven.v1.schema.json`, bump `contracts/hub_ref` to the hub commit
   that carries ADR [0011](../adr/0011_macos_only_v1.md) and [specs/002](../../specs/002_racp_session_scoped_relayed_tools.md), regenerate. The haven.v1 edit is `x-transport` metadata
   only, so expect **no diff** in `HavenV1.generated.swift` - the pin is what changes.
3. Drop the Linux sentence from `README.md:15` (ADR [0011](../adr/0011_macos_only_v1.md)).
4. Stale branches on origin: `feat/contact-messages`, `feat/b1-haven-v1-types` - merge or delete.

## Repo rules

- `contracts/hub_ref` pins the hub commit; `.github/workflows/build.yml:44-56` clones the hub at
  that SHA and runs `gen_contracts.py verify`, failing if the vendored schema's hash or the
  generated file drift. Re-vendor and regenerate, never hand-patch.
- [`CLAUDE.md`](../../CLAUDE.md) in this repo is about the `bugs@slyy.ai` triage workflow, not Haven. Do not look
  for integration rules there; they are in `docs/project-book/spec.html` and
  `docs/proposals/haven-v1.1-app-tools.md` (the latter is history - the hub schema wins).
- Both CI workflows are `macos-15` already.

## Build and test

```sh
brew install xcodegen && xcodegen generate && open SlyyMail.xcodeproj
swift test --package-path Packages/SlyyMailKit      # core only, no Xcode needed
SLYY_IT=1 swift test --package-path Packages/SlyyMailKit   # + Tools/dev-servers
```

## Acceptance for chain #1

Open a thread, press ⌘J, ask something that forces `mailr__search_mail`. Expect streamed text in
`AskHavenView`, numbered sources, exactly one `app_tools/call` round trip served by
`MailAssistant`, and a proposal card whose approval sends one `assist/confirm`.

## Sources

- Mailr coding session: https://claude.ai/code/cshk_01QvF39BhhqKGbr78Kij3V8X57w5rfAhGCGwqfWPdhCW3u
- Mailr canvas: https://claude.ai/artifact/4uEdFGq4abjGre83GPsda3 · Project Book: https://claude.ai/artifact/4QHky2pUAWPXuEztduLXyy
