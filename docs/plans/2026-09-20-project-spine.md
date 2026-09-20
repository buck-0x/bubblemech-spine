# Project Spine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement `docs/specs/2026-09-20-project-spine-design.md`: a repo-side `docs/agents/spine.md` of ID-stable statements plus an append-only log, a generated always-loaded CLAUDE.md block, three skills (`setup-spine`, `orient-spine`, `amend-spine`), and the tracker-contract hooks that amend the spine at spec approval and plan retirement.

**Architecture:** This plugin is markdown only. New templates define the spine file shapes and the tracker-contract section; three SKILL.md files carry the procedures; the adapter template gains a `SPINE-SECTION` marker, a branch convention, and a retirement step; setup, migration, fundamentals, and README are brought into agreement. The volatile layer (open efforts, claims) is never written to a file; `orient-spine` derives it from Linear and git each run.

**Tech Stack:** Markdown, git, grep for verification. No code, no test runner.

## Prerequisite

`docs/plans/2026-09-15-spec-deviations.md` is executed and merged (PR #1 plus follow-up fixes). Task 2 below edits the retirement section as merged: numbered steps 1 through 5, step 1 being the conditional reconciliation commit that pushes. Confirm before starting:

```bash
grep -c '^## Recording deviations$' templates/issue-tracker.linear.md
grep -c 'git push -u origin HEAD' templates/issue-tracker.linear.md
```

Expected: `1`, `1`. If either is `0`, stop; the template is not in the state this plan anchors on.

## Global Constraints

- Never use em dashes in new or edited prose; use semicolons or colons (user writing style).
- Spine files: `docs/agents/spine.md` and `docs/agents/spine-log.md`, exactly these paths.
- ID prefixes, exactly: `P-` (purpose and success), `C-` (constraints and non-goals), `A-` (architecture), `V-` (vocabulary), `W-` (working agreements). IDs are never renumbered or reused.
- Withdrawal markers, exactly: `(superseded by <ID> on <YYYY-MM-DD>)` and `(withdrawn <YYYY-MM-DD>)`, appended to the statement's line.
- Empty section body, exactly: `None ratified yet.`
- CLAUDE.md block markers, exactly: `<!-- spine:begin generated from docs/agents/spine.md version <x.y.z> -->` and `<!-- spine:end -->`. Block under 40 lines. Nothing outside the markers is touched.
- Tracker-contract marker, exactly: `<!-- SPINE-SECTION: ... -->` (full text in Task 2), placed after the `WAYFINDING-SECTION` marker and before `## If this file is not enough`.
- Version bumps: major when a `P` or `C` statement is superseded or withdrawn; minor when statements are added or an `A`, `V`, or `W` statement is superseded or withdrawn; patch for wording, pointer fixes, block regeneration, the split, and an empty change set.
- Amendment commit message, exactly: `chore: amend spine (<trigger>)`, staging only `docs/agents/spine.md`, `docs/agents/spine-log.md`, `CLAUDE.md` (plus `docs/agents/spine/*.md` on a split).
- Setup commit message, exactly: `chore: ratify project spine`.
- Triggers, exactly: `ratified`, `spec approved: <path>`, `plan retired: <ID>`, `human request`, `regenerate block`, `split`.
- No-change retirement log line, exactly: `No spine changes; reviewed <n> Deviations entries.`
- Migration no-evidence log line, exactly: `Not reconciled: migrated plan, no evidence.`
- Mid-flight report line prefix, exactly: `SPINE-TODO:`.
- Claim staleness default: 72 hours. Claim classes, exactly: `active`, `possibly stale`, `claimed, no branch`, `active (state-only fallback)`, `branch without claim`.
- Warnings, exactly: `spine block stale`, `spine edited without log entry at <sha>`, `Linear unavailable`, `state-only fallback in effect`, `unresolved spine conflict: <ID> in <path>`.
- Size threshold: 300 lines in `spine.md` triggers the split offer.
- Git staging is by exact path only; never `git add -u` or directory adds (existing repo rule).
- Existing text this plan does not name stays byte-identical; each step shows the exact old text and the exact new text.
- Plugin-root references inside a SKILL.md use the existing phrasing: "at the plugin root, two directories up from this SKILL.md".

---

### Task 1: Spine file templates

**Files:**
- Create: `templates/spine.md`
- Create: `templates/spine-log.md`
- Create: `templates/spine-block.claude.md`

**Interfaces:**
- Produces: the three shapes every skill reads and writes. Placeholders are `{{PROJECT_NAME}}`, `{{DATE}}`, `{{LINEAR_PROJECT_URL}}`, `{{VERSION}}`, `{{P_LINES}}`, `{{C_LINES}}`. Tasks 3, 4, and 5 refer to section headings by exact text: `## Purpose and success`, `## Constraints and non-goals`, `## Architecture`, `## Vocabulary`, `## Working agreements`.

- [ ] **Step 1: Write `templates/spine.md`**

````markdown
# Spine: {{PROJECT_NAME}}

Version: 1.0.0 | Ratified: {{DATE}} | Last amended: {{DATE}}
Amendments: docs/agents/spine-log.md | Linear project: {{LINEAR_PROJECT_URL}}

Statements below are settled. Rationale lives in the log. Do not edit this
file directly; run amend-spine. Current work state lives in Linear; run
orient-spine to see it.

## Purpose and success

None ratified yet.

## Constraints and non-goals

None ratified yet.

## Architecture

None ratified yet.

## Vocabulary

None ratified yet.

## Working agreements

- **W-1.** Tracking conventions: `docs/agents/issue-tracker.md`.
- **W-2.** Session rules: `CLAUDE.md`.

<!--
Statement format, one per line, one to three sentences:
- **P-1.** What the project is and who it serves.
- **C-2.** Out-of-scope item. (superseded by C-4 on 2026-10-03)
- **A-1.** Component name: one-line role. Lives at `path/`.
Vocabulary is a table; its header goes in with the first row:
| ID | Term | Means here | In Linear | In code |
|---|---|---|---|---|
| V-1 | term | meaning here | Linear entity or label | type, module, or path |
A section with no statements holds the single line: None ratified yet.
-->
````

- [ ] **Step 2: Write `templates/spine-log.md`**

````markdown
# Spine Log: {{PROJECT_NAME}}

Append-only. One entry per amendment to `docs/agents/spine.md`; newest last.
The spine states what is settled; this log records why it changed. Never
edit or delete an entry.

## {{DATE}} · 1.0.0 · ratified

- Initial statements ratified with the human partner via setup-spine.
- Why: first orientation baseline for this repo.

<!--
Entry format:
## YYYY-MM-DD · x.y.z · <trigger>

- Added A-6: export worker, lives at `src/export/`.
- Superseded C-2 by C-4: CSV export moved from out-of-scope to deferred.
- Withdrew V-3: the term is no longer used.
- Accepted drift, no spine change: retry policy (Deviations entry 1 of the widget spec).
- Why: one or two sentences citing the issue, PR, or conversation.

Triggers: ratified | spec approved: <path> | plan retired: <ID> | human request | regenerate block | split
A retirement that changes nothing still gets an entry whose only bullet is:
- No spine changes; reviewed <n> Deviations entries.
-->
````

- [ ] **Step 3: Write `templates/spine-block.claude.md`**

````markdown
<!-- spine:begin generated from docs/agents/spine.md version {{VERSION}} -->
## Project spine (excerpt)

Purpose:
{{P_LINES}}

Constraints:
{{C_LINES}}

Before picking up or planning work, run orient-spine. Full spine:
docs/agents/spine.md. Do not edit it directly; run amend-spine.
<!-- spine:end -->
````

`{{P_LINES}}` and `{{C_LINES}}` expand to one line per live statement (not superseded, not withdrawn), each `- <ID>. <statement text>`, with any trailing marker omitted. When a section has no live statements the placeholder expands to `- None ratified yet.`

- [ ] **Step 4: Verify**

```bash
grep -c '^## ' templates/spine.md
grep -c 'None ratified yet.' templates/spine.md
grep -c '^## .* · 1.0.0 · ratified$' templates/spine-log.md
grep -c 'spine:begin generated from docs/agents/spine.md version {{VERSION}}' templates/spine-block.claude.md
grep -c 'spine:end' templates/spine-block.claude.md
grep -c -- '—' templates/spine.md templates/spine-log.md templates/spine-block.claude.md
```

Expected: `5`, `5` (four section bodies plus one in the comment), `1`, `1`, `1`, and three `0` lines.

- [ ] **Step 5: Commit**

```bash
git add templates/spine.md templates/spine-log.md templates/spine-block.claude.md
git commit -m "feat: add spine, spine-log, and CLAUDE.md block templates"
```

---

### Task 2: Tracker-contract section template and adapter edits

**Files:**
- Create: `templates/spine-section.linear.md`
- Modify: `templates/issue-tracker.linear.md` (working conventions bullet; retirement steps; new marker)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: the heading `## Spine` (in the section template) and the `SPINE-SECTION` marker. Tasks 3, 4, 5, and 6 point at "the Spine section of `docs/agents/issue-tracker.md`" for the staleness window and the triggers.

- [ ] **Step 1: Write `templates/spine-section.linear.md`**

````markdown
## Spine

This repo's project spine is `docs/agents/spine.md`: ID-stable statements of purpose, constraints, architecture, vocabulary, and working agreements, with rationale in `docs/agents/spine-log.md`. Current work state is never written there; it lives in Linear and is derived on demand. This section replaces the `SPINE-SECTION` marker in `docs/agents/issue-tracker.md` and inherits that file's team, project, and access ladder.

- **Read it via orientation.** Before picking up or planning work, run `orient-spine` (linear-tracking plugin). It prints the stable statements plus the live picture: open parent issues, open wayfinder maps, and who holds what.
- **Never edit it directly.** Between the events below the spine is read-only. If you find it wrong or missing something mid-work, add one line starting `SPINE-TODO:` to the issue's completion comment and to your final report; the retirement step collects these.
- **Amend only at events**, always through `amend-spine`, which bumps the version, appends the log entry, regenerates the CLAUDE.md block, and commits the three files alone as `chore: amend spine (<trigger>)`:
  - **Spec approval.** Before a spec is frozen, read `spine.md` and walk the spec's decisions against it. A decision that contradicts a `C` or `A` statement stops for your human partner: amend the spine or change the spec; if they are unavailable, add `Spine conflict: <ID> (unresolved)` to the spec's header block, do not freeze, and stop. A decision that introduces a project-level fact (new component, new term, new boundary, changed success criterion) is promoted to a new statement with trigger `spec approved: <spec path>`. The spec file itself is not annotated.
  - **Plan retirement.** After the Deviations reconciliation commit and before the Linear Document: for each Changed, Dropped, or Added entry, record one disposition (amends `<ID>`, adds a statement, or accepted drift with no project-level effect), inferring the touched statements from the entry's text and the current `spine.md`; re-verify every `A` pointer whose path appears in the plan's PR or commit file lists; dispose of any `SPINE-TODO:` lines in the sub-issues' completion comments the same way; then run `amend-spine` with trigger `plan retired: <parent ID>`. When nothing changes the log still gets an entry reading `No spine changes; reviewed <n> Deviations entries.`
  - **Human request.** Run `amend-spine` with trigger `human request`.
- **Branches are claims.** Name branches with the issue's Linear `branchName` verbatim, or any name containing the identifier as a whole segment (`ENG-142-retry-policy`, `btw/eng-142-retry-policy`). `orient-spine` reads an In Progress issue with a matching pushed branch as an active claim.
- **Claim staleness window:** 72 hours. A matching branch whose last commit is older reads as `possibly stale`. Edit the number here to change it for this repo.
````

- [ ] **Step 2: Add the branch convention to Working conventions**

In `templates/issue-tracker.linear.md`, directly after this bullet (the last one under `## Working conventions (every session)`):

```markdown
- **Missing provisioning:** if a label from this file is missing at publish time, create it on demand. If the Needs Human state is missing, tell your human partner and offer to re-run `/setup-linear-tracking`; do not invent a substitute state.
```

insert:

```markdown
- **Branches carry the identifier:** use the issue's Linear `branchName` verbatim, or any branch name containing the identifier as a whole segment (`ENG-142-retry-policy`, `btw/eng-142-retry-policy`). A pushed branch is how other sessions see that an In Progress issue is genuinely being worked.
```

- [ ] **Step 3: Insert the spine step into the retirement flow and renumber**

In `## Retiring specs and plans`, directly after the reconciliation command block that ends step 1:

````markdown
   ```bash
   git diff --quiet HEAD -- <spec path> || { git add <spec path>; git commit -m "chore: reconcile <feature> spec deviations"; }
   git push -u origin HEAD
   git log -1 --format=%H -- <spec path>
   ```
````

insert (keeping one blank line before and after):

```markdown
2. **Amend the spine**, when `docs/agents/spine.md` exists; otherwise skip this step. Follow the Spine section's plan-retirement bullet: dispose of each Deviations entry and each `SPINE-TODO:` line, re-verify `A` pointers, then run `amend-spine` with trigger `plan retired: <parent ID>`. This ends in its own pushed `chore: amend spine (plan retired: <parent ID>)` commit, which does not touch the spec file, so the SHA from step 1 stays the spec's last version.
```

Then renumber the following four steps. Replace the start of each line exactly:

| Old start | New start |
|---|---|
| `2. Create a Linear Document titled` | `3. Create a Linear Document titled` |
| `3. Append one row to` | `4. Append one row to` |
| `4. Delete the spec file and the plan file.` | `5. Delete the spec file and the plan file.` |
| `5. Commit the deletions and the ledger row together` | `6. Commit the deletions and the ledger row together` |

- [ ] **Step 4: Update the ordering paragraph**

Replace:

```markdown
Order matters: the reconciliation commit (when one is needed) precedes the Document, and the Document precedes the deletions. A crash after step 1 leaves a committed reconciled spec in the repo; a crash after step 2 leaves a harmless duplicate Document (caught by title dedup on the next attempt). Nothing is lost at any point, including when project is `none`.
```

with:

```markdown
Order matters: the reconciliation commit (when one is needed) precedes the spine amendment, the amendment precedes the Document, and the Document precedes the deletions. A crash after step 1 leaves a committed reconciled spec in the repo; after step 2, a committed spine amendment as well; a crash after step 3 leaves a harmless duplicate Document (caught by title dedup on the next attempt). Nothing is lost at any point, including when project is `none`.
```

The paragraph continues after the anchored sentences (`If Linear is unreachable, ...`); leave the remaining sentences in place.

- [ ] **Step 5: Add the `SPINE-SECTION` marker**

Directly after the `WAYFINDING-SECTION` marker line and before `## If this file is not enough` (one blank line on each side), insert:

```markdown
<!-- SPINE-SECTION: repos with a project spine replace this marker with the "Spine" section. Fresh setup: run setup-spine, which instantiates the linear-tracking plugin's templates/spine-section.linear.md here. Retrofit: per references/migrate-retrofit.md. -->
```

- [ ] **Step 6: Verify**

```bash
grep -c '^## Spine$' templates/spine-section.linear.md
grep -c 'Claim staleness window:\*\* 72 hours' templates/spine-section.linear.md
grep -c 'Branches carry the identifier' templates/issue-tracker.linear.md
grep -c '^2\. \*\*Amend the spine\*\*' templates/issue-tracker.linear.md
grep -c '^3\. Create a Linear Document' templates/issue-tracker.linear.md
grep -c '^6\. Commit the deletions' templates/issue-tracker.linear.md
grep -c 'the amendment precedes the Document' templates/issue-tracker.linear.md
grep -n 'WAYFINDING-SECTION\|SPINE-SECTION\|^## If this file' templates/issue-tracker.linear.md
grep -c -- '—' templates/issue-tracker.linear.md templates/spine-section.linear.md
```

Expected: `1`, `1`, `1`, `1`, `1`, `1`, `1`, three lines in the order WAYFINDING, SPINE, `## If this file`, and two `0` lines.

- [ ] **Step 7: Commit**

```bash
git add templates/spine-section.linear.md templates/issue-tracker.linear.md
git commit -m "feat: adapter gains spine section marker, branch-as-claim convention, retirement spine step"
```

---

### Task 3: `amend-spine` skill

**Files:**
- Create: `skills/amend-spine/SKILL.md`

**Interfaces:**
- Consumes: the templates from Task 1 (block shape) and the trigger list.
- Produces: the procedure `setup-spine` (Task 5) and the tracker contract (Task 2) point at by name; the block regeneration procedure `orient-spine` (Task 4) offers.

- [ ] **Step 1: Write `skills/amend-spine/SKILL.md`**

````markdown
---
name: amend-spine
description: Amend this repo's project spine (docs/agents/spine.md) at a defined event (spec approval, plan retirement, human request, CLAUDE.md block regeneration, or a size split). Bumps the version, appends the log entry, regenerates the always-loaded block, and commits the spine files alone. Run when the tracker contract's Spine section says to (spec approval, plan retirement), or when your human partner asks for a spine change. Never run it on your own initiative outside those events.
---

# Amend Spine

Apply one set of changes to `docs/agents/spine.md`, record why in `docs/agents/spine-log.md`, refresh the CLAUDE.md block, and commit those files and nothing else. Every spine change goes through this skill; it is the only writer.

**Announce at start:** "Using the amend-spine skill to amend the project spine (trigger: <trigger>)."

## Inputs

- **Trigger**, one of: `spec approved: <spec path>`, `plan retired: <parent ID>`, `human request`, `regenerate block`, `split`.
- **Proposed changes**: for each, one of `add <section> <text>`, `supersede <ID> with <text>`, `withdraw <ID>`, `edit <ID> <new text>` (wording or pointer fix only; meaning unchanged), or `accepted drift <note>` (log only, no spine change). `regenerate block` and `split` take no changes.
- **Why**: one or two sentences citing the issue, PR, or conversation.

## Process

### 1. Preconditions

- `docs/agents/spine.md` and `docs/agents/spine-log.md` exist; otherwise stop and point at `setup-spine`.
- `git status --porcelain -- docs/agents/spine.md docs/agents/spine-log.md CLAUDE.md` is empty; otherwise stop and tell your human partner the spine files have uncommitted changes.
- Read both files and the current `Version:` from the spine header.

### 2. Apply the changes

Work section by section; statements keep their order.

- **add**: next unused number for that section's prefix (highest existing number plus one, counting superseded and withdrawn statements); append as the section's last statement. If the section body is `None ratified yet.`, replace that line with the new statement. Vocabulary adds are table rows `| V-n | term | meaning | Linear | code |`; when the Vocabulary body is `None ratified yet.`, replace it with the table header (`| ID | Term | Means here | In Linear | In code |` then `|---|---|---|---|---|`) followed by the row.
- **supersede**: append ` (superseded by <new ID> on <today>)` to the old statement's line, then add the replacement as above. Never delete or reword the old line.
- **withdraw**: append ` (withdrawn <today>)` to the line. Never delete it.
- **edit**: change the text in place. Allowed only when the meaning is unchanged (typo, moved path, renamed file). If the meaning changes, use supersede instead.
- `Last amended:` in the header becomes today.

### 3. Bump the version

Compute one bump from the whole change set, taking the highest that applies:

| Change | Bump |
|---|---|
| Any `P-` or `C-` statement superseded or withdrawn | major |
| Any statement added, or any `A-`, `V-`, or `W-` statement superseded or withdrawn | minor |
| Only edits, `regenerate block`, `split`, accepted drift, or an empty change set (a no-change retirement) | patch |

Write the new `Version:` in the spine header.

### 4. Append the log entry

Append to the end of `docs/agents/spine-log.md`:

```markdown
## <today> · <new version> · <trigger>

- Added <ID>: <short text>.
- Superseded <old ID> by <new ID>: <one-line reason>.
- Withdrew <ID>: <one-line reason>.
- Edited <ID>: <what changed>.
- Accepted drift, no spine change: <note>.
- Why: <the why input>.
```

Include only the bullet kinds that occurred, in that order, one bullet per change, then the `Why` bullet. For `plan retired` with no changes, the entry's only bullet is `No spine changes; reviewed <n> Deviations entries.` where `<n>` is the count of entries in the spec's Deviations section (0 when the section reads `None recorded`). When that section contains the line `Not reconciled: migrated from file-based tracking ...` (a migration retirement with no evidence), the only bullet is `Not reconciled: migrated plan, no evidence.`

### 5. Regenerate the CLAUDE.md block

Render `templates/spine-block.claude.md` (at the plugin root, two directories up from this SKILL.md): `{{VERSION}}` is the new version; `{{P_LINES}}` and `{{C_LINES}}` are one line per live statement (when a section body reads `See docs/agents/spine/<file>`, read that file for the statements) (skip lines carrying `(superseded by` or `(withdrawn`), each `- <ID>. <statement text>`; `- None ratified yet.` when a section has none. Then:

- CLAUDE.md exists and contains `<!-- spine:begin` and `<!-- spine:end -->`: replace everything from the begin marker line through the end marker line with the rendered block. Touch nothing else.
- CLAUDE.md exists without markers: append one blank line and the block at the end.
- CLAUDE.md missing: create it containing only the block.

The rendered block must stay under 40 lines. If it does not, tell your human partner the `P` and `C` sections have outgrown the excerpt and ask which statements to keep in it; the full spine is unaffected.

### 6. Split when oversized (trigger `split` only)

Move each section's statements into `docs/agents/spine/<section>.md` with these exact file names: `purpose.md`, `constraints.md`, `architecture.md`, `vocabulary.md`, `working.md`. Each file starts with the section heading as an H1 and keeps every line, IDs included. `spine.md` keeps its header block and replaces each section body with one line: `See docs/agents/spine/<file>`. The split is a patch bump with log bullet `- Split sections into docs/agents/spine/ (file exceeded 300 lines).` After a split, `add`, `supersede`, `withdraw`, and `edit` operate on the section files; everything else in this skill is unchanged.

### 7. Commit and push

Stage by exact path, commit alone, and push so the amendment is visible to other sessions immediately (the retirement flow around this step pushes at each stage too):

```bash
git add docs/agents/spine.md docs/agents/spine-log.md CLAUDE.md
git commit -m "chore: amend spine (<trigger>)"
git push
```

If the branch has no upstream yet, use `git push -u origin HEAD`. On a split, also stage `docs/agents/spine/purpose.md docs/agents/spine/constraints.md docs/agents/spine/architecture.md docs/agents/spine/vocabulary.md docs/agents/spine/working.md`.

### 8. After committing

- If `docs/agents/spine.md` now exceeds 300 lines (`wc -l`) and the trigger was not `split`, offer the split as a follow-up run of this skill with trigger `split`. Never fold it into the current commit.
- If any statement added or superseded changes the Linear project URL or the project's one-line purpose, offer to update the Linear project description; when Linear is unreachable, add `SYNC-TODO: add spine pointer to Linear project description` to your report.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Deleting or rewording a superseded statement | Append the marker; the old line stays forever |
| Reusing a freed number | Numbers are never reused; count superseded and withdrawn ones |
| Using `edit` for a change of meaning | Supersede; `edit` is for typos and moved paths only |
| Committing other files with the amendment | Three paths only (plus the split files) |
| Skipping the log entry on a no-change retirement | Write the `No spine changes; reviewed <n> Deviations entries.` entry |
| Rewriting CLAUDE.md outside the markers | Replace only the marked region; create the file only when absent |
| Splitting inside the triggering amendment | Land the amendment, then offer `split` as its own run |
````

- [ ] **Step 2: Verify**

```bash
grep -c '^name: amend-spine$' skills/amend-spine/SKILL.md
grep -c 'disable-model-invocation' skills/amend-spine/SKILL.md
grep -c 'chore: amend spine (<trigger>)' skills/amend-spine/SKILL.md
grep -c 'No spine changes; reviewed <n> Deviations entries.' skills/amend-spine/SKILL.md
grep -c 'Not reconciled: migrated plan, no evidence.' skills/amend-spine/SKILL.md
grep -c 'templates/spine-block.claude.md' skills/amend-spine/SKILL.md
grep -c '(superseded by <new ID> on <today>)' skills/amend-spine/SKILL.md
grep -c -- '—' skills/amend-spine/SKILL.md
```

Expected: `1`, `0` (the retirement and spec-approval flows have the executing session run this skill, so it must stay model-invocable; the trigger input and preconditions are the guard), `1`, `2` (the process step and the Common Mistakes row), `1`, `1`, `1`, `0`.

- [ ] **Step 3: Commit**

```bash
git add skills/amend-spine/SKILL.md
git commit -m "feat: add amend-spine skill (single writer for the project spine)"
```

---

### Task 4: `orient-spine` skill and its GraphQL recipes

**Files:**
- Create: `skills/orient-spine/SKILL.md`
- Modify: `references/graphql.md` (new `## Spine` section before `## Notes`)

**Interfaces:**
- Consumes: the spine header fields from Task 1; the Spine section's staleness window and the `WAYFINDING-SECTION` frontier rules from Task 2; `amend-spine` with trigger `regenerate block` from Task 3.
- Produces: the briefing shape referenced by README test 13 (Task 7); the `## Spine` recipes section that Task 5's setup step re-copies into repos.

- [ ] **Step 0: Add the Spine recipes to `references/graphql.md`**

Insert directly before the `## Notes` heading (one blank line on each side):

````markdown
## Spine

Recipes `orient-spine` and `setup-spine` need. Filter client-side where noted.

Open parent issues on a team (issues with at least one sub-issue, not completed or canceled); restrict to the project client-side by `project.id` when the config names one:

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, state: { type: { nin: ["completed", "canceled"] } }, children: { length: { gt: 0 } } }) { nodes { identifier title description state { name type } project { id } children { nodes { identifier state { type } } } } } }
```

Count open sub-issues client-side: children whose `state.type` is not `completed` or `canceled`.

Issues in a named state (run once for `In Progress`, once for `Needs Human`):

```graphql
query { issues(first: 100, filter: { team: { key: { eq: "TEAM_KEY" } }, state: { name: { eq: "In Progress" } } }) { nodes { identifier title branchName assignee { name } state { name } children { nodes { identifier } } } } }
```

Project URL, description, and latest update:

```graphql
query { project(id: "PROJECT_ID") { url description projectUpdates(first: 1, orderBy: createdAt) { nodes { health body createdAt } } } }
```

Append a line to the project description (read `description` first; send the whole new text):

```graphql
mutation { projectUpdate(id: "PROJECT_ID", input: { description: "EXISTING TEXT\n\nProject spine: PERMALINK" }) { success } }
```
````

- [ ] **Step 0b: Verify the recipes landed**

```bash
grep -n '^## ' references/graphql.md
grep -c 'children: { length: { gt: 0 } }' references/graphql.md
grep -c 'projectUpdates(first: 1, orderBy: createdAt)' references/graphql.md
```

Expected: headings in the order Lookups, Mutations, Wayfinding, Spine, Notes; `1`; `1`.

- [ ] **Step 1: Write `skills/orient-spine/SKILL.md`**

````markdown
---
name: orient-spine
description: Orient a session in a repo that has a project spine (docs/agents/spine.md). Reads the stable statements, then derives the live picture from Linear and git (open parent issues, open wayfinder maps, which In Progress issues have an active branch behind them, recent amendments and retirements). Writes nothing. Run before picking up or planning work in a tracked repo, or when your human partner asks where things stand.
---

# Orient Spine

Print a briefing: what this project is and must not do, what is in flight, who holds what, and what changed recently. This skill writes no files and makes no Linear writes.

**Announce at start:** "Using the orient-spine skill to orient in this repo."

## Process

### 1. Stable read

1. Read `docs/agents/spine.md`. If missing, stop: "No project spine in this repo; run setup-spine to create one." When a section body reads `See docs/agents/spine/<file>`, read that file for the section's statements.
2. Read the `Version:` from the header. Read CLAUDE.md's block marker `<!-- spine:begin generated from docs/agents/spine.md version <x.y.z> -->`. If CLAUDE.md or the marker is missing, or the versions differ, queue the warning `spine block stale` and, at the end, offer to run `amend-spine` with trigger `regenerate block`.
3. Integrity check:

   ```bash
   sha=$(git log -1 --format=%H -- docs/agents/spine.md)
   git show --name-only --format= "$sha" | grep -c '^docs/agents/spine-log.md$'
   ```

   If the count is `0`, queue the warning `spine edited without log entry at <sha>`. Do not revert anything; your human partner decides.
4. Read `docs/agents/issue-tracker.md`: team key, team id, project id, whether a `## Spine` section exists (take its `Claim staleness window` number; default 72 hours when absent), and whether a `## Wayfinding operations` section exists.

