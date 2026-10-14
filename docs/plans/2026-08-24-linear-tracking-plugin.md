# linear-tracking Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `linear-tracking` overlay plugin: a framework-agnostic fundamentals reference plus a template-driven adapter that teaches mattpocock-skills to track work in Linear.

**Architecture:** A Claude plugin containing only prompt material: two reference documents (framework-agnostic fundamentals, GraphQL access recipes), one repo-config template (a Linear-flavored `docs/agents/issue-tracker.md` that mattpocock-skills' tracker-aware skills read natively), and one setup skill that provisions Linear (labels, Needs Human state) and instantiates the template into a target repo. No neutral-core skill is built; its shape is specified in the fundamentals doc as the escalation path.

**Tech Stack:** Markdown skill/reference files, one JSON plugin manifest (`.claude-plugin/plugin.json`), Linear GraphQL API (curl) as the MCP fallback. No dependencies, no build step.

**Spec:** `docs/specs/2026-08-24-linear-tracking-plugin-design.md` (approved). One refinement over the spec: the template points at `docs/agents/linear-graphql.md` in the *target repo*, and the setup skill copies the plugin's GraphQL reference there. The spec had the template pointing at the plugin's own `references/graphql.md`, but target-repo sessions cannot reliably resolve plugin-internal paths; copying keeps the instantiated config self-contained.

## Global Constraints

- Repo root for all paths: `~/devOS/skills/linear-tracking/` (already a git repo; spec is committed).
- No em dashes in any authored file; use colons or semicolons instead (user style rule). Verify with `grep -c '—' <file>` expecting 0.
- Framework-agnostic language only in `references/`; mattpocock-specific language only in `templates/` and `skills/`.
- Template placeholders use `{{TOKEN}}` style: `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}` (true/false).
- Plugin name: `linear-tracking`, version `0.1.0`.
- Adapter depth is core conventions only: no cycles, no estimates, no stage labels, no migration (spec: Out of Scope).
- Commit at the end of every task with the message given in that task.

---

### Task 1: Fundamentals reference

**Files:**
- Create: `references/fundamentals.md`

**Interfaces:**
- Consumes: nothing (first task).
- Produces: the invariant vocabulary later files cite: "source-of-truth principle", "config-as-flag", "entity mapping", "core metadata", "no-duplication comments", "access ladder", "GitHub integration rule", "escalation criteria". Section headings must match those names exactly; Tasks 3 and 4 reference them.

- [x] **Step 1: Write `references/fundamentals.md` with exactly this content**

````markdown
# Linear Tracking Fundamentals

Framework-agnostic invariants for agent skill frameworks that track work in Linear. Extracted from the superpowers `linear-workflow` skill; every framework binding (a template or skill that adapts a specific framework) must honor all eight invariants below.

## Source-of-truth principle

Linear is the source of truth for what work exists and where it stands. The repo holds code; Linear holds work items, their status, and long-form work documents. Link between them; never duplicate content. A work item links to the PR and to any spec document; the PR description remains the authoritative changelog.

## Config-as-flag

A committed per-repo file records the Linear team, project, and workspace settings that cannot be cheaply discovered (for example: whether the Linear GitHub integration is installed). Its presence activates the integration; agents trust the file instead of probing Linear for these settings. Each framework picks its own file:

- superpowers: `.superpowers/linear.yml`
- mattpocock-skills: `docs/agents/issue-tracker.md`

Read the config at session start. If it is missing, the integration does not apply.

## Entity mapping

| Concept | Linear entity |
|---|---|
| Container work item (feature, epic, parent ticket) | Parent issue |
| Unit of work (task, ticket, tracer-bullet slice) | Sub-issue of the parent, or standalone issue if there is no container |
| Ordering / dependency edge | `blocks` relation; no relation means parallelizable |
| Long-form document (spec, plan header) | Linear Document in the project, linked from issues, never pasted into them |
| Session or completion report | Comment on the issue |

## Core metadata

- Every agent-created issue gets an `agent` label.
- Agents self-assign to the authenticated Linear user unless config says otherwise.
- **Needs Human**: a custom workflow state (Started category). Flip an issue to it whenever the agent stops for input: blocker, failed verification, review gate, unclear instruction. Always pair the flip with a comment stating the exact question. This state is how stalled work stays visible.
- Trust Linear, not memory: humans move issues too. Re-read an issue's status before acting on it; never cache status across a session boundary.

## No-duplication comments

One comment per work item at completion: what was done, a verification output summary, and commit SHAs. Mid-task chatter stays out of Linear. Checklist progress belongs in the issue description (tick items as steps complete), not in comments.

## Access ladder

Try in order; never silently drop tracking:

1. Linear MCP tools available in the session (tool names contain `Linear` or `linear`): use them.
2. No MCP but `LINEAR_API_KEY` is set: use the GraphQL API via curl. Exact queries and mutations live in the binding's GraphQL reference; read it before the first call.
3. Neither, or Linear unreachable mid-task: tell your human partner, fall back to the framework's file-based tracking for the artifacts, and leave a `SYNC-TODO:` line in your final report so the artifacts get uploaded when access returns.

Work is never blocked on Linear availability.

## GitHub integration rule

When the Linear GitHub integration is installed for the repo (recorded in config), PR magic words drive status: `Fixes <ID>` for each issue the PR completes, `Part of <parent-ID>` for the container. In Review and Done happen automatically via PR events; never set them manually. Without the integration, agents set states themselves at each transition.

## Escalation criteria

A template binding (conventions carried in a config file the framework's skills read) is the default. Escalate to a neutral-core skill binding when any of these appear:

- Status transitions, Needs Human flips, or completion comments are being skipped during implementation sessions because the config file was not in context.
- Skills outside the framework's tracker-aware set are doing Linear work with no conventions applied.
- The human finds themselves repeating Linear instructions across sessions.

### Shape of the neutral-core skill (specified, not built)

A single framework-agnostic `linear-tracking` SKILL.md that auto-triggers on the presence of the repo's Linear config file. It carries the eight invariants in this document as agent instructions, plus one binding table per framework mapping that framework's vocabulary onto the entity mapping:

| Framework term | Fundamentals term |
|---|---|
| superpowers: feature / plan task | container work item / unit of work |
| mattpocock-skills: parent issue / ticket (tracer bullet) | container work item / unit of work |
| mattpocock-skills: blocking edge | `blocks` relation |
| mattpocock-skills: triage role label | Linear label of the same name |

Implementing it later should be mechanical: copy the invariants, add the binding table, write the trigger description.
````

- [x] **Step 2: Verify structure and style**

Run: `grep -c '^## ' ~/devOS/skills/linear-tracking/references/fundamentals.md`
Expected: `8`

Run: `grep -c '—' ~/devOS/skills/linear-tracking/references/fundamentals.md || true`
Expected: `0`

- [x] **Step 3: Commit**

```bash
git -C ~/devOS/skills/linear-tracking add references/fundamentals.md
git -C ~/devOS/skills/linear-tracking commit -m "feat: add framework-agnostic Linear tracking fundamentals reference"
```

---

### Task 2: GraphQL access reference

**Files:**
- Create: `references/graphql.md`

**Interfaces:**
- Consumes: the "Access ladder" invariant from Task 1 (this file is ladder rung 2).
- Produces: `references/graphql.md`, which Task 4's setup skill copies into target repos as `docs/agents/linear-graphql.md`. Task 3's template cites that copied path.

- [x] **Step 1: Write `references/graphql.md` with exactly this content**

Adapted from superpowers `linear-workflow/references/graphql.md`, trimmed per the spec: no cycles, no estimates, no project status updates.

````markdown
# Linear GraphQL Recipes

Fallback when no Linear MCP tools are available. Requires `LINEAR_API_KEY` in the environment (a personal API key; passed directly, no `Bearer` prefix).

Base invocation (all examples below substitute the `query` value):

```bash
curl -s https://api.linear.app/graphql \
  -H "Content-Type: application/json" \
  -H "Authorization: $LINEAR_API_KEY" \
  -d '{"query": "query { viewer { id name } }"}'
```

Always capture the returned `id` fields; every mutation below takes IDs, not names or keys.

## Lookups

Who am I (for self-assignment):

```graphql
query { viewer { id name } }
```

Teams and their IDs:

```graphql
query { teams { nodes { id key name } } }
```

Projects (filter client-side by name from config):

```graphql
query { projects(first: 100) { nodes { id name } } }
```

Workflow states for a team (find Todo / In Progress / Done / Needs Human IDs; `type` is one of backlog, unstarted, started, completed, canceled):

```graphql
query { team(id: "TEAM_ID") { states { nodes { id name type } } } }
```

Labels for a team:

```graphql
query { team(id: "TEAM_ID") { labels { nodes { id name } } } }
```

Issue by identifier (status, description, branch name; re-read before acting):

```graphql
query { issue(id: "DEV-123") { id identifier title description branchName state { name } } }
```

Sub-issues and relations of a parent:

```graphql
query { issue(id: "DEV-100") { children { nodes { id identifier title state { name } } } relations { nodes { type relatedIssue { identifier } } } } }
```

## Mutations

Create an issue: include `projectId`, `labelIds`, `assigneeId`. For a sub-issue add `parentId`.

```graphql
mutation {
  issueCreate(input: {
    teamId: "TEAM_ID",
    projectId: "PROJECT_ID",
    title: "Ticket title",
    description: "## What to build\n...",
    parentId: "PARENT_ISSUE_ID",
    labelIds: ["LABEL_ID"],
    assigneeId: "VIEWER_ID"
  }) { success issue { id identifier url branchName } }
}
```

Update an issue (status, description with ticked checkboxes, labels):

```graphql
mutation {
  issueUpdate(id: "ISSUE_ID", input: {
    stateId: "STATE_ID",
    description: "- [x] Criterion 1..."
  }) { success }
}
```

Comment on an issue:

```graphql
mutation {
  commentCreate(input: { issueId: "ISSUE_ID", body: "Completed: ... Verification: ... Commits: abc1234" }) { success }
}
```

Relation between issues (`type`: blocks or related; the issue in `issueId` blocks `relatedIssueId`):

```graphql
mutation {
  issueRelationCreate(input: { issueId: "BLOCKER_ID", relatedIssueId: "BLOCKED_ID", type: blocks }) { success }
}
```

Create a document in a project (long-form spec):

```graphql
mutation {
  documentCreate(input: { title: "Spec: Feature Name", content: "...", projectId: "PROJECT_ID" }) { success document { id url } }
}
```

Create a label (setup, or on demand):

```graphql
mutation {
  issueLabelCreate(input: { teamId: "TEAM_ID", name: "ready-for-agent" }) { success issueLabel { id } }
}
```

Create the Needs Human state (setup):

```graphql
mutation {
  workflowStateCreate(input: { teamId: "TEAM_ID", name: "Needs Human", type: "started", color: "#F2994A" }) { success workflowState { id } }
}
```

## Notes

- Escape the JSON when embedding GraphQL in `-d`; prefer a heredoc into a variable, or `--data @file`.
- Rate limits are generous for this workflow's volume; on a 429, wait and retry once, then fall back per the access ladder.
- The `branchName` field on an issue is the Linear-formatted branch name; use it verbatim for the feature branch.
````

- [x] **Step 2: Verify structure and style**

Run: `grep -c '^mutation {' ~/devOS/skills/linear-tracking/references/graphql.md`
Expected: `7`

Run: `grep -c 'cycle\|estimate' ~/devOS/skills/linear-tracking/references/graphql.md || true`
Expected: `0`

Run: `grep -c '—' ~/devOS/skills/linear-tracking/references/graphql.md || true`
Expected: `0`

- [x] **Step 3: Commit**

```bash
git -C ~/devOS/skills/linear-tracking add references/graphql.md
git -C ~/devOS/skills/linear-tracking commit -m "feat: add Linear GraphQL recipes reference (access ladder rung 2)"
```

---

### Task 3: mattpocock issue-tracker template

**Files:**
- Create: `templates/issue-tracker.linear.md`

**Interfaces:**
- Consumes: invariant names from Task 1; the copied-reference path convention `docs/agents/linear-graphql.md` from Task 2.
- Produces: the template Task 4's setup skill instantiates. Placeholder tokens (exact spellings Task 4 must substitute): `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}`.

- [x] **Step 1: Write `templates/issue-tracker.linear.md` with exactly this content**

````markdown
# Issue Tracker: Linear

Issues for this repo live in Linear. This file is the tracker contract that `to-tickets`, `triage`, `to-spec`, and `qa` follow; work-time conventions near the end apply to every session that touches these issues.

## Where issues live

- Team: `{{TEAM_KEY}}` (id `{{TEAM_ID}}`)
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`)
- GitHub integration installed: `{{GITHUB_INTEGRATION}}`

Trust these values; do not probe Linear to rediscover them.

## How to talk to Linear

Try in order; never silently drop tracking:

1. Linear MCP tools available in the session: use them.
2. No MCP but `LINEAR_API_KEY` is set: use the GraphQL API via curl. Exact queries and mutations: `docs/agents/linear-graphql.md` (read it before your first call).
3. Neither, or Linear unreachable mid-task: tell your human partner, fall back to local ticket files under `.scratch/<feature-slug>/issues/`, and leave a `SYNC-TODO:` line in your final report so the tickets get uploaded when access returns.

Work is never blocked on Linear availability.

## Triage labels

The five canonical triage roles map to Linear labels of the same name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. If this team uses different label strings, they are listed here as overrides:

- (no overrides)

## Publishing tickets (to-tickets)

- One Linear issue per ticket, created in dependency order (blockers first) so blocking edges can reference real identifiers.
- Blocking edges are native `blocks` relations: the blocker issue blocks the blocked issue. No relation means the tickets can run in parallel.
- If the source is an existing Linear issue, create each ticket as a sub-issue of it; do not close or modify the parent.
- Every issue gets the `agent` label plus `ready-for-agent` (unless instructed otherwise); self-assign to the authenticated Linear user.
- Long-form specs go in a Linear Document in the project, linked from the parent issue; never paste a spec into an issue description.

## Working conventions (every session)

- **Status flow:** Todo when published; In Progress when work starts. With GitHub integration installed, In Review and Done happen automatically via PR magic words (`Fixes <ID>` per completed issue, `Part of <parent-ID>`); never set them manually. Without it, set states yourself at each transition.
- **Needs Human:** whenever you stop for input (blocker, failed verification, review gate, unclear instruction), set the issue to the Needs Human state AND post a comment stating the exact question.
- **Completion:** one comment per issue at completion: what was done, verification output summary, commit SHAs. Mid-task chatter stays out of Linear. Tick acceptance criteria in the issue description as you go.
- **Trust Linear, not memory:** re-read an issue's status before acting on it; never cache status across a session boundary.
- **Missing provisioning:** if a label from this file is missing at publish time, create it on demand. If the Needs Human state is missing, tell your human partner and offer to re-run `/setup-linear-tracking`; do not invent a substitute state.

## If this file is not enough

If you are doing Linear work this file does not cover, or you notice tracking steps being skipped mid-implementation (statuses not moving, completion comments missing), tell your human partner that this template adapter has hit its limit and suggest building the neutral-core skill specified in the linear-tracking plugin's `references/fundamentals.md` (section: Escalation criteria).
````

- [x] **Step 2: Verify structure and style**

Run: `grep -o '{{[A-Z_]*}}' ~/devOS/skills/linear-tracking/templates/issue-tracker.linear.md | sort -u`
Expected output (exactly these five tokens):
```
{{GITHUB_INTEGRATION}}
{{PROJECT_ID}}
{{PROJECT_NAME}}
{{TEAM_ID}}
{{TEAM_KEY}}
```

Run: `grep -c '—' ~/devOS/skills/linear-tracking/templates/issue-tracker.linear.md || true`
Expected: `0`

- [x] **Step 3: Commit**

```bash
git -C ~/devOS/skills/linear-tracking add templates/issue-tracker.linear.md
git -C ~/devOS/skills/linear-tracking commit -m "feat: add Linear issue-tracker template for mattpocock-skills repos"
```

---

### Task 4: Setup skill and plugin manifest

**Files:**
- Create: `skills/setup-linear-tracking/SKILL.md`
- Create: `.claude-plugin/plugin.json`

**Interfaces:**
- Consumes: `templates/issue-tracker.linear.md` and its five `{{TOKEN}}` placeholders (Task 3); `references/graphql.md` (Task 2).
- Produces: the plugin's only skill, listed in the manifest as `./skills/setup-linear-tracking`.

- [x] **Step 1: Write `skills/setup-linear-tracking/SKILL.md` with exactly this content**

````markdown
---
name: setup-linear-tracking
description: Configure a repo that uses mattpocock-skills to track work in Linear. Provisions the Linear team (labels, Needs Human state), then writes a Linear-flavored docs/agents/issue-tracker.md that to-tickets, triage, to-spec, and qa follow. Run once per repo, when your human partner asks to set up Linear tracking.
disable-model-invocation: true
---

# Setup Linear Tracking

Configure this repo so mattpocock-skills track work in Linear. Run only when your human partner asks. The result is two committed files: `docs/agents/issue-tracker.md` (the tracker contract) and `docs/agents/linear-graphql.md` (API recipes for sessions without Linear MCP tools).

**Announce at start:** "Using the setup-linear-tracking skill to configure Linear tracking for this repo."

## Process

### 1. Verify Linear access

Follow the ladder: Linear MCP tools if present; otherwise GraphQL via curl with `LINEAR_API_KEY` (recipes: `references/graphql.md` in this skill's plugin, one directory up from this skill under `references/`). If neither works, stop and tell your human partner what is missing; do not write any files.

### 2. Confirm team and project

List teams; confirm the team with your human partner. List that team's projects; find the project for this repo, or offer to create one named after the repo. Capture the team key, team id, project name, and project id.

### 3. Provision labels and the Needs Human state

Look up the team's existing labels and workflow states first; create only what is missing:

- Labels: `agent`, `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. If the team already uses different strings for the triage roles, ask your human partner whether to use the existing labels as overrides instead of creating duplicates.
- Workflow state: `Needs Human` (Started category) if the team lacks it.

### 4. Confirm GitHub integration

Ask your human partner whether the Linear GitHub integration is installed for this repo (you cannot cheaply discover this). Record the answer as `true` or `false`.

### 5. Write the config files

1. Copy this plugin's `templates/issue-tracker.linear.md` to `docs/agents/issue-tracker.md` in the repo, substituting all five placeholders: `{{TEAM_KEY}}`, `{{TEAM_ID}}`, `{{PROJECT_NAME}}`, `{{PROJECT_ID}}`, `{{GITHUB_INTEGRATION}}`. If triage-label overrides were chosen in step 3, list them in the Triage labels section.
2. Copy this plugin's `references/graphql.md` to `docs/agents/linear-graphql.md` unchanged.
3. Show your human partner both files, let them edit, then commit:

```bash
git add docs/agents/issue-tracker.md docs/agents/linear-graphql.md
git commit -m "chore: configure Linear as the issue tracker"
```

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
````

- [x] **Step 2: Write `.claude-plugin/plugin.json` with exactly this content**

```json
{
  "name": "linear-tracking",
  "version": "0.1.0",
  "description": "Track agent work in Linear from any skill framework: framework-agnostic fundamentals plus a template-driven adapter for mattpocock-skills.",
  "author": {
    "name": "btw"
  },
  "license": "MIT",
  "keywords": [
    "linear",
    "issue-tracking",
    "skills",
    "mattpocock-skills",
    "superpowers"
  ],
  "skills": [
    "./skills/setup-linear-tracking"
  ]
}
```

- [x] **Step 3: Verify manifest is valid JSON and skill frontmatter parses**

Run: `python3 -m json.tool ~/devOS/skills/linear-tracking/.claude-plugin/plugin.json > /dev/null && echo OK`
Expected: `OK`

Run: `head -5 ~/devOS/skills/linear-tracking/skills/setup-linear-tracking/SKILL.md`
Expected: frontmatter opening `---`, `name: setup-linear-tracking`, a `description:` line, `disable-model-invocation: true`.

Run: `grep -c '—' ~/devOS/skills/linear-tracking/skills/setup-linear-tracking/SKILL.md || true`
Expected: `0`

- [x] **Step 4: Commit**

```bash
git -C ~/devOS/skills/linear-tracking add skills/setup-linear-tracking/SKILL.md .claude-plugin/plugin.json
git -C ~/devOS/skills/linear-tracking commit -m "feat: add setup-linear-tracking skill and plugin manifest"
```

---

### Task 5: README with acceptance test

**Files:**
- Create: `README.md`

**Interfaces:**
- Consumes: everything from Tasks 1-4 (documents the finished plugin).
- Produces: install instructions and the manual acceptance pass from the spec's Testing section.

- [x] **Step 1: Write `README.md` with exactly this content**

````markdown
# linear-tracking

Track agent work in Linear from any skill framework. This plugin extracts the transferable fundamentals of the superpowers `linear-workflow` skill and ships a template-driven adapter for [mattpocock-skills](https://github.com/mattpocock/skills).

## What's inside

| Path | What it is |
|---|---|
| `references/fundamentals.md` | The framework-agnostic invariants any Linear binding must honor, plus the escalation criteria and the specified (unbuilt) neutral-core skill |
| `references/graphql.md` | GraphQL recipes for sessions without Linear MCP tools |
| `templates/issue-tracker.linear.md` | The Linear tracker contract, in the `docs/agents/issue-tracker.md` role that mattpocock-skills' tracker-aware skills read |
| `skills/setup-linear-tracking/` | The setup skill: provisions Linear, instantiates the template into a repo |

## How it works

mattpocock-skills' designed extension point is `docs/agents/issue-tracker.md`: its `to-tickets`, `triage`, `to-spec`, and `qa` skills read that file and follow it. This plugin's setup skill writes a Linear-flavored version of that file, so no upstream changes and no behavior patching are needed. The template carries the core conventions (entity mapping, `blocks` edges, `agent` label, Needs Human state, completion comments, access ladder) and ends with a self-diagnosis escape hatch that flags when the template approach has hit its limit.

## Install

Install the plugin in your harness (for Claude Code: add this directory as a plugin, or install from your marketplace). Then, in a repo that uses mattpocock-skills, run:

```
/setup-linear-tracking
```

Prerequisite: Linear MCP tools in the session, or `LINEAR_API_KEY` exported.

## Acceptance test

Run in a scratch repo with mattpocock-skills installed:

1. Run `/setup-linear-tracking`. Verify `docs/agents/issue-tracker.md` exists with real team/project identifiers (no `{{...}}` tokens left), `docs/agents/linear-graphql.md` exists, and the `agent` + triage labels and the Needs Human state exist in Linear.
2. Run `/to-tickets` on a small plan. Verify in Linear: one issue per ticket, created in dependency order, native `blocks` relations for the edges, `agent` + `ready-for-agent` labels, correct parent linkage if the source was an existing issue.
3. Simulate a stop-and-ask moment during work on one issue. Verify the issue lands in Needs Human with a comment stating the exact question.

## Escalation path

If tracking steps get skipped mid-implementation or sessions keep needing Linear instructions repeated, the template approach has hit its limit. Build the neutral-core skill specified in `references/fundamentals.md` (section: Escalation criteria); the template's final section tells agents to suggest exactly this.

## Out of scope

Migration of existing tickets, cross-repo product projects, cycles, estimates, and stage labels. See `docs/specs/2026-08-24-linear-tracking-plugin-design.md`.
````

- [x] **Step 2: Verify style and final structure**

Run: `grep -c '—' ~/devOS/skills/linear-tracking/README.md || true`
Expected: `0`

Run: `find ~/devOS/skills/linear-tracking -type f -not -path '*/.git/*' | sort`
Expected:
```
~/devOS/skills/linear-tracking/.claude-plugin/plugin.json
~/devOS/skills/linear-tracking/README.md
~/devOS/skills/linear-tracking/docs/plans/2026-08-24-linear-tracking-plugin.md
~/devOS/skills/linear-tracking/docs/specs/2026-08-24-linear-tracking-plugin-design.md
~/devOS/skills/linear-tracking/references/fundamentals.md
~/devOS/skills/linear-tracking/references/graphql.md
~/devOS/skills/linear-tracking/skills/setup-linear-tracking/SKILL.md
~/devOS/skills/linear-tracking/templates/issue-tracker.linear.md
```
(paths will print with the expanded home directory)

- [x] **Step 3: Commit**

```bash
git -C ~/devOS/skills/linear-tracking add README.md
git -C ~/devOS/skills/linear-tracking commit -m "docs: add README with install instructions and acceptance test"
```
