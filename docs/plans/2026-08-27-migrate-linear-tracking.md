# migrate-linear-tracking Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `/migrate-linear-tracking` skill to the linear-tracking plugin that brings a repo's existing tracked work into Linear: retrofit of hand-rolled Linear adapters (powertrain-style, wayfinder preserved), import of superpowers spec/plan files, and import of mattpocock `.scratch` ticket files.

**Architecture:** One thin skill carrying a five-stage pipeline (detect, inventory, confirm, execute, report) with a hard read-only boundary before the confirm gate. Per-source parsing and mapping knowledge lives in three new lane references loaded only when their source is detected. Provisioning reuses the sibling setup skill's playbook. Two existing files get small project-optionality edits.

**Tech Stack:** Markdown skill/reference files only; Linear MCP tools or GraphQL via curl at run time. No dependencies, no build step.

**Spec:** `docs/specs/2026-08-27-migrate-linear-tracking-design.md` (approved). One refinement over the spec: the spec's "optional Wayfinding section slot" in the template is an HTML comment marker rather than a `{{TOKEN}}` placeholder, so `/setup-linear-tracking` needs no removal step; the retrofit merge replaces the marker when a Wayfinding section exists. A second refinement: `skills/setup-linear-tracking/SKILL.md` gets two one-line edits the spec implies but does not list (allowing `none` for the project), because the setup skill instantiates the template and must be able to fill the now-optional project placeholders.

## Global Constraints

- Repo root for all paths: the current worktree of `~/devOS/skills/linear-tracking/` (already a git repo; spec is committed).
- No em dashes in any authored file; use colons or semicolons instead (user style rule). Verify with `grep -c '—' <file>` expecting 0. Exception: quoted mattpocock-skills source-format examples (the ticket H1 `# <NN> — <Ticket title>` and the literal string `None — can start immediately`) keep their em dashes because agents must match those exact strings; the verify steps below account for the allowed count.
- Framework-agnostic language only in `references/fundamentals.md`; lane references may use their framework's vocabulary.
- Exact marker strings, used identically everywhere: provenance line `Migrated from <repo-relative path> @ <short-sha>` (tracked sources) or `Migrated from <repo-relative path> (untracked, YYYY-MM-DD)` (gitignored sources); source annotation `> Migrated: <IDENTIFIER>`.
- Spec size threshold for Linear Documents: 20,000 characters.
- Plugin version moves to `0.2.0` (Task 6).
- Commit at the end of every task with the message given in that task.

---

### Task 1: Project-optionality edits (template, fundamentals, setup skill)

**Files:**
- Modify: `templates/issue-tracker.linear.md`
- Modify: `references/fundamentals.md`
- Modify: `skills/setup-linear-tracking/SKILL.md`

**Interfaces:**
- Consumes: nothing (first task).
- Produces: a template whose project is optional (`none` sentinel for `{{PROJECT_NAME}}` and `{{PROJECT_ID}}`) and which contains the exact marker line `<!-- WAYFINDING-SECTION: repos using /wayfinder keep a preserved "Wayfinding operations" section here; see the linear-tracking plugin's references/migrate-retrofit.md -->`. Task 2's merge rules and Task 5's execute stage reference that marker and the `none` sentinel by these exact strings.

- [ ] **Step 1: Edit `templates/issue-tracker.linear.md`: make the project optional**

Replace the line:

```markdown
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`)
```

with:

```markdown
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`); when both read `none`, this repo tracks at team level: create issues on the team and set a project only when the work clearly belongs to one
```

- [ ] **Step 2: Edit `templates/issue-tracker.linear.md`: document fallback without a project**

Replace the line:

```markdown
- Long-form specs go in a Linear Document in the project, linked from the parent issue; never paste a spec into an issue description.
```

with:

```markdown
- Long-form specs go in a Linear Document in the project when one is set, linked from the parent issue; never paste a spec into an issue description. With no project, keep the spec in the repo and link a permalink from the parent issue.
```

- [ ] **Step 3: Edit `templates/issue-tracker.linear.md`: add the Wayfinding slot marker**

