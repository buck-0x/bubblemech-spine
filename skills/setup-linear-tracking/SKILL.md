---
name: setup-linear-tracking
description: "Configure a repo using any skill framework to track work in Linear. Provisions the Linear team (labels, Needs Human state, optional release stages), then writes a Linear-flavored docs/agents/issue-tracker.md that tracker-aware skills such as to-spec, to-tickets, triage, and wayfinder follow. Run once per repo, when your human partner asks to set up Linear tracking."
---

# Setup Linear Tracking

Configure this repo for Linear tracking with any planning or coding framework. Run only when your human partner asks. Write `docs/agents/issue-tracker.md` (the tracker contract), `docs/agents/linear-graphql.md` (API recipes), and the reviewed tracking pointer in `AGENTS.md`, independent of whether a spine is wanted, plus a `linear-project.md` for each folder project your human partner names. When the status Action is accepted, also install `.github/scripts/status_action.py` and `.github/workflows/status-action.yml`. When coordination is accepted, also install the lease script. For an existing Linear contract, use `migrate-linear-tracking` to preserve repository customizations rather than replacing it through setup.

**Announce at start:** "Using the setup-linear-tracking skill to configure Linear tracking for this repo."

## Process

### 1. Verify Linear access

Resolve the target per the plugin's `references/target-repo.md`, "Each skill's opening step" (at the plugin root, two directories up from this SKILL.md): the repository your human partner names, else the repository whose contract or lifecycle step started this run, else the session's repository. Setup names the target root and its remote to your human partner and gets a yes before it provisions anything, so a home repository is never configured by accident; a no writes nothing and asks which repository was meant. Run every path and command in this skill against that target root in the forms that reference names under "Run against the target" (`git -C <target root>`, absolute paths, `gh -R <owner>/<name>`, and `gh api` with the repository in its path), not after a `cd`.

Read the existing tracker contract and `AGENTS.md` before proceeding. If the contract already names Linear, route to `migrate-linear-tracking`. If it names another tracker, confirm the switch before provisioning. Preserve unrelated working-tree changes and stage only this run's approved edits.

Follow the ladder: Linear MCP tools if present; otherwise GraphQL via curl with the API key variable (recipes: `references/graphql.md` at the plugin root, two directories up from this SKILL.md). The variable is `LINEAR_API_KEY` unless your human partner names another for this workspace's personal key; accept a name whenever one is offered, ask for one only when this rung is needed and `LINEAR_API_KEY` is unset, and otherwise use the default without a question. Ask for the variable's name, never the key. Use a name only when it is a plain environment variable name (`^[A-Za-z_][A-Za-z0-9_]*$`), and record it for step 6. If neither works, stop and tell your human partner what is missing; do not write any files.

### 1a. Read the repository property

Before step 2 lists anything, read the optional repository property: run the reads in `references/settings-validation.md`, section "Repository property" (plugin root), for `linear-team` (or the property name your human partner gives for this organization), and for `linear-project` when the organization's schema defines it. A value is a default, never an answer: step 2 proposes the project a `linear-project` value names (by name or id) before searching, proposes the `linear-team` value's team (by key, name, or id) when a project must be created, and defaults to that team when a project has several. Any other outcome (no GitHub `origin`, no `gh`, `gh` signed out, a personal-account owner, a fork, no schema, no value, an ambiguous value) means no default: say so in one line and continue exactly as without it. The property never stops setup.

When step 2's project or team disagrees with a value, tell your human partner before anything is written, and before step 2 creates a project on a team other than the property's: what the property says, what Linear says, and that the contract records Linear's values. The project's team in Linear wins; the property is a default and a cross-check, not an authority. Correcting it is a job for an organization administrator, or a repository administrator where the property allows it (`docs/guide.md`, "Repository property"); never run those calls yourself. Record the property names for step 6: `linear-team` (or the name given) for the team unless your human partner declines (`none`), and `linear-project` for the project only when the organization's schema defines it or a value was observed (a non-member cannot read the schema), otherwise `none`.

