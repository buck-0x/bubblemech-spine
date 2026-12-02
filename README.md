# linear-tracking

Track agent work in Linear from Codex or Claude Code, using any skill framework. This plugin ships a framework-neutral lifecycle skill and a template-driven adapter for [mattpocock-skills](https://github.com/mattpocock/skills) and [superpowers](https://github.com/obra/superpowers) repos.

## What's inside

| Path | What it is |
|---|---|
| `references/fundamentals.md` | The framework-agnostic invariants every binding and the lifecycle skill honor, plus activation and escalation guidance |
| `references/pr-review.md` | Required automated PR review: discover workflows, verify the current revision, address findings and recheck after fixes |
| `references/graphql.md` | GraphQL recipes for sessions without Linear MCP tools |
| `references/settings-validation.md` | Read-only GraphQL audit queries, the read-only `gh api` repository property reads, expected settings, and evidence rules |
| `references/target-repo.md` | Resolving the repository a piece of work belongs to, the command forms that run against it without a `cd`, the landing check, the id rules, and each skill's opening step |
| `references/folder-projects.md` | Folder projects: the `linear-project.md` file, which copy applies, the project for a path, where a new item is created, and what the shared line narrows |
| `docs/examples/` | Example contract excerpts for a simple repository and Powertrain, plus the Powertrain release-tracking migration plan |
| `templates/issue-tracker.linear.md` | The Linear tracker contract, in the `docs/agents/issue-tracker.md` role that mattpocock-skills' tracker-aware skills read |
| `templates/wayfinding-section.linear.md` | The "Wayfinding operations" section binding `/wayfinder` to Linear; instantiated at the tracker contract's `WAYFINDING-SECTION` marker when the repo opts in |
| `templates/spine.md`, `templates/spine-log.md`, `templates/spine-block.agents.md` | The project spine shapes: ID-stable statements, the append-only amendment log, and the generated AGENTS.md excerpt |
| `templates/spine-section.linear.md` | The "Spine" section of the tracker contract: read-only rule, amendment triggers, branch-as-claim convention, staleness window; instantiated at the `SPINE-SECTION` marker by `setup-spine` |
| `templates/validate-spine.py`, `templates/spine-merge-queue.yml` | Installed in consuming repositories as the required spine PR/merge-queue check |
| `templates/status_action.py`, `templates/status-action.yml` | Installed in consuming repositories as `.github/scripts/status_action.py` and `.github/workflows/status-action.yml`: the status Action that keeps issue statuses true to Git along the promotion path |
| `skills/linear-tracking/` | Tracks start, wait for input, resume, and completion using the repository's tracker contract |
| `templates/tracking-block.agents.md`, `references/install-tracking-pointer.md` | The AGENTS.md tracking pointer and rules for installing it while preserving existing instructions and spine blocks |
| `templates/home-block.agents.md` | The optional home pointer, which you copy into a home repository's `AGENTS.md`; no skill installs it |
| `templates/folder-project.md` | The folder file, rendered to `<folder>/linear-project.md` by setup, or by migration when asked, to name a folder's project |
| `skills/setup-linear-tracking/` | The setup skill: provisions Linear, instantiates the template into a repo |
| `skills/migrate-linear-tracking/` | The migration skill: inventories existing tracking (hand-rolled Linear adapters, superpowers plans/specs, `.scratch` tickets) and brings approved work into Linear |
| `skills/validate-linear-settings/` | Explicit settings audit: contract drift, auto-close, Git attachment format, branch structure, and PR automations |
| `skills/setup-spine/` | Ratifies a repo's project spine: introspects, interviews, writes the spine files and AGENTS.md block, wires the tracker contract |
| `skills/orient-spine/` | Prints a session briefing: stable statements plus open efforts, open maps, claim status per In Progress issue, recent amendments and retirements. Writes nothing |
| `skills/amend-spine/` | The spine's only writer: applies changes, bumps the version, appends the log entry, regenerates the block, commits the spine files alone |
| `references/migrate-retrofit.md` | Retrofit lane: upgrading hand-rolled Linear adapter files, wayfinder preserved |
| `references/migrate-superpowers.md` | Import lane: superpowers specs/plans, including retroactive retirement of completed ones |
| `references/migrate-scratch.md` | Import lane: mattpocock `.scratch` ticket files |

## How it works

mattpocock-skills' designed extension point is `docs/agents/issue-tracker.md`: its `to-spec`, `to-tickets`, `triage`, `implement`, `implement-spec`, and `code-review` skills read that file and follow it. This plugin's setup skill writes a Linear-flavored version of that file, so no upstream changes and no behavior patching are needed. The template carries the core conventions (entity mapping, `blocks` edges, `agent` label, Needs Human state, completion comments, access ladder) and supplies repository-specific settings to the lifecycle skill.

A `to-spec` spec stays a committed file under `docs/specs/`; publishing it creates a parent issue holding a short summary and a commit-pinned permalink, never the spec itself. `to-tickets` creates its tickets as sub-issues, the parent closes with its last ticket, and the spec then retires to a Linear Document like any other.

`/wayfinder` uses the same file: it consults the tracker doc's "Wayfinding operations" section for how the map, decision tickets, blocking edges, and frontier queries are expressed. Setup offers to instantiate `templates/wayfinding-section.linear.md` there (map issue labelled `wayfinder:map`, tickets as sub-issues created unassigned, native `blocks` edges, claim by assignment); repos with a hand-rolled section keep theirs verbatim via the migration skill's retrofit lane.

The project spine gives sessions orientation. `docs/agents/spine.md` holds ID-stable statements of purpose, constraints, architecture, vocabulary, and working-agreement pointers; `docs/agents/spine-log.md` holds why each changed. A generated excerpt in AGENTS.md keeps purpose and constraints always loaded; `orient-spine` adds the live picture from Linear and git (open parent issues, open maps, and whether each In Progress issue has a recently pushed branch behind it). The spine changes only through `amend-spine`, at spec approval, at plan retirement (where the spec's reconciled Deviations are disposed into amendments or accepted drift), or on request. Amendments allocate IDs and versions from a freshly fetched entry branch (the first row of the contract's promotion path; the remote's default branch when the contract has no such section), then merge through required validation. Only GitHub Enterprise requires a merge queue; other plans use protected PRs with up-to-date required checks. Setup installs the validator and workflow in the consuming repository; repository branch rules must activate the gate.

### Spine merge gate

After the ratification PR containing `.github/scripts/validate-spine.py` and `.github/workflows/spine-merge-queue.yml` reaches the entry branch, require PRs, block direct pushes, and require the `validate-spine` job from the `Spine amendment` workflow, all on the entry branch. The workflow file is identical in every repository and skips at run time any PR or queue group whose base is not the entry branch, so a promotion that carries an amendment passes without validation. The plugin requires a merge queue only on **GitHub Enterprise (Cloud or Server)**. Other plans use strict required status checks with **Require branches to be up to date before merging**, or honor a queue already required by the repository. GitHub documents these protections in [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). Establish the repository's plan/deployment from account evidence or administrator confirmation; its hostname or queue availability alone does not establish Enterprise status.

The same workflow runs on `pull_request` and `merge_group`; it needs no plan-specific variant. Keep review required for changes to the gate files. Until the applicable rules in [Spine merge gate](references/fundamentals.md#spine-merge-gate) are verified, `amend-spine` leaves amendments pending. Migration separately proposes gate-file changes and an edit to installed Spine sections that still require a queue unconditionally, preserving custom text and declined edits.

### Completion scope

Every issue completes at one of two scopes. Implementation scope, the default, completes when the verified change merges and required review passes; source-only, documentation, and tooling work need nothing more. Release scope, declared by the `scope:release` label when a repository opts in, completes only when the change is deployed to its final target and accepted there. The contract's "Completion scope and release stages" section maps suggested stage names (Ready for Dev, Dev Acceptance, Ready for Production, Production Acceptance) to the team's own non-completed statuses, any subset in order; a release-scope issue records each stage's entry evidence (artifact and target for a deployment, acceptor and what was checked for an acceptance) in its description, and its stage is read from that evidence, never from a merge, a green run, or a status. Implementation PRs use `Fixes` and `Part of` as before; release-scope issues are referenced with `Related to`, because [Linear's PR automation](https://linear.app/docs/github) is a team and target-branch setting that cannot tell scopes apart and applies non-closing words to pre-merge statuses. Release transitions are manual with evidence, with or without the integration. Setup offers release tracking once; migration proposes the section as a separate edit and labels only open issues the user picks; validation checks the label, stage categories, auto-close, and automation landing in stages. Open release obligations appear in `orient-spine`'s briefing, which needs a spine; without one they surface through each release-scope issue's completion summary and the retirement preface. See `docs/specs/2026-10-22-completion-scopes-design.md` and `docs/examples/`.

The `linear-tracking` skill applies the contract at start, when waiting for input, on resume, and at completion. It rereads current state, respects human changes and workflow exceptions, and checks existing comments before completing or retrying an uncertain write. Setup installs a short tracking pointer in `AGENTS.md` even when no spine is wanted; migration proposes it for existing repositories. This is agent guidance, not a runtime hook or guaranteed enforcement.

The project is the repo's home: every issue, retired-spec Document, wayfinder map, and spine back-link the plugin creates goes there, unless a folder project receives it or it follows this repository's to-spec parent. The team is the work scope: a session may work any issue in the configured team, whatever project it sits in, and names that project in its report when it is not one of this repository's projects; an issue from another team still stops for a question. The contract's optional `Also works issues from` line declares the team's other projects a repo regularly takes work from (setup offers the list; migration proposes it). `orient-spine` adds one line per declared project with its open issues assigned to you or with an active branch here, and `validate-linear-settings` checks each declared project is live on the team. The list is a hint, not a gate; nothing is created in those projects.

A folder can name one more place to create. A `linear-project.md` at the root of a folder, tracked by Git and opening with `# Linear project for this folder` (`templates/folder-project.md`), names a project of the same team where that folder's new work is created; "this repository's projects" means the home project plus every folder project. An existing issue keeps its project; children follow their parent when the parent is this repository's, and go to the home project otherwise; new top-level work goes to the project you name, else by the paths the work will change, and mixed paths or none (always the case for a map) get one question before the write. A repository with no folder file creates in its home project with no question, as before. A to-spec parent is found by its `Spec:` permalink on the team, wherever it sits. Setup offers folder projects and never infers them; migration adds one when you ask and never moves an issue. Orientation lists every project of this repository with a `Project` column, the status Action lists them all, and `validate-linear-settings` checks each folder file. Each project also carries a `Shared with other repositories` line: `yes` says other repositories create there too, so orientation reads an In Progress issue there with no branch here as `claimed, no branch here` without a warning unless something on it names this repository, and the status Action follows an approved parent there only when it sees this repository's work on it. `references/folder-projects.md` has the rules.

For PR-backed work, the lifecycle also follows repository-required automated reviews, including GitHub Actions. It reads results and findings for the current revision, addresses valid feedback, and checks again after fixes. Machine waiting stays in the review flow; unresolved human decisions use Needs Human. Completion evidence is updated in the same summary. This procedure does not install a background watcher or grant merge permission.

Invoke it directly with `$linear-tracking:linear-tracking` in Codex or `/linear-tracking` in Claude Code. Repository settings stay in the tracker contract. A configured repo can use this skill with any planning or implementation framework.

### Team and project

The project is the key. Setup and migration find the repo's project first and derive the team from it (`project.teams`; a project on several teams asks which), and the contract records both so sessions need no lookup. When Linear moves a project to another team, the project id survives but the contract's Team line goes stale: `validate-linear-settings` reports it as `FAIL` under `Team / project`, and `migrate-linear-tracking` proposes the corrected line. Run `$linear-tracking:migrate-linear-tracking` in Codex or `/migrate-linear-tracking` in Claude Code after a team move.

### Home repositories

A home repository is one a session starts in to change other repositories by path: it holds shared instructions and pointers, and each repository it reaches keeps its own history, remote, `AGENTS.md`, and tracker contract. The home repository holds no contract and needs none. Every skill works against the target repository, the one a piece of work belongs to, not the directory the session started in: Git as `git -C <target root>`, files by absolute path, `gh` with `-R <owner>/<name>` (and `gh api` with the repository in its path), never after a `cd`. A change in a repository without `docs/agents/issue-tracker.md` is untracked, and the report says so in one line; that says nothing about the other repositories the session works in. `references/target-repo.md` has the rules.

**One target per run.** Each skill works on one repository per run: the one you name, by path or by a name the session can resolve to exactly one path; else the repository whose contract or lifecycle step started the run, such as a contract's Spine section sending a session to `orient-spine` or `amend-spine`; else the session's repository. Setup prints the root and remote it is about to configure and waits for a yes, so a home repository is never configured by accident, and migration names them at the top of its manifest. `orient-spine`, `validate-linear-settings`, `setup-spine`, and `amend-spine` ask whether another repository was meant when the session's repository has no contract. No skill sweeps the repositories a home repository points at. From a home session, name the repository: `$linear-tracking:orient-spine ../api` in Codex or `/orient-spine ../api` in Claude Code.

**The home block.** A child's `AGENTS.md`, and the tracking pointer in it, is not in a home session's context. Codex builds its instruction chain once, from the repository root down to the directory the session started in, and reads nothing below or beside it; Claude Code reads `AGENTS.md` only when no `CLAUDE.md` sits in the working directory or above it. To route a home session to each reached repository's contract, copy `templates/home-block.agents.md` into the home repository's `AGENTS.md`; setup and migration do not install it:

```markdown
<!-- linear-tracking-home:begin -->
## Linear tracking in repositories reached from here

Before starting or resuming implementation or release work, publishing a spec or tickets, triaging, or wayfinding in any repository reached from here, read that repository's `docs/agents/issue-tracker.md` and, when it names Linear, follow it against that repository, use the `linear-tracking` skill there, and name that repository when running any other skill of the linear-tracking plugin.
<!-- linear-tracking-home:end -->
```

The block carries no team, project, or setting, so the home repository still holds no tracking state. The tracking pointer's caveat applies to it too: Claude Code loads `AGENTS.md` natively only from v2.1.277, and a `CLAUDE.md` shadows it, so a home repository with a `CLAUDE.md` puts the block there or imports `@AGENTS.md` from it. Check it with `/memory` in a session started in the home repository; check a child's tracking pointer in a session started in that child.

**Outside frameworks.** `to-spec`, `to-tickets`, `triage`, and `wayfinder` find the contract through a block in the session's instruction files and a relative path. How they find one from a home session is theirs: without the home block they look in the working directory and find none, or resolve the path in the home repository. The home block, and the contract's sentence that its paths and commands name its own repository, are all this plugin can do for them.

**Where the plugin must be enabled:** at user level, or in the home repository, in both agents. A plugin enabled only in a child's project settings is not loaded by a session that starts in the home repository, which then has no lifecycle skill to run. A repository outside the session's directories is granted before work starts, with `--add-dir` in either agent or the agent's configuration; a refused write is reported and never worked around, and the `git -C` form may ask for approval where an allow rule written for plain `git` does not match.

## Install

### Codex

This repository includes a Codex plugin manifest (`.codex-plugin/plugin.json`) and marketplace (`.agents/plugins/marketplace.json`). From a local checkout, run:

```bash
codex plugin marketplace add /path/to/linear-tracking
codex plugin add linear-tracking@linear-tracking
```

Once the Codex packaging is published to GitHub, you can use `codex plugin marketplace add buck-0x/linear-tracking` instead of the local path.

Start a new Codex task in the repository you want to configure, then invoke:

```text
$linear-tracking:setup-linear-tracking
```

The same seven skills are available in both agents. Use `$linear-tracking:skill-name` in Codex and `/skill-name` in Claude Code; the examples below use Claude Code's slash notation. Setup, migration, and settings validation are explicit-only in Codex through their `agents/openai.yaml` invocation policies. Their instructions also require a user request in both agents; settings validation additionally disables model invocation in Claude frontmatter.

### Claude Code

This repo is its own Claude Code marketplace (`.claude-plugin/marketplace.json`). Add it, then install the plugin:

```
/plugin marketplace add buck-0x/linear-tracking
/plugin install linear-tracking@linear-tracking
```

For a local checkout, point the marketplace at the directory instead: `/plugin marketplace add /path/to/linear-tracking`. Then, in a repo you want to track in Linear, run:

```
/setup-linear-tracking
```

### Prerequisites

Both agents need Linear MCP tools in the session, or `LINEAR_API_KEY` exported. This plugin packages skills, templates, and references; configure Linear access separately. Install any framework skills you want to use (such as `to-tickets` or `wayfinder`) separately as well. The mattpocock-skills binding was last checked against mattpocock-skills 1.3.2 plus the unreleased changes on its `main` branch through 2026-11-27.

Settings validation needs an authorized tool that executes read-only GraphQL or an existing `LINEAR_API_KEY`; ordinary MCP issue tools may not expose settings. Without permitted GraphQL access, it reports local checks and leaves live settings unverified.

The optional repository property needs the GitHub CLI (`gh`) signed in. Without it, setup and migration skip the property with a note, and the audit reports that one row unverified.

For Claude Code, verify the tracking pointer is loaded using `/memory`. Native AGENTS.md support requires v2.1.277 or later and can be shadowed by CLAUDE.md files. If it is not loaded, use the Project instructions option to read both files or import `@AGENTS.md` from a root CLAUDE.md, preserving existing instructions. See [Claude Code project memory](https://code.claude.com/docs/en/memory#agentsmd).

The spine uses `AGENTS.md` as the shared session-rules file for both agents. For a repository with an existing spine excerpt in `CLAUDE.md`, run `amend-spine` with trigger `human request` and an `edit W-2` change pointing session rules to `AGENTS.md`; it also regenerates the block there. Review and remove the obsolete excerpt from `CLAUDE.md` in a separate change; the spine skills only write `AGENTS.md`.

### Repository property

An organization can record each repository's Linear team as a GitHub [repository custom property](https://docs.github.com/en/rest/orgs/custom-properties), `linear-team` by default (and optionally the project, as `linear-project`). The contract's `Repository property` line names the properties to read, or `none`. Setup and migration offer the value as the default and tell you when it disagrees with the project's team in Linear, which wins; `validate-linear-settings` reports a disagreement as `WARN`. Only those three skills read it, with read-only `gh api` calls; work sessions never do. No schema, no value, a personal-account or forked repository, no `origin`, or no `gh` all leave setup and migration on their ordinary path: find the project, derive the team, and ask where needed.

The plugin never writes to GitHub. An organization administrator defines the property once; an organization administrator, or a repository administrator when the property's `values_editable_by` allows it, sets each repository's value:

```bash
gh api --method PUT orgs/<org>/properties/schema/linear-team -f value_type=string -f description='Linear team key for this repository'
```

```bash
gh api --method PATCH repos/<org>/<repo>/properties/values --input - <<'EOF'
{"properties":[{"property_name":"linear-team","value":"INN"}]}
EOF
```

## Migrating existing work

In a repo that already tracks work somewhere (a hand-rolled Linear `issue-tracker.md`, superpowers plan/spec files, or `.scratch` ticket files), run:

```
/migrate-linear-tracking
```

The skill inventories what it finds and writes nothing until you approve the manifest: per-plan import scope, per-issue retrofit changes, and flagged items (tracker switches, MCP-only rule replacements) are all confirmed explicitly. Re-running is safe; provenance markers on both sides prevent duplicates.

## Validating settings

Run `$linear-tracking:validate-linear-settings` in Codex or `/validate-linear-settings` in Claude Code to compare a configured repository with live Linear settings. The audit works with fresh and existing tracker contracts; it reads its queries from the plugin and does not require updating the repository's copied GraphQL recipes.

The report checks team/project identity (including whether the contract's team is still one of the project's teams), required labels and mapped states (including the release label and stage states when release tracking is on), repository integration coverage, effective PR automations for the relevant target branches, all three auto-close settings, Git attachment display, and branch naming. Its defaults are disabled inactivity/parent/child auto-close and `Title+Repository` attachments. Branch names must contain the complete issue identifier and satisfy explicit repository structure/prefix rules. Documented repository settings override the audit's recommendations independently; they do not waive required tracking invariants.

Each finding shows expected and actual values, evidence, and a suggested fix. Missing API fields, permissions, or complete results remain unverified. In particular, Git attachment format is an account preference without a documented read field in the schema inspected for this audit; the audit reports the manual check under **Account settings > Code & reviews > Git attachment format**. A workspace GitHub connection alone does not prove this repository is covered.

Validation changes no settings or files, makes only read-only `gh api` calls to GitHub, and does not run setup or migration. Ordinary work sessions continue trusting the contract. Automatic validation during setup/migration and repairs are outside this skill's scope.

## Status Action

The status Action is a GitHub workflow plus one standard-library Python script that sets issue statuses from Git: merges into the entry branch, promotions along the contract's "Promotion path", and releases. Setup proposes it for every repository, defaulting to yes, and requires it for a multi-row path, which it installs together with the path or not at all. It runs on pushes to path branches, on the release trigger the contract names, every 6 hours, and on demand (a dry-run input lists changes and writes nothing, and a lookback input widens the first run). Every run is a full sweep that reads the script and contract from the entry branch's tip, and the workflow file must also be on the default branch, because GitHub runs schedules only from there. It writes statuses, path records, and the Ready for Dev line, nothing else, and its job summary names issues by identifier and status only.

Setup copies `templates/status_action.py` to `.github/scripts/status_action.py` and writes `status_action.py --render-workflow templates/status-action.yml` to `.github/workflows/status-action.yml`, rendering the branch and tag filters from the contract. It creates nothing in Linear and changes no team or repository setting: the OAuth app, its team access, the secret, and any conflicting team rule are steps a person takes, which setup walks through and reports. Add CODEOWNERS entries for the workflow and the script, since the workflow can read the secret. Migration compares installed copies with the templates and proposes replacements.

### Linear OAuth app

The Action authenticates as a Linear OAuth app through the client credentials grant, so its writes appear as the app.

1. In Linear workspace settings, API, OAuth applications, create an app with client credentials enabled and the scope set exactly `read,issues:create`. Use the app for nothing else: a token request with different scopes revokes every token the app holds. Linear's form requires a redirect URL even for client credentials; any HTTPS URL you control, or `https://localhost/callback`, will do, since it is used only by the install in step 2.
2. Install the app once so it can read the configured team. Minting client-credentials tokens never installs the app, and an app that is not installed cannot read a private team. A workspace admin opens `https://linear.app/oauth/authorize?client_id=<CLIENT_ID>&redirect_uri=<REDIRECT_URL>&response_type=code&scope=read,issues:create&actor=app` while signed in to Linear, selects the configured team if the consent screen offers a team choice, and approves; the redirect that follows can fail to load, because the code it carries is not used. The app's page in Linear then lists an installation. Each run confirms the token can read that team before evaluating any issue, and fails with `Linear team not readable: <KEY>` when it cannot.
3. Count the repositories that share the app. An app holds at most 1,000 active tokens, each valid for 30 days. The Action revokes its token at the end of every run, which Linear honors (confirmed live on 2026-11-17), so only a run killed before that step, such as a canceled or timed-out job, leaves a token counting against the cap. Use another app when many repositories share one or canceled runs are routine.

### Secret

Store the app's client ID and secret as `LINEAR_CLIENT_ID` and `LINEAR_CLIENT_SECRET` in the most restricted store the repository's plan offers, and record the choice on the contract's `Secret store` line:

1. an environment secret (`environment <name>`) whose deployment policy allows only the path branches, the default branch, and release tags;
2. otherwise an organization secret (`organization`) shared to selected repositories;
3. otherwise a repository secret (`repository`).

Anyone with write access to the repository can read the secret through a workflow, so its reach is the team access granted to the app.

## Acceptance test

Packaging checks: add this checkout as a Codex marketplace, install `linear-tracking@linear-tracking`, and verify that a new task offers all seven skills. Confirm setup, migration, and settings validation require explicit invocation, the lifecycle skill permits implicit invocation, basic setup writes its tracking pointer to `AGENTS.md`, and spine setup preserves that pointer when adding its own excerpt. Repeat the spine checks below in both agents. Historical specs and plans under `docs/` describe earlier releases; the current skills and templates use `AGENTS.md`.

Run in a scratch repo with mattpocock-skills installed:

1. Run `/setup-linear-tracking`. Verify `docs/agents/issue-tracker.md` exists with real team/project identifiers (no `{{...}}` tokens left), `docs/agents/linear-graphql.md` exists, `AGENTS.md` contains exactly one tracking block even when spine setup is declined, and the `agent` + triage labels and the Needs Human state exist in Linear.
2. Run `/to-tickets` on a small plan. Verify in Linear: one issue per ticket, created in dependency order, native `blocks` relations for the edges, `agent` + `ready-for-agent` labels, correct parent linkage if the source was an existing issue.
3. Simulate a stop-and-ask moment during work on one issue. Verify the issue lands in Needs Human with a comment stating the exact question.
4. Wayfinding: run `/setup-linear-tracking` answering yes to the wayfinder question, then `/wayfinder` with a small idea. Verify `docs/agents/issue-tracker.md` carries the Wayfinding operations section (no marker left), the map issue exists labelled `wayfinder:map` plus `agent`, tickets are unassigned sub-issues with one `wayfinder:<type>` label each plus `agent` (no triage labels), blocking edges are native `blocks` relations, each research ticket links a pushed `research/<ID>-<slug>` branch with no PR opened, and the frontier query returns exactly the open, unblocked, unassigned children.

Migration acceptance (see the spec for full detail):

5. Retrofit: in a repo with a hand-rolled Linear adapter that names a team but no project, and a wayfinder map, run `/migrate-linear-tracking`. Verify the manifest proposes creating a project named after the repo, the merged `issue-tracker.md` preserves the Wayfinding section verbatim and carries the real project name and id, provisioning gaps were filled or mapped, the MCP-only override was flagged at confirm, and backfill touched only approved issues (labels and project only on claimed tickets, no assignee or state change, closed issues skipped); every approved repo-reachable open issue now has the project set and no issue outside the candidate set was touched. Re-run and verify the manifest lists the now-configured project for confirmation and proposes no creation.
6. Import: in a repo with one superpowers plan (one partially-checked task), one `.scratch` ticket set with blocking edges that mixes pre-1.3.0 em-dash headings with current colon headings, and one local wayfinder effort (`.scratch/<effort>/map.md`), run `/migrate-linear-tracking`. Verify structure, edge direction (including a blocker whose title begins with `None`; `"None."` and lowercase `none` values creating no relation; a hyphenated `None - can start immediately` listed as a manifest error at the confirm gate), titles parsed from both heading forms, provenance lines, source annotations, Done-state creation for opted-in completed items, the wayfinder effort listed as `local wayfinder map, not imported`, and that a second run proposes nothing. Add a second plan in the current superpowers format (`**Spec:**` line, Review Focus, Interfaces blocks; tasks headed `### Task 1` with a nested `#### Task 1a`, `### Task 2`, and `### Task 2b`) with every box unticked, left uncommitted, and with a `.superpowers/sdd/<plan>/progress.md` ledger in a linked worktree recording `Task 1: complete` and `Task 2b: complete`; a third unticked plan with no ledger; and a spec that no plan names. Verify the second plan's ledger is found in the worktree; its Tasks 1 and 2b count as completed from it while Task 2 imports open as its own sub-issue and still blocks Task 2b; Task 1a's section sits inside Task 1's sub-issue with no sub-issue of its own; its provenance lines use the untracked form and its parent links the spec its Spec line names; the extra spec is listed `spec without plan` and left in place; and the third is listed `completion unknown` and imports nothing until you state whether it is open or complete.
7. superpowers config: in a superpowers-only repo, verify `docs/agents/issue-tracker.md` is written per the merge rules and no `.superpowers/linear.yml` is emitted.
8. Retirement, go-forward: work three sub-issues of one plan. On the first, knowingly deviate from the spec and record it on that sub-issue's branch; verify the `## Deviations` entry rides its PR or commit, cites issue and evidence, and the completion comment carries `Deviation recorded in spec: <short name>`. On the second, deviate without recording. Cancel the third. Edit one line inside the spec's frozen region on a branch and merge it. Complete the parent issue and run a session against the adapter; verify a `chore: reconcile <feature> spec deviations` commit exists containing one `(reconstructed at retirement)` entry for the second sub-issue and one Dropped entry for the Canceled one, the report carries `SYNC-TODO: spec frozen region edited mid-flight`, the Document opens with the preface and ends with the Deviations section, the `docs/agents/design-history.md` row's permalink resolves to the reconciliation commit, spec and plan files are deleted in one commit, and a re-run proposes nothing.
9. Retirement, migration: in a repo with one completed and one in-flight plan, verify the completed pair is proposed as an opt-in retirement whose manifest line names its tier (`not reconciled` when no dedup-matched issues carry evidence), its `## Deviations` section reads `Not reconciled: migrated from file-based tracking without PR or commit linkage; treat the design above as pre-build intent.` and was committed alone before the migration commit, and the in-flight pair is imported with a permalink link and its files left in place.
10. Retirement, no deviations: complete a plan whose work matched its spec exactly; verify the Document ends with a `## Deviations` section reading `None recorded; reconciled against all sub-issue evidence at retirement.` rather than omitting the section. Then retire a second plan whose spec already carried a complete `## Deviations` section; verify no reconciliation commit is created and the ledger permalink resolves to the last commit that touched the spec.
11. Retirement, oversized spec: complete a plan whose spec exceeds 20,000 characters; verify the Document holds the preface, a short summary, the full `## Deviations` section verbatim, and the commit-pinned permalink, and no partial copy of the frozen sections.

Spine acceptance:

For serialized amendment scenarios, follow `tests/spine-serialization-scenarios.md` in scratch GitHub repositories covering both an Enterprise merge queue and non-Enterprise strict PR checks. Locally, run `python3 -m unittest discover -s tests -p test_validate_spine.py`; this verifies the validator but not remote branch rules.

12. Setup: in a scratch repo with the tracker contract present, run `/setup-spine`. Verify `docs/agents/spine.md` at version 1.0.0 with every statement traceable to an introspection source or the interview, `docs/agents/spine-log.md` holding the `ratified` entry, AGENTS.md carrying a block stamped `version 1.0.0` under 40 lines, and `docs/agents/issue-tracker.md` carrying the Spine section with no `<!-- SPINE-SECTION` marker left. Verify the validator and workflow were installed in `.github/`, then activate the applicable merge gate after the bootstrap PR merges: queue plus required check on Enterprise, strict up-to-date PR checks otherwise. Verify non-Enterprise setup completes without a queue.
13. Orientation: create one In Progress issue with a matching branch pushed today, one with a matching branch last pushed four days ago, one with no branch, and one open map with two frontier tickets. Run `/orient-spine`. Verify the briefing classifies them `active`, `possibly stale`, and `claimed, no branch`, lists the map with frontier size two, and writes no files.
14. Spec approval: approve one spec contradicting a `C` statement and one adding a component. Verify the first stops with `Spine conflict: <ID> (unresolved)` in its header block and is not frozen, and the second produces a `chore: amend spine (spec approved: <path>)` PR with a minor bump and a log entry, with the spec file unchanged. The spec freezes only after that PR merges.
15. Retirement: retire a plan whose Deviations hold one entry touching an `A` statement and one accepted drift. Verify a `chore: amend spine (plan retired: <ID>)` PR merges between the reconciliation commit and Document creation, touches only the three spine files, and the log records both dispositions.
16. Guardrails: hand-edit and commit `spine.md` without a log entry and run `/orient-spine`; verify the `spine edited without log entry at <sha>` warning and no revert (an uncommitted hand edit reports `at working tree` instead). Run `/amend-spine` with trigger `regenerate block`; verify a patch bump, a log entry, and a block stamped with the new version.
17. Legacy config: in a scratch repo, write an adapter in the plugin's template structure with `none` for both project values and a spine whose header reads `Linear project: none`. Ask a session to run `/to-tickets`; verify it creates nothing and asks you to run `/migrate-linear-tracking`. Run `/orient-spine`; verify the warning `tracker config predates the project rule; run /migrate-linear-tracking` and `unavailable` volatile parts. Run the migration; verify the manifest proposes the project line as a one-line rewrite, the `amend-spine` header repair is offered after the commit, and a re-run of `/to-tickets` lands its issues in the new project.

Upgrade an existing spine contract with the old unconditional queue wording. Verify migration separately proposes its exact wording change even when both gate files already match and the adapter is otherwise conformant. Accepting preserves unrelated custom text; declining preserves the old wording and reports the pending upgrade. Re-running after acceptance proposes no wording change.

Lifecycle acceptance:

18. Follow `tests/lifecycle-scenarios.md` for fresh/resumed work, human state changes, blockers and ownership, repeated completion, uncertain writes, missing access, invalid configuration, and wayfinder exceptions. Run the behavioral cases in both Codex and Claude Code with a scratch Linear project; record actual reads/writes and distinguish simulated outcomes from live checks.
19. Upgrade a conformant contract using `/migrate-linear-tracking`. Verify its manifest separately proposes the AGENTS.md pointer, any stale lifecycle/Needs Human/escalation text, the `## Referencing and reading issues` section, the `## Publishing specs (to-spec)` section with its spine-walk, deviation-recording, and retirement companion edits (offered only with the section), and changed framework-binding bullets (including those of a template-origin Wayfinding section, each shown beside the installed text as possibly customized and defaulting to keep, while a hand-rolled one is untouched); declining each preserves it, and declining the to-spec section reports `SYNC-TODO: to-spec binding not installed`. With acceptance, unrelated AGENTS.md text and its spine block stay unchanged. A second run proposes no pointer change. Malformed markers require resolution before editing.

20. Exercise the automated-review cases in `tests/lifecycle-scenarios.md`: stale runs, green runs with findings, draft or conditional triggers, explicit exemptions, current merge-commit evidence, retries and unavailable evidence. Fresh setup includes PR review guidance; migration offers it as a separate edit even for otherwise-current adapters. Verify decline preserves custom policy and acceptance is idempotent.

Completion scope acceptance:

22. Follow `tests/completion-scope-scenarios.md` with release tracking on and off in a scratch repository and Linear project. Verify source-only PR completion, a merged-but-undeployed feature, dev acceptance with production pending, release acceptance without a PR, documentation and tooling work, Needs Human during release, custom and partially mapped statuses, automation that would close a feature early, retirement with outstanding release obligations, and repeated setup/migration with no duplicates or historical changes.

Settings validation acceptance:

21. Follow `tests/settings-validation-scenarios.md` in scratch repositories and a scratch Linear project. Verify both invocation forms, complete findings including unknown settings, the team, repository property, and extra work project rows, target-branch overrides, all three auto-close expectations, account-scoped attachment display, identifier-preserving branch structure, repository overrides, and no local or remote writes. Repeat against an older tracker contract with stale GraphQL recipes. Record simulated responses separately from live API and cross-agent invocation results.

Spec publishing acceptance:

23. In a scratch repo with mattpocock-skills and a spine, run `/to-spec` after a short design conversation that introduces a component. Verify `docs/specs/YYYY-MM-DD-<slug>.md` opens with `# <Feature>` and a `Date:` line; a `chore: amend spine (spec approved: <path>)` PR merged before any spec commit; a `docs: add <feature> spec` commit containing only the spec reached the entry branch before the parent issue existed; and the parent issue is titled `<Feature>`, sits in the configured project in Todo, is self-assigned, carries `agent` + `ready-for-agent`, and holds a short summary plus a `Spec:` permalink pinned to the landing commit, with no spec sections pasted and no Document created. Repeat with a spec contradicting a `C` statement and leave the conflict unresolved; verify `Spine conflict: <ID> (unresolved)` in its header block, no landing commit, and no parent issue. Run `/to-tickets` on the parent; verify its tickets are sub-issues and no second spine walk runs. Repeat `/to-tickets` with the spec's `docs/specs/` path, and again in the publishing conversation with no reference; verify both find the same parent, create sub-issues of it, and run no spine walk. Run `/implement-spec` with the path; verify it works that parent's sub-issues. Verify a human-written parent with a `Spec:` line but no `agent` label, and a migrated plan's parent, are never closed by the to-spec rule even when all their sub-issues are closed. Complete them through one `implement-spec` integration PR; verify the draft PR gains each ticket's `Fixes` line only as that ticket merges into the integration branch, lists `Fixes <parent-ID>` once the last one does, and the parent reaches Done. Repeat with per-ticket PRs; verify the last one lists `Fixes <parent-ID>`; with two final PRs open at once, verify the second to merge switches to `Fixes <parent-ID>` after re-reading its siblings just before merging, and that a parent left open anyway is moved to Done by the next session that reads it. Publish a second small spec and run `/implement` on its parent with no sub-issues; verify its PR lists `Fixes <parent-ID>` and retirement uses the parent's own evidence, writing `None recorded; reconciled against the parent issue's evidence at retirement.` when nothing diverged. After Done, verify retirement creates the `Spec: <feature>` Document and ledger row and deletes the spec alone in a `chore: retire <feature> spec` commit with no plan path. Without Linear access, verify the spec still lands and the report carries `SYNC-TODO: publish to-spec parent for <path>`. Finally, add an older-layout superpowers plan under `docs/plans/` and run `/migrate-linear-tracking`; verify a published to-spec spec is listed as `to-spec spec, tracked by <ID>` and is not imported.

Team scope acceptance:

24. Setup with a repository property: in a scratch repository whose `origin` belongs to an organization that defines `linear-team` and sets it on the repository, run `$linear-tracking:setup-linear-tracking` in Codex or `/setup-linear-tracking` in Claude Code. Verify setup reads the property before listing anything (step 1a), proposes the project whose name contains the repo's (or the one you name when the names differ), derives the team from the project, and says nothing extra when they agree; with a property naming another team, verify it tells you before writing any file that the contract records the project's team. Verify the contract's `Repository property` line reads team `linear-team` and project `none` (or `linear-project` when the schema defines it), the `Also works issues from` line carries step 5b's answer, and no `{{...}}` token is left. Repeat with `gh` signed out, a personal-account clone, and a clone with no `origin`; verify a one-line note each time and the ordinary list-and-ask flow.
25. Audit after a team move: in a scratch Linear workspace, move the scratch project to another team (or render a contract naming a team the project is not on), then run `$linear-tracking:validate-linear-settings` in Codex or `/validate-linear-settings` in Claude Code. Verify `Team / project` is `FAIL` naming the project's team with `migrate-linear-tracking` as the next step, `Team / repository property` is `WARN` when the property names the new team (`N/A` without one), and nothing is written to Linear, GitHub, or the repository. Then run `$linear-tracking:migrate-linear-tracking` in Codex or `/migrate-linear-tracking` in Claude Code; verify the manifest proposes the Team line rewrite with the derived key and id, its candidate sweep matches both team keys, and the gate offers only approving the rewrite or choosing a different project, stopping before any write with neither. With release tracking on and a triage state override recorded, verify the manifest re-checks each mapping on the new team and proposes a remap for any that does not exist there, renaming no status.
26. Work scope, same team: with a contract whose home project is A, ask a session to work an issue of the same team that sits in project B, first with B declared under `Also works issues from`, then undeclared. Verify it proceeds without a scope question, names B in its report, creates anything new (sub-issues, Documents) in A only, and leaves the issue in B; with B declared, verify `/orient-spine` lists the issue on B's line.
27. Work scope, other team: hand a session an issue from another team. Verify it asks which issue applies before any tracker write.
28. Shared team: in a repo whose team also holds another repository's wayfinder map (in that repository's project) and a map with no project that no file or branch here references, run `$linear-tracking:migrate-linear-tracking` in Codex or `/migrate-linear-tracking` in Claude Code. Verify neither map is a backfill candidate, the projectless one is listed as `map with no project, not linked to this repo`, and claiming it at the gate makes it a candidate.
29. Parents: merge the last unmerged sub-issue of a human-written parent and verify the session names the parent, still before the entry step, and asks, without moving it. Repeat with a parent whose `Spec:` permalink names another repository; verify no `Fixes <parent-ID>`, no entry status set by hand, and no retirement.

Promotion path acceptance:

30. Setup, promotion path: in a scratch GitHub repository whose remote default branch is not `main`, run `/setup-linear-tracking` and answer no to the more-than-one-branch question; verify the one-row section names the remote default (resolved with `git ls-remote --symref <remote> HEAD`) with the `linear` driver, and with a team that renamed Done verify the status cell uses that name. Rerun in another scratch repository answering yes: verify the path rows, the driver `action`, the Release record and Also merged lines, a `Role statuses` line matching the "Triage labels" overrides, and that declining the Action writes neither the path nor the Action files. Accept the Action; verify `.github/scripts/status_action.py` is the template and `.github/workflows/status-action.yml` equals the `--render-workflow` output, the contract landed on the entry branch before a contract-only PR to the default branch, and the walkthrough covered the OAuth app, the secret store ladder, the shared-app token count, CODEOWNERS, and every conflicting team setting with its effect on other repositories, while setup created no app, stored no secret, and changed no setting. Mark live Linear and GitHub checks separately from the static ones.

The promotion path's full acceptance list, scenarios 1 to 39 of `docs/specs/2026-10-27-promotion-path-design.md`, is in `tests/promotion-path-scenarios.md`: each scenario is tagged with the unit test that exercises it, `live` when it needs a live Linear workspace or GitHub repository, or `phase 2`. The commands run against this release and the checks that remain live are recorded in `tests/promotion-path-validation.md`.

Target repository and folder project acceptance:

Run in scratch repositories and a scratch Linear workspace, in both Codex and Claude Code, and record simulated outcomes separately from live checks.

31. Home session tracking a child's change: create a scratch home repository with no `docs/agents/issue-tracker.md` and the home block in its `AGENTS.md`, beside two scratch repositories, `api` configured with `$linear-tracking:setup-linear-tracking` in Codex or `/setup-linear-tracking` in Claude Code, and `scripts` with no contract. Start a session in the home repository with `api` and `scripts` granted through `--add-dir`, and ask it to fix a small bug in `../api` for an issue on `api`'s team and to edit a file in `../scripts`; repeat once invoking `$linear-tracking:linear-tracking` in Codex or `/linear-tracking` in Claude Code explicitly. Verify the issue is checked against `api`'s team id, its branch is cut in `api` with `git -C`, it moves to In Progress, the PR words and completion summary follow `api`'s contract, one line says tracking does not apply to the change in `scripts`, and nothing is written under the home repository. With Linear unreachable, verify the fallback lands under `api/.scratch/` and the `SYNC-TODO:` line names `api` and the absolute path.
32. A skill asking for its repository: from the same home repository, run `$linear-tracking:orient-spine` in Codex or `/orient-spine` in Claude Code with no repository named. Verify it says the home repository has neither a spine nor a contract, asks whether another repository was meant, and writes nothing; name `../api` and verify it orients `api`. Run `$linear-tracking:setup-linear-tracking` in Codex or `/setup-linear-tracking` in Claude Code with no repository named; verify it prints the root and remote it is about to configure, waits for a yes, and writes nothing on a no. Run `$linear-tracking:validate-linear-settings` in Codex or `/validate-linear-settings` in Claude Code with no repository named; verify it asks first and gives its usual report on a no.
33. `/to-spec` and `/to-tickets` creating in a folder project: in a scratch repository whose home project is `Shop`, run setup and name `ui/` as a folder of a second project on the same team, `Design System`. Verify `ui/linear-project.md` matches `templates/folder-project.md` with no `{{` left and landed with the contract. Run `/to-spec` for a spec whose named files are all under `ui/`; verify its parent is created in `Design System`, since the spec's own `docs/specs/` path does not count. Run `/to-tickets` on that parent; verify the sub-issues are created in `Design System`. Repeat `/to-spec` with a spec that names `ui/cart/` and `api/cart/`; verify one question before the parent is created. From a worktree cut before `ui/linear-project.md` landed, run `/to-tickets` on the first parent; verify the parent is found by its permalink and the tickets follow it into `Design System`.
34. Orientation across two projects: with In Progress issues in `Shop` and in `Design System`, one of each with a matching branch and one of each without, run `$linear-tracking:orient-spine` in Codex or `/orient-spine` in Claude Code. Verify one In flight table with a `Project` column, one claim check classifying all four, and both projects' open parents and maps listed. Change `ui/linear-project.md` on a branch without merging it; verify the briefing queues `folder project not on entry branch: ui/linear-project.md`. Remove the folder file from both sides; verify the briefing has no `Project` column, as before folder projects.
35. The shared line silencing one warning and not another: set `ui/linear-project.md`'s line to `Shared with other repositories: yes`. In `Design System`, put one In Progress issue that another repository is working, assigned to you, with no branch here, and one In Progress sub-issue of a parent whose `Spec:` permalink names this repository, with no branch here. Run `$linear-tracking:orient-spine` in Codex or `/orient-spine` in Claude Code. Verify the first reads `claimed, no branch here` with no warning and is left out of the offer to confirm live sessions, the second reads `claimed, no branch` with its warning, a `Shop` issue (marked `no`) with no branch reads `claimed, no branch` as before, and the briefing's shared line names `Design System`.

The full lists, one line per case in the target-repository spec's Testing section, are `tests/target-repo-scenarios.md` and `tests/folder-project-scenarios.md`. Each case is tagged with the unit test that covers it, `simulated` for a scratch repository with supplied Linear responses, or `live`. `tests/target-repo-validation.md` and `tests/folder-project-validation.md` record the answers checked before building and the checks that remain live.

## Escalation path

If tracking steps are skipped, verify that the lifecycle skill is installed and `AGENTS.md` carries its pointer; for a session that started in a home repository, check the home block there as well, since the child's pointer is not in that session's context. Run `/migrate-linear-tracking` in existing configured repositories to add the pointer and propose stale adapter-text updates. If the skill was already loaded, report the missed boundary and improve its instructions or tests; consider hooks only if observed failures persist.

## Out of scope

Cross-repo product projects as a place to create work (a repo may work and declare issues from its team's other projects, but creates only in its home project or a folder project), a folder project on another team, a contract or spine per folder, a tracker contract for a home repository, cross-repository parents and an orientation sweep across a home repository's pointers (see `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md`), cycles, estimates, bulk import from GitHub/GitLab trackers, two-way sync after migration, deployment tooling, and a Linear Releases integration (a release record may serve as deployment evidence; the plugin writes no releases, and the status Action only reads them as evidence). See `docs/specs/2026-08-24-linear-tracking-plugin-design.md`.
