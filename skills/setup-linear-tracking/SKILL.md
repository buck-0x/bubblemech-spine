---
name: setup-linear-tracking
description: "Configure a repo that uses mattpocock-skills to track work in Linear. Provisions the Linear team (labels, Needs Human state), then writes a Linear-flavored docs/agents/issue-tracker.md that to-tickets, triage, to-spec, and qa follow. Run once per repo, when your human partner asks to set up Linear tracking."
disable-model-invocation: true
---

# Setup Linear Tracking

Configure this repo so mattpocock-skills track work in Linear. Run only when your human partner asks. The result is two committed files: `docs/agents/issue-tracker.md` (the tracker contract) and `docs/agents/linear-graphql.md` (API recipes for sessions without Linear MCP tools).

**Announce at start:** "Using the setup-linear-tracking skill to configure Linear tracking for this repo."

## Process

### 1. Verify Linear access

Follow the ladder: Linear MCP tools if present; otherwise GraphQL via curl with `LINEAR_API_KEY` (recipes: `references/graphql.md` at the plugin root, two directories up from this SKILL.md). If neither works, stop and tell your human partner what is missing; do not write any files.

### 2. Confirm team and project

List teams; confirm the team with your human partner. List that team's projects; find the live project for this repo (skip any whose `archivedAt` is set), or offer to create one named after the repo (MCP `save_project`, or the `projectCreate` recipe in `references/graphql.md`). A project is required: if your human partner declines both finding and creating one, stop and write no files; tracking does not activate until a project exists. A project created in this step and then orphaned by a later stop is left in place and named in your report. Capture the team key, team id, project name, and project id.

### 3. Provision labels and the Needs Human state

Look up the team's existing labels and workflow states first; create only what is missing:

- Labels: `agent`, `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. If the team already uses different strings for the triage roles, ask your human partner whether to use the existing labels as overrides instead of creating duplicates.
- Workflow state: `Needs Human` (Started category) if the team lacks it.

### 4. Confirm GitHub integration

Ask your human partner whether the Linear GitHub integration is installed for this repo (you cannot cheaply discover this). Record the answer as `true` or `false`.

### 5. Offer the wayfinder binding

Ask your human partner whether this repo uses `/wayfinder` (or plans to). Record yes or no; this decides step 6's marker handling. Wayfinder labels (`wayfinder:map`, `wayfinder:<type>`) are created on demand by the binding itself, so provision nothing here.

### 6. Write the config files

1. Copy this plugin's `templates/issue-tracker.linear.md` to `docs/agents/issue-tracker.md` in the repo, substituting all five placeholders: `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}`. If triage-label overrides were chosen in step 3, list them in the Triage labels section. If step 5 was yes, replace the `WAYFINDING-SECTION` comment marker with the full body of this plugin's `templates/wayfinding-section.linear.md`; if no, leave the marker in place (a later opt-in or the migration skill's retrofit lane uses it).
2. Copy this plugin's `references/graphql.md` to `docs/agents/linear-graphql.md` unchanged.
3. Show your human partner both files, let them edit, then commit:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md
git commit -m "chore: configure Linear as the issue tracker"
```

### 7. Offer the project spine

Ask your human partner whether this repo should have a project spine (`docs/agents/spine.md`: ID-stable statements of purpose, constraints, architecture, and vocabulary that `orient-spine` reads at session start). If yes, run the sibling `setup-spine` skill (one directory up) now; it replaces the `SPINE-SECTION` marker written in step 6. If no, leave the marker in place; a later `setup-spine` run uses it.

## Composing with setup-matt-pocock-skills

Either order works:

- Run after it: this skill's `docs/agents/issue-tracker.md` replaces the tracker choice made in its Section A.
- Run before it: `setup-matt-pocock-skills` discovers the existing `docs/agents/issue-tracker.md` during exploration and keeps it.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Writing config files before verifying Linear access | Verify access first; stop if unavailable |
| Creating duplicate triage labels when the team has its own | Ask about overrides; reuse existing labels |
| Guessing whether the GitHub integration is installed | Ask your human partner; record the answer |
| Skipping the linear-graphql.md copy | Sessions without MCP need it; always copy it |
| Deleting the WAYFINDING-SECTION marker when wayfinder is declined | Leave the marker; later opt-in and retrofit depend on it |
| Provisioning wayfinder labels at setup | The binding creates them on demand; provision nothing |
| Deleting the SPINE-SECTION marker when the spine is declined | Leave the marker; `setup-spine` depends on it |