### 2. Confirm team and project

The project is the key; the team follows from it. Find the live project for this repo first: search the workspace for projects whose name contains the repo name (MCP project search, or "Projects named after the repo" in `references/graphql.md`; skip any whose `archivedAt` is set) and confirm one with your human partner, showing each match's teams; with several matches, they pick. Names often differ from the repo's, so with no match, or when they reject the matches, ask whether the project exists under another name: they may name it or give its id (resolve it with "A project's teams" in `references/graphql.md`), or pick from a team's projects ("Projects on the team"). Only when it does not exist, offer to create one named after the repo (MCP `save_project`, or the `projectCreate` recipe in `references/graphql.md`); creating it needs a team, so list teams and confirm the one it is created on. A project is required: if your human partner declines both finding and creating one, stop and write no files; tracking does not activate until a project exists. A project created in this step and then orphaned by a later stop is left in place and named in your report.

Derive the team from the project's teams (MCP project read, or "A project's teams" in `references/graphql.md`): a project on one team gives this repo's team; for a project on several teams, ask which one this repo works in. Never record a team that is not derived from the confirmed project. Capture the team key, team id, project name, and project id.

### 3. Provision labels and the Needs Human state

Look up the team's existing labels and workflow states first; create only what is missing:

- Labels: `agent`, `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. If the team already uses different strings for the triage roles, ask your human partner whether to use the existing labels as overrides instead of creating duplicates.
- Workflow state: `Needs Human` (Started category) if the team lacks it.

### 4. Confirm GitHub integration

Ask your human partner whether the Linear GitHub integration is installed for this repo (you cannot cheaply discover this). Record the answer as `true` or `false`. Independently read existing repository review instructions and `.github/workflows/`; preserve or link any review policy in the template's PR review section when writing the contract. Automated review does not depend on Linear's GitHub integration. Keep discoverable workflow details in their source files; clarify only policy that cannot be established from the repository.

### 5. Offer the wayfinder binding

Ask your human partner whether this repo uses `/wayfinder` (or plans to). Record yes or no; this decides step 6's marker handling. Wayfinder labels (`wayfinder:map`, `wayfinder:<type>`) are created on demand by the binding itself, so provision nothing here.

### 5a. Offer release tracking

Ask your human partner whether this repo should distinguish accepted release from merged implementation (read `references/fundamentals.md`, "Completion scope"). Default no: record `off` and provision nothing. On yes:

1. List the team's workflow states with their categories. For each stage (Ready for Dev, Dev Acceptance, Ready for Production, Production Acceptance) propose one of: reuse an existing `unstarted` or `started` state whose meaning fits (ask; an existing `Ready`, `In QA`, `Staging`, or `Deployed` is a candidate, never a certainty; never a backlog or triage state, and never Todo, In Progress, In Review, Needs Human, or any other state already mapped to a role, because orientation and the PR automation checks rely on those), create the suggested name (Ready for Dev in `unstarted`, the others in `started`), or `none` when the repo has no such stage. Mapped stages keep their order; Done is the team's completed state. Create only approved states.
2. Create the `scope:release` label if missing, or record an existing team label as the override when your human partner prefers it: in backticks on the contract's `Scope label` line, as ``(override: `<label>`;``, the form the status Action reads.
3. Read, without changing, the team's pull request automations and auto-close settings (`references/settings-validation.md`, "Auto-close" and "PR automations"; MCP tools may not expose them, in which case ask your human partner to read them). Report as a concrete settings list anything that conflicts: parent, sub-issue, or inactivity auto-close on; any automation event landing in a mapped stage status. The human changes team settings; this skill never does.
4. Ask for the release owner and production authorization values, or record `none`.

### 5b. Offer extra work projects

List the team's other live projects ("Projects on the team" in `references/graphql.md`; skip archived ones and the project from step 2) and ask your human partner whether this repo regularly takes work from any of them, for example program-level issues such as a CI matrix tracked in an SDK project. Default none. Record each pick's name and id for step 6. The list provisions nothing and is not a gate: nothing is created in those projects, and a session may still work an issue from an undeclared project of the team; it only tells orientation and the audit to expect them.

### 5c. Configure the promotion path

Read `references/fundamentals.md`, "Completion scope", and the template's "Promotion path" section first. Resolve the repository's default branch from the remote with `git ls-remote --symref <remote> HEAD`; it is never assumed to be `main`.

Ask your human partner whether merged changes pass through more than one branch, or count as done only when released.

- **No:** write the one-row section for the default branch with the `linear` driver. Its status cell is the team's completed state: `Done`, or the name the team renamed Done to (the override recorded in step 3 or read from the team's states), never a guess. Propose installing the status Action (step 5d and step 6), defaulting to yes.
- **Yes:** read the team's workflow states and branch rules without changing them. Propose a path from branch-specific merge rules that land in non-completed states. Map each step to a status: reuse an existing `started` state with confirmation, or create a missing one in `started` only with approval; the last row's status is a completed state, and every earlier row's status is distinct from the others, from Todo, In Progress, In Review, Needs Human, and from every mapped release stage. Ask for the release record source (tags, GitHub Releases, or a deploy workflow) and, for tags or releases, the workflow that creates them by its display `name:`, because a tag created with another workflow's `GITHUB_TOKEN` starts no run and the Action follows that workflow instead. Default the driver to `action`. List the team's other `started` states and ask which mean merged in another repository; record them on the "Also merged on this team" line, or `none`. A multi-row path requires the Action, so setup installs it together with the path or writes neither: if your human partner declines the Action, stop this branch, write no path section, and say that a one-row path is the alternative.

Record the Role statuses the contract will carry: the canonical Todo, In Progress, In Review, and Needs Human names, with any override chosen in step 3 or found in the team's states.

### 5d. Walk through the Action's access

This skill never creates the OAuth app, never stores the secret, and never changes team or repository settings. It walks your human partner through each and reports what is missing, because installing the Action creates nothing in Linear. Do this step only when the Action is accepted; when it is declined, skip it and say so in the report. Skip the parts that already exist.

1. **OAuth app.** Linear workspace settings, API, OAuth applications: a new app with client credentials enabled and the scope set exactly `read,issues:create`. The app serves nothing else, because a request with different scopes revokes every token the app holds. Linear's form requires a redirect URL even for client credentials; `https://localhost/callback` will do, since only the install below uses it. Then a workspace admin installs the app once, because minting client-credentials tokens never installs it and an app that is not installed cannot read a private team: open `https://linear.app/oauth/authorize?client_id=<CLIENT_ID>&redirect_uri=<REDIRECT_URL>&response_type=code&scope=read,issues:create&actor=app` signed in to Linear, select the configured team if the consent screen offers a choice, and approve (the redirect may fail to load; its code is not used). The app's page then lists an installation. Each run confirms the token can read that team and fails otherwise.
2. **Secret store.** The client ID and secret go in `LINEAR_CLIENT_ID` and `LINEAR_CLIENT_SECRET`, in the most restricted store the repository's plan offers: an environment secret whose deployment policy allows only the path branches, the default branch, and release tags; otherwise an organization secret shared to selected repositories; otherwise a repository secret. Record the choice as the contract's `Secret store` line (`environment <name>`, `organization`, or `repository`). Anyone with write access to the repository can read the secret through a workflow, so its reach is the team access granted to the app.
3. **Shared apps and the token cap.** An app holds at most 1,000 active tokens, each valid for 30 days. The Action revokes its token at the end of every run (Linear honors it, confirmed live on 2026-11-17), so only a run killed before that step, such as a canceled or timed-out job, leaves a token counting against the cap. Ask how many repositories already share this app and count this one; propose another app when many repositories share it or canceled runs are routine.
4. **CODEOWNERS.** The workflow can read the secret, so ask who owns changes to `.github/workflows/status-action.yml` and `.github/scripts/status_action.py` (a user or team). Propose CODEOWNERS lines for both files, appended to the existing `.github/CODEOWNERS` or creating it, and show them for review. CODEOWNERS gates these files only when branch protection requires code-owner review; setup does not change that, so report it as a pending human step.
5. **Conflicting team settings.** Read, without changing, the team's pull request automations. Under the `action` driver the effective merge rule for every path branch, and on a multi-row path the default rule for targets outside the path, must be no action. Under `linear`, each path branch's merge rule must land in its status. Under either driver, no draft, open, review, or mergeable rule on a path branch may land in a path status. Report any conflict as a concrete settings list for a human to change, naming its effect on the other repositories on the team: under `action` their merges into a path branch stop moving issues, and under `linear` they land in this path's statuses. Every other repository on the team that merges into a branch whose rule reads no action needs the `action` driver as well. Separate Linear teams per repository avoid the question.

