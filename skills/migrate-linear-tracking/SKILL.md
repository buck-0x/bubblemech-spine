---
name: migrate-linear-tracking
description: "Migrate a repo's existing tracked work into Linear under linear-tracking conventions. Handles three sources, alone or together: a hand-rolled Linear docs/agents/issue-tracker.md (retrofit, wayfinder preserved), superpowers spec/plan files, and mattpocock .scratch ticket files. Inventories first and writes nothing until your human partner approves the manifest. Run when your human partner asks to migrate existing tracking into Linear."
disable-model-invocation: true
---

# Migrate Linear Tracking

Bring this repo's existing tracked work into Linear under the linear-tracking conventions. Five stages, in order, with a hard read-only boundary before stage 3: no writes to Linear or the repo before the manifest is approved.

**Announce at start:** "Using the migrate-linear-tracking skill to migrate this repo's tracked work into Linear."

## 1. Detect

Verify Linear access first via the ladder: Linear MCP tools if present; otherwise GraphQL via curl with `LINEAR_API_KEY` (recipes: `references/graphql.md` at the plugin root, two directories up from this SKILL.md). If neither works, stop and tell your human partner; write nothing.

Probe the repo for all three sources. Read each detected lane's reference (plugin root, two directories up) before inventorying it; multiple detected lanes proceed together under one manifest. Always read `references/migrate-retrofit.md`'s Merge rules as well, even when that lane is not detected: every lane writes the adapter file from them, and the gate items they name must reach the manifest.

| Lane | Signals | Reference |
|---|---|---|
| Retrofit | `docs/agents/issue-tracker.md` naming Linear as the tracker | `references/migrate-retrofit.md` |
| superpowers | `docs/superpowers/specs/` or `docs/superpowers/plans/` (or older `docs/specs/`, `docs/plans/`); `.superpowers/` without `linear.yml` | `references/migrate-superpowers.md` |
| Scratch | ticket files under `.scratch/*/issues/` | `references/migrate-scratch.md` |

If `docs/agents/issue-tracker.md` exists but names GitHub, GitLab, or local files, importing into Linear is a tracker switch: record it as a flagged item for the confirm gate ("this repo currently tracks in <tracker>; migrating re-points it to Linear").

If nothing is detected, say so and suggest `/setup-linear-tracking` instead; there is nothing to migrate.

## 2. Inventory (read-only, both sides)

Build one migration manifest per the lane references. It must include:

