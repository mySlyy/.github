# 0017 Haven gets a window for setup and consent; still nothing resident

Status: proposed · Date: 2026-12-28 · Amends: 0009 (points 1 to 3) · Concerns: P15 · Source: slyy-haven `macos/`, `docs/user_guide.md`, `docs/release.md`

## Context

- ADR 0009 left macOS with `havend` alone and all management in the CLI. Installing takes a signature check, `./havend install` and `haven pair` in a terminal; a request from Mailr waits until someone types `haven grants approve <id>`. People who do not use a terminal cannot install Haven or answer a request.
- ADR 0009 removed the tray for its cost while nobody looks at it: ~8.6 MB RAM and two CLI processes every 3 s, all day. It allows a consent UI again through a new ADR, and pictured it inside an app that is always present, such as Slyy Desktop. This one is not always present: `havend` opens it when it is needed, so people with Mailr alone can use Haven too.
- Since macOS 15 a launch agent needs local network access from the user. macOS attributes the question to an app only if the agent names one (`AssociatedBundleIdentifiers`).

## Decision

1. macOS ships `Slyy Haven.app` (`ai.slyy.haven`, SwiftUI, macOS 13+) in a notarized disk image. It covers setup, pairing, consent, connection state and uninstalling, and nothing else.
2. No tray and no resident UI. The app quits with its window. `havend` stays the only process that keeps running, with the same memory targets.
3. `havend` is inside the app and runs from there. There is one copy on disk, and replacing the app is the update. The bare `havend` with its CLI stays available for administrators.
4. When an app's `grants/request` becomes pending, `havend` opens the app. haven.v1 does not change.
5. Only `ai.slyy.havend` counts as Haven itself, as before. The app acts through the `havend` in its bundle and has no rights of its own at the socket.
6. The app never installs certificates and offers no way around a failed certificate check (ADR 0005). A DART for users needs a certificate macOS trusts by itself: a public certificate authority for its DNS name, or a company authority distributed by device management.

## Consequences

- `havend` alone takes 0.25 MB on disk, the app with it 0.63 MB; the download has 0.25 MB (slyy-haven 0.3.2, 2026-12-29). Without a window the installation would be below 250 KB, with it only the download is.
- While the window is visible the app starts one `havend status --json` every 3 s; otherwise nothing.
- The app must be in an Applications folder. It refuses to set up from the disk image or Downloads.
- P15 becomes smaller: Haven can be installed on its own. Whether Desktop or Mailr offer the download stays open.
- Not decided here: self-update, and who issues certificates for production DARTs.