### 5e. Offer folder projects

Read `references/folder-projects.md` at the plugin root first, sections "The folder file" and "Rendering the file". Ask your human partner whether other repositories also create in the home project from step 2; record `yes` or `no` for step 6.

Then ask whether any folder of this repository belongs to a different project of the same team, as the place that folder's new work is created. Default none: write no folder file. Setup never infers a folder project from the tree, a folder's name, or the team's project list; only your human partner's answer adds one. For each folder named, follow "Rendering the file": confirm the folder; confirm the project among the team's live projects ("Projects on the team" in `references/graphql.md`), or create it on the team from step 2 with approval (the `projectCreate` recipe); ask whether other repositories also create in it, which sets the file's `Shared with other repositories` line; and record the folder, the project's name and id from Linear's reply, and the answer for step 6. A project that is only worked, with nothing created there by this repository, belongs on step 5b's extras line and needs no file; a project is one or the other. A folder whose project is the home project needs no file either.

### 5f. Offer coordination

Read `references/coordination.md` at the plugin root first. Ask your human partner whether several agent sessions work this repository at once. Default no: leave the marker, install nothing, ask nothing more. On yes, ask the following in order, one question at a time, and record each answer for step 6:

1. **Standing authority.** Propose these three grants, each a separate yes or no, and assume none:
   - merge your own PR into the entry branch once required checks and review pass;
   - send this repository's source to the automated reviewer the contract's PR review section names, and act on its findings (skip this one when step 4 found no such reviewer);
   - continue through the tickets of an approved parent in dependency order without asking between tickets.

   Then ask for any other grant, in your human partner's words. A grant for an action under the reference's "What always stops for a person" must name the exact action and target; ask for whichever is missing, and leave the grant out if it stays missing. Record each accepted grant with who answered and today's date (`YYYY-MM-DD`).
