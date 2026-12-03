# Issue Tracker: Linear

Issues for this repo live in Linear. This file is the tracker contract that tracker-aware skills (mattpocock-skills' `to-spec`, `to-tickets`, `triage`, `implement`, `implement-spec`, `code-review`, and `wayfinder`, the last through its Wayfinding operations section) follow; work-time conventions apply to every session that touches these issues. Use the `linear-tracking` lifecycle skill at start, when waiting for input, on resume, and at completion; this contract supplies its repository-specific settings and workflow exceptions. Every path and command in this file is relative to this repository's root and names this repository, whatever directory the session started in; the plugin reference `references/target-repo.md` says how to run them from elsewhere without a `cd`.

## Where issues live

- Team: `{{TEAM_KEY}}` (id `{{TEAM_ID}}`)
- Project: `{{PROJECT_NAME}}` (id `{{PROJECT_ID}}`); both values are required. A config reading `none` here predates the project rule: make no Linear write of any kind (no issue, comment, Document, map, or backfill), skip retirement, as when Linear is unreachable, so no spec or plan file is deleted without its Document, and tell your human partner to run `/migrate-linear-tracking` first (that run is the repair and is not bound by this rule)
- Shared with other repositories: `{{PROJECT_SHARED}}`
- Also works issues from: {{EXTRA_PROJECTS}}
- GitHub integration installed: `{{GITHUB_INTEGRATION}}`
- Repository property: team `{{TEAM_PROPERTY}}`, project `{{PROJECT_PROPERTY}}`: names of optional GitHub repository custom properties (`none`: not used). Only setup, migration, and `validate-linear-settings` read them, as a default and a cross-check for the values above; Linear wins when they disagree, and no work session reads GitHub for them

The team is derived from the project: it is the project's team in Linear, recorded here so sessions need no lookup. Setup and migration derive it, and `validate-linear-settings` checks it against the project's teams; after a team move, `migrate-linear-tracking` proposes the corrected Team line.

Trust these values; do not probe Linear to rediscover them.

The project is this repo's home: every issue, sub-issue, retired-spec Document, wayfinder map, and spine back-link this repo creates goes there, unless a folder project receives it or it follows this repository's to-spec parent. "This repository's projects" means the home project plus every folder project. The team is the work scope: any issue in the team may be worked, whatever project it sits in; when it is not one of this repository's projects, say so in your report. `Also works issues from` (`none`, or project names and ids) lists the team's other projects this repo regularly takes work from, so orientation and `validate-linear-settings` expect them; it is a hint, not a gate, and nothing is created in those projects. `Shared with other repositories` is `yes` when other repositories also create in the home project; anything other than `yes` reads as `no`.

**Which project a new item goes to.** A repository with no folder file, where the stale-copy check below prints nothing, creates new work in its home project, or beside its own to-spec parent, with no question. A folder file is a `linear-project.md` at the root of a folder, tracked by Git (list them with `git ls-files ':(glob)**/linear-project.md'`), whose first non-blank line is `# Linear project for this folder`; it names one more project of the same team, with its own shared line, where that folder's new work is created. The project for a path is the one named by the folder file whose folder is the longest prefix of the path (a path not created yet goes by its nearest existing ancestor); none means the home project. A folder file at the repository root, inside another folder file's folder, or whose Project line does not parse or holds placeholders is invalid: before creating work under its folder, report the file and ask which project applies. Always pass the project explicitly at creation; a create Linear rejects because of the project is reported and asked about, never retried in the home project.

- **An existing issue keeps its project.** Nothing is inferred from the files a change touches, and no issue is moved on an inference.
- **Children follow their parent:** a sub-issue, a `to-tickets` ticket, or a wayfinder child goes to its parent's or map's project when that is one of this repository's projects, or when the parent is this repository's to-spec parent, wherever it sits. The approved plan may name another of this repository's projects for one ticket. Under any other parent, children go to the home project.
- **New top-level work** (a to-spec parent, a standalone ticket, a map) goes to the project your human partner names, by project or by folder. Otherwise it goes by the paths the work will change, as the request, spec, or plan names them; the spec file itself and other tracking files (`docs/specs/`, `docs/plans/`, `docs/agents/`) do not count. All under folders of one project: that project. All outside every folder: the home project. Mixed, or none (always the case for a map): one question before the write; with nobody there to answer, create in the home project and report `SYNC-TODO: confirm project for <ID>`. The directory the session started in is evidence, never authority.
- **Stale-copy check:** before creating top-level work, a map, or a sub-issue under a parent that is not a to-spec parent, run `git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'` when that remote-tracking ref exists (`<remote>` is the remote this repository's PRs are opened against, by its URL: usually `origin`, the upstream one in a clone of a fork. With no remote, skip the check; when several fit, or none of those present does, ask which, once per work tree. The entry branch is the first row of "Promotion path", or the remote's default branch as `refs/remotes/<remote>/HEAD` names it; with neither, skip the check). A `D` or `M` line means this copy may be behind: say so and ask which project applies. For an `A` line, run `git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>`: no output means this branch adds the file, which applies as written; a commit means the entry branch has since removed it, so ask as for `D`; ask too when the path printed inside double quotes (Git escaped it, so it cannot be passed on as printed) or the command fails. With nobody there to answer, a line that asks sends the item to the home project, with `SYNC-TODO: confirm project for <ID>` in the report, only when it bears on the item: top-level work with a path under the line's folder or with no paths, or a sub-issue whose parent's project is not one of this work tree's projects when the line is a `D`. Any other item goes where these rules give. For the remote, run the check against each remote that has the ref and take a line from any of them as raised.

The plugin reference `references/folder-projects.md` has the detail, including what a shared project narrows.

## How to talk to Linear

Try in order; never silently drop tracking:

1. Linear MCP tools available in the session: use them.
2. No MCP but `LINEAR_API_KEY` is set: use the GraphQL API via curl. Exact queries and mutations: `docs/agents/linear-graphql.md` (read it before your first call).
3. Neither, or Linear unreachable mid-task: tell your human partner, fall back to local ticket files under this repository's `.scratch/<feature-slug>/issues/` after confirming Git ignores that path (`git check-ignore -q`; when it does not, write the files anyway, stage nothing, and say so), record each file's intended project as a `Project: <name> (id <id>)` line, and leave a `SYNC-TODO:` line naming this repository and the absolute path in your final report so the tickets get uploaded when access returns.

Work is never blocked on Linear availability.

## Triage labels

The five canonical triage roles map to Linear labels of the same name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. If this team uses different label or state strings (for example an existing `Blocked` state mapped to Needs Human), they are listed here as overrides:

- (no overrides)

## Referencing and reading issues

- An issue reference is a Linear identifier (`ENG-142`) or a Linear issue URL. A bare `#<n>` is a GitHub issue or PR number, not a Linear issue.
- When a skill says "fetch the relevant ticket" or is handed a ticket reference, read the issue's title, description, state, labels, parent, blocking relations, and comments: MCP issue reads, or the issue-by-identifier and lifecycle-read recipes in `docs/agents/linear-graphql.md`.
- To find the issue behind a branch or a diff (as `code-review` does), use the identifier in the branch name and the `Fixes <ID>` / `Part of <ID>` lines in commit messages or the PR description.
- External pull requests are not a triage surface here; `triage` works Linear issues only.

## Publishing specs (to-spec)

When `to-spec` says to publish the spec, the spec becomes a committed repo file and the tracker gets a parent issue that links it; the issue never holds the spec itself. In order:

1. **Write the spec file** at `docs/specs/YYYY-MM-DD-<feature-slug>.md`. It opens with a header block, and `to-spec`'s template sections below it form the frozen region (see "Recording deviations"). `<Feature>` is reused as the parent issue's title and, at retirement, in the `Spec: <feature>` Document title.

   ```markdown
   # <Feature>

   Date: YYYY-MM-DD
   ```

2. **Spine walk**, when `docs/agents/spine.md` exists: publishing is this spec's approval, so follow the Spine section's spec-approval bullet before anything below. A contradiction with a `C` or `A` statement stops for your human partner; if it stays unresolved, add `Spine conflict: <ID> (unresolved)` to the header block and stop before step 3. A new project-level fact runs `amend-spine` with trigger `spec approved: <spec path>`; continue only after its PR merges. Skip when the repo has no spine.
3. **Commit the spec file alone** (`docs: add <feature> spec`) and land that commit on the entry branch (the first row of "Promotion path"; the default branch when the contract has no such section) before publishing: push it where the entry branch accepts direct pushes, otherwise open a PR containing only the spec file and wait for it to merge. Ticket branches start from the entry branch and append their Deviations entries to this file, so it must be there first. The landing commit is `git log -1 --format=%H origin/<entry branch> -- <spec path>` after fetching.
4. **Create the parent issue** in the project the rules under "Where issues live" give, titled `<Feature>`; when they ask a question and nobody is there to answer, create it in the home project and add `SYNC-TODO: confirm project for <ID>` to your report. The description is a summary of two to four sentences drawn from the Problem Statement and Solution, then the line `Spec: https://github.com/<org>/<repo>/blob/<landing sha>/<spec path>`; never paste the spec's sections. Apply the `agent` and `ready-for-agent` labels, self-assign, and leave it in Todo; when release tracking is on, "Completion scope at publishing" also applies to it, including its scope label, evidence block, and assignee rule. Create no sub-issues (`to-tickets` creates them under this parent) and no Document.

Creating the parent freezes the spec: until retirement only its header block and `## Deviations` section change, and the retirement baseline is the last commit before the parent's creation.

A **to-spec parent** is an issue on the configured team, in whatever project it sits, that carries the `agent` label, has no `Migrated from` provenance line, and has a description line starting `Spec: ` followed by a commit-pinned permalink to a file under `docs/specs/` of this repository (the URL's `<org>/<repo>` is this repository's `origin`, compared case-insensitively whatever the remote's SSH or HTTPS form or `.git` suffix); a parent whose permalink names another repository is that repository's to-spec parent, not this one's. When the names still differ only because the repository was renamed, transferred, or cloned from a fork, ask your human partner rather than guess either way. Every rule in this contract that names a to-spec parent means exactly such an issue. Any other parent, such as a migrated plan's parent or one a human wrote, is never moved, or treated as already walked against the spine, under these rules; the end of the Completion bullet ("Once your issue has merged ... of an implementation-scope parent that is not a to-spec parent") covers it instead.

- **Linear unreachable:** steps 1 to 3 still run. Add `SYNC-TODO: publish to-spec parent for <spec path>` to your report and create the parent when access returns.
- **Finding and reading a spec parent:** a skill can be handed a to-spec spec as its parent issue, its `docs/specs/` path, or a spec published earlier in the conversation. For a path, search the team's issues for it without regard to case (MCP issue search, or the spec-parent lookup in `docs/agents/linear-graphql.md`), read every page of results whichever tool runs the search, and keep the matches that are to-spec parents, whose permalink names this repository; with more than one, ask your human partner. `to-tickets` then creates its tickets under that parent, and `implement-spec` or `implement` works its sub-issues; `implement` works the parent itself when it has none, as upstream does for small specs. When no parent exists, the spec was never published: publish it first (steps 2 to 4), then continue. Read the spec at its repo path on your branch, which carries the Deviations recorded so far; the permalink shows the approved version.
- **Closing the parent:** this applies to an implementation-scope to-spec parent; a release-scope one completes only through "Completion scope and release stages" and is never listed with `Fixes`. Linear's parent auto-close is not relied on. Here a sub-issue means an implementation-scope one: a release-scope sub-issue is off the path, never merges by PR, and never holds the parent back. Work that merges the parent's last unmerged sub-issue moves the parent with it; re-read the sibling sub-issues when you compose the PR and again just before it merges, and if yours has become the last unmerged one, switch `Part of <parent-ID>` to `Fixes <parent-ID>` before merging. With GitHub integration, that PR lists `Fixes <parent-ID>` in place of `Part of <parent-ID>`; an `implement-spec` integration PR switches to it when its last ticket's `Fixes` line is added. Without integration, move the parent to the entry step's status right after that sub-issue (Done in a one-row path). A session that finds a to-spec parent still before the entry step with every implementation-scope sub-issue merged or canceled and at least one of them merged (for example, two final PRs that each said `Part of`) sets the entry step's status by hand, even with GitHub integration installed, because no PR remains to move it; when every implementation-scope sub-issue was Canceled, ask your human partner instead. A parent's evidenced step never exceeds the lowest step reached by an implementation-scope sub-issue that is not canceled, and a sub-issue that has not merged has reached no step, so a `Fixes <parent-ID>` PR that merges early does not carry the parent past an unmerged sibling; report it as `parent ahead of sub-issues: <ID>`. A to-spec parent worked directly, with no sub-issues, is an ordinary unit of work: its own PR lists `Fixes <parent-ID>` with GitHub integration, or it moves to the entry step's status at merge without it. Then retire the spec per "Retiring specs and plans".

## Publishing tickets (to-tickets)

- One Linear issue per ticket, created in dependency order (blockers first) so blocking edges can reference real identifiers.
- Blocking edges are native `blocks` relations: the blocker issue blocks the blocked issue. No relation means the tickets can run in parallel. Because the edges are native, ticket descriptions omit the `## Blocked by` section.
- If the source is an existing Linear issue, create each ticket as a sub-issue of it (`parentId` = the source issue), in the project the rules under "Where issues live" give for children; do not close or modify the parent. A to-spec spec handed over in any form (its parent, its `docs/specs/` path, or a spec published in this conversation) has its to-spec parent as the source, found per "Publishing specs (to-spec)"; never create standalone tickets for it.
- Every issue gets the `agent` label plus `ready-for-agent` (unless instructed otherwise); self-assign to the authenticated Linear user.
- An in-flight spec's single source of truth is its repo file: link a repo permalink from the parent issue. Never paste a spec into an issue description, and never copy an in-flight spec into a Linear Document; the Document is created only at retirement (see "Retiring specs and plans" below).
- **Completion scope at publishing:** when release tracking is on (see "Completion scope and release stages"), label a parent you create `scope:release` if the spec or acceptance criteria promise deployment, hosting, or user or client acceptance, give it a `## Release evidence` block listing its stages, and assign it to the release owner the section names or leave it unassigned (this overrides the self-assign rule above for release-scope issues). For an existing parent, propose the label and block instead of modifying it unasked. Implementation tickets carry no scope label.
- **Spine walk before publishing:** when `docs/agents/spine.md` exists, walk the approved spec's decisions against it first, per the Spine section's spec-approval bullet: a contradiction with a `C` or `A` statement stops for your human partner, and a new project-level fact becomes an `amend-spine` run with trigger `spec approved: <spec path>`. Skip when the repo has no spine, or when the source is a to-spec spec that already has its to-spec parent, since its spec was walked when it was published.

## Working conventions (every session)

- **Status flow:** Todo when published; In Progress when work starts. The rule for every route: never set a status ahead of its evidence. With GitHub integration installed, In Review comes from Linear via PR magic words (`Fixes <ID>` per completed issue, `Part of <parent-ID>` for an implementation-scope container). The merge status (the entry step's status; Done in a one-row path) comes from Linear's merge rule under the `linear` driver, or from the status Action under the `action` driver. A session that sees its PR merge into the entry branch re-reads the issue once; if the expected merge status is missing, it sets it and adds `Status repaired to <status>: <cause>` to its completion summary. A stacked PR merged into a feature branch sets nothing. An implementation-scope to-spec parent that "Publishing specs (to-spec)" moves to the entry step's status by hand because no PR remains to move it is the other case where a session sets it without a PR. Without the integration, set the pre-merge statuses yourself at each transition, and on a merge into the entry branch set the entry step's status; never set a later path status. Later path statuses (promotion and release) belong to the status Action, which reconciles them from Git; with the Action installed, the merge status and every later one belong to it whatever the integration setting. Release-scope issues follow "Completion scope and release stages" below: PRs reference them with `Related to <ID>` or hierarchy alone, and their stages are set manually with evidence. A PR that completes several issues lists `Fixes <ID>` for each and `Part of <parent-ID>` once for an implementation-scope parent (`Fixes <parent-ID>` instead when it completes an implementation-scope to-spec parent's last unmerged sub-issue; see "Publishing specs (to-spec)"). An `implement-spec` integration PR, opened as a draft after the first merge, gains each ticket's `Fixes <ID>` line only when that ticket's branch merges into the integration branch, never up front, because draft and open PR automations would otherwise move tickets nobody has started. A stacked PR that merges into a feature branch keeps its words, and a PR that targets a later path branch directly (a hotfix into `main`) uses the same words and enters the path at that branch's step. **Promotion PRs** (one path branch into the next) carry no magic words for the issues they promote, and their head branch carries no identifier; promotion is reconciled from Git, never through PR links. In a multi-row path, magic words belong in PR titles and descriptions only, never in commit messages, squash commits whose message GitHub builds from the PR description included, because a closing word in a commit message can set Done when the commit reaches the default branch and skip intermediate steps. Add these lines to whatever PR body template is in use (for example the `pr` skill's).
- **Needs Human:** when your active open issue stops for a specific human answer or approval (blocker, failed verification, review gate, unclear instruction), use the mapped Needs Human state AND post or reuse the exact unresolved question. Preserve completed/canceled issues and other owners' claims when asking what to do next. Ordinary submitted review follows the configured review flow; a specific answer/approval gate takes precedence and uses Needs Human.
- **Completion:** one comment per issue: for an implementation-scope issue, when it has merged (reached the entry step); for a release-scope issue, at completion as before. It states what was done, verification output summary, commit SHAs, and any `Deviation recorded in spec: <short name>` pointer (see "Recording deviations"). For a release-scope issue the same comment also states the stage reached, remaining blockers, owner, and next action, and is revised as stages advance. Mid-task chatter stays out of Linear. Tick acceptance criteria in the issue description as you go. When the PR merges, rewrite any link in the description or the completion comment that pointed at the branch to the entry-branch path or a permalink. Once your issue has merged (reached the entry step) and it was the last implementation-scope sub-issue that had neither merged nor been canceled of an implementation-scope parent that is not a to-spec parent, re-read the parent; if it is still before the entry step, name it in your report and ask your human partner whether it is complete. A later session that finds such a parent before the entry step with every implementation-scope sub-issue merged or canceled does the same. Never move it on your own judgement, since it may promise more than its sub-issues, and do not count on Linear's parent auto-close, which this plugin recommends off; set the entry step's status (Done in a one-row path) only on your human partner's explicit instruction. From there, for a parent in one of this repository's projects (in a project shared with other repositories, only when the run sees this repository's work under it), the status Action moves it with its implementation-scope sub-issues (when no repository works it: it has no open or merged PR here other than its sub-issues' PRs, which close a sub-issue or name it with `Part of`, and reverts, and no open or merged PR or path record with a part from another repository, where a `Part of` PR counts as that repository's work; a PR here that closes it moves it on that PR's evidence, and any other PR of its own here, such as one that only says `Refs`, leaves it unmoved and is reported as `parent not followed`), never past the lowest step one that is not canceled has reached, as it does a to-spec parent.
- **Repo links outlive branches:** a link from an issue or comment to a repo file is a commit-pinned permalink (`.../blob/<sha>/<path>`, GitHub's `y` shortcut) when the content at that point in time matters, or the path on the entry branch (the default branch when the contract has no "Promotion path" section) when the current content matters. A permalink pins a SHA reachable from a path branch. Never link to a feature branch; it is deleted at merge and the link dies. Content that exists only on an unmerged branch is linked through its PR.
- **Trust Linear, not memory:** re-read an issue's status before acting on it; never cache status across a session boundary.
- **Missing provisioning:** if a label from this file is missing at publish time, create it on demand. If the Needs Human state is missing, tell your human partner and offer to re-run `/setup-linear-tracking`; do not invent a substitute state.
- **Branches carry the identifier:** use the issue's Linear `branchName` verbatim, or any branch name containing the identifier as a whole segment (`ENG-142-retry-policy`, `btw/eng-142-retry-policy`); for a release-scope issue, name branches after the implementation issue instead ("Completion scope and release stages"). A pushed branch is how other sessions see that an In Progress issue is genuinely being worked. An `implement-spec` integration branch carries its parent's identifier when that parent is implementation scope, and only the feature slug when it is release scope; each ticket branch merged into it carries that ticket's identifier. Between tickets on one `implement-spec` integration branch, a blocker counts as merged for the tickets it blocks once its verified branch has merged into that integration branch (`git merge-base --is-ancestor <blocker branch> <integration branch>`), a merged rule read from Git; the blocker itself stays unmerged in Linear until the integration PR, or the final manual transitions, moves it to the entry step's status, and is never set to it early.

## Promotion path

The path is the ordered list of branches a change passes through, with this team's status for each step. The first row is the **entry step**: the branch feature PRs target, so work integrates, specs land, and links point there. A contract without this section has one row: the repository's default branch, resolved from the remote, with Done and the `linear` driver.

| Step | Reached when | This team's status |
|---|---|---|
| `{{DEFAULT_BRANCH}}` | the change has reached `{{DEFAULT_BRANCH}}` | `Done` |

- Status driver: `linear`
- Also merged on this team: `none`
- Role statuses: Todo `Todo`, In Progress `In Progress`, In Review `In Review`, Needs Human `Needs Human`
- Secret store: `repository`

This default is the one-row path. Setup writes a multi-row path when merged changes pass through more than one branch or count as done only when released. A multi-row path lists branch rows in promotion order, each naming an exact branch, then at most one last row reading `release` in its Step cell (not backticked), followed by a Release record line; for example:

```markdown
| Step | Reached when | This team's status |
|---|---|---|
| `staging` | the change has reached `staging` | `In Staging` |
| `main` | the change has reached `main` | `In Main` |
| release | a release record contains the change | `Done` |

- Release record: `tags matching v* except *-* via Release`
- Status driver: `action`
```

The last row's status is a completed state; every earlier row's status is an active `started` state, distinct from the others, from the role statuses, and from every mapped release stage. The optional lines mean the following. Leave a line out to take its default.

**Status driver** is `linear` (the team's branch rules set merge statuses and match this path) or `action` (the team's merge rule for every path branch is "no action", and the status Action sets merge statuses from this contract). Absent, it is `linear` on a one-row path and `action` on a multi-row path. Draft, open, and review events stay with Linear under either driver.

**Also merged on this team** names the non-final path statuses of other repositories on a shared team, comma separated, so a blocker at another repository's In Staging still clears; `none` when there are none.

**Role statuses** repeats the "Triage labels" overrides for Todo, In Progress, In Review, and Needs Human in a form the status Action reads; setup and migration write both.

**Secret store** is where the status Action's Linear credentials live: `repository`, `organization`, or `environment <name>`.

Path branches are long-lived and never rewritten, because permalinks, ledger rows, and step evidence depend on their history. Release-scope issues stay off the path: their stages, evidence block, and route are unchanged. On a multi-row path, the team's effective merge rule for targets outside the path must be "no action", so a merge into any other branch (a stacked PR, `release/*`) cannot move an issue to a step its change has not reached; validation checks it, and on a one-row path the default merge-to-Done rule stays.

**Merged** means the issue has reached the entry step; its implementation work is finished. **Closed** means it has reached the last step or was canceled. Neither is a status name. In a one-row path they coincide. Read from Linear rather than Git, an issue is merged when its status is a completed state, a non-final status on this path, or a status listed under "Also merged on this team"; a status this contract does not recognize counts as not merged and is reported. Where this contract says Done for implementation work, it means the path's last status; for release-scope work it means the release ladder's Done, and the two may be different completed states.

## Completion scope and release stages

- Release tracking: `{{RELEASE_TRACKING}}`

Every issue has one completion scope. **Implementation** is the default: the issue completes when its verified change is merged, required review is satisfied, and the completion comment is posted. Source-only, documentation, tooling, and non-deployed work stay implementation scope and need nothing from this section. **Release** scope means the issue completes only when the promised change is deployed to its final target and accepted there; it is declared by the `scope:release` label (override below) and nothing else. When release tracking is `off`, the label is not provisioned and every issue is implementation scope; the rest of this section is inert until setup or migration turns it on.

### Stage mapping

Suggested stage names map to this team's statuses. A row reading `none` is a stage this repository does not use; mapped stages keep this order. Every mapped status must be in a non-completed category (`unstarted` or `started`); only the final acceptance reaches this team's Done. Overrides:

| Stage | Meaning | This team's status |
|---|---|---|
| Ready for Dev | implementation complete, nothing deployed | `none` |
| Dev Acceptance | deployed to dev, acceptance pending | `none` |
| Ready for Production | dev accepted, production pending | `none` |
| Production Acceptance | deployed to production, acceptance pending | `none` |
| Done | production accepted | `Done` |

Done is the team's completed state, reached only through the issue's release target (production for a full ladder; an earlier stage for a per-environment release issue).

- Scope label: `scope:release` (override: `none`; an existing team label may be recorded here instead). Applied when the issue is published, to a parent whose spec or acceptance criteria promise deployment, hosting, or user or client acceptance; a human may add or remove it any time. An agent that finds such a promise on an unlabeled open issue proposes the label and asks before treating the implementation as the whole feature; it never relabels on its own and never relabels closed issues. Before its first mapped stage a release-scope issue sits in Todo or In Progress as this repository prefers.
- Release owner: `none` (a Linear user name; the assignee of a release-scope issue owns its next action; when `none` or unresolvable, ask who owns the release before advancing a stage)
- Production authorization: `none` (who must authorize a production deployment; `none` means the repository has no separate gate)

### Entry evidence

A release-scope issue's description carries a `## Release evidence` block with one line per stage up to its **release target** (the last stage it promises: the full mapped ladder for a feature parent, or a shorter ladder for a per-environment release issue such as "Deploy and accept on dev", which ends at Dev Acceptance). Each line is ticked only when every item of that stage's entry evidence is recorded and every earlier line is ticked; a line may hold partial evidence while unticked. An unmapped stage's entry evidence is not waived: record it on the next mapped line together with that line's own evidence (with Ready for Production unmapped, the dev acceptance and any named production authorization go on the Production Acceptance line before the deployment; with Ready for Dev unmapped, the merged dependencies go on the first mapped line, unticked until that stage's own evidence exists). Done for the issue means its target's acceptance. If a labeled issue has no block, create one from the mapped ladder up to its release target (a feature parent defaults to the full ladder; ask when the title does not say) before advancing anything, and never add a second block. The current stage is the highest ticked line; the issue's status is expected to match it, and a mismatch is reported, never silently corrected. Never infer deployment from a merge, acceptance from a passing run, or authority from a status.

| Stage | Entry evidence |
|---|---|
| Ready for Dev | every implementation issue it depends on (sub-issue or `blocks` source) has merged (reached the entry step) or was canceled, with PR or commit references |
| Dev Acceptance | deployment: artifact (version, image digest, or commit SHA), target (environment name or URL), when, by whom or which run, link |
| Ready for Production | acceptance: who accepted, what was checked, when, link; plus the production authorization above when one is named |
| Production Acceptance | deployment: artifact, target, when, by whom or which run, link |
| Done | acceptance at the release target: who accepted, what was checked, when, link |

A deployment record that is also the path's release record may be cited as release-stage deployment evidence when it records the artifact, target, time, and actor the stage requires.

```markdown
## Release evidence

- [x] Ready for Dev: ENG-142 (PR #88, merged 2026-10-20), ENG-143 (PR #91, merged 2026-10-21)
- [x] Dev Acceptance: deployed sha 3f9a2c1 to dev (https://dev.example.test) 2026-10-21 by deploy run #412 (link)
- [ ] Ready for Production: accepted by <name> on <date>, checked <what>, link; authorized by <name>, link
- [ ] Production Acceptance: deployed <artifact> to <target> <date> by <who or run>, link
- [ ] Done: accepted by <name> on <date>, checked <what>, link
```

### Closure route

- Release-scope issues never complete through PR events, with or without GitHub integration. A PR references one with `Related to <ID>` or not at all (its implementation sub-issues carry `Fixes`); never `Fixes`, `Part of`, or `Contributes to`, which Linear applies to the pre-merge statuses even when non-closing and which would pull a feature at Dev Acceptance back to In Progress. `Related to` is one of Linear's relation words, documented as linking the PR with no status change ([Linear GitHub docs](https://linear.app/docs/github), read 2026-10-22). Branch names, PR titles, and commit messages (when commit linking is on) also link issues with full automation, so an implementation branch, PR title, or commit message carries the implementation issue's identifier and never a release-scope identifier. While a label proposal is unanswered, reference the issue with `Related to` at most.
- Advance a stage by recording its entry evidence in the block, then setting the mapped status. Set Done only with the acceptance evidence for the issue's release target. Advancing a stage does not change the assignment: the release owner keeps it, and any session may record evidence and set the mapped status without reassigning, because the evidence names who deployed or accepted. A stage that needs a specific human answer (authorization, acceptance decision) uses Needs Human on that issue with the exact question, keeps the owner's assignment, and returns to the evidenced stage's mapped status when answered, or to the status it had before Needs Human when no line is ticked; never to In Progress from a mapped stage. Starting or resuming work on a release-scope issue at a mapped stage keeps that status; only this route changes it. An acceptor is the named human or client, never the agent that ran the check. Required review, acceptance, and authorization requirements are unchanged.
- An implementation PR that merges does not advance the release-scope issue. The session finishing the last implementation dependency re-reads the release-scope issue and records its first mapped stage when every dependency has merged or was canceled; otherwise the next session touching the issue does, or the status Action (Ready for Dev only, and only when a `## Release evidence` block exists, Ready for Dev is mapped, no later stage's line is ticked, and the issue is not started, In Progress, In Review, or at a path status; Needs Human is reported, never overwritten). A Canceled dependency satisfies the line and is named as dropped on that line.
- A release-scope issue found completed or canceled with unticked lines is not reopened: report `release closed without evidence: <ID>` with the unticked stages, add a `SYNC-TODO:` line, and ask your human partner how to record it.

### Feature pattern

A feature parent carries the release scope, the spec permalink, the evidence block, and an assignee who owns the next release action; its implementation sub-issues complete by PR; optional release sub-issues (one per environment) carry the release scope and are blocked by the implementation issues. Standalone release-scope issues blocked by standalone implementation issues are equally valid. A release-scope issue cannot enter its first mapped stage while an implementation issue it depends on has not merged and was not canceled. Nothing completes a release-scope parent from its children or children from a parent; any parent-movement convention in this contract (moving a parent with its last sub-issue, for example) applies to implementation-scope parents only, and a release-scope parent is never listed with `Fixes`.

### Team settings while release tracking is on

Required, reported by setup, migration, and validation for a human to change, never changed by a skill: parent auto-close off, sub-issue auto-close off, inactivity auto-close off, and no pull request or commit automation event (draft, open, review, mergeable, merge, on any target branch) landing in a mapped stage status. On a one-row path, the default merge-to-Done rule stays for implementation issues; a multi-row path replaces it with the rule in "Promotion path": the effective merge rule for targets outside the path is "no action". Path statuses and mapped stage statuses are disjoint, and the status Action's Ready for Dev write records the stage's entry evidence first, so it is not Git automation in the sense above.

## PR review

Before declaring PR-backed work complete, identify required automated reviews from repository instructions, workflows and applicable branch rules. Use the `linear-tracking` skill's PR review procedure (plugin reference `references/pr-review.md`) at submission, on review resumption and after fixes. Verify results and findings for the current PR revision; an empty checks list or a green run alone is not evidence of approval. Keep missing, skipped, canceled, failed or stale required review unresolved unless explicitly exempted by repository policy. Machine waiting follows the review flow; Needs Human requires an exact human decision or approval question. Revise the existing completion summary with review evidence and outstanding gates.

Repository-specific review requirements and exemptions belong here when they are not already documented elsewhere; preserve existing policy and link its source rather than copying workflow details.

## Recording deviations

While a spec's work is in flight (a plan's, or a to-spec parent's) the spec file is frozen: everything from the first `##` heading down to the line before `## Deviations` (or to end of file when that section does not exist) stays exactly as approved. Only two parts may change: the header block above the first `##` heading (title, Date, Status, superseded annotations) and the `## Deviations` section. Never rewrite the frozen sections to match the build; the spec records intent, and the Deviations section records reality.

When you knowingly depart from the spec while working a sub-issue, or a to-spec parent worked directly without sub-issues, record it before moving on. Create the section on first need (never leave it empty), append one bullet on that issue's branch so it rides that PR or commit, and add one line to that issue's completion comment: `Deviation recorded in spec: <short name>` (if Linear is unreachable for that comment, the file entry is still the record; add a `SYNC-TODO:` line to your report). Three kinds count; implementation details the spec never pinned down (file names, internal helpers, test structure) do not:

- **Changed:** the build contradicts a spec decision, requirement, interface, or scope boundary.
- **Dropped:** a spec item that shipped nowhere. A sub-issue closed as Canceled is always a Dropped candidate.
- **Added:** a shipped capability with no spec basis.

Every entry cites the issue identifier and the PR or commit SHA. The section is always the file's last section:

```markdown
## Deviations

Departures from the design above, recorded as they happened. Each entry
names what the spec said, what was built instead, and why.

- **Spec section 3, retry policy.** Spec: exponential backoff with jitter. Built: fixed 2s retry, three attempts. Why: the upstream API rate-limits per minute, so jitter bought nothing. Issue: ENG-142, PR #88.
- **Dropped: spec section 5, CSV export.** Not built. Why: deferred after the customer withdrew the requirement. Issue: ENG-150 (closed as Canceled).
- **Added: bulk-delete endpoint.** No spec basis. Why: needed for the migration script in ENG-147. Commit 3f9a2c1.
```

## Retiring specs and plans

Spec and plan files live in the repo only while their work is in flight; leftover files pollute agent context (stale designs, unchecked boxes that look like open work). When you observe that a plan's parent issue or a to-spec parent has merged (reached the entry step) and each implementation-scope child has merged or been canceled, retire its documents; for implementation work the trigger is merged, not Done, because a spec describes implementation and the plan file belongs to the trunk, not to a release. A canceled parent retires nothing. Re-read the parent issue first (trust Linear, not memory); if any implementation-scope sub-issue has neither merged nor been canceled, do not retire. Read the parent's completion scope ("Completion scope and release stages"): for an implementation-scope parent, merged means the implementation is complete and the spec retires now, open release-scope sub-issues included, since release-scope issues are off the path and never block the trigger; for a release-scope parent the trigger stays Done, which means acceptance at its release target as evidenced in its block (unticked lines produce the second preface form below). Then collect any still-open release-scope issue linked to the parent (an open release-scope sub-issue, a `blocks` target, or a related issue) for the preface line below; retirement proceeds, and the obligation stays tracked on that issue. `<feature>` below is the spec's H1 title with any date or "design" decoration dropped; use the same string in the Document title, the reconciliation commit, and the ledger row.

1. **Reconcile the Deviations section**, then commit the spec file alone when it changed.
   - Frozen-region check: the baseline is the last commit that touched the spec before the parent issue was created, `git log --follow -1 --before=<parent createdAt> --format=%H -- <spec path>` (`createdAt` from the parent issue; the issue query in `docs/agents/linear-graphql.md` returns it, and `--follow` keeps a renamed spec's history); if that returns nothing, use the commit that added the file, `git log --follow --diff-filter=A -1 --format=%H -- <spec path>`. Extract the frozen region (first `##` heading through the line before `## Deviations`) from the baseline and from the working file and compare them, ignoring blank-line-only differences: `diff -B <(git show <baseline sha>:<spec path> | awk '$0 ~ "^ *(\140\140\140|~~~)" {s=$0; sub(/^ */,"",s); match(s,"^(\140+|~+)"); n=RLENGTH; c=substr(s,1,1); if(!f){f=1;m=n;fc=c} else if(c==fc && n>=m){f=0}} !f && /^## Deviations[[:space:]]*$/{exit} !f && /^## /{on=1} on') <(awk '$0 ~ "^ *(\140\140\140|~~~)" {s=$0; sub(/^ */,"",s); match(s,"^(\140+|~+)"); n=RLENGTH; c=substr(s,1,1); if(!f){f=1;m=n;fc=c} else if(c==fc && n>=m){f=0}} !f && /^## Deviations[[:space:]]*$/{exit} !f && /^## /{on=1} on' <spec path>)` (the awk program skips backtick and tilde fenced code blocks so a quoted `## Deviations` heading does not end the region early, and it tolerates trailing whitespace on the real heading; `\140` is a backtick, spelled in octal so the program itself contains none). Sanity-check the working side first: it must stop before the real `## Deviations` heading and contain none of its entries; if it does not, an unclosed fence is the usual cause, so fix the fence and rerun rather than reporting. Any output goes in your report as `SYNC-TODO: spec frozen region edited mid-flight; baseline <sha>`; never revert it.
   - Evidence, per sub-issue, first rung that yields anything: (1) a PR attachment on the issue: `gh pr view <number> --json title,body,files`; (2) commit SHAs in the completion comment: `git show --stat <sha>` each; (3) neither: add the entry `Unverifiable: <id> has no PR link or completion comment.` and move on. If `gh` is unavailable when a PR exists, fall to rung 2 and note `gh unavailable` in the entry. A sub-issue in Canceled is examined for a Dropped entry regardless of rung; the cancellation is the evidence. A to-spec parent with no sub-issues (worked directly, for example with `implement`) is its own evidence unit: run the same ladder on the parent issue.
   - Walk the spec's decisions, requirements, interfaces, and scope items against the evidence for Changed, Dropped, and Added items (see "Recording deviations"). Append each unrecorded one as a bullet ending in `(reconstructed at retirement)`.
   - If the section does not exist and nothing diverged, create it with the single line `None recorded; reconciled against all sub-issue evidence at retirement.` (for a to-spec parent with no sub-issues: `None recorded; reconciled against the parent issue's evidence at retirement.`)
   - Commit only if the file changed, staging the spec path alone; when the pass changed nothing (the section already held every deviation), skip the commit. Either way the spec's last version is the most recent commit touching it, and that SHA is the ledger permalink. Push before continuing, since the permalink resolves only once the SHA is on the remote, and merge the retiring branch without squashing (or retire on the entry branch) so the SHA survives:

   ```bash
   git diff --quiet HEAD -- <spec path> || { git add <spec path>; git commit -m "chore: reconcile <feature> spec deviations"; }
   git push -u origin HEAD
   git log -1 --format=%H -- <spec path>
   ```

2. **Amend the spine**, when `docs/agents/spine.md` exists; otherwise skip this step. Follow the Spine section's plan-retirement bullet: dispose of each Deviations entry and each `SPINE-TODO:` line, re-verify `A` pointers, then run `amend-spine` with trigger `plan retired: <parent ID>`. This ends in its own pushed `chore: amend spine (plan retired: <parent ID>)` commit, which does not touch the spec file, so the SHA from step 1 stays the spec's last version.

3. Create a Linear Document titled `Spec: <feature>` in the parent issue's project when that is one of this repository's projects or the parent is this repository's to-spec parent, otherwise in the home project, and link it from the parent issue. The body opens with the preface below, then the spec file's full content, Deviations included. Oversized or asset-laden specs (over 20,000 characters, or referencing repo-relative images or attachments): the Document holds the preface, a short summary, the full `## Deviations` section verbatim, and the commit-pinned permalink (the spec's last-version SHA from step 1); never a partial copy of the frozen sections.

   ```markdown
   > Design as approved on <spec date>. The Deviations section at the end records where the build departed from it. For what shipped, the parent issue <parent URL> and its PRs or commits are authoritative.
   ```

   Only when Changed or Dropped entries touch a majority of the spec's numbered decisions (or of its top-level sections, when it has none), add a second preface line:

   ```markdown
   > Substantially diverged; read the Deviations section first.
   ```

   When a linked release-scope issue is still open, add one preface line per such issue, and name the same obligation in your final report; when the parent itself is release scope and its evidence block has unticked stages, add the second form instead:

   ```markdown
   > Release obligations outstanding at retirement: ENG-140 (deployed to dev, owner <name>).
   > Release evidence incomplete at retirement: Production Acceptance, Done.
   ```

4. Append one row to `docs/agents/design-history.md`, creating the file with the header below if it does not exist.
5. Delete the spec file and the plan file. The plan gets no archive: its content already lives in the parent issue and sub-issues, and git history keeps the file. A plan with no spec file retires by plan deletion alone: no reconciliation, no Document, no ledger row. A to-spec spec has no plan file; delete the spec file alone.
6. Commit the deletions and the ledger row together, staging each path exactly (for a to-spec spec, drop `<plan path>` and use the message `chore: retire <feature> spec`):

```bash
git add docs/agents/design-history.md <spec path> <plan path>
git commit -m "chore: retire <feature> spec and plan"
git push
```

Order matters: the reconciliation commit (when one is needed) precedes the spine amendment, the amendment precedes the Document, and the Document precedes the deletions. A crash after step 1 leaves a committed reconciled spec in the repo; after step 2, a committed spine amendment as well; a crash after step 3 leaves a Document behind. Before step 3, look for one left by an earlier attempt, a Document titled `Spec: <feature>` whose preface names this parent issue's URL, first among the Documents linked from the parent, then by title in this repository's projects and the parent's current project; reuse it rather than create a second. Nothing is lost at any point. If Linear is unreachable, skip retirement, leave the files in place, and add a `SYNC-TODO:` line to your report. Never create per-spec stub files; the ledger is the only pointer the repo keeps.

Ledger format:

```markdown
# Design History

Retired specs live in Linear Documents; this ledger is the index.
Fetch the Document when you need historical design rationale. Do not
treat entries here as open work.

| Spec | Linear Document | Completed | Last version |
|---|---|---|---|
```

Each row holds: the spec title; the Linear Document URL; the completion date; a commit-pinned permalink to the file's last version (`https://github.com/<org>/<repo>/blob/<sha>/<path>`, where `<sha>` is the spec's last-version SHA from step 1 (the reconciliation commit, or the last commit that touched the spec when the pass changed nothing), which survives the deletion).

<!-- WAYFINDING-SECTION: repos using /wayfinder replace this marker with a "Wayfinding operations" section. Fresh setup: instantiate the linear-tracking plugin's templates/wayfinding-section.linear.md. Retrofit: preserve the existing hand-rolled section verbatim per references/migrate-retrofit.md. -->

<!-- SPINE-SECTION: repos with a project spine replace this marker with the "Spine" section. Fresh setup: run setup-spine, which instantiates the linear-tracking plugin's templates/spine-section.linear.md here. Retrofit: per references/migrate-retrofit.md. -->

## If this file is not enough

If tracking steps are skipped, check that the `linear-tracking` lifecycle skill is installed and that `AGENTS.md` carries its tracking pointer. Existing repositories can run `migrate-linear-tracking` to add the pointer. If the skill is already loaded, report the missed lifecycle boundary and missing instruction so the skill or contract can be corrected. The skill remains agent guidance, not runtime enforcement.