### 2. Work map from Linear

Follow the access ladder in the tracker contract (MCP tools first; else GraphQL per `docs/agents/linear-graphql.md`, section "Spine"; if that file lacks the section, use the plugin's `references/graphql.md` at the plugin root, two directories up from this SKILL.md, and tell your human partner the repo copy is stale). If neither is available, or Linear errors, queue `Linear unavailable`, skip to step 4, and print the volatile parts as `unavailable`. Never guess at Linear state.

- **Open parent issues:** issues on the team (in the project when not `none`) whose state type is not `completed` or `canceled` and that have at least one sub-issue. For each: identifier, title, state name, open sub-issue count, and whether the description carries a repo permalink to a spec.
- **Open maps:** when the Wayfinding section exists, open issues labelled `wayfinder:map`, each with its frontier size computed per that section's rules (open, unblocked, unassigned children). Skip when the section is absent.
- **In Progress issues:** every issue on the team in a state named `In Progress` or `Needs Human` (a Needs Human issue is still claimed; the session is waiting, not gone), with identifier, title, assignee, and state.
- **Latest project update:** when the project is not `none` and the tooling exposes project updates, the newest one's health and first line. Otherwise omit the line silently.

### 3. Claim check

```bash
git remote
```

- **No output (no remote):** every In Progress or Needs Human issue is classified `active (state-only fallback)`; queue the standing warning `state-only fallback in effect`.
- **Remote present:** use the first listed remote, whatever its name.

  ```bash
  remote=$(git remote | head -1)
  git fetch --prune "$remote"
  git for-each-ref --format='%(refname:short) %(committerdate:iso-strict)' "refs/remotes/$remote"
  ```

  The printed names carry the `<remote>/` prefix; the `/` segment boundary below handles it.

  For each In Progress or Needs Human issue, find branches whose name contains the identifier as a whole segment: compare case-insensitively, and require the character before the match to be `/`, `-`, or start of name, and the character after to be `/`, `-`, or end of name. Then classify:

  | Result | Class |
  |---|---|
  | A matching branch whose committer date is within the staleness window | `active` |
  | Matching branches exist, all older than the window | `possibly stale` |
  | No matching branch | `claimed, no branch` |

  Queue one warning per `possibly stale` and `claimed, no branch` result, as `<class>: <ID>`. Also collect `branch without claim`: remote branches whose name contains the identifier of an open team issue that is not In Progress or Needs Human. Report these under warnings with the branch name and issue.

### 4. Recent history and open conflicts

- The last five entries of `docs/agents/spine-log.md` (date, version, trigger, first bullet).
- The last five rows of `docs/agents/design-history.md` when it exists (spec title, completed date).
- In-flight spec header blocks (`docs/specs/*.md`, `docs/superpowers/specs/*.md`; the lines above the first `##` heading): for each line starting `Spine conflict:`, queue the warning `unresolved spine conflict: <ID> in <path>`.

### 5. Print the briefing

Use exactly this shape; omit a table only when it would be empty and say so in one line.

```markdown
# Orientation: <project name from spine header>

Spine <version>, last amended <date>. <Purpose: the P statements joined into one or two sentences.>

## Constraints
- <each live C statement>

## In flight
| Issue | Title | State | Open sub-issues | Claim |
|---|---|---|---|---|
| ENG-140 | Widget pipeline | In Progress | 2 | active |

## Open maps
| Map | Title | Frontier |
|---|---|---|

## Recent
- Amendments: <date> <version> <trigger> <first bullet>, ...
- Retired: <spec title> (<date>), ...

## Warnings
- <each queued warning, or "none">
```

For In Progress issues that are not parent issues (standalone tickets), include them in the In flight table with `Open sub-issues` as `-`. When Linear was unavailable, the In flight and Open maps sections each read `unavailable` and the Recent section still prints the repo-side items.

### 6. Offers, after the briefing

- `spine block stale`: offer `amend-spine` with trigger `regenerate block`.
- `possibly stale` or `claimed, no branch` claims: name them and suggest your human partner confirm whether those sessions are still live before you pick the same issue.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Writing the briefing to a file | Print it; the volatile layer is always derived |
| Treating `claimed, no branch` as free to take | Ask; a session may be working locally |
| Reporting fallback claims as `active` without the qualifier | Always print `active (state-only fallback)` and the standing warning |
| Matching the identifier as a substring | Whole segment only; `ENG-14` must not match `ENG-142` |
| Reverting an unlogged spine edit | Warn and stop; the human decides |
| Guessing Linear state when unreachable | Print `unavailable` |
````

- [ ] **Step 2: Verify**

```bash
grep -c '^name: orient-spine$' skills/orient-spine/SKILL.md
grep -c 'disable-model-invocation' skills/orient-spine/SKILL.md
grep -c 'spine block stale' skills/orient-spine/SKILL.md
grep -c 'spine edited without log entry at <sha>' skills/orient-spine/SKILL.md
grep -c 'active (state-only fallback)' skills/orient-spine/SKILL.md
grep -c 'possibly stale' skills/orient-spine/SKILL.md
grep -c 'claimed, no branch' skills/orient-spine/SKILL.md
grep -c 'branch without claim' skills/orient-spine/SKILL.md
grep -c 'unresolved spine conflict: <ID> in <path>' skills/orient-spine/SKILL.md
grep -c -- '—' skills/orient-spine/SKILL.md
```

Expected: `1`, `0` (this skill may be model-invoked), then seven counts each at least `1`, then `0`.

- [ ] **Step 3: Commit**

```bash
git add skills/orient-spine/SKILL.md references/graphql.md
git commit -m "feat: add orient-spine skill and its GraphQL recipes"
```

---

### Task 5: `setup-spine` skill and plugin registration

**Files:**
- Create: `skills/setup-spine/SKILL.md`
- Modify: `.claude-plugin/plugin.json`

**Interfaces:**
- Consumes: templates from Tasks 1 and 2; `amend-spine` (Task 3) as the redirect when a spine exists.
- Produces: the `setup-spine` name that Task 6's setup-linear-tracking step 7 and Task 7's README reference.

- [ ] **Step 1: Write `skills/setup-spine/SKILL.md`**

````markdown
---
name: setup-spine
description: Create a project spine for a repo that tracks work in Linear via linear-tracking. Introspects the repo and Linear project, interviews your human partner section by section, writes docs/agents/spine.md and docs/agents/spine-log.md, generates the CLAUDE.md block, and wires the Spine section into docs/agents/issue-tracker.md. Run once per repo, when your human partner asks to set up the spine.
disable-model-invocation: true
---

# Setup Spine

Ratify this repo's project spine: the ID-stable statements a fresh session reads to know what the project is, what it must not do, how it is shaped, what its words mean, and where the working rules live. Run only when your human partner asks.

**Announce at start:** "Using the setup-spine skill to ratify this repo's project spine."

## Process

### 1. Preconditions

- `docs/agents/issue-tracker.md` exists and names Linear; otherwise stop and suggest `/setup-linear-tracking` first.
- `docs/agents/spine.md` does not exist; if it does, stop, write nothing, and point at `amend-spine`.
- Working tree clean for `docs/agents/`, `CLAUDE.md`; otherwise warn before continuing.

### 2. Introspect

Read, when present, and draft candidate statements tagged with their source in brackets:

| Source | Feeds |
|---|---|
| README (first sections, purpose, install, out of scope) | `P`, `C` |
| CLAUDE.md, AGENTS.md | `W` pointers; any hard rules become `C` candidates |
| `docs/agents/issue-tracker.md` | `W-1` pointer; team, project, GitHub integration as `V` rows |
| `docs/agents/design-history.md` rows | retired features as `A` candidates when the code still exists |
| In-flight specs and plans (`docs/specs/`, `docs/plans/`, `docs/superpowers/`) | decisions as `C` or `A` candidates; recurring nouns as `V` candidates |
| Top-level directories and manifest files (`package.json`, `pyproject.toml`, `plugin.json`) | `A` candidates, one per major component, with its path |
| Linear project description and name (via the access ladder; skip when project is `none` or Linear is unreachable) | `P` candidates |

Every candidate is one to three sentences. Never invent a statement without a source; an unsourced idea is a question for the interview, not a draft line.

### 3. Interview

Walk the human through the draft one section at a time, in spine order: Purpose and success, Constraints and non-goals, Architecture, Vocabulary, Working agreements. For each section show the candidates, then ask them to confirm, edit, strike, or add. Assign IDs in the order confirmed (`P-1`, `P-2`, ...). A section with nothing confirmed gets `None ratified yet.` Working agreements always start with the two template pointers (`W-1` tracker contract, `W-2` CLAUDE.md); add more only if the human names other rule files.

### 4. Write the spine files

1. Copy the plugin's `templates/spine.md` (at the plugin root, two directories up from this SKILL.md) to `docs/agents/spine.md`, substituting `{{PROJECT_NAME}}` (the repo name, or the human's name for it), `{{DATE}}` (today, `YYYY-MM-DD`), and `{{LINEAR_PROJECT_URL}}` (the project's `url` fetched via the access ladder using the tracker contract's project id: MCP `get_project`, or the GraphQL project recipe in `docs/agents/linear-graphql.md`, section "Spine"; `none` when the project is `none` or Linear is unreachable, noted as `SYNC-TODO: fill Linear project URL in spine header`). Replace each section's `None ratified yet.` with the confirmed statements; drop the trailing HTML comment.
2. Copy `templates/spine-log.md` to `docs/agents/spine-log.md`, substituting `{{PROJECT_NAME}}` and `{{DATE}}`; drop the trailing HTML comment.
3. Render `templates/spine-block.claude.md` with `{{VERSION}}` `1.0.0` and the live `P` and `C` lines (`- <ID>. <text>`; `- None ratified yet.` when empty). If CLAUDE.md exists, append one blank line and the block; if absent, create CLAUDE.md containing only the block.

