# DART: Disposable Agent Runtime

One microVM per user. The VM is disposable, the user's data is not. As of 2026-12-05: the DART runs exactly two processes, `slyyd` and upstream `pi` (ADR 0012); details in `../slyyd/spec.md`.

## Anatomy

| Layer | Kind |
| --- | --- |
| `slyyd` (Rust, ≤ 1000 kB; front door, RACP server, secrets, approvals, metering, audit, model gateway, MCP server), uid `slyyd` | read-only image |
| `pi` (upstream, pinned, unmodified) + Node runtime, uid `pi`, network loopback only | read-only image |
| Guest kernel + minimal rootfs (ships `libssl`, `libsqlite3` for `slyyd`) | read-only image |
| User data volume: `slyyd`'s SQLite and secrets (0700, uid `slyyd`), `pi`'s session directories, user space, synced folders | persistent, snapshotted, own key per volume |

## Upgrade a DART

1. Orchestrator marks the VM for the new signed image.
2. Edge router drains its connections; clients reconnect automatically.
3. VM restarts on the new image with the same data volume.
4. Slyyd snapshots the volume, then migrates the schema.
5. Health check passes, or the VM rolls back to the old image and snapshot.

## Rollout rings and version skew

- Order: AUD and org VMs, steward VMs, internal users, 5 %, 25 %, everyone. Error rate or failed health checks halt the ring.
- Suspended VMs pick up the new image on next wake.
- Org, steward and AUD VMs support user VMs one version back. Clients negotiate capabilities with their gateway over RACP.
- Haven must tolerate the same skew (P20). Contract versions per release: `compat/matrix.toml`.

## Patching

- Guest CVEs: rebuild image, fast ring, hard deadline; grace period for active users.
- Host kernel / hypervisor: cordon host, move VMs (live migration or restart idle ones), patch, return.

## Idle cost

VMs suspend after a quiet period, resume on client connect or scheduled task. Cold wake ~1 s; a small pre-warmed pool and client pre-wake (app focus, typing) hide it.

## Orchestrator options

| Option | Upgrades, host patching | Resume | What we build |
| --- | --- | --- | --- |
| **Kubernetes + Kata (Cloud Hypervisor) + Slyy operator in Rust (proposed)** | Rolling updates, health checks, node drain built in; live migration | ~1 s cold; warm pool | Operator for per-user lifecycle: rings, suspend / resume, backups |
| Nomad + Firecracker | Rolling updates, drain; no live migration | Snapshot restore, very fast | More glue for volumes, snapshots |
| Custom Rust orchestrator on Firecracker | All ours | Milliseconds | Full control plane to own |

Open: orchestrator choice, tied to the RC4 admin-plane decision (A3).

## Reply latency budget

| Step | Typical | Lever | Owner |
| --- | --- | --- | --- |
| Client → edge → DART | 10–30 ms (EU) | One long-lived WebSocket per device | Clients, edge |
| Wake suspended VM | ~1 s cold | Pre-wake on focus / typing; keep active users warm | Clients, edge, orchestrator |
| Build context | 50–500 ms+ | Fewer sources; retrieval while typing; cached schemas | `slyyd`, `pi` |
| Model first token | 0.3–3 s | Prompt caching on stable instruction prefix; fast model for simple turns; EU hosting | `slyyd` (model gateway), provider |
| Tool calls | 0.2–2 s each | Parallel calls, kept-alive connections, cached schemas | `pi`, `slyyd` (MCP server, proxy) |
| Render stream | lag on long answers | Render per frame, never whole transcript per token | Desktop, mobile |

Proposed targets: first token < 1.5 s p95 warm, < 2.5 s from suspended. Metrics only (no content) into RC4's Prometheus.

## Option: inbox (letterbox) for async work

Proposed, open as A8. Sources never call the agent; they write a row.

- Triggers: webhook (handler writes a row, 200 OK), timer (scheduler), human (approval answer), run (subagent done → checkpoint). All land in one inbox per DART: SQLite table in Slyyd, dedupe on source id.
- Worker: a `pi` run, started by `slyyd` as dispatcher (up to N runs). A run ends in send, quiet or defer.
- Waking without a client: event stored first outside the DART (org VM, e.g. NATS JetStream `dart.<id>.inbox`), then org VM asks the operator to ensure the DART runs; Slyyd pulls over mTLS, acks after commit. Before suspend Slyyd registers its next timer (`wakeAt`) with the operator.
- Fixes today's gap: desktop schedules run only while the app is open.
- Fits: helpdesk triage, AP invoices, onboarding mails, mail assistant, migration checks. Not live chat.

## Haven's view of the DART

- Haven reaches only the edge router on 443; RACP v1 over WSS.
- Endpoint: `wss://<dart-host>/v1/racp/ws` from the pairing QR (ADR 0005); `haven config slyyd host:port` stays a dev override.
- Haven pre-wakes the DART when an app gains focus (Haven phase 3).

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
