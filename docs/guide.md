# Guide

How BubbleMech Spine works, what it installs in a repository, and the steps a person takes by hand. The [README](../README.md) is the overview; `references/` holds the rules the skills follow, and paths below are relative to the repository root.

## Repository layout

| Path | What it is |
|---|---|
| `references/fundamentals.md` | The framework-agnostic invariants every binding and the lifecycle skill honor, plus activation and escalation guidance |
| `references/pr-review.md` | Required automated PR review: discover workflows, verify the current revision, address findings and recheck after fixes |
| `references/graphql.md` | GraphQL recipes for sessions without Linear MCP tools. A session with the plugin reads this copy in every repository; setup copies it unchanged to `docs/agents/linear-graphql.md` for sessions without the plugin |
| `references/settings-validation.md` | Read-only GraphQL audit queries, the read-only `gh api` repository property reads, expected settings, and evidence rules |
| `references/target-repo.md` | Resolving the repository a piece of work belongs to, the command forms that run against it without a `cd`, the landing check, the id rules, and each skill's opening step |
| `references/folder-projects.md` | Folder projects: the `linear-project.md` file, which copy applies, the project for a path, where a new item is created, and what the shared line narrows |
| `references/cross-repo.md` | Cross-repository parents: the lead and its parent, the `Lands in:` line, creating a ticket for a member and its fallback, order across repositories, PR words and branches, whose issue it is, placement, listing another repository's status, and the edit set's clauses |
| `references/coordination.md` | Session coordination: standing authority, what always stops for a person, shared-resource leases, local resources, the task brief and result, the contract section's lines, and the lease script's source |
| `references/contract-upgrade.md` | Upgrading an installed tracker contract's text: the block grammar, the default rule that proposes every block a contract lacks or holds in an older wording, the upgrade map and the feature sets |
| `docs/examples/` | Example contract excerpts for a simple repository and Powertrain, plus the Powertrain release-tracking migration plan |
| `templates/issue-tracker.linear.md` | The Linear tracker contract, in the `docs/agents/issue-tracker.md` role that mattpocock-skills' tracker-aware skills read |
| `templates/wayfinding-section.linear.md` | The "Wayfinding operations" section binding `/wayfinder` to Linear; instantiated at the tracker contract's `WAYFINDING-SECTION` marker when the repo opts in |
| `templates/spine.md`, `templates/spine-log.md`, `templates/spine-block.agents.md` | The project spine shapes: ID-stable statements, the append-only amendment log, and the generated AGENTS.md excerpt |
| `templates/spine-section.linear.md` | The "Spine" section of the tracker contract: read-only rule, amendment triggers, branch-as-claim convention, staleness window; instantiated at the `SPINE-SECTION` marker by `setup-spine` |
| `templates/coordination-section.linear.md` | The "Coordination" section of the tracker contract; instantiated at the `COORDINATION-SECTION` marker by setup, or by migration, when the repository opts in |
| `templates/agent-lease.sh` | The lease script, copied unchanged from harness-plugin; installed in an opted-in repository as `scripts/agent-lease.sh` by default |
| `templates/validate-spine.py`, `templates/spine-merge-queue.yml` | Installed in consuming repositories as the required spine PR/merge-queue check |
| `templates/validate-spec-freeze.py`, `templates/spec-freeze.yml` | Installed in consuming repositories as `.github/scripts/validate-spec-freeze.py` and `.github/workflows/spec-freeze.yml`: the spec freeze check, which fails a pull request that edits a spec's frozen region |
| `templates/status_action.py`, `templates/status-action.yml` | Installed in consuming repositories as `.github/scripts/status_action.py` and `.github/workflows/status-action.yml`: the status Action that keeps issue statuses true to Git along the promotion path |
| `skills/linear-tracking/` | Tracks start, wait for input, resume, and completion using the repository's tracker contract |
| `templates/tracking-block.agents.md`, `references/install-tracking-pointer.md` | The AGENTS.md tracking pointer and rules for installing it while preserving existing instructions and spine blocks |
| `templates/home-block.agents.md` | The optional home pointer, which you copy into a home repository's `AGENTS.md`; no skill installs it |
| `templates/folder-project.md` | The folder file, rendered to `<folder>/linear-project.md` by setup, or by migration when asked, to name a folder's project |
| `scripts/contract_upgrade.py` | Run by migration from the plugin, never installed: `diff` lists a contract's text differences from the current templates, `apply` writes the approved ones, and `record-wordings` updates the known-wordings list; `graphql-copy` tells whether an installed `docs/agents/linear-graphql.md` is missing, current, an earlier revision nobody edited, or unrecognised, and `record-graphql` lists the current reference |
| `scripts/known-graphql.txt` | The hash of every committed revision of `references/graphql.md`, which `graphql-copy` reads to tell an installed copy nobody edited from an edited one |
| `scripts/known-wordings.txt` | The hashes of every wording any template revision had for a block, which `diff` reads to tell an older template wording from a local one |
| `skills/setup-linear-tracking/` | The setup skill: provisions Linear, instantiates the template into a repo |
| `skills/migrate-linear-tracking/` | The migration skill: inventories existing tracking (hand-rolled Linear adapters, superpowers plans/specs, `.scratch` tickets) and brings approved work into Linear; proposes the current contract text from the upgrade map in `references/contract-upgrade.md` |
| `skills/validate-linear-settings/` | Explicit settings audit: contract drift, auto-close, Git attachment format, branch structure, and PR automations |
| `skills/setup-spine/` | Ratifies a repo's project spine: introspects, interviews, writes the spine files and AGENTS.md block, wires the tracker contract |
| `skills/orient-spine/` | Prints a session briefing: stable statements plus open efforts, open maps, claim status per In Progress issue, recent amendments and retirements, plus work led elsewhere and blocked across repositories; can sweep the repositories a home repository points at into one briefing. Writes nothing |
| `skills/amend-spine/` | The spine's only writer: applies changes, bumps the version, appends the log entry, regenerates the block, commits the spine files alone |
| `skills/coordinate-sessions/` | The coordinator: takes the repository's one coordinator seat, briefs a worker session per ready issue, checks each result against GitHub and Linear, and reports |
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

