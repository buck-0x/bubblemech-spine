# Linear settings validation

Read with `validate-linear-settings`. These are audit queries, not provisioning recipes. Ordinary sessions still use the contract's access ladder and trust its configuration.

## Expectations and results

Use explicit repository policy first, including existing label/state mappings and linked instructions. For the overridable recommendations below, use the plugin default only when no explicit expectation exists. Quote an override's source and evaluate that check against it. An override for parent auto-close does not override child or inactivity auto-close. Ambiguous policy is `UNVERIFIED`, not an invented default. When the contract's `Release tracking` is `on`, its Completion scope section makes all three auto-close expectations required: a mismatch is `FAIL`, not `WARN`, and a contract that also explicitly permits one of them is a policy conflict reported `UNVERIFIED` with the contract named as the next step.

| Check / scope | Required invariant or default expectation | Evidence and interpretation |
|---|---|---|
| Contract / local | Real team ID/key and project ID/name; boolean GitHub integration setting | Missing, `none`, or template placeholders fail; no automatic migration. |
| Team / workspace | ID resolves to the configured key and an active team in the authenticated workspace | An archived/retired team or key mismatch fails. An inaccessible or unresolved lookup is unverified, not proof of deletion. |
| Project / workspace | Configured ID resolves to a non-archived project | A renamed project with the same ID warns about the stale name; an archived project fails. An inaccessible or unresolved lookup is unverified. Team association is the next row. |
| Team / project | The contract's team is among the configured project's teams; the team is derived from the project | Compare IDs after paging `project.teams`. Not among them fails: the contract is wrong for Linear (for example after a team move); name the project's teams and the next step, `migrate-linear-tracking`, which proposes the Team line rewrite. A project on several teams that include the contract's passes. An unresolved project leaves this unverified. |
| Labels / team and workspace | Applicable `agent` and five triage roles from the contract | Default triage names: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. Honor overrides and explicit workflow exceptions. Include workspace/inherited labels; only active, applicable non-group labels qualify. Resolve by configured ID when provided; ambiguous names are unverified. Wayfinder labels provisioned on demand are not setup failures merely because absent. |
| Workflow / team | Every configured role resolves to an active effective state; Needs Human has type `started` | Default Todo: `unstarted`; In Progress and In Review: `started`; Done: `completed`. Honor mapped names. Inherited states count when effective for this team. A missing required role or wrong category fails; don't invent a replacement. |
| Extra work projects / team | Every project on the contract's `Also works issues from` line resolves by ID to a non-archived project on the configured team | Resolve each with `AuditProject` and page its teams. Archived, unresolved after a complete authorized read, or not on the configured team fails; nothing is ever created there, but orientation would list the wrong work. A renamed project with the same ID warns about the stale name. An inaccessible lookup is unverified. Absent line or `none`: `N/A`. When `Team / project` fails, also check each extra against the project's teams, which the corrected Team line will name: one not on them is a split `WARN` (`off the project's team`) whose next step is `migrate-linear-tracking`, which proposes removing it. List the declared extras in the report header. |
| Folder projects / local | Every folder file parses, holds a real name and id, is not at the root, and is not nested under another | None found: `N/A`. Any violation: `FAIL`, naming the file. A file naming the home project, a project also listed under `Also works issues from`, or two files for one project with different shared lines: `WARN`. A `linear-project.md` without the heading, or one that is not tracked, is listed as ignored. List the tracked files with `git ls-files ':(glob)**/linear-project.md'` and judge them as `references/folder-projects.md` does ("The folder file", "Invalid files"): a folder file is one whose first non-blank line is `# Linear project for this folder`. A `FAIL` names the file with the status Action's reason for it: `at the repository root`, `nested under <path>` (the outer file's path), `no project line`, or `placeholder values`; a name or id reading `none` is not real either, and the Action reports it as `folder project not found: <path>`. Untracked copies are listed by `git ls-files --others --exclude-standard ':(glob)**/linear-project.md'`. Ignored files change no result. |
| Folder projects / entry branch | The folder files tracked in the work tree and on the entry branch tip are the same | A file on one side only, or differing: `WARN`, naming the side; sessions here and the status Action disagree until the two sides match. Compare with `git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'` against the remote-tracking ref, which the fetch under "Path checks" refreshes: `A` is on the work tree's side only, `D` on the entry branch's only, `M` differs. For an `A` path, `git log --oneline -1 --full-history HEAD..<remote>/<entry branch> -- <path>` printing a commit means the file was removed there since this work tree's commit, not added here: say which, and for a removed one that the work tree is behind and nothing is waiting to land. For a path that printed inside double quotes, or a history check that fails, say that the two could not be told apart. The entry branch is the first row of the Promotion path, or the default branch without that section. No remote-tracking ref, or a remote the audit cannot name: `UNVERIFIED`. No folder file on either side: `N/A`. |
| Folder projects / team | Each id resolves to a non-archived project whose teams include the contract's team | Archived, missing, or on another team only: `FAIL`. Renamed with the same id: `WARN`, as for the home project. Resolve each usable file's id with `AuditProject` and page its teams, comparing team ids, never keys (`references/target-repo.md`, "Ids Linear does not return"). An inaccessible lookup is `UNVERIFIED`. No usable folder file: `N/A`. |
| Folder projects / contract text | With at least one folder file, the installed contract carries the routing paragraph under "Where issues live", which opens with the lead `**Which project a new item goes to.**` | Missing: `FAIL`; skills outside this plugin read only the contract, create in the home project, and can publish a second parent until migration adds the text. Next step: `migrate-linear-tracking`. No folder file: `N/A`. |
| Shared line / local | Each shared line reads `yes` or `no` | Any other value: `WARN`; it is read as `no`. The value is compared without regard to case, with or without backticks, as the status Action and orientation read it. The shared lines are the contract's `Shared with other repositories` line under "Where issues live" and each folder file's. An absent line is `N/A` for its project, which reads as `no`. |
| API key variable / local | The contract's `API key variable` line under "Where issues live", when present, holds a plain environment variable name (`^[A-Za-z_][A-Za-z0-9_]*$`), with or without backticks | Anything else, an empty value and an unrendered placeholder included: `FAIL`; the GraphQL rung stops on it, so correct the line. Its text is never used as a variable name or placed in a command. An absent line is `N/A`: it reads as `LINEAR_API_KEY`. Whether the named variable is set is access, not a finding, and its value is never printed. |
| Coordination section / local | When the contract has a `## Coordination` section: its five lines are present (`Max workers`, `Lease script`, `Coordinator seat`, `Local resources`, `Always ask`); `Max workers` is a whole number of 1 or more; the `Lease script` path is relative and stays inside the repository; the seat line and every Shared resources row use a whole number above zero followed by `m` or `h`, with no maximum over `24h` and no TTL over its maximum; every row has six cells, none empty; names are lowercase letters, digits, and hyphens, at most 191 characters, unique, and not `coordinator`; no `{{` remains (`references/coordination.md`, "The section's lines") | No section: `N/A`. Any violation, a missing line included: `FAIL`, naming the line or the row and the cell. An empty table and `None granted.` are valid. |
| Lease script / local | When the contract has the section: the file its `Lease script` line names exists, is executable, and `git hash-object` of it equals that of the plugin's `templates/agent-lease.sh`. The audit never runs the script | No section: `N/A`. No `Lease script` line, or a path outside the repository: `N/A`, since the row above fails on it. Missing or not executable: `FAIL`. A different id: `WARN`. For all three the next step is "run migrate-linear-tracking, which proposes the replacement". |
| Shared line / project | For each of this repository's projects marked `no` or unmarked: no issue in it carries a `Spec:` permalink naming another repository | One that does: `WARN`; another repository creates here, so set the line to `yes`. A project marked `yes` is `N/A`: the line is a statement and nothing verifies it. A project is marked `yes` when any of its lines says so, the contract's or a folder file's (`references/folder-projects.md`, "The project for a path"). Read each project with `AuditSpecPermalinks` ("Folder projects and shared lines" below) and keep the issues whose permalink names a repository other than this one, compared without regard to case; the evidence names them and the file whose line to change. |
| Lands-in lines / project | For each of this repository's projects marked `no` or unmarked: no open issue in it carries a `Lands in:` line naming another repository, leaving out a line in the awaiting-placement form, `Lands in: <URL> (awaiting placement)` (`references/cross-repo.md`, "Whose issue it is"). Open issues only, unlike the `Shared line / project` row: a closed ticket's line is history | One that does: `WARN`, with two causes to tell apart. Another repository's work sits here: set the shared line to `yes`. Or the ticket's line was changed when its work moved and the ticket was left behind: move the ticket (`references/cross-repo.md`, "Placing a ticket"). A project marked `yes` is `N/A`. |
| Cross-repository text / contract | When this repository takes part in a cross-repository feature, the installed contract carries the opening words `**Tickets that land in another repository.**` and every clause of the cross-repository text set whose section is installed (`references/cross-repo.md`, "The edit set's clauses"; the `Also merged on this team` paragraph only where the contract has a `## Promotion path` section). It takes part as a member when the briefing's `## Led elsewhere` would have a row: one of its open issues, in orientation's sense, sits under a parent whose `Spec:` permalink names another repository, with or without a line of its own. It takes part as a lead when one of its open to-spec parents is cross-repository. A line naming another repository, on an issue in a project this repository shares, does not count: this repository takes no part. The member test reads the open issues of this repository's projects with each one's parent, as the relations recipe does; the spec-parent lookup cannot serve it, since it keeps only parents whose permalink names this repository. The lead test reads the open-parents recipe with each sub-issue's description line | Opening words missing: `FAIL`; skills outside this plugin create every ticket by this repository's rules and write `Part of` for a parent they cannot see the scope of. Next step: `migrate-linear-tracking`. Opening words present and a clause missing: `WARN`, naming the clause by its fixed phrase. Takes no part: `N/A`. A lead that never installed the set writes no line itself, so the row reads `N/A` for it until a migrated member's own run writes one under its parent, and `FAIL` from then on. A member's ticket with no line, in a project marked shared, is tied to nothing until its first PR here, so the member test does not see it before then. |
| App reach / status Action | For each open to-spec parent of this repository with a sub-issue on another team, and for each open issue of this repository blocked by an issue on another team: the status Action's Linear app is granted that team (`references/cross-repo.md`, "Order across repositories") | The app's team access cannot be read from a session, and no Linear page was found that lists it (`docs/specs/2026-10-27-promotion-path-design.md`, live run of 2026-11-17): `UNVERIFIED`, naming each team key. The next step is the install step in `docs/guide.md` ("Linear OAuth app"), repeated by a workspace admin with this repository's own team and every named team selected. Its own team is selected again because what a repeat does to the first selection was not run (`tests/cross-repo-validation.md`). No such parent or issue, or no status Action installed: `N/A`. |
| Release tracking / local | `Release tracking` line reads `on` or `off`; with `on`, every mapped stage names a status and a scope label is named | An absent section is `off`. A mapped row reading a name not on the team fails below; `none` rows are unmapped stages, not failures. |
| Scope label / team and workspace | With release tracking on: the configured scope label (default `scope:release`) is an active, applicable label | Same applicability rules as the triage labels. Off: `N/A`. |
| Stage states / team | With release tracking on: every mapped stage resolves to an active effective state whose type is `unstarted` or `started`; Done resolves to `completed` | A mapped stage in a `completed` or `canceled` category fails: unfinished release work must stay non-completed. Off: `N/A`. |
| Git automation into stages / team and target branch | With release tracking on: no effective rule for any event or target branch lands in a mapped stage status | A rule into a stage would infer deployment or acceptance from Git events; FAIL. Off: informational. |
| Release automations / team | With release tracking on or a multi-row path: manual check that no Linear Releases automation moves issues into Done or a stage without the contract's evidence, and that none lands in a path status (a release automation there would be a second writer for the path, beside the Action) | The inspected schema exposes no documented read field; report `UNVERIFIED — manual verification required: Settings > Team > Workflows & automations > Release automations`. Next step names the exact change for a human: remove or retarget any automation that lands in a path status. One-row path with release tracking off: `N/A`. |
| Inactivity auto-close / team | **Default: disabled** | `autoClosePeriod: null` means disabled per schema. A positive period enables it; include period and `autoCloseStateId`. Do not treat an absent/error field or an undocumented value such as zero as disabled. |
| Parent auto-close / team | **Default: false** | `autoCloseParentIssues`; parent closure can precede the parent work's completion checks. Null is unverified unless the current schema documents its effective meaning. |
| Child auto-close / team | **Default: false** | `autoCloseChildIssues`; closing a parent can otherwise mark unfinished children complete. Null is unverified unless documented. |
| Auto-archive / team | Informational unless repository policy sets an expectation | Report `autoArchivePeriod` separately; it is not inactivity auto-close. A value alone is not a policy violation. |
| Git attachment format / authenticated account | **Default: `Title+Repository`** | A viewer preference for displaying GitHub/GitLab attachments. Read only when a supported field and value semantics are verified; otherwise manual verification is required. |
| Branch template / workspace; generated branch / scoped issue | Complete issue identifier plus any repository structure/prefix | Inspect `Organization.gitBranchFormat` and an existing scoped issue's `branchName`. Null format selects Linear's default. See Branch naming below. |
| GitHub integration / repository | Coverage agrees with the contract's boolean | Team automation rules or a workspace integration record alone do not prove repository coverage. Require current repository-specific evidence or mark unverified. |
| Team / repository property | With the contract's `Repository property` line naming a team property: its value on this repository names the contract's team (key, name, or id, compared case-insensitively). A named project property (such as `linear-project`) is a split row: its value names the contract's home project (name or id), which is the only project compared with it; a folder project never is | Read with `gh` per "Repository property" below. A different value warns, and its next step follows the `Team / project` verdict: when that row passes, the property is stale (an organization administrator, or a repository administrator where the property allows it, updates it); when it fails and the value names one of the project's teams, the contract is stale (`migrate-linear-tracking`); when it fails and the value names none of them, both need review. No line or `none`, no GitHub `origin`, a personal-account owner, a fork, the property absent from the schema, or no value: `N/A` with the reason. `gh` missing or signed out: `UNVERIFIED` with the exact next step. Any other HTTP failure, or a multi-select value with several entries: `UNVERIFIED`. The property alone never fails the audit. |
| PR automations / team and target branch | With integration true: `review` routes to mapped In Review, `merge` to mapped Done; respect explicit documented routes | Resolve effective rules below. With integration false, automatic transitions are `N/A` for the manual route, not missing-automation failures. Manual workflow states still need validation. An unclear integration value leaves the route unverified. Under a multi-row path or the `action` driver this row is replaced by Path automation / team and path branches below, of which the single merge-to-Done check is the one-row `linear` case. |
| Promotion path / local | The contract's `## Promotion path` section parses (table, `Release record`, `Status driver`, `Also merged on this team`, `Role statuses`, `Secret store`): rows are ordered, a branch row comes first, there is at most one release row and it is last, a release record is named when a release row exists, and "Also merged on this team" parses when present | An absent section is the one-row default for the default branch, reported PASS with that source. A section that does not parse is FAIL, naming the line. Next step: edit the named line in `docs/agents/issue-tracker.md`. |
| Path states / team | The last row resolves to a `completed` state; earlier rows to active `started` states; all distinct from each other, from the role statuses, and from mapped release stages. The contract's `Role statuses` line agrees with the "Triage labels" overrides for Todo, In Progress, In Review, and Needs Human | FAIL on a missing state, a wrong category, or a duplicate. A `started` state that is none of a role status, a release stage, a path status, or an also-merged status: WARN, since blocker checks read it as not merged. When the `Role statuses` line and the overrides disagree, or one is present without the other where an override renames a role status: WARN, naming both values; the next step is to edit whichever is stale (migrate-linear-tracking adds the line). Without the line the roles take their canonical names. |
| Status driver / local | `Status driver` reads `linear` or `action` | Absent means `linear` on a one-row path and `action` on a multi-row path; any other value is FAIL. Report the effective driver and its source. |
| Status Action / repository | The workflow `.github/workflows/status-action.yml` is installed on the default branch (where schedules and `workflow_run` read it) and on the entry branch (where its pushes read it), and the script `.github/scripts/status_action.py` on the entry branch (every run checks out the entry branch and runs the script from there, so it is not required, and not checked, on the default branch); a one-row path has one branch for both. Each installed copy of the workflow equals the output of `python3 <plugin>/templates/status_action.py --render-workflow <plugin>/templates/status-action.yml --contract docs/agents/issue-tracker.md --default-branch <default>`; the script equals `<plugin>/templates/status_action.py`; the latest scheduled run succeeded within two intervals | Compare byte for byte. A difference is WARN that names the file (workflow or script) and names `migrate-linear-tracking` as the next step, which proposes the replacement; a difference in the rendered branch or tag filters means the contract and the workflow disagree. Not installed (a file missing from a branch named above): WARN on a one-row path ("statuses depend on sessions"), FAIL on a multi-row path, naming the file and the branch (next step: run `setup-linear-tracking` or `migrate-linear-tracking` to install it). A failing run (including one that could not obtain a Linear token or read the configured team, or one whose job summary carries a failure line from "Status Action reports" below) or no recent scheduled run: WARN, noting that GitHub delays schedules and disables them in public repositories after 60 days without activity. Run history unreadable, or the renderer not runnable: UNVERIFIED with the reason. The renderer needs no network and writes nothing; the audit never saves its output into the repository. |
| Path automation / team and path branches | Driver `linear` with integration true: each branch row's effective `merge` rule lands in its status. Driver `action`: each path branch's effective `merge` rule is no action. Either driver: no `draft`, `start`, `review`, or `mergeable` rule on a path branch lands in a path status | Resolve effective rules as in "PR automations" below, for each path branch as the PR target. FAIL otherwise, naming the branch, event, and status. Next step: change that rule in Settings > Team > Workflows & automations, noting that it applies to every repository on the team. This replaces the single merge-to-Done check, which is its one-row `linear` case. |
| Default merge rule / team | One-row path: the `targetBranch: null` merge rule lands in Done, as above. Multi-row path: the effective merge rule for targets outside the path (the `targetBranch: null` default) is no action | FAIL for any other rule on a multi-row path: a merge into any other branch (a stacked PR, `release/*`) would move an issue to a step its change has not reached, mark it released, or park it in another `started` state that the reconciliation rule will not touch. The next step names the change (set the default merge rule to no action) and its effect on every repository on the team. |
| Commit-message linking / team and repository | Multi-row paths only: a closing word in a commit message cannot reach the default branch (commit linking off, or squash messages built from the PR title only) | `UNVERIFIED — manual verification required` until a human confirms: check the repository's squash-merge message setting and Linear's commit linking in Settings > Integrations > GitHub. One-row path: `N/A`. |
| Path branches / repository | Every path branch exists on the remote, and blocks force pushes and deletion | A missing branch is FAIL (next step: create it from the entry branch). Force push or deletion allowed: WARN (next step: add a branch protection rule or ruleset). Protection unreadable: UNVERIFIED. |
| Spine gate / entry branch | With a spine and an entry branch that is not the default: the existing spine gate expectations apply to the entry branch | FAIL when `validate-spine` is required on another path branch and the installed workflow predates the entry-branch check, since every promotion carrying an amendment would then fail it; next step: replace the workflow with the plugin's current template. No spine, or the entry branch is the default: `N/A`. |
| Shared team / team | Informational: the team's branch rules apply to every repository linked to this team, including repositories that do not use this plugin | List each effective rule (event, target pattern, status). A repository whose path disagrees with them shows a Path automation FAIL, with `Status driver: action` named as the next step. Never FAIL on its own. |
| Loops / team and workspace | Informational: lists the loops on the team and on the workspace with their triggers, read through the `### Loops` recipe in `references/graphql.md`, so a loop that writes statuses on the path is visible | A loop's backward move is a hold and its move past the evidence is reported as ahead of evidence; neither needs a separate rule. The loop field names are unconfirmed, so a failed or partial read is `UNVERIFIED` ("loops unknown", never "no loops"), and the row is never FAIL. The next step names the loop for a human to check against the promotion path. |