2. **Always ask.** What must always be asked first in this repository, beyond that fixed list. Default `none`.
3. **Shared resources.** Which shared resources exist: things every worktree shares and only one session may use at a time. You may point at candidates you see (a migrations directory, a deploy workflow); add only what your human partner confirms. Each one is a row that fills all six cells of the reference's "The section's lines": name, what it guards, take before, hold until, TTL (default `30m`), and maximum (no default; ask). Refuse a row with an empty cell, a maximum over 24 hours, a TTL over its maximum, a TTL or maximum that is not a whole number above zero followed by `m` or `h`, or a name that is not lowercase letters, digits, and hyphens or is longer than 191 characters; `coordinator` is reserved. Say which cell is wrong and ask again; never correct it yourself. No resources means no row.
4. **Local resources.** What collides locally between worktrees, such as a port, a database name, or a compose project name. Suggest a rule that derives every value from the issue number, so that no table has to be kept: for `ENG-142`, a port as a base plus the number's last three digits, and a database and a compose project named with the lowercased identifier. Record the rule in your human partner's words. Default `none`.
5. **Worker ceiling.** `Max workers`, how many workers a coordinator may have running: a whole number above zero, default 4.
6. **Lease script path.** Where to install the lease script, default `scripts/agent-lease.sh`. The path is relative to the target root and stays inside it; refuse any other.

