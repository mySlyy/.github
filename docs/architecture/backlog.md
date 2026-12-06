# Architecture backlog: decided, not yet built

From the architecture page, 2026-11-28. Nothing here is implemented unless the row says so. Program backlogs stay in their repos (e.g. Mailr's project book).

| Area | Item | What | Open |
| --- | --- | --- | --- |
| Platform | Extension hub hub.slyy.ai | Standalone (Go, Postgres, Compose, signed `.piplug`, key in KMS); moves into RC4 later, same `catalog.json` / `/api/v1` | A2 |
| Platform | RC4 as admin plane | Fleet, Workforce, Cost, Compliance, Net-Zero, Alerts, tool policies, connections, models, stewardship. RC4 proposes, org VM signs | A3 |
| Platform | Slyy Migrate kit | Discover, map, validate in staging, approve per batch, load with external IDs, reconcile, cut over; time-limited audited service accounts | Kit first or one migration end to end |
| Extension | Odoo Toolkit | `odoo.schema`, `odoo.search` / `read`; `odoo.write` with approval + before/after; delete off; user's own API key | Odoo 17/18/19; write scope; Odoo.sh or self-hosted |
| Extension | PaperOffice (M365 documents) | paper-docx: inspect, guarded edit, tracked-change compare; Graph fetch, save new version with approval; Word first | Relation to Slyy Office |
| Extension | SAP → Odoo migration | On Migrate kit: OData / RFC extract, mapping, staging load, trial-balance reconciliation | SAP edition, Odoo version, v1 scope |
| Extension | Odoo Enterprise upgrade | Odoo upgrade service; agent tests staging, ports custom modules; four-eyes cutover | One engine or two |
| Extension | Odoo Community upgrade (LUDO) | runludo.com: scan, estimate, execute with approval | LUDO API access |
| Extension | Salesforce | User's OAuth; describe, SOQL, SOSL; writes with approval; Bulk API 2.0 | Edition; Sales / Service Cloud |
| Extension | Salesforce → Odoo migration | On Migrate kit | v1 object scope |
| Extension | Mail (IMAP / SMTP) | Broker opens session as the user; `mail.search`, `read`, `draft`; `send` always approval; default Only me | Sending in v1 or drafts only |
| Extension | Google Workspace | MCP tools in `slyyd` (ADR 0012); `slyyd` adds the user's Google token for `*.googleapis.com`; writes need approval | Internal first or customers (OAuth verification) |
| Extension | Microsoft 365 Outlook | Graph, delegated OAuth, same Entra app as PaperOffice | One listing or separate |
| Extension | Exchange on-prem | EWS via broker as the user, or IMAP only | EWS in v1 or IMAP first |
| Core | Lineage and spaces graphs | Node / edge tables in host-core; stricter scope on edges; lineage to AUD | none |
| Core | Cross-source entity graph, GraphRAG | Start inside migrations; GraphRAG only after A/B vs embeddings | When; success metric |
| Core | Tool-policy enforcement in `slyyd` | Signed policies; `slyyd` exposes only allowed tools to `pi` (`--tools` allowlist, its MCP server) | A6 |
| Core | Per-user microVMs | `pi` as its own OS user, loopback-only network, built-in tools only in its session directory; K8s + Kata + operator | A4 |
| Core | Update safety | Snapshot before each version (keep 3), restore in Settings, one-time import from `~/.pi-desktop` | none |
| Clients | Mobile MVP + gateway desktop branch | SwiftUI / Compose ~2–6 MB: pairing, sessions, transcript, approvals, push | A5, C2, C5 |
| Ops | Upstream sync | PI-Desktop 0.24 merged (upstream = PI-Desktop, not `pi`; ADR 0010); weekly after v1; releases to mySlyy/releases (now public) | `SLYY_RELEASES_TOKEN` |

Rendered overview of all hub documents: [Slyy System Map](https://claude.ai/artifact/96N3PSqeqa1f15ABsrxDiK) (claude.ai page built from `docs/architecture/slyy_system_map.html`; git stays canonical, ADR 0001).