### 5. Wire the tracker contract

- If `docs/agents/issue-tracker.md` contains the `SPINE-SECTION` comment marker: replace the marker line with the full body of the plugin's `templates/spine-section.linear.md`.
- If it lacks the marker (contract predates the marker): insert the section body directly before the `## If this file is not enough` heading, with one blank line on each side.
- Never touch any other part of the file.
- If `docs/agents/linear-graphql.md` lacks a `## Spine` heading, overwrite it with the plugin's `references/graphql.md` so the orientation recipes resolve; the file is a verbatim copy by design and carries no repo edits.

### 6. Link both ways

The spine header already carries the Linear project URL. When the project is not `none` and Linear is reachable, offer to append this line to the Linear project description: `Project spine: <GitHub permalink to docs/agents/spine.md at HEAD>`. If declined or unreachable, note `SYNC-TODO: add spine pointer to Linear project description` in your report.

### 7. Show, then commit

Show your human partner the four files, let them edit, then:

```bash
git add docs/agents/spine.md docs/agents/spine-log.md CLAUDE.md docs/agents/issue-tracker.md
git commit -m "chore: ratify project spine"
git push
```

If step 5 refreshed `docs/agents/linear-graphql.md`, add that path to the `git add` line as well. If the branch has no upstream yet, use `git push -u origin HEAD`.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Drafting statements with no source | Turn the idea into an interview question |
| Overwriting an existing spine | Stop; `amend-spine` is the only writer after ratification |
| Leaving `{{...}}` placeholders or the template comments in the written files | Substitute every placeholder; drop the trailing comments |
| Rewriting CLAUDE.md | Append the block, or create the file with only the block |
| Deleting the `WAYFINDING-SECTION` marker while replacing `SPINE-SECTION` | Replace only the spine marker line |
| Writing status or "current work" into the spine | Never; `orient-spine` derives it from Linear |
````