Insert directly above the `## If this file is not enough` heading, with a blank line on each side:

```markdown
<!-- WAYFINDING-SECTION: repos using /wayfinder keep a preserved "Wayfinding operations" section here; see the linear-tracking plugin's references/migrate-retrofit.md -->
```

- [ ] **Step 4: Edit `references/fundamentals.md`: note project-optionality**

In the `## Config-as-flag` section, replace the sentence:

```markdown
A committed per-repo file records the Linear team, project, and workspace settings that cannot be cheaply discovered (for example: whether the Linear GitHub integration is installed).
```

with:

```markdown
A committed per-repo file records the Linear team, project, and workspace settings that cannot be cheaply discovered (for example: whether the Linear GitHub integration is installed). A project is optional; team-level tracking is legitimate, and the config records `none` in that case.
```

In the `## Entity mapping` table, replace the row:

```markdown
| Long-form document (spec, plan header) | Linear Document in the project, linked from issues, never pasted into them |
```

with:

```markdown
| Long-form document (spec, plan header) | Linear Document in the project when one is set (otherwise a repo permalink), linked from issues, never pasted into them |
```

- [ ] **Step 5: Edit `skills/setup-linear-tracking/SKILL.md`: allow `none` for the project**

In section `### 2. Confirm team and project`, replace the sentence:

```markdown
List that team's projects; find the project for this repo, or offer to create one named after the repo.
```

with:

```markdown
List that team's projects; find the project for this repo, offer to create one named after the repo, or record `none` if this repo tracks at team level.
```

In section `### 5. Write the config files`, replace:

```markdown
substituting all five placeholders: `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}`.
```

with:

```markdown
substituting all five placeholders: `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}`; for a team-level repo, substitute `none` for both project placeholders.
```

- [ ] **Step 6: Verify**

Run: `grep -c 'WAYFINDING-SECTION' templates/issue-tracker.linear.md`
Expected: `1`

Run: `grep -c 'none' templates/issue-tracker.linear.md`
Expected: `1` or more

Run: `grep -c '—' templates/issue-tracker.linear.md references/fundamentals.md skills/setup-linear-tracking/SKILL.md | grep -v ':0' || true`
Expected: no output (zero em dashes in all three files)

- [ ] **Step 7: Commit**

```bash
git add templates/issue-tracker.linear.md references/fundamentals.md skills/setup-linear-tracking/SKILL.md
git commit -m "feat: make Linear project optional; add wayfinding slot marker to template"
```

---

### Task 2: Retrofit lane reference

**Files:**
- Create: `references/migrate-retrofit.md`

**Interfaces:**
- Consumes: the `WAYFINDING-SECTION` marker and `none` project sentinel from Task 1.
- Produces: the retrofit lane rules Task 5's SKILL.md points at via the path `references/migrate-retrofit.md`; section headings `## Detection`, `## Inventory`, `## Merge rules`, `## Backfill` are cited by name in the SKILL.md pipeline.

- [ ] **Step 1: Write `references/migrate-retrofit.md` with exactly this content**

````markdown
# Migration Lane: Hand-Rolled Linear Adapter (Retrofit)

Read when `/migrate-linear-tracking` detects a `docs/agents/issue-tracker.md` that already points at Linear but predates this plugin. The goal is threefold: upgrade the file to plugin conventions, provision the team, and backfill existing issues. Never break a workflow the file already carries; the wayfinder vocabulary in particular is live and load-bearing.

## Detection

- `docs/agents/issue-tracker.md` exists and names Linear as the tracker (case-insensitive match on "linear" in the first heading or opening paragraph).
- Also read `docs/agents/triage-labels.md` when present; hand-rolled repos keep their label vocabulary there, and the merge must fold it in.
- If the file names GitHub, GitLab, or local files instead, this lane does not apply; the import lanes may still apply, and re-pointing the file at Linear is a tracker switch that must be flagged at the confirm gate.

## Inventory

All read-only, against both the repo and Linear.

