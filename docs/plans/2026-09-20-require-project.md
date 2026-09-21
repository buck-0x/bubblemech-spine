# Require a Linear Project Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement `docs/specs/2026-09-20-require-project-design.md`: every tracked repo binds to exactly one Linear project; the team-level (`none`) fallback is removed from every live file; setup and migration provision a project when there is none; a legacy `none` config routes to migration instead of writing to Linear.

**Architecture:** This plugin is markdown only: a template adapter that tracked-repo sessions read, reference files the skills load, and SKILL.md pipelines. Each task edits one cluster of files that change together, replaces exact old text with exact new text, verifies with grep, and commits. The final task annotates the three earlier specs, extends the README tests, and runs the whole-plugin grep that proves only the two deliberate `none` readings remain.

**Tech Stack:** Markdown, git, grep for verification. No code, no test runner.

## Global Constraints

- Never use em dashes in new or edited prose; use semicolons or colons (user writing style).
- One repo, one project. The words `none` and "team level" describe only the legacy state that migration repairs; no new text presents team-level tracking as a mode.
- Only two places make a session act on a `none` project, both routing to migration: the template's project line and orient-spine's legacy-config warning (decision 8). Every other surviving mention of `none` describes the legacy state that migration repairs (the retrofit trigger, amend-spine's purpose note, README test 17) or the Linear-unreachable header fallback in setup-spine step 4.1. No text presents `none` as a tracking mode.
- Legacy warning text is exactly `tracker config predates the project rule; run /migrate-linear-tracking`.
- Spine header repair `SYNC-TODO` is exactly `SYNC-TODO: fill Linear project URL in spine header` (already used by setup-spine step 4.1; reuse it verbatim).
- The new amend-spine change kind is spelled exactly `header Linear project <url>`; its log bullet is exactly `- Set header Linear project: <url>.`; it is a patch bump.
- Project creation or reuse failing at migration execute is fatal: nothing that needs a project runs. Label and state provisioning failures stay non-fatal.
- Set-project is additive: only on an issue with no project, never changing or clearing one. Never a team-wide sweep.
- Git staging is by exact path only; never `git add -u` or directory adds (existing repo rule).
- Existing text this plan does not name stays byte-identical; each step shows the exact old text and the exact new text. Where a step says "replace", the old text is a unique substring of the file; confirm uniqueness with `grep -c` before editing when in doubt.
- Line numbers are pre-task positions in the files as they stand before any task runs; an earlier step in the same file may shift later ones by a line or two. The old text, not the line number, is authoritative.
- Do not edit anything under `docs/plans/` other than this file's checkboxes, and do not edit anything under `.claude/worktrees/`.

---

### Task 1: Template adapter and wayfinding section lose the team-level branch

**Files:**
- Modify: `templates/issue-tracker.linear.md:8`, `:89`, `:111`, `:126`
- Modify: `templates/wayfinding-section.linear.md:7`

**Interfaces:**
- Produces: the template's project line now carries the legacy-config rule that Task 7's orient-spine warning and Task 8's README test 17 refer to ("no Linear write; ask your human partner to run `/migrate-linear-tracking`").

- [ ] **Step 1: Rewrite the project line (line 8)**

Old:

```markdown
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`); when both read `none`, this repo tracks at team level: create issues on the team and set a project only when the work clearly belongs to one
```

New:

```markdown
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`); both values are required. A config reading `none` here predates the project rule: make no Linear write of any kind (no issue, comment, Document, map, or backfill), skip retirement as when Linear is unreachable so no spec or plan file is deleted without its Document, and tell your human partner to run `/migrate-linear-tracking` first
```

- [ ] **Step 2: Drop the Document skip in retirement step 3 (line 89)**

Replace the sentence at the end of the line:

Old (trailing sentence):

```markdown
 When project is `none`, skip the Document; the ledger's commit-pinned permalink is the archive.
```

New: delete that sentence, including its leading space, so the line ends with `never a partial copy of the frozen sections.`

- [ ] **Step 3: Drop the `none` clause from the ordering paragraph (line 111)**

Old (substring):

```markdown
Nothing is lost at any point, including when project is `none`.
```

New:

```markdown
Nothing is lost at any point.
```

- [ ] **Step 4: Drop the ledger's `none` parenthetical (line 126)**

Old (substring):

```markdown
the Linear Document URL (or `none`, when the repo tracks without a project);
```

New:

```markdown
the Linear Document URL;
```

- [ ] **Step 5: Drop the wayfinding map's team fallback (`templates/wayfinding-section.linear.md:7`)**

Old (substring):

```markdown
in the configured project (on the team directly when project is `none`).
```

New:

```markdown
in the configured project.
```

- [ ] **Step 6: Verify**

Run:

```bash
grep -n '`none`' templates/issue-tracker.linear.md templates/wayfinding-section.linear.md
```

Expected: exactly one line, `templates/issue-tracker.linear.md:8`, containing `A config reading \`none\` here predates the project rule`.

Run:

```bash
grep -rn 'team level\|team-level\|without a project' templates/
```

Expected: no output.

- [ ] **Step 7: Commit**

```bash
git add templates/issue-tracker.linear.md templates/wayfinding-section.linear.md
git commit -m "feat(template): require a Linear project; legacy none config routes to migration"
```

---

### Task 2: Fundamentals and setup skill require the project

**Files:**
- Modify: `references/fundamentals.md:11`, `:26`
- Modify: `skills/setup-linear-tracking/SKILL.md:21`, `:40`

**Interfaces:**
- Produces: setup step 2's stop rule, which Task 5's migrate skill references by pointing at setup steps 1 through 4.

- [ ] **Step 1: Config-as-flag requires the project (`references/fundamentals.md:11`)**

Old (substring):

```markdown
A project is optional; team-level tracking is legitimate, and the config records `none` in that case. Its presence activates
```

New:

```markdown
The project is required: one repo binds to exactly one project. Its presence activates
```

- [ ] **Step 2: Retired-spec row loses the ledger fallback (`references/fundamentals.md:26`)**

Old (substring):

```markdown
Linear Document titled `Spec: <feature>` in the project (or the ledger's commit-pinned permalink when the repo tracks without a project), holding a preface,
```

New:

```markdown
Linear Document titled `Spec: <feature>` in the project, holding a preface,
```

- [ ] **Step 3: Setup step 2 finds or creates, with the stop rule (`skills/setup-linear-tracking/SKILL.md:21`)**

Old (whole line):

```markdown
List teams; confirm the team with your human partner. List that team's projects; find the project for this repo, offer to create one named after the repo, or record `none` if this repo tracks at team level. Capture the team key, team id, project name, and project id (`none` for both project values when tracking at team level).
```

New:

```markdown
List teams; confirm the team with your human partner. List that team's projects; find the project for this repo, or offer to create one named after the repo (MCP `save_project`, or the `projectCreate` recipe in `references/graphql.md`). A project is required: if your human partner declines both finding and creating one, stop and write no files; tracking does not activate until a project exists. A project created in this step and then orphaned by a later stop is left in place and named in your report. Capture the team key, team id, project name, and project id.
```

- [ ] **Step 4: Setup step 6 loses the team-level substitution (`skills/setup-linear-tracking/SKILL.md:40`)**

Old (substring):

```markdown
`{{GITHUB_INTEGRATION}}`; for a team-level repo, substitute `none` for both project placeholders. If triage-label overrides
```

New:

```markdown
`{{GITHUB_INTEGRATION}}`. If triage-label overrides
```

- [ ] **Step 5: Verify**

Run:

```bash
grep -n '`none`\|team level\|team-level\|without a project\|optional' references/fundamentals.md skills/setup-linear-tracking/SKILL.md
```

Expected: no output.

- [ ] **Step 6: Commit**

```bash
git add references/fundamentals.md skills/setup-linear-tracking/SKILL.md
git commit -m "feat(setup): project is required; find or create, never none"
```

---

### Task 3: GraphQL reference gains project create and set-project, always filters by project

**Files:**
- Modify: `references/graphql.md:78-87` (issueUpdate), after `:127` (new projectCreate recipe), `:171` (open-parent-issues intro)

**Interfaces:**
- Produces: the recipe name `projectCreate` that Task 2 (already written) and Task 5 refer to; `issueUpdate` with `projectId` that Task 4's backfill relies on.

