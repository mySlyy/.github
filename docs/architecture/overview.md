# Slyy architecture overview

Status: decided unless marked. As of 2026-12-05. Tenant for v1: Wapsol only.
Migrated from the claude.ai page "Slyy Gateway Swimlanes" (see `../sources.md`).

Every user gets one DART (Disposable Agent Runtime): a microVM holding exactly two processes: `slyyd` (Rust) and upstream `pi` (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)).
A stateless edge router sends each client to its user's DART. Team, dept and org spaces each get a steward VM; one org VM per tenant keeps directory, connections and push; one AUD VM per tenant only audits.
`slyyd` is the DART's front door, RACP server and credential authority, under 1000 kB (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md), [0013](../adr/0013_slyyd_size_budget.md)); steward, org and audit modes are deferred and not assumed to be the same binary. Users reach data sources with their own identity; the org owns all data and artifacts.

## Topology

```mermaid
flowchart LR
  subgraph Device["User devices"]
    D[Slyy Desktop]
    M[Slyy Mailr]
    S[Slyy Shot]
    O[Slyy Office<br/>planned]
    MO[Slyy mobile<br/>slyy-mo]
    H[Slyy Haven<br/>local conduit / HavenKit on mobile]
  end
  ER[Edge router<br/>SNI passthrough, stateless]
  subgraph EU["Wapsol EU hosts (KVM)"]
    subgraph DART["DART: user microVM, one per user"]
      GW[slyyd<br/>Rust: RACP server, secrets, model gateway]
      PH[pi<br/>upstream, unmodified]
      VOL[(Data volume<br/>encrypted per user)]
    end
    ST[Steward VMs<br/>team / dept / org]
    ORG[Org VM<br/>directory, connections, push]
    AUD[AUD VM<br/>audit only]
    OR[Orchestrator<br/>K8s + Kata + Slyy operator]
  end
  SRC[(Data sources<br/>Odoo, SAP, SQL, M365...)]
  LLM[Model providers<br/>EU-hosted]
  PUSH[APNs / FCM]

  M & S & D & O & MO -->|haven.v1| H
  H -->|RACP v1, WSS 443| ER
  ER -->|TLS passthrough, wake on connect| GW
  GW ---|pi --mode rpc, loopback MCP| PH
  GW -->|egress proxy, user's credential| SRC
  GW -->|model gateway, user's key| LLM
  GW -->|mTLS| ST
  GW -->|mTLS| ORG
  ORG --> PUSH
  GW & ST & ORG & OR -.->|audit events, one way| AUD
  OR -.-> DART
```

Decided (ADR [0003](../adr/0003_all_clients_through_haven.md)): every client (Mobile, Desktop, Mailr, Shot, Slyy Office) reaches the DART only through Haven. On mobile, Haven is HavenKit inside each app (form: P3). This supersedes the architecture page, which had Desktop and mobile go straight to the edge router.

## Components