1. **Validate the config against live Linear.** Confirm the named team exists and note whether every label, state, and project the file names still exists. Flag stale entries in the manifest instead of trusting them. This is a deliberate exception to the trust-the-config rule: migration is exactly the moment the config is suspect.
2. **Build the candidate issue set, repo-reachable only.** Never sweep the team.
   - Issues labelled `wayfinder:map` in the configured team, plus all their sub-issues.
   - Issue identifiers referenced in repo files: match `<TEAM_KEY>-[0-9]+` across the repo, restricted to the configured team key.
3. **Propose one exact change per candidate.** The default proposal is: add the `agent` label to issues the agent workflow created (heuristic: carries a `wayfinder:` label, or was created by the authenticated Linear user or app user). On open tickets with an assignee, propose labels only; never assignees or states, because /wayfinder's frontier query filters on assignee and open blockers and adding a label does not affect it.
4. **Default-skip closed issues.** Done and Canceled candidates appear in the manifest as a count with an opt-in, not as individual proposals.
5. **Map near-misses instead of creating parallels.** An existing state such as `Blocked` or `Waiting` is proposed as the Needs Human mapping; a label differing only in case or spacing (`Needs Triage` vs `needs-triage`) is proposed for reuse. Accepted mappings are recorded as overrides in the merged adapter file, and provisioning honors them by creating nothing that has a mapping.
6. **Cross-team references stay text.** Writes only ever touch the configured team; identifiers from other teams remain plain text in descriptions.

## Merge rules

The upgraded `docs/agents/issue-tracker.md` is a merge, not a replacement:

- **Skeleton:** the plugin's `templates/issue-tracker.linear.md`, with real values filled in: team key and id; project name and id, or `none` for both when the repo tracks at team level; `{{GITHUB_INTEGRATION}}` per the human's answer; accepted label and state mappings listed as overrides in the Triage labels section.
- **Preserve verbatim** every repo-specific section that does not conflict with fundamentals. The Wayfinding operations section is a first-class binding: place it where the template's `WAYFINDING-SECTION` comment marker sits, replacing the marker, and never rewrite its labels, operations, or vocabulary.
- **Fundamentals win on conflict.** The access ladder replaces any MCP-only rule; missing conventions are added: Needs Human plus exact-question comment, one completion comment per issue, self-assignment, the GitHub integration rule, trust Linear over memory.
- **Two merges are always flagged at the confirm gate, never automatic:**
  - Replacing an explicit "do not fall back" or MCP-only rule with the access ladder; the old rule may encode a deliberate no-API-keys policy.
  - Any tracker switch (Detection, last bullet).
- Copy the plugin's `references/graphql.md` to `docs/agents/linear-graphql.md` if that file is missing, so the merged file's access ladder resolves.

## Backfill

- Re-read each issue immediately before writing to it; a human may have moved it between confirm and execute.
- Apply only the per-issue changes approved at the confirm gate; nothing else, however sensible it seems in the moment.
- Additive only: add labels, never remove or rename existing ones, and never touch wayfinder labels.
````

- [ ] **Step 2: Verify structure and style**

Run: `grep -c '^## ' references/migrate-retrofit.md`
Expected: `4`

Run: `grep -c '—' references/migrate-retrofit.md || true`
Expected: `0`

- [ ] **Step 3: Commit**

```bash
git add references/migrate-retrofit.md
git commit -m "feat: add retrofit lane reference for hand-rolled Linear adapters"
```

---

### Task 3: superpowers lane reference

**Files:**
- Create: `references/migrate-superpowers.md`

**Interfaces:**
- Consumes: global marker strings (provenance line, `> Migrated:` annotation).
- Produces: the superpowers lane rules Task 5 points at via `references/migrate-superpowers.md`, including the exact `.superpowers/linear.yml` schema the execute stage emits.

- [ ] **Step 1: Write `references/migrate-superpowers.md` with exactly this content**

````markdown
# Migration Lane: superpowers File Artifacts

Read when `/migrate-linear-tracking` detects superpowers file-based tracking: `docs/superpowers/specs/`, `docs/superpowers/plans/` (or the older layout `docs/specs/`, `docs/plans/` in repos that predate the superpowers paths), or a `.superpowers/` directory without `linear.yml`.

## What the artifacts look like

