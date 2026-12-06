# Working in this repo (mySlyy/.github)

This is the architecture hub. It holds no product code: decisions, wire contracts, specs and
per-repo briefs. Git is canonical (ADR 0001); claude.ai pages are drafting canvases only.

## The one rule that matters most

**Hub first.** A change that affects more than one repo lands here - as an ADR, a contract edit or
a spec - *before* any program PR (ADR 0001, 0002). A program repo pins a hub commit in its
`contracts/hub_ref` and its CI fails if the pin and the generated code disagree, so the order is
enforced, not just preferred.

When this repo and a program repo disagree, this repo wins on anything cross-repo. When this repo
and *code* disagree, the code is the fact and this repo has a bug - fix it here and record it in
`docs/CRIE/`.

When two hub documents disagree, the **newest one has precedence** (its Date / As of line, else
its last commit). Act on the newer one and fix the older one in the same or the next PR.

## Where things go

| Kind | Place |
| --- | --- |
| Cross-repo decision | `docs/adr/NNNN_title.md`, never renumbered; add the row to `docs/adr/README.md`. Template: Status · Date · Closes · Context · Decision · Consequences |
| Decision that spans repos but is a mechanism, not a choice | `specs/NNN_title.md` + the row in `specs/README.md` |
| Wire contract | `contracts/<proto>/v<major>/`, with the sha256 pinned in `compat/matrix.toml` |
| Open question | a row in `docs/decisions_open.md`; close it by merging an ADR that names the ID |
| Per-repo brief for whoever works there next | `docs/handoffs/<repo>.md` |
| Cross-repo review | `docs/CRIE/<date>_<topic>.md`. Repo-level reviews go in `<repo>/docs/CRIE/` |
| Repo-local decision | that repo's own `docs/adr`. Link it, never copy it |

## Contracts are generated, never hand-written

`contracts/racp/v1/racp.schema.json` and `contracts/haven/v1/haven.schema.json` are the single
source. `scripts/gen_contracts.py` emits `swift`, `rust-haven` and `typebox` **into the consuming
repos**; those files carry the schema hash in their header and must not be edited by hand.

After any contract edit, in the same PR:

```sh
python3 scripts/check_contracts.py          # paths, hashes, matrix consistency
for c in haven racp; do for l in swift rust-haven typebox; do
  python3 scripts/gen_contracts.py gen --schema contracts/$c/v1/$c.schema.json --lang $l --namespace X --out /tmp/a/$c.$l
  python3 scripts/gen_contracts.py gen --schema contracts/$c/v1/$c.schema.json --lang $l --namespace X --out /tmp/a/$c.$l --check
done; done                                  # the determinism gate CI runs
```

Update `compat/matrix.toml`'s sha256 in the same commit, then let each consumer re-vendor and bump
its `hub_ref` in its own PR. Batch unrelated contract edits into one hub PR so consumers re-pin
once.

Editing `x-` metadata changes the hash but usually not the generated types; adding `$defs` changes
both. Say which in the spec, so reviewers know whether to expect a diff downstream.

## Conventions

- Minor additions keep the major version; unknown enum values decode to `unknown`. A breaking
  change is a new `v<major>/` directory (ADR 0002).
- RACP is camelCase, haven.v1 is snake_case. **Haven** translates between them - never a client.
- Roles are additive and `owner` implies the rest, so widening a method's `role` from `owner` to
  `controller` grants a new caller without removing the old one.
- Schema patterns are ECMA-262 with Unicode. Python `re` cannot compile them; validators need an
  ECMA engine.
- Prose: short sentences, no emoji, no code snippets in ADRs beyond a line or two. Say what is
  decided and what follows from it.
- Cite evidence as `path:line` whenever a claim is about code. Every stale assertion in this repo
  got here by someone describing code from memory.

## Upstream clones are read-only

`earendil-works/pi` (MIT) is a **drop-in**: the DART runs it upstream and unmodified, driven by
`slyyd` (ADR 0012); slyy-desktop runs it as a pinned, patched npm sidecar. Nobody edits or vendors
its source (ADR 0010). The same goes for `vastsa/PI-Desktop`, which
slyy-desktop merges from. If you clone either for reference, make it unpushable first:

```sh
git remote set-url --push origin no_push://drop-in-only   # breaks `git push`
printf '#!/bin/sh\nexit 1\n' > .git/hooks/pre-push       # covers any remote added later
chmod 700 .git/hooks/pre-push
```

Hooks are a guard, not a boundary - `--no-verify` bypasses them - so the broken push URL is the
part that matters. Changes to `pi`'s behaviour belong upstream, in `slyyd` (DART) or in slyy-desktop `patches/` /
the `AgentSidecar` boundary (desktop only), never in the clone.

## Current focus

Chain #1: Mailr → Haven → `slyyd` → `pi`, one `assist/run` with one `app_tools/call` round trip
(ADR 0008). Order and state: `docs/unification/plan.md`. Start from the brief for the repo you are
touching, and from `docs/CRIE/2026-12-05_chain1_readiness.md` for what is actually built versus
what the older docs claim.