Results:

- `PASS`: verified match, naming its source. Manual confirmation can satisfy a check but is labeled **manual**, never GraphQL-verified.
- `FAIL`: confirmed mismatch against a required invariant or an explicit repository expectation.
- `WARN`: mismatch against an overridable plugin default, stale display name, or documented risk without an explicit prohibition. A default is a recommendation, not authority to change team settings.
- `UNVERIFIED`: absent/partial/ambiguous evidence or policy. Include the reason and exact next step.
- `N/A`: a check does not apply; include why. An unavailable API field is never N/A.

Report all rows; split combined rows when their parts have different results. When `Team / project` fails, the team-scoped rows (labels, workflow and stage states, Git automation into stages, release automations, auto-close, PR automations) describe the contract's team rather than the project's: say so in their evidence. When the project has a single team, also evaluate those rows on it as split rows marked `(project's team)`, so what migration must remap shows before it runs, and repeat the audit after migration rewrites the Team line. Overall: **FAIL** if any failure exists; otherwise **INCOMPLETE** if any applicable check is unverified; otherwise **WARN** if warnings remain; otherwise **PASS**. Informational auto-archive has no effect unless an explicit expectation exists. A FAIL summary still lists outstanding unverified checks.

Format: `Check / scope | Expected (source) | Actual (evidence) | Result | Next step`. Header: repository, observation time, authenticated viewer/workspace, configured team, this repository's projects (the home project, then each folder project with the folder file that names it, each with its shared line), and audited target branches. Evidence identifies query/field and entity ID or a manual source; keep response dumps and credentials out of the report.

