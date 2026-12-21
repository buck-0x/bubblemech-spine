---
name: setup-spine
description: "Create a project spine for a repo that tracks work in Linear via bubblemech-spine. Introspects the repo and Linear project, interviews your human partner section by section, writes docs/agents/spine.md and docs/agents/spine-log.md, generates the AGENTS.md block, and wires the Spine section into docs/agents/issue-tracker.md. Run once per repo, when your human partner asks to set up the spine."
---

# Setup Spine

Ratify this repo's project spine: the ID-stable statements a fresh session reads to know what the project is, what it must not do, how it is shaped, what its words mean, and where the working rules live. Run only when your human partner asks.

**Announce at start:** "Using the setup-spine skill to ratify this repo's project spine."

## Process

### 1. Preconditions

- Resolve the target per the plugin's `references/target-repo.md`, "Each skill's opening step" (at the plugin root, two directories up from this SKILL.md): the repository your human partner names, else the repository whose contract or lifecycle step started this run, else the session's repository. Run every path and command in this skill against that target root in the forms that reference names (`git -C <target root>`, absolute paths, `gh -R <owner>/<name>`), not after a `cd`; once the ratification worktree below exists, its root is the target root for the remaining steps. If the target came from neither of the first two sources and the session's repository has no `docs/agents/issue-tracker.md`, say so and ask whether another repository was meant before the checks below.
- `docs/agents/issue-tracker.md` exists and names Linear; otherwise stop and suggest `/setup-linear-tracking` first.
- `docs/agents/spine.md` does not exist; if it does, stop, write nothing, and point at `amend-spine`.
- `git status --porcelain -- AGENTS.md docs/agents/issue-tracker.md docs/agents/linear-graphql.md .github/scripts/validate-spine.py .github/workflows/spine-merge-queue.yml` is empty; otherwise stop and tell your human partner those files have uncommitted changes. Step 7 stages them whole, so anything unrelated left in them would ride the ratify commit.
- `.github/scripts/validate-spine.py` and `.github/workflows/spine-merge-queue.yml` must be absent or match the plugin templates exactly. If either existing file differs, show the difference and resolve it with your human partner before ratification; do not overwrite a custom gate.
- Before writing any ratification file, resolve the GitHub remote and its default branch with `git ls-remote --symref <remote> HEAD` and fetch that branch. Read the entry branch from `docs/agents/issue-tracker.md` on that fetched tip (the working tree's copy when the tip has none): the first row of its Promotion path table, or that default branch when the contract has no such section. When the entry branch differs, fetch it from the same remote and verify its tip against `git ls-remote <remote> refs/heads/<entry branch>`. Create an isolated ratification worktree and branch from the entry branch's fetched tip. Run the remaining steps there. If the remote, default branch, or entry branch cannot be established, stop without allocating a ratified baseline.
- Read `references/fundamentals.md`, "Spine merge gate" (at the plugin root, two directories up from this SKILL.md), and establish the selected repository's GitHub plan/deployment for step 7. Only GitHub Enterprise requires a merge queue; other plans use up-to-date required PR checks.

### 2. Introspect

Read, when present, and draft candidate statements tagged with their source in brackets:

| Source | Feeds |
|---|---|
| README (first sections, purpose, install, out of scope) | `P`, `C` |
| AGENTS.md | `W` pointers; any hard rules become `C` candidates |
| `docs/agents/issue-tracker.md` | `W-1` pointer; team, project, GitHub integration as `V` rows |
| `docs/agents/design-history.md` rows | retired features as `A` candidates when the code still exists |
| In-flight specs and plans (`docs/specs/`, `docs/plans/`, `docs/superpowers/`) | decisions as `C` or `A` candidates; recurring nouns as `V` candidates |
| Top-level directories and manifest files (`package.json`, `pyproject.toml`, `plugin.json`) | `A` candidates, one per major component, with its path |
| Linear project description and name (via the access ladder; skip when Linear is unreachable) | `P` candidates |

Every candidate is one to three sentences. Never invent a statement without a source; an unsourced idea is a question for the interview, not a draft line.

### 3. Interview

Walk the human through the draft one section at a time, in spine order: Purpose and success, Constraints and non-goals, Architecture, Vocabulary, Working agreements. For each section show the candidates, then ask them to confirm, edit, strike, or add. Assign IDs in the order confirmed (`P-1`, `P-2`, ...). A section with nothing confirmed gets `None ratified yet.` Working agreements always start with the two template pointers (`W-1` tracker contract, `W-2` AGENTS.md); add more only if the human names other rule files.

### 4. Write the spine files

1. Copy the plugin's `templates/spine.md` (at the plugin root, two directories up from this SKILL.md) to `docs/agents/spine.md`, substituting `{{PROJECT_NAME}}` (the repo name, or the human's name for it), `{{DATE}}` (today, `YYYY-MM-DD`), and `{{LINEAR_PROJECT_URL}}` (the project's `url` fetched via the access ladder using the tracker contract's project id: MCP `get_project`, or the GraphQL project recipe in the plugin's `references/graphql.md`, section "Spine"; `none` when Linear is unreachable, noted as `SYNC-TODO: fill Linear project URL in spine header`). Replace each section's `None ratified yet.` with the confirmed statements; drop the trailing HTML comment.
2. Copy `templates/spine-log.md` to `docs/agents/spine-log.md`, substituting `{{PROJECT_NAME}}` and `{{DATE}}`; drop the trailing HTML comment.
3. Render `templates/spine-block.agents.md` with `{{VERSION}}` `1.0.0` and the live `P` and `C` lines (`- <ID>. <text>`; `- None ratified yet.` when empty). Then:
   - AGENTS.md exists and contains `<!-- spine:begin` and `<!-- spine:end -->` (a block left by an earlier run): replace everything from the begin marker line through the end marker line with the rendered block. Touch nothing else.
   - AGENTS.md exists without markers: append one blank line and the block at the end.
   - AGENTS.md missing: create it containing only the block.
4. Copy the plugin's `templates/validate-spine.py` to `.github/scripts/validate-spine.py` and `templates/spine-merge-queue.yml` to `.github/workflows/spine-merge-queue.yml`, without rewriting their contents. These files are needed in the consuming repository; the plugin's copy cannot run in that repository's Actions job.

### 5. Wire the tracker contract

- If `docs/agents/issue-tracker.md` contains the `SPINE-SECTION` comment marker: replace the marker line with the full body of the plugin's `templates/spine-section.linear.md`.
- If it lacks the marker (contract predates the marker): insert the section body directly before the `## If this file is not enough` heading, with one blank line on each side.
- Never touch any other part of the file.
- `docs/agents/linear-graphql.md` is a generated copy of the plugin's `references/graphql.md` (its opening paragraph, "Which copy to read"), and a session without the plugin needs the `## Spine` recipes in it. Run `python3 <plugin>/scripts/contract_upgrade.py graphql-copy docs/agents/linear-graphql.md` (`<plugin>` is the plugin root, two directories up from this SKILL.md) and act on the word it prints: `missing` or `older`, write the plugin's file to that path whole; `current`, nothing; `unrecognised`, the file was edited, so leave the file as it is and tell your human partner that it may lack the Spine recipes and that `migrate-linear-tracking` offers the refresh. When the command cannot run, leave the file and say the same. Change the file whole or not at all.

### 6. Link both ways

The spine header already carries the Linear project URL. When Linear is reachable, offer to append this line to the Linear project description: `Project spine (<owner>/<name>): <link>`, where `<owner>/<name>` is the target's GitHub repository and `<link>` is `https://github.com/<owner>/<name>/blob/<entry branch>/docs/agents/spine.md`. One format serves every project, shared or not, so two repositories' lines can sit in one description. The back-link goes on the home project only, never on a folder project. The link points at the entry branch, not a commit, so it keeps resolving to the current spine after every amendment; take the branch name from the entry branch step 1 resolved. Read the description first. An old `Project spine: <link>` line whose link is this repository's counts as present and is not rewritten, and neither is a `Project spine (<owner>/<name>):` line for this repository: there is nothing to offer. An old line whose link is another repository's is left alone, and the new line is appended. Ask now and record the answer; step 7 makes the Linear write after the push. If the ratify commit lands on another branch, say so: the link resolves once it reaches the entry branch. If declined or unreachable, note `SYNC-TODO: add spine pointer to Linear project description` in your report.

### 7. Show, then commit and activate

Show your human partner every file this run wrote and let them edit. Commit the ratification and gate files on the isolated branch created in step 1. Open a bootstrap PR targeting the same remote and the entry branch, then wait for its merge. The first ratification may merge before the gate becomes required; this exception applies only to creation, never to later amendments. Stage exact paths:

```bash
git add docs/agents/spine.md docs/agents/spine-log.md AGENTS.md docs/agents/issue-tracker.md .github/scripts/validate-spine.py .github/workflows/spine-merge-queue.yml
git commit -m "chore: ratify project spine"
```

If step 5 wrote `docs/agents/linear-graphql.md`, add that path to the `git add` line as well. Run the block with `git -C <target root>`, and before committing check that every path this run wrote appears in `git -C <target root> diff --cached --name-only` (`references/target-repo.md`, "Check where writes land"); one that does not stops the commit and is reported. Push the branch and open the PR against the fetched entry branch. Once merged, have a repository administrator activate the applicable branch rules on the entry branch from "Spine merge gate": required PRs, blocked direct pushes, required `validate-spine`, and a required queue on GitHub Enterprise or strict up-to-date checks on other plans (honoring any existing required queue). Verify these settings before reporting serialization as active; until then report it as inactive and do not use the old direct-push amendment path. If the link was accepted in step 6, after the ratification reaches the entry branch, append the `Project spine (<owner>/<name>): <link>` line from step 6 to the home project's description (read the description first; an old line that counts as present means no write; send the whole new text).

## Common Mistakes

| Mistake | Instead |
|---|---|
| Drafting statements with no source | Turn the idea into an interview question |
| Overwriting an existing spine | Stop; `amend-spine` is the only writer after ratification |
| Continuing with a dirty AGENTS.md or tracker contract | Stop; the ratify commit would carry unrelated edits |
| Leaving `{{...}}` placeholders or the template comments in the written files | Substitute every placeholder; drop the trailing comments |
| Rewriting AGENTS.md | Append the block, or create the file with only the block |
| Deleting the `WAYFINDING-SECTION` marker while replacing `SPINE-SECTION` | Replace only the spine marker line |
| Writing status or "current work" into the spine | Never; `orient-spine` derives it from Linear |
