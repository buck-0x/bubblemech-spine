---
name: orient-spine
description: "Orient a session in a repo that has a project spine (docs/agents/spine.md). Reads the stable statements, then derives the live picture from Linear and git (open parent issues, open wayfinder maps, which In Progress issues have an active branch behind them, recent amendments and retirements). Writes nothing. Lists open release obligations with their evidenced stage when the repo tracks releases. Run before picking up or planning work in a tracked repo, or when your human partner asks where things stand."
---

# Orient Spine

Print a briefing: what this project is and must not do, what is in flight, who holds what, and what changed recently. This skill writes no files and makes no Linear writes.

**Announce at start:** "Using the orient-spine skill to orient in this repo."

## Process

### 1. Stable read

1. Read `docs/agents/spine.md`. If missing, stop: "No project spine in this repo; run setup-spine to create one." When a section body reads `See docs/agents/spine/<file>`, read that file for the section's statements.
2. Read the `Version:` from the header. Read AGENTS.md's block marker `<!-- spine:begin generated from docs/agents/spine.md version <x.y.z> -->`. If AGENTS.md or the marker is missing, or the versions differ, queue the warning `spine block stale` and, at the end, offer to run `amend-spine` with trigger `regenerate block`.
   If the repo has a GitHub remote, resolve and fetch its default branch as in `amend-spine`, read the entry branch from `docs/agents/issue-tracker.md` on that tip (the first row of its Promotion path table; the default branch when the contract has no such section) and fetch it when it differs; compare the local `docs/agents/spine.md` blob with the entry branch's blob. When they differ, queue `local spine differs from canonical entry branch`. Continue the read-only briefing, but do not treat local numbering as an allocation baseline. If the fetch fails, queue `canonical spine freshness unavailable`.
3. Integrity check, over `docs/agents/spine.md` and, after a split, `docs/agents/spine/*.md`:

   ```bash
   git status --porcelain -- docs/agents/spine.md docs/agents/spine
   sha=$(git log -1 --format=%H -- docs/agents/spine.md docs/agents/spine)
   git show --name-only --format= "$sha" | grep -c '^docs/agents/spine-log.md$'
   ```

   If the first command prints anything, queue the warning `spine edited without log entry at working tree`. If the count is `0`, queue the warning `spine edited without log entry at <sha>`. Do not revert anything; your human partner decides.
4. Read `docs/agents/issue-tracker.md`: team key, team id, project id, the state name the contract maps to Needs Human (its Triage labels section lists accepted label and state mappings as overrides; default `Needs Human` when no override exists), whether a `## Spine` section exists (take its `Claim staleness window` number; default 72 hours when absent), and whether a Wayfinding section exists (any `## ` heading whose text contains `Wayfinding`; retrofit repos keep their hand-rolled heading verbatim). Also read the `## Completion scope and release stages` section when present: whether `Release tracking` is `on`, the scope label name, and the stage-to-status mapping (rows reading `none` are unmapped); an absent section means release tracking is off. Also read the `Also works issues from` line: the declared extra projects' names and ids (an absent line or `none` declares none). If the project id reads `none`, the config predates the project rule: queue the warning `tracker config predates the project rule; run /migrate-linear-tracking`, skip sections 2 (Work map from Linear) and 3 (Claim check) entirely, team-scoped parts included, go straight to section 4, and print the volatile parts as `unavailable`, exactly as when Linear is unreachable.

### 2. Work map from Linear

