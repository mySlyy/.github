# Slyy architecture overview

Status: decided unless marked. As of 2026-12-05. Tenant for v1: Wapsol only.
Migrated from the claude.ai page "Slyy Gateway Swimlanes" (see `../sources.md`).

Every user gets one DART (Disposable Agent Runtime): a microVM holding their Rust gateway (Slyyd), Pi-Host and sandboxed workspaces.
A stateless edge router sends each client to its user's DART. Team, dept and org spaces each get a steward VM; one org VM per tenant keeps directory, connections and push; one AUD VM per tenant only audits.
Slyyd's binary is the DART's perimeter only, under 1000 kB (ADR 0012, 0013); steward, org and audit modes are deferred and not assumed to be the same binary. Users reach data sources with their own identity; the org owns all data and artifacts.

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
      GW[Slyyd<br/>Rust gateway, user mode]
      PH[Pi-Host<br/>agent runtime]
      WS[Workspace sandboxes]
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
  GW --- PH --- WS
  GW -->|egress proxy, user's credential| SRC
  PH --> LLM
  GW -->|mTLS| ST
  GW -->|mTLS| ORG
  ORG --> PUSH
  GW & ST & ORG & OR -.->|audit events, one way| AUD
  OR -.-> DART
```

Decided (ADR 0003): every client (Mobile, Desktop, Mailr, Shot, Slyy Office) reaches the DART only through Haven. On mobile, Haven is HavenKit inside each app (form: P3). This supersedes the architecture page, which had Desktop and mobile go straight to the edge router.

## Components

| Component | Runs as | Built with | Talks to | State | Scales by |
| --- | --- | --- | --- | --- | --- |
| Slyy Desktop | App on macOS, Windows, Linux | Electron + React; gateway build on its own branch, local-only build on `main` | Haven (opaque RACP pass-through) | Local cache | Per device |
| Mailr, Shot, Slyy Office (planned) | Native apps | Swift (Office: future). macOS for the assistant (ADR 0011) | Haven (haven.v1) | Own mail credentials and OAuth (Mailr) | Per device |
| Slyy Haven | Local daemon + tray app | Rust (havend), AppKit. macOS only (ADR 0011) | Apps (local socket); Slyyd (RACP v1, WSS 443) | Grants, config; its device token in the Keychain, nothing else | Per device |
| Mobile apps | iOS / Android apps | SwiftUI, Kotlin Compose; HavenKit embedded (RACP types from `contracts/racp`) | Its DART through HavenKit | Shared device credential in app-group Keychain / Keystore (P3), small cache | Per device |
| Edge router | Stateless service | Layer-4 TLS proxy by SNI | Clients in, DARTs out (passthrough); orchestrator to wake a VM | Nothing; routes from orchestrator | Replicas |
| Slyyd | Process in DART | Rust; `haven-core` shared, no async runtime, OS TLS (ADR 0013) | Clients (RACP v1 perimeter); Pi-Host (loopback relay) | **Nothing durable.** No tokens, no SQLite (ADR 0012) | One DART per user |
| Pi-Host | Process in DART | Node; own code, runs the `pi` sidecar (ADR 0010) | Slyyd (internal); workspace runners; model providers; org VM (mTLS) | **The DART's state** (ADR 0012): RACP server, SQLite, user space graph, source credentials, pending approvals, audit log | One per DART |
| Workspace runner | Sandboxed process per workspace | Namespaces, seccomp, cgroups | Pi-Host (tool calls); sources only via Slyyd proxy | Workspace files and git | On demand |
| Steward VMs | One microVM per team, dept, org space | Deferred; not Slyyd's binary (ADR 0012) | User and parent/child steward VMs (mTLS); models; AUD | Space ref, embedding index, steward inbox, decision log | One per space |
| Org VM | One per tenant | Deferred; not Slyyd's binary (ADR 0012) | User and steward VMs (mTLS); APNs / FCM; AUD | Directory, connection registry, policy store, push keys | One per tenant |
| AUD VM | One per tenant | Deferred; not Slyyd's binary (ADR 0012) | Receives audit events one way; auditors read-only via edge router | Append-only audit store, findings, reports | One per tenant |
| Orchestrator | Control plane | Proposed: Kubernetes + Kata (Cloud Hypervisor) + Slyy operator in Rust | Hosts, edge router, backup storage, AUD | VM records, signed images, volume keys, VM certs, backup creds | Hosts |

## Ground rules

1. One VM per user. The edge router only forwards; no data, no logic.
2. Disposable VM, durable volume. Signed read-only images; all user state on a snapshotted data volume.
3. Public protocol only. Clients see RACP v1 operations; host-core's internal RPC (e.g. `secrets.getForRuntime`) never leaves the VM.
4. Sandbox the workspaces. Tool code cannot read gateway credentials or other workspaces.
5. Privileges come from the source. Every data-source call runs as the requesting user; no shared technical accounts.
6. The org owns all data. Spaces, artifacts, memory, transcripts stay on Wapsol servers in the EU.
7. Spaces are a git-style graph. Promote with `#team`, `#dept`, `#org`; publish down with `#↓` tags; each move is a commit.
8. Stewards decide, AUD checks. AUD receives events one way and changes nothing.
9. Tools only narrow downward: org ∩ dept ∩ team ∩ user. A deny anywhere wins. Steward agents never decide tool rights.
10. Identity never comes from the request. Always from a certificate or a token bound to one.
11. Haven holds no provider keys or source credentials; its only secret is its own device credential, in the OS keystore (ADR 0005). Apps never hold provider keys; Slyyd does.
12. One desktop branch, `main` (C5); the gateway itself is Slyyd in its own repo (ADR 0004), a perimeter that stores nothing (ADR 0012).
13. One conduit: clients reach the DART only through Haven (ADR 0003). Haven talks only to Slyyd; Pi-Host calls the LLMs.

## Spaces, data sources, tools

| Source | How the user's identity reaches it |
| --- | --- |
| SaaS (M365, Google, Salesforce) | User's own delegated OAuth token |
| Odoo | User's own API key or OAuth; Odoo access rules apply |
| SAP | Principal propagation, SSO to the user's SAP user |
| SQL / NoSQL | Per-user role or login |
| File shares | User's Kerberos / SSO identity over SMB / NFS |
| Object storage | User-scoped credentials or signed URLs |

- Credentials stay outside the sandbox: the egress proxy adds the user's credential for allowlisted hosts; SQL / SMB via a broker. The proxy is a DART concern, not the perimeter's: it is not in Slyyd's 1000 kB budget and its home is open (ADR 0013).
- Org admin registers each connection once in the org VM; each user consents on first use.
- Instruction stack per run: org (mandatory) → dept → team → user → session.
- Tool policy enforced in three places: Pi-Host computes the effective toolset (ADR 0012; the perimeter cannot), the agent only gets those tools, workspace runner enforces hosts and command limits. AUD logs every change and use. Relayed app tools narrow the same way and never shadow a data-source tool (specs/002).
- Graphs (lineage, spaces) are SQLite node/edge tables behind Pi-Host (ADR 0012; formerly host-core). No graph database until measurements demand one. An edge takes the stricter scope of its two ends.

Open: artifacts built from source data when promoted (A1), the home of the egress proxy and the steward / org / audit modes (ADR 0012), the Desktop platform matrix (P23). See `../decisions_open.md`.
