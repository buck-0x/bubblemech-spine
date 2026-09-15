# Spec Deviations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement `docs/specs/2026-09-14-spec-deviations-design.md`: in-flight specs gain a `## Deviations` section recorded as sessions depart from them, and retirement reconciles that section against sub-issue evidence, commits it, and archives intent plus deltas behind a preface.

**Architecture:** This plugin is markdown only: a template adapter that tracked-repo sessions read, reference files the skills load, and two SKILL.md pipelines. The recording rule and the revised retirement flow land in the template (the only file go-forward sessions read); the migration lane reference and skill gain the two reconciliation tiers; fundamentals, the prior design spec, and the README are brought into agreement.

**Tech Stack:** Markdown, git, grep for verification. No code, no test runner.

## Global Constraints

- Never use em dashes in new or edited prose; use semicolons or colons (user writing style).
- The section heading is exactly `## Deviations`; it is always the spec file's last section; it is created on first need, never empty.
- Three entry kinds, spelled exactly: `Changed`, `Dropped`, `Added`. A sub-issue closed as Canceled is always a Dropped candidate.
- Reconstructed entries end with exactly `(reconstructed at retirement)`.
- No-deviation section body is exactly `None recorded; reconciled against all sub-issue evidence at retirement.`
- Migration fallback body is exactly `Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.`
- Unverifiable entry is exactly `Unverifiable: <id> has no PR link or completion comment.`
- Frozen-region report line is exactly `SYNC-TODO: spec frozen region edited mid-flight; baseline <sha>`.
- Reconciliation commit message is exactly `chore: reconcile <feature> spec deviations`, staging the spec path alone.
- Oversized rule wording is `never a partial copy of the frozen sections` (replacing `never a partial body` everywhere it appears).
- Ledger permalink pins the reconciliation commit SHA.
- Git staging is by exact path only; never `git add -u` or directory adds (existing repo rule).
- Existing text this plan does not name stays byte-identical; each step shows the exact old text and the exact new text.

---

### Task 1: Template adapter gains "Recording deviations" and the revised retirement flow

**Files:**
- Modify: `templates/issue-tracker.linear.md` (insert a new section after line 43; replace lines 45-74)

**Interfaces:**
- Produces: the section heading `## Recording deviations` and the revised `## Retiring specs and plans` section. Tasks 2, 3, and 4 refer to both by exact heading; Task 5's README tests reference the `None recorded` and `Not reconciled` bodies and the preface.

- [ ] **Step 1: Insert the "Recording deviations" section**

In `templates/issue-tracker.linear.md`, insert the following between the last bullet of "Working conventions (every session)" (line 43, `- **Missing provisioning:** ...`) and the `## Retiring specs and plans` heading (line 45). Keep one blank line on each side.

````markdown
## Recording deviations

While a plan is in flight its spec file is frozen: everything from the first `##` heading down to the line before `## Deviations` (or to end of file when that section does not exist) stays exactly as approved. Only two parts may change: the header block above the first `##` heading (title, Date, Status, superseded annotations) and the `## Deviations` section. Never rewrite the frozen sections to match the build; the spec records intent, and the Deviations section records reality.

When you knowingly depart from the spec while working a sub-issue, record it before moving on. Create the section on first need (never leave it empty), append one bullet on the sub-issue's branch so it rides that PR or commit, and add one line to the sub-issue's completion comment: `Deviation recorded in spec: <short name>` (if Linear is unreachable for that comment, the file entry is still the record; add a `SYNC-TODO:` line to your report). Three kinds count; implementation details the spec never pinned down (file names, internal helpers, test structure) do not:

- **Changed:** the build contradicts a spec decision, requirement, interface, or scope boundary.
- **Dropped:** a spec item that shipped nowhere. A sub-issue closed as Canceled is always a Dropped candidate.
- **Added:** a shipped capability with no spec basis.

Every entry cites the issue identifier and the PR or commit SHA. The section is always the file's last section:

```markdown
## Deviations

Departures from the design above, recorded as they happened. Each entry
names what the spec said, what was built instead, and why.

- **Spec section 3, retry policy.** Spec: exponential backoff with jitter. Built: fixed 2s retry, three attempts. Why: the upstream API rate-limits per minute, so jitter bought nothing. Issue: ENG-142, PR #88.
- **Dropped: spec section 5, CSV export.** Not built. Why: deferred after the customer withdrew the requirement. Issue: ENG-150 (closed as Canceled).
- **Added: bulk-delete endpoint.** No spec basis. Why: needed for the migration script in ENG-147. Commit 3f9a2c1.
```
````

