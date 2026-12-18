---
name: amend-spine
description: "Amend this repo's project spine (docs/agents/spine.md) at a defined event (spec approval, plan retirement, human request, AGENTS.md block regeneration, or a size split). Bumps the version, appends the log entry, regenerates the always-loaded block, and commits the spine files alone. Run when the tracker contract's Spine section says to (spec approval, plan retirement), or when your human partner asks for a spine change. Never run it on your own initiative outside those events."
---

# Amend Spine

Apply one set of changes to `docs/agents/spine.md`, record why in `docs/agents/spine-log.md`, refresh the AGENTS.md block, and propose a spine-only pull request. Every spine change goes through this skill; it is the only writer. The repository's entry branch (the first row of the tracker contract's promotion path; the remote's default branch when the contract has no such section) is the canonical allocator. A merge queue is required only on GitHub Enterprise; other plans use protected PRs with up-to-date required checks.

**Announce at start:** "Using the amend-spine skill to amend the project spine (trigger: <trigger>)."

## Inputs

- **Trigger**, one of: `spec approved: <spec path>`, `plan retired: <parent ID>`, `human request`, `regenerate block`, `split`.
- **Proposed changes**: for each, one of `add <section> <text>`, `supersede <ID> with <text>`, `withdraw <ID>`, `edit <ID> <new text>` (wording or pointer fix only; meaning unchanged), `header Linear project <url>` (fills or replaces the header's `Linear project:` value; no statement changes; used after a migration provisions a project for a repo whose spine was ratified with `none`), or `accepted drift <note>` (log only, no spine change). `regenerate block` and `split` take no changes.
- **Why**: one or two sentences citing the issue, PR, or conversation.

## Process

### 1. Preconditions

- Resolve the target per the plugin's `references/target-repo.md`, "Each skill's opening step" (at the plugin root, two directories up from this SKILL.md): the repository your human partner names, else the repository whose contract or lifecycle step started this run (a contract's Spine section that asks for an amendment at spec approval or plan retirement means that contract's repository), else the session's repository. Run every path and command in this skill against that target root in the forms that reference names (`git -C <target root>`, absolute paths, `gh -R <owner>/<name>`), not after a `cd`; once the isolated amendment worktree below exists, its root is the target root for the remaining steps. If the target came from neither of the first two sources and the session's repository has no `docs/agents/issue-tracker.md`, say so and ask whether another repository was meant before the checks below.
- `docs/agents/spine.md` and `docs/agents/spine-log.md` exist; otherwise stop and point at `setup-spine`.
- `git status --porcelain -- docs/agents/spine.md docs/agents/spine-log.md docs/agents/spine AGENTS.md` is empty; otherwise stop and tell your human partner the spine files have uncommitted changes.
- Select the GitHub remote hosting the target PR: use `origin` when its URL matches that repository, otherwise establish the intended remote with your human partner. Resolve its default branch with `git ls-remote --symref <remote> HEAD`, fetch that exact branch, and verify the fetched tip matches the advertised SHA. Read `docs/agents/issue-tracker.md` from the fetched default branch; the entry branch is the first row of its Promotion path table, or that default branch when the contract has no such section. When the entry branch differs, fetch that branch from the same remote and verify its tip matches `git ls-remote <remote> refs/heads/<entry branch>`. If any step fails, stop before allocation. The PR base must be the entry branch on this same remote.
- Read `references/fundamentals.md`, "Spine merge gate" (at the plugin root, two directories up from this SKILL.md). Honor any stricter merge policy the contract retains, including a queue requirement whose migration edit was declined. Establish the GitHub plan/deployment and verify the applicable entry-branch rules and installed gate. If unavailable, unknown, or inactive, leave the proposal unmerged and report the missing evidence or setting; do not fall back to direct push.
- Create an isolated worktree and amendment branch from the fetched entry-branch tip. Carry the proposed semantic changes, trigger, and why into it, but do not copy pre-allocated spine files from the caller's branch. Re-read the spine, log, AGENTS.md, and any split section files in that worktree; only then allocate IDs and the version. A dirty caller branch must not supply the allocation baseline.

### 2. Apply the changes

Work section by section; statements keep their order.

- **add**: next unused number for that section's prefix (highest existing number plus one, counting superseded and withdrawn statements); append as the section's last statement. If the section body is `None ratified yet.`, replace that line with the new statement. Vocabulary adds are table rows `| V-n | term | meaning | Linear | code |`; when the Vocabulary body is `None ratified yet.`, replace it with the table header (`| ID | Term | Means here | In Linear | In code |` then `|---|---|---|---|---|`) followed by the row.
- **supersede**: append ` (superseded by <new ID> on <today>)` to the old statement's line, then add the replacement as above. Never delete or reword the old line.
- **withdraw**: append ` (withdrawn <today>)` to the line. Never delete it.
- A Vocabulary row takes either marker inside the row's last cell, before the closing pipe, where the table shows it.
- **edit**: change the text in place. Allowed only when the meaning is unchanged (typo, moved path, renamed file). If the meaning changes, use supersede instead.
- **header Linear project**: in the header block, replace the value after `Linear project:` with the URL. No statement changes.
- `Last amended:` in the header becomes today.

### 3. Bump the version

Compute one bump from the whole change set, taking the highest that applies:

| Change | Bump |
|---|---|
| Any `P-` or `C-` statement superseded or withdrawn | major |
| Any statement added, or any `A-`, `V-`, or `W-` statement superseded or withdrawn | minor |
| Only edits, `header Linear project`, `regenerate block`, `split`, accepted drift, or an empty change set (a no-change retirement) | patch |

Write the new `Version:` in the spine header.

### 4. Append the log entry

Append to the end of `docs/agents/spine-log.md`:

```markdown
## <today> · <new version> · <trigger>

- Added <ID>: <short text>.
- Superseded <old ID> by <new ID>: <one-line reason>.
- Withdrew <ID>: <one-line reason>.
- Edited <ID>: <what changed>.
- Set header Linear project: <url>.
- Accepted drift, no spine change: <note>.
- Regenerated AGENTS.md block.
- Why: <the why input>.
```

Include only the bullet kinds that occurred, in that order, one bullet per change, then the `Why` bullet. For `regenerate block` the only change bullet is `Regenerated AGENTS.md block.`; for `split`, the bullet named in step 6. For `plan retired` with no statement changes and no accepted-drift notes, the entry's only bullet is `No spine changes; reviewed <n> Deviations entries.` where `<n>` is the count of entries in the spec's Deviations section (0 when the section reads `None recorded`). When that section contains the line `Not reconciled: migrated from file-based tracking ...` (a migration retirement with no evidence), the only bullet is `Not reconciled: migrated plan, no evidence.`

### 5. Regenerate the AGENTS.md block

Render `templates/spine-block.agents.md` (at the plugin root, two directories up from this SKILL.md): `{{VERSION}}` is the new version; `{{P_LINES}}` and `{{C_LINES}}` are one line per live statement, each `- <ID>. <statement text>`, skipping any line carrying `(superseded by` or `(withdrawn`, and reading `docs/agents/spine/<file>` for the statements when a section body reads `See docs/agents/spine/<file>`; `- None ratified yet.` when a section has none. Then:

- AGENTS.md exists and contains `<!-- spine:begin` and `<!-- spine:end -->`: replace everything from the begin marker line through the end marker line with the rendered block. Touch nothing else.
- AGENTS.md exists without markers: append one blank line and the block at the end.
- AGENTS.md missing: create it containing only the block.

The block carries every live `P` and `C` statement, and the spine check fails a block that leaves one out. When the rendered block passes 40 lines, tell your human partner the `P` and `C` sections have outgrown the excerpt; only an amendment that withdraws statements, or supersedes several with one, shortens it.

### 6. Split when oversized (trigger `split` only)

Move each section's statements into `docs/agents/spine/<section>.md` with these exact file names: `purpose.md`, `constraints.md`, `architecture.md`, `vocabulary.md`, `working.md`. Each file starts with the section heading as an H1 and keeps every line, IDs included. `spine.md` keeps its header block and replaces each section body with one line: `See docs/agents/spine/<file>`. The split is a patch bump with log bullet `- Split sections into docs/agents/spine/ (file exceeded 300 lines).` After a split, `add`, `supersede`, `withdraw`, and `edit` operate on the section files; everything else in this skill is unchanged.

### 7. Commit and merge through the gate

Stage by exact path in the isolated worktree and commit the amendment alone, running the block with `git -C <target root>`. Review the staged paths before committing with `git -C <target root> diff --cached --name-only`: every path this run wrote appears there (`references/target-repo.md`, "Check where writes land"; one that does not stops the commit and is reported), and no spec, plan, or migration file belongs in this commit:

```bash
git add docs/agents/spine.md docs/agents/spine-log.md AGENTS.md
git commit -m "chore: amend spine (<trigger>)"
```

On a split, also stage `docs/agents/spine/purpose.md docs/agents/spine/constraints.md docs/agents/spine/architecture.md docs/agents/spine/vocabulary.md docs/agents/spine/working.md`. Run the installed `.github/scripts/validate-spine.py` against the fetched entry-branch tip and the amendment commit before pushing. Push the amendment branch to the selected remote and open a PR against the entry branch on that remote. On GitHub Enterprise, put the PR in the required merge queue. On other plans, merge through the protected PR after the required check passes with the branch up to date; follow an existing required queue when present. Do not push directly to the entry branch or treat a passing PR check as completion.

The workflow validates the proposed merge result through `merge_group` for a queue or `pull_request` for an up-to-date PR. If another amendment lands first, fetch the entry branch again, recreate the amendment branch from its new tip, reapply the semantic changes, and recompute all IDs, version, log text, and block. Update the PR, rerun the required check, and requeue when applicable; never repair only the colliding ID or version. Wait until the PR actually merges before reporting the amendment complete or letting a spec approval or retirement continue. If the gate rejects it, report the exact failure and keep the dependent flow pending.

### 8. After merge

- If `docs/agents/spine.md` now exceeds 300 lines (`wc -l`) and the trigger was not `split`, offer the split as a follow-up run of this skill with trigger `split`. Never fold it into the current commit.
- If any statement added or superseded changes the Linear project URL or the project's one-line purpose, or the change set included `header Linear project`, offer to update the Linear project description. The back-link line is `Project spine (<owner>/<name>): <link>`, where `<owner>/<name>` is the target's GitHub repository and `<link>` is the entry-branch link to `docs/agents/spine.md`; it goes on the home project only. Read the description first. An old `Project spine: <link>` line whose link is this repository's counts as present and is not rewritten, and neither is a `Project spine (<owner>/<name>):` line for this repository. An old line whose link is another repository's is left alone, and the new line is appended. Send the whole new text. When Linear is unreachable, add `SYNC-TODO: add spine pointer to Linear project description` to your report.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Deleting or rewording a superseded statement | Append the marker; the old line stays forever |
| Reusing a freed number | Numbers are never reused; count superseded and withdrawn ones |
| Using `edit` for a change of meaning | Supersede; `edit` is for typos and moved paths only |
| Committing other files with the amendment | Three paths only (plus the split files) |
| Allocating from the current work branch | Fetch the entry branch, create the isolated amendment branch, then allocate |
| Treating a passing PR check as completion | Wait for the applicable merge gate and merged PR |
| Skipping the log entry on a no-change retirement | Write the `No spine changes; reviewed <n> Deviations entries.` entry |
| Rewriting AGENTS.md outside the markers | Replace only the marked region; create the file only when absent |
| Splitting inside the triggering amendment | Land the amendment, then offer `split` as its own run |