| Component | Runs as | Built with | Talks to | State | Scales by |
| --- | --- | --- | --- | --- | --- |
| Slyy Desktop | App on macOS, Windows, Linux | Electron + React; gateway build on its own branch, local-only build on `main` | Haven (opaque RACP pass-through) | Local cache | Per device |
| Mailr, Shot, Slyy Office (planned) | Native apps | Swift (Office: future). macOS for the assistant (ADR [0011](../adr/0011_macos_only_v1.md)) | Haven (haven.v1) | Own mail credentials and OAuth (Mailr) | Per device |
| Slyy Haven | Local daemon + CLI (no tray, ADR [0009](../adr/0009_haven_without_tray.md)) | Rust (havend). macOS only (ADR [0011](../adr/0011_macos_only_v1.md)) | Apps (local socket); Slyyd (RACP v1, WSS 443) | Grants, config; its device token in the Keychain, nothing else | Per device |
| Mobile apps | iOS / Android apps | SwiftUI, Kotlin Compose; HavenKit embedded (RACP types from `contracts/racp`) | Its DART through HavenKit | Shared device credential in app-group Keychain / Keystore (P3), small cache | Per device |
| Edge router | Stateless service | Layer-4 TLS proxy by SNI | Clients in, DARTs out (passthrough); orchestrator to wake a VM | Nothing; routes from orchestrator | Replicas |
| Slyyd | Process in DART (`slyyd`) | Rust; `haven-core` shared, no async runtime, OS TLS and SQLite via `dlopen` (ADR [0013](../adr/0013_slyyd_size_budget.md)) | Clients (RACP v1 server); `pi` (stdio RPC, loopback model gateway + MCP); model providers; data sources | Devices, approvals, usage, audit, idempotency (`libsqlite3`); secrets (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) | One DART per user |
| pi | Process in DART, own OS user | Upstream `earendil-works/pi`, pinned, unmodified (ADR [0010](../adr/0010_lineage_and_licences.md), [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) | `slyyd` only (no other network) | Agent session files in the session directory; no secrets | One per DART |
| Steward VMs | One microVM per team, dept, org space | Deferred; not Slyyd's binary (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) | User and parent/child steward VMs (mTLS); models; AUD | Space ref, embedding index, steward inbox, decision log | One per space |
| Org VM | One per tenant | Deferred; not Slyyd's binary (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) | User and steward VMs (mTLS); APNs / FCM; AUD | Directory, connection registry, policy store, push keys | One per tenant |
| AUD VM | One per tenant | Deferred; not Slyyd's binary (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)) | Receives audit events one way; auditors read-only via edge router | Append-only audit store, findings, reports | One per tenant |
| Orchestrator | Control plane | Proposed: Kubernetes + Kata (Cloud Hypervisor) + Slyy operator in Rust | Hosts, edge router, backup storage, AUD | VM records, signed images, volume keys, VM certs, backup creds | Hosts |

## Ground rules

1. One VM per user. The edge router only forwards; no data, no logic.
2. Disposable VM, durable volume. Signed read-only images; all user state on a snapshotted data volume.
3. Public protocol only. Clients see RACP v1 operations; `slyyd` ↔ `pi` RPC and `slyyd`'s internals never leave the VM.
4. Isolate `pi`. It runs as its own OS user with loopback-only network and built-in tools only in its session directory; it cannot read `slyyd`'s credentials or data (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)).
5. Privileges come from the source. Every data-source call runs as the requesting user; no shared technical accounts.
6. The org owns all data. Spaces, artifacts, memory, transcripts stay on Wapsol servers in the EU.
7. Spaces are a git-style graph. Promote with `#team`, `#dept`, `#org`; publish down with `#↓` tags; each move is a commit.
8. Stewards decide, AUD checks. AUD receives events one way and changes nothing.
9. Tools only narrow downward: org ∩ dept ∩ team ∩ user. A deny anywhere wins. Steward agents never decide tool rights.
10. Identity never comes from the request. Always from a certificate or a token bound to one.
11. Haven holds no provider keys or source credentials; its only secret is its own device credential, in the OS keystore (ADR [0005](../adr/0005_haven_slyyd_link.md)). Apps never hold provider keys; Slyyd does.
12. One desktop branch, `main` (C5); the DART's server is `slyyd` in its own repo (ADR [0004](../adr/0004_slyyd_own_repo.md), [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)).
13. One conduit: clients reach the DART only through Haven (ADR [0003](../adr/0003_all_clients_through_haven.md)). Haven talks only to Slyyd; only `slyyd` calls the LLMs (`pi` reaches them through its model gateway).

## Spaces, data sources, tools

| Source | How the user's identity reaches it |
| --- | --- |
| SaaS (M365, Google, Salesforce) | User's own delegated OAuth token |
| Odoo | User's own API key or OAuth; Odoo access rules apply |
| SAP | Principal propagation, SSO to the user's SAP user |
| SQL / NoSQL | Per-user role or login |
| File shares | User's Kerberos / SSO identity over SMB / NFS |
| Object storage | User-scoped credentials or signed URLs |

- Credentials stay outside `pi`: the egress proxy adds the user's credential for allowlisted hosts; SQL / SMB via a broker. Its home is open: in `slyyd` it must fit the 1000 kB budget (ADR [0013](../adr/0013_slyyd_size_budget.md)).
- Org admin registers each connection once in the org VM; each user consents on first use.
- Instruction stack per run: org (mandatory) → dept → team → user → session.
- Tool policy enforced in three places: `slyyd` computes the effective toolset (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md)), `pi` only gets those tools (`--tools` allowlist, `slyyd`'s MCP server), `slyyd` enforces hosts and write approvals. AUD logs every change and use. Relayed app tools narrow the same way and never shadow a data-source tool ([specs/002](../../specs/002_racp_session_scoped_relayed_tools.md)).
- Graphs (lineage, spaces) are SQLite node/edge tables in `slyyd` (ADR [0012](../adr/0012_dart_is_slyyd_and_upstream_pi.md); formerly host-core). No graph database until measurements demand one. An edge takes the stricter scope of its two ends.

Open: artifacts built from source data when promoted (A1), the home of the egress proxy and the steward / org / audit modes, the Desktop platform matrix (P23). See `../decisions_open.md`.