- [ ] **Step 2: Replace the retirement section (old lines 45-74)**

Replace everything from the `## Retiring specs and plans` heading through the paragraph beginning `Each row holds:` (inclusive) with:

````markdown
## Retiring specs and plans

Spec and plan files live in the repo only while their work is in flight; leftover files pollute agent context (stale designs, unchecked boxes that look like open work). When you observe a plan's parent issue reaching Done, retire its documents. Re-read the parent issue first (trust Linear, not memory); if any sub-issue is still open, do not retire.

1. **Reconcile the Deviations section**, then commit the spec file alone.
   - Frozen-region check: the baseline is the last commit that touched the spec before the parent issue was created, `git log -1 --before=<parent createdAt> --format=%H -- <spec path>` (`createdAt` from the parent issue); if that returns nothing, use the commit that added the file, `git log --diff-filter=A --format=%H -- <spec path>`. Diff the frozen region (first `##` heading through the line before `## Deviations`) of the working file against the baseline's. Any difference goes in your report as `SYNC-TODO: spec frozen region edited mid-flight; baseline <sha>`; never revert it.
   - Evidence, per sub-issue, first rung that yields anything: (1) a PR attachment on the issue: `gh pr view <number> --json title,body,files`; (2) commit SHAs in the completion comment: `git show --stat <sha>` each; (3) neither: add the entry `Unverifiable: <id> has no PR link or completion comment.` and move on. If `gh` is unavailable when a PR exists, fall to rung 2 and note `gh unavailable` in the entry. A sub-issue in Canceled is examined for a Dropped entry regardless of rung; the cancellation is the evidence.
   - Walk the spec's decisions, requirements, interfaces, and scope items against the evidence for Changed, Dropped, and Added items (see "Recording deviations"). Append each unrecorded one as a bullet ending in `(reconstructed at retirement)`.
   - If the section does not exist and nothing diverged, create it with the single line `None recorded; reconciled against all sub-issue evidence at retirement.`
   - Commit, staging the spec path alone; this commit is the spec's last version and its SHA is the ledger permalink:

   ```bash
   git add <spec path>
   git commit -m "chore: reconcile <feature> spec deviations"
   ```

2. Create a Linear Document titled `Spec: <feature>` in the project and link it from the parent issue. The body opens with the preface below, then the spec file's full content, Deviations included. When Changed or Dropped entries touch a majority of the spec's numbered decisions (or of its top-level sections, when it has none), add the preface's second line. Oversized or asset-laden specs (over 20,000 characters, or referencing repo-relative images or attachments): the Document holds the preface, a short summary, the full `## Deviations` section verbatim, and the commit-pinned permalink; never a partial copy of the frozen sections. When project is `none`, skip the Document; the ledger's commit-pinned permalink is the archive.

   ```markdown
   > Design as approved on <spec date>. The Deviations section at the end records where the build departed from it. For what shipped, the parent issue <parent URL> and its PRs or commits are authoritative.
   > Substantially diverged; read the Deviations section first.
   ```

3. Append one row to `docs/agents/design-history.md`, creating the file with the header below if it does not exist.
4. Delete the spec file and the plan file. The plan gets no archive: its content already lives in the parent issue and sub-issues, and git history keeps the file. A plan with no spec file retires by plan deletion alone: no reconciliation, no Document, no ledger row.
5. Commit the deletions and the ledger row together, staging each path exactly:

```bash
git add docs/agents/design-history.md <spec path> <plan path>
git commit -m "chore: retire <feature> spec and plan"
```

Order matters: the reconciliation commit precedes the Document, and the Document precedes the deletions. A crash after step 1 leaves a committed reconciled spec in the repo; a crash after step 2 leaves a harmless duplicate Document (caught by title dedup on the next attempt). Nothing is lost at any point, including when project is `none`. If Linear is unreachable, skip retirement, leave the files in place, and add a `SYNC-TODO:` line to your report. Never create per-spec stub files; the ledger is the only pointer the repo keeps.

Ledger format:

```markdown
# Design History

Retired specs live in Linear Documents; this ledger is the index.
Fetch the Document when you need historical design rationale. Do not
treat entries here as open work.

| Spec | Linear Document | Completed | Last version |
|---|---|---|---|
```

Each row holds: the spec title; the Linear Document URL (or `none`, when the repo tracks without a project); the completion date; a commit-pinned permalink to the file's last version (`https://github.com/<org>/<repo>/blob/<sha>/<path>`, where `<sha>` is the reconciliation commit from step 1, which survives the deletion).
````

