---
name: orient-spine
description: "Orient a session in a repo that has a project spine (docs/agents/spine.md). Reads the stable statements, then derives the live picture from Linear and git (open parent issues, open wayfinder maps, which In Progress issues have an active branch behind them, recent amendments and retirements). Writes nothing. Lists open release obligations with their evidenced stage when the repo tracks releases. Run before picking up or planning work in a tracked repo, or when your human partner asks where things stand."
---

# Orient Spine

Print a briefing: what this project is and must not do, what is in flight, who holds what, and what changed recently. This skill writes no files and makes no Linear writes.

**Announce at start:** "Using the orient-spine skill to orient in this repo."

## Process

### 1. Stable read

1. Resolve the target per the plugin's `references/target-repo.md`, "Each skill's opening step" (two directories up from this skill): the repository your human partner names, else the repository whose contract or lifecycle step started this run, else the session's repository. Run every path and command in this skill against that target root in the forms that reference names (`git -C <target root>`, absolute paths), not after a `cd`. Read `docs/agents/spine.md`. If it is missing, the target came from neither of the first two sources, and the session's repository has no `docs/agents/issue-tracker.md` either, say so and offer two answers: name one repository, or sweep ("Sweep" below). When the session's repository carries the home block (the `linear-tracking-home` markers) and nobody is there to answer, sweep, since the run writes nothing. Otherwise, if it is missing, stop: "No project spine in this repo; run setup-spine to create one." When a section body reads `See docs/agents/spine/<file>`, read that file for the section's statements.
2. Read the `Version:` from the header. Read AGENTS.md's block marker `<!-- spine:begin generated from docs/agents/spine.md version <x.y.z> -->`. If AGENTS.md or the marker is missing, or the versions differ, queue the warning `spine block stale` and, at the end, offer to run `amend-spine` with trigger `regenerate block`.
   If the repo has a GitHub remote, resolve and fetch its default branch as in `amend-spine`, read the entry branch from `docs/agents/issue-tracker.md` on that tip (the first row of its Promotion path table; the default branch when the contract has no such section) and fetch it when it differs; compare the local `docs/agents/spine.md` blob with the entry branch's blob. When they differ, queue `local spine differs from canonical entry branch`. Continue the read-only briefing, but do not treat local numbering as an allocation baseline. Against the same fetched ref, compare the folder files (`references/folder-projects.md`, "Which copy applies"): `git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'`, and for each path that carries the heading `# Linear project for this folder` on either side, queue `folder project not on entry branch: <path>` for a line marked `A` or `M` (here only, or differing) and `folder project missing here: <path>` for a line marked `D`. For an `A` path, run that section's history check first, `git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>`: a commit means the entry branch has since removed the file and this work tree is behind, so queue `folder project removed on entry branch: <path>` in place of the first line. A path that printed inside double quotes, or a history check that fails, keeps the first line. If the fetch fails, queue `canonical spine freshness unavailable` and make neither comparison. Without a GitHub remote there is no fetch, no comparison, and no line.
3. Integrity check, over `docs/agents/spine.md` and, after a split, `docs/agents/spine/*.md`:

   ```bash
   git status --porcelain -- docs/agents/spine.md docs/agents/spine
   sha=$(git log -1 --format=%H -- docs/agents/spine.md docs/agents/spine)
   git show --name-only --format= "$sha" | grep -c '^docs/agents/spine-log.md$'
   ```

   If the first command prints anything, queue the warning `spine edited without log entry at working tree`. If the count is `0`, queue the warning `spine edited without log entry at <sha>`. Do not revert anything; your human partner decides.
4. Read `docs/agents/issue-tracker.md`: team key, team id, project id, the `Shared with other repositories` line under "Where issues live" (`yes`, in any case, with or without backticks, is shared; an absent line or any other value reads `no`), the state name the contract maps to Needs Human (its Triage labels section lists accepted label and state mappings as overrides; default `Needs Human` when no override exists), whether a `## Spine` section exists (take its `Claim staleness window` number; default 72 hours when absent), and whether a Wayfinding section exists (any `## ` heading whose text contains `Wayfinding`; retrofit repos keep their hand-rolled heading verbatim). Also read the `## Completion scope and release stages` section when present: whether `Release tracking` is `on`, the scope label name, and the stage-to-status mapping (rows reading `none` are unmapped); an absent section means release tracking is off. Also read the `Also works issues from` line: the declared extra projects' names and ids (an absent line or `none` declares none). Then list the target's folder files with `git ls-files ':(glob)**/linear-project.md'`, keep the ones whose first non-blank line is `# Linear project for this folder`, and read each one's project name, id, and shared line (`references/folder-projects.md`, "The folder file"); a file that reference lists under "Invalid files" adds no project, and `validate-linear-settings` reports it. This repository's projects are the home project plus each distinct folder project id; a project is shared when any line for its id says `yes`, the contract's or a folder file's. If the project id reads `none`, the config predates the project rule: queue the warning `tracker config predates the project rule; run /migrate-linear-tracking`, skip sections 2 (Work map from Linear) and 3 (Claim check) entirely, team-scoped parts included, go straight to section 4, and print the volatile parts as `unavailable`, exactly as when Linear is unreachable.