The header also names each repository property the contract lists, with the value observed or the reason there is none (`N/A` or `UNVERIFIED`, as in its row).

## Status Action reports

The Action's job summary and failure output name issues by identifier and status only. Validation reads the latest scheduled run, and any line below marks a run as failing or as carrying an issue a human must look at.

Failure lines (the run exits non-zero; each is a WARN on the Status Action row):

- `path evidence unavailable: <ID> (git history unavailable)` or `(GitHub unavailable)`
- `path history unreadable: <ID>`
- `Linear unavailable: <ID>`
- `run stopped: <reason>`
- `run stopped: home project not found`: Linear did not return the contract's project id, which is not an outage; the `Project / workspace` row says why.
- `folder project ignored: <path> (<reason>)` with `<reason>` one of `at the repository root`, `nested under <path>` (the outer file's path), `no project line`, or `placeholder values`: the run moves every other issue as usual; the `Folder projects / local` row fails the same file.
- `folder project not found: <path>`: one line per folder file whose project Linear does not return; the run goes on; the `Folder projects / team` row fails the same file.
- `Ready for Dev not recorded: <ID> (the team has no status <name>)`
- `Linear team not readable: <KEY> (grant the status Action's OAuth app access to team <KEY>)`: for a private team, the app has usually never been installed; install it once through the OAuth consent URL in `docs/guide.md`, "Linear OAuth app" section.

Informational reports (the run still succeeds; list them under the row without a result change):

- `path held: <ID> (moved back to <status>)`
- `path ahead of evidence: <ID>`
- `path evidence off-path: <ID> (PR #<number> into <branch>, merged <days> days ago)`
- `path not advanced: <ID> (at <status>)`: the issue has path evidence but sits at a status this repository's path does not rank, so the run leaves it where it is. Under a cross-repository parent it has a second cause: two repositories that list one project have different paths, and the member's run set a status on the lead's parent that the lead's path lacks. The lead's run reports the line until the member's run completes the parent (`references/cross-repo.md`, "Order across repositories").
- `path open PR: <ID> (PR #<number>, open <days> days)`
- `spans repositories: paths disagree: <ID>`
- `spans repositories: <ID> (no record from <repository>)`
- `parent ahead of sub-issues: <ID>`
- `parent sub-issues all canceled: <ID>`
- `parent not followed: <ID> (PR #<number>)`: a parent in one of this repository's projects that a person set at a path status, which is not this repository's to-spec parent, and which has an open or merged PR attached here that neither closes it nor is a sub-issue's PR (one closing a sub-issue or naming the parent with `Part of`) nor a revert. The Action does not move it with its sub-issues; a person moves it, or links the PR with `Part of` or a closing word
- `spec in another repository: <ID>`: an implementation-scope parent in one of this repository's projects with the `agent` label, no `Migrated from` line, and a `Spec:` permalink naming another repository. It is reported before the entry step once every implementation-scope sub-issue has merged (by its Linear status, or by a merged PR here into a path branch) or been canceled, with at least one merged, unless the spec's repository has an open or merged PR linked to it and no sub-issue merged by a PR here (old-name attachments after a rename do not silence it); a sub-issue gone from Linear is skipped, and a failed Linear read leaves the parent unreported without failing the run; and on every run while a person has set it at a path status, where it follows its sub-issues like any approved parent. A person checks whether this repository was renamed or transferred, or the parent belongs to the other one. The line names the issue only, because job summaries can be public. In a project marked shared with other repositories, another repository's parents are expected: the line is printed at collection only when one of the parent's sub-issues merged through a PR here, and an approved parent in which the run sees no work of this repository is neither followed nor reported (`references/folder-projects.md`, "Shared projects"). Its second meaning: where the lead's parent sits in a project that is one of this repository's own (its home project or a folder project) and both repositories are on one team, this repository's run also follows that parent and prints the line on every run (in a project marked shared, only once this repository has a PR for one of its tickets). The parent is led from the repository its permalink names, and nothing needs fixing.
- `status changed during write: <ID> (now <status>)`
- `Ready for Dev not recorded: <ID> (<reason>)` with `<reason>` one of `no release evidence block`, `Ready for Dev unmapped`, `stage already set`, `<stage> ticked before Ready for Dev` (a later stage's line is ticked while Ready for Dev's is not), `<dependency ID> at <status>`, or `at <status>` (the issue itself is at Needs Human or another status the contract does not place before the stage; once the Ready for Dev line is ticked, neither this nor the previous reason is reported)
- `Ready for Dev not recorded: <ID> (description changed during write)`
- A change line in the job summary carries a cause when the Action set the entry status that Linear should have set: `<ID>: <from> -> <to> (PR #<n>, cause: <cause>)`, where the cause is `no PR attachment in Linear` or `Linear did not apply its merge rule`. A repeated cause means the team's rule or the integration needs a human's attention. (`Status repaired to <status>: <cause>` is a session's repair line in its completion summary, not an Action report.)

## Orientation warnings

`orient-spine` queues these lines under the briefing's Warnings; a sweep counts them per repository. Each names its cause and the next step. They are not audit results, and validation lists them only where your human partner asks.

- `lands-in line unreadable: <ID>`: the issue carries two `Lands in:` lines, or one that does not parse, and is read as having none. Edit the description so it holds one line, `Lands in: https://<host>/<owner>/<name>`, naming the repository the ticket lands in.
- `shared line may be wrong: <project>`: an open issue in a project marked `no` carries a line naming another repository. Two causes. Another repository's work sits in a project that claims to have none, which includes a member's ticket placed, correctly, in a project the lead and the member both own: set the shared line to `yes`. Or the ticket's line was changed when its work moved and the ticket was left in this project: move the ticket (`references/cross-repo.md`, "Placing a ticket"). A line in the awaiting-placement form never raises it.
- `lands in <repository>, worked here: <ID>`: the issue's line names another repository, and a PR attachment or the path record of this repository ties it here all the same. Either the work belongs here, and the line is stale: change the line. Or the work was done in the wrong repository: say so to your human partner before anything else moves.
- `ticket awaiting placement: <ID>`: the issue's line ends `(awaiting placement)`. It is queued in the lead, which the parent's permalink names, and in the repository the line names once the ticket sits in one of its projects with the suffix still on. Place it by the steps of `references/cross-repo.md`, "Placing a ticket", including the grant and status checks placement owes.
- `status not recognized: <ID> (at <status>)`: an implementation-scope sub-issue of one of this repository's open to-spec parents sits at a status the contract does not recognize, so the status Action holds the parent and prints nothing. "Recognized" is the status Action's reading, `linear_merge_state`, in this order. Merged: a completed state. Canceled: a canceled state. Merged: a non-final path status, or a status on the `Also merged on this team` line, by name. Not recognized: a mapped release stage. Open: a backlog, triage, or unstarted state, or this contract's In Progress, In Review, or Needs Human status by name. Not recognized: any other started status. Two causes. A path status of the ticket's team that belongs on the line: add it (`references/cross-repo.md`, "Listing another repository's status"). Or that team's own pre-merge status under another name, such as a `Code Review`: nothing is needed, and the warning clears when the ticket moves on. A pre-merge status is never added to the line: it would read an unmerged ticket as merged.

## GraphQL requests

Use `https://api.linear.app/graphql`. Prefer an existing read-capable GraphQL tool; otherwise use the API key from the environment, in the variable the contract names on its `API key variable` line, `LINEAR_API_KEY` when it names none, with the `Authorization` header directly, without `Bearer`. Resolve and check the name as the base invocation of `references/graphql.md` does: only a plain environment variable name (`^[A-Za-z_][A-Za-z0-9_]*$`) is used, a malformed line is the `API key variable / local` row's `FAIL` and ends the curl path, and an unset variable is reported under its own name. Respect a repository's explicit API restrictions. Existing MCP issue tools are not evidence that raw GraphQL is available; never mine their tokens. No credentials or forbidden access: finish local checks and mark live checks unverified.

For curl, prepare a temporary JSON body with `query`, `operationName`, and `variables` using a JSON serializer; do not interpolate names into query strings. The body contains no credential. With shell tracing disabled, the request is:

```bash
curl --silent --show-error --max-time 30 \
  --output "$audit_response" --write-out '%{http_code}' \
  --header 'Content-Type: application/json' \
  --header "Authorization: $(printenv "$key_var")" \
  --data-binary "@$audit_request" https://api.linear.app/graphql
```

`key_var` holds the checked name. `audit_request` and `audit_response` are temporary paths outside the repository, not filenames containing secrets. Inspect curl's exit status, HTTP status, parsed JSON `errors`, and required `data` fields. HTTP 200 is insufficient. A partial error invalidates affected fields, not independently established evidence. An authentication failure leaves live checks unverified; a rate limit or outage ends affected reads with a retry suggestion rather than an unbounded loop. Never log headers, use verbose curl, or dump environment variables.

The query documents below run separately, with JSON variables. For each paginated connection, begin with `after: null`, append pages using its own `pageInfo.endCursor`, and continue until `hasNextPage` is false. A failed page, repeated/missing cursor, or incomplete result leaves absence/uniqueness unverified. No issue sweep is required beyond the filtered `AuditSpecPermalinks` read.

### Schema and identity

Inspect `Query`, `Organization`, `Team`, `Project`, `IssueLabel`, `WorkflowState`, `GitAutomationState`, `GitAutomationTargetBranch`, `Issue`, `UserSettings`, and `User` using this query, one type per request. Confirm needed arguments/types and settings descriptions, following relevant returned types when necessary. If introspection is unavailable, try documented read queries in small groups and retain unverified results for unsupported fields. Never infer a private preference key or enum encoding.

```graphql
query AuditType($name: String!) {
  __type(name: $name) {
    name description
    fields(includeDeprecated: true) {
      name description isDeprecated
      type { kind name ofType { kind name ofType { kind name } } }
      args { name type { kind name ofType { kind name } } }
    }
    enumValues { name description }
  }
}
```

```graphql
query AuditIdentity {
  viewer { id name }
  organization { id name }
}
```

### Contract identities and metadata

```graphql
query AuditTeam($teamId: String!) {
  team(id: $teamId) { id key name archivedAt retiredAt organization { id } }
}
```

```graphql
query AuditProject($projectId: String!, $after: String) {
  project(id: $projectId) {
    id name archivedAt
    teams(first: 100, after: $after) {
      nodes { id key name }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

```graphql
query AuditTeamLabels($teamId: String!, $after: String) {
  team(id: $teamId) {
    labels(first: 100, after: $after, includeArchived: true) {
      nodes { id name archivedAt isGroup team { id } inheritedFrom { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

```graphql
query AuditWorkspaceLabels($after: String) {
  organization {
    labels(first: 100, after: $after, includeArchived: true) {
      nodes { id name archivedAt isGroup team { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

```graphql
query AuditStates($teamId: String!, $after: String) {
  team(id: $teamId) {
    inheritWorkflowStatuses
    states(first: 100, after: $after, includeArchived: true) {
      nodes { id name type archivedAt team { id } inheritedFrom { id } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

Deduplicate applicable labels by ID across responses. Treat inherited states/labels returned for the team as candidates; use inheritance metadata to resolve their effective identity. If the API does not establish applicability or mappings uniquely, report the ambiguity rather than rejecting all inherited objects or choosing a similarly named object from another team.

### Auto-close

```graphql
query AuditAutoClose($teamId: String!) {
  team(id: $teamId) {
    autoClosePeriod autoCloseStateId
    autoCloseParentIssues autoCloseChildIssues autoArchivePeriod
  }
}
```

Run only supported fields; split unsupported fields out and retain their unverified findings. Observe the null distinctions in the matrix. An explicit override may, for example, allow parent auto-close while leaving the other two expectations disabled.

### PR automations

```graphql
query AuditGitAutomations($teamId: String!, $after: String) {
  team(id: $teamId) {
    gitAutomationStates(first: 100, after: $after) {
      nodes {
        id event archivedAt
        state { id name type archivedAt }
        targetBranch { id branchPattern isRegex archivedAt }
      }
      pageInfo { hasNextPage endCursor }
    }
  }
}
```

The current event enum is `draft`, `start`, `review`, `mergeable`, `merge`. Confirm semantics from the current schema. Record configured events, including an unexpected early transition to a terminal state that could bypass repository completion policy. With release tracking on, also compare every effective rule's state against the contract's mapped stage statuses; any match is the stage-automation FAIL above. Linear's automation is a team and target-branch setting (verified against [Linear's GitHub docs](https://linear.app/docs/github), 2026-10-22) and cannot distinguish an implementation issue from a feature, so this check is about where rules land, not which issues they touch. Do not require draft/start/mergeable automation without an explicit policy.

For each relevant PR **target** branch (not the issue's source branch) and event:

1. Ignore archived rules and archived target patterns. With `isRegex: false`, compare the pattern as an exact branch name, not a glob. With `isRegex: true`, require a confidently established match; unsupported regex semantics or conflicting matching rules are unverified.
2. A matching target-specific rule overrides the default for that event. Its `state: null` explicitly means **no action**, even when a default has a state. If no target-specific rule applies, use the rule with `targetBranch: null`.
3. Compare the effective state ID to the mapped expected state, checking category and archive status too. Complete reads with no applicable rule, or an explicit no-action rule, fail when the contract requires that automatic transition. Missing pages or unresolved precedence cannot establish the effective rule.

Local remote metadata and policy establish repository/target scope; don't guess `main`. A workspace integration record is only supporting evidence. Introspect for supported repository-coverage fields if available; otherwise list integration coverage separately as `UNVERIFIED — confirm this repository in Linear's GitHub integration settings`. Existing attachments do not prove current coverage. Team-rule validation can succeed while coverage stays unverified. With integration false, report observed rules as context without assuming they affect this repository.

### Branch naming

```graphql
query AuditBranchFormat {
  organization { gitBranchFormat }
}
```

```graphql
query AuditBranchSample($teamId: ID!, $projectId: ID!) {
  issues(first: 1, filter: {
    team: { id: { eq: $teamId } }, project: { id: { eq: $projectId } }
  }) {
    nodes { id identifier branchName team { id } project { id } }
    pageInfo { hasNextPage endCursor }
  }
}
```

One existing, in-scope sample suffices, from any of this repository's projects (pass the home project's id or a folder project's as `$projectId`), since the branch format is not a project setting; do not page through issues just to audit names. Alternatively use a user-supplied scoped issue with the existing issue lookup recipe. No sample leaves generated-branch verification unverified; do not create a probe issue.

Inspect the template against current documented template variables (the schema documents `{issueIdentifier}` and `{issueTitle}`). A non-null template that clearly omits the identifier fails the identifier invariant. Unknown template syntax leaves template interpretation unverified; the generated sample is independent evidence. A null template uses Linear's default; evaluate its generated output rather than failing the null.

Check the sample as a valid Git branch with `git check-ref-format --branch`, passing its value as data, never evaluating it as shell code. Require the exact issue identifier case-insensitively with boundaries: `ENG-12` cannot match `ENG-123` or `XENG-12`. For identifier `ENG-12`, a suitable escaped pattern is `(?i)(^|[^a-z0-9])eng-12(?=$|[^a-z0-9])`. Apply any additional repository prefix/structure literally according to its policy; `brad/eng-12-short-title` is an example, not a plugin-wide username. Report separately when Linear's generated name conflicts with a required repository prefix even though the identifier is valid. Accepting `branchName` verbatim at work time does not establish that its configured structure is correct.

### Git attachment format

This is the authenticated user's **Code & reviews > Git attachment format** preference, with display choices `Title` and `Title+Repository`. It is distinct from Git linkback comments, issue descriptions on PRs, and the title/metadata of an individual attachment.

The published schema inspected on 2026-10-03 contains no documented read field for this preference. Use the schema probe to look for a supported viewer/settings field and follow its type only when its meaning is documented. If available, query just that field and interpret its documented values. Otherwise return `UNVERIFIED — manual verification required: Account settings > Code & reviews > Git attachment format; expected Title+Repository` (or the repository override). Never invent a field, integer flag, or private endpoint; never use a mutation as a getter. A human-provided value can be evaluated with evidence labeled manual and tied to the named account.

### Path checks

Path states, Path automation, and Default merge rule reuse the queries above: `AuditStates` for the path, role, and stage statuses, and `AuditGitAutomations` for the rules. The effective-rule steps under "PR automations" apply once per path branch and once for the `targetBranch: null` default. Path branches and the installed Action files are local or `git`/`gh` reads: `git ls-remote --heads <remote> <branch>`, the branch protection or ruleset view in the repository settings, and `gh api repos/<owner>/<repo>/actions/workflows/status-action.yml/runs -f event=schedule -f per_page=5`. Pass branch names as data, never evaluated as shell code.

Compare the installed Action with the plugin read-only, reading each file from the remote branch that runs it, not from the working tree: the workflow from the default branch and the entry branch, the script and the contract from the entry branch. `$entry` is the first row's branch (the default branch on a one-row path), and `$scratch` is a temporary directory outside the repository:

```bash
git fetch "$remote" "$default" "$entry"
git show "$remote/$entry:docs/agents/issue-tracker.md" > "$scratch/issue-tracker.md"
python3 "$plugin/templates/status_action.py" --render-workflow "$plugin/templates/status-action.yml" \
  --contract "$scratch/issue-tracker.md" --default-branch "$default" > "$scratch/status-action.yml"
for branch in "$default" "$entry"; do
  git show "$remote/$branch:.github/workflows/status-action.yml" | diff "$scratch/status-action.yml" -
done
git show "$remote/$entry:.github/scripts/status_action.py" | diff "$plugin/templates/status_action.py" -
```

A `git show` that finds no file is the not-installed result for that file and branch. A non-empty diff is the WARN naming that file and branch. The renderer exits non-zero with a message on a contract or template it cannot read; report that as UNVERIFIED with the message.

### Loops

Run the two queries from the `### Loops` recipe in `references/graphql.md` (`Team.loops` and `Organization.loops`). List each loop's name, whether it is enabled, its trigger type, and its team. Those selections are unconfirmed; drop a field the schema lacks and keep the rest. If a read fails, report `UNVERIFIED` for the affected scope.

### Folder projects and shared lines

The folder-project rows read local files first: the tracked folder files (`git ls-files ':(glob)**/linear-project.md'`), each one's first non-blank line, Project line, and shared line, and the comparison with the entry branch (`git -c core.quotePath=false diff --no-renames --name-status <remote>/<entry branch> -- ':(glob)**/linear-project.md'`). Run both with `git -C <target root>`, passing paths as data. Before the comparison, run the fetch under "Path checks" for the default and entry branches, whether or not the Action rows apply; `<remote>` is the one `references/folder-projects.md`, "Which copy applies", names. Where that rule would ask which remote, the audit asks nothing: the row is `UNVERIFIED`, naming the remotes. A failed fetch leaves `Folder projects / entry branch` `UNVERIFIED`. `Folder projects / team` reuses `AuditProject` for each usable file's id. `Shared line / project` lists, for each of this repository's projects marked `no` or unmarked, the issues whose description carries a `Spec:` permalink, paging to the end since absence is the claim:

```graphql
query AuditSpecPermalinks($teamId: ID!, $projectId: ID!, $after: String) {
  issues(first: 100, after: $after, filter: {
    team: { id: { eq: $teamId } }, project: { id: { eq: $projectId } },
    description: { containsIgnoreCase: "Spec: https://github.com/" }
  }) {
    nodes { id identifier description }
    pageInfo { hasNextPage endCursor }
  }
}
```

The match is a substring test: read the `owner/name` from each returned description's `Spec:` line and keep the ones naming another repository. Report issue identifiers, never descriptions. A failed or partial page leaves the row `UNVERIFIED`.

### Cross-repository rows

`Lands-in lines / project` lists, for each of this repository's projects marked `no` or unmarked, the open issues whose description carries a `Lands in:` line, paging to the end since absence is the claim:

```graphql
query AuditLandsInLines($teamId: ID!, $projectId: ID!, $after: String) {
  issues(first: 100, after: $after, filter: {
    team: { id: { eq: $teamId } }, project: { id: { eq: $projectId } },
    state: { type: { nin: ["completed", "canceled"] } },
    description: { containsIgnoreCase: "Lands in: " }
  }) {
    nodes { id identifier description }
    pageInfo { hasNextPage endCursor }
  }
}
```

The match is a substring test: read each returned description's `Lands in:` line, leave out one in the awaiting-placement form and one that does not parse, and keep the ones naming another repository. Report issue identifiers, never descriptions. A failed or partial page leaves the row `UNVERIFIED`. The filter was run on a small workspace only; a project of thousands of issues was not tried (`tests/cross-repo-validation.md`).

`Cross-repository text / contract` decides "takes part" before it compares text. The member test reads the `### Relations and ties` recipe of `references/graphql.md`, which returns each open issue of this repository's projects with its parent's `Spec:` line; the lead test reads the open-parents recipe there, whose children carry their descriptions, and keeps each child's `Lands in:` line. The text comparison then reads the installed contract for each fixed phrase of `references/cross-repo.md`, "The edit set's clauses", whose section is installed.

`App reach / status Action` reads the team key of each sub-issue of this repository's open to-spec parents (the open-parents recipe, with `team { key }` added to the children) and of each blocker of this repository's open issues (the relations recipe's `inverseRelations`). It lists every key other than the contract's team. It cannot read which teams the app is granted: no query returns them.

## Repository property

Run only when the contract's `Repository property` line names a property other than `none`; setup and migration use the same reads for their defaults, without the audit's results. `gh` is the only access path; there is no token fallback. Every call is a read: never pass `--method` (`-X`) with anything but `GET`, and never pass `-f`, `-F`, `--raw-field`, `--field`, or `--input`, each of which makes `gh api` send a write. Never print `gh auth token`, request headers, or the environment. For a GitHub Enterprise Server host, add `--hostname <host>` to each `gh api` call.

1. **Repository.** `git remote get-url origin`. No `origin`: `N/A: no GitHub origin`, and nothing below runs. Otherwise take `<host>` and `<owner>/<repo>` from the URL, in either the `git@<host>:<owner>/<repo>.git` or the `https://<host>/<owner>/<repo>.git` form. A host other than `github.com` is treated as GitHub Enterprise Server only when `gh auth status --hostname <host>` succeeds; otherwise, `gh` installed or not, it is `N/A: no GitHub origin`.
2. **CLI and sign-in.** `command -v gh` finds nothing: `UNVERIFIED`, next step "install the GitHub CLI (https://cli.github.com), then run `gh auth login`". `gh auth status --hostname <host>` exits non-zero: `UNVERIFIED`, next step "run `gh auth login --hostname <host>`".
3. **Owner type and fork.**

   ```bash
   gh api repos/<owner>/<repo> --jq '{fork: .fork, owner_type: .owner.type}'
   ```

   Observed: `{"fork":false,"owner_type":"Organization"}` for an organization repository and `{"fork":false,"owner_type":"User"}` for a personal-account one. `owner_type` `User`: `N/A: custom properties are organization-only`. `fork` `true`: `N/A: fork; property values belong to the upstream repository`. HTTP 404 (the repository is not visible to this account) or any other failure: `UNVERIFIED` with the status.
4. **Schema.**

   ```bash
   gh api orgs/<owner>/properties/schema
   ```

   A JSON array of definitions, `[]` when the organization defines none. Observed for an organization defining one property:

   ```json
   [{"property_name":"linear-team","url":"https://api.github.com/orgs/<org>/properties/schema/linear-team","source_type":"organization","value_type":"string","required":false,"description":"The Linear team that is associated with this repository.","values_editable_by":"org_and_repo_actors","require_explicit_values":false}]
   ```

   GitHub also documents `default_value` and `allowed_values` (null for a free string); `value_type` is one of `string`, `single_select`, `multi_select`, `true_false`, `url`. The configured name absent from the array: `N/A: organization defines no <name> property`. HTTP 404 here after step 3 read an organization repository means this account is not an organization member, which GitHub requires for reading the schema: continue with step 5 and name `schema unreadable` in the reason.
5. **Values.**

   ```bash
   gh api repos/<owner>/<repo>/properties/values
   ```

   A JSON array of `{"property_name": ..., "value": ...}` objects for the properties set on this repository. Observed: `[]` for a repository with none set, including one whose organization defines `linear-team`; string values such as `{"property_name":"ownership-type","value":"Team"}` on a public organization repository. The organization-wide listing (`orgs/<org>/properties/values`) reports unset properties as `"value":null`; treat absence and `null` alike: `N/A: no <name> value on this repository`. A string value (types `string`, `single_select`, `url`) is the observation. A `multi_select` array with one entry uses that entry; with several, `UNVERIFIED: ambiguous value`.

Observed on 2026-10-26 with `gh` 2.101.0 signed in as an organization member: a personal-account repository returned HTTP 404 from step 5 and from step 4 for the account's own name; an organization the account does not belong to returned HTTP 404 from step 4; an invalid token made `gh api` exit 1 with `Bad credentials`. No organization repository with a `linear-team` value set was available, so a set value's shape is the documented one plus the populated string values above.

Compare a team value case-insensitively with the contract team's key, its name (from `AuditTeam`), and its id; a project value with the home project's name and id only, never with a folder project's. Never dump full responses into the report.

## Sources

- [GraphQL API and error handling](https://linear.app/developers/graphql), [pagination](https://linear.app/developers/pagination), and the [public schema](https://raw.githubusercontent.com/linear/linear/master/packages/sdk/src/schema.graphql).
- [Issue status / auto-close](https://linear.app/docs/configuring-workflows) and [parent/sub-issue automations](https://linear.app/docs/parent-and-sub-issues).
- [Code & reviews / Git attachment format](https://linear.app/docs/code-and-reviews).
- [GitHub integration: magic words, PR automations, branch rules](https://linear.app/docs/github) and [Releases](https://linear.app/docs/releases).
- [GitHub custom properties REST API](https://docs.github.com/en/rest/orgs/custom-properties) (schema reads need organization membership; values need repository read access), read 2026-10-26.