- [ ] **Step 3: Verify**

Run from the repo root:

```bash
grep -c '^## Recording deviations$' templates/issue-tracker.linear.md
grep -c '^## Retiring specs and plans$' templates/issue-tracker.linear.md
grep -c 'reconstructed at retirement' templates/issue-tracker.linear.md
grep -c 'None recorded; reconciled against all sub-issue evidence at retirement.' templates/issue-tracker.linear.md
grep -c 'chore: reconcile <feature> spec deviations' templates/issue-tracker.linear.md
grep -c 'never a partial body' templates/issue-tracker.linear.md
grep -c 'current HEAD SHA' templates/issue-tracker.linear.md
grep -c 'never a partial copy of the frozen sections' templates/issue-tracker.linear.md
grep -c -- '—' templates/issue-tracker.linear.md
grep -n 'WAYFINDING-SECTION' templates/issue-tracker.linear.md
```

Expected: `1`, `1`, `1`, `1`, `1`, `0`, `0`, `1`, `0`, and one line for the wayfinding marker (it must still sit between the ledger paragraph and `## If this file is not enough`).

- [ ] **Step 4: Commit**

```bash
git add templates/issue-tracker.linear.md
git commit -m "feat: adapter records spec deviations; retirement reconciles and commits them"
```

---

### Task 2: Fundamentals entity mapping names the Deviations section

**Files:**
- Modify: `references/fundamentals.md:25-26`

**Interfaces:**
- Consumes: the headings `## Recording deviations` and `## Retiring specs and plans` from Task 1.

- [ ] **Step 1: Replace the two spec rows in the entity mapping table**

Replace this row:

```markdown
| In-flight long-form document (spec, plan header) | Repo file, linked from issues by permalink, never pasted into them and never copied to a Document while work is in flight |
```

with:

```markdown
| In-flight long-form document (spec, plan header) | Repo file, linked from issues by permalink, never pasted into them and never copied to a Document while work is in flight; a spec's frozen sections are never edited, and its only mid-flight changes are the header block and the appended `## Deviations` section (adapter template, "Recording deviations") |
```

Replace this row:

```markdown
| Retired spec (its plan's work is complete) | Linear Document titled `Spec: <feature>` in the project (or the ledger's commit-pinned permalink when the repo tracks without a project), indexed by one row in the repo's `docs/agents/design-history.md` ledger; the plan file is deleted, not archived |
```

with:

```markdown
| Retired spec (its plan's work is complete) | Linear Document titled `Spec: <feature>` in the project (or the ledger's commit-pinned permalink when the repo tracks without a project), holding a preface, the frozen spec, and its reconciled `## Deviations` section; indexed by one row in the repo's `docs/agents/design-history.md` ledger whose permalink pins the reconciliation commit; the plan file is deleted, not archived |
```

- [ ] **Step 2: Verify**

```bash
grep -c 'Recording deviations' references/fundamentals.md
grep -c 'reconciled `## Deviations` section' references/fundamentals.md
grep -c -- '—' references/fundamentals.md
```

Expected: `1`, `1`, `0`.

- [ ] **Step 3: Commit**

```bash
git add references/fundamentals.md
git commit -m "docs: fundamentals map the Deviations section for in-flight and retired specs"
```

---

### Task 3: Superpowers lane reference gains the reconciliation tiers

**Files:**
- Modify: `references/migrate-superpowers.md:18,24,28,36`

**Interfaces:**
- Consumes: Task 1's headings.
- Produces: the tier names `reconciled` and `not reconciled` that Task 4's manifest line item uses, and the subsection heading `## Reconciliation tiers at retirement`.

- [ ] **Step 1: Update the completed-spec mapping row (line 18)**

Replace:

```markdown
| Spec (its plan is fully complete) | Retired per the adapter's "Retiring specs and plans" section: Linear Document titled `Spec: <feature>`, ledger row, files deleted; opt-in at the confirm gate |
```

with:

```markdown
| Spec (its plan is fully complete) | Retired per the adapter's "Retiring specs and plans" section: `## Deviations` reconciled and committed at the tier named in the manifest (below), Linear Document titled `Spec: <feature>`, ledger row, files deleted; opt-in at the confirm gate |
```

- [ ] **Step 2: Fix the retirement commit rule in Completion rules (line 24)**

Replace the final sentence of the retirement bullet:

```markdown
During migration, retirement deletions and ledger rows ride the single migration commit rather than per-feature retirement commits.
```

with:

```markdown
During migration, each retired spec's reconciliation edit is committed alone first (`chore: reconcile <feature> spec deviations`, one commit per plan, so the edit is not lost with the deletion, and the ledger permalink pins that SHA); the deletions and ledger rows then ride the single migration commit rather than per-feature retirement commits.
```

- [ ] **Step 3: Add the reconciliation tiers subsection**

Insert after the Completion rules section (after line 24, before `## Oversized or asset-laden specs`):

```markdown
## Reconciliation tiers at retirement

Completed plans found at inventory predate the Deviations rule, and migration creates most sub-issues itself, in Done, with no PR or commit evidence. The manifest names one of two tiers per proposed retirement:

- **reconciled:** dedup matched pre-existing Linear issues for this plan's tasks and they carry PR attachments or completion comments with commit SHAs. Run the adapter's full reconciliation pass (frozen-region check, evidence ladder, reconstructed entries, `None recorded` when nothing diverged).
- **not reconciled:** anything else. Write the `## Deviations` section with the single line `Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.` Never write `None recorded` from silence, and never reconstruct deviations from git archaeology.

Either way the section is committed alone before the migration commit, per Completion rules.
```

- [ ] **Step 4: Reword the oversized rule (line 28, now shifted)**

Replace:

```markdown
When a retired spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds a short summary plus a commit-pinned permalink to the file's last version instead of the full body. Never paste a partial body. (In-flight specs never get a Document, so this rule only applies at retirement.)
```

with:

```markdown
When a retired spec exceeds 20,000 characters, or references repo-relative assets (images, attachments), the Linear Document holds the preface, a short summary, the full `## Deviations` section verbatim, and a commit-pinned permalink to the file's last version instead of the full body. Never paste a partial copy of the frozen sections. (In-flight specs never get a Document, so this rule only applies at retirement.)
```

- [ ] **Step 5: Verify**

```bash
grep -c '^## Reconciliation tiers at retirement$' references/migrate-superpowers.md
grep -c 'Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.' references/migrate-superpowers.md
grep -c 'chore: reconcile <feature> spec deviations' references/migrate-superpowers.md
grep -c 'partial body' references/migrate-superpowers.md
grep -c 'never a partial copy of the frozen sections' references/migrate-superpowers.md
grep -c -- '—' references/migrate-superpowers.md
```

Expected: `1`, `1`, `1`, `0`, `1`, `0`.

- [ ] **Step 6: Commit**

```bash
git add references/migrate-superpowers.md
git commit -m "feat: superpowers lane reconciles deviations in two tiers at retirement"
```

---

### Task 4: Migration SKILL.md names the tier and orders the reconciliation commit

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md:34,45,55`

**Interfaces:**
- Consumes: tier names `reconciled` / `not reconciled` and the heading `## Reconciliation tiers at retirement` from Task 3.

- [ ] **Step 1: Inventory manifest names the tier (line 34)**

Replace the final sentence of the Imports bullet:

```markdown
Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item.
```

with:

```markdown
Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item that names its reconciliation tier, `reconciled` or `not reconciled`, per the superpowers reference's "Reconciliation tiers at retirement".
```

- [ ] **Step 2: Confirm choice shows the tier (line 45)**

Replace:

```markdown
- Per fully completed plan: retirement (archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. File deletion happens only through this approval.
```

with:

```markdown
- Per fully completed plan: retirement (reconcile the spec's Deviations section at the stated tier, archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. File deletion happens only through this approval.
```

- [ ] **Step 3: Execute step orders the reconciliation commit (line 55)**

Replace the final sentence of Execute step 3:

```markdown
Approved retirements then run per the adapter's "Retiring specs and plans" section: Document first, ledger row, file deletions, in that order.
```

with:

```markdown
Approved retirements then run per the adapter's "Retiring specs and plans" section: reconciliation commit first (the spec file alone, at the approved tier), then Document, ledger row, file deletions, in that order.
```

- [ ] **Step 4: Verify**

```bash
grep -c 'Reconciliation tiers at retirement' skills/migrate-linear-tracking/SKILL.md
grep -c 'reconciliation commit first' skills/migrate-linear-tracking/SKILL.md
grep -c 'at the stated tier' skills/migrate-linear-tracking/SKILL.md
grep -c -- '—' skills/migrate-linear-tracking/SKILL.md
```

Expected: `1`, `1`, `1`, `0`.