### 2. Work map from Linear

Follow the access ladder in the tracker contract (MCP tools first; else GraphQL per `docs/agents/linear-graphql.md`, section "Spine", whose release-scope recipe, team-id filters, project `in` filter, tie-test fields, relations recipe (`### Relations and ties`), open-parents sub-issue fields, and base invocation that reads the contract's `API key variable` line an older copy may lack; if that file lacks the section or any of these, use the plugin's `references/graphql.md` at the plugin root, two directories up from this SKILL.md, and tell your human partner the repo copy is stale). If neither is available, or Linear errors, queue `Linear unavailable`, skip to section 4, and print the volatile parts as `unavailable`. Never guess at Linear state.

The views below, other than extra work projects, run across this repository's projects from section 1 step 4, in the recipes' one `in` filter, and keep each issue's `project { id }` for the briefing's `Project` column.

- **Open parent issues:** issues in this repository's projects whose state type is not `completed` or `canceled` and that have at least one sub-issue. For each: identifier, title, state name, open sub-issue count, and whether the description carries a repo permalink to a spec. In a project marked shared, leave out a parent whose `Spec:` permalink names another repository (`references/folder-projects.md`, "Shared projects"). The same read gives each sub-issue's state, labels, and `Lands in:` line, which section 3's `status not recognized` check needs.
- **Open maps:** when the Wayfinding section exists (detected in section 1), open issues in this repository's projects labelled `wayfinder:map`, a shared project's included, each with its frontier size computed per that section's rules (open, unblocked, unassigned children). Skip when the section is absent.
- **In Progress issues:** every issue in this repository's projects in a state named `In Progress` or in the state the contract maps to Needs Human (a Needs Human issue is still claimed; the session is waiting, not gone), with identifier, title, assignee, and state, plus the description, parent description, and attachment URLs the named-state recipe selects for section 3's tie test.
- **Extra work projects:** only when the contract declares extra projects. For each, its open issues on the team that are assigned to the viewer or whose identifier appears in one of this repo's branches (the extra-projects recipe in the Spine section of `docs/agents/linear-graphql.md`, or the plugin's copy when the repo copy lacks it; run it after section 3 has the branch list, and label a branch-matched issue `active branch` when a matching branch's committer date is within the staleness window, `stale branch` otherwise). These issues stay out of the views above and below, which run across this repository's projects only.
- **Release obligations:** when release tracking is on, issues in this repository's projects carrying the scope label that are open, plus those completed or canceled within the staleness window (for the closed-without-evidence warning only; they are not listed). For each: identifier, title, assignee (`unassigned` is a warning), status, the highest ticked line of its `## Release evidence` block translated to a stage word (none ticked: `implementation in progress`; Ready for Dev: `implementation complete`; Dev Acceptance: `deployed to dev`; Ready for Production: `dev accepted`; Production Acceptance: `deployed to production`), its open blockers (open sub-issues and `blocks` sources that have not merged and are not canceled, read per the contract's "Promotion path": a source is merged when its status is a completed state, a non-final path status, or listed under "Also merged on this team"; a status the contract does not recognize counts as not merged and is reported as an open blocker with the status named), and the next action (the next listed stage's entry evidence from the contract). Queue `release stage mismatch: <ID> (status <name>, evidence <stage>)` when the status is a mapped stage status other than the evidenced stage's (including when no line is ticked), or when a line is ticked and the status is neither that stage's mapped status nor the Needs Human state, `release owner missing: <ID>` when unassigned, `release label missing from team` when the configured label does not exist, and `release closed without evidence: <ID>` for a labeled issue completed or canceled within the staleness window (`completedAt` or `canceledAt`) whose block has unticked lines. Derive the stage from evidence only; a merge, a passing run, or a status alone never advances it.
- **Relations and ties:** one read of the open issues of this repository's projects, each with its description, its parent's, its attachment URLs, and both relation directions with each related issue's state, team, project, and description (the `### Relations and ties` recipe in the Spine section; reduce each description to its `Lands in:` and `Spec:` lines as it arrives). Where GraphQL is unavailable, use the MCP: one single-issue read per open issue of this repository, asking for its relations, and one more per related issue, since a relation entry carries no state, team, project, or description. This repository's issues are those in one of its projects and, in a project marked shared, tied to it by section 3's test; an issue in no project of this repository is not read, whatever its line says, because a member's ticket is created in the member's own project. The read feeds three views (`references/cross-repo.md`): issues of this repository whose parent's `Spec:` permalink names another repository (Led elsewhere); open issues of this repository with a `blocks` source that has not merged, was not canceled, and is not this repository's (Waiting on); and open issues of this repository that block an open issue that is not this repository's (Others wait on). A blocker's state is read by the contract's merged reading ("Promotion path"); one at a status the contract does not recognize is listed as not merged, with `(status not recognized)`.
- **Latest project update:** when the tooling exposes project updates, the home project's newest one's health and first line, never a folder project's. Otherwise omit the line silently.

### 3. Claim check

The branches are the target's: run each command below with `git -C <target root>` (section 1 step 1). This repository's projects share this one branch inventory.

```bash
git remote
```

- **No output (no remote):** every In Progress or Needs Human issue is classified `active (state-only fallback)`; queue the standing warning `state-only fallback in effect`.
- **Remote present:** use the first listed remote, whatever its name.

  ```bash
  remote=$(git remote | head -1)
  git fetch --prune "$remote"
  git for-each-ref --format='%(refname:short) %(committerdate:iso-strict)' "refs/remotes/$remote"
  ```

  The printed names carry the `<remote>/` prefix; the `/` segment boundary below handles it. If the fetch fails (offline, expired credentials), continue with the remote-tracking refs already present and queue the warning `branch list may be stale: fetch failed`. The tip's committer date is the proxy for push time (git records none); a branch pushed today whose tip commit is older than the window still reads `possibly stale`, so say so if your human partner disputes a classification.

  Release-scope issues are excluded from the claim check (no branch is expected behind a feature parent or a release issue); they report through Release obligations. For each remaining In Progress or Needs Human issue, find branches whose name contains the identifier as a whole segment: compare case-insensitively, and require the character before the match to be `/`, `-`, or start of name, and the character after to be `/`, `-`, or end of name. Then classify:

  | Result | Class |
  |---|---|
  | A matching branch whose committer date is within the staleness window | `active` |
  | Matching branches exist, all older than the window | `possibly stale` |
  | No matching branch | `claimed, no branch` |
  | No matching branch, in a project marked shared, and not tied to this repository | `claimed, no branch here` |

  In a project marked shared, an issue is tied to this repository when its description or its parent's carries a `Spec:` permalink naming this repository, when one of its attachments is a PR whose URL is under `https://github.com/<owner>/<name>/pull/` (any state), or when it carries this repository's path record (an attachment whose URL is `https://github.com/<owner>/<name>/actions/workflows/status-action.yml`), with `<owner>/<name>` from the target's GitHub remote. The assignee ties nothing (`references/folder-projects.md`, "Shared projects").

  The `Lands in:` line decides before those tests: an issue with a readable line is tied to the repository the line names, and its parent's `Spec:` permalink ties it to nothing. A PR attachment or the path record of this repository still ties it here, whatever its line says; then queue `lands in <repository>, worked here: <ID>`. Two lines on one issue, or one that does not parse, read as no line: queue `lands-in line unreadable: <ID>`. A line ending `(awaiting placement)` ties nothing, so the tests above decide; queue `ticket awaiting placement: <ID>` for such a ticket in one of this repository's projects when this repository is the lead its parent's permalink names or the repository its line names. In a project marked `no`, an open issue whose line names another repository, other than in the awaiting-placement form, queues `shared line may be wrong: <project>` (another repository's work in a project that claims none, or a ticket left behind when its line changed). These read the relations read of section 2, which covers every open issue, not only In Progress and Needs Human.

  For each implementation-scope sub-issue of one of this repository's open to-spec parents, wherever it lands, at a status the contract does not recognize (`references/cross-repo.md`, "Order across repositories"), queue `status not recognized: <ID> (at <status>)`: the status Action holds that parent and prints nothing, so this is where the hold shows. A sub-issue carrying the scope label is left out, as the Action leaves it out: a release sub-issue sits at a mapped release stage, which holds nothing.

  Queue one warning per `possibly stale` and `claimed, no branch` result, as `<class>: <ID>`; `claimed, no branch here` queues none, and its row still prints. Then collect `branch without claim` from the same branch list, without sweeping the team: extract every `<TEAM_KEY>-<n>` token that stands as a whole segment in a branch name, drop the ones already matched to an In Progress or Needs Human issue above, uppercase them (Linear's `branchName` format is lowercase), and resolve the numbers on the contract's team id in one call with the issues-by-number recipe in the Spine section of `docs/agents/linear-graphql.md` (MCP: `list_issues` given the team id, matched by identifier; `get_issue` per identifier only when that is all the tooling offers, keeping an issue only when its team id is the contract's). Report each whose `state.type` is neither `completed` nor `canceled` and whose `project` is null or is one of this repository's projects, a folder project included, under warnings as `branch without claim: <branch> (<ID>, <state name>)`; an open issue in a project that is none of this repository's (for example one left in an archived project at migration) is reported once as `outside project: <branch> (<ID>)` instead, unless that project is a declared extra project, whose line in the briefing already lists it.

### 4. Recent history and open conflicts

- The last five entries of `docs/agents/spine-log.md` (date, version, trigger, first bullet). The file is newest last; present them newest first.
- The last five rows of `docs/agents/design-history.md` when it exists (spec title, completed date), newest first.
- In-flight spec header blocks (`docs/specs/*.md`, `docs/superpowers/specs/*.md`; the lines above the first `##` heading): for each line whose label is `Spine conflict:` (with or without the header block's `**` bold markers), queue the warning `unresolved spine conflict: <ID> in <path>`.

### 5. Print the briefing

Use exactly this shape; omit a table only when it would be empty and say so in one line. A sweep prints the merged briefing of "Sweep" below in place of this one.

```markdown
# Orientation: <project name from spine header>

Spine <version>, last amended <date>. <Purpose: the P statements joined into one or two sentences.>

Shared with other repositories: <shared project names>; their rows may be another repository's work.

## Constraints
- <each live C statement>

## In flight
| Issue | Title | State | Open sub-issues | Claim |
|---|---|---|---|---|
| ENG-140 | Widget pipeline | In Progress | 2 | active |

Also works issues from:
- <extra project name>: ENG-60 CI matrix (In Progress; assigned to you, active branch)

## Led elsewhere
| Issue | Title | State | Parent | Lead |
|---|---|---|---|---|
| ENG-151 | Console retry banner | Todo | PLAT-88 | acme/protocol |

## Waiting on
| Issue | Blocked by | Blocker's state | Where |
|---|---|---|---|
| ENG-151 | PLAT-90 | In Progress | acme/protocol |

## Others wait on
| Issue | State | Blocks | Where |
|---|---|---|---|

## Open maps
| Map | Title | Frontier |
|---|---|---|

## Release obligations
| Issue | Title | Stage | Blockers | Owner | Next action |
|---|---|---|---|---|---|
| ENG-140 | Widget pipeline | deployed to dev | none | Dana | record dev acceptance (who, what, when, link) |

## Recent
- Amendments (newest first): <date> <version> <trigger> <first bullet>, ...
- Retired (newest first): <spec title> (<date>), ...

## Warnings
- <each queued warning, or "none">
```

For In Progress issues that are not parent issues (standalone tickets), include them in the In flight table with `Open sub-issues` as `-`. Print the `Also works issues from:` lines only when the contract declares extra projects: one line per declared project, its issues as `<ID> <title> (<state>; assigned to you, active branch, stale branch, or a combination)`, or `none for you or this repo`, or `unavailable` when Linear was. Omit the Release obligations section with one line when release tracking is off; when it is on and there are none, say so in one line. When Linear was unavailable, the In flight and Open maps sections each read `unavailable` and the Recent section still prints the repo-side items.

Print `## Led elsewhere` (columns Issue, Title, State, Parent, Lead), `## Waiting on` (columns Issue, Blocked by, Blocker's state, Where), and `## Others wait on` (columns Issue, State, Blocks, Where) after In flight, each only when it has a row, and omit an empty one silently. Where is the other issue's `Lands in:` repository, or its project and team key when it has no line. A blocker at a status the contract does not recognize reads `<status> (status not recognized)` in the Blocker's state cell. When Linear was unavailable, none of the three prints.

Print the `Shared with other repositories:` line only when one of this repository's projects is marked shared, naming each such project once. When this repository has a folder project, add a `Project` column after the first column of the In flight, Open maps, and Release obligations tables, naming the project each row sits in. With no folder file, here or on the entry branch, and no shared line (or only lines reading `no`), the briefing is exactly what it was before folder projects: no `Project` column, no shared line, and no `claimed, no branch here` class.

### 6. Offers, after the briefing

- `spine block stale`: offer `amend-spine` with trigger `regenerate block`.
- `possibly stale` or `claimed, no branch` claims: name them and suggest your human partner confirm whether those sessions are still live before you pick the same issue. Leave `claimed, no branch here` claims out of this offer.
- Offers after a sweep name a repository and the step to run there (`orient-spine` for its full briefing, `setup-spine` for a `no spine` row), and never a write: the sweep itself changes nothing.

## Sweep

A sweep reads several targets in one run and prints one merged briefing (`references/cross-repo.md` for the terms). It writes no file and makes no Linear write, in the home repository or in any target. It starts in two ways:

- Your human partner asks for it, from any session, naming the repositories or saying "the repositories this one points at".
- Section 1 step 1 finds no target from a name or a contract in a repository with neither spine nor contract, and the answer is "sweep"; or that repository carries the home block and nobody is there to answer.

A tracked repository sweeps only when asked: otherwise it gets single-repository orientation, as today.

**Scope, read from disk.** The scope is the repositories the home repository's own instructions point at. Read the pointers from the home repository's root on disk, not from what the agent loaded: `AGENTS.md`, `CLAUDE.md`, and every file inside the home repository that either imports with `@`, whether or not it holds the `linear-tracking-home` markers, so pointers kept in a second imported file are read too. An import that resolves outside the repository's root, such as a global instruction file, is not read: a path written there is not one of this repository's pointers. The markers decide only whether an unattended run may sweep. Resolve each pointer to exactly one existing path under the naming rule of `references/target-repo.md`; a name is never matched by similarity. The sweep prints the list it resolved, and the names it could not resolve, before it reads anything else, and when someone is there it confirms the list before it reads a repository. The plugin defines no pointer format and stores no list of its own.

**Each repository is its own target.** Read each with its contract's ids, its GraphQL copy, and its access restriction, and run Git as `git -C <path>` against its work tree after the same fetch section 1 runs. Then, per repository:

- no contract, or a contract naming another tracker: listed under `Untracked`, one line;
- a contract and no spine: read anyway, since the work map and the claim check need the contract and not the spine; its row says `no spine`;
- ids Linear does not return: listed under `Not read` with the two next steps of the id rule in `references/target-repo.md`, and the sweep goes on;
- otherwise: sections 2 and 3 as for one repository, without printing the single-repository briefing.

A project that several swept repositories use is read once. Its issues are attributed by the tie test of section 3, and one tied to none of them is listed once under the project as `repository not known`.

**The merged briefing** replaces the single-repository one. Its header names the repositories read, those untracked, and those not read. Then three sections:

- `## Cross-repository features`: each open cross-repository parent seen from any target, once, with columns Parent, Title, Lead, State, and per repository the count of open and merged tickets. The counts come from the parent's sub-issues and their lines, read with the parent; merged is read by the lead's contract when the lead is swept, otherwise by the contract of the target the parent was seen from.
- `## Blocked across repositories`: each open `blocks` edge whose two ends land in different repositories, with the waiting issue and its repository, the blocker and its repository, and the blocker's state (`(status not recognized)` where it applies).
- `## By repository`: one row each, with In flight, Claims to check, Release obligations, Warnings, and the path to pass to `orient-spine` for the full briefing. A `no spine` row names `setup-spine` instead: single-repository orientation stops without a spine, so such a repository shows its cross-repository work only through a sweep. Its Warnings count includes `status not recognized` and `ticket awaiting placement`, which a single-repository run without a spine never reaches.

## Common Mistakes

| Mistake | Instead |
|---|---|
| Writing the briefing to a file | Print it; the volatile layer is always derived |
| Treating `claimed, no branch` as free to take | Ask; a session may be working locally |
| Reporting fallback claims as `active` without the qualifier | Always print `active (state-only fallback)` and the standing warning |
| Matching the identifier as a substring | Whole segment only; `ENG-14` must not match `ENG-142` |
| Reverting an unlogged spine edit | Warn and stop; the human decides |
| Guessing Linear state when unreachable | Print `unavailable` |
| Reading a release stage from status or a merged PR | The evidence block decides; report mismatches |
| Listing a pre-merge status under "Also merged on this team" to quiet `status not recognized` | Never: it reads an unmerged ticket as merged. Only a non-final path status belongs there |
| Reading an issue in no project of this repository because its `Lands in:` line names it | Read only this repository's projects; a member's ticket sits in the member's own project |
| Treating a line ending `(awaiting placement)` as a tie | It ties nothing; queue `ticket awaiting placement` |
