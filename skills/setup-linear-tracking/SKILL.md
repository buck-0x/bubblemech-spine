---
name: setup-linear-tracking
description: "Configure a repo using any skill framework to track work in Linear. Provisions the Linear team (labels, Needs Human state, optional release stages), then writes a Linear-flavored docs/agents/issue-tracker.md that tracker-aware skills such as to-spec, to-tickets, triage, and wayfinder follow. Run once per repo, when your human partner asks to set up Linear tracking."
---

# Setup Linear Tracking

Configure this repo for Linear tracking with any planning or coding framework. Run only when your human partner asks. Write `docs/agents/issue-tracker.md` (the tracker contract), `docs/agents/linear-graphql.md` (API recipes), and the reviewed tracking pointer in `AGENTS.md`, independent of whether a spine is wanted. For an existing Linear contract, use `migrate-linear-tracking` to preserve repository customizations rather than replacing it through setup.

**Announce at start:** "Using the setup-linear-tracking skill to configure Linear tracking for this repo."

## Process

### 1. Verify Linear access

Read the existing tracker contract and `AGENTS.md` before proceeding. If the contract already names Linear, route to `migrate-linear-tracking`. If it names another tracker, confirm the switch before provisioning. Preserve unrelated working-tree changes and stage only this run's approved edits.

Follow the ladder: Linear MCP tools if present; otherwise GraphQL via curl with `LINEAR_API_KEY` (recipes: `references/graphql.md` at the plugin root, two directories up from this SKILL.md). If neither works, stop and tell your human partner what is missing; do not write any files.

### 1a. Read the repository property

Before step 2 lists anything, read the optional repository property: run the reads in `references/settings-validation.md`, section "Repository property" (plugin root), for `linear-team` (or the property name your human partner gives for this organization), and for `linear-project` when the organization's schema defines it. A value is a default, never an answer: step 2 proposes the project a `linear-project` value names (by name or id) before searching, proposes the `linear-team` value's team (by key, name, or id) when a project must be created, and defaults to that team when a project has several. Any other outcome (no GitHub `origin`, no `gh`, `gh` signed out, a personal-account owner, a fork, no schema, no value, an ambiguous value) means no default: say so in one line and continue exactly as without it. The property never stops setup.

When step 2's project or team disagrees with a value, tell your human partner before anything is written, and before step 2 creates a project on a team other than the property's: what the property says, what Linear says, and that the contract records Linear's values. The project's team in Linear wins; the property is a default and a cross-check, not an authority. Correcting it is a job for an organization administrator, or a repository administrator where the property allows it (README, "Repository property"); never run those calls yourself. Record the property names for step 6: `linear-team` (or the name given) for the team unless your human partner declines (`none`), and `linear-project` for the project only when the organization's schema defines it or a value was observed (a non-member cannot read the schema), otherwise `none`.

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
2. Create the `scope:release` label if missing, or record an existing team label as the override when your human partner prefers it.
3. Read, without changing, the team's pull request automations and auto-close settings (`references/settings-validation.md`, "Auto-close" and "PR automations"; MCP tools may not expose them, in which case ask your human partner to read them). Report as a concrete settings list anything that conflicts: parent, sub-issue, or inactivity auto-close on; any automation event landing in a mapped stage status. The human changes team settings; this skill never does.
4. Ask for the release owner and production authorization values, or record `none`.

### 5b. Offer extra work projects

List the team's other live projects ("Projects on the team" in `references/graphql.md`; skip archived ones and the project from step 2) and ask your human partner whether this repo regularly takes work from any of them, for example program-level issues such as a CI matrix tracked in an SDK project. Default none. Record each pick's name and id for step 6. The list provisions nothing and is not a gate: nothing is created in those projects, and a session may still work an issue from an undeclared project of the team; it only tells orientation and the audit to expect them.

### 6. Write the config files

1. Copy this plugin's `templates/issue-tracker.linear.md` to `docs/agents/issue-tracker.md` in the repo, substituting every placeholder; none may remain:
   - `{{TEAM_KEY}}`, `{{TEAM_ID}}`: the team derived in step 2
   - `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`: the project confirmed in step 2
   - `{{EXTRA_PROJECTS}}`: step 5b's picks as `` `<name>` (id `<id>`) `` entries separated by commas, or `none`
   - `{{GITHUB_INTEGRATION}}`: step 4's `true` or `false`
   - `{{TEAM_PROPERTY}}`, `{{PROJECT_PROPERTY}}`: the property names recorded in step 1a, or `none`
   - `{{RELEASE_TRACKING}}`: `on` or `off` (step 5a)

   When release tracking is on, rewrite the Stage mapping table's status column with the approved names, and the label, owner, and authorization lines with step 5a's answers; when off, leave the table's `none` rows as they are. If triage-label overrides were chosen in step 3, list them in the Triage labels section. If step 5 was yes, replace the `WAYFINDING-SECTION` comment marker with the full body of this plugin's `templates/wayfinding-section.linear.md`; if no, leave the marker in place (a later opt-in or the migration skill's retrofit lane uses it).
2. Copy this plugin's `references/graphql.md` to `docs/agents/linear-graphql.md` unchanged.
3. Propose and apply the tracking block using `references/install-tracking-pointer.md` at the plugin root. Preserve unrelated instructions and the spine excerpt.
4. Show your human partner all changed files, let them edit, then commit only this run's changes:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md
git add AGENTS.md # only when the approved pointer changed; stage its hunk if other edits exist
git commit -m "chore: configure Linear as the issue tracker"
```

If the pointer was declined, omit its staging command and report the pending pointer per the reference.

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
| Running the README's administrator `gh api` calls | The plugin never writes to GitHub; tell your human partner what an administrator would change |
| Skipping the linear-graphql.md copy | Sessions without MCP need it; always copy it |
| Deleting the WAYFINDING-SECTION marker when wayfinder is declined | Leave the marker; later opt-in and retrofit depend on it |
| Provisioning wayfinder labels at setup | The binding creates them on demand; provision nothing |
| Treating an extra work project as a place to create issues | Extras are a scope hint; everything is created in the home project |
| Deleting the SPINE-SECTION marker when the spine is declined | Leave the marker; `setup-spine` depends on it |
| Mapping a release stage to a completed-category state | Only non-completed categories; Done is the ladder's end |
| Changing team automation or auto-close from this skill | Report the exact settings for a human to change |