Follow the access ladder in the tracker contract (MCP tools first; else GraphQL per `docs/agents/linear-graphql.md`, section "Spine", whose release-scope recipe an older copy may lack; if that file lacks the section or recipe, use the plugin's `references/graphql.md` at the plugin root, two directories up from this SKILL.md, and tell your human partner the repo copy is stale). If neither is available, or Linear errors, queue `Linear unavailable`, skip to section 4, and print the volatile parts as `unavailable`. Never guess at Linear state.

- **Open parent issues:** issues in the project whose state type is not `completed` or `canceled` and that have at least one sub-issue. For each: identifier, title, state name, open sub-issue count, and whether the description carries a repo permalink to a spec.
- **Open maps:** when the Wayfinding section exists (detected in section 1), open issues in the project labelled `wayfinder:map`, each with its frontier size computed per that section's rules (open, unblocked, unassigned children). Skip when the section is absent.
- **In Progress issues:** every issue in the project in a state named `In Progress` or in the state the contract maps to Needs Human (a Needs Human issue is still claimed; the session is waiting, not gone), with identifier, title, assignee, and state.
- **Extra work projects:** only when the contract declares extra projects. For each, its open issues on the team that are assigned to the viewer or whose identifier appears in one of this repo's branches (the extra-projects recipe in the Spine section of `docs/agents/linear-graphql.md`, or the plugin's copy when the repo copy lacks it; run it after section 3 has the branch list, and label a branch-matched issue `active branch` when a matching branch's committer date is within the staleness window, `stale branch` otherwise). These issues stay out of the views above and below, which are scoped to the home project.
- **Release obligations:** when release tracking is on, issues in the project carrying the scope label that are open, plus those completed or canceled within the staleness window (for the closed-without-evidence warning only; they are not listed). For each: identifier, title, assignee (`unassigned` is a warning), status, the highest ticked line of its `## Release evidence` block translated to a stage word (none ticked: `implementation in progress`; Ready for Dev: `implementation complete`; Dev Acceptance: `deployed to dev`; Ready for Production: `dev accepted`; Production Acceptance: `deployed to production`), its open blockers (open sub-issues and `blocks` sources that have not merged and are not canceled, read per the contract's "Promotion path": a source is merged when its status is a completed state, a non-final path status, or listed under "Also merged on this team"; a status the contract does not recognize counts as not merged and is reported as an open blocker with the status named), and the next action (the next listed stage's entry evidence from the contract). Queue `release stage mismatch: <ID> (status <name>, evidence <stage>)` when the status is a mapped stage status other than the evidenced stage's (including when no line is ticked), or when a line is ticked and the status is neither that stage's mapped status nor the Needs Human state, `release owner missing: <ID>` when unassigned, `release label missing from team` when the configured label does not exist, and `release closed without evidence: <ID>` for a labeled issue completed or canceled within the staleness window (`completedAt` or `canceledAt`) whose block has unticked lines. Derive the stage from evidence only; a merge, a passing run, or a status alone never advances it.
- **Latest project update:** when the tooling exposes project updates, the newest one's health and first line. Otherwise omit the line silently.

### 3. Claim check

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

  Queue one warning per `possibly stale` and `claimed, no branch` result, as `<class>: <ID>`. Then collect `branch without claim` from the same branch list, without sweeping the team: extract every `<TEAM_KEY>-<n>` token that stands as a whole segment in a branch name, drop the ones already matched to an In Progress or Needs Human issue above, uppercase them (Linear's `branchName` format is lowercase), and look them up in one call with the issues-by-number recipe in the Spine section of `docs/agents/linear-graphql.md` (MCP: `list_issues` on the team, matched by identifier; `get_issue` per identifier only when that is all the tooling offers). Report each whose `state.type` is neither `completed` nor `canceled` and whose `project` is null or is the configured project under warnings as `branch without claim: <branch> (<ID>, <state name>)`; an open issue in a different project (for example one left in an archived project at migration) is reported once as `outside project: <branch> (<ID>)` instead, unless that project is a declared extra project, whose line in the briefing already lists it.

### 4. Recent history and open conflicts

- The last five entries of `docs/agents/spine-log.md` (date, version, trigger, first bullet). The file is newest last; present them newest first.
- The last five rows of `docs/agents/design-history.md` when it exists (spec title, completed date), newest first.
- In-flight spec header blocks (`docs/specs/*.md`, `docs/superpowers/specs/*.md`; the lines above the first `##` heading): for each line whose label is `Spine conflict:` (with or without the header block's `**` bold markers), queue the warning `unresolved spine conflict: <ID> in <path>`.

### 5. Print the briefing

Use exactly this shape; omit a table only when it would be empty and say so in one line.

```markdown
# Orientation: <project name from spine header>

Spine <version>, last amended <date>. <Purpose: the P statements joined into one or two sentences.>

## Constraints
- <each live C statement>

## In flight
| Issue | Title | State | Open sub-issues | Claim |
|---|---|---|---|---|
| ENG-140 | Widget pipeline | In Progress | 2 | active |

Also works issues from:
- <extra project name>: ENG-60 CI matrix (In Progress; assigned to you, active branch)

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

### 6. Offers, after the briefing

- `spine block stale`: offer `amend-spine` with trigger `regenerate block`.
- `possibly stale` or `claimed, no branch` claims: name them and suggest your human partner confirm whether those sessions are still live before you pick the same issue.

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