- [ ] **Step 2: Register the three skills and bump the plugin version**

In `.claude-plugin/plugin.json`, replace:

```json
  "version": "0.2.0",
```

with:

```json
  "version": "0.3.0",
```

and replace:

```json
  "skills": [
    "./skills/setup-linear-tracking",
    "./skills/migrate-linear-tracking"
  ]
```

with:

```json
  "skills": [
    "./skills/setup-linear-tracking",
    "./skills/migrate-linear-tracking",
    "./skills/setup-spine",
    "./skills/orient-spine",
    "./skills/amend-spine"
  ]
```

- [ ] **Step 3: Verify**

```bash
grep -c '^name: setup-spine$' skills/setup-spine/SKILL.md
grep -c 'chore: ratify project spine' skills/setup-spine/SKILL.md
grep -c 'templates/spine-section.linear.md' skills/setup-spine/SKILL.md
grep -c '"./skills/setup-spine"' .claude-plugin/plugin.json
grep -c '"./skills/orient-spine"' .claude-plugin/plugin.json
grep -c '"./skills/amend-spine"' .claude-plugin/plugin.json
grep -c '"version": "0.3.0"' .claude-plugin/plugin.json
python3 -c 'import json,sys; json.load(open(".claude-plugin/plugin.json")); print("json ok")'
grep -c -- '—' skills/setup-spine/SKILL.md
```

