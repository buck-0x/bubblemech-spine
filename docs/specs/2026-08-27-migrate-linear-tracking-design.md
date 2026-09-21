# migrate-linear-tracking Skill: Design

**Date:** 2026-08-27
**Status:** Approved for planning; superseded in part by `docs/specs/2026-08-28-spec-plan-retirement-design.md` (decision 6: no `.superpowers/linear.yml` exists to write, superpowers-only repos get the adapter file; the spec row of the import entity mapping: permalink in flight, Document only at retirement; source disposition: deletion allowed with manifest approval; acceptance test 3: replaced); superseded in part by `docs/specs/2026-09-20-require-project-design.md` (decision 5: the project is required and the retrofit lane provisions one; the Architecture comments "project optional" and "note project-optionality"; the Retrofit merge bullet's "project-or-none"; the Error Handling item on provisioning permission failures, which project creation no longer follows: it is fatal)

## Purpose

Add a migration skill to the linear-tracking plugin that brings existing tracked work into Linear under this plugin's conventions. It covers the three source situations found in the user's repos:

1. **Hand-rolled Linear adapters** (retrofit): repos like powertrain that already track in Linear via a bespoke `docs/agents/issue-tracker.md`, including the `/wayfinder` map-and-frontier workflow. Migration means upgrading the adapter file to plugin conventions, provisioning the Linear team, and retrofitting existing issues.
2. **superpowers file artifacts** (import): specs and implementation plans on disk (`docs/superpowers/specs/`, `docs/plans/`, `.superpowers/`) whose open work becomes Linear issues.
3. **mattpocock local tickets** (import): ticket files under `.scratch/<feature-slug>/issues/` with blocking edges and triage labels.

This lifts the "migration of existing tickets" item out of the original plugin design's out-of-scope list.

## Decisions Made

1. **One skill, not three.** A single `/migrate-linear-tracking` skill with source detection, because the three lanes share most machinery (access ladder, provisioning, manifest/confirm loop, idempotency markers) and a repo usually has one source. Per-source knowledge lives in reference files loaded only when their source is detected.
2. **Retrofit depth: full**, including backfill of existing Linear issues, gated per issue by the confirm step.
3. **Wayfinder is preserved, never rewritten.** The retrofit only adds plugin conventions on top; `wayfinder:map` / `wayfinder:<type>` labels and the frontier/claim/resolve operations carry into the upgraded adapter file as a first-class binding.
4. **Import scope is chosen per repo at run time.** The skill inventories what it finds and the human picks what comes over (open only, open plus completed, everything) per feature/plan.
5. **Project is optional.** Team-level tracking (powertrain's model) is legitimate; the template and fundamentals stop requiring a project.
6. **superpowers-only repos get `.superpowers/linear.yml`.** The migration writes the config file superpowers' own `linear-workflow` skill reads, matching its documented format, so go-forward tracking activates natively. No superpowers code is touched; we accept maintaining format compatibility.
7. **Retrofit candidates are repo-reachable only**: wayfinder maps and their sub-issues, plus issues referenced in repo artifacts. Never a team-wide sweep.

## Architecture

New and changed files in the plugin:

```
skills/migrate-linear-tracking/SKILL.md   # NEW: the pipeline and its gates (thin)
references/migrate-retrofit.md            # NEW: hand-rolled adapter lane
references/migrate-superpowers.md         # NEW: superpowers artifacts lane
references/migrate-scratch.md             # NEW: .scratch tickets lane
templates/issue-tracker.linear.md         # EDIT: project optional; optional Wayfinding section slot
references/fundamentals.md                # EDIT: note project-optionality
README.md                                 # EDIT: migration acceptance tests; trim out-of-scope
```

## Pipeline

Five stages with a hard read-only boundary before the confirm gate. Nothing is written to Linear or the repo before confirmation.

### 1. Detect

Probe the repo for all three sources; multiple matches proceed together under one manifest.

- Retrofit lane: `docs/agents/issue-tracker.md` mentioning Linear. Also read `docs/agents/triage-labels.md` if present (that is where hand-rolled repos keep label vocabulary).
- superpowers lane: `docs/superpowers/specs/`, `docs/plans/`, `.superpowers/`.
- scratch lane: `.scratch/*/issues/` ticket files.

**Tracker-switch case:** if `issue-tracker.md` exists but points at GitHub/GitLab/local, importing into Linear is a tracker switch. The confirm gate states this explicitly ("this repo currently tracks in GitHub; migrating re-points it to Linear") and requires an explicit yes before the file is rewritten.

### 2. Inventory (read-only, both sides)

Build a migration manifest:

- **Retrofit:** convention gaps in the adapter file; Linear provisioning gaps (missing `agent` label, triage labels, Needs Human state); candidate issues with the exact proposed change per issue.
- **Imports:** each feature/plan with its open and completed items and the proposed Linear structure.
- **Validation against live Linear:** stale config (team/labels/states named in the adapter that no longer exist) is flagged rather than trusted — a deliberate exception to the trust-the-config rule, justified because migration is exactly the moment the config is suspect.
- **Dedup:** candidates are matched against existing team issues by title and by provenance line; hits are proposed as "annotate source, link, don't create".
- **Near-miss mapping:** an existing "Blocked"/"Waiting" state or differently-cased triage label is proposed as a *mapping* (recorded as an override in the adapter file) before creation is offered.
- **Cycle check:** blocking edges are normalized per source (wayfinder speaks "blocked by"; the plugin speaks "blocks") and cycle-checked; cycles surface as manifest errors to resolve at confirm time.

Large manifests group by feature/plan with counts and offer drill-down.

### 3. Confirm

Present the manifest; the human picks what comes over — per feature/plan for imports (including open-vs-completed scope per set), per issue for retrofit backfill. Two items are always flagged rather than auto-merged:

- Replacing an explicit MCP-only / "do not fall back" rule with the access ladder (it may encode a deliberate no-API-keys policy).
- Any tracker switch (Detect stage).

### 4. Execute

- **Provision** the team per `/setup-linear-tracking`'s playbook (reused, not duplicated): `agent` label, triage labels, Needs Human state — honoring any near-miss mappings from inventory.
- **Write go-forward config.** mattpocock repos (and retrofits) get the upgraded `docs/agents/issue-tracker.md` (see Retrofit Merge below). superpowers-only repos get `.superpowers/linear.yml` in linear-workflow's documented format.
- **Import** approved items: issues created in dependency order (blockers first) with native `blocks` relations, `agent` label, triage labels, self-assignment; specs become Linear Documents linked from parent issues; completed items (when opted in) are created directly in Done.
- **Retrofit backfill:** apply approved per-issue changes. Labels only on open claimed wayfinder tickets — never assignees or states (adding `agent` does not affect the frontier query, which filters on assignee and blockers). Closed issues are default-skipped; the manifest shows the count with an opt-in. Writes touch only the configured team; foreign-team references stay as text.
- **Annotate sources immediately** after each issue creation (see Idempotency).
- **Commit** migration changes (annotations, config file) as their own commit; warn first if the working tree is dirty.

### 5. Report

Summary with Linear links; `SYNC-TODO:` markers for anything that could not land (access ladder inherited from fundamentals). Non-fatal issues (for example self-assignment failing because the connector authenticates as an app user) are noted, never abort the run.

## Retrofit Merge (adapter file upgrade)

The upgraded `docs/agents/issue-tracker.md` is a merge, not a replacement:

- Plugin template as the skeleton, real values filled in (team, project-or-none, label overrides and mappings).
- Repo-specific sections preserved verbatim where they don't conflict; the Wayfinding operations section carries over as a first-class binding.
- Where the old file conflicts with fundamentals, fundamentals win — the access ladder replaces MCP-only rules (flagged at confirm), and missing conventions (Needs Human, completion comments, GitHub integration rule, self-assignment) are added.
- Wayfinder labels and operations are never rewritten.

## Entity Mapping for Imports

| Source item | Linear entity |
|---|---|
| superpowers plan (one feature) | Parent issue |
| Plan task | Sub-issue; `blocks` edges from task ordering; created in Done when it is a completed item the human opted in |
| superpowers spec | Linear Document, linked from the parent issue |
| `.scratch` ticket | Issue (sub-issue when the ticket set has a parent); native `blocks` from its blocking edges |
| Ticket triage role | Linear label of the same name (or mapped override) |

**Partially-checked plan tasks:** any unchecked sub-item means the task imports as open, with completed sub-items pre-ticked in the issue description.

**Oversized or asset-laden specs:** over 20,000 characters, or when a spec references repo-relative assets (images), the Linear Document holds a summary plus a permalink to the file in the repo instead of the full body.

**Titles:** ticket/task first line, truncated to Linear's title limit.

## Idempotency and Source Disposition

Re-running must be safe. Two markers, checked on both sides during inventory:

- Every imported issue's description ends with a provenance line: `Migrated from <repo-relative path> @ <commit>` for tracked files, `Migrated from <repo-relative path> (untracked, <date>)` for gitignored sources like `.scratch/`.
- Every migrated source item is annotated in place with its Linear identifier (`> Migrated: AIF-123`), written immediately after each issue creation — not batched — so a crash mid-run leaves at most one unannotated issue, which the Linear-side provenance search still catches.

Inventory lists already-migrated items as "skipped". Source files are annotated, never deleted; git history and the human decide when files retire.

## Error Handling

- Access ladder inherited from fundamentals. Linear unreachable mid-execute: stop, report what landed, leave `SYNC-TODO:` markers; idempotency markers make the re-run resume cleanly.
- Confirm-to-execute drift: re-read each issue immediately before writing to it (the trust-Linear rule, made explicit for retrofit writes).
- Provisioning permission failures (state creation can require admin): report the exact missing step and continue with what is possible.
- Rate limits: batch writes; the dependency-order requirement already serializes issue creation per feature.

## Testing

Manual acceptance passes added to the README:

1. **Retrofit** against a powertrain-style repo: verify the adapter merge preserves the Wayfinding section verbatim, provisioning gaps are filled (or mapped), the MCP-only override was flagged at confirm, and backfill touched only approved issues — labels only on claimed tickets, closed issues skipped.
2. **Import** against a scratch repo containing one superpowers plan (with a partially-checked task) and one `.scratch` ticket set with blocking edges: verify structure, edge direction, provenance lines, source annotations, Done-state creation for opted-in completed items, and — critically — that a second run proposes nothing.
3. **superpowers-only config:** verify `.superpowers/linear.yml` matches linear-workflow's documented format and that a superpowers session with the file present activates tracking.

## Out of Scope (YAGNI)

- Migrating GitHub/GitLab issues into Linear (tracker-switch confirm exists, but bulk import from those trackers is not built).
- Two-way sync or ongoing reconciliation after migration.
- Rewriting wayfinder vocabulary to plugin-standard labels (preserve-only; no deprecation path yet).
- Uploading spec images as Linear attachments (permalink fallback instead).
- Any change to the superpowers repo or mattpocock-skills upstream.