- Every lane: the team, and the project the go-forward config will name; provisioning happens only after the confirm gate. Retrofit whose adapter names a live project: that project, listed for confirmation. Retrofit whose project trigger fired: the trigger's proposal (reuse the existing project named after the repo, or create `<repo name>`; when more than one project matches, the list of them for your human partner to choose from). No retrofit lane: list teams with the access ladder (read-only; this is not setup step 2, which also creates) and confirm the team with your human partner now, at inventory, capturing its key and id; then propose an existing live project on it named after the repo, or propose creating `<repo name>`. Nothing is created before the gate.
- Retrofit: config validation results (stale entries flagged), the `in archived project, left in place` list from the retrofit reference's Inventory step 3, the repo-reachable candidate issue set with one or two exact proposed changes per open issue (the `agent` label; set project where the issue has none), the closed-issue count with opt-in, and proposed near-miss mappings for existing states and labels.
- Retrofit, spine: whether `docs/agents/issue-tracker.md` carries a `## Spine` section or the `<!-- SPINE-SECTION` marker; when it has neither, the manifest proposes adding the marker (never the section: ratifying a spine is `setup-spine`'s job, offered after migration).
- Imports: each feature or plan found, its open and completed item counts, the proposed Linear structure (parents, sub-issues, `blocks` edges), and cycle-check results. Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item that names its reconciliation tier, `reconciled` or `not reconciled`, per the superpowers reference's "Reconciliation tiers at retirement". When `docs/agents/spine.md` exists, the same item carries a second opt-in, "amend spine", defaulting to yes for the `reconciled` tier and no for `not reconciled`.
- Dedup: candidates matched against the team's existing issues by title and by provenance line are listed as "annotate source, link, do not create".
- Already-migrated items (either marker present) listed as "skipped".

Group large manifests by feature or plan with counts; offer drill-down before asking for approval.

## 3. Confirm

Present the manifest and let your human partner choose:

- Per feature or plan: import scope (open only; open plus completed; everything).
- Per fully completed plan: retirement (reconcile the spec's Deviations section at the stated tier, archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. File deletion happens only through this approval. When the repo has a spine, the item's "amend spine" opt-in is confirmed alongside it.
- The team and project, always present: approve the team or name a different one (a changed team restarts inventory, because candidates, labels, and states are team-scoped); then approve the configured or proposed project, pick one of the listed matches, or substitute any existing project id. Everything downstream (the config rewrite, imports, backfill) depends on this approval; the run cannot proceed without an approved project id.
- Per issue: each retrofit backfill change.
- Flagged items, always called out individually and never auto-approved: replacing an explicit MCP-only or "do not fall back" rule with the access ladder (it may encode a deliberate no-API-keys policy), and any tracker switch, offering `templates/wayfinding-section.linear.md` at the marker when the adapter has no Wayfinding section, a hand-rolled spine section preserved for later reconciliation, and refreshing a `docs/agents/linear-graphql.md` that differs from the plugin copy (all per the retrofit Merge rules).

Nothing is written before this gate passes. Record exactly what was approved; the execute stage applies that and nothing more.

## 4. Execute

1. **Provision.** First the project: confirm the approved project exists, or create it when the manifest proposed creation (MCP `save_project`, or the `projectCreate` recipe). If that fails, stop the run here: rewrite no file, import nothing, backfill nothing, and report why; a project is required for everything that follows. Then provision the team following `skills/setup-linear-tracking/SKILL.md` steps 1, 3, and 4 (sibling skill, one directory up); its step 2 is replaced by the approved manifest's team and project for every lane, never searched again. Honor the approved near-miss mappings: create nothing that has a mapping, and record mappings as overrides in the config written next. Label and state failures stay non-fatal.
2. **Write the go-forward config.** Write `docs/agents/issue-tracker.md` as the manifest approved: a hand-rolled adapter, or a repo with none, gets the merged file per the retrofit reference's Merge rules; an already-conformant adapter gets only the approved one-line project rewrite (retrofit Detection), or no change when nothing was proposed. Plus `docs/agents/linear-graphql.md` copied from the plugin's `references/graphql.md` if missing, or overwritten with it when the refresh was approved as a flagged item. superpowers-only repos get this same adapter file (no superpowers skill reads a Linear config natively; see the superpowers reference); nothing emits a `.superpowers/linear.yml`.
3. **Import** approved items per lane rules: issues created in the configured project, in dependency order (blockers first), with native `blocks` relations, the `agent` label plus the mapped triage label, and self-assignment (assignment failure is non-fatal; note it in the report). In-flight specs stay in the repo, linked by permalink from their parent issues; opted-in completed items are created directly in Done. Approved retirements then run per the adapter's "Retiring specs and plans" section: reconciliation commit first (the spec file alone, at the approved tier), then the spine amendment when opted in (`amend-spine`, trigger `plan retired: <parent ID>`; at the `not reconciled` tier its log entry's only bullet is `Not reconciled: migrated plan, no evidence.` and no statements change), then Document, ledger row, file deletions, in that order, but not the adapter's own retirement commit: per the superpowers reference, the ledger rows and deletions ride the single migration commit in step 6.
4. **Backfill** retrofit changes per the retrofit reference's Backfill rules: re-read each issue immediately before writing; apply only what was approved; additive only.
5. **Annotate each source item immediately** after its issue is created, using `> Migrated: <IDENTIFIER>`; never batch annotations.
6. **Commit** the repo changes (config files, annotations) as their own commit; if the working tree is dirty, warn your human partner first. Stage only the files this skill wrote or annotated, each by exact path; never use `git add -u` or directory-wide adds, which would sweep unrelated work into the commit or miss new files:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md docs/agents/design-history.md
git add <each source file you annotated or deleted, by exact path>
git commit -m "chore: migrate existing tracking into Linear"
```

(Keep whichever of the first line's paths the run actually wrote; drop the ones it did not. Skip any annotated file git ignores, checked with `git check-ignore -q <path>`: `.scratch/` usually is, the annotation still lives in the file, and the scratch reference's untracked provenance form records it. Never `git add -f`.)

7. **Offer the spine.** If the repo has no `docs/agents/spine.md`, offer to run `setup-spine` now that the tracker contract is in place. If it has one whose header reads `Linear project: none`, offer to run `amend-spine` with trigger `human request` and the single change `header Linear project <url>` (the URL of the project the written adapter names: the one provisioned in step 1, or the already configured one when the header reads `none` only because Linear was unreachable at ratification); that run fills the header and makes the project-description back-link offer itself. Declined, or Linear unreachable: add `SYNC-TODO: fill Linear project URL in spine header` to your report. Never run either skill unasked, and never edit the spine directly.

## 5. Report

Summarize what landed, with Linear links per created or changed item. Anything that could not land gets a `SYNC-TODO:` line so it is uploaded when access returns; Linear becoming unreachable mid-execute means stop, report what landed, and rely on the markers to make the re-run resume cleanly. Project creation or reuse failing is fatal: report it as the reason the run stopped before the config rewrite. Note non-fatal issues (assignment failures, label or state provisioning steps that needed admin permissions) plainly, and name every issue in the manifest's `in archived project, left in place` list. A declined `docs/agents/linear-graphql.md` refresh is reported as its `SYNC-TODO` line (retrofit Merge rules, last bullet).

## Common Mistakes

| Mistake | Instead |
|---|---|
| Writing to Linear or the repo before the confirm gate | Inventory and confirm first; the boundary is hard |
| Sweeping the whole team for retrofit candidates | Repo-reachable candidates only |
| Rewriting or renaming wayfinder labels | Additive only; wayfinder vocabulary is live |
| Batching source annotations at the end of the run | Annotate immediately after each creation |
| Trusting the old adapter's config values | Validate against live Linear at inventory |
| Creating labels or states the team nearly has | Propose mappings; record accepted ones as overrides |
| Auto-merging away an explicit MCP-only rule | Flag it at the confirm gate; it may be policy |
| Guessing edge direction from "Blocked by" lists | The blocker blocks the blocked issue; cycle-check first |