Expected: `1`, `1`, `1`, `1`, `1`, `1`, `1`, `json ok`, `0`.

- [ ] **Step 4: Commit**

```bash
git add skills/setup-spine/SKILL.md .claude-plugin/plugin.json
git commit -m "feat: add setup-spine skill; register spine skills; plugin 0.3.0"
```

---

### Task 6: Setup and migration integration

**Files:**
- Modify: `skills/setup-linear-tracking/SKILL.md` (add step 7; Common Mistakes row)
- Modify: `skills/migrate-linear-tracking/SKILL.md` (Inventory, Confirm, Execute)
- Modify: `references/migrate-retrofit.md` (Detection; Merge rules)
- Modify: `references/migrate-superpowers.md` (Reconciliation tiers subsection)

**Interfaces:**
- Consumes: `setup-spine` (Task 5), the `SPINE-SECTION` marker and Spine section (Task 2), `amend-spine` trigger `plan retired` (Task 3), the `Not reconciled: migrated plan, no evidence.` log line.

- [ ] **Step 1: setup-linear-tracking offers the spine**

In `skills/setup-linear-tracking/SKILL.md`, directly after the commit block that ends step 6:

````markdown
```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md
git commit -m "chore: configure Linear as the issue tracker"
```
````

insert (one blank line on each side):