- [ ] **Step 1: issueUpdate shows projectId (lines 78 to 87)**

Old:

````markdown
Update an issue (status, description with ticked checkboxes, labels):

```graphql
mutation {
  issueUpdate(id: "ISSUE_ID", input: {
    stateId: "STATE_ID",
    description: "- [x] Criterion 1..."
  }) { success }
}
```
````

New:

````markdown
Update an issue (status, description with ticked checkboxes, labels, project; the migration backfill sets `projectId` on issues that have none):

```graphql
mutation {
  issueUpdate(id: "ISSUE_ID", input: {
    stateId: "STATE_ID",
    projectId: "PROJECT_ID",
    description: "- [x] Criterion 1..."
  }) { success }
}
```
````

- [ ] **Step 2: Add the projectCreate recipe after the Needs Human state recipe**

Insert directly after the closing fence of the `workflowStateCreate` block (line 127), separated by one blank line on each side:

````markdown
Create the repo's project (setup, or migration when the adapter has none). List the team's projects first and reuse an existing one named after the repo; create only when nothing matches:

```graphql
query { team(id: "TEAM_ID") { projects(first: 50) { nodes { id name url state } } } }
```

```graphql
mutation {
  projectCreate(input: { teamIds: ["TEAM_ID"], name: "repo-name" }) { success project { id name url } }
}
```
````

- [ ] **Step 3: Open-parent-issues always filters by project (line 171)**

Old (substring):

```markdown
restrict to the project client-side by `project.id` when the config names one:
```

New:

```markdown
restrict to the configured project client-side by `project.id`:
```

- [ ] **Step 4: Verify**

Run:

```bash
grep -n 'projectCreate\|projectId: "PROJECT_ID"\|when the config names one' references/graphql.md
```

Expected: one `projectCreate` line, three `projectId: "PROJECT_ID"` lines (issueCreate, the new issueUpdate, and documentCreate), and no `when the config names one`.

- [ ] **Step 5: Commit**

```bash
git add references/graphql.md
git commit -m "feat(graphql): projectCreate recipe, projectId on issueUpdate, always filter by project"
```

---

### Task 4: Migration lanes provision, rewrite, and set the project

**Files:**
- Modify: `references/migrate-retrofit.md:10`, `:17`, `:21`, `:30`, `:44`
- Modify: `references/migrate-superpowers.md:18` (Mapping table, new row), `:47` (drop the project-optional bullet)
- Modify: `references/migrate-scratch.md:34`

**Interfaces:**
- Consumes: `projectCreate` and `issueUpdate` with `projectId` from Task 3.
- Produces: the phrase "project trigger" (Inventory step 1) and the manifest shapes ("reuse", "create `<repo name>`", "set project") that Task 5's migrate skill names.

- [ ] **Step 1: Detection: conformant adapters get a project-line rewrite (`references/migrate-retrofit.md:10`)**

Old (whole line):

```markdown
- An adapter that already carries this plugin's template structure (the `WAYFINDING-SECTION` marker or the template's section headings) is already conformant: skip the file merge and inventory only provisioning and backfill gaps, plus the spine marker check below.
```

New:

```markdown
- An adapter that already carries this plugin's template structure (the `WAYFINDING-SECTION` marker or the template's section headings) is already conformant: skip the file merge and inventory only provisioning and backfill gaps, plus the spine marker check below. A conformant adapter whose project line reads `none`, or whose named project fires the project trigger in Inventory step 1, gets its project line proposed as a one-line rewrite carrying the provisioned project's real name and id.
```

- [ ] **Step 2: Inventory step 1 gains the project trigger (`references/migrate-retrofit.md:17`)**

Old (whole line):

```markdown
1. **Validate the config against live Linear.** Confirm the named team exists and note whether every label, state, and project the file names still exists. Flag stale entries in the manifest instead of trusting them. This is a deliberate exception to the trust-the-config rule: migration is exactly the moment the config is suspect.
```

New:

```markdown
1. **Validate the config against live Linear.** Confirm the named team exists and note whether every label, state, and project the file names still exists. Flag stale entries in the manifest instead of trusting them. This is a deliberate exception to the trust-the-config rule: migration is exactly the moment the config is suspect. **Project trigger:** when the file has no project line, its project line reads `none`, or it names a project that does not exist or is archived, list the team's projects and look for one named after the repo. Exactly one match: the manifest proposes reusing it. No match: the manifest proposes creating `<repo name>`. More than one match: the manifest lists them and proposes neither. In every case the human may substitute any existing project id at the confirm gate. A project is required; the merged adapter never carries `none`.
```

- [ ] **Step 3: Inventory step 3 proposes set-project alongside the label (`references/migrate-retrofit.md:21`)**

Old (whole line):

```markdown
3. **Propose one exact change per candidate.** The default proposal is: add the `agent` label to issues the agent workflow created (heuristic: carries a `wayfinder:` label, or was created by the authenticated Linear user or app user). On open tickets with an assignee, propose labels only; never assignees or states, because /wayfinder's frontier query filters on assignee and open blockers and adding a label does not affect it.
```

New:

```markdown
3. **Propose one or two exact changes per candidate.** The default proposals are: add the `agent` label to issues the agent workflow created (heuristic: carries a `wayfinder:` label, or was created by the authenticated Linear user or app user); and set the project on every open candidate that has none, whoever created it, because repo-reachability is what makes it this repo's issue. On open tickets with an assignee, propose labels and project only; never assignees or states, because /wayfinder's frontier query filters on assignee and open blockers and neither a label nor a project affects it.
```

- [ ] **Step 4: Merge skeleton always carries real project values (`references/migrate-retrofit.md:30`)**

Old (substring):

```markdown
team key and id; project name and id, or `none` for both when the repo tracks at team level; `{{GITHUB_INTEGRATION}}`
```

New:

```markdown
team key and id; project name and id, always real values (the configured project, or the one approved at the confirm gate per Inventory step 1's project trigger); `{{GITHUB_INTEGRATION}}`
```

- [ ] **Step 5: Backfill's additive rule covers the project (`references/migrate-retrofit.md:44`)**

Old (whole line):

```markdown
- Additive only: add labels, never remove or rename existing ones, and never touch wayfinder labels.
```

New:

```markdown
- Additive only: add labels, never remove or rename existing ones, and never touch wayfinder labels. Set the project (`issueUpdate` with `projectId`) only on an issue that has none; never change or clear one, so issues sitting in an archived project stay there and are named in the report.
```

- [ ] **Step 6: Superpowers lane: Mapping row and dropped note (`references/migrate-superpowers.md`)**

Insert a new last row in the Mapping table, directly after the `| Spec (its plan is fully complete) | ... |` row (line 18):

```markdown
| Every created issue (parent or sub-issue) | Created in the configured project (`projectId`); a project is required |
```

Then, under "Go-forward config: the adapter file", delete this bullet (line 47) and its trailing newline, leaving the `Notes:` line followed by the single remaining bullet about mattpocock-skills:

```markdown
- A project is optional here as everywhere: retired-spec Documents need a project, so when the team tracks without one, retirement skips the Document and the ledger permalink is the archive (adapter template, "Retiring specs and plans").
```

- [ ] **Step 7: Scratch lane: ticket-file row names the project (`references/migrate-scratch.md:34`)**

Old (whole line):

```markdown
| Ticket file | Issue, created in dependency order (blockers first); sub-issue when a parent issue is named in the ticket files or by your human partner at the confirm gate, standalone otherwise |
```

New:

```markdown
| Ticket file | Issue, created in the configured project (`projectId`) in dependency order (blockers first); sub-issue when a parent issue is named in the ticket files or by your human partner at the confirm gate, standalone otherwise |
```

- [ ] **Step 8: Verify**

Run:

```bash
grep -n 'optional\|team level\|team-level\|without a project\|without one' references/migrate-retrofit.md references/migrate-superpowers.md references/migrate-scratch.md
```

Expected: no output.

Run:

```bash
grep -c '`none`' references/migrate-retrofit.md
```

Expected: `2` (Detection, line 10; Inventory step 1, line 17, which mentions `none` twice on one line). The skeleton line no longer mentions it.

- [ ] **Step 9: Commit**

