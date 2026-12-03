# Folder project validation record

Started 2026-12-01 on branch `brad/home-repo-target-resolution`, for the design in `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` and the plan in `docs/plans/2026-11-30-target-repo-and-folder-projects.md`. This file holds Task 1's answers for the folder-project half; the plan's last task adds the commands run and the scenario results.

Nothing in this section touched a live Linear workspace: no Linear token was available to the session. Schema evidence comes from unauthenticated introspection of `https://api.linear.app/graphql` on 2026-12-01 (type and field names, argument types, and the schema's own descriptions). Documentation was read on the same date. Each answer says what is still unverified and the exact check to run.

## Open before building

### 1. One issue filter with a team id, an open state type, and a case-insensitive description match

**Answer: valid by schema, so the fallback is not applied.** `LinearClient.spec_parents` stays in the plan's tasks 4 and 5, and the audit gains no fallback row in task 15.

Evidence, from introspection:

```text
Query.issues(filter: IssueFilter, after: String, first: Int, ...): IssueConnection!
IssueFilter.team: TeamFilter                     TeamFilter.id: IDComparator (eq, neq, in, nin)
IssueFilter.state: WorkflowStateFilter           WorkflowStateFilter.type: StringComparator (nin: [String!])
IssueFilter.description: NullableStringComparator (containsIgnoreCase: String)
```

Linear's filtering guide (`https://linear.app/developers/filtering`) says every field named in a filter must match, the conditions being merged with a logical and, and lists `containsIgnoreCase` as the case-insensitive `contains`. The script already sends a team condition and a state condition in one filter (`issues_in_states`), which the live run of 2026-11-17 exercised.

Cost, from `https://linear.app/developers/rate-limiting`: a property costs 0.1 point and an object 1 point, a connection multiplies its children by the page size (50 when none is given), one query may not exceed 10,000 points, and an OAuth app has 5,000 requests and 2,000,000 complexity points an hour. `spec_parents` selects the same fields with the same page size as the existing listings, so a page costs what a page of `issues_in_states` costs, and the number of pages follows the number of matches (this repository's open to-spec parents on the team), not the size of the team.

Unverified:

- The query against a live workspace, including that a needle with `://` and slashes matches as written.
- How long the server takes to scan descriptions on a large team. Check: with the Action's token, run the `spec_parents` query on a team with several thousand open issues; record the duration, the page count, and the `X-Complexity` and `X-RateLimit-Complexity-Remaining` response headers.

### 2. How `project(id:)` answers for a deleted project and for another workspace's id

**Answer: never null. An id Linear cannot resolve is a GraphQL error, and a deleted project is probably still returned for 30 days, marked as trashed.**

Evidence:

- `Query.project(id: String!): Project!` is non-null, so a missing project cannot come back as `project: null`; the request fails with an error. The script classifies an error whose message contains `Entity not found`, or whose code is `ENTITY_NOT_FOUND`, as not found (`LinearClient._rejection`), and the live run of 2026-11-17 saw `Entity not found: Team` from `team(id:)` for a team the token could not read.
- The schema describes `Query.project` as also returning archived projects, and `Project.trashed` as true for a project in the trash, which is also archived and can be restored. Linear's guide (`https://linear.app/docs/projects`, "Delete a project") keeps a deleted project under "Recently deleted projects" for 30 days before removing it permanently.

Consequence for the plan, applied in this commit: task 4's `project_issues` selects `trashed` and raises `ProjectNotFound` when it is true, as well as for a not-found error and for a null project. That covers a deleted project whichever way Linear answers during the 30 days. An archived project that is not trashed is still listed; whether it is archived is the audit's question (decision 29's row `Folder projects / team`).

Unverified, each needing a scratch workspace and the Action's token:

- The exact error for a random UUID, and for a project id from a second workspace (expected: `Entity not found: Project`).
- Whether a project in the trash is returned by `project(id:)`, with which values of `trashed` and `archivedAt`, and what `issues(first: 1)` returns under it. Check: create a scratch project, delete it, and query it.
- The answer after permanent deletion (expected: the not-found error). This takes 30 days or a workspace that already has such an id.

### 3. Several project ids in one filter, or one query per project

**Answer: both are valid; the Action uses one query per project, and session recipes may use one filter.**

Evidence, from introspection:

```text
IssueFilter.project: NullableProjectFilter
NullableProjectFilter.id: EntityIdentifierIDComparator (eq, neq, in: [ID!], nin)
```

The comparator's description says an identifier that does not resolve matches nothing in `eq` or `in`. So `issues(filter: { project: { id: { in: [...] } } })` silently returns nothing for a project Linear does not return, and cannot tell a missing project from an empty one.

Consequence:

- The Action must report `folder project not found: <path>`, so it lists each project through `project(id:)`, one query per project, as the plan's task 5 already has it.
- The recipes in `references/graphql.md` that only build a view (orientation's project-scoped queries, the live-map lookup) may send one `issues` query with `project: { id: { in: [...] } }`. A project missing from that view is reported by the Action and the audit, not by the view. Task 11 writes them that way.

Unverified: the `in` form against a live workspace. Check: run one of the Spine recipes with two project ids, one of them a random UUID, and confirm the issues of the real project come back and no error is raised.

### 4. What the Linear MCP's issue calls return

**Answer: the description and the team id come back from both calls; attachments only from `get_issue`; the parent's description from neither.**

Evidence: the tool definitions of Linear's hosted MCP server as connected to this session, read on 2026-12-01. No call was made, so no workspace data was read; the definitions give the fields a caller may select.

| Wanted | `list_issues` | `get_issue` |
|---|---|---|
| Description | `description` | `description` |
| Team id | `teamId` (and `team`) | `teamId` (and `team`) |
| Project id | `projectId` (and `project`) | `projectId` (and `project`) |
| Parent | `parentId` only | `parentId` only |
| Parent's description | no | no; a second `get_issue` on `parentId` |
| Attachments | no | `attachments` |

`list_issues` filters by one `team` (name or id), one `project`, a `state` (type, name, or id), and a `query` that searches titles and descriptions. It has no team-id-plus-`containsIgnoreCase` filter and takes one project at a time.

Consequence:

- **The spec-parent lookup through MCP** is `list_issues` with the team and `query` set to the spec path, after which the session keeps the issues whose `Spec:` permalink names this repository. The GraphQL recipe is the precise form.
- **Orientation's tie test** (description, parent's description, attachments on In Progress issues) costs one `list_issues`, then one `get_issue` per In Progress issue for attachments and one per distinct parent. The GraphQL recipe reads all three in one query, so `references/graphql.md` stays the preferred route and MCP the fallback, as the access ladder already orders them.
- **The id rule** (decision 10) is checkable through MCP: `teamId` is selectable on both calls.

Unverified:

- The shape of the returned `team`, `project`, and `attachments` values, and how `query` matches (substring or full text, and whether case matters). Check: in a scratch workspace, call `get_issue` with `fields: ["teamId", "parentId", "description", "attachments"]` on an issue with a PR attachment, and `list_issues` with a `query` of a spec path in another case.
- Another MCP server, or an older version of this one, may select different fields. The contract already says to fall back to GraphQL when a call lacks what a rule needs.

## GraphQL recipes (plan task 11)

Checked 2026-12-01 without a Linear token and without a new introspection call. Each changed document in `references/graphql.md` was checked against the schema facts recorded above and against fields an existing recipe or the status Action's client already selects. None has been run against a live workspace.

| Recipe | Filter and fields | Evidence |
|---|---|---|
| Spec-parent lookup (Lifecycle reads) | `team: { id: { eq } }`, `description: { containsIgnoreCase }`, `project { id }` | Item 1's introspection; `project { id }` is selected by the Spine recipes |
| Live maps (Wayfinding) | `team: { id: { eq } }`, `project: { id: { in } }` | Items 1 and 3 |
| Open parents, In Progress and Needs Human, release scope (Spine) | `team: { id: { eq } }`, `project: { id: { in } }`, `project { id }` | Items 1 and 3 |
| In Progress and Needs Human (Spine) | `description`, `parent { identifier description }`, `attachments(first: 20) { nodes { url } pageInfo { hasNextPage endCursor } }` | `parent` and `description` are selected by the Lifecycle context query; the attachments connection and `url` are the client's `attachments` query |
| Extra projects, issues by number (Spine) | `team: { id: { eq } }` | Item 1 |
| Back-link mutation (Spine) | the literal `Project spine (OWNER/NAME): LINK` in `description` | text only; `projectUpdate` is unchanged |
| Issues of a project, permalink listing (Status Action) | copied from `LinearClient.project_issues` and `LinearClient.spec_parents` | the text each recipe shows was compared with the query the client sends, captured by replacing `_pages` in a scratch script |

Unverified, each needing a live workspace:

- Every recipe in the table, run once with `LINEAR_API_KEY`. Check: run each with the scratch team's id and two project ids, one of them a random UUID, and confirm the real project's issues come back with no error (item 3's check covers the `in` form).
- The complexity of the In Progress recipe, which selects `children` at the default page size and `attachments(first: 20)` for 100 issues. Check: run it on the scratch team and record the `X-Complexity` response header; if it exceeds Linear's limit of 10,000 points, lower `first` and page.
- The back-link line as Linear stores it. Check: append it to a scratch project's description with the mutation and read the description back.

## Release checks (plan task 19), 2026-12-01

Run on branch `brad/home-repo-target-resolution` for release 0.10.0, with Git 2.56.1 and Python 3.12.10. No Linear or GitHub call was made and nothing was created, changed, or deleted in any Linear workspace. The labels are those of `tests/target-repo-validation.md`, "Release checks": `unit` (a named test that ran and passed), `simulated` (a part run here as Git commands or calls into the status script, with stubbed Linear answers), and `needs live`. No scenario was run as an agent session.

### Commands and results

The same run as `tests/target-repo-validation.md` records: `git diff --check main...HEAD` exit 0 with no output; `python3 -m json.tool` exit 0 on all four manifests; `python3 -m unittest discover -s tests` ran 700 tests, `OK`; `claude plugin validate .` passed with one `ICON_MISSING` warning; the placeholder grep listed only the expected sets, the three folder placeholders appearing in `templates/folder-project.md` and `references/folder-projects.md` only.

### The status script, simulated

A scratch script imported `templates/status_action.py`, blocked every socket connection after the import, and ran these against scratch repositories:

- **Rendering.** `templates/issue-tracker.linear.md` rendered with every placeholder left no `{{`; `parse_contract` read the team key and id, the project id, the integration, a one-row path, and `project_shared` false for `no`. The rendered text carries the lead `**Which project a new item goes to.**`. The shared line read true for `yes`, `` `YES` ``, and `Yes`, and false for `{{PROJECT_SHARED}}`, `sometimes`, and an absent line. `templates/folder-project.md` rendered left no `{{` and gave a usable `FolderProject`; the unrendered template gave `placeholder values`.
- **Tracked files.** `Git.tracked(FOLDER_PATHSPEC)` listed committed files and a staged one, and not an untracked `tools/linear-project.md`.
- **`folder_projects`.** Usable: a file naming the home project, a file with blank lines before the heading whose shared line reads `YES`, two files naming one project with `no` and `yes`, and the staged file. Failures: `folder project ignored: api/linear-project.md (placeholder values)`, `folder project ignored: linear-project.md (at the repository root)`, `folder project ignored: ui/kit/linear-project.md (nested under ui/linear-project.md)`, and `folder project ignored: web/linear-project.md (no project line)`. `docs/vendor/linear-project.md`, without the heading, gave nothing.
- **`_Sweep._list_projects`** with a stub client: the home project first and each other id once (the home project's id named by a folder file was not asked for twice); a missing folder project gave `folder project not found: mobile/linear-project.md` and the run went on; a missing home project gave `run stopped: home project not found`; a repository with no folder file asked for the home project only, with no failure.

### Git commands, simulated

- `git ls-files ':(glob)**/linear-project.md'` lists committed and staged files, a root file once it is staged, and no untracked file. It does not list the files of a submodule or of a nested clone; run inside either, it lists that repository's own.
- `git diff --no-renames --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'` gave `M` for an edited file and `A` for an added one, staged or committed; it compares against the work tree, so an uncommitted edit counts. With no remote-tracking ref it fails with `fatal: bad revision` and exit 128. The first runs used the command without `--no-renames`; the `M`, `A`, and missing-ref results were the same with it. `git symbolic-ref refs/remotes/origin/HEAD` gave `refs/remotes/origin/main` once `git remote set-head` had run.

### Defect, fixed: the stale-copy check paired a deleted and an added folder file as a rename

With `docs/old/linear-project.md` deleted and `api/linear-project.md` added on the same branch, the command as first written (`git diff --name-status`, without `--no-renames`) printed one line, `R057	docs/old/linear-project.md	api/linear-project.md`, instead of a `D` line and an `A` line, before and after committing. Git's rename detection is on by default for `git diff`, and two folder files rendered from one template are similar enough to pair. With `--no-renames` the same diff printed `A api/linear-project.md`, `D docs/old/linear-project.md`, and the other lines. Every place that states the command reads only `A`, `M`, and `D`: `references/folder-projects.md` ("Which copy applies"), `templates/issue-tracker.linear.md` (the routing paragraph), `skills/orient-spine/SKILL.md` (section 1 step 1), and `references/settings-validation.md` (the `Folder projects / entry branch` row and its procedure), as do the spec and the plan. A session could then miss the `D` that should make it ask, and orientation queued neither line; folder-project scenario 26 sets up exactly this pair.

Fixed before release: those four files, and scenario 16, now state the command with `--no-renames`, and `tests/test_folder_project_contract.py` pins it in the reference and in the contract template. Rerun on the same scratch repository, the fixed command printed `A api/linear-project.md`, `D docs/old/linear-project.md`, `M ui/linear-project.md`, and `A web/linear-project.md`, the same with `diff.renames=copies` set, and still `fatal: bad revision` with exit 128 for a missing ref. The spec and the plan keep the first form as history; the spec's Deviations section records the change.

### Review of the pull request, fixed

An independent review of the pull request (2026-12-02) found four things, all fixed before release. No Linear call was made for any of them.

- **An `A` line was read as "this branch adds the file".** The stale-copy check compares the entry branch's tip with the work tree, so `A` also comes out when the entry branch deleted a folder file after the branch was cut, which is how a folder project is removed; the session would have created in the retired project with no question. Reproduced in a scratch repository: a clone cut before the removal printed `A ui/linear-project.md`. Now, for an `A` line, `git log --oneline -1 <remote>/<entry branch> -- <path>` tells the two apart. Run on scratch repositories, it printed nothing for a file the branch adds and the removing commit for a file the entry branch had. A shallow history that does not reach the removal still reads as an added file; `references/folder-projects.md` lists that among what remains. Scenario 52 covers the case.
- **`<remote>` was unnamed** in the check. The reference and the contract's routing paragraph now say it is the remote this repository's PRs are opened against, and to ask when none or more than one fits.
- **The spec-parent lookup recipe had no paging.** It now takes `first: 50` and `after`, selects `pageInfo`, and says to page to the end before concluding the spec has no parent. Not run against Linear.
- **The audit skill said an audit needs no fetch** while the reference fetches under "Path checks" and the new entry-branch row relies on it. The skill now names that one fetch, and the folder-project procedure says it runs whether or not the Action rows apply, with a failed fetch leaving the row `UNVERIFIED`.

### Second review of the pull request, fixed

A second independent review (2026-12-02), of the fixes above, found nine things, all fixed before release. No Linear call was made for any of them. The commands below ran on scratch repositories with Git 2.56.

- **The history check asked about a file the branch adds back.** `git log --oneline -1 <remote>/<entry branch> -- <path>` reads the entry branch's whole history, so a removal from before the branch was cut also printed, and a branch re-adding a retired folder file was asked about. The check is now `git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>`, which reads only the commits the entry branch has that the work tree's commit lacks. It printed nothing for a file added back after the removal and for a new file, staged or committed, and the removing commit for a work tree cut before the removal, also when the removal arrived through a `--no-ff` merge.
- **A file that only ever lived on a merged side branch read as added.** Without `--full-history`, Git's history simplification skipped the side branch's removal; with it the removing commit printed. One false question remains and is listed in the reference: a branch that adds a removed file back is asked when the entry branch later merges an older branch that still carried the file (the merge commit prints, with or without the flag).
- **A non-ASCII folder name defeated the history check.** `git diff --name-status` printed `"caf\303\251/linear-project.md"`, and that quoted form passed to `git log` printed nothing, which read as an added file. Every statement of the comparison is now `git -c core.quotePath=false diff --no-renames --name-status ...`, which printed `A café/linear-project.md`; the history check on that path printed the removing commit. The `A`, `M`, and `D` lines and `fatal: bad revision` with exit 128 for a missing ref were the same with the option.
- **The check's questions had no answer for a run with nobody there.** A line that asks now gets the mixed-paths answer (the home project and `SYNC-TODO: confirm project for <ID>`); an unclear remote runs the check against each remote that has the ref. Not run as a session.
- **"No remote fits" asked a repository with no remote which remote to read.** No remote is now no check; the question is for several remotes.
- **The contract's bullet named the remote more loosely than the reference.** It now carries "by its URL" and the fork case too.
- **The spec-parent search paged only in the GraphQL recipe.** The contract's "Finding and reading a spec parent" bullet and the reference now say to read every page of results whichever tool runs the search. How many results the Linear MCP's issue search returns per call is unverified.
- **Orientation reported a file the entry branch removed as `folder project not on entry branch`.** It runs the same history check and queues `folder project removed on entry branch: <path>` for that case.
- **The audit row said a one-sided file disagrees "until it lands", and the audit had two answers for an unclear remote.** The row now says a removed file means the work tree is behind, and the row is `UNVERIFIED` where the session rule would ask which remote; settings case 35 covers both.

### Third review of the pull request, fixed

A third independent review (2026-12-02), of the fixes above, found all nine holding and five things in the new text, all fixed before release. No Linear call was made for any of them.

- **The unattended answer was too broad.** Any line that asks sent the item to the home project, so a `D` line for a folder file the entry branch had added elsewhere sent a sub-issue under a `Design System` parent, and top-level work under `ui/`, to `Shop`. The answer now applies only when a line bears on the item: top-level work with a path under the line's folder or with no paths, or a sub-issue whose parent's project is not one of this work tree's projects when the line is a `D`. Any other item is created where the rules give. Scenario 59 covers it. Not run as a session.
- **A folder name holding a quote or a backslash still printed quoted.** With `core.quotePath=false`, the comparison printed `A "quo\"te/linear-project.md"` and `A "back\\slash/linear-project.md"` on a scratch repository, and the history check on the printed form printed nothing, where the real path printed the removing commit. Git escapes those characters whatever the setting. The session now asks about a path that printed inside double quotes, and about a history check that fails (the reviewer saw `fatal: bad revision` with exit 128 on a `HEAD` with no commit; that case was not rerun here). Orientation keeps its first line for such a path, and the audit says the two could not be told apart. Scenario 60 covers it.
- **The remote rule left out one remote that does not fit**, and **the contract's bullet left out "once per work tree"**. Both texts now ask "when several fit, or none of those present does", once per work tree.
- **A sentence about the remaining false question split two sentences that belong together** in "Which copy applies". It now closes the paragraph.

### Scenarios in `tests/folder-project-scenarios.md`

Every named unit test exists and passed. None of the 60 scenarios was run as an agent session.

| Scenarios | Unit tests (passed) | Simulated here | Not run |
|---|---|---|---|
| 1 to 15, 18, 21 to 25, 35, 37 to 41, 43, 45, 47 to 51 | as each scenario names them | nothing | the agent session |
| 16, 19 | `test_stale_copy_check_asks_on_d_and_m_not_a`, and for 19 `test_an_a_line_the_entry_branch_removed_is_asked_about` | the `A`, `M`, and `D` lines, with the command as it now stands; for 19, the history check prints nothing | the agent session |
| 52 | `test_an_a_line_the_entry_branch_removed_is_asked_about`, `test_stale_copy_check_tells_an_added_file_from_a_removed_one` | the `A` line and the removing commit from the history check | the agent session |
| 53, 54 | `test_history_check_reads_only_what_the_entry_branch_gained` | for 53, the `A` line and nothing from the history check; for 54, the unquoted path and the removing commit | the agent session |
| 55, 56 | as each scenario names them | nothing | the agent session |
| 57 | `test_a_removed_folder_file_gets_its_own_line` | the `A` line and the removing commit, as for 52 | the agent session |
| 58 | `test_spec_parent_search_reads_every_page`, `test_spec_parent_lookup_pages_to_the_end` | nothing | needs live |
| 59 | `test_unattended_answer_is_only_for_a_line_that_bears_on_the_item`, `test_stale_copy_check_narrows_the_unattended_answer` | nothing | the agent session |
| 60 | `test_a_path_the_history_check_cannot_read_is_asked_about`, `test_stale_copy_check_asks_about_a_path_it_cannot_read` | the quoted `A` line, and nothing from the history check on the printed form | the agent session |
| 17 | `test_stale_copy_check_asks_on_d_and_m_not_a` | `bad revision` with no ref | the agent session |
| 20 | `test_routing_paragraph`, `test_no_folder_file_lists_only_the_home_project` | the sweep asks for the home project only | the agent session |
| 26 | `test_reads_every_project` | the fixed command on this scenario's setup gives the `A` line and the `D` line (it gave one `R` line before the fix above) | the agent session |
| 27 | none named | nothing | the agent session |
| 28 to 32 | as each scenario names them | each failure line, the file without the heading, and the untracked file | the agent session and the audit run |
| 34 | `test_folder_project_linear_does_not_return`, `test_home_project_not_returned_stops_the_run` | both lines with a stub client | the Action on a real repository |
| 36 | the four shared-line tests the scenario names | the shared line's readings | the agent session |
| 46 | the three setup tests the scenario names | the rendered file is usable | the agent session |
| 33, 42, 44 | as each scenario names them | nothing | needs live |

Counts: 59 scenarios carry unit tests, all passed (27 names none); 18 had a part simulated here (16, 17, 19, 20, 26, 28 to 32, 34, 36, 46, 52 to 54, 57, 60); 4 need live (33, 42, 44, 58); all 60 remain unrun as agent sessions. README scenarios 33 to 35 are agent sessions against a live Linear workspace and were not run. The setup and migration traces for new and existing repositories are in `tests/target-repo-validation.md`.

### Still unverified

- Every recipe changed in `references/graphql.md` (the table under "GraphQL recipes" above) and the audit's new `AuditSpecPermalinks` query in `references/settings-validation.md`: none has been run against a live workspace, and none was validated against a schema in this release, since fetching the schema was outside this run.
- The query complexity of the In Progress and Needs Human recipe and of the release-scope recipe, both of which read nested connections across several projects.
- The status Action on a real repository with folder files: the tracked-files read in a workflow checkout, a trashed or deleted project, the permalink listing's cost on a large team, and the shared-project rules (scenarios 34, 42, 43, 44).
- A folder on another team, and an archived or renamed folder project, as the audit sees them (scenario 33; settings case 36).
- The Linear MCP's `get_issue` and `list_issues` fields, how `query` matches (item 4), and how many results one call returns before the spec-parent search must page (scenario 58).
- Every agent-session part of the scenarios above and of README scenarios 33 to 35, in Codex and in Claude Code.