- [ ] **Step 5: Commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md
git commit -m "feat: migration manifest names reconciliation tier; execute commits reconciliation first"
```

---

### Task 5: Supersede the prior design in part and extend the README acceptance tests

**Files:**
- Modify: `docs/specs/2026-08-28-spec-plan-retirement-design.md:4`
- Modify: `README.md` (acceptance tests 8 and 9; add 10 and 11)

**Interfaces:**
- Consumes: the exact `None recorded` and `Not reconciled` bodies and the preface from Tasks 1 and 3.

- [ ] **Step 1: Annotate the prior design spec**

In `docs/specs/2026-08-28-spec-plan-retirement-design.md`, replace line 4:

```markdown
**Status:** Approved
```

with:

```markdown
**Status:** Approved; superseded in part by `docs/specs/2026-09-14-spec-deviations-design.md` (decision 3: the archived body opens with a preface and includes the reconciled `## Deviations` section, and the ledger permalink pins the reconciliation commit; decision 6: "never a partial body" becomes "never a partial copy of the frozen sections"; error handling: the reconciliation commit precedes Document creation)
```

- [ ] **Step 2: Extend README acceptance test 8**

Replace:

```markdown
8. Retirement, go-forward: complete a plan's parent issue, run a session against the adapter; verify the Document content matches the spec file (or summary plus permalink when oversized), the `docs/agents/design-history.md` row is well-formed, spec and plan files are deleted in one commit, and a re-run proposes nothing.
```

with:

```markdown
8. Retirement, go-forward: work three sub-issues of one plan. On the first, knowingly deviate from the spec and record it on that sub-issue's branch; verify the `## Deviations` entry rides its PR or commit, cites issue and evidence, and the completion comment carries `Deviation recorded in spec: <short name>`. On the second, deviate without recording. Cancel the third. Edit one line inside the spec's frozen region on a branch. Complete the parent issue and run a session against the adapter; verify a `chore: reconcile <feature> spec deviations` commit exists containing one `(reconstructed at retirement)` entry for the second sub-issue and one Dropped entry for the Canceled one, the report carries `SYNC-TODO: spec frozen region edited mid-flight`, the Document opens with the preface and ends with the Deviations section, the `docs/agents/design-history.md` row's permalink resolves to the reconciliation commit, spec and plan files are deleted in one commit, and a re-run proposes nothing.
```

- [ ] **Step 3: Extend README acceptance test 9 and add tests 10 and 11**

Replace:

```markdown
9. Retirement, migration: in a repo with one completed and one in-flight plan, verify the completed pair is proposed as an opt-in retirement and the in-flight pair is imported with a permalink link and its files left in place.
```

with:

```markdown
9. Retirement, migration: in a repo with one completed and one in-flight plan, verify the completed pair is proposed as an opt-in retirement whose manifest line names its tier (`not reconciled` when no dedup-matched issues carry evidence), its `## Deviations` section reads `Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.` and was committed alone before the migration commit, and the in-flight pair is imported with a permalink link and its files left in place.
10. Retirement, no deviations: complete a plan whose work matched its spec exactly; verify the Document ends with a `## Deviations` section reading `None recorded; reconciled against all sub-issue evidence at retirement.` rather than omitting the section.
11. Retirement, oversized spec: complete a plan whose spec exceeds 20,000 characters; verify the Document holds the preface, a short summary, the full `## Deviations` section verbatim, and the commit-pinned permalink, and no partial copy of the frozen sections.
```

- [ ] **Step 4: Verify repo-wide consistency**

```bash
grep -rn 'partial body' --include='*.md' . --exclude-dir=.claude --exclude-dir=.superpowers --exclude-dir=docs
grep -rn 'current HEAD SHA' --include='*.md' . --exclude-dir=.claude --exclude-dir=.superpowers --exclude-dir=docs
grep -c '^1[01]\. Retirement' README.md
grep -c 'superseded in part by `docs/specs/2026-09-14-spec-deviations-design.md`' docs/specs/2026-08-28-spec-plan-retirement-design.md
grep -rn -- '—' README.md docs/specs/2026-08-28-spec-plan-retirement-design.md
```

Expected: no output, no output, `2`, `1`, no output. (The `docs/` exclusion keeps the two design specs' historical wording out of the sweep; only live guidance must be consistent.)

- [ ] **Step 5: Commit**

```bash
git add docs/specs/2026-08-28-spec-plan-retirement-design.md README.md
git commit -m "docs: supersede retirement decisions in part; add deviation acceptance tests"
```
