# Spec/Plan Retirement Lifecycle Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the spec/plan retirement lifecycle from `docs/specs/2026-08-28-spec-plan-retirement-design.md` to the linear-tracking plugin, and remove every trace of the fictional `.superpowers/linear.yml` / `linear-workflow` integration.

**Architecture:** This plugin is markdown only: a template adapter that tracked-repo sessions read, reference files the skills load, and two SKILL.md pipelines. The lifecycle rule lands in the template (the only file go-forward sessions read); the migration skill and its superpowers lane reference gain retroactive retirement; fundamentals, the old design spec, and the README are brought into agreement.

**Tech Stack:** Markdown, git, grep for verification. No code, no test runner.

## Global Constraints

- Never use em dashes in new or edited prose; use semicolons or colons (user writing style).
- Oversized-spec threshold is exactly `20,000 characters`, or any reference to repo-relative assets (images, attachments); the fallback is summary plus commit-pinned permalink, never a partial body.
- Retired-spec Document title is exactly `Spec: <feature>`.
- Ledger path is exactly `docs/agents/design-history.md`; it is the only repo pointer; per-spec stub files are forbidden.
- Retirement order is create-Document-first, delete-files-second, one commit.
- Git staging is by exact path only; never `git add -u` or directory adds (existing repo rule).
- All work happens in the current worktree: `/Users/btw/devOS/skills/linear-tracking/.claude/worktrees/specs-linear-issues-450204`.

---

### Task 1: Template adapter gains the retirement lifecycle

**Files:**
- Modify: `templates/issue-tracker.linear.md` (line 35 and a new section after line 43)

**Interfaces:**
- Produces: the section heading `## Retiring specs and plans` and the ledger format block; Tasks 3 and 4 refer to this section by that exact heading, and Task 5's README test references the ledger header text.

- [x] **Step 1: Replace the in-flight spec rule (line 35)**

In `templates/issue-tracker.linear.md`, replace this line in the "Publishing tickets (to-tickets)" section:

```markdown
- Long-form specs go in a Linear Document in the project when one is set, linked from the parent issue; never paste a spec into an issue description. With no project, keep the spec in the repo and link a permalink from the parent issue.
```

with:

```markdown
- An in-flight spec's single source of truth is its repo file: link a repo permalink from the parent issue. Never paste a spec into an issue description, and never copy an in-flight spec into a Linear Document; the Document is created only at retirement (see "Retiring specs and plans" below).
```

- [x] **Step 2: Add the retirement section**

Insert the following after the "Working conventions (every session)" section (after line 43, before the `<!-- WAYFINDING-SECTION ... -->` comment):

````markdown
## Retiring specs and plans

Spec and plan files live in the repo only while their work is in flight; leftover files pollute agent context (stale designs, unchecked boxes that look like open work). When you observe a plan's parent issue reaching Done, retire its documents. Re-read the parent issue first (trust Linear, not memory); if any sub-issue is still open, do not retire.

1. Create a Linear Document titled `Spec: <feature>` in the project, containing the spec file's full body, and link it from the parent issue. Oversized or asset-laden specs (over 20,000 characters, or referencing repo-relative images or attachments): the Document holds a short summary plus a commit-pinned permalink instead; never a partial body. When project is `none`, skip the Document; the ledger's commit-pinned permalink is the archive.
2. Append one row to `docs/agents/design-history.md`, creating the file with the header below if it does not exist.
3. Delete the spec file and the plan file. The plan gets no archive: its content already lives in the parent issue and sub-issues, and git history keeps the file.
4. Commit the deletions and the ledger row together, staging each path exactly:

```bash
git add docs/agents/design-history.md <spec path> <plan path>
git commit -m "chore: retire <feature> spec and plan"
```

Order matters: create the Document before deleting files, so a crash leaves a harmless duplicate Document (caught by title dedup on the next attempt), never a lost spec. If Linear is unreachable, skip retirement, leave the files in place, and add a `SYNC-TODO:` line to your report. Never create per-spec stub files; the ledger is the only pointer the repo keeps.

Ledger format:

```markdown
# Design History

Retired specs live in Linear Documents; this ledger is the index.
Fetch the Document when you need historical design rationale. Do not
treat entries here as open work.

| Spec | Linear Document | Completed | Last version |
|---|---|---|---|
```

Each row holds: the spec title; the Linear Document URL (or `none`, when the repo tracks without a project); the completion date; a commit-pinned permalink to the file's last version (`https://github.com/<org>/<repo>/blob/<sha>/<path>`, using the current HEAD SHA at retirement time, which survives the deletion).
````

Note: the inserted section itself contains triple-backtick fences (the bash block and the ledger format); when writing it into the template, keep those inner fences at three backticks exactly as shown above.

- [x] **Step 3: Verify**

Run: `grep -c "Retiring specs and plans" templates/issue-tracker.linear.md`
Expected: `2` (section heading plus the cross-reference from Step 1)

Run: `grep -n "Long-form specs go in a Linear Document" templates/issue-tracker.linear.md`
Expected: no output (exit 1); the old rule is gone

Run: `grep -n "design-history.md" templates/issue-tracker.linear.md`
Expected: at least two hits (step 2 of the procedure and the git add line)

- [x] **Step 4: Commit**

```bash
git add templates/issue-tracker.linear.md
git commit -m "feat: add spec/plan retirement lifecycle to template adapter"
```

---

### Task 2: Fundamentals drop the fictional superpowers config and adopt the retired-spec mapping

**Files:**
- Modify: `references/fundamentals.md` (lines 3, 11-16, and the entity-mapping table at lines 20-26)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: the config-as-flag section names `docs/agents/issue-tracker.md` as the file for both frameworks; Task 3 and Task 4 rely on that being the documented go-forward config for superpowers-only repos.

- [x] **Step 1: Fix the provenance claim (line 3)**

Replace:

```markdown
Framework-agnostic invariants for agent skill frameworks that track work in Linear. Extracted from the superpowers `linear-workflow` skill; every framework binding (a template or skill that adapts a specific framework) must honor all eight invariants below.
```

with:

```markdown
Framework-agnostic invariants for agent skill frameworks that track work in Linear. Every framework binding (a template or skill that adapts a specific framework) must honor all eight invariants below.
```

(Verified 2026-08-28: `obra/superpowers` contains no `linear-workflow` skill and reads no Linear config file; the extraction claim was wrong.)

- [x] **Step 2: Rewrite the config-as-flag file list (lines 13-14)**

Replace:

```markdown
- superpowers: `.superpowers/linear.yml`
- mattpocock-skills: `docs/agents/issue-tracker.md`
```

with:

```markdown
- mattpocock-skills: `docs/agents/issue-tracker.md`
- superpowers: also `docs/agents/issue-tracker.md`; no superpowers skill reads a Linear config natively, so sessions in superpowers repos read the adapter file directly
```

- [x] **Step 3: Update the entity-mapping table**

In the table at lines 20-26, replace the row:

```markdown
| Long-form document (spec, plan header) | Linear Document in the project when one is set (otherwise a repo permalink), linked from issues, never pasted into them |
```

with these two rows:

```markdown
| In-flight long-form document (spec, plan header) | Repo file, linked from issues by permalink, never pasted into them and never copied to a Document while work is in flight |
| Retired spec (its plan's work is complete) | Linear Document titled `Spec: <feature>` in the project, indexed by one row in the repo's `docs/agents/design-history.md` ledger; the plan file is deleted, not archived |
```

- [x] **Step 4: Verify**

Run: `grep -n "linear.yml" references/fundamentals.md`
Expected: no output (exit 1)

Run: `grep -c "design-history.md" references/fundamentals.md`
Expected: `1`

Run: `grep -n "Extracted from" references/fundamentals.md`
Expected: no output (exit 1)

- [x] **Step 5: Commit**

```bash
git add references/fundamentals.md
git commit -m "fix: drop fictional superpowers linear.yml from fundamentals; map retired specs"
```

---

### Task 3: Superpowers lane reference: permalinks in flight, retirement for completed, adapter as go-forward config