Setup changes no CI and no repository setting for this.

### 6. Write the config files

1. Copy this plugin's `templates/issue-tracker.linear.md` to `docs/agents/issue-tracker.md` in the repo, substituting every placeholder; none may remain:
   - `{{TEAM_KEY}}`, `{{TEAM_ID}}`: the team derived in step 2
   - `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`: the project confirmed in step 2
   - `{{PROJECT_SHARED}}`: step 5e's answer for the home project: `yes` when your human partner says other repositories also create in the home project, otherwise `no`
   - `{{EXTRA_PROJECTS}}`: step 5b's picks as `` `<name>` (id `<id>`) `` entries separated by commas, or `none`
   - `{{GITHUB_INTEGRATION}}`: step 4's `true` or `false`
   - `{{TEAM_PROPERTY}}`, `{{PROJECT_PROPERTY}}`: the property names recorded in step 1a, or `none`
   - `{{API_KEY_VARIABLE}}`: the variable name recorded in step 1, or `LINEAR_API_KEY`
   - `{{RELEASE_TRACKING}}`: `on` or `off` (step 5a)
   - `{{DEFAULT_BRANCH}}`: the remote default resolved with `git ls-remote --symref <remote> HEAD`, never assumed to be `main`

   Complete the "Promotion path" section from step 5c. A one-row path keeps the default table, with the status cell set to the completed state the team uses (the override when the team renamed Done). A multi-row path replaces the table with the approved rows and adds a Release record line when there is a release row, the driver, and the "Also merged on this team" line. Whenever the Action is installed, write the `Secret store` line from step 5d (`environment <name>`, `organization`, or `repository`), on a one-row path as well, because the rendered workflow reads an environment secret only when that line names the environment.

   When release tracking is on, rewrite the Stage mapping table's status column with the approved names, and the label, owner, and authorization lines with step 5a's answers; when off, leave the table's `none` rows as they are. If triage-label overrides were chosen in step 3, list them in the "Triage labels" section and write the same names to the `Role statuses` line, so the Action and the list agree; both change together, or neither. If step 5 was yes, replace the `WAYFINDING-SECTION` comment marker with the full body of this plugin's `templates/wayfinding-section.linear.md`; if no, leave the marker in place (a later opt-in or the migration skill's retrofit lane uses it).

   If step 5f was yes, install the lease script first (item 5). Only when its check passes, replace the whole `COORDINATION-SECTION` comment marker with the full body of this plugin's `templates/coordination-section.linear.md`, substituting every placeholder; if step 5f was no, or the script was not installed, leave the marker in place (a later opt-in through the migration skill uses it):
   - `{{MAX_WORKERS}}`: the worker ceiling
   - `{{LEASE_SCRIPT}}`: the lease script's path, relative to the target root
   - `{{LOCAL_RESOURCES}}`: the rule, or `none`
   - `{{ALWAYS_ASK}}`: the additions, or `none`
   - `{{STANDING_AUTHORITY}}`: one `- <grant> (<who>, <YYYY-MM-DD>)` line per grant, or `None granted.`
   - `{{SHARED_RESOURCES}}`: one table row per confirmed resource, its name in backticks; with none, remove the placeholder's line and leave the table's header

   For each folder project from step 5e, copy this plugin's `templates/folder-project.md` to `<folder>/linear-project.md` in the repo and render it as `references/folder-projects.md`, "Rendering the file", describes; no placeholder may remain. Each folder file is staged with the contract and lands with it (items 6 and 7).
2. Copy this plugin's `references/graphql.md` to `docs/agents/linear-graphql.md` unchanged. Copy `templates/validate-spec-freeze.py` to `.github/scripts/validate-spec-freeze.py` and `templates/spec-freeze.yml` to `.github/workflows/spec-freeze.yml`, also unchanged: the spec freeze check, which fails a pull request that edits a spec's frozen region (the contract's "Recording deviations"). If either file already exists and differs from the template, show the difference and leave it unless your human partner approves replacing it. The check is advisory until an administrator requires the `validate-spec-freeze` job on the entry branch; report that as a pending human step. Pushing a workflow file needs a credential with GitHub's `workflow` scope: if the push is refused for that reason, do not drop the file; tell your human partner to run `gh auth refresh -s workflow` or to push the commit themselves.
3. Propose and apply the tracking block using `references/install-tracking-pointer.md` at the plugin root. Preserve unrelated instructions and the spine excerpt.
4. Install the status Action when your human partner accepted it (a multi-row path installs it together with the path, or neither is written). Write the contract first, then copy the script and render the workflow to a temporary file, and move it into place only when rendering succeeds:

```bash
mkdir -p .github/scripts .github/workflows
cp <plugin>/templates/status_action.py .github/scripts/status_action.py
python3 .github/scripts/status_action.py --render-workflow <plugin>/templates/status-action.yml --contract docs/agents/issue-tracker.md --default-branch <default branch> > <scratch dir>/status-action.yml && mv <scratch dir>/status-action.yml .github/workflows/status-action.yml
```

   - The script prints its error to stdout and exits 1 on failure. If the command fails, stop, write no workflow, remove the copied `.github/scripts/status_action.py`, stage nothing from the Action, and report the one-line error and that the script was removed; fix the contract and render again rather than editing the workflow by hand.
   - The rendered workflow carries the branch and tag filters and the environment from the contract.
   - The workflow must also reach the default branch, because GitHub runs schedules and `workflow_run` only from there.
   - Add the CODEOWNERS lines from step 5d to the changes shown for review.
   - Installing creates nothing in Linear; report the OAuth app, its install, and secret steps from step 5d that remain, and suggest a first manual run with the dry-run input and a wider lookback.
5. Install the lease script when step 5f was yes, before item 1 writes the section; the section and the script are installed together or not at all. If a file already exists at the recorded path, run the `hash-object` check below on it first: when it passes, skip only the `cp`; when it does not, show the difference and replace the file only if your human partner approves, keeping the old file in a scratch directory until the check passes, otherwise ask for another path. When your human partner does not approve and gives no other path, the script is not installed: leave their file as it is and the `COORDINATION-SECTION` marker in place, stage nothing for coordination, and report that coordination was not configured.

```bash
mkdir -p "<target root>/<folder of the lease script path>"
# cp only when the path is free, or your human partner agreed to replace the file there
cp "<plugin>/templates/agent-lease.sh" "<target root>/<lease script path>"
chmod +x "<target root>/<lease script path>"
git -C "<target root>" hash-object "<lease script path>"
```

   - The check passes when the last command prints the id that `references/coordination.md`, "The lease script", records. The script is copied byte for byte; never edit it in the target.
   - If a command fails or the id differs, remove the copy this run made, put back any file it replaced, leave the `COORDINATION-SECTION` marker in place, stage nothing from this item, and report what failed and that coordination was not configured. The rest of setup continues.
6. Show your human partner all changed files, let them edit, then commit only this run's changes. Run the block with `git -C <target root>`, and before committing check that every path this run wrote appears in `git -C <target root> diff --cached --name-only` (`references/target-repo.md`, "Check where writes land"); one that does not stops the commit and is reported.

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md
git add <folder>/linear-project.md # each folder file from step 5e, with the contract
git add .github/scripts/validate-spec-freeze.py .github/workflows/spec-freeze.yml # only the files this run wrote
git add .github/scripts/status_action.py .github/workflows/status-action.yml # only when the Action was accepted and rendering succeeded
git add .github/CODEOWNERS # only when CODEOWNERS lines were added
git add <lease script path> # only when item 5 installed the script (its check passed)
git add AGENTS.md # only when the approved pointer changed; stage its hunk if other edits exist
git commit -m "chore: configure Linear as the issue tracker"
```

If the pointer was declined, omit its staging command and report the pending pointer per the reference.

7. Land the commit on the entry branch first, the first row of the "Promotion path" section, through that branch's normal route. On a multi-row path whose entry branch is not the default branch, then land the contract on the default branch through a contract-only PR (the contract, the workflow file, any folder file, and the lease script when the contract has the Coordination section, nothing else) before the first promotion; a hotfix work tree cut from the default branch would otherwise lack a folder file until the first promotion. Until the default branch's contract carries the section, a promotion into it is validated as an entry PR by the spine gate, which fails closed; the reverse order would let PRs into the entry branch skip the gate until it carried the section. On a one-row path the entry branch is the default branch and one landing covers both.

### 7. Offer the project spine

Ask your human partner whether this repo should have a project spine (`docs/agents/spine.md`: ID-stable statements of purpose, constraints, architecture, and vocabulary that `orient-spine` reads at session start). If yes, run the sibling `setup-spine` skill (one directory up) now; it replaces the `SPINE-SECTION` marker written in step 6. If no, leave the marker in place; a later `setup-spine` run uses it.

## Composing with setup-matt-pocock-skills

Either order works:

- Run after it: this skill's `docs/agents/issue-tracker.md` replaces the tracker choice made in its Section A.
- Run before it: `setup-matt-pocock-skills` discovers the existing `docs/agents/issue-tracker.md` during exploration. Its issue-tracker question still recommends GitHub when the remote is on GitHub; answer that the existing Linear contract stays, so the file is kept. Keep the label strings it writes to `docs/agents/triage-labels.md` identical to this contract's Triage labels section.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Writing config files before verifying Linear access | Verify access first; stop if unavailable |
| Asking for the team before the project | Find the project; derive the team from its teams |
| Creating duplicate triage labels when the team has its own | Ask about overrides; reuse existing labels |
| Guessing whether the GitHub integration is installed | Ask your human partner; record the answer |
| Recording the repository property's team over the project's | Linear wins; tell your human partner about the disagreement first |
| Stopping because `gh` or the property is missing | Note it in one line and continue without a default |
| Running the administrator `gh api` calls in `docs/guide.md` | The plugin never writes to GitHub; tell your human partner what an administrator would change |
| Skipping the linear-graphql.md copy | Sessions without the plugin need it; always copy it |
| Deleting the WAYFINDING-SECTION marker when wayfinder is declined | Leave the marker; later opt-in and retrofit depend on it |
| Provisioning wayfinder labels at setup | The binding creates them on demand; provision nothing |
| Treating an extra work project as a place to create issues | `Also works issues from` is for working; a folder file is for creating. New work goes to the home project unless a folder file names that folder's project |
| Deleting the SPINE-SECTION marker when the spine is declined | Leave the marker; `setup-spine` depends on it |
| Deleting the COORDINATION-SECTION marker when coordination is declined | Leave the marker; a later opt-in and migration depend on it |
| Writing a grant nobody answered | The authority list holds only your human partner's answers, each with who and when |
| Mapping a release stage to a completed-category state | Only non-completed categories; Done is the ladder's end |
| Changing team automation or auto-close from this skill | Report the exact settings for a human to change |
| Assuming the default branch is `main` | Resolve it with `git ls-remote --symref <remote> HEAD` |
| Installing a multi-row path without the Action, or the Action without its path | Install both together or write neither |
| Creating the OAuth app, storing the secret, or changing team settings from this skill | Walk a human through each and report the conflicts with their effect on other repositories |
| Landing the contract on the default branch before the entry branch | Entry branch first, then a contract-only PR to the default branch before the first promotion |