- **Spec:** `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`; long-form prose.
- **Plan:** `docs/superpowers/plans/YYYY-MM-DD-<feature>.md`; a header (Goal, Architecture, Tech Stack, Global Constraints) followed by `### Task N: <name>` sections whose steps are `- [ ]` checkboxes.

## Mapping

| Artifact | Linear entity |
|---|---|
| Plan (one feature) | Parent issue; description = plan header plus a link to the spec Document |
| Plan task | Sub-issue titled `Task N: <name>`; description = that task's steps as a markdown checklist |
| Task ordering | `blocks` relations following task order (Task N blocks Task N+1) unless the plan marks tasks as parallelizable |
| Spec | Linear Document titled `Spec: <feature>` in the repo's project, linked from the parent issue |

## Completion rules

- A plan task counts as completed only when every one of its checkboxes is ticked. A task with any unchecked box imports as open, with its already-ticked boxes pre-ticked in the sub-issue description.
- Import scope is chosen per plan at the confirm gate: open work only; open plus completed; everything. Opted-in completed tasks are created directly in the Done state.

## Oversized or asset-laden specs

When a spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds a short summary plus a permalink to the file in the repo instead of the full body. Never paste a partial body.

## Go-forward config: `.superpowers/linear.yml`

superpowers-only repos get the config file superpowers' own `linear-workflow` skill reads, so go-forward tracking activates natively. Emit exactly this schema:

```yaml
team: TEAM_KEY             # Linear team key
project: "project-name"    # this repo's Linear project, name or ID
github_integration: true   # or false; ask the human, do not guess
estimation: none           # the team's estimation setting, read from Linear
```

Notes:

- superpowers requires a project (its spec Documents live in one). Confirm an existing project with the human or create one named after the repo; the `none` sentinel from the mattpocock template does not apply here.
- Read the team's estimation setting from Linear; if it cannot be read, ask the human.
- If the repo also uses mattpocock-skills, write the mattpocock adapter file as well; the two configs coexist, one per framework.

## Provenance and annotation

- Every created issue's description ends with the provenance line: `Migrated from <repo-relative path> @ <short-sha>` (plan and spec files are tracked, so the commit form always applies here).
- Annotate sources immediately after each creation, never batched:
  - Parent issue created: add `> Migrated: <IDENTIFIER>` directly under the plan's H1 title.
  - Sub-issue created: add `> Migrated: <IDENTIFIER>` directly under that task's `### Task N:` heading.
  - Spec Document created: add `> Migrated: <Document URL>` directly under the spec's H1 title.
- Dedup at inventory: search the team's issues for the provenance path and for matching titles; hits are proposed as "annotate source, link, do not create".
````

- [ ] **Step 2: Verify structure and style**

Run: `grep -c '^## ' references/migrate-superpowers.md`
Expected: `6`

Run: `grep -c '—' references/migrate-superpowers.md || true`
Expected: `0`

- [ ] **Step 3: Commit**

```bash
git add references/migrate-superpowers.md
git commit -m "feat: add superpowers lane reference with linear.yml emission schema"
```

---

### Task 4: scratch-tickets lane reference

**Files:**
- Create: `references/migrate-scratch.md`

**Interfaces:**
- Consumes: global marker strings.
- Produces: the scratch lane rules Task 5 points at via `references/migrate-scratch.md`, including the exact ticket-file grammar (which contains two em dashes as part of the quoted upstream format).

- [ ] **Step 1: Write `references/migrate-scratch.md` with exactly this content**

````markdown
# Migration Lane: mattpocock Local Tickets

Read when `/migrate-linear-tracking` detects local ticket files under `.scratch/*/issues/`. These are the files mattpocock-skills' `to-tickets` writes when the tracker is "local files".

## Ticket file format

Path: `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first). Body, quoting the to-tickets template (the em dashes below are part of that upstream format; match them exactly):

```markdown
# <NN> — <Ticket title>

**What to build:** the end-to-end behaviour this ticket makes work.

**Blocked by:** the numbers/titles of the tickets that gate this one, or "None — can start immediately".