```markdown
### 7. Offer the project spine

Ask your human partner whether this repo should have a project spine (`docs/agents/spine.md`: ID-stable statements of purpose, constraints, architecture, and vocabulary that `orient-spine` reads at session start). If yes, run the sibling `setup-spine` skill (one directory up) now; it replaces the `SPINE-SECTION` marker written in step 6. If no, leave the marker in place; a later `setup-spine` run uses it.
```

Then add this row at the end of the Common Mistakes table:

```markdown
| Deleting the SPINE-SECTION marker when the spine is declined | Leave the marker; `setup-spine` depends on it |
```

- [ ] **Step 2: Migration inventory, confirm, and execute**

In `skills/migrate-linear-tracking/SKILL.md`, in the Inventory stage's Imports bullet, replace the final sentence:

```markdown
Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item that names its reconciliation tier, `reconciled` or `not reconciled`, per the superpowers reference's "Reconciliation tiers at retirement".
```

with:

```markdown
Fully completed plans additionally carry a proposed retirement (spec archived as a Linear Document, ledger row in `docs/agents/design-history.md`, spec and plan files deleted), listed as its own opt-in item that names its reconciliation tier, `reconciled` or `not reconciled`, per the superpowers reference's "Reconciliation tiers at retirement". When `docs/agents/spine.md` exists, the same item carries a second opt-in, "amend spine", defaulting to yes for the `reconciled` tier and no for `not reconciled`.
```