The same workflow runs on `pull_request` and `merge_group`; it needs no plan-specific variant. Keep review required for changes to the gate files. Until the applicable rules in [Spine merge gate](../references/fundamentals.md#spine-merge-gate) are verified, `amend-spine` leaves amendments pending. Migration separately proposes gate-file changes and an edit to installed Spine sections that still require a queue unconditionally, preserving custom text and declined edits.

### Spec freeze check

A spec's sections are frozen while its work is in flight: only the header block above the first `##` heading and the `## Deviations` section change. Setup installs `.github/scripts/validate-spec-freeze.py` and `.github/workflows/spec-freeze.yml`, and migration proposes them for existing repositories. The workflow runs on `pull_request` and `merge_group` and fails when a change edits the frozen region of a `docs/**/specs/*.md` file that already exists on the base branch; new and deleted specs pass, so publishing and retirement are unaffected, and a renamed spec is compared with its old path. The script runs from the base branch's copy, so a pull request cannot change the check it is held to. It needs no secret and no Linear access. It is advisory until an administrator requires the `validate-spec-freeze` job on the entry branch. The check cannot see when a spec's parent issue was created, so it treats a spec as frozen once it is on the base branch; revise a spec in the pull request that adds it. When a spec already on the base branch needs revising before its parent issue exists, the check fails and an administrator merges past it; that is the override, and it is why the job is left for an administrator to require. Retirement's frozen-region check still runs, since a direct push bypasses the workflow.

### Completion scope

Every issue completes at one of two scopes. Implementation scope, the default, completes when the verified change merges and required review passes; source-only, documentation, and tooling work need nothing more. Release scope, declared by the `scope:release` label when a repository opts in, completes only when the change is deployed to its final target and accepted there. The contract's "Completion scope and release stages" section maps suggested stage names (Ready for Dev, Dev Acceptance, Ready for Production, Production Acceptance) to the team's own non-completed statuses, any subset in order; a release-scope issue records each stage's entry evidence (artifact and target for a deployment, acceptor and what was checked for an acceptance) in its description, and its stage is read from that evidence, never from a merge, a green run, or a status. Implementation PRs use `Fixes` and `Part of` as before; release-scope issues are referenced with `Related to`, because [Linear's PR automation](https://linear.app/docs/github) is a team and target-branch setting that cannot tell scopes apart and applies non-closing words to pre-merge statuses. Release transitions are manual with evidence, with or without the integration. Setup offers release tracking once; migration proposes the section as a separate edit and labels only open issues the user picks; validation checks the label, stage categories, auto-close, and automation landing in stages. Open release obligations appear in `orient-spine`'s briefing, which needs a spine; without one they surface through each release-scope issue's completion summary and the retirement preface. See `docs/specs/2026-10-22-completion-scopes-design.md` and `docs/examples/`.

The `linear-tracking` skill applies the contract at start, when waiting for input, on resume, and at completion. It rereads current state, respects human changes and workflow exceptions, and checks existing comments before completing or retrying an uncertain write. Setup installs a short tracking pointer in `AGENTS.md` even when no spine is wanted; migration proposes it for existing repositories. This is agent guidance, not a runtime hook or guaranteed enforcement.

The project is the repo's home: every issue, retired-spec Document, wayfinder map, and spine back-link the plugin creates goes there, unless a folder project receives it or it follows this repository's to-spec parent. The team is the work scope: a session may work any issue in the configured team, whatever project it sits in, and names that project in its report when it is not one of this repository's projects; an issue from another team still stops for a question. The contract's optional `Also works issues from` line declares the team's other projects a repo regularly takes work from (setup offers the list; migration proposes it). `orient-spine` adds one line per declared project with its open issues assigned to you or with an active branch here, and `validate-linear-settings` checks each declared project is live on the team. The list is a hint, not a gate; nothing is created in those projects.

A folder can name one more place to create. A `linear-project.md` at the root of a folder, tracked by Git and opening with `# Linear project for this folder` (`templates/folder-project.md`), names a project of the same team where that folder's new work is created; "this repository's projects" means the home project plus every folder project. An existing issue keeps its project; children follow their parent when the parent is this repository's, and go to the home project otherwise; new top-level work goes to the project you name, else by the paths the work will change, and mixed paths or none (always the case for a map) get one question before the write. A repository with no folder file creates in its home project with no question, as before. A to-spec parent is found by its `Spec:` permalink on the team, wherever it sits. Setup offers folder projects and never infers them; migration adds one when you ask and never moves an issue. Orientation lists every project of this repository with a `Project` column, the status Action lists them all, and `validate-linear-settings` checks each folder file. Each project also carries a `Shared with other repositories` line: `yes` says other repositories create there too, so orientation reads an In Progress issue there with no branch here as `claimed, no branch here` without a warning unless something on it names this repository, and the status Action follows an approved parent there only when it sees this repository's work on it. `references/folder-projects.md` has the rules.

For PR-backed work, the lifecycle also follows repository-required automated reviews, including GitHub Actions. It reads results and findings for the current revision, addresses valid feedback, and checks again after fixes. Machine waiting stays in the review flow; unresolved human decisions use Needs Human. Completion evidence is updated in the same summary. This procedure does not install a background watcher or grant merge permission.

Invoke it directly with `$bubblemech-spine:linear-tracking` in Codex or `/linear-tracking` in Claude Code. Repository settings stay in the tracker contract. A configured repo can use this skill with any planning or implementation framework.

### Team and project

The project is the key. Setup and migration find the repo's project first and derive the team from it (`project.teams`; a project on several teams asks which), and the contract records both so sessions need no lookup. When Linear moves a project to another team, the project id survives but the contract's Team line goes stale: `validate-linear-settings` reports it as `FAIL` under `Team / project`, and `migrate-linear-tracking` proposes the corrected line. Run `$bubblemech-spine:migrate-linear-tracking` in Codex or `/migrate-linear-tracking` in Claude Code after a team move.

### Home repositories

A home repository is one a session starts in to change other repositories by path: it holds shared instructions and pointers, and each repository it reaches keeps its own history, remote, `AGENTS.md`, and tracker contract. The home repository holds no contract and needs none. Every skill works against the target repository, the one a piece of work belongs to, not the directory the session started in: Git as `git -C <target root>`, files by absolute path, `gh` with `-R <owner>/<name>` (and `gh api` with the repository in its path), never after a `cd`. A change in a repository without `docs/agents/issue-tracker.md` is untracked, and the report says so in one line; that says nothing about the other repositories the session works in. `references/target-repo.md` has the rules.

**One target per run.** Each skill works on one repository per run: the one you name, by path or by a name the session can resolve to exactly one path; else the repository whose contract or lifecycle step started the run, such as a contract's Spine section sending a session to `orient-spine` or `amend-spine`; else the session's repository. Setup prints the root and remote it is about to configure and waits for a yes, so a home repository is never configured by accident, and migration names them at the top of its manifest. `validate-linear-settings`, `setup-spine`, and `amend-spine` ask whether another repository was meant when the session's repository has no contract; `orient-spine` offers two answers there: name one repository, or sweep. Skills that write work on one target per run; `orient-spine` can sweep, reading several and writing to none (below). From a home session, name the repository: `$bubblemech-spine:orient-spine ../api` in Codex or `/orient-spine ../api` in Claude Code.

**Cross-repository specs.** A spec for a change across several repositories lives in one of them, the lead repository: the one where `to-spec` runs. As a rule of thumb, pick the furthest-upstream repository that changes (the protocol repository for a protocol change), otherwise the repository where acceptance is shown; the plugin never picks a lead and never moves a spec between repositories. The parent is the lead's ordinary to-spec parent. Each ticket is created by the rules of the repository it lands in, as a sub-issue of that parent, and carries one description line naming that repository, `Lands in: https://<host>/<owner>/<name>`. Order across repositories is the `blocks` relation; every PR names its own ticket and never the parent; a deviation found in a member is recorded in the lead's spec; and the lead retires the spec once every ticket has merged or been canceled, wherever it lands. `references/cross-repo.md` has the rules.

**The sweep.** `orient-spine` can read several repositories in one run and print one merged briefing: the repositories the home repository's own instructions point at, each read as its own target with its own contract, ids, and `git -C`. It starts when you ask for it from any session, naming the repositories or saying "the repositories this one points at", or when `orient-spine` runs in a repository with neither spine nor contract and you choose the sweep; in a home repository with the home block and nobody to answer, it sweeps. It writes nothing anywhere. Run `$bubblemech-spine:orient-spine` in Codex or `/orient-spine` in Claude Code from the home repository.

**A Linear initiative** over the same projects gives people in Linear the roll-up across repositories. The plugin neither reads nor writes initiatives.

**The home block.** A child's `AGENTS.md`, and the tracking pointer in it, is not in a home session's context. Codex builds its instruction chain once, from the repository root down to the directory the session started in, and reads nothing below or beside it; Claude Code reads `AGENTS.md` only when no `CLAUDE.md` sits in the working directory or above it. To route a home session to each reached repository's contract, copy `templates/home-block.agents.md` into the home repository's `AGENTS.md`; setup and migration do not install it:

```markdown
<!-- linear-tracking-home:begin -->
## Linear tracking in repositories reached from here

Before starting or resuming implementation or release work, publishing a spec or tickets, triaging, or wayfinding in any repository reached from here, read that repository's `docs/agents/issue-tracker.md` and, when it names Linear, follow it against that repository, use the `linear-tracking` skill there, and name that repository when running any other skill of the bubblemech-spine plugin.
<!-- linear-tracking-home:end -->
```

The block carries no team, project, or setting, so the home repository still holds no tracking state. The tracking pointer's caveat applies to it too: Claude Code loads `AGENTS.md` natively only from v2.1.277, and a `CLAUDE.md` shadows it, so a home repository with a `CLAUDE.md` puts the block there or imports `@AGENTS.md` from it. Check it with `/memory` in a session started in the home repository; check a child's tracking pointer in a session started in that child.

**Outside frameworks.** `to-spec`, `to-tickets`, `triage`, and `wayfinder` find the contract through a block in the session's instruction files and a relative path. How they find one from a home session is theirs: without the home block they look in the working directory and find none, or resolve the path in the home repository. The home block, and the contract's sentence that its paths and commands name its own repository, are all this plugin can do for them.

**Where the plugin must be enabled:** at user level, or in the home repository, in both agents. A plugin enabled only in a child's project settings is not loaded by a session that starts in the home repository, which then has no lifecycle skill to run. A repository outside the session's directories is granted before work starts, with `--add-dir` in either agent or the agent's configuration; a refused write is reported and never worked around, and the `git -C` form may ask for approval where an allow rule written for plain `git` does not match.

## Invoking skills

The same skills are available in both agents. Use `$bubblemech-spine:skill-name` in Codex and `/skill-name` in Claude Code; the examples in this guide use Claude Code's slash notation. Setup, migration, spine setup, settings validation, and session coordination are explicit-only in Codex through their `agents/openai.yaml` invocation policies. Their instructions also require a user request in both agents; settings validation and session coordination additionally disable model invocation in Claude frontmatter.

To install from a local checkout, add the checkout's path as the marketplace: `/plugin marketplace add /path/to/bubblemech-spine` in Claude Code, or `codex plugin marketplace add /path/to/bubblemech-spine` in Codex, then install as the README shows.

## Prerequisites

Both agents need Linear MCP tools in the session, or a Linear personal API key exported. The key's variable is `LINEAR_API_KEY` unless the contract's `API key variable` line under "Where issues live" names another; a personal key belongs to one workspace, so a developer with two workspaces gives each repository's contract its own variable name. The line holds a plain environment variable name, never a key, and every developer on that repository exports the key under that name. This plugin packages skills, templates, and references; configure Linear access separately. Install any framework skills you want to use (such as `to-tickets` or `wayfinder`) separately as well. The mattpocock-skills binding was last checked against mattpocock-skills 1.3.2 plus the unreleased changes on its `main` branch through 2026-11-27.

Settings validation needs an authorized tool that executes read-only GraphQL or an existing API key in the contract's variable; ordinary MCP issue tools may not expose settings. Without permitted GraphQL access, it reports local checks and leaves live settings unverified.

Migration's contract-text step needs `python3` 3.10 or later; without it, migration reports the contract text as not compared.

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

Run migration in a repository before it leads a cross-repository spec. Skills outside this plugin follow the installed contract: until its cross-repository text set is installed, a lead's `to-tickets` creates every ticket by the lead's rules, and its last PR still says `Fixes <parent-ID>`, which can close the parent while a member's ticket is open. The audit's `Cross-repository text / contract` row fails such a lead once a migrated member's run has written a `Lands in:` line under its parent.

## Validating settings

Run `$bubblemech-spine:validate-linear-settings` in Codex or `/validate-linear-settings` in Claude Code to compare a configured repository with live Linear settings. The audit works with fresh and existing tracker contracts; it reads its queries from the plugin and does not require updating the repository's copied GraphQL recipes.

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

**Teams beyond the configured one.** The app must also read every team a cross-repository parent's tickets sit on, in a lead, and every team a blocker of this repository's issues sits on. The Action reads a parent's sub-issues and an issue's blockers wherever they sit, and one its token cannot read is skipped, so a parent can move, or Ready for Dev be recorded, while that ticket is open (`references/cross-repo.md`, "Order across repositories"). The session that creates such a ticket or edge reports `SYNC-TODO: grant the status Action's app in <repository> access to team <KEY>`, and the audit's `App reach / status Action` row names each team, as `UNVERIFIED`, since no read returns the app's teams. To add a team, a workspace admin repeats step 2's install with this repository's own team and every named team selected. Its own team is selected again because what a repeat does to the first selection was not run (`tests/cross-repo-validation.md`).

### Secret

Store the app's client ID and secret as `LINEAR_CLIENT_ID` and `LINEAR_CLIENT_SECRET` in the most restricted store the repository's plan offers, and record the choice on the contract's `Secret store` line:

1. an environment secret (`environment <name>`) whose deployment policy allows only the path branches, the default branch, and release tags;
2. otherwise an organization secret (`organization`) shared to selected repositories;
3. otherwise a repository secret (`repository`).

Anyone with write access to the repository can read the secret through a workflow, so its reach is the team access granted to the app.

## Coordinating sessions

Use this when several agent sessions work one repository at once. It is opt-in: setup asks, defaulting to no, and migration offers it to a repository already configured. Opting in writes a `## Coordination` section in the tracker contract and installs the lease script, `scripts/agent-lease.sh` by default. The section applies to every session in that repository, with or without a coordinator:

- **Standing authority:** the grants you record, so a session does not ask again for what you already allowed. Some actions, such as a deployment, still ask unless the contract's `### Standing authority` list names the exact action and target; an `Authority:` line on an issue never covers them.
- **Shared resources:** things only one session may use at a time, such as migration numbering or a staging target. A session takes a lease before it touches one. A lease whose "Hold until" is a merge protects only when a session merges the pull request, because the session checks its lease immediately before merging. A pull request merged by hand, by auto-merge or by a merge queue is not checked: look at the entry branch for a clash first, or give the merge grant.
- **Local resources:** your rule for ports, database names, and the like, so that two worktrees do not collide.

Run `$bubblemech-spine:coordinate-sessions` in Codex or `/coordinate-sessions` in Claude Code to have one session brief a worker per ready issue and check what comes back. Without the section it stops with one line, and other sessions behave as before. `references/coordination.md` has the rules.

### Releasing a stuck lease

A lease nobody heartbeats runs out by itself at its TTL. To clear one sooner, list the leases, find the session that holds the stuck one, and make sure it is no longer working and that the work the lease guards (a deploy, a merge) is not still in progress: the "Hold until" cell of that resource's row in the section's "Shared resources" table says when release is safe. Releasing a lease too early lets a second session use the resource. Then release it:

```bash
"<target root>/<lease script>" -C "<target root>" list
"<target root>/<lease script>" -C "<target root>" release resource:<name> <holder>
```

`<target root>` is the repository, `<lease script>` is the path on the section's `Lease script` line, and `<holder>` is the holder `list` shows for that name. For a resource the holder is an issue ID, such as `ENG-142`, not a session. `list` prints tab-separated columns with no headings; the last two are the worktree the lease was taken from and the note left with it, which is where to look for the session. The coordinator's seat is the name `resource:coordinator`. The leases live in `agent-leases` under the repository's git common directory.

### One clone, one machine

A lease covers one clone on one machine. Every worktree of that clone sees it; another clone, another machine, or a cloud session does not. Run work that needs a shared resource in a worktree of the same clone.

### When a sandbox refuses the script

The script writes under the repository's git common directory, which a sandboxed session in a linked worktree may not be allowed to do. Allow writes there, or tell the session it is the only one and may go on. The directory must be on a filesystem with hard links.

### Repositories that also use harness-plugin

Both plugins use the same lease directory, so each sees the other's leases. A session started with a harness role takes a shared resource through harness-plugin's own script, not this plugin's copy.

### CI practices worth having

The plugin installs nothing for these and changes no CI:

- cancel superseded runs for each PR, so that a new push does not wait behind the old one;
- name databases and ports for each run, so that concurrent runs do not collide.

## Escalation path

If tracking steps are skipped, verify that the lifecycle skill is installed and `AGENTS.md` carries its pointer; for a session that started in a home repository, check the home block there as well, since the child's pointer is not in that session's context. Run `/migrate-linear-tracking` in existing configured repositories to add the pointer and propose stale adapter-text updates. If the skill was already loaded, report the missed boundary and improve its instructions or tests; consider hooks only if observed failures persist.

## Out of scope

Cross-repo product projects as a place to create work (a repo may work and declare issues from its team's other projects, but creates only in its home project or a folder project), a folder project on another team, a contract or spine per folder, a tracker contract for a home repository, cycles, estimates, bulk import from GitHub/GitLab trackers, two-way sync after migration, deployment tooling, and a Linear Releases integration (a release record may serve as deployment evidence; the plugin writes no releases, and the status Action only reads them as evidence). See `docs/specs/2026-08-24-linear-tracking-plugin-design.md`. For cross-repository parents and the home sweep, a system repository, a cross-repository or initiative-level spine, a spec that moves between repositories, one issue spanning repositories under a cross-repository parent, and a sweep that writes anything stay out of scope (see `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md`).