**Status:** ready-for-agent

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2
```

## Parsing rules

- **Title:** the text after the dash in the H1; truncate to 255 characters for the Linear title.
- **Edges:** each entry in "Blocked by" names a blocker; create the native relation with the blocker issue blocking this ticket's issue (mind the direction). The literal "None" value means no relations; absence of a relation means parallelizable.
- **Cycle check:** build the edge graph across the feature set and reject cycles at inventory time; a cycle is a manifest error the human resolves at the confirm gate, not something to repair silently.
- **Status:** the `**Status:**` value is a triage role; map it to the Linear label of the same name, or to its recorded override.
- **Completion:** a ticket counts as completed when every acceptance checkbox is ticked. Import scope (open only; open plus completed; everything) is chosen per feature-slug set at the confirm gate; opted-in completed tickets are created directly in Done.

## Mapping

| Ticket element | Linear entity |
|---|---|
| Ticket file | Issue, created in dependency order (blockers first); sub-issue when the feature set records a known parent issue, standalone otherwise |
| Blocked-by entry | Native `blocks` relation, blocker blocks blocked |
| Acceptance criteria | Markdown checklist in the issue description |
| Status triage role | Linear label (plus the `agent` label on every created issue; self-assign, and treat assignment failure as non-fatal) |

## Provenance and annotation

- `.scratch/` is typically gitignored, so the provenance line uses the untracked form: `Migrated from <repo-relative path> (untracked, YYYY-MM-DD)`. Use the tracked form `Migrated from <repo-relative path> @ <short-sha>` only when the file is actually committed.
- Annotate each ticket file directly under its H1 with `> Migrated: <IDENTIFIER>`, immediately after its issue is created, never batched. A crash mid-run then leaves at most one unannotated issue, which the inventory's Linear-side provenance search still catches.
- Dedup at inventory: search the team's issues for the provenance path and for matching titles; hits are proposed as "annotate source, link, do not create".
````

- [ ] **Step 2: Verify structure and style**

Run: `grep -c '^## ' references/migrate-scratch.md`
Expected: `4`

Run: `grep -c '—' references/migrate-scratch.md || true`
Expected: `2` (both inside the quoted upstream ticket template; none elsewhere)

- [ ] **Step 3: Commit**

```bash
git add references/migrate-scratch.md
git commit -m "feat: add scratch-tickets lane reference with ticket grammar and edge rules"
```

---

### Task 5: The migrate-linear-tracking skill

**Files:**
- Create: `skills/migrate-linear-tracking/SKILL.md`

**Interfaces:**
- Consumes: the three lane references (Tasks 2, 3, 4) by relative path; `skills/setup-linear-tracking/SKILL.md` steps 1 through 4 (provisioning playbook); the template markers from Task 1.
- Produces: the `/migrate-linear-tracking` entry point Task 6 registers in the plugin manifest.

- [ ] **Step 1: Write `skills/migrate-linear-tracking/SKILL.md` with exactly this content**

````markdown
---
name: migrate-linear-tracking
description: Migrate a repo's existing tracked work into Linear under linear-tracking conventions. Handles three sources, alone or together: a hand-rolled Linear docs/agents/issue-tracker.md (retrofit, wayfinder preserved), superpowers spec/plan files, and mattpocock .scratch ticket files. Inventories first and writes nothing until your human partner approves the manifest. Run when your human partner asks to migrate existing tracking into Linear.
disable-model-invocation: true
---

# Migrate Linear Tracking

Bring this repo's existing tracked work into Linear under the linear-tracking conventions. Five stages, in order, with a hard read-only boundary before stage 3: no writes to Linear or the repo before the manifest is approved.

**Announce at start:** "Using the migrate-linear-tracking skill to migrate this repo's tracked work into Linear."

## 1. Detect

Verify Linear access first via the ladder: Linear MCP tools if present; otherwise GraphQL via curl with `LINEAR_API_KEY` (recipes: `references/graphql.md` at the plugin root, two directories up from this SKILL.md). If neither works, stop and tell your human partner; write nothing.

Probe the repo for all three sources. Read each detected lane's reference (plugin root, two directories up) before inventorying it; multiple detected lanes proceed together under one manifest.

| Lane | Signals | Reference |
|---|---|---|
| Retrofit | `docs/agents/issue-tracker.md` naming Linear as the tracker | `references/migrate-retrofit.md` |
| superpowers | `docs/superpowers/specs/` or `docs/superpowers/plans/` (or older `docs/specs/`, `docs/plans/`); `.superpowers/` without `linear.yml` | `references/migrate-superpowers.md` |
| Scratch | ticket files under `.scratch/*/issues/` | `references/migrate-scratch.md` |

If `docs/agents/issue-tracker.md` exists but names GitHub, GitLab, or local files, importing into Linear is a tracker switch: record it as a flagged item for the confirm gate ("this repo currently tracks in <tracker>; migrating re-points it to Linear").

If nothing is detected, say so and suggest `/setup-linear-tracking` instead; there is nothing to migrate.

## 2. Inventory (read-only, both sides)

Build one migration manifest per the lane references. It must include:

- Retrofit: config validation results (stale entries flagged), the repo-reachable candidate issue set with one exact proposed change per open issue, the closed-issue count with opt-in, and proposed near-miss mappings for existing states and labels.
- Imports: each feature or plan found, its open and completed item counts, the proposed Linear structure (parents, sub-issues, `blocks` edges, Documents), and cycle-check results.
- Dedup: candidates matched against the team's existing issues by title and by provenance line are listed as "annotate source, link, do not create".
- Already-migrated items (either marker present) listed as "skipped".

Group large manifests by feature or plan with counts; offer drill-down before asking for approval.

## 3. Confirm

Present the manifest and let your human partner choose:

- Per feature or plan: import scope (open only; open plus completed; everything).
- Per issue: each retrofit backfill change.
- Flagged items, always called out individually and never auto-approved: replacing an explicit MCP-only or "do not fall back" rule with the access ladder (it may encode a deliberate no-API-keys policy), and any tracker switch.

Nothing is written before this gate passes. Record exactly what was approved; the execute stage applies that and nothing more.

## 4. Execute

1. **Provision** the team following `skills/setup-linear-tracking/SKILL.md` steps 1 through 4 (sibling skill, one directory up), honoring the approved near-miss mappings: create nothing that has a mapping, and record mappings as overrides in the config written next.
2. **Write the go-forward config.** Repos with mattpocock-skills (and every retrofit) get the merged `docs/agents/issue-tracker.md` per the retrofit reference's Merge rules, plus `docs/agents/linear-graphql.md` copied from the plugin's `references/graphql.md` if missing. superpowers-only repos get `.superpowers/linear.yml` per the superpowers reference. A repo using both frameworks gets both files.
3. **Import** approved items per lane rules: issues created in dependency order (blockers first) with native `blocks` relations, the `agent` label plus the mapped triage label, and self-assignment (assignment failure is non-fatal; note it in the report). Specs become Linear Documents; opted-in completed items are created directly in Done.
4. **Backfill** retrofit changes per the retrofit reference's Backfill rules: re-read each issue immediately before writing; apply only what was approved; additive only.
5. **Annotate each source item immediately** after its issue or Document is created, using `> Migrated: <IDENTIFIER>`; never batch annotations.
6. **Commit** the repo changes (config files, annotations) as their own commit; if the working tree is dirty, warn your human partner first and keep migration changes out of their uncommitted work:

```bash
git add docs/agents/ .superpowers/ docs/superpowers/ .scratch/ 2>/dev/null; git add -u
git commit -m "chore: migrate existing tracking into Linear"
```

## 5. Report

Summarize what landed, with Linear links per created or changed item. Anything that could not land gets a `SYNC-TODO:` line so it is uploaded when access returns; Linear becoming unreachable mid-execute means stop, report what landed, and rely on the markers to make the re-run resume cleanly. Note non-fatal issues (assignment failures, provisioning steps that needed admin permissions) plainly.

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
````

- [ ] **Step 2: Verify structure and style**

Run: `grep -c '^## ' skills/migrate-linear-tracking/SKILL.md`
Expected: `6`

Run: `grep -c '—' skills/migrate-linear-tracking/SKILL.md || true`
Expected: `0`

Run: `grep -c 'references/migrate-retrofit.md\|references/migrate-superpowers.md\|references/migrate-scratch.md' skills/migrate-linear-tracking/SKILL.md`
Expected: `3` or more (all three lane references cited)

- [ ] **Step 3: Commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md
git commit -m "feat: add migrate-linear-tracking skill (detect, inventory, confirm, execute, report)"
```

---

### Task 6: Manifest and README

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `README.md`

**Interfaces:**
- Consumes: the skill directory from Task 5.
- Produces: the installable plugin surface; nothing downstream.

- [ ] **Step 1: Register the skill and bump the version in `.claude-plugin/plugin.json`**

Change `"version": "0.1.0"` to `"version": "0.2.0"` and change the `skills` array to:

```json
  "skills": [
    "./skills/setup-linear-tracking",
    "./skills/migrate-linear-tracking"
  ]
```

- [ ] **Step 2: Update the README's "What's inside" table**

Add these rows to the table (after the `setup-linear-tracking` row):

```markdown
| `skills/migrate-linear-tracking/` | The migration skill: inventories existing tracking (hand-rolled Linear adapters, superpowers plans/specs, `.scratch` tickets) and brings approved work into Linear |
| `references/migrate-retrofit.md` | Retrofit lane: upgrading hand-rolled Linear adapter files, wayfinder preserved |
| `references/migrate-superpowers.md` | Import lane: superpowers specs/plans, including the `.superpowers/linear.yml` it emits |
| `references/migrate-scratch.md` | Import lane: mattpocock `.scratch` ticket files |
```

- [ ] **Step 3: Add a Migration section to the README**

Insert after the Install section:

````markdown
## Migrating existing work

In a repo that already tracks work somewhere (a hand-rolled Linear `issue-tracker.md`, superpowers plan/spec files, or `.scratch` ticket files), run:

```
/migrate-linear-tracking
```

The skill inventories what it finds and writes nothing until you approve the manifest: per-plan import scope, per-issue retrofit changes, and flagged items (tracker switches, MCP-only rule replacements) are all confirmed explicitly. Re-running is safe; provenance markers on both sides prevent duplicates.
````

- [ ] **Step 4: Extend the acceptance test and trim out-of-scope**

Append to the README's Acceptance test section:

```markdown
Migration acceptance (see the spec for full detail):

4. Retrofit: in a repo with a hand-rolled Linear adapter and a wayfinder map, run `/migrate-linear-tracking`. Verify the merged `issue-tracker.md` preserves the Wayfinding section verbatim, provisioning gaps were filled or mapped, the MCP-only override was flagged at confirm, and backfill touched only approved issues (labels only on claimed tickets, closed issues skipped).
5. Import: in a repo with one superpowers plan (one partially-checked task) and one `.scratch` ticket set with blocking edges, run `/migrate-linear-tracking`. Verify structure, edge direction, provenance lines, source annotations, Done-state creation for opted-in completed items, and that a second run proposes nothing.
6. superpowers config: in a superpowers-only repo, verify the emitted `.superpowers/linear.yml` matches linear-workflow's documented schema (team, project, github_integration, estimation) and that a superpowers session with the file present activates Linear tracking.
```

In the Out of scope section, replace:

```markdown
Migration of existing tickets, cross-repo product projects, cycles, estimates, and stage labels.
```

with:

```markdown
Cross-repo product projects, cycles, estimates, stage labels, bulk import from GitHub/GitLab trackers, and two-way sync after migration.
```

- [ ] **Step 5: Verify**

Run: `python3 -c "import json; json.load(open('.claude-plugin/plugin.json'))" && echo OK`
Expected: `OK`

Run: `grep -c 'migrate-linear-tracking' README.md`
Expected: `2` or more

Run: `grep -c '—' README.md || true`
Expected: `0`

- [ ] **Step 6: Commit**

```bash
git add .claude-plugin/plugin.json README.md
git commit -m "feat: register migrate-linear-tracking skill; document migration in README"
```