Add to the Inventory stage's list (after the Retrofit bullet, before the Imports bullet):

```markdown
- Retrofit, spine: whether `docs/agents/issue-tracker.md` carries a `## Spine` section or the `SPINE-SECTION` marker; when it has neither, the manifest proposes adding the marker (never the section: ratifying a spine is `setup-spine`'s job, offered after migration).
```

In the Confirm stage, replace:

```markdown
- Per fully completed plan: retirement (reconcile the spec's Deviations section at the stated tier, archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. File deletion happens only through this approval.
```

with:

```markdown
- Per fully completed plan: retirement (reconcile the spec's Deviations section at the stated tier, archive spec, delete files, ledger row); never bundled into import scope, always its own yes/no. File deletion happens only through this approval. When the repo has a spine, the item's "amend spine" opt-in is confirmed alongside it.
```

In the Execute stage, replace the final sentence of step 3:

```markdown
Approved retirements then run per the adapter's "Retiring specs and plans" section: reconciliation commit first (the spec file alone, at the approved tier), then Document, ledger row, file deletions, in that order.
```

with:

```markdown
Approved retirements then run per the adapter's "Retiring specs and plans" section: reconciliation commit first (the spec file alone, at the approved tier), then the spine amendment when opted in (`amend-spine`, trigger `plan retired: <parent ID>`; at the `not reconciled` tier its log entry's only bullet is `Not reconciled: migrated plan, no evidence.` and no statements change), then Document, ledger row, file deletions, in that order.
```

Append to the Execute stage after step 6's commit block paragraph `(Keep whichever of the first line's paths the run actually wrote; drop the ones it did not.)`:

```markdown
7. **Offer the spine.** If the repo has no `docs/agents/spine.md`, offer to run `setup-spine` now that the tracker contract is in place. Never run it unasked.
```

- [ ] **Step 3: Retrofit reference handles the marker**

In `references/migrate-retrofit.md`, in Detection, replace:

```markdown
- An adapter that already carries this plugin's template structure (the `WAYFINDING-SECTION` marker or the template's section headings) is already conformant: skip the file merge and inventory only provisioning and backfill gaps.
```

with:

```markdown
- An adapter that already carries this plugin's template structure (the `WAYFINDING-SECTION` marker or the template's section headings) is already conformant: skip the file merge and inventory only provisioning and backfill gaps, plus the spine marker check below.
- Spine marker: note whether the file carries a `## Spine` section or the `SPINE-SECTION` marker. A conformant adapter that predates the marker gets the marker proposed as a one-line addition; a hand-rolled adapter gets it through the merge skeleton.
```

In Merge rules, after the `No existing Wayfinding section` bullet, insert:

```markdown
- **Spine section:** if the hand-rolled file already has a section describing a project spine or orientation document, preserve it verbatim at the `SPINE-SECTION` marker's position and flag it at the confirm gate for a later reconciliation with `templates/spine-section.linear.md`; otherwise leave the marker in place. Migration never ratifies a spine; `setup-spine` does, on request, after the migration commit.
```

- [ ] **Step 4: Superpowers reference notes the spine tier rule**

In `references/migrate-superpowers.md`, in `## Reconciliation tiers at retirement`, after the `not reconciled` bullet and before `Either way the section is committed alone before the migration commit, per Completion rules.`, insert:

```markdown
When the repo has a spine (`docs/agents/spine.md`), the retirement item also carries an "amend spine" opt-in. At the `reconciled` tier it runs the adapter's retirement spine step in full. At the `not reconciled` tier there is no evidence to dispose of, so the amendment changes no statements and its log entry's only bullet is `Not reconciled: migrated plan, no evidence.`; it exists so the log shows the plan was seen.
```

- [ ] **Step 5: Verify**

```bash
grep -c '^### 7. Offer the project spine$' skills/setup-linear-tracking/SKILL.md
grep -c 'Deleting the SPINE-SECTION marker' skills/setup-linear-tracking/SKILL.md
grep -c 'Retrofit, spine:' skills/migrate-linear-tracking/SKILL.md
grep -c '"amend spine" opt-in' skills/migrate-linear-tracking/SKILL.md
grep -c 'Not reconciled: migrated plan, no evidence.' skills/migrate-linear-tracking/SKILL.md references/migrate-superpowers.md
grep -c '^7\. \*\*Offer the spine.\*\*' skills/migrate-linear-tracking/SKILL.md
grep -c 'Spine marker:' references/migrate-retrofit.md
grep -c '\*\*Spine section:\*\*' references/migrate-retrofit.md
grep -c -- '—' skills/setup-linear-tracking/SKILL.md skills/migrate-linear-tracking/SKILL.md references/migrate-retrofit.md references/migrate-superpowers.md
```

Expected: `1`, `1`, `1`, `1`, two lines each `1`, `1`, `1`, `1`, four `0` lines.

- [ ] **Step 6: Commit**

```bash
git add skills/setup-linear-tracking/SKILL.md skills/migrate-linear-tracking/SKILL.md references/migrate-retrofit.md references/migrate-superpowers.md
git commit -m "feat: setup and migration offer the spine; retrofit handles the marker; migration tiers gate the amendment"
```

---

### Task 7: Fundamentals, README, and prior-spec annotation

**Files:**
- Modify: `references/fundamentals.md` (new invariant section; intro count; neutral-core note)
- Modify: `README.md` (What's inside; How it works; acceptance tests 12 to 16)
- Modify: `docs/specs/2026-09-14-spec-deviations-design.md:4`

**Interfaces:**
- Consumes: every name defined in Tasks 1 through 6.

- [ ] **Step 1: Fundamentals gains the ninth invariant**

In `references/fundamentals.md`, replace the opening paragraph:

```markdown
Framework-agnostic invariants for agent skill frameworks that track work in Linear. Every framework binding (a template or skill that adapts a specific framework) must honor all eight invariants below.
```

with:

```markdown
Framework-agnostic invariants for agent skill frameworks that track work in Linear. Every framework binding (a template or skill that adapts a specific framework) must honor all nine invariants below.
```

Insert directly before the `## Escalation criteria` heading (one blank line on each side):

```markdown
## Project spine

Stable framing lives in the repo; current state is derived from the tracker and never written to a file. A committed `docs/agents/spine.md` holds ID-stable statements (purpose and success, constraints and non-goals, architecture, vocabulary, working agreements) that a session reads before it plans or picks up work; an append-only `docs/agents/spine-log.md` holds the rationale for every change. Statements are never renumbered or deleted; a withdrawn one stays in place marked superseded or withdrawn. Amendments happen only at defined events (spec approval, plan retirement, human request), each as its own commit through one writer, so a session that finds the spine wrong mid-work reports a `SPINE-TODO:` line rather than editing. A short generated excerpt in the repo's always-loaded instructions file carries purpose and constraints; the full picture, including what is in flight and which In Progress issues have a live branch behind them, comes from an orientation step that queries the tracker and git each time.
```

In the `### Shape of the neutral-core skill` paragraph, replace:

```markdown
It carries the eight invariants in this document as agent instructions,
```

with:

```markdown
It carries the nine invariants in this document as agent instructions,
```

- [ ] **Step 2: README What's inside table**

In `README.md`, after the row:

```markdown
| `templates/wayfinding-section.linear.md` | The "Wayfinding operations" section binding `/wayfinder` to Linear; instantiated at the tracker contract's `WAYFINDING-SECTION` marker when the repo opts in |
```

insert:

```markdown
| `templates/spine.md`, `templates/spine-log.md`, `templates/spine-block.claude.md` | The project spine shapes: ID-stable statements, the append-only amendment log, and the generated CLAUDE.md excerpt |
| `templates/spine-section.linear.md` | The "Spine" section of the tracker contract: read-only rule, amendment triggers, branch-as-claim convention, staleness window; instantiated at the `SPINE-SECTION` marker by `setup-spine` |
```

After the row:

```markdown
| `skills/migrate-linear-tracking/` | The migration skill: inventories existing tracking (hand-rolled Linear adapters, superpowers plans/specs, `.scratch` tickets) and brings approved work into Linear |
```

insert:

```markdown
| `skills/setup-spine/` | Ratifies a repo's project spine: introspects, interviews, writes the spine files and CLAUDE.md block, wires the tracker contract |
| `skills/orient-spine/` | Prints a session briefing: stable statements plus open efforts, open maps, claim status per In Progress issue, recent amendments and retirements. Writes nothing |
| `skills/amend-spine/` | The spine's only writer: applies changes, bumps the version, appends the log entry, regenerates the block, commits the spine files alone |
```

- [ ] **Step 3: README How it works**

After the paragraph beginning `` `/wayfinder` uses the same file: `` and ending `keep theirs verbatim via the migration skill's retrofit lane.`, insert (one blank line on each side):

```markdown
The project spine gives sessions orientation. `docs/agents/spine.md` holds ID-stable statements of purpose, constraints, architecture, vocabulary, and working-agreement pointers; `docs/agents/spine-log.md` holds why each changed. A generated excerpt in CLAUDE.md keeps purpose and constraints always loaded; `orient-spine` adds the live picture from Linear and git (open parent issues, open maps, and whether each In Progress issue has a recently pushed branch behind it). The spine changes only through `amend-spine`, at spec approval, at plan retirement (where the spec's reconciled Deviations are disposed into amendments or accepted drift), or on request.
```

- [ ] **Step 4: README acceptance tests 12 to 16**

After test 11 (the line beginning `11. Retirement, oversized spec:`), append:

```markdown

Spine acceptance:

12. Setup: in a scratch repo with the tracker contract present, run `/setup-spine`. Verify `docs/agents/spine.md` at version 1.0.0 with every statement traceable to an introspection source or the interview, `docs/agents/spine-log.md` holding the `ratified` entry, CLAUDE.md carrying a block stamped `version 1.0.0` under 40 lines, and `docs/agents/issue-tracker.md` carrying the Spine section with no `SPINE-SECTION` marker left.
13. Orientation: create one In Progress issue with a matching branch pushed today, one with a matching branch last pushed four days ago, one with no branch, and one open map with two frontier tickets. Run `/orient-spine`. Verify the briefing classifies them `active`, `possibly stale`, and `claimed, no branch`, lists the map with frontier size two, and writes no files.
14. Spec approval: approve one spec contradicting a `C` statement and one adding a component. Verify the first stops with `Spine conflict: <ID> (unresolved)` in its header block and is not frozen, and the second produces a `chore: amend spine (spec approved: <path>)` commit with a minor bump and a log entry, with the spec file unchanged.
15. Retirement: retire a plan whose Deviations hold one entry touching an `A` statement and one accepted drift. Verify a `chore: amend spine (plan retired: <ID>)` commit sits between the reconciliation commit and Document creation, touches only the three spine files, and the log records both dispositions.
16. Guardrails: hand-edit `spine.md` without a log entry and run `/orient-spine`; verify the `spine edited without log entry at <sha>` warning and no revert. Run `/amend-spine` with trigger `regenerate block`; verify a patch bump, a log entry, and a block stamped with the new version.
```

- [ ] **Step 5: Annotate the deviations spec as superseded in part**

In `docs/specs/2026-09-14-spec-deviations-design.md`, replace line 4:

```markdown
**Status:** Approved
```

with:

```markdown
**Status:** Approved; superseded in part by `docs/specs/2026-09-20-project-spine-design.md` (retirement flow: a spine amendment commit sits between the reconciliation commit and Document creation when the repo has a spine)
```

- [ ] **Step 6: Verify**

```bash
grep -c 'all nine invariants' references/fundamentals.md
grep -c '^## Project spine$' references/fundamentals.md
grep -c 'the nine invariants in this document' references/fundamentals.md
grep -c 'skills/setup-spine/\|skills/orient-spine/\|skills/amend-spine/' README.md
grep -c 'templates/spine-section.linear.md' README.md
grep -c '^1[2-6]\. ' README.md
grep -c 'superseded in part by `docs/specs/2026-09-20-project-spine-design.md`' docs/specs/2026-09-14-spec-deviations-design.md
grep -c -- '—' references/fundamentals.md README.md docs/specs/2026-09-14-spec-deviations-design.md
```

Expected: `1`, `1`, `1`, `3`, `1`, `5`, `1`, three `0` lines.

- [ ] **Step 7: Commit**

```bash
git add references/fundamentals.md README.md docs/specs/2026-09-14-spec-deviations-design.md
git commit -m "docs: fundamentals gain the spine invariant; README documents spine skills and tests 12-16; supersede deviations spec in part"
```

---

### Task 8: Repo-wide consistency sweep

**Files:**
- Read-only verification across the plugin; fix anything found in the file where it lives.

- [ ] **Step 1: Run the sweep**

```bash
grep -rn --include='*.md' --exclude-dir=.claude --exclude-dir=.superpowers --exclude-dir=docs --exclude-dir=.git --exclude=migrate-scratch.md -e '—' .
grep -rn '{{' templates/spine.md templates/spine-log.md templates/spine-block.claude.md | grep -v 'PROJECT_NAME\|DATE\|LINEAR_PROJECT_URL\|VERSION\|P_LINES\|C_LINES'
grep -rln 'setup-spine' skills README.md | sort
grep -rln 'orient-spine' skills templates README.md references | sort
grep -rln 'amend-spine' skills templates README.md references | sort
grep -c 'SPINE-SECTION' templates/issue-tracker.linear.md templates/spine-section.linear.md skills/setup-spine/SKILL.md references/migrate-retrofit.md
```

Expected: no output (the `migrate-scratch.md` exclusion covers two intentional em dashes quoted from the mattpocock ticket format); no output; `setup-spine` appears in `README.md`, `skills/migrate-linear-tracking/SKILL.md`, `skills/setup-linear-tracking/SKILL.md`, `skills/setup-spine/SKILL.md`, `skills/amend-spine/SKILL.md`, `skills/orient-spine/SKILL.md`; `orient-spine` appears in at least `README.md`, `skills/orient-spine/SKILL.md`, `templates/spine.md`, `templates/spine-block.claude.md`, `templates/spine-section.linear.md`, `skills/setup-linear-tracking/SKILL.md`; `amend-spine` appears in at least `README.md`, `skills/amend-spine/SKILL.md`, `skills/orient-spine/SKILL.md`, `skills/setup-spine/SKILL.md`, `skills/migrate-linear-tracking/SKILL.md`, `templates/spine.md`, `templates/spine-block.claude.md`, `templates/spine-section.linear.md`, `templates/issue-tracker.linear.md`; the last command prints a count of at least `1` for each of the four files.

- [ ] **Step 2: Fix and commit anything the sweep found**

If every check matched, there is nothing to commit and the plan is complete. Otherwise fix each hit in place and commit by exact path:

```bash
git add <each fixed path>
git commit -m "docs: spine consistency fixes from sweep"
```