```bash
git add references/migrate-retrofit.md references/migrate-superpowers.md references/migrate-scratch.md
git commit -m "feat(migrate): retrofit provisions a project, rewrites the config line, sets project on backfill"
```

---

### Task 5: Migration skill: manifest, confirm gate, fatal provisioning, imports, spine repair, report

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md:33`, `:45-48` (Confirm bullets), `:54`, `:56`, `:69`, `:73`

**Interfaces:**
- Consumes: the project trigger and manifest shapes from Task 4; `projectCreate` from Task 3; the amend-spine change kind `header Linear project <url>` from Task 6 (this task may land before Task 6; the string must match exactly).

- [ ] **Step 1: Manifest's Retrofit bullet (line 33)**

Old (whole line):

```markdown
- Retrofit: config validation results (stale entries flagged), the repo-reachable candidate issue set with one exact proposed change per open issue, the closed-issue count with opt-in, and proposed near-miss mappings for existing states and labels.
```

New:

```markdown
- Retrofit: config validation results (stale entries flagged), the project proposal when the retrofit reference's project trigger fires (reuse the existing project named after the repo, or create `<repo name>`), the repo-reachable candidate issue set with one or two exact proposed changes per open issue (the `agent` label; set project where the issue has none), the closed-issue count with opt-in, and proposed near-miss mappings for existing states and labels.
```

- [ ] **Step 2: Confirm gate gains the project item**

Insert a new bullet directly before the `- Per issue: each retrofit backfill change.` line (line 47):

```markdown
- The project proposal, when present: approve reuse or creation, or substitute any existing project id. Everything downstream (the config rewrite, imports, backfill) depends on this approval.
```

- [ ] **Step 3: Execute step 1 provisions the project first and stops on failure (line 54)**

Old (whole line):

```markdown
1. **Provision** the team following `skills/setup-linear-tracking/SKILL.md` steps 1 through 4 (sibling skill, one directory up), honoring the approved near-miss mappings: create nothing that has a mapping, and record mappings as overrides in the config written next.
```

New:

```markdown
1. **Provision.** First the project, when the manifest proposed one: create or confirm the approved project (MCP `save_project`, or the `projectCreate` recipe). If that fails, stop the run here: rewrite no file, import nothing, backfill nothing, and report why; a project is required for everything that follows. Then provision the team following `skills/setup-linear-tracking/SKILL.md` steps 1, 3, and 4 (sibling skill, one directory up; its step 2's project search is already settled by the approved manifest), honoring the approved near-miss mappings: create nothing that has a mapping, and record mappings as overrides in the config written next. Label and state failures stay non-fatal.
```

- [ ] **Step 4: Execute step 3 creates imported issues in the project (line 56)**

Old (substring, start of the line):

```markdown
3. **Import** approved items per lane rules: issues created in dependency order (blockers first) with native `blocks` relations,
```

New:

```markdown
3. **Import** approved items per lane rules: issues created in the configured project, in dependency order (blockers first), with native `blocks` relations,
```

- [ ] **Step 5: Execute step 7 offers the spine header repair (line 69)**

Old (whole line):

```markdown
7. **Offer the spine.** If the repo has no `docs/agents/spine.md`, offer to run `setup-spine` now that the tracker contract is in place. Never run it unasked.
```

New:

```markdown
7. **Offer the spine.** If the repo has no `docs/agents/spine.md`, offer to run `setup-spine` now that the tracker contract is in place. If it has one whose header reads `Linear project: none`, offer to run `amend-spine` with trigger `human request` and the single change `header Linear project <url>` (the provisioned project's URL); that run fills the header and makes the project-description back-link offer itself. Declined, or Linear unreachable: add `SYNC-TODO: fill Linear project URL in spine header` to your report. Never run either skill unasked, and never edit the spine directly.
```

- [ ] **Step 6: Report names the fatal case (line 73)**

Old (substring, end of the line):

```markdown
Note non-fatal issues (assignment failures, provisioning steps that needed admin permissions) plainly.
```

New:

```markdown
Project creation or reuse failing is fatal: report it as the reason the run stopped before the config rewrite. Note non-fatal issues (assignment failures, label or state provisioning steps that needed admin permissions) plainly.
```

- [ ] **Step 7: Verify**

Run:

```bash
grep -n 'project proposal\|header Linear project\|fatal\|configured project' skills/migrate-linear-tracking/SKILL.md
```

Expected: `project proposal` on the manifest line and the confirm bullet; `header Linear project` on step 7; `fatal` on step 1, on step 3 (the existing `non-fatal` assignment note), and on the Report line; `configured project` on step 3.

- [ ] **Step 8: Commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md
git commit -m "feat(migrate): project proposal at confirm, fatal project provisioning, imports in project, spine header repair"
```

---

### Task 6: amend-spine gains the `header Linear project` change kind

**Files:**
- Modify: `skills/amend-spine/SKILL.md:15`, `:33` (insert after the edit bullet), `:44` (bump table), `:58` (log format), `:95` (step 8)

**Interfaces:**
- Produces: change kind `header Linear project <url>`, log bullet `- Set header Linear project: <url>.`, patch bump; Task 5's migrate skill step 7 already names the change kind by that exact string.

- [ ] **Step 1: Proposed changes list (line 15)**

Old (whole line):

```markdown
- **Proposed changes**: for each, one of `add <section> <text>`, `supersede <ID> with <text>`, `withdraw <ID>`, `edit <ID> <new text>` (wording or pointer fix only; meaning unchanged), or `accepted drift <note>` (log only, no spine change). `regenerate block` and `split` take no changes.
```

New:

```markdown
- **Proposed changes**: for each, one of `add <section> <text>`, `supersede <ID> with <text>`, `withdraw <ID>`, `edit <ID> <new text>` (wording or pointer fix only; meaning unchanged), `header Linear project <url>` (fills or replaces the header's `Linear project:` value; no statement changes; used after a migration provisions a project for a repo whose spine was ratified with `none`), or `accepted drift <note>` (log only, no spine change). `regenerate block` and `split` take no changes.
```

- [ ] **Step 2: Apply rule (insert after the edit bullet, line 33)**

Insert directly after this line:

```markdown
- **edit**: change the text in place. Allowed only when the meaning is unchanged (typo, moved path, renamed file). If the meaning changes, use supersede instead.
```

this new line:

```markdown
- **header Linear project**: in the header block, replace the value after `Linear project:` with the URL. No statement changes.
```

- [ ] **Step 3: Bump table (line 44)**

Old (whole line):

```markdown
| Only edits, `regenerate block`, `split`, accepted drift, or an empty change set (a no-change retirement) | patch |
```

New:

```markdown
| Only edits, `header Linear project`, `regenerate block`, `split`, accepted drift, or an empty change set (a no-change retirement) | patch |
```

- [ ] **Step 4: Log entry format (line 58)**

In the log-entry code block, insert directly after the line `- Edited <ID>: <what changed>.` this line:

```markdown
- Set header Linear project: <url>.
```

- [ ] **Step 5: Step 8 back-link offer fires on the header change (line 95, now shifted by two)**

Old (substring):

```markdown
- If any statement added or superseded changes the Linear project URL or the project's one-line purpose, offer to update
```

New:

```markdown
- If any statement added or superseded changes the Linear project URL or the project's one-line purpose, or the change set included `header Linear project`, offer to update
```

- [ ] **Step 6: Verify**

Run:

```bash
grep -c 'header Linear project' skills/amend-spine/SKILL.md
```

Expected: `5` (proposed-changes list, apply bullet, bump table, log format, step 8).

- [ ] **Step 7: Commit**

```bash
git add skills/amend-spine/SKILL.md
git commit -m "feat(amend-spine): header Linear project change kind (patch) for post-migration repair"
```

---

### Task 7: setup-spine and orient-spine keep only the Linear-unreachable guards

**Files:**
- Modify: `skills/setup-spine/SKILL.md:33`, `:43`, `:59`
- Modify: `skills/orient-spine/SKILL.md:27` (step 1.4), `:33`, `:36`

**Interfaces:**
- Consumes: the legacy warning text from Global Constraints; Task 8's README test 17 asserts it verbatim.

- [ ] **Step 1: Introspection table's project row (`skills/setup-spine/SKILL.md:33`)**

Old (substring):

```markdown
(via the access ladder; skip when project is `none` or Linear is unreachable)
```

New:

```markdown
(via the access ladder; skip when Linear is unreachable)
```

- [ ] **Step 2: Spine header substitution (`skills/setup-spine/SKILL.md:43`)**

Old (substring):

```markdown
`none` when the project is `none` or Linear is unreachable, noted as
```

New:

```markdown
`none` when Linear is unreachable, noted as
```

- [ ] **Step 3: Back-link offer (`skills/setup-spine/SKILL.md:59`)**

Old (substring):

```markdown
When the project is not `none` and Linear is reachable, offer to append
```

New:

```markdown
When Linear is reachable, offer to append
```

- [ ] **Step 4: orient-spine step 1.4 gains the legacy-config warning (`skills/orient-spine/SKILL.md:27`)**

Old (whole line):

```markdown
4. Read `docs/agents/issue-tracker.md`: team key, team id, project id, the state name the contract maps to Needs Human (its Triage labels section lists accepted label and state mappings as overrides; default `Needs Human` when no override exists), whether a `## Spine` section exists (take its `Claim staleness window` number; default 72 hours when absent), and whether a Wayfinding section exists (any `## ` heading whose text contains `Wayfinding`; retrofit repos keep their hand-rolled heading verbatim).
```

New:

```markdown
4. Read `docs/agents/issue-tracker.md`: team key, team id, project id, the state name the contract maps to Needs Human (its Triage labels section lists accepted label and state mappings as overrides; default `Needs Human` when no override exists), whether a `## Spine` section exists (take its `Claim staleness window` number; default 72 hours when absent), and whether a Wayfinding section exists (any `## ` heading whose text contains `Wayfinding`; retrofit repos keep their hand-rolled heading verbatim). If the project id reads `none`, the config predates the project rule: queue the warning `tracker config predates the project rule; run /migrate-linear-tracking`, skip steps 2 and 3 entirely (team-scoped parts included), and print the volatile parts as `unavailable`, exactly as when Linear is unreachable.
```

- [ ] **Step 5: Open parent issues always in the project (`skills/orient-spine/SKILL.md:33`)**

Old (substring):

```markdown
issues on the team (in the project when not `none`) whose state type
```

New:

```markdown
issues in the project whose state type
```

- [ ] **Step 6: Latest project update always attempted (`skills/orient-spine/SKILL.md:36`)**

Old (substring):

```markdown
when the project is not `none` and the tooling exposes project updates,
```

New:

```markdown
when the tooling exposes project updates,
```

- [ ] **Step 7: Verify**

Run:

```bash
grep -n '`none`' skills/setup-spine/SKILL.md skills/orient-spine/SKILL.md
```

Expected: exactly two lines: `skills/setup-spine/SKILL.md:43` (`\`none\` when Linear is unreachable`) and `skills/orient-spine/SKILL.md:27` (the legacy-config warning).

- [ ] **Step 8: Commit**

```bash
git add skills/setup-spine/SKILL.md skills/orient-spine/SKILL.md
git commit -m "feat(spine): drop none-project guards; orient-spine warns on legacy config"
```

---

### Task 8: Supersede earlier specs, extend README tests, prove the plugin-wide grep

**Files:**
- Modify: `docs/specs/2026-08-27-migrate-linear-tracking-design.md:4`
- Modify: `docs/specs/2026-09-14-spec-deviations-design.md:4`
- Modify: `docs/specs/2026-09-20-project-spine-design.md:4`
- Modify: `README.md:70`, insert after `:84`

**Interfaces:**
- Consumes: every string the earlier tasks produced; the final grep is the acceptance check for the whole plan.

- [ ] **Step 1: Annotate the migration design (`docs/specs/2026-08-27-migrate-linear-tracking-design.md:4`)**

Append to the end of the Status line (after the closing parenthesis, on the same line):

```markdown
; superseded in part by `docs/specs/2026-09-20-require-project-design.md` (decision 5: the project is required and the retrofit lane provisions one; the Architecture comments "project optional" and "note project-optionality"; the Retrofit merge bullet's "project-or-none"; the Error Handling item on provisioning permission failures, which project creation no longer follows: it is fatal)
```

- [ ] **Step 2: Annotate the spec-deviations design (`docs/specs/2026-09-14-spec-deviations-design.md:4`)**

Append to the end of the Status line:

```markdown
; superseded in part by `docs/specs/2026-09-20-require-project-design.md` (decision 8's last sentence and the ordering guarantees' final clause: the `none`-project case no longer exists)
```

- [ ] **Step 3: Annotate the project-spine design (`docs/specs/2026-09-20-project-spine-design.md:4`)**

Old (whole line):

```markdown
**Status:** Approved
```

New:

```markdown
**Status:** Approved; superseded in part by `docs/specs/2026-09-20-require-project-design.md` (decision 5: the Linear side is skipped only when Linear is unreachable, never for a `none` project)
```

- [ ] **Step 4: README test 5 (line 70)**

Old (whole line):

```markdown
5. Retrofit: in a repo with a hand-rolled Linear adapter and a wayfinder map, run `/migrate-linear-tracking`. Verify the merged `issue-tracker.md` preserves the Wayfinding section verbatim, provisioning gaps were filled or mapped, the MCP-only override was flagged at confirm, and backfill touched only approved issues (labels only on claimed tickets, closed issues skipped).
```

New:

```markdown
5. Retrofit: in a repo with a hand-rolled Linear adapter that names a team but no project, and a wayfinder map, run `/migrate-linear-tracking`. Verify the manifest proposes creating a project named after the repo, the merged `issue-tracker.md` preserves the Wayfinding section verbatim and carries the real project name and id, provisioning gaps were filled or mapped, the MCP-only override was flagged at confirm, and backfill touched only approved issues (labels and project only on claimed tickets, no assignee or state change, closed issues skipped); every approved repo-reachable open issue now has the project set and no issue outside the candidate set was touched. Re-run and verify no second project proposal appears.
```

- [ ] **Step 5: README test 17 (insert after line 84, before the blank line and `## Escalation path`)**

```markdown
17. Legacy config: in a scratch repo, write an adapter in the plugin's template structure with `none` for both project values and a spine whose header reads `Linear project: none`. Ask a session to run `/to-tickets`; verify it creates nothing and asks you to run `/migrate-linear-tracking`. Run `/orient-spine`; verify the warning `tracker config predates the project rule; run /migrate-linear-tracking` and `unavailable` volatile parts. Run the migration; verify the manifest proposes the project line as a one-line rewrite, the `amend-spine` header repair is offered after the commit, and a re-run of `/to-tickets` lands its issues in the new project.
```

- [ ] **Step 6: Plugin-wide verification**

Run:

```bash
grep -rn '`none`' skills references templates README.md
```

Expected: exactly these seven lines and no others (the pattern needs a backtick directly before `none`, so `Linear project: none` in migrate step 7 and README test 17 does not match):

- `templates/issue-tracker.linear.md:8` (the legacy-config rule)
- `references/migrate-retrofit.md:10` (Detection: project line reads `none`)
- `references/migrate-retrofit.md:17` (Inventory: project trigger; also "never carries `none`")
- `skills/setup-spine/SKILL.md:43` (`none` when Linear is unreachable)
- `skills/orient-spine/SKILL.md:27` (the legacy-config warning)
- `skills/amend-spine/SKILL.md:15` (ratified with `none`)
- `README.md` test 17 (`none` for both project values)

Every line describes the legacy state or the unreachable fallback; none describes a tracking mode.

Run:

```bash
grep -rn 'team level\|team-level\|without a project\|project is optional\|project-or-none' skills references templates README.md
```

Expected: no output.

Run:

```bash
grep -rn 'tracker config predates the project rule; run /migrate-linear-tracking' skills README.md | wc -l
```

Expected: `2` (orient-spine and README test 17).

- [ ] **Step 7: Commit**

```bash
git add docs/specs/2026-08-27-migrate-linear-tracking-design.md docs/specs/2026-09-14-spec-deviations-design.md docs/specs/2026-09-20-project-spine-design.md README.md
git commit -m "docs: supersede earlier specs in part; README tests 5 and 17 for the required project"
```