**Files:**
- Modify: `references/migrate-superpowers.md` (mapping table line 17, Completion rules, Oversized section line 24-26, the whole `## Go-forward config` section at lines 28-43, Provenance section lines 45-53)

**Interfaces:**
- Consumes: the template's `## Retiring specs and plans` section (Task 1) and fundamentals' config-as-flag rule (Task 2), both referenced by name.
- Produces: the manifest line-item shape "propose retirement per completed plan" that Task 4's SKILL.md inventory/execute wording points at.

- [x] **Step 1: Update the mapping table spec row (line 17)**

Replace:

```markdown
| Spec | Linear Document titled `Spec: <feature>` in the repo's project, linked from the parent issue |
```

with:

```markdown
| Spec (its plan has open work) | Stays in the repo; the parent issue links a repo permalink. No Document is created for an in-flight spec |
| Spec (its plan is fully complete) | Retired per the adapter's "Retiring specs and plans" section: Linear Document titled `Spec: <feature>`, ledger row, files deleted; opt-in at the confirm gate |
```

- [x] **Step 2: Extend the Completion rules section**

After the existing two bullets (lines 21-22), add:

```markdown
- A fully completed plan (every task's every checkbox ticked) is additionally proposed for **retirement** in the manifest, as its own opt-in line item per plan: archive the spec as a Linear Document, append one row to `docs/agents/design-history.md`, delete the spec and plan files, one commit. Execution order and ledger format follow the adapter template's "Retiring specs and plans" section exactly. Declining retirement leaves the files in place, annotated as usual.
```

- [x] **Step 3: Scope the oversized rule to Document creation**

Replace the section body at line 26:

```markdown
When a spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds a short summary plus a permalink to the file in the repo instead of the full body. Never paste a partial body.
```

with:

```markdown
When a retired spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds a short summary plus a commit-pinned permalink to the file's last version instead of the full body. Never paste a partial body. (In-flight specs never get a Document, so this rule only applies at retirement.)
```

- [x] **Step 4: Replace the go-forward config section (lines 28-43)**

Replace the entire `## Go-forward config: \`.superpowers/linear.yml\`` section (heading, prose, the YAML block, and the Notes list) with:

```markdown
## Go-forward config: the adapter file

superpowers-only repos get `docs/agents/issue-tracker.md` (the same adapter every other lane gets), written from `templates/issue-tracker.linear.md` per the retrofit reference's Merge rules, plus `docs/agents/linear-graphql.md` if missing. No superpowers skill reads a Linear config file natively (verified against `obra/superpowers`, 2026-08-28), so the adapter file is the go-forward contract for sessions in these repos too; there is no `.superpowers/linear.yml` and nothing must emit one.

Notes:

- A project is optional here as everywhere: retired-spec Documents need a project, so when the team tracks without one, retirement skips the Document and the ledger permalink is the archive (adapter template, "Retiring specs and plans").
- If the repo also uses mattpocock-skills, the single adapter file serves both; there is no second config.
```

- [x] **Step 5: Update provenance/annotation for retired sources**

In the Provenance and annotation section, replace the bullet:

```markdown
  - Spec Document created: add `> Migrated: <Document URL>` directly under the spec's H1 title.
```

with:

```markdown
  - Spec retired (Document created, files deleted): no source annotation is possible; the ledger row plus the issue-side provenance line carry the linkage. Annotate nothing.
  - Spec left in flight: no Document exists; the parent issue's permalink is the only Linear-side reference, and the spec file gets no annotation.
```

- [x] **Step 6: Verify**

Run: `grep -n "linear.yml" references/migrate-superpowers.md`
Expected: exactly one hit, the detection-signal line 3 (`.superpowers/` directory **without** `linear.yml`); that signal still correctly identifies unconfigured repos

Run: `grep -c "Retiring specs and plans" references/migrate-superpowers.md`
Expected: `3` (mapping row, completion rules, go-forward notes)

Run: `grep -n "github_integration\|estimation: none" references/migrate-superpowers.md`
Expected: no output (exit 1); the invented YAML schema is gone

- [x] **Step 7: Commit**

```bash
git add references/migrate-superpowers.md
git commit -m "feat: superpowers lane adopts retirement lifecycle; drop linear.yml emission"
```

---

### Task 4: Migration SKILL.md picks up retirement and the corrected go-forward config

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md` (Inventory list, Confirm list, Execute steps 2-3, the commit block at lines 60-63)

**Interfaces:**
- Consumes: Task 3's manifest line-item shape ("retirement proposed per completed plan, opt-in").
- Produces: nothing later tasks depend on.

- [x] **Step 1: Add retirement to the Inventory manifest requirements**

In stage 2's bullet list, extend the Imports bullet. Replace:

```markdown
- Imports: each feature or plan found, its open and completed item counts, the proposed Linear structure (parents, sub-issues, `blocks` edges, Documents), and cycle-check results.
```

with:

```markdown
- Imports: each feature or plan found, its open and completed item counts, the proposed Linear structure (parents, sub-issues, `blocks` edges), and cycle-check results. Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item.
```

- [x] **Step 2: Add retirement to the Confirm choices**

In stage 3's list, replace:

```markdown
- Per feature or plan: import scope (open only; open plus completed; everything).
```

with:

```markdown
- Per feature or plan: import scope (open only; open plus completed; everything).
- Per fully completed plan: retirement (archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. File deletion happens only through this approval.
```

- [x] **Step 3: Fix Execute step 2 (go-forward config)**

Replace:

```markdown
2. **Write the go-forward config.** Repos with mattpocock-skills (and every retrofit) get the merged `docs/agents/issue-tracker.md` per the retrofit reference's Merge rules, plus `docs/agents/linear-graphql.md` copied from the plugin's `references/graphql.md` if missing; if the retrofit lane was not detected, read `references/migrate-retrofit.md`'s Merge rules now before writing the file. superpowers-only repos get `.superpowers/linear.yml` per the superpowers reference. A repo using both frameworks gets both files.
```

with:

```markdown
2. **Write the go-forward config.** Every lane gets the merged `docs/agents/issue-tracker.md` per the retrofit reference's Merge rules, plus `docs/agents/linear-graphql.md` copied from the plugin's `references/graphql.md` if missing; if the retrofit lane was not detected, read `references/migrate-retrofit.md`'s Merge rules now before writing the file. superpowers-only repos get this same adapter file (no superpowers skill reads a Linear config natively; see the superpowers reference); nothing emits a `.superpowers/linear.yml`.
```

- [x] **Step 4: Fix Execute step 3 (spec handling and retirement)**

Replace:

```markdown
3. **Import** approved items per lane rules: issues created in dependency order (blockers first) with native `blocks` relations, the `agent` label plus the mapped triage label, and self-assignment (assignment failure is non-fatal; note it in the report). Specs become Linear Documents; opted-in completed items are created directly in Done.
```

with:

```markdown
3. **Import** approved items per lane rules: issues created in dependency order (blockers first) with native `blocks` relations, the `agent` label plus the mapped triage label, and self-assignment (assignment failure is non-fatal; note it in the report). In-flight specs stay in the repo, linked by permalink from their parent issues; opted-in completed items are created directly in Done. Approved retirements then run per the adapter's "Retiring specs and plans" section: Document first, ledger row, file deletions, in that order.
```

- [x] **Step 5: Fix the commit block (lines 59-63)**

Replace:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md .superpowers/linear.yml
git add <each source file you annotated, by exact path>
git commit -m "chore: migrate existing tracking into Linear"
```

with:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md docs/agents/design-history.md
git add <each source file you annotated or deleted, by exact path>
git commit -m "chore: migrate existing tracking into Linear"
```

- [x] **Step 6: Verify**

Run: `grep -n "linear.yml" skills/migrate-linear-tracking/SKILL.md`
Expected: exactly two hits: the detection-signal table row (lane signals, `without linear.yml`) and the Execute step 2 sentence saying nothing emits one

Run: `grep -c "design-history.md" skills/migrate-linear-tracking/SKILL.md`
Expected: `2` (inventory bullet and commit block)

Run: `grep -n "Specs become Linear Documents" skills/migrate-linear-tracking/SKILL.md`
Expected: no output (exit 1)

- [x] **Step 7: Commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md
git commit -m "feat: migration skill applies retirement retroactively; adapter for all lanes"
```

---

### Task 5: Supersede the old design decisions and update the README

**Files:**
- Modify: `docs/specs/2026-08-27-migrate-linear-tracking-design.md` (status header only; per repo convention, superseded specs are annotated, not rewritten)
- Modify: `README.md` (lines 3, 15, and acceptance tests 5-6)

**Interfaces:**
- Consumes: everything prior; this task records the new state of the world.
- Produces: nothing; terminal task.

- [x] **Step 1: Annotate the old design spec**

In `docs/specs/2026-08-27-migrate-linear-tracking-design.md`, replace:

```markdown
**Status:** Approved for planning
```

with:

```markdown
**Status:** Approved for planning; superseded in part by `docs/specs/2026-08-28-spec-plan-retirement-design.md` (decision 6: no `.superpowers/linear.yml` exists to write, superpowers-only repos get the adapter file; the spec row of the import entity mapping: permalink in flight, Document only at retirement; source disposition: deletion allowed with manifest approval; acceptance test 3: replaced)
```

- [x] **Step 2: Fix the README provenance line (line 3)**

Replace:

```markdown
Track agent work in Linear from any skill framework. This plugin extracts the transferable fundamentals of the superpowers `linear-workflow` skill and ships a template-driven adapter for [mattpocock-skills](https://github.com/mattpocock/skills).
```

with:

```markdown
Track agent work in Linear from any skill framework. This plugin defines framework-agnostic Linear tracking fundamentals and ships a template-driven adapter for [mattpocock-skills](https://github.com/mattpocock/skills) and [superpowers](https://github.com/obra/superpowers) repos.
```

- [x] **Step 3: Fix the lane description (line 15)**

Replace:

```markdown
| `references/migrate-superpowers.md` | Import lane: superpowers specs/plans, including the `.superpowers/linear.yml` it emits |
```

with:

```markdown
| `references/migrate-superpowers.md` | Import lane: superpowers specs/plans, including retroactive retirement of completed ones |
```

- [x] **Step 4: Replace acceptance test 6 and add the retirement test**

Replace:

```markdown
6. superpowers config: in a superpowers-only repo, verify the emitted `.superpowers/linear.yml` matches linear-workflow's documented schema (team, project, github_integration, estimation) and that a superpowers session with the file present activates Linear tracking.
```

with:

```markdown
6. superpowers config: in a superpowers-only repo, verify `docs/agents/issue-tracker.md` is written per the merge rules and no `.superpowers/linear.yml` is emitted.
7. Retirement, go-forward: complete a plan's parent issue, run a session against the adapter; verify the Document content matches the spec file (or summary plus permalink when oversized), the `docs/agents/design-history.md` row is well-formed, spec and plan files are deleted in one commit, and a re-run proposes nothing.
8. Retirement, migration: in a repo with one completed and one in-flight plan, verify the completed pair is proposed as an opt-in retirement and the in-flight pair is imported with a permalink link and its files left in place.
```

- [x] **Step 5: Verify repo-wide consistency**

Run: `grep -rn "linear.yml" README.md docs/specs/2026-08-27-migrate-linear-tracking-design.md`
Expected: hits only inside the old spec's original body text and its new supersession note plus README test 6's "no `.superpowers/linear.yml` is emitted"; no line describing it as something the plugin writes going forward

Run: `grep -rln "linear-workflow" README.md references/ templates/ skills/`
Expected: no output (exit 1); the fictional skill is no longer cited as real anywhere outside the dated design specs

- [x] **Step 6: Commit**

```bash
git add docs/specs/2026-08-27-migrate-linear-tracking-design.md README.md
git commit -m "docs: supersede linear.yml decisions; add retirement acceptance tests"
```
